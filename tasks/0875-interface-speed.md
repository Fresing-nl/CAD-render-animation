# 0875 – A quicker interface (0875a, then b …)

**From:** the owner, 23 Dec 2026: "UI performance improvements". The last round (0431, 0469 – 0498, 0553, 0811) is from the first half of December and one day of the 22nd; since then the Outdoor and Workshop tabs, the review, the drive tool, floating things and much more came in.

# 0875a – Measure what the user waits for, mend the worst

**Who:** worker · **Model:** Opus · effort High (performance) · **Status:** done · **Branch:** the session's
**Area:** measuring in `tools/` and `pccheck/` (adds); fixes in the files the measurement names, **one commit per fix**. **Not:** files of a running task: look at the lanes in `TASKS.md` and leave such a fix as a row for b

1. **Measure in the real app,** window and all, by clicking as a user does: small model, stress model (~11,500 parts), the 25,000-part ship; each also with an animation built and with an Outdoor scene. At least these:
   - start of the app · opening a project until the first click works
   - drawing the side panel and the left panel, each section open; typing in a search box; scrolling long lists
   - hover and click in the 3D view; hide, show, isolate; undo and redo
   - moving a joint slider; dragging a point of a drive or a road; a brush stroke on the terrain
   - the playhead dragged; playing the film; adding, moving and removing a step
   - opening Fresing Settings, Make, the Workshop and the Outdoor tab; switching workspace
2. **One table:** milliseconds best and worst, what a user feels (under 50 ms at once · under 200 ms fine · over that it is noticed · over 1 s it needs a progress line). Against the numbers of 0.2.350 – 0.2.500 where there are any: **what became slower since?**
3. **Which code is it:** a profile for every row over 200 ms, and which handlers run at every change although nothing of theirs changed. Many new modules hang a handler on every update: count them, with their time per update.
4. **Mend the five that cost a user most,** worst first. The rest becomes rows with a proposed fix, for the lead.
5. **It stays quick:** a count or a steady clock (`tests/steady.py`) for each mended place, and lines in the PC check's Stress run for those that had none. The rule for new handlers in one sentence for `CLAUDE.md`, as a proposal.
6. What only the owner's PC can tell (a real window with a graphics card) goes in one Stress run he starts himself; the report names the lines to look at.

**Speed only:** no panel looks different, no click changes. Results of buttons are compared before and after.
**An independent tester** (a subagent that did not write the fixes) tries to get a stale panel: undo, another project, two windows, a model update, the Client view.
**Done when:** the table before and after · five fixes with their numbers and the machine named · rows for b · one green `[full run]`, report, queued.

---

## Report (0875a)

**Chat / date:** worker session, 24 December 2026, Opus · High. **Machine for every number:** the web machine (Intel Xeon 2.10 GHz, 4 cores, 15 GB, **no graphics card**), real Blender 5.2.3 with its window on a virtual screen. Nothing here was measured on the owner's PC.

**In short.** The slowest thing the app itself did was drawing **6 Animation** on a big model: half a second at every redraw on the 25,000-part ship. That is 18 – 21 ms now. With it, adding, moving and removing a step went from 0.6 – 0.8 s to 0.1 – 0.3 s. All panels with everything open are now drawn in 13 – 30 ms on the ship. What is still slow is mostly Blender's own work (hide, show, undo, Build) and windows that wait on purpose.

**The table** (every row, three models, before and after, and against 0.2.523): `tasks/0875/TABLE.md`. The worst rows (ms, median):

| What | stress 11,500 before → after | ship 25,000 before → after |
| --- | --- | --- |
| 6 Animation drawn | 97 → 12 | 474 → 21 |
| 5 Scene & Render, everything open | 73 → 17 | 160 → 23 |
| 2 Structure, everything open | 38 → 16 | 66 → 30 |
| 4 Motion, everything open | 25 → 20 | 42 → 26 |
| the panel folded (the least any redraw costs) | 8.9 → 7.7 | 17 → 12 |
| a step added / moved / removed | 209 / 135 / 158 → 121 / 52 / 78 | 843 / 602 / 714 → 265 / 123 / 180 |

**The spread, so nothing is claimed that is not there.** Hide, Show, Undo and Redo came out 10 – 30 % quicker on the ship in the second series: no code of theirs changed, that is the machine's spread between two runs. Scrolling the panel jumps between ~50 and ~260 ms on the ship before and after alike (whether the 3D view is drawn with it): no gain claimed.

**The five fixes** (a commit each):
1. **Where a list row stands in the project** (`item_path.py`). Blender finds that out by looking through every row of the scene, 2 Structure's 25,000 too: 80 ms / 450 ms per question. 6 Animation asked at every redraw; the fields of a vehicle's axle and of a machine on track sets asked per field. The app now looks only where such a row can be.
2. **One count of the project's objects per redraw** instead of 16, and Place and the weld button ask the kept list of models.
3. **5 Scene > Web 3D model** looked for the film's camera among all objects several times a redraw: found once, kept.
4. **4 Motion > Joints:** which parts the joint moves is kept; how many of them are hidden is still counted live.
5. **The work lights' fold** keeps which lights there are.

**What became slower since 0.2.523** (13 Dec; same machine, same projects): the panel's least cost went from 7.3 / 12 ms to 8.9 / 17 ms and Place doubled (new modules asking the whole model) – both are back at or under the old numbers. 6 Animation, the Web 3D panel and the step buttons were already this slow in 0.2.523: old faults, not new ones. The Settings window took 1.75 s on the ship in 0669 and 2.2 s now. Build, Stop, dragging a joint and the playhead: the same within the spread. A step's Start got quicker (143 → 4 ms).

**The handlers.** 23 – 24 of the app's run at every change of the scene (18 in 0.2.523), 34 after an undo, 33 after a redo, 10 before each, about 11 at every frame. Together per change: 1.5 ms (stress) and 3 – 4 ms (ship) for a joint step, 4 – 5 / 9 – 12 ms for hide and show. Dragging a joint with all of them switched off was only 1 – 4 ms quicker of 15 – 18 ms, on the ship nothing measurable of 56 ms. The dearest: `web3d._changed` (3.3 ms stress, 10 ms ship per hide: it asks how long the list of updates is) and, at undo, `review_things` (11 / 24 ms; 87 + 81 ms in the Outdoor project).

**Proposed sentence for `CLAUDE.md`** (for the lead): *"A handler that runs at every update, frame, undo or redraw first asks ONE question that costs the same on any model (`depsgraph.id_type_updated(…)`, a number that is raised, 'does this scene have one?') and returns when nothing of its own can have changed; nothing that is drawn walks the scene's objects or calls `path_from_id()` – it asks `panel_cache` or `item_path.path_of`."*

**Rows for 0875b, worst first** (ship, no graphics card; "Blender" = its own work, measured with the app's part taken out):

| # | What | Now | Why | Proposed |
| --- | --- | --- | --- | --- |
| 1 | Hide, Show, Show only selected | 2.0 – 3.3 s (stress 0.9 – 1.5) | 0.6 – 0.8 s of it on the stress model is one rebuild of Blender's order of work (parts are also switched off, so that dragging is quick: 0381a); two or three updates for the eyes of ~70 ms each | the eyes first – the picture changes at once – and the switching off when the mouse has rested a second; needs care with a click in between |
| 2 | A project opened until the first click selects | 5.7 s (stress 3.1) | 3 s reading and the load handlers; the first click makes the boxes and the tree | make both in the first quiet moment after opening, in pieces |
| 3 | Settings, Make, the maker's window | 2.2 – 2.9 s; **small model too: 1.0 – 1.4 s** | the window is opened from a piece of the 3D view that waits to be drawn (0821: a crash otherwise), and the big view is drawn again 3 – 5 times | first the owner's PC: with a graphics card those pictures cost little. Only if it is still over 1 s: fewer redraws of the main view |
| 4 | Undo / Redo | 1.9 / 2.0 s (Outdoor stress 1.0) | Blender's; of the app `review_things` 24 ms, with an Outdoor scene 87 + 81 ms | `review_things` writes only the ids that changed |
| 5 | Terrain: the end of a paint stroke | 1.3 s (small 54 ms) | the whole scene is updated after the ground's numbers are written | after 0842 / 0861 left those files: which write starts it, by leaving them out one at a time |
| 6 | The maker's tab switched | 1.0 s | main view and maker both drawn, hidden parts changed | with row 3 |
| 7 | A drive's point let go · a road's point dragged | 0.6 s · 0.39 s a step (small 0.18) | the way worked out again · the ground under the road | after 0629e: the ground at the release only |
| 8 | A step added | 0.27 s | Blender's update after the list grew | nothing |
| 9 | `web3d._changed` | 10 ms per hide | asks for the length of the list of updates | ask `id_type_updated("OBJECT")` first: one line |
| 10 | The hover's boxes after a change | 0.3 s once | made again for all parts | only those that moved |

**On the owner's PC** (the only place with a graphics card): one **PC check (stress)** after the update that brings this. Lines to look at: **the panels' lists and what they show** (new: "after" should be a few ms, "before" ~130 on this model), **the side panel**, **hover**, **dragging a joint**, **joints, Build and playback**, **orbit**. How long **Fresing Settings** takes to open on his PC is the one thing to try by hand: it decides row 3.

**It stays quick:** counts, not clocks – `tests/test_item_path.py` (Blender's search never used for a list the app draws), `tests/test_panel_cache.py` (one count per redraw; camera, joint, lights not looked for again; never a stale one); Stress line `stress.panel_lists` compares each answer with the old way. The measuring tool stays: `tools/measure_interface.py`.

**Not measured:** the film played on the two big models (fewer than four pictures in 4 s without a graphics card: the playhead's step stands for it); the ship's Outdoor scene with hide, show and undo (the stress model's stands for it).

**Found on the way, not of this task:** `tests/test_web3d_film_blender.py::test_the_page_shows_blenders_camera` fails on the web machine with a browser (camera 1.0° off at frame 13), on `main` before this task with the same number; GitHub's runners have no browser and skip it. A row for the web 3D lane.

**The independent tester** (one subagent that did not write the fixes; ~5,400 random changes compared with fresh answers, the test crane with a model update, two windows, undo and redo, another project, the Client view; ~98,000 row addresses against Blender's) found:
1. A joint that takes another joint's old name could show the other one's count of hidden parts. **Mended:** kept under the joint itself, not its name.
2. A part that Blender has freed was not noticed in a joint's kept list. **Mended.** No way for a user to get there was found.
3. An existing test counted the one new question per update as "walking the updates". The test now tells the two apart.
4. Two scenes of the same name (one linked from another file) shared an answer. **Mended**, though the app shows such a scene nowhere.

Its nine checks stay as `tests/test_stale_panels_0875a.py`. Not tried by it: saved scenes, a scene renamed in the window, the undo of an import in the real app.

**Runs:** two `[full run]`s. The first had one red piece: the new Stress line carried a version that does not exist yet. The second, 51638763639, is green. For the lead: `tools/stamps.py` cannot write the version of a `stress_line`, and `tests/test_pccheck.py` refuses a later one, so every task with a Stress line writes the current version by hand (0.2.662 here); teaching `stamps.CALLS` the call is a small row.
**Model and effort:** Opus · High was right (finding out which part is Blender's took most of the work). One subagent: the tester above.

---

# 0875b – Hide and show, the first click, undo (brief 25 Dec, lead)

**Who:** worker · **Model:** Opus · effort High (performance) · **Status:** open – can start (0875a is in) · **Branch:** the session's
**Area:** `blender/logic.py` (hide and show), `hover.py`, `handlers.py`, `review_things.py`, one line in `web3d.py` (`_changed`), `tools/measure_interface.py`, tests. **Not:** the app's windows (rows 3 and 6: first the owner's PC), the terrain and roads (rows 5 and 7: other tasks are in those files)

Rows 1, 2, 4, 9 and 10 of the table in report 0875a, in that order. Measure first with `tools/measure_interface.py` on the 25,000-part ship and the stress model, again after each row.

1. **Hide, Show, Show only selected:** the picture changes first, the switching off that makes dragging quick follows when the mouse has rested. In between everything is right: a click, a drag, undo, save, Build, a render, the queue, another project. What needs the parts switched off finishes it first.
2. **A project just opened:** the boxes and the tree the first click needs are made in the first quiet moments, in pieces that never hold the mouse for more than about 50 ms. A click before that works as today.
3. **Undo and redo:** `review_things` writes only the ids that changed.
4. `web3d._changed` asks `id_type_updated("OBJECT")` first.
5. **The hover's boxes:** only those of parts that moved.
6. A row whose gain is Blender's own work is left and said so. No quick answer that can be old.

**An independent tester** (a subagent that did not write it): thousands of random hides, shows, moves, undos and clicks in every order, compared with fresh answers; a click and a save in the moment between eyes and switching off.
**Done when:** a table before and after for both models · tests that count, no clocks · one green `[full run]`, `changes/0875b.md`, report, queued.

## Report (0875b)

**Chat / date:** worker session, 25 December 2026, Opus · High. **Machine for every number:** the web machine (Intel Xeon 2.10 GHz, 4 cores, **no graphics card**), real Blender 5.2.3 with its window on a virtual screen. Nothing was measured on the owner's PC.

**In short.** Hide on the 25,000-part ship changes the picture in 0.28 s instead of 1.9 s. The rest of the work is not gone: it waits until the mouse has rested for a second and then holds the app once, about 2 s on the ship and 0.9 s on the stress model. Show and Show only are about a third quicker, the first click after opening takes half the time. Undo, redo and opening itself stayed what they were: that is Blender's own work.

| What (ms, before → after) | stress, 11,500 | ship, 25,000 |
| --- | --- | --- |
| Hide selected, until the picture is right | 906 → 167 | 1912 → 282 |
| … later, once, when the mouse has rested | in the number above → ~870 | in the number above → ~2100 |
| Show all, right after the Hide | 979 → 280 | 2051 → 498 |
| Show all, after the mouse had rested | 952 → 762 | 2266 → 1483 |
| Show only selected / back to everything | 882 / 1018 → 631 / 667 | 2091 / 2645 → 1327 / 1367 |
| the first click, 3 s after a project was opened | 113 → 64 | 270 → 148 |
| Undo / Redo | 786 / 814 → 768 / 770 | 1764 / 1754 → 1647 / 1683 |
| a project opened until an immediate click selects | 2899 → 2882 | 5697 → 5800 |

All rows, also with a terrain: `tasks/0875/TABLE-b.md`. The drawing of the 3D view comes on top (0.8 s here, little with a graphics card).

**What was done, by row of the brief:**
1. **Hide, Show** (`hide_later.py`, `logic.py`). The eyes **and** the switches are written at once, so save, Build, a render, the queue and another project have nothing to finish; only Blender's new order of work waits. It waits as long as the mouse moves, a click picker or a job runs; a film that starts to play makes it at once. A Show needs no new order when nothing at all happened since the Hide; at any doubt it goes the old, complete way. Parts that a second scene or view layer has too always go the old way.
2. **The first click** (`hover.py`, `logic.Tree.grow`). Boxes and part tree are made while the mouse rests; the longest piece was 48 ms on the ship. A click before that works everything out at once, as before.
3. **Undo and redo** (`review_things.py`): only the ids that changed are written. Too little to see in the table: the rest is Blender's.
4. `web3d` no longer lets Blender count the whole list of updates: it asks for the first two entries. The question the brief named (`id_type_updated("OBJECT")`) is **no** answer here: Blender says yes for a plain selection too, so every click would have made the Web 3D estimates start over. The full run found that; my own test had used a stand-in. (The sentence proposed for `CLAUDE.md` in report 0875a needs that addition.)
5. **The hover's boxes**: only those of parts that moved; where plants or chips are about, the whole way as before.
6. **Left, because it is Blender's own:** undo and redo (~1.6 s on the ship), the new order of work itself (now at a quiet moment), Show after it.

**The independent tester** (one subagent that did not write the code) found five faults, none of them on `main`, all mended, each with its test:
1. **Serious:** a part moved in the moment after its Hide came back at its **old place** and stayed there.
2. A second scene that shares the parts still showed a hidden part until the mouse rested.
3. A part shown again stayed missing in the second scene.
4. A Hide was never finished when a second view layer got its first update.
5. A part hidden by a driver of the user's own could still be clicked.

Running its random driver on with new seeds found a sixth: a cylinder's rod shown again and a joint moved before the next drawing stood at the old place. Mended, with its test. After the mends: about 5,000 test cases with random actions (100 a run) compared with fresh answers. Twelve differed: the rod above, and eleven that are not this task's. Eight of those I ran again with this task's changes switched off and they end the same; the last three all end at a rename, which the tester saw on `main` too.

**Tests:** `test_hide_later_0875b.py`, `test_hide_later_breaker_0875b.py` (the tester's), `test_hover_boxes_0875b.py`, `test_review_undo_0875b.py` – they count or compare, no clocks –, real app: `ui_test_hide_later.py` (22 checks: a click, Ctrl+Z, redo, a save, Show all, a click picker, the film in the moment between). Stress line `stress.hide`. **Not tried:** a real queue hand-in in that moment (only the save it stands on).

**On the owner's PC:** a PC check (stress) after the update; the new line "Hide and Show a big level" says before, after and how long the part that waits takes. The one thing to feel by hand: hide something on a big model, let the mouse rest, and see whether the moment the app holds is in the way. If so, the rest time (now 1 s) is one number.

**Runs:** three, each a full one (`handlers.py` and the package's `__init__.py` changed). 1: the push after the tester's mends, meant as a quick lane run; two real faults (a saved-field list, the Stress line's version). 2: the first `[full run]`; found the Web 3D fault of row 4. 3: the second `[full run]` (51784502884), green after its piece "test suite 81" was run again twice: it was stopped at the 15-minute limit, the second time one second after all 216 of its tests had passed. Two other pieces, in runs 1 and 2, were lost to GitHub's checkout hanging for 15 minutes.

**Model and effort:** Opus · High was right: the quick part was easy, the moment in between was not (six faults that all of my own tests had missed).

**For the lead:**
- `underwater._on_update` is now the dearest handler at a Hide (~14 ms on the ship): a row for the sea lane.
- The merge train stood still when this was written ("NO NEW TRAIN" since 25 Dec 05:46): `tests/test_parts_app.py::test_every_setting_of_every_kind_has_a_field` failed whatever tasks rode. That test passed in this task's own runs.
- "test suite 81" will be stopped again on slow machines, for any task: it is planned at 6 minutes and took 8.6 – 15. `tests/test_lifting_pose_clash_kb.py::test_the_fixed_hook_hangs_free[KB-200]` (298 s there) has no recorded time in `tools/ci_layout_times.json`, so the planner does not know it. Not this task's: the crane test measured the same with and without it (84 / 83 s). Recording the times of a green run mends it.
