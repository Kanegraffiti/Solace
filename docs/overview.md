# How Solace fits together

Solace's supported entry point opens a Rich terminal CLI. Its main workflows
are local: journal capture, search, recaps, taught code snippets, rule-based
chat and grammar, Excel tools and the file manager. Start with the
[user guide](user_guide.md), or use the [CLI reference](cli_reference.md) as a
lookup table.

Solace also offers a Textual TUI and a separate, optional FastAPI and React
web app from the repository. These are not required to use the terminal
tools. The web app is intended for local use, not for publishing directly
onto an untrusted network.

## Optional services are separate

- **A model is optional.** If you separately provision llama.cpp and a compatible
  GGUF, Solace can run that model on device. This is different from deterministic
  lookups and still counts as LLM use. See [model-free use](model-free-use.md).
- **Network features are explicit.** Installing, updating, and fetching a model
  require network access unless you already have the needed files. S3 and WebDAV
  need configuration. Toolkit tools and approved shell/project commands can
  also access the network, depending on what you run.
- **Voice is optional.** Text-to-speech and speech-to-text require additional
  dependencies and are disabled in a fresh configuration. A
  [conversation dataset](voice_training.md) is an import feature, not microphone
  input or training a model.

## Where local data lives

Default paths on Linux/Termux are below. Check `/settings info` if you've
changed the storage locations.

| Location | What it can contain |
| --- | --- |
| `~/.solaceconfig.json` | Storage paths, recovery key material, preferences and possibly sync credentials. Keep private. |
| `~/.solace/journal/entries.json` | Journal records. Entry bodies are encrypted by default, but that is not encryption for the whole data directory. |
| `~/.solace/session.log` | Plaintext command activity, including excerpts of certain journal entries or prompts, and mimic text. Treat the log as sensitive even when the journal is encrypted. |
| `~/.solace/training/` | Taught snippets, explicit Bash mappings and any separately approved conversation profiles. Not all training metadata is encrypted. |
| `~/.solace/conversation/` | Local data for rule-based mimic replies. |
| `~/.solace/file-history.jsonl` and `~/.solace/trash/` | Paths and actions used for file recovery, and recoverable copies of files you trashed through Solace. |

Solace does not import your normal shell history. A command that creates a
readable export or workbook copy leaves that output as a normal local file.
Do not share a full Solace directory, configuration, or diagnostic log without
reviewing it. A current [journal archive](../README.md#backup-and-sync) is not
a full backup of these files or of your settings.
