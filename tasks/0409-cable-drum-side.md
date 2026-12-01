# 0409 – Cable-lay line round 2, drum side: no kink at the groove (fleet angle), drum layers ride over crossings

**Who:** worker · **Status:** running (1 Dec 23:xx) · **Branch:** `claude/affectionate-turing-nnsn4y`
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

- [ ] Every point done or a report line saying why (no silent drops)
- [ ] Before / after pictures of a fleet-angle entry and a three-layer drum (test models only) in `tasks/img/0409_*`
- [ ] Guide's drum parts + tour stop where visible; full suite green (also on GitHub)
- [ ] Report filled in (Owner's check for his private demo's drums), merged with the version claim, released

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

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
