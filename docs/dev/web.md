# Web page, landing page, demo project

Read this for: the 3D web page and its film, the landing page and its render kit, demo project and demo kits.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/web3d.py** (web 3D model, task 0099: the glTF 2.0 writer/reader + checks, box UVs in 0.2 m
  tiles, welding, 16-bit points/UVs, seamless tiles, the one-file viewer page),
- **demo_model/** – the model maker of the demo (tasks 0076, 0153, 0166; task 0247: the bare ship), no Blender:
  params.py (``ShipParams``, ``ParkParams``), route.py (shared route geometry: lines, arcs, rope
  routes), geom.py shapes + scene tree + STEP writer (the library of every test model and
  lifting_model/ too – keep it as it is), vessel.py (the ship with her deck crane, a plain deck),
  deck.py (the quay), park.py + turbine*.py + substation.py + occ.py (the wind park and the cable
  on its seabed), layout.py (files demo_vessel / demo_park / demo_quay.step, sheets
  demo_route.json, demo_joints.json), make.py = the command line, run as its own program
- **site/** – the landing page https://fresing-nl.github.io/CAD-render-animation/ (task 0047): index.html +
  style.css (Fresing palette A, IBM Plex Sans + Mono in fonts/; task 0267: picture / video / 3D
  model rows that scroll sideways from media.json, one inline script for their arrows; the page
  how-it-works/index.html; tools.json = the header's tool switcher), brand/ (Fresing logos), media/ (pictures,
  video, media.json: captions + credits), CREDITS.md; render_kit/ (the owner's Windows kit: "Make site
  pictures.bat" + make_site_pictures.py + models.ini; task 0112: projects.py makes a model that moves
  from its sheet projects/<model>.json – joints, cylinders, poses, the loop – with the app's own
  functions; video = turntable | product | animation, weather per model, the expected time, start
  later, one result zip site_pictures_<date>.zip; task 0268: a section with `jobs =` is a run
  choice – a start-window row that makes only the stills / clips it names, e.g. [Redo 21 Nov] –,
  a camera stored exactly (`camera_at`, `camera_turn`), `crop`, `names`, `views = none`). tools/build_site.py builds it into dist/site
  (--take <zip or folder>: the kit's result in); .github/workflows/pages.yml publishes it (after
  each release, on site-only pushes to main, by hand). The kit itself: .github/workflows/
  site-kit.yml builds it (tools/make_site_projects.py --kit) and puts it on the DRAFT release
  "site-kit" (on main when the kit or its makers change; by hand)
- **blender/web3d.py** – web 3D model (task 0099): the visible parts -> one .glb; each Principled input that is fed
  by nodes is baked once per node signature as a 0.2 m tile (one bake object, one atlas; a
  48 px look first drops inputs that are one number), decals on their own UVs; the bake scene
  is a COPY of a Cycles scene (switching an engine froze the real app); ops_web3d.py (Export…,
  progress, Cancel), ui_web3d.py (5 Scene & Render > Web 3D model); viewer: fresing_render/web/
  (model-viewer 4.4.0, Apache-2.0); site: "Turn it yourself" -> model/index.html.
  **The app's own objects on the page (task 0735):** a module says ``WEB_PARTS = web_objects`` (``fn(scene)``
  -> its mesh objects; hidden ones are dropped by ``web3d.objects``) and, for what cannot go along,
  ``WEB_LEFT = web_left_out`` (-> texts for the line under Export…) – found by name, no list to edit;
  a mesh with two levels of detail (``fr_lod``) goes along as one level (``web3d_drawn.one_level``)
- **blender/web3d_size.py** (task 0737, with core/web3d_size.py): a look that repeats at a **size of its own** – a
  picture material (``fr_texture``), the workshop's looks – is baked over that size: ``find`` (which looks),
  ``bake`` (one look, laid as it lies in the hall), ``corner_uv``; core = ``workshop_rule`` (a new
  workshop recipe adds its line there, else it is a 20 cm square), ``plan`` (repeat or once, px per
  metre), ``Tile.transform`` = its KHR_texture_transform; tests/web3d_look.py = what the page shows at a spot
- **blender/web3d_film.py** (task 0252): the **Film** – the built Animation camera read in `Job._motion`'s
  pass through the frames (place, turn, fov from `calc_matrix_camera`), the video's cuts, and
  with the export's tick boxes its captions, labels (point in its part's glTF node) and title /
  end card -> the page's `ST.films[0]`; core/web3d_film.py = pose in three's world, thinning
  between cuts, delta-int JSON, `sample` = what fr_page.js plays; the Film button and the
  overlays in fr_player.js; `set_up_test` (crane: ride, path, cut, aim) for tests + PC check
  **the project's own ocean type on the page (task 0407)**: core/web3d_sea.py = its numbers
  (`block`: 64 rows with their own periods, crest push, white caps, colours) and the short waves'
  loop (`detail`); its twin web/fr_sea.js (change both) draws them; fr_page.js lines marked
  `// [sea]` go only into a page that has `sea.rows` – such a page is format 2, any other stays
  byte for byte
- **blender/web3d_doors.py** (task 0736): the **workshop on the page** (its parts = `maker_workshop.WEB_PARTS`) – a roller
  curtain, a sectional's panels and an overhead crane's hoist rope are ONE mesh each that the page bends
  itself (`_FR_DOOR` per point; formula in core/web3d_doors.py, its twin web/fr_doors.js – change both);
  fr_page.js lines marked `// [hall]` / `// [bent]` go only into a page that needs them
  (`web3d_env.page_script`), so any other page stays byte for byte; `page` / `worst` = the check of tour + PC check
- **blender/web3d_rope.py** (task 0613c): the **hoist rope** – "FR rope <crane>"'s line split by its vertex groups
  (drum / head / block), each point in the coordinates of a page node that rides on the same joint (`_best`;
  none shown = left out, the result says so) -> `ST.ropes`; core/web3d_rope.py = the entry + `points`, the
  twin of fr_page.js `updateRope` (the tube is drawn again after every `leadPose`, also in the Film)
- **blender/demo.py** – task 0228: **demo kits** – `build_project(kit=…)` sets the app's own stages aside and runs only
  the kit's maker (stage `kit_model`, `core/demo_kit_run.py`) and the stages its module registers;
  `core/demo_kits.py` checks / unpacks / lists kit zips (kit.json), the app is `fresing_app` inside
  a kit; Help > Make demo project…'s list + Add a demo kit… / Remove in ops_demo.py; `PUBLIC`
  (the app's own demo in the list); test kit tests/data/demo_kit_test (zip in fresing_render/data)
  task 0769: a kit's stage `demo.queue_films` puts its film in the project's queue; the build
  hands every waiting job to this PC's render queue (`queue.films_of` -> `scene["fr_queue_films"]`,
  `queue.hand_in` after Make and at open; `queue_store.hand_in`: once per job id, made again = the
  old waiting film gives way)
- **blender/demo.py** – demo project "Vessel in a wind park" (task 0077; task 0247: the ship alone – the cable-lay
  equipment is a private demo kit): Help > Make demo project; a background Blender runs the
  model maker, imports, makes the ship's 13 joints, the crane's hoist wire on its drum (the hook
  follows the wire), sea + quay scenes, cameras and the animation "What it can do today" (~1 min)
  as a list of named **stages** (``@stage``); demo_park.py = the park's stages (placed by the
  route sheet's ``place``, left out of the clash check by ``clash.NO_CLASH``); ops_demo.py (Make,
  Cancel = kill the build's program tree + delete the folder, Open)
- **tools/make_site_web_models.py** (task 0111): the landing page's moving 3D models (test mill tool
  changes, Thor) exported with Soft light and put on the page by build_site.py --web-model;
- **tools/make_site_projects.py + site_projects/** (task 0112): the site's moving models from their own
  sources (cloned at pinned commits; the IEA 15 MW turbine of task 0116 from the owner's STEP on
  the draft release site-kit: iea15_source.py reads + measures it in the turbine frame, iea15.py
  converts it – tower | monopile, mirrored blades, joints from round faces, loop, decals,
  cameras –, turbine_parts.py makes the invented parts, occ.py OCP helpers): thor.py reads Thor's FreeCAD Assembly4 files (a4.py) – the
  joints from the attachment frames, checked by round faces on both sides of each hinge, the
  gears coupled by their tooth counts; ceb.py splits the brick press's fused cylinders into
  barrel and rod and fixes the source's faults; stepout.py writes the STEP with the moving bodies
  as nested sub-assemblies; each model's sheet goes to site/render_kit/projects/
- **tools/inventor/** (task 0104, not part of the app): draft Inventor iLogic rule + Fusion script that
  write <assembly>.fresing.json (constraints, joints, places), README with the owner's steps,
  prototype/ = the app side worked out and tried in Blender (motion_plan.py, try_in_blender.py)

## Learned the hard way

- Cycles bakes one object at a time over the whole target image: 8 bake planes into one atlas took 18 s, the same
  quads as one object 3–5 s (task 0099).
- Open-source CAD was not drawn to move (task 0112). Thor's Assembly4 frames say where two sub-assemblies meet, but
  which of a frame's axes is the hinge differs between its sub-assemblies (the elbow's is Y, the others Z): a joint
  axis read from CAD is checked by round faces on **both** sides of the hinge (the forearm's own round body made the
  wrong vertical elbow axis look right from one side). The CEB press's drawer is 1.6 mm wider than its way, the
  plates above reach 3.4 mm into it, its cylinder sits 1° off level and the main cylinder 11 mm off the chamber: run
  the clash check on a converted model before trusting it, and slide a part along its rails, never along a tilted
  cylinder that pushes it (it sank 2.3 mm into the frame). A one-piece toothed belt cannot run round a turning
  pulley: a belt inside the machine is hidden for good (the app's "excluded"), and said so.
- The IEA 15 MW turbine's CAD blades are drawn for a rotor that turns anticlockwise seen from the front (the leading
  edge, found as the thick end of the chord, points that way); real turbines turn clockwise: `iea15.py` mirrors them.
  Three blades share one shape: name each occurrence (`stepout` sixth item) or the importer calls all three "BLADE 1".
- A browser without a window with `--virtual-time-budget` (`core/web3d_env.read_page`) jumps its clock ahead whenever
  the page waits for something nothing holds (work off the main thread, the graphics process starting) and then writes
  the page out as "loading": the PC check's `web3d.small` failed 5 of 6 times on a web machine (task 0062), and on
  GitHub's Windows now and then (5 tasks; the whole line took 5–6 s for a 20 s clock). A `fetch` under way holds that
  clock (busy work still uses it, 1:1, and each fetch a few ms). Task 0242's stage marks (a copy of the page writing
  `data-fr-stages` on `<html>`) showed that on Windows 0.5–3.7 s of the clock went by before the hold started – it sat
  at the end of `fr_page.js` – and the hold stopped at "ready", before the first picture the checks read. The hold is
  now the page's **first script** (`_HOLD` in `web3d_env.py`) and lasts until the first picture is drawn (self-test:
  both answers); `read_page` opens a page still "loading" once more with a 60 s clock (`tries`, `tries_note`). A page
  waiting on a read that never ends (a stream) keeps the clock stopped for ever: a time-out, not "loading".
- Web page handles dragged on the 3D view (task 0218's slices): a capture-phase `pointerdown` listener on the canvas with
  `stopImmediatePropagation` runs before OrbitControls' own listener on the same element, so the view does not turn and
  no click is counted; tests drag them at their screen points (`partTools.handles()`) in a window wide enough that the
  tool panel (top left) does not cover them.
