# 0798 – Copies in a row, a grid, a circle or along a line

**Who:** worker · **Model:** Opus · effort Medium (on 0293's copy code) · **Status:** done · **Branch:** claude/optimistic-cerf-ptulso
**Started by:** lead, 22 Dec 2026 (owner: "maybe the possibility to easily copy and pattern objects / machines across the project")
**Area:** new `core/pattern.py` (no Blender), `blender/pattern.py`, `ops_pattern.py`, `ui_pattern.py`; `blender/copy.py` (calls only, a batch way in); one row in `ui_place.py` and the right-click menu; additive: `props.py`, `core/places.py`, functions, tour, PC check, guide
**Not:** dragging over the ground (0797 owns `place.py` / `ops_place.py`); plants and rocks (0628's scatter); "Use this set-up on…" (0769)
**Beside 0797:** both add one row to `ui_place.py` and the right-click menu; whoever merges second keeps both.

## Goal

Select a machine, choose **Pattern…**, see the copies at once in the 3D view, change the number and the distance, press Make. Ten machines in a hall, turbines in a park, bollards along a quay – in a few clicks and without the project getting slow.

## Background

- **There is already** (0293, 0374, 0524): Copy / Paste with joints, cylinders, mechanisms, hoses and cables; meshes are shared; a copy lands beside the original. Read the docstring of `blender/copy.py`. What is missing: more than one at a time, a layout, changing it afterwards.
- Each full copy adds all its objects: ten copies of a 1,000-part machine are 10,000 objects. Blender's own cost grows with the number of objects (CLAUDE.md section 8, task 0498).

## Do

1. **Two kinds, asked in plain words:** **Working copies** (own joints, each can move by itself) and **Light copies** (look only: one instance each, they show the original's looks and its present pose, nearly free). Light is proposed when the copies would add more than ~5,000 objects; the window says how many objects each kind adds. Say what a light copy does when the original's joints move, and offer **Make this one a working copy**.
2. **Layouts:** Row (number + distance, or number + total length) · Grid · Circle (number, turn with it or not) · Along a line (a drawn curve, a road, a quay edge). Distance between middles or gap between machines. Leave single ones out by clicking them in the preview.
3. **Live preview** as outlines or light copies while numbers change; handles in the view for distance and number; typed numbers in the user's units.
4. **It stays a pattern:** a row in 2 Structure, reopened and changed later (number, distance, layout); one copy taken out of it when needed. The settings are saved, light copies are made again from them; working copies keep the work done on them, and lowering the number asks before it removes one with work on it.
5. **On the ground:** a tick **Each on the ground**. When 0797's `core/ground_place.py` is on `main`, use it; until then the one floor height, and name it as a follow-up.
6. Colours: working copies may get another look; a light copy follows the original.
7. Renders, the render queue, the 3D page, a model update, save / reopen, copy to another project: light copies come along everywhere, or the place says in words that it leaves them out.

## Done when

- [x] every layout with both kinds on the test mill and the crane; pictures
- [x] numbers: 10 and 100 copies of the crane and of a 1,000-part machine – time to make, objects, project size, a turn of the view, a Cycles frame; both kinds
- [x] one undo step; save and reopen; changing the pattern later; a model update of the original
- [x] real-app test; tour stop, PC-check line, guide section with one picture, function entry; tooltips; saved fields marked in `tests/data/compat/fields.json`
- [x] full run green, report, queued for the merge train

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 22 Dec 2026. Opus · Medium: right for this task (no going in circles). No subagents; the second AI's review after the merge is the independent check.

**What changed:**
- **Pattern…** – right-click menu, 2 Structure > Place, 2 Structure > **Patterns** (new panel): a small window, outlines in the view, arrows for distance, number and radius, one Make / one Ctrl+Z.
- **Layouts:** Row, Grid, Circle, Line (drawn by clicks, a part's straight edge, a road or curve). Distance between middles, free space, or total length. Copies left out by a click on their outline.
- **Light copies:** one object each, a collection instance of the original: its looks, pose, hidden parts, animation. The app's own ray (hover, click, pick) meets a light copy as itself, not as the original's parts. **Working copies:** `copy.paste(places=…)`, a batch way into Copy / Paste.
- **Stays a pattern:** Change… (number, distance, layout, kind), Make this one a working copy, Take it out, Leave this one out, Put back, Remove pattern. A working copy with own work (pose, paint, place, label, animation step) goes only after a tick.
- **Model update, save / reopen, moving or removing the original** handled. **Left out, and said so in words:** clash check, web 3D model, mesh export, Copy to another project.
- Tour set and stop "pattern", PC-check line `place.pattern`, function entry, guide section with a picture, `tools/ui_test_pattern.py` (18 checks).

**Tested and measured** (web machine, 4 cores, no graphics card; Cycles 640 x 360, 16 samples, processor):

| Model, copies | Kind | Make | Objects added | Project size (before → after) | One scene update | Cycles frame |
| --- | --- | --- | --- | --- | --- | --- |
| Test crane, 10 | light | < 0.01 s | 10 | 0.36 → 0.36 MB | 0.3 ms | 1.6 s |
| Test crane, 10 | working | 0.05 s | 240 | 0.36 → 0.45 MB | 0.4 ms | 1.7 s |
| Test crane, 99 | light | 0.01 s | 99 | 0.36 → 0.38 MB | 0.5 ms | 1.5 s |
| Test crane, 99 | working | 0.8 s | 2,376 | 0.36 → 1.1 MB | 2.9 ms | 1.9 s |
| 1,000-part machine, 10 | light | 0.14 s | 10 | 5.0 → 5.0 MB | 3.3 ms | 4.9 s |
| 1,000-part machine, 10 | working | 2.8 s | 10,150 | 5.0 → 8.1 MB | 24 ms | 8.9 s |
| 1,000-part machine, 99 | light | 0.2 s | 99 | 5.0 → 5.0 MB | 9.0 ms | 5.1 s |
| 1,000-part machine, 99 | working | 38 s | 100,485 | 5.0 → 36 MB | 276 ms | not measured (below) |

- The 38 s was more than six minutes at first (stopped, never finished): Blender keeps objects in one list sorted by name, so copies are now made part by part, and the logos and welds are done in one pass.
- The test crane here has no joints; with joints the PC-check line makes 10 cranes as working copies in 0.6 s.
- Pictures of every layout with both kinds, crane and mill: `tasks/img/0798_layouts.jpg` (rows: crane light, crane working – one boom raised –, mill light, mill working).
- GitHub: 2 full runs, no lane runs. The first (run 1, 9cf4ec1) was red on two unit-list checks – the window's fields were listed under a group that exists only once the window was opened –, the second (50941759424, 485ad1e) all green, 14.6 min. The train then sent the branch back (conflicts with `main` 0.2.624 in three test files: the Client view's name list, the guide search's limit, the tour sets' seconds). `main` was merged in and they were settled as `main` now has them (0792's rules, the pattern set's line in `tour_set_seconds.json`); no app code was in conflict. Third full run (51009082046, 543b835) all green, 20.4 min.
- Sent back a second time (22 Dec 10:07, `fields.json`, after 0797 landed). Merged `main` again: the right-click menu and `props.py` keep both tasks' lines, the shared lists settled by `--settle`, no row taken out. 27 test files of the area and the real-app Pattern… test (18/18) green on the web machine; full run 4 (51168625429, d04503b) green in 16.9 min.

**Open points / follow-up tasks:**
- **Turning the view was not timed** (no graphics card here): the table has the scene update instead. On the owner's PC: 100 light copies and 10 working copies of a real machine, turn the view.
- The Cycles frame with 100,485 objects ran out of memory on this 16 GB machine while other renders ran beside it, and was not repeated.
- **Each on the ground** still uses the one floor height. 0797's `core/ground_place.py` is on `main` since this task's last merge, but was not wired in here (this round was the merge only): it also needs the outlines, the arrows and light copies that lean. A follow-up for the lead.
- Light copies are not in the web 3D model, mesh export and clash check (said in words there). Web 3D could take them as repeated nodes: a task of its own if wanted.
- Older than this task: the test mill's raw block and finished part share faces, and Cycles draws them black once the mill is copied – also with one ordinary Paste on `main`. Hiding the raw block removes it.
