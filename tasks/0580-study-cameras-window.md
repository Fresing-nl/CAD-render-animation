# 0580 – Study (findings only): the Cameras window – place, edit and move cameras, "Take the current view", "Go to camera view", with the moving cameras and 0313's ready-made moves on one pick page

**Who:** worker · **Status:** can start (brief 8 Dec) – findings only · **Branch:** your own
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
