# 0708 – Copy / paste / bring + Add model from project: the last whole-model passes

**Who:** worker · **Status:** open – can start · **Branch:** `task/0708-copy-paste-bring`
**Started by:** lead, 14 Dec 2026 – the fix wave from reports 0663 – 0678 (owner 14 Dec 13:4x "yes, push"; all ★ picks taken, 14 Dec 14:0x) · **Model:** Opus · effort Medium
**Area (files you own):** `blender/clip_file.py`, `blender/copy.py`, `blender/models_listing.py`, `blender/tree.py` (`rebuild` of the new rows, `row_of`), `blender/place.py` (`bounds` once), `tests/test_paste_across.py`, `tests/test_from_project.py` (0671a changes one line there: `found = core.FORMAT` – merge main)
**Waits for:** nothing

**Running beside it (14 Dec 14:xx):** **0621f** (workshop looks P5 – `blender/ui_maker_looks.py`,
`blender/maker_looks_walls.py`, `blender/tour_sets/maker.py`, `core/functions/scene.py`, `pccheck/lines/scene.py`,
`docs/guide/100-scene/070-workshop-doors.md`). **The fix wave 0681 – 0721, 0579f, 0350d, 0350e, 0671a, 0584d** runs side
by side: each task owns the files in its Area (TASKS.md lane line "Fix wave 14 Dec"). A big file several tasks touch
(`props.py`, `paths.py`, `joints.py`, `animation.py`, `queue.py`, `hover.py`, `lifting.py`, `quiet.py`, `web3d.py`,
`gear_nodes.py`, `import_settings.py`, `test_from_project.py`) is split by function: change only the functions or
classes your Area names; the land step merges `main` – keep both sides' intent in a conflict there.

## The rows (read these in the reports)

- `tasks/0668-review-app-wide-390-523.md` – fix 8 – H 6, 7, 9
- `tasks/0669-big-model-numbers-round-2.md` – G5 (48 → ~20 s at 100k)

## Do

1. Read CLAUDE.md §2 (0584b: queue with `ci_status.py --claim --when-free` in the background; 0584c: `since="next"`,
   `changes/<task>.md`, `tools/stamps.py --land` after the claim), §6 and the §8 entries about your files. Then read only
   the report rows named above – each report has the proof or repro of its rows; don't redo the study.
2. Prove each row on today's `main` first: a test that fails (a real-app repro for a crash or a click). A row that does
   not reproduce: say so in the report with what you tried, and move on.
3. H rows with failing tests first; then G5: the last passes (~11 s) and a try at copying the chosen objects' data without linking the whole library (its removal is 17.7 s) – CLAUDE.md §8's 0551c entry first.

## Done when

- Add model from project at 100k before / after
- every row above fixed with a test that failed before (or named in the report as not reproducible, with what was tried)
- what the owner sees changed: tooltip, guide section, function entry `changed="next"`, PC-check line / tour stop where
  CLAUDE.md §6 asks; `changes/0708.md` (plain words); nothing visible changed → claim with `--no-version` and say so
- lane runs while building; ONE `[full run]`; queued and claimed by `ci_status.py --claim --when-free`; landed with
  `tools/stamps.py --land`; `main` contains your commit; the report below filled in (numbers, runs needed, open points)

## Report (filled in by the chat that did the task)

**Done 14 Dec 2026, released as 0.2.542** (branch `claude/adoring-euler-3toz5o`). Measured on the 4-core web machine, Blender 5.2.3 as a
Python module.

**H 6 – Copy wrote the whole project (fixed).** Copy now writes only its note; the clipboard file is written when
another app asks for it (a `.want` file beside the note, answered by a 0.5 s timer; the asking app waits up to 20 s),
when this project is closed or another one opened (`load_pre`), or at once when a place is given (`where=`: PC check,
tour). A paste in the same project never touches the file. Copy at 25k objects: **1.0–1.2 s → 0.001–0.010 s**; the
71.8 MB file is written only when needed (1.1–1.3 s then). A temporary slim scene was tried and dropped: adding or
removing any datablock or linking objects into a collection makes Blender rebuild every object's relations (1.4–1.8 s
at 25k). New message when the other app does not answer. `core/clip_file.read_note` (not in the Area) reads a
"pending" note. Test: `test_copy_writes_the_file_only_when_it_is_needed`.

**H 7 – Paste doubled the looks and meshes (fixed).** The crane pasted twice into a project with the crane:
materials **10 → 19 → 28 now stay 10**, meshes **14 → 27 → 40 now stay 14**. An app look ("FR …", `fr_material`
stamped) with the same name and the same stamps, and a part mesh with the same `fr_mesh_key`, counts, materials and
material indices are this project's own; a look that differs still comes along. Test:
`test_paste_twice_shares_the_looks_and_meshes_this_project_has`.

**H 9 – Every save wrote the model list (fixed).** The list is written only when the objects' count, the scenes or the
kept part tree changed (or the text was changed by hand). Save at 25k: **124 → 1.4 ms**, at 100k **495 → 13 ms**. Test:
`test_a_save_writes_the_model_list_only_when_the_models_changed`.

**G5 – Add model from project** (synthetic big project = test crane + N parts in 200 subassemblies; source = the tiny
ship, 3,076 objects):

| | before | after |
| --- | --- | --- |
| 25,000 parts | 14.3 s | 11.9 s |
| 100,000 parts | 37.3 s | 31.6 s |

Removed: every model's box read part by part, 8 corners each, three times (now one pass, `place.bounds_many`, each
mesh's box once), and 2 Structure's whole list made again (the new model's rows are added at the end when the list
holds every other model – same rows as a full rebuild – on the kept part tree). Test:
`test_a_paste_adds_its_rows_and_reads_the_boxes_once`. **The ~20 s target is not reached – what is left is
Blender's own** (profiled at 100k, gdb backtraces): taking the linked project away 14 s – Blender walks every
collection and syncs every view layer for EACH removed object (`libblock_remap_data_postprocess_object_update`,
~2.7 ms per object at 100k; appending instead pays the same per object); copying the 3,076 objects 6.8 s – Blender
sorts each new name into the file's name list (~2.2 ms per object at 100k; a name that sorts last costs nothing,
measured); the one view update after the new objects ~5 s; linking 2 s. "Copy without linking the whole library":
the chosen model is the whole source file here; `make_local` on the linked objects does nothing (they are
indirectly linked). A smaller removal needs fewer brought objects or a Blender change.

**Not in the Area, touched:** `core/clip_file.py` (reads a pending note), `blender/logic.py` (`rebuild_tree` passes
`new_roots`).

**Runs:** one `[full run]` (2 flaky pieces re-run: libraries-by-address listing, a drum time box 1.58 s > 1.5 s), one catch-up (full mode, green), then a merge of queue lines only and the fast-forward.

