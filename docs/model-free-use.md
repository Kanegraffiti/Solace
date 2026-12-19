# Solace without a language model

Solace's journal, search, bundled code and grammar help, and workbook/file
operations can run without installing or calling an LLM. This is a way to use
the current edition, not a separate security or compliance edition.

1. Use the standard installer or an [offline kit](offline-install.md) without
   the optional Qwen setup. Leave llama.cpp and a model unconfigured so that
   Solace cannot discover a runnable model via its default paths or its
   `SOLACE_LLAMA_*` / `SOLACE_QWEN_*` environment variables.
2. Check `/assist status` and use `/assist ai off` to disable that command's
   model fallback. `/qwen status` checks runtime availability without running
   a prompt.
3. Stick to the local workflows documented in the
   [command reference](cli_reference.md). For work that must stay on the
   device, keep network sync disabled and avoid running external commands or
   toolkits that can reach the network. Review where exports and logs are kept.

**`/assist ai off` is not an application-wide restriction.** It controls the
fallback within the assistant router. Direct `/qwen` intentionally starts a
configured model. Unsupported Excel questions can also call a configured
local model, even with that policy off. Use covered Excel recipes or leave
the model unavailable. A locally running LLM is still an LLM; offline does
not mean model-free.

Before working with a client's data, show them the actual workflow, relevant
commands, what is written to disk and what optional capabilities are
available. Get written approval for the tools you plan to use. If a client
requires a build that cannot invoke a model or network service at all, **the
current general-purpose edition does not provide that guarantee**.
