# 0579a – Screens S1: the core – sizes and styles, glass, brightness, play plan → keys, video fit, a rectangle on a face

**Who:** worker · **Status:** done (0.2.431, 8 Dec) · **Branch:** your own
(`task/0579a-screens-core` or the session's)
**Started by:** lead, 8 Dec 2026 (0579's build table row S1) · **Model:** Opus · effort Medium
**Area:** new `fresing_render/core/screens.py` + new `tests/test_screens_core.py`. Pure Python (no `bpy`, no `mathutils`
– numpy at most), like the other `core/` modules. Nothing else in `fresing_render/` changes.
**Not:** anything in Blender (the screen item, its material, the video carrier, the Screens window – 0579b), the corner
drag modal (0579c), the Screen step / `BLOCK_KINDS` (0579d), the monitor meshes (0579e), the 3D page (0579g, later).

## Why

Study 0579 proved in real Blender how a video plays on a screen (keys on `image_user.frame_offset`, a keyed state
property, one Image per screen for EEVEE, frame rates mapped by time) and wrote the rules as a prototype,
`tasks/0579/screen_core.py` (419 lines) with 14 tests. The owner picked every ★ (table at the top of
`tasks/0579-study-video-on-screens.md`). This task makes that prototype the app's core, so the six Blender builds after
it (0579b–f) share one tested set of rules.

## Facts on `main` (lead, 8 Dec 16:4x – check, don't trust)

- The prototype: `tasks/0579/screen_core.py` – `INCH`, `ASPECTS` (16:9, 16:10, 4:3, 21:9, 5:4, 9:16), `Monitor` +
  `scaled_bezel`, `Glass` + `GLASS` (six types), `Event` / `Plan`, `frame_of`, `video_frame_at`, `plan_keys`,
  `eval_keys`, `video_uv` (fit / fill / stretch), `Rect`, `rect_in`, `fit_in` (largest rectangle of a shape in a
  polygon, L-shapes included), `snap`, `drag_corner`. Tests: `tasks/0579/test_screen_core.py` (run
  `~/venv/bin/python -m pytest -q tasks/0579`).
- The report's rules to carry over: §1 (playback = offset keys, CONSTANT while playing, LINEAR −1 per frame while
  paused; frame rates by time: a LINEAR offset key so a 30 / 60 fps video lands on 30 / 60 video frames per film
  second), §3 (the six glass types' numbers; brightness ★ from the scene's light look: day 2.5, night 1, outdoors /
  sea 6, × a slider 0.25 – 4; states off 0 / standby 1 / video 2 / picture 3), §4 (fit / fill / stretch; the largest
  rectangle of the chosen shape on a face; corners: shape kept, Shift free, snap to the face's edges and corners, never
  off the face), §5 (the monitor maker's rules per style – bezel, depth, chin, stand – that keep their millimetres:
  desktop 7 + 0.25 mm/", HMI 14 + 0.45 mm/", wall TV 6 + 0.12 mm/", pendant 18 + 0.5 mm/", status 8 + 0.5 mm/"), §6
  (Screen step actions: Play from mm:ss · Pause · Go on · Show a picture · Standby · Off; a step has a start, no
  length; `plan_keys` = two keys per stretch + the state as CONSTANT keys).
- `fresing_render/core/screens.py`, `tests/test_screens_core.py` do not exist (checked 16:4x).
- Picks that land in the core: 2 as-is (frames follow the clock; "Make a lighter copy" above 1920 px is a Blender-side
  action in 0579b – the core only gives `needs_lighter_copy(width_px)`), 3 six glass types, 4 glass by kind (matt on HMI
  panels, desk monitors, pendants, status displays; glossy on wall TVs and tablets), 5 auto brightness × slider, 6
  fit-then-drag, 7 fit (black bars) as default, 9 by code, 10 steps now, 12 standby picture by the app.
- **"In pictures" (owner 8 Dec 16:4x):** a picture made outside the animation (Make > Picture, a saved shot) shows
  what the Screen steps show at that frame – one rule everywhere. So the core needs one call that answers "what does
  screen X show at frame f" (state + video frame) from the same plan the keys come from, and a test that it equals
  `eval_keys(plan_keys(plan), f)` on many random plans.

## Do

1. Read the 0579 report's sections 1 – 6 and the prototype + its tests. Make `core/screens.py` from it: clean names,
   docstrings in the app's plain style, type hints, no prototype-only helpers. Keep the prototype's behaviour; where you
   change a rule, say so in the report with the reason.
2. Add what the builds need and the prototype does not have yet: the glass default per screen kind (pick 4); the
   brightness table per light class (DAY / NIGHT / OUTDOOR) and `strength(light_class, slider)` (0579b maps the app's
   light looks onto the three classes – leave a constant with the class names); `shows_at(plan, f)` for pictures (above);
   `needs_lighter_copy(width_px)`; the screen kinds (HMI, desktop, wall TV, pendant / tablet, status display) with their
   default sizes from §5 (HMI 7 / 10 / 15 / 21", desktop 22–27", wall TV, pendant 10", status 4–5"); sizes shown as
   "24″ · 610 mm" (a pure text helper; 0536's `core/units` may format the mm part – use it if it fits without changes).
3. Tests in `tests/test_screens_core.py`: the prototype's 14 carried over, plus: `plan_keys` against `video_frame_at`
   on ≥ 150 random plans (4 frame rates, loops, speeds 0.25 – 4, pauses, jumps); `shows_at` = the keys on the same
   plans; `fit_in` on a rectangle, an L-shape and a thin strip (never leaves the polygon); `drag_corner` keeps the shape
   and never leaves the face; bezels keep their millimetres across sizes (7" HMI 17 mm, 55" TV 13 mm); glass and
   brightness tables complete for every kind / class.
4. Release as CLAUDE.md section 7 says (a new core file: whatever CI's precheck asks; no user-visible change, so no
   guide / tour / PC-check line; CHANGELOG one line).

## Done when

- [x] `core/screens.py` + `tests/test_screens_core.py` on `main`, tests green on GitHub, merged with a version
- [x] report: "In short", any rule changed from the prototype and why, "For 0579b" (the calls it uses), "Open points"
- [x] TASKS.md: this row done; 0579b's row: "brief by the lead (0579a done)"

## Rules

- Only the two new files (+ TASKS.md, this task file, CHANGELOG / version at the release). No `bpy`.
- Invented content only; no screen maker's names or shapes (CLAUDE.md section 6).

## Report (filled in by the chat that did the task)

### In short

`fresing_render/core/screens.py` (pure Python, imports only `core/units`) + `tests/test_screens_core.py` (31 tests,
~7 s on the 4-core web machine). The prototype's rules carried over, plus the kinds with their sizes, glass by kind,
brightness per light class, `shows_at` for pictures, `needs_lighter_copy`, `size_text`, `mmss` / `seconds_of` and the
Screen step's action list. Checked: `plan_keys` against the exact rule on 200 random plans (frame rates 24 / 25 / 30 /
60 video in 24 / 25 / 30 films, speeds 0.25 – 4, pauses, jumps, loops, first frame 0 / 1 / 37) and on the six fixed
frame-rate cases; `shows_at` = Blender's evaluation of the keys on 150 random plans × 25 frames; `fit_in` on a
rectangle, an L, a 1 m × 20 mm strip and 25 random L-faces; `drag_corner` on 300 random drags (on the face, opposite
corner fixed, shape kept when asked).

### Rules changed from the prototype (and why)

- **Rounding of a keyed int:** the prototype's `eval_keys` used Python's `round` (halves to even). Blender's F-curve
  of an int property rounds `floor(x + 0.5)` (`FCURVE_INT_VALUES`), so `eval_keys` does that now – a half frame that
  went to the even video frame now goes up, as Blender does (test `test_eval_keys_rounds_halves_up_as_blender`).
- **`fit_in`'s margin** took 2 × margin off the height only (on a 16:9 screen the sides kept 1.8 × the margin, and
  the margin could be missed when width bound). It now keeps the margin on every side (the rectangle shrinks about its
  centre to `min(h − 2m, (w − 2m) / aspect)`); `face_margin(poly)` = 4 % of the face box's short side (report §4).
- `fit_in` refines 6 rounds instead of 4, and the grid step is per axis (a thin strip's y step was the x step).
- Steps at the same moment keep their order (the prototype's sort was by time only – also stable, now explicit); an
  unknown action raises `ValueError` instead of being ignored.
- Names: action ids `PLAY / PAUSE / GO_ON / PICTURE / STANDBY / OFF` (`ACTIONS` with their titles), kinds
  `HMI / DESKTOP / TV / PENDANT / STATUS`, glass ids upper-case, fit `FIT / FILL / STRETCH` – ready for Blender enums.
  `Monitor.describe` → `sizes_mm`; `scaled_bezel` (prototype-only) dropped – the test works the scaled number out.

### For 0579b

- New screen: `Monitor(default_size(kind), ASPECTS[DEFAULT_ASPECT[kind]], kind)`, glass `GLASS_BY_KIND[kind]`
  (`FACE_GLASS` on a picked face), `GLASS[id]` → Principled numbers. Size text: `size_text(inches)`.
- Brightness: `strength(light_class, slider)` – map each light look onto `DAY / NIGHT / OUTDOOR` (`LIGHT_CLASSES`);
  the material multiplies by state > 0 (`OFF / STANDBY / VIDEO / PICTURE` = 0 … 3, `STATE_TITLES`).
- Keys: `Plan(film_fps, video_fps, video_frames, film_frames, first_frame, loop, events=[Event(at, what, video_at,
  speed)])` → `plan_keys(plan)` = (offset keys, state keys), each `(frame, value, "LINEAR" | "CONSTANT")` with the
  image's `frame_start` = `first_frame`. A screen is off before its first step: the start state ("standby" /
  "playing" at the animation's start) is an `Event(0, …)`.
- Pictures and the Screens window: `shows_at(plan, frame)` → `Shown(state, video_frame)`.
- Video: `video_uv(screen_aspect, video_aspect, FIT)` (texture extension CLIP for the bars); `needs_lighter_copy(w,
  h)`; `mmss` / `seconds_of` for "Play from m:ss".
- Face: `fit_in(outline, aspect, margin=face_margin(outline))` → `Rect` in face-plane metres; 0579c:
  `drag_corner(rect, k, to, outline, aspect or None, tol)` → `(Rect, how)`.

### Measured

`fit_in` on an L-face: ~0.13 s (pure Python, 4-core web machine) – fine for a click; a drag step (`drag_corner`)
~1 ms. GitHub: see "Runs" below.

### Open points

- **Tablets:** the PENDANT kind starts with matt glass; pick 4 says glossy for tablets. A separate TABLET kind (glossy)
  or a choice in 0579e's maker – the lead decides with 0579e's brief.
- `snap` only snaps to straight horizontal / vertical face edges (as the prototype; the rectangle is axis-aligned in
  the face frame); a slanted edge of the face is still respected by the clamp, not snapped to.
- `fit_in` is a grid search: the largest rectangle on unusual faces (many notches) is "the largest found", not proven
  the largest.

### Runs

1. `[full run]` 48099143297 (7e82ace): one job red – real app machines, `renderstop`'s **control** (Blender's own
   render stopped 3.71 s after a real Esc, limit 3 s, one sample 4.14 s on that runner). Not this task's code: re-ran
   that job – green.
2. After the claim (0.2.431), merge of `main` + version: run 48118912243 went **full**, not catch-up (`main` brought
   a change to the package's `__init__.py`). One job red: the PC check did not finish within 25 minutes (37 min on an
   AMD EPYC 7763, usually 24). Re-ran that job.

No subagents (a 2-file pure-Python task; the 200 random plans and 300 random drags stand in for an independent
tester – skipped by the saving-usage rule).
