# 0761 – Draw cable route hangs for minutes when the mouse is on a very big part

**Who:** worker · **Status:** done (0.2.595) · **Branch:** `claude/vigilant-ride-r36atj`
**Started by:** lead, 16 Dec 2026 (owner 15:09, from his PC, on real work) · **Model:** Opus · effort High
**Area:** `blender/paths.py` (`_axis_of` and who calls it), `blender/drawn.py`, `blender/ops_drawn.py`, `core/paths.py` (`is_round`), `blender/grips.py`; tests; one PC check line.
**Not:** new cable functions; the look of the pick. **Waits for:** nothing (check `TASKS.md` for a running task in `blender/paths.py`; tell the lead if there is one)

## The owner's words

> "And starting to place a cable path takes a very long time, minutes now and seeing nothing yet."

## What was seen

- Draw cable route; first click on a flat face of a **very large single part** (a supplier's structure with many holes and rounded edges). The banner changed to "Taken on …:
  0 stops so far". Then the window title said "not responding", for minutes. Number of triangles and app version not known. His screenshot is his own: it is not in the repository and is not described further.
- **The words beside the mouse were still the old ones** ("Flat face – axis at right angles to it"), not "a click here ENDS the cable". So the app was inside `_after_move` →
  `_hover_what` → `click_does`, at the first mouse move after the first click.

## The lead's reading (code read at 0.2.593 and one function timed; **not reproduced in the app – do that first**)

- On a flat face `click_does` asks `drawn.end_cap_hit` → `_round_about` → `paths._axis_of(ob, None)`. That runs `core.paths.is_round` over **the whole mesh, once per stored axis**; a part
  keeps up to 400 (`step_reader.MAX_AXES`). On a round face it runs again for the click itself.
- `is_round` alone, invented wavy sheet, web machine (Xeon 2.3 GHz, 2 cores):

| Triangles | One axis | 400 axes |
| --- | --- | --- |
| 49,298 | 94 ms | 0.6 min |
| 297,992 | 459 ms | 3.1 min |
| 996,872 | 1.5 s | 10 min |
| 1,996,002 | 3.7 s | 25 min |

- Only the words of the **last** face are kept (`self._words = {key: words}`), so each new face under the mouse pays again.

## Do

1. **Reproduce it** in the app with an invented part: one part, 300,000 and 1,000,000 triangles, 400 axes. Time each mouse move, each click and the finish. A test that fails today.
2. **Cheap first:** a part that is round all the way about an axis has that axis through the middle of its outline. Throw out every axis for which that cannot be true with one pass over the points
   (extents in a few directions), then run the exact test on the few that are left. **The answer must be the same as today** for every part of `tests/data`.
3. **Once per mesh:** keep the answer with the mesh (it only depends on the shape), dropped when the mesh changes; not saved in the project unless that is clearly better.
4. **A mouse move never computes for long.** Not ready within about 30 ms: the neutral words, and work it out at the click or in steps. A click that needs longer says so at the
   top of the view ("Looking at 'Frame' …") and Esc stops it.
5. **The same trap elsewhere:** every caller of `_axis_of` and `is_round` (Add cable, Add all found by name, What it touches > Add, drums, grips, `check_route`, finishing a route, a build) and
   the other hover picks (joints, cylinders, mechanisms, hoses). Time each on the big part; fix what is over 1 s, list the rest.
6. A PC check line with **one** very big part (Heavy and Stress have many small ones; that is why no test saw this).

## Targets (web machine, the 1,000,000-triangle part)

Mouse move ≤ 50 ms · first click ≤ 0.5 s · finishing a route over two sheaves ≤ 3 s, or say what stands in the way.

## Done when

- [ ] reproduced, then fixed, with numbers before and after from the real app
- [ ] same answers as before on all test parts; cable, drum and hose tests green
- [ ] list under 5 with times; PC check line; CHANGELOG in plain words; merged after a green run

---

## Report (filled in by the chat that did the task)

**Done, 16 Dec 2026.** Measured on the web machine (4 cores), in the real app under xvfb unless said otherwise.

**Reproduced.** The invented frame of `fresing_render/pccheck/big_part.py`: one plate 3 m long with rounded edges and
bored holes, plus two sheaves – 10 x 10 holes = 18,580 triangles (an everyday part, 120 axes); 34 x 34 holes per
strip: 1 strip = 200,212 triangles, 3 strips = 597,876 (400 axes each). Real-app test `tools/ui_test_bigroute.py`
on `main` before the fix, 18,580-triangle frame: a mouse move after the first click **14.9 s**, the click on a sheave
**20.4 s**, the finish **16.1 s** (7 of 11 checks). Old `is_round` measured 0.3 – 0.5 s per axis at 200k – 300k
triangles: 400 axes = minutes for every new face under the mouse, as the owner saw.

**Cause.** `paths._axis_of` ran `core.paths.is_round` over the whole mesh once per stored axis, at every new face
under the mouse (`click_does` → `drawn.end_cap_hit` → `_round_about`), and again for each part at the finish
(`_rounds`, `_touches`: a hole outline per hole of the frame).

**Fixed.**
- `core/paths.py`: `is_round` gives the same answer from a windowed count (pieces of 20,000 facets); `RoundAxes` =
  all axes of one mesh in steps – a quick look first (boxes of points, 8 directions: an axis is dropped only where
  the part provably cannot be round about it), then the exact test for the axes left. `axis_reaches` = how far the
  part reaches from each axis, all axes at once.
- `blender/round_parts.py` (new): the answer kept **once per mesh** (key: the mesh, its counts, axes and a few points;
  copies share it; dropped when the mesh changes or another file opens; nothing saved in the project). A mouse move
  on a part over 50,000 faces never works: the neutral words, and the pick's timer works it out in steps of
  ~25 ms; a click waits for it with "Looking at '<part>' (a big part: is it round all the way?) …  Esc stops" at the
  top of the view and is taken when it is known; Esc stops the looking, the pick goes on.
- `blender/paths.py`: `_rounds` reads each part's reach from the kept answer; `_touches` skips holes of parts known
  not to turn; edges shared per mesh. `blender/hover.py`: a face's outline found with one sort (the first hover over
  a big flat face ~7 x faster). `blender/tracks.py`, `drawn.py` use the kept answer.
- **Same answers:** all 72 STEP files of `tests/data` (619 meshes, 1,172 axes, local and world): 0 different; the old
  formula is frozen in `tests/test_round_axes_0761.py` and compared on made-up shapes. Time for all: 21.1 s → 2.4 s.

**After (real app):**

| Frame | Mouse move after the first click | First move onto the part | Looking (timer steps) | Finish over 2 sheaves |
| --- | --- | --- | --- | --- |
| 18,580 triangles | ≤ 0.007 s (was 14.9 s) | – | – | 0.46 – 0.50 s (was 16.1 s) |
| 200,212 | ≤ 0.007 s | 0.12 – 0.16 s | 1.0 s, steps ≤ 0.09 s | 0.75 – 1.04 s |
| 597,876 | 0.021 – 0.035 s | 0.43 s | 3.75 s, 11 steps ≤ 0.2 s | 0.96 s |

Targets (mouse move ≤ 50 ms, first click ≤ 0.5 s, finish ≤ 3 s) met up to 600,000 triangles. **The 1,000,000-triangle
part could not be measured on the web machine (15 GB):** at "fine" its import was stopped for memory; at "normal"
(make 238 s, import 243 – 328 s) the import said "Imported" but the frame came in as an EMPTY without a mesh (the
sheaves were there) – see the open points. PC check line
(bpy module): click on the frame with nothing known 0.19 s (200k) / 0.49 s (400k).

**List of item 5** (bpy module, 600,000-triangle frame, before the last fixes of the finish; ms unless said):
hover's look (every pick: joints, cylinders, mechanisms, hoses, cables) – first move over the part 0.42 s of Blender's
own first `scene.ray_cast` + 0.16 s mesh read, once per part, then ≤ 7; `drawn.spot` 34; `paths._axis_of` 0.61 s with
nothing known (now only in timer steps or at a click), 0 when known; `drawn.end_cap_hit` 0.63 s cold, 0 known;
`grips.is_track_part` 0; `flex.draw_hose` on the frame 83; `check_route` 42; Draw cable route's finish over two sheaves
0.97 s (was 22.6 s at 400k); Add cable on the frame refused at once ("does not reach"); `paths.read_cad` 0.96 s;
Build reads no roundness; a model update lays a drawn route again at the cost of the finish. Nothing left over 1 s.

**Tests.** `tests/test_round_axes_0761.py` (11: old vs new formula, the quick look drops no round axis, steps, the
store kept / shared / dropped, a move never works on a big mesh, the 18,580-triangle frame worked out once for a dozen
moves, a refused route along it); real-app test `bigroute` (11 checks; on GitHub the everyday frame counts as big –
`BIGROUTE_SMALL=1000` – so the timer steps, the words and Esc run in ~18 s; by hand `BIGROUTE_HOLES=34
BIGROUTE_STRIPS=3 BIGROUTE_SMALL=0`, the table above); PC check line `cables.big_part` (the 200,212-triangle frame:
make 6 s, import 23 s, moves ≤ 13 ms, 6 steps ≤ 55 ms, route drawn 0.6 s). Cable, drum, hose, track, grip, lay and
demo tests locally: 1,414 passed. The frozen dumps (`pccheck_dump_0585d1.json`, `functions_dump.json`) written again
(after merging main too). `tools/ci_layout_times.json`: bigroute 18 s, cables.big_part 30 s (measured here) – the
full run stays at 148 jobs (the ceiling test's limit; `main` alone was at 148, the test with the default 90 s gave 149).

**Runs.** Full run 1 red: my everyday-frame test assumed the frame is worked out within the first move's 20 ms (a
slow runner was not – the app rightly said "wait"; the test now checks the order) and `test_maker_workshop_visible`'s
wall-clock limit (2.04 s against 2.0 s; not this task's – a speed check that is not written steady, CLAUDE.md
section 8). Full run 2 green (run of b889062), claim 0.2.595, land + catch-up green, `main` fast-forwarded to 600fead. 3 runs in all. No subagents. Branch `claude/vigilant-ride-r36atj` can be deleted on GitHub.

**Open points (for the lead).**
- **A single part of ~1,000,000 triangles is lost at import without a word:** `python fresing_render/pccheck/big_part.py
  out.step 34 5`, Import STEP at "normal" (bpy module and real app, web machine): FINISHED in 243 s, message "Imported
  big_part_34x5.step", but "BIG FRAME" is an empty with no mesh (the sheaves came in). At "fine" the import was killed
  for memory (15 GB). The 600,000-triangle frame (34 3) comes in whole. Worth a task in the import lane – the owner's
  supplier part may be that size, and he would see nothing of it.
- The first hover over a big part costs Blender's own ray tree + the mesh read once (0.43 s at 600k): not ours to
  split.
- The free end after a chute that is refused is task 0762.
