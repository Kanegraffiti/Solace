# Your first Solace session

First [install Solace](../README.md#install-from-pypi) and run `solace` from
your terminal. On Android, use the [Termux installer](termux_setup.md).
Once you see the Solace prompt, you are **inside Solace**, not your shell.

## Capture a decision and find it again

Enter these lines one at a time:

```text
/notes Release checklist and rollback steps
/search rollback
/summarize week
```

When asked for a date, press Enter to use the current time. You can give the
note comma-separated tags or leave them blank. `/diary`, `/todo` and
`/quote` use the same entry flow. A todo is searchable in your journal, not a
scheduled notification. If you type without a slash, Solace treats the line
as a diary entry. If you run a capture command without text, the interactive
CLI offers a multiline prompt; a blank line ends it.

`/chat What did I decide about the release?` can bring up a relevant local
memory. It uses deterministic rules and keeps the current topic only for the
session. It does not add the question to your journal or check live facts such
as today's news. It can write a short excerpt to the
[local session log](overview.md#where-local-data-lives).

## Look things up without a model

```text
/assist status
/excel XLOOKUP
/code python read csv
/bash check echo "hello"
```

A missing model in assistant status is fine. `XLOOKUP` is covered by a local
guide. `/code python` shows an example rather than executing it, and
`/bash check` checks syntax without running the command. You can add your own
recipes with `/teach` and revisit them with `/remember`.

If the work must not use a language model, leave models unconfigured and read
[the model-free workflow and its limits](model-free-use.md). The assistant
policy alone does not control direct Excel or Qwen paths.

## Inspect a workbook, then work on a copy

With a workbook named `sales.xlsx` and a worksheet named `Sales`, try:

```text
/excel inspect sales.xlsx
/excel set sales.xlsx | Sales | E2 | SUM(B2:D2)
```

If several files match, pick the right one rather than guessing from the
name. The second command writes a new workbook, typically
`sales-formula.xlsx`. Open that copy in Excel or another spreadsheet
application to check the formula result; Solace writes the formula, but does
not calculate it. See the [Excel walkthroughs](../README.md#excel-skill) for
charts, grouped summaries and PivotTable guidance.

## Find a file or inspect a project

```text
/file find invoice
/file history
/do inspect "my project"
```

File history shows actions performed by Solace, not your full shell history.
`/do inspect` can detect a supported project and suggest next commands without
executing the project. If it finds a ZIP instead of a folder, it asks before
extracting. `/do run` and `/bash do` show a plan and wait for approval; only
approve commands and projects you trust. For renames, copies and changes you
might need to undo, read the [file manager guide](../README.md#safe-file-manager).

## Export or back up before moving devices

```text
/export markdown journal-export.md
/backup --dry-run
/settings info
```

The first command creates a **readable export**; protect it like a journal in
plain text. The second previews an **encrypted journal backup**. On a fresh
configuration, `sync.dry_run` also applies to real backup commands. Check
[settings](settings.md) and the [full recovery instructions](../README.md#backup-and-sync)
before switching that flag off, and keep the recovery configuration separate
from the archive.

## Run a short command from your shell

Type `/end` to leave Solace, then run:

```bash
solace --accept-defaults -c "/assist status" -c "/excel XLOOKUP"
```

That skips the startup mini-manual and runs two lookups. For import,
execution, command-file and confirmation behaviour, see the
[CLI reference](cli_reference.md). If you prefer the separate TUI, run
`solace --tui` and use `Ctrl+Q` to exit.
