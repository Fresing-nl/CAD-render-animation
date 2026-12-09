# 0564 – Moving the 3D view: zoom into what the pointer is on, turn around it, and a way home

**Who:** worker · **Status:** can start (7 Dec 2026) – `ui_header.py` only after **0557** has merged, `hover.py`'s ray
only as **0561** leaves it (see "Running beside it") · **Branch:** your own (`task/0564-view-navigation` or the session's)
**Started by:** lead, 7 Dec 2026 16:4x (the owner's words + his picks in a box, 16:5x) · **Model:** Opus · effort High
**Area:** new `fresing_render/core/view_nav.py` (the maths, no Blender – pytest), new `fresing_render/blender/view_nav.py`
(the pivot under the pointer, the double-click, Home, its own keymap items – **not** in `lock.py`), one `register`
line in `fresing_render/__init__.py`, `blender/ui_header.py` (`FRESING_OT_view_whole` only: the clip fix + the Home
reuse – after 0557), `blender/keys.py` (`_view_rows` only: Settings > Keys "Move the view"), a pytest + a real-app test,
the user guide (`#whole-model` + a new anchor), the tour stop, the PC check (one new line), the function list.
**Not:** Settings switches (`prefs.py` / `ui_settings.py` – **0525** adds them after 0481a, its brief got a Lead's
addition); `lock.py` (five branches are in it); `view_start.py` (0557 is in it – only if step 1 proves 0519's
"Zoom to Mouse Position" is lost at a restart, then after 0557 merges, using 0557's own-file pattern); the click pick
(0553a–d); view cube / CAD-style mouse schemes / view keys like a CAD program (owner 7 Dec: **a separate settings
menu, its own study LATER** – build so that study can reuse `core/view_nav.py`, nothing more).

## The owner's words (7 Dec 16:34, verbatim)

*"And the user view was changed a while ago, when zooming in and out it follows the mouse. the way it works now isnt
very nice. because the way blender stops zooming in at the cenrter of the camerea that also moves around when you move
the view certain ways, soyou movement is limited when zoomed in. and no way to recenter camera at a home point like
dubble clicking the middle mouse button or a home button. So when going far away from a part and trying to relocate it
again the camrea gets messed up now."*

Split into points:
1. Zooming in **stops** – Blender zooms toward the view's centre (its pivot) and slows to nothing as it gets there.
2. That centre **moves** when the view is moved in certain ways (zoom to the mouse shifts it), so turning the view
   swings around a point that is not on the part he looks at; close up, movement feels limited.
3. **No way back:** no double-click of the middle mouse, no Home that brings the model back.
4. After going far from a part, finding it again **messes up the view** (lead's reading: Home = Blender's Frame All
   takes in the sea / hall / quay so the model becomes a dot; the near / far clip may also cut the model – check).

## The owner's picks (box, 7 Dec 16:5x – all the lead's ★)

| # | Question | His pick |
|---|---|---|
| q1 | Double-click the middle mouse button | **Show the whole model** (the model only, not the sea or hall), as most CAD programs do |
| q2 | The Home key | **Show the whole model** too; **in Full access Home stays Blender's** Frame All |
| q3 | Dragging with the middle mouse turns around … | **the point under the pointer** when the drag starts; on empty space, the last point |
| q4 | Brief + push | yes |

## Facts on `main` (lead, 7 Dec – check, don't trust)

- **0519 (0.2.368)** switched on Blender's own *Zoom to Mouse Position* once per settings folder
  (`blender/view_start.py` `zoom_once`, remembered in the start file `view.zoom`). Nothing sets *Auto Depth*
  (`inputs.use_mouse_depth_navigate`) or *Orbit Around Selection* (`inputs.use_rotate_around_active`) – grepped.
- **0519's "Show the whole model"** = `ui_header.FRESING_OT_view_whole` (~l. 220–262), the four-corners icon at the
  right end of the 3D view's header: frames `whole_model_objects` (model parts / a house, never the surroundings),
  sets `view_location` + `view_distance`, keeps the view's direction, leaves the camera view, raises `clip_end` for a
  big model – **it never touches `clip_start`**. Function list `help.view_whole`, guide `#whole-model`, tour stop
  `whole_model`, PC check `app.first_start_view`.
- **Home** is Blender's `view3d.view_all` (the guide says so; `lock.py` keeps Home as Blender's; Settings > Keys row
  "Zoom to everything – Home" in `blender/keys.py` `_view_rows`).
- **0557** (`task/0557-text-size-kept`, running) found that **Blender 5.2.3 does not keep Resolution Scale over a
  restart while the app template is on** (CLAUDE.md section 8, 0278) and keeps it in `<config>/fresing_text_size.json`.
  *Zoom to Mouse Position* is a Blender preference too – **whether it survives a real restart is not known**.
- **The hover ray:** `blender/hover.py` `box_index` / `ray` / `cast` – the app's own per-part box index, built for hover
  on big models (0475, T4). **0561** (`task/0561-stress-hover-ray`, running) fixes a case where `hover.ray` and
  `scene.ray_cast` disagree (1 of 40 rays on the owner's PC) and adds a tie rule – read its report before relying on
  the ray; **don't change `hover.py`**, call it.
- `lock.APP_KEYS` adds every key with `"PRESS"` (`_add_keys`, ~l. 949): no double-click there. Keep your keymap items
  in your own module (`wm.keyconfigs.addon`, removed at unregister), like `lock._add_keys` does it.
- `core/keys.py` `RESERVED` names the middle mouse and the wheel as the app's own – a double-click of the middle mouse
  must not become a key a user can give to a function.

## The work

1. **Findings first (report section "What the view does today", short, with numbers):** on the stress model
   (`tools/make_test_stress.py`, the PC check Stress model) and on 0465's 100k ship (generator on
   `claude/study-whole-ship-cad-hwl39x`), in the real app (not background):
   - show points 1, 2 and 4 with numbers (wheel ticks until the zoom stalls; how far the pivot sits from the part
     under the pointer after N zoom-to-mouse ticks; Home's frame size vs the model's with a sea / hall on);
   - **does *Zoom to Mouse Position* survive a real restart with the app template?** (0557's restart test pattern:
     `tools/ui_test_left_restart.py`). If not, say so – it then goes into 0557's own-file pattern (after 0557 merges);
   - **Blender's own Auto Depth and Orbit Around Selection:** what each fixes of points 1–2, and **their cost per wheel
     tick / per drag start** on stress and the 100k ship (Auto Depth reads the depth buffer – it redraws depth; this
     machine has no graphics card, so say the numbers are software drawing); **the hover ray's cost** for the same.
   - **Decide and write down why:** the lead's expectation is the app's own way (step 2) – it costs the same on every
     PC and does not draw – but if Auto Depth does all of q3 and point 1 at ≤ ~5 ms a tick on the 100k ship, using it is
     fine. Either way the behaviour below is what the user gets.
2. **Zoom and turn around the point under the pointer (q3, points 1–2):**
   - At a wheel tick, a trackpad zoom, a Ctrl+middle-drag zoom and at the **start** of a middle-mouse drag (turn and
     Shift = pan): cast the ray under the pointer; on a hit, **move the pivot to the hit without moving the view**
     (`view_location` = hit, `view_distance` = eye → hit, the eye and direction unchanged – a pure function in
     `core/view_nav.py`, tested to < 1e-6 m), then let Blender's own operator run (an item at the head of the 3D View
     keymap whose operator returns `PASS_THROUGH` – prove in the real-app test that Blender's zoom / rotate still run
     after it). On empty space: keep the last pivot – **the view never jumps**.
   - **Zooming never stalls:** when the pivot is closer than a small step (`core/view_nav.MIN_STEP`, about 1 % of the
     visible model's size, never below 1 mm), a wheel-in moves the pivot forward along the view by that step, so the
     user can keep going in (also into an opening, past a surface he does not point at). Wheel-out stays Blender's.
   - Only while the 3D view is not looking through a camera that is keyed / locked (`lock_camera` views or a Build's
     camera – leave those as they are; say which you found) and never inside the app's own modal tools that use the
     wheel themselves (Measure, Place, People – they pass navigation through; check they still do).
   - **Big models:** one ray per tick, no whole-model pass (owner 1 Dec, 0468). If `hover`'s index is not built yet,
     build it the way hover does, or skip (keep the pivot) – never a pause the user feels; time it on the 100k ship.
3. **A way home (q1, q2, point 3):**
   - **Double-click the middle mouse button** in the 3D view = `fresing.view_whole` (Show the whole model), in every
     workspace including Full access and the Client view. A single middle press / drag must stay exactly Blender's turn.
   - **Home** = Show the whole model outside Full access; **in Full access Home stays Blender's Frame All**. The
     header's four-corners button stays; its tooltip names the two new ways.
   - **Point 4 – the view gets lost:** `view_whole` also sets a sensible `clip_start` for the model's size (a far view
     with a 1 mm near clip loses depth precision; a close view with a big near clip cuts the part) – one pure function
     in `core/view_nav.py`, keep Blender's own value when it is already fine; check `clip_end` the same way. Say what you
     measured on the 100k ship before and after.
4. **Settings > Keys** (`blender/keys.py` `_view_rows`): rows "Show the whole model – Double-click middle mouse",
   "Show the whole model – Home (Blender's Frame All in Full access)", and the zoom / turn rows say "where the pointer
   is". The double-click stays out of `core/keys.OWN` (not changeable) and is refused by `check_new` like the middle
   mouse.
5. **Every visible change** (CLAUDE.md section 6): tooltips; the user guide's `#whole-model` updated + a new anchor
   `view-pointer` ("Zoom and turn where the pointer is"); the function list (`help.view_whole` changed=, a new
   `help.view_pointer` since=); the tour stop `whole_model` changed= (or one new stop); **PC check: one new line
   `app.view_nav`** – a wheel tick's added time and a drag start's on the open model (ms), the pivot lands on the part
   under a scripted pointer, double-click / Home frame the model only; a metric line the owner reads on his RTX 3090.
   Nothing is stored in projects (CLAUDE.md 6).

## Tests

- pytest `tests/test_view_nav.py`: the pivot move keeps the eye (perspective and orthographic), `MIN_STEP`, the clip
  function, empty-space = unchanged, the keys rows.
- real-app test `tools/ui_test_view_nav.py` (simulated events, `FRESING_WELCOME_TEST`): wheel ticks over a part keep
  zooming in past where Blender alone stalls; a middle drag after zooming at a part turns around that part (its screen
  position stays within a few px); double-click middle → the model fills the view, the sea / hall left out; Home outside
  Full access → the same; Home in Full access → Blender's Frame All; Measure still zooms / turns while open.
- lane runs; **one `[full run]`** green; version claim; merged; released.

## Done when

- [ ] the report's "What the view does today" with numbers and the decision (own ray or Auto Depth) and why
- [ ] zoom never stalls and turning goes around the point under the pointer; the view never jumps on empty space
- [ ] double-click middle mouse and Home (outside Full access) show the whole model; Full access keeps Blender's Home
- [ ] the near / far clip fits the model after Show the whole model
- [ ] Settings > Keys rows, guide, function list, tour stop, PC check `app.view_nav`
- [ ] report with an **"Owner's check"** (≤ 5 steps on his PC: zoom into a small part of a big model, turn around it,
      go far away, double-click the middle mouse, Home) and the PC-check line to read
- [ ] TASKS.md: this row done; **0525**'s Status line (its switches now include "Turn where the pointer is")

**Running beside it (lead 7 Dec 16:5x – one owner per file; check `git branch -r` and `tasks/MERGING.md` first – a
task that has merged frees its files):**
- **0557** (`task/0557-text-size-kept`) is in `blender/ui_header.py` (`_on_load`) and `blender/view_start.py` –
  **merge `main` after 0557 has merged before you change `ui_header.py`**; stay out of `view_start.py` unless step 1
  says so.
- **0561** (`task/0561-stress-hover-ray`) is in `blender/hover.py` – call its ray, don't change it; read its report's
  tie rule when it merges.
- `lock.py`: 0551e (merging, claim .405), 0546, 0508, 0551a (`claude/trusting-johnson-f2mnq8`), and
  `claude/zealous-mendel-b1alez` – **you stay out of it** (own keymap items in `blender/view_nav.py`).
- Shared files, many branches: `__init__.py` (one `register` line), `core/functions.py`, `pccheck/checks.py`,
  `blender/tour.py`, `docs/USER-GUIDE.md` – your lines in your own places; whoever merges later merges `main` first.
- `blender/keys.py` and `core/keys.py`: no running branch.
- 0525 (Settings switches) waits for 0481a; 0553a–d (click pick) not started – don't touch the left-click path.

## Report

**Chat / date:** Claude Code on the web, 7–8 Dec 2026, branch `claude/keen-meitner-c7ldv8`. **Merged as 0.2.424** (8 Dec).

### What the view does today (findings, step 1)

Real app 5.2.3 under xvfb (**software drawing – no graphics card**; redraw times are not the owner's), 4-core web
machine, `tasks/0564/findings.py`. Models: the test crane (26 objects, 9.1 m), the PC check's stress topside (11,542
objects, 65 m, Draft), 0465's ship (101,782 objects, 140 m, Draft). The pointer on a deck plate / the crane's base, off
the view's middle; Zoom to Mouse Position on (the app's default since 0519); the sea on for Home.

| | crane | stress | 100k ship |
| --- | --- | --- | --- |
| **1 – zoom stalls**: Blender alone, closest the eye gets to the part / tick where a tick moves < 1 % | 0.26 m / 36 | 0.20 m / 16 | 1.09 m / 11 (then drifts off to 22 m) |
| Blender with **Auto Depth** | 0.02 m, then backs off | 0.12 m | 0.18 m |
| **the app's way** (this task) | **1.3 cm**, goes on through | **9 cm**, goes on through | **15 cm**, goes on through |
| **2 – pivot drift** after the zoom: Blender's pivot from the part under the pointer | 0.25 m, 180 px | 4.2 m, 180 px | 22 m, 163 px |
| a 46° middle-drag turn: the point under the pointer moves, Blender alone | 761 px | 783 px | 509 px |
| … with **Orbit Around Selection** (the part selected first) | 72 px | 113 px | 47 px |
| … **the app's turn** | **0.7 px** | **0.7 px** | **0.7 px** |
| **3 – Home with the sea on**: the model's share of the view (Frame All) | 0 % (48 km away) | 0.1 % | 0.2 % |
| Show the whole model | 44 % | 51 % | 44 % |
| **costs** – Auto Depth's depth read on a wheel tick (software drawing) | 14 ms | 194 ms | 1,050 ms |
| one wheel tick as an event incl. a redraw, Auto Depth off / on | 122 / 131 ms | 391 / 598 ms | 1,518 / 2,560 ms |
| the app's ray (hover's boxes) | 0.07 ms | 0.23 ms | 1.6 ms |
| the app's own work per wheel tick (real app, mean / max) | 0.37 / 0.53 ms | 0.63 / 0.85 ms | 4.5 / 6.0 ms |
| the app's own work per drag start | 0.4 ms | 0.55 ms | 3.9 ms |
| making hover's boxes after a change | 0.004 s | 0.05 s | 0.44 s |

- **Zoom to Mouse Position survives a restart** with the app template (a second app in the same settings folder:
  saved off → off, saved on → on), so `view_start.py` is not touched.
- **Why Blender stalls:** its zoom divides the view distance (pivot → eye) by 1.2 per tick and stops at Blender's
  minimum distance; the pivot stays on the view's middle line at Home's depth, so pointing off-centre the eye creeps
  towards a point that is not the part, and the part under the pointer is never reached.
- **Auto Depth** cures part of 1 (it reads the depth under the pointer) but not 2 (Blender's own turn can only go
  about a point on the view's middle line unless it draws depth or uses the selection), still slows down in front of
  the part, and its depth read costs a full depth redraw: 1 s a tick on the 100k ship here (software; far less on an
  RTX 3090, but it grows with the model). **Orbit Around Selection** helps 2 only after a click on the part, and turns
  about the selected part's middle, not about the point under the pointer.
- **Decision: the app's own ray + its own turn.** One ray through hover's part boxes costs the same on every PC
  (1.6 ms on 100k objects, no drawing), and only with it can both the zoom and the turn go to the point under the
  pointer. The turn is Blender's turntable / trackball maths written out (`core/view_nav.turntable`, `trackball`) with
  Blender's own preferences, so it feels the same; Blender's zoom and pan still do the moving (the app's key item
  passes the event on).

### What changed

- `core/view_nav.py` (new, no Blender): the pivot to the depth under the pointer with the eye kept (perspective and
  orthographic, < 1e-6 m), the zoom floor `min_step` (a tenth of the part under the pointer, at most 1 % of the model,
  never below 1 mm – so the wheel keeps going in, also through an opening), Blender's turntable / trackball and the
  turn about a point, the near / far clip, the frame of Show the whole model.
- `blender/view_nav.py` (new): own items at the head of the add-on keymap "3D View": wheel in / out, a touchpad pinch,
  Ctrl / Shift + middle drag → `fresing.view_pivot` (moves the pivot, passes the event on to Blender's own zoom / pan);
  middle drag → `fresing.view_turn` (the app's turn, Esc / right-click puts the view back); middle double-click →
  `fresing.view_whole` (every workspace); Home → `fresing.view_home` (Show the whole model outside Full access,
  Blender's Frame All in Full access). Nothing while the view looks through a camera, is locked to an object / the 3D
  cursor, or its turn is locked. **Big models:** one ray per event; boxes that are out of date are made at the event
  when that is cheap (last making ≤ 0.15 s: the stress model), else the event keeps the last pivot (Blender's own zoom)
  and the boxes and the model's size are made once the view stood still 0.6 s – never a pause while the user moves the
  view. The model's size comes from the boxes (0.08 s on 100k; `frame_box` took 1.9 s). Not counted by the usage
  tracker. Nothing is stored in projects.
- `blender/ui_header.py`: Show the whole model sets the near / far clip for the model (`core.clip_range`), its tooltip
  names the double-click and Home (after 0557 merged; numbers under "Clip" below).
- Settings > Keys: the zoom / turn rows say "where the pointer is"; two rows for Show the whole model (double-click
  middle mouse; Home – Blender's Frame All in Full access); Home cannot be given to a function (`core/keys.FIXED`), the
  middle mouse with any click stays refused.
- Guide `#whole-model` updated, new `#view-pointer`; function list `help.view_whole` changed, `help.view_pointer` new;
  tour stop `whole_model` (its check runs `view_nav.check_on`); PC check line `app.view_nav` (metrics: wheel tick,
  first tick, turn start, how close the wheel got).
- The app's own modal tools: Measure, Place and People pass the wheel and the middle mouse on (Measure tested in the
  real app); Decals' and Lifting's own wheel use stays theirs.

### Clip (near / far after Show the whole model; real app, sea on)

| | before (0.2.408) | after |
| --- | --- | --- |
| 100k ship (140 m, view 217 m away) | 0.14–0.23 … 28,610 m (what Home left) | 1.47 … 28,610 m |
| crane (9.1 m, 14 m away) | 0.14 … 28,610 m | 0.14 … 28,610 m (already fits: kept) |
| crane, after zooming in to 1 mm clip | 0.001 … 28,610 m | 0.096 … 28,610 m |

The near clip is set only when it lies outside 1/1000 … 1/20 of the distance to the model's near side (then 1/100 of
it); the far clip only grows. A near clip 1,000 times finer than needed is what made distant faces flicker.

### Owner's check (on your PC, after the update)

1. Open a big project (or Help > Make demo project…). Put the mouse on a small part away from the middle of the view
   and roll the wheel forward many times: the view goes straight into that part and does not stop in front of it.
2. Keep the mouse on the part and drag with the middle mouse button: the view turns, and the part stays under the
   mouse.
3. Zoom and turn far away from the model (or switch the sea on and press Blender's View > Frame All).
4. Double-click the middle mouse button: the whole model fills the view, without the sea.
5. Press Home: the same (in Full access Home is Blender's Frame All). Then Help > Fresing Render PC check… and send
   the line **app.view_nav** (the times per wheel tick and per turn on your RTX 3090).

### Open points

- A touchpad's two-finger turn (TRACKPADPAN) stays Blender's own turn about the view's middle; a turn that snaps to a
  side view (Alt during the drag) and switching to pan / zoom with Ctrl / Shift in the middle of a drag are not in the
  app's turn (Blender's own keys still do them when the drag starts with Ctrl / Shift).
- On the 100k ship, after a change to the model (a click, a hide, a joint), the wheel zooms Blender's way until the view
  has stood still 0.6 s (the part boxes take 0.44 s there); on the stress model (0.05 s) the boxes are made at once.
- The three view operators (`fresing.view_pivot`, `view_turn`, `view_home`) join `lock.ALLOWED` from
  `blender/view_nav.py` when it loads (`OPS`), because `lock.py` belonged to another task; the lead may move them into
  `lock.ALLOWED` in `lock.py`. `help.view_pointer` names `fresing.view_whole` as its button (the wheel and the middle
  drag have no button; a function the Client view shows needs one that works there).
- A real double-click cannot be simulated in the real-app test (Blender makes it only from the system's own events):
  the test checks that the item is the first active one for it and runs its operator.

### Runs and tests

- **3 full runs.** 1st (47890752747) red: `test_workspaces_independent` – every fresing operator that still works in the
  Client view must be on `lock.ALLOWED` (the view operators were not), and the real-app test's Home in Full access was
  lost right after the workspace switch on GitHub (the view stood at 12 x the crane). Also fixed before the 2nd push:
  the PC-check line's `since=` may not be newer than the branch's version. 2nd (47925359305) green. 3rd (48044498974,
  the merge of main + 0.2.424: full, as `__init__.py`'s class list had a conflict) red once on
  `test_lifting_path_app::test_drag_is_no_slower_with_the_plan` (0.4460 s against a limit of 0.4458 s – the lifting
  plan's drag, not this task's code; passed locally), the failed job re-run green. Then main had moved by task files
  only: merged once more, fast-forward.
- The version claim took ~10 h: seven other tasks took it first while this branch waited green.
- Local: `tests/test_view_nav.py` (15), `test_workspaces*`, `test_functions`, `test_pccheck`, `test_tour`,
  `test_hover`, `test_keys_tab`, `test_user_guide`, `test_lessons`; real app `viewnav` (21/21), `clientkeys` (18/18),
  `lock` (20/20). `test_workspaces_independent::test_zz_switching_the_extension_off_leaves_blender_as_it_was` fails on
  this web machine with or without this task (passes on GitHub).
- No subagents.
