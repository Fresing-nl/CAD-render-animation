"""The page of task 0883e: frame, axles, wheels and what hangs on them, as pictures, and the measured steps in depth.

    ~/venv/bin/python tools/chassis_sheet.py --only 0/3          # a third of the pictures (three of these side by side: ~4 min on 4 cores)
    ~/venv/bin/python tools/chassis_sheet.py --only frame,tanks  # these pictures
    ~/venv/bin/python tools/chassis_sheet.py --page [--one FILE] # writes index.html from the pictures that are there; FILE = the same in one file
    ~/venv/bin/python tools/chassis_sheet.py --depth             # the table "piece, in front of or behind its neighbour, mm, ours"

Grey pictures: one mid-grey for everything, a low sun from the side (the test of ``tasks/0885-simple-and-detailed-vehicles.md``).
"""
from __future__ import annotations

import argparse
import base64
import html
import math
import os
import re
import sys

import bpy  # noqa: F401 – first: it brings mathutils
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "tools")]
OUT = os.path.join(HERE, "tasks", "0883_page", "e")

from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import looks, modular, truck_frame as F  # noqa: E402

BARE = ("rails", "axle", "wheel")
ALL = (*BARE, "thing", "body")
SETS = [(m.id, m.label) for m in F.modules("axles")]


def truck(**k):
    """A truck with these choices on the smallest cab that carries them."""
    k = {"body": "flat", "left": [], "right": [], "behind": [], "rear": [], **k}
    for cab in ("long_round", "site"):
        try:
            sp = V.new("truck", design="truck_" + cab)
            for name in ("axles", "body"):                              # (these two first: the rest has to fit them)
                if name in k:
                    sp = V.change(sp, **{name: k[name]})
            return V.change(sp, **{a: b for a, b in k.items() if a not in ("axles", "body")})
        except ValueError as e:
            why = e
    raise why


def parts(sp, level="close", kinds=BARE, x=0.0, y=0.0):
    out = []
    for p in V.design_of(sp).frame.layout(sp).pieces():
        if p.kind in kinds or f"{p.kind}/{p.module.id}" in kinds:
            out += [q.moved(t=(x, y, 0)) for q in modular.placed(modular.model_of(p, level, False, F.BUDGET), p).parts]
    return out


def open_axles(**k):
    """The axles without wheels and without what covers them."""
    return [q for q in parts(truck(**k), kinds=("rails", "axle")) if not any(w in q.name for w in ("GUARD", "FLAP", "FENDER"))]


# --------------------------------------------------------------------------------------------- pictures
def scene(w=1300, h=760):
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    s = bpy.context.scene
    s.world = bpy.data.worlds.new("w")
    s.world.use_nodes = True
    bg = next(n for n in s.world.node_tree.nodes if n.bl_idname == "ShaderNodeBackground")
    bg.inputs[0].default_value, bg.inputs[1].default_value = (.75, .82, .9, 1), .55
    r = s.render
    r.engine = "CYCLES"
    s.cycles.samples, s.cycles.use_denoising, s.cycles.max_bounces = 24, True, 4
    r.resolution_x, r.resolution_y, r.image_settings.file_format, r.image_settings.quality = w, h, "JPEG", 84
    s.view_settings.view_transform = "Standard"
    return s


def material(key, grey):
    m = bpy.data.materials.new("grey" if grey else key)
    m.use_nodes = True
    b = next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled")
    c, rough, metal = (.32, .32, .32), .6, 0
    if not grey:
        c, rough, metal = {"body": ((.05, .12, .30), .35, 0), "rubber": ((.022, .022, .023), .8, 0)}.get(key) or looks.PLAIN.get(key, ((.018, .018, .018), .5, 0))[:3]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (*c, 1), rough, metal
    return m


def show(s, ps, grey=False):
    mats = sorted({p.mat for p in ps}) if not grey else ["grey"]
    n = np.cumsum([0, *[len(p.V) for p in ps]])
    P, T, N = np.concatenate([p.V for p in ps]), np.concatenate([p.T + k for p, k in zip(ps, n)]), np.concatenate([p.N for p in ps])
    me = bpy.data.meshes.new("truck")
    me.vertices.add(len(P)), me.loops.add(3 * len(T)), me.polygons.add(len(T))
    me.vertices.foreach_set("co", P.astype("f4").ravel()), me.loops.foreach_set("vertex_index", T.astype("i4").ravel())
    me.polygons.foreach_set("loop_start", np.arange(0, 3 * len(T), 3, dtype="i4"))
    for k in mats:
        me.materials.append(material(k, grey))
    me.polygons.foreach_set("material_index", np.concatenate([np.full(len(p.T), 0 if grey else mats.index(p.mat), "i4") for p in ps]))
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    me.update()
    me.normals_split_custom_set_from_vertices(N.tolist())
    s.collection.objects.link(bpy.data.objects.new("truck", me))


def shoot(s, path, at, aim, lens, low=False):
    """``low`` = the grey picture's sun: 14 degrees high, from the side."""
    from mathutils import Matrix, Vector
    for o in [o for o in s.collection.objects if o.name != "truck"]:
        bpy.data.objects.remove(o)
    at, aim = Vector(at), Vector(aim)
    if at.z > 0:
        me = bpy.data.meshes.new("road")
        me.from_pydata([(-90, -90, 0), (90, -90, 0), (90, 90, 0), (-90, 90, 0)], [], [(0, 1, 2, 3)])
        m = material("grey", True)
        next(n for n in m.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled").inputs["Base Color"].default_value = (.42, .42, .41, 1)
        me.materials.append(m)
        s.collection.objects.link(bpy.data.objects.new("road", me))
    next(n for n in s.world.node_tree.nodes if n.bl_idname == "ShaderNodeBackground").inputs[1].default_value = 1.5 if at.z < 0 else .40 if low else .6
    c = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    s.collection.objects.link(c)
    s.camera, c.data.lens, c.data.clip_end = c, lens, 500
    c.matrix_world = Matrix.Translation(at) @ (at - aim).to_track_quat("Z", "Y").to_matrix().to_4x4()
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    s.collection.objects.link(sun)
    sun.data.energy, sun.data.angle = 3.4, math.radians(1)
    d = Matrix.Rotation(math.radians(58 if low else 40), 3, "Z") @ Vector((at.x - aim.x, at.y - aim.y, 0)).normalized()
    e = math.radians(16 if low else 32)
    sun.matrix_world = (d * math.cos(e) + Vector((0, 0, math.sin(e)))).to_track_quat("Z", "Y").to_matrix().to_4x4()
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


FULL = {"axles": "6x2", "body": "tractor", "left": ["tank", "battery"], "right": ["silencer", "adblue"], "rear": ["lamps"]}


def wheels_row(level="close"):
    from fresing_render.core.vehicles.chassis.wheel import wheel
    out, shape = [], F.module("shape", "wheel")
    for k, (rim, tread, hubs, twin) in enumerate((("steel", "road", "plain", False), ("alloy", "road", "caps", False), ("painted", "road", "pointers", False), ("cover", "road", "plain", False), ("old", "winter", "plain", False), ("site", "site", "plain", True))):
        v = modular.values(shape, {}, {"tyre_r": .506, "tyre_w": .315, "rim_r": .2858, "rim": rim, "tread": tread, "twin": twin, "driven": False, "hubs": hubs}).at(level, False)
        out += [q.moved(t=(3.0 - 1.2 * k, 0, .506)) for q in wheel(v).parts]
    return out


def lengths():
    return [q for k, w in enumerate((3.8, 5.0, 6.4)) for q in parts(truck(axles="4x2", wheelbase=w), y=3.2 * (1 - k))]


def tanks():
    out = []
    for k, own in enumerate(({"litres": 300}, {"litres": 600}, {"litres": 1000}, {"style": "drum", "litres": 400}, {"style": "box", "litres": 400}, {"style": "plastic", "litres": 300})):
        m = F.module("thing", "tank")
        v = modular.values(m, own, {}).at("close", False)
        out += [q.moved(t=(3.4 - 2.7 * (k % 3), -.8 if k < 3 else -4.2, 1.0)) for q in m.make(v).parts]
    return out


PICTURES = {                                                            # name -> (parts, from, to, lens, grey, caption)
    "frame": (lengths, (4.4, 9.0, 5.2), (-2.5, .5, .4), 41, False, "One frame at three lengths: wheelbase 3.8, 5.0 and 6.4 m. Holes, bolts and cross members follow; nothing is stretched"),
    "frame_near": (lambda: parts(truck(axles="6x4")), (-3.0, 2.7, 2.6), (-4.6, 0, .75), 32, False, "From above: C rails with holes, cross members, pipes and cables, propeller shaft, air tanks, the stay that holds the axle"),
    "below": (lambda: parts(truck(axles="6x4")), (-1.7, 2.1, -2.3), (-4.4, 0, .5), 30, False, "From below: axle housings, shaft with its joints, bellows, brake cylinders, stabilisers"),
    "front_end": (lambda: parts(truck(axles="4x2")), (3.0, 2.5, 1.8), (.1, .1, .75), 42, False, "Front: engine, steering gear with its arm, and the cab's bearings: hinge in front, bearer behind"),
    **{f"set_{i}": ((lambda i=i: parts(truck(axles=i))), None, None, 85, False, label) for i, label in SETS},
    "axle_front": (lambda: parts(truck(axles="4x2"), kinds=("rails", "axle")), (2.1, 2.2, 1.0), (0, .15, .55), 40, False, "Steered front axle without its wheels: dropped beam, knuckle, brake, bellow, damper, rods"),
    "axle_rear": (lambda: open_axles(axles="4x2", wheelbase=4.5), (-6.4, 2.3, 1.0), (-4.45, .1, .62), 40, False, "Driven axle on four bellows, without its wheels and mudguards"),
    "axle_steel": (lambda: open_axles(axles="6x4", springs="steel"), (-2.9, 3.0, 1.0), (-4.75, .1, .60), 38, False, "Two driven axles on leaf springs: one pack a side, on a pin between them"),
    "lift_down": (lambda: parts(truck(axles="6x2_pusher", lift_axle="down")), (-1.6, 4.6, 1.1), (-4.3, .3, .55), 42, False, "Lifting axle down …"),
    "lift_up": (lambda: parts(truck(axles="6x2_pusher", lift_axle="up")), (-1.6, 4.6, 1.1), (-4.3, .3, .55), 42, False, "… and up: its wheels 8 cm above the road"),
    "wheels": (wheels_row, (.3, 7.4, 1.0), (0, 0, .50), 38, False, "Six rims: steel, aluminium with nut caps, painted with nut pointers, cover, the old one with winter tyre, site wheel with coarse tyre"),
    "wheels_grey": (wheels_row, (1.6, 7.4, 1.2), (.12, 0, .50), 36, True, "The same in grey"),
    "guard_three": (lambda: parts(truck(axles="6x4", guards="three")), (-7.6, 3.4, 1.7), (-4.9, .4, .65), 42, False, "Mudguards in three pieces"),
    "guard_round": (lambda: parts(truck(axles="6x4", guards="round")), (-7.6, 3.4, 1.7), (-4.9, .4, .65), 42, False, "Round, in one piece"),
    "guard_metal": (lambda: parts(truck(axles="6x4", guards="metal")), (-7.6, 3.4, 1.7), (-4.9, .4, .65), 42, False, "Sheet metal with tread plate"),
    "tanks": (tanks, (.4, 9.0, 3.4), (-.62, -1.6, .55), 34, False, "Tanks: 300, 600 and 1,000 l in aluminium; behind them round 400 l, steel box 400 l, plastic 300 l"),
    "side_left": (lambda: parts(truck(axles="4x2", body_length=7.2, left=["tank", "air_tanks", "spare"]), kinds=(*BARE, "thing")), (-.2, 4.7, 1.9), (-2.8, .5, .6), 38, False, "Fuel tank, two air tanks, spare wheel in its carrier"),
    "side_right": (lambda: parts(truck(axles="4x2", body_length=7.2, right=["battery", "adblue", "silencer", "toolbox"]), kinds=(*BARE, "thing")), (-4.4, -4.6, 1.8), (-2.5, -.5, .6), 38, False, "Battery box with its step, AdBlue, exhaust box with heat shield and low outlet, tool box"),
    "side_gas": (lambda: parts(truck(axles="4x2", body_length=7.2, left=["traction"], right=[["gas", {"length": 2.0}], "chocks", "side_guard"]), kinds=(*BARE, "thing")), (-4.8, -4.6, 2.2), (-2.6, -.4, .6), 38, False, "Gas bottles, wheel chocks, side guard in front of them; on the far side battery packs, and the motor in place of the engine"),
    "side_electric": (lambda: parts(truck(axles="4x2", body_length=7.2, left=["traction", "side_guard"], right=["skirts"]), kinds=(*BARE, "thing")), (.2, 4.7, 2.0), (-2.7, .4, .6), 38, False, "Electric: battery packs with their orange cables; the side guard fills only what is free"),
    "behind": (lambda: parts(truck(axles="4x2", body="tractor", behind=["stack", "intake"], left=["tank"]), kinds=ALL), (-4.6, 3.8, 3.1), (-1.6, 0, 1.75), 32, False, "Upright exhaust with its shield, raised air intake"),
    "hydrogen": (lambda: parts(truck(axles="6x2", body="tractor", behind=["hydrogen"]), kinds=ALL), (-5.4, 3.6, 2.9), (-1.6, 0, 1.6), 32, False, "Hydrogen bottles in a rack behind the cab"),
    "rack": (lambda: parts(truck(axles="4x2", behind=["rack", "spare_up"]), kinds=(*BARE, "thing")), (-4.2, 2.7, 2.4), (-1.4, 0, 1.4), 34, False, "Rack with chains, spare wheel upright"),
    "fifth": (lambda: parts(truck(axles="4x2", body="tractor", left=["tank"]), kinds=ALL), (-5.9, 1.9, 2.1), (-3.0, 0, 1.05), 44, False, "Fifth wheel on its plate: jaw, lever, ramps; catwalk, hoses on their post"),
    "fifth_slide": (lambda: parts(truck(axles="6x2", body="tractor", body_slide="slide"), kinds=ALL), (-5.9, 1.9, 2.3), (-3.0, 0, 1.05), 44, False, "The same on a slide with toothed rails"),
    "rear_high": (lambda: parts(truck(axles="4x2", rear=["lamps", "underrun", "drawbar"]), kinds=(*BARE, "thing")), None, None, 44, False, "Rear end: lamps on arms, underrun bar, drawbar coupling high"),
    "rear_low": (lambda: parts(truck(axles="4x2", rear=["lamps_round", "underrun", "drawbar_low"]), kinds=(*BARE, "thing")), None, None, 44, False, "Round lamps, coupling low on its frame"),
    "grey_close": (lambda: parts(truck(**FULL), kinds=ALL), (-7.8, 3.7, 2.1), (-3.3, 0, .7), 42, True, "Close-up, grey, low sun"),
    "grey_normal": (lambda: parts(truck(**FULL), "near", ALL), (-7.8, 3.7, 2.1), (-3.3, 0, .7), 42, True, "Normal, grey, low sun"),
    "grey_side_close": (lambda: parts(truck(**FULL), kinds=ALL), (-1.2, 6.4, 1.1), (-2.5, 0, .75), 38, True, "Close-up"),
    "grey_side_normal": (lambda: parts(truck(**FULL), "near", ALL), (-1.2, 6.4, 1.1), (-2.5, 0, .75), 38, True, "Normal"),
    "grey_below_close": (lambda: parts(truck(axles="6x4")), (-1.7, 2.1, -2.3), (-4.4, 0, .5), 30, True, "Close-up, from below"),
    "grey_below_normal": (lambda: parts(truck(axles="6x4"), "near"), (-1.7, 2.1, -2.3), (-4.4, 0, .5), 30, True, "Normal, from below"),
    "colour_normal": (lambda: parts(truck(**FULL), "near", ALL), (-12.0, 9.0, 2.4), (-2.9, 0, .7), 62, False, "Normal from 13 m, in colour"),
    "colour_light": (lambda: parts(truck(**FULL), "light", ALL), (-24.0, 20.0, 4.0), (-2.9, 0, .7), 60, False, "Traffic, from 30 m (it is meant for 25 to 120 m)"),
}
GROUPS = (("The frame", "frame", "frame frame_near below front_end"), ("Every axle set from the side", "sets", " ".join(f"set_{i}" for i, _l in SETS)), ("Axles and springs", "axles", "axle_front axle_rear axle_steel lift_down lift_up"),
          ("Wheels and tyres", "wheels", "wheels wheels_grey"), ("Mudguards", "guards", "guard_three guard_round guard_metal"), ("Tanks, boxes and what else hangs at the side", "side", "tanks side_left side_right side_gas side_electric"),
          ("Behind the cab", "behind", "behind hydrogen rack"), ("Fifth wheel", "fifth", "fifth fifth_slide"), ("Rear end and couplings", "rear", "rear_high rear_low"),
          ("The grey test and the levels", "grey", "grey_close grey_normal grey_side_close grey_side_normal grey_below_close grey_below_normal colour_normal colour_light"))
REAL = (("Volvo FM, sizes of frame, axles, tanks and boxes (PDF)", "https://stpi.it.volvo.com/STPIFiles/Volvo/ModelRange/fm64r3a_gbr_eng.pdf"),
        ("Scania, guide for body builders: frame, holes, mudguards (PDF)", "https://bodybuilder.scania.com/content/dam/bodybuilder/tbb-files/uk/quick-reference-guides/Bodybuilder_Quick_Reference_Guide_-_Mechanical.pdf"),
        ("Photo: a Scania chassis at a fair", "https://commons.wikimedia.org/wiki/File:Scania,_Nufam_2025,_Rheinstetten_(20250927-P1051049).jpg"),
        ("Photo: a bare truck frame from the side", "https://commons.wikimedia.org/wiki/File:2010_09_27_Hannover_163048_(8599699901).jpg"))


def draw(names):
    s, last = None, None
    for n in names:
        make, at, aim, lens, grey, _text = PICTURES[n]
        if n.startswith("set_"):
            lay = (lambda sp: V.design_of(sp).frame.layout(sp))(truck(axles=n[4:]))
            m = (lay.end + 1.0) / 2
            at, aim, lens = (m + 1.5, 24.0, 3.4), (m, 0, .60), 900 / (1.0 - lay.end) * .78
        elif n.startswith("rear_"):
            lay = (lambda sp: V.design_of(sp).frame.layout(sp))(truck(axles="4x2"))
            at, aim = (lay.end - 2.3, 1.5, 1.5), (lay.end + .1, .10, .68)
        s = scene(1300, 420 if n.startswith(("set_", "wheels")) else 760)
        show(s, make(), grey)
        shoot(s, os.path.join(OUT, n + ".jpg"), at, aim, lens, grey)
    del last


# --------------------------------------------------------------------------------------------- the steps in depth, measured on the shapes
def depth() -> list:
    """[(piece, its neighbour, real mm, where from, ours in mm)]"""
    sp = truck(axles="6x4")
    lay = V.design_of(sp).frame.layout(sp)
    ps = {}
    for p in lay.pieces():
        ps.setdefault(p.kind, []).append(modular.model_of(p, "close", False, F.BUDGET).parts)

    def pts(parts_, name, keep=None):
        P = np.concatenate([q.V for q in parts_ if q.name == name])
        return P if keep is None else P[keep(P)]

    def thing(i, own=None, **facts):
        m = F.module("thing", i)
        own = own or ({"litres": 600} if i == "tank" else {"length": 1.0} if any(f.id == "length" for f in m.fields) else {})
        return m.make(modular.values(m, own, {"length": 1.0, "frame_z": 1.015, "tyre_r": .506, "tyre_w": .315, "rim_r": .2858, **facts}).at("close", False)).parts
    rails, axle, front, twin = ps["rails"][0], ps["axle"][1], ps["wheel"][0], ps["wheel"][2]
    R = pts(rails, "CHASSIS RAIL")
    W = .425
    tank, batt, heat, guard, lamp, box = thing("tank"), thing("battery"), thing("silencer"), thing("side_guard"), thing("lamps"), thing("toolbox")
    mm = lambda a: round(float(a) * 1000)                                                               # noqa: E731
    top = lambda q, n: pts(q, n)[:, 1].max()                                                            # noqa: E731
    g = sorted((q.V for q in axle if q.name == "MUDGUARD" and q.V[:, 1].mean() > 0), key=lambda P: P[:, 2].mean())
    end = g[-1][:, 0].min()                                              # where the top piece meets the rear one
    step = g[-1][g[-1][:, 0] < end + .01][:, 2].max() - max(P[:, 2].max() for P in g[:-1] if P[:, 0].mean() < 0)
    rim, tyre = pts(front, "RIM"), pts(front, "TYRE")
    lens = min(q.V[:, 0].min() for q in lamp if q.name == "REAR LAMP")
    top_x = pts(tank, "FUEL TANK")[:, 0].max()
    fifth = F.module("body", "tractor")
    five = fifth.make(modular.values(fifth, {}, {"gap": .9}).at("close", False)).parts
    return [
        ("Rail, height", "–", "266 or 300", "Volvo sheet", mm(R[:, 2].max() - R[:, 2].min())),
        ("Rail, web and flange thickness", "–", "7 or 8", "Volvo sheet", 8),
        ("Rail's flange", "behind the web (the C opens to the middle)", "80 – 90", "photo", mm(W - np.abs(R[:, 1]).min())),
        ("Bolt heads of a cross member", "in front of the web", "12 – 16", "photo", mm(np.abs(pts(rails, "FRAME BOLT", lambda P: np.abs(P[:, 1]) < W + .02)[:, 1]).max() - W)),
        ("Bracket of an axle's arm", "in front of the web", "15 – 25", "photo", mm(np.abs(pts(axle, "SPRING HANGER")[:, 1]).max() - W)),
        ("Mudguard, top piece", "above the rear piece where they meet", "10 – 30", "photo", mm(step)),
        ("Tyre, blocks of the tread", "above the groove", "14 – 22 when new", "known, no sheet read", mm(np.hypot(pts(twin, "TREAD")[:, 0], pts(twin, "TREAD")[:, 2]).max() - np.hypot(pts(twin, "TYRE")[:, 0], pts(twin, "TYRE")[:, 2]).max())),
        ("Front wheel's nuts", "behind the tyre's wall", "0 – 40", "photo", mm(tyre[:, 1].max() - pts(front, "WHEEL NUTS")[:, 1].max())),
        ("Twin wheel's dish, face of the nuts", "behind the rim's edge", "130 – 170", "photo", mm(pts(twin, "RIM")[:, 1].max() - pts(twin, "WHEEL NUTS")[:, 1].min())),
        ("Hub of the driven axle", "in front of the dish", "120 – 160", "photo", mm(pts(twin, "HUB")[:, 1].max() - pts(twin, "WHEEL NUTS")[:, 1].min())),
        ("Tank's strap", "in front of the tank", "3 – 6", "photo", mm(top(tank, "TANK STRAP") - top(tank, "FUEL TANK"))),
        ("Tank's end", "behind its seam", "20 – 40", "photo", mm(top_x - pts(tank, "FUEL TANK END", lambda P: P[:, 0] > -.2)[:, 0].max())),
        ("Battery lid's latch", "in front of the lid", "15 – 30", "photo", mm(top(batt, "CATCH") - top(batt, "BATTERY BOX"))),
        ("Exhaust box's heat shield", "in front of the box", "15 – 30", "photo", mm(top(heat, "HEAT SHIELD") - top(heat, "SILENCER"))),
        ("Tool box's door", "in front of its frame, joint 5 round it", "8 – 15", "photo", mm(top(box, "TOOL BOX DOOR") - top(box, "TOOL BOX JOINT") if any(q.name == "TOOL BOX JOINT" for q in box) else top(box, "TOOL BOX DOOR") - 1.12)),
        ("Side guard", "behind the body's side", "at most 120", "UN R73", mm(1.275 - top(guard, "SIDE GUARD"))),
        ("Rear lamp's glass", "in front of its arm", "60 – 100", "photo", mm(-.012 - lens)),
        ("Fifth wheel's jaw", "below the plate", "20 – 40", "photo", mm(pts(five, "FIFTH WHEEL")[:, 2].max() - pts(five, "FIFTH WHEEL JAW")[:, 2].max())),
    ]


# --------------------------------------------------------------------------------------------- the page
def page(one=False) -> str:
    from vehicle_sheet import SCRIPT, STYLE
    esc = html.escape

    def src(n):
        if not one:
            return n + ".jpg"
        with open(os.path.join(OUT, n + ".jpg"), "rb") as f:
            return "data:image/jpeg;base64," + base64.b64encode(f.read()).decode()

    def fig(n):
        return f'<figure><img src="{src(n)}" alt="{esc(PICTURES[n][5])}" loading="lazy"><figcaption>{esc(PICTURES[n][5])}</figcaption></figure>'
    body = []
    for k, (title, key, names) in enumerate(GROUPS, 1):
        ns = names.split()
        cls = "two" if key != "wheels" else "wide"
        body.append(f'<section class="d"><label class="h"><input type="checkbox" value="{k}" data-id="{key}"><h2>{k}. {esc(title)}</h2></label><div class="{cls}">{"".join(fig(n) for n in ns)}</div>'
                    f'<input type="text" data-n="{k}" aria-label="Remark on {esc(title)}" placeholder="What should be different?"></section>')
    real = "".join(f'<li><a href="{u}">{esc(t)}</a></li>' for t, u in REAL)
    rows = "".join(f"<tr><td>{esc(a)}</td><td>{esc(b)}</td><td>{esc(str(c))}</td><td>{esc(d)}</td><td>{e}</td></tr>" for a, b, c, d, e in depth())
    more = """.two{display:grid;grid-template-columns:repeat(2,1fr);gap:14px;margin-bottom:14px}.wide{display:grid;gap:14px;margin-bottom:14px}table{border-collapse:collapse;width:100%;font-size:15px}td,th{text-align:left;padding:6px 10px;border-bottom:1px solid var(--line)}.t{overflow-x:auto}a{color:inherit}@media(max-width:800px){.two{grid-template-columns:1fr}}"""
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Truck chassis, axles, wheels and tanks</title><style>{STYLE}{more}</style></head><body>
<header class="band top"><div class="in"><h1>Truck chassis, axles, wheels and tanks</h1><p>Tick what is good. Write a remark where something should be different. Then press Copy my picks and paste it in the chat.</p>
<p>The cab is left out here: it comes from its own task. The bodies too.</p></div></header>
<main class="band"><div class="in">{"".join(body)}
<section class="d"><h2>The real ones beside it</h2><p>Links only. Volvo and Scania were looked at first; badge and name are our own.</p><ul>{real}</ul></section>
<section class="d"><h2>Steps in depth, measured</h2><p>"Ours" is measured on the shape. "Photo" is an estimate by eye from photographs, not a maker's number.</p><div class="t"><table><thead><tr><th>Piece</th><th>Where</th><th>Real, mm</th><th>From</th><th>Ours, mm</th></tr></thead><tbody>{rows}</tbody></table></div></section>
</div></main>
<div id="bar"><div class="in"><input type="text" id="note" aria-label="Note" placeholder="Anything else?"><button id="copy" type="button">Copy my picks</button><div id="out"></div></div></div>
<script>{SCRIPT.replace("__TASK__", "'0883e'")}</script></body></html>
"""


def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    a.add_argument("--only", default="")
    a.add_argument("--missing", action="store_true", help="only the pictures that are not there yet")
    a.add_argument("--page", action="store_true")
    a.add_argument("--one", default="")
    a.add_argument("--depth", action="store_true")
    o = a.parse_args()
    os.makedirs(OUT, exist_ok=True)
    if o.only:
        m = re.fullmatch(r"(\d+)/(\d+)", o.only)
        draw([n for n in list(PICTURES)[int(m[1])::int(m[2])] if not o.missing or not os.path.exists(os.path.join(OUT, n + ".jpg"))] if m else o.only.split(","))
    if o.depth:
        for r in depth():
            print("| " + " | ".join(str(c) for c in r) + " |")
    if o.page:
        with open(os.path.join(OUT, "index.html"), "w", encoding="utf-8") as f:
            f.write(page())
    if o.one:
        with open(o.one, "w", encoding="utf-8") as f:
            f.write(page(True))


if __name__ == "__main__":
    main()
