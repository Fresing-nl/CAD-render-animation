"""P0621 prototype: build a workshop of 0618's core in Blender with the looks of ``blender/maker_looks.py``, light it
(sky + sun, the lamps at ``lamp_points``) and render it from fixed cameras – or time it against the plain colours.

Run with the venv's bpy (no graphics card; Cycles on the processor):

    ~/venv/bin/python tasks/0621_prep/proto_render.py --out /tmp/p0621 --set hall --cams out,in --res 960 --samples 64
    ~/venv/bin/python tasks/0621_prep/proto_render.py --out /tmp/p0621 --time --res 480 --samples 32

``--set`` picks the wall / roof / floor choices (SETS); ``--plain`` renders the kinds' plain colours (the baseline the
time rule compares with). Writes <out>/<set>_<cam>.png and results.jsonl (seconds, triangles, materials, nodes).
Prototype only – the real 0621 builds through 0620's objects and the app's light looks.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))

import bpy  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Vector  # noqa: E402

from fresing_render.core import workshop as W  # noqa: E402
from fresing_render.core import workshop_looks as WL  # noqa: E402
from fresing_render.blender import maker_looks as ML  # noqa: E402

# the choice strings put in the workshop's settings (what the Workshop tab writes)
SETS = {
    "hall": dict(wall="sandwich RAL 9002", lining="liner", roof="trapezoid RAL 7016", shop_wall="sandwich RAL 9002",
                 floor_hall="concrete", floor_shop="epoxy"),
    "brick": dict(wall="brick red", lining="block", roof="trapezoid RAL 7016", shop_wall="brick red",
                  floor_hall="epoxy", floor_shop="epoxy_green"),
    "metal": dict(wall="trapezoid RAL 9006", lining="liner", roof="roof_sandwich RAL 9006",
                  shop_wall="trapezoid RAL 7016", floor_hall="concrete", floor_shop="epoxy"),
    "concrete": dict(wall="concrete_panel", lining="concrete_panel", roof="fibre_cement", shop_wall="block RAL 9002",
                     floor_hall="concrete", floor_shop="concrete"),
    "shed": dict(wall="corrugated galvanised", lining="block", roof="corrugated galvanised", shop_wall="timber", 
                 floor_hall="concrete", floor_shop="concrete"),
}


def workshop(which: dict) -> W.Workshop:
    ws = W.example()
    for w in ws.walls:
        shop = w.id in ("wBC", "wCD", "wDE")
        w.material = which["shop_wall"] if shop else which["wall"]
        w.lining = which["lining"]
    for r in ws.rooms:
        if r.roof != "flat":
            r.roof_material = which["roof"]
        r.floor = which["floor_hall"] if r.id == "hall" else which["floor_shop"]
    return ws


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def mesh_object(name, arr, col):
    me = bpy.data.meshes.new(name)
    n = len(arr["co"])
    me.vertices.add(n)
    me.vertices.foreach_set("co", arr["co"].ravel())
    me.loops.add(n)
    me.loops.foreach_set("vertex_index", np.arange(n, dtype=np.int32))
    me.polygons.add(len(arr["loop_total"]))
    me.polygons.foreach_set("loop_start", arr["loop_start"])
    me.polygons.foreach_set("loop_total", arr["loop_total"])
    uv = me.uv_layers.new(name="UVMap")
    uv.data.foreach_set("uv", arr["uv"].ravel())
    me.polygons.foreach_set("material_index", arr["slot"])
    me.update(calc_edges=True)
    me.validate()
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def corner_trims(ws, col, res):
    """Prototype: an L-shaped corner flashing (0.15 m each way) on every outer corner of a clad wall – real halls
    always have one, and it hides that the ribs are only a bump. (Would be a part of the core: question for 0620.)"""
    xs = [p[0] for p in ws.nodes.values()]
    ys = [p[1] for p in ws.nodes.values()]
    t = max(w.thickness for w in ws.walls) / 2
    hts = W.wall_heights(ws)
    x0, x1, y0, y1 = min(xs) - t, max(xs) + t, min(ys) - t, max(ys) + t
    corners = {"A": (x0, y0, 1, 1), "C": (x1, y0, -1, 1), "D": (x1, y1, -1, -1), "F": (x0, y1, 1, -1)}
    wall_of = {"A": "wAB", "C": "wBC", "D": "wDE", "F": "wEF"}
    verts, faces = [], []
    for k, (x, y, sx, sy) in corners.items():
        h = hts[wall_of[k]] + (0.5 if k in "CD" else 0.0)
        a, d = 0.15, 0.012
        for (px, py, qx, qy) in ((x - d * sx, y - d * sy, x + a * sx, y - d * sy), (x - d * sx, y - d * sy, x - d * sx, y + a * sy)):
            i = len(verts)
            verts += [(px, py, 0.6), (qx, qy, 0.6), (qx, qy, h), (px, py, h)]
            faces.append((i, i + 1, i + 2, i + 3))
    me = bpy.data.meshes.new("corner trims")
    me.from_pydata(verts, [], faces)
    for p in me.polygons:      # face outwards
        c = p.center
        out = Vector((c.x - (x0 + x1) / 2, c.y - (y0 + y1) / 2, 0))
        if p.normal.dot(out) < 0:
            p.flip()
    me.update()
    ob = bpy.data.objects.new("corner trims", me)
    col.objects.link(ob)
    return ob


def ground(col, plain):
    me = bpy.data.meshes.new("ground")
    s = 400
    me.from_pydata([(-s, -s, -0.001), (s, -s, -0.001), (s, s, -0.001), (-s, s, -0.001)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("ground", me)
    col.objects.link(ob)
    mat = bpy.data.materials.new("ground")
    mat.use_nodes = True
    t = ML.T(mat)
    o = t.obj()
    if plain:
        t.out(t.bsdf(ML.lin((0.3, 0.3, 0.29)), 0.8))
    else:   # asphalt yard near the building, grass beyond 30 m
        sep = t.n("ShaderNodeSeparateXYZ", Vector=o)
        dx = t.m("MAXIMUM", t.m("SUBTRACT", t.m("ABSOLUTE", t.m("SUBTRACT", sep.outputs["X"], 20.0)), 40.0), 0.0)
        dy = t.m("MAXIMUM", t.m("SUBTRACT", t.m("ABSOLUTE", t.m("SUBTRACT", sep.outputs["Y"], 11.0)), 35.0), 0.0)
        far = t.rng(t.m("ADD", dx, dy), 0.0, 1.5, 0.0, 1.0)
        asph = t.scale_col(ML.lin((0.30, 0.295, 0.285)), t.rng(t.noise(o, 50.0, 2.0, 0.6), 0.3, 0.7, 0.8, 1.15))
        asph = t.mix(t.rng(t.noise(o, 0.1, 4.0, 0.6), 0.55, 0.65), asph, ML.lin((0.22, 0.22, 0.21)))
        grass = t.scale_col(ML.lin((0.20, 0.26, 0.09)), t.rng(t.noise(o, 0.4, 5.0, 0.6), 0.3, 0.7, 0.75, 1.2))
        t.out(t.bsdf(t.mix(far, asph, grass), t.rng(far, 0.0, 1.0, 0.88, 0.95)))
    me.materials.append(mat)


def world(sun_el=36.0, sun_az=300.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    sky = nt.nodes.new("ShaderNodeTexSky")
    for typ in ("SINGLE_SCATTERING", "MULTIPLE_SCATTERING", "NISHITA"):
        try:
            sky.sky_type = typ
            break
        except TypeError:
            continue
    sky.sun_elevation = math.radians(sun_el)
    sky.sun_rotation = math.radians(sun_az)
    if hasattr(sky, "sun_disc"):
        sky.sun_disc = False
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 0.35
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs[0], bg.inputs[0])
    nt.links.new(bg.outputs[0], out.inputs[0])
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.view_settings.exposure = 0.0
    # the sun as a lamp (sharp, controllable): from the front left, sun_el high
    sd = bpy.data.lights.new("sun", "SUN")
    sd.energy = 4.5
    sd.angle = math.radians(0.6)
    sd.color = (1.0, 0.95, 0.88)
    ob = bpy.data.objects.new("sun", sd)
    az, el = math.radians(sun_az), math.radians(sun_el)
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))   # towards the sun
    ob.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(ob)


def lamps(ws, col, power=450.0):
    for r in ws.rooms:
        for i, (x, y, z) in enumerate(W.lamp_points(ws, r.id)):
            ld = bpy.data.lights.new(f"lamp {r.id} {i}", "SPOT")
            ld.energy = power
            ld.spot_size = math.radians(120)
            ld.spot_blend = 0.6
            ld.shadow_soft_size = 0.25
            ob = bpy.data.objects.new(ld.name, ld)
            ob.location = (x, y, z - 0.25)
            col.objects.link(ob)


def camera(name, loc, target, lens=28.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    ob = bpy.data.objects.new(name, cd)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


NOWEAR = os.environ.get("P0621_NOWEAR") == "1"

CAMS = {   # name: (location, target, lens, exposure)
    "out": ((-18.0, -26.0, 1.7), (16.0, 6.0, 4.5), 28.0, 0.0),
    "out_back": ((56.0, 38.0, 1.7), (22.0, 10.0, 4.0), 28.0, 0.0),
    "corner": ((-5.5, -7.5, 1.6), (4.0, 0.0, 2.6), 24.0, 0.0),
    "in": ((22.0, 18.5, 1.7), (2.0, 2.0, 2.6), 22.0, 1.6),
    "in_shop": ((38.0, 20.0, 1.7), (28.0, 2.0, 2.0), 22.0, 1.6),
    "in_floor": ((12.0, 6.0, 1.6), (9.0, 1.0, 0.2), 30.0, 1.6),
    "roof": ((-30.0, -34.0, 26.0), (18.0, 10.0, 4.0), 35.0, 0.0),
}


def build(which: dict, plain: bool, age: str):
    clear()
    sc = bpy.context.scene
    col = sc.collection
    ws = workshop(which)
    t0 = time.time()
    from fresing_render.core import floor_wear as FW
    px, (x0, y0), cell = FW.wear_map(ws)
    h, w, _ = px.shape
    img = bpy.data.images.new("FR_ws wear", w, h, float_buffer=True, alpha=False)
    img.colorspace_settings.name = "Non-Color"
    rgba = np.concatenate([px, np.ones((h, w, 1), np.float32)], axis=-1)
    img.pixels.foreach_set(rgba.ravel())
    img.pack()
    ML.WEAR = (img.name, x0, y0, w * cell, h * cell) if not NOWEAR else None
    parts = W.parts(ws, "full")
    res = WL.materials_of(parts, ws)
    tris = 0
    for name, part in parts.items():
        arr = part.arrays()
        ob = mesh_object(name, arr, col)
        ML.apply(ob, name, arr["slots"], res, age, plain)
        ob.data.polygons.foreach_set("material_index", arr["slot"])   # after the slots: validate() clamped them to 0
        ob.data.update()
        tris += sum(n - 2 for n in part.N)
    ct = corner_trims(ws, col, res)
    fl = WL.resolve("trim", which["roof"])
    ct.data.materials.append(ML.material(fl, age, plain))
    build_s = time.time() - t0
    ground(col, plain)
    world()
    lamps(ws, col)
    mats = [m for m in bpy.data.materials if m.name.startswith(ML.PREFIX)]
    nodes = sum(len(m.node_tree.nodes) for m in mats)
    return dict(build_s=round(build_s, 2), triangles=tris, materials=len(mats), nodes=nodes)


def render(path, cam, res_x, samples, denoise=True):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = denoise
    sc.cycles.max_bounces = 6
    sc.cycles.transparent_max_bounces = 16
    sc.render.resolution_x = res_x
    sc.render.resolution_y = int(res_x * 9 / 16)
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = "PNG"
    loc, tgt, lens, ev = CAMS[cam]
    sc.view_settings.exposure = ev
    sc.camera = camera(cam, loc, tgt, lens)
    sc.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    return round(time.time() - t, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--set", default="hall")
    ap.add_argument("--cams", default="out,in")
    ap.add_argument("--res", type=int, default=960)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--age", default="used")
    ap.add_argument("--plain", action="store_true")
    ap.add_argument("--nogate", action="store_true", help="every ray sees the full look (no camera-ray gate)")
    ap.add_argument("--time", action="store_true", help="render plain and looks, no denoise, and compare")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    os.makedirs(a.out, exist_ok=True)
    which = SETS[a.set]
    rows = []
    variants = [(True, True), (False, False), (False, True)] if a.time else [(a.plain, not a.nogate)]
    for plain, gate in variants:
        ML.GATE = gate
        info = build(which, plain, a.age)
        for cam in a.cams.split(","):
            tag = f"{a.set}_{cam}{'_plain' if plain else ''}{'' if gate or plain else '_nogate'}"
            secs = render(os.path.join(a.out, tag + ".png"), cam, a.res, a.samples, denoise=not a.time)
            row = dict(set=a.set, cam=cam, plain=plain, gate=gate, age=a.age, res=a.res, samples=a.samples,
                       render_s=secs, **info)
            rows.append(row)
            print(json.dumps(row), flush=True)
    with open(os.path.join(a.out, "results.jsonl"), "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


if __name__ == "__main__":
    main()
