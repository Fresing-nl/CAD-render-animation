# The step "Ready-made move" in the app (0854b) – for 0854c, d and e

Files: `blender/steps/camera_move.py` (the kind `CAMERA_MOVE`, number 19, and its box), `blender/camera_moves.py` (the
scene's side of `core/camera_moves.py`), `blender/ops_camera_moves.py` (buttons and the menu `FRESING_MT_ready_made`).

## Add or change one (0854c)

- `camera_moves.choose(scene, anim, b, "PUSH_IN", part=ob)` makes the step `b` that move: own settings, the length of the
  pace rule, the side it starts on (stored), and a built film's camera follows. "Fly around this" = `ORBIT` + the part.
- At a moment on the time line: `key_states.drop(scene, anim, key_states.camera_move(scene, anim, "ORBIT", part=ob,
  height="HIGH"), t)`.
- The box's tiles (popover `FRESING_PT_camera_tiles`) call `fresing.camera_ready_made(move=…)`: it changes the picked camera
  step. The + menu (`camera_move.add_menu`) and the right-click call `fresing.camera_move_add(move=…, part=…)` (0854c).
- `camera_moves.aim_at(scene, b, ob | None)`, `side_from(scene, b, place)`.
- Every option is a property `mv_<option>` with a getter and a setter: setting it is enough, the camera follows. Several
  in one go: `with camera_moves.quiet():`, then `camera_moves.rekey(scene, b)`.

## What Build does

`camera_path.Context` measures once per Build: the machine's corners (over 5 moments of the step when the film moves the
machine), the part's place per frame, floor / quay / water / hills. It is kept in memory (`camera_moves.KEPT`), so an
option writes the camera's keys only. Undo, another project and a new Build drop it; the next option then reads again.
A step whose length changed is stale as ever and is not read again until the Build.

`camera_moves.Shape`: a film with a ready-made move sets the Animation camera's sensor for the video's shape itself
(`data["fr_shaped"]`), so the view, Quick look, the queue and the 3D page show one picture; `video.apply_shape_fit` then
leaves the camera as it is. Films without such a step are as before.

Ask `steps.camera_mode(b)` ("CUT", "MOVE", "ORBIT", "RIDE", "PATH", "AIM", "READY" or ""), never `kind == "CAMERA"`.

## For 0854e

- A new move of the core shows up by itself: the menu, the enum `mv_kind` (built from `cm.KINDS`: **add at the end**, the
  number is saved) and the box. A new option needs its `mv_…` property (`props._mv_choice`) and a line in `fields.json`.
- `camera_moves.choices(b)` is the one place that turns a step into `cm.Choices`: shake, its strength and seed go there.
- `camera_moves.swing` does the arc of "Move to".
- **Done in 0854e:** the arc widens so all of the machine stays in the picture (reach 0.97 between all standard views).

## Sliders (0854e)

- An option in `cm.LIMITS` may be a number. `camera_moves.own_of(b, key)` = the number or the word: **never read `b.mv_height` for the
  value**. `mv_<key>_own` is saved (-1: the word counts), `mv_<key>_by` is the slider in the panel's units, `SLIDERS` lists them;
  setting a word drops the number. A new option gets a slider with one line in both `LIMITS` and `SLIDERS`.

## Two parts, shake, blur (0854e)

- `far_uid(b)` beside `part_uid(b)`: a Focus pull's second part (`far_at(scene, b, ob)`, saved as `far_uid` / `far_name`). Whoever asks a
  step for its part asks for both.
- `cam_shake`, `cam_shake_strength` stand on **every** camera step; `shake_track` lays them on the finished track, so a step's own plan
  never shakes. None leaves the keys as they were, to the last bit.
- `CamState.fstop` (None = the film's own): set by a Focus pull; `sharpen(cam, track)` switches the blur on and gives it back.

## For 0854d

"Make it a curve" is not offered for a ready-made move yet: `ops_camera_path.FRESING_OT_path_make_curve.poll` asks for a
Camera step. `cm.Move.places(n)` gives the places.
