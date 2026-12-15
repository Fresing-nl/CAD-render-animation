# 0750 – Study: a real AI on the app's tools, and the app as an MCP server (findings only)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0750-study-real-model-mcp` or the session's
**Started by:** lead, 16 Dec 2026 (owner 15 Dec 23:55) · **Model:** Opus · effort High
**Area:** findings only. Pushes to `main` touch only `tasks/0750-*.md`, `tasks/0750/`, `tasks/0750_page/` and this row, each `[skip ci]`.
**Not:** app code on `main`; a key in any file; a server reachable from outside the PC; copying another project's code.
**Waits for:** nothing (beside 0749: read its `tasks/0749/DESIGN.md` when it is there)

## Goal

Two answers: how well does a real model use our tools, and can the user's own AI app work Fresing Render safely through them – without the
user buying an API key.

## Background

- 0593 proved the tools with calls written by hand. Its task A0 (a real model) waits for an API key.
- MCP is the open standard by which AI apps use tools of other programs. Its specification changed much on 28 July 2026 (no sessions any more).
- Blender Lab publishes its own MCP server for Blender; it works through Blender's Python interface, so it would go round our checks.

## Do

1. **A real model without a key.** A subagent of this session is a real model. Give it only the tool list, the request and one command that calls
   a tool; not the repository, the expected answer or 0593's plans. 0593's 10 requests + 20 new (joints, cylinders, looks, shots, guide, refusals,
   a doubtful mechanism), on Opus, Sonnet and Haiku, 3 runs each. Right / wrong / refused / asked, number of calls, the kinds of mistakes; every result
   checked on the project and on a picture. Say plainly what this does not measure (tokens, cost, seconds of the real connection).
   **Step one: show that the subagent really is blind to the answers.** If it cannot be done, say so and stop part 1.
2. **Better tools from the mistakes:** one round of changes to names, texts and error answers, then the same test again.
3. **The MCP server, prototype:** a small local program with the same tools; the running app answers on this PC only, with a one-time code. A
   changing tool makes a **card in the app** and changes nothing until the user accepts. Client view: reading tools only. Test with the standard's
   own test client and one real AI client if the session has one. App closed, two apps open, app busy rendering, request cancelled: what happens?
4. **Read at the source, dated:** which AI apps can use a local server today and on which plans; the standard's current version and its Python
   library's licence and size; Blender Lab's server: what it can do, its warnings, its licence. Could a user connect it to Fresing Render, and does that get past the
   Client view lock? Say what we should do about it.
5. **A model on the owner's PC:** a kit he runs once on the RTX 3090 (≤ 10 click steps, or why it cannot be that short): 2 – 3 models, the same
   requests, right / wrong, seconds, graphics memory, and a render running beside it. Model licences read at the source. Invented models only.

## Report

In short · the score table per model, before and after part 2 · the MCP prototype with what was and was not tested · proposed tasks and what
changes in 0593's A0, A1, A4 · a company's "off" switch for each way · **Choices for the owner** (≤ 5, a ★ each) as
`tasks/0750_page/index.html` (one offline file, Copy bar, lists and tables as HTML, checked at 390 px).

## Done when

- [ ] part 1 scored or shown impossible; a change asked for through MCP appears as a card and nothing changes before Accept, proved by a test
- [ ] report, pick page, the owner's kit; this row "done – findings"; pushed `[skip ci]`

## Report (filled in by the chat that did the task)

_Not started._
