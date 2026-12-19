# Solace documentation

Solace is an offline-first terminal workspace for journaling, coding references, spreadsheets and files. The command is `solace`; the Python package is [`kanegraffiti-solace`](https://pypi.org/project/kanegraffiti-solace/).

## Start here

| I want to… | Read |
| --- | --- |
| Install Solace, choose the right installer and update it | [Installation and updates](../README.md#install-from-pypi), [Linux setup](linux_setup.md), [Termux setup and repairs](termux_setup.md), [offline kits](offline-install.md) |
| Learn the basics by doing a few real tasks | [First session](user_guide.md) |
| Look up a command and see what it reads, writes or runs | [CLI reference](cli_reference.md) |
| Use Solace without a model or understand what stays on the device | [Model-free use](model-free-use.md), [local data and privacy](overview.md#where-local-data-lives) |
| Change preferences, back up a journal or restore it onto another device | [Settings](settings.md), [journal backup and recovery](../README.md#backup-and-sync) |
| Work with spreadsheets or files | [Excel workflows](../README.md#excel-skill), [file manager](../README.md#safe-file-manager) |
| Connect Termux Toolkit or run a private device benchmark | [Toolkit bridge](termux_setup.md#optional-termux-toolkit-connection), [benchmark guide](bash_fluency_benchmark.md) |
| Set up an optional local model or import a consented transcript | [Local Qwen setup](../README.md#local-qwen-on-termux), [local conversation training](voice_training.md) |
| Develop, test or publish Solace | [Developer guide](developer_guide.md), [PyPI release checklist](pypi-release.md), [optional local web app](../web/README.md) |

The examples distinguish commands typed into your shell (such as `solace update`) from slash commands typed **inside** Solace (such as `/help`). The Rich CLI is the reference interface. The Textual TUI and the checkout's optional web app do not imply that every CLI feature is available in those interfaces.
