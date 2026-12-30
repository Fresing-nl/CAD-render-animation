# 0925 – The look into the ground beside a deep, narrow slot

**Who:** worker · **Model:** Opus · effort Medium · **Status:** built, waits for the owner's OK · **Branch:** `claude/eager-edison-kjqjri`
**Started by:** lead, 27 Dec 2026 · **Ready by 1 January 2027**
**Area:** `core/ground_cut.py`, `blender/ground_cut*.py`, `ops_ground_cut.py`, `ui_ground_cut.py`, `steps/ground_cut.py`, their tests; one early stop in `soil_air.py`.
**Not:** `soil.py`, `core/soil.py`, `slot_example.py` (0920), `cable_run*.py`, `run_film.py`, `core/surf.py` (0879b)

## Goal

A machine that digs a slot up to 10 m deep can be filmed with the earth cut open beside it: the cut opens at the right place, down to the slot's
real bottom, on land, over the beach and under the sea, without waiting minutes for it.

## Background

0869b (a look into the ground) and 0920 (the deep slot) were built side by side. 0920's session tried them together in a throw-away merge and named what
is wrong (its report, "What others must mend"). No task had it. The film of the tracked machine needs both in one picture.

**Start from:** `main` when it has 0869b, 0861c and 0874; else merge `claude/task-0861c-cad-render-oxwfc4` (it holds all three, green, the owner's OK). Then
merge 0920's finished branch `claude/sweet-wright-eyxpwf`. Known conflicts: `soil_draw.py` (`_dressed` beside 0874's `at_rest` / `_floor_of`),
`pccheck/lines/motion.py`, `tests/test_tour.py`; keep both sides.
**Read only:** this brief, 0920's report and `tasks/0920/SLOT-APP.md` (on its branch), 0869b's report.

## Do – worst first

1. **The right machine.** `ground_cut.machine()` picks the boom instead of the machine that drives, so the cut opens in the wrong place.
2. **The right depth.** A boom that slides out is read at its shortest (6.4 m instead of 10 m). `soil.run_of(scene).shapes` has the right places.
3. **The hole in the sea's flat seabed** comes and goes from picture to picture (13 of 28 without it). It stays, in every picture, playing and rendered.
4. **The depth line's text plate** is an empty dark box in a background render.
5. **Time:** `core/ground_cut.digging` takes 127 – 137 s for a film of 60 s. Aim: under 15 s, the same result.
6. `soil_air.box` works the whole dust cloud out before it says "nothing to see": let it stop early.

## Done when

- [x] a test for each of 1 – 5 that fails before and passes after
- [x] checked at 1, 4, 8 and 10 m deep: on dry land, on the beach at the water line, under the sea; playing, jumping, saved and opened again
- [x] measured: `digging` before and after, a picture while playing, one Cycles picture before and after
- [ ] a clip of 6 – 10 s for the owner's OK: the machine of `test_slot.step` drives, the earth slides open, the chain and three cables whole in the slot, the
      depth line readable. Pushed, then stop once with **"WAITING FOR YOU:"**
- [ ] after his OK: one green `[full run]`, `changes/0925.md`, report, queue – when 0920 is on `main`

**Do the work in full.** A usage limit is no reason to do less or to leave a check out (owner, 27 Dec): when it stops you, go on where you were after it resets.

## Not in this task

The white surf band on the bottom of a slot dug below sea level on dry sand (0879b changes `core/surf.py` for it; look whether it is gone and say so).

---

## Report (filled in by the chat that did the task)

**Built; the owner's OK on both clips (29 Dec); the three points of "Seventh part" are in; sent back by train 0.2.729 for one test, mended; `main` 0.2.729 merged in,
its `[full run]` 52668794552 (274e1ac8) is green, queued.** The clips lie in the private repository `Fresing-nl/fresing-render-clips`, folder `0925/`.

**The three points of "Seventh part" (29 Dec)**

| Point | Before | Now |
| --- | --- | --- |
| 1 A tool that goes down slowly (the second AI's case, 1 m in 20 s) | repeated: cut at -2.897 m in every picture, tool from -1.90 to -2.90 m | the cut is within 3 cm of the tool in every picture tried; tests at 25, 4 and 0.5 mm a picture (`test_ground_cut`) and in the app (`test_ground_cut_app`), both red on the old code |
| 2 `test_soil_look -k low_puff` | red with 0920's branch | takes the app's cell size (`cell_of`); green with 0920's newest branch merged in, the "too thin to see" check kept |
| 3 The strip of sand over the cable | the opening ended 0.9 m before the cable was out | the clip's opening is 1.5 m longer at its rear end, scale and line where they stood; the guide says to make **Length** larger |

The cut's depth in the film of `clip.mp4` against the ground dug up to that picture (seven pictures): the same at the depth line in all, before and after.
Open, as before: a slot dug in **two passes** over the same place shows its first pass only while the tool is there.

**The review's points**

| Point | What was wrong | Now |
| --- | --- | --- |
| Labels over one another | the marks' places are shares of the opening: close together while it slides open | the depth line makes way, or comes when there is room (`test_ground_cut_labels`) |
| Zero of the scale leaves the picture | camera | the camera ends wider |
| Along the slot | not shown | 3 s more: three cables side by side, from the wheels to the shoe |
| "5", "6 m", "Gravel" go away | the marks were drawn flat, the face is bent: they lay in the ground | they follow the face, at most 3 cm off a line beside it (old: 0.42 and 0.71 m) |
| Empty plate | mended before | 4.24 m in the sea clip |
| Black slots in the water's edge | mended before in the bend; the old code still shows them | no gap in 125 pictures of the 3D view; a test on 40 pictures in a row, red on the old code |
| Two stored values without a line | - | marked in `fields.json` |
| Suite piece 6 | files without a time | the times of 30 files that had none written down (run 52383828053); `test_tour_clash_6` stood there already, with more than it took |
| 0942a: picking the depth line's part | `TypeError` once the panel had read the empty field | set through the property, all three parts, also at a model update and in the example; test before and after saving |
| 0942a: scale and line at the same place | the way off was a factor on a distance of 0 | worked out in metres; test at 50 / 50, 50 / 50.1, 50.1 / 50, 30 / 30, 70 / 70, both sides |
| 0942a: `soil_draw.py` | - | 0920's version (three bands, seven blocks, `VERSION = 5`) |

**Two more faults, seen only since the chain runs (0920):** splash hung in the opening, where the water was cut away (test); and the cloud in the water jumped,
its top cut off in some pictures. 0920 mended the same at the same time; its way is on this branch, with a test of ours for it.

**Third part of 29 Dec: the stirred-up sand stood above the water** as a grey cloud over the beach. Mended by 0920 (`fe434db7`: the cloud ends at the water's height),
taken over here; `clip-sea.mp4` made again with it, same camera, same pictures (125, pushed 29 Dec 08:55, checksum compared after the push): eight pictures
over the whole clip looked at, the sand stays under the water, names and depth whole; no jump from picture to picture (mean difference 4.3, most 4.8 of 255).

**The second AI's look at both clips (29 Dec, `0925/CLIP-2nd.md` in the clips repository):**
- *The cable goes into the end wall and comes out on top (pictures 182 - 201 of `clip.mp4`):* measured at the last of them: the cut ends
  0.7 m beyond the place where the cable goes under the undug surface (y 44.9 and 45.6 m), so that short piece lies in the ground. The lead wanted it out in the open all the same: point 3 above.
- *The bottom bar 3 - 4 pixels under the cable's middle:* the depth goes to the slot's bottom, the cable lies on it.
- *The "m" of "14 m" touches the side wall for 0.2 s (54 - 59)* while the ground slides open: left so.
- *The cloud above the water:* the old clip; mended in the new one.

**Train 0.2.729 was red on `test_no_splash_hangs_in_the_opening` (30 Dec): the test was wrong, not the app.** 0862c draws the drops as a mesh
(large) and points (fine); the test asked for instances. The app looked at first: in the under-water film with its real splash (21 pictures of 303 - 423,
0 - 8 drops each) the opening takes the drops in it away, large and fine alike, in six of them (for example 6 drops, 4 left), and leaves the others. No app code changed.
The test now writes two drops the way the app does and counts the drawn points beside and in the opening, with and without the cut.
A project saved before 0862c keeps its old drops (one instance each) until the drops are made anew: not this task.

**The points of the brief**

| Point | Before | After |
| --- | --- | --- |
| 1 Machine | the boom | the machine that drives |
| 2 Depth of the 10 m film | 6.40 m | 10.03 m (test bench: 1, 4, 8, 10 m on dry sand, at the water line, under the sea: within 0.01 m of the live ground) |
| 3 Seabed's hole | wrong in 48 of 60 pictures (long film) | open in every picture tested; spots within ~0.25 m of the side edge 20–35 m out can stay |
| 4 Depth line's plate | empty | has its number |
| 5 `digging` (1,538 pictures) | 102 s | 0.3 s in the app; the same old hull 9.5 s, difference at most 0.55 mm |
| 6 Dust too thin to see | ~15 ms a picture | 0.3 ms when far below the limit; just below it is still worked out |

Short film, 4 cores, nothing else running: a picture while playing 548 -> 476 ms (without the cut ~210), a Cycles picture 480 px 35 -> 27 s (the first,
with everything to load, 151 -> 137 s).

Found on the way and mended: the opening had no side wall in a tight bend seen from its inside (one looked under the ground); 1.6 m of the water's face
missing in rendered pictures only; black stripes where the seabed's wall stood in the beach's.

Playing, jumping, saved and opened again: the cut is the same. The **sea's** own waves differ after opening ("the waves on the shore show once the sea is
built again") – not this task. No white surf band on the slot's bottom in any of the 12 pictures.

Open: by hand, without a film, the boom must be down when the cut is switched on (a line in the guide). No graphics card and no Windows here.
Merged with `main` 0.2.699 (0861c, 0874, 0869b in it): conflicts only where two tasks added a line (PC check Heavy, the tour's count, the written lists).

**Tests:** 6 new ones in `test_ground_cut_slot`; after the merge that file, `test_slot_app`, `test_soil_look`, `test_ground_cut` and the tour, PC-check and
function lists green on the web machine. On 0.2.725 again: the cut in the app 21, the slot 8, the labels 4, dust, cut, saved fields and function list 103. On 0.2.728: the cut in the app and the labels 25; the slot, 0862c's look and wading 42; dust and cut 56; saved fields and function list 47. The 12 test-bench pictures and the timings above are from before the merge.

**Runs on GitHub:** 52331214401 (8b5ef0b5): green in its second go, before the review. 52383828053 (dd085421): red on two unmarked fields (mended) and `heavy.slot`
(0920's; it takes the best of three rounds now). 52409679373: cancelled while it waited, the example changes first. **The one `[full run]` after 0949: 52601816421** (a3930b78):
everything green in its first go but "Windows - install i", stopped at its 15 minutes: the install steps before the self-test took 11.5 min on that machine (the whole job
is planned at 6.3), the self-test had 2.7 min left; the uninstall errors in it follow from that. Only that job was run again: green (10.8 min). **52653591836** (82db2e43, after the train sent it back; `main` 0.2.728 merged in): all green but two
speed limits: `test_rail_net` (2.24 s of 2.0; green when run again) and `test_tour_go_2::test_the_tour_builds_every_project[1]` (117, 114 and 136 s of 114, three goes).
Not this task: the same eleven sets built side by side on the web machine take 63.9 s with 0925 and 64.2 s without. So no fourth go: `main` 0.2.729 deals the sets
into other groups (0629e's new set); merged in, one new full run.

**52663978572** (ad7b5797, on 0.2.729): the tour's limit held; one job (suite 43) stopped at its 19 minutes, `test_tour_go_5` alone took 12.8.
Looked at before running it again: a slow machine, but **the set "ground_cut" in it did take longer with 0925: 19.6 s against 8.3 s** (web machine). The first
switching on makes the cut's node tree, and 0925 had doubled it (the same steps made again and again; each new node costs more in a bigger tree). Now every step is made
once: 1,370 -> 709 nodes, the set 8.1 s. The shapes are the same to the last bit (tour film and under-water film, three pictures each, every cut object).
A test counts the nodes.
A small rendered picture under water is the same to the pixel before and after. **52668794552** (274e1ac8, this mend): green in its first go.

**For the lead, the tour's build limit:** the test takes clock seconds while four test programs share the machine. `multi_window` (9 - 16 s) and
`workshop_crane` have no line in `tests/data/tour_set_seconds.json`; `crane_setup` (5.3 written, 7 - 14 taken) and `lifting_mixed` (6.0, 15) take more than theirs. Which sets come
together changes with every new set: it can turn any branch red. Nothing changed here.

**For whoever merges here:** a clone with part of the history made a wrong merge of 0920 (old commits of `main` counted as new, ten false conflicts);
`git fetch --unshallow` first.

**Model and effort:** Opus · Medium was right for the points in the brief; the faults in the bend and in the water's face took most of the time.
