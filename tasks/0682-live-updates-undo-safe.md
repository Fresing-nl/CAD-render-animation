# 0682 – Live hose and cable updates are undo-safe (crash C3, C4's mesh swap)

**Who:** worker · **Status:** done (0.2.527) · **Branch:** `claude/cad-render-task-0682-hv7429`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `blender/flex.py` (`_write_shapes`, `_live`, `_follow`, `_on_depsgraph`), `blender/paths.py` (the same four functions only – 0687, 0715 and 0350e own other functions of `paths.py`), real-app tests from 0670's repros
**Not:** `ops_route.py` (0681), the crane set-up operators (0683)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0670-crash-hunt-undo.md` – C3, C4 (the `paths._write_shapes` part)

## The owner's picks

- 0670 choice 1 ★: every button that changes the project gets an undo step (the rule test is 0722)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. The live update never swaps a mesh without an undo step: resize / rewrite the shapes mesh in place (foreach_set on the same datablock), or push a step; skip the live update while an undo loads (`undo_pre` / `undo_post` flag).
4. "ID user decrement error" / "Mesh … is outside of main database" (C3's second run) gone: test it.
5. Real-app tests: `tasks/0670/repro/hose_route_undo.json` and the crane-save cases of `rotary_crane_setup_undo.json` (the cable half), 3 / 3 each without a crash.

## Done when

- C3's and C4's repros 3 / 3 without a crash; a hose and a cable still follow their ends live (existing tests green)
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0682.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

*14 Dec 2026, Claude Code on the web (4-core machine). Version: **0.2.527** (released, offered to the apps).*

**In short:** both crashes are gone. Shape the route + two clicks + Ctrl+Z crashed the app **3 / 3** on today's `main`
(0.2.526) and the crane set-up's Save + Ctrl+Z **3 / 3** (2 hangs, 1 crash); with the fix **0 / 3** each (0670's own
repro files, real app on Linux). Hoses, drag chains, cables and drums still follow their ends live.

**Cause (read from the crash's Python backtrace: `flex.py _write_shapes` reading `sh.data`, as 0670 said):** the live
update runs in a depsgraph handler – after the last undo step. When the number of points changed (a Build, Stop, a via
point, a crane Save that takes the keys off) `_write_shapes` gave the shapes object a NEW mesh and removed the old one.
Ctrl+Z then kept the shapes object as it was in memory (it did not change between the two stored steps), pointing at the
new mesh, which the undo freed – the next read stopped Blender.

**What changed**
- `flex.fit_points(me, n, attrs, edges)`: a shapes mesh gets its points / edges / attributes **in place** (same datablock,
  `clear_geometry` + `vertices.add`). Used by `flex._write_shapes`, `paths._write_shapes` and – the same swap in the same
  live update – `spool._write_window` (the wound rope's window; no fix-wave task owns that function, 0350e owns spool's
  `upgrade` only).
- `undo_pre` / `redo_pre` set `flex.undoing()`; `flex._follow` and `paths._follow` write nothing while it is on;
  `undo_post` / `redo_post` (either module's), `load_post` or the first timer step after the undo end it.
- A live update that must MAKE a datablock (a shapes object that was not there, a node tree or made link from `_sync` –
  counted by `bpy.data` sizes) pushes an undo step "Hoses and cables" right after it (a timer; never while an undo loads).
  Not seen in the repros; a guard.
- Nothing the owner sees changed but the crash: no tooltip, guide, function, PC-check line or tour stop. `changes/0682.md`
  says the fix (a version, so the fix reaches the apps).
- CLAUDE.md §8: one line on live updates and undo.

**Tests**
- `tests/test_live_undo_0682.py`: 10 tests (in-place helper; hose and cable shapes mesh kept through a size change, a
  Build and Stop; no write while undo loads, written again after; the "made" step; the spool window). **All 10 fail on
  `main`'s code**, pass with the fix (17 s).
- `tools/ui_test_live_undo.py` (real app, key `liveundo`, 21 checks, 1.6 min): makes the two Learning hub projects with the
  app's builder, runs 0670's C3 sequence and the crane-save sequence 3 times each with real Ctrl+Z / Ctrl+Shift+Z keys,
  checks every object's data / parent / material / node tree is a datablock of the project, and that a hose still follows
  live. **On `main`'s code: Blender aborts (exit 134) in round 1**; with the fix 21 / 21.
- 0670's harness (`tasks/0670/hunt_run.py`): `hose_route_undo.json` cases A ×3: crash 3 / 3 → ok 3 / 3;
  `rotary_crane_setup_undo.json` crane-save ×3: hang, hang, crash → ok 3 / 3. No "outside of main database" or "ID user
  decrement" line in the logs after the fix (C3's second run's messages).
- Existing: `test_flex.py`, `test_flex_independent.py`, `test_spool.py`, `test_paths_moving.py`, `test_paths_model.py` – 338
  passed locally.

**Runs:** 3. One `[full run]` (49299249720): green after one "Re-run failed jobs" – the only red piece was the Blender switch's pill check (`ui_test_blender_switch`, task 0647, a known flaky check, no file of this task). The landing run (49302679185, docs mode: `main` had brought documents only) green; the fast-forward's reuse run published 0.2.527.

**Open points**
- C4's other half (`crane_save` is `{"REGISTER"}` while it clears the animation's keys) is 0683's; with this fix alone the
  crane-save repro no longer crashes, but the keys taken off are still not one undo step until 0683.
- The route modal's own changes between clicks (0565's rule) are 0681's (`ops_route.py`).
- Other live writers that swap a datablock were not in this brief: `paths_riders` makes its run mesh at set-up only (not
  live); `flex._made_link` makes a new link mesh when a chain's sizes change (a setting, inside its undo step).
- No subagents were used (a two-file change; the real-app repro was the independent check).
