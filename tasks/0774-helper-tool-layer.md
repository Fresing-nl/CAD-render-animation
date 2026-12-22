# 0774 – The helper's tool layer (0593 A1 in 0749's shape, from 0750's tool list v2)

**Who:** worker · **Status:** done 21 Dec · **Branch:** `claude/focused-bardeen-et1uxq`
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

- [x] `core/helper_tools.py` with tool list v2 + 0749's tools, the gate, the proposal hand-over; no `bpy` import
- [x] the 30 recorded requests pass; a test per refusal (No AI, Text only + picture tool, Client view + changing tool)
- [x] `tasks/0774/TOOLS.md`
- [x] merged after a green run (lane run is enough – no app files change; say so); report below filled in, with the
      model and effort used and whether that was right

## Not in this task

Anything in `blender/`; the AI level's place in the project (0781); the review folder (0776); a conversation or cost
meter (that is the key way – parked).

---

## Report (filled in by the chat that did the task)

**Done 21 Dec 2026** (branch `claude/focused-bardeen-et1uxq` – the session's own branch; no version: nothing the owner
sees changes).

**What changed**
- `fresing_render/core/helper_tools.py` (new, no `bpy`, no network): **30 tools** – 12 reading (0593's six, 0749's
  `list_changes`, `list_notes`, `note`, `card_state`, and two picture tools `view_picture` / `film_still` that need
  "Text and pictures"), 1 test move (`set_joint`: measures and puts back, no record – 0749 §9), 17 changing (0750's
  v2 list + `propose_fix`, `answer_note`). Each has its description, a strict schema, its kind and level.
- **Study 0750's four fixes:** (1) `set_joint` gives ONE fix sentence per left-behind part by its kind – cylinder part
  → `add_cylinder` (and `add_parts_to_joint` refuses it), sub-assembly → its own joint with `rides_on`, other part →
  `add_parts_to_joint`; it also words `off_rail` ("left BOOM by 245 mm"). (2) `plus 'away:<part>'`; `'out'` without
  anything that holds the part is refused with a sentence that names `away:BOOM.PIN`, and with the boom's joint there
  it rides on it and says so. (3) `add_cylinder` proposes the stroke's end only where it is tighter than the user's
  stop and says which it kept (-2 … 37° + stroke -1.5 … 37.6° → -1.5 … 37°). (4) "X.ASM sits on Y.ASM, which no joint
  moves yet" as a note on the card.
- **Hand-over:** a changing tool ends in `ProposalSink.propose(run, [proposal…])` and answers `{"card", "state":
  "waiting for the user"}`; a proposal holds exactly `title / thing / field / value / why` (values in the app's units,
  a make = a dict with `"make"`). `MemorySink` is the tests' sink; 0780 plugs in the real one. `Run` carries `helper`
  (`mcp:<client>` …) and the level.
- **Gate:** `allowed(tool, ai_level, client_view)` – No AI refuses every call with one sentence; Text only refuses the
  picture tools; the Client view gets the reading tools only (no test move either). `offered()` = what an AI app is
  listed. `NEVER` / `refusal_for`: a call to a tool that does not exist gets the refusal list's sentence (delete, save,
  send / upload, open, scripts, settings / lock, starting a render). Run levels "Every step" / "Stops when in doubt" and
  `waits()` = 0749 §3 A6 as data.
- `tests/test_helper_tools.py` (70 tests, 0.2 s), `tests/helper_fake.py` (a fake project of the test crane and gantry –
  their part trees from the import –, applying accepted proposals), `tests/data/helper/` (the parts, `asks.json`);
  `tasks/0774/TOOLS.md` (one line per tool; a test keeps it complete); one row in `tools/colour_inventory.py` (the
  example `#13447C` in `set_look`'s text).

**Not recorded – reconstructed (say this to the lead).** The brief asked for the recorded tool calls of 0750's runs.
They do not exist: the study wrote them to `<out>/<run>.calls.jsonl` on its own machine and committed only one row per
run (`tasks/0750/runs.md`: verdict, what the project held, the number of calls) – not on its branch, not in its history.
`asks.json` therefore holds **reconstructed** conversations, each following the run named in `recorded_from` (Opus,
tools v2, right, unless said) with only the calls that matter, and where that run hit a trap, the failing call and the
fixed one (11: the user's stops kept; 12: `out` refused, `away:BOOM.PIN`; 14: the step to 80° refused at 37.6°).
They test the tool layer against what the models did, not the models' exact words; a real recording waits for 0781's
link (it can log `tools/call`).

**Tested:** `pytest tests/test_helper_tools.py` 70 passed on the 4-core web machine; the colour inventory and the
precheck locally; the whole suite locally before merging (below); GitHub: lane run of the branch.

**Model · effort:** Opus · Medium – right: one new pure module along a worked-out design; no going in circles.
Subagents: none (no Windows code, no saved data; the second AI's review after the merge is the independent check).

**Open for 0780 / 0781:** the real `Project` (`try_joint` with a left-behind rule relative to the move and `off_rail`
from the rail; `cylinder_stroke`; the guide / function / PC-check readers), the real sink (cards in the review list),
the 60-s wait at the link, and logging real calls to replace the reconstructed ones.

**Runs:** 2 lane runs, both green (50885121140 the code, 50887742708 after the land step's merge of `main`); no
`[full run]` (no app file changes – only a new `core/` module, its tests and a colour-inventory row). Merged to `main`
21 Dec at 0bb77e5cb (fast-forward, no version: a no-version claim); `main`'s full run 50889928246 green (161 jobs, 14.2 min).
