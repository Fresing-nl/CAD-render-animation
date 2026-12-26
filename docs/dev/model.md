# The model: import, structure, model update, bodies, parts library, project format

Read this for: STEP import and its cache, 2 Structure, sorting and groups, copies, model update, parts split into bodies, the parts library, Use this set-up on…, the project lock, saved-project format. See also: `joints` for what a model update keeps; `docs/DEVELOPMENT.md` for how an import works, with timings.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/compat.py** (task 0352: the project format number `FORMAT`, `BASELINE_FORMAT`, the upgrade
  chain `STEPS` – plain data, `plan` / `run` / `chain_problems` –, the newer-project message,
  `FAMILY_DATA`, the test projects' `compare` and `NOT_CHOICES`)
- **core/bodies.py** (task 0760: a part of several bodies split into parts – which parts split
  (``wanted``), the mesh cut by the body of each face (``fr_body_faces``), names (the file's,
  else "NAME body 1" biggest first, loose faces "NAME surfaces", past ``LIMIT`` "NAME small
  pieces"), the counts for the Import settings)
- **core/parts/** (task 0859a: the parts library, mm – a **kind** (beam, bolt, pipe, wheel, gears) = one file with a line
  ``KINDS =``, found by name; ``__init__`` = the contract (``Field``, ``Kind.read / fix / parts / arrows / joints``),
  ``shapes`` = ``Turn, Plate, Bend, bar, Copies`` → mesh with round faces known, ``step`` = the same as solids,
  ``check`` = what is wrong with a kind; how to write one: tasks/0859/PARTS-API.md)
- **core/** – no Blender: fasteners (DIN/ISO names), rules, RAL table, materials, size presets, templates,
- **importer/** – STEP reader (OpenCascade via OCP) and the runner that starts it as a subprocess
- **importer/step_reader.py** – reads STEP -> tree.json + meshes.npz cache; meshes on all cores with helper processes;
  facets by size (task 0074, `FACETS`): big parts capped in mm, small standard parts lighter
- **importer/packed.py** – task 0848: the app's own STEP files shipped packed (``KB-20.step.gz``); everything says ``KB-20.step``, who opens it
  or looks whether it is there asks here (``isfile``, ``on_disk``, ``read_bytes``, ``copy`` = plain for the user)
- **importer/runner.py** – ImportJob: starts the reader with Blender's own Python, follows its progress
- **blender/build.py** – builds objects from the cache (one mesh per unique part)
- **blender/logic.py** – sorting rules, groups, structure, exclusion
- **blender/reimport.py** – model update to a new STEP revision, keeping all work
- **blender/project_lock.py** – "in use by" lock for shared projects
- **blender/bodies.py ops_bodies.py** – task 0760: Split into its bodies / One part again – the choice on the model root's import
  settings (``split``, ``split_names``), applied by a model update on the same cache
  (``reimport.update_model``: ``_split_pairs`` pairs the part with its new sub-assembly);
  ``carry_over`` moves painted faces, decals and labels to the body they sit on (or back),
  ``losses`` = what cannot come along, named in the window before OK; test model
  test_bodies_a/_b.step from tools/make_test_bodies.py
- **blender/parts.py** – task 0859a: a library part in the scene = a model root with its choices only (``fr_part``: kind, version,
  settings): ``make / change / attach / let_go / turn / to_step``; a resize writes the SAME mesh under a new name
  (a new mesh = 1.6 s at 25k parts): keep per-mesh results under ``build.mesh_id(me)``, never ``session_uid``
  alone; fixed to a machine = the constraint ``build.HOLD``: walk up with ``build.above(ob)``, not ``ob.parent``
- **blender/parts_drives.py** – task 0859f: parts put on each other's shafts – ``put`` (placed key on key by the kinds' ``ports(s)``, sized, held, coupled),
  ``run`` / ``stop`` a chain or toothed belt (``tracks.add``), ``cylinder`` (-> cylinders.py), ``change`` in place of
  ``parts.change``; core/parts: drives, bearings, hydraulics, chains.py (links on ``core/tracks.Loop``, the centre
  distance from a whole number of links); tasks/0859/DRIVES-API.md
- **blender/same_setup.py** – task 0769: Use this set-up on… – ``find`` = the sub-assemblies the same as one (shapes by mesh
  points / faces / size to 0.1 mm, places by the CAD matrices; the odd one named), ``apply`` =
  the source's joints, cylinders, mechanisms, way covers, hoses, cables + drums onto each, placed
  by T = target @ source⁻¹ (a follower of a joint outside keeps its leader, its ratio's sign
  turned when its axis points back); the window ``fresing.use_setup_on`` in ops_copy.py;
  test model test_same_parts.step from tools/make_test_same_parts.py (``set_up_test_model``)
- **blender/compat.py** – task 0352: the format stamp on every save (`save_pre`, first), the upgrade chain on load
  (`load_post`, FIRST – put back in front at every `load_pre`), a project from a newer app look-only
  (`blocked()`: the app's Save, backups, the queue and a model update ask it; Blender's own save
  of the newer file keeps it aside as "<name> (Fresing Render 0.2.X).blend"), `summary` /
  `picture` for the test projects (tools/make_compat_project.py, tests/data/compat/)

## Learned the hard way

- float32 rounding made ~2,000 parts look "moved" after an import: compare with `MOVE_EPS`.
- OpenCascade orders some internal maps by memory address: meshing a binary copy of a part
  can give another triangle order (same triangles). Compare meshes by counts and positions,
  not byte for byte.
- Inventor adds a version to part names ("Section 1 v8"): match test-model parts by name or `name + " v"`.
- A copy of a part (`ob.copy()`) keeps `fr_cad_basis`/`fr_rest_basis`: a pose or a start scene puts it back on the
  original's place. Give it its own basis when a test moves it.
- A STEP part whose shape is several solids (a compound of boxes) came back from the importer **without its colour**
  (OpenCascade's writer puts the colour on each solid, the reader on sub-shapes): its frames rendered in the group's
  default colour (task 0076). Task 0759 fixed it for every file (`step_reader._face_colours_of`: a body's colour goes
  to its faces – face > shell > solid > part, all one colour = one coloured part; `step_meta.scan` the same); our own
  test models still make every part one solid (`fuse`, a pipe swept along a route) and
  `fresing_render/demo_model/geom.write_step` still refuses anything else. Supplier-style files:
  `tools/make_test_composite.py` → `test_composite.step` (bodies, surfaces, inside-out patches, a curves-only part).
- Loose patches (faces outside any solid) are put one way by the reader (task 0759, `step_reader._open_sides`): faces
  that meet along an edge (matched by points, `EDGE_ROUND_MM`, so patches with their own edges count) must run that
  edge opposite ways; a closed set goes outwards, an open sheet the way most of its area points. A part whose faces are
  all in solids is never looked at (one `TopExp_Explorer(…, FACE, SOLID)`).
- Bringing objects in from another project (task 0551c): link its scene, copy only the chosen objects (`o.copy()`),
  make local copies of the linked meshes / materials / pictures the copies use (`user_map(subset=…)`, then set the
  pointers yourself – `ID.user_remap` costs ~14 ms per datablock at 30k objects), then remove the library. Linked
  objects' names count in `bpy.data.objects.keys()`: pick new names from the LOCAL ones. Linking objects into a
  collection the scene already shows costs ~2.4 ms each at 25k objects: fill a new collection first, then link it
  into the scene. `libraries.remove` of a big link costs 3 s at 25k, 13 s at 100k objects in this project.
