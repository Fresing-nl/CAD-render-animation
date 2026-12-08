# 0580 – Study (findings only): the Cameras window – place, edit and move cameras, "Take the current view", "Go to camera view", with the moving cameras and 0313's ready-made moves on one pick page

**Who:** worker · **Status:** done 8 Dec – findings (page `tasks/0580_page/` + https://claude.ai/artifact/8uKxidM2K5gj4gV7d7AUP5) · **Branch:** your own
(`task/0580-study-cameras-window` or the session's; every push `[skip ci]`)
**Started by:** lead, 8 Dec 2026 (owner 16:3x, with his 0579 picks; box 16:4x: "study + mock-up first, together with
0313") · **Model:** Opus · effort High
**Area:** findings + design only. Prototype and pictures in **new files** under `tasks/0580/`; the pick page in
`tasks/0580_page/`. Reads the Scene & Render lane: `blender/cameras.py`, `core/camera_path.py` + `blender/camera_path.py`
+ `blender/ops_camera_path.py` (0087, 0528), the camera part of `animation.py` and `ui_motion.py`, the cameras box in
`blender/ui.py` (~l. 1290 – 1320), saved shots (`fresing.shot_save` / `shot_apply` / `shot_update` / `shot_remove`),
`product_video.py`, 0566's turntable / product-video time test, `blender/view_nav.py` + `core/view_nav.py` (0564),
`blender/form_window.py` (`WINDOWS`: the function windows). **Not a code slot** – nothing in `fresing_render/` changes.

## The owner's words (8 Dec 2026, 16:3x, verbatim)

> Could we also get a menulike this for the camera management. can place cameras with this menu and can edit
> exisitingones and replace the lcoation and move thm around. and a button to take the current view. this should work
> with the moving acameras we have been working on. also a button go to camrea view.

"A menu like this" = the window he asked for in the same message for the screens (0579's note, now part of 0579b):

> can we get a menu that opens like the other kinds of popups where the displays can be managed from, can click
> through each display selectwhat it plays and when in the animation and renders. also a button view, that takes the
> users 3d view to the location of this display infront of it.

Split into points:
1. A **function window** (the app's own kind, `form_window.WINDOWS` – like Exploded views `fresing.xv_window`, the
   Lifting gear window) that manages all cameras: click through them one by one.
2. **Place** new cameras from the window.
3. **Edit** an existing camera; **replace its location** and **move it around**.
4. A button **"Take the current view"** (the camera jumps to where the 3D view looks now).
5. A button **"Go to camera view"** (look through it).
6. It must **work with the moving cameras**: the Camera step's modes (Ride along, Fly a path, Watch part, glide-in –
   0087), the path as an editable curve (0528), the turntable / product video (0451, 0566), the Animation camera.

## Facts on `main` (lead, 8 Dec 16:4x – check, don't trust)

- `blender/cameras.py`: collection `FR Cameras`, `fr_cameras(scene)`, standard views `VIEWS` / `STANDARD_VIEWS`,
  `add_camera`, `add_from_view(context)` ("Where I look now" – today it adds a **new** camera; there is no "update this
  camera from the view"), `fit` / `fit_whole_model`, blur (`set_blur`, `fr_blur`) and the sharp spot (`set_focus`,
  `fr_focus` marker), `turntable_camera`, `remove_camera`.
- Operators: `fresing.camera_add` (with `view`, incl. "VIEW"), `camera_activate`, `camera_fit`, `camera_dof`,
  `camera_remove`; saved shots `fresing.shot_save` / `shot_apply` / `shot_update` / `shot_remove` (shot_save is a
  function window); view: `fresing.view_whole`, `view_home`, `view_pivot`, `view_turn`, `view_menu` (0519, 0564).
- The cameras box in the side panel: `blender/ui.py` ~l. 1290 – 1320 (a row per camera → `camera_activate`, a grid of
  standard views, "Where I look now", "More").
- Camera step modes in `props.py` ~l. 1668 (`RIDE` Ride along, Fly a path, Watch part, …); keys written at Build
  (`animation.py` `_camera_track`, `camera_path.py`); 0528 shows the path as a curve the user edits.
- **0313** (camera operator: ready-made camera moves with a few options each, paths to edit; done 23 Nov, findings
  only, **its pick page was never published**): report `tasks/0313-study-camera-operator.md` on `main`; page
  `tasks/0313_page/` and prototype `tasks/0313_proto/` on branch `task/0313-study-camera-operator`. Much may have moved
  since (0528 the path as a curve, 0566, 0480d step bars on the time line, 0564 navigation, 0572 lead motions) – check
  each of its choices against today before it goes on the new page. **0580's page replaces 0313's**; 0313's row stays
  done.
- Study 0579 (screens) is picked; its build **0579b** makes the Screens window: list of screens, click through, what
  each plays, a **View** button that puts the 3D view in front of the screen; **0579d** adds "when" (the screen's steps)
  to it. The two windows should look and work alike – design one shared pattern (list on the left, the picked item's
  settings on the right, "View / Go to" buttons, "used by these steps" with a jump to the step on the time line) and
  name the shared helper the two builds would use.
- 0562 (CAD-like modes) and the owner's later "mouse navigation / view cube / view keys like a CAD program" study are
  separate – stay out of them; use 0564's view moves where the window flies the 3D view.

## Do

1. **Findings:** what a user does today for each of the six points (clicks, where, what is missing). Is there a way to
   move a camera by looking through it (Blender's Lock Camera to View) in the app's UI, and in the Client view? What
   happens to a camera used by a Camera step when it is moved (Ride along takes its offset at Build – what else)?
   Which cameras exist in a project (FR Cameras, the Animation camera, turntable, product video, saved shots – are
   shots cameras or view states?) and which belong in the window.
2. **Design the window** with ★ defaults for each choice: the list (which cameras, grouping, names, a small picture per
   camera?); per camera: Go to camera view · Take the current view (with Ctrl+Z) · New from the current view / a
   standard view · move and turn (by fields, by flying the view while looking through it, by a gizmo in the 3D view –
   which ★?) · lens / framing (fit to model / selection) · blur and sharp spot · "used by": the steps that use it, a
   click jumps there; **moving cameras**: a path's points listed, "this point = the current view", go to a point, add /
   remove a point, the path drawn in the 3D view while the window is open; Ride along / Watch part's part picked from
   the window; **0313's ready-made moves** as "New move…" (orbit, push-in, reveal, fly-by, … – whatever 0313 found
   that still fits) with their few options. Keep it simple for sales users; Blender's camera tools stay reachable.
3. **Prototype in real Blender** (new files under `tasks/0580/`, the app's extension loaded as 0579 did): enough to
   prove the hard parts – Take the current view on a camera a Fly-a-path step uses, moving a camera by flying the view
   with one undo step, the path's point from the current view; measure on the stress model / the 100k ship
   (`claude/study-whole-ship-cad-hwl39x` generator) that opening the window and clicking through cameras stays fast.
   Pictures of the window as you would build it at 2560 px + 100 % crops.
4. **Pick page** `tasks/0580_page/index.html` (one offline file): a **clickable mock-up of the window** (click through
   cameras, the buttons react), pictures, every choice with an explanation and ★, 0313's still-valid choices, a Copy
   bar `0580 pick: 1 … · 2 … · note: …`. Check it headless at 1280 and 390 px (no script errors, no sideways scroll,
   every picture loads, the Copy line works). **Publish it yourself as a private artifact** (as 0572 / 0577 did) and put
   the link in the report and the row.
5. **Build table** at the end: rows with files, model · effort, what each waits for – incl. the shared window helper
   and how it sits beside 0579b (whichever builds first makes it; the other reuses it).

## Done when

- [ ] report with "In short", findings per point, the design, measurements, pictures, build table, "Open points"
- [ ] pick page on `main` + published artifact link; TASKS.md row: done – findings (page + link)

## Rules

- Findings only: `[skip ci]` on every push; you have permission to push the report, `tasks/0580/`, `tasks/0580_page/`
  and the TASKS.md row to `main`.
- No other camera tool's or vendor's names in the app words, the page or the pictures (research notes only, neutral
  page – CLAUDE.md, 0562's rule); copy nothing of theirs. Invented models only; never the Fresing 400.

## Report (filled in by the chat that did the task)

**Chat / date:** Claude Code on the web, 8 Dec 2026. Findings only: no app code changed; every push `[skip ci]`.
**Pick page:** `tasks/0580_page/index.html` (one offline file) – published as a private artifact: https://claude.ai/artifact/8uKxidM2K5gj4gV7d7AUP5
(Copy line `0580 pick: 1 … · 16 moves: … · note: …`; default = all ★).

### In short

- **One window, the Exploded-views pattern** (list on top, picked camera below, ~460 px wide beside the view). It works
  in a real-Blender prototype on the test crane (`tasks/0580/proto_real.py`, 12 of 12 checks): groups *Your cameras* /
  *Moving cameras* (the Animation camera with its Camera steps under it) / *Made by the app*, a picture of the picked
  camera, a big **Go to camera view**, **Take the current view**, **Steer…**, lens presets, fit, blur, **Used by** with
  a jump to the step or saved scene, and for a moving camera its points or its seat.
- **Take the current view** today ("Where I look now") always makes a *new* camera and cuts the view: 90 % of it
  survives in a 16:9 picture, 71 % in A4 upright. The window's Take uses 0308's fitting (Render this view) on the
  **picked** camera: 100 % of the view, 0.004 mm from the eye, one Ctrl+Z back exact.
- **Moving a camera by flying the view ("Steer")**: the view takes the camera's eye (0 mm, 0°), the picture's frame is
  drawn, Done puts the camera there – three view moves = **one** undo step. Blender's "Lock camera to view" (not in the
  app's UI today) needed 2 Ctrl+Z for 3 moves, was 1 mm off after the first, and does nothing in the Client view.
- **Moving cameras break silently today:** a camera that a built *Fly to* step uses can be moved and the built camera
  stays where it was (0 mm moved, no "out of date" mark; the re-bake after Build only handles Ride / Path / Watch).
  A Ride-along seat taken from the view while the boom is up lands **513 mm / 31°** off at Build; carried back to the
  animation's start pose it is exact. A path point set from the view is followed by the built camera at once (19 ms,
  no Build).
- **Speed: never switch the render camera on a click.** Opening the window is 7 ms (11k parts) / 0.1 s (100k). But
  setting the scene's camera rebuilds Blender's scene relations: **0.8 s per click at 11k parts, 7.9 s at 99k**
  (bpy, 4 cores). A camera of the view's own (`use_local_camera`) leaves the scene alone. Re-keying a moved camera must
  only touch the camera's keys (a path point: 63–83 ms at 99k) – a whole Build of a camera-only animation took 19 s
  there.

### 1. Findings – what a user does today

| Owner's point | Today | Missing |
|---|---|---|
| 1 A window to click through cameras | 5 Scene & Render > Camera: a row per camera (▶ = make it the scene's camera and look through it), a grid of standard views, "Where I look now", More (`ui.py` ~l. 1278–1345) | No window; the rows grow with every camera; the Animation camera is not listed (it is not in `FR Cameras`); turntable, e-mail clip and product-video cameras are listed among the user's own |
| 2 Place new cameras | the grid (Front, Iso … – `camera_add`), "Where I look now" (`add_from_view`) | Only new cameras; "Where I look now" halves the lens with an AUTO sensor fit, so the picture shows less than the view (numbers above) |
| 3 Edit, replace the location, move it around | lens, blur, sharp spot of the active camera in the box; Fit | No move: no fields, no steer, no gizmo (Blender's are hidden outside Full access); no "update this camera from the view" |
| 4 Take the current view | – (only "Where I look now" = a new camera) | the picked camera from the view, exact, one undo step |
| 5 Go to camera view | ▶ on a row (also makes it the render camera) | a way to look through a camera without changing the render camera; on big models the click itself is slow (Speed) |
| 6 Moving cameras | 6 Animation: the Camera step's box (Cut / Move to / Orbit / Ride along / Fly a path / Watch part), 0528's Drag in the view, Make path from saved cameras, Remove last point | a list of a path's points (only the last can be removed), a point from the view, Ride's seat from the view at any frame, re-keying when a used camera moves |

- **Lock Camera to View:** not in the app's UI (the quiet window hides Blender's side-panel tabs where it lives; the
  Set-up window switches it off, `ops_setup.py` l. 204). Reachable in Full access through Blender's own View tab. In
  the Client view the cameras are locked objects, so it moves nothing (measured: 0 m). It gives no single undo step.
- **A camera a step uses, moved after Build:** *Cut to / Move to* – the built Animation camera keeps the old place
  (measured 0 mm), nothing is marked out of date, `rebake.cameras` returns at once (0.04 ms) because it only looks at
  Ride / Path / Watch; Build again follows (500 mm). *Ride along* reads its seat offset at Build from the part's pose
  at the animation's start – a seat taken at another frame is wrong by the part's movement since then (513 mm / 31° on
  the crane at 2.2 s). *Fly a path*: points are copies of places, not links to cameras ("Make path from saved
  cameras" copies them once), so moving a camera changes no path. *Saved scenes* point at their camera object: moving
  the camera changes every saved scene that uses it (they are view states – colours, pose, visibility, background,
  size – plus that pointer). `states.save_shot` never stores the Animation camera.
- **Which cameras exist:** the user's (`FR Cameras`, `fr_camera`), the Animation camera (`fr_anim_camera`, made by
  Build), the turntable camera (`fr_turntable`, re-aimed at each Make), the product video's cameras (made again at
  each Make, `fr_product_video_cam`), the e-mail clip's (`fr_email`), Render this view's temporary one (deleted after).
  "Make path from saved cameras" takes the app-made ones too. In the window: the user's, the Animation camera with its
  steps, and the app-made ones look-only.
- **Navigation:** 0564's view moves do nothing while looking through a camera (Blender's own then moves the view out
  of the camera). Steer therefore looks *from the camera's eye* in a normal perspective view with the picture's frame
  drawn – the app's view moves work unchanged (prototype: view lens = camera lens × 2 / 1.15, frame from the
  camera's picture).

### 2. Design (★ = default on the page)

1. Click a camera ★ = the main view looks through it with **the view's own camera**; the render camera changes only
   by "Use for pictures" or Render this view.
2. Rows ★ = names in three groups; a picture of the **picked** camera only (made on pick, kept until it moves).
3. Take the current view ★ = exact (0308's fitting) on the picked camera, one undo step; a used camera is re-keyed.
4. Moving by hand ★ = **Steer** (fly the view, Done / Esc, one undo step); numbers in a fold; gizmo arrows later.
5. A camera a built animation uses ★ = its keys made again at once, camera keys only (all camera modes).
6. Saved scenes ★ = follow the camera (as today), listed under Used by; "Copy as a new camera" for one that should stay.
7. Ride along ★ = seat from the view at any frame, carried back to the animation's start pose.
8. A flying camera's points ★ = a list (Go to · = the current view · ×), Add the current view (after the picked
   point), the path drawn while the window is open, plus 0528's Drag in the view.
9. App-made cameras ★ = own group, look only, "Copy as my camera"; kept out of "Make path from saved cameras".
10. Client view ★ = look only (click through, Go to camera view).
11. New camera ★ = one menu: From the current view · A standard view · **A move…** (0313's moves as a Camera step).
12. Lens ★ = field + 24 · 35 · 50 · 85 mm.
13. Layout ★ = list on top, item below (narrow) – shared with 0579b.
14. Opens from ★ = 5 Scene & Render > Camera ("Cameras…", the box keeps only the active camera's row) and a Camera
    step's box ("Edit in Cameras").
15. 0313's moves in the first "A move…" ★ = Orbit, Push in / Pull out, Crane up / down, Hero arc, Slide past, Top-down
    to side; later Follow, Focus pull, Fly-over, Shake.

**0313 against today:** its task C (drag the path in the view) was built by 0528, and 0551d added lens / roll per point
and Closed loop. Still open and still valid: A (the Camera move step with ready-made moves, exact arcs – its finding
that a smooth path through an orbit's points strays 2.1 % of the radius at its ends still holds for `core/camera_path`),
B (instant preview + framing guides), D (Follow, focus pull, shake), E (lens presets – now pick 12), F (chaining on the
step bars of 0480d), G (moves in Make / product video / turntable), H (hand over as keys), I (fly-over). On the page as
"A move…" and pick 15; 0313's own page stays unpublished.

**Shared window helper (with 0579b):** `blender/item_window.py` on top of `form_window` – a grouped list with a picked
row, a picture of the picked item, a "Go to / View" button, Used by rows with a jump arrow (a step on the time line via
`a.blocks_index`, a saved scene in 5 Scene & Render), and the page's draw function per kind. Whichever of 0580's C1 and
0579b builds first makes it; the other uses it; Exploded views can move onto it later.

### 3. Prototype and measurements

Files: `tasks/0580/proto.py` (bpy module: inventory, Take on cameras with four picture shapes, re-key after a move,
Ride seat carried back, path point from the view, speed on a given project), `tasks/0580/proto_real.py` (the real app
under a 2560 × 1440 virtual screen: the window as a prototype operator through `form_window.open`, Take, Steer, Lock
Camera to View, the Client view, path points, pictures), `tasks/0580/click_real.py` (one click three ways + a redraw,
real Blender), `tasks/0580/make_page.py` + `page_check.js` (the page). Numbers in `tasks/0580/results/`.
Machine: the 4-core web machine (Intel Xeon @ 2.10 GHz, 15 GB, no graphics card – drawing in software), Blender 5.2.3.

Real app, test crane (20 parts), 12 of 12 checks:

| Check | Result |
|---|---|
| Take the current view → the picked camera at the view's eye | 0.004 mm, 4 ms |
| … one Ctrl+Z | back within 0.000 mm |
| Steer: the view starts at the camera's eye | 0.000 mm, 0.0000° |
| Done after three view moves (camera moved 1.58 m) | exact; **one** Ctrl+Z back exact |
| Blender's Lock Camera to View, three moves (2.04 m) | 2 Ctrl+Z needed |
| Client view: Lock Camera to View | camera moved 0 m |
| A path point = the current view (Fly a path step of a built animation) | 19 ms; the built camera passes within 13 mm (frame sampling), no Build |
| Picture of the picked camera (Workbench 256 × 144, software) | 172 ms first, 54–63 ms after |

Bpy module, test crane: Take keeps 100 % of a 1600 × 1000 view in every picture shape (today 90 % 16:9, 100 % 4:3,
100 % square, 70.7 % A4 upright; the window's Take shows 11–126 % more area than today's), 0.06–0.24 ms; moving a
camera a built Move-to step uses: 0 mm without Build, 500 mm after Build (6.5 ms); Ride seat 513 mm / 31.4° as it is,
0 / 0 carried back; path point 3 ms, built camera within 3.5 mm.

Big models (bpy module; invented; no pictures):

| | stress model 11,228 parts | invented ship 98,933 parts (draft) |
|---|---|---|
| Open the window (list + Used by) | 7 ms | 99 ms |
| Click: scene's camera switched + scene update | 812 ms (max 923) | 7,869 ms (max 9,249) |
| … an update with nothing changed | 0 ms | 0 ms |
| … a camera moved + scene update | 25 ms | 286 ms |
| Take the current view (with the clip check and the update) | 99 ms | 1,040 ms |
| A path point = the view (camera keys only) | 12–17 ms | 63–83 ms |
| A camera-only animation built (Move to + Fly a path) | 2.2 s | 19.4 s |
| One small picture (Workbench 192 × 108, software) | 7.6–8.2 s | 35–49 s |
| Add a standard-view camera (today's grid) | 0.24 s | 2.2 s |

Real Blender, one click + one full window redraw (software drawing, 1920 × 1080):

| One click + one redraw | stress 11,228 parts | ship 98,933 parts |
|---|---|---|
| a plain redraw, nothing changed | 0.49 s | 0.94 s |
| a · the scene's render camera switched (today's ▶) | 1.66 s (+1.17) | 8.30 s (+7.36) |
| b · the view's own camera (★) | 0.99 s (+0.50) | 2.73 s (+1.79) |
| c · the view moved to the camera's eye | 1.05 s (+0.56) | 2.88 s (+1.93) |

So: the window opens instantly; clicking must use the view's own camera; re-keying after a move must write the camera's
keys alone (as `camera_path.move_point` does), not run Build; pictures only for the picked camera, made after the click
has drawn. On the owner's RTX 3090 the redraws and pictures will be much faster – an expectation, not measured.

### 4. Pictures

In `tasks/0580/img/` (test crane only): `still_screen.png` / `still_window.png` (a camera picked), `steer_*` (Steer
with the picture's frame), `path_*` (a flying camera's points in the window and in the view), `ride_*` (Ride along's
seat), each the whole 2560 × 1440 screen and the window at 100 %; `thumbs.png` (the pictures of the four cameras).
The page holds them all.

### 5. Build tasks

| Task | What | Files | Model · effort | Waits for |
|---|---|---|---|---|
| W0 shared window | grouped list, picked row, picture of the picked item, Go to / View, Used by + jump; tests | new `blender/item_window.py` | Opus · Medium | nothing – made by whichever of C1 / 0579b builds first |
| C1 Cameras window | groups, click = the view's own camera, Go to camera view, Use for pictures, Take (exact), New camera ▾, lens + presets, fit, blur / sharp spot, Used by, Copy as my camera, Remove; Camera box slimmed; Client view look only; tour stop, PC check, guide, lesson step | new `cameras_window.py`, `ops_cameras_window.py`, `ui_cameras_window.py`; additive `cameras.py`, `lock.py`, `functions.py`, `places.py`, `form_window.WINDOWS` | Opus · High | W0; Scene & Render lane free |
| C2 Steer | the steer modal (eye, frame, Done = one undo step, Esc) | new `ops_camera_steer.py` | Opus · High | C1 |
| C3 moving cameras | steps under the Animation camera, point list, path drawn while open, Ride seat carried back, Watch part pick; camera keys again when a used camera moves (all modes) | `camera_path.py`, `rebake.py`, `cameras_window.py` | Opus · High | C1; animation lane free |
| C4 "A move…" | 0313 A: the Camera move step, the six ★ moves, exact arcs | new `core/camera_moves.py`; `props.py`, `ui_motion.py`, `animation.py` | Opus · High | C3 |
| C5 rest of 0313 | Follow, focus pull, shake, fly-over; keys hand-over | `core/camera_moves.py`, the step's box | Opus · Medium | C4 |

### Open points

- The window, Steer and the path list are a prototype operator, not app code: the real build needs the undo rules of
  CLAUDE.md "undo takes the project to be its last undo step" (Steer pushes one step at Done; nothing changes the
  project while it runs).
- `use_local_camera` (pick 1) was timed in real Blender on both models but not tried with the app's render paths:
  Render image / the queue must then say which camera they use (the view's or the scene's) – C1 decides the words.
- Take the current view on 99k parts took 1.0 s, mostly outside the placing (0.2 ms) – the clip check after a camera
  (`cameras._see_far_enough`) and the update; not split further.
- Picture costs on a graphics card, and the view's frame rate while steering on a big model, only the owner's PC can
  show.
- 0313's arc-end stray (2.1 % of the radius) belongs to C4.
- Subagents: none. GitHub runs: none (`[skip ci]`).
