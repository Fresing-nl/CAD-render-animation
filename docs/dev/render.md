# Rendering, cameras, light

Read this for: light looks, cameras, camera moves, proposed shots, Render image, Render this view, Quick look, the queue.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/studio.py** (light looks, light in words, blur and turntable numbers),
- **core/camera_moves.py** (task 0854a: ready-made camera moves – ``make(choices, model, part, aspect)`` → ``Move``:
  place, aim and lens at any moment from the box and the ground; ``_closest`` = the nearest the whole
  way keeps the subject in the picture; ``ground_of``, ``swing`` = "Move to" as an arc, ``shake_at``;
  hand-over note tasks/0854/MOVES-API.md),
- **core/shot_rules.py** (task 0784, study 0596: the rules of a good picture S1–S9 as numbers – ``propose`` = three
  ``Shot``s for a ``Model``, ``check`` / ``check_framing`` = the broken rules, ``differ`` = two views
  alike or not, ``Taste``, pacing; no AI)
- **queue_runner.py** – runs queued renders inside a background Blender
- **blender/render.py world.py cameras.py materials.py** (cameras.py: views, blur, sharp spot, turntable camera)
- **blender/turntable.py** – one-click turntable: camera, saved scene and animation "Turntable"
- **blender/queue.py** – render queue: background Blender runs queue_runner.py; a job's paint scheme is set only in
  the background copy (task 0074, ops_queue_schemes.py: 7 Render queue > Every paint scheme)
- **blender/shot_proposals.py** – task 0784: Propose three shots under the camera list – ``Reading`` (parts, paint, use, the whole
  motion: ``motion_points``), ``propose`` / ``replace``, Three others / More / Less, the light row;
  what is a proposal is session memory only (``MADE``), the taste is the user's
  (``<config>/fresing_taste.json``); nothing new is stored in the project but cameras
  Task 0852e: each shot has a purpose (``Shot.purpose``); the close one is judged with the machine open (``Motion``
  = the moments of the film, ``_closest``); ``to_film`` = Use these in the film (``shot_rules.cuts``)
- **blender/quick_look.py** – task 0852c: Quick look = ``Job.steps`` (one picture a step, run by ``fresing.make_quick_look``'s modal):
  drawn with ``GPUOffScreen.draw_view3d`` into one buffer kept for the job; the look (Solid without a
  graphics card, `window_kind`), progress, the Solid offer; words + pace in core/quick_look.py;
  `make` = in one go (tour, PC check: ``background=True`` after ``gpu.init()``)
- **blender/last_picture.py** – task 0822: what became of the last picture, per scene, in memory (Ctrl+Z does not take it back):
  saved / not saved and why / stopped – the picture window's header, the line under Render image,
  Save picture… (`fresing.save_picture`) and Show in folder read it; `<config>/fresing_pictures.log`;
  the save itself: `ops_main._poll`, started again by `tend` (a draw) or `look_after` (mouse, keys)
- **blender/ops_render_view.py** – task 0308: **Render this view** (`fresing.render_view`, under Make and in the header's Make
  list): a temporary camera at the main 3D view's eye, as wide as the view (core/view_camera.py:
  the angle read from `RegionView3D.window_matrix`, the Picture's shape fitted round the view),
  Render image's work (`ops_main.RenderStill`, a mixin: subclassing a registered operator class
  broke the base's registration), then the camera deleted and the scene's put back – after the
  render, a cancel, an error; camera view renders that camera; `stand_in` = a view's matrices
  from a camera (PC check, tests). make_icons.py + core/make_icons.py: Make's large icons, drawn
  as triangles (geometry icons, `bpy.app.icons.new_triangles`); ops_make.py: the outputs strip

## Learned the hard way

- Assigning a render setting to the value it already has stops a running viewport preview:
  set only on change (`render._set`).
- Cycles denoises on the processor by default (`denoising_use_gpu` is False): set it.
- Cycles stops a ray after 8 transparent steps by default and shows black: see-through walls
  and cut-away beams need more (`scene.cycles.transparent_max_bounces`).
- `cameras.add_camera` sets the camera's rotation mode to quaternions: setting `rotation_euler` afterwards does nothing
  (the demo's saved cameras looked away from the vessel). Place a camera with `matrix_world` (task 0077).
- Setting a scene's render engine (``scene.render.engine = "CYCLES"``) while a material-preview render runs froze the
  real app: Blender waits for the preview's thread, which needs the Python lock the script holds (task 0099). A
  temporary scene for baking is a copy of a scene that already renders with Cycles (``web3d.Baker``).
- `cameras.add_camera` fits a camera's far clip to the machine (at least 100 m): on the maker's terrain a small machine's
  camera cut buildings off behind a slanting line (task 0630b; it looked like broken walls). `surroundings.fix_clip` now
  counts the terrain; it runs when a camera is added and when a terrain is made or grown.
- **The 3D view's drawing, picture by picture** (task 0852c): `render.opengl` called once per frame starts EEVEE anew each
  time (Material preview without a graphics card: 5.5 s a picture against 1.9). Keep ONE `gpu.types.GPUOffScreen` and call
  `draw_view3d` with the camera's matrices: its engine lives as long as the buffer, and the view's shading, overlays and
  camera view need switching only round that call. It also draws in a background Blender after `gpu.init()`. Timing such
  a drawing: change the frame first – the same frame drawn again costs a fraction (0.6 s said for 3 s on 11,500 parts).
