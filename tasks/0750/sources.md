# Study 0750 – sources read (dated)

All read on 16 Dec 2026 unless said otherwise. "Read at the source" = the project's own repository or the maker's page.

## MCP, the standard
- Specification repository `modelcontextprotocol/modelcontextprotocol`, cloned at commit 583690ba (14 Dec 2026).
  Newest version **2026-07-28**: stateless – no `initialize` handshake, no sessions (`Mcp-Session-Id` gone),
  `server/discover` required, results carry `resultType`, a server that needs the user's input mid-call answers
  `InputRequiredResult` (MRTR) instead of calling the client; Roots, Sampling and Logging deprecated. stdio transport =
  one JSON-RPC message per line. Tool annotations `readOnlyHint` / `destructiveHint` are hints only ("untrusted unless
  from a trusted server").
- Python library **`mcp` 2.3.0** (PyPI, 2 Oct 2026), licence **MIT**, Python ≥ 3.10. For Windows + Python 3.13 it
  pulls 28 wheels, **8.5 MB** (pydantic, starlette, uvicorn, httpx, jsonschema, pyjwt[crypto], …). The prototype of
  this study does not use it: stdio + JSON-RPC is ~150 lines of the standard library.

## AI apps that can use a server on the user's PC
- **Claude Desktop** – page "Add a connector that isn't in the directory", claude.com/docs/connectors/custom/add-unlisted,
  last modified 12 Dec 2026: a local server is a **desktop extension** (`.mcpb` file, "MCP Bundles"), installed in the
  desktop app signed in to claude.ai (Settings > Desktop app > Extensions > drag the file in). Connectors by URL work on
  Free (one), Pro, Max, Ultra, Team, Enterprise, but Claude reaches a URL **from Anthropic's servers over the internet**
  – not a server on the PC. "Your organization can turn extensions off or limit which ones you can install"; Team /
  Enterprise owners keep an allow-list. The page names no plan limit for desktop extensions.
  "A desktop extension runs locally with your user permissions … Administrators can revoke it."

## Blender Lab's MCP server
- `projects.blender.org/lab/blender_mcp`, cloned at commit dbbf836a (29 Sep 2026); server package 1.0.2, add-on 1.0.0,
  Blender ≥ 5.1, **GPL-3.0-or-later**. Two parts: an add-on inside Blender listening on a TCP socket
  (default `localhost:9876`, **no code, no password**) and a `blender-mcp` program the AI app starts (stdio).
- 29 tools: `execute_blender_code` (any Python in the running Blender) and `…_for_cli` (in a background Blender),
  file summaries, object summaries, API and manual search, screenshots, jump to a tab / object, renders to a path.
- Its "sandbox" (`weak_sandbox.py`) says of itself: "this isn't really a sandbox, more guidance … If the LLM (or its
  user) is motivated these can be worked around." It blocks `sys.exit` and three operators (quit, factory settings).
- Local models: `readme_local_llm.rst` – llama.cpp (build 8218 or newer) + its own text chat client; example model a
  Qwen3.5-35B-A3B GGUF.
- blender.org/lab/mcp-server/ could not be read from here (a browser check page).

## The owner's PC kit: Ollama and the three open models (read 16 Dec 2026)
- **Ollama** (github.com/ollama/ollama, raw `LICENSE` read 16 Dec 2026): **MIT**. Windows installer per user, no admin
  rights; local API on `127.0.0.1:11434` (`/api/chat` with `tools`, `/api/version`, `keep_alive` 0 unloads a model).
- Model pages on ollama.com (tag pages read 16 Dec 2026; registry.ollama.ai itself is not reachable from here):
  `qwen3.8:27b` 19 GB, `gpt-oss:20b` 14 GB, `mistral-small3.2:24b` 15 GB – all three tags exist and are marked "tools".
- Licences at the source (huggingface.co model cards, read 16 Dec 2026): Qwen3.8-27B **Apache-2.0**; gpt-oss-20b
  **Apache-2.0**; Mistral-Small-3.2-24B-Instruct **Apache-2.0**. The kit downloads them on the owner's PC; nothing of
  them is in this repository.
- Expectation, not measured: a 24 GB RTX 3090 holds one of them at a time with a 16k context (14–19 GB of weights
  plus the context); a GPU render beside it shares the remaining 5–10 GB – the kit measures exactly that.
