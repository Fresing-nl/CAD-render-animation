# 0409 – Cable-lay line round 2, drum side: no kink at the groove (fleet angle), drum layers ride over crossings

**Who:** worker · **Status:** done – 0.2.321 (2 Dec) · **Branch:** `claude/affectionate-turing-nnsn4y`
**Started by:** lead, 29 Nov 2026 (0374's open points 3, 4) · **Model:** Opus · effort High (+ an independent tester)
**Area:** Flex + Paths, drum side: `blender/spool.py`, `core/spool.py`, `blender/paths.py` (only where a cable enters a
drum's groove), `core/paths.py` if the read-back needs it, their tests, 0080's tables, the drum tour stops, the guide's
drum parts. **Not:** the sea side (0408, merged), kinds / looks, `core/sea.py`, `surroundings.py`, `demo.py`.
**Private vessel:** never in this repository (as 0408).

## Goal

A wire rope or cable onto a drum looks like a real one: it eases into the groove without a kink at a fleet angle, and
the layers ride over the crossings (Lebus half-pitch nesting) as a real spooled drum does.

## Read first

`tasks/0374-cable-lay-line-fixes.md` row G and H, its **Open points 3 and 4**; `tasks/0080-*.md` (drum and carousel
spooling, its tables); 0408's report (which exactness checks it kept and how).

## Do

1. **Fleet-angle ease** (point 3): the ease into the groove over ½ r that 0374 tried broke 5 exactness checks (the
   read-back, the drum's helix, the sea hang-off). Make the checks compare with the eased drawing (the ease is part of
   the drawn path, so the read-back reads it back) – not looser tolerances. Each of the 5 checks named in the report with
   its old and new number.
2. **Drum layers over crossings / Lebus nesting** (point 4, ~1 day per 0374): each layer sits in the grooves of the one
   below, crossing over at the half-pitch, the layer change at the flange as on a Lebus drum. 0080's tables and the drum
   tests' numbers change – update them with the reason per number.
3. **Speed:** the drum's frame cost on `test_spool.step` and the public demo stays within +10 % (before / after,
   best of 2 × 40 frames); spooling a full drum stays under ~2 s of window stop.
4. **Old projects:** spool ropes and layers are derived – rebuilt, never upgraded.

## Done when

- [x] Every point done or a report line saying why (no silent drops)
- [x] Before / after pictures of a fleet-angle entry and a three-layer drum (test models only) in `tasks/img/0409_*`
- [x] Guide's drum parts + tour stop where visible; full suite green (also on GitHub)
- [x] Report filled in (Owner's check for his private demo's drums), merged with the version claim, released

**Running beside it now (1 Dec 22:xx – one owner per file; replaces the older block below, which stays for its file
history; check `git branch -r` and `tasks/MERGING.md` first – a task that has merged frees its files):**
**The repository moved to `Fresing-nl` on 1 Dec. Until 0384 has merged, `tools/ci_status.py` on `main` still calls
`smholte/cad-render-animation`, which a web session's proxy refuses (claim, run status, logs).** Do your local work
first; **before your first `tools/ci_status.py` call, merge `origin/main` into your branch once
`git show origin/main:tools/ci_status.py | grep -c Fresing-nl` prints more than 0** (if it prints 0, keep working
locally and check again later). 0384 changes only address lines (in `learning.py` and `ui.py` among your files) – a
conflict there: take 0384's line.
**0384** org move steps 10–11, merges first (address lines: CLAUDE.md, docs, `core/repo.py`, `about.py`, `updates.py`,
`outputs.py`, `installed_apps.py`, `core/house_*.py`, `core/toolbox.py`, `core/tbf/`, `learning.py`, `ui.py`, the
installer, `tools/ci_*.py`, `tools/build_site.py`, `tools/assets_check.py`, `site/`) · **0342** import options
(`importer/runner.py`, `step_reader.py`, `step_meta.py`, `build.py`, `import_settings.py`, `core/import_options.py`,
`reimport.py`, `settings_store.py`, `ui_settings.py`) · **0397** Sea S0 (`surroundings.py` hull foam, `core/sea.py`) ·
**0409** drum side (`spool.py`, `core/spool.py`, `paths.py`, `core/paths.py`) · **0422** animation edits
(`animation.py`, `ui_motion.py`, `ops_motion.py`) · **0424** lifting (`lifting.py`, `lifting_zones.py`,
`core/lifting_zones.py`, `core/lifting_path.py`) · **0434** learning sets (`tour.py` sets, `tools/tour_versions.py`) ·
**0435** PC check orbit (`pccheck/stress.py`, `pccheck/orbit_child.py`) · **0445** queue (`queue.py`,
`ops_queue_schemes.py`, the queue rows of `ui.py`) · **0446** lessons (`lesson.py`, `highlight.py`, `lessons/`) ·
**0447** Learning hub (`learning.py`, `ops_learning.py`, `ui_tour.py`, `ops_tour.py`, `hub_progress.py`) · **0448**
start + set-up (`first_setup.py`, `locations.py`, `core/locations.py`, `ui_setup.py`, `ops_setup.py`, `panels.py`,
`backups.py`, `core/backups.py`, `ops_backups.py`) · **0449** Client view (`lock.py`, `ui_left.py`, `quiet.py`,
`ops_workspace.py`) · **0451** product video (`product_video.py`, `ops_product_video.py`) · **0452** pictures
(`cameras.py`, `states.py`, `weather.py`, `ops_scene.py`, `ui_weather.py`) · **0453** engineer points (`ops_tracks.py`,
`tracks.py`, `weld_symbols.py`, `core/workspaces.py`, `ui_waycover.py`, `ops_waycover.py`, `place.py`) · **0454** sales
points (`ui_web3d.py`, `web/fr_page.js`, `demo_park.py`, `ops_demo.py`, `usage.py`, `ui_usage.py`,
`core/web3d_env.py`) · **0459** house looks (`logic.py`, `ui_top.py`) · **0461** G43 (`gcode.py`, `core/gcode.py`,
`core/toolchange.py`) · **0462** CNC Check (`ops_doublearm.py`, `rotary.py`, `ui_gcode.py`, `ui_machining.py`,
`ops_toolpath.py`) · **0463** Save as (`project_name.py`) · **0469** what a joint moves (`joint_show.py`;
`pccheck/stress.py` after 0435).
**Shared, additive only:** `props.py` (0342, 0422, 0451's index names), `pccheck/checks.py` (0435, 0461),
`core/functions.py`, `ui_topbar.py` (0447), the guide, the function list, CHANGELOG. **Waiting, not started:** 0460
(after 0422), 0450 (after 0434), 0468's T2–T6, 0467, 0287, 0360, 0370 – do not touch their planned files beyond your
Area.

**Running beside it (29 Nov 22:3x – check `git branch -r` and `tasks/MERGING.md` first; a task below that has merged
frees its files):** **0357** assets P3 (`ui_settings.py`, `prefs.py`, `assets.py`, `ops_assets.py`, `ui_assets.py`,
`core/assets_view.py`, `tour.py`, `gpu_choice.py`, `__init__.py`) – holds the version claim · **0381a** hide_viewport
(`handlers.py`, `joints.py`, `logic.py`, `states.py`, `machining.py`, `measure.py`, `surroundings.py`, `lifting.py`,
`lifting_path.py`, `lifting_zones.py`, `welds.py`, `weld_cad.py`, `pccheck/stress.py`) – done, waits for the claim ·
**0382** 3D page light (`web3d.py`, `web3d_env.py`, `core/web3d_env.py`, `web/fr_page.js`, `web/fr_tools.js`) – done,
waits for the claim · **0398** coolant idle cost (`liquid.py`, `pccheck/stress.py`) · **0399** small follow-ups
(`setup_crane.py`, `ops_motion.py`, `tools/make_test_mill.py` + the test-mill STEPs, `tools/machine_parts.py`) ·
**0400** CI (`.github/workflows/tests.yml`, `tools/ci_*.py`) – done, waits for the claim · **0397 → 0401** Sea S0 / S1
(`surroundings.py`, `core/sea.py`) after 0381a · this wave: **0408** cable-lay sea side (`core/catenary.py`,
`paths_sea.py`, `paths.py`, `core/paths.py`, `core/flex_fit.py`) → **0409** drum side (`spool.py`, `core/spool.py`,
`paths.py` drum entry) · **0410** picker names (`ui_material_picker.py`) · **0411** hunt 10 (no code) · **0412** Lifting
L7 (new `lifting_plan*` / `lifting_drawing` / `dxf` files, `ui_lifting.py`; `lifting_zones.py` after 0381a) · **0350a**
old-project cleanup (`gcode.py`, `toolchange.py`, `props_scale.py`, `weather.py`, `workspaces.py`, `waycover.py`,
`ops_waycover.py`; `handlers.py`, `joints.py`, `machining.py` after 0381a) · **0359** assets P6 (`assets.py`,
`ops_assets.py`, `ui_assets.py`, `assets_looks.py`) after 0357 · **0358** assets P4 (`installer/`, `tools/build_release.py`,
`tools/release_tools.py`, new `assets_install` files; workflows after 0400). **On Monday 30 Nov 0340** (import + looks:
`importer/`, `build.py`, `core/part_types.py`, `materials.py`, the import popup) starts.
Shared files only additively, each in its own spot: `props.py`, `core/functions.py`, `pccheck/checks.py`, `ui_topbar.py`
(one entry each), the guide. Whoever merges second updates its branch to `main`; one merge at a time via
`tasks/MERGING.md` (CLAUDE.md section 2).

## Design (worker, 1 Dec 2026)

**Ease (point 1)** – on the *straight's* side, not the arc's: `core/paths._Chain.polyline(ease=K)` puts K points on
each end of a straight that meets an arc (and on the start's end when the start has a direction: a spool's wound rope,
`start_dir` / `start_radius`). Over e = max(r/2, 3.95 tan β r) (≤ a third of the straight) the cable is
P(σ) = A + σ d + e f(σ/e) (t − (t·d) d)/(t·d), f(x) = x − 6x³ + 8x⁴ − 3x⁵ (`ease_curve`): it leaves the arc along the
arc's own direction with no bend, joins the straight with no bend, lies between the straight and the groove's plane.
Arcs, touching points, wraps and the straights beyond e are exactly as solved, so the read-back's arcs stay in their
planes (why 0374's arc-side ease broke them). `s` is the eased curve's length. The app passes `ease=paths.EASE` (8) in
`_solve_item`, the drawn route (`_route`) and the sea cable's `_Arrive` (`paths_sea`: the points of the wheels a sea
cable has left are counted from the total, so their straights' eases go onto the catenary as their arcs' points do).
`spool.start_ease` gives the wound rope's direction and radius at the leave point.

**Riding layers (point 2)** – `core/spool._Ride` (`Spool.ride`, default True; False = before). A layer's place along
the axis is `c[k] + going[k] * hand * lattice(phi)` (lattice: one pitch per turn, evenly in a spiral groove, only in
the crossover zones on Lebus), carried on beyond the layer, so layer k + 1 knows where the turns below it lie at every
drum angle; its radius is R(k, phi) = r1 + Σ d sqrt(1 − (x_j / pitch)²) (x_j: distance to the nearest turn below).
Lebus: each layer after the first starts in the first valley next to the flange (the climb moves it over with the
square of the climb's share) and so nests in the parallel zones and rides over one turn in each crossover zone.
Pieces: nodes at the crests / valleys and zone edges, ≤ 15° (`RIDE_STEP`) and ≤ 1 % radius change (`RIDE_SHARE`;
climbs `SHARE`), radius linear between, then each point moved out so every piece is as long as the curve
(`_shortfall`: the rope was 1e-4 short, now ~1e-6). `ride_radius`, `layer_radius` (= the valley), `wound_at` reads a
CAD coil's (a, r) against the valley radii, `stack`'s solid = the top full layer's highest rope middle + d/2.

**Subagents:** one independent tester (writes `tests/test_drum_side_0409_independent.py` from a spec, no code).

---

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web (worker session), 1–2 Dec 2026, branch `claude/affectionate-turing-nnsn4y`.
Version 0.2.321.

**What changed:**
- **Point 1, fleet-angle ease** (`core/paths.py`: `ease_curve`, `ease_reach`, `_Chain.polyline(ease=, start_dir=,
  start_radius=)`; `solve` / `solve_frames` pass them on; the app: `paths.EASE` = 8 points per eased end in
  `_solve_item`, the drawn route and the sea cable's path, `spool.start_ease` = the wound rope's direction at the leave
  point). The ease sits on the **straight's** side: over e = max(r/2, 3.95 r tan β) (≤ a third of the straight) the
  cable leaves the arc (or the wound rope) along its own direction and bends onto the straight with no corner at
  either end (a quintic, f'' = 0 at both ends), between the straight and the groove's plane, at most 0.2 e tan β off
  the straight. Arcs, touching points, wraps and the straight beyond e are exactly as solved – why 0374's checks of
  the read-back, the drum's helix and the sea hang-off need no change now (0374's ease bent the arc's end out of its
  plane). Lifted wheels: their straights' eased points are spread with the wheel's own (`_spread_lifted`).
- **Point 2, layers ride over crossings / Lebus nesting** (`core/spool.py`: `_Ride`, `Spool.ride` (False = before),
  `ride_height`, `ride_radius`; `wound_at` reads a CAD coil against the layers' valley radii; `stack`'s solid = the
  top full layer's highest point + d/2; `polyline` draws a layer's own pieces as one stretch, keeping a point at every
  corner over 2°). A layer k + 1 lies `d sqrt(1 − (x/pitch)²)` above the turns of layer k at the same drum angle (x:
  the distance along the axis to the nearest of them): a whole d over a crossing, d cos 30° in a valley. Spiral
  groove: two crossings per turn. Lebus: each layer nests half a pitch over the one below (valleys in every parallel
  zone, one turn ridden over in each crossover zone); at the flange the climb moves the rope over into the first
  nesting place (with the square of the climb's share) and rises over the turn beside it (`sqrt(d² − x²)`). Pieces
  ≤ 15° and ≤ 1 % radius change where it changes, then every point moved out so each piece is as long as the curve
  (the rope came out 1e-4 of its length short; now 1e-6).
- **The app** (`blender/spool.py`): the drum's tables are thinned to 0.5 mm at the leave point (`thin`, `THIN`; the
  CAD pose's key kept exact), `fr_spool_ride` on a spool item (a stamp, `tests/data/compat/fields.json`): a drum drawn
  before 0409 keeps its tables, rope and layers until it is set up again (a setting changed, Read it again) – never
  rebuilt by itself, so a built animation is not taken off by opening an old project.
- Guide (Drums and carousels: the riding layers and the ease; the status line's numbers; `panel_spools.png`,
  `view_spools_full.jpg` again), tour stop `spool` text, tour check of `cables` (the drum's turn per metre on layer 3),
  function list `offshore.spool` / `offshore.cables` `changed=`, CHANGELOG.

**The checks that compare with the eased drawing** (old → new; each named):
1. `test_paths.py` `arcs` / `check_on_seats` (5 tests use it) – "the rings within 1 mm of a seat are the wheel's":
   the first eased ring lies 0.50 mm off the seat (0.84 mm at the luffed frame) → `on_seat`: the run within 1 mm less
   its end rings more than 0.25 mm off. The arc's own rings: still within 0.5 mm (they are at 6e-8 m).
2. `test_paths.py` `check_straight_past` – "every step ≥ 5 % of the longest" (the lifted wheels' points spread) →
   "every step ≥ 1 mm" (the eased points lie e/8 ≈ 12 mm apart, the lifted ones up to 1.9 m).
3. `test_paths.py` `test_a_sheave_the_cable_lifts_off` – the free end "last chord = 1.55 m" → measured from the point
   before the last straight's eased points (no ease there: they lie on it, checked to 0.01 mm).
4. `test_paths.py` `test_a_thicker_cable_lies_higher` – as 1 (seat + 8 mm).
5. `test_paths.py` `test_a_sheave_the_cable_lifts_off` "further still: the same straight" – was failing by 0.29 m
   because the eased points sat on the lifted wheel's point; fixed in the code (`_spread_lifted`), the check unchanged.
0374's five (read-back of a drawn cable, the drum's helix, the sea hang-off: `test_flex_drawn*`, `test_paths_core`,
`test_paths_independent`, `test_paths_sea*`, `test_cable_*_independent`) pass unchanged.

**Numbers that changed with the riding layers** (reason: the layers lie further out where they cross):
- Test drum (test_spool.step): wound read from the CAD 49.6 → 50.0 m, holds 201.5 → 207.3 m; `test_spool.py` wound
  estimate now adds the mean riding height (0.9566 d instead of 0.866 d for layer k: + k · 0.0906 d).
- Winch drum (test_paths_a.step): wound 39.70 → 40.00 m (estimate 40.003 m from the mean riding height); 1 m off
  layer 3 turns the drum 226° → 222° (mean radius 0.2536 → 0.2579 m); the leave radius 0.2536 ± 1 mm → 0.2536 …
  0.2600 m.
- The drum's turn against an exact reference: 0.01° → 0.5 mm at the leave point (0.1° on the test drum) – the table
  thinned for the frame cost (below); unthinned the table is within 1.6e-4 rad (spiral) / 6e-5 (Lebus) of exact, and
  the path within 1e-6 of its length of an independent riding model (stepped every 0.05°).
- Lebus layers after the first run up to half a pitch shorter (they start nested); a Lebus climb's pieces 2 … 8.5 mm
  (were 7 … 8.5); the tests of the old constant-radius model run with `ride=False` (`test_spool_core`,
  `test_spool_independent` part 1 – named there), the app tests against an independent riding reference
  (`test_spool_independent.RideRef`).
- The lifting drum table (`core/lifting_reeve.drum_table`, test `test_lifting_hang_independent`
  `test_drum_table_winds_falls_times_hoist`): its `outside` is now where the top layer rides highest (r1 + k d), so the
  step check's lower bound is the nested valley (r1 + k d cos 30°) instead of `outside − d/2`.
- No two turns closer than d (touching): before 0.866 d (the old model let them sink in), now ≥ 0.995 d on the
  default drums (spiral and Lebus, 90° climb).

**Tested and measured** (4-core web machine, Linux; other jobs on it at times):
- Speed, best of 4 × 40 frames, the same session, before (origin/main) and after interleaved: **public demo** (crane
  drum, 485 table keys after thinning; 195 before) 7.87 / 7.99 → 7.91 / 7.93 ms a frame; **test_spool.step** (spiral)
  1.63 / 2.03 / 2.03 → 2.00 / 1.66 / 2.25 ms – within the machine's noise (±10 % between runs of the same code). A
  Lebus variant of the test drum: +20 % with the full table (6,500 keys); the keys are what costs (thinned to 500: back
  to before). Setting a drum up (the window stop): test drum 0.03 → 0.40 s, Lebus 0.11 → 0.64 s, the demo's drum 0.3
  → 0.45 s (the whole drum wound and drawn, < 2 s).
- Locally green: test_spool*.py, test_paths*.py, test_cable_lay_0374_independent, test_cable_sea_side_0408_independent,
  test_flex_drawn(_independent), test_copy, test_model_update_cables, test_paths_update_same, test_drum_side_0409
  (new, the app), test_drum_side_0409_independent (new, 123 tests), PC check lines motion.spool, motion.paths,
  motion.drawn.

**Independent tester** (subagent, wrote `tests/test_drum_side_0409_independent.py` from a spec, no code): 123 tests, 12
faults. Fixed by the worker: Lebus nesting was not by the parallel zones when a layer started mid-zone (radius 0.84 mm
off the model, pitch 1.2 d); Lebus climbs cut into the turn beside them (0.68–0.96 d) – the climb now rises over it;
a spiral climb of 0 jumped by d; a missed crest inside a piece. Kept as KNOWN FAULTS held to today's size (open
points 1–3); the two table-error tests settled at 3e-4 rad.

**Open points / follow-up tasks:**
1. A layer above a **climb** rides on the layer below's pattern, not on the climbing rope: spiral pitch = d 0.969 d;
   a Lebus climb of 180° 0.63 d (default 90°: ≥ 0.995 d). `test_KNOWN_FAULT_spiral_…`, `LEBUS_CLIMB_HELD`.
2. Lebus with a **20° crossover** and pitch = d: 0.954 d at a zone's edge (the height is worked out at the same drum
   angle only). `test_KNOWN_FAULT_lebus_narrow_crossover_…`.
3. Where a Lebus climb rolls over the turn beside it the rope's slope has a corner (up to ~50° over a few mm).
4. A Lebus drum's tables cost per key: a big Lebus drum with many layers may cost more per frame than before (+20 %
   on the test drum unthinned; thinned to 0.5 mm it was within noise).
5. Old projects: a drum keeps its pre-0409 drawing until it is set up again; a typed or read wound length keeps its
   metres (Read it again gives the riding length).

**Owner's check** (after Update now to 0.2.321):
1. Help > Make test tour project, stop **Drum and carousel spooling**: play it; when the drum is full, zoom onto it –
   the outer layers show a gentle ripple where they cross, no wire sinks into the one below; the wire leaves the drum
   towards its sheave in a smooth bend.
2. In your private cable-lay demo (Lebus / spiral drums): select a drum in 4 Motion > Drums and carousels and change
   **Grooves** there and back once (that draws it again the new way), then play: the layers lie on each other and the
   wire eases onto its first sheave. Tell me if a frame plays slower than before.

**GitHub runs:** 1. `[full run]` 46763047928 red: group 1 (0159's grid test compared a drawing piece by piece –
riding drums draw a layer as stretches: it now compares plain helix drums) and group 6 (`tour_versions.json` not
recorded). 2. `[full run]` 46785441078 red: group 10 only (the lifting drum table's step bound, above). 3. `main` merged
(0384's move), `[full run]` 46816798610 green (30 jobs, 84 min while many tasks ran). 4. Claim 0.2.321 (waited 1 h 50 min behind 0446, 0459, 0448, 0435), `main` merged + version: 46843457052 ran **full**, not a catch-up – the `changed=` stamps of the two function entries count as code for the catch-up check (only `since=` does not) – its only red job was the `renderstop` control (Blender's own render stopped by a real Esc in 3.86 s against 3 s, task 0444's test, on a runner at 30 min for an 11-min group); the failed jobs re-run once: green. 5. Fast-forward → reuse run 46852812251: release v0.2.321 published, the Windows update check and Offer green. **6 runs in all** (2 red full runs of my own, 1 timing flake re-run).

**Subagents:** one independent tester (above). Its faults were fixed by the worker, the tests renamed / held as said.
