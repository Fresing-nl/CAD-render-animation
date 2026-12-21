# 0776 – Review RV0: ids that last and the review folder

**Who:** worker · **Status:** done (21 Dec 2026, 0.2.606) · **Branch:** `claude/stoic-meitner-cudoia`
**Started by:** lead, 21 Dec 2026 (study 0749's RV0; owner's picks 13, 14 – review in the main window, motions first)
· **Model:** Opus · effort High (touches what a saved project holds and the model update)
**Area:** new `core/review_things.py`, `core/review_store.py`, `blender/review_things.py`, their tests; edits:
`joints.py` / `cylinders.py` (their descriptions carry the id), the paste, the model update's carry-over,
`tests/data/compat/fields.json` (new kinds), the travel check's row. **One stamp `fr_review` in the project; the rest
lives beside it in `<project>_review/`.**
**Not:** the try (0777), the checks (0778), any UI (0779), notes on the film (RV4), the change list (RV7).
**Independent check:** a **Claude breaker subagent** (it touches saved projects and the model update – CLAUDE.md §2
"Saving usage") plus the second AI's review after the merge.

## Goal

Every joint, cylinder, mechanism, lead motion (and its rows), camera and part gets an id that survives a rename, a model
update, a copy and an undo, and a review folder beside the project holds records, marks and notes – the base every
later review and AI task writes to.

## Background (read only these)

- `tasks/0749/DESIGN.md` sections 2, 3, 8 and their version 2 / version 3 changes (sections 11, 12), and the repair
  round at the end.
- The prototype on the branch `claude/confident-mccarthy-3m80u6`: `tasks/0749/proto/review/things.py`, `store.py`,
  `things_bpy.py`, `tests/test_things.py`, `tests/test_break.py` – start from them.
- `tasks/0749-study-review-mode.md` table "found by the independent tester" (the rename / model-update cases).
- CLAUDE.md section 6 (backward compatibility, `fields.json` kinds).

## Do

1. **Ids:** late ids (a name is enough to show, never to write – v3); the model update carries a joint's, cylinder's,
   mechanism's and lead motion's id; a cylinder keeps its own when the app rebuilds it; a lead motion's rows get one; a
   pasted label and a duplicated camera get a new one; a part link by id + CAD place.
2. **The folder** `<project>_review/` as in §8: `project.json`, one append-only `.frreview` file per writer, `in/`,
   `pictures/`; whole lines only on read; the fold of all files by counter, time, writer. The record line shape of §3
   (v3) – `core/review_store.py` owns it; 0774's proposals become records here (0780 connects them).
3. **What a customer never gets:** the travel check lists the folder when it lies inside something that is sent; the
   Client view reads nothing from it yet.
4. **Old projects** open unchanged and get ids at first save; `fields.json` kinds for the new saved fields.
5. Tests from the prototype plus the breaker's cases (renames into each other's names + model update; a copy; undo).

## Done when

- [x] ids survive rename, model update, copy, undo – tests for each, on the crane, gantry and stress model
- [x] the folder: written, read, folded; two writers on one folder never overwrite each other
- [x] old projects open the same; compatibility tests green; `fields.json` kinds
- [x] the breaker subagent's findings fixed or listed; merged after a green full run; report below filled in (model
      and effort used and whether that was right)

## Not in this task

UI of any kind; `handlers.py`, `animation.py`, `render.py`, `queue.py` (0777).

---

## Report (filled in by the chat that did the task)

**What changed.** New `core/review_things.py` (links, the L1–L3 rules, `resolve` / `resolve_part`, copies by
`unique`), `core/review_store.py` (the folder of DESIGN §8, the record line of §3 v3, `plain` refusals, `Store`:
`make` / `append` / `read` / fold) and `blender/review_things.py` (where each kind keeps its id, `link_to`, `resolve`,
`confirm`, ids at save in `save_pre`, undo put-back, `scene_copies`, the folder beside the project, its stamp
`fr_review`, the travel-check row). Edits: `joints.to_specs` / `cylinders.to_spec` / `linkages.to_spec` carry `"id"`
and their `rebuild_from_specs` (and `cylinders.rebuild`, `ops_cylinders.repin`) put it back when free;
`reimport._carry_over` carries a part's late id; `copy.py` and `same_setup.py` strip ids (a paste / "Use this set-up
on" gets its own); `lead_motions.set_rows` keeps a row's id by its joint; `travel_check` lists the review folder
("info") for a project copy. Saved keys `fr_id` (more files), `fr_review` marked `derived` with a why.

**How ids live.** Given late: by a link, or at a save (joints, cylinders, mechanisms, lead motions + rows, cameras);
a project that may not be written (newer app, read-only) never gets one. Undo: an id written outside an undo step is
put back after Ctrl+Z / redo – objects by `session_uid`, list items by their content as it was just before the undo
(a rename or an edit undone keeps the id), else as when the id was written; never where another thing holds it.
Copies: of two objects the one made first keeps it; of two list items the one it was written on (same content), else
the earlier – while finding a link, two list items with one id say "cannot tell". Joints keep task 0422's
`fr_joint_id` (their hand keys' id); a Full Copy scene's joints share theirs (not changed – it would detach the
copy's hand keys).

**Tested** (web machine, 4 cores): `test_review_core.py` 32, `test_review_things.py` 11 (crane, mechanisms, gantry:
renames into each other's names + model update to rev A and B, cylinder rebuilt, paste, camera / part duplicate,
undo with and without the handler, name-only links never written, read-only project, the folder + travel check),
`test_review_things_stress.py` 1 (small stress model, 1,752 parts: 251 part links found by id after the update to
rev B), `test_review_break.py` 44 (the breaker's). Existing: model update, copy, same set-up, cylinders, mechanisms,
hand keys, lead motions, compat (4 files), travel check, split bodies – 302 + 215 passed. **Measured on the full
stress model** (11,540 parts, bpy module): ids at save 0.025 s, 200 links 0.007 s, 200 resolves 0.06 s, all 200 found
by id after the model update to rev B (update 74.5 s, not changed by this task).

**Breaker subagent** (Claude, general-purpose, own worktree, given the code only): 44 attacks, 17 faults (19 cases).
All fixed in this task, its tests kept as plain tests: undo by name + place (gave a removed thing a new thing's id;
lost the id past a rename), a row copied whole and moved above took the id, Full Copy scenes shared ids, `confirm`
replaced a thing's own id, a half last line swallowed the next line, two writers making the folder at once,
`project.json` / `in` not normal → crash, huge numbers / NaN counts → crash, `needs` as one text split into letters,
two keys folded into one, rows set again and New pins lost their ids, a split part said "no longer in the model".
Held: 3 processes × 300 lines whole, 18 kinds of foreign lines, 12 look-alike file names, links into other folders,
renames + model update on crane / mechanisms / gantry. Not tried: Blender's timer autosave, Windows disks (case
folding, SMB append), two real app instances, `in/` and `pictures/` writing (RV4 / RV5), the 100k model, the real
app's Ctrl+Z.

**Open.** Joints of a Full Copy scene share ids (above). `link_to` on a part that already holds an id walks every
part once (fine at 11k: links 0.007 s for 200 new ones; a later list of many marks should pass a `Look`). Timer
autosave may not run `save_pre` (ids then at the next save).

**Runs:** one `[full run]` (50829146468) green at the first try. Catch-up after the land (50832377576): real-app
`welds` ("Cancel stops the picker") once and `switch` ("the pill is drawn", 21/23) three times red – both known flaky
pieces, `switch` 23/23 locally alone and in its piece's order (paths, switch); "re-run failed jobs" green on the 4th
attempt. `main` (50839487675): "Offer the release to the apps" red once (latest/download still 0.2.605 for a moment),
one re-run green; release v0.2.606 offered. Subagent: one breaker (above); its tests kept, nothing re-done after the
merge.

**Model and effort:** Opus · High – right: the undo / copy rules needed design, and the breaker's faults were real.

