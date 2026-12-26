# Animation and film

Read this for: animation steps and Build, the bars on the time line, lead motions, assembly sequence, labels, captions, brand, music. See also: `render` for cameras and the queue.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/callouts.py** (labels with lines: where boxes go, fades, the line; picture cards; music plan),
- **core/brand.py** (brand kits, title/end cards, captions, time line of a finished video),
- **core/thin_keys.py** (task 0839b: ``thin(t, v, tol)`` = the few keys that keep a curve within tol),
- **core/lead_motions.py** (task 0309: one slider per machine function – rows of joint · value at 0 % /
  100 % · window start–end % · easing · stage; ``values`` at a slider position, stage windows,
  rows from two states, "moved by", play-throughs, the step's values, plain data for the page)
- **core/key_states.py** (task 0856a: things put on the time line at a moment, pose to pose – ``Span`` per step
  (STATE / PLAY / MARK, track, what it covers), ``drop`` / ``move`` / ``remove`` → ``Plan`` in Build's
  whole frames, ``settle`` = which "Starts" / "Lasts" rules give way; hand-over note
  tasks/0856/KEYS-API.md)
- **core/sequence.py** (assembly sequence, task 0100: order – fasteners first, outside in, a part waits
  while another blocks its way –, direction, distance, stacking so nothing flies through a part
  already out, staggered times; put together = the exact reverse)
- **blender/animation.py** – animation steps baked to keyframes (the bake's frame; each kind's own keys in steps/)
- **blender/steps/** – task 0585g: the 17 animation step kinds, one file each (`joint.py` … `xview.py`): a `Kind`
  (id, saved number, label, icon, flags – motion, picks a joint, a target, how its length is
  set) and its hooks – `label_of`, `bake(k, b, f0, f1)` (k = `animation.Bake`: the keys, states
  and shared moves of one bake), `draw` / `draw_motion` (its box in 6 Animation), `add`,
  `duplicate`, `picked`; `__init__.py` = the registry (found by a line `KINDS =`, like
  registry.py), `props.BLOCK_KINDS` and the Add step menu are built from it; `_common.py` = the
  target row and easing row several kinds draw. A kind file imports only the registry,
  `_common` and the standard library at its top (props.py imports the registry)
- **blender/callouts.py** – labels pointing at parts (task 0025): point on a part, projected per frame, boxes placed;
  ops_callouts.py, ui_callouts.py (5 Scene & Render > Labels, 6 Animation > Pictures, Music);
  the strips for labels, picture cards and music are made in video.py
- **blender/anim_bars.py ops_anim_bars.py name_sheet.py** – the steps on the time line (task 0480d Moves; task 0856c States = keys): core/anim_bars.py places, hits and
  previews them, ``anim_bars`` draws, ``ops_anim_bars`` has the mouse (``KeyDrag`` writes once, at the release);
  the ghost bar for a drag from elsewhere: tasks/0856/BARS-API.md; ``name_sheet`` = many names in one draw call
  (``blf.draw`` costs 0.14 ms a name without a graphics card)
- **blender/key_states.py** – task 0856a: ``drop(scene, anim, thing, t)``, ``move``, ``remove``, their previews, ``keys`` = the bars –
  ordinary steps, nothing new saved, no undo step of its own (the button's); a kind says what it is
  with ``steps.OnTimeLine``
- **blender/sequence.py** – Assembly sequence step (task 0100): the parts of a subassembly (hoses, chain links left
  out; parts a joint puts on another part ride along), their places at the step's start
  (``_WorldAt`` sets the earlier steps' joints and moves for a moment), keys as Go to pose writes
  them, hide/fade, a trail line per part (``FRTrail.seq_owner``), rays for a blocked way
  (``Rays``), the Preview slider; settings ``FRAnimBlock.seq_*``, the box in ui_motion.py
- **blender/lead_motions.py ops_lead_motions.py ui_lead_motions.py** – task 0309: **lead motions** – ``scene.fresing.lead_motions``
  (``FRLeadMotion``: rows, ``position`` = the slider, its update sets the rows' joints through
  ``joints.set_value``; mechanisms / hoses / cables follow by their own live handlers, in the
  background ``apply`` refreshes them), "moved by …" (``status``, ``lead_last``), from two poses /
  Record / a picked joint, stages, the Lead motion step (``bake_step``: a key per frame, the
  slider's own values); the top bar's **Lead motions ▾** is a popover (``TOPBAR_PT_fresing_lead``)
  drawn by ``ui_topbar`` after the Fresing menu – every workspace, the Client view (▶, Back to
  start, Keep open: ``fr_client_view`` on their classes); the editor and Keep open are function windows

## Learned the hard way

- An animation without steps lasts 1 s (26 frames): a test video needs one short step.
- "Build animation" remembers how things looked when it was first built (visibility, camera) and the
  render queue builds again: hide parts and set the camera *before* building, or the queue shows them.
- Undo/redo after "Build animation" called from a script (no undo step of its own) crashes Blender
  5.2.3 (also without milling, found 5 Nov 2026). Real-app tests call operators like a button
  (`"EXEC_DEFAULT", True`), which pushes the undo step.
- Building an animation again (task 0852b): a camera made active after the last Build is the user's choice and the film
  uses it – Build notes the camera it left active (`animation.LEFT_CAMERA`), so its own cuts and rides are no choice and
  nothing drifts. A film with Camera steps still starts from the camera it remembered at its first Build, one with a
  start scene from that scene's: to give a built film with Camera steps another start camera, `animation.clear_keys(scene)`
  first, then set the camera, then build. Ask `animation.film_camera(scene, a)`, never `scene.camera`, which one it is.
- Blender as a Python module draws no text strips after `read_factory_settings()` once it has drawn some (found
  in 0018, 0025): a pytest that draws text (sequencer text strips) runs in a process of its own
  (`fresh_process` in `tests/test_video_labels.py`). Animated sound volume (keyframes) IS honoured in an MP4's
  audio, animated strip opacity is not.
- A text strip draws its own box, so a label's box is as wide as its text: only the box's centre is certain, the
  line ends under the box. Blender has 128 sequencer channels (`video.CH_*`).
- "Build animation" first puts back the visibility (and pose) it saved at the *previous* Build: a part hidden after
  that Build shows again. Clear the keys, then hide, then build (found in the clash tests).
- `FCurve.update()` merges keys less than 0.01 frame apart (the later value lands on the earlier time). A G-code
  program squeezed into a short video has moves that short: a lift, a move over and the way down became one straight
  cut through the part (found by task 0029). `animation._write` sorts and recalculates handles instead
  (`keyframe_points.sort()`, `.handles_recalc()`); test `test_keys_close_together_are_kept`.
- An animation's start scene (its saved shot) stores the light look, surroundings and weather; Build puts them back.
  Set the look first, then save the shot (the render kit saves it again after setting the weather, task 0112).
- The product video re-times an Assembly sequence step from its parts (``sequence.prepare``): to shorten one, scale
  ``seq_part_time`` too, not only start and duration.
- A label's or caption's place: shot 8's captions cover the lower ~20 % of the picture, and the sea surface outside the
  cut-away hides what lies on the camera's side of a cable under water (task 0173 framed the ROV on the far side).
- **A film with markers: Blender asks the keymap "Markers" before "Dopesheet" in the lower ~40 px of the time line** (task
  0856c, found by its independent tester): Build makes a marker per step, so a press on the second row of bars never
  arrived and X asked "Delete selected markers?". A key over the time line goes in both keymaps. And a modal operator's
  event handler clears its own state in every way out, errors too, and only when that state is still its own (another
  window's drag may have begun).
