"""Study 0635 prototype: the pictures (Blender 5.2.3 as a Python module, Cycles on the processor – web machine, 4 cores,
no graphics card).

    ~/venv/bin/python shots.py sheet            # 7 kinds x seeds 1-3 x (simplified, detailed, detailed without roof)
    ~/venv/bin/python shots.py sizes            # one kind at S / M / L
    ~/venv/bin/python shots.py edit             # a generated hall, then a wall moved and a door added
    ~/venv/bin/python shots.py one fabrication M 3 full

The looks are quick stand-ins made here (stripes for cladding, Blender's brick texture, plain colours) – NOT 0621's
workshop looks; nothing is taken from the app.
"""

from __future__ import annotations

import importlib.util
import json
import math
import os
import sys
import time

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import build as B  # noqa: E402
import checks as C  # noqa: E402
import workshop_gen as G  # noqa: E402
from kinds import KINDS, ORDER  # noqa: E402

OUT = os.path.join(HERE, "..", "img", "tiles")
DATA = os.path.join(HERE, "..", "data")


def load_outdoor():
    """0311 / 0571's outdoor prototype (its scene helpers: sky, sun, camera, render with statistics)."""
    d = os.path.join(HERE, "..", "..", "0571", "outdoor_proto")
    if d not in sys.path:
        sys.path.append(d)
    spec = importlib.util.spec_from_file_location("outdoor_scene", os.path.join(d, "scene.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


OS = load_outdoor()

# ----------------------------------------------------------------------------------------------------------------------
# stand-in looks
# ----------------------------------------------------------------------------------------------------------------------

COL = {
    "metal_grey": (0.36, 0.38, 0.40), "metal_blue": (0.09, 0.19, 0.34), "metal_green": (0.10, 0.24, 0.14),
    "metal_white": (0.78, 0.79, 0.78), "sandwich_white": (0.82, 0.83, 0.82), "timber_boards": (0.30, 0.17, 0.08),
    "brick_red": (0.36, 0.11, 0.07), "brick_yellow": (0.55, 0.42, 0.22),
    "roof_sheet_grey": (0.42, 0.44, 0.46), "roof_sheet_red": (0.36, 0.10, 0.07), "roof_felt": (0.06, 0.06, 0.065),
    "roof_membrane": (0.50, 0.51, 0.52), "roof_fibre_cement": (0.48, 0.48, 0.45),
    "door_grey": (0.45, 0.47, 0.48), "door_blue": (0.05, 0.16, 0.36), "door_green": (0.05, 0.25, 0.12),
    "door_red": (0.45, 0.05, 0.04), "door_white": (0.80, 0.80, 0.78),
    "metal_red": (0.42, 0.07, 0.05), "metal_orange": (0.75, 0.25, 0.03),
}
PLAIN = {   # key: (colour, roughness, metallic)
    "wall_in": ((0.74, 0.75, 0.74), 0.6, 0.0), "roof_in": ((0.70, 0.71, 0.70), 0.6, 0.0),
    "plinth": ((0.42, 0.42, 0.40), 0.85, 0.0), "frame": ((0.30, 0.31, 0.32), 0.45, 0.6),
    "glassframe": ((0.85, 0.85, 0.84), 0.4, 0.0), "galv": ((0.60, 0.62, 0.63), 0.4, 0.8),
    "steel": ((0.30, 0.38, 0.46), 0.5, 0.2), "steel_dark": ((0.07, 0.07, 0.08), 0.5, 0.5),
    "yellow": ((0.85, 0.55, 0.02), 0.45, 0.0), "crane_yellow": ((0.90, 0.60, 0.02), 0.4, 0.0),
    "gutter": ((0.10, 0.11, 0.12), 0.45, 0.4), "sign": ((0.90, 0.90, 0.88), 0.5, 0.0),
    "lamp_body": ((0.15, 0.15, 0.16), 0.4, 0.6), "rack_blue": ((0.03, 0.12, 0.40), 0.5, 0.2),
    "rack_orange": ((0.85, 0.25, 0.02), 0.5, 0.1), "wood": ((0.50, 0.36, 0.20), 0.75, 0.0),
    "load_a": ((0.55, 0.42, 0.27), 0.8, 0.0), "load_b": ((0.80, 0.80, 0.78), 0.35, 0.0),
    "load_c": ((0.10, 0.22, 0.42), 0.6, 0.0), "bin": ((0.08, 0.30, 0.14), 0.6, 0.0),
    "cabinet": ((0.22, 0.30, 0.40), 0.5, 0.2), "board": ((0.75, 0.72, 0.64), 0.7, 0.0),
    "screen": ((0.75, 0.12, 0.04), 0.5, 0.0), "rope": ((0.2, 0.2, 0.2), 0.4, 1.0),
    "rubber": ((0.03, 0.03, 0.03), 0.8, 0.0), "line_yellow": ((0.85, 0.65, 0.02), 0.6, 0.0),
    "floor:concrete": ((0.46, 0.46, 0.44), 0.7, 0.0), "floor:epoxy": ((0.36, 0.42, 0.40), 0.25, 0.0),
    "person": ((0.10, 0.16, 0.30), 0.7, 0.0), "skin": ((0.60, 0.42, 0.33), 0.6, 0.0),
    "hivis": ((0.90, 0.75, 0.02), 0.6, 0.0),
    # the dock mock-up
    "dock_concrete": ((0.48, 0.47, 0.44), 0.85, 0.0), "dock_floor": ((0.36, 0.36, 0.34), 0.8, 0.0),
    "dock_wet": ((0.20, 0.21, 0.20), 0.35, 0.0), "keel_wood": ((0.34, 0.22, 0.11), 0.8, 0.0),
    "hull_red": ((0.36, 0.06, 0.04), 0.55, 0.0), "hull_blue": ((0.03, 0.08, 0.20), 0.45, 0.0),
    "hull_white": ((0.85, 0.85, 0.83), 0.4, 0.0), "deck_green": ((0.10, 0.26, 0.16), 0.7, 0.0),
    "gate_steel": ((0.16, 0.20, 0.24), 0.55, 0.4), "crane_green": ((0.06, 0.30, 0.22), 0.45, 0.1),
    "crane_white": ((0.82, 0.82, 0.80), 0.45, 0.0), "rail": ((0.25, 0.22, 0.20), 0.5, 0.8),
    "asphalt": ((0.09, 0.09, 0.09), 0.9, 0.0), "paving": ((0.40, 0.40, 0.38), 0.85, 0.0),
}
_M: dict = {}


def _new(name):
    m = bpy.data.materials.new("FR35 " + name)
    m.use_nodes = True
    nt = m.node_tree
    return m, nt, nt.nodes.get("Principled BSDF")


def _coord(nt, expr: str):
    """A value from the world position: 'xy' = x + y (along any wall that runs along x or y), 'x', 'z'."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs[0])
    if expr == "xy":
        add = nt.nodes.new("ShaderNodeMath")
        nt.links.new(sep.outputs["X"], add.inputs[0])
        nt.links.new(sep.outputs["Y"], add.inputs[1])
        return add.outputs[0], sep
    return sep.outputs[expr.upper()], sep


def _math(nt, op, a, b=None):
    n = nt.nodes.new("ShaderNodeMath")
    n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            nt.links.new(v, n.inputs[i])
    return n.outputs[0]


def _ribs(nt, bsdf, coord, pitch, depth, colour, dark=0.75, rough=0.45, metal=0.3):
    """Profiled sheet: a trapezoid wave across ``coord`` as a bump and a slightly darker valley."""
    f = _math(nt, "FRACT", _math(nt, "DIVIDE", coord, pitch))
    tri = _math(nt, "MULTIPLY", _math(nt, "ABSOLUTE", _math(nt, "SUBTRACT", f, 0.5)), 2.0)
    trap = nt.nodes.new("ShaderNodeClamp")
    nt.links.new(_math(nt, "MULTIPLY", _math(nt, "SUBTRACT", tri, 0.3), 4.0), trap.inputs[0])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = depth
    nt.links.new(trap.outputs[0], bump.inputs["Height"])
    nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (*[c * dark for c in colour], 1)
    mix.inputs[7].default_value = (*colour, 1)
    nt.links.new(trap.outputs[0], mix.inputs[0])
    nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal


def mat(key: str):
    if key in _M:
        return _M[key]
    m, nt, bsdf = _new(key)
    kind, _, name = key.partition(":")
    col = COL.get(name, (0.5, 0.5, 0.5))
    if kind == "wall" and name.startswith("brick"):
        s, sep = _coord(nt, "xy")
        vec = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(s, vec.inputs[0])
        nt.links.new(sep.outputs["Z"], vec.inputs[1])
        br = nt.nodes.new("ShaderNodeTexBrick")
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Brick Width"].default_value = 0.22
        br.inputs["Row Height"].default_value = 0.075
        br.inputs["Mortar Size"].default_value = 0.012
        br.inputs["Color1"].default_value = (*col, 1)
        br.inputs["Color2"].default_value = (*[c * 0.7 for c in col], 1)
        br.inputs["Mortar"].default_value = (0.55, 0.53, 0.48, 1)
        nt.links.new(vec.outputs[0], br.inputs["Vector"])
        nt.links.new(br.outputs["Color"], bsdf.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.01
        nt.links.new(br.outputs["Fac"], bump.inputs["Height"])
        bump.invert = True
        nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
        bsdf.inputs["Roughness"].default_value = 0.85
    elif kind == "wall" and name == "timber_boards":
        s, _sep = _coord(nt, "xy")
        _ribs(nt, bsdf, s, 0.14, 0.012, col, dark=0.45, rough=0.8, metal=0.0)
    elif kind == "wall" and name == "sandwich_white":
        s, _sep = _coord(nt, "xy")
        _ribs(nt, bsdf, s, 1.0, 0.004, col, dark=0.9, rough=0.4, metal=0.2)
    elif kind == "wall":
        s, _sep = _coord(nt, "xy")
        _ribs(nt, bsdf, s, 0.25, 0.035, col)
    elif kind == "roof" and name in ("roof_sheet_grey", "roof_sheet_red", "roof_fibre_cement"):
        s, _sep = _coord(nt, "x")
        _ribs(nt, bsdf, s, 0.333 if name != "roof_fibre_cement" else 0.18, 0.04, col,
              rough=0.5 if name != "roof_fibre_cement" else 0.85, metal=0.3 if name != "roof_fibre_cement" else 0.0)
    elif kind == "roof":
        bsdf.inputs["Base Color"].default_value = (*col, 1)
        bsdf.inputs["Roughness"].default_value = 0.85
    elif kind == "slats":
        z, _sep = _coord(nt, "z")
        _ribs(nt, bsdf, z, 0.1, 0.012, col, dark=0.8, rough=0.4, metal=0.5)
    elif kind == "leaf":
        z, _sep = _coord(nt, "z")
        _ribs(nt, bsdf, z, 0.55, 0.006, col, dark=0.85, rough=0.45, metal=0.2)
    elif key == "glass":
        bsdf.inputs["Base Color"].default_value = (0.04, 0.07, 0.09, 1)
        bsdf.inputs["Roughness"].default_value = 0.06
        bsdf.inputs["Metallic"].default_value = 0.6
    elif key == "water":
        bsdf.inputs["Base Color"].default_value = (0.015, 0.045, 0.05, 1)
        bsdf.inputs["Roughness"].default_value = 0.08
        tc = nt.nodes.new("ShaderNodeNewGeometry")
        no = nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = 0.6
        no.inputs["Detail"].default_value = 5.0
        nt.links.new(tc.outputs["Position"], no.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Distance"].default_value = 0.25
        bump.inputs["Strength"].default_value = 0.35
        nt.links.new(no.outputs[0], bump.inputs["Height"])
        nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    elif key == "fence_mesh":
        bsdf.inputs["Base Color"].default_value = (0.45, 0.47, 0.48, 1)
        bsdf.inputs["Metallic"].default_value = 0.6
        bsdf.inputs["Alpha"].default_value = 0.3
    elif key == "skylight":
        bsdf.inputs["Base Color"].default_value = (0.80, 0.86, 0.88, 1)
        bsdf.inputs["Roughness"].default_value = 0.5
        bsdf.inputs["Transmission Weight"].default_value = 0.7
    elif key == "lamp_glow":
        bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.95, 0.85, 1)
        bsdf.inputs["Emission Strength"].default_value = 4.0
    elif key in ("ground", "floor:concrete", "plinth", "dock_concrete", "dock_floor", "asphalt", "paving"):
        base = PLAIN.get(key, ((0.16, 0.16, 0.155), 0.9, 0.0))
        tc = nt.nodes.new("ShaderNodeNewGeometry")
        no = nt.nodes.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = 0.9 if key in ("ground", "asphalt", "paving") else 1.2
        no.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Position"], no.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = (*[c * 0.8 for c in base[0]], 1)
        mix.inputs[7].default_value = (*[min(1, c * 1.15) for c in base[0]], 1)
        nt.links.new(no.outputs[0], mix.inputs[0])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = base[1]
    else:
        c, r, me = PLAIN.get(key, ((0.5, 0.5, 0.5), 0.5, 0.0))
        bsdf.inputs["Base Color"].default_value = (*c, 1)
        bsdf.inputs["Roughness"].default_value = r
        bsdf.inputs["Metallic"].default_value = me
    _M[key] = m
    return m


# ----------------------------------------------------------------------------------------------------------------------
# objects
# ----------------------------------------------------------------------------------------------------------------------

def write_mesh(name, part) -> bpy.types.Mesh:
    me = bpy.data.meshes.new(name)
    V = np.asarray(part.V, np.float32)
    sizes = np.array([len(f) for f in part.F], np.int32)
    starts = np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32)
    loops = np.fromiter((i for f in part.F for i in f), np.int32, count=int(sizes.sum()))
    me.vertices.add(len(V))
    me.vertices.foreach_set("co", V.ravel())
    me.loops.add(len(loops))
    me.loops.foreach_set("vertex_index", loops)
    me.polygons.add(len(part.F))
    me.polygons.foreach_set("loop_start", starts)
    keys = list(dict.fromkeys(part.M))
    for k in keys:
        me.materials.append(mat(k))
    idx = {k: i for i, k in enumerate(keys)}
    me.polygons.foreach_set("material_index", np.array([idx[k] for k in part.M], np.int32))
    me.update()
    me.validate(clean_customdata=False)
    return me


def clear():
    for ob in list(bpy.data.objects):
        if ob.type != "LIGHT" and ob.type != "CAMERA":
            bpy.data.objects.remove(ob)
    for me in list(bpy.data.meshes):
        if me.users == 0:
            bpy.data.meshes.remove(me)


def add_parts(parts: dict, prefix="FR35 ", hide=(), at=(0, 0, 0), turn=0.0, parent=None) -> list:
    obs = []
    for name, part in parts.items():
        if not part.F or any(name.startswith(h) for h in hide):
            continue
        ob = bpy.data.objects.new(prefix + name, write_mesh(prefix + name, part))
        bpy.context.scene.collection.objects.link(ob)
        if parent is not None:
            ob.parent = parent
        else:
            ob.location = at
            ob.rotation_euler = (0, 0, turn)
        obs.append(ob)
    return obs


def person_part(x, y, face=0.0):
    p = B.Part("person")
    B.box(p, (x - 0.09, y, 0.43), (0.14, 0.16, 0.86), "person")
    B.box(p, (x + 0.09, y, 0.43), (0.14, 0.16, 0.86), "person")
    B.box(p, (x, y, 1.16), (0.40, 0.22, 0.60), "hivis")
    B.box(p, (x - 0.25, y, 1.12), (0.09, 0.10, 0.62), "hivis")
    B.box(p, (x + 0.25, y, 1.12), (0.09, 0.10, 0.62), "hivis")
    B.cylinder(p, (x, y, 1.50), (x, y, 1.75), 0.10, "skin", n=10)
    return p


def ground(size=600.0, z=-0.02, key="ground"):
    p = B.Part("ground")
    p.face([(-size, -size, z), (size, -size, z), (size, size, z), (-size, size, z)], key)
    return p


def frame_camera(cam, pts, direction, margin=1.06):
    """Put the camera along ``direction`` (from the target towards the camera) so that all points fit."""
    import mathutils
    d = mathutils.Vector(direction).normalized()
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (-d).to_track_quat("-Z", "Y")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    loc, _s = cam.camera_fit_coords(dg, [c for p in pts for c in p])
    centre = mathutils.Vector(np.mean(np.asarray(pts), 0))
    cam.location = centre + (mathutils.Vector(loc) - centre) * margin
    cam.data.clip_end = 5000


def bbox_points(d, extra_z=0.0):
    xs = [v[0] for v in d["nodes"].values()]
    ys = [v[1] for v in d["nodes"].values()]
    top = 0.0
    for r in d["rooms"]:
        x0, x1, y0, y1 = G.room_rect(d, r)
        h = r["eaves"] + (math.tan(math.radians(r["pitch"])) * (y1 - y0) / 2 + 0.3 if r["roof"] == "pitched" else 0.7)
        top = max(top, h)
    top += extra_z
    return [(x, y, z) for x in (min(xs) - 0.6, max(xs) + 0.6) for y in (min(ys) - 0.6, max(ys) + 0.6) for z in (0, top)]


def main_door(d):
    for o in d["openings"]:
        if o["kind"] not in ("window", "door"):
            return o
    return next((o for o in d["openings"] if o["kind"] != "window"), None)


def setup(w=640, h=400, samples=40):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    _M.clear()
    sc = bpy.context.scene
    OS._MATS.clear()
    OS.setup_render(sc, w, h, samples, sun=(36.0, 240.0))
    sky = [n for n in sc.world.node_tree.nodes if n.type == "TEX_SKY"][0]
    sky.sun_disc = True                 # the sky's own sun lights the scene: sun and sky in their real balance
    sc.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.10
    bpy.data.objects["FR sun"].data.energy = 0.0
    sc.view_settings.exposure = -1.8
    sc.view_settings.use_white_balance = True
    sc.view_settings.white_balance_temperature = 6500
    sc.cycles.max_bounces = 5
    sc.render.threads_mode = "AUTO"
    return sc


def shoot(d, detail, view, path, tm, frame=None):
    """One tile: build, place, render. view = "out" | "open" (roof off, from above)."""
    clear()
    t = time.perf_counter()
    parts = B.parts(d, detail)
    tm["geometry_s"] = round(time.perf_counter() - t, 4)
    tm["triangles"] = B.triangles(parts)
    t = time.perf_counter()
    add_parts(parts, hide=("roof",) if view == "open" else ())
    add_parts({"ground": ground()})
    o = main_door(d)
    if o is not None:
        dv = G.derive(d)
        c, u, n, tt, _sh = B._inside_dir(d, dv, o)
        q = c - n * (tt / 2 + 1.6) + u * (o["width"] / 2 + 0.9)
        add_parts({"person": person_part(q[0], q[1])})
    tm["objects_s"] = round(time.perf_counter() - t, 4)
    cam = OS.camera("FR35 cam", (0, -10, 5), (0, 0, 0), 35.0)
    front = d.get("front", "gable")
    if view == "open":
        direction = (-0.45, -0.62, 0.95) if front == "gable" else (-0.3, -0.7, 0.95)
    else:
        direction = (-0.80, -0.58, 0.30) if front == "gable" else (-0.50, -0.85, 0.30)
    frame_camera(cam, bbox_points(frame or d), direction)
    tm["render_s"] = round(OS.render(path), 2)
    return tm


def cmd_sheet(kinds=ORDER, seeds=(1, 2, 3), size="M", tag="sheet"):
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    setup()
    rows = []
    for kind in kinds:
        for seed in seeds:
            d = G.generate(kind, size, seed)
            assert not C.problems(d), C.problems(d)
            for detail, view in (("simple", "out"), ("full", "out"), ("full", "open")):
                name = f"{kind}_{size}_{seed}_{detail}_{view}.jpg"
                tm = {"kind": kind, "size": size, "seed": seed, "detail": detail, "view": view, "file": name}
                shoot(d, detail, view, os.path.join(OUT, name), tm)
                xs = [v[0] for v in d["nodes"].values()]
                ys = [v[1] for v in d["nodes"].values()]
                tm.update(length=max(xs), width=max(ys), eaves=d["rooms"][0]["eaves"], rooms=len(d["rooms"]),
                          openings=len(d["openings"]), cranes=len(d["cranes"]), mezzanines=len(d["mezzanines"]),
                          things=len(d["things"]), walls=d["walls"][0]["material"],
                          roof=d["rooms"][0]["roof"], roof_material=d["rooms"][0]["roof_material"],
                          crane_t=[c["capacity_t"] for c in d["cranes"]], dict_bytes=len(json.dumps(d)))
                rows.append(tm)
                print(json.dumps(tm), flush=True)
    with open(os.path.join(DATA, f"{tag}.json"), "w") as f:
        json.dump(rows, f, indent=1)


def cmd_sizes():
    os.makedirs(OUT, exist_ok=True)
    setup()
    rows = []
    for kind, seed in (("fabrication", 4), ("warehouse", 4)):
        for size in "SML":
            d = G.generate(kind, size, seed)
            for detail, view in (("full", "out"), ("full", "open")):
                name = f"{kind}_{size}_{seed}_{detail}_{view}.jpg"
                tm = {"kind": kind, "size": size, "seed": seed, "detail": detail, "view": view, "file": name}
                shoot(d, detail, view, os.path.join(OUT, name), tm)
                xs = [v[0] for v in d["nodes"].values()]
                ys = [v[1] for v in d["nodes"].values()]
                tm.update(length=max(xs), width=max(ys), eaves=d["rooms"][0]["eaves"])
                rows.append(tm)
                print(json.dumps(tm), flush=True)
    with open(os.path.join(DATA, "sizes.json"), "w") as f:
        json.dump(rows, f, indent=1)


def dock_scene(d, detail="full"):
    import dock as K
    clear()
    t = time.perf_counter()
    ps = K.parts(d, detail)
    vp = K.vessel_part(d["vessel"], detail)
    pump = B.parts(d["pump_house"]["workshop"], detail)
    tm = {"geometry_s": round(time.perf_counter() - t, 4), "triangles": K.triangles(ps) + vp.tris() + B.triangles(pump),
          "vessel_triangles": vp.tris()}
    t = time.perf_counter()
    add_parts(ps, prefix="FR35 dock ")
    xs, zk = K.vessel_place(d)
    add_parts({"vessel": vp}, at=(xs, 0.0, zk), turn=math.pi)
    px, py, turn = K.pump_place(d)
    add_parts(pump, prefix="FR35 pump ", at=(px, py, 0.0), turn=turn)
    b = d["basin"]
    fw = K.floor_width(d)
    people = {"p1": person_part(b["length"] * 0.35, -fw / 2 + 2.5), "p2": person_part(b["length"] * 0.5, b["width"] / 2 + 4.0)}
    add_parts({"p1": people["p1"]}, at=(0, 0, -b["depth"]))
    add_parts({"p2": people["p2"]})
    tm["objects_s"] = round(time.perf_counter() - t, 4)
    return tm


def cmd_dock(seeds=((("M", 1)), ("S", 2), ("L", 3), ("M", 4))):
    import dock as K
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    rows = []
    for size, seed in seeds:
        d = K.generate(size, seed)
        assert not K.problems(d), K.problems(d)
        b, v = d["basin"], d["vessel"]
        for detail, view in (("full", "over"), ("simple", "over"), ("full", "floor")):
            if view != "over" and (size, seed) != seeds[0]:
                continue
            if detail == "simple" and (size, seed) != seeds[0]:
                continue
            setup(960, 540, 48)
            tm = {"size": size, "seed": seed, "detail": detail, "view": view}
            tm.update(dock_scene(d, detail))
            L, W, D = b["length"], b["width"], b["depth"]
            if view == "over":
                cam = OS.camera("FR35 cam", (0, -10, 5), (0, 0, 0), 32.0)
                top = max([c["portal"] + c["jib"] * 0.75 for c in d["cranes"]] + [v["depth"] + 16.0 - D])
                pts = [(x, y, z) for x in (-2.0, L + 9.0) for y in (-W / 2 - 4, W / 2 + 4) for z in (-D, top * 0.8)]
                frame_camera(cam, pts, (-0.66, -0.6, 0.45), margin=0.97)
            else:
                xs, zk = K.vessel_place(d)
                bow = xs - v["length"]
                OS.camera("FR35 cam", (bow - 14.0, -K.floor_width(d) / 2 + 2.2, -D + 1.7),
                          (bow + v["length"] * 0.25, 1.0, -D + v["depth"] * 0.75), 20.0)
            name = f"dock_{size}_{seed}_{detail}_{view}.jpg"
            tm["file"] = name
            tm["render_s"] = round(OS.render(os.path.join(OUT, name)), 2)
            tm.update(length=L, width=W, depth=D, walls=b["walls"], steps=b["steps"], gate=d["gate"]["kind"],
                      vessel=[v["length"], v["beam"], v["depth"]], cranes=len(d["cranes"]),
                      keel_blocks=int(v["length"] * 0.86 / d["blocks"]["keel_spacing"]), dict_bytes=len(json.dumps(d)))
            rows.append(tm)
            print(json.dumps(tm), flush=True)
    with open(os.path.join(DATA, "dock.json"), "w") as f:
        json.dump(rows, f, indent=1)


def cmd_edit():
    """A generated hall, then changed by hand: the front gable pushed out one bay, a door added in the new bay."""
    import edit as E
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    d0 = G.generate("fabrication", "M", 3)
    d1 = E.move_wall(d0, "D", "A", 6.0)
    at = E.free_bay_spot(d1, "A", "B", 4.5, near=3.0)
    d2 = E.add_opening(d1, "A", "B", at, 4.5, 5.0, 0.0, "sectional")
    d3 = E.move_wall(d0, "D", "A", 2.5)
    assert not C.problems(d0) and not C.problems(d2), C.problems(d2)
    t = time.perf_counter()
    ps = B.parts(d2)
    rebuild = time.perf_counter() - t
    touched = sorted(B.changed_parts(d2, "A") | B.changed_parts(d2, "D"))
    row = {"before": E.counts(d0), "after_wall": E.counts(d1), "after_door": E.counts(d2), "door_at": at,
           "settings_changed": len(E.diff(d0, d2)), "settings_total": len(E.diff({}, d0)),
           "parts_total": len(ps), "parts_rewritten": len([p for p in touched if p in ps]),
           "rebuild_all_s": round(rebuild, 3), "triangles_before": B.triangles(B.parts(d0)),
           "triangles_after": B.triangles(ps),
           "odd_move": {"by_m": 2.5, "counts": E.counts(d3), "problems": C.problems(d3)}}
    setup()
    for tag, d in (("before", d0), ("after", d2)):
        for view in ("out", "open"):
            name = f"edit_{tag}_{view}.jpg"
            tm = {}
            shoot(d, "full", view, os.path.join(OUT, name), tm, frame=d2)
            row[f"{tag}_{view}"] = tm
    print(json.dumps(row), flush=True)
    with open(os.path.join(DATA, "edit.json"), "w") as f:
        json.dump(row, f, indent=1)


def area_scene(a, detail="full"):
    import area_gen as A
    TR = OS.TR
    tm = {}
    t = time.perf_counter()
    T, info = A.replay(a)
    tm["replay_s"] = round(time.perf_counter() - t, 3)
    t = time.perf_counter()
    attrs = {OS.LAYER_ATTR + k: arr for k, arr in T.layers.items() if arr.max() > 0.01}
    for kind in ("tree", "bush", "rock", "grass"):
        attrs[OS.SCATTER_ATTR + kind] = T.density(kind)
    V = T.verts()
    me = OS.grid_mesh("FR terrain", V, T.grid_faces(), attrs, V[:, :2])
    used = [k for k in TR.LAYERS if (OS.LAYER_ATTR + k) in attrs]
    if "grass" in used:
        used.remove("grass")
        used.insert(0, "grass")
    me.materials.append(OS.ground_material(used, "PROC", None))
    terrain = OS.new_ob("FR terrain", me)
    hb = T.half
    k = np.arange(0, T.n - 1, 4)
    border = np.concatenate([np.stack([T.xs[k], np.full(len(k), -hb)], 1), np.stack([np.full(len(k), hb), T.xs[k]], 1),
                             np.stack([T.xs[::-1][k], np.full(len(k), hb)], 1),
                             np.stack([np.full(len(k), -hb), T.xs[::-1][k]], 1)])
    zb = T.sample(border[:, 0], border[:, 1])
    m = len(border)
    Vr = np.concatenate([np.column_stack([border, zb]), np.column_stack([border * (3000.0 / hb), zb * 0.0 + np.minimum(zb, 0.0)])])
    Fr = np.array([(i, m + i, m + (i + 1) % m, (i + 1) % m) for i in range(m)])
    fm = OS.grid_mesh("FR far ground", Vr, Fr, {OS.LAYER_ATTR + "grass": np.ones(len(Vr))}, Vr[:, :2])
    fm.materials.append(OS.ground_material(["grass"], "PROC", None))
    OS.new_ob("FR far ground", fm)
    mats = OS.scene_mats()
    for n, rd in enumerate(info["roads"]):
        RV, RF, UV, nrm, _along = TR.ribbon(rd["line"], rd["width"])
        rme = OS.grid_mesh(f"FR road {n}", RV, RF, {}, UV)
        rme.materials.append(OS.road_material())
        OS.new_ob(f"FR road {n}", rme)
        for side in (-1, 1):
            KV, KF = TR.kerb_profile(rd["line"], nrm, rd["width"], side)
            kme = OS.grid_mesh(f"FR kerb {n} {side}", KV, KF, {})
            kme.polygons.foreach_set("use_smooth", np.zeros(len(KF), bool))
            kme.materials.append(mats["kerb"]())
            OS.new_ob(f"FR kerb {n} {side}", kme)
    if T.water_level is not None:
        if a.get("edge"):
            wp = B.Part("sea")
            y = a["edge"]["y"]
            wp.face([(-3000, -3000, T.water_level), (3000, -3000, T.water_level), (3000, y - 0.02, T.water_level),
                     (-3000, y - 0.02, T.water_level)], "water")
            add_parts({"sea": wp})
        else:
            dep = T.depth()
            wet = dep > -0.6
            rows = np.where(wet.any(1))[0]
            cols = np.where(wet.any(0))[0]
            if len(rows) and len(cols):
                r0, r1, c0, c1 = rows[0], rows[-1] + 1, cols[0], cols[-1] + 1
                X, Y = T.X[r0:r1, c0:c1], T.Y[r0:r1, c0:c1]
                n_r, n_c = X.shape
                WV = np.stack([X.ravel(), Y.ravel(), np.full(X.size, T.water_level)], 1)
                i = np.arange(n_r - 1)[:, None] * n_c + np.arange(n_c - 1)[None, :]
                WF = np.stack([i.ravel(), i.ravel() + 1, i.ravel() + n_c + 1, i.ravel() + n_c], 1)
                keep = wet[r0:r1, c0:c1][:-1, :-1].ravel() | wet[r0:r1, c0:c1][1:, 1:].ravel()
                wme = OS.grid_mesh("FR water", WV, WF[keep], {"fr_depth": np.clip(dep[r0:r1, c0:c1], 0, None).ravel()})
                wme.materials.append(OS.water_material())
                OS.new_ob("FR water", wme)
    tris = 0
    for n, (b, bi) in enumerate(zip(a["buildings"], info["buildings"])):
        ps = B.parts(b["workshop"], detail)
        tris += B.triangles(ps)
        add_parts(ps, prefix=f"FR35 b{n} ", at=(b["at"][0], b["at"][1], bi["z"] + 0.03), turn=math.radians(b["turn"]))
    pp = A.props_part(a, T, detail)
    tris += A.triangles(pp)
    add_parts(pp, prefix="FR35 area ")
    b0 = a["buildings"][0]
    px, py = A.door_point(b0, 2.5)
    add_parts({"person": person_part(px + 1.2, py + 0.8)}, at=(0, 0, float(T.sample(px, py))))
    tm["objects_s"] = round(time.perf_counter() - t, 3)
    tm["building_and_prop_triangles"] = tris
    tm["terrain_vertices"] = len(V)
    tm["pads"] = info["pads"]
    return T, info, terrain, tm


def cmd_area(jobs=None):
    import area_gen as A
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(DATA, exist_ok=True)
    jobs = jobs or [("yard", 1, "over"), ("yard", 1, "eye"), ("yard", 2, "over"), ("quay", 1, "over"),
                    ("quay", 1, "eye"), ("quay", 2, "over"), ("field", 2, "over"), ("field", 2, "eye"),
                    ("field", 3, "over")]
    rows = []
    for kind, seed, view in jobs:
        a = A.generate(kind, "M", seed)
        setup(960, 540, 48)
        T, info, terrain, tm = area_scene(a)
        assert not A.problems(a, T, info), A.problems(a, T, info)
        tm.update(kind=kind, seed=seed, view=view, strokes=len(a["strokes"]), props=len(a["props"]),
                  buildings=[b["workshop"]["name"] for b in a["buildings"]], dict_bytes=len(json.dumps(a)))
        x0, x1, y0, y1 = info["buildings"][0]["box"]
        z0 = info["buildings"][0]["z"]
        top = z0 + max(r["eaves"] for r in a["buildings"][0]["workshop"]["rooms"]) + 3.0
        cam = OS.camera("FR35 cam", (0, -10, 5), (0, 0, 0), 32.0)
        if view == "over":
            if kind == "yard":
                fx0, fx1, fy0, fy1 = next(p["rect"] for p in a["props"] if p["kind"] == "fence")
                pts = [(x, y, z) for x in (fx0 - 8, fx1 + 2) for y in (fy0 - 2, fy1 + 2) for z in (z0, top)]
                frame_camera(cam, pts, (-0.66, -0.58, 0.47), margin=0.98)
            elif kind == "quay":
                yq = a["edge"]["y"]
                pts = [(x, y, z) for x in (x0 - 30, x1 + 45) for y in (yq - 6, y1 + 4) for z in (-3.0, top + 8)]
                frame_camera(cam, pts, (0.5, -0.78, 0.36), margin=0.98)
            else:
                pts = [(x, y, z) for x in (x0 - 28, x1 + 28) for y in (y0 - 34, y1 + 14) for z in (z0 - 1, top + 2)]
                frame_camera(cam, pts, (-0.3, -0.9, 0.3), margin=1.0)
        else:
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if kind == "yard":
                fx0, fx1, fy0, fy1 = next(p["rect"] for p in a["props"] if p["kind"] == "fence")
                loc = (fx0 + 6.0, fy0 + 10.0)
            elif kind == "quay":
                loc = (x1 + 42.0, a["edge"]["y"] + 7.0)
            else:
                loc = (cx - 26.0, y0 - 24.0)
            cam = OS.camera("FR35 cam", (loc[0], loc[1], float(T.sample(*loc)) + 1.7), (cx, cy, z0 + (top - z0) * 0.4), 24.0)
        t = time.perf_counter()
        src = OS.make_sources()
        OS.add_scatter(terrain, src, cam)
        bpy.context.view_layer.update()
        tm["scatter_s"] = round(time.perf_counter() - t, 2)
        tm["instances"] = OS.instance_counts()
        name = f"area_{kind}_{seed}_{view}.jpg"
        tm["file"] = name
        tm["render_s"] = round(OS.render(os.path.join(OUT, name)), 2)
        rows.append(tm)
        print(json.dumps(tm), flush=True)
        with open(os.path.join(DATA, "area.json"), "w") as f:
            json.dump(rows, f, indent=1)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[0] == "sheet":
        cmd_sheet()
    elif a[0] == "sizes":
        cmd_sizes()
    elif a[0] == "dock":
        cmd_dock()
    elif a[0] == "edit":
        cmd_edit()
    elif a[0] == "area":
        cmd_area()
    elif a[0] == "area1":
        cmd_area([(a[1], int(a[2]), a[3])])
    elif a[0] == "dock1":
        cmd_dock(seeds=((a[1], int(a[2])),))
    elif a[0] == "one":
        setup(960, 600, 48)
        d = G.generate(a[1], a[2], int(a[3]))
        os.makedirs(OUT, exist_ok=True)
        for view in ("out", "open") if a[4] == "full" else ("out",):
            tm = {}
            shoot(d, a[4], view, os.path.join(OUT, f"one_{a[1]}_{a[2]}_{a[3]}_{a[4]}_{view}.jpg"), tm)
            print(tm)
