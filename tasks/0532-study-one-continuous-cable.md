# 0532 – Study: one continuous cable – drum → sheaves → chute → seabed

**Who:** worker · **Status:** done – findings (5 Dec, branch `claude/admiring-faraday-uqrjuk`); **picked 5 Dec 23:53 (all ★ + notes) → 0532a–h, 0535** · **Branch:** `task/0532-study-one-continuous-cable`
**Started by:** lead, 4 Dec 2026 (the user tests' picks page, owner 21:52 – all ★) · **Model:** Opus · effort High
**Area:** findings only: `tasks/0532-study-one-continuous-cable.md` (report), `tasks/0532/` (prototype scripts, pictures, a pick page `tasks/0532_page/` with radios + a Copy bar). No change to `fresing_render/`.
**Not:** any code in the app.

## Owner's picks on the study page (5 Dec 2026 23:53) – read this first

Pasted line: `0532 pick: 1 A · 2 grip · 3 warn · 4 stations · 5 straight · 6 later · 7 workboat · note: carousel with loading
arm instead of the reel; stern chute; quadrant for the second end – the one cable must run through all of them as on
the demo vessel; two tensioners in a row; pads close on the cable; cut-away shows the touch-down; first-end pull-in at a
turbine; lesson model with a small carousel too` – **every pick ★**, plus eight notes. Page:
https://claude.ai/artifact/YMwxUyKrqtKGNfH5qfS2W8 (private to the owner – this table is what you read).

| # | Asked | Pick | In words | Task |
| --- | --- | --- | --- | --- |
| 1 | How the line is built | A ★ | ONE cable item from the start of the line to the seabed, made complete (route A); the "Lay line" helper (route C) later | 0532b–d; C = 0532e later |
| 2 | The tensioner | grip ★ | the tensioner is a GRIP on the cable: the cable runs straight between the pads, the tracks follow, the tension steps there | 0532c |
| 3 | Smallest bend (MBR) | warn ★ | checked along the whole cable, a warning naming where (Build does not refuse) | 0532d (after 0531's MBR field) |
| 4 | Tension shown | stations ★ | at every station (start of the line, each tensioner, chute top, touch-down), in the panel and as lay-data-label fields | 0532d |
| 5 | The vessel's route | straight ★ | straight in the first build; a curved route later | 0532f later |
| 6 | Changes during a lay | later ★ | speed steps now (as today); layback / tension steps in a later task | 0532f later |
| 7 | Learning set "Lay vessel" | workboat ★ | this study's invented line on the workboat (public, small) | 0535 |

**The owner's notes (each a must-have of the task named):**

| Note | Means | Task |
| --- | --- | --- |
| n1 carousel with loading arm instead of the reel | the line starts on a **carousel with a loading arm** (0080's carousel + the loading-arm follower), not on the reel; the invented test line gets one; F3 (a click under a reel) is still fixed for drums | 0532b (model + drawing), 0532d (MBR on the carousel's inner turns and the loading arm) |
| n2 stern chute | the lay goes over the **stern chute** (as in the study) | 0532b |
| n3 quadrant for the second end – the one cable must run through all of them as on the demo vessel | the same ONE cable item runs carousel → loading arm → tensioners → rollers → chute → sea, and at the end of the lay its **second end goes over the quadrant** (0082 / 0125's quadrant operations) – no second cable item. The private demo vessel's line is the reference for the order of the stations (attach `Fresing-nl/fresing-render-vessel` read-only to compare; copy nothing of it into this repository – the test line stays invented) | 0532b (a quadrant on the test line), **0532g** (the second end over the quadrant) |
| n4 two tensioners in a row | the test line gets **two tensioners one behind the other**; both grip, the tension steps at each | 0532b (model), 0532c (grip), 0532d (tension at each) |
| n5 pads close on the cable | the pads **close onto the cable's diameter** (squeeze to Ø) – today the cable runs slanted across them and they never touch it | 0532c |
| n6 cut-away shows the touch-down | the sea cut-away is placed so the **touch-down is in view** (today the cable goes behind the cut-away's near edge) | 0532d (`sea_view_cut.py`), 0535's camera |
| n7 first-end pull-in at a turbine | the lay starts with the cable's **first end pulled in at a turbine** (into its J-tube, as in the public demo park's turbine A), then the vessel lays away | **0532h** (findings first, inside the task) |
| n8 lesson model with a small carousel too | the learning set's workboat starts its line on a **small carousel** (+ loading arm), not on a reel | 0535 |

L0 (**0532a**, faster in big projects) goes ahead whatever was picked. The rest waits for 0531 (it changes `paths.py`,
`paths_sea.py`, `kinds.py`, `ui_paths.py`) and then runs one after the other: **0532b → 0532c → 0532d → 0532g → 0532h**;
0535 after 0532b (its steps for c / d when they are in).

## Owner's picks before the study (4 Dec 2026 21:52)

O2 yes ★ (then a learning set "Lay vessel" with it – C7 cable ★). The whole line and every pick in words: `tasks/user_tests_picks.md`; the page:
https://claude.ai/artifact/P5mGwr9tqDx8v46RzUwwFU (private to the owner – the picks file is what you read).

## Today

The drum's rope (`spool.py`, wound in layers) and the sea cable (`paths_sea.py`, catenary to the seabed) are two cables (B6 P3 (b)). The cable-lay line is the owner's main goal; its demo equipment is private (CLAUDE.md 6 – attach `Fresing-nl/fresing-render-vessel` read-only only if needed; invented models in the report).

## Do

1. How one cable can run drum → sheaves → tensioner → chute → water → seabed as one length: what is shared (length, pay-out, diameter, MBR), what each part draws, where the hand-overs are, how the pay-out joint drives all of it; 2–3 routes with measured cost on 0465's ship and the stress model.
2. What a lay animation needs (lay speed, vessel moving along a route, touchdown moving, tension shown) – which are the first build, which later.
3. A pick page (Copy bar) for the owner; the proposed build tasks with file sets; the learning set "Lay vessel" outline.
4. Pictures 2560 px + 100 % crops (invented vessel only).

## Done when

- [x] report + pick page + prototypes on the branch; TASKS.md row → "done – findings"; push the report and the row to `main` (`[skip ci]`)

**Running beside it now (lead 4 Dec 22:1x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- merging (claim 0.2.362): **0498** `__init__.py`, `blender/animation.py`, `fade.py`, `props.py`, `tree.py`,
  `pccheck/stress.py`
- running: **0480a** `ops_gcode.py`, `ui_gcode.py`, `product_video.py`, `props.py` · **0477a** `prefs.py`,
  `ui_settings.py`, `settings_store.py`, `app_colour.py`, `joint_show.py`, `place_popups.py`, `make_icons.py`, new
  `tint_draw.py`, `core/colours.py`, `core/settings_file.py` · **0501** `spool.py`, `ui_spool.py`, `core/spool.py`,
  `props.py` · **0360** `assets.py`, `assets_looks.py`, `finishes.py`, `materials.py`, `ui_material_picker.py`,
  `core/assets_small.py` · **0488a** `copy.py`, `cylinders.py`, `handlers.py`, `joints.py`, `linkages.py`, `logic.py`,
  `ops_cylinders.py`, `ops_linkages.py`, `ops_setup_crane.py`, `own_chain.py`, `place.py`, `setup_crane.py`,
  `lifting_rig_out.py` · **0506** new `libraries.py` / `ops_libraries.py`, `ui_assets.py` · green: **0385**
  `.github/workflows/assets-release.yml`
- briefed, waiting: **0502 → 0476a → 0481a** (`prefs.py`, `ui_settings.py`; 0481a also `panels.py`, `ui.py` `fold`,
  `ui_left.py`, `ui_top.py`, `highlight.py`) · **0476b** (list indexes in `props.py`, `welds.py`, `tree.py`) · **0480b**
  (`animation.py`, `ops_motion.py`, `ui_motion.py`, `lessons/crane.py`) → **0480c** (new `xviews` files,
  `form_window.WINDOWS`, `ui_topbar.py`, `ui_motion.py`) · **0507** (`locations.py`, `libraries.py`, `ui.py` 360° row) →
  **0508** (material picker files, `world.py`, `ui.py` strips, `lock.ALLOWED` if needed) → 0509–0512
- this wave (user-test picks, 0513–0533) – each task's Area line names its files; the order between them is in each
  Status line
- shared append files (`core/functions.py`, `pccheck/checks.py`, `tools/ci_check_pccheck.py` `MIN_LINES_FULL`,
  `__init__.py` module lines, `props.py` additions, `blender/tour.py` new stops): add only; whoever merges second adds one
  more to `MIN_LINES_FULL`.

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 5 Dec 2026. Branch `claude/admiring-faraday-uqrjuk` (the session's own branch,
not `task/0532-…`). Findings only: nothing in `fresing_render/`, `tools/` or `tests/` changed. 0 GitHub runs (every push
`[skip ci]`). No subagents. The private vessel repository was not attached.

**What changed:** `tasks/0532/` – the invented lay line and its scripts:
- `make_lay_line.py` – "LAY LINE" STEP (127 parts, 0.75 MB): 0234's workboat hull (`make_test_sea.deck_shape`), a cable
  reel (barrel r 1.5 m, flanges r 2.4 m, 2.4 m between them), `make_test_tracks.py`'s tensioner scaled x 2, two deck
  rollers, a stern chute (cable on r 3.0 m, 105° of arc), Ø 120 mm cable. No CAD cable: it is drawn in the app.
- `lay_set_up.py` – sets the line up as a user would: Draw cable route (start on the reel, wind it on), Into the sea
  (20 m water, layback 30 m, 40 m on the seabed), the tensioner's two tracks with the cable's joint as speed, an
  animation "Lay" (motor 12 m/min for 10 s). Route "one" = one cable; route "two" = two cables handed over at the
  tensioner.
- `run_line.py` (measure + checks), `checks.py` (bend radii along the cable, rope ↔ cable gap, pads ↔ cable),
  `render_line.py` (the pictures), `run_big.py` (the line inside a big project).
- `results/` – the JSON of every run; `img/` – 5 pictures 2560 x 1440 + 4 crops at 100 %.
- `tasks/0532_page/index.html` – the pick page (7 picks, Copy bar).

### In short (for the owner)

- **One cable from the reel to the seabed works today** as ONE cable item: it starts on the reel (a Drum, 8 layers),
  runs over the tensioner's cable rollers, the deck rollers and the chute (found by the app as ROLLER / CHUTE contacts)
  and hangs into the sea. One pay-out joint drives the reel, the rollers, the tensioner's tracks, the catenary and the
  seabed. The reel's rope meets the cable with **0 mm** gap; the tracks' pads move **8 mm a frame** with the cable's
  8 mm a frame (12 m/min at 25 fps).
- **A user cannot draw it with plain clicks yet** – three faults refuse the route (F1–F3 below).
- **Two cables handed over at the tensioner (route B) are worse:** the second cable was read backwards, its
  touch-down landed under the hull, the reel's fleet angle went from 4.4° to 11.2°, the stripes jump at the hand-over.
- **Missing for a real lay:** the tensioner is not part of the cable (its tracks only follow the speed); MBR is checked
  on rollers / chutes only (not on the reel, the free spans, the catenary); tension is known only at the sea end (top /
  bottom); the vessel sails straight only; layback and bottom tension are one number for the whole lay.
- **In a big project the set-up and Build get slow, not the cable:** Build of the 10 s lay takes 0.6 s alone, 25.7 s
  beside the 11,228-part stress model, 100.5 s beside 0465's 25k ship – Build's pass through the frames looks up every
  object by name (8.3 s for 11,838 lookups) and hides / shows them (5.3 s); the set-up does 19 whole-scene updates.
  The cable's own solve stays 0.03–0.12 s. Task L0.
- ★ Route A (one cable item, completed) – build tasks L0, L1 → L2 → L3, learning set L4 (= 0535).

### 1. One length from the reel to the seabed

**What is shared** (one `FRCable` item, `a_kind` SPOOL + `b_kind` SEA, both already possible together):

| Shared | Where it lives today | State |
| --- | --- | --- |
| Length | the drawn path + what is on the reel (`spool`: 87.9 m on it, capacity 1,789 m) + `sea_mark` | one length ✓ |
| Pay-out | ONE slide joint "Cable <name>" (m paid out) | drives everything ✓ |
| Diameter | `FRCable.diameter` – reel layers, tube, catenary weight | one value ✓ |
| Look / stripes | `cable_looks` read `fr_cable_pay` – the stripes run on from reel to seabed and stand still there | ✓ |
| MBR | `FRCable.mbr` | checked on rollers / chutes only (`kinds.mbr_checked`) ✗ |
| Tension | `paths_sea.numbers` – top / bottom at the sea end | sea end only ✗ |

**What each part draws, and the hand-overs:**

| Piece | Drawn by | Hand-over |
| --- | --- | --- |
| Rope on the reel (layers) | "FR spool <name>" (Geometry Nodes, trimmed by driven lengths) | → the cable where it leaves the reel (`spool.starts`): 0 mm gap, measured |
| Reel → rollers → chute | the cable part's "FR cable" tube (tight-string solver `core/paths.solve_frames`) | → the catenary where it leaves the chute (`catenary.hang_off`, same tangent) |
| Tensioner | its tracks (`tracks.py`), a separate item following the cable's joint | **none** – not a contact; the cable passes it on the two cable rollers |
| Water → seabed | the same tube (`paths_sea.solve`: catenary + laid part) | the seabed moves aft under the ship ("FR seabed motion") |

**How the pay-out drives it:** the cable joint is a motor (12 m/min). The reel turns by table (`joints.set_table`), the
rollers by coupling (5 joints made), the tracks by their one driver, the catenary keeps length mark + paid out − s; with
"Vessel speed: With the lay" the seabed moves aft at the pay-out, so the touch-down stays 30 m behind the chute and the
cable on the seabed grows from 40.0 to 42.0 m in 10 s.

**Measured on the lay line** (4-core web machine, bpy module, Draft import; `results/line_one.json`, `line_two.json`):

| | Route A – one cable | Route B – two cables |
| --- | --- | --- |
| Draw cable route(s) | 1.41 s | 0.96 s |
| Into the sea / tracks | 0.07 s / 0.37 s | 0.04 s / 0.42 s |
| Build "Lay" (251 frames) | 0.57 s | 0.65 s |
| Playing | 4.06 / 4.05 ms a frame | 4.03 / 4.66 ms a frame |
| Layback, angle, top / bottom tension | 30.0 m, 60.2°, 6.12 / 3.04 kN (13.7 kg/m in water) | 27.6 m, 62.5°, 5.70 / 2.64 kN + "bends over the end of 'STERN CHUTE'" |
| Reel fleet angle (warning) | 4.4° | 11.2° |
| Smallest bend along the cable | chute 2.85 m · water 5.97 m · seabed 5.51 m · over the stern 19.8 m | – |

**Faults found (each refuses a route a user would click):**
- **F1** – a free end after a chute: the end is put at `centre + axis × z · r`; with the chute's axis read as +Y that is
  on the *bow* side, and "flip" also flips the side the cable passes the chute – refused both ways. Work-around: an end
  spot aft of the chute (`lay_set_up.end_aft`).
- **F2** – a roller whose top is in line with its neighbours (a roller highway, the tensioner's cable rollers, a chute
  top at roller height) gets a wrap of 0 or a hair below it and is refused as "more than 350° round contact N", where
  it should count as "lifted". Measured on a deck roller: centre −0.1 mm or 0 mm → refused, +0.1 mm → accepted.
  Work-around: click only the chute; reading the drawn cable finds the 4 rollers itself (ROLLER contacts).
- **F3** – a click on the reel's very underside (an underwound reel) makes the "under" wrap a hair below 0: refused the
  same way. Work-around: click the reel's aft face at axis height.
- **Route B** – a cable that starts at a free spot (the tensioner's middle) is read from the CAD tube and its contacts
  came out in reverse (chute → rollers); its touch-down sat 26–31 m forward, under the hull. One joint can be the speed
  of only one cable (PathError), so the second joint must follow the first 1:1 (`joints.set_follows`).

**Three routes:**
- **A – one cable item, completed ★.** Today's item + F1–F3 fixed + the tensioner as a contact kind GRIP (the cable runs
  straight between the pads, the tracks follow; the tension may step there) + MBR and tension along the whole line.
  Cost: as measured above – no new object, no new per-frame work.
- **B – one cable per piece, joined.** Measured worse (above); only worth it for pieces with their own Ø or look.
- **C – a "Lay line" helper on top of A.** A window asking for the stations in order (reel, tensioner, rollers, chute,
  water depth, layback) and building route A; the place for lay-plan numbers (length on the reel vs. route length).
  Later, with the learning set.

**The line inside a big project** (`run_big.py`: the big model imported Draft, the lay line imported beside it, set
up and built as above; then the Build taken off and three live changes. `results/big_*.json`, profiles `*_profile.txt`):

| Project | Parts | Draw route | Into the sea | 2 tracks | Build (251 frames) | Playing | A setting (layback) | Pay-out moved by hand | Diameter | Peak memory |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tracks test model + line | 368 | 2.1 s | 0.10 s | 0.59 s | 0.77 s | 9.6 ms | 0.06 s | 0.03–0.04 s | 0.46 s | 585 MB |
| 0315's stress model + line | 11,719 | 10.0–12.0 s | 2.2 s | 13.1–13.9 s | 25.4–25.7 s | 42–44 ms (one keyed empty alone: 33 ms) | 2.0–2.2 s | 0.23–0.30 s | 2.8 s | 1.1 GB |
| 0465's ship 25k + line | 25,090 | 19.9 s | 4.7 s | 28.4 s | 100.5 s | 138 ms | 4.6 s | 0.50–0.56 s | 5.9 s | 1.8 GB |

What grows with the project (profiles on the stress model) – **none of it is the cable's own work** (its solve is
0.03–0.12 s in every project):
- **Build, 25.7 s:** 22.1 s is the pass through the frames (`flex.read_places`): 8.4 s are Blender's 252 frame changes
  (33 ms each – the same as one keyed empty alone in that project), **8.3 s are 11,838 `bpy.data.objects.get(name)`**
  in `read_steps`' `_back` / `_curves` (0.7 ms each: a search of the whole file per object hidden), 5.3 s hiding and
  showing 11,838 objects. Hiding saved nothing here (33 ms a frame either way). A name map (as `tree_maps`) and hiding
  only when it pays would bring Build near 9 s; 100 s on the ship grows with the square of the part count.
- **Set-up, 28 s:** 16 s are 19 whole-scene updates in `joints._update` (0.85 s each), 11 s of them inside
  `joints._batch`, which always takes the whole-model CAD pose (`_whole_cad_pose`, 10 calls) – 0488's per-chain
  `cad_pose(objs=)` is not used by `paths.py`, `tracks.py`, `spool.py` (`tracks.add` 13.6 s, `draw_cable` 11.8 s).
- **A changed setting, 2.2 s:** two to three full scene updates (~0.5–1 s each at 11k objects; one inside
  `paths_sea.anchor`); the sea maths 0.15 s.
- **Pay-out moved by hand, 0.25 s:** 0.19 s Blender's scene update, 0.05 s the live re-solve of the whole line.
- **Playing, 42 ms:** 33 ms Blender's own frame change in an 11k project; the cable, reel and tracks add 9 ms.

Compared with 0465 (a drawn route's re-solve 2.4–2.8 s in a 46k-part project): the same kind of cost – whole-scene
updates per step –, not the solver.


### 2. What a lay animation needs

| Need | Today | First build | Later |
| --- | --- | --- | --- |
| Lay speed | motor step in m/min ✓, a new step for a new speed | – | ramps between speeds |
| Reel layers going down | ✓ (8 layers, fleet-angle warning) | MBR on the first layer (L3) | level wind on the test model |
| Tensioner moving with the cable | ✓ (pads 8 mm / frame = cable) | GRIP contact (L2) | – |
| Vessel moving | ✓ straight: the seabed moves aft (With the lay / own speed) | – | curved route (L6) |
| Touch-down moving | ✓ when the vessel speed differs from the lay speed | – | layback / tension steps during a lay (L6) |
| Tension shown | ✓ lay data label: top tension, layback, speed (task 0173) | tension at reel, tensioner, chute top, touch-down (L3) | cable coloured by tension |
| Smallest bend | ✓ on rollers / chutes | whole cable (L3) | – |

### 3. Build tasks (file sets) and the learning set

- **L0 – faster in big projects:** one name map in `flex.read_steps` (`_back`, `_curves`, `_again`) and hide only when
  it pays; `joints._batch` with the per-chain CAD pose (`cad_pose(objs=)`, task 0488) for cable, reel and track set-up.
  `blender/flex.py`, `blender/joints.py` (after 0488a's files are free). Measure on the stress model before / after
  (`tasks/0532/run_big.py`, `RUN_BIG_PROFILE=1`). Opus · Medium.
- **L1 – draw a lay line with plain clicks** (F1, F2, F3; the invented lay line as test model `tools/make_test_lay.py`,
  `tests/data/test_lay.step` + `fresing_render/data/`; tests in `tests/test_paths*.py`): `blender/paths.py`
  (`draw_cable`, `_route`, `_wheel_at`), `core/paths.py`. Sonnet is not enough (geometry): Opus · High.
- **L2 – the tensioner as a grip on the cable:** `blender/paths.py`, `core/paths.py`, `blender/tracks.py`, `props.py`
  (a contact kind added at the end of the enum), `ui_paths.py`, `ui_tracks.py`. After L1. Opus · High.
- **L3 – MBR along the whole cable + tension at every station** (label fields `reel`, `tensioner`): `blender/paths_sea.py`,
  `core/catenary.py`, `blender/spool.py`, `blender/kinds.py`, `core/callouts.py`, `ui_paths.py`. After L2. Opus · Medium.
- **L4 – learning set "Lay vessel" (= 0535):** a tour set on the lay line (`blender/tour.py`), `blender/lessons/lay.py`,
  a PC-check line, the guide. After L1 (its steps for L2 / L3 when they are in).
- **L5 (later) – the "Lay line" helper (route C):** new `blender/layline.py`, `ops_layline.py`, `ui_layline.py`.
- **L6 (later) – curved route, layback / tension steps:** `blender/paths_sea.py`, `surroundings.py`,
  `vessel_motion.py`, `animation.py`.

**Learning set "Lay vessel" – outline** (the invented line of this study on the workboat):
1. Import the lay line (127 parts).
2. Draw cable route: click the reel, the chute, a spot aft of it; Wind on the reel → 8 layers, the fleet-angle warning.
3. Into the sea: water depth 20 m, layback 30 m → top tension 6.1 kN in the cable's panel.
4. The tensioner: Add track for both tracks with the cable as speed (L2: Grip).
5. Smallest bend: type 3 m → the warning names the chute (L3).
6. Animation "Lay": a motor of 12 m/min for 10 s, Build & play.
7. The lay data label on the touch-down; a camera under water at the touch-down.
8. Vessel speed: "With the lay" vs. its own speed – the touch-down moves.
9. Render a still of the stern.

**Tested and measured** (4-core web machine, Intel Xeon, bpy module = the venv's Blender 5.2.3; the lay line model;
0315's stress model `tools/make_test_stress.py`, 11,228 parts; 0465's ship at 25k – 23,840 parts – made with `tasks/0465/ship_scene.py --size 25k` from the 0465 branch, not committed here): see the tables above. Pictures: Cycles on the
processor, 2560 x 1440, 16 samples, 81–125 s each (overview 8 samples, 62 s).

**Open points / follow-up tasks:**
- L0–L4 as above, after the owner's picks (page `tasks/0532_page/`). L0 is not tied to the picks: it speeds up every
  hose / cable / track Build in a big project.
- The fleet angle of 4.4° on the lay line is real for its layout (no level wind); the learning set's model could get a
  level wind once 0501's level-wind follower is on a test model.
- Route B's reversed reading is a fault of its own when a user draws a cable from a free spot (L1 may fix it with F1).
- Not measured: a cable on a carousel instead of a reel (the same `spool` path), a sheave instead of a chute as hang-off.
