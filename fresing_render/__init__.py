"""Fresing Render: photo-realistic renders of large STEP assemblies, built on Blender.

The package is split so the logic can be tested without Blender:
    core/      pure Python (fastener recognition, rules, materials, presets, templates)
    importer/  STEP reader (OpenCascade) that runs in its own process
    blender/   everything that talks to Blender (bpy)
"""

__version__ = "0.2.760"

_modules = []


def _classes():
    """Every class the app registers, before ``_all_classes`` puts the panels in their places (task 0585e: found by
    name in ``blender/`` – a module with ``CLASSES`` needs no line here; ``blender/registry.py`` says how)."""
    from .blender import registry
    return tuple(registry.classes())


def _all_classes():
    """Every class in the order it is registered (task 0062): the panels of the Fresing tab sorted the way the tab
    shows them – Make, tabs, then each section with its sub-panels in the order of ``core/places.py`` (a sub-panel
    shows in registration order) –, the panels of the left panel in their order (task 0260: Live preview and
    Build & play, update notice, Lesson (task 0713: above Workspace, so a step that opens a panel never pushes Back / Next
    out of sight), Workspace, Learning hub, its stops, Favourites, What's next), and each of
    them given the app's own title row and its ``poll`` (``panels.install``)."""
    import bpy

    from .blender import lock, ops_part_show, ops_workspace, panels, ui_left, ui_top
    from .core import places
    classes = list(_classes())
    head = list(panels.CLASSES) + list(lock.CLASSES) + list(ops_workspace.CLASSES)
    for extra in (ui_left.TOP + ui_left.HUB, ui_top.LEFT + ui_top.LEFT_END):
        classes += [c for c in extra if c not in classes]
    classes = [c for c in classes if c not in head and c not in ui_top.POPOVERS]
    tab = [c for c in classes if isinstance(c, type) and issubclass(c, bpy.types.Panel)
           and getattr(c, "bl_region_type", "") == "UI" and getattr(c, "bl_category", "") == "Fresing"]
    left_order = ["FRESING_PT_left_quick", "FRESING_PT_app_layout", "FRESING_PT_update", "FRESING_PT_lesson",
                  "FRESING_PT_workspace", "FRESING_PT_hub", "FRESING_PT_tour", "FRESING_PT_review", "FRESING_PT_add_list",
                  "FRESING_PT_favourites", "FRESING_PT_next"]
    left = sorted((c for c in classes if panels.is_left(c)),
                  key=lambda c: left_order.index(c.__name__) if c.__name__ in left_order else len(left_order))
    rest = [c for c in classes if c not in tab and c not in left]
    by_name = {c.__name__: c for c in tab}
    known = set(places.SECTIONS) | set(places.PLACES)
    top = [c for c in tab if c.__name__ not in known and not getattr(c, "bl_parent_id", "")]
    ordered = top + [c for c in ui_top.TOP if c not in top]

    def under(parent):
        for name in places.children(parent):
            if name in by_name:
                ordered.append(by_name[name])
                under(name)

    for sec in places.SECTIONS:
        if sec in by_name:
            ordered.append(by_name[sec])
            under(sec)
    ordered += [c for c in tab if c not in ordered]             # a panel core/places.py does not know yet: at the end
    late = [c for c in rest if c.__name__ in ("FRESING_PT_settings_window",   # task 0271: in the toolbar region too,
                                              "FRESING_PT_form_window")]      # (task 0282: a function window's page)
    rest = [c for c in rest if c not in late]                                 # after the left panel's parts
    out = (head + rest + left + ordered
           + list(ui_top.POPOVERS) + late)
    ops_part_show.install(out)                      # task 0476c: before the panels' wrapping
    panels.install(out)
    return tuple(out)


def register():
    import os
    import bpy

    if os.environ.get("FRESING_OVERLAY_CHECK") == "1" and not bpy.app.background:
        from .pccheck import overlays
        overlays.listen()

    from .blender import clash, coolant, decals, handlers, hover, linkages, machining, project_lock, props, updates
    from .blender import vessel_motion
    from .blender import quiet as _quiet
    _quiet.plain_indexes(props.all_classes())    # task 0449: a list's active row is no animation (its right-click menu)
    _quiet.plain_indexes(_all_classes())
    props.register()
    from .blender import import_settings
    import_settings.register()               # task 0340: the import settings window's rows
    from .blender import ops_looks_words
    ops_looks_words.register()               # task 0785: the words lines (3 Looks, the import window)
    decals.register()
    from .blender import screens
    screens.register()                       # task 0579b0: the screens' settings and their own handlers
    from .blender import welds
    welds.register()                         # task 0319: the welds' settings (before the panels that draw them)
    from .blender import measure
    measure.register()                       # task 0322: the measurements' settings, the labels' draw handlers
    from .blender import support_tags
    support_tags.register()                  # task 0889d: the tonnes beside the supports under a load
    from .blender import panels
    panels.register()                        # task 0062: the section tab's setting, before the panels that draw it
    for cls in _all_classes():
        if issubclass(cls, bpy.types.Operator) and cls.__doc__ and "\n" in cls.__doc__:
            # the docstring is the tooltip: Blender keeps its line breaks, so a docstring wrapped in the
            # source would show a sentence broken in the middle
            cls.__doc__ = " ".join(cls.__doc__.split())
        bpy.utils.register_class(cls)
    from .blender import make_icons
    make_icons.register()                    # task 0308: the large icons of Make
    from .blender import settings_store
    settings_store.register()                # task 0283: every setting read from the app's own file, kept on change
    from .blender import units_choice
    units_choice.register()                  # task 0536b: the user's units (fresing_units.json), scenes follow Sizes
    try:
        from .blender import workspaces as _ws
        _ws.keep_for_existing_user()         # task 0294: an existing user keeps All functions; a new one gets Essentials
    except Exception as exc:  # noqa: BLE001 - never stop the start over it
        print("Fresing Render: workspace for new projects not checked:", exc)
    from .blender import locations
    locations.register()                     # task 0272: the folders per kind, set-ups, export places (after the settings)
    from .blender import side_look
    side_look.register()                     # task 0481a: the side panel's overlay (its theme field: app_colour below)
    from .blender import modes as _look
    _look.register()                         # task 0549b: the look (Dark / Fresing Light / Follow Windows) under the colour
    from .blender import app_colour
    app_colour.register()                    # task 0477a: the app colour into Blender's theme, Make's icons (after the set-ups)
    handlers.register()
    from .blender import hide_later
    hide_later.register()                    # task 0875b: the slow half of a hide waits until the mouse rests
    try:                                     # task 0557: the kept text size, before the first window is drawn
        from .blender import view_start as _text_size
        _text_size.apply_kept()
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: the text size was not put back:", exc)
    from .blender import lock, ui_left, ui_top, workspaces
    from .blender import highlight
    highlight.register()                     # task 0062: what a lesson points with (nothing runs until one points)
    from .blender import lesson
    lesson.register()                        # task 0230: the lessons (nothing runs until one is started)
    from .blender import view_colours
    view_colours.register()                  # task 0855a: a new project starts with the new colours and light
    lock.register()                          # task 0062: the Client view's lock (keys, new objects)
    from .blender import addon_guard
    addon_guard.register()                   # task 0783: the line when a code add-on is on
    ui_left.register()                       # task 0423: a message saved with the file is not shown as current
    workspaces.register()                    # the project's workspace after a load; the open sections at a save
    ui_top.register_header()                 # "Make" in the 3D view's header
    from .blender import ops_tour
    ops_tour.register_handlers()
    from .blender import ui_header
    ui_header.register_handlers()
    from .blender import ui_topbar, welcome
    ui_topbar.register_handlers()            # task 0199: the Fresing menu in the top bar
    from .blender import editors
    editors.register_handlers()              # task 0221: a 3D view drawn after Blender's column was closed / shown
    welcome.register_handlers()              # task 0199: the welcome and What's new at the start
    from .blender import gpu_choice
    gpu_choice.register_handlers()           # task 0296: the graphics card checked at the start, the calm notice
    from .blender import quiet
    quiet.register()                         # task 0241: the quiet window, decided at the start
    from .blender import context_menu
    context_menu.register()                  # task 0253: the right-click menu (switched with the quiet window)
    from .blender import pick
    pick.register()                          # task 0553a: the app's own left click (the part under the pointer)
    from .blender import pick_list
    pick_list.register()                     # task 0553c: Alt+click "Pick from list"
    from .blender import pick_header
    pick_header.register()                   # task 0553b: the level row + breadcrumb in the 3D view's header
    from .blender import ops_usage
    ops_usage.register()                     # task 0181: counting, the session, My usage in the Help menu
    from .blender import ops_settings
    from .blender import ops_motion
    ops_motion.register()                    # task 0422: Esc in the maximised Graph Editor goes back
    ops_settings.register()                  # task 0271: the presence marks in the keymap (only real input counts)
    from .blender import ops_queue_pc
    ops_queue_pc.register()                  # task 0515: Ctrl+Q asks to keep a later start of the PC's one queue
    from .blender import keys
    keys.register()                          # task 0295: Settings > Keys (its search field)
    from .blender import ui_material_picker
    ui_material_picker.register()            # task 0273: the Materials window's choices on the window manager
    from .blender import form_window
    form_window.register()                   # task 0282: Esc / Return in a function window, close them at a load
    from .blender import search_window
    search_window.register()                 # task 0537c: the search window's keys, the Learning hub's field
    from .blender import xviews
    xviews.register()                        # task 0480c: the Exploded views window's state, click, save handlers
    from .blender import ops_ground_drag
    ops_ground_drag.register()               # task 0797: press on a selected machine or prop and drag it over the ground
    from .blender import drive, drive_dots, drive_view
    drive.register()                         # task 0846c: the kinds of vehicles, a load forgets what was worked out
    from .blender import cable_lift
    cable_lift.register()                    # task 0870d: a load forgets the films
    from .blender import vehicle_ride
    vehicle_ride.register()                  # task 0847c: a vehicle on its wheels rides over the ground it drives on
    from .blender import vehicle_tyres
    vehicle_tyres.register()                 # task 0847e: its tyres squash (after a ride)
    from .blender import vehicle_drive
    vehicle_drive.register()                 # task 0847g: its wheels turn and steer on a drive (after the ride's hook)
    from .blender import vehicle_combos
    vehicle_combos.register()                # task 0884c: what hangs behind it comes along (the last hook of a drive)
    from .blender import rail_drive
    rail_drive.register()                    # task 0905e2: a train is no ground, it is carried by a film
    drive_view.register()                    # … paths in the 3D view: hover, press and drag, wheel, X, right click
    drive_dots.register()                    # … the drives' own lines and dots
    from .blender import cable_run
    from .blender import run_dots
    run_dots.register()
    cable_run.register()                     # task 0879b: a cable run's line is a drive, its pit and marks go into the live ground
    from .blender import rail_drive_view
    rail_drive_view.register()               # task 0905e2: the ways of trains
    from .blender import ops_vehicles
    ops_vehicles.register()                  # task 0836g: the page's colours and dirt
    from .blender import ops_parts, parts_arrows
    ops_parts.register()                     # task 0859b: the parts library's box (a field per setting of every kind)
    parts_arrows.register()                  # … the green arrows of a selected part in the 3D view
    from .blender import keep_open
    keep_open.register()                     # task 0927: the second Esc that closes the window things are placed from
    from .blender import place_sun
    place_sun.register()                     # task 0863e: the north arrow is one of them
    from .blender import drive_live
    drive_live.register()                    # task 0846d: a drive with the keys is put back before a save, an undo, a load
    from .blender import xview_trails
    xview_trails.register()                  # task 0480h: trail lines in a render
    from .blender import xview_client
    xview_client.register()                  # task 0480g: the Client view's sliders (nothing stored)
    from .blender import anim_bars, ops_anim_bars
    anim_bars.register()                     # task 0480d: the step bars drawn on the time line
    ops_anim_bars.register()                 # task 0480d: a press on a bar (Dopesheet), the hover (Window)
    from .blender import ops_key_states, ui_add_list
    ops_key_states.register()                # task 0856b: the place of a right click on the time line
    ui_add_list.register()                   # … Add in its header, Add here in its right-click menu
    from .blender import ops_add_drag
    ops_add_drag.register()                  # task 0856d: its rows dragged onto the time line
    from .blender import round_edges
    round_edges.register()                   # task 0855b: a new project starts with rounded edges
    from .blender import areas, page_fit
    areas.register()                         # task 0821: when an editor's panels were last drawn (nothing sliding is closed)
    page_fit.register()                      # task 0821: the pages of the app's windows follow a resize
    from .blender import ops_lead_strip
    ops_lead_strip.register()                # task 0572c: the lead motions window's strip (draw handler, its keys)
    from .blender import first_setup
    first_setup.register()                   # task 0276: the first-start set-up's values, its window closed at a load
    from .blender import render_pace
    render_pace.register()                   # task 0567: Settings > Graphics card while rendering (get / set only)
    from .blender import ops_server
    ops_server.register()                    # task 0878b: the render server's fields (get / set only)
    from .blender import finish_view
    finish_view.register()                   # task 0514: the labels, logo and cards over the camera view
    from .blender import about
    about.register()                         # task 0206: About Fresing Render in the Help menu
    from .blender import gear_pictures
    gear_pictures.register()                 # task 0544: the gear pictures (made on demand, freed at unregister)
    project_lock.register()
    from .blender import ops_backups
    ops_backups.register()                   # task 0246: the backup timer, the start question
    from .blender import app_layout
    app_layout.register()                    # task 0821: started by Blender's Restart after a crash: the app opens again
    from .blender import project_name
    project_name.register()                  # task 0291: Ctrl+S / Ctrl+Shift+S, File > Save / Save As, the save browser
    machining.register()
    coolant.register()                       # after milling: the milled block's cut faces get the wet sheen too
    from .blender import liquid
    liquid.register()                        # task 0346: the coolant liquid on the machine
    from .blender import liquid_lab
    liquid_lab.register()                    # task 0347: the liquid's six checks (test tour)
    from .blender import sea_detail
    sea_detail.register()                    # task 0404: the finer sea follows its bake at load
    from .blender import loops
    loops.register()                         # task 0857f: closed rings, before the mechanisms they may drive
    from .blender import wake
    wake.register()                          # task 0838b: a film's wake map, made again where the cache lacks it
    linkages.register()
    clash.register()
    from .blender import film_check
    film_check.register()                    # the clash check before a render (task 0852h): undo / load hooks
    from .blender import finishes
    finishes.register()                      # task 0274: the finishes' far-away fade follows the camera
    from .blender import web3d
    web3d.register()                         # task 0189: the Web 3D panel's estimates kept until a change
    from .blender import section
    section.register()                       # cutaways (task 0086): new materials of cut parts get wrapped
    hover.register()
    from .blender import view_nav
    view_nav.register()                      # task 0564: its keys in the 3D view (wheel, middle mouse, Home)
    from .blender import joint_show
    joint_show.register()                    # task 0290: a clicked joint shows its arrow and what it moves
    from .blender import part_show
    part_show.register()                     # task 0476a: Esc, a render or another project ends a row's picture
    from .blender import copy as copy_paste
    copy_paste.register()                    # task 0293: a new or opened project forgets what was copied
    from .blender import pattern, ui_pattern
    pattern.register()                       # task 0798: light copies follow their original when it is moved
    ui_pattern.register()                    # task 0798: the outlines while Pattern… is open
    vessel_motion.register()
    from .blender import underwater
    from .blender import water_contact
    water_contact.register()
    underwater.register()                    # task 0841: a camera in the water sees the sea from inside
    from .blender import floaters                # task 0840b
    floaters.register()
    from .blender import jets, jets_view         # task 0898c
    jets.register()
    jets_view.register()
    from .blender import flex
    flex.register()                          # hoses and drag chains (task 0058): live shapes, clash hook
    from .blender import paths
    paths.register()                         # cables and paths (task 0078): live shapes, clash hook
    from .blender import lay_window
    lay_window.register()                    # task 0532e: the Lay line window's lists dropped on load
    from .blender import spool
    spool.register()                         # drums and carousels (task 0080): clash hook, caches
    from .blender import tracks
    tracks.register()                        # tracks and belts (task 0079): clash hook, caches
    from .blender import people
    people.register()                        # people (task 0157): clash hook, the paths' overlay
    from .blender import tc_person
    tc_person.register()                     # the operator at a tool change (task 0156): clash hook
    from .blender import lifting
    lifting.register()                       # task 0201: the CoG symbol's draw handler, caches dropped on load
    from .blender import gear_nodes
    gear_nodes.register()                    # task 0545: the lifting-gear canvas (node tree, its layer, the strip)
    from .blender import gear_window
    gear_window.register()                   # task 0546: the Lifting gear window (pages, picking, the canvas's hooks)
    from .blender import maker_window
    maker_window.register()                  # task 0619: the Surroundings maker (its help line in the view)
    from .blender import own_gear_view
    own_gear_view.register()                 # task 0606: Make lifting gear (its fields, drawing, keys)
    from .blender import multi_window
    multi_window.register()                  # task 0611: the Multi-crane lift window (its fields, strip, drawing)
    from .blender import maker_workshop
    maker_workshop.register()                # task 0620a: the workshop's cache dropped on load
    from .blender import maker_doors
    maker_doors.register()                   # task 0622a: the doors that open (a leaf hook, AFTER, PROBLEMS)
    from .blender import maker_doors_motion
    maker_doors_motion.register()            # task 0622c: rows of a door made again follow it, past-limit notes
    from .blender import maker_cranes
    maker_cranes.register()                  # task 0623a: the workshop's cranes follow it (an AFTER hook)
    from .blender import maker_terrain, maker_map
    maker_terrain.register()                 # task 0627b: the terrain's save / load / undo handlers
    maker_map.register()                     # task 0627b: the Map view's drawing and its hook on the terrain
    from .blender import maker_water
    maker_water.register()                   # task 0631b: the water's save / load / undo handlers, its hooks
    from .blender import maker_falls
    maker_falls.register()                   # task 0850a: waterfalls, weirs and rapids on the rivers (hooks of the water)
    from .blender import moving_water
    moving_water.register()                  # task 0862b: water that moves round parts, after the water's own handlers
    from .blender import wading
    wading.register()                        # task 0874: … also in the sea, and over the live ground
    from .blender import surroundings
    surroundings.register()                  # task 0638: the open ground follows the terrain and the workshop
    from .blender import maker_coast
    maker_coast.register()                   # task 0873a: the beach beyond the terrain, its save / load, its hooks
    from .blender import maker_area
    maker_area.register()                    # task 0860h: surfaces, quays and fences follow the terrain
    from .blender import shore_maps
    shore_maps.register()                    # task 0842b: the waves on the terrain's own coast, made in the background
    from .blender import maker_roads
    maker_roads.register()                   # task 0629b: the roads' ribbons, holes in the ground, save / load / undo
    from .blender import maker_extras
    maker_extras.register()                  # task 1015a: bridges, quays, fences, gardens: the same
    from .blender import vehicle_terrain
    from .blender import drive_road
    drive_road.register()                    # task 0847d: a drive along a road moves with it
    vehicle_terrain.register()               # task 0847d: ruts, potholes and the fine ground under vehicles, after the roads
    from .blender import maker_scatter
    from .blender import ocean_floor
    ocean_floor.register()                   # task 0805: the floor's shapes are not saved, made again at opening
    maker_scatter.register()                 # task 0628b: the plants' save / load / undo handlers, after the terrain's
    from .blender import rails
    rails.register()                         # task 0904b: railway tracks, after the terrain's own handlers
    from .blender import rail_beside
    rail_beside.register()                   # task 0904f: what stands beside and hangs above them, after the tracks
    from .blender import maker_rails
    maker_rails.register()                   # task 0904c: tracks laid over changed ground again, after the roads
    from .blender import close_up
    close_up.register()                      # task 0918: Close-up forms never go into a file or an undo step
    from .blender import soil
    soil.register()                          # task 0861b: the live ground's timer and handlers, after the terrain's
    from .blender import ground_cut
    ground_cut.register()                    # task 0869b: the look into the ground follows new tiles and a changed terrain
    from .blender import maker_scatter_view
    maker_scatter_view.register()            # task 0819: big woods, after the plants
    from .blender import maker_looks
    maker_looks.register()                   # task 0621a: the workshop's looks in 0620's LOOKS / AFTER hooks
    from .blender import maker_site, maker_site_view
    from .blender import maker_workshop_things
    maker_workshop_things.register()                  # task 0860d: the loose things in a workshop (AFTER, PROBLEMS)
    maker_site.register()                    # task 0630b: the buildings' ground (an AFTER hook)
    maker_site_view.register()               # task 0630b: a building taken hold of in the view (hover, drag, drawing)
    from .blender import maker_roads_view
    maker_roads_view.register()              # task 0629c: a road's points taken hold of in the view
    from .blender import maker_rails_view
    maker_rails_view.register()              # task 0904c: … and a railway track's
    from .blender import maker_falls_view
    maker_falls_view.register()              # task 0850b: the marks where a river drops, a click picks one
    from .blender import maker_looks
    maker_looks.register()                   # task 0621a: the workshop's looks in 0620's LOOKS / AFTER hooks
    from .blender import maker_simple
    maker_simple.register_props()            # task 0620d: the Simple page's form (window manager)
    from .blender import ops_maker_generate
    ops_maker_generate.register_props()      # task 0860b: the Generate… page's form (window manager)
    from .blender import place_fetch
    place_fetch.register()                   # task 0863b: a real place's folder goes along at Save As; a load ends a fetch
    from .blender import ops_real_place
    ops_real_place.register()                # task 0863c: Real place's page: the check picture, its square, the making
    from .blender import auto_joints
    auto_joints.register()                   # task 0754: another project or an undo ends the proposals shown
    from .blender import free_way
    free_way.register()                      # task 0852j: an open project forgets what the last one found
    from .blender import vehicle_rig
    vehicle_rig.register()                   # task 0847a: what was read of a vehicle is dropped on load / undo
    from .blender import track_ride
    track_ride.register()                    # task 0868a: machines on track sets hook into drives along a path
    from .blender import transporter
    transporter.register()                   # task 0889c: modular transporters do too
    from .blender import ship_moves
    ship_moves.register()                    # task 0890f: big ships, their load and their tugs
    from .blender import drive_sea
    drive_sea.register()                     # task 0843b: vessels drive over the sea
    from .blender import vessel_tow
    vessel_tow.register()                    # task 0843c: what a vessel tows
    from .blender import review_things
    review_things.register()                 # task 0776: lasting ids given at save, put back after an undo
    from .blender import review_try
    review_try.register_handlers()           # task 0777: a try never reaches a saved file; a file carrying one repaired
    from .blender import review_motions
    review_motions.register()                # task 0778: the motion checks' kept test moves dropped at load / undo
    from .blender import ops_review
    from .blender import ui_review_film
    ui_review_film.register()
    ops_review.register()                    # task 0779: the review's list, card, keys and handlers
    from .blender import helper
    helper.register()                        # task 0835h: a helper's conversation ends with its project
    from .blender import review_proposals
    review_proposals.register()              # task 0780: a helper's cards follow undo, saving and loading
    from .blender import ai_level, helper_link
    ai_level.register()                      # task 0781: Ctrl+Z leaves what AI may see of the project as it is
    helper_link.register()                   # task 0781: the link for the user's AI app, only while its setting is on
    from .blender import ops_setup_crane
    ops_setup_crane.register()               # task 0203: Set up a crane's name cache dropped on load
    from .blender import ui_lifting_make
    ui_lifting_make.register_props()         # task 0204: the Make a crane dialog's numbers (window manager)
    from .blender import ui_weather
    ui_weather.register_props()              # task 0452: the weather preset picture you click (window manager)
    updates.register()
    from . import pccheck
    pccheck.register()                       # after updates: its Help entry goes under the update check
    try:
        from . import winexe
        winexe.output_to_file(bpy.app.binary_path)   # task 0177: a windowed program has no console to print to
    except Exception:  # noqa: BLE001 - never stop the app from starting
        pass
    try:
        from . import appicon
        appicon.startup()                    # task 0169: the Fresing icon on the windows, taskbar and shortcuts
    except Exception as exc:  # noqa: BLE001 - never stop the app from starting
        print("Fresing Render (icon):", exc)
    from .blender import ops_house
    ops_house.register_menu()                # task 0114: File > Import > House Planner scene (.hpscene)
    from .blender import toolbox_inbox
    try:
        toolbox_inbox.register()             # task 0217: the Toolbox folder's manifest, the inbox's timer
    except Exception as exc:  # noqa: BLE001 - never stop the app from starting
        print("Fresing Render (Toolbox):", exc)
    from .blender import ops_import
    ops_import.register_menu()               # task 0117: File > Import > Mesh model (glTF, OBJ, FBX)
    from .blender import assets_install
    assets_install.register()                # task 0358: before the pack is read – the company's folder, a downloaded pack
    from .blender import assets
    assets.register()                        # task 0355: a new project's looks source at its first save; the pack read once
    from .blender import libraries
    libraries.register()                     # task 0506: Online Essentials off once; libraries by address into Blender
    from .blender import asset_sources
    asset_sources.register()                 # task 0508: the asset picker's sources (Fresing, addresses, your folders)
    from .blender import lib_polyhaven
    lib_polyhaven.register()                 # task 0509: Poly Haven in the asset picker
    from .blender import lib_ambientcg
    lib_ambientcg.register()                 # task 0510: ambientCG in the asset picker
    from .blender import lib_blendkit
    lib_blendkit.register()                  # task 0511: Blendkit (their add-on; Get… / Open; its downloads on this PC)
    from .blender import compat
    compat.register()                        # task 0352: the format stamp and the upgrade chain, FIRST of the handlers


def unregister():
    import bpy

    from . import pccheck
    from .blender import clash, coolant, decals, handlers, hover, linkages, machining, project_lock, props, updates
    from .blender import units_choice
    units_choice.unregister()                # task 0536b (before the classes go)
    # task 0399 (0394): first, so a step below that fails can never leave the project's ".inuse" file behind
    project_lock.unregister()
    from .blender import compat
    compat.unregister()                      # task 0352
    from .blender import assets
    assets.unregister()                      # task 0355
    from .blender import libraries
    from .blender import asset_sources
    from .blender import lib_polyhaven
    lib_polyhaven.unregister()               # task 0509
    from .blender import lib_ambientcg
    lib_ambientcg.unregister()               # task 0510
    from .blender import lib_blendkit
    lib_blendkit.unregister()                # task 0511
    asset_sources.unregister()               # task 0508
    libraries.unregister()                   # task 0506
    from .blender import assets_install
    assets_install.unregister()              # task 0358
    from .blender import ops_house, toolbox_inbox
    toolbox_inbox.unregister()
    from .blender import make_icons
    make_icons.unregister()
    from .blender import ui_joint_sets
    ui_joint_sets.unregister()               # task 0857c: the kinds' pictures
    from .blender import ops_from_project
    ops_from_project.unregister_previews()
    from .blender import side_look
    from .blender import support_picture, support_tags
    support_tags.unregister()                # task 0889d
    support_picture.unregister()
    side_look.unregister()                   # task 0481a: the overlay off, the box outline put back
    from .blender import modes as _look
    _look.unregister()                       # task 0549b: its handlers and the Follow Windows timer
    from .blender import app_colour
    app_colour.unregister()                  # task 0477a: the Colours tab's swatches
    from .blender import settings_store
    settings_store.unregister()              # task 0283: the last change written
    from .blender import locations
    locations.unregister()
    ops_house.unregister_menu()
    from .blender import ops_import
    ops_import.unregister_menu()
    pccheck.unregister()
    updates.unregister()
    from .blender import section
    section.unregister()
    from .blender import finishes
    finishes.unregister()
    hover.unregister()
    from .blender import view_nav
    view_nav.unregister()
    from .blender import joint_show
    joint_show.unregister()
    from .blender import part_show
    part_show.unregister()
    from .blender import people
    people.unregister()
    from .blender import tc_person
    tc_person.unregister()
    from .blender import lifting, ui_lifting
    lifting.unregister()
    from .blender import gear_window
    gear_window.unregister()
    from .blender import maker_window
    maker_window.unregister()
    from .blender import own_gear_view
    own_gear_view.unregister()
    from .blender import multi_window
    multi_window.unregister()
    from .blender import maker_cranes
    maker_cranes.unregister()
    from .blender import maker_doors_motion
    maker_doors_motion.unregister()
    from .blender import maker_doors
    maker_doors.unregister()
    from .blender import maker_workshop
    maker_workshop.unregister()
    from .blender import maker_falls
    maker_falls.unregister()
    from .blender import moving_water, wading
    wading.unregister()
    moving_water.unregister()
    from .blender import maker_water
    maker_water.unregister()
    from .blender import shore_maps
    shore_maps.unregister()
    from .blender import surroundings
    surroundings.unregister()
    from .blender import maker_terrain, maker_map, maker_scatter
    from .blender import auto_joints
    auto_joints.unregister()                 # task 0754
    from .blender import free_way
    free_way.unregister()                    # task 0852j
    from .blender import track_ride
    track_ride.unregister()                  # task 0868a
    from .blender import transporter
    transporter.unregister()                 # task 0889c
    from .blender import ship_moves
    ship_moves.unregister()                  # task 0890f
    from .blender import drive_sea
    drive_sea.unregister()                   # task 0843b
    from .blender import vessel_tow
    vessel_tow.unregister()                  # task 0843c
    from .blender import place_fetch
    place_fetch.unregister()                 # task 0863b: a fetch under way ends
    from .blender import vehicle_rig
    vehicle_rig.unregister()                 # task 0847a
    from .blender import review_things
    review_things.unregister()               # task 0776
    from .blender import review_try
    review_try.unregister_handlers()         # task 0777
    from .blender import ops_review
    from .blender import ai_level, helper_link
    helper_link.unregister()                 # task 0781: the port closed, its file gone
    ai_level.unregister()
    from .blender import helper
    helper.unregister()                      # task 0835h
    from .blender import review_proposals
    review_proposals.unregister()            # task 0780
    from .blender import ui_review_film
    ui_review_film.unregister()
    ops_review.unregister()                  # task 0779
    from .blender import review_motions
    review_motions.unregister()              # task 0778
    from .blender import vehicle_terrain
    from .blender import drive_road
    drive_road.unregister()
    vehicle_terrain.unregister()             # task 0847d
    from .blender import maker_area, maker_coast
    maker_area.unregister()
    maker_coast.unregister()
    from .blender import maker_extras
    maker_extras.unregister()                # task 1015a
    from .blender import maker_roads
    maker_roads.unregister()
    from .blender import close_up
    close_up.unregister()
    from .blender import rail_beside
    rail_beside.unregister()
    from .blender import maker_rails, rails, ui_maker_rails, ui_rail_works
    ui_rail_works.unregister()
    ui_maker_rails.unregister()
    maker_rails.unregister()
    rails.unregister()
    from .blender import ocean_floor
    ocean_floor.unregister()
    from .blender import maker_scatter_view
    maker_scatter_view.unregister()
    maker_scatter.unregister()
    maker_map.unregister()
    maker_terrain.unregister()
    from .blender import maker_site, maker_site_view
    maker_site_view.unregister()
    from .blender import ops_real_place
    ops_real_place.unregister()              # task 0863c
    from .blender import maker_roads_view
    maker_roads_view.unregister()
    from .blender import maker_rails_view
    maker_rails_view.unregister()
    from .blender import maker_falls_view
    maker_falls_view.unregister()
    maker_site.unregister()
    from .blender import maker_workshop_things
    maker_workshop_things.unregister()
    from .blender import maker_looks
    maker_looks.unregister()
    from .blender import maker_looks
    maker_looks.unregister()
    from .blender import maker_simple
    maker_simple.unregister_props()
    from .blender import ops_maker_generate
    ops_maker_generate.unregister_props()
    from .blender import gear_nodes
    gear_nodes.unregister()
    from .blender import ops_setup_crane
    ops_setup_crane.unregister()
    ui_lifting.unregister_previews()
    from .blender import ops_lifting_make, ui_lifting_make
    ops_lifting_make.cancel_all()
    ui_lifting_make.unregister_props()
    from .blender import ui_weather
    ui_weather.unregister_props()
    from .blender import tracks
    tracks.unregister()
    from .blender import spool
    spool.unregister()
    from .blender import paths
    from .blender import lay_window
    lay_window.unregister()
    paths.unregister()
    from .blender import flex
    from .blender import underwater
    from .blender import water_contact
    water_contact.unregister()
    underwater.unregister()
    flex.unregister()
    from .blender import vessel_motion
    vessel_motion.unregister()
    from .blender import jets, jets_view
    jets_view.unregister()
    jets.unregister()
    from .blender import floaters
    floaters.unregister()
    from .blender import film_check
    film_check.unregister()
    clash.unregister()
    from .blender import web3d
    web3d.unregister()
    from .blender import copy as copy_paste
    copy_paste.unregister()
    from .blender import pattern, ui_pattern
    ui_pattern.unregister()
    pattern.unregister()
    linkages.unregister()
    from .blender import loops
    loops.unregister()
    from .blender import sea_detail
    sea_detail.unregister()
    from .blender import wake
    wake.unregister()
    from .blender import liquid_lab
    liquid_lab.unregister()
    from .blender import liquid
    liquid.unregister()
    coolant.unregister()
    machining.unregister()
    from .blender import project_name
    project_name.unregister()
    from .blender import app_layout, ops_backups
    app_layout.unregister()
    ops_backups.unregister()
    from .blender import hide_later
    hide_later.unregister()
    handlers.unregister()
    from .blender import ops_tour
    ops_tour.unregister_handlers()
    from .blender import ui_header
    ui_header.unregister_handlers()
    from .blender import ui_topbar, welcome
    ui_topbar.unregister_handlers()
    from .blender import editors
    editors.unregister_handlers()
    welcome.unregister_handlers()
    from .blender import gpu_choice
    gpu_choice.unregister_handlers()
    from .blender import context_menu
    context_menu.unregister()                # task 0253: Blender's own right-click menu back
    from .blender import pick
    pick.unregister()                        # task 0553a: Blender's own left click back
    from .blender import pick_list
    pick_list.unregister()                   # task 0553c: Blender's own Alt+click back
    from .blender import pick_header
    pick_header.unregister()
    from .blender import quiet
    quiet.unregister()                       # task 0241: Blender's own drawing back
    from .blender import ops_ground_drag
    ops_ground_drag.unregister()             # task 0797
    from .blender import ops_vehicles, vehicle_ahead, vehicle_hold
    vehicle_ahead.unregister()
    from .blender import keep_open
    keep_open.unregister()                   # task 0927
    vehicle_hold.unregister()                # task 0836g
    ops_vehicles.unregister()
    from .blender import soil
    soil.unregister()                        # task 0861b
    from .blender import ground_cut
    ground_cut.unregister()                  # task 0869b
    from .blender import ops_parts, parts_arrows
    parts_arrows.unregister()                # task 0859b
    ops_parts.unregister()
    from .blender import drive, drive_dots, drive_view
    from .blender import place_sun
    place_sun.unregister()                   # task 0863e
    from .blender import drive_live
    drive_live.unregister()                  # task 0846d
    from .blender import cable_run
    from .blender import run_dots
    run_dots.unregister()
    cable_run.unregister()                   # task 0879b
    from .blender import rail_drive_view
    rail_drive_view.unregister()             # task 0905e2
    drive_dots.unregister()                  # task 0846c
    drive_view.unregister()
    from .blender import rail_drive
    rail_drive.unregister()                  # task 0905e2
    from .blender import cable_lift
    cable_lift.unregister()                  # task 0870d
    from .blender import vehicle_combos
    vehicle_combos.unregister()              # task 0884c
    from .blender import vehicle_drive
    vehicle_drive.unregister()               # task 0847g
    from .blender import vehicle_ride
    from .blender import vehicle_tyres
    vehicle_tyres.unregister()               # task 0847e
    vehicle_ride.unregister()                # task 0847c
    drive.unregister()
    from .blender import xviews
    xviews.unregister()                      # task 0480c
    from .blender import xview_trails
    xview_trails.unregister()                # task 0480h
    from .blender import xview_client
    xview_client.unregister()                # task 0480g
    from .blender import ops_add_drag, ops_key_states, ui_add_list
    ops_add_drag.unregister()                # task 0856d
    ui_add_list.unregister()                 # task 0856b
    ops_key_states.unregister()
    from .blender import anim_bars, ops_anim_bars
    ops_anim_bars.unregister()               # task 0480d
    from .blender import areas, ops_lead_strip, page_fit
    ops_lead_strip.unregister()              # task 0572c
    page_fit.unregister()                    # task 0821
    areas.unregister()
    anim_bars.unregister()
    from .blender import round_edges
    round_edges.unregister()                 # task 0855b
    from .blender import finish_view
    finish_view.unregister()                 # task 0514
    from .blender import search_window
    search_window.unregister()               # task 0537c
    from .blender import form_window
    form_window.unregister()                 # task 0282: (after the classes go, its property groups go)
    from .blender import first_setup
    first_setup.unregister()                 # task 0276
    from .blender import ops_server
    ops_server.unregister()                  # task 0878b
    from .blender import render_pace
    render_pace.unregister()                 # task 0567
    from .blender import ops_settings
    from .blender import ops_motion
    ops_motion.unregister()
    from .blender import ops_queue_pc
    ops_queue_pc.unregister()
    ops_settings.unregister()
    from .blender import keys
    keys.unregister()
    from .blender import ops_looks_words
    ops_looks_words.unregister()
    from .blender import ui_material_picker
    ui_material_picker.unregister()          # task 0273
    from .blender import ops_usage
    ops_usage.unregister()
    from .blender import about
    about.unregister()
    from .blender import gear_pictures
    gear_pictures.unregister()               # task 0544: previews and textures freed, a model reader stopped
    from .blender import asset_pictures
    asset_pictures.unregister()              # task 0508: the environments' and props' pictures freed
    try:
        from .blender import ui_weather
        ui_weather.free_thumbs()             # task 0299: the presets' pictures
    except Exception:  # noqa: BLE001
        pass
    from .blender import lock, panels, ui_left, ui_top, workspaces
    ui_top.unregister_header()
    workspaces.unregister()
    from .blender import addon_guard
    addon_guard.unregister()
    ui_left.unregister()
    lock.unregister()
    from .blender import view_colours
    view_colours.unregister()
    from .blender import lesson
    lesson.unregister()
    from .blender import highlight
    highlight.unregister()
    for cls in reversed(_all_classes()):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass
    panels.unregister()
    from .blender import welds
    welds.unregister()
    from .blender import measure
    measure.unregister()
    from .blender import item_window
    item_window.unregister()                 # task 0579b2: the item windows' picture timer and pictures
    from .blender import test_drive
    test_drive.unregister()                  # task 0916a: the pictures of its window
    from .blender import screens
    screens.unregister()                     # task 0579b0
    decals.unregister()
    from .blender import import_settings
    import_settings.unregister()
    props.unregister()
