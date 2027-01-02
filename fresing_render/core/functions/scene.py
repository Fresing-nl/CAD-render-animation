"""The functions of the family "scene" (task 0585d2: the function list in one file per family).

A new function adds its entry here, at its place: ``order=`` is a free number between its neighbours (the
entries are numbered 10, 20, 30 … in the order the side panel shows them; ``python3 -c "from fresing_render.core
import functions as F; print([(f.id, f.order) for f in F.FUNCTIONS.values()])"`` lists them). The id lists
of the task workspaces are fields of the entry: ``common=True`` (shown in every one) and ``task_ws=("sales",
…)``. See ``core/functions/__init__.py`` for what every field means.
"""

from __future__ import annotations

from . import _WORK, fn

fn(id="scene.render_view", order=140, task_ws=('animator', 'welding', 'builder', 'video', 'houses'), short="Render this view", title="Render this view: what the 3D view shows, no camera needed",
   family="scene", panel="FRESING_PT_make", button="fresing.render_view", guide="render-this-view",
   tour=("render_view",), pccheck=("scene.render_view", "scene.render_view_window"), lesson="basics_render:2", since="0.2.223",
   changed="0.2.340")                                  # task 0444: Esc / ✕ stop it; task 0467: its settings window

# ----- 5 Scene & Render -----
fn(id="looks.light_look", order=1440, task_ws=('essentials', 'sales', 'quick', 'animator', 'welding', 'video', 'houses'), title="Light look", family="scene", panel="FRESING_PT_scene", button="fresing.light_look",
   text="Product studio", guide="light-look", tour=("looks",), pccheck=("scene.looks",), lesson="crane:2", since="0.2.17", changed="0.2.372")
fn(id="scene.surroundings", order=1450, task_ws=('essentials', 'sales', 'quick', 'animator', 'welding', 'video', 'houses'), title="Background & surroundings", family="scene", panel="FRESING_PT_scene",
   prop="background", guide="surroundings", tour=("sea_cable",), pccheck=("scene.sea", "scene.sea_floats", "scene.hall", "scene.sea_spec"), since="0.2.12")
fn(id="scene.hall_floor", order=1455, title="A hall's floor: Used or Clean", family="scene", panel="FRESING_PT_scene",
   prop="env_floor", guide="hall-floor", tour=("hall_floor",), pccheck=("scene.hall_floor",), since="0.2.475",
   changed="0.2.551")     # task 0702: swapped in place
fn(id="scene.showroom", order=1459, task_ws=('sales', 'quick', 'animator', 'video'),
   title="Exhibition stand: the machine on a stand in the company's colours, its logo on the wall", short="Exhibition stand",
   family="scene", panel="FRESING_PT_scene", prop="env_stand_style", guide="showroom", tour=("showroom",),
   pccheck=("scene.showroom",), since="0.2.657",
   manual_estimate=("use", 2400, "model an exhibition stand with walls, lights and a logo round a machine"))   # task 0643
fn(id="scene.bg_workshop_crane", order=1456, title="Background: a workshop with an overhead crane round the machine, in one click",
   short="Crane workshop", family="scene", panel="FRESING_PT_scene", prop="background", guide="bg-workshop-crane",
   tour=("bg_workshop",), pccheck=("scene.bg_workshop",), since="0.2.651",
   manual_estimate=("use", 7200, "model a workshop with an overhead crane round the machine"))              # task 0639a
fn(id="scene.bg_workshop_small", order=1456.5, title="Size: a small workshop close round the machine, with a light crane",
   short="Small workshop", family="scene", panel="FRESING_PT_scene", prop="env_workshop_size", guide="bg-workshop-size",
   tour=("bg_workshop_small",), pccheck=("scene.bg_workshop_small",), since="0.2.759",
   manual_estimate=("use", 5400, "model a small workshop with a bench wall and a light crane round a machine"))   # task 0639d
fn(id="scene.outdoor_look", order=1457, title="Outdoors as a real place: ground to the horizon, a real ship, a quay in use",
   short="Real outdoors", family="scene", panel="FRESING_PT_scene", prop="env_look", guide="outdoor-look",
   tour=("outdoor_look",), pccheck=("scene.outdoor_look",), since="0.2.625",
   changed="0.2.641")        # task 0638; 0815: the ship's marks, house and deck gear, where the quay ends, the land behind
fn(id="scene.quay_things", order=1458, title="Things around: how much stands on the real quay", short="Things around",
   family="scene", panel="FRESING_PT_scene", fold="fr_scene_more", prop="env_things", guide="quay-things",
   tour=("outdoor_look",), pccheck=("scene.outdoor_look",), since="0.2.641")             # task 0815
fn(id="scene.ship", order=1454, title="Ship: her paint and set-up, a company scheme, Random", short="Ship",
   family="scene", panel="FRESING_PT_scene", button="fresing.ship_random", guide="ship-setup", tour=("ship_setup",),
   pccheck=("scene.ship_setup",), since="0.2.661")             # task 0837b
fn(id="scene.light", order=1460, task_ws=('essentials', 'sales', 'quick', 'animator', 'welding', 'video', 'houses'), title="Light", family="scene", panel="FRESING_PT_scene", prop="lighting", guide="light",
   lesson="ws_quick:2", since="0.2.12", changed="0.2.730")
fn(id="scene.true_colours", order=1461, title="Use the new colours: paint comes out in its own CAD colour", short="True colours",
   family="scene", panel="FRESING_PT_scene", prop="true_colours", guide="true-colours", tour=("true_colours",),
   pccheck=("looks.true_colours",), since="0.2.730")             # task 0855a
fn(id="scene.props", order=1470, task_ws=('sales', 'houses'), title="Props for scale", family="scene", panel="FRESING_PT_props", button="fresing.prop_add",
   guide="props", tour=("props", "vessel"), pccheck=("scene.props",), since="0.2.17", changed="0.2.344",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="scene.jets", order=1475.5, title="Sprays water: jets, spray bars, mist, a burst pipe", family="scene", panel="FRESING_PT_jets",
   short="Sprays water", button="fresing.jet_add", guide="sprays-water", tour=("jets", "jets_film"), pccheck=("scene.jets",),
   since="0.2.759", workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 7200, "set up a particle system by hand for every nozzle, aim it, stop it at each thing in its way and "
                                 "paint the ground wet where it lands"))
fn(id="scene.vehicles", order=1472, title="Vehicles: vans, trucks and trailers chosen from pictures, or at random", short="Vehicles",
   family="scene", panel="FRESING_PT_road_vehicles", button="fresing.veh_page", guide="add-vehicles", tour=("road_vehicles",),
   pccheck=("scene.vehicles",), since="0.2.705", changed="0.2.713", workspaces=("offshore", "product", "education", "lifting"),
   manual_estimate=("use", 5400, "model a real-looking van or truck with its lamps, plates and lettering and stand it on the ground"))
fn(id="scene.truck_doors", order=1473, title="Doors, windows and hatches where you want them in a truck's body", short="Truck doors",
   family="scene", panel="FRESING_PT_road_vehicles", button="fresing.veh_page", guide="truck-doors", tour=("road_vehicles",),
   pccheck=("scene.vehicles",), since="0.2.708", workspaces=("offshore", "product", "education", "lifting"))
fn(id="scene.vehicles_many", order=1474, title="Many vehicles at once: on a road, in a queue, in parking bays, on the quay", short="Many vehicles",
   family="scene", panel="FRESING_PT_road_vehicles", button="fresing.veh_many", guide="many-vehicles", tour=("road_vehicles",),
   pccheck=("scene.vehicles",), since="0.2.705", workspaces=("offshore", "product", "education", "lifting"))
fn(id="scene.vehicles_own", order=1476, title="Save as mine: your own vehicles, for every project, your department or your company", short="Own vehicles",
   family="scene", panel="FRESING_PT_road_vehicles", button="fresing.veh_save", guide="own-vehicles", tour=("vehicle_own",),
   pccheck=("scene.vehicles_own",), since="0.2.713", workspaces=("offshore", "product", "education", "lifting"))   # task 0883m
fn(id="scene.vehicles_row", order=1477, title="Truck and trailer together: what fits, the bend it needs, one paint, saved as one", short="Truck + trailer",
   family="scene", panel="FRESING_PT_road_vehicles", button="fresing.veh_hang", guide="truck-and-trailer", tour=("vehicle_row",),
   pccheck=("scene.vehicles_row",), since="0.2.728", workspaces=("offshore", "product", "education", "lifting"))   # task 0884m
fn(id="scene.vehicles_full", order=1477.5, title="A truck in full detail: everything inside the cab, panels with both their sides", short="Full detail",
   family="scene", panel="FRESING_PT_road_vehicles", button="fresing.veh_quality", guide="full-detail", tour=("vehicle_full",),
   pccheck=("scene.vehicles_full",), since="0.2.752", workspaces=("offshore", "product", "education", "lifting"))   # task 1017a
fn(id="scene.vehicles_train", order=1478, title="Trains: put together, at random by use, ready ones, on the rails in one click; wagons in a yard", short="Trains",
   family="scene", panel="FRESING_PT_road_vehicles", button="fresing.veh_couple", guide="trains", tour=("vehicle_train",),
   pccheck=("scene.vehicles_train",), since="0.2.742", workspaces=("offshore", "product", "education", "lifting"))   # task 0905g
fn(id="scene.vehicles_bus", order=1479, title="Buses and coaches: put together, at random by work and place, ready ones, your own destination sign", short="Buses",
   family="scene", panel="FRESING_PT_road_vehicles", button="fresing.veh_wish", guide="buses", tour=("vehicle_bus",),
   pccheck=("scene.vehicles_bus",), since="0.2.757", workspaces=("offshore", "product", "education", "lifting"))   # task 0888g
fn(id="scene.vehicles_inside", order=1478.5, title="A camera inside a metro car or a tram: on a seat, at a door, along the whole car", short="Inside a train",
   family="scene", panel="FRESING_PT_road_vehicles", button="fresing.veh_inside", guide="inside-a-train", tour=("vehicle_inside",),
   pccheck=("scene.vehicles_inside",), since="0.2.759", workspaces=("offshore", "product", "education", "lifting"))   # task 0905h
fn(id="scene.vehicles_paint", order=1475, title="Vehicle paint: ready paints, a drum's or a tail's own colour, your logo or name", short="Vehicle paint",
   family="scene", panel="FRESING_PT_road_vehicles", button="fresing.veh_paint", guide="vehicle-paint", tour=("road_vehicles",),
   pccheck=("scene.vehicles",), since="0.2.711", workspaces=("offshore", "product", "education", "lifting"))             # task 0894b
fn(id="scene.vehicles_fire", order=1477.25, title="Fire and rescue trucks: fire engine, aerial ladder, rescue truck, tank engine, command vehicle", short="Fire trucks",
   family="scene", panel="FRESING_PT_road_vehicles", button="fresing.veh_page", guide="fire-trucks", tour=("road_vehicles",),
   pccheck=("scene.vehicles",), since="0.2.757", workspaces=("offshore", "product", "education", "lifting"))             # task 0894d
fn(id="scene.keep_open", order=1476.5, title="Keep open: place one thing after another without opening the window again", short="Keep open",
   family="scene", panel="FRESING_PT_props", prop="keep_placing", guide="keep-open", tour=("keep_open",), pccheck=("scene.keep_open",),
   since="0.2.759", workspaces=("cnc", "offshore", "product", "education", "lifting"))             # task 0927
fn(id="scene.props_detail", order=1490, title="Props: detail by distance", family="scene", panel="FRESING_PT_props",
   prop="props_detail", guide="props-detail", tour=("props",), since="0.2.124",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="scene.maker_looks", order=1491, title="Workshop looks: cladding, brick, concrete, roofs, floors, doors – any RAL colour",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.ws_look", guide="workshop-looks",
   tour=("maker_workshop_looks",), pccheck=("maker.looks",), since="0.2.529", short="Workshop looks",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 2400, "make real-looking cladding, roof and floor materials for a machine hall"))  # task 0621f
fn(id="scene.maker_weather", order=1492, title="Workshop weather: New, Used or Old – dirt, streaks and wear",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.ws_weather", guide="workshop-looks",
   tour=("maker_workshop_looks",), since="0.2.529", changed="0.2.580", short="Workshop weather",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                              # task 0621f
fn(id="scene.screens", task_ws=("sales",), order=1495, title="Screens: a video playing on a flat face of the model", family="scene",
   panel="FRESING_PT_screens", button="fresing.screen_add", guide="screens", tour=("screen",),
   pccheck=("scene.screens",), since="0.2.498", changed="0.2.558", short="Screens",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 900, "put a video on a display face as a movie texture, fitted and keyed to the animation"))   # task 0579b1
fn(id="scene.screens_window", task_ws=("sales",), order=1496, title="Screens window: click through the screens, what each plays, when (its steps on the time line), glass, brightness, View",
   family="scene", panel="TOPBAR_MT_fresing", button="fresing.screens_window", guide="screens-window", tour=("screen",),
   pccheck=("scene.screens",), since="0.2.515", changed="0.2.558", short="Screens window",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 300, "step through the screens of a model and set each one's glass, brightness and start"))   # task 0579b4
fn(id="scene.screens_pause", order=1499, title="Pause the screens in the Client view and play them on again",
   family="scene", panel="TOPBAR_PT_fresing_lead", button="fresing.screen_pause_all", guide="screens-pause",
   tour=("screen_pause",), pccheck=("scene.screens_pause",), since="0.2.553", short="Pause screens",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                              # task 0579f
fn(id="scene.screens_shape", task_ws=("sales",), order=1497, title="Shape a screen: drag its corners, edges or middle on its face",
   family="scene", panel="FRESING_PT_screens", button="fresing.screen_shape", guide="screens-shape",
   tour=("screen_shape",), pccheck=("scene.screens_shape",), since="0.2.521", changed="0.2.558", short="Shape a screen",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 300, "resize and move a movie-texture plane by hand so it stays inside a display face"))   # task 0579c
fn(id="scene.screens_ready", task_ws=("sales",), order=1498, title="Ready-made screens: a monitor, HMI, wall TV, pendant or status display, a control desk or a video wall made by the app",
   family="scene", panel="FRESING_PT_screens", button="fresing.screen_ready_add", guide="screens-ready",
   tour=("screen_ready",), pccheck=("scene.screens_ready",), since="0.2.520", changed="0.2.558", short="Ready screens",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1800, "model a monitor or a video wall to size, put it in the scene and map a video on it"))   # task 0579e
fn(id="scene.maker_plan", order=1500, title="Surroundings maker: your floor plan under the floor (picture, PDF or DXF, to scale)",
   family="scene", panel="TOPBAR_MT_fresing", button="fresing.maker", guide="surroundings-maker",
   tour=("maker_plan",), pccheck=("maker.plan",), since="0.2.458", changed="0.2.537", short="Floor plan",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 600, "draw the hall's walls to scale from a paper plan"))   # task 0619
fn(id="scene.surroundings_first", order=1500.5, title="Start with the place: a workshop or terrain without a model, the machine later",
   family="scene", panel="TOPBAR_MT_fresing", button="fresing.maker", guide="surroundings-first",
   pccheck=("maker.without_model",), since="0.2.577", short="Place first",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                               # task 0746
fn(id="scene.maker_walls", order=1501, title="Workshop: walls drawn over your plan, from a layer, or a simple rectangle",
   family="scene", panel="TOPBAR_MT_fresing", button="fresing.maker", guide="workshop",
   tour=("maker_workshop",), pccheck=("maker.workshop",), since="0.2.486", changed="0.2.577", short="Workshop walls",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1800, "model the machine hall's walls, roof and floor round the machine"))   # task 0620
fn(id="scene.maker_rooms", order=1502, title="Workshop: rooms, roofs, lamps and columns; Shell or Full",
   family="scene", panel="TOPBAR_MT_fresing", button="fresing.maker", guide="workshop-rooms",
   tour=("maker_workshop_inside",), pccheck=("maker.kept",), since="0.2.486", changed="0.2.568", short="Workshop rooms",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                                  # task 0620
fn(id="scene.maker_openings", order=1503, title="Workshop: doors and windows, also from the plan's door layer",
   family="scene", panel="TOPBAR_MT_fresing", button="fresing.maker", guide="workshop-doors",
   tour=("maker_workshop",), since="0.2.486", changed="0.2.568", short="Workshop doors",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                                  # task 0620
fn(id="scene.maker_sawtooth", order=1502.2, title="Workshop: a saw-tooth roof with glazed teeth",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.maker", guide="workshop-sawtooth",
   tour=("maker_sawtooth",), pccheck=("maker.roofs",), since="0.2.633", short="Saw-tooth roof",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1800, "model a saw-tooth roof with its glazing and gables"))                                  # task 0624d
fn(id="scene.maker_steel", order=1502.4, title="Workshop: roof steel – rafters or trusses under the roof",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.maker", guide="workshop-steel",
   tour=("maker_steel",), pccheck=("maker.roofs",), since="0.2.633", changed="0.2.668", short="Roof steel",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1800, "model the rafters, trusses and purlins under a hall roof"))                                  # task 0624d
fn(id="scene.maker_mezzanine", order=1503.2, title="Workshop: a mezzanine with a stair and guard rails",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.ws_mezzanine", guide="workshop-mezzanine",
   tour=("maker_mezzanine",), pccheck=("maker.mezzanine",), since="0.2.633", changed="0.2.668", short="Mezzanine",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 3600, "model a mezzanine platform with its stair and rails to the standard"))                                  # task 0624d
fn(id="scene.maker_markings", order=1503.4, title="Workshop: floor markings – lines, walkways, zones, hatched areas",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.ws_marking", guide="workshop-markings",
   tour=("maker_markings",), pccheck=("maker.mezzanine",), since="0.2.633", short="Floor markings",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 900, "paint walkways and zones on a hall floor"))                                  # task 0624d
fn(id="scene.maker_machine", order=1504, title="Workshop: place the machine in the hall",
   family="scene", panel="TOPBAR_MT_fresing", button="fresing.maker", guide="workshop-machine",
   tour=("maker_workshop",), since="0.2.486", changed="0.2.580", short="Place machine",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                                  # task 0620
fn(id="scene.terrain", order=1505, title="Surroundings maker, Outdoor: the ground round the machine (a terrain made to size)",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.terrain_make", guide="outdoor-terrain",
   tour=("outdoor_terrain",), pccheck=("maker.terrain",), since="0.2.474", changed="0.2.577",
   short="Terrain",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1800, "model a landscape round the machine and texture it by hand"))   # task 0627b
fn(id="scene.beach", order=1505.5, title="Beach…: dunes, dry and wet beach, sand bars and the sea bed, with the sea in it",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.coast_make", guide="outdoor-beach",
   tour=("outdoor_beach",), pccheck=("maker.beach",), since="0.2.674", short="Beach",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 7200, "shape, paint and plant a beach by hand and lay the sea in it"))   # task 0873a
fn(id="scene.beach_waves", order=1505.7, title="Waves on your beach: they break, run up and leave the ground wet",
   family="scene", panel="FRESING_PT_scene", prop="type", guide="beach-waves",
   tour=("beach_waves",), pccheck=("scene.beach_waves",), since="0.2.709", short="Waves on a beach",
   workspaces=("offshore", "product", "education"))                                               # task 0842c
fn(id="scene.terrain_brushes", order=1506, title="Terrain brushes: raise, lower, smooth, flatten (More: roughen, reset), hills",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.terrain_brush", guide="terrain-brushes",
   since="0.2.474", changed="0.2.638", short="Shape the ground",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                              # task 0627b
fn(id="scene.terrain_photo", order=1506.5, title="Photo grounds: a ground swatch takes a texture – Poly Haven, ambientCG or your own",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.terrain_app_look", guide="terrain-photo",
   tour=("outdoor_photo",), pccheck=("maker.terrain_photo",), since="0.2.567", short="Photo ground",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 900, "set up a photo texture on the ground at its real size, without seams or a grid"))   # task 0632
fn(id="scene.terrain_paint", order=1507, title="Ground kinds: paint grass, gravel, sand, asphalt, concrete, rock, mud, snow",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.terrain_slot", guide="terrain-paint",
   tour=("outdoor_edges",), pccheck=("maker.ground_edges",), since="0.2.474", changed="0.2.654", short="Paint the ground",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                              # task 0627b
fn(id="scene.terrain_map", order=1508, title="The ground as a map: ground kinds in colour, hill shading, height lines",
   family="scene", panel="FRESING_PT_maker_window", prop="view", guide="terrain-map", since="0.2.474",
   short="Map view", workspaces=("cnc", "offshore", "product", "education", "lifting"))           # task 0627b
fn(id="scene.maker_workshop_doors", order=1509, title="Workshop: doors that open – roller, sectional, double, gates; Open the doors",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.maker_open_doors", guide="maker-doors",
   tour=("maker_doors",), pccheck=("maker.doors",), since="0.2.499", changed="0.2.561", short="Doors that open",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1800, "model and rig the hall's doors so they open in the animation"))     # task 0622
fn(id="scene.maker_cranes", order=1493, title="Workshop: an overhead crane that follows the hall – size, rail, colours; Lift and move",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.ws_crane_add", guide="maker-cranes",
   tour=("maker_crane",), pccheck=("maker.crane",), since="0.2.622", changed="0.2.686", short="Workshop cranes",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 5400, "model an overhead crane with its runway to the hall's size and rig it to move"))    # task 0623d
fn(id="scene.maker_jibs", order=1493.1, title="Workshop: jib cranes and gantry cranes – click where one goes, drag it in the view; Lift and move",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.ws_crane_place", guide="maker-jibs",
   tour=("maker_jibs",), pccheck=("maker.jibs",), since="0.2.696", short="Jibs, gantries",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 5400, "model a jib or gantry crane to the hall's size and rig it to move"))       # task 0626b
fn(id="scene.maker_small_cranes", order=1493.15, title="Workshop: small cranes for a low room – light crane, single track, own frame, gantry on castors",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.ws_crane_add", guide="maker-small-cranes",
   tour=("maker_garage",), pccheck=("maker.small_cranes",), since="0.2.703", short="Garage cranes",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 5400, "model a light crane to the room's size and rig it to move"))                # task 0831b
fn(id="scene.maker_presets", order=1493.2, title="Workshop: ready-made halls round the machine, and your own saved workshops",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.ws_preset_pick", guide="workshop-presets",
   tour=("maker_hall",), pccheck=("maker.presets",), since="0.2.625", short="Ready-made halls",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1800, "model a hall round the machine"))                                            # task 0625d
fn(id="scene.maker_ws_save", order=1493.4, title="Workshop: Save as my workshop…, or as an environment in the library",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.ws_preset_save", guide="workshop-presets",
   tour=("maker_hall",), pccheck=("maker.presets",), since="0.2.625", short="Save workshop",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 900, "build the same hall again in the next project"))                             # task 0625d
fn(id="scene.maker_generate", order=1493.6, title="Workshop: Generate… makes a whole workshop of a kind; Again makes another one",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.ws_generate", guide="workshop-generate",
   tour=("maker_generate",), pccheck=("maker.generate",), since="0.2.671", short="Generate hall",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 5400, "model a hall with its doors, windows, crane, lamps and looks round the machine"))   # task 0860b
fn(id="scene.ocean_types", short="Ocean types", order=1510, headline=True, title="Ocean types: North Sea … Severe North Sea storm, with every wave control",
   family="scene", panel="FRESING_PT_scene", prop="type", guide="ocean-types",
   pccheck=("scene.ocean_types", "scene.sea_horizon"),
   lesson="ship_at_sea:2", since="0.2.360", changed="0.2.551", workspaces=("offshore", "education", "product"))    # task 0702: a new project on North Sea
fn(id="scene.roads", order=1516.2, title="Roads: draw a road with a few clicks and drag its points; its banks follow",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.road_draw", guide="outdoor-roads",
   tour=("roads",), pccheck=("scene.roads", "scene.roads_edit"), since="0.2.631", short="Draw a road",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 2400, "model a road with its kerbs and lines and shape the banks into the ground"))
fn(id="scene.roads_join", order=1516.4, title="Roads: join a side road to another one, its kerb opens", family="scene",
   panel="FRESING_PT_maker_window", button="fresing.road_pick", guide="roads-join", tour=("roads",),
   pccheck=("scene.roads_edit",), since="0.2.631", short="Join roads",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="scene.roads_pin", order=1516.6, title="Roads: pin the road's height at a point, or let it follow the ground",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.road_pin", guide="roads-pin", tour=("roads",),
   pccheck=("scene.roads_edit",), since="0.2.631", short="Pin a height",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                              # task 0629c
fn(id="scene.road_crossings", order=1516.8, title="Roads: a road drawn over another makes a crossing with round corners and stop lines",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.road_draw", guide="roads-crossings",
   tour=("road_junctions",), pccheck=("scene.road_junctions",), since="0.2.653", short="Crossings",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="scene.roundabout", order=1516.9, title="Roads: a roundabout on a crossing, a side road or open ground, its size dragged in the view",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.roundabout_draw", guide="roads-roundabouts",
   tour=("road_junctions",), pccheck=("scene.road_junctions",), since="0.2.653", short="Roundabouts",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 3600, "model a roundabout with its island, kerbs and markings and shape the ground to it"))   # task 0629d
fn(id="scene.road_country", order=1516.95, title="Roads: how junctions look per country - cycle paths, zebras, islands, signs, driving side",
   family="scene", panel="FRESING_PT_maker_window", prop="road_country", guide="roads-country",
   tour=("road_junctions",), pccheck=("scene.road_junctions",), since="0.2.653", short="Road country",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 5400, "look up a country's markings and signs, model and place them at every junction"))   # task 0629d
fn(id="scene.interchange", order=1517.2, headline=True,
   title="Roads: a motorway interchange, one of thirteen shapes, put down with two clicks, its bridges and slip roads with it",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.interchange_draw", guide="roads-interchanges",
   tour=("road_interchange", "road_shapes"), pccheck=("scene.road_interchange", "scene.road_shapes"), since="0.2.729",
   changed="0.2.745", short="Interchanges",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 28800, "lay out the slip roads, model the bridge, rails and lines and shape the banks into the ground"))
fn(id="scene.interchange_fits", order=1517.25, title="Roads: What fits here - the interchanges for a place or two roads that cross, smallest first",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.interchange_fits", guide="roads-fits", tour=("road_shapes",),
   pccheck=("scene.road_shapes",), since="0.2.745", short="What fits here", workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 7200, "work out by hand which shapes fit the angle, the height and the land"))      # task 0629f
fn(id="scene.interchange_size", order=1517.35, title="Roads: an interchange larger or smaller, its heights, lanes and which road is on top",
   family="scene", panel="FRESING_PT_maker_window", prop="interchange_size", guide="roads-size", tour=("road_shapes",),
   pccheck=("scene.road_shapes",), since="0.2.745", short="Size and height",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 14400, "work out the bends, lengths and heights again and move every road"))      # task 0629f
fn(id="scene.motorway", order=1517.4, title="Roads: a motorway, two lanes each way with hard shoulders and guard rails", family="scene",
   panel="FRESING_PT_maker_window", button="fresing.road_draw", guide="roads-motorway", tour=("road_interchange",),
   pccheck=("scene.road_interchange",), since="0.2.729", short="Motorway",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 5400, "model the carriageways, rails and lines and shape the ground to them"))
fn(id="scene.road_bridge", order=1517.5, title="Roads: one road over another on a bridge, or a crossing made a bridge and back",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.road_bridge", guide="roads-bridges",
   tour=("road_interchange",), pccheck=("scene.road_interchange",), since="0.2.729", short="Bridges",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 7200, "model a bridge with piers and railings and build the banks up to it"))      # task 0629e
fn(id="scene.bumps_ruts", order=1516.97, title="Potholes and ruts brushed into the ground, with their real depth: wheels sink into them",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.terrain_marks_brush", guide="bumps-ruts",
   tour=("vehicle_road_yard", "vehicle_road_track"), pccheck=("motion.vehicle_road",), since="0.2.753", short="Bumps and ruts",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 2400, "sculpt every hole and track into a fine mesh and measure how deep it is"))
fn(id="scene.speed_bump", order=1516.98, title="A speed bump on every lane, with a right click on a road; kerb stones: wheels feel them",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.road_bump", guide="speed-bumps",
   tour=("vehicle_road_street",), pccheck=("motion.vehicle_road",), since="0.2.753", short="Speed bump",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                               # task 0847d
fn(id="scene.maker_buildings", order=1518, title="Buildings outdoors: sheds, stores, halls and offices on the ground, dragged in the view; yards",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.site_add", guide="outdoor-buildings",
   tour=("outdoor_buildings",), pccheck=("maker.buildings",), since="0.2.626", changed="0.2.757", short="Buildings",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 3600, "level the ground for each building, model it with its door aprons and place it"))  # task 0630b
fn(id="scene.real_place", order=1519, title="Real place: a spot on the map made as ground, streets, water, plants and buildings",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.place_make", guide="real-place",
   tour=("real_place",), pccheck=("maker.real_place", "maker.place_things"), since="0.2.747", changed="0.2.750", short="Real place",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 28800, "find heights and a map of the site, model the ground, streets and buildings from them"))  # task 0863c
fn(id="scene.check_street", order=1519.15, title="Check this street, house by house",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.check_street", guide="check-street",
   tour=("check_street",), pccheck=("maker.check_street",), since="0.2.761", short="Street check",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 600, "check ten fronts against a street drawing and edit their openings individually"))
fn(id="scene.world_ai", order=1519.2, title="Improve with AI by folder, link or .frworld list",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.world_page", guide="world-ai",
   tour=("world_ai", "world_handoff"), pccheck=("maker.world_ai", "maker.world_handoff"), since="0.2.759", short="Place changes",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 900, "find the houses on the map and change their finishes one by one"))
fn(id="scene.world_plot", order=1519.3, title="Change a house plot, tree or ground by hand",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.world_plot", guide="world-plot",
   tour=("world_plot",), pccheck=("maker.world_plot",), since="0.2.761", short="Change a plot",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 300, "lay out a garden, move a building or find one tree on the map"))
fn(id="scene.place_pieces", order=1519.5, title="A real place's bridges, tunnels, quays, fences, hedges and gardens, changed one by one",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.extra_change", guide="real-place-pieces",
   tour=("real_place_pieces",), pccheck=("maker.place_pieces",), since="0.2.750", short="Place pieces",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 14400, "model the bridges, quay walls, fences and gardens of a site and fit them to its ground"))  # task 1015a
fn(id="scene.far_land", order=1519.1, title="The far land: real hills, woods, fields, towns and sea behind a real place, to the horizon",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.place_far", guide="far-land",
   tour=("real_place_far",), pccheck=("maker.real_place_far",), since="0.2.747", short="The far land",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 14400, "find heights and a photo of the land around, model hills to the horizon and join them to the ground"))  # task 0863d
fn(id="scene.car_parks", order=1518.2, title="Car parks: bays, lanes, trees, lamps and barriers, multi-storeys with ramps, filled with vehicles",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.car_park_add", guide="car-parks",
   tour=("car_parks",), pccheck=("scene.car_parks",), since="0.2.686", short="Car parks",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 7200, "look up bay sizes, model the ground, lines and lamps and place every car"))  # task 0895c
fn(id="scene.slots_here", order=1518.3, title="Slots here: parking bays and lanes on a deck, floor or yard of your own model",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.car_park_draw", guide="slots-here",
   tour=("car_parks",), pccheck=("scene.car_parks",), since="0.2.686", short="Slots here",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 3600, "draw bays and lanes on the surface round everything that stands on it"))  # task 0895c
fn(id="scene.area_generate", order=1518.4, title="Generate a yard, a quay or a field with a road round the machine from one number; Again makes another one",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.area_generate", guide="outdoor-generate",
   tour=("maker_area",), pccheck=("maker.area",), since="0.2.757", short="Generate yard",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 14400, "model the ground, a road, a paved yard or a quay with its wall, a hall, a fence and plants round the machine"))   # task 0860h
fn(id="scene.area_pieces", order=1518.45, title="Surfaces, quays and fences outdoors: drawn with clicks, changed, moved, taken away; gates",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.area_draw", guide="outdoor-surfaces",
   tour=("maker_area",), pccheck=("maker.area",), since="0.2.757", short="Yard surfaces",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 3600, "model a slab with its falls and drains, a quay wall or a fence that follows the ground"))   # task 0860h
fn(id="scene.area_workshop", order=1518.47, title="Put this workshop on my terrain: level ground under it and a road to its main door",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.area_workshop", guide="outdoor-workshop-down",
   tour=("maker_area",), pccheck=("maker.area",), since="0.2.757", short="Workshop on land",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1800, "level the ground under the hall and shape a road that meets its door"))   # task 0860h
fn(id="scene.rail_tracks", order=1518.35, title="Railway tracks: drawn with clicks, 42 kinds, turnouts and crossings that fit, trams in a street",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.rail_draw", guide="railway-tracks",
   tour=("rail_tracks",), pccheck=("scene.rail_tracks",), since="0.2.737", short="Railway tracks",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 14400, "look up rails, sleepers and turnouts, model them and lay them along a curve on the ground"))  # task 0904c
fn(id="scene.rail_turnouts", order=1518.355, title="Railway turnouts and crossings: made where a track ends on another one or lies across it, changed with one pick, looking as in the country you choose",
   family="scene", panel="FRESING_PT_maker_window", prop="rail_row", guide="railway-turnouts",
   tour=("rail_tracks",), pccheck=("scene.rail_tracks",), since="0.2.737", short="Railway turnouts", changed="0.2.757",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 7200, "work out a turnout's bend, frog and long sleepers and model them where the tracks part"))  # task 0904c
fn(id="scene.rail_yard", order=1518.36, title="Yard…: a ladder of railway tracks from one track, in two clicks",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.rail_yard", guide="railway-yard",
   tour=("rail_tracks",), pccheck=("scene.rail_tracks",), since="0.2.737", short="Railway yard",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 7200, "work out where each turnout of the ladder lies and lay every track"))  # task 0904c
fn(id="scene.rail_works", order=1518.362, title="Railway bridges, tunnels, retaining walls, drains and stairs: put on a track with one click", family="scene",
   panel="FRESING_PT_maker_window", button="fresing.rail_work_put", guide="railway-bridges",
   tour=("rail_works",), pccheck=("scene.rail_works",), since="0.2.741", short="Railway bridges",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 14400, "model the bridge with its piers and railings, or the portal and the tube, and fit the ground to it"))  # task 0904g
fn(id="scene.rail_work_kinds", order=1518.363, title="Railway bridges of 17 kinds and tunnel mouths of 8: the app proposes the one that fits, what stands round it, its age", family="scene",
   panel="FRESING_PT_maker_window", button="fresing.rail_work_put", guide="railway-bridge-kinds",
   tour=("rail_work_kinds",), pccheck=("scene.rail_work_kinds",), since="0.2.759", short="Kinds of bridge",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 28800, "look up which bridge stands over such a road, model it with its bearings, stairs and plants, and paint its rust and moss"))  # task 0904i
fn(id="scene.rail_hall", order=1518.364, title="Railway track in a hall or on a quay: inspection pit, wheelset stands, doors, a port crane's rails", family="scene",
   panel="FRESING_PT_maker_window", button="fresing.rail_doors", guide="railway-hall",
   tour=("rail_works",), pccheck=("scene.rail_works",), since="0.2.741", short="Track in a hall",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 7200, "cut the pit into the floor, model its walls, lamps and stairs, the wheels and the doors"))  # task 0904g
fn(id="scene.plants", order=1515, title="Plants on the ground: trees, conifers, bushes, boulders, stones and grass, painted",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.plants_add", guide="terrain-plants",
   tour=("outdoor_plants",), pccheck=("scene.plants",), since="0.2.569", changed="0.2.667", short="Plants and rocks",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 3600, "place trees, bushes and rocks round the machine by hand"))      # task 0628b
fn(id="scene.plants_brush", order=1516, title="Plants and rocks step: add layers, the Plants brush, density, size, shuffle, dots on the map",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.plants_brush", guide="plants-brush",
   tour=("outdoor_plants_tab",), pccheck=("scene.plants_brush",), since="0.2.592", short="Plants brush",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1800, "scatter trees and rocks by hand and move them one by one where they should stand"))  # task 0628c
fn(id="scene.plants_region", order=1516.5, title="Plants of the world: Region and From a place… for the plant layers",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.plants_region_place", guide="plants-region",
   tour=("outdoor_region",), pccheck=("scene.plants_region",), since="0.2.750", short="Plant region",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 7200, "find which trees grow there, and model or download them for every layer"))  # task 0818d
fn(id="scene.water_pond", order=1517, title="Water: draw a pond on the ground, its banks dug in", family="scene",
   panel="FRESING_PT_maker_window", button="fresing.water_draw", guide="water-pond", tour=("water_bodies",),
   pccheck=("scene.water",), since="0.2.619", short="Draw a pond",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1200, "model a pond's banks into the ground and add a water surface by hand"))  # task 0631d
fn(id="scene.water_river", order=1517.3, title="Water: draw a river along its way, never running uphill", family="scene",
   panel="FRESING_PT_maker_window", button="fresing.water_draw", guide="water-river", tour=("water_bodies",),
   pccheck=("scene.water",), since="0.2.619", short="Draw a river",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 1800, "cut a river channel into the ground and model its sloping water"))     # task 0631d
fn(id="scene.water_lake", order=1517.6, title="Water: fill a hollow with a lake and drag its level", family="scene",
   panel="FRESING_PT_maker_window", button="fresing.water_draw", guide="water-lake", tour=("water_bodies",),
   since="0.2.619", short="Fill a lake", workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 600, "fit a water surface into a hollow and trim its shore"))                # task 0631d
fn(id="scene.falling_water", order=1517.7, title="Falling water: a waterfall, a weir or a rapid where a river drops",
   family="scene", panel="FRESING_PT_maker_window", button="fresing.fall_kind", guide="water-falls", tour=("falling_water",),
   pccheck=("scene.falling_water",), since="0.2.750", short="Waterfall, weir", headline=True,
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 14400, "model a rock ledge or a weir and simulate the water that falls over it"))   # task 0850b
fn(id="scene.water_drop", order=1517.8, title="Water: make a drop in a river, as high as you like", family="scene",
   panel="FRESING_PT_maker_window", button="fresing.fall_drop", guide="water-drop", tour=("falling_water",),
   pccheck=("scene.falling_water",), since="0.2.750", short="Make a drop",
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 900, "cut a step into the river's bed and level the water on both sides"))      # task 0850b
fn(id="scene.water_shore", order=1517.9, title="Water: a wet edge on the ground round it, up the beach with a sea",
   family="scene", panel="FRESING_PT_maker_window", prop="water_level", guide="water-shore", tour=("water_edge",),
   pccheck=("scene.water",), since="0.2.619", short="Wet shore",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))                              # task 0631d
fn(id="scene.moving_water", order=1518.5, title="Moves the water: a river, pond or lake moves round a part, also while it moves",
   family="scene", panel="FRESING_PT_moving_water", button="fresing.moving_water_tick", guide="moving-water",
   tour=("moving_water",), pccheck=("scene.moving_water",), since="0.2.674", short="Moves the water", headline=True,
   workspaces=("cnc", "offshore", "product", "education", "lifting"),
   manual_estimate=("use", 7200, "simulate the water round the part in another program and bring its meshes in"))   # task 0862b
fn(id="scene.moving_water_hulls", order=1518.6, title="Moves the water: a ship or barge moves a river, a harbour or a lake as one hull",
   family="scene", panel="FRESING_PT_moving_water", button="fresing.moving_water_tick", guide="moving-water-hulls",
   tour=("moving_water_harbour",), pccheck=("scene.moving_water_hulls",), since="0.2.756", short="Ships move water",
   workspaces=("offshore", "education", "product"),
   manual_estimate=("use", 7200, "simulate the water round the hull in another program and bring its meshes in"))   # task 0862e
fn(id="scene.moving_water_ford", order=1518.7, title="Cross a ford or lift a dripping part out of the water",
   family="scene", panel="FRESING_PT_moving_water", button="fresing.moving_water_tick", guide="moving-water-ford",
   tour=("moving_water_ford",), pccheck=("scene.moving_water_ford",), since="0.2.759", short="Wet tracks",
   workspaces=("offshore", "education", "product", "lifting"))
fn(id="scene.sea_more", short="Sea: more", order=1520, title="Sea: fetch, wave groups, crest length, swells, current, foam (More)", family="scene",
   panel="FRESING_PT_scene", fold="fr_sea_more", prop="fetch", guide="ocean-types", pccheck=("scene.ocean_types",),
   since="0.2.360", workspaces=("offshore", "education"))
fn(id="scene.water_edge", short="Wet edges", order=1525, title="Wet edges and foam round what stands in the sea",
   family="scene", panel="FRESING_PT_scene", prop="water_edge", guide="sea-edge", tour=("sea_edge",),
   pccheck=("scene.water_edge",), since="0.2.756", workspaces=("offshore", "education", "product"))          # task 0864a
fn(id="scene.sea_presets", order=1530, title="Sea presets: save a sea, use your company's", family="scene",
   panel="FRESING_PT_scene", fold="fr_sea_more", button="fresing.sea_preset_save", guide="sea-presets",
   since="0.2.360", workspaces=("offshore", "education"))
fn(id="scene.sea_fine", short="Fine sea", order=1540, title="The fine sea: real short waves and white water near the camera (Quality Medium / High)",
   family="scene", panel="FRESING_PT_scene", fold="fr_sea_more", button="fresing.sea_fine_make", guide="fine-sea",
   tour=("fine_sea",), pccheck=("scene.sea_detail",), since="0.2.397", changed="0.2.551", workspaces=("offshore", "education", "product"))
fn(id="scene.under_water", short="Under water", order=1545, title="The camera under water: the water from inside, by itself", family="scene",
   panel="FRESING_PT_scene", prop="sea_under_look", guide="under-water",
   tour=("under_water", "half_in_water"), pccheck=("scene.under_water",), since="0.2.665",
   workspaces=("offshore", "education", "product"))                                          # task 0841
fn(id="scene.under_water_sliders", order=1547, short="Underwater look", title="Adjust the look under water with sliders", family="scene",
   panel="FRESING_PT_scene", fold="fr_sea_under", button="fresing.under_look_reset",
   guide="under-water-sliders", tour=("under_water_looks",), pccheck=("scene.under_water",), since="0.2.665",
   workspaces=("offshore", "education", "product"))                                          # task 0841
fn(id="scene.sea_ground", order=1550, title="Sea cut-away shows the ground", family="scene", panel="FRESING_PT_scene",
   prop="sea_cut_ground", guide="sea-ground", tour=("marine",), pccheck=("scene.sea_ground",), since="0.2.115",
   workspaces=("offshore", "education"))
fn(id="scene.ocean_floor", order=1555, title="Detailed ocean floor", family="scene", panel="FRESING_PT_scene",
   prop="sea_floor", guide="ocean-floor", tour=("sea_floor",), pccheck=("scene.ocean_floor",), since="0.2.645", changed="0.2.670",
   workspaces=("offshore", "education"))
fn(id="scene.real_sun", order=1557, title="The real sun for a place and a date", short="Real sun", family="scene",
   panel="FRESING_PT_scene", prop="real_sun", guide="real-sun", tour=("real_sun",), pccheck=("weather.real_sun",),
   since="0.2.666", workspaces=("offshore", "education", "product"))
fn(id="scene.day_weather", order=1558, title="Weather of that day", short="Day's weather", family="scene",
   panel="FRESING_PT_scene", button="fresing.day_weather", guide="day-weather", tour=("day_weather",),
   pccheck=("weather.report",), since="0.2.756", lesson="weather:3", workspaces=("offshore", "education", "product"))
fn(id="scene.weather", order=1560, task_ws=('sales', 'animator', 'video', 'houses'), title="Weather & time", family="scene", panel="FRESING_PT_weather", prop="enabled",
   guide="weather", tour=("weather",),
   pccheck=("weather.time", "weather.rain", "weather.snow", "weather.fog", "weather.sea"), since="0.2.88",
   lesson="weather:2", workspaces=("offshore", "education"))
# task 0299: weather round 2
fn(id="scene.weather_presets", order=1570, task_ws=('animator', 'video', 'houses'), short="Weather presets", title="Weather presets with pictures", family="scene",
   panel="FRESING_PT_weather", fold="fr_weather_presets", button="fresing.weather_preset", guide="weather-presets",
   tour=("wx_sunrise", "wx_sunset"), pccheck=("weather.sunrise", "weather.sunset"), lesson="weather:4", since="0.2.228",
   changed="0.2.330", workspaces=("offshore", "education"))     # task 0452: one name each, the picture clicks
fn(id="scene.lightning", order=1590, task_ws=('animator', 'video'), title="Thunderstorm and lightning", family="scene", panel="FRESING_PT_weather",
   prop="lightning", guide="weather-lightning", tour=("wx_thunder",), pccheck=("weather.thunderstorm",), since="0.2.228",
   workspaces=("offshore", "education"))
fn(id="scene.sea_mist", order=1600, task_ws=('animator', 'video'), title="Fog and sea mist", family="scene", panel="FRESING_PT_weather", prop="mist",
   guide="weather-mist", tour=("wx_mist",), pccheck=("weather.mist",), since="0.2.228",
   changed="0.2.330", workspaces=("offshore", "education"))     # task 0452: says when the air hides the model
fn(id="scene.hail", order=1610, task_ws=('animator', 'video'), title="Hail and sleet", family="scene", panel="FRESING_PT_weather", prop="hail",
   guide="weather-hail", tour=("wx_hail",), pccheck=("weather.hail",), since="0.2.228",
   workspaces=("offshore", "education"))
fn(id="scene.heat", order=1620, task_ws=('animator', 'video'), title="Hot and calm: heat haze", family="scene", panel="FRESING_PT_weather", prop="heat",
   guide="weather-heat", tour=("wx_heat",), pccheck=("weather.heat",), since="0.2.228",
   workspaces=("offshore", "education"))
fn(id="scene.start_scene_save", order=1630, task_ws=('animator', 'video'), short="Save start scene", title="Save into start scene", family="scene", panel="FRESING_PT_weather",
   button="fresing.save_into_start_scene", guide="start-scene", tour=("start_scene",), since="0.2.125",
   changed="0.2.330",                                  # task 0452: the background and the light look too
   workspaces=("offshore", "education"))
fn(id="scene.night", order=1640, task_ws=('animator', 'video', 'houses'), short="Night shift", title="Night shift and work lights", family="scene", panel="FRESING_PT_weather",
   button="fresing.work_light_add", guide="weather", tour=("night",), since="0.2.88",
   workspaces=("offshore", "education"))
fn(id="scene.vehicle_lamps", order=1645, task_ws=('animator', 'video', 'houses'), short="Vehicle lamps", title="Lamps of vehicles and ships that work", family="scene",
   panel="FRESING_PT_weather", prop="lamp_lights", guide="vehicle-lamps", tour=("vehicle_lamps",),
   pccheck=("scene.vehicle_lamps",), since="0.2.653", workspaces=("offshore", "education"))     # task 0836a
fn(id="scene.camera", order=1650, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), title="Camera views", family="scene", panel="FRESING_PT_camera", button="fresing.camera_add",
   text="3/4 hero, high", guide="camera", tour=("blur",), pccheck=("scene.views", "scene.camera_names"), lesson="crane:7", since="0.2.12", changed="0.2.597")
fn(id="scene.shots", order=1655, task_ws=('sales', 'quick', 'animator', 'video'), short="Three shots", title="Propose three shots by the rules of a good picture", family="scene", panel="FRESING_PT_camera",
   button="fresing.propose_shots", guide="propose-shots", tour=("shots",), pccheck=("scene.shots",), since="0.2.615", changed="0.2.649",
   manual_estimate=("use", 600, "three cameras placed, aimed and fitted to the whole motion by hand"))
fn(id="scene.shots_film", order=1656, task_ws=('sales', 'quick', 'animator', 'video'), short="Shots in film", title="Use the proposed shots in the film",
   family="scene", panel="FRESING_PT_camera", button="fresing.shots_to_film", guide="shots-in-film",
   tour=("shots_in_film",), pccheck=("scene.shots_film",), since="0.2.649",
   manual_estimate=("use", 180, "add the camera cuts one by one and find the moments for them"))   # task 0852e
fn(id="scene.blur", order=1660, task_ws=('sales', 'quick', 'animator', 'welding', 'video', 'houses'), short="Background blur", title="Background blur and sharp spot", family="scene", panel="FRESING_PT_camera",
   button="fresing.focus_pick", guide="camera", tour=("blur",), pccheck=("scene.blur",), since="0.2.17",
   workspaces=("cnc", "offshore", "product", "education", "lifting"))
fn(id="scene.turntable", order=1670, task_ws=('essentials', 'sales', 'quick', 'animator', 'video', 'houses'), title="Turntable video", family="scene", panel="FRESING_PT_turntable",
   button="fresing.turntable", guide="turntable", tour=("turntable",), pccheck=("scene.turntable",), lesson="basics_animate:7", since="0.2.17",
   changed="0.2.426",                                  # task 0566: a Time test (0.2.247: Turntable again keeps the user's steps)
   manual_estimate=("use", 900, "camera on a circle, keys, render settings and the video file"))
fn(id="scene.still", order=1680, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'video', 'houses'), title="Render a picture", family="scene", panel="FRESING_PT_output", button="fresing.render",
   guide="image-size", tour=("still",), pccheck=("render.gpu", "render.cpu", "render.eevee", "gpu.device",
                                                  "render.stop"),
   lesson="basics_render:3", since="0.1.0", changed="0.2.635")                   # task 0822: the window says where it went
fn(id="scene.close_up", order=1683, short="From near", title="From near: a tool trolley, shackles and other things beside the machine get their fine "
   "shape in pictures and films when the camera comes close", family="scene", panel="FRESING_PT_output", fold="fr_close_up",
   button="fresing.close_up_view", guide="close-up", tour=("close_up",), pccheck=("scene.close_up",), since="0.2.755")   # task 0918
fn(id="scene.round_edges", order=1682, task_ws=('essentials', 'sales', 'animator', 'welding', 'video', 'houses'), short="Rounded edges",
   title="Rounded edges: a line of light along the parts' edges in Final and Best", family="scene", panel="FRESING_PT_output",
   prop="round_edges", guide="round-edges", tour=("round_edges",), pccheck=("looks.round_edges",), since="0.2.755")   # task 0855b
fn(id="scene.save_picture", order=1685, short="Save picture", title="Save picture…: a rendered picture that is in no file yet (the folder refused "
   "it, the render was stopped, or Blender's own render), with its logo, labels and background", family="scene",
   panel="FRESING_PT_output", button="fresing.save_picture", guide="save-picture", pccheck=("render.saved",), since="0.2.635",
   changed="0.2.642")                                     # task 0835b: read back before it counts as saved; asks before it replaces
fn(id="scene.shapes", order=1700, task_ws=('sales', 'quick', 'animator', 'welding', 'video', 'houses'), title="Upright 9:16, upright 4:5 and square 1:1 pictures", family="scene", panel="FRESING_PT_output",
   prop="out_orientation", guide="image-size", tour=("shapes",), pccheck=("scene.format_fit",), since="0.2.23",
   changed="0.2.371")                                  # task 0513 (V8): 4:5 (LinkedIn, Instagram) in every size list
fn(id="scene.save", order=1710, task_ws=('essentials', 'sales', 'animator', 'reviewer', 'welding', 'video', 'houses'), title="Saved scenes", family="scene", panel="FRESING_PT_shots", button="fresing.shot_save",
   guide="saved-scenes", tour=("still", "usebox"), pccheck=("states.poses", "scene.saved_sea"), lesson="crane:8", since="0.2.12",
   changed="0.2.676")                                     # task 0866d: the sea and its floor come back too
# task 0322: measuring in the 3D view – on the top bar in every workspace and in the Client view, keys M / Alt+M
fn(id="view.measure", order=2330, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Measure", title="Measure in the 3D view: distance, edge, gap, angle, Ø, point to axis",
   family="scene", panel="TOPBAR_PT_fresing_measure", button="fresing.measure", guide="measure", tour=("measure",),
   pccheck=("view.measure",), since="0.2.244", headline=True,
   workspaces=_WORK + ("client", "lifting"),         # (and every task workspace: _COMMON)
   manual_estimate=("use", 90, "read the size off the drawing or measure it in the CAD program and type it in"))
# task 0395: the selection's size in the Measure drop-down; File > Export mesh… (STL / OBJ / glTF)
fn(id="view.size", order=2340, common=True, task_ws=('essentials', 'sales', 'quick', 'animator', 'reviewer', 'welding', 'builder', 'video', 'houses'), short="Size", title="The size of what is selected: X × Y × Z of the box round its shown parts",
   family="scene", panel="TOPBAR_PT_fresing_measure", button="fresing.measure_size_copy", guide="measure-size",
   tour=("size_export",), pccheck=("view.size_export",), since="0.2.291", changed="0.2.300",
   workspaces=_WORK + ("client", "lifting"),
   manual_estimate=("use", 60, "read the overall size off the drawing or the CAD program"))
# task 0517 (user tests S4, S5, S7, V6, V7): sales in one click
fn(id="scene.brochure", order=2550, task_ws=('essentials', 'sales', 'quick'), short="Brochure", title="Brochure picture: weather, light and a fitted camera in one click",
   family="scene", panel="FRESING_PT_scene", button="fresing.brochure", guide="brochure", tour=("brochure",),
   pccheck=("scene.sales",), since="0.2.443", workspaces=_WORK + ("lifting",))
fn(id="scene.add_own", order=3010, short="Add my own", title="+ Add my own…: a 360° photo (.exr / .hdr), an environment or a "
   "prop (.blend) of your own into Mine, or your department's or company's folder, in one click – it shows in the "
   "lists at once (badge Mine …), with an asset.json beside it; a .blend's pictures come along. Keep… copies a "
   "downloaded asset of a library the same way; a company set-up file can switch online sources off",
   family="scene", panel="FRESING_PT_scene", button="fresing.library_add_own", guide="add-my-own",
   tour=("add_own",), pccheck=("libraries.keep",), since="0.2.389",
   workspaces=_WORK + ("lifting",))          # task 0507; not the Client view: it never adds files
fn(id="scene.assets", order=3030, task_ws=('sales',), short="Assets window", title="The Assets window: Materials, Environments, 360° photos and Props "
   "in one window – Fresing's own first, then the libraries by address, Company, Department and Mine; a search on this "
   "PC, pictures a page of about 60 at a time with a source and a licence badge, a download mark for what is not on this PC yet; Use puts it in (a prop at its "
   "real size, a wrong unit named with Make it 1:1), Keep… keeps a download; picture strips under Background & "
   "surroundings and Props for scale with the last used", family="scene", panel="FRESING_PT_scene",
   button="fresing.materials", guide="assets-window", tour=("asset_picker",), pccheck=("assets.picker",),
   since="0.2.425", changed="0.2.562", workspaces=_WORK + ("lifting",))          # task 0508 (Sales: its own list); 0704: pages
fn(id="scene.overhead_crane", order=3035, short="Overhead crane", title="Overhead crane made by the app: a bridge crane from its "
   "span, runway, rail height and capacity (single or double girder), with joints for bridge, trolley and hoist and "
   "a rope that follows the hook, a colour per section (bridge, trolley, hook block, runway), a pendant or a radio "
   "remote – shown in the Learning hub; its maker window follows", family="scene",
   panel="TOPBAR_PT_fresing_lead", button="fresing.lead_play", guide="overhead-crane", tour=("overhead_crane",),
   pccheck=("scene.overhead_crane",), since="0.2.465", changed="0.2.628")       # task 0617 (the maker: 0619 / 0623)
fn(id="scene.poly_haven", order=3040, task_ws=('sales',), short="Poly Haven", title="Poly Haven in the Assets window: its 360° photos (1k · 2k · 4k), "
   "textures as materials at their real size and models as props – labelled \"from Poly Haven\", CC0; its list read "
   "at most once a day, searched on this PC, a file downloaded only on Use or Keep…; nothing asked with online access "
   "off or a company set-up that switches online sources off", family="scene", panel="FRESING_PT_scene",
   button="fresing.polyhaven_resolution", guide="poly-haven", tour=("poly_haven",), pccheck=("assets.poly_haven",),
   since="0.2.433", workspaces=_WORK + ("lifting",))          # task 0509
fn(id="scene.ambientcg", order=3055, task_ws=('sales',), short="ambientCG", title="ambientCG in the Assets window: its 360° photos (1k · 2k · 4k · 8k) and "
   "textures as materials (box-mapped, 1 m per picture) – labelled \"from ambientCG\", CC0, their credit line one click away; "
   "gentle on their one-person server: the list read at most once a day and searched on this PC, one request at a time, "
   "a pause that grows after a failure, a file downloaded only on Use or Keep…; a server that is down is one grey line; "
   "nothing asked with online access off or a company set-up that switches online sources off", family="scene",
   panel="FRESING_PT_scene", button="fresing.ambientcg_resolution", guide="ambientcg", tour=("ambientcg",), pccheck=("assets.ambientcg",),
   since="0.2.522", workspaces=_WORK + ("lifting",))          # task 0510
fn(id="scene.blendkit", order=3060, short="Blendkit", title="Blendkit in the Assets window: a line under the Source list – Get… "
   "opens Blendkit's own page where you install their add-on and sign in with your own account, Open shows their "
   "panel (search, drag and drop) – and what you download from them shows up in the window as \"Blendkit (on this "
   "PC)\" with the licence their file gives; a company's set-up file can hide it", family="scene",
   panel="FRESING_PT_scene", button="fresing.blendkit_get", guide="blendkit", tour=("blendkit",), pccheck=("libraries.blendkit",),
   since="0.2.437", workspaces=_WORK + ("lifting",))          # task 0511
