# 0702 – Sea: type change in place, fresh foam, far camera, a new project's sea type, the fine-sea job

**Who:** worker · **Status:** open – can start · **Branch:** `task/0702-sea-fixes`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort High
**Area (files you own):** `blender/surroundings.py` (the sea and the hall floor's swap), `core/sea.py`, `core/surroundings.py`, `blender/vessel_work.py`, `blender/ops_sea.py`, `blender/sea_detail.py`, `blender/ui_sea.py`, `blender/sea_settings.py`
**Not:** `lessons/lay.py` (0716)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0666-review-surroundings-390-523.md` – "Sea: type change in place …" row and the fine-sea half of "Fine sea and terrain"
- `tasks/0663-ai-user-tests-b11-sales-newcomer.md` – the new-project sea type of "Lay vessel lesson ends clean"

## The owner's picks

- 0666 choice 3 ★: the waves are drawn round the vessel as well as round the camera (long-lens shots)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. The wake's drift nodes always built; the waterline key notices parts moved / hidden inside a model; the sea mesh reaching the horizon above 145 m; the hall's Floor Used / Clean swapped in place without `_model_box`; the sea type change as fast as before 0.2.479 (6–7× slower now – measure).
4. The fine-sea job reset on a project open (`cancel()` + `load_pre`), its folder per saved file.
5. A new project's sea is a type (e.g. North Sea), not "The sea of older projects" (`props.py`'s enum default only with a `fields.json` re-record – or the default set at creation in `sea_settings.py`).

## Done when

- type-change time before / after; a far-camera still (small) in the report
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0702.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

_Done (14 Dec 2026), branch `claude/modest-brown-m0gprq`._

**What changed** (each row with a test in `tests/test_sea_fixes_0702.py` that fails on the main of 14 Dec – 13 of its 14
tests failed there, the one that passed was tightened until it failed too):

| Row | Fix | Measured (bpy module, 4-core web machine) |
| --- | --- | --- |
| Ocean type change slow (0403's current made the water new) | `vessel_work.drift_nodes` / `_jet_nodes` / `water_nodes` build the same nodes with or without a current (no current = the same numbers); an ocean type's sea always has the wake | 25k parts, North Sea → Baltic: main **14.2 s**, branch **1.9 s**, 0.2.478 2.5 s. Test hull: 6.4 → 1.1 s |
| Waterline kept after a part moved / hidden inside a model | `_waterline_key` holds a stamp of every part's place and Hide (`_parts_stamp`: foreach_get, ~19 ms at 25k) | part +40 m: foam 135 → 175 m (fresh measure 175); hidden workboat: 2 → 1 outline |
| Grey band under the horizon above ~145 m | the rim of the sea is lifted to the sky's end (0.97 × SKY_BELOW) where the sea ends | band at 150 / 200 / 240 m: 0.014 / 0.158 / 0.272° → 0 |
| Flat water at the hull from a far camera | owner's pick 0666 choice 3, see open point 1: the rings' centre is the camera kept within near/2 of the machine | wave std within 80 m of the hull, camera 400 / 700 / 1500 m away: 0.158 / 0 / 0 → 0.499 m each. Still: `tasks/0702/far_camera_main_vs_0702.jpg` (top main, bottom branch; test hull, 700 m, 200 mm lens) |
| Hall Floor Used / Clean rebuilt the hall (`_model_box`) | `_floor_only` + `_swap_floor`: the floor's and lines' materials swapped on the same meshes (not with an assets-pack hall: full build as before) | 25k: 4.1–4.7 s → 1.8–2.0 s; plain crane 0.11–0.13 → 0.01 s. The rest at 25k is Blender's own relation update after any material change (Python 0.11 s) |
| Fine-sea job stuck after opening a project | `FRESING_OT_sea_fine_make.cancel()` closes the job, `sea_detail.reset()` in `_stop` and on `load_pre` | real app (c4): running False and Make pressable after the open (main: True / greyed) |
| Fine-sea folder per saved file | one folder per project id, with a users list `projects.txt` (save_pre adds the file; backups and queue copies do not count): Delete in one project lets go of the folder while another saved project uses it, else deletes it | test |
| A new project's sea "The sea of older projects" | `sea_settings.new_project` (load_post + once after the start): an unsaved file in the app's window, scenes never saved by the app (no `fr_format`) → North Sea. The property's default stays Custom (old projects keep their look; no fields.json change) | real-app `ui_test_sea` 38/38 |

Also: guide `docs/guide/100-scene/030-surroundings.md` (new project on North Sea, Floor swap, fine sea on open / Delete
with a copy, the far camera), function entries `scene.ocean_types`, `scene.hall_floor`, `scene.sea_fine` `changed="next"`,
PC-check line `scene.hall_floor` checks the hall is not built again, `changes/0702.md`. Existing tests changed:
`test_sea_horizon.py` (the flying camera: rings centred on the camera kept within near/2), `test_vessel_work_current.py`
(no current: the same numbers, now from new nodes), `tools/ui_test_sea.py` (+1 check: a new project starts on North Sea).

**Tested locally:** the sea / vessel / hall / functions / guide test files (423 passed); `test_sea_view_cut.py`'s cost
test fails only under 4-way load (passes alone, 8.5 vs 7.7 ms); real app `sea` 38/38.

**Runs:** 2 full runs + 1 catch-up. Full 49325475630 red (real faults: the PC check's `scene.sea_horizon` line still
expected the old ring centre, `ui_test_vessel`'s Heading / Calm checks only hold for the Custom sea, the PC check dump's
code hashes) → fixed; full 49350591819 green after re-running the known flaky pieces (`liftdrawing`,
`test_drag_is_no_slower_with_the_plan` twice). Landed 0.2.551: run 49446379572 ran full (main brought shared files),
red only on `test_drag_is_no_slower_with_the_plan` (0.456 vs 0.447 limit; lifting code not touched) → that job re-run,
green. Main fast-forwarded to `fad48d4f` (the land commit `37448033` + a merge of queue-only lines).

**Open points**
1. **Owner's pick 0666 choice 3 ("a second patch of rings round the vessel") is done differently:** a second patch on
   top of the far sea gives seams and pokes through where the two meet. Instead the rings' one centre slides: it is the
   camera, kept within half the waved area of the machine – the vessel is always in the waved area, and the camera's
   own water keeps waves up to ~1.5 × near away. Cost: nothing extra. Far from the machine (a camera kilometres away
   looking elsewhere) the water at the camera itself is coarse. Lead: confirm with the owner.
2. Storm types (Beaufort 7+) still make the water's nodes new when you switch to or from them: their foam streaks are
   terms the other seas do not have (older than 0403). In place would cost the streak nodes in every sea.
3. 0403's 180° turn of old projects' wake (lead question from 0666) and the `scene.sea_more` Hs label belong to other
   tasks; not touched.
4. The real Blender relation update after a material swap (~1.4 s at 25k) is Blender's floor.
5. **For task 0716 / the Lay lesson:** a new project in the app now starts on North Sea, so the lay lesson in the app
   does too; background builds (test tour, PC check) never run `new_project` and keep Custom. If the lesson must show
   one sea type everywhere, its build should set it itself.
6. `test_lifting_path_app.py::test_drag_is_no_slower_with_the_plan` failed on 3 of this task's runs by ~2 % over its
   limit (lifting lane, not this task's code): a candidate for a wider margin.
