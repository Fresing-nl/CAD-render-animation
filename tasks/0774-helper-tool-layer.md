# 0774 – The helper's tool layer (0593 A1 in 0749's shape, from 0750's tool list v2)

**Who:** worker · **Status:** open – can start · **Branch:** `task/0774-helper-tool-layer`
**Started by:** lead, 21 Dec 2026 (owner's AI and review picks, `tasks/ai_review_picks/PICKS.md`: 1, 2, 7, 8)
· **Model:** Opus · effort Medium
**Area:** new `core/helper_tools.py`, new `tests/test_helper_tools.py`, new `tests/data/helper/` (the requests and the
recorded model calls). **No Blender code, no UI, no saved project data, no network.**
**Not:** the tools in Blender (0780), the review folder and ids (0776), the link for an AI app (0781 / 0782), an API key
(parked by the owner), an Ask box (not now – pick 8).
**Independent check:** the second AI's review after the merge (`AGENTS.md`). No Claude breaker subagent.

## Goal

One list of checked actions that the user's AI app (through MCP), later a key, and the app's own buttons can all use:
each tool has a schema, plain-word answers, a refusal list, and a changing tool hands over **proposed records** – it
never changes the project itself. Pure Python, tested without Blender and without a model.

## Background (read only these)

- `tasks/0750-study-real-model-mcp.md` sections 3 and 7 ("What changes in 0593's A1"); the prototype on the branch
  `claude/cool-babbage-gdty3m`: `tasks/0750/proto/tools_v2.py` (start from it), `asks.py` (the 30 requests with their
  checks), `gate.py`. `git fetch --depth=1 origin claude/cool-babbage-gdty3m` and read them with `git show`.
- `tasks/0749/DESIGN.md` sections 3 (the record), 9 and 12 (what a tool call hands over; version 3).
- `tasks/0593-study-ai-helper.md` "Proposed tasks" A1 and the refusal list; `tasks/0593/proto/tools.py`.
- The owner's picks: the AI app through MCP first (1); a project's AI level No AI / Text only / Text and pictures (2);
  two run levels "Every step" and "Stops when in doubt" (7); answers in the AI app, changes as cards (8); Fresing is the
  only user for now.

## Do

1. **Tool list v2** as `core/helper_tools.py`: each tool's name, description, input schema, whether it reads or changes,
   and which AI level it needs (reading text = Text only; anything that returns a picture = Text and pictures). Add
   0750's four fixes: a fix sentence per kind of part, `away:<part>`, `add_cylinder` keeps the tighter limit,
   "X.ASM sits on Y.ASM".
2. **0749's tools added:** reading `list_changes(state)`, `list_notes(state)`, `note(id)`, `card_state(card)` (pick 5);
   changing `propose_fix(note, records)`, `answer_note(...)` (a model may only propose an answer).
3. **A changing tool ends in `propose(run, [proposal, …])`** and returns `{"card": …, "state": "waiting for the user"}`.
   A proposal holds only what §9 names: `title` (plain words, with the unit), `thing` (by name), `field`, `value`,
   `why`. The app fills `before`, `parts`, `checks`, ids later (0776 / 0780). Define the hand-over as a small interface
   (`ProposalSink`) with an in-memory sink for the tests – 0780 plugs in the real one.
4. **The gate** as pure functions: `allowed(tool, ai_level, client_view)` – No AI refuses every call with one plain
   sentence; Text only refuses picture tools; the Client view gets the reading tools only. Run levels "Every step" /
   "Stops when in doubt" as data the card uses (what "in doubt" means: §3 A6 of the design).
5. **The test set:** the 30 requests of `asks.py` with **recorded tool calls of the real models** from 0750's runs as
   the answers (no model in the tests); each must give the expected proposals or the expected refusal.
6. A short `tasks/0774/TOOLS.md`: every tool in one line (what it does, reads / changes, level) – 0780 and 0781 read it.

## Done when

- [ ] `core/helper_tools.py` with tool list v2 + 0749's tools, the gate, the proposal hand-over; no `bpy` import
- [ ] the 30 recorded requests pass; a test per refusal (No AI, Text only + picture tool, Client view + changing tool)
- [ ] `tasks/0774/TOOLS.md`
- [ ] merged after a green run (lane run is enough – no app files change; say so); report below filled in, with the
      model and effort used and whether that was right

## Not in this task

Anything in `blender/`; the AI level's place in the project (0781); the review folder (0776); a conversation or cost
meter (that is the key way – parked).

---

## Report (filled in by the chat that did the task)
