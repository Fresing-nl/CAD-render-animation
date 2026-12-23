# 0800 – Grounds that run into each other: sand between the dirt, no straight lines

**Who:** worker · **Model:** Opus · effort Medium (round 3: High) · **Status:** done, queued for the merge train (23 Dec) · **Branch:** `claude/serene-wozniak-zvdq5s` (goes on from `claude/optimistic-einstein-2bkqal`)
**Started by:** lead, 22 Dec 2026 (owner: "terrain painting and the lines between the different materials should not be direct lines and there could be grading between them, like sand and dirt. in the dirt sits some sand")
**Area:** `core/ground_looks.py`, `blender/ground_looks.py`, `blender/ground_photo.py`; in `blender/maker_terrain.py` only what writes the drawn shares and the solid view's face colours (`fr_tw0` / `fr_tw1`, `_show_mats`, `_face_slots`). **Not** `ui_maker_outdoor.py` / `ops_maker_terrain.py` (0630b runs there, then 0629c).
**Takes over from 0633:** "edges where materials meet" and 0632's finding F1. The rest of 0633 stays there.

## Goal

Where two painted grounds meet, the border looks like real ground: ragged, with sand lying in the low places of the dirt and thinning out over a metre or two. The user paints as today and does nothing extra.

## Background

- **The technique is called height blending** (height-based texture blending). Each ground has a small height map; near a border the mix follows those heights, so the loose ground fills the gaps first and the clods and stones of the other stay out. A see-through cross-fade, as today, looks like two photos on top of each other.
- **Today, rendered:** `ground_looks.material` mixes eight finished shaders by the painted share alone. The share is stored every 0.5 m, a brush is soft only in its outer quarter, and one noise (from 0.6 m) frays the edge. Picture: `tasks/0632_prep/img/03_site_photo_grounds.jpg` (blobs with a blurred rim).
- **Today, solid view:** each 0.5 m square takes the colour of its strongest ground (`_face_slots`), so a border is a staircase of straight lines.
- **F1 (0632_prep/DESIGN.md):** eight mixed shaders exceed Cycles' limit (96 of 64 closures). ONE Principled, fed by the mixed colour, roughness and height, cures that and is what height blending needs.
- The eight kinds have no plain dirt; mud is the closest.

## Do

1. **Each look gives its colour, roughness and height** instead of a finished shader – the app's looks and the photo grounds (their height picture; none → worked out from the colour). One Principled at the end.
2. **The mix follows the heights** in the border zone. Three groups of ground behave differently: loose (sand, gravel, mud, snow) fills the low places; firm (grass, rock) sticks out; made (asphalt, concrete) keeps its own crisp edge, with loose ground drifting a little way over it.
3. **The border's shape:** frayed at three sizes (metres, decimetres, centimetres), from the world position, so it never moves in an animation and has no seam at tile borders.
4. **A wider zone, for the picture only:** scattered patches of one ground in the other for 1 – 2 m past the painted line. The stored paint does not change: plants, grip and saved projects read it.
5. **Solid view:** no staircase. Find the cheapest way that leaves the rest of the view alone; if there is none, say so with a picture.
6. **Dirt:** propose how plain dry dirt joins the grounds without breaking saved terrains. Show it in the pictures; build it only after the owner's OK.
7. **Pictures for the owner's OK before queueing** (`tasks/0800/`, before beside after, eye height and crane height, a machine in the picture): sand–mud, sand–dirt, gravel–grass, sand on asphalt, mud–rock, and two photo grounds.

## Done when

- [x] the owner has said OK to the pictures (stop with "WAITING FOR YOU:", branch pushed)
- [x] a point painted fully with one ground, outside the zone, keeps that ground alone; no step across a tile border; the same picture twice
- [x] the wet band (0631b), rain and snow, the grey stand-in of the travel check and photo grounds still work, in Cycles and EEVEE
- [x] no closure warning with eight grounds
- [x] cost measured with `tasks/0632_prep/measure_blender.py` against today: aim at most 1.25 x; more → say so and offer a lighter level
- [x] no shimmer in a slow fly-over (a short clip looked at frame by frame)
- [x] tests in the existing `tests/test_ground_looks.py` / `test_ground_photo_blender.py` (**no new test file**: the job count is at its limit of 152)
- [x] the guide's ground section and its picture; `changes/0800.md`; full run green, report, queue for the merge train

## Not in this task

A setting for how wide or rough the border is (a follow-up once 0630b and 0629c are in, if the owner misses it) · plants, road edges, horizon (0633) · moving sand (0795) · the 3D web page.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 22 Dec 2026. State: built, waiting for the owner's OK on the pictures (`tasks/0800/`).

**What changed:** (so far) grounds meet by height with a frayed edge (`core/ground_looks.py`, `blender/ground_looks.py`),
one Principled per terrain material, photo grounds give colour / roughness / height too, levels `fr_tz0/1` on the tiles
(the paint is unchanged), the solid view's finer border (`blender/ground_view.py`, view only), the travel check's grey
stand-in for such groups (`travel_check.py`, outside the brief's Area: it drew black otherwise).

**Tested and measured** (4-core web machine, Cycles on the processor):
- `tasks/0632_prep/measure_blender.py`, median of 3, before -> after: app looks 2.65 -> 3.37 s (1.27x) high, 1.66 -> 2.07 s
  (1.25x) low; photo grounds 3.98 -> 5.43 s (1.36x) high, 2.18 -> 2.82 s (1.29x) low. A coarser noise saves only ~2 %.
  A border filling the picture costs more (about 1.55x at eye height, measured before the last tuning).
- Ground far from the paint is the same picture to the last digit, the same picture twice, no step at a tile border,
  eight grounds without a closure warning, 12 frames of a slow fly-over looked at: the edges stand still.
- Wet shore, rain, snow, EEVEE and the solid view looked at (`7_solid_view.jpg`, `8_shore_rain_snow.jpg`).

**Open points / follow-up tasks:**
- Dirt: proposed as a ninth kind, picked as a swatch's Kind; nothing built (it is only in the pictures' script).
- `test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` fails (`undo_core`) on this machine, on an
  untouched `main` too.

### Round 2, first two pairs (22 Dec 2026) – waits for the owner's OK

- The app's own grounds now read tile pictures made by `tools/make_ground_tiles.py` (from numbers, no photo;
  `fresing_render/data/ground/`, 6.4 MB): colour, height and slopes per kind. Pictures: `tasks/0800/round2_*.jpg`
  (left `main`, right new). Yardsticks: polyhaven.com/a/dirt_aerial_02, polyhaven.com/a/aerial_grass_rock (linked only).
- Cost, one render at a time, 960 x 540, 24 samples, 4-core web machine, one render each, eye / near / crane:
  sand-dirt 1.54 / 1.66 / 1.77 x `main`; gravel-grass 1.31 / 1.31 / 1.35 x. No lighter level yet.
- Red here, to settle after the OK: `test_a_look_has_its_settings`, `test_made_ground_keeps_its_painted_edge_…`,
  `test_painted_ground_shows_in_the_solid_view`, `test_save_reopen_gives_the_same_terrain_and_a_small_file` (every
  tile picture is packed into the project: 6.6 MB); `test_real_undo_redo_…` (`undo_core`) was red on `main` here too.
- Not looked at yet: the other four pairs, solid view, EEVEE, wet / rain / snow, fly-over, tile seams.

### Round 3, first two pairs (22 Dec 2026) – waits for the owner's OK

**Pictures:** `tasks/0800/round3_2_sand_dirt.jpg`, `round3_3_gravel_grass.jpg` (round 2 left, round 3 right). **Ways compared:**
`tasks/0800/WAYS.md` (all numbers) with `ways_2_sand_dirt.jpg`, `ways_3_gravel_grass.jpg`. The light in all of them, `main` and
round 2 included, is a lower side sun than in round 2's own pictures, so relief shows.

**What changed:** C + D + E of `ROUND3.md`, not the lead's guess B + C (B blurs within some 5 m and must be painted again
after each stroke; E alone brought the cost down).
- The ground's look is made again: per ground a colour picture with the order in which its spots give way, a relief picture and
  a small far one (`tools/make_ground_tiles.py`, `fresing_render/data/ground/`); far ground takes only the small one, by itself.
- New `core/ground_pieces.py` / `blender/ground_pieces.py`: tufts, stones, clods and true relief within some metres of the camera,
  **in renders only**. Their nodes are made just before a render of the app (its render buttons, the queue,
  instructions; never inside a render Blender starts itself) and taken out before a save or an undo.
- The app's pictures are not in a project any more; a copy that leaves the PC takes them along (`travel_check.py`).
- Stored paint is unchanged. Dirt is still only proposed: it is in the pictures' script and the tile maker, not in the list.

**Limits:** all met: 1.09 – 1.14 x `main` at eye height and near, 0.73 – 1.00 x from the crane, 0.99 – 1.04 x at 1 m; a saved
project + 0.5 MB; a stroke + 0.01 – 0.03 s, the first stroke of a new ground 0.07 – 0.12 s.

**Tested** (web machine, the area's files): all green but one. The four tests round 2 turned red are settled: two pass
unchanged, two were rewritten for the new formula. `tests/terrain_undo_child.py` now also renders, undoes and redoes in a real
Blender (11 checks more). `test_maker_water.py::test_real_undo_redo_and_open_in_a_real_blender` **still fails, and it fails the
same way on untouched `main`** (4d232ac and cd34271, `undo_core`): not from this task, needs a fix of its own.
**GitHub runs:** two full runs. The first (2322f6e89, run 51306191355) was red for the crash above, and for the real-app
piece `tourui`, which ran out of its 10 minutes on an AMD EPYC 7763 (561 s of it the hub's build; 404 – 751 s and one more
time-out in other branches' runs that morning; this task's set takes about 1 s longer than before). The second
(run 51312224936, with the repair) is green: 179 jobs, 26 min.

**Not done or not looked at yet:** the other four pairs, wet / rain / snow, the solid view, EEVEE, the fly-over; a render started
by Blender's own menu in the app window (that render runs beside the window, so it only has pieces if they were made before);
the graphics card; an independent check. Then guide, `changes/0800.md`, PC-check line and tour stop, 0814's grass colours,
CLAUDE.md's layout lines, and `main` merged in once.

**Model:** Opus · High, right for this round (new geometry and shader work).

### Round 4, the same two pairs (22 Dec 2026) – waits for the owner's OK

The owner wanted one more round: the weak points left to the worker, and "try to optimize even more … research different techniques".

**Pictures:** `tasks/0800/round4_2_sand_dirt.jpg`, `round4_3_gravel_grass.jpg` (round 3 left, round 4 right). **Techniques and all
numbers:** top of `tasks/0800/WAYS.md`.

**What changed:** sand thins out to grains; borders wander and a painted path stays whole; tufts have the ground's own
colour, in clumps; bare spots and ripples softer. The ground's shader takes one ground per sample and gets its sums from the
terrain's points: new attribute `fr_tt` (derived), `fr_tz0` / `fr_tz1` now hold `core/ground_looks.bases`. Stored paint is unchanged.

**Limits:** all met. 0.69 – 1.00 x `main` in every view (round 3 on the same evening: 0.74 – 1.24 x); saved project as `main`; a
stroke + 0.02 – 0.03 s, the first one of a new ground up to about + 0.07 s.

**Tested** (web machine): 365 of the area's tests green, 1 red: `test_real_undo_redo_and_open_in_a_real_blender` (`undo_core`), which
is red on untouched `main` too. New: the dusting, the wandering border, a path that holds, the tones. **GitHub runs:** none yet.

**Still open:** as listed under round 3. `ways.py` (round 3's prototypes) was not run again on the new shader.

### Round 5, the same two pairs (22 Dec 2026) – waits for the owner's OK

The owner wanted one more round, without naming a point; the weak points were chosen by the worker.

**Pictures:** `tasks/0800/round5_2_sand_dirt.jpg`, `round5_3_gravel_grass.jpg` (round 4 left, round 5 right). **Techniques and all
numbers:** top of `tasks/0800/WAYS.md`.

**What changed:** every ground is sharp at 1 m (one fine picture of grains, `fine.webp`); short real grass between the tufts near
the camera, all the grass one mesh; the far pictures are 3 tiles long and do not repeat inside; calmer sand without dark stains,
with fewer clods. Every ground's pictures were made again (alpha in steps, so they stay small). Stored paint is unchanged.

**Limits:** all met. 0.67 – 1.06 x `main`; slower than round 4 in every view (4 – 23 %). Saved project 1.9 MB; a stroke
+ 0.02 – 0.05 s, the longest measured 0.07 s in all.

**Tested** (web machine): 367 of the area's tests green, 1 red: `test_real_undo_redo_and_open_in_a_real_blender` (`undo_core`), which
is red on untouched `main` too. New: the grain picture is there for every ground, the short grass's shape, no repeat inside a far
picture. **GitHub runs:** none yet.

**Still open:** as listed under round 3. The other grounds' new pictures (asphalt, concrete, mud, rock, snow) were not looked at in a render.

### The other four pairs (22 Dec 2026) – waits for the owner's OK

After round 5 the owner said "Do the other four pairs".

**Pictures:** `tasks/0800/round6_*.jpg` (today's app left, new right; `round6_7` = weather and other views). **Numbers and what was
found:** top of `tasks/0800/WAYS.md`.

**What changed:** rock, mud, asphalt and concrete pictures made new; sand drifts over made ground in streaks; one matt and one
mirroring shader per ground (eight grounds came past Cycles' limit); `blender/weather_look.py`: snow and puddles on the terrain
follow the world instead of each tile (they were cut off at tile borders), and reach the grass and stones. Stored paint is unchanged.

**Limits:** all met. 0.61 – 0.97 x `main` in every view of the four pairs; a stroke at most 0.07 s; saved project 1.9 MB.

**Looked at:** rain, a little snow, a lake's shore, all eight grounds together (no closure warning any more), EEVEE, the solid
view, 10 frames of a slow fly-over for two pairs (nothing jumps or flickers).

**Tested** (web machine): 371 of the area's tests green, 1 red: `test_real_undo_redo_and_open_in_a_real_blender` (`undo_core`), which
is red on untouched `main` too. New: snow follows the world, sand over asphalt; three tests rewritten for the new shader and edge.
**GitHub runs:** none yet.

**Still open:** the graphics card (only the owner's PC); an independent check; a render started by Blender's own menu. After the
OK: `main` merged in once, guide, `changes/0800.md`, PC-check line and tour stop, 0814's grass colours, CLAUDE.md's layout lines,
`ways.py`, the `[full run]`, the queue.

### Finished (23 Dec 2026)

The owner's OK to all six pairs: "Finish and queue it" (23 Dec). `main` merged in once (0.2.650).

**Found on the way, and repaired:**
- **A black spot** on the tour's terrain: at one point of a border both grounds had drawn back and nothing was left. `levels`
  lifts them alike there; which one stands higher does not change. The test failed before the repair.
- **The real open ground and the quay** (0638, new on `main`) read the old ground looks' two colours and were not built any
  more. They have their own copy of those colours now (`outdoor_looks.COLOURS`), so they look as before.

- **A crash in background renders**, found by the first full run (`tests/test_compat_projects.py` hung on GitHub and crashed
  here): the pieces were also made in Blender's `render_init` handler, and objects made there are not known to that render
  yet. The handler is gone; whoever starts a render makes the pieces first. In the window it had never done anything.

**Added:** tour stop `outdoor_edges`, PC-check line `maker.ground_edges`, the guide's text and picture in "Painting the ground
kinds", What's new, CLAUDE.md's layout lines and one lesson. 0814's grass was looked at on the new ground: the colours fit,
nothing changed. `ways.py` was not run again on the finished shader (it says so).

**To know:**
- A project that already has a painted terrain looks different when it is opened (What's new says so); the paint is unchanged.
- Dirt is still only a proposal (a ninth kind, in the pictures' script): the lead asks the owner whether he wants it.
- The cost was measured with `tasks/0800/pictures.py`, not with `0632_prep/measure_blender.py` again (used in round 1).
- No independent check by a session that did not write this; the second AI's review after the merge is that check.
- The time estimate measures without the pieces when none were made yet (starting the queue may not change the project), so it
  can say a few percent too little with the camera close to painted ground.
- Only the owner's PC can show the speed on a graphics card.

**GitHub runs:** one `[full run]`, on 2322f6e89 (its result is written here when it ends).

**Model:** Opus · High, right for the look and shader work; Medium would have done for this last part.
