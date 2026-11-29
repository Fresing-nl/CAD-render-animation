# 0408 – Cable-lay line round 2, sea side: the catenary's start never jumps, noisy CAD cables read, the seabed corner rounded

**Who:** worker · **Status:** running · **Branch:** `claude/beautiful-shannon-6xm87h` (the web session's branch)
**Started by:** lead, 29 Nov 2026 (0374's open points 1, 2, 5 – the owner's main goal is the cable-lay line) ·
**Model:** Opus · effort High (+ an independent tester helper, as 0374)
**Area:** Flex + Paths (cables), sea side: `core/catenary.py`, `blender/paths_sea.py`, `blender/paths.py` (only the
leave point / free bend / reading parts), `core/paths.py`, `core/flex_fit.py` (reading a CAD cable), their tests, the
cable tour stops (own spots), the guide's cable parts.
**Not:** the drum side – the groove entry (fleet-angle ease) and drum layers are **0409** (after this task); hose / cable
kinds and looks (`core/flex_kinds.py`, `cable_looks.py`, `ui_flex.py`); `vessel_motion*`, `vessel_work.py`,
`core/sea.py`, `surroundings.py` (Sea lane: 0397 / 0401 – the new sea's cables follow in 0403); `demo.py`; `clash.py`.
**Private vessel:** never in this repository. Use the public demo "Vessel in a wind park", the 0229 stand-ins or a small
test model made in the test. The owner checks his private demo afterwards (Owner's check line).

## Goal

A cable into the sea behaves right in the three cases 0374 left open, without breaking the exactness checks the
read-back, the drum's helix and the sea hang-off rely on.

## Read first

- `tasks/0374-cable-lay-line-fixes.md` – rows A, B, H and its **Open points 1, 2, 5** (and why 3 broke 5 checks).
- `tasks/0172-*.md` open points #1 / #2 (where rows A and B came from).
- The `test_KNOWN_FAULT_…` tests named below.

## Do

1. **The catenary's start never jumps** (0374 open point 1): where the free bend switches on or off (the cable becomes
   "short", or the leave point comes up through the floor) while a gutter tips through flat, the start still jumps 3–7 m
   in one frame. Make the switch continuous over a few frames (a blend between the two solutions, or the rule over time
   0374 used for the leave point). `test_KNOWN_FAULT_tipping…_free_bend_switches` becomes a passing test: no frame-to-
   frame jump of the start above ~0.3 m at 25 fps on 0374's tipping case.
2. **Row H with noise** (point 2): a spline with 20 µm noise reads 3.3–5 mm off (aim ~2 mm), 0.1 mm noise is refused, a
   coil from a coarse faceted tube (rings every 3 cm) is refused (5.7 mm). Read them: smooth before fitting (or fit
   rings, not vertices), with a test per case. A CAD cable at **Draft** quality should read; if it cannot, the message
   says "try Normal" in plain words. Measure on the stress model's cables if any, else on made test cables.
3. **The seabed corner** (point 5): the corner where a free bend is cut at the seabed (`test_KNOWN_FAULT_…kinks`, 49°)
   is rounded, and the piled hang beside it too. The cable on the seabed looks laid, not folded.
4. **The read-back, the helix and the sea hang-off stay exact:** the checks 0374 point 3 broke must still pass untouched
   (name them in the report). If a point here needs one of them changed, stop that point and say why.
5. **Speed:** the 0374 numbers hold – no window stop above ~2 s on a sea-state re-bake of the public demo; the cable
   frame cost on the public demo the same or lower (best of 2 × 40 frames, before / after).
6. **Old projects:** derived cable shapes are rebuilt, never upgraded (CLAUDE.md section 6). If a saved setting is
   added it goes into 0352's format list.

## Done when

- [ ] Every point done or, if a point turns out wrong or much bigger, a line in the report saying why (no silent drops)
- [ ] Both KNOWN_FAULT tests turned into passing tests; the independent tester's tests written from this brief pass
- [ ] Guide's cable parts + tour stops updated only where something visible changed; full suite green (also on GitHub)
- [ ] Report filled in (Open points for **0409**, Owner's check for his private demo), merged with the version claim,
      released (CLAUDE.md section 7)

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

## Design (worker, 29 Nov 2026 – the interfaces the independent tester writes against)

Pure NumPy, metres / radians, as today.

1. **Start never jumps** – `core/catenary.hang_off_steady(...)` keeps its signature and result keys. New: along
   neighbouring frames the free bend's turn is eased over time like the leave point (0374's `_slide`): it changes by
   at most a bounded amount per frame plus what the wheel / the length moved, so `res["T"]` (the catenary's start)
   moves no more than ~0.3 m between neighbouring frames beyond what the wheel itself moved. A moment that stands
   still long enough ends on its own answer (as `hang_off` gives it). `hang_off` (one moment / no time) is unchanged
   in what it answers.
2. **Noisy / coarse CAD cables** – `core/paths.read_cable(points, radius, rounds)` and `core/paths.centreline(verts,
   tris)` keep their signatures. A spline with 20 µm noise reads within ~2 mm; 0.1 mm noise reads; a coil from a
   faceted tube with rings every 3 cm reads (`centreline` of such a tube, then `read_cable`). What still cannot be read
   is refused in words, never an exception; a refusal of a tube that looks coarse says "try Normal" (the import
   quality) in plain words.
3. **Seabed corner** – `hang_off` / `hang_off_steady` results get two new keys: `bend_turn` (F,) the free bend's whole
   turn (rad) and `bend_len` (F,) its length (m). Where the free bend reaches the seabed it no longer stops there
   pointing down: a second, reverse turn of the same radius (`bend2`, rad) brings it onto the seabed level, and – for a
   piled cable – a straight drop between the two turns. `bend_points(res, n)` draws the whole of it (n points of equal
   turn / length, ending exactly at `res["T"]`, the catenary's start; arc lengths from the wheel's leave point up to
   `bend_len`). `res["bend"]` stays the first turn (as `kink`). Drawn with a point per 0.5° of `bend_turn`, no turn
   between neighbouring drawn points of the wheel's arc, the bend and the catenary's first points is above ~4°.
4. Exactness checks of 0374 point 3 untouched; old projects: nothing saved changes (derived shapes only).

---

## Report (filled in by the chat that did the task)

**Chat / date:**

**What changed:**

**Tested and measured** (name the machine and the model):

**Open points / follow-up tasks:**

**Owner's check:**
