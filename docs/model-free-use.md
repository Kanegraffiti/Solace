# Solace without a language model

Solace's journal, search, spreadsheet tooling and supported grammar and coding
lookups use local operations and bundled rules. Those workflows can run without
installing or invoking an LLM. The assistant router uses its built-in skills
first, and its language model fallback is off by default.

That setting is not an organisation-wide restriction. Today's general edition
also has an explicit `/qwen` command, optional network sync, and actions where a
user can launch other tools. A local model is still an LLM. An offline install
also does not make every command offline. Do not describe the general edition
as a compliance guarantee or use it to reinterpret a client's policy.

For a client who expressly approves deterministic tools but prohibits LLM use,
the proposed distribution is a separately tested build with no model runner,
model download or hosted AI path. Network sync and external process execution
should be excluded from that build unless and until separately approved.
Provide the client with the actual feature list and get written approval for
the permitted workflow before using it with client data.
