# Developer Guide

This document outlines the current project structure and suggests starting points for contributors.

## Repository layout

```
README.md
solace/entry.py                      # PyPI console and python -m solace entry point
solace/launcher.py                   # Git launcher and extended Rich commands
solace/cli.py                        # core command handlers and CLI/TUI dispatch
solace/journal.py                           # journal storage helpers
solace/mimic.py                             # rule-based conversational replies
solace/trainer.py                           # training snippet manager
solace/
  configuration.py                   # config handling + storage path helpers
  memory.py                          # fuzzy search across entries
  logic/
    bash_intel.py                    # deterministic Bash lookup/explain/safety/error engine
    ...
  knowledge/
    programming/
      bash/
        README.md                    # Bash knowledge schema
        commands.json
        flags.json
        patterns.json
        scripts.json
        topics.json
        safety.json
        errors.json
```

Solace persists user data outside the repository in `~/.solace/` and keeps configuration in `~/.solaceconfig.json`. These paths are created on first run or by the installer.

## Running the app during development

From the source checkout on Linux or macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[pdf]' -r requirements-dev.txt
python -m solace --accept-defaults -c "/assist status" -c "/excel XLOOKUP"
python -m pytest -q
```

Use `python solace/launcher.py` if you are testing the checkout launch path
specifically. Use `/help` for the complete in-app list. The editable-package
installation is for development; `solace update` refuses to replace it from
PyPI. Use Git to update your checkout and keep separate test data when
experimenting. Termux uses [its own setup](termux_setup.md) for native
dependencies.

The package's core requirements are in `pyproject.toml`. The broader
`requirements.txt` and `requirements-extra.txt` are for checkout features such
as the optional web/audio stack, not requirements for starting the PyPI CLI.

## Bash intelligence architecture

`solace.logic.bash_intel` is the central module for Bash-specific deterministic behavior:

- language detection (`is_bash_query`) with CLI-native keyword signals
- intent lookup (`lookup_bash`) from `patterns.json`
- reusable script retrieval from `scripts.json`
- command safety classification (`classify_safety`) via `safety.json`
- command parser for `/explain` (`explain_command`) using `commands.json` + `flags.json`
- concept help for `/ask bash ...` (`explain_topic`) from `topics.json`
- error assistance for `/debug` (`debug_bash_error`) from `errors.json`
- user-approved local memory in `~/.solace/training/bash_history.json`

This design intentionally avoids network calls and heavyweight dependencies, and is friendly to low-resource environments (including Termux/Android).

## Extending Solace

Core commands are registered in the `COMMANDS` mapping in `solace/cli.py`. Extended CLI commands are registered in `solace/launcher.py`. Each command handler receives the raw argument string and can call into helper modules (journal, trainer, mimic, bash_intel, etc.). Keep handlers focused on user interaction and move reusable logic into dedicated modules so they can be tested independently.

When adding new storage requirements, update `solace.configuration.DEFAULT_CONFIG` so directories are created automatically and the config file documents their purpose.

Voice functionality relies on optional dependencies (`pyttsx3`, `speechrecognition`, `sounddevice`). Ensure new features degrade gracefully when these packages are missing.

## Testing considerations

Run tests with:

```bash
pytest
```

Bash behavior is validated in `tests/test_bash_intel.py` and command integration checks in `tests/test_cli_bash_commands.py`.
