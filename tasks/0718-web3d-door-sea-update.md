# 0718 – 3D page: a workshop with a door exports; the project's sea on the page; lighter updates

**Who:** worker · **Status:** done (15 Dec 2026, 0.2.556) · **Branch:** `task/0718-web3d-door-sea-update`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Sonnet · effort Medium
**Area (files you own):** `blender/web3d.py` (`Look.__init__`'s early return – only used slots read; `_changed`, `_only_selection` = G9), `blender/ui_web3d.py`, `blender/ops_web3d.py`, `blender/props.py` (`env_mode`'s default only), `tests/test_web3d*.py`
**Not:** `web3d_env.py` (0711)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0678-web-3d-page-round-2.md` – F1 – "A" in the ranked proposals
- `tasks/0665-ai-user-tests-b13-animator-offshore.md` – F7 – rows 8, 20
- `tasks/0669-big-model-numbers-round-2.md` – G9 (4 / ~18 ms off every update at 25k / 100k)

## The owner's picks

- 0665 choice 3 ★: a project with a sea or vessel motion starts the page's "Surroundings on the page" as As the project, and the fold opens

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. A test with a workshop door (today an AttributeError); the page's size line true.

## Done when

- the door test exports; `tasks/0678/export_sets.py` without `FR0678_PATCH` exports the workshop set
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0718.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done – 0.2.556, merged to main, release published and the Windows update check green.**
- **F1 (door export):** `Look.__init__` returned early for a material with no Principled node before setting `file_image` / `finish`; both are set first now. Test `test_a_workshop_with_doors_exports` (the example workshop) fails on the old code with the AttributeError, passes now; plus a unit test of a node-less material.
- **G9:** `web3d._only_selection` uses the one-entry rule of `handlers._only_selection` (no `u.id` read). Test with fake updates (1 entry / flagged / 2 entries / none). Not measured in ms here (the 25k / 100k numbers are 0669's).
- **F7 (sea):** a project with a sea or vessel motion opens "Surroundings on the page" and starts it as As in the project, once per session from a timer (a visitor's None stays); `props.py` untouched (no stored field). Size line: the panel header and result line show the page file (2.47 MB case), the model's size stays in `result["size"]`; `test_web3d.py` updated to the page size.
- Words: `changes/0718.md`, `web.surroundings` `changed="next"`, guide section web3d-surroundings. No new PC-check line or tour stop (changes to existing ones' behaviour).
- **Runs:** 1 lane run, 1 full run (one lifting timing test `test_lifting_path_app::test_drag_is_no_slower_with_the_plan` red, not in my area – re-run that job, green), 2 claims (first lost to 0708 while a slow GitHub queue held my run), catch-up green, then merged. Open: the sea default is per session, not saved in the project; the roller door's curtain at the frame shown (0678 B2) is not part of this task.
