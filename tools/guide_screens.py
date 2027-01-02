"""Pictures for the user guide (docs/img/), made in the real app with the generic test crane only.

Three runs; each writes its pictures to $GUIDE_OUT (default docs/img):

  panels   one picture per side-panel section (also the top of the tab: panel_top_*), the rest hidden:
      BLENDER_USER_RESOURCES=<user> GUIDE_SHOTS=panels xvfb-run -a -s "-screen 0 1500x7000x24" \\
          blender -p 0 0 1500 7000 --app-template fresing_render --enable-event-simulate --python tools/guide_screens.py
  window   the whole app: at start, after an import, the Help menu, joint arrows in the view:
      BLENDER_USER_RESOURCES=<user> GUIDE_SHOTS=window xvfb-run -a -s "-screen 0 1920x1200x24" \\
          blender -p 0 0 1920 1200 --app-template fresing_render --enable-event-simulate --python tools/guide_screens.py
  cable_lift_panel / cable_lift   a crane lifts cables over a machine (task 0870d): the step's box in 6 Animation (as "panels")
      and the second cable in the air (as "render").
  update   the update notice at the top of the Fresing tab, and the Help menu (task 0020; no model needed):
      BLENDER_USER_RESOURCES=<user> GUIDE_SHOTS=update FRESING_UPDATE_URL=file:///nothing/index.json \\
          xvfb-run -a -s "-screen 0 1920x1200x24" blender -p 0 0 1920 1200 --app-template fresing_render \\
          --enable-event-simulate --python tools/guide_screens.py
  hover    Add rotate joint with the mouse on the pedestal's bore: the bore lit up with its axis line (task 0088,
      view_hover.png; as "window").
  render   a finished render of the crane (Cycles on the processor):
      BLENDER_USER_RESOURCES=<user> GUIDE_SHOTS=render blender -b --app-template fresing_render \\
          --python tools/guide_screens.py
  looks    the crane in each of the five light looks, side by side (looks.jpg; Cycles on the processor):
      BLENDER_USER_RESOURCES=<user> GUIDE_SHOTS=looks blender -b --app-template fresing_render \\
          --python tools/guide_screens.py
  decals   the crane with a type plate, a warning sticker, a CE mark and text on it (decals.jpg, task 0024):
      BLENDER_USER_RESOURCES=<user> GUIDE_SHOTS=decals blender -b --app-template fresing_render \\
          --python tools/guide_screens.py

  screens  the test mill's control panel with a screen playing the test video (screens.jpg, task 0579b4; as "decals");
      the panel is "panel_5_screens" in the "panels" run.

  winch_sea  8 Lifting plan > Equipment with a crane's winch at sea (task 0858d: panel_8_winch_at_sea; as "panels").

  ship_checks  8 Lifting plan > Lift path & checks of that crane, checked along its path, with the ship's six rows
      (task 0858e: panel_8_ship_checks; as "panels").

  deck_cranes  8 Lifting plan > Equipment with cranes on a ship's deck (task 0858b: panel_8_deck_cranes, panel_8_a_frame;
      as "panels").

  cutaway  the crane with a hatched cut through its pedestal and boom (cutaway.jpg, task 0086; as "decals").

  real_speed   6 Animation with a step at real speed and one faster than the machine, 4 Motion > Joints with Real speed
      (task 0856e; as "panels").

  ball_ends   4 Motion > Cylinders with ball ends and rods of one part (task 0857a; as "panels").

  follow_curve   4 Motion > Joints on the cams' model: a cam's curve, two leaders (task 0857b; as "panels").

  ready_joints   4 Motion > Joints with the six ready joints, the ball picked (task 0857c; as "panels").

  tour   the Test tour panel (task 0059): the tour made and opened, a few stops marked (as "panels").

  clash  6 Animation > Clash check (task 0065) on the clash test model, checked and its row clicked, and the two
      arms drawn red in the view (as "panels").

  toolchange / toolchange_view   Tool changes (task 0041) on the test gantry: the panels (as "panels") and the
      carousel and the hand in the view (as "window").

  doublearm / doublearm_view   the double-arm tool changer (task 0064) on the test mill with an arm (test_atc.step):
      the Tool changes panel (as "panels") and the arm at its half turn in the view (as "window").

  toolpath / toolpath_view   Milling > Make a toolpath (task 0029) on test_toolpath.step after Make toolpath (as
      "panels"), and the block cut to the end by that program (as "window").

  rotary / rotary_view   the rotary axes (task 0066): the Rotary axes panel on the trunnion (test_5axis.step, as
      "panels") and the 4th axis turning the bar with its wrapped slot cut (test_4axis.step, as "window").

  flex   the hoses (task 0058): the "on" half of view_flex_before_after.jpg (arm up 15 degrees, slide out), view_flex_off.jpg (the same with the
      items switched off = stiff CAD hoses), view_flex_before_after.jpg (those two side by side) and view_flex_chains.jpg
      (the gantry with X, Y, Z moved); Cycles on the processor, as "render".
  flex_panels   the panels of 4 Motion > Hoses and drag chains (panel_4_flex_empty / panel_4_flex / panel_4_flex_chain; as
      "panels", on the hoses model, then the chains model).

  drawn   task 0240: a hose drawn through two clips (view_drawn_hose.jpg) and a cable route drawn over the drum,
      two sheaves and the chute (view_drawn_cable.jpg); Cycles on the processor, as "render".

  avoid   task 0298: the avoid test model, lift down, the hose lying on the block (view_flex_avoid.jpg; as "render").

  kinds   task 0243: one drawn hose of each kind on the hoses model (view_flex_kinds.jpg) and the drawn drag chain as a
      closed chain on the gantry (view_chain_types.jpg); Cycles on the processor, as "render".

  cables_panel   the panel 4 Motion > Cables and paths (panel_cables; as "panels", on test_paths_a.step, task 0078).
  cables   the cable paths test model (task 0263, real size): the whole machine (view_cables_rope.jpg), the A-frame
      luffed 12° forward (view_cables_luffed.jpg), the winch drum full of wire close up (view_cables_winch.jpg) and
      SHEAVE 1 close up as wire rope and with the power cable look (view_cables_looks.jpg); Cycles on the processor,
      as "render".

  closed_rings  4 Motion > Closed rings with the scissor lift on its lever and rod (task 0857f; as "panels").
  swashplate  4 Motion > Swashplates on its test model, the rings up and tilted forward (task 0857g; as "panels"). The Set-up
      window's page (setup_swashplate.png) and the view (view_swashplate.jpg) are pictures of tools/ui_test_swashplate.py.
  spools_panel   the panel 4 Motion > Drums and carousels (panel_spools; as "panels", on test_spool.step, task 0080).

  welds_panel   the panel 3 Looks > Welds (panel_3_welds; as "panels", on test_weldment.step, task 0319): every joint
      welded, the stainless weld round the post chosen.
  weld_cad_panel  3 Looks > Welds with the welds from the CAD file (panel_3_welds_cad; as "panels", on
      test_weldment_cad_inventor.step, task 0323): the unequal-leg weld chosen, "From the CAD file" open.
  tracks_panel   the panel 4 Motion > Tracks and belts (panel_tracks; as "panels", on test_tracks.step, task 0079).
  people_panel   6 Animation > People (panel_6_people; as "panels", the example "two people meet" on the crane, Anna
      selected, task 0157).
  lifting_camera   task 0533 (T3): the lift of lifting_panel seen through a camera, the marks drawn
      (lifting_marks_camera.png; as "window").
  lifting_panel   8 Lifting plan (task 0201): the section with Equipment, Load, Hook & capacity (panel_8_lifting*; as
      "panels", the AT-40 beside the test crane, the boom as the load, the hook above it); task 0232: Rigging with the
      boom on a 2-leg sling, hung (panel_8_lifting_rigging); task 0348: the boom lifted 4 m aside, the path checked
      (panel_8_lifting_path); task 0349: Clearance & zones of that lift (panel_8_lifting_zones); task 0412: Plan and
      drawings with the PDF and the DXF written (panel_8_lifting_plan; the files go to $GUIDE_PLAN_OUT).
  people   the example built and rendered at the handshake (people_meet.jpg; Cycles on the processor, as "render").
  operator   the test mill in its enclosure: the operator takes the tool out of the spindle (toolchange_person.jpg) and
      lays it on the trolley (toolchange_person_trolley.jpg), task 0156; Cycles on the processor, as "render".
  house_panel   5 Scene & Render > House from House Planner (panel_5_house; as "panels", the made-up sample house
      imported and one moment baked, task 0114).
  float_panel         5 Scene & Render > Let it float (panel_5_let_it_float; as "panels", on test_float.step, task 0840b)
  jets_panel          5 Scene & Render > Sprays water (panel_5_sprays_water; as "panels", on test_jets.step, task 0898c)
   ground_cables_panel / ground_cables   cables from the ground into the ground (task 0870b): the fold with five cables (as
      "panels") and the test machine laying them (as "render").
  vessel_work_panel   5 Scene & Render > Vessel at work (panel_5_vessel_work; as "panels", on test_thrusters.step, task
      0154: Sideways, the Thrusters fold open; then Ahead with Speed and Trail: panel_5_vessel_trail).
  soil_panel    the panel 4 Motion > Live ground (panel_soil; as "panels", on the invented trencher, task 0861b).
  drive_ship    a ship in the bend she is driven through (render_drive_ship.jpg, task 0843b; as "render").
  soil          the trencher's trench rendered (render_soil.jpg, task 0861b; as "render"); soil_look = its look in clay (0861c).
  slot          the deep, narrow slot of the plain box on two tracks, its cable going in (render_deep_slot.jpg, task 0920; as "render").
  wading_panel  4 Motion > Drive along a path on the machine that goes into the sea, the fold In the sea open (panel_wading; as
      "panels", on test_sea_box.step, task 0874).
  run_panel     4 Motion > Cable run with the whole line of the box on tracks (panel_cable_run; as "panels", on test_run_box.step,
      task 0879b).
  ground_cut_panel  the panel 4 Motion > Look into the ground (panel_ground_cut; as "panels", on the invented cable
                trencher, task 0869b).
  ground_cut    the ground cut open beside it, rendered (render_ground_cut.jpg, task 0869b; as "render").
  trains_panel   the fold Trains on tracks there, with a train and its trip (panel_trains; as "drive_panel", task 0905e2). The picture in the
      view (view_trains) is 2_send.png of tools/ui_test_rail_drive.py, cropped.
  drive_panel   the panel 4 Motion > Drive along a path (panel_drive; as "panels", on the test crane, task 0846c).
  crane_panel     4 Motion > Truck crane with three lifts (panel_truck_crane).
  trailer_panel   its fold Trailer with a coupled trailer, steered by hand (panel_trailer; as "panels", task 0884c).
  moving_water_panel   5 Scene & Render > Moving water (panel_5_moving_water; as "panels", the pile, rock and wheel in the test
      river, task 0862b).
  vehicle_cab  a tractor with its cab tilted (view_vehicle_cab.jpg; as "decals", task 0886);  vehicle_cab_panel  its panel
      (panel_vehicle_cab; as "panels").
  vehicle_panel the panel 4 Motion > Vehicles on their wheels, set up (panel_vehicle; as "panels", task 0847c;
      vehicle_presets_panel: with an all-terrain crane on site (panel_vehicle_presets, task 0847b)).
  sea_panel   4 Motion > Cables and paths with the fold "Into the sea" open (panel_cable_sea; as "panels", on
      test_sea.step, task 0081).
  second_end_panel   4 Motion > Cables and paths, the lay's cable with its second end held on the quadrant
      (panel_second_end; as "panels", on test_lay.step, task 0532g).
  sea   the sea cable test model through the cut-away: the cable from the horn down to the seabed, the CPS set on it
      (view_sea_cutaway.jpg; Cycles on the processor, as "render").
  big_ships_panel    the panel 4 Motion > Big ships with a ship and her load (panel_big_ships; as "panels", task 0890f).
  transporter_panel  the panel 4 Motion > Heavy transporters with a transporter and its load (panel_transporters; as "panels", task 0889c).
      Its wide picture view_transporter.jpg is a frame of tools/spmt_clip.py.
      view_ready_manoeuvres.jpg (task 0843c) is a frame of tools/manoeuvre_clip.py, shot bow1.

  supports_panel  the panel 4 Motion > Carry my model with a ship section carried (panel_vehicle_supports; as "panels", task 0889d).
      Its wide picture view_carry_my_model.jpg is one of tools/support_sheet.py.
  vehicle_tyres  the test truck's twin tyres, round and soft (view_vehicle_tyres.jpg, task 0847e; as "render").
  vehicle  the test car on its wheels: steered, a wheel up, a wheel down (view_vehicle.jpg, task 0847a; as "render"). Its
      Set-up window's picture (setup_vehicle_wheels.png) is ``car_2.png`` of tools/ui_test_vehicle.py.
  ocean_floor   the same model close to the touch-down on the detailed ocean floor (view_ocean_floor.jpg, task 0805).
  tracks   the tensioner of the tracks test model after 0.42 m of cable with the top track lifted 0.08 m
      (view_tracks.jpg; Cycles on the processor, as "render").
  spools   the spooling test model after 5 m of wire and 8 m of cable have run: the drum with its level wind and the
      carousel with its arm, side by side (view_spools.jpg; Cycles on the processor, as "render").
  spools_full   the same test model, the drum wound full and the carousel paid out to its 2nd layer: every layer
      drawn as cable (view_spools_full.jpg, task 0174).

GUIDE_ONLY=panel_3_decals,panel_3_faces (comma-separated) makes only those pictures in the "panels" run.

<user> is a Blender user folder with the extension (Linux build, guide inside) and the app template
installed, see tools/ui_test_app.py. Needs xvfb-run and ImageMagick (import). A lane that changes its
panels runs "panels" again and checks the pictures of its sections before committing them.

Only the test models in tests/data may be shown: the repository is public.
"""

import math
import os
import shutil
import subprocess
import tempfile
import sys
import time
import traceback

# task 0294: a user who has not chosen a workspace starts in Essentials; these tests and pictures start in All
# functions as before (ui_test_workspaces2.py sets it empty for its own checks)
os.environ.setdefault("FRESING_WORKSPACE_START", "All functions")

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "tests", "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
CRANE_B = os.path.join(DATA, "test_crane_b.step")
MODE = os.environ.get("GUIDE_SHOTS", "panels")
GROUND_CABLES = MODE == "ground_cables_panel"          # task 0870b: "cables_panel" on another test model
if GROUND_CABLES:
    MODE = "cables_panel"
OUT = os.path.abspath(os.environ.get("GUIDE_OUT", os.path.join(HERE, "..", "docs", "img")))
os.makedirs(OUT, exist_ok=True)
SCRATCH = os.environ.get("GUIDE_SCRATCH", os.path.join(tempfile.gettempdir(), "fresing_guide_screens"))
os.makedirs(SCRATCH, exist_ok=True)
LOG = open(os.path.join(SCRATCH, f"guide_screens_{MODE}.log"), "w")


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[GUIDE]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------


def pkg():
    import addon_utils
    for m in addon_utils.modules():
        if m.__name__.endswith("fresing_render"):
            return m.__name__
    return None


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


def areas():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    sidebar = next(r for r in area.regions if r.type == "UI")
    return win, area, region, sidebar


def override():
    win, area, region, _sb = areas()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def ob(name, n=0):
    hits = sorted((o for o in bpy.context.scene.objects if o.get("fr_name") == name), key=lambda o: o.get("fr_uid"))
    return hits[n]


def face_facing(o, world_dir):
    """(CAD face, its centre, its normal) – part coordinates – of the biggest face of a part that looks
    along ``world_dir``."""
    import numpy as np
    dec, fm = mod("blender.decals"), mod("blender.faces")
    pos, nrm = dec._mesh_arrays(o.data)
    st = fm.face_starts(o.data)
    rot = o.matrix_world.to_3x3()
    best = None
    for f in range(len(st) - 1):
        p = pos[st[f]:st[f + 1]]
        area = float((0.5 * np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)).sum())
        n = nrm[st[f]:st[f + 1]].reshape(-1, 3).mean(axis=0)
        if (rot @ Vector(n)).normalized().dot(Vector(world_dir)) > 0.9 and (best is None or area > best[0]):
            best = (area, f, p.reshape(-1, 3).mean(axis=0), n / np.linalg.norm(n))
    return best[1], tuple(best[2]), tuple(best[3])


def add_decals():
    """The decals of the guide pictures: text on the boom, a type plate on the base, a warning sign on
    the pedestal, a CE mark on the trolley. Returns the type plate."""
    dec = mod("blender.decals")
    f, c, n = face_facing(ob("BOOM"), (0, -1, 0))
    text = dec.add(ob("BOOM"), f, (3.125, c[1], -0.09), n, "TEXT", text="FRESING")    # between two ribs, below the rail
    text.ink_color = (1.0, 1.0, 1.0)
    text.width = 0.85
    f, c, n = face_facing(ob("BASE"), (0, -1, 0))
    plate = dec.add(ob("BASE"), f, (3.6, c[1], c[2]), n, "STICKER", sticker="TYPE_PLATE")
    plate.plate_company, plate.plate_type, plate.plate_serial = "FRESING", "Test crane TC-1", "SN 0001"
    plate.plate_weight = "8500 kg"
    plate.width = 0.3
    f, c, n = face_facing(ob("PEDESTAL"), (0, -1, 0))
    warn = dec.add(ob("PEDESTAL"), f, (0.3, c[1], 1.0), n, "STICKER", sticker="WARN_LOAD")   # above the hatch
    warn.width = 0.3
    f, c, n = face_facing(ob("TROLLEY"), (0, -1, 0))
    ce = dec.add(ob("TROLLEY"), f, c, n, "STICKER", sticker="CE")
    ce.ink_color = (1.0, 1.0, 1.0)                    # white on the black trolley
    ce.width = 0.2
    return plate


def select_only(*objs):
    for o in bpy.context.selected_objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    if objs:
        bpy.context.view_layer.objects.active = objs[0]


def redraw_all():
    win = bpy.context.window_manager.windows[0]
    for a in win.screen.areas:
        a.tag_redraw()


def wiggle(n=20):
    """Simulated mouse moves over the side panel: panels animate into place on redraws."""
    win, area, region, sb = areas()
    for k in range(n):
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=region.x + 100 + k, y=region.y + 100 + 10 * k)
    redraw_all()


def grab_screen():
    """The whole virtual screen as a numpy array (height, width, 3); ImageMagick reads it."""
    import numpy as np
    full = os.path.join(SCRATCH, "screen.png")
    subprocess.run(["import", "-window", "root", full], check=True)
    w, h = (int(v) for v in subprocess.check_output(["identify", "-format", "%w %h", full]).split())
    raw = subprocess.check_output(["convert", full, "-depth", "8", "rgb:-"])
    return np.frombuffer(raw, dtype=np.uint8).reshape(h, w, 3)


# task 0730: pictures cut from another one (name -> [(new name, top in px, height)]); look at the result after a layout change
DERIVED = {"panel_5_scene": [("brochure_picture", 190, 265), ("light_panel", 575, 345)],
           "panel_5_ship": [("panel_5_ship", 1034, 1042)]}           # (task 0837b: the ship's row and fold only)


def save_png(im, name: str) -> str:
    """Fewer colours (the UI is flat colours): pictures a third of the size, no visible difference."""
    path = os.path.join(OUT, name + ".png")
    h, w = im.shape[:2]
    subprocess.run(["convert", "-size", f"{w}x{h}", "-depth", "8", "rgb:-", "+dither", "-colors", "256",
                    "-strip", f"PNG8:{path}"], input=im.tobytes(), check=True)
    log("saved", name, (w, h), f"{os.path.getsize(path) // 1024} KB")
    for part, y0, hh in DERIVED.get(name, ()):          # task 0730: a section of this picture as a picture of its own
        subprocess.run(["convert", path, "-crop", f"{w}x{hh}+0+{y0}", "+repage", "-strip", os.path.join(OUT, part + ".png")], check=True)
        log("saved", part, (w, hh), "cut from", name)
    return path


def crop_region(im, region, win_h):
    top = win_h - (region.y + region.height)          # screen y grows downwards, Blender's upwards
    return im[top:top + region.height, region.x:region.x + region.width]


def side_background(im):
    """Task 0720: the panel's background = the commonest colour of the picture (sampled every 3rd pixel). Since task
    0481a the green left bar stands where the old sample (bottom row, x = 2) was taken, and the panels sit in a box
    lighter than the region round it: 28 of 47 pictures were refused as "nearly empty (92 % drawn, 1 band)"."""
    import numpy as np
    pix = im[::3, ::3].reshape(-1, 3)
    vals, counts = np.unique(pix, axis=0, return_counts=True)
    return vals[counts.argmax()].astype(int)


def trim_sidebar(im, margin=6, strip_tabs=True):
    """Cut the side panel down to the drawn panels: no tab strip, no empty space below. The left panel (the 3D
    view's toolbar region, task 0720: the Workspace row) has no tab strip: ``strip_tabs=False``."""
    import numpy as np
    h, w = im.shape[:2]
    bg = side_background(im)                           # empty side-panel background
    diff = np.abs(im.astype(int) - bg).max(axis=2) > 6
    diff[:, :4] = False                                # the region's own edge line (rounded corner) runs the whole
    diff[:, max(0, w - 4):] = False                    # height of the left panel: task 0720, it made 435 x 6369
    # the tab strip ("Item", "Tool", ..., "Fresing") on the right: a column that differs all the way down
    strip = w
    for x in range(w // 2, w if strip_tabs else w // 2):
        if diff[h // 2:h - 4, x].mean() > 0.9:
            strip = x
            break
    body = diff[:h - 4, :strip]                        # (the last rows are the region's edge line)
    rows = np.nonzero(body.any(axis=1))[0]
    cols = np.nonzero(body.any(axis=0))[0]
    if not len(rows):
        return im
    return im[:min(h, rows[-1] + margin), :min(strip, cols[-1] + margin)]


# ---------------------------------------------------------------------------
# side-panel sections on their own
# ---------------------------------------------------------------------------

BAD = []               # pictures the check refused (task 0373)
_ORIG = {}
_CLONES = []
_N = [0]


def _panel_names():
    # (the popover panels of Make stay registered: the Make list's buttons open them)
    return sorted(n for n in dir(bpy.types) if n.startswith("FRESING_PT_") and "__shot" not in n
                  and not n.startswith("FRESING_PT_make_"))


def _counted(fn):
    def draw(self, context):
        DRAWN[0] += 1
        return fn(self, context)
    return draw


def show_only(spec):
    """Draw only these Fresing panels: [(class name, closed, top_level[, draw function])].

    Each picture gets fresh copies of the panel classes (a new name each time), so the
    open/closed state is what the picture asks for and not what an earlier picture left."""
    if not _ORIG:
        for n in _panel_names():
            _ORIG[n] = getattr(bpy.types, n)
    for cls in list(_CLONES):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass
        _CLONES.remove(cls)
    for n, cls in _ORIG.items():
        if getattr(bpy.types, n, None) is cls and n != "FRESING_PT_joint_kinds":      # (a list a button opens, 0857c)
            bpy.utils.unregister_class(cls)
    _N[0] += 1
    suffix = f"__shot{_N[0]}"
    # task 0062: the app draws the title rows itself and keeps what is open (blender/panels.py). A copy asks for
    # its original's state, so the picture's open / closed is set there; the panels above a pictured one count as
    # open (a sub-panel shows only under an open parent).
    panels = mod("blender.panels")
    panels.OPEN.clear()
    bpy.context.window_manager.fresing_tab = "ALL"
    for name, closed, top, *draw in spec:
        parent = panels.PARENT.get(name, "")
        while parent:
            panels.OPEN.add(parent)
            parent = panels.PARENT.get(parent, "")
    for name, closed, top, *draw in spec:
        panels.set_open(name, not closed)
    for name, closed, top, *draw in spec:
        base = _ORIG[name]
        opts = set(getattr(base, "bl_options", set())) - {"DEFAULT_CLOSED"}
        attrs = {"bl_idname": name + suffix, "bl_options": opts}
        if draw:                                       # only part of the panel (under the app's title row)
            attrs["draw"] = panels._make_draw(base, draw[0])
        if top or not getattr(base, "bl_parent_id", ""):
            attrs["draw"] = _counted(attrs.get("draw") or base.draw)
        parent = getattr(base, "bl_parent_id", "")
        if top or not parent:
            attrs["bl_parent_id"] = ""
        else:
            attrs["bl_parent_id"] = parent + suffix
        clone = type(name + suffix, (base,), attrs)
        bpy.utils.register_class(clone)
        _CLONES.append(clone)


def restore_panels():
    for cls in list(_CLONES):
        try:
            bpy.utils.unregister_class(cls)
        except RuntimeError:
            pass
        _CLONES.remove(cls)
    todo = [cls for n, cls in _ORIG.items() if getattr(bpy.types, n, None) is None]
    panels = mod("blender.panels")

    def depth(c):                                      # parents before their sub-panels, the tab's own order kept
        return panels.level_of(c.__name__)

    order = {n: i for i, n in enumerate(panels.PARENT)}
    todo.sort(key=lambda c: (depth(c) > 0, order.get(c.__name__, 999)))
    todo.sort(key=lambda c: order.get(c.__name__, 999))
    for cls in todo:
        bpy.utils.register_class(cls)
    panels.fold_sections()


DRAWN = [0]            # task 0373: how many times a copy made by show_only() was drawn since the last picture


def picture_problem(im, drawn=1):
    """Task 0373: why a side-panel picture cannot be right ('' = fine): no Fresing panel was drawn (Blender's Item tab
    or a hidden panel showed instead), or the picture is nearly empty (a blank panel, a title row alone)."""
    import numpy as np
    if not drawn:
        return "no Fresing panel was drawn (Blender's Item tab, or the project's workspace hid it)"
    h, w = im.shape[:2]
    if h < 40 or w < 120:
        return f"picture only {w} x {h} px"
    bg = side_background(im)
    diff = np.abs(im.astype(int) - bg).max(axis=2) > 6
    diff[:, :20] = False                  # the green left bar runs down every row: it is no label or button
    diff[:, max(0, w - 12):] = False      # … and so does the box's right edge; the box's top / bottom lines are no band
    diff[:6], diff[max(0, h - 6):] = False, False
    rows = diff.any(axis=1)
    bands = int(((rows[1:] & ~rows[:-1]).sum()) + rows[0])    # runs of drawn rows: title row, labels, buttons
    if diff.mean() < 0.02 or bands < 2:
        return f"nearly empty ({diff.mean():.1%} drawn, {bands} bands)"
    return ""


_STABLE: dict = {}


def stable(key, tries=8):
    """Task 0720: True when the screen looks the same as at the previous call for ``key`` (thumbnails, an animating
    panel and the import's "from cache" notice are done), or after ``tries`` calls. The first call clears the
    message the import left in the left panel (a picture is of the panel, not of that notice)."""
    import numpy as np
    last, n = _STABLE.get(key, (None, 0))
    if n == 0:
        try:
            bpy.context.scene.fresing.last_message = ""
        except Exception:  # noqa: BLE001
            pass
    wiggle(3)
    im = grab_screen()
    same = last is not None and last.shape == im.shape and np.array_equal(last, im)
    if same or n + 1 >= tries:
        _STABLE.pop(key, None)
        return True
    _STABLE[key] = (im, n + 1)
    return False


# the pictures of the left panel (the 3D view's toolbar region, task 0260): their panel classes
LEFT_SHOTS = {"panel_top_workspace", "panel_update", "panel_update_done"}   # task 0728: the update notice sits in the left panel too


def shoot_sidebar(name):
    win, area, region, sb = areas()
    if name in LEFT_SHOTS:                             # task 0720: the Workspace row is in the left panel
        sb = next((r for r in area.regions if r.type == "TOOLS"), sb)
    im = trim_sidebar(crop_region(grab_screen(), sb, win.height), strip_tabs=name not in LEFT_SHOTS)
    bad = picture_problem(im, DRAWN[0])
    DRAWN[0] = 0
    if bad:
        log("PICTURE WRONG", name, bad)
        print("PICTURE WRONG", name, bad)
        BAD.append(name)
        if os.environ.get("GUIDE_KEEP_WRONG") != "1":
            return                       # never overwrite a good picture with a blank or wrong one
    save_png(im, name)


# ---------------------------------------------------------------------------
# the project state shown in the pictures (test crane)
# ---------------------------------------------------------------------------


_RULE_SET_UNDO: dict = {}


def _rule_set_state(sc, undo=False):
    """Rule-set picture: the project uses 'Example Ltd' from the shared library and one group has another
    colour. The library is a folder named like a network path inside the scratch folder (Linux allows
    backslashes in a name), so the picture shows the path a Windows PC would show."""
    s = sc.fresing
    rsm, ui = mod("blender.rule_sets"), mod("blender.ui")
    if undo:
        if _RULE_SET_UNDO:
            g = s.groups[_RULE_SET_UNDO["group"]]
            g.material, g.color = _RULE_SET_UNDO["look"]
            s.rule_set, s.rule_set_data = _RULE_SET_UNDO["rule_set"]
            os.environ.pop(rsm.ENV_FOLDER, None)
            os.chdir(_RULE_SET_UNDO["cwd"])
            ui._OPEN_FOLDS = False
            rsm.forget_scan()
            _RULE_SET_UNDO.clear()
        return
    shared = "\\\\server\\Library\\Rule sets"
    _RULE_SET_UNDO.update(cwd=os.getcwd(), rule_set=(s.rule_set, s.rule_set_data))
    os.chdir(SCRATCH)
    shutil.rmtree(shared, ignore_errors=True)
    os.makedirs(shared)
    os.environ[rsm.ENV_FOLDER] = shared
    rsm.forget_scan()
    rsm.save_as(sc, "Example Ltd")
    g = next(g for g in s.groups if g.by_rules and (g.material, g.color) != ("paint_satin", "RAL 5010"))
    _RULE_SET_UNDO.update(group=g.name, look=(g.material, g.color))
    g.material, g.color = "paint_satin", "RAL 5010"
    ui._OPEN_FOLDS = True


def boom_axis():
    """The boom's pivot: the centre of BOOM.PIN, along the pin (-Y, so positive angles raise the boom)."""
    pin = ob("BOOM.PIN")
    centre = sum((pin.matrix_world @ Vector(c) for c in pin.bound_box), Vector()) / 8.0
    return pin, centre, Vector((0.0, -1.0, 0.0))


def build_state():
    """A project in the middle of the work: joints, poses, scenes, an animation, a queue."""
    sc = bpy.context.scene
    s = sc.fresing
    joints, states, queue = mod("blender.joints"), mod("blender.states"), mod("blender.queue")
    pin, origin, direction = boom_axis()
    j1 = joints.create(sc, "ROTATE", [ob("BOOM.ASM")], origin, direction, ref=pin, name="Boom luff")
    j1.use_limits = True
    j1.rot_min, j1.rot_max = math.radians(-5), math.radians(35)   # the luffing cylinder's stroke (task 0122)
    mod("blender.tour").luff_cylinder(sc)                         # it follows the boom
    joints.create(sc, "SLIDE", [ob("TROLLEY.ASM")], Vector((3.5, 1.5, 2.65)), Vector((1, 0, 0)), name="Trolley",
                  base=ob("BOOM.ASM"))                    # "Sits on": the trolley rides on the boom
    s.joints_index = 0
    joints.set_value(j1, math.radians(20))
    states.save_pose(sc, "Working")
    joints.set_value(j1, 0.0)
    states.save_pose(sc, "Transport")
    joints.set_value(j1, math.radians(20))
    states.save_visibility(sc, "Without cover")
    cams = mod("blender.cameras")
    iso = sc.camera or cams.add_camera(sc, "ISO", 50.0)       # the import adds "Iso front-right"
    low = cams.add_camera(sc, "LOW", 35.0)
    sc.camera = iso
    states.save_shot(sc, "Overview")
    sc.camera = low
    states.save_shot(sc, "Low hero")
    sc.camera = iso
    a = s.animations.add()
    a.name = "Luff and travel"
    a.start_shot = "Overview"
    a.tail = 0.5
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_angle = "JOINT", j1.name, 0.0, 2.0, math.radians(45)
    b.name = "Boom up"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_dist = "JOINT", "Trolley", 2.0, 3.0, 0.4
    b.name = "Trolley out"
    b = a.blocks.add()
    b.kind, b.camera_mode, b.orbit_angle, b.start, b.duration = "CAMERA", "ORBIT", math.radians(60), 0.0, 5.0
    b.name = "Camera turns"
    a.blocks_index = 0
    s.animations_index = 0
    # finished renders need a file to point at (Open / Show in folder appear only then)
    png = os.path.join(SCRATCH, "TEST_CRANE_Iso_front-right_1920x1080.png")
    subprocess.run(["convert", "-size", "16x9", "xc:#6f7f90", png], check=True)
    done = queue.add_job(sc, "STILL", shot="Low hero")
    done.status, done.message, done.output = "DONE", "Saved " + os.path.basename(png), png
    test = queue.add_job(sc, "TEST", animation=a.name)
    test.status = "DONE"
    test.message = "6.2 s per frame on GPU: about 14 min for 139 frames at 1920x1080"
    q = queue.add_job(sc, "ANIMATION", animation=a.name)
    stopped = queue.add_job(sc, "STILL")      # task 0852g: Stop now stopped it; Render again on its row
    stopped.status, stopped.message = "STOPPED", mod("core.queue_words").stopped_words("STILL")
    for job in (done, test, stopped):         # task 0515: the PC's one queue keeps how a job ended
        queue.store_set(job.job_id, status=job.status, message=job.message, output=job.output)
    s.queue_index = 2
    s.last_render = png
    return j1


# ---------------------------------------------------------------------------
# steps (one per timer call; "wait" = call again until done)
# ---------------------------------------------------------------------------

STEPS = []
STATE_TOUR = {}


def step(fn):
    STEPS.append(fn)
    return fn


def w_help_menu():
    """Click "Help" in the top bar (File Edit Render Window Help: at 1920 px wide and scale 1.0 it is
    at x 235, 13 px below the top edge)."""
    win = bpy.context.window_manager.windows[0]
    scale = bpy.context.preferences.view.ui_scale
    x, y = int(235 * scale), win.height - int(13 * scale)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
    win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)
    return 2.0


def w_shot_help():
    im = grab_screen()
    scale = bpy.context.preferences.view.ui_scale
    save_png(im[:int(350 * scale), :int(560 * scale)], "help_menu")
    return 0.5


def _howto_as_in_the_app():
    """``ui._OPEN_FOLDS`` opens every fold for a picture, also "How it works" of a panel whose project already has the
    thing (the app closes it then, task 0062): keep that fold as the app draws it."""
    ui = mod("blender.ui")
    if getattr(ui.fold, "_guide", False):
        return
    real = ui.fold

    def fold(layout, idname, title, icon="NONE", closed=True, **kw):
        if title != "How it works":
            return real(layout, idname, title, icon, closed, **kw)
        keep = ui._OPEN_FOLDS
        ui._OPEN_FOLDS = False
        try:
            return real(layout, idname, title, icon, closed, **kw)
        finally:
            ui._OPEN_FOLDS = keep
    fold._guide = True
    ui.fold = fold


def all_functions():
    """Task 0373: every picture is made in the workspace "All functions", whatever the settings folder says.
    The environment variable above comes after Blender has started (the app picks the start workspace in its own
    load handler), so a fresh folder started in Essentials: blank panels, Blender's Item tab. The project's own
    workspace is set here instead – at the start and again once the model is in, so no mode needs a variable."""
    try:
        mod("blender.workspaces").use_all(bpy.context.scene)
    except Exception:
        log("all_functions failed", traceback.format_exc())


def _start():
    all_functions()
    _howto_as_in_the_app()
    win, area, region, sb = areas()
    log("mode", MODE, "ui scale", bpy.context.preferences.view.ui_scale, "window", win.width, win.height,
        "sidebar", sb.width)
    win.event_simulate(type="ESC", value="PRESS", x=700, y=500)       # close the splash screen
    win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)
    return 1.5


def _import(path=CRANE, update=False):
    s = bpy.context.scene.fresing
    with override():
        if update:
            root = mod("blender.build").model_roots(bpy.context.scene)[0]
            res = bpy.ops.fresing.import_step(filepath=path, quality="normal", update_root=root.name)
        else:
            res = bpy.ops.fresing.import_step(filepath=path, quality="normal")
    log("import", os.path.basename(path), res, s.last_message)
    return 1.0


def _wait_import():
    s = bpy.context.scene.fresing
    job = mod("blender.ops_import")._ACTIVE_JOB
    if s.model_count == 0 or (job is not None and not job.done):
        return "wait"
    all_functions()
    return 1.0


def _frame_model():
    """Zoom the view onto the model (View all would include the large floor)."""
    parts = list(mod("blender.build").iter_parts(bpy.context.scene))
    select_only(*parts)
    with override():
        bpy.ops.view3d.view_selected()
    select_only()
    return 1.0


def _imported_models(self, context):
    """Task 0289: only the Imported models fold of 1 Import, opened."""
    ui = mod("blender.ui")
    keep = ui._OPEN_FOLDS
    ui._OPEN_FOLDS = True
    try:
        ui._draw_imported(self.layout, context)
    finally:
        ui._OPEN_FOLDS = keep


if MODE == "panels":

    step(_start)

    @step
    def p_empty_import():
        show_only([("FRESING_PT_import", False, True)])
        wiggle()
        return 2.0

    @step
    def p_shot_empty_import():
        shoot_sidebar("panel_1_import_start")
        return 0.5

    step(_import)
    step(_wait_import)

    @step
    def p_update():
        return _import(CRANE_B, update=True)

    @step
    def p_wait_update():
        s = bpy.context.scene.fresing
        job = mod("blender.ops_import")._ACTIVE_JOB
        if (job is not None and not job.done) or not s.report_title:
            return "wait"
        return 1.0

    @step
    def p_motion_start():
        mod("blender.pick").set_row("L1", create=True)
        select_only(ob("BOOM.ASM"))
        show_only([("FRESING_PT_joints", False, True)])
        wiggle()
        return 2.5

    @step
    def p_shot_motion_start():
        shoot_sidebar("panel_4_motion_start")
        return 0.5

    @step
    def p_state():
        build_state()
        sc = bpy.context.scene
        mod("blender.tree").follow_view(sc, ob("BOOM.PIN"))
        select_only(ob("BOOM.ASM"))
        sc.fresing.find_text = "boom"
        # material previews (the coloured balls in the lists) are rendered in the background
        for mat in bpy.data.materials:
            try:
                mat.preview_ensure()
            except Exception:
                pass
        return 1.0

    @step
    def p_previews():
        """Material previews render in the background: draw the lists until they are done (max ~30 s)."""
        p_previews.n = getattr(p_previews, "n", 0) + 1
        if p_previews.n == 1:
            show_only([("FRESING_PT_structure", False, True), ("FRESING_PT_looks", False, True)])
        wiggle()
        return "wait" if p_previews.n < 15 else 2.0

    SHOTS = [
        ("panel_1_import", [("FRESING_PT_import", False, True)]),
        ("panel_1_imported_models", [("FRESING_PT_import", False, True, _imported_models)]),     # task 0289
        ("panel_2_structure", [("FRESING_PT_structure", False, True)]),
        ("panel_2_place", [("FRESING_PT_place", False, True)]),          # task 0292: the boom, unlocked
        ("panel_2_cleanup", [("FRESING_PT_cleanup", False, True)]),
        ("panel_2_visibility", [("FRESING_PT_visibility", False, True)]),
        ("panel_3_looks", [("FRESING_PT_looks", False, True)]),
        # the top of 3 Looks: a rule set of the library with a change, Manage rule sets open
        ("panel_3_rule_sets", [("FRESING_PT_looks", False, True,
                                lambda self, context: mod("blender.ui").draw_rule_set(self.layout, context))]),
        ("panel_3_find", [("FRESING_PT_find", False, True)]),
        ("panel_3_rules", [("FRESING_PT_rules", False, True)]),
        ("panel_3_schemes", [("FRESING_PT_schemes", False, True)]),
        ("panel_3_faces", [("FRESING_PT_faces", False, True)]),
        ("panel_3_decals", [("FRESING_PT_decals", False, True)]),
        ("panel_3_wear", [("FRESING_PT_wear", False, True)]),             # task 0921a: the crane used, its boom picked
        ("panel_3_xray", [("FRESING_PT_xray", False, True)]),             # the cover in X-ray (task 0073)
        ("panel_4_motion", [("FRESING_PT_joints", False, True)]),
        ("panel_4_poses", [("FRESING_PT_poses", False, True)]),
        ("panel_4_cylinders", [("FRESING_PT_cylinders", False, True)]),   # the luffing cylinder (build_state)
        ("panel_4_coupling", [("FRESING_PT_joints", False, True)]),     # a wheel follows the trolley
        ("panel_5_scene", [("FRESING_PT_scene", False, True)]),
        ("panel_5_surroundings", [("FRESING_PT_scene", False, True)]),
        ("panel_5_ship", [("FRESING_PT_scene", False, True)]),
        ("panel_5_showroom", [("FRESING_PT_scene", False, True)]),                  # task 0643: the exhibition stand
        ("panel_5_bg_workshop", [("FRESING_PT_scene", False, True)]),             # task 0639c: the crane hall
        ("panel_5_camera", [("FRESING_PT_camera", False, True)]),
        ("panel_5_proposed_shots", [("FRESING_PT_camera", False, True)]),           # task 0784: a proposed shot picked
        ("panel_5_props", [("FRESING_PT_props", False, True)]),
        ("panel_5_vehicles", [("FRESING_PT_road_vehicles", False, True)]),
        ("panel_5_screens", [("FRESING_PT_screens", False, True)]),         # task 0579b4
        ("panel_5_vessel_motion", [("FRESING_PT_vessel_motion", False, True)]),   # task 0085, on the vessel deck
        ("panel_5_real_sun", [("FRESING_PT_scene", False, True)]),         # task 0863e, on the quay
        ("panel_5_weather", [("FRESING_PT_weather", False, True)]),       # task 0109, Grey North Sea on the quay
        ("panel_5_output", [("FRESING_PT_output", False, True)]),
        ("panel_5_from_near", [("FRESING_PT_output", False, True)]),       # task 0918: a tool trolley selected, the fold open
        ("panel_5_turntable", [("FRESING_PT_turntable", False, True)]),
        ("panel_5_web3d", [("FRESING_PT_web3d", False, True)]),        # task 0099, after one export
        ("panel_5_shots", [("FRESING_PT_shots", False, True)]),
        ("panel_6_animation", [("FRESING_PT_animation", False, True)]),
        ("panel_6_finishing", [("FRESING_PT_finishing", False, True)]),
        ("panel_6_motor", [("FRESING_PT_animation", False, True)]),     # a Run motor step
        ("panel_6_fade", [("FRESING_PT_animation", False, True)]),      # a Fade out step to X-ray (task 0073)
        ("panel_6_camera_ride", [("FRESING_PT_animation", False, True)]),   # a Ride along camera step (task 0087)
        ("panel_6_sequence", [("FRESING_PT_animation", False, True)]),      # an Assembly sequence step (task 0100)
        ("panel_6_product_video", [("FRESING_PT_animation", False, True)]),     # Make a product video (task 0101)
        ("panel_6_back_to_cad", [("FRESING_PT_animation", False, True)]),       # a Back to CAD step (task 0129)
        ("panel_6_camera_path", [("FRESING_PT_animation", False, True)]),   # a Fly a path camera step (task 0087)
        ("panel_6_camera_moves", [("FRESING_PT_animation", False, True)]),  # a Ready-made move step (task 0854b)
        ("panel_6_trails", [("FRESING_PT_trails", False, True)]),       # a trail line on the trolley, built
        ("panel_7_queue", [("FRESING_PT_queue", False, True)]),
        # task 0062: the top of the tab (Workspace row opened with its family ticks, the tabs, the Make list)
        ("panel_top_workspace", [("FRESING_PT_workspace", False, True)]),
        ("panel_top_tabs", [("FRESING_PT_tabs", False, True)]),
        ("panel_top_make", [("FRESING_PT_make", False, True)]),
        # the whole side panel with every section closed: the headers show the state of each
        ("sidebar_sections", [(n, True, False) for n in ("FRESING_PT_make", "FRESING_PT_tabs",      # task 0260
                                                         "FRESING_PT_import", "FRESING_PT_structure",
                                                         "FRESING_PT_looks", "FRESING_PT_motion",
                                                         "FRESING_PT_scene", "FRESING_PT_animation",
                                                         "FRESING_PT_queue", "FRESING_PT_lifting")]),   # 0278: 8
        ("panel_3_cutaway", [("FRESING_PT_cutaway", False, True)]),     # last: its cut joint (task 0086)
    ]

    def _make_shot(name, spec):
        def show():
            sc = bpy.context.scene
            if name == "panel_2_place":                 # task 0292: the boom's subassembly, unlocked
                mod("blender.ops_place").set_lock(ob("BOOM.ASM"), False)
                select_only(ob("BOOM.ASM"))
            elif name == "panel_3_wear":
                select_only(ob("BOOM"))
                bpy.ops.fresing.condition(level="SLIGHT", machine="PANEL")
            elif name == "panel_3_looks":                 # a part clicked: its box under the groups
                mod("blender.pick").set_row("PART", create=True)
                select_only(ob("BOOM"))
                grp = ob("BOOM").get("fr_group", "")
                idx = next((i for i, g in enumerate(sc.fresing.groups) if g.name == grp), 0)
                sc.fresing.groups_index = idx
                F, MP = mod("core.material_files"), mod("blender.material_picker")    # task 0273: the short list
                for key in ("preset:paint_1003", "builtin:chrome", "builtin:steel_ground", "builtin:knurl_diamond"):
                    MP.add_to_project(sc, F.builtin(key))
            elif name == "panel_3_rule_sets":
                _rule_set_state(sc)
            elif name == "panel_3_find":                # back to Standard, as before
                _rule_set_state(sc, undo=True)
            elif name == "panel_3_faces":               # one face of the boom painted by hand, boom clicked
                s = sc.fresing
                logic, faces = mod("blender.logic"), mod("blender.faces")
                logic.ensure_group(s, "Warning red")
                s.face_group = "Warning red"
                faces.paint(ob("BOOM"), [0], "Warning red")
                logic.apply_rules(sc)
                mod("blender.pick").set_row("PART", create=True)
                select_only(ob("BOOM"))
            elif name == "panel_3_decals":              # decals on the crane, the base (type plate) clicked
                plate = add_decals()
                sc.fresing_decal.active = plate.key
                mod("blender.pick").set_row("PART", create=True)
                select_only(ob("BASE"))
            elif name == "panel_2_structure":
                mod("blender.pick").set_row("L1", create=True)
                select_only(ob("BOOM.ASM"))
            elif name in ("panel_4_motion", "panel_4_poses"):
                mod("blender.pick").set_row("L1", create=True)
                select_only(ob("BOOM.ASM"))
                if name == "panel_4_motion":            # task 0852j: the active joint's limits found from the shapes
                    j, fw = sc.fresing.joints[sc.fresing.joints_index], mod("blender.free_way")
                    fw.find(sc, j)
                    fw.apply(sc, j)
            elif name == "panel_5_scene":               # a light look picked: its button pressed
                with override():
                    bpy.ops.fresing.light_look(look="PRODUCT")
            elif name == "panel_4_coupling":            # a Ø50 mm wheel rolls along with the trolley
                joints = mod("blender.joints")
                w = ob("WHEEL")
                jw = joints.create(sc, "ROTATE", [w], w.matrix_world.translation, Vector((0, 1, 0)), name="Wheel")
                joints.set_follows(sc, jw, "Trolley", ratio=360.0 / (math.pi * 50))
                joints.set_value(joints.find(sc, "Trolley"), 0.25)
                sc.fresing.joints_index = len(sc.fresing.joints) - 1
                mod("blender.pick").set_row("L1", create=True)
                select_only(ob("BOOM.ASM"))
            elif name == "panel_6_motor":               # the cover as a winch drum: a motor, run at 12 rpm
                joints = mod("blender.joints")
                c = ob("COVER")
                centre = sum((c.matrix_world @ Vector(v) for v in c.bound_box), Vector()) / 8.0
                jm = joints.create(sc, "ROTATE", [c], centre, Vector((1, 0, 0)), name="Winch drum")
                joints.set_motor(sc, jm, True)
                a = sc.fresing.animations[0]
                b = a.blocks.add()
                b.kind, b.joint, b.start, b.duration, b.speed_rpm = "MOTOR", "Winch drum", 5.0, 5.0, 12.0
                b.easing, b.ramp = "SMOOTH", 0.5
                a.blocks_index = len(a.blocks) - 1
            elif name == "panel_3_cutaway":             # a hatched plane cut through the pedestal and the boom
                fade = mod("blender.fade")
                fade.remove_look(sc, fade.xray_parts(sc))
                mod("blender.tour").cutaway(sc)
                mod("blender.pick").set_row("L1", create=True)
                select_only(ob("PEDESTAL"))
            elif name == "panel_3_xray":                # the cover in X-ray, the cover clicked
                mod("blender.fade").apply_look(sc, [ob("COVER")])
                mod("blender.pick").set_row("PART", create=True)
                select_only(ob("COVER"))
            elif name in ("panel_6_camera_ride", "panel_6_camera_path"):     # task 0087
                a = sc.fresing.animations[0]
                b = a.blocks.add()
                b.kind, b.start, b.duration = "CAMERA", 0.0, 2.0
                if name == "panel_6_camera_ride":
                    boom = ob("BOOM")
                    b.camera_mode, b.ride_level = "RIDE", True
                    b.target_uid, b.target_name = boom["fr_uid"], "BOOM"
                else:
                    cp = mod("blender.camera_path")
                    b.camera_mode, b.path_look, b.duration, b.easing, b.ramp = "PATH", "PART", 5.0, "SMOOTH", 1.0
                    for p in cp.from_cameras(sc):
                        b.path_points.add().co = p
                    cp.show_path(sc, b)
                    trolley = ob("TROLLEY")
                    b.aim_uid, b.aim_name = trolley["fr_uid"], "TROLLEY"
                a.blocks_index = len(a.blocks) - 1
            elif name == "panel_6_camera_moves":        # task 0854b
                if not sc.fresing.animations:
                    sc.fresing.animations.add().name = "Animation"
                a = sc.fresing.animations[0]
                b = a.blocks.add()
                b.kind, b.camera_mode, b.start = "CAMERA", "CUT", 0.0
                mod("blender.camera_moves").choose(sc, a, b, "ORBIT")
                b.mv_height = "HIGH"
                a.blocks_index = len(a.blocks) - 1
            elif name == "panel_6_product_video":       # the fold open, the video made (task 0101)
                mod("blender.ui")._OPEN_FOLDS = True
                mod("blender.product_video").make(sc)
            elif name == "panel_6_back_to_cad":         # a Back to CAD step after a pose, only the boom (task 0129)
                if not sc.fresing.animations:
                    sc.fresing.animations.add().name = "Animation"
                a = sc.fresing.animations[0]
                b = a.blocks.add()
                boom = ob("BOOM.ASM")
                b.kind, b.start, b.duration, b.easing = "CAD", 4.0, 1.5, "SMOOTH"
                b.cad_whole = False
                b.target_uid, b.target_name = boom["fr_uid"], "BOOM.ASM"
                a.blocks_index = len(a.blocks) - 1
                sc.fresing.animations_index = 0
                mod("blender.ui")._OPEN_FOLDS = False
            elif name == "panel_6_sequence":            # Take apart the boom, outside in, along its +Z, trail lines
                if not sc.fresing.animations:
                    sc.fresing.animations.add().name = "Animation"
                a = sc.fresing.animations[0]
                b = a.blocks.add()
                boom = ob("BOOM.ASM")
                b.kind, b.start, b.seq_id = "SEQUENCE", 0.0, "guide"
                b.target_uid, b.target_name = boom["fr_uid"], "BOOM.ASM"
                b.seq_trails = True
                mod("blender.sequence").count(sc, b)
                a.blocks_index = len(a.blocks) - 1
            elif name in ("panel_6_fade", "panel_6_trails"):
                fade = mod("blender.fade")
                fade.remove_look(sc, fade.xray_parts(sc))
                if not sc.fresing.animations:
                    a = sc.fresing.animations.add()
                    a.name = "Animation"
                a = sc.fresing.animations[0]
                c = ob("COVER")
                if name == "panel_6_fade":
                    b = a.blocks.add()
                    b.kind, b.start, b.duration = "FADE_OUT", 1.0, 1.5
                    b.target_uid, b.target_name = c["fr_uid"], "COVER"
                    b.fade_xray = True
                    a.blocks_index = len(a.blocks) - 1
                else:
                    trails = mod("blender.trails")
                    t = trails.add(sc, ob("TROLLEY"))
                    t.animation = a.name
                    mod("blender.animation").bake(sc, a)
                    sc.frame_set(1)
            elif name == "panel_5_surroundings":        # a built-in surrounding: its settings below the choice
                sc.fresing.background = "DECK"
            elif name == "panel_5_ship":                # task 0837b: the ship's row and its fold open
                sc.fresing.background = "DECK"
                sc.fresing.env_look = "REAL"
                sc.fresing.ship.scheme = "GREEN"
                mod("blender.ui").fold_set("fr_ship", True)
            elif name == "panel_5_bg_workshop":         # task 0639c: the workshop with its crane
                sc.fresing.background = "WORKSHOP_CRANE"
            elif name == "panel_5_showroom":            # task 0643: the exhibition stand, dark, the shipped kit
                sc.fresing.env_stand_style = "DARK"
                sc.fresing.env_stand_things = True
                sc.fresing.background = "SHOWROOM"
            elif name == "panel_5_camera":              # strong blur, sharp at the trolley (picked on the model)
                cams = mod("blender.cameras")
                cam = next(c for c in cams.fr_cameras(sc) if c.name.startswith("Iso"))
                sc.camera = cam
                sc.fresing.camera_blur = "STRONG"
                trolley = ob("TROLLEY")
                cams.set_focus(cam, sc, trolley, trolley.matrix_world.translation)
            elif name == "panel_5_proposed_shots":      # task 0784: Propose three shots, the first one picked
                SP = mod("blender.shot_proposals")
                SP.forget()
                SP.propose(sc)
            elif name == "panel_5_screens":             # a screen on the crane's base top, playing the test video
                S = mod("blender.screens")
                base = ob("BASE")
                sc.frame_start, sc.frame_end = 1, 100
                body = mod("blender.welds")
                bb = [base.matrix_world @ Vector(v) for v in base.bound_box]
                zt = max(v.z for v in bb)
                cx = sum(v.x for v in bb) / 8.0
                cy = sum(v.y for v in bb) / 8.0
                face = body.face_at(base, (cx, cy, zt), (0, 0, 1))
                inv = base.matrix_world.inverted()
                it = S.add(base, face, tuple(inv @ Vector((cx, cy, zt))), (0, 0, 1), video=S.test_video())
                it.name = "Control panel"
                mod("blender.ops_screens").set_picked(it.key)
            elif name == "panel_5_props":               # two props; the person selected: its settings (task 0155)
                sur = mod("blender.surroundings")
                if not sur.props(sc):
                    person = sur.add_prop(sc, "PERSON")
                    sur.add_prop(sc, "CONTAINER")
                    person.fresing_person.pose = "POINTING"
                    for o in bpy.context.selected_objects:
                        o.select_set(False)
                    person.select_set(True)
                    bpy.context.view_layer.objects.active = person
            elif name == "panel_5_vehicles":            # a queue, and the one that stands alone selected (task 0836g; its window: ui_test_vehicles_page.py)
                got = mod("blender.ops_vehicles").set_up_test(sc)
                for o in bpy.context.selected_objects:
                    o.select_set(False)
                sc.objects[got["alone"]].select_set(True)
                bpy.context.view_layer.objects.active = sc.objects[got["alone"]]
            elif name == "panel_5_vessel_motion":       # on, a beam sea, the trolley kept still
                sc.fresing.env_detail = "DETAILED"
                sc.fresing.background = "DECK"
                v = sc.fresing.vessel
                v.heading = "BEAM"
                v.enabled = True
                mod("blender.vessel_motion").add_marks(sc, [ob("TROLLEY.ASM")], "STILL")
                sc.frame_set(60)
            elif name == "panel_5_real_sun":            # Rotterdam's harbour on 21 June 2027, 14:00 until 23:30
                sc.fresing.vessel.enabled = False
                sc.fresing.env_detail = "SIMPLE"
                sc.fresing.background = "QUAY"
                mod("blender.place_sun").set_up_example(sc)
                mod("blender.ui").fold_set("fr_real_sun_more", True)
                mod("blender.states").save_shot(sc, "Overview")      # the start scene has it too: no note
                # (the guide's picture is cropped by hand to the row and its box)
            elif name == "panel_5_weather":             # on, Grey North Sea, on the Quayside
                sc.fresing.env_detail = "DETAILED"
                sc.fresing.background = "QUAY"
                sc.fresing.weather.real_sun = False
                sc.fresing.weather.enabled = True
                mod("blender.weather").use_preset(sc, "GREY_NORTH_SEA")
                sc.camera = sc.camera or next(iter(mod("blender.cameras").fr_cameras(sc)))
                mod("blender.states").save_shot(sc, "Overview")      # the start scene has the weather: no note
            elif name == "panel_5_web3d":               # exported once: the result line and its buttons show
                # task 0106: with Surroundings on the page open, as in the project (a sea) with haze and rain
                mod("blender.ui")._OPEN_FOLDS = True
                mod("blender.workspaces").set_tick(sc, "web", True)   # task 0336: the web family is off until used
                w = sc.fresing.web3d
                sc.fresing.sea.type = "NORTH_SEA"          # task 0407: Project's | Calm | Rough and Fine waves show
                w.env_mode = "PROJECT"
                mod("blender.web3d_env").fill_from_project(sc)
                w.env_sea, w.env_haze, w.env_rain, w.env_clouds = True, True, True, "SOME"
                mod("blender.surroundings").add_prop(sc, "PERSON")      # task 0852n: the tick People and props
                w.env_people = True
                mod("blender.web3d").export(sc, os.path.join(tempfile.mkdtemp(), "Crane web 3D.glb"),
                                            surroundings=mod("blender.web3d_env").choice(sc),
                                            light="LIVE")       # task 0730: no 6 min bake, no "no one to ask" note
                w.light, w.light_quality = "SOFT", "NORMAL"        # task 0107: the Light fold with its estimate
            elif name == "panel_5_shots":               # folds closed again after the web 3D picture
                mod("blender.ui")._OPEN_FOLDS = False
            elif name == "panel_5_output":              # back to the studio for the rest
                sc.fresing.weather.enabled = False
                sc.fresing.vessel.enabled = False
                sc.frame_set(1)
                sc.fresing.background = "COLOR"
                sur = mod("blender.surroundings")
                sur.remove_props(sc)
                mod("blender.states").save_shot(sc, "Overview")      # the start scene back to the studio too
            elif name == "panel_5_from_near":
                trolley = mod("blender.surroundings").add_prop(sc, "TOOL_TROLLEY")
                for o in list(bpy.context.selected_objects):
                    o.select_set(False)
                trolley.select_set(True)
                bpy.context.view_layer.objects.active = trolley
                mod("blender.ui").fold_set("fr_close_up", True)
            elif name == "panel_5_turntable":           # (without what the picture before brought)
                mod("blender.ui").fold_set("fr_close_up", False)
                mod("blender.surroundings").remove_props(sc)
            show_only(spec)
            if name == "panel_top_tabs":                # the tab 4 pressed
                bpy.context.window_manager.fresing_tab = "4"
            wiggle()
            return 2.5

        def shoot():
            if not stable(name):
                return "wait"                           # task 0720: thumbnails / notices still changing
            shoot_sidebar(name)
            return 0.5
        show.__name__, shoot.__name__ = f"show_{name}", f"shoot_{name}"
        return show, shoot

    _only = [n.strip() for n in os.environ.get("GUIDE_ONLY", "").split(",") if n.strip()]
    for _name, _spec in SHOTS:
        if _only and _name not in _only:
            continue
        for _fn in _make_shot(_name, _spec):
            step(_fn)

elif MODE == "window":
    _QUIET = {}

    step(_start)

    step(_import)
    step(_wait_import)
    step(_frame_model)

    @step
    def w_state():
        build_state()
        sc = bpy.context.scene
        select_only()
        sc.fresing.show_joints = False
        mod("blender.joints").set_value(sc.fresing.joints[0], 0.0)
        _frame_model()
        wiggle(5)
        return 3.0

    @step
    def w_shot_overview():
        if not stable("w_overview"):                   # task 0720: the import's notice and thumbnails are gone
            return "wait"
        im = grab_screen()
        save_png(im, "app_after_import")
        # task 0241: the quiet window's top – the top bar and the 3D view's header, the side panel's tab strip cut off
        win, area, region, sb = areas()
        head = next(r for r in area.regions if r.type == "HEADER")
        top = win.height - (head.y + head.height)
        _QUIET["before"] = im
        save_png(im[:top + head.height, :area.x + area.width], "quiet_header")
        return 0.5

    @step
    def w_splash():
        win, area, region, sb = areas()
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=area.x + area.width // 2, y=area.y + area.height // 2)
        with override():
            bpy.ops.wm.splash("INVOKE_DEFAULT")
        return 2.0

    @step
    def w_shot_splash():
        import numpy as np
        im = grab_screen()
        diff = np.abs(im.astype(int) - _QUIET["before"].astype(int)).max(axis=2) > 12
        h = im.shape[0]
        diff[:h // 10] = False                        # the header redrawn under the mouse
        rows, cols = np.nonzero(diff.any(axis=1))[0], np.nonzero(diff.any(axis=0))[0]
        if len(rows) and len(cols):
            save_png(im[rows[0]:rows[-1] + 1, cols[0]:cols[-1] + 1], "quiet_splash")
        else:
            log("no splash found on the screen")
        win, area, region, sb = areas()
        win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)
        win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
        return 1.0

    @step
    def w_right_click():
        """Task 0253: a right-click on the boom opens the short Fresing menu (view_right_click.png)."""
        from bpy_extras import view3d_utils
        from mathutils import Vector
        win, area, region, sb = areas()
        select_only()
        _QUIET["before_rc"] = grab_screen()
        b = ob("BOOM")
        box = [b.matrix_world @ Vector(c) for c in b.bound_box]
        co = view3d_utils.location_3d_to_region_2d(region, region.data, sum(box, Vector()) / 8)
        x, y = int(region.x + co.x), int(region.y + co.y)
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
        win.event_simulate(type="RIGHTMOUSE", value="PRESS", x=x, y=y)
        win.event_simulate(type="RIGHTMOUSE", value="RELEASE", x=x, y=y)
        return 0.6                                    # before a tooltip shows

    @step
    def w_shot_right_click():
        import numpy as np
        im = grab_screen()
        diff = np.abs(im.astype(int) - _QUIET["before_rc"].astype(int)).max(axis=2) > 40
        h, w = im.shape[:2]
        win, area, region, sb = areas()
        keep = np.zeros_like(diff)                    # only the 3D view itself (the left panel and timeline redraw)
        top = win.height - (region.y + region.height)
        keep[top + 90:top + region.height - 20, region.x + 20:region.x + region.width - 20] = True
        diff &= keep
        rows, cols = np.nonzero(diff.any(axis=1))[0], np.nonzero(diff.any(axis=0))[0]
        if len(rows) and len(cols):                   # the menu and the selected boom, with some of the view round it
            pad = 40
            save_png(im[max(0, rows[0] - pad):min(h, rows[-1] + pad), max(0, cols[0] - pad):min(w, cols[-1] + pad)],
                     "view_right_click")
        else:
            log("no right-click menu found on the screen")
        win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)
        win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
        return 1.0

    @step
    def w_find_in():
        """Task 0658: right-click on the boom, then its Find in sub-menu on its own (view_find_in.png)."""
        from bpy_extras import view3d_utils
        from mathutils import Vector
        win, area, region, sb = areas()
        _QUIET["before_fi"] = grab_screen()
        b = ob("BOOM")
        box = [b.matrix_world @ Vector(c) for c in b.bound_box]
        co = view3d_utils.location_3d_to_region_2d(region, region.data, sum(box, Vector()) / 8)
        x, y = int(region.x + co.x), int(region.y + co.y)
        _QUIET["fi_xy"] = (x, y)
        cm = mod("blender.context_menu")
        cm.OPENED[0] += 1
        with override():
            cm.pick(bpy.context, (b, None, b.matrix_world.translation, None))   # as a right-click on the boom
        return 0.3

    @step
    def w_find_in_menu():
        win, area, region, sb = areas()
        x, y = _QUIET["fi_xy"]
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
        with override():
            bpy.ops.wm.call_menu(name="FRESING_MT_find_in")
        return 0.3                                    # before a tooltip shows

    @step
    def w_shot_find_in():
        import numpy as np
        im = grab_screen()
        diff = np.abs(im.astype(int) - _QUIET["before_fi"].astype(int)).max(axis=2) > 40
        h, w = im.shape[:2]
        win, area, region, sb = areas()
        keep = np.zeros_like(diff)
        top = win.height - (region.y + region.height)
        keep[top + 90:top + region.height - 20, region.x + 20:region.x + region.width - 20] = True
        diff &= keep
        rows, cols = np.nonzero(diff.any(axis=1))[0], np.nonzero(diff.any(axis=0))[0]
        if len(rows) and len(cols):
            pad = 30
            save_png(im[max(0, rows[0] - pad):min(h, rows[-1] + pad), max(0, cols[0] - pad):min(w, cols[-1] + pad)],
                     "view_find_in")
        else:
            log("no Find in menu found on the screen")
        win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)
        win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
        return 1.0

    @step
    def w_joints():
        sc = bpy.context.scene
        sc.fresing.show_joints = True
        mod("blender.joints").set_value(sc.fresing.joints[0], math.radians(20))
        select_only(ob("BOOM.ASM"))
        wiggle(5)
        return 2.0

    @step
    def w_shot_joints():
        win, area, region, sb = areas()
        im = crop_region(grab_screen(), region, win.height)
        h, w = im.shape[:2]
        save_png(im[int(h * 0.15):int(h * 0.72), int(w * 0.28):int(w * 0.76)], "view_joints")   # the model
        return 0.5

    step(w_help_menu)
    step(w_shot_help)

elif MODE == "menus":
    # task 0728: the quiet window's File / Render / Window / Help menus side by side (quiet_menus.png) and the Workspace
    # list with two stars (workspace_stars.png). As "window", no model.
    _M = {}

    step(_start)

    def _crop_new(name, before, seed, width=None, gap=4):
        """The popup round the pixel ``seed`` (x, y from the top): the run of changed pixels along its row and column."""
        import numpy as np
        im = grab_screen()
        diff = np.abs(im.astype(int) - before.astype(int)).max(axis=2) > 12

        def run(line, at, gap=4):
            lo = hi = at
            miss = 0
            i = at
            while i > 0 and miss <= gap:
                i -= 1
                miss = 0 if line[i] else miss + 1
                lo = i if line[i] else lo
            miss = 0
            i = at
            while i < len(line) - 1 and miss <= gap:
                i += 1
                miss = 0 if line[i] else miss + 1
                hi = i if line[i] else hi
            return lo, hi
        sx, sy = seed
        x0, x1 = run(diff[sy], sx)
        y0, y1 = run(diff[:, sx], sy, gap)
        if width:
            x1 = x0 + width
        if x1 - x0 < 40 or y1 - y0 < 40:
            log("no menu found", name, (x0, x1, y0, y1))
            return None
        return im[max(0, y0 - 4):y1 + 5, max(0, x0 - 4):x1 + 5]

    def _open_top(label_x):
        win = bpy.context.window_manager.windows[0]
        scale = bpy.context.preferences.view.ui_scale
        x, y = int(label_x * scale), win.height - int(13 * scale)
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
        win.event_simulate(type="LEFTMOUSE", value="PRESS", x=x, y=y)
        win.event_simulate(type="LEFTMOUSE", value="RELEASE", x=x, y=y)

    def _close():
        win = bpy.context.window_manager.windows[0]
        win.event_simulate(type="ESC", value="PRESS", x=700, y=500)
        win.event_simulate(type="ESC", value="RELEASE", x=700, y=500)

    def _menu_steps(key, label_x):
        label_x = label_x
        def go():
            _M["before"] = grab_screen()
            _open_top(label_x)
            return 2.0

        def shot():
            _M[key] = _crop_new(key, _M["before"], (int(label_x * bpy.context.preferences.view.ui_scale) + 8, 60))
            _close()
            return 1.0
        go.__name__, shot.__name__ = f"m_go_{key}", f"m_shot_{key}"
        step(go)
        step(shot)

    for _k, _x in (("file", 41), ("render", 125), ("window", 182), ("help", 235)):
        _menu_steps(_k, _x)

    @step
    def m_join():
        import numpy as np
        parts = [_M[k] for k in ("file", "render", "window", "help") if _M.get(k) is not None]
        hmax = max(p.shape[0] for p in parts)
        pad = np.full((hmax, 8, 3), 36, dtype=np.uint8)
        row = []
        for p_ in parts:
            full = np.full((hmax, p_.shape[1], 3), 36, dtype=np.uint8)
            full[:p_.shape[0]] = p_[:, :, :3]
            row += [full, pad]
        save_png(np.hstack(row[:-1]), "quiet_menus")
        return 0.3

    @step
    def m_stars():
        ws = mod("blender.workspaces")
        ws._set_stars(["Reviewer", "Sales"])
        win, area, region, sb = areas()
        _M["before"] = grab_screen()
        left = next((r for r in area.regions if r.type == "TOOLS"), sb)
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=left.x + 80, y=left.y + left.height - 60)
        with override():
            bpy.ops.wm.call_menu(name="FRESING_MT_workspaces")
        return 0.6                                    # before a tooltip shows

    @step
    def m_shot_stars():
        im = _crop_new("stars", _M["before"], (60, 300), width=335, gap=30)
        if im is not None:
            save_png(im, "workspace_stars")
        _close()
        mod("blender.workspaces")._set_stars([])
        return 0.5

elif MODE == "hover":
    # the hover highlight (task 0088): Add rotate joint, the mouse on the pedestal's bore (the boom and its pin
    # hidden), the bore lit up with its axis line

    step(_start)
    step(_import)
    step(_wait_import)

    @step
    def h_view():
        sc = bpy.context.scene
        for o in [ob("BOOM.ASM")] + list(ob("BOOM.ASM").children_recursive):
            o.hide_set(True)
        select_only(ob("PEDESTAL"))
        with override():
            bpy.ops.view3d.view_selected()
        win, area, region, sb = areas()
        region.data.view_distance *= 1.6
        select_only()
        sc.fresing.show_joints = False
        return 1.5

    _HOVER_SPOT = []

    @step
    def h_pick():
        from bpy_extras import view3d_utils
        win, area, region, sb = areas()
        with override():
            res = bpy.ops.fresing.joint_pick_axis("INVOKE_DEFAULT", mode="NEW", kind="ROTATE",
                                                  movers=ob("BOOM.ASM").name)
        log("pick", res)
        # a spot on the far wall of the front cheek's bore (axis x 0.5, z 2.4, along Y, Ø100.4; task 0259)
        y0 = 1.145                    # the front cheek's outer face
        view = region.data.view_rotation @ Vector((0, 0, -1))
        r = Vector((view.x, 0, view.z)).normalized()
        best = None
        for dy in (0.02, 0.04, 0.06):
            p = Vector((0.5, y0 + dy, 2.4)) + r * 0.0495
            co = view3d_utils.location_3d_to_region_2d(region, region.data, p)
            if co is None:
                continue
            x, y = int(region.x + co.x), int(region.y + co.y)
            o = view3d_utils.region_2d_to_origin_3d(region, region.data, (x - region.x, y - region.y))
            d = view3d_utils.region_2d_to_vector_3d(region, region.data, (x - region.x, y - region.y))
            h = mod("blender.hover").look(bpy.context.scene, bpy.context.evaluated_depsgraph_get(), o, d)
            log("try", dy, h.kind, h.text)
            if h.kind == "hole":
                best = (x, y)
                break
        if best is None:
            w = ob("WHEEL")
            best = tuple(int(v) for v in to_window_xy(region, w.matrix_world.translation + Vector((0, 0, 0.12))))
        _HOVER_SPOT[:] = [best]
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=best[0], y=best[1])
        return 1.5

    def to_window_xy(region, pt):
        from bpy_extras import view3d_utils
        co = view3d_utils.location_3d_to_region_2d(region, region.data, pt)
        return region.x + co.x, region.y + co.y

    @step
    def h_shot():
        win, area, region, sb = areas()
        log("hover", mod("blender.hover").current())
        im = grab_screen()
        x, y = _HOVER_SPOT[0]
        hgt, wid = im.shape[:2]
        top = hgt - y                                   # screen rows from the top
        y0, y1 = max(0, top - 190), min(hgt, top + 210)
        x0, x1 = max(0, x - 330), min(wid, x + 470)
        save_png(im[y0:y1, x0:x1], "view_hover")
        # a flat face too (the top of the front lug): only for checking, not in the guide
        ped = ob("PEDESTAL")
        bb = [ped.matrix_world @ Vector(c) for c in ped.bound_box]
        top_pt = Vector((0.5, min(c.y for c in bb) + 0.05, max(c.z for c in bb)))
        fx, fy = (int(v) for v in to_window_xy(region, top_pt))
        _HOVER_SPOT.append((fx, fy))
        win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=fx, y=fy)
        return 1.0

    @step
    def h_shot_flat():
        win, area, region, sb = areas()
        log("hover flat", mod("blender.hover").current())
        im = grab_screen()
        x, y = _HOVER_SPOT[1]
        top = im.shape[0] - y
        path = os.path.join(SCRATCH, "hover_flat.png")
        sub = im[max(0, top - 200):top + 200, max(0, x - 330):x + 470]
        subprocess.run(["convert", "-size", f"{sub.shape[1]}x{sub.shape[0]}", "-depth", "8", "rgb:-", path],
                       input=sub.tobytes(), check=True)
        log("saved (not for the guide)", path)
        win.event_simulate(type="ESC", value="PRESS", x=x, y=y)
        win.event_simulate(type="ESC", value="RELEASE", x=x, y=y)
        return 0.5

elif MODE == "update":

    step(_start)

    def _update_state(kind):
        upd = mod("blender.updates")
        upd.INSTALLED = "0.2.15"                   # the picture shows a plausible pair of versions
        upd._check.clear()
        upd._status.clear()
        if kind == "available":
            upd._check.update(state="available", version="0.2.16", date="12 Nov 2026", size=48_700_000,
                              release_page=mod("core.updates").RELEASES_PAGE, changes=[])
        else:
            upd._check.update(state="none", version="0.2.16")
            upd._status.update(ok=True, message="Updated to 0.2.16.", **{"from": "0.2.15"}, to="0.2.16", changes=[
                {"version": "0.2.16", "title": "an example", "text": "- What changed in this version, in plain "
                                                                     "words, as in the changelog."}])

    @step
    def u_available():
        _update_state("available")
        show_only([("FRESING_PT_update", False, True)])
        wiggle()
        return 2.5

    @step
    def u_shot_available():
        shoot_sidebar("panel_update")
        return 0.5

    @step
    def u_done():
        _update_state("done")
        show_only([("FRESING_PT_update", False, True)])
        wiggle()
        return 2.5

    @step
    def u_shot_done():
        shoot_sidebar("panel_update_done")
        return 0.5

    @step
    def u_menu_scale():
        restore_panels()
        mod("blender.updates")._status.clear()
        bpy.context.preferences.view.ui_scale = 1.0        # as the help_menu picture of the "window" run
        redraw_all()
        return 2.0

    step(w_help_menu)
    step(w_shot_help)

elif MODE in ("cable_lift_panel", "moving_water_panel", "vehicle_presets_panel", "waycover", "air", "labels", "coolant", "flex_panels", "flex_chains_panel", "cables_panel",
              "spools_panel", "tracks_panel", "sea_panel", "vessel_work_panel", "welds_panel", "weld_cad_panel",
              "second_end_panel", "drive_panel", "trains_panel", "trailer_panel", "crane_panel", "vehicle_panel", "vehicle_cab_panel", "transporter_panel", "supports_panel", "big_ships_panel", "float_panel", "parts_panel", "soil_panel", "jets_panel",
              "wading_panel", "ground_cut_panel", "run_panel"):
    # task 0044: panels that had no picture yet. Each run uses its own generic test model.
    #   waycover: Way covers panel with two covers + the covers in the view (test_waycover_c.step, task 0035)
    #   air:      CNC machine with Air blast open, and the G-code step with "Blow the part clean" (test_gantry.step)
    #   labels:   Labels, Pictures, Music, Brand kit and Watermark (6 Animation; test crane)
    #   coolant:  CNC machine > Coolant (task 0042) and the G-code step with its coolant line (test_gantry.step)
    # Same command as "panels" (xvfb 1500x7000), with GUIDE_SHOTS=waycover / air / labels.
    MILL = os.path.join(DATA, "test_gantry.step")
    WCOVER = os.path.join(DATA, "test_waycover_c.step")
    mod_name = {"waycover": WCOVER, "air": MILL, "labels": CRANE, "coolant": MILL,
                "flex_panels": os.path.join(DATA, "test_flex_hoses_a.step"),
                "flex_chains_panel": os.path.join(DATA, "test_flex_chains_a.step"),
                "moving_water_panel": CRANE,
                "cables_panel": os.path.join(DATA, "test_paths_a.step"),
                "cable_lift_panel": os.path.join(DATA, "test_ground_cables.step"),
                "spools_panel": os.path.join(DATA, "test_spool.step"),
                "welds_panel": os.path.join(DATA, "test_weldment.step"),
                "weld_cad_panel": os.path.join(DATA, "test_weldment_cad_inventor.step"),
                "soil_panel": os.path.join(DATA, "test_soil.step"),
                "tracks_panel": os.path.join(DATA, "test_tracks.step"),
                "sea_panel": os.path.join(DATA, "test_sea.step"),
                "second_end_panel": os.path.join(DATA, "test_lay.step"), "drive_panel": CRANE, "trains_panel": CRANE, "trailer_panel": CRANE, "crane_panel": CRANE, "parts_panel": CRANE,
                "vehicle_panel": os.path.join(DATA, "test_truck.step"), "transporter_panel": CRANE, "supports_panel": CRANE, "big_ships_panel": CRANE,
                "vehicle_cab_panel": os.path.join(DATA, "test_truck.step"),
                "vehicle_presets_panel": os.path.join(DATA, "test_truck.step"),
                "wading_panel": os.path.join(DATA, "test_sea_box.step"),
                "run_panel": os.path.join(DATA, "test_run_box.step"),
                "ground_cut_panel": os.path.join(DATA, "test_ground_cut.step"),
                "float_panel": os.path.join(DATA, "test_float.step"),
                "jets_panel": os.path.join(DATA, "test_jets.step"),
                "vessel_work_panel": os.path.join(DATA, "test_thrusters.step")}[MODE]

    step(_start)
    step(lambda: _import(os.path.join(DATA, "test_ground_cables.step") if GROUND_CABLES else mod_name))
    step(_wait_import)

    def _grab(name, spec, extra=None):
        def show():
            if extra:
                extra()
            show_only(spec)
            wiggle()
            return 2.5

        def shoot():
            if not stable(name):
                return "wait"                           # task 0720: thumbnails / notices still changing
            shoot_sidebar(name)
            return 0.5
        show.__name__, shoot.__name__ = f"show_{name}", f"shoot_{name}"
        step(show)
        step(shoot)

    def _named(n):
        return next(o for o in bpy.data.objects if o.get("fr_name") == n)

    if MODE == "waycover":
        def _wc_setup():
            sc = bpy.context.scene
            with override():
                mod("blender.waycover").set_up_test_model(sc, carriage=True)   # 'X left' + 'X right', carriage sections
            sc.fresing.waycovers_index = 0
            select_only()
            mod("blender.joints").set_value(sc.fresing.joints.get("X axis"), 0.6)
            bpy.context.view_layer.update()
        step(lambda: (_wc_setup(), 1.0)[1])
        _grab("panel_4_waycover", [("FRESING_PT_waycover", False, True)])

        def _view():
            areas()[1].spaces.active.overlay.show_overlays = False       # like the app's own view: no grid, axes, cursor
            _frame_model()
            wiggle(5)
            return 2.0
        step(_view)

        def _view_shot():
            win, area, region, sb = areas()
            im = crop_region(grab_screen(), region, win.height)
            h, w = im.shape[:2]
            save_png(im[int(h * 0.463):int(h * 0.545), int(w * 0.2):int(w * 0.8)], "view_waycover")   # the model
            return 0.5
        step(_view_shot)

    elif MODE in ("flex_panels", "flex_chains_panel"):
        # task 0058: 4 Motion > Hoses and drag chains: empty, with the four hoses (the first one chosen), a chain chosen
        def _flex_empty():
            select_only()
            return 1.0
        def _flex_setup():
            sc = bpy.context.scene
            fx = mod("blender.flex")
            with override():
                if MODE == "flex_panels":
                    fx.set_up_test_hoses(sc)
                    sc.fresing.flex[0].hose_kind = "HYDRAULIC"         # task 0243: Kind · Colour · Size shown
                    sc.fresing.flex[0].id_band = "RED"                 # task 0376: the ID band row
                else:
                    fx.set_up_test_chains(sc)
            sc.fresing.flex_index = 0
            select_only()
            mod("blender.ui")._OPEN_FOLDS = True
            return 1.0
        if MODE == "flex_panels":
            step(_flex_empty)
            _grab("panel_4_flex_empty", [("FRESING_PT_flex", False, True)])
        step(_flex_setup)
        _grab("panel_4_flex" if MODE == "flex_panels" else "panel_4_flex_chain", [("FRESING_PT_flex", False, True)])

    elif GROUND_CABLES:
        # task 0870b: 4 Motion > Cables and paths, the fold "From / into the ground" with five cables in one guide
        def _ground_setup():
            sc = bpy.context.scene
            with override():
                mod("blender.ground_cable_example").set_up_test(sc, mod("blender.build").model_roots(sc)[0])
            sc.fresing.cables_index = 0
            sc.fresing.last_message = ""
            select_only()
            mod("blender.ui")._OPEN_FOLDS = True
            return 1.0
        step(_ground_setup)
        _grab("panel_ground_cables", [("FRESING_PT_cables", False, True)])

    elif MODE == "cables_panel":
        # task 0078: 4 Motion > Cables and paths with the test model's wire rope, sheave 2 chosen in "What it touches"
        def _cables_setup():
            sc = bpy.context.scene
            with override():
                mod("blender.paths").set_up_test_model(sc, winch=True)  # task 0263: it starts on the winch
                sc.fresing.cables[0].cable_kind = "ROPE"               # task 0243: Kind · Colour · Size shown
                sc.fresing.cables[0].size = "R16"                      # (sheaves of Ø360: D >= 20 d)
            sc.fresing.cables_index = 0
            sc.fresing.cables[0].contacts_index = 1                    # SHEAVE 2
            select_only()
            return 1.0
        step(_cables_setup)
        _grab("panel_cables", [("FRESING_PT_cables", False, True)])

    elif MODE == "cable_lift_panel":
        # task 0870d: 6 Animation, the box of the step "Lift a cable over" with three cables
        def _lift_setup():
            sc, EX = bpy.context.scene, mod("blender.cable_lift_example")
            with override():
                rack, crane = EX.place(bpy.context)
                got = EX.set_up_test(sc, mod("blender.build").model_roots(sc)[0], rack, crane)
            got["animation"].blocks_index = 0
            sc.fresing.last_message = ""
            select_only()
            return 1.0
        step(_lift_setup)
        _grab("panel_cable_lift", [("FRESING_PT_animation", False, True)])

    elif MODE == "sea_panel":
        # task 0081: 4 Motion > Cables and paths, the sea cable chosen, the fold "Into the sea" open, the CPS set chosen
        def _sea_setup():
            sc = bpy.context.scene
            with override():
                mod("blender.paths_sea").set_up_test_model(sc)
            sc.fresing.cables_index = 0
            select_only()
            mod("blender.ui")._OPEN_FOLDS = True
            return 1.0
        step(_sea_setup)
        _grab("panel_cable_sea", [("FRESING_PT_cables", False, True)])

    elif MODE == "second_end_panel":
        # task 0532g: the quadrant chosen in the list, the end held on it, in the pose it is held in
        def _second_setup():
            sc = bpy.context.scene
            with override():
                L = mod("blender.lessons.second_end")
                L.arrange(sc)
                mod("blender.second_end").comes_off(sc, L.cable(sc), L.OFF_AT)
                L.pose(sc, {n: 0.0 for n, _k, _a in L.JOINTS})
                mod("blender.second_end").add_later(sc, L.cable(sc), *L.click(sc))
                mod("blender.states").apply_pose(sc, L.POSE)
                bpy.context.view_layer.update()
                q = L.quadrant_index(sc)
                mod("blender.second_end").hold(sc, L.cable(sc), q)
                L.cable(sc).contacts_index = q
            sc.fresing.last_message = ""
            select_only()
            return 1.0
        step(_second_setup)
        _grab("panel_second_end", [("FRESING_PT_cables", False, True)])
        if os.environ.get("GUIDE_BOTH"):                    # (a check only: the row before anything is typed)
            _grab("panel_second_end_none", [("FRESING_PT_cables", False, True)],
                  lambda: mod("blender.second_end").forget(bpy.context.scene, bpy.context.scene.fresing.cables[0]))

    elif MODE == "moving_water_panel":
        # task 0862b: 5 Scene & Render > Moving water, the pile picked, some of the film worked out, More open
        def _water_setup():
            sc = bpy.context.scene
            mw, bench = mod("blender.moving_water"), mod("blender.moving_water_bench")
            with override():
                d = bench.set_up(sc)
                mod("blender.animation").bake(sc, d["anim"])
            sc.fresing.last_message = ""
            select_only()
            d["pile"].select_set(True)
            bpy.context.view_layer.objects.active = d["pile"]
            globals()["_MW"] = mw
            return 1.0

        def _water_some():
            sc = bpy.context.scene
            if _MW.frames(sc)[0] < 72:
                return "wait"
            _MW.runtime(sc).paused = True
            return 0.5
        step(_water_setup)
        step(_water_some)
        _grab("panel_5_moving_water", [("FRESING_PT_moving_water", False, True)])

    elif MODE == "vessel_work_panel":
        # task 0154: 5 Scene & Render > Vessel at work on the thrusters test model, Sideways, Thrusters open
        def _vw_setup():
            sc = bpy.context.scene
            with override():
                mod("blender.vessel_work").set_up_test_model(sc)
            mod("blender.ui")._OPEN_FOLDS = True
            v = sc.fresing.vessel_work
            v.mode, v.side, v.thrust = "DP", "STBD", 0.6
            v.thrusters_index = 0
            sc.fresing.last_message = ""
            select_only()
            return 1.0
        step(_vw_setup)
        _grab("panel_5_vessel_work", [("FRESING_PT_vessel_work", False, True)])

        def _vw_ahead():                       # task 0838b: Ahead with its Speed and Trail
            sc = bpy.context.scene
            with override():
                sc.fresing.vessel_work.mode = "AHEAD"
                sc.fresing.weather.vessel_speed = 10.0
            mod("blender.ui")._OPEN_FOLDS = False
            sc.fresing.last_message = ""
            return 1.0
        step(_vw_ahead)
        _grab("panel_5_vessel_trail", [("FRESING_PT_vessel_work", False, True)])

    elif MODE == "float_panel":
        # task 0840b: 5 Scene & Render > Let it float on its example, the crate that is let go picked
        def _float_setup():
            sc = bpy.context.scene
            with override():
                mod("blender.workspaces").use_all(sc)
                mod("blender.float_example").set_up(sc)
            sc.fresing.floating.index = 3
            sc.fresing.last_message = ""
            select_only()
            return 1.0
        step(_float_setup)
        _grab("panel_5_let_it_float", [("FRESING_PT_floaters", False, True)])

    elif MODE == "jets_panel":
        # task 0898c: 5 Scene & Render > Sprays water on its example, the monitor picked and open
        def _jets_setup():
            sc = bpy.context.scene
            with override():
                mod("blender.workspaces").use_all(sc)
                mod("blender.jets_example").set_up(sc)
                sc.fresing.jets.index = 0
                sc.fresing.jets.items[0].on, sc.fresing.jets.items[0].rise = True, 25.0
            sc.fresing.last_message = ""
            select_only()
            return 1.5
        step(_jets_setup)
        _grab("panel_5_sprays_water", [("FRESING_PT_jets", False, True)])

    elif MODE == "spools_panel":
        # task 0080: 4 Motion > Drums and carousels on the spooling test model, the drum chosen, More open
        def _spools_setup():
            sc = bpy.context.scene
            with override():
                mod("blender.spool").set_up_test_model(sc)
            mod("blender.ui")._OPEN_FOLDS = True
            sc.fresing.spools_index = 0
            sc.fresing.last_message = ""
            select_only()
            return 1.0
        step(_spools_setup)
        _grab("panel_spools", [("FRESING_PT_spools", False, True)])

    elif MODE == "welds_panel":
        # task 0319: 3 Looks > Welds on the test weldment, every joint welded, the stainless weld round the post chosen
        def _welds_setup():
            sc = bpy.context.scene
            mod("blender.workspaces").use_all(sc)    # task 0368: the project's workspace hid the panel (empty picture)
            with override():
                keys = mod("blender.welds").set_up_test_model(sc)
            st = sc.fresing_welds
            st.index = 3
            st.symbols = True                        # task 0320: the symbols' switch shown on
            mod("blender.ui")._OPEN_FOLDS = True
            sc.fresing.last_message = ""
            select_only()
            return 1.0
        step(_welds_setup)
        _grab("panel_3_welds", [("FRESING_PT_welds", False, True)])

    elif MODE == "weld_cad_panel":
        # task 0323: 3 Looks > Welds after importing the Inventor-like CAD-weld frame: its six welds from the CAD file,
        # the unequal-leg weld at the stiffener chosen, the fold "From the CAD file" open
        def _weld_cad_setup():
            sc = bpy.context.scene
            mod("blender.workspaces").use_all(sc)    # task 0368: the project's workspace hid the panel (empty picture)
            st = sc.fresing_welds
            st.index = next(i for i, it in enumerate(st.items) if "STIFFENER" in it.name)
            mod("blender.ui")._OPEN_FOLDS = True
            sc.fresing.last_message = ""
            select_only()
            return 1.0
        step(_weld_cad_setup)
        _grab("panel_3_welds_cad", [("FRESING_PT_welds", False, True)])

    elif MODE == "parts_panel":
        # task 0859b: 2 Structure > Parts library with the beam selected, its sizes open; the beam's arrow being pulled in the view
        def _parts_setup():
            from mathutils import Vector
            sc = bpy.context.scene
            with override():
                beam = mod("blender.parts_example").set_up_test(sc)["beam"]
                mod("blender.ops_parts").select(bpy.context, beam)
            mod("blender.ui").FOLDS["fr_part_sizes"] = True
            sc.fresing.last_message = ""
            r3 = areas()[2].data
            r3.view_perspective = "PERSP"
            r3.view_location = (1.7, -0.1, 0.9)
            r3.view_rotation = Vector((-0.25, 0.9, -0.35)).to_track_quat("-Z", "Y")
            r3.view_distance = 5.0
            return 1.0

        def _parts_view():
            win, area, region, _sb = areas()
            A = mod("blender.parts_arrows")
            root = mod("blender.ops_parts").selected(bpy.context)
            if A.STATE["hold"] is None:
                x = next(a for a in A.seen(root, region, region.data) if a.arrow.key == "length")
                h = A.Hold(area, root, x, x.b)
                at = x.b + h.dir * 55
                h.to(at)
                A.STATE.update(hold=h, mouse=(float(at[0]), float(at[1])))
                area.tag_redraw()
                return 1.0
            return 0.2

        def _parts_shot():
            win, area, region, _sb = areas()
            im = crop_region(grab_screen(), region, win.height)
            h, w = im.shape[:2]
            save_png(im[int(h * 0.12):int(h * 0.80), int(w * 0.08):int(w * 0.98)], "view_parts")
            mod("blender.parts_arrows").STATE.update(hold=None)
            return 0.5
        step(_parts_setup)
        _grab("panel_parts", [("FRESING_PT_parts", False, True)])
        step(_parts_view)
        step(_parts_shot)

    elif MODE == "drive_panel":
        # task 0846c: 4 Motion > Drive along a path, the trolley's path with its speed dot picked
        def _drive_setup():
            sc = bpy.context.scene
            dr = mod("blender.drive")
            with override():
                item, _a, _b = dr.set_up_test(sc)
            i = next(i for i, p in enumerate(dr.read(item).pieces) if p.speed_keys is not None)
            dr.pick(item, ("speed", i, 0))
            mod("blender.drive_live").two_takes(sc, item)        # task 0846d: two takes in the list
            i = next(i for i, p in enumerate(dr.read(item).pieces) if len(p.points))
            dr.pick(item, ("point", i, 1))
            sc.fresing.last_message = ""
            select_only()
            return 1.0
        step(_drive_setup)
        _grab("panel_drive", [("FRESING_PT_drive", False, True)])

    elif MODE == "trains_panel":
        # task 0905e2: Trains on tracks in 4 Motion > Drive along a path, a goods train with its trip, a stop picked
        def _trains_setup():
            sc = bpy.context.scene
            tr = mod("blender.rail_drive")
            with override():
                item, _a, _b = tr.set_up_test(sc, away=-60.0)
            tr.pick(sc, item, 0)
            sc.fresing.train_wagons = 3
            mod("blender.ui").fold_set("trains", True)
            sc.fresing.last_message = ""
            select_only()
            return 1.0
        step(_trains_setup)
        _grab("panel_trains", [("FRESING_PT_drive", False, True)])

    elif MODE == "wading_panel":
        # task 0874: the fold "In the sea" under a drive whose way ends in the water
        def _wading_setup():
            sc = bpy.context.scene
            with override():
                got = mod("blender.wading_example").set_up(sc, seconds=8.0, before=-0.2, digs=False, water=False)
            mod("blender.wading_machine").deep(sc, got["drive"])
            sc.fresing.last_message = ""
            select_only()
            return 6.0
        step(_wading_setup)
        _grab("panel_wading", [("FRESING_PT_drive", False, True)])

    elif MODE == "run_panel":
        # task 0879b: 4 Motion > Cable run on the invented machine, the whole line
        def _run_setup():
            sc = bpy.context.scene
            with override():
                mod("blender.cable_run_example").set_up(sc)
            mod("blender.cable_run").worked(sc)
            sc.fresing.last_message = ""
            select_only()
            return 6.0
        step(_run_setup)
        _grab("panel_cable_run", [("FRESING_PT_cable_run", False, True)])

    elif MODE == "trailer_panel":
        # task 0884c: a truck with a heavy trailer on its path, its rear steered by hand, the room it needs
        def _trailer_setup():
            sc, VC, T = bpy.context.scene, mod("blender.vehicle_combos"), mod("blender.tour_sets.trailers")
            with override():
                for r in list(mod("blender.build").model_roots(sc)):
                    r.location = (0.0, 60.0, 0.0)
                truck = T._vehicle(sc, "truck", (0.0, 0.0), body="tractor")
                trailer = T._vehicle(sc, "semi_heavy", (-20.0, 0.0), design="semi_heavy_flat")
                c = VC.couple(sc, truck, trailer)
                dr = mod("blender.drive")
                item = dr.add(sc, truck, T.way(), 0.0)
                dr.add_step(sc, item)
                VC.set_hand(sc, item, c, [[2.0, 0.0, 0.0], [6.0, 12.0, 0.0], [9.0, 0.0, 0.0]])
                VC.POINT[c.name] = 1
                truck.name, trailer.name, item.name = "Truck", "Heavy trailer", "To the site"
                mod("blender.combo_room").make(sc, item)
                mod("blender.ui").fold_set("combo", True)
                sc.fresing.last_message = ""
                select_only()
            return 1.0
        step(_trailer_setup)
        _grab("panel_trailer", [("FRESING_PT_drive", False, True)])

    elif MODE == "crane_panel":
        # task 0897b: 4 Motion > Truck crane, a truck that takes three pallets over a wall
        def _crane_setup():
            sc, T = bpy.context.scene, mod("blender.tour_sets.truck_crane")
            with override():
                for r in list(mod("blender.build").model_roots(sc)):
                    r.location = (0.0, -60.0, 0.0)
                a = T.large(sc)
                truck = sc.objects[a.blocks[0].crane_truck]
                sc.fresing.last_message = ""
                select_only(truck)
            return 1.0
        step(_crane_setup)
        _grab("panel_truck_crane", [("FRESING_PT_truck_crane", False, True)])

    elif MODE == "soil_panel":
        # task 0861b: 4 Motion > Live ground on the invented trencher, its film worked out, the share clicked
        def _soil_setup():
            sc = bpy.context.scene
            X = mod("blender.soil_example")
            with override():
                X.set_up_test(sc)
                sc.fresing.soil.kind, sc.fresing.soil.hard_on = "WET", True
                mod("blender.animation").bake(sc, sc.fresing.animations[0])
                mod("blender.soil").prepare(sc)
                sc.fresing.last_message = ""
                share = X.named(sc, "SHARE")
                for ob in sc.objects:
                    ob.select_set(ob == share)
                bpy.context.view_layer.objects.active = share
                sc.fresing.soil.parts_index = 0
            return 2.0
        step(_soil_setup)
        _grab("panel_soil", [("FRESING_PT_soil", False, True)])

    elif MODE == "ground_cut_panel":
        # task 0869b: 4 Motion > Look into the ground on the invented cable trencher: the pictures to pick from
        def _ground_cut_setup():
            sc = bpy.context.scene
            with override():
                X = mod("blender.ground_cut_example")
                X.set_up_test(sc)
                mod("blender.animation").bake(sc, sc.fresing.animations[0])
                sc.frame_set(sc.frame_end)
                mod("blender.ground_cut_styles").use_ground(sc, "SAND_CLAY")
                sc.fresing.last_message = ""
                select_only()
            return 2.0
        step(_ground_cut_setup)
        _grab("panel_ground_cut", [("FRESING_PT_ground_cut", False, True)])

        def _ground_cut_folds():
            for key in ("fr_layers_ground_cut", "fr_marks_ground_cut"):
                mod("blender.ui").fold_set(key, True)
            bpy.context.scene.fresing.ground_cut.brand = False
        _grab("panel_ground_cut_open", [("FRESING_PT_ground_cut", False, True)], _ground_cut_folds)

    elif MODE == "vehicle_panel":

        def _vehicle_setup():
            sc = bpy.context.scene
            mod("blender.ops_vehicle_rig").example(sc, mod("blender.build").model_roots(sc)[0])
            return 2.0
        step(_vehicle_setup)
        _grab("panel_vehicle", [("FRESING_PT_vehicles", False, True)])

    elif MODE == "vehicle_cab_panel":

        def _cab_setup():
            sc = bpy.context.scene
            truck = mod("blender.tour_sets.trailers")._vehicle(sc, "truck", (30.0, 0.0), design="truck_long_round")
            mod("blender.vehicle_combos").ready(sc, truck)
            sc.fresing.vehicle_rigs_index = len(sc.fresing.vehicle_rigs) - 1
            return 2.0
        step(_cab_setup)
        _grab("panel_vehicle_cab", [("FRESING_PT_vehicles", False, True)])

    elif MODE == "transporter_panel":

        def _transporter_setup():
            sc = bpy.context.scene
            mod("blender.transporter_example").yard(sc, 60.0)
            return 2.0
        step(_transporter_setup)
        _grab("panel_transporters", [("FRESING_PT_transporters", False, True)])

    elif MODE == "big_ships_panel":

        def _big_ships_setup():
            it, _load = mod("blender.ship_example").float_on(bpy.context)
            bpy.context.view_layer.objects.active = it.top
            return 2.0
        step(_big_ships_setup)
        _grab("panel_big_ships", [("FRESING_PT_big_ships", False, True)])
    elif MODE == "supports_panel":

        def _supports_setup():
            sc = bpy.context.scene
            top = mod("blender.vehicle_supports_example").section(sc, 60.0)
            SU = mod("blender.vehicle_supports")
            root = next(o for _t, o, q in SU.listed(top) if q["kind"] == "stool")         # one support picked: its box shows
            for o in bpy.context.selected_objects:
                o.select_set(False)
            root.select_set(True)
            bpy.context.view_layer.objects.active = root
            return 2.0
        step(_supports_setup)
        _grab("panel_vehicle_supports", [("FRESING_PT_vehicle_supports", False, True)])

    elif MODE == "vehicle_presets_panel":
        # task 0847b: the AT-40 ready for the road, on site
        def _crane_setup():
            sc, VP = bpy.context.scene, mod("blender.vehicle_presets")
            for a in bpy.context.window_manager.windows[0].screen.areas:
                if a.type == "VIEW_3D":                         # only the panel is taken: the crane's meshes cost minutes without a card
                    a.spaces.active.show_object_viewport_mesh = False
            with override():
                c = mod("blender.lifting").place(bpy.context, os.path.join(HERE, "..", "fresing_render", "data", "lifting", "AT-40"))
                VP.set_mode(sc, VP.ready(sc, c), VP.SITE)
            sc.fresing.last_message = ""
            return 2.0
        step(_crane_setup)
        _grab("panel_vehicle_presets", [("FRESING_PT_vehicles", False, True)])

    elif MODE == "tracks_panel":
        # task 0079: 4 Motion > Tracks and belts on the tracks test model, "Bottom track" chosen
        def _tracks_setup():
            sc = bpy.context.scene
            with override():
                mod("blender.tracks").set_up_test_model(sc)
            sc.fresing.tracks_index = 0
            sc.fresing.last_message = ""
            select_only()
            return 1.0
        step(_tracks_setup)
        _grab("panel_tracks", [("FRESING_PT_tracks", False, True)])

    elif MODE == "coolant":
        def _cool_setup():
            sc = bpy.context.scene
            joints = mod("blender.joints")
            for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
                o = _named(asm)
                joints.create(sc, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
            with override():
                bpy.ops.fresing.cnc_find_axes()
                select_only(_named("TOOL T1 FLAT D6"))
                bpy.ops.fresing.cnc_use_tool()
                select_only(_named("STOCK 300x200x30"))
                bpy.ops.fresing.cnc_use_workpiece()
            select_only()
            sc.fresing.coolant.enabled = True
            sc.fresing.coolant.liquid_on = True          # (task 0346: its Detail and EEVEE look show)
            mod("blender.ui")._OPEN_FOLDS = True
        step(lambda: (_cool_setup(), 1.0)[1])
        _grab("panel_4_coolant", [("FRESING_PT_cnc_coolant", False, True)])

        def _gcode_step():
            sc = bpy.context.scene
            os.chdir(SCRATCH)                    # plain file names in the picture
            path = "pocket.ngc"
            with open(path, "w") as fh:
                fh.write("%\nG21 G90 G54\nS9000 M3\nG0 X20 Y20 Z5\nM8\nG1 Z-2 F600\nG1 X120 F1500\nM9\nM30\n%\n")
            with override():
                bpy.ops.fresing.anim_add()
                bpy.ops.fresing.block_add(kind="GCODE")
            a = mod("blender.animation").active(sc)
            b = a.blocks[a.blocks_index]
            b.gcode_file = path
        _grab("panel_6_gcode_coolant", [("FRESING_PT_animation", False, True)], _gcode_step)

    elif MODE == "air":
        def _cnc_setup():
            sc = bpy.context.scene
            joints = mod("blender.joints")
            for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
                o = _named(asm)
                joints.create(sc, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
            with override():
                bpy.ops.fresing.cnc_find_axes()
                select_only(_named("TOOL T1 FLAT D6"))
                bpy.ops.fresing.cnc_use_tool()
                select_only(_named("STOCK 300x200x30"))
                bpy.ops.fresing.cnc_use_workpiece()
            select_only()
            cnc = sc.fresing.cnc
            cnc.air_on_code, cnc.air_off_code = 7, 9
            mod("blender.ui")._OPEN_FOLDS = True
        step(lambda: (_cnc_setup(), 1.0)[1])
        _grab("panel_4_air", [("FRESING_PT_cnc", False, True)])

        def _gcode_step():
            sc = bpy.context.scene
            os.chdir(SCRATCH)                    # plain file names in the picture
            path = "pocket.ngc"
            with open(path, "w") as fh:
                fh.write("%\nG21 G90 G54\nS9000 M3 M7\nG0 X20 Y20 Z5\nG1 Z-2 F600\nG1 X120 F1500\nM9\nM30\n%\n")
            with override():
                bpy.ops.fresing.anim_add()
                bpy.ops.fresing.block_add(kind="GCODE")
            a = mod("blender.animation").active(sc)
            b = a.blocks[a.blocks_index]
            b.gcode_file = path
            b.gcode_clean = True
        _grab("panel_6_gcode_air", [("FRESING_PT_animation", False, True)], _gcode_step)

    else:
        def _label_setup():
            sc = bpy.context.scene
            s = sc.fresing
            with override():
                bpy.ops.fresing.callout_add(part=_named("BOOM").name, text="Boom, Ø40")
                bpy.ops.fresing.callout_add(part=_named("TROLLEY").name, text="Trolley")
                bpy.ops.fresing.anim_add()
            a = s.animations[s.animations_index]
            os.chdir(SCRATCH)                    # plain file names in the pictures
            logo = "logo.png"
            subprocess.run(["convert", "-size", "160x80", "xc:#2c7fb8", logo], check=True)
            wav = "music.wav"
            import wave
            with wave.open(wav, "wb") as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(22050)
                w.writeframes(b"\0\0" * 22050)
            with override():
                bpy.ops.fresing.card_add(filepath=logo)
            c = a.cards[0]
            c.mode, c.corner, c.start, c.duration, c.caption = "CORNER", "BL", 0.0, 3.0, "Hydraulics"
            a.music_on, a.music_file = True, wav
            a.music_fade_in, a.music_fade_out = 1.0, 2.0
        step(lambda: (_label_setup(), 1.0)[1])
        def _brand_setup():
            s = bpy.context.scene.fresing
            s.brand_name = "Example Ltd"
            s.brand_logo = os.path.join(SCRATCH, "logo.png")
            s.brand_contact = "www.example.com"
            s.still_logo = "BR"
            s.wm_kind = "CUSTOM"
            s.wm_text = "DRAFT"
            s.wm_on = True
        _grab("panel_6_labels", [("FRESING_PT_labels", False, True)])      # task 0062: in 6 Animation now
        _grab("panel_6_cards", [("FRESING_PT_cards", False, True)])
        _grab("panel_6_music", [("FRESING_PT_music", False, True)])
        _grab("panel_6_brand", [("FRESING_PT_brand", False, True)], _brand_setup)
        _grab("panel_6_watermark", [("FRESING_PT_watermark", False, True)])

elif MODE in ("toolchange", "toolchange_view"):
    # task 0041: Tool changes (manual and ATC) on the test gantry; "toolchange" = the panels (xvfb 1500x7000),
    # "toolchange_view" = the carousel and the hand in the view (xvfb 1920x1200, as "window").
    TC_PROGRAM = ("(T1 D=6. CR=0. - flat end mill)\n(T2 D=4. CR=2. - ball end mill)\n"
                  "(T3 D=5. CR=0. TAPER=118deg - drill)\n(T4 D=8. CR=1. - bullnose end mill)\n"
                  "G21 G90\nG0 X10 Y0 Z5\nT2 M6\nG1 X20 F600\nT3 M6\nG0 X30 Y10 Z5\nT4 M6\nG0 X40 Y20 Z5\n"
                  "T1 M6\nG0 X0 Y0 Z5\nM30\n")
    step(_start)
    step(lambda: _import(os.path.join(DATA, "test_gantry.step")))
    step(_wait_import)

    def _named(n):
        return next(o for o in bpy.data.objects if o.get("fr_name") == n)

    def _tc_setup():
        sc = bpy.context.scene
        joints, tools = mod("blender.joints"), mod("blender.tools")
        for name, asm, d in (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1))):
            o = _named(asm)
            joints.create(sc, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
        joints.create(sc, "ROTATE", [_named("CAROUSEL.ASM")], Vector((1.25, 0, 0)), Vector((0, 0, 1)),
                      name="Carousel")
        with override():
            bpy.ops.fresing.cnc_find_axes()
            select_only(_named("TOOL T1 FLAT D6"))
            bpy.ops.fresing.cnc_use_tool()
            select_only(_named("STOCK 300x200x30"))
            bpy.ops.fresing.cnc_use_workpiece()
        select_only()
        os.chdir(SCRATCH)                    # plain file names in the pictures
        with open("parts.ngc", "w") as fh:
            fh.write(TC_PROGRAM)
        with override():
            bpy.ops.fresing.anim_add()
            bpy.ops.fresing.block_add(kind="GCODE")
        a = mod("blender.animation").active(sc)
        b = a.blocks[a.blocks_index]
        b.gcode_file = "parts.ngc"
        mod("blender.gcode").tools_from_program(sc, b)
        for n, part, length in ((1, "TOOL T1 FLAT D6", 30), (2, "TOOL T2 BALL D4", 30), (3, "TOOL T3 DRILL D5", 40),
                                (4, None, 30)):
            row = tools.row_of(sc, n)
            if part:
                tools.use_part(sc, row, _named(part))
            row.length = length * 0.001
        tools.row_of(sc, 1).pocket = 7
        cnc = sc.fresing.cnc
        cnc.change_mode = "Z"
        cnc.change_pos = (0.0, 0.0, 0.06)
        b.gcode_hand = True
        b.gcode_tc_caption = True
        mod("blender.ui")._OPEN_FOLDS = True

    def _atc():
        sc = bpy.context.scene
        tc = mod("blender.toolchange")
        cnc = sc.fresing.cnc
        cnc.changer = "ATC"
        cnc.carousel_joint = "Carousel"
        tc.add_pocket(sc, _named("CAROUSEL DISC"), Vector((1.40, 0, 0.35)))
        cnc.pocket_count = 8
        tc.fill_carousel(sc)
        cnc.pockets_index = 3

    def _grab(name, spec, extra=None):
        def show():
            if extra:
                extra()
            show_only(spec)
            wiggle()
            return 2.5

        def shoot():
            if not stable(name):
                return "wait"                           # task 0720: thumbnails / notices still changing
            shoot_sidebar(name)
            return 0.5
        show.__name__, shoot.__name__ = f"show_{name}", f"shoot_{name}"
        step(show)
        step(shoot)

    step(lambda: (_tc_setup(), 1.0)[1])
    if MODE == "toolchange":
        _grab("panel_4_toolchange_manual", [("FRESING_PT_cnc_changes", False, True)])
        _grab("panel_6_gcode_toolchange", [("FRESING_PT_animation", False, True)])
        step(lambda: (_atc(), 1.0)[1])
        _grab("panel_4_toolchange_atc", [("FRESING_PT_cnc_changes", False, True)])
    else:
        def _look(at, dist, rot):
            win, area, region, _sb = areas()
            sp = area.spaces.active
            sp.overlay.show_overlays = False
            r3d = sp.region_3d
            r3d.view_perspective = "PERSP"
            r3d.view_location = Vector(at)
            r3d.view_distance = dist
            from mathutils import Euler
            r3d.view_rotation = Euler([math.radians(x) for x in rot]).to_quaternion()
            wiggle(5)

        def _view_shot(name):
            def shot():
                win, area, region, _sb = areas()
                im = crop_region(grab_screen(), region, win.height)
                h, w = im.shape[:2]
                save_png(im[int(h * 0.12):int(h * 0.88), int(w * 0.18):int(w * 0.82)], name)
                return 0.5
            shot.__name__ = f"shot_{name}"
            return shot

        def _hand_frame():
            sc = bpy.context.scene
            for o in list(bpy.context.view_layer.objects):
                o.select_set(False)
            animation, gcode, core = mod("blender.animation"), mod("blender.gcode"), mod("core.gcode")
            a = animation.active(sc)
            animation.bake(sc, a)
            b = a.blocks[0]
            mach = gcode.Machine(sc)
            sch = core.Schedule(gcode.read_program(sc, b, mach, start=gcode.start_point(mach))[0],
                                gcode.timing(sc, a, b, mach))
            c = sch.changes[0]
            keys = mod("core.toolchange").hand_keys(*c.hand)
            t = next(t for t, p in keys if p == "grip") + 0.25        # pulling the old tool out
            sc.frame_set(int(1 + t * int(a.fps)))
            tip = _named("TOOL T1 FLAT D6").matrix_world.translation
            _look((tip.x, tip.y - 0.05, tip.z + 0.03), 0.75, (68, 0, 28))
            return 2.0

        def _atc_frame():
            sc = bpy.context.scene
            animation, gcode, core = mod("blender.animation"), mod("blender.gcode"), mod("core.gcode")
            animation.clear_keys(sc)
            _atc()
            a = animation.active(sc)
            animation.bake(sc, a)
            b = a.blocks[0]
            mach = gcode.Machine(sc)
            sch = core.Schedule(gcode.read_program(sc, b, mach, start=gcode.start_point(mach))[0],
                                gcode.timing(sc, a, b, mach))
            c = sch.changes[1]
            turn = c.turns()[-1]
            t = (turn[0] + turn[1]) / 2                                 # the carousel turning to the new pocket
            sc.frame_set(int(1 + t * int(a.fps)))
            _look((1.32, 0.0, 0.34), 1.0, (86, 0, 28))      # task 0262: the carousel Ø425
            return 2.0

        step(_hand_frame)
        step(_view_shot("view_toolchange_hand"))
        step(_atc_frame)
        step(_view_shot("view_toolchange_atc"))

elif MODE in ("doublearm", "doublearm_view"):
    # task 0064: the double-arm changer on the test mill with an arm; "doublearm" = the Tool changes panel (xvfb
    # 1500x7000), "doublearm_view" = the arm at its half turn in the view (xvfb 1920x1200, as "window").
    step(_start)
    step(lambda: _import(os.path.join(DATA, "test_atc.step")))
    step(_wait_import)

    def _arm_setup():
        sc = bpy.context.scene
        os.chdir(SCRATCH)                    # plain file names in the pictures
        dbl = mod("blender.doublearm")
        with open("parts.ngc", "w") as fh:
            fh.write(dbl.TEST_PROGRAM)
        with override():
            bpy.ops.fresing.anim_add()
            bpy.ops.fresing.block_add(kind="GCODE")
        a = mod("blender.animation").active(sc)
        b = a.blocks[a.blocks_index]
        b.gcode_file = "parts.ngc"
        dbl.set_up_test_model(sc, b)
        dbl.LAST_CHECK[:] = dbl.check(sc)
        sc.fresing.cnc.pockets_index = 1
        select_only()

    step(lambda: (_arm_setup(), 1.0)[1])
    if MODE == "doublearm":
        def _show_arm():
            show_only([("FRESING_PT_cnc_changes", False, True)])
            wiggle()
            return 2.5

        def _shoot_arm():
            shoot_sidebar("panel_4_toolchange_arm")
            return 0.5
        step(_show_arm)
        step(_shoot_arm)
    else:
        def _arm_frame():
            sc = bpy.context.scene
            animation, gcode, core = mod("blender.animation"), mod("blender.gcode"), mod("core.gcode")
            a = animation.active(sc)
            animation.bake(sc, a)
            b = a.blocks[0]
            mach = gcode.Machine(sc)
            sch = core.Schedule(gcode.read_program(sc, b, mach, start=gcode.start_point(mach))[0],
                                gcode.timing(sc, a, b, mach))
            c = next(x for x in sch.changes if x.kind == "arm")
            t = c.arm_times()
            f = 1 + (t["swap"][0] + (t["swap"][1] - t["swap"][0]) * 0.4) * int(a.fps)
            sc.frame_set(int(f), subframe=f - int(f))
            win, area, region, _sb = areas()
            sp = area.spaces.active
            sp.overlay.show_overlays = False
            r3d = sp.region_3d
            r3d.view_perspective = "PERSP"
            r3d.view_location = Vector((-0.25, 0.0, 0.5))       # task 0250: the larger mill, the arm at z 0.58
            r3d.view_distance = 1.1
            from mathutils import Euler
            r3d.view_rotation = Euler([math.radians(x) for x in (72, 0, 24)]).to_quaternion()
            wiggle(5)
            return 2.0

        def _arm_shot():
            win, area, region, _sb = areas()
            im = crop_region(grab_screen(), region, win.height)
            h, w = im.shape[:2]
            save_png(im[int(h * 0.12):int(h * 0.88), int(w * 0.18):int(w * 0.82)], "view_toolchange_arm")
            return 0.5
        step(_arm_frame)
        step(_arm_shot)

elif MODE in ("rotary", "rotary_view"):
    # task 0066: "rotary" = 4 Motion > CNC machine > Rotary axes on the trunnion after Check (xvfb 1500x7000);
    # "rotary_view" = the 4th axis turning the bar, the wrapped slot cut and the toolpath on it (xvfb 1920x1200)
    five = MODE == "rotary"
    step(_start)
    step(lambda: _import(os.path.join(DATA, "test_5axis.step" if five else "test_4axis.step")))
    step(_wait_import)

    def _rot_setup():
        sc = bpy.context.scene
        os.chdir(SCRATCH)
        rot = mod("blender.rotary")
        with open("parts.ngc", "w") as fh:
            fh.write(rot.TEST_PROGRAM_5AXIS if five else rot.TEST_PROGRAM_4AXIS)
        with override():
            bpy.ops.fresing.anim_add()
            bpy.ops.fresing.block_add(kind="GCODE")
        a = mod("blender.animation").active(sc)
        b = a.blocks[a.blocks_index]
        b.gcode_file = "parts.ngc"
        b.gcode_speed, b.gcode_fit = "FIT", 12.0
        b.gcode_path = True
        rot.set_up_test_model(sc, b, five=five, milling=not five)
        rot.check(sc)
        select_only()

    step(lambda: (_rot_setup(), 1.0)[1])
    if five:
        def _show_rot():
            show_only([("FRESING_PT_cnc_rotary", False, True)])
            wiggle()
            return 2.5

        def _shoot_rot():
            shoot_sidebar("panel_4_rotary")
            return 0.5
        step(_show_rot)
        step(_shoot_rot)
    else:
        def _rot_frame():
            sc = bpy.context.scene
            animation, machining = mod("blender.animation"), mod("blender.machining")
            gcode, core = mod("blender.gcode"), mod("core.gcode")
            a = animation.active(sc)
            animation.bake(sc, a)
            machining.sample(sc)
            b = a.blocks[0]
            mach = gcode.Machine(sc)
            sch = core.Schedule(gcode.read_program(sc, b, mach, start=gcode.start_point(mach))[0],
                                gcode.timing(sc, a, b, mach))
            # halfway through G0 A180: the slot wrapped round, the first flat cut, the bar turned 90°
            p = next(p for p in sch.pieces if p.move.kind == "RAPID" and abs(p.move.rb[0] - 180.0) < 1e-6
                     and abs(p.move.ra[0]) < 1e-6)
            f = int(1 + (p.v0 + p.vd * 0.5) * int(a.fps))
            sc.frame_set(f)
            machining.refresh(sc, frame=f, force=True)
            win, area, region, _sb = areas()
            sp = area.spaces.active
            sp.overlay.show_overlays = False
            sp.shading.type = "SOLID"
            r3d = sp.region_3d
            r3d.view_perspective = "PERSP"
            r3d.view_location = Vector((-0.04, 0.0, 0.215))     # task 0250: the bar's axis at z 0.21
            r3d.view_distance = 0.32
            from mathutils import Euler
            r3d.view_rotation = Euler([math.radians(x) for x in (66, 0, 28)]).to_quaternion()
            wiggle(5)
            return 2.0

        def _rot_shot():
            win, area, region, _sb = areas()
            im = crop_region(grab_screen(), region, win.height)
            h, w = im.shape[:2]
            save_png(im[int(h * 0.12):int(h * 0.88), int(w * 0.18):int(w * 0.82)], "view_rotary")
            return 0.5
        step(_rot_frame)
        step(_rot_shot)

elif MODE == "closed_rings":
    # task 0857f: 4 Motion > Closed rings on the lift's test model, the lever a little up
    step(_start)
    step(lambda: _import(os.path.join(DATA, "test_ring_lift.step")))
    step(_wait_import)

    def _ring_setup():
        sc = bpy.context.scene
        mod("blender.loops_examples").set_up_test_lift(sc)
        J = mod("blender.joints")
        J.set_value(J.find(sc, "Lever"), math.radians(8))
        bpy.context.view_layer.update()                   # (a value set from a timer: Blender updates at a user's drag only)
        sc.fresing.loops_index = 0
        select_only()
        show_only([("FRESING_PT_loops", False, True)])
        wiggle()
        return 2.5
    step(_ring_setup)
    step(lambda: (shoot_sidebar("panel_4_closed_rings"), 0.5)[1])

elif MODE == "swashplate":
    # task 0857g: 4 Motion > Swashplates on its test model, the rings up and tilted
    step(_start)
    step(lambda: _import(os.path.join(DATA, "test_swashplate.step")))
    step(_wait_import)

    def _swash_setup():
        sc = bpy.context.scene
        mod("blender.workspaces").use_all(sc)
        item = mod("blender.swashplate").example(sc)
        item.height, item.tilt_y, item.rotor = 0.02, math.radians(8), math.radians(30)
        bpy.context.view_layer.update()
        select_only()
        show_only([("FRESING_PT_swashplates", False, True)])
        wiggle()
        return 2.5
    step(_swash_setup)
    step(lambda: (shoot_sidebar("panel_4_swashplates"), 0.5)[1])

elif MODE == "tour":
    # task 0059: the Test tour panel (Help > Make test tour project, then open it). Same command as "panels"
    # (xvfb 1500x7000), with GUIDE_SHOTS=tour. The tour is made in the scratch folder; two stops marked, stop 7 picked.
    step(_start)

    def _tour_make():
        folder = os.path.join(SCRATCH, "Test tour")
        STATE_TOUR["folder"] = folder
        with override():
            res = bpy.ops.fresing.tour_make(folder=folder, in_place=True)
        log("tour made", res)
        tour = mod("blender.tour")
        version = __import__("importlib").import_module(pkg()).__version__
        STATE_TOUR["version"] = version
        for p in (tour.results_path(folder, version),):
            if os.path.isfile(p):
                os.remove(p)
        with override():
            bpy.ops.fresing.tour_open(filepath=tour.hub_path(folder, version), test=True)   # the tester's face (0521)
        return 3.0
    step(_tour_make)

    def _tour_marks():
        tour = mod("blender.tour")
        folder, version = STATE_TOUR["folder"], STATE_TOUR["version"]
        for sid in ("materials", "faces", "decals", "cut_look", "sea", "looks"):
            tour.mark(folder, version, sid, state=tour.OK_STATE)
        tour.mark(folder, version, "stack", state=tour.PROBLEM)
        tour.mark(folder, version, "stack", note="the trolley stops 1 frame late")
        data = tour.load_results(folder, version)
        data["current"] = "stack"
        tour.save_results(folder, version, data)
        all_functions()
        # task 0260 moved the stops into the LEFT panel (the 3D view's toolbar region): the picture is that region
        win, area, region, sb = areas()
        mod("blender.ui_left").set_width(area, 300)          # task 0521: wide enough to read the stops
        wiggle()
        return 3.0
    step(_tour_marks)

    def _tour_shoot():
        win, area, region, sb = areas()
        left = next((r for r in area.regions if r.type == "TOOLS"), None)
        if left is None or left.width < 60:
            log("PICTURE WRONG panel_tour no left panel")
            BAD.append("panel_tour")
            return 0.5
        im = crop_region(grab_screen(), left, win.height)   # (no trim_sidebar: the left panel has no tab strip, and
        bad = picture_problem(im)                       # a column of the long list was taken for one; judged on the
        im = im[:1700]                                  # whole region) task 0521: the list, the stop's box, buttons
        if bad:
            log("PICTURE WRONG panel_tour", bad)
            BAD.append("panel_tour")
        if not bad or os.environ.get("GUIDE_KEEP_WRONG") == "1":
            save_png(im, "panel_tour")
        return 0.5
    step(_tour_shoot)

elif MODE == "clash":
    # task 0065: 6 Animation > Clash check on the clash test model (test_clash.step): built, checked, the row clicked;
    # and the two arms drawn red in the view. Same command as "panels" (xvfb 1500x7000), with GUIDE_SHOTS=clash.
    step(_start)
    step(lambda: _import(os.path.join(DATA, "test_clash.step")))
    step(_wait_import)

    def _clash_setup():
        sc = bpy.context.scene
        # task 0378: the post drawn 4 mm down into the base plate, "Overlaps in the model itself" ticked: the picture
        # shows that list too (the PC check's line animation.clash_model does it with the block)
        blk = next(o for o in sc.objects if o.get("fr_name") == "POST")
        blk.location.z -= 0.004
        bpy.context.view_layer.update()
        flat = [v for row in blk.matrix_basis for v in row]
        build_mod = mod("blender.build")
        blk[build_mod.PROP_CAD_BASIS] = flat
        blk[build_mod.PROP_REST_BASIS] = flat
        sc.fresing.clash.model_overlaps = True
        a = sc.fresing.animations.add()
        a.name, a.tail, a.fps = "Arms meet", 0.0, "25"
        mod("blender.tour").clash_arms(sc, a)
        sc.fresing.animations_index = len(sc.fresing.animations) - 1
        with override():
            bpy.ops.fresing.anim_build()
            bpy.ops.fresing.clash_check()
        sc.fresing.clash.use_near = True
        with override():
            bpy.ops.fresing.clash_check()
        sc.fresing.clash.rows_index = 0                  # a click on the row: frame, selection, red
        show_only([("FRESING_PT_clash", False, True)])
        wiggle()
        return 2.5
    step(_clash_setup)
    step(lambda: (shoot_sidebar("panel_6_clash"), 0.5)[1])

    def _clash_view():
        restore_panels()
        areas()[1].spaces.active.overlay.show_overlays = False
        with override():
            bpy.ops.view3d.view_selected()
        wiggle(5)
        return 2.0
    step(_clash_view)

    def _clash_view_shot():
        win, area, region, sb = areas()
        im = crop_region(grab_screen(), region, win.height)
        h, w = im.shape[:2]
        save_png(im[int(h * 0.455):int(h * 0.535), int(w * 0.15):int(w * 0.80)], "view_clash")
        return 0.5
    step(_clash_view_shot)

elif MODE == "real_speed":
    # task 0856e: a step at real speed, one faster than the machine, the joint's Real speed
    step(_start)
    step(lambda: _import(CRANE))
    step(_wait_import)

    def _speeds():
        T, A, J = mod("blender.tour"), mod("blender.animation"), mod("blender.joints")
        sc = bpy.context.scene
        T._boom_joint(sc)
        sc.fresing.joints_index = 0
        J.find(sc, "Boom").real_turn = 20.0
        a = sc.fresing.animations.add()
        a.name, a.fps, a.tail = "Lift", "25", 0.0
        sc.fresing.animations_index = len(sc.fresing.animations) - 1
        up = T._joint_step(a, "Boom", 0.0, 2.0, 0.5, label="The boom goes up")
        down = T._joint_step(a, "Boom", 0.0, 1.0, 0.0, label="The boom goes back")
        up.easing, up.length_rule = "MACHINE", "REAL"
        down.easing, down.start_rule = "MACHINE", "STATE"
        A.resolve_times(a)
        a.blocks_index = 0
        show_only([("FRESING_PT_animation", False, True)])
        wiggle()
        return 2.0
    step(_speeds)
    step(lambda: (shoot_sidebar("panel_6_real_speed"), 0.5)[1])
    step(lambda: (setattr(bpy.context.scene.fresing.animations[-1], "blocks_index", 1), wiggle(), 2.0)[2])
    step(lambda: (shoot_sidebar("panel_6_real_speed_fast"), 0.5)[1])
    step(lambda: (show_only([("FRESING_PT_joints", False, True)]), wiggle(), 2.0)[2])
    step(lambda: (shoot_sidebar("panel_4_real_speed"), 0.5)[1])

elif MODE == "ball_ends":
    # task 0857a: 4 Motion > Cylinders on the ball ends' test model, the platform tilted, the tie rod's row picked
    step(_start)
    step(lambda: _import(os.path.join(DATA, "test_ball_ends_a.step")))
    step(_wait_import)

    def _ball_setup():
        sc = bpy.context.scene
        mod("blender.ball_pick").set_up_test_model(sc)
        J = mod("blender.joints")
        for name, deg in (("Tilt sideways", 6), ("Tilt forward", 4), ("Steer", 12)):
            J.set_value(J.find(sc, name), math.radians(deg))
        sc.fresing.cylinders_index = sc.fresing.cylinders.find("Tie rod")
        select_only()
        show_only([("FRESING_PT_cylinders", False, True)])
        wiggle()
        return 2.5
    step(_ball_setup)
    step(lambda: (shoot_sidebar("panel_4_ball_ends"), 0.5)[1])

elif MODE == "follow_curve":
    # task 0857b: 4 Motion > Joints on the cams' test model, the tappet's row picked (its cam curve)
    step(_start)
    step(lambda: _import(os.path.join(DATA, "test_cams.step")))
    step(_wait_import)

    def _cams_setup(which="Tappet"):
        sc = bpy.context.scene
        J = mod("blender.joints")
        if J.find(sc, "Shaft") is None:
            mod("blender.follow_example").set_up_test_model(sc)
        for name, deg in (("Shaft", 60), ("Sun", 40), ("Ring", 20)):
            J.set_value(J.find(sc, name), math.radians(deg))
        sc.fresing.joints_index = sc.fresing.joints.find(which)
        select_only()
        show_only([("FRESING_PT_joints", False, True)])
        wiggle()
        return 2.5
    step(_cams_setup)
    step(lambda: (shoot_sidebar("panel_4_follow_curve"), 0.5)[1])
    step(lambda: _cams_setup("Carrier"))
    step(lambda: (shoot_sidebar("panel_4_follow_two"), 0.5)[1])

elif MODE == "ready_joints":
    # task 0857c: 4 Motion > Joints with the six ready joints, the hook's ball picked and tilted
    step(_start)
    step(lambda: _import(os.path.join(DATA, "test_ready_joints.step")))
    step(_wait_import)

    def _ready_setup():
        sc = bpy.context.scene
        X = mod("blender.ready_joints_example")
        X.set_up_test_model(sc)
        X.put(sc, "BALL", tilt1=20, tilt2=-15, turn=40)
        sc.fresing.joints_index = sc.fresing.joints.find("Hook: tilt 1")
        select_only()
        show_only([("FRESING_PT_joints", False, True)])
        return 1.0

    step(_ready_setup)
    step(lambda: (shoot_sidebar("panel_4_ready_joints"), 0.5)[1])

elif MODE == "people_panel":
    # task 0157: 6 Animation > People with the example set up on the crane, Anna selected, her third step selected
    step(_start)
    step(lambda: _import(CRANE))
    step(_wait_import)

    def _people_setup():
        sc = bpy.context.scene
        anna, _ben, _box = mod("blender.people").set_up_example(sc)
        with override():
            bpy.ops.fresing.anim_add()
        anna.fresing_person.actions_index = 2
        select_only(anna)
        show_only([("FRESING_PT_people", False, True)])
        wiggle()
        return 2.5
    step(_people_setup)
    step(lambda: (shoot_sidebar("panel_6_people"), 0.5)[1])

elif MODE in ("lifting_panel", "lifting_camera"):
    # task 0201: 8 Lifting plan on the test crane – the AT-40 placed beside it, the crane's boom as the load, the hook
    # above it (lifting.set_up_example, as the tour and the PC check). Same command as "panels".
    # task 0533 (T3): "lifting_camera" makes the same lift and pictures it through a camera (lifting_marks_camera.png:
    # the CoG symbol, the rings, the zone and the mats drawn in the camera view); as "window" (1920 x 1200).
    if MODE == "lifting_camera":
        globals()["shoot_sidebar"] = lambda name: None
    step(_start)
    step(lambda: _import(CRANE))
    step(_wait_import)

    def _lifting_setup():
        L = mod("blender.lifting")
        L.set_understood(True)
        with override():
            L.set_up_example(bpy.context)
        sc = bpy.context.scene
        sc.fresing.lifting.message = ""
        show_only([("FRESING_PT_lifting", False, True)])
        wiggle()
        return 2.5
    step(_lifting_setup)
    step(lambda: (shoot_sidebar("panel_8_lifting"), 0.5)[1])
    step(lambda: (show_only([("FRESING_PT_lifting_equipment", False, True)]), wiggle(), 2.0)[2])
    step(lambda: (shoot_sidebar("panel_8_lifting_equipment"), 0.5)[1])
    step(lambda: (show_only([("FRESING_PT_lifting_load", False, True)]), wiggle(), 2.0)[2])
    step(lambda: (shoot_sidebar("panel_8_lifting_load"), 0.5)[1])
    step(lambda: (show_only([("FRESING_PT_lifting_hook", False, True)]), wiggle(), 2.0)[2])
    step(lambda: (shoot_sidebar("panel_8_lifting_hook"), 0.5)[1])

    def _rigging_setup():
        # task 0232: the boom on a 2-leg sling – a lift point near each end of its top, Hang on the hook
        import numpy as np
        L = mod("blender.lifting")
        RG = mod("blender.lifting_rig")
        sc = bpy.context.scene
        ld = L.active_load(sc)
        pts = np.array([list(o.matrix_world @ Vector(c)) for o in L.load_parts(ld) for c in o.bound_box])
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        ax = int(np.argmax((hi - lo)[:2]))
        mid = 0.5 * (lo + hi)
        part = L.load_parts(ld)[0]
        for f in (0.15, 0.85):
            p = mid.copy()
            p[ax] = lo[ax] + f * (hi[ax] - lo[ax])
            p[2] = hi[2]
            RG.add_point(sc, ld, part, p)
        ld.leg_length = max(2.5, 0.75 * float((hi - lo)[ax]))      # task 0348: the test crane is 5 x bigger (0259)
        p = L.above_load(sc, ld, rigging=True, crane=L.active_crane(sc))      # task 0852m: clear of what it stands on
        L.hook_to(sc, L.active_crane(sc), p, ld)
        with override():
            RG.hang(sc, L.active_crane(sc), ld)
        sc.fresing.lifting.message = ""
        show_only([("FRESING_PT_lifting_rigging", False, True)])
        wiggle()
        return 2.5
    step(_rigging_setup)
    step(lambda: (shoot_sidebar("panel_8_lifting_rigging"), 0.5)[1])

    def _path_setup():
        # task 0348: the boom lifted to a set-down point 4 m beside it, the path checked against 250 kPa on 1.2 m mats
        L = mod("blender.lifting")
        LP = mod("blender.lifting_path")
        sc = bpy.context.scene
        c = L.active_crane(sc)
        pl = L.plan(sc)
        pl.allowable_kpa, pl.mat_size = 250.0, (1.2, 1.2)
        hook = L.hook_world(sc, c)
        with override():
            LP.propose(sc, point=(hook[0] - 1.0, hook[1] + 4.0, 0.0))
            LP.check(sc)
        pl.message = ""
        show_only([("FRESING_PT_lifting_path", False, True)])
        wiggle()
        return 2.5
    step(_path_setup)
    step(lambda: (shoot_sidebar("panel_8_lifting_path"), 0.5)[1])

    def _zones_setup():
        # task 0349: the same checked lift – Clearance & zones with the clearance now and the most loaded mat
        LP = mod("blender.lifting_path")
        LZ = mod("blender.lifting_zones")
        sc = bpy.context.scene
        mod("blender.lifting").plan(sc).show_ground = True     # task 0660: the header button on, the ticks active
        LP.live_rows(sc, force=True)
        LZ.live_view(sc)
        show_only([("FRESING_PT_lifting_zones", False, True)])
        wiggle()
        return 2.5
    step(_zones_setup)
    step(lambda: (shoot_sidebar("panel_8_lifting_zones"), 0.5)[1])

    def _camera_setup():
        # task 0533 (T3): a camera where the view looks from, high over the crane's back, then the camera view
        import math as _m
        from mathutils import Euler
        L = mod("blender.lifting")
        sc = bpy.context.scene
        c = L.active_crane(sc)
        hook = Vector(L.hook_world(sc, c))
        base = Vector(c.root.matrix_world.translation)
        mid = (hook + base) / 2.0
        cam_data = bpy.data.cameras.new("Guide camera")
        cam_data.lens = 24.0
        cam = bpy.data.objects.new("Guide camera", cam_data)
        sc.collection.objects.link(cam)
        away = (base - hook)
        away.z = 0.0
        away = away.normalized() if away.length > 1e-6 else Vector((1.0, 0.0, 0.0))
        side = Vector((-away.y, away.x, 0.0))
        dist = max(12.0, (hook - base).length * 1.6)
        cam.location = mid + away * dist * 0.75 + side * dist * 0.55 + Vector((0.0, 0.0, dist * 0.8))
        d = (mid - cam.location).normalized()
        cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam
        _w, area, _r, _sb = areas()
        area.spaces.active.region_3d.view_perspective = "CAMERA"
        with override():
            bpy.ops.view3d.view_center_camera()
        if MODE == "lifting_camera":
            show_only([])
        wiggle()
        return 3.0
    def _camera_shot():
        if MODE != "lifting_camera":
            return 0.2
        win, area, region, _sb = areas()
        im = grab_screen()
        crop = crop_region(im, region, win.height)
        save_png(crop, "lifting_marks_camera")
        return 0.5
    if MODE == "lifting_camera":
        step(_camera_setup)
        step(_camera_shot)
        step(lambda: s_quit())

    def _plan_setup():
        # task 0412: Plan and drawings of the same lift – the PDF and the DXF written (into GUIDE_PLAN_OUT, default a
        # temporary folder: the step page and the DXF are pictured from there, outside Blender)
        import tempfile
        PL = mod("blender.lifting_plan")
        sc = bpy.context.scene
        out = os.environ.get("GUIDE_PLAN_OUT") or tempfile.mkdtemp(prefix="fr_guide_plan_")
        os.makedirs(out, exist_ok=True)
        bpy.ops.fresing.lifting_plan_sheet("EXEC_DEFAULT", show=False)
        import shutil
        LAST = mod("blender.ops_lifting_plan").LAST
        shutil.copy(LAST["pdf"], os.path.join(out, "lift plan.pdf"))
        PL.write_dxf(sc, os.path.join(out, "dxf"))
        bpy.ops.fresing.lifting_plan_dxf("EXEC_DEFAULT", show=False)
        print("GUIDE_PLAN_OUT", out)
        show_only([("FRESING_PT_lifting_plan", False, True)])
        wiggle()
        return 2.5
    step(_plan_setup)
    step(lambda: (shoot_sidebar("panel_8_lifting_plan"), 0.5)[1])

elif MODE == "deck_cranes":
    # task 0858b: 8 Lifting plan > Equipment with the test pedestal crane on the app's vessel, its boom in the A-frame's no-go
    # area; then the Set-up window on the A-frame's steps (Stands on, Winch, Load per tilt). Same command as "panels".
    step(_start)

    def _deck_setup():
        import math
        DE, L, LDK = mod("blender.deck_example"), mod("blender.lifting"), mod("blender.lifting_deck")
        L.set_understood(True)
        sc = bpy.context.scene
        with override():
            a, p = DE.on_own_vessel(sc)
            LDK.propose(sc, p)
            LDK.add_area(sc, p, *DE.NO_GO)
            area = next(x for x in p.areas if x.name == a.name)
            mid = math.degrees((area.first + area.last) / 2.0) % 360.0
            DE.set_to(sc, p, Slew=(mid - 90.0 + 180.0) % 360.0 - 180.0)
            p.hs = 1.0
        L.plan(sc).crane_index = 1
        L.plan(sc).message = ""
        for k in ("fr_lifting_areas", "fr_lifting_winch"):
            mod("blender.ui").fold_set(k, True)
        show_only([("FRESING_PT_lifting", False, True), ("FRESING_PT_lifting_equipment", False, True)])
        wiggle()
        return 4.0
    step(_deck_setup)
    step(lambda: (shoot_sidebar("panel_8_deck_cranes"), 0.5)[1])

    def _deck_frame():
        L = mod("blender.lifting")
        L.plan(bpy.context.scene).crane_index = 0
        wiggle()
        return 2.0
    step(_deck_frame)
    step(lambda: (shoot_sidebar("panel_8_a_frame"), 0.5)[1])

elif MODE == "winch_sea":
    # task 0858d: 8 Lifting plan > Equipment, the crane with the active winch on the vessel in a rough sea. As "panels".
    step(_start)

    def _winch_setup():
        X, L = mod("blender.winch_sea_example"), mod("blender.lifting")
        L.set_understood(True)
        sc = bpy.context.scene
        with override():
            names = X.set_up(sc)
        L.plan(sc).crane_index = [c.name for c in L.plan(sc).cranes].index(names["ACTIVE"])
        L.plan(sc).message = ""
        mod("blender.ui").fold_set("fr_lifting_winch", True)
        show_only([("FRESING_PT_lifting", False, True), ("FRESING_PT_lifting_equipment", False, True)])
        wiggle()
        return 4.0
    step(_winch_setup)
    step(lambda: (wiggle(), 2.0)[1])
    step(lambda: (shoot_sidebar("panel_8_winch_at_sea"), 0.5)[1])

elif MODE == "ship_checks":
    # task 0858e: the same three cranes, the lift of the one with the active winch checked along its path. As "panels".
    step(_start)

    def _ship_setup():
        X, L, LP = mod("blender.winch_sea_example"), mod("blender.lifting"), mod("blender.lifting_path")
        L.set_understood(True)
        sc = bpy.context.scene
        with override():
            names = X.set_up(sc)
            X.limits(sc)
            a = sc.fresing.animations.add()
            a.name, a.fps, a.tail = "Three cranes", "25", 8.0
            X.add_lift(sc, a, names)
        c = L.active_crane(sc)
        L.plan(sc).load_index = next(i for i, x in enumerate(L.plan(sc).loads) if x.hung_on == c.name)
        LP.use_animation(sc, a.name)
        with override():
            LP.check(sc)
        L.plan(sc).message = ""
        show_only([("FRESING_PT_lifting", False, True), ("FRESING_PT_lifting_path", False, True)])
        wiggle()
        return 4.0
    step(_ship_setup)
    step(lambda: (wiggle(), 2.0)[1])
    step(lambda: (shoot_sidebar("panel_8_ship_checks"), 0.5)[1])

elif MODE == "house_panel":
    # task 0114: 5 Scene & Render > House from House Planner with the made-up sample house imported and one moment
    # baked (4 samples). Same command as "panels" (xvfb 1500x7000), with GUIDE_SHOTS=house_panel.
    step(_start)

    def _house_setup():
        import shutil
        import tempfile
        sc = bpy.context.scene
        d = tempfile.mkdtemp(prefix="guide_house_")
        src = os.path.join(d, "example-house.hpscene")       # task 0413: the example house (three storeys)
        shutil.copyfile(os.path.join(HERE, "..", "fresing_render", "data", "example-house.hpscene"), src)
        hi = mod("blender.house_import")
        with override():
            house = hi.import_scene(sc, src)["house"]
            out = mod("blender.house_bake").HouseBake(sc, os.path.join(d, "Made-up example house.hpbake"),
                                                      moments=[house.recipe.moments[0].id], photos=False,
                                                      videos=False, samples=4).run()
        h = hi.settings(sc)
        h.last_bake, h.last_seconds = out["path"], out["seconds"]
        h.last_problems = ""
        h.last_text = f"1 moment baked in {out['seconds'] / 60:.1f} min, " \
                      f"{os.path.getsize(out['path']) / 2**20:.1f} MB"
        hi.preview(sc, "summer-evening")
        sc.fresing.last_message = ""
        select_only()
        show_only([("FRESING_PT_house", False, True)])
        wiggle()
        return 2.5
    step(_house_setup)
    step(lambda: (shoot_sidebar("panel_5_house"), 0.5)[1])

elif MODE in ("toolpath", "toolpath_view"):
    # task 0029: 4 Motion > Milling > Make a toolpath on the toolpath test model, made (as "panels", xvfb 1500x7000);
    # "toolpath_view" = the block cut to the end by the program the app made (xvfb 1920x1200)
    step(_start)
    step(lambda: _import(os.path.join(DATA, "test_toolpath.step")))
    step(_wait_import)

    def _tp_setup():
        sc = bpy.context.scene
        tp = mod("blender.toolpath")
        tp.set_up_test_model(sc)
        with override():
            bpy.ops.fresing.anim_add()
        tp.make(sc, os.path.join(SCRATCH, "toolpath.ngc"))
        select_only()
        return 1.0
    step(_tp_setup)
    if MODE == "toolpath":
        def _show_tp():
            show_only([("FRESING_PT_milling_toolpath", False, True)])
            wiggle()
            return 2.5
        step(_show_tp)
        step(lambda: (shoot_sidebar("panel_4_toolpath"), 0.5)[1])

        # the other mill panels on the same model (task 0062 re-made them): Milling, Chips, CNC machine, Tools and the
        # Run G-code program step the toolpath made
        def _mill_shot(name, spec):
            def show():
                if name == "panel_4_chips":
                    machining.settings(bpy.context.scene).chips = "FEW"
                show_only(spec)
                wiggle()
                return 2.5

            def shoot():
                shoot_sidebar(name)
                return 0.5
            show.__name__, shoot.__name__ = f"show_{name}", f"shoot_{name}"
            step(show)
            step(shoot)
        machining = mod("blender.machining")
        _mill_shot("panel_4_milling", [("FRESING_PT_milling", False, True)])
        _mill_shot("panel_4_chips", [("FRESING_PT_milling_chips", False, True)])
        _mill_shot("panel_4_cnc", [("FRESING_PT_cnc", False, True)])
        _mill_shot("panel_4_tools", [("FRESING_PT_cnc_tools", False, True)])
        _mill_shot("panel_6_gcode", [("FRESING_PT_animation", False, True)])
    else:
        def _tp_frame():
            sc = bpy.context.scene
            animation, machining = mod("blender.animation"), mod("blender.machining")
            a = animation.active(sc)
            animation.bake(sc, a)
            machining.sample(sc)
            sc.frame_set(sc.frame_end)
            machining.refresh(sc, frame=sc.frame_end, force=True)
            p = mod("blender.gcode").path_object()
            if p is not None:
                p.hide_viewport = True
            for o in sc.objects:
                if o.get("fr_name") in ("SPINDLE", "END MILL D10", "CARRIAGE", "COLUMN", "SPINDLE HOUSING",
                                        "SPINDLE MOTOR", "LINEAR RAIL Z", "SERVO MOTOR Z") \
                        or o.get("fr_cnc") == "tool":       # the head (task 0122: housing, motor, rails) out of view
                    o.hide_viewport = True
            win, area, region, _sb = areas()
            sp = area.spaces.active
            sp.overlay.show_overlays = False
            sp.shading.type = "SOLID"
            r3d = sp.region_3d
            r3d.view_perspective = "PERSP"
            wp = machining.settings(sc).workpiece
            r3d.view_location = wp.matrix_world @ Vector((0.0, 0.0, 0.055))
            r3d.view_distance = 0.26
            from mathutils import Euler
            r3d.view_rotation = Euler([math.radians(x) for x in (55, 0, 30)]).to_quaternion()
            wiggle(5)
            return 2.0

        def _tp_shot():
            win, area, region, _sb = areas()
            im = crop_region(grab_screen(), region, win.height)
            h, w = im.shape[:2]
            save_png(im[int(h * 0.15):int(h * 0.85), int(w * 0.2):int(w * 0.8)], "view_toolpath")
            return 0.5
        step(_tp_frame)
        step(_tp_shot)

elif MODE in ("render", "looks", "decals"):
    pass


@step
def s_quit():
    if BAD:
        log("PICTURES REFUSED:", ", ".join(BAD))
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]
_wait = [0.0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        r = 0.5
    if r == "wait":
        if not _wait[0]:
            _wait[0] = time.time()
        if time.time() - _wait[0] > float(os.environ.get("GUIDE_WAIT", "120")):
            log(fn.__name__, "timeout")
            _i[0] += 1
            _wait[0] = 0.0
        return 1.0
    _wait[0] = 0.0
    _i[0] += 1
    return r if r is not None else None


def render_looks():
    """The test crane in each light look (task 0017), one small render each, side by side."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    studio = mod("core.studio")
    cams = mod("blender.cameras")
    sc.camera = cams.add_camera(sc, "LOW", 35.0)
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 480, 270, False, SCRATCH
    tiles = []
    for look, (label, _icon, _tip) in studio.LOOKS.items():
        bpy.ops.fresing.light_look(look=look)
        t = time.time()
        path = os.path.join(SCRATCH, f"look_{look}.png")
        mod("blender.render").render_still(sc, s, "preview", filepath=path)
        log("look", look, f"{time.time() - t:.0f} s")
        tiles += ["-label", label, path]
    sheet = os.path.join(SCRATCH, "looks.png")
    subprocess.run(["montage", *tiles, "-tile", "3x2", "-geometry", "+6+6", "-pointsize", "18",
                    "-background", "white", sheet], check=True)
    out = os.path.join(OUT, "looks.jpg")
    subprocess.run(["convert", sheet, "-strip", "-quality", "86", out], check=True)
    log("saved looks", f"{os.path.getsize(out) // 1024} KB")


def render_crane(with_decals: bool = False, with_cut: bool = False):
    """A finished render of the test crane, the way a user makes one (background mode, processor);
    with decals on it for the picture of 3 Looks > Logos & stickers; with a hatched cut through the pedestal and the
    boom for 3 Looks > Cutaway (task 0086)."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    joints = mod("blender.joints")
    pin, origin, direction = boom_axis()
    j = joints.create(sc, "ROTATE", [ob("BOOM.ASM")], origin, direction, ref=pin, name="Boom luff")
    joints.create(sc, "SLIDE", [ob("TROLLEY.ASM")], Vector((3.5, 1.5, 2.65)), Vector((1, 0, 0)), name="Trolley",
                  base=ob("BOOM.ASM"))
    mod("blender.tour").luff_cylinder(sc)               # the luffing cylinder follows the boom (task 0122)
    joints.set_value(j, math.radians(18))
    s.background = "SKY"
    s.floor = "VISIBLE"
    s.floor_use_own_color = True
    s.floor_color = (0.42, 0.42, 0.4)
    if with_decals:
        add_decals()
    cams = mod("blender.cameras")
    cam = cams.add_camera(sc, "LOW", 35.0, name="Low hero")
    if with_cut:
        mod("blender.tour").cutaway(sc)
    sc.camera = cam
    bpy.context.view_layer.update()
    cams.fit(cam, sc)                        # the raised boom too ("Fit model")
    s.out_format, s.out_resolution, s.use_gpu, s.out_folder = "presentation", "preview", False, SCRATCH
    mod("blender.render").apply_output(sc, s)
    sc.render.resolution_percentage = 100
    t = time.time()
    assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
    log("render", s.last_render, f"{time.time() - t:.0f} s")
    name = "decals" if with_decals else "cutaway" if with_cut else "render_crane"
    path = os.path.join(OUT, name + ".jpg")
    subprocess.run(["convert", s.last_render, "-strip", "-quality", "88", path], check=True)
    log("saved", name, f"{os.path.getsize(path) // 1024} KB")


def render_soil(look: bool = False):
    """Task 0861b: the invented trencher and excavator near the end of their film, their trench behind them (processor).
    ``look`` (task 0861c): in clay with ground water, from nearer: lumps, track prints, dust."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    X = mod("blender.soil_example")
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, X.MODEL), quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    X.set_up_test(sc, drives=3.5 if look else 0.0)
    s.soil.kind, s.background = "CLAY" if look else "WET", "SKY"
    if look:
        s.soil.water_on, s.soil.water, s.soil.dust = True, -0.35, 50.0
    mod("blender.animation").bake(sc, s.animations[0])
    mod("blender.soil").prepare(sc)
    sc.frame_set(191)
    cam = mod("blender.cameras").add_camera(sc, "ISO", 32.0, name="Behind the trencher")
    at, eye = (Vector((2.4, 2.0, 0.0)), Vector((-3.4, -2.6, 2.6))) if look else (Vector((3.2, 2.4, -0.3)), Vector((-4.0, -5.0, 5.6)))
    cam.matrix_world = Matrix.LocRotScale(eye, (at - eye).to_track_quat("-Z", "Y"), None)
    sc.camera = cam
    s.out_format, s.out_resolution, s.use_gpu, s.out_folder = "presentation", "preview", False, SCRATCH
    mod("blender.render").apply_output(sc, s)
    assert bpy.ops.fresing.render(quality="draft") == {"FINISHED"}
    path = os.path.join(OUT, "render_soil_look.jpg" if look else "render_soil.jpg")
    subprocess.run(["convert", s.last_render, "-strip", "-resize", "1100x", "-quality", "86", path], check=True)
    log("saved", os.path.basename(path), f"{os.path.getsize(path) // 1024} KB")


def render_drive_ship():
    """Task 0843b: the workboat test model in the bend she is driven through, her wake behind her (processor)."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    X = mod("blender.drive_sea")
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_thrusters.step"), quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    root = mod("blender.build").model_roots(sc)[0]
    a = X.set_up_test(sc, root)["animation"]
    mod("blender.animation").bake(sc, a)
    sc.frame_set(1000)
    x, y, _z = root.matrix_world.translation
    cam = mod("blender.cameras").add_camera(sc, "ISO", 32.0, name="Beside her")
    at, eye = Vector((x - 5.0, y + 2.0, 0.0)), Vector((x - 45.0, y - 75.0, 55.0))
    cam.matrix_world = Matrix.LocRotScale(eye, (at - eye).to_track_quat("-Z", "Y"), None)
    cam.data.clip_end = 5000.0
    sc.camera = cam
    s.out_format, s.out_resolution, s.use_gpu, s.out_folder = "presentation", "preview", False, SCRATCH
    mod("blender.render").apply_output(sc, s)
    sc.render.resolution_percentage = 100
    sc.render.resolution_x, sc.render.resolution_y = 1100, 619
    assert bpy.ops.fresing.render(quality="draft") == {"FINISHED"}
    path = os.path.join(OUT, "render_drive_ship.jpg")
    subprocess.run(["convert", s.last_render, "-strip", "-resize", "1100x", "-quality", "86", path], check=True)
    log("saved", os.path.basename(path), f"{os.path.getsize(path) // 1024} KB")


def render_ground_cut():
    """Task 0869b: the ground cut open beside the invented cable trencher, live sand on a grassy terrain (processor)."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    X = mod("blender.ground_cut_example")
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, X.MODEL), quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    X.set_up_test(sc)
    mod("blender.ground_cut_styles").use_ground(sc, "SAND_CLAY")
    mod("blender.ops_soil").tick(sc, [X.named(sc, "TRACK L"), X.named(sc, "TRACK R")], press=True)
    mod("blender.ops_soil").tick(sc, [X.named(sc, "CHAIN")])
    s.background, s.env_look, s.sun_elevation, s.light_rotation = "SKY", "REAL", 48, 212
    mod("blender.world").apply(sc, s)
    mod("blender.animation").bake(sc, s.animations[0])
    mod("blender.soil").prepare(sc)
    sc.frame_set(sc.frame_end)
    cam = mod("blender.cameras").add_camera(sc, "ISO", 30.0, name="Beside the slot")
    eye, look = X.camera_place()
    cam.matrix_world = Matrix.LocRotScale(eye, (look - eye).to_track_quat("-Z", "Y"), None)
    sc.camera = cam
    mod("blender.ground_cut").refresh(sc)
    s.out_format, s.out_resolution, s.use_gpu, s.out_folder = "presentation", "hd", False, SCRATCH
    mod("blender.render").apply_output(sc, s)
    assert bpy.ops.fresing.render(quality="draft") == {"FINISHED"}
    path = os.path.join(OUT, "render_ground_cut.jpg")
    subprocess.run(["convert", s.last_render, "-strip", "-resize", "1100x", "-quality", "86", path], check=True)
    log("saved", "render_ground_cut", f"{os.path.getsize(path) // 1024} KB")


def render_slot():
    """Task 0920: the plain box on two tracks digs 4 m deep in the beach, from behind and above: straight walls, heaps, the cable (processor)."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    X = mod("blender.slot_example")
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, X.MODEL), quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    got = X.set_up(sc, **X.DRY)
    mod("blender.animation").bake(sc, got["animation"])
    mod("blender.soil").prepare(sc)
    cam = mod("blender.cameras").add_camera(sc, "ISO", 30.0, name="Into the slot")
    X.camera(sc, got, cam)
    sc.frame_set(sc.frame_end)
    sc.camera = cam
    s.out_format, s.out_resolution, s.use_gpu, s.out_folder = "presentation", "preview", False, SCRATCH
    mod("blender.render").apply_output(sc, s)
    assert bpy.ops.fresing.render(quality="draft") == {"FINISHED"}
    path = os.path.join(OUT, "render_deep_slot.jpg")
    subprocess.run(["convert", s.last_render, "-strip", "-resize", "1100x", "-quality", "84", path], check=True)
    log("saved", os.path.basename(path), f"{os.path.getsize(path) // 1024} KB")


def render_operator():
    """Task 0156: the operator at the test mill in its cabinet, built, rendered as it takes the tool out of the
    spindle and as it lays it on the trolley (processor)."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_mill_cabinet.step"),
                                       quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    tc, animation, cams, TC = (mod("blender.tc_person"), mod("blender.animation"), mod("blender.cameras"),
                               mod("core.toolchange"))
    a = tc.set_up_test_model(sc, os.path.join(SCRATCH, "operator.ngc"))
    s.background = "SKY"
    s.floor = "VISIBLE"
    s.floor_use_own_color = True
    s.floor_color = (0.42, 0.42, 0.4)
    s.props_detail = "DETAILED"
    animation.bake(sc, a)
    sc.frame_set(1)
    gcode, core = mod("blender.gcode"), mod("core.gcode")
    b = a.blocks[0]
    mach = gcode.Machine(sc)
    sch = core.Schedule(gcode.read_program(sc, b, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(sc, a, b, mach))
    c = next(x for x in sch.changes if x.person)
    keys = {n: (x, y) for x, y, n in TC.person_keys(*c.hand, c.door)}
    fps = animation.fps_of(a)
    s.out_format, s.out_resolution, s.use_gpu, s.out_folder = "presentation", "preview", False, SCRATCH
    for name, t, aim, off in (("toolchange_person", keys["pull"][1], (0.05, -0.3, 1.2), (-1.25, -1.75, 0.45)),
                              ("toolchange_person_trolley", keys["set"][0] + 0.2, (0.3, -0.55, 1.0),
                               (-0.9, -2.0, 0.75))):
        sc.frame_set(int(1 + t * fps))
        cam = cams.add_camera(sc, "ISO", 40.0, name="Operator")
        aim, off = Vector(aim), Vector(off)
        cam.matrix_world = Matrix.Translation(aim + off) @ (-off).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        sc.camera = cam
        bpy.context.view_layer.update()
        mod("blender.render").apply_output(sc, s)
        sc.render.resolution_percentage = 100
        t0 = time.time()
        assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
        log("render", s.last_render, f"{time.time() - t0:.0f} s")
        path = os.path.join(OUT, name + ".jpg")
        subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", path], check=True)
        log("saved", name, f"{os.path.getsize(path) // 1024} KB")


def render_screen():
    """Task 0579b4: the test mill's control panel with a screen playing the test video, at frame 40 (processor)."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_mill_cabinet.step"),
                                       quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    mod("blender.screens").set_up_test_model(sc)
    sc.frame_start, sc.frame_end = 1, 100
    cams = mod("blender.cameras")
    pts = [(1.52 + dx, -0.598 + dy, 1.565 + dz) for dx in (-0.3, 0.3) for dy in (-0.05, 0.3) for dz in (-0.3, 0.2)]
    import numpy as np
    sc.camera = cams.add_camera(sc, "FRONT", 50.0, name="Screen", points=np.array(pts))
    s.background = "SKY"
    s.floor = "VISIBLE"
    s.floor_use_own_color = True
    s.floor_color = (0.42, 0.42, 0.4)
    sc.frame_set(40)
    s.out_format, s.out_resolution, s.use_gpu, s.out_folder = "presentation", "preview", False, SCRATCH
    mod("blender.render").apply_output(sc, s)
    sc.render.resolution_percentage = 100
    t0 = time.time()
    assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
    log("render", s.last_render, f"{time.time() - t0:.0f} s")
    path = os.path.join(OUT, "screens.jpg")
    subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", path], check=True)
    log("saved", "screens", f"{os.path.getsize(path) // 1024} KB")


def render_people():
    """Task 0157: the example "two people meet" beside the crane, built, rendered at the handshake (processor)."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    people, animation, cams = mod("blender.people"), mod("blender.animation"), mod("blender.cameras")
    anna, ben, _box = people.set_up_example(sc)
    s.background = "SKY"
    s.floor = "VISIBLE"
    s.floor_use_own_color = True
    s.floor_color = (0.42, 0.42, 0.4)
    s.props_detail = "DETAILED"
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    a = animation.active(sc)
    animation.bake(sc, a)
    pl = people.plan(sc, flat=True)
    hs = next(x for x in pl.people["Anna"].segs if x.kind == "HANDSHAKE")
    fps = animation.fps_of(a)
    sc.frame_set(int((hs.t0 + 1.2) * fps) + 1)
    mid = (Vector(ben.location) + Vector(pl.people["Anna"].root(hs.t0)[:3])) / 2
    cam = cams.add_camera(sc, "ISO", 50.0, name="People")
    aim = mid + Vector((0.0, 0.0, 0.85))
    off = Vector((0.6, -5.8, 0.5))
    cam.matrix_world = Matrix.Translation(aim + off) @ (-off).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    sc.camera = cam
    bpy.context.view_layer.update()
    s.out_format, s.out_resolution, s.use_gpu, s.out_folder = "presentation", "preview", False, SCRATCH
    mod("blender.render").apply_output(sc, s)
    sc.render.resolution_percentage = 100
    t = time.time()
    assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
    log("render", s.last_render, f"{time.time() - t:.0f} s")
    path = os.path.join(OUT, "people_meet.jpg")
    subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", path], check=True)
    log("saved people_meet", f"{os.path.getsize(path) // 1024} KB")


def render_flex():
    """Task 0058: renders of the hoses model and the drag-chain gantry, and the before/after pair."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    joints, cams, flex = mod("blender.joints"), mod("blender.cameras"), mod("blender.flex")

    def one(step_file, setup, moves, name, items_on=True, view="ISO"):
        bpy.ops.wm.read_factory_settings(use_empty=False)
        addon_utils.enable(pkg(), default_set=True)
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step_file), quality="normal") == {"FINISHED"}
        sc = bpy.context.scene
        s = sc.fresing
        setup(sc)
        bpy.context.view_layer.update()
        for jn, val in moves:
            joints.set_value(s.joints.get(jn), val)
        bpy.context.view_layer.update()
        if not items_on:
            for it in s.flex:
                it.enabled = False
        bpy.context.view_layer.update()
        flex.refresh(sc, force=True)
        s.background = "SKY"
        s.floor = "VISIBLE"
        s.floor_use_own_color = True
        s.floor_color = (0.42, 0.42, 0.4)
        cam = cams.add_camera(sc, view, 50.0, name="Guide view")
        sc.camera = cam
        bpy.context.view_layer.update()
        cams.fit(cam, sc)
        s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 900, 600, False, SCRATCH
        mod("blender.render").apply_output(sc, s)
        t = time.time()
        assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
        log("render", name, f"{time.time() - t:.0f} s")
        path = os.path.join(OUT, name + ".jpg")
        subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", path], check=True)
        return path

    hose_moves = [("Luff", math.radians(15)), ("Slide", 0.36)]
    on = one("test_flex_hoses_a.step", flex.set_up_test_hoses, hose_moves, "view_flex_hoses")
    off = one("test_flex_hoses_a.step", flex.set_up_test_hoses, hose_moves, "view_flex_off", items_on=False)
    pair = os.path.join(OUT, "view_flex_before_after.jpg")
    subprocess.run(["montage", "-label", "Off: the stiff CAD hoses", off, "-label", "On: the hoses follow", on,
                    "-tile", "2x1", "-geometry", "+6+6", "-pointsize", "20", "-background", "white", pair], check=True)
    subprocess.run(["convert", pair, "-strip", "-quality", "86", pair], check=True)
    os.remove(off)
    os.remove(on)                               # only the pair is shown in the guide
    one("test_flex_chains_a.step", flex.set_up_test_chains, [("X", 0.3), ("Y", 0.2), ("Z", -0.12)],
        "view_flex_chains")


def render_drawn():
    """Task 0240: a hose drawn through two clips on the hoses model (the arm up 12°) and a cable route drawn over the
    drum, two sheaves and the chute (view_drawn_hose.jpg, view_drawn_cable.jpg; Cycles on the processor, as "render").
    The set-ups are the test tour's (``tour.drawn_hose_setup``, ``tour.drawn_cable_setup``)."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    joints, cams, flex, tour, build = (mod("blender.joints"), mod("blender.cameras"), mod("blender.flex"),
                                       mod("blender.tour"), mod("blender.build"))

    def one(step_file, setup, name, moves=(), view="ISO"):
        bpy.ops.wm.read_factory_settings(use_empty=False)
        addon_utils.enable(pkg(), default_set=True)
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step_file), quality="normal") == {"FINISHED"}
        sc = bpy.context.scene
        s = sc.fresing
        setup(sc, build.model_roots(sc)[0])
        for jn, val in moves:
            joints.set_value(s.joints.get(jn), val)
        bpy.context.view_layer.update()
        flex.refresh(sc, force=True)
        s.background = "SKY"
        s.floor = "VISIBLE"
        s.floor_use_own_color = True
        s.floor_color = (0.42, 0.42, 0.4)
        cam = cams.add_camera(sc, view, 50.0, name="Guide view")
        sc.camera = cam
        bpy.context.view_layer.update()
        cams.fit(cam, sc)
        s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 900, 600, False, SCRATCH
        mod("blender.render").apply_output(sc, s)
        t = time.time()
        assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
        log("render", name, f"{time.time() - t:.0f} s")
        path = os.path.join(OUT, name + ".jpg")
        subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", path], check=True)
        return path

    def hose(sc, root):
        flex.set_up_test_hoses(sc)
        for n in ("HYDRAULIC HOSE CYL A", "HYDRAULIC HOSE CYL B", "CABLE"):
            flex.remove(sc, flex.index_of(sc, flex.find(sc, n)))
        tour.drawn_hose_setup(sc, root)

    one("test_flex_hoses_a.step", hose, "view_drawn_hose", [("Luff", math.radians(12))])
    one("test_paths_a.step", tour.drawn_cable_setup, "view_drawn_cable", view="FRONT")


def render_cables():
    """Task 0263: the cable paths test model at real size – the whole machine, the A-frame luffed 12° forward, and
    SHEAVE 1 close up with the rope's two looks (view_cables_rope.jpg, view_cables_luffed.jpg, view_cables_looks.jpg;
    Cycles on the processor)."""
    import addon_utils
    import numpy as np
    addon_utils.enable(pkg(), default_set=True)
    cams, paths, joints = mod("blender.cameras"), mod("blender.paths"), mod("blender.joints")

    def one(name, w, h, luff=0.0, look="ROPE", close=None):
        bpy.ops.wm.read_factory_settings(use_empty=False)
        addon_utils.enable(pkg(), default_set=True)
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_paths_a.step"),
                                           quality="normal") == {"FINISHED"}
        sc = bpy.context.scene
        s = sc.fresing
        made = paths.set_up_test_model(sc, winch=True)
        it = paths.find(sc, made["cable"])
        it.look = look
        joints.set_value(joints.find(sc, "Luff"), math.radians(luff))
        bpy.context.view_layer.update()
        paths.refresh(sc)
        bpy.context.view_layer.update()
        s.background = "SKY"
        s.floor = "VISIBLE"
        s.floor_use_own_color = True
        s.floor_color = (0.42, 0.42, 0.4)
        if close:
            o = ob(close)
            mw = np.array(o.matrix_world)
            bb = np.array([list(c) + [1.0] for c in o.bound_box])
            cam = cams.add_camera(sc, "ISO", 50.0, name="Guide view", points=(mw @ bb.T).T[:, :3])
        else:
            cam = cams.add_camera(sc, "ISO", 50.0, name="Guide view")
        sc.camera = cam
        bpy.context.view_layer.update()
        if not close:
            cams.fit(cam, sc)
        s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", w, h, False, SCRATCH
        mod("blender.render").apply_output(sc, s)
        t = time.time()
        assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
        log("render", name, f"{time.time() - t:.0f} s")
        path = os.path.join(OUT if not name.startswith("_") else SCRATCH, name.lstrip("_") + ".jpg")
        subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", path], check=True)
        return path

    one("view_cables_rope", 660, 440)
    one("view_cables_luffed", 660, 440, luff=12.0)
    one("view_cables_winch", 660, 440, close="WINCH DRUM")         # the winch drum full of wire, the rope off it
    rope = one("_looks_rope", 600, 600, close="SHEAVE 1")
    power = one("_looks_power", 600, 600, look="POWER", close="SHEAVE 1")
    out = os.path.join(OUT, "view_cables_looks.jpg")
    subprocess.run(["montage", rope, power, "-tile", "2x1", "-geometry", "+0+0", out], check=True)
    subprocess.run(["convert", out, "-strip", "-quality", "86", out], check=True)


def render_ground_cables():
    """Task 0870b: the test machine halfway its way, five cables of three thicknesses from the beach over its wheels into one
    guide (view_ground_cables.jpg; Cycles on the processor)."""
    import addon_utils
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=False)
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_ground_cables.step"), quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    root = mod("blender.build").model_roots(sc)[0]
    got = mod("blender.ground_cable_example").set_up_test(sc, root)
    mod("blender.animation").bake(sc, got["animation"])
    sc.frame_set(150)
    bpy.context.view_layer.update()
    s.background = "SKY"
    cam = mod("blender.cameras").add_camera(sc, "ISO", 32.0, name="Guide view")
    m = root.matrix_world
    eye, aim = m @ Vector((9.5, -16.0, 6.0)), m @ Vector((2.6, 0.0, 1.5))
    turn = (aim - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    turn.translation = eye
    cam.matrix_world = turn
    sc.camera = cam
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 960, 540, False, SCRATCH
    mod("blender.render").apply_output(sc, s)
    assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
    subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", os.path.join(OUT, "view_ground_cables.jpg")], check=True)


def render_cable_lift():
    """Task 0870d: the second cable on its way from the rack over the machine (view_cable_lift.jpg; Cycles on the processor)."""
    import addon_utils
    from mathutils import Vector
    bpy.ops.wm.read_factory_settings(use_empty=False)
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_ground_cables.step"), quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    EX = mod("blender.cable_lift_example")
    rack, crane = EX.place(bpy.context)
    got = EX.set_up_test(sc, mod("blender.build").model_roots(sc)[0], rack, crane, short=True)
    mod("blender.animation").bake(sc, got["animation"])
    sc.frame_set(int(mod("blender.cable_lift").sets(sc)[0].rows[1].until) - 92)
    bpy.context.view_layer.update()
    s.background = "SKY"
    cam = mod("blender.cameras").add_camera(sc, "ISO", 30.0, name="Guide view")
    eye, aim = Vector((17.0, -17.0, 8.0)), Vector((4.6, -3.2, 2.9))
    turn = (aim - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    turn.translation = eye
    cam.matrix_world = turn
    sc.camera = cam
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 960, 540, False, SCRATCH
    mod("blender.render").apply_output(sc, s)
    assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
    subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", os.path.join(OUT, "view_cable_lift.jpg")], check=True)


def render_avoid():
    """Task 0298: the avoid test model with the lift down and 'Avoid other parts' on: the hose lies on the block
    (view_flex_avoid.jpg; Cycles on the processor, as "render")."""
    import addon_utils
    addon_utils.enable(pkg(), default_set=True)
    joints, cams, flex = mod("blender.joints"), mod("blender.cameras"), mod("blender.flex")
    bpy.ops.wm.read_factory_settings(use_empty=False)
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_flex_avoid_a.step"),
                                       quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    flex.set_up_test_avoid(sc, avoid=True)
    joints.set_value(s.joints.get("Lift"), -0.4)
    bpy.context.view_layer.update()
    flex.refresh(sc, force=True)
    s.background, s.env_detail = "FACTORY", "SIMPLE"
    cam = cams.add_camera(sc, "FRONT", 50.0, name="Guide view")
    sc.camera = cam
    bpy.context.view_layer.update()
    cams.fit(cam, sc)
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 900, 600, False, SCRATCH
    mod("blender.render").apply_output(sc, s)
    t0 = time.time()
    assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
    log("render", "view_flex_avoid", f"{time.time() - t0:.0f} s")
    subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", os.path.join(OUT, "view_flex_avoid.jpg")],
                   check=True)


def render_kinds():
    """Task 0243: the test tour's row of six drawn hoses, one per kind (``tour.kind_row_setup``), and the drawn chain
    on the gantry as a closed chain (view_flex_kinds.jpg, view_chain_types.jpg; Cycles on the processor)."""
    import addon_utils
    from mathutils import Matrix, Vector
    addon_utils.enable(pkg(), default_set=True)
    cams, flex, tour, build = (mod("blender.cameras"), mod("blender.flex"), mod("blender.tour"),
                               mod("blender.build"))

    def one(step_file, setup, name, at, target, lens):
        bpy.ops.wm.read_factory_settings(use_empty=False)
        addon_utils.enable(pkg(), default_set=True)
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step_file), quality="normal") == {"FINISHED"}
        sc = bpy.context.scene
        s = sc.fresing
        root = build.model_roots(sc)[0]
        setup(sc, root)
        bpy.context.view_layer.update()
        flex.refresh(sc, force=True)
        s.background, s.env_detail = "FACTORY", "SIMPLE"   # as the test tour's set: the sky washed the colours out
        cam = cams.add_camera(sc, "ISO", lens, name="Guide view")
        m = root.matrix_world
        a, t = m @ Vector(at), m @ Vector(target)
        cam.matrix_world = Matrix.Translation(a) @ (t - a).normalized().to_track_quat("-Z", "Y").to_matrix().to_4x4()
        sc.camera = cam
        s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 900, 600, False, SCRATCH
        mod("blender.render").apply_output(sc, s)
        t0 = time.time()
        assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
        log("render", name, f"{time.time() - t0:.0f} s")
        path = os.path.join(OUT, name + ".jpg")
        subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", path], check=True)

    def hoses(sc, root):
        flex.set_up_test_hoses(sc)
        tour.kind_row_setup(sc, root)

    def chain(sc, root):
        flex.set_up_test_chains(sc)
        name = tour.drawn_chain_setup(sc, root)
        flex.find(sc, name).chain_kind = tour.DRAWN_CHAIN_TYPE

    one("test_flex_hoses_a.step", hoses, "view_flex_kinds", (2.15, 2.15, 1.05), (2.15, 1.12, 0.45), 34)
    one("test_flex_chains_a.step", chain, "view_chain_types", (0.4, -1.6, 1.3), (0.15, 0.17, 0.72), 40)


def render_spools(full: bool = False):
    """Task 0080: the spooling test model after 5 m of wire and 8 m of cable: the drum and the carousel, each in a
    render of its own, side by side. ``full`` (task 0174, view_spools_full.jpg): the drum wound full to its flanges
    and the carousel paid out down to its second layer – every layer is cable."""
    import addon_utils
    import numpy as np
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_spool.step"), quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    joints, cams, paths, spool = mod("blender.joints"), mod("blender.cameras"), mod("blender.paths"), \
        mod("blender.spool")
    spool.set_up_test_model(sc)
    pays = (("Wire", 5.0), ("Power cable", 8.0))
    if full:
        drum, car = spool.find(sc, "Drum"), spool.find(sc, "Carousel")
        pays = (("Wire", float(drum.wound) - float(spool.path_of(sc, drum).total) + 0.05),
                ("Power cable", float(car.wound) - 280.0))     # task 0263: layer 1 (185 m) + half of layer 2
    for cable, metres in pays:
        it = paths.find(sc, cable)
        joints.set_value(joints.find(sc, it.joint), -metres if it.reverse else metres, use_limits=False)
    bpy.context.view_layer.update()
    paths.refresh(sc)
    bpy.context.view_layer.update()
    s.background = "SKY"
    s.floor = "VISIBLE"
    s.floor_use_own_color = True
    s.floor_color = (0.42, 0.42, 0.4)
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 640, 480, False, SCRATCH

    def corners(*names):
        pts = []
        for n in names:
            o = ob(n)
            mw = np.array(o.matrix_world)
            bb = np.array([list(c) + [1.0] for c in o.bound_box])
            pts.append((mw @ bb.T).T[:, :3])
        return np.concatenate(pts)

    tiles = []
    shots = (("drum", "ISO_LEFT", ("WINCH DRUM", "FAIRLEAD SHEAVE", "LEVEL WIND CARRIAGE"),
              "Drum: the wire comes off layer 3, the level wind follows"),
             ("carousel", "ISO", ("TURNTABLE", "ARM", "RIM FENCE"),
              "Carousel: the top layer gets smaller, the arm follows"))
    if full:
        shots = ((shots[0][0], shots[0][1], shots[0][2], "Drum wound full: every layer is wire"),
                 (shots[1][0], shots[1][1], shots[1][2], "Carousel paid out to its 2nd layer: every layer cable"))
    for name, view, parts, label in shots:
        cam = cams.add_camera(sc, view, 50.0, name=f"Guide {name}", points=corners(*parts))
        sc.camera = cam
        mod("blender.render").apply_output(sc, s)
        t = time.time()
        assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
        log("render", name, f"{time.time() - t:.0f} s")
        path = os.path.join(SCRATCH, f"spool_{name}.png")
        shutil.copy(s.last_render, path)
        tiles += ["-label", label, path]
    out = os.path.join(OUT, "view_spools_full.jpg" if full else "view_spools.jpg")
    subprocess.run(["montage", *tiles, "-tile", "2x1", "-geometry", "+6+6", "-pointsize", "18",
                    "-background", "white", out], check=True)
    subprocess.run(["convert", out, "-strip", "-quality", "86", out], check=True)
    log("saved", os.path.basename(out), f"{os.path.getsize(out) // 1024} KB")


def render_vehicle():
    """Task 0847a: the invented test car set up, its front wheels steered, one wheel up and one down."""
    import addon_utils
    import numpy as np
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_car.step"), quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    joints, cams, build, VR = mod("blender.joints"), mod("blender.cameras"), mod("blender.build"), mod("blender.vehicle_rig")
    rig = mod("blender.ops_vehicle_rig").example(sc, build.model_roots(sc)[0])
    for key, v in (("steer", 0.45), ("1L.travel", 0.06), ("1R.travel", -0.06)):
        joints.set_value(VR.joint(sc, rig, key), v)
    bpy.context.view_layer.update()
    s.background, s.floor = "SKY", "VISIBLE"
    s.floor_use_own_color, s.floor_color = True, (0.42, 0.42, 0.4)
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 1100, 620, False, SCRATCH
    pts = [(np.array(o.matrix_world) @ np.array([list(c) + [1.0] for c in o.bound_box]).T).T[:, :3]
           for o in sc.objects if o.type == "MESH" and o.visible_get() and o.get(build.PROP_UID)]
    sc.camera = cams.add_camera(sc, os.environ.get("VEHICLE_VIEW", "ISO"), 50.0, name="Guide vehicle",
                                points=np.concatenate(pts))
    mod("blender.render").apply_output(sc, s)
    assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
    out = os.path.join(OUT, "view_vehicle.jpg")
    subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", out], check=True)
    log("saved view_vehicle", f"{os.path.getsize(out) // 1024} KB")


def render_vehicle_tyres():
    """Task 0847e: the test truck's rear twin tyres seen from behind, round beside soft (two pictures side by side)."""
    import addon_utils
    from mathutils import Matrix, Vector
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_truck.step"), quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    build, drive, animation, T = mod("blender.build"), mod("blender.drive"), mod("blender.animation"), mod("blender.vehicle_tyres")
    root = build.model_roots(sc)[0]
    rig = mod("blender.ops_vehicle_rig").example(sc, root)
    item = drive.add(sc, root, [(0.0, 0.0), (20.0, 0.0)], 0.0, kind="truck")
    a = drive.add_step(sc, item)[0]
    s.background, s.floor = "SKY", "VISIBLE"
    s.floor_use_own_color, s.floor_color = True, (0.42, 0.42, 0.4)
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 620, 560, False, SCRATCH
    cam = bpy.data.objects.new("Guide tyres", bpy.data.cameras.new("Guide tyres"))
    sc.collection.objects.link(cam)
    cam.data.lens = 60.0
    sc.camera = cam
    shots = []
    for air in ("ROUND", "SOFT"):
        T.put(rig, air)
        animation.bake(sc, a)
        sc.frame_set(1)
        at = root.matrix_world @ Vector((-4.8, 0.0, 0.0))
        eye, to = Vector((at.x - 2.9, 2.2, 0.62)), Vector((at.x, 0.88, 0.42))
        cam.matrix_world = Matrix.LocRotScale(eye, (to - eye).to_track_quat("-Z", "Y"), None)
        bpy.context.view_layer.update()
        assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
        shots.append(os.path.join(SCRATCH, f"tyres_{air}.png"))
        subprocess.run(["convert", s.last_render, shots[-1]], check=True)
    out = os.path.join(OUT, "view_vehicle_tyres.jpg")
    subprocess.run(["convert", *shots, "+append", "-strip", "-quality", "86", out], check=True)
    log("saved view_vehicle_tyres", f"{os.path.getsize(out) // 1024} KB")


def render_vehicle_cab():
    """Task 0886: the app's tractor of the test tour with its cab tilted (view_vehicle_cab.jpg)."""
    import addon_utils
    from mathutils import Matrix, Vector
    addon_utils.enable(pkg(), default_set=True)
    sc = bpy.context.scene
    s = sc.fresing
    a, rig = mod("blender.tour_sets.vehicle_cab").set_up(sc)
    bpy.ops.fresing.light_look(look="PRODUCT")
    mod("blender.animation").bake(sc, a)
    sc.frame_set(sc.frame_end)
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 1240, 700, False, SCRATCH
    cam = bpy.data.objects.new("Guide cab", bpy.data.cameras.new("Guide cab"))
    sc.collection.objects.link(cam)
    cam.data.lens, sc.camera = 34.0, cam
    M = rig.top.matrix_world
    eye, to = M @ Vector((2.8, 10.5, 2.5)), M @ Vector((0.5, 0.0, 1.95))
    cam.matrix_world = Matrix.LocRotScale(eye, (to - eye).to_track_quat("-Z", "Y"), None)
    bpy.context.view_layer.update()
    assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
    out = os.path.join(OUT, "view_vehicle_cab.jpg")
    subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", out], check=True)
    log("saved view_vehicle_cab", f"{os.path.getsize(out) // 1024} KB")


def render_tracks():
    """Task 0079: the tensioner of the tracks test model after 0.42 m of cable, the top track lifted 0.08 m."""
    import addon_utils
    import numpy as np
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_tracks.step"), quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    joints, cams, paths, tracks = mod("blender.joints"), mod("blender.cameras"), mod("blender.paths"), \
        mod("blender.tracks")
    tracks.set_up_test_model(sc)
    joints.set_value(joints.find(sc, paths.find(sc, tracks.TEST_CABLE).joint), 0.42)
    joints.set_value(joints.find(sc, tracks.TEST_LIFT), 0.08)
    bpy.context.view_layer.update()
    paths.refresh(sc)
    bpy.context.view_layer.update()
    s.background = "SKY"
    s.floor = "VISIBLE"
    s.floor_use_own_color = True
    s.floor_color = (0.42, 0.42, 0.4)
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 1100, 620, False, SCRATCH
    pts = []
    for o in sc.objects:
        if o.type == "MESH" and o.visible_get() and o.get(mod("blender.build").PROP_UID) \
                and "BELT" not in o.get(mod("blender.build").PROP_UID):
            mw = np.array(o.matrix_world)
            bb = np.array([list(c) + [1.0] for c in o.bound_box])
            pts.append((mw @ bb.T).T[:, :3])
    cam = cams.add_camera(sc, os.environ.get("TRACKS_VIEW", "ISO"), 50.0, name="Guide tracks",
                          points=np.concatenate(pts))
    sc.camera = cam
    mod("blender.render").apply_output(sc, s)
    t = time.time()
    assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
    log("render", f"{time.time() - t:.0f} s")
    out = os.path.join(OUT, "view_tracks.jpg")
    subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", out], check=True)
    log("saved view_tracks", f"{os.path.getsize(out) // 1024} KB")


def render_sea(floor=False):
    """Task 0081: the sea cable test model through the cut-away after 8 m paid out: the cable from the horn down to
    the seabed, the CPS set on the catenary. ``floor`` (task 0805): close to the touch-down, on Stones and boulders."""
    import addon_utils
    import numpy as np
    addon_utils.enable(pkg(), default_set=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, "test_sea.step"), quality="normal") == {"FINISHED"}
    sc = bpy.context.scene
    s = sc.fresing
    joints, cams, paths, sea = mod("blender.joints"), mod("blender.cameras"), mod("blender.paths"), \
        mod("blender.paths_sea")
    if floor:                                                  # (the sun look is dim 15 m down; a look sets the background)
        bpy.ops.fresing.light_look(look="PRODUCT")
    s.background, s.env_detail, s.sea_state, s.water_level = "SEA", "DETAILED", "CALM", 2.0
    s.sea_depth, s.sea_clarity = 15.0, 15.0
    if not floor:
        bpy.ops.fresing.light_look(look="SUN")
    sea.set_up_test_model(sc)
    it = paths.find(sc, sea.TEST_CABLE)
    joints.set_value(joints.find(sc, it.joint), 6.0, use_limits=False)
    bpy.context.view_layer.update()
    paths.refresh(sc)
    bpy.context.view_layer.update()
    s.sea_cutaway = True
    cam = cams.add_camera(sc, "ISO", 30.0, name="Guide sea")
    cam.matrix_world = sea.view_matrix(sc, it)
    sc.camera = cam
    bpy.context.view_layer.update()
    mod("blender.sea_cut").fit_now(sc)          # task 0532d: the cut-away fitted so this camera sees the touch-down
    mod("blender.sea_cut").redraw(sc)
    log("seen", f"{mod('blender.sea_cut').seen(sc):.3f}")
    name = "view_ocean_floor" if floor else "view_sea_cutaway"
    if floor:
        from mathutils import Matrix, Vector
        s.sea_floor_kind, s.sea_floor = "BOULDERS", True
        eye, look = Vector((-14.0, -9.0, -8.0)), Vector((-23.0, 1.0, -15.0))
        cam.matrix_world = Matrix.Translation(eye) @ (look - eye).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        cam.data.lens = 26.0
    s.out_format, s.out_custom_w, s.out_custom_h, s.use_gpu, s.out_folder = "custom", 1100, 620, False, SCRATCH
    mod("blender.render").apply_output(sc, s)
    t = time.time()
    assert bpy.ops.fresing.render(quality="preview") == {"FINISHED"}
    log("render", f"{time.time() - t:.0f} s")
    out = os.path.join(OUT, name + ".jpg")
    subprocess.run(["convert", s.last_render, "-strip", "-quality", "86", out], check=True)
    log("saved", name, f"{os.path.getsize(out) // 1024} KB")


if MODE in ("sea", "ocean_floor"):
    try:
        render_sea(floor=MODE == "ocean_floor")
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "vehicle_cab":
    render_vehicle_cab()
elif MODE == "vehicle_tyres":
    render_vehicle_tyres()
elif MODE == "vehicle":
    try:
        render_vehicle()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "tracks":
    try:
        render_tracks()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE in ("spools", "spools_full"):
    try:
        render_spools(full=MODE == "spools_full")
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "screens":
    try:
        render_screen()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "operator":
    try:
        render_operator()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "people":
    try:
        render_people()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "avoid":
    try:
        render_avoid()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "ground_cut":
    try:
        render_ground_cut()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE in ("soil", "soil_look"):
    try:
        render_soil(MODE == "soil_look")
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "drive_ship":
    try:
        render_drive_ship()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "slot":
    try:
        render_slot()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "kinds":
    try:
        render_kinds()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "cable_lift":
    try:
        render_cable_lift()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "ground_cables":
    try:
        render_ground_cables()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "cables":
    try:
        render_cables()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "drawn":
    try:
        render_drawn()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE == "flex":
    try:
        render_flex()
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
elif MODE in ("render", "looks", "decals", "cutaway"):
    try:
        render_looks() if MODE == "looks" else render_crane(with_decals=MODE == "decals", with_cut=MODE == "cutaway")
    except Exception:
        log("ERROR", traceback.format_exc())
        sys.exit(1)
else:
    bpy.context.preferences.view.ui_scale = float(os.environ.get("GUIDE_SCALE", "1.0" if MODE in ("window", "hover", "lifting_camera") or MODE.endswith("_view") else "1.5"))
    bpy.context.preferences.system.use_region_overlap = False      # side panel on a plain background
    bpy.app.timers.register(driver, first_interval=4.0, persistent=True)
