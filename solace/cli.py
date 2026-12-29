"""Entry point for the Solace offline personal assistant."""

from __future__ import annotations

import argparse
import shlex
import sys
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, Optional

from rich.console import Console, Group
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.syntax import Syntax
from rich.table import Table
from rich.text import Text

from solace import journal, trainer
from solace import sync as sync_service
from solace.bash_task import BashTaskError, execute_bash_task, plan_bash_task
from solace.configuration import (
    CONFIG_PATH,
    ensure_storage_dirs,
    get_storage_path,
    list_known_paths,
    load_config,
    save_config,
    set_password,
    update_alias,
    update_tone,
)
from solace.device_benchmark import run_device_benchmark
from solace.logic import bash_intel, python_intel, python_workbench
from solace.logic.companion import respond as companion_respond
from solace.logic.converse import ConversationState
from solace.semantic import recent_recaps
from solace.toolkit import ToolkitClient, ToolkitUnavailable
from solace.tui.app import SolaceApp
from solace.tui.controllers import (
    JournalController,
    MimicController,
    SettingsController,
    SolaceContext,
    TrainerController,
)

console = Console()
CONFIG = load_config()
ensure_storage_dirs(CONFIG)
PROFILE = CONFIG.get("profile", {})
SESSION_LOG = get_storage_path(CONFIG, "root") / "session.log"

CONTEXT = SolaceContext(CONFIG)
journal_controller = JournalController(CONTEXT)
trainer_controller = TrainerController()
mimic_controller = MimicController()
CHAT_STATE = ConversationState()
settings_controller = SettingsController(CONTEXT)


class VoiceIO:
    def __init__(self, config: dict) -> None:
        self.config = config
        self.engine = None
        self.recogniser = None
        try:  # TTS
            if self.config.get("voice", {}).get("tts"):
                import pyttsx3

                self.engine = pyttsx3.init()
        except Exception:  # noqa: BLE001 - best effort only
            self.engine = None

        try:  # STT
            if self.config.get("voice", {}).get("stt"):
                import speech_recognition as sr

                self.recogniser = sr.Recognizer()
        except Exception:  # noqa: BLE001
            self.recogniser = None

    def speak(self, text: str) -> None:
        if not text or not self.engine:
            return
        self.engine.say(text)
        self.engine.runAndWait()

    def listen(self) -> Optional[str]:
        if not self.recogniser:
            console.print("[yellow]Speech recognition is not available.[/]")
            return None
        try:
            import speech_recognition as sr

            with sr.Microphone() as source:
                console.print("[cyan]Listening...[/]")
                audio = self.recogniser.listen(source, timeout=5)
            return self.recogniser.recognize_sphinx(audio)
        except Exception as exc:  # noqa: BLE001
            console.print(f"[red]Voice capture failed:[/] {exc}")
            return None


VOICE = VoiceIO(CONFIG)
SESSION_PASSWORD: Optional[str] = None
SESSION_CIPHER = None
PROMPT_DEFAULTS_ONLY = False


@contextmanager
def _defaulting_prompts(enabled: bool) -> Iterator[None]:
    global PROMPT_DEFAULTS_ONLY
    previous = PROMPT_DEFAULTS_ONLY
    PROMPT_DEFAULTS_ONLY = enabled
    try:
        yield
    finally:
        PROMPT_DEFAULTS_ONLY = previous


def _log_event(kind: str, content: str) -> None:
    SESSION_LOG.parent.mkdir(parents=True, exist_ok=True)
    with SESSION_LOG.open("a", encoding="utf-8") as handle:
        handle.write(f"{datetime.now().isoformat(timespec='seconds')}\t{kind}\t{content}\n")


def _prompt_datetime() -> datetime:
    suggestion = journal.suggest_datetime()
    if PROMPT_DEFAULTS_ONLY:
        return suggestion
    while True:
        date_str = Prompt.ask("Date", default=suggestion.strftime("%Y-%m-%d"))
        time_str = Prompt.ask("Time", default=suggestion.strftime("%H:%M"))
        try:
            return datetime.strptime(f"{date_str} {time_str}", "%Y-%m-%d %H:%M")
        except ValueError:
            console.print("[red]Invalid date or time. Please try again.[/]")


def _prompt_multiline() -> str:
    console.print("[bold cyan]Enter your thoughts. Finish with an empty line.[/]")
    lines = []
    while True:
        try:
            line = input()
        except EOFError:
            line = ""
        if not line:
            break
        lines.append(line)
    return "\n".join(lines)


def _capture_entry(entry_type: str, args: str) -> None:
    text = args.strip() or _prompt_multiline()
    if not text.strip():
        console.print("[yellow]No content captured.[/]")
        return
    when = _prompt_datetime()
    tags_input = "" if PROMPT_DEFAULTS_ONLY else Prompt.ask("Tags (comma separated)", default="")
    tags = [tag.strip() for tag in tags_input.split(",") if tag.strip()]
    entry = journal_controller.add_entry(text, entry_type=entry_type, tags=tags, when=when)
    console.print(Panel(f"Saved {entry.entry_type} entry for {entry.date} {entry.time}.", title="Journal"))
    VOICE.speak(f"Entry saved for {entry.date}")
    _log_event(entry_type, entry.content[:80])


def _handle_search(args: str) -> None:
    query = args.strip()
    if not query and PROMPT_DEFAULTS_ONLY:
        console.print("[yellow]Search requires a query when running non-interactively.[/]")
        return
    query = query or Prompt.ask("What would you like to find?")
    results = journal_controller.search(query)
    if not results:
        console.print("[yellow]No matching memories yet.[/]")
        return
    table = Table(title=f"Results for '{query}'", show_lines=True)
    table.add_column("Score", justify="right")
    table.add_column("Date")
    table.add_column("Type")
    table.add_column("Source")
    table.add_column("Preview")
    for hit in results:
        preview = (getattr(hit, "snippet", None) or hit.entry.content).splitlines()[0][:120]
        table.add_row(
            f"{hit.score:.2f}", hit.entry.date, hit.entry.entry_type, getattr(hit, "source", "hybrid"), preview
        )
    console.print(table)


def _handle_summarize(args: str) -> None:
    tokens = args.split()
    period = "week"
    if tokens and tokens[0].lower() in {"month", "monthly"}:
        period = "month"
    lookback = 180 if period == "month" else 90

    entries = journal_controller.list_entries()
    if not entries:
        console.print("[yellow]No journal entries to summarise yet.[/]")
        return

    recaps = recent_recaps(entries, period=period, lookback_days=lookback)
    if not recaps:
        console.print("[yellow]No recent entries found for recap.[/]")
        return

    table = Table(title=f"{period.title()}ly recaps", show_lines=True)
    table.add_column("Period")
    table.add_column("Entries", justify="right")
    table.add_column("Summary", ratio=2)
    for label, summary, count in recaps[:6]:
        preview = summary.strip()
        if len(preview) > 220:
            preview = preview[:217] + "…"
        table.add_row(label, str(count), preview)
    console.print(table)


def _handle_export(args: str) -> None:
    parts = args.split()
    if not parts:
        if PROMPT_DEFAULTS_ONLY:
            format_choice = "markdown"
        else:
            format_choice = Prompt.ask("Export format", choices=["markdown", "pdf"], default="markdown")
    else:
        format_choice = parts[0]
    if len(parts) > 1:
        destination = Path(parts[1]).expanduser()
    else:
        destination = get_storage_path(CONFIG, "journal") / f"journal-export.{format_choice[:3]}"
    exported = journal_controller.export(format_choice=format_choice, destination=destination)
    console.print(Panel(f"Exported entries to {exported}", title="Export"))


def _confirm_overwrite(target: str) -> bool:
    if PROMPT_DEFAULTS_ONLY:
        return False
    return Confirm.ask(f"{target} already exists. Overwrite?", default=False)


def _conflict_target(error: Exception) -> str:
    filename = getattr(error, "filename", None)
    return str(filename or error)


def _handle_backup(args: str) -> None:
    tokens = args.split()
    dry_run = "--dry-run" in tokens or "-n" in tokens
    allow_overwrite = "--force" in tokens or "-f" in tokens
    with console.status("Packaging encrypted journal archive..."):
        try:
            result = sync_service.perform_sync(
                CONFIG,
                backend="local",
                cipher=SESSION_CIPHER,
                password=SESSION_PASSWORD,
                allow_overwrite=allow_overwrite,
                dry_run=dry_run,
            )
        except sync_service.SyncConflictError as conflict:
            if _confirm_overwrite(_conflict_target(conflict)):
                result = sync_service.perform_sync(
                    CONFIG,
                    backend="local",
                    cipher=SESSION_CIPHER,
                    password=SESSION_PASSWORD,
                    allow_overwrite=True,
                    dry_run=dry_run,
                )
            else:
                console.print("[yellow]Backup cancelled to keep existing file.[/]")
                return
        except Exception as exc:  # noqa: BLE001
            console.print(f"[red]Backup failed:[/] {exc}")
            return

    if result.dry_run:
        console.print(Panel(f"Dry run complete. Archive would be saved to {result.archive}.", title="Backup"))
        return
    console.print(
        Panel(
            f"Backup saved at {result.archive}. Keep a separate, secure copy of {CONFIG_PATH} to recover this backup.",
            title="Backup",
        )
    )


def _handle_sync(args: str) -> None:
    tokens = args.split()
    backend = None
    allow_overwrite = "--force" in tokens or "-f" in tokens
    dry_run = "--dry-run" in tokens or "-n" in tokens
    for token in tokens:
        if token in sync_service.SUPPORTED_BACKENDS:
            backend = token
        if token.startswith("--backend="):
            backend = token.split("=", 1)[1]
    with console.status("Syncing journal..."):
        try:
            result = sync_service.perform_sync(
                CONFIG,
                backend=backend,
                cipher=SESSION_CIPHER,
                password=SESSION_PASSWORD,
                allow_overwrite=allow_overwrite,
                dry_run=dry_run,
            )
        except sync_service.SyncConflictError as conflict:
            if _confirm_overwrite(_conflict_target(conflict)):
                result = sync_service.perform_sync(
                    CONFIG,
                    backend=backend,
                    cipher=SESSION_CIPHER,
                    password=SESSION_PASSWORD,
                    allow_overwrite=True,
                    dry_run=dry_run,
                )
            else:
                console.print("[yellow]Sync cancelled to avoid overwriting remote data.[/]")
                return
        except sync_service.SyncConfigurationError as exc:
            console.print(f"[red]Sync configuration error:[/] {exc}")
            return
        except Exception as exc:  # noqa: BLE001
            console.print(f"[red]Sync failed:[/] {exc}")
            return

    destination = result.remote_target or result.archive
    if result.dry_run:
        console.print(Panel(f"Dry run complete. Data would sync to {destination}.", title="Sync"))
        return
    message = (
        f"Journal synced via {result.backend}. Keep your original configuration separately for recovery."
        f"\nTarget: {destination}"
    )
    console.print(Panel(message, title="Sync"))


def _handle_teach(args: str) -> None:
    parts = args.split()
    if not parts and PROMPT_DEFAULTS_ONLY:
        console.print("[yellow]Provide language and content when scripting /teach.[/]")
        return
    language = parts[0] if parts else Prompt.ask("Language", choices=list(trainer.LANGUAGE_MAP.keys()))
    content = " ".join(parts[1:]) or _prompt_multiline()
    if PROMPT_DEFAULTS_ONLY:
        category = "example"
    else:
        category = Prompt.ask("Category", choices=["example", "error", "tip"], default="example")
    trainer_controller.teach(language, content, category=category)
    if language.lower() == "bash":
        bash_intel.teach_text(content, tags=[category])
    console.print(Panel(f"Stored {category} for {language} from manual teaching.", title="Trainer"))
    VOICE.speak("Training updated")


def _handle_remember(args: str) -> None:
    parts = args.split()
    if not parts:
        if PROMPT_DEFAULTS_ONLY:
            console.print("[yellow]Provide language and query when scripting /remember.[/]")
            return
        language = Prompt.ask("Language", choices=list(trainer.LANGUAGE_MAP.keys()))
        prompt = Prompt.ask("What should I recall?")
    else:
        language = parts[0]
        remainder = " ".join(parts[1:])
        if not remainder and PROMPT_DEFAULTS_ONLY:
            console.print("[yellow]Provide a search prompt when scripting /remember.[/]")
            return
        prompt = remainder or Prompt.ask("What should I recall?")
    if language.lower() in {"bash", "shell", "sh"}:
        remembered = bash_intel.lookup_bash(prompt)
        if remembered and remembered.source == "memory":
            output = [f"Command:\n{remembered.command}", f"Explanation:\n- {remembered.explanation}"]
            if remembered.safety:
                output.append("Safety:\n" + "\n".join(f"- {warning}" for warning in remembered.safety))
            console.print(Panel("\n\n".join(output), title="Bash memory"))
            return

    results = trainer_controller.query(language, prompt)
    if not results:
        console.print("[yellow]Nothing in the training set yet. Try /teach first.[/]")
        return
    for snippet in results:
        panel = Panel(snippet.text, title=f"{snippet.language.title()} {snippet.category}", subtitle=snippet.source)
        console.print(panel)


def _handle_code(args: str) -> None:
    parts = args.split()
    if not parts:
        if PROMPT_DEFAULTS_ONLY:
            console.print("[yellow]Provide language and keyword when scripting /code.[/]")
            return
        language = Prompt.ask("Language", choices=list(trainer.LANGUAGE_MAP.keys()))
        prompt = Prompt.ask("Keyword")
    else:
        language = parts[0]
        remainder = " ".join(parts[1:])
        if not remainder and PROMPT_DEFAULTS_ONLY:
            console.print("[yellow]Provide a keyword when scripting /code.[/]")
            return
        prompt = remainder or Prompt.ask("Keyword")
    if language.lower() in {"bash", "shell", "sh"}:
        result = bash_intel.lookup_bash(prompt)
        if not result:
            console.print("[yellow]I am not fully confident. Try teaching this with /teach bash ...[/]")
            return
        if result.confidence < 0.45:
            console.print("[yellow]Low confidence match. Please review before using.[/]")
        lines = [f"Command:\n{result.command}", f"Explanation:\n- {result.explanation}"]
        if result.placeholders:
            placeholder_lines = [f"- {name}: {desc}" for name, desc in result.placeholders.items()]
            lines.append("Placeholders:\n" + "\n".join(placeholder_lines))
        if result.notes:
            lines.append("Notes:\n" + "\n".join(f"- {note}" for note in result.notes))
        if result.safety:
            lines.append("Safety:\n" + "\n".join(f"- {warning}" for warning in result.safety))
        console.print(Panel("\n\n".join(lines), title="Bash"))
        return

    if language.lower() in {"python", "py"}:
        mode, _, subject = prompt.strip().partition(" ")
        if mode.casefold() in {"debug", "complete"}:
            try:
                paths = shlex.split(subject)
                if len(paths) != 1:
                    raise ValueError('Give one .py path; quote it if it contains spaces.')
                source = python_workbench.read_source(Path(paths[0]).expanduser())
                analyse = (
                    python_workbench.debug_source if mode.casefold() == "debug" else python_workbench.complete_source
                )
                preview = analyse(source)
            except (OSError, ValueError, UnicodeError, SyntaxError, LookupError) as exc:
                console.print(Text(str(exc)))
                return
            if preview.code:
                example = Syntax(preview.code, "python", line_numbers=False, word_wrap=True)
                console.print(Panel(Group(example, Text("\n" + preview.explanation)), title="Python suggestion"))
            else:
                console.print(Panel(Text(preview.explanation), title="Python review"))
            return
        if mode.casefold() == "generate":
            prompt = subject
        python_result = python_intel.lookup_python(prompt)
        if not python_result:
            console.print(
                "[yellow]I do not have a reliable offline Python recipe for that yet. "
                "See /assist skills for examples.[/]"
            )
            return
        if python_result.confidence < 0.7:
            console.print("[yellow]This is a broad match; review and adapt it before use.[/]")
        syntax = Syntax(python_result.code, "python", line_numbers=False, word_wrap=True)
        console.print(Panel(Group(syntax, Text("\n" + python_result.explanation)), title="Python"))
        return

    results = trainer_controller.query(language, prompt)
    if not results:
        console.print("[yellow]No examples found. Teach me with /teach <language> first.[/]")
        return
    for snippet in results:
        syntax = Syntax(snippet.text, language.lower(), line_numbers=False, word_wrap=True)
        console.print(Panel(syntax, title=f"{language.title()} example", subtitle=snippet.source))


def _handle_mimic(args: str) -> None:
    response = mimic_controller.reply(args)
    console.print(Panel(response, title="Mimic"))
    VOICE.speak(response)
    _log_event("mimic", args)


def _handle_chat(args: str) -> None:
    """Offer a transparent response grounded in local memory and code knowledge."""
    message = args.strip()
    if not message and PROMPT_DEFAULTS_ONLY:
        console.print("[yellow]Provide a message when scripting /chat.[/]")
        return
    message = message or Prompt.ask("What's on your mind?")
    entries = journal_controller.list_entries()
    response = companion_respond(
        message,
        entries,
        name=PROFILE.get("name", "Friend"),
        state=CHAT_STATE,
        tone=CONFIG.get("tone", "friendly"),
    )
    title = "Solace · local memory" if response.memories else "Solace · offline"
    console.print(Panel(response.text, title=title))
    VOICE.speak(response.text)
    _log_event("chat", message[:80])


def _handle_settings(args: str) -> None:
    global CONFIG
    parts = args.split()
    if not parts:
        table = Table(title="Settings commands")
        table.add_column("Command")
        table.add_column("Description")
        table.add_row("password", "Change or remove the password lock")
        table.add_row("voice", "Toggle text-to-speech or speech recognition")
        table.add_row("tone <friendly|quiet|verbose>", "Adjust Solace response tone")
        table.add_row("alias <name>", "Update the launcher alias in the config")
        table.add_row("backup", "Create a backup archive of data")
        table.add_row("restore <archive>", "Restore data from an archive")
        table.add_row("info", "Show configuration paths and version")
        table.add_row("fallback <mode>", "Set mimic fallback style")
        console.print(table)
        return

    subcommand = parts[0].lower()
    if subcommand == "password":
        CONFIG = set_password(CONFIG)
        CONTEXT.config = CONFIG
        return
    if subcommand == "voice":
        if PROMPT_DEFAULTS_ONLY:
            tts = CONFIG.get("voice", {}).get("tts", False)
            stt = CONFIG.get("voice", {}).get("stt", False)
        else:
            tts = Confirm.ask("Enable text to speech?", default=CONFIG.get("voice", {}).get("tts", False))
            stt = Confirm.ask("Enable speech to text?", default=CONFIG.get("voice", {}).get("stt", False))
        settings_controller.toggle_voice(tts=tts, stt=stt)
        console.print("Voice preferences saved. Re-run Solace to reload engines.")
        return
    if subcommand == "tone":
        if len(parts) > 1:
            tone = parts[1]
        elif PROMPT_DEFAULTS_ONLY:
            tone = CONFIG.get("tone", "friendly")
        else:
            tone = Prompt.ask("Tone", choices=["friendly", "quiet", "verbose"], default=CONFIG.get("tone", "friendly"))
        CONFIG = update_tone(CONFIG, tone)
        CONTEXT.config = CONFIG
        console.print(f"Tone set to {tone}.")
        return
    if subcommand == "alias":
        if len(parts) > 1:
            alias = parts[1]
        elif PROMPT_DEFAULTS_ONLY:
            alias = CONFIG.get("alias", "solace")
        else:
            alias = Prompt.ask("Alias", default=CONFIG.get("alias", "solace"))
        CONFIG = update_alias(CONFIG, alias)
        CONTEXT.config = CONFIG
        console.print(f"Alias stored as {alias}. Re-run install.py --alias {alias} to update launchers.")
        return
    if subcommand == "backup":
        _handle_backup(" ".join(parts[1:]))
        return
    if subcommand == "restore":
        try:
            restore_args = shlex.split(args)
            if len(restore_args) != 2:
                raise ValueError('Usage: /settings restore "<archive>"')
            sync_service.restore_journal(
                Path(restore_args[1]).expanduser(),
                CONFIG,
                cipher=SESSION_CIPHER,
                password=SESSION_PASSWORD,
            )
        except (ValueError, OSError) as exc:
            console.print(f"[red]Restore failed:[/] {exc}")
            return
        console.print("[green]Journal restored. Restart Solace to reload it.[/]")
        return
    if subcommand == "info":
        info = settings_controller.info()
        table = Table(title="Solace info")
        table.add_column("Key")
        table.add_column("Value")
        table.add_row("Config", info.get("config", str(CONFIG_PATH)))
        table.add_row("Version", info.get("version", CONFIG.get("version", "2.0")))
        for path in info.get("paths", list_known_paths(CONFIG)):
            table.add_row("Storage", str(path))
        console.print(table)
        return
    if subcommand == "fallback" and len(parts) > 1:
        CONFIG.setdefault("memory", {})["fallback_mode"] = parts[1]
        save_config(CONFIG)
        console.print(f"Fallback mode set to {parts[1]}.")
        return
    console.print("[yellow]Unknown settings subcommand. Use /settings for options.[/]")


def _handle_listen(_: str) -> None:
    heard = VOICE.listen()
    if heard:
        console.print(Panel(heard, title="Heard"))


def _handle_help(_: str) -> None:
    table = Table(title="Solace commands", show_header=True)
    table.add_column("Command")
    table.add_column("Description")
    table.add_row("/diary", "Capture a dated diary entry")
    table.add_row("/notes", "Save study notes with tags")
    table.add_row("/todo", "Record a to-do item")
    table.add_row("/quote", "Save an inspiring quote")
    table.add_row("/search <query>", "Search indexed memories")
    table.add_row("/summarize [week|month]", "Summarize recent entries into recaps")
    table.add_row("/export [format] [path]", "Export entries to Markdown or PDF")
    table.add_row("/backup", "Create an encrypted journal backup locally")
    table.add_row("/sync [backend]", "Send an encrypted archive to a configured backend")
    table.add_row("/teach <language>", "Add a training snippet manually")
    table.add_row("/remember <language> <query>", "Recall training notes")
    table.add_row("/code <language> <topic>", "Show code examples from training data")
    table.add_row("/chat <message>", "Talk using local diary recall and Bash/Python knowledge")
    table.add_row("/ask bash <topic>", "Explain Bash concepts like pipes or quoting")
    table.add_row("/debug <error>", "Match common Bash errors to likely fixes")
    table.add_row("/explain [bash] <command>", "Explain Bash command tokens and flags")
    table.add_row("/bash check <command|path>", "Validate Bash syntax without executing it")
    table.add_row("/bash do <task>", "Plan, check, approve, and run a supported terminal task")
    table.add_row("/bash benchmark device", "Run private, non-destructive Termux acceptance checks")
    table.add_row("/toolkit [status|list|man|run]", "Discover and use an installed Termux Toolkit")
    table.add_row("/mimic", "Generate a rule-based conversation reply")
    table.add_row("/listen", "Capture voice input when STT is enabled")
    table.add_row("/settings", "Manage Solace configuration")
    table.add_row("/help", "Show this command list")
    table.add_row("/end", "Close Solace safely")
    console.print(table)


def _verify_security() -> None:
    global SESSION_PASSWORD, SESSION_CIPHER
    try:
        settings_controller.verify_security()
        SESSION_PASSWORD = CONTEXT.password
        SESSION_CIPHER = CONTEXT.cipher
    except PermissionError:
        console.print("[red]Password verification failed. Exiting.[/]")
        sys.exit(1)


def _handle_ask(args: str) -> None:
    query = args.strip()
    if not query:
        console.print("[yellow]Usage: /ask bash <topic>[/]")
        return
    lowered = query.lower()
    if lowered.startswith("bash "):
        query = query[5:]
    if not bash_intel.is_bash_query(query):
        console.print("[yellow]Currently /ask is optimized for Bash topics. Prefix with 'bash'.[/]")
        return
    answer = bash_intel.explain_topic(query)
    if not answer:
        console.print("[yellow]I do not have a deterministic Bash topic answer yet. Teach one with /teach bash ...[/]")
        return
    console.print(Panel(answer, title="Bash concept"))


def _handle_debug(args: str) -> None:
    query = args.strip()
    if not query:
        console.print("[yellow]Usage: /debug <error message>[/]")
        return
    result = bash_intel.debug_bash_error(query)
    if not result:
        console.print("[yellow]No deterministic Bash error match found.[/]")
        return
    console.print(Panel(result, title="Debug"))


def _handle_explain(args: str) -> None:
    query = args.strip()
    if not query:
        console.print("[yellow]Usage: /explain [bash] <command>[/]")
        return
    if query.lower().startswith("bash "):
        query = query[5:]
    lines = bash_intel.explain_command(query.strip("\"'"))
    console.print(Panel("\n".join(lines), title="Bash explain"))


def _handle_bash(args: str) -> None:
    action, _, value = args.strip().partition(" ")
    if action.lower() == "do":
        if not value.strip():
            console.print(
                "[yellow]Usage: /bash do <task>\n"
                "Examples: find invoice, list downloads, inspect zip archive.zip, git status project, "
                "show process python, download https://…, backup folder, run script script.sh[/]"
            )
            return
        try:
            plan = plan_bash_task(value)
        except (BashTaskError, OSError, RuntimeError, ValueError) as exc:
            console.print(f"[red]Terminal task stopped:[/] {exc}")
            return
        warnings = "\n".join("- " + warning for warning in plan.check.safety) or "None detected."
        console.print(
            Panel(
                "Request: {}\n\nCommand: {}\nDirectory: {}\nEffect: {}\nRisk: {}\n"
                "Syntax: VALID\nSafety warnings:\n{}".format(
                    plan.request,
                    plan.command,
                    plan.cwd,
                    plan.effect,
                    plan.risk,
                    warnings,
                ),
                title="Terminal task approval required",
                border_style="yellow",
            )
        )
        if PROMPT_DEFAULTS_ONLY:
            console.print("[yellow]Scripted mode will not approve terminal execution.[/]")
            return
        if not Confirm.ask("Run this exact command?", default=False):
            console.print("[yellow]Terminal task declined. Nothing was run.[/]")
            return
        try:
            task_result = execute_bash_task(plan)
        except (BashTaskError, OSError, ValueError) as exc:
            console.print(f"[red]Terminal task failed:[/] {exc}")
            return
        output = task_result.output or "(command produced no output)"
        style = "green" if task_result.returncode == 0 else "red"
        console.print(
            Panel(
                "Exit status: {}\n\n{}".format(task_result.returncode, output),
                title="Terminal task complete" if task_result.returncode == 0 else "Terminal task failed",
                border_style=style,
            )
        )
        _log_event("bash-do", plan.request[:80])
        return
    if action.lower() == "benchmark" and value.strip().lower() == "device":
        try:
            report = run_device_benchmark()
        except (OSError, RuntimeError, ValueError) as exc:
            console.print(f"[red]Device benchmark failed:[/] {exc}")
            return
        status = "[green]PASS[/]" if report.failed == 0 else "[red]FAIL[/]"
        lines = [
            f"Result: {status}",
            f"Passed: {report.passed}",
            f"Failed: {report.failed}",
            f"Skipped: {report.skipped}",
        ]
        for item in report.cases:
            lines.append(f"- {item.status.upper()}: {item.name} — {item.detail}")
        lines.append(f"Private report: {report.report_path}")
        lines.append("No filenames, command contents, or results were uploaded.")
        console.print(Panel("\n".join(lines), title="Bash device benchmark"))
        return
    if action.lower() != "check" or not value.strip():
        console.print(
            "[yellow]Usage: /bash check <command-or-script-path> | "
            "/bash do <task> | /bash benchmark device[/]"
        )
        return
    try:
        result = bash_intel.check_bash(value)
    except (FileNotFoundError, RuntimeError, ValueError, OSError) as exc:
        console.print(f"[red]Bash check failed:[/] {exc}")
        return

    status = "[green]VALID[/]" if result.syntax_valid else "[red]INVALID[/]"
    sections = [f"Syntax: {status}", f"Source: {result.source}", result.diagnostics]
    if result.safety:
        sections.append("Safety warnings:\n" + "\n".join(f"- {warning}" for warning in result.safety))
    else:
        sections.append("Safety warnings: none detected by the local rules.")
    if result.explanation:
        sections.append("Explanation:\n" + "\n".join(result.explanation))
    console.print(Panel("\n\n".join(sections), title="Bash check"))


def _handle_toolkit(args: str) -> None:
    try:
        parts = shlex.split(args)
    except ValueError as exc:
        console.print(f"[red]Invalid toolkit arguments:[/] {exc}")
        return

    action = parts[0].lower() if parts else "status"
    values = parts[1:]
    client = ToolkitClient()

    if not client.available:
        console.print(
            "[yellow]Termux Toolkit was not detected.[/] Install it, then make sure "
            "[bold]ttk help[/] works in this terminal."
        )
        return

    try:
        if action == "status":
            table = Table(title="Termux Toolkit")
            table.add_column("Property")
            table.add_column("Value")
            table.add_row("Status", "Connected")
            table.add_row("Version", client.version() or "unknown")
            table.add_row("Location", client.root())
            table.add_row("Commands", str(len(client.list_tools())))
            console.print(table)
            return
        if action == "list":
            tools = client.list_tools()
            console.print("Available toolkit commands:\n" + "\n".join(f"- {tool}" for tool in tools))
            return
        if action == "has":
            if len(values) != 1:
                console.print("[yellow]Usage: /toolkit has <tool>[/]")
                return
            state = "available" if client.has(values[0]) else "not installed"
            console.print(f"Toolkit command [bold]{values[0]}[/] is {state}.")
            return
        if action == "run":
            if not values:
                console.print("[yellow]Usage: /toolkit run <tool> [arguments...][/]")
                return
            result = client.run(values[0], values[1:])
            if result.returncode:
                console.print(f"[red]Toolkit command exited with status {result.returncode}.[/]")
            return
        if action == "man":
            result = client.man(values)
            if result.returncode:
                console.print(f"[red]Manual command exited with status {result.returncode}.[/]")
            return
    except (ToolkitUnavailable, RuntimeError, KeyError, ValueError, OSError) as exc:
        console.print(f"[red]Toolkit error:[/] {exc}")
        return

    console.print(
        "[yellow]Usage: /toolkit [status|list|has <tool>|man [category] [tool]|run <tool> [args...]][/]"
    )


COMMANDS: Dict[str, Callable[[str], None]] = {
    "help": _handle_help,
    "diary": lambda args: _capture_entry("diary", args),
    "notes": lambda args: _capture_entry("notes", args),
    "todo": lambda args: _capture_entry("todo", args),
    "quote": lambda args: _capture_entry("quote", args),
    "search": _handle_search,
    "summarize": _handle_summarize,
    "export": _handle_export,
    "backup": _handle_backup,
    "sync": _handle_sync,
    "teach": _handle_teach,
    "remember": _handle_remember,
    "code": _handle_code,
    "chat": _handle_chat,
    "ask": _handle_ask,
    "debug": _handle_debug,
    "explain": _handle_explain,
    "bash": _handle_bash,
    "toolkit": _handle_toolkit,
    "mimic": _handle_mimic,
    "settings": _handle_settings,
    "listen": _handle_listen,
}


COLON_TYPES = {
    ":diary": "diary",
    ":notes": "notes",
    ":todo": "todo",
    ":quote": "quote",
}


def _process_command(raw: str, *, show_exit_message: bool = True) -> bool:
    text = raw.strip()
    if not text:
        return True
    if text.lower() in {"/end", "/exit", "end", "exit", "quit"}:
        if show_exit_message:
            console.print("[green]Take care.[/]")
        return False
    if text.startswith("/"):
        name, _, remainder = text[1:].partition(" ")
        handler = COMMANDS.get(name.lower())
        if handler is None:
            console.print(f"[red]Unknown command:[/] {name}")
            return True
        handler(remainder)
        return True
    if text.split()[0].lower() in COLON_TYPES:
        prefix, _, remainder = text.partition(" ")
        _capture_entry(COLON_TYPES[prefix.lower()], remainder)
        return True
    _capture_entry("diary", text)
    return True


def run_commands(commands: Iterable[str], *, accept_defaults: bool = False) -> None:
    console.print(Panel(f"Welcome back, {PROFILE.get('name', 'Friend')}!", title="Solace"))
    _verify_security()
    console.print("Executing scripted commands. Type /help for options in interactive mode.")

    with _defaulting_prompts(accept_defaults):
        for raw in commands:
            if raw is None:
                continue
            if not _process_command(raw, show_exit_message=False):
                console.print("[green]Take care.[/]")
                break

    console.print(f"[cyan]Session log stored at {SESSION_LOG}[/]")


def run_cli() -> None:
    console.print(Panel(f"Welcome back, {PROFILE.get('name', 'Friend')}!", title="Solace"))
    _verify_security()
    console.print("Type /help for commands or /settings to configure Solace.")

    while True:
        try:
            raw = Prompt.ask("[bold cyan]solace[/]")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[bold]Goodbye![/]")
            break
        if raw is None:
            continue
        if not _process_command(raw):
            break

    console.print(f"[cyan]Session log stored at {SESSION_LOG}[/]")


def main(argv: Optional[list[str]] = None) -> None:
    parser = argparse.ArgumentParser(description="Solace personal assistant")
    parser.add_argument("--tui", action="store_true", help="Launch the Textual user interface")
    parser.add_argument(
        "-c",
        "--command",
        action="append",
        help="Run a single Solace command non-interactively (can be specified multiple times)",
    )
    parser.add_argument(
        "--command-file",
        type=Path,
        help="Read newline-delimited commands from a file for non-interactive execution",
    )
    parser.add_argument(
        "--accept-defaults",
        action="store_true",
        help="Use suggested defaults instead of prompting when running scripted commands",
    )
    args = parser.parse_args(argv)

    scripted_commands: list[str] = []
    if args.command:
        scripted_commands.extend(args.command)
    if args.command_file:
        if not args.command_file.exists():
            parser.error(f"Command file not found: {args.command_file}")
        scripted_commands.extend(
            [line.strip() for line in args.command_file.read_text(encoding="utf-8").splitlines() if line.strip()]
        )

    if args.tui and scripted_commands:
        parser.error("The --tui option cannot be combined with scripted commands.")

    if args.tui:
        _verify_security()
        app = SolaceApp(
            CONFIG,
            journal_controller,
            trainer_controller,
            mimic_controller,
            settings_controller,
            voice=VOICE,
        )
        app.run()
        return

    if scripted_commands:
        run_commands(scripted_commands, accept_defaults=args.accept_defaults)
        return

    run_cli()


if __name__ == "__main__":
    main()
