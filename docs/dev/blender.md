# Blender 5.2.3: what it does to you

Read this for: undo, handlers, stale places, big models, node trees – for everybody who writes `blender/` code. See also: `app` for windows, areas, keys; `joints` for drivers.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **blender/idprops.py** – store_array: arrays into ID properties safely (task 0038)
- **blender/live_made.py** – task 0810: what a live update (frame handler, timer) makes, kept safe from undo – ``with updating():``
  round the live update, ``made(kind, idb)`` round every ``.new()`` in it; just before an undo / redo
  loads those are taken out (``take_out``), right after it every ``draw_again_after_undo(fn)`` draws
  them anew; ``undoing()`` = write nothing now; used by machining, chips, coolant, liquid
- **blender/tree_maps.py** – task 0431: one parent -> children and one object -> collections map per operation (`Maps()`,
  or `with tree_maps.operation():` + `tree_maps.children(ob)`); never `ob.children`,
  `children_recursive` or `users_collection` per part (`tests/test_tree_maps.py` counts them)

## Learned the hard way

- `logic.Tree(scene)` walks the whole scene: make it once per operation, never inside a loop
  (one per tree row cost 4.6 s on the EGR model). In `UIList.filter_items` and other code that
  runs at every redraw, read collection columns with `foreach_get`, not row by row.
- Python references to items of a collection property (`scene.fresing.joints[i]`) become
  invalid when that collection grows or shrinks: keep names (or the joint's Objects) and look
  the item up again; compare items with `==` or by name, never with `is`.
- `wm.quit_blender` in a background Blender only closes it when the running script ends.
- A child object is not hidden with its parent. Decals (task 0024) hide through plain MAX drivers on
  their part's `hide_render` (work with scripts off, in animations and in the queue), and `logic.Tree`
  leaves them out, so hiding a subassembly never hides a decal on its own in the view.
- Writing a small mesh with `from_pydata` + `normals_split_custom_set_from_vertices` took ~0.15 s even
  for 1,600 triangles; `foreach_set` + a `custom_normal` point attribute (as `build._new_mesh`) is
  many times faster – it matters when a mesh is rebuilt while the mouse moves.
- A new or newly parented object has no world matrix until the next update (`matrix_world` is still the
  identity): when building a chain of new empties, pass the parent's world matrix yourself
  (`cylinders._place(..., parent_world)`); the rod's empty first landed twice as far out.
- Blender 5.2.3 corrupts its memory when an array ID property gets a NumPy array of **another length**
  (`ob["x"] = np.zeros(250)`, later `ob["x"] = np.zeros(2000)`): "free(): invalid size" or a segfault a little later,
  wherever the next big allocation happens (milling crashed this way, 0037/0038). Store arrays only with
  `blender/idprops.store_array` (deletes the key first); `tests/test_idprops.py` refuses `["…"] = np.` in `blender/`.
- Geometry Nodes in Blender 5.2 (task 0058, first seen in the 0075 study): a modifier input is
  `mod.properties.inputs.<identifier>.value` (not `mod["Socket_1"]`), the identifier comes from
  `node_group.interface.new_socket(...).identifier`. Geometry *made* by nodes has no material slot: it renders white
  until an (empty) Set Material node gives it slot 0, which the object's own slot then fills. Object Info "Relative"
  copies and transforms the whole source mesh for every user (0.37 ms per hose on a 195,000-point shapes mesh): read it
  "Original" and bring only the sampled points into the object's space (Self Object → Object Info → Invert Matrix →
  Transform Point: 0.055 ms). An object hidden in the view that a modifier input points at *is* evaluated.
- A driver on an **object's custom property** does not make Blender work out that object's Geometry Nodes again
  (measured: a 32,000-point tube, 0 ms per frame), and a material reads the property with an Attribute node of type
  OBJECT, in Cycles and EEVEE: a pattern that must move every frame (the cable's stripes, task 0078) moves by such a
  driver, never by changing the geometry. A node tree with a Scene Time node is worked out at every frame: a shape
  that stands still gets a tree without one.
- Geometry Nodes 5.2: the Capture Attribute node has a ``Selection`` socket at index 1 – address sockets by name
  (``cap.inputs["len"]``), or the value goes into the selection and every point reads 0 or 1 (task 0078).
- Geometry made by nodes brings its own empty material slot: a material on the object's own *mesh* (slot link DATA) is
  then lost and the shape renders white. Link the slot to the OBJECT and put the material there (``spool._materials``),
  as the CAD parts have it.
- A Geometry Nodes modifier costs per object even when it does next to nothing (task 0079, 4-core web machine): a
  pass-through modifier ~0.007 ms per object per frame, moving the object's own geometry (positions, custom normals,
  bounds) about as much again. 146 track parts: +2.3 ms; the demo's 432: +7 ms. A per-part tree of 45 nodes cost
  hardly more than one of 10: work out what all parts of a track share once, on one object (fields over one point
  per part), and let each part only pick up its matrix (``Sample Index`` of a FLOAT4X4 attribute).
- A FLOAT4X4 attribute is written column by column (``attributes.new(n, "FLOAT4X4", "POINT")``, ``foreach_set`` of
  ``M.T``). FloatProperty is 32 bits: a loop length of 2.2 m reads back 2.1999998 (compare with 1e-6).
- Never key a cache that outlives a project on a datablock's memory address (`as_pointer()`): after a project is opened,
  a new mesh of the same size often gets the old one's address. `gcode._rest_tip` did, and the PC check's 4-axis tool
  got the 5-axis tool's tip (same name, mesh name and point count, 40 mm apart): the bar was left uncut on 3 GitHub runs
  (task 0127). Key on the content (`gcode._shape_sig`) and drop such caches in `load_post` (`gcode.forget`). Tests that
  clear a module's cache by hand before each model hide this: the PC check opens many projects in one Blender.
- A `name` that other settings refer to needs an update callback that tells them (task 0160: a renamed cable left its
  drum without a cable). Blender gives no old value: keep it in a hidden property (`FRCable.name_was`).
- A bare `ob.update_tag()` tells Blender 5.2.3 that *everything* of the object changed, its shading too, and Blender then
  goes over every object of the scene again: on the 11,228-part stress model a joint drag step cost 75–82 ms with it,
  15 ms with `update_tag(refresh={"OBJECT", "DATA"})` (what Blender's own slider tags; task 0326) – whatever the
  joint's size. Any scene update there costs ~15 ms by itself (a lone empty moved costs the same): Blender's floor for
  that many objects. On a per-move path tag only what changed (`joints.tag_moved`); followers, mechanisms, cables and
  hoses follow just the same.
- **Parts the app hides are "disabled in viewports"** (task 0381a: `logic.set_visible_flags` sets `hide_viewport` with
  the eye; study 0381: half of 11,500 objects hidden = 19.4 ms per update with the eye, 8.4 ms disabled). A disabled
  object's `matrix_world` is NOT updated when its joint or parent moves (unless a shown child needs it): read a hidden
  part's place with `logic.world(ob)`, or run a batch read inside `with logic.awake(scene):` (`@logic.reads_hidden`;
  `joints.cad_pose` and `machining.sample` already do, so joint edits, copies, model updates and a hidden spindle
  head that still cuts are right – the last one found by `test_air.py` on GitHub). A driver on a child that reads a
  disabled part (decals' hide) is not re-run by itself: `set_visible_flags` tags such children – found from one map
  of the file per Hide (`logic._driven_children`), never `ob.children` (~2.5 ms a call on 11,000 objects: 20 s to hide
  4,876 bolts; task 0415 V2), and code that gives a child a driver calls `logic.drop_driven()`. A part hidden by hand
  in Blender keeps only its eye; animation keys (`fr_anim_hide`) own `hide_viewport` while a Build stands.
- **Hiding many parts: `logic.set_visible_flags_many` / `set_hidden_many` / `set_eyes`, never a loop** (task 0811). Every
  `hide_set`, `hide_render =` and `hide_viewport =` makes Blender 5.2.3 go over all objects of the scene (3 ms for the three
  together at 25,000 objects without a window, ~11 ms in the app): 11,000 parts took 35–137 s, now ~3 s. `foreach_set` on
  `bpy.data.objects` tells Blender nothing: write one switch the normal way afterwards, and `o.pass_index = o.pass_index` per
  object, or drivers read the old value. The eyes go through Blender's own Hide / Show hidden, which want a 3D view of a
  window that shows THIS scene (with a window on another scene – a crane being put down – Blender crashed) and run the
  live handlers half-way (`handlers.pause_live`). `hide_view_clear` opens every eye of the scene, so the others are shut
  again. One by one stays cheaper up to ~100 parts. `tests/test_hide_in_one_go.py` compares both ways part by part.
- A pool of helper processes that writes jobs to a helper in the master's own thread blocks when a job is bigger than
  the pipe (about 4 KB on Windows, 64 KB on Linux) and the helper is still busy – with a hung helper for ever; and
  answers of a call that ended in an error were taken by the next call (task 0368's independent reviewer, all
  reproduced). `core/weld_pool.py`: a writer thread per helper, one answer queue, every job tagged with its call,
  timed from when it was sent. The real-app guide pictures of a sub-panel came out empty when the project's workspace
  hid it (`tools/guide_screens.py` welds modes call `workspaces.use_all`; other per-panel modes still do not).
- Blender's `nodes.new` slows as a tree grows (6 ms a node at ~2,000 nodes): the hull foam's three steps to its rest
  point written out took 36–43 s to build. One node group called four times (`surroundings._surface_group`) took 10.
- A `depsgraph_update_post` handler that reads `u.id` of `depsgraph.updates` can segfault: after
  `bpy.data.objects.remove` / `meshes.remove` and a `view_layer.update()` (a model update's weld carry-over) the list
  still names the freed meshes (task 0475's first run: two crashes on GitHub, none on the web machine). A handler that
  only needs "something changed" asks `depsgraph.id_type_updated("MESH")` etc., never the single IDs.
- What a depsgraph update says (Blender 5.2.3, measured in task 0488a): a re-parent, a new / removed / linked object and
  a hide update the SCENE and its COLLECTIONs (`depsgraph.id_type_updated`) – Blender rebuilds its relations and lists
  every object, without flags; a move lists only objects, each with `is_updated_transform` (a dragged joint: all its
  parts, ~3 ms a pass over 10,000); a rename lists its object with no flag; a custom property set lists nothing. The kept
  part tree goes by these (`handlers._keep_or_drop`) and never reads `u.id`.
- `ob.children`, `ob.children_recursive`, `ob.users_collection` and `scene.objects.get(name)` each search the whole file
  (or scene) at every call: 2.5 / 2.5 / 0.7 / 0.6 ms on the 11,228-part stress model. Asked per part, a cut on the
  whole model took 34 s before every render, X-ray on every part 23 s, a mechanism on the whole model 23 s (task 0431:
  0.2 / 0.5 / 0.03 s with one map per operation, `blender/tree_maps.py`; a name map built in the loop that already
  walks `scene.objects`).
- **Blender 5.2.3's undo takes the project in memory to be exactly its last undo step** (task 0565: Ctrl+Z after Paint
  faces stopped the owner's app). Memfile undo keeps an object that is the same in the step it leaves and the step it
  loads AS IT IS IN MEMORY – so a part changed after the last step (painted inside a modal whose one step comes only at
  its end) kept its new material slot, pointing at a material that undo had just removed; the next Ctrl+Z read that
  pointer: a crash in `object_foreach_id` (shortest sequence: paint a face, New group, paint, New group, paint, Ctrl+Z
  twice). Rule: a modal that changes the project on its own clicks and lets keys pass (`PASS_THROUGH`) pushes an undo
  step after every change (`ops_panels.undo_step`) and has no `UNDO` flag of its own (its step at the end came after
  an undo made while it ran and wiped the redo). Twelve other modals still change IDs while passing Ctrl+Z through
  (task 0565's report lists them). A project just opened in a background Blender has an empty undo history: Undo
  needs two pushed steps before `ed.undo.poll()` is true.
- Blender 5.2.3 floors on a big model (task 0498, ship test models, bpy module, 4 cores): a Scene / property-group
  property with `update=` makes Blender re-evaluate the whole scene at every set (~150 ms at 25k objects, ~0.7 s at
  100k), even with an empty callback; the same property with `get=` / `set=` costs nothing (the lead slider and the
  Structure row index use get / set). Any change of the depsgraph's relations – a new object, an action assigned or
  removed, `hide_viewport` toggled – costs ~1.7 s at 25k and ~7–8 s at 100k, and any selection change 0.17 / ~0.85 s.
  Build keeps a record of the objects it tagged (`animation.BUILT`) so Stop and Build again touch only those.
- `bpy.data.temp_data()` + `libraries.load` into it aborts or segfaults Blender 5.2.3 whenever another Python thread
  runs (the app's helper threads do; reproduced without the app too; task 0551c). Never use `temp_data`: read another
  project by linking (`libraries.load(link=True)`) and taking the library away again (`bpy.data.libraries.remove`),
  or append a small datablock into this file and remove it. An append leaves its (empty) library behind: remove it too.
- **A live update (a depsgraph or frame handler) runs after the last undo step: it never gives an object a NEW
  datablock** (task 0682, crash hunt 0670 C3 / C4). The hoses' and cables' live update made a new shapes mesh whenever
  the number of points changed (a Build, Stop, a via point): undo kept the shapes object as it was in memory, pointing
  at that mesh, freed it, and the next read stopped Blender ("Mesh … is outside of main database", then exit 139).
  Rewrite a mesh the app owns in place (`flex.fit_points`: `clear_geometry` + `vertices.add` on the same mesh – undo
  keeps or reads a mesh whole, so its own numbers may change), write nothing between `undo_pre` and `undo_post`
  (`flex.undoing()`), and a datablock a live update must MAKE gets an undo step right after it (`flex._made_live`).
- **Taking a datablock out in a live update and making it again is the same crash** (task 0810, crash hunt 0724 F7): the
  milling's timer (0.3 s after a model update) removed the "FR chip" shapes and made them new; Ctrl+Z twice + a redo kept
  their collection as it was in memory, pointing at the freed objects. Write into the ones that are there
  (``chips._ensure_shapes``); what a live update has to make goes through ``live_made.made`` – taken out just before an
  undo loads, drawn anew after it. An undo step of its own does not work there: after a Ctrl+Z the live update makes it
  again and adds a step again, so the user never gets further back and loses redo. Such a case is found by checking,
  after each undo, that every object pointer – also ``collection.objects`` – is one of ``bpy.data.objects``.
- **Never make objects or node trees in a `render_init` handler** (task 0800): Blender 5.2.3 has not taken them in yet when
  its render reads the scene, and stops (segfault; only in a render started by Blender itself on the main thread, so in a
  background run: `tests/test_compat_projects.py`). Make them before the render is started, as `section.sync_for_render`'s
  callers do.
- **NumPy's `@` on big arrays starts threads that wait for each other when several programs calculate at once** (task 0861a,
  the pytest workers: a 25 ms picture took seconds). Many points times one small matrix: write the three products out
  (`core/soil._along`), or run with `OPENBLAS_NUM_THREADS=1`.
