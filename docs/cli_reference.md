# CLI reference

This is the reference for the supported Rich launcher. To see its built-in
help, type `/help` inside Solace. See the [first session](user_guide.md) for
examples you can follow end to end.

## Shell commands

| Command | What it does |
| --- | --- |
| `solace` | Start the interactive Rich CLI. From a source checkout, the direct launcher is `python3 solace/launcher.py`. |
| `solace --help` | Show the shell-level flags. |
| `solace --version` | Print the installed distribution version for PyPI installs. The Git-checkout wrapper does not provide this flag; use `git log -1 --oneline` from the checkout to identify its revision. |
| `solace update` | Upgrade an isolated PyPI installation (0.1.1+) or fast-forward a clean canonical Git checkout installed by the checkout installer. Needs internet; see [installation](../README.md#install-from-pypi) and [Termux recovery](termux_setup.md). |
| `solace check-website "./client site"` | Preview a local website handover check and confirm before running Parslet and TTK. |
| `solace --tui` | Open the optional Textual interface. It cannot be combined with scripted commands. `Ctrl+Q` exits the TUI. |
| `solace -c "/excel XLOOKUP"` | Run one command. Repeat `-c` (or `--command`) to run several, in order. |
| `solace --command-file commands.txt` | Run nonempty lines from a UTF-8 file. If combined with `-c`, the `-c` commands run first. |
| `solace --accept-defaults -c "/assist status"` | Use default responses in command scripts. Does not bypass a startup password. |

The startup mini-manual is hidden in command scripts. **Include
`--accept-defaults` for unattended use with supported noninteractive commands.**
Without it, scripted commands can still prompt. With it, confirmation-gated
file operations, Bash tasks, project execution and transcript import decline
rather than assuming consent. This is not a general read-only mode: commands
such as `/diary`, `/export`, Excel copy creation, explicit model calls and
`/toolkit run` can still perform their documented actions. Read a command file
before running it: non-command text is saved as a diary entry, not ignored as
a comment.

### Website handover check

Run `solace check-website "./client site"` and confirm at the prompt. Use the
exact folder, not a project name or archive. On confirmation, Parslet runs
Solace's bundled workflow with `--offline --no-cache`. TTK compares expected
environment setting names with the project's local configuration; the report
shows missing names, never values. The check does not modify the website,
start a server, use a model, or access your Solace journal. It will not run
without an interactive confirmation.

This requires trusted local installs of Parslet and TTK on PATH. Use Parslet
0.6.3 and a TTK build that includes
[site-env-check JSON mode](https://github.com/Kanegraffiti/Termux-toolkit/pull/21).
The TTK 1.0.0a1 wheel does not include that mode; Solace never installs or
upgrades it for you. Exit codes: 0 for all present or cancelled, 1 for missing
settings, and 2 when the check cannot run.

## Session and journal

| Command | What it does |
| --- | --- |
| `/help` | Show the core and extended command tables. |
| `/manual [on\|off\|status]` | Show the mini-manual or control whether it appears at startup. |
| `/end` | Close the CLI. Also accepts `/exit`, `end`, `exit` and `quit`. |
| `/diary [text]`, `/notes [text]`, `/todo [text]`, `/quote [text]` | Save a dated entry with optional tags. If you omit the text, the interactive CLI offers multiline input. A todo is a journal entry, not a scheduled reminder. |
| `/search <query>` | Find entries using text, tags and dates. |
| `/summarize [week\|month]` | Show an extractive recap for the selected period. |
| `/export [markdown\|pdf] [path]` | Write a readable, unencrypted export. Use a destination without spaces with this command. PDF on PyPI needs the `pdf` extra. |
| `/backup [--dry-run] [--force]` | Create a local encrypted journal archive. `--force` permits overwriting an existing target; dry-run takes precedence. |
| `/sync [local\|s3\|webdav] [--dry-run] [--force]` | Package and sync the encrypted journal to a configured backend. Also accepts `--backend=<name>`, `-n` (dry-run) and `-f` (force). |
| `/settings [subcommand]` | Show or change password, voice, tone, alias, fallback and backup/restore settings. See [all settings](settings.md). |
| `/listen` | Record speech input only if the optional speech-to-text engine is installed and enabled. |

Plain text and the `:diary`, `:notes`, `:todo` and `:quote` shortcuts work in the
CLI. Journal backups and readable exports are different: for restoring an
encrypted journal you need the [separately kept recovery config and password](../README.md#backup-and-sync).

## Assistant, reference and local writing

| Command | What it does |
| --- | --- |
| `/chat <message>` | Get a deterministic, offline response, optionally recalling relevant journal entries. It does not create a diary entry, but the local session log can retain a prompt excerpt. |
| `/assist <request>` | Prefer a deterministic local skill; consider a local-model fallback only under the configured routing policy. |
| `/assist skills` | See sample requests that use bundled offline skills. |
| `/assist status` | Show the fallback policy and model readiness. |
| `/assist ai <off\|ask\|auto>` | Save the fallback policy for `/assist` and `/excel`. Default `off`; `ask` requires interactive confirmation and `auto` may invoke the configured model without asking. This is not a global model switch. |
| `/qwen [prompt]` | Explicitly invoke an installed llama.cpp model with a prompt, or open its interactive CLI if no prompt is given. |
| `/qwen status` | Check the runtime and model paths without starting the model. |
| `/mimic <text>` | Generate a rule-based response using the local conversation guide. |
| `/grammar <text>` | Apply supported English grammar rules and explain edits. |
| `/grammar file <path>` | Write a corrected copy of a `.txt` or `.md` file. Quote a path with spaces. |
| `/teach <language> [text]` | Save a code example, tip or error for later lookup. |
| `/remember <language> <query>` | Retrieve matching examples you taught Solace. |
| `/code <language> <topic>` | Show snippets with syntax highlighting; Bash and Python also have bundled local recipes. |
| `/ask bash <topic>`, `/debug <error>`, `/explain [bash] <command>` | Explain supported Bash concepts, diagnose common errors or break down a command. These commands do not execute the command you paste. |
| `/train chat [file.txt]` | Review an exported conversation, choose one speaker and explicitly approve local encrypted storage. The imported dataset does not yet change replies. |
| `/train status` | List stored local conversation profiles without showing approved message text. |

For Python help, try `/assist python clean a CSV`, `/assist python read an xlsx`,
`/assist python preview file renames`, `/assist python write a unit test`, or
`/assist python run tasks in dependency order`. For import problems, try
`/assist python check pip environment`. The same examples work with
`/code python`. Solace explains the examples without running them or opening
your data. Explicit Python requests stay in the offline reference; an unsupported
question receives a coverage message, not a model answer.

For a small Python coding task, use `/assist python generate argparse` to get a
reviewable starter. `/assist python debug script.py` checks syntax and flags a
mutable default, but does not execute the script or test runtime behaviour.
`/assist python complete script.py` suggests a body for one supported empty
helper such as `normalise_status(value)`, `normalise_header(value)`, or
`is_blank(value)`. Start with a top-level function whose body is just `pass`.
Quote paths containing spaces. Debug and complete read one file up to 32 KiB
and never save changes.

Solace keeps these examples short: explicit inputs, one job at a time, no
silent edits, and a concrete check to try. Examples are original and informed by
the Python documentation for [argparse](https://docs.python.org/3/library/argparse.html),
[ASTs](https://docs.python.org/3/library/ast.html), and
[errors and exceptions](https://docs.python.org/3/tutorial/errors.html).
No language model is trained or invoked by these commands.

For a read-only lookup, try `/assist search my journal for Lagos` or
`/assist what did I write about WordPress?`. Solace searches for the topic,
not the whole sentence. Use `/assist show my weekly journal recap` or
`/assist show my monthly diary summary` to see recent extractive recaps.
These requests do not write journal entries or invoke a model.

[Model-free use](model-free-use.md) explains the fallback policy and why it
does not block explicit `/qwen` commands.

## Excel

Separate workbook arguments with a literal pipe (`|`) **inside** Solace.
When passing the entire command through `-c`, quote the entire command so your
shell does not interpret the pipe.

| Command | What it does |
| --- | --- |
| `/excel <question>`, `/excel formula <name>` | Use the bundled guides when they cover your question. An unsupported question uses local Qwen only if the `/assist ai` fallback policy allows it; the default is `off`. |
| `/excel functions [term]` | Search the local formula name index. |
| `/excel inspect <file>` | Report sheets, sizes, formulas, tables, charts and existing pivots. |
| `/excel set <file>` `\| <sheet> \| <cell> \| <formula>` | Write a formula to a new workbook copy. |
| `/excel make-chart <file>` `\| <sheet> \| <range> \| <type> [\| anchor]` | Create a bar, column, line or pie chart in a copy. Default anchor: `H2`. |
| `/excel summarize <file>` `\| <sheet> \| <group header> \| <value header> \| <operation>` | Create a grouped summary worksheet in a copy. Choose `sum`, `count` or `average`. Not a native Excel PivotTable. |

Solace uses `openpyxl` to read and write workbook files. It does not run Excel
to recalculate formulas. Review a copy in your spreadsheet application before
relying on it. See [Excel workflows](../README.md#excel-skill) for full examples,
including formula help and how to construct a native PivotTable in Excel.

## Files, project inspection and external commands

| Command | What it does |
| --- | --- |
| `/file <request>` | Find files, list large/recent files or request a move, copy, rename, folder creation, trash or restore. Mutations require confirmation and do not overwrite a destination. |
| `/file history`, `/file show trash`, `/file undo` | Show file operations, show recoverable trash or undo the latest supported mutation. |
| `/do inspect <project>`, `/do find <project>` | Inspect a folder or ZIP and suggest commands without executing project code. If a ZIP needs extraction, Solace asks before creating a new folder. |
| `/do run <project>` | Inspect, then show the command, working directory and risk. Each execution and any retry requires approval. Approve only trusted code; this is not a sandbox. |
| `/bash check <command-or-path>` | Validate Bash syntax and flag common risks without executing the command/script. A passing syntax check does not make a command safe. |
| `/bash do <task>` | Build a plan for a supported task and request approval before running the exact command. A task you approve may write files or use the network. |
| `/bash benchmark device` | Run the local, non-destructive device benchmark and save a report. See the [benchmark guide](bash_fluency_benchmark.md). |
| `/toolkit status`, `/toolkit list`, `/toolkit has <tool>` | Discover an installed Termux Toolkit on PATH. |
| `/toolkit man [category] [tool]` | Read Toolkit help via its public command interface. |
| `/toolkit run <tool> [args...]` | Invoke an installed tool via `ttk` with the supplied arguments. The invoked tool defines its own effects; Solace does not add a confirmation or sandbox. |

See [file safety and undo](../README.md#safe-file-manager) and the
[Termux Toolkit connection](termux_setup.md#optional-termux-toolkit-connection).
