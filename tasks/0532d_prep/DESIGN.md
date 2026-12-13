# Prep 0532d – Cable-lay L3: the bend and the pull along the whole cable, the cut-away that shows the touch-down

**Prep session:** Claude Code on the web, 11 Dec 2026 (`main` at 0.2.470; 4-core web machine, Blender 5.2.3 as a Python
module, `test_lay.step` Draft). Prototype on the branch `prep/0532d-stations` (never merged). Read with the picks table
at the top of `tasks/0532-study-one-continuous-cable.md` (pick 3 = warn ★, pick 4 = stations ★, notes n1, n4, n6),
0550 rows 18 and 22, and 0532c's brief `tasks/0532c-cable-grip.md` (running, branch not pushed yet when this was
written – everything about grips below is built on its brief and `tasks/0532c_prep/DESIGN.md`).

## In short (for the owner)

- **The tightest bend along the whole cable works in the prototype** – carousel, loading arm's sheave, each
  tensioner's rollers, the deck rollers, the chute and the touch-down, at every frame of the lay: 5 ms for the whole
  10 s lay (251 frames), nothing solved again. On the test line it finds what today's check finds (the tensioner's
  inlet roller, R 0.16 m) **and** two places today's check never looks at: the carousel's inner turns (R 1.06 m) and the
  loading arm's guide sheave (R 0.80 m) are tighter than the cable's default smallest bend (1.2 m = 10 × Ø 120).
- **The pull at every station works too:** carousel 6.14 kN, guide sheave 6.14, the line through the tensioners and
  over the rollers 6.49, the chute 6.39–6.49, the hang-off 6.12 (today's "top"), the touch-down 3.04 (today's
  "bottom"). No friction on rollers and chutes (said in the panel). With 0532c's grips the back tension (2 kN) starts the
  line and each tensioner holds its share.
- **Your note n6 is confirmed:** with the cut-away placed as today, **none of five test cameras sees the touch-down**
  (the tour's own camera sees 62 % of the hanging cable, a camera from the side 19 %). The sea's surface outside the
  cut hides it. Grown towards the camera, the cut-away shows **all** of the hanging cable and the touch-down to four of
  them (27–37 m wide instead of 24, 52–73 m long instead of 49.5); a camera 2 m above the water would need a box
  kilometres wide – there it stops and says so. Changing the box costs 0.01 s (Simple sea) / 0.17 s (Detailed).
- **0550 row 22 repeated and its cause found:** a new cable's speed joint is always put on the **first model** in the
  project, at that model's origin – the lay line drawn beside a crane moved 9 m got its joint (and so its arrow and
  label "Cable … · 0.0 mm") on the crane's base, 10 m from where the cable starts.
- **Seven questions for you** at the end (★ = my recommendation).

## What was measured

Probes in this folder (run on any web machine; `probe_table.py` needs the prototype branch):
`probe_stations.py` (today's numbers along the line, the drawn cable's curvature, the cut-away against cameras),
`probe_cutaway.py` + `cutaway_fit.py` (the fitted box, its cost; `DETAIL=DETAILED`), `probe_row22.py` (row 22),
`probe_table.py` (the prototype's station table).

**The lay line today (Ø 120, default MBR 1.2 m, depth 20 m, layback 30 m, 12 m/min for 10 s):**

| Station | Kind | Bend R (m) | Pull (kN) | Today's check |
| --- | --- | --- | --- | --- |
| Carousel – its inner turns (the tightest wound turn still on it; the climbs between layers: R 1.075) | spool | **1.06** | 6.14 | **not checked** |
| GUIDE SHEAVE (the loading arm) – 20.9° round it | sheave | **0.80** | 6.14 | checked, but only the tightest is said |
| CABLE ROLLER – tensioner 1's inlet, 20.7° round it | sheave | **0.16** | 6.49 | checked: "bends tighter … at 'CABLE ROLLER': 0.16 m" |
| 3 tensioner rollers, 2 deck rollers – in line, straight | roller | – | 6.49 | (rollers are never checked: the cable runs straight over them) |
| STERN CHUTE – 60.2° round it | chute | 3.00 (2.9998 read from the mesh) | 6.39 (arc middle) – 6.49 (top) | checked |
| hang-off (leaves the chute at z 2.99) | – | – | 6.12 = "top" | – |
| touch-down (the catenary's tightest point: R = a) | – | 22.6 | 3.04 = "bottom" | checked (task 0531) |

- Every number is the same at all 251 frames (a straight lay with the vessel "with the lay"). The worst over a lay
  matters once the vessel moves, the speed changes or something is let go (0532g).
- Free spans are straight (the cable is solved as a tight string between its contacts): no bend there. The catenary's
  tightest point is always the touch-down (its radius there is `a`, larger everywhere above).
- The drawn cable's curvature measured from its points (3 points 0.5 m apart) found R 1.44 m at the inlet roller –
  points cannot see a 0.16 m bend. **The bend is read station by station from what each station is, not from the
  drawn points.**
- Typed MBR 3 m (study's lesson step 5): today's warning names only the tightest ('CABLE ROLLER'); the stations name
  all four, and the chute reads "R 3.00 m (MBR 3.00 m)" because its radius is read from the mesh as 2.9998 m – a
  tolerance is needed (design 3).
- Station table over the 251 frames: **5.0 ms** (prototype); a solve of the whole lay again: 0.07 s.

**The cut-away and the camera (n6)** – the hanging cable's points under water plus 5 m of the laid cable beyond the
touch-down; "seen" = the straight line from the camera crosses the water's surface inside the cut-away box:

| Camera | Seen today | Touch-down today | Seen with the fitted box | Fitted box (today 49.5 × 24 m) |
| --- | --- | --- | --- | --- |
| `paths_sea.view_matrix` (the tour's and the PC check's) – 29 m up | 62 % | hidden | 100 % | 72.8 × 27.1 m |
| side, 40 m out, 15 m up | 19 % | hidden | 100 % | 52.2 × 36.8 m |
| aft-side 25 / 25 m, 8 m up | 22 % | hidden | 100 % | 70.0 × 31.9 m |
| the other side, 30 m out, 20 m up | 44 % | hidden | 100 % | 57.5 × 29.0 m |
| 60 m out, 2 m above the water | 1 % | hidden | 25 % (capped at 4 × the width) | 49.5 × 60 m |

A box changed: `surroundings.ensure` 0.011 s (Simple sea), 0.17 s (Detailed) – the sea only (`_rebuild_sea`); unchanged:
0.6 ms.

**0550 row 22** (`probe_row22.py`): `test_crane_a.step` imported and moved 9 m, then `test_lay.step`, the lay line
drawn: the cable joint "Cable Lay cable" is a child of **TEST.CRANE** at (9, 0, 0); the cable starts at (18.5, 0,
3.06), 10 m away. Cause: `paths._new_cable_joint` takes `build.model_roots(scene)[0]` and the root's origin. A joint
that moves no part has its arrow on its own frame (`joint_show._part_centre` finds no parts), so the arrow and its
label stand there; the label says "0.0 mm" (a cable joint counts metres paid out).

## Design

### 1. Stations

A **station** is one place along the cable the owner names (pick 4: "start of the line, each tensioner, chute top,
touch-down"): in order from the start –

| Kind | What | Bend R per moment | Height per moment |
| --- | --- | --- | --- |
| `SPOOL` | a drum's / carousel's inner turns (the tightest wound piece still on it – `core.spool._curvature` over the pieces with `L0` < what is still wound) | that radius | the cable's first point |
| `START` | no spool: the cable's first point (a clamp, a free end) | – | its point |
| `SHEAVE` / `CHUTE` / `BEND` | each shaping contact (`paths.SHAPING`) | `radius_of` where it goes ≥ 1° round it and is not lifted, else straight | the arc's middle (a chute: its top – where the cable is highest on it) |
| `ROLLER` | each roller (the line is straight over it) | straight | the cable's point nearest its `s` |
| `GRIP` (0532c) | each tensioner's grip | straight | the grip's line |
| `KINK` (0532c) | the mouth of a grip the cable comes into at an angle (`grip_kink` over 1°, its rollers not in the route) | **0** (a kink) | the grip's entry |
| `CHUTE_END` | the cable leaving a chute beyond its end (`sea["steep"]`, today's "bends over the end of …") | the chute's radius while steep | the chute's end |
| `HANG` | where it leaves its last wheel (the hang-off) | – | `sea["T_part"]` |
| `TDP` | the touch-down | the catenary's `a` while it hangs | `sea["tdp_part"]` |

Nothing is solved again: the stations are read from the solve's own result (`res["wrap"]`, `res["lifted"]`,
`res["points"]`, `res["s"]`, the sea's arrays, the spool's path). Heights are measured along the **seabed's up per
moment** (`_Arrive.bed`), so a vessel that pitches and heaves gives each moment its own heights (the prototype used the
vessel's CAD place). Free spans are straight (the tight-string solve) and the seabed is straight (a straight route –
pick 5); a curved route's bends on the seabed come with 0532f.

### 2. The tightest bend (pick 3 = warn, 0550 row 18)

- Over **every built moment** at Build (in `paths._note`, which already walks them) and at the pose shown: the tightest
  bend along the whole cable (`core.lay_line.tightest`), and every station that goes under the MBR with its first
  moment (`too_tight`). The cable's warning names **the tightest** first ("Cable 'Lay cable' bends tighter than its
  smallest bend at 'CABLE ROLLER': R 0.16 m (MBR 1.2 m) at frame 1"), then one line "also at …" naming the others in
  order along the cable. Build never refuses (pick 3).
- **One source:** today's three MBR checks – the wheels (`paths._note`), the chute's end (`paths_sea._notes` steep),
  the touch-down (`paths_sea._notes`, `_tdp_tight`) – and the panel's `paths_sea.bends` all read the stations. The 10 × Ø
  default keeps 0531's words and stays a "late" note (`default_mbr_note`, `without_default_mbr` keep working).
- **What is checked:** every station but rollers and grips; not a CAD rope's own sheave when the MBR is the kind's rule
  (`kinds.mbr_checked`, task 0376 row D) – the same rule extended to the spool. A **tolerance** of 0.5 % of the MBR: a
  radius read from a mesh (R 2.9998 for the drawn 3 m chute) is not "under" a typed 3 m.
- **Kept on the cable** as one derived field (`along_info`, JSON: the tightest – station, R, frame –, the stations under
  the MBR with their first frame); the per-moment table is never stored (keep saved data small): at the frame shown it
  is worked out from the moment's solve that `paths_sea.numbers` already does for a reopened project (`_moment`).
- **The red mark** (row 18): a ring round the cable at the tightest station's point at the frame shown, red when that
  station is under the MBR at the frame shown, dim at other frames; drawn by a POST_VIEW handler only while the cable's
  "Along the cable" fold is open and its eye is on (as the clash check's markers: `clash.py` `_DRAW`). "Go to frame N"
  beside it. Nothing is drawn or run when no cable has the fold open.

### 3. The pull at every station (pick 4)

- **The rule:** no friction on rollers, sheaves and chutes – the pull in a heavy cable changes only with its height:
  `T − w g z` is the same along it (w: its weight per metre in air above the water, in water below; the catenary's own
  `top = H + w g h` is this rule). So from the hang-off back towards the start, `T = top + w g (z − z_hang)`, up to the
  last grip.
- **Weight in air** = weight in water + the sea water it displaces (`1025 · π Ø² / 4`): Ø 120, 13.68 kg/m in water →
  25.27 kg/m in air. No new field (question 2 if you want one).
- **With grips (0532c):** the start of the line has the cable's back tension (0532c's field, default 2 kN) and its
  height; each grip holds an equal share of what is left between the sea side of the last grip and the start side of
  the first (less the height between them) – 0532c's `core/grip.tension_steps` gets the height term; each grip's row
  shows its sea-side pull and what it holds ("holds 2.1 kN"). **Without grips** the start gets what is left of the sea's
  pull: the carousel holds it (6.14 kN on the test line).
- The touch-down = `bottom`, the hang-off = `top` (today's numbers, unchanged – 0532c's "study numbers unchanged at
  Ø 120" still holds). The air part between the hang-off and the water is counted with the catenary's weight in water
  today (0.34 kN less at the top on the test line than with its weight in air) – question 2.
- Static only: the heave's acceleration and the tensioners' own control are not modelled – said in the tooltip.

### 4. Where it shows

- **4 Motion > Cables and paths**, the cable's box: a fold **"Along the cable"** (every cable; the pulls only for a
  cable into the sea): the row "Tightest bend: R 0.16 m at 'CABLE ROLLER', frame 1" (red under the MBR, its eye for the
  mark, "Go to frame"), then one row per station: name, bend R, pull kN – always the same rows for a cable (the panel
  stays still), a station's row red when under the MBR. One grey line under it: "Pulls without friction; the tensioners
  share the drop evenly". The two bend lines of 0531 (`ui_paths.bend_lines`) become the fold's first rows; "Into the
  sea" keeps its numbers.
- **Lay-data label fields** (`core/callouts.FIELDS`; the field pattern allows digits): `{start}` (the pull at the start
  of the line), `{grip1}` … `{grip4}` (the pull on each tensioner's sea side), `{held1}` … `{held4}` (what each holds),
  `{chute}` (at the hang-off wheel's top), `{bend}` (the tightest bend now, m), `{bendat}` (where: a word); `{top}`,
  `{bottom}`, `{layback}` … unchanged. Values from `paths_sea.numbers` (the frame shown), so a video's label counts
  along (task 0173's way). Question 5.
- **Units:** the panel's texts through `core/offshore_units` (`bend` m, `tension` kN) – 0536d swaps that table for
  `core/units.py` later; nothing else to change then.

### 5. The cut-away keeps the touch-down in view (n6)

- **The rule:** a point under water is seen from a camera above the water when the straight line between them crosses
  the water's surface inside the cut-away box. `core/sea_cut_fit.fit` keeps today's box (`paths_sea.cut_box`: from
  3 m before the hang-off, aft) and grows it **sideways and aft** – never forward under the hull, never smaller – until
  every crossing of the camera's lines to the hanging cable, the touch-down and 5 m of laid cable beyond it lies 2 m
  inside; at most 4 × today's width and length (a camera almost at the water: the box stops; the panel says "the camera
  is too low to see the touch-down through the cut-away – raise it").
- **Which camera (question 3):** the animation's camera over its built frames (the start shot's camera; a moving
  camera – 0528 – at every frame; the points: the hanging cable and the touch-down at every frame, so a touch-down that
  moves during the lay stays in view) at **Build**; the scene's camera at **Touch-down here / Into the sea** when nothing
  is built; and a button **"Fit to the camera"** in the cut-away's rows (5 Scene & Render > Background & surroundings).
  Never live while the camera is dragged (each change builds the sea again: 0.01–0.17 s).
- **Stored:** the fitted box as a derived ID property beside today's `fr_sea_box` (`fr_sea_box_fit`: origin, dir, length,
  width – world, the vessel's CAD place); `surroundings._cable_box` takes it when the new tick **"Keep the touch-down in
  view"** (`FRSettings.sea_cut_camera`, a choice, default on) is on. The 3D view's cut (`sea_view_cut.py`) and a render
  take the same box: nothing changes there.
- **The tour / PC check camera** (`paths_sea.view_matrix`) sees 62 % today: its picture (tour stop `sea_cable`) shows
  the touch-down after the task – a stop's check counts it.

### 6. 0550 row 22: a cable's joint on its own model

- `paths._new_cable_joint` puts the joint on **the model root of the cable's first station** (the spool's part, the
  first clicked part, the CAD cable's part – `build.model_root_of`), placed at the **cable's start point** with its axis
  along the cable's first direction (so its arrow stands where the cable begins). A cable with no model under it keeps
  today's way (the first model).
- The arrow's label for a joint that moves nothing and is a cable's speed (`allow_empty`, named by a cable) reads the
  metres paid out ("Cable Lay cable · 2.00 m paid out"), not "0.0 mm".
- A cable brought from another project (0523 / 0551c) or copied (copy & paste) carries its joint with its model – a test
  with two models; an old project keeps its joint where it is (before the baseline: opens without a crash; the next
  "Draw cable route" again puts it right).

### 7. Files and the split into pieces (study 0585: an API piece first, then pieces side by side, one owner per file)

| Piece | Files (owner) | What |
| --- | --- | --- |
| **A – API** (the worker, first) | new `core/lay_line.py` (from the prototype + `CHUTE_END`, `KINK`, the tolerance, words), new `core/sea_cut_fit.py` (from the prototype), new `blender/lay_stations.py` with `stations(scene, item, res, sea, pay)` / `table(...)` / `along_info(item)` – names, arguments, docstrings, the reading of 0532c's GRIP rows –, `props.py` (fields of section 8), `core/callouts.py` (fields + pattern), `tests/test_lay_line_core.py` | the interfaces the others build on; committed before the subagents start |
| **B – the check** (subagent, Opus · High, worktree) | `blender/paths.py` (`_note`: the stations over the moments, the one MBR source, `along_info`; `_new_cable_joint`'s base and place – section 6), `blender/paths_sea.py` (`_notes`' MBR parts and `bends` read the stations; `numbers` adds the station pulls and `bend` / `bendat`; the heights from `_Arrive.bed`), `blender/kinds.py` (`mbr_checked` for stations, the tolerance in `mbr_words`), `blender/spool.py` (`tightest_wound(scene, sp, on)` – the inner turns still on), `blender/lay_stations.py` | the bend and the pull along the cable, live and at Build |
| **C – the cut-away** (subagent, Opus · Medium, worktree) | `blender/surroundings.py` (`_cable_box` takes the fitted box; the cut key), `blender/sea_settings.py` / `ui_sea.py` (the tick + "Fit to the camera", the "too low" line), new `blender/ops_sea_cut.py` (the button), `blender/animation.py` hook at the end of Build (the camera's places over the frames – read in Build's pass, `flex.read_places`, never `frame_set` again) | n6 |
| **D – the panel, the mark, words** (subagent, Sonnet · Medium) | `blender/ui_paths.py` (the fold "Along the cable", rows, tooltips; the panel stays still), new `blender/cable_mark.py` (the ring, `clash.py`'s draw pattern), `blender/ops_paths.py` (Go to frame, the eye), `blender/joint_show.py` (the label of a cable's joint, section 6) | |
| **E – independent tests** (an agent that did not write B / C) | new `tests/test_lay_stations.py` (the lay line: every station's R and pull as section "What was measured", MBR 3 m names four stations in order, the tolerance, a station under the MBR only at some frames – the guide sheave made smaller after a Build –, two grips with back tension 2 kN on 0532c's line, the vessel moving: heights per moment), `tests/test_sea_cut_fit.py` (the five cameras: seen 100 % / capped), `tests/test_cable_joint_place.py` (row 22: two models, the joint on the second, its arrow at the cable's start) | written from this design; findings back to the author (SendMessage) |

Shared files stay with the worker: `props.py`, `core/functions/offshore.py` (`paths.along`, `surroundings.cut_camera`),
`pccheck/lines/motion.py` (line `cables.along`: the lay line Ø 120 – the four stations under 1.2 m named in order, the
pulls 6.14 / 6.49 / 6.12 / 3.04 kN ± 0.02, MBR typed 1.0 m → only the inlet roller left; the sea cable's tour camera
sees the touch-down through the cut-away), `blender/tour_sets/sea_cable.py` (a stop "Along the cable" or the existing
stop's check extended – the touch-down seen), `docs/USER-GUIDE.md` (sections "The bend and the pull along the cable"
`#along`, and a paragraph in the cut-away's section), `docs/SEARCH-WORDS.md` (MBR, minimum bend radius, tension,
line pull, back tension, touchdown, cut away), `tests/data/guide_questions.json`, `tests/data/compat/fields.json`,
`TASKS.md`, version files, CHANGELOG. The lesson's steps (0535) are listed in the report, not built.

### 8. Saved data (all new names – `tools/compat_fields.py --record`, then mark them)

| Where | Field | Kind | What |
| --- | --- | --- | --- |
| `FRCable` | `along_info` (string, JSON) | derived | the tightest over the last Build / the pose shown and the stations under the MBR |
| `FRCable` | `show_tightest` (bool, "Show where") | choice | the red mark in the view |
| `FRSettings` | `sea_cut_camera` (bool, "Keep the touch-down in view") | choice | default on |
| cable item (ID property) | `fr_sea_box_fit` | derived | the fitted box (written at Build, Touch-down here, Fit to the camera) |

No enum item, no changed default. 0532c's `back_tension` is read, not made here.

### 9. Risks

1. **0532c is not merged yet** (its branch was not pushed when this was written). Its GRIP rows, `grip_kink`,
   `back_tension` and `core/grip.tension_steps` are read from its brief: check every name on `main` at the start.
2. **Three MBR checks become one.** Today's warnings are read by tests and the PC check (`without_default_mbr`,
   "bends tighter than its smallest bend", "bends over the end of", "at the touch-down"); keep those words and the
   "late" order of the 10 × Ø default; run every `tests/test_paths*.py`, `test_cable*.py`, `test_spool*.py`,
   `test_sea*.py` and the PC check's cable lines.
3. **The test line warns by default** (three stations under 10 × Ø): 0532b's tests already filter the default
   (`without_default_mbr`); question 1 decides whether the line is drawn clean.
4. **The cut-away grows by the camera:** a picture made before the task looks different after it (a wider cut). Only
   with "Place it by the cable" on (default) and the new tick on. The tour's and the guide's sea pictures change: make
   them again.
5. **Heights per moment** from `_Arrive.bed`: a cable not into the sea has no bed – there the part's world z per moment
   (`paths._world` of the cable part at Build's places).
6. **A drum whose rope is let go** or a cable fully paid out: no SPOOL station once nothing is wound.

### 10. Not in 0532d

The curved route and bends on the seabed (0532f), layback / tension steps during a lay (0532f), the second end over the
quadrant (0532g), friction on rollers and chutes, dynamic tension (heave, the tensioners' control), a cable coloured by
its pull (study: "later"), four-track tensioners, the lesson (0535), the private demo vessel.

## Questions for the owner (★ = recommended)

1. **The test line's own bends:** with its own cable (Ø 120, smallest bend 10 × Ø = 1.2 m) the test line bends too
   tight at three places – the carousel's inner turns (1.06 m), the loading arm's guide sheave (0.80 m) and tensioner
   1's inlet roller (0.16 m), so a warning shows by default. ★ Draw the line clean: the carousel's core and the guide
   sheave 1.2 m, the guide sheave's top at the line's height so the cable runs straight into tensioner 1 (as a real
   loading arm does); a warning then shows only when you type a larger smallest bend (the lesson's step "type 3 m →
   the warning names …"). 0532b's / 0532c's numbers are measured again. / Keep the file: the warning shows at once.
2. **The pull above the water:** ★ as the prototype: the catenary's top tension stays as today (6.12 kN on the test
   line) and the weight in air counts from the hang-off upwards. / Exact: the 3 m of hanging cable above the water with
   its weight in air too – the top tension reads 6.46 kN instead of 6.12 (5.6 % more on the test line; every sea
   cable's top tension changes a little).
3. **Which camera the cut-away follows:** ★ the animation's camera over the whole built animation (at Build), the
   scene's camera when nothing is built, and a button "Fit to the camera". / Only when you press the button.
4. **A camera so low that the box would be huge:** ★ the box stops at 4 × its width and length and the panel says "the
   camera is too low to see the touch-down through the cut-away – raise it". / No limit.
5. **Label fields:** ★ `{start}`, `{grip1}`…`{grip4}` (pull on each tensioner's sea side), `{held1}`…`{held4}` (what
   each holds), `{chute}`, `{bend}` (tightest bend now) and `{bendat}` (where) – beside today's `{top}`, `{bottom}`,
   `{layback}` …. / Other names (say which).
6. **0550 row 22:** ★ a new cable's joint sits on the cable's own model, at the cable's start (its arrow beside the
   cable, its label in metres paid out). / Only the label's words.
7. **The warning's length:** ★ the tightest first, then one line "also at 'GUIDE SHEAVE', the inner turns on
   'Carousel'" (every station under the smallest bend, in order along the cable). / Only the tightest (as today).
