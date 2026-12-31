# The app's windows and panels

Read this for: side panel, left panel, windows, areas, workspaces, Client view, keys, menus, picking in the view. See also: `blender` for undo and handlers, `settings`.

One note: `python3 tools/notes.py <file or word>`. New modules: a file of your own in `tasks/layout/` (its README), not a line here.

## Modules

- **core/workspaces.py** (task 0062: the built-in workspaces worked out from the function list, what
  shows – families, ticks, hidden panels –, own workspaces as one .json each in the library
  folder "Workspaces", the text of the "hide what is in use?" question)
- **core/ui_colours.py** (task 0549a: ONE place for the app's own colours – ``Ground`` = the theme's greys,
  ``DARK`` / ``LIGHT``; a drawing with its own colour asks ``pick(ground, today, light)`` / the
  ``Palette`` (shades, Make's ink, the Fr mark, own boxes, tick, dim sheet, ``under``); in Dark every
  value is today's; ``blender/ui_colours.py`` reads the ground and keeps the palette)
- **core/side_look.py** (task 0481a: the side panel's look without Blender – the marker colours,
  the one-pass search ``find_all``, ``plan`` = the bars / rows / frame line / dashes to draw, the
  shades as amounts on the theme's ground ``look``, ``one_open``)
- **core/places.py** (task 0062: ONE table of where each side-panel panel sits – sections, sub-panels in
  the order they show, `where("labels")` = "6 Animation > Labels"; texts that name a place ask
  it; `tests/test_places.py` compares it with the registered panels)
- **blender/panel_cache.py** – task 0482: what the side panel asks at every redraw, kept per file state (object count + `logic`'s tree
  generation; `drop()` on house changes): `model_roots`, `part_count` (2 Structure header), the house
  walk, `explodes_target` (the "Explodes:" line on `logic.cached_tree`); never a pass over the scene
  per redraw (`tests/test_panel_cache.py`, Stress line `stress.panel`)
- **blender/registry.py** – task 0585e: which modules' classes are registered – every module here whose source has a line
  `CLASSES =` (or `PANELS =`), found by name (no list in `__init__.py`); `REGISTERS_ITSELF = True`
  opts out; order = the old chain (`BEFORE_0585E`, never added to) then by name;
  `tests/test_registration_0585e.py` holds 0.2.451's order
- **blender/longjob.py** – the long modal jobs (web 3D export, House bake, clash check) swallow Ctrl+Z while they run
  (task 0120); queue.busy_job: the queue waits / refuses / a save warns while one runs
- **blender/ops_*.py** – operators (ops_surroundings.py: props, put on floor; ops_scene.py: light looks, sharp
  spot, turntable);  ui.py ui_motion.py  side panel (1-8)
- **blender/panels.py** – task 0062: every panel of the Fresing tab draws its own title row (registered `HIDE_HEADER`;
  `install()` runs over the classes before they are registered and puts a `draw` and a `poll`
  round each: a panel file only says `draw_header`, `draw_header_preset`, `draw`). The open set
  is the app's (`is_open`, `set_open`, `open_to`, `show_only` for tests and pictures): sections
  start folded at every start and load, Ctrl+click keeps one open, the section tabs All · 1…7.
  It also puts the lock's `poll` on every `fresing.*` operator
- **blender/side_look.py** – task 0481a: the side panel's look – a POST_PIXEL handler on the UI region reads the left strip
  ONCE a draw, finds the markers `panels.draw_title` / `ui.fold` put in the green arrows (in-memory
  icons) and draws step bars, function rows, the open function's green line, the fold's dashes;
  hands the same read to the lesson highlight (`highlight.draw_shared`); any error or two misses
  = `off()` (one console line, the fallback boxes); Settings > Side panel: One function open at a
  time, Lines and shaded rows; the theme's box outline via `app_colour.EXTRA_FIELDS`
- **blender/client_pin.py** – task 0733: the optional PIN on the Client view – in memory only (a salted hash, core/client_pin.py), set by
  ``fresing.client_pin_set`` (Workspace list, under Client view), asked by Unlock… (``lock.py``), cleared when
  the lock goes off; it keeps a visitor in the Client view and protects no data (list of the ways out in its docstring)
- **blender/workspaces.py lock.py** – task 0062: the project's workspace (`ws_name`, `ws_data`, `ws_ticks`), what a project uses
  (`in_use`), switching, own-workspace files; lock.py = the Client view's lock (operators
  refused except `ALLOWED`, objects unclickable + locked and put back, keys swallowed, Outliner
  replaced) and Blender's own workspace tabs hidden outside Full access; task 0253: Blender's
  harmful keys outside Full access (`BLENDER_KEYS` -> `fresing.blender_key`, poll `keys_quiet`),
  F12 / Ctrl+F12 = the app's render (`APP_KEYS`, `fresing.key_render`), all keys in `_add_keys`
- **blender/ui_top.py ops_workspace.py** – the top of the Fresing tab: Workspace switcher + family ticks, What's next card,
  section tabs, Make (each output's own settings panel as a popover; also in the 3D view's
  header)
- **blender/ui_setup.py ops_setup.py** – task 0062: the Set-up window – a second window with a tab "Set-up": CNC mill and
  mechanism one step at a time (`SETUPS`), the step kept in the project
- **blender/highlight.py** – task 0062: what a lesson points with – a button, a folded section, a part (six looks behind
  Preferences > Lesson highlight); nothing runs unless something is pointed at
- **blender/hover.py** – hover highlight while picking an axis (task 0088): ``look`` = the work of one mouse move
  (``scene.ray_cast`` + ``decals.through`` = ``cast``, the CAD face from ``fr_face_starts``,
  ``joints.axis_from_hit``), ``start``/``on_event``/``prompt``/``pick``/``end`` for a click
  picker's modal; two draw handlers (POST_VIEW face + axis, POST_PIXEL text), nothing in
  bpy.data; used by ops_motion (Add joint / Set axis), ops_cylinders, ops_doublearm
- **blender/ui_left.py ops_make.py** –  task 0260: two panels – the **left panel** is the 3D view's toolbar region (TOOLS): Live
  preview + Build & play (also in the folded strip), update notice, Workspace, Learning hub
  (View | Show me | Build it yourself, `hub_state`, `fresing.hub_mode`), its stops, Lesson,
  Favourites, What's next (panels with `LeftPanel`; `panels.LEFT`, `panels.side_window`); its
  width is written into Blender's stored region width (`sizex_address`, found and checked by its
  neighbours; `set_width`, `ensure` at every load); Blender's tool buttons are swapped out by
  `quiet._no_tools` outside Full access. The right panel keeps Make (one row of icons or the
  list, `prefs.make_open`), the tabs, Set-up window…, 1 … 8. ops_make.py = an **output window**
  per Make output (`fresing.make_window`, made by `ops_setup.open_window(mark="fr_output")`, tab
  "Make"); `winplace.py` (Windows, ctypes) brings it to the front and puts it where it was
- **blender/form_window.py** – task 0282: **function windows** – a function's form (Make a crane, Save as my own workspace,
  the PC check …) in a window of its own instead of a dialog: ``invoke`` ends in
  ``form_window.open(self, context, width=, height=, title=, confirm=)`` (``confirm=None``: only
  Close). The values are a property group made from the operator's own properties on the window
  manager (``make_group``), its ``draw`` draws them (``_Self`` / ``_Layout`` hand Blender the
  group), Make = ``fresing.form_ok`` runs ``execute`` in the main window with its undo step
  (refused / failed: the window stays and says why); the window is 0271's kind (mark ``fr_form`` =
  the operator id, ``ops_setup.PAGE_MARKS``); size + place in the settings file
  (``prefs.window_places``, ``ops_make.remember`` / ``kept_size``); Esc / Return over it;
  another project closes them. ``WINDOWS`` / ``POPUPS`` = the inventory, built at register from
  each operator's ``fr_form`` (task 0585c; ``tests/test_form_window.py``)
- **blender/areas.py page_fit.py** – task 0821: ``areas`` = the ONE place that splits and closes areas (never while a panel in them may
  slide: Blender stops; ``set_regions`` = the ONE way to switch a side region or header; ``split_off`` a piece for a window, ``close`` / ``close_all`` rest first);
  ``page_fit`` = every app window's page (and the lead motions' strip) follows a resize; checked with
  ``tools/panel_slides.py`` (reads Blender 5.2.3's memory: slides that point at a panel that is gone)
- **blender/app_layout.py** – task 0563: the app's own Blender started without its layout (Blender's Restart): Open Fresing Render;
  task 0821: right after a crash it does so by itself, once per crash (``<config>/fresing_crash_start.json``)
- **blender/editors.py** – task 0221: Blender's right-hand column (Outliner + Properties next to the main 3D view) closed on
  every load the app tidies, Fresing > Show / Hide Blender's editors, the choice in
  `<config>/fresing_layout.json` (default hidden; always hidden in the Client view: `lock.apply`
  asks `editors.request`), Region Overlap off once (the solid side panel); screens are changed
  only from a timer and nothing sets a 3D view's settings until it was drawn (`settled()`)
- **blender/quiet.py** – task 0241: a quiet window outside Full access – the 3D view header (View, gizmos, overlays,
  X-ray, shading + Make; Blender's own in any mode but Object Mode), no tool header row (from a
  timer after `editors.settled`), the top bar's right part without Scene / View Layer, the splash
  with Fresing's lines, File > New / Ctrl+N = New project; switched by `lock.blender_ui`; only
  Blender's own entry of a class's `draw._draw_funcs` is swapped (`swap`), so appended items stay;
  Fresing > Show all of Blender / Back to the Fresing window (`fresing.blender_all`, scene["fr_ws_before_all"]); task 0332: Edit / F4 menus without Rename and Preferences, a render's image-editor header in the app's words, no
  redo panel, the main window back on the app's Blender workspace (`LOUD_WS`, "Layout") when it
  turns quiet; ops_settings.quiet_main hides Blender's side-panel tabs in the main view
- **blender/context_menu.py** – task 0253: the right-click menu in the 3D view outside Full access – ``fresing.view_menu`` (right
  mouse / Menu key, lock.APP_KEYS) picks the part under the mouse (``HIT``), selects it as a left
  click would and opens Blender's object menu with its own draw swapped (``quiet.swap``) for
  ``_draw``: Zoom to it, Show in 2 Structure, Hide, Show only this, Show all, Add a label here,
  Add joint here… (``fresing.ctx_*``); Client view: viewing entries only, hides in the view only
  (``CV_HIDE``, shown again when the lock goes off)

## Learned the hard way

- Blender keeps a separate add-on list per app template: the template switches the extension
  on in a `load_post` handler.
- `layout.panel()` folds need the full panel width (not inside a box).
- Operator tooltips: `bpy.types.X_OT_y.bl_rna.description` is empty; ask
  `bpy.ops.x.y.get_rna_type().description`. A property group that defines its own `name` has two
  `name` properties in `bl_rna.properties`; the UI uses its own (the last one).
- Blender keeps the line breaks of an operator's docstring in its tooltip, so a docstring wrapped in
  the source showed a sentence broken in the middle. `register()` joins the lines (test:
  `test_tooltips_have_no_line_breaks`); a `description()` should return one line too.
- In-app updates: a panel's place in the side panel follows `bl_order` and, for equal numbers, the order
  of registration; a negative `bl_order` does not put it on top (the update notice is registered first).
- Property definitions (`update=`, `get=`, `set=`) in a file with `from __future__ import annotations`: Blender
  evaluates them while the file is read, so the function must be defined *above* the class. A lambda calling a
  function defined further down raised NameError ("Show joint arrows", 0.2.19; test
  `test_show_joint_arrows_toggle`).
- Blender keeps a panel's open / closed state per panel name once drawn, and an add-on cannot set it (task 0062):
  "sections start folded at every start", "a tab opens its section" and "a lesson opens the fold" are only possible
  with the app's own title rows (`HIDE_HEADER` panels; sub-panels of such a panel work, three levels deep). A `poll`
  put on a panel class after it was registered is ignored: put it on before (`panels.install`).
- A side-panel panel shown with `layout.popover(panel=...)` is asked its `poll` like in the side panel: a panel that
  hides when its section is folded would grey out its popover button. The Make list has small popover panels of its
  own that draw the settings panel's body (`panels.body_of`), with `ui.popover_width()` so texts wrap at the
  popover's width.
- Replacing `TOPBAR_HT_upper_bar.draw_left` (or a menu's `draw`) changes Blender's own UI without deleting anything;
  the top bar is no area of the screen, so it redraws only at the next window redraw. A key in an add-on keymap whose
  operator's `poll` is False passes on to Blender's own key – a lock can swallow Delete / Tab only while it is on.
  Simulated keys reach nothing while the splash screen is open: send Esc first.
- A header row's state is right-aligned only when the label sits directly in a row with `alignment = "RIGHT"`
  (`header_status` sets it on its own row): a default row nested in a right-aligned one is drawn left.
- The app's own projects (test tour, demo, PC check, self-test, site kit) start with `read_homefile` and so take the
  user's preferences: the default template (set aside there since long) and, since 0062, the default workspace – a
  user who starts in the Client view would get a locked PC check. They call `workspaces.use_all(scene)`.
- An object made while the Client view's lock is on gets its lock mark at the next scene update – before the code
  that made it has set its own `hide_select` / `lock_*` (an import locks its parts in place a little later). The
  unlock puts such objects (`lock.NEW`) as the app itself leaves them, not as they were at that moment.
- A script cannot set a region's width (`Region.width` is read-only; task 0260). The 3D view's toolbar region keeps
  its width in `ARegion.sizex` (16 bits, px at UI scale 1): `ui_left.sizex_address` finds it next to the region's own
  width and height, type 5 (TOOLS) and alignment 3 (LEFT), checks it against the width on screen, and only then writes
  it; switching `show_region_toolbar` off and on makes Blender take it at once. A panel drawn by a base class
  (`VIEW3D_PT_tools_active` draws with `ToolSelectPanelHelper.draw`) is found in its draw list by the base's name
  (`quiet._own`).
- Blender 5.2.3 crashes (segfault) when a 3D view's settings are SET (`show_region_toolbar`) after an area beside it
  was closed with `screen.area_close` and before the window was drawn again – also when the window had been drawn
  before, also after `wm.redraw_timer`; reading is safe. Closing areas inside a `load_post` handler crashed too (task
  0221). Change screens from a timer, and set nothing on a 3D view until a draw handler has run (`editors.settled()`):
  every timer that tidies the view after a load waits for `editors.busy()` (`ui_header._tab`, the test tour's
  `ops_tour._go_pending` – it crashed `ui_test_tour.py` on GitHub –, the Set-up window's split, which otherwise measured
  the view before the column was closed). Closing the column makes BOTH the 3D view and the timeline under it grow.
- Replacing a menu's or header's `draw` (`cls.draw = f`) drops every function other add-ons appended or prepended:
  Blender keeps them in a list on the wrapped draw (`cls.draw._draw_funcs`, made by `cls._dyn_ui_initialize()`), with
  the class's own draw as one entry. To redraw Blender's part only, swap that one entry (`quiet.swap`, task 0241). A
  splash open at the start (the app shows it) swallows simulated keys: send Esc first (Ctrl+N did nothing until then).
- Closing an app window (``wm.window_close``) and switching the workspace to or from the Client view in the same
  timer step crashed Blender 5.2.3 (segfault; task 0271's real-app test) – the lock changes the main window's areas
  while the closed window is still being freed. Give each its own step. Measured there too: playing an animation (9 s)
  fired ``depsgraph_update_post`` once and a Cycles Live preview not at all – neither is a sign of the user.
- A sidebar (UI region) always draws a tab strip in Blender 5.2.3 – Blender's Tool / View / Animation beside ours in a 3D
  view, "Text" in a Text editor, and even ONE tab ("Misc") for a single panel without a category (task 0271). A region
  without tabs: the 3D view's toolbar region. A region whose stored width (times Blender's DPI factor, not only the UI
  scale) does not fit its area is hidden as "too small" – it is laid out and its draw runs, but nothing shows: fit it by
  the measured ratio of its pixels to its stored width (``ui_left.fit_width``). A ``poll`` for one of Blender's own
  panels must take exactly (cls, context) – no default arguments – and needs the class registered again.
- In a 3D view's toolbar region (the page of Fresing Settings and of the function windows) Blender's "Frames" keymap takes
  Esc first (`screen.animation_cancel`, whose poll is always true): an Esc in the add-on's "Window" keymap, or in "3D View
  Generic", never ran (task 0282). The add-on's Esc sits in "Frames" with `head=True`; its poll lets it pass elsewhere.
  Return in "Window" works.
- Blender 5.2.3 draws every ordinary icon at 16 px whatever the button's size (`scale_y`, `scale_x`, picture icons from
  `bpy.utils.previews`, expanded enum rows: measured, task 0308); only a **geometry icon** (`bpy.app.icons.new_triangles`,
  as Blender's toolbar uses) is drawn larger – twice as large, but started where a 16 px icon starts, so in a button
  without text it sticks out to the right. With `text=" "` the icon goes to the button's left edge and shows whole
  (`blender/make_icons.icon_button`); the `range` argument changes nothing. A side panel whose stored width does not fit
  beside a toolbar region is squeezed AND drawn empty (no tabs, no panels) – leave ~12 px (`ops_setup.STRIP_GAP`).
- Subclassing a registered operator class (`class B(A)` where `A` is a registered `bpy.types.Operator`) breaks `A`:
  "unable to get Python class for RNA struct" and its execute no longer did its work (task 0308). Share the code as a
  mixin (`ops_main.RenderStill`) that both classes take with `bpy.types.Operator`.
- An operator called through `bpy.ops` from inside another operator pushes no undo step of its own, even with the undo
  argument True (Blender counts the outer call): a function window's Return first called `bpy.ops.fresing.form_ok`, and
  the pose it saved could not be undone. Both the button and the key call one plain function (`form_window.press_ok`),
  which calls the function's operator once, at the top. In Blender as a Python module the undo argument crashes (no
  undo stack): pass it only when not `bpy.app.background`.
- An operator's ``bl_rna.properties`` are the Operator struct's own (``properties``, ``layout`` …), not the operator's
  settings: read those from ``bpy.ops.<cat>.<name>.get_rna_type().properties``. String annotations (``from __future__
  import annotations``) of a new class are evaluated by Blender at registration in the class's ``__module__`` – a
  property group made from an operator's annotations needs the operator's module (``form_window.make_group``).
- The top bar keeps its last drawing: tagging areas, ``wm.redraw_timer`` and toggling the status bar did not make it
  draw a changed button in a real-app test (task 0309). A mouse move over one of its menus (File) and off again does.
  Its Lead motions button is found by drawing the top bar with and without it and comparing the pixels
  (``tools/ui_test_lead_motions.py``); a click on it needed a second click after a workspace switch (the first only
  focused the bar).
- Setting a 3D view's `show_region_hud` (the "Adjust Last Operation" box) back to True from a timer crashed Blender 5.2.3
  (segfault, also in a plain Blender with --factory-startup; task 0332); False worked. Its update needs the area in the
  context: set it inside `context.temp_override(window=, screen=, area=, region=)` (`quiet._set_hud`). A finished
  render's "Frame / Time / Mem" text is the image editor's `overlay.show_text_info`, not its header.
- An icon made in memory (`bpy.utils.previews` + `icon_pixels_float`) is drawn as **premultiplied** colour: write
  rgb × alpha, or its soft edges come out too light (a bright fringe round the side panel's green arrows, study 0481;
  `side_look.arrow`).
- **Every selection change made the hover / click ray's boxes stale** (task 0553d): `hover._on_update` staled them at
  any depsgraph update, so after each click the next ray went to Blender's whole-scene ray (13 ms on stress, ~117 ms on
  the 100k ship) instead of the boxes (0.5 / 3 ms). A selection-only update cannot be told from an eye-hide (both: the
  scene alone, one update, no flag), so the app's click says so first (`hover.own_selection`, one update, 2 s). To read
  what a click may select use `context.selectable_objects` once (~2 ms at 11,500 objects, right straight after a hide)
  – `visible_get()` + `hide_select` per object cost ~20 ms; set operations (`selectable.intersection(members)`, `wanted
  - before`) run in C. `select_set` itself is ~0.9 µs an object: ~95 ms for 100,000, the floor of a whole-model click.
- **A menu opened from a modal operator on the mouse button going DOWN is answered by the same click going up** (task
  0857a, seen only in the real app): the release lands on the menu's row under the mouse. Keep the modal running and open
  the menu at the RELEASE (`ops_cylinders.button_up`). And in a real-app test never move the view in the step that sends
  a click: the click is worked off after the step, in the new view.
- **A key over the main 3D view goes in the keymap "Frames"** (task 0779, measured in the real app): Blender looks there
  before "3D View Generic" (where the app swallows T) and "3D View"; the arrows, Esc and T registered in "3D View" never
  arrived, Enter did. ``part_show``'s Esc sits there too: whoever needs Esc first adds a function to
  ``part_show.ESC_FIRST``. And a window-manager property with ``update=`` updates the whole scene at every set: a list
  that is read again after an update then reads itself again for ever – use ``get=`` / ``set=``.
- **A CLICK_DRAG event stands where the mouse is NOW, not where it was pressed** (task 0797): after a quick flick that is
  metres past a small thing. Pick with ``event.mouse_prev_press_x / _y``. And ``hover.pick`` / ``hover.cast`` answer for a
  machine's parts only: a prop reads as "nothing" – use ``hover.ray`` when anything may be under the mouse. A drawing
  handler never reads a modal operator's ``self`` (Blender frees it on an error, an undo, another project – "StructRNA …
  has been removed" at every redraw): keep the state in a plain Python object. ``self.name`` of an operator is read-only.
- **Never open a window in the same call that adds joints (or any list rows)** (task 0779): the side panel's buttons
  still point at the rows as they lay before the list grew, and opening a window before they are drawn again stopped
  Blender every time (Ctrl+V with 4 Motion > Joints open, on `main` since 0293). Open it from a timer
  (`first_interval=0.2`), as ``ops_copy._open_place`` and "Add model from project" do.
- **Never close an area whose panels may slide** (task 0821, the owner's crash of 22 Dec: `ui::handler_panel`, an access
  violation at the next mouse move). When a function opens, closes or changes height, the panels under it slide for 0.3 s;
  the slide hangs on the *window*, and Blender 5.2.3 stops only the slides of an area's top panels when it closes – a
  sliding **sub-panel** is freed with the area. The app closed such an area at every window it opened (a piece bigger than
  half of the view is the user's own view: Blender makes the smaller half new). **`blender/areas.py` is the only file that
  may split or close an area** (`split`, `split_off`, `close`, `close_all`; `tests/test_areas.py` refuses the operators
  elsewhere). Reduce Motion is no cure: with it on a slide still lives until the next timer tick. `tools/panel_slides.py`
  sees a slide left behind without needing the crash. In the same way a tooltip's timer (0.5 s) points at the region the
  mouse rested in: a piece has its gizmos off and rests 0.6 s when it was the user's view.
- **Never set `show_region_*` directly** (task 0821, found by its independent tester): a timer sometimes runs while
  `bpy.context.window` is None, and switching a side panel, toolbar or header then stops Blender 5.2.3 (5 of 5 runs with a
  1000 x 700 main window). `areas.set_regions(area, show_region_ui=True)` names the area's own window; `tests/test_areas.py`
  refuses the direct way. Give `temp_override` the window and area, never `screen=` (refused while an area is full screen).
- **A load does not always bring new windows** (task 0821): with Blender's *Load UI* off the windows, screens and areas stay
  at their addresses (only the screens' `session_uid` changes), and every timer that is not `persistent` is gone – what was
  half done stayed so. Keep an `areas.Place`, make the timer persistent, and clear what is known of areas in `load_post`,
  not `load_pre` (a file that cannot be opened runs `load_pre` too).
- **A page as wide as its area is drawn empty** (task 0821): Blender squeezes a toolbar region that no longer fits to the
  area's edge (556 px in an area of 556) and shows nothing; the page wants 4 px less. `blender/page_fit.py` fits every app
  window's page again after a resize – a new window with a page adds its mark to `page_fit.wanted`.
- **The status bar is no area of the screen either** (task 0822): words appended to it stayed after the render ended;
  `screen.show_statusbar = …` does not draw it again. Keep `context.area` from its own draw and tag that
  (`ops_main._BARS`), only while its window is open. And `render_complete` handlers run on the render's own thread.
- **A modal operator hears only its own window** (task 0852c): Esc and Ctrl+Z pressed in the Make window never reached a
  job started in the main one. Quick look puts a small listener in every other window (`fresing.quick_look_keys`), and
  ends itself when Undo is picked in the Edit menu (`undo_pre`: the old scene references are dead).
