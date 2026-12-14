"""Task 0621a: the workshop looks' sheet – build a workshop of 0618's core with the looks of ``blender/maker_looks.py``
(faces dressed by ``core/workshop_looks.Context``, as ``maker_looks.after`` does in the app), light it (sky + sun, a
spot at every lamp point), put a 1.75 m person of the app's props beside it and render it from fixed cameras – or time
it: the kinds' plain colours · the looks without the camera-ray gate · the looks with it (the lead's rule: ≤ 1.3 x plain).

Run with the venv's bpy (no graphics card; Cycles on the processor):

    ~/venv/bin/python tasks/0621/look_sheet.py --out /tmp/ls --sets hall,brick --cams out,corner,in --res 960
    ~/venv/bin/python tasks/0621/look_sheet.py --out /tmp/ls --time --sets hall,brick,metal,concrete,shed --res 480

Writes <out>/<set>_<cam>[_plain|_nogate].png, sheet.png (all pictures of the run, when ImageMagick is there) and
results.jsonl (one row per render: seconds, triangles, materials, nodes). Pictures of test workshops only.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import statistics
import subprocess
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

# the choice strings put in the workshop's settings (what the Workshop tab writes); "" = the standard
SETS = {
    "hall": dict(wall="", lining="", roof="", shop_wall="", floor_hall="concrete", floor_shop="epoxy"),
    "brick": dict(wall="brick red", lining="block", roof="trapezoid RAL 7016", shop_wall="brick red",
                  floor_hall="epoxy", floor_shop="epoxy_green"),
    "metal": dict(wall="trapezoid RAL 9006", lining="liner", roof="roof_sandwich RAL 9006",
                  shop_wall="trapezoid RAL 7016", floor_hall="concrete", floor_shop="epoxy"),
    "concrete": dict(wall="concrete_panel", lining="concrete_panel", roof="fibre_cement", shop_wall="block RAL 9002",
                     floor_hall="concrete", floor_shop="concrete"),
    "shed": dict(wall="corrugated galvanised", lining="block", roof="corrugated galvanised", shop_wall="timber",
                 floor_hall="concrete", floor_shop="concrete"),
}

CAMS = {   # name: (location, target, lens, exposure)
    "out": ((-18.0, -26.0, 1.7), (16.0, 6.0, 4.5), 28.0, 0.0),
    "corner": ((-5.5, -7.5, 1.6), (4.0, 0.0, 2.6), 24.0, 0.0),
    "in": ((22.0, 18.5, 1.7), (2.0, 2.0, 2.6), 22.0, 1.6),
    "in_shop": ((38.0, 20.0, 1.7), (28.0, 2.0, 2.0), 22.0, 1.6),
    "roof": ((-30.0, -34.0, 26.0), (18.0, 10.0, 4.0), 35.0, 0.0),
}
# task 0621e: the floor – the hall at eye height, a machine's feet from 1 m, the roller door's threshold from inside
CAMS.update({
    "floor_eye": ((21.0, 19.0, 1.65), (8.0, 3.0, 0.0), 24.0, 1.6),
    "floor_feet": ((2.0, 12.5, 1.0), (5.0, 15.3, 0.0), 26.0, 1.6),
    "floor_door": ((10.5, 5.5, 1.3), (9.0, 0.6, 0.0), 22.0, 1.6),
})
MACHINE = ((6.5, 16.8), (4.0, 2.6, 2.2))       # task 0621e: a grey block for a machine (middle, size) in the hall
PEOPLE = ((2.2, -1.4, 200.0), (9.0, 7.0, 30.0))      # x, y, turn (degrees): one by the corner, one in the hall


def workshop(which: dict, weather: str) -> W.Workshop:
    ws = W.example()
    ws.weather = weather
    for w in ws.walls:
        shop = w.id in ("wBC", "wCD", "wDE")
        w.material = which["shop_wall"] if shop else which["wall"]
        w.lining = which["lining"]
    for r in ws.rooms:
        if r.roof != "flat":
            r.roof_material = which["roof"]
        r.floor = which["floor_hall"] if r.id == "hall" else which["floor_shop"]
    return ws


def mesh_object(name: str, part: W.Part, mats: list, col):
    """A part into a mesh as 0620's ``write_mesh`` does: the slots first, then ``material_index`` (``validate`` would
    clamp an index set before its slot)."""
    a = part.arrays()
    me = bpy.data.meshes.new(name)
    n = len(a["co"])
    me.vertices.add(n)
    me.vertices.foreach_set("co", a["co"].ravel())
    me.loops.add(n)
    me.loops.foreach_set("vertex_index", np.arange(n, dtype=np.int32))
    me.polygons.add(len(a["loop_total"]))
    me.polygons.foreach_set("loop_start", a["loop_start"])
    uv = me.uv_layers.new(name="metres")
    uv.data.foreach_set("uv", a["uv"].ravel())
    for m in dict.fromkeys(mats):
        me.materials.append(m)
    where = {m: i for i, m in enumerate(me.materials)}
    me.polygons.foreach_set("material_index", np.asarray([where[m] for m in mats], np.int32))
    me.update(calc_edges=True)
    me.validate(clean_customdata=False)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def machine(col):
    """Task 0621e: a grey block on four feet where a machine would stand (the floor shots' "machine's feet")."""
    (x, y), (sx, sy, sz) = MACHINE
    me = bpy.data.meshes.new("machine")
    bm_v, bm_f = [], []

    def box(cx, cy, z0, hx, hy, hz):
        i = len(bm_v)
        bm_v.extend((cx + a * hx, cy + b * hy, z0 + c * hz) for c in (0, 1) for b in (-1, 1) for a in (-1, 1))
        bm_f.extend(tuple(i + k for k in f) for f in ((0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3),
                                                      (0, 4, 6, 2), (1, 3, 7, 5)))
    box(x, y, 0.12, sx / 2, sy / 2, sz - 0.12)
    for a in (-1, 1):
        for b in (-1, 1):
            box(x + a * (sx / 2 - 0.2), y + b * (sy / 2 - 0.2), 0.0, 0.12, 0.12, 0.12)
    me.from_pydata(bm_v, [], bm_f)
    ob = bpy.data.objects.new("machine", me)
    col.objects.link(ob)
    mat = bpy.data.materials.new("machine")
    t = ML.T(mat)
    t.out(t.bsdf(ML.lin((0.55, 0.58, 0.56)), 0.45))
    me.materials.append(mat)


def ground(col, plain: bool):
    me = bpy.data.meshes.new("ground")
    s = 400
    me.from_pydata([(-s, -s, -0.001), (s, -s, -0.001), (s, s, -0.001), (-s, s, -0.001)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("ground", me)
    col.objects.link(ob)
    mat = bpy.data.materials.new("ground")
    t = ML.T(mat)
    o = t.obj()
    if plain:
        t.out(t.bsdf(ML.lin((0.3, 0.3, 0.29)), 0.8))
    else:   # an asphalt yard near the building, grass beyond
        sep = t.n("ShaderNodeSeparateXYZ", Vector=o)
        dx = t.m("MAXIMUM", t.m("SUBTRACT", t.m("ABSOLUTE", t.m("SUBTRACT", sep.outputs["X"], 20.0)), 40.0), 0.0)
        dy = t.m("MAXIMUM", t.m("SUBTRACT", t.m("ABSOLUTE", t.m("SUBTRACT", sep.outputs["Y"], 11.0)), 35.0), 0.0)
        far = t.rng(t.m("ADD", dx, dy), 0.0, 1.5, 0.0, 1.0)
        asph = t.scale_col(ML.lin((0.30, 0.295, 0.285)), t.rng(t.noise(o, 50.0, 2.0, 0.6), 0.3, 0.7, 0.8, 1.15))
        asph = t.mix(t.rng(t.noise(o, 0.1, 4.0, 0.6), 0.55, 0.65), asph, ML.lin((0.22, 0.22, 0.21)))
        grass = t.scale_col(ML.lin((0.20, 0.26, 0.09)), t.rng(t.noise(o, 0.4, 5.0, 0.6), 0.3, 0.7, 0.75, 1.2))
        t.out(t.bsdf(t.mix(far, asph, grass), t.rng(far, 0.0, 1.0, 0.88, 0.95)))
    me.materials.append(mat)


def people(col):
    """1.75 m people of the app's props (its detailed level), for scale."""
    from fresing_render.blender import props_scale as PS
    from fresing_render.blender import surroundings as sur
    from fresing_render.core import surroundings as S
    shapes = S.prop_shapes("PERSON", "DETAILED", height=1.75)
    keys = sorted({sh.mat for sh in shapes})
    m = sur._Mesh()
    for sh in shapes:
        m.shape(sh, keys.index(sh.mat))
    me = m.to_mesh("person 1.75 m")
    for k in keys:
        me.materials.append(PS.material(k))
    for i, (x, y, turn) in enumerate(PEOPLE):
        ob = bpy.data.objects.new(f"person {i}", me)
        ob.location = (x, y, 0.0)
        ob.rotation_euler = (0.0, 0.0, math.radians(turn))
        col.objects.link(ob)


YARD = (("PALLET", 6.0, -2.6, 10.0), ("IBC", 4.4, -2.3, -5.0), ("PALLET", 7.6, -2.4, -4.0),
        ("CONTAINER", 21.0, -7.5, 2.0))        # task 0621f: kind, x, y, turn (degrees) – the yard not empty


def yard(col):
    """Task 0621f (DESIGN §4.2 item 6): props of the app beside the front wall – two pallets and an IBC by the roller
    door, a 20 ft container (van-size and bigger) in the yard – so the walls have a scale."""
    from fresing_render.blender import props_scale as PS
    from fresing_render.blender import surroundings as sur
    from fresing_render.core import surroundings as S
    made = {}
    for i, (kind, x, y, turn) in enumerate(YARD):
        if kind not in made:
            shapes = S.prop_shapes(kind, "DETAILED")
            keys = sorted({sh.mat for sh in shapes})
            m = sur._Mesh()
            for sh in shapes:
                m.shape(sh, keys.index(sh.mat))
            me = m.to_mesh(kind.lower())
            for k in keys:
                me.materials.append(PS.material(k))
            made[kind] = me
        ob = bpy.data.objects.new(f"{kind.lower()} {i}", made[kind])
        ob.location = (x, y, 0.0)
        ob.rotation_euler = (0.0, 0.0, math.radians(turn))
        col.objects.link(ob)


def world(sun_el=36.0, sun_az=300.0):
    sc = bpy.context.scene
    w = bpy.data.worlds.new("sky")
    sc.world = w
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
    sd = bpy.data.lights.new("sun", "SUN")
    sd.energy = 4.5
    sd.angle = math.radians(0.6)
    sd.color = (1.0, 0.95, 0.88)
    ob = bpy.data.objects.new("sun", sd)
    az, el = math.radians(sun_az), math.radians(sun_el)
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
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


def build(which: dict, plain: bool, gate: bool, weather: str, with_yard: bool = False) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    ML.GATE = gate
    sc = bpy.context.scene
    col = sc.collection
    ws = workshop(which, weather)
    t0 = time.perf_counter()
    parts = W.parts(ws, "full")
    ctx = WL.Context(ws)
    tris = 0
    for name, part in parts.items():
        dressed = {km: ML.material(ctx.face(name, *km), weather, plain) for km in dict.fromkeys(zip(part.K, part.M))}
        mesh_object(name, part, [dressed[km] for km in zip(part.K, part.M)], col)
        tris += sum(n - 2 for n in part.N)
    build_s = time.perf_counter() - t0
    if not plain:                                       # task 0621e: the floors' wear map (maker_looks_floors.after)
        from fresing_render.blender import maker_looks_floors as MF
        MF.make_map(ws, [o for o in col.objects if o.name.startswith("floor ")])
    machine(col)
    ground(col, plain)
    world()
    lamps(ws, col)
    people(col)
    if with_yard:
        yard(col)
    mats = [m for m in bpy.data.materials if m.name.startswith(ML.PREFIX)]
    return dict(build_s=round(build_s, 2), triangles=tris, materials=len(mats),
                nodes=sum(len(m.node_tree.nodes) for m in mats))


def render(path: str, cam: str, res_x: int, samples: int, denoise: bool, threshold: float = 0.0) -> float:
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = threshold > 0.0           # task 0621f: the app's Preview / Final
    if threshold > 0.0:
        sc.cycles.adaptive_threshold = threshold
    sc.cycles.use_denoising = denoise
    sc.cycles.max_bounces = 6
    sc.cycles.transparent_max_bounces = 16
    sc.render.resolution_x = res_x
    sc.render.resolution_y = int(res_x * 9 / 16)
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    loc, tgt, lens, ev = CAMS[cam]
    sc.view_settings.exposure = ev
    cd = bpy.data.cameras.new(cam)
    cd.lens = lens
    ob = bpy.data.objects.new(cam, cd)
    sc.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.camera = ob
    sc.render.filepath = path
    t = time.perf_counter()
    bpy.ops.render.render(write_still=True)
    return round(time.perf_counter() - t, 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--sets", default="hall")
    ap.add_argument("--cams", default="out,corner,in,in_shop,roof")
    ap.add_argument("--res", type=int, default=960)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--quality", choices=("preview", "final"), default="",
                    help="task 0621f: the app's Preview (128 samples) or Final (512) with adaptive sampling")
    ap.add_argument("--yard", action="store_true", help="task 0621f: pallets, an IBC and a container by the hall")
    ap.add_argument("--weather", default="used", choices=W.WEATHERS)
    ap.add_argument("--plain", action="store_true", help="the kinds' plain colours (the time rule's baseline)")
    ap.add_argument("--nogate", action="store_true", help="every ray sees the full look (no camera-ray gate)")
    ap.add_argument("--time", action="store_true",
                    help="render plain · looks without the gate · looks with it, no denoising, and compare")
    ap.add_argument("--repeat", type=int, default=1, help="with --time: renders per picture (the middle one counts)")
    a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])
    os.makedirs(a.out, exist_ok=True)
    threshold = 0.0
    if a.quality:
        a.samples, threshold = {"preview": (128, 0.03), "final": (512, 0.01)}[a.quality]   # blender/render.QUALITY
    variants = [(True, False), (False, False), (False, True)] if a.time else [(a.plain, not a.nogate)]
    rows, pictures = [], []
    for set_name in a.sets.split(","):
        which = SETS[set_name]
        base = {}
        for plain, gate in variants:
            info = build(which, plain, gate, a.weather, a.yard)
            for cam in a.cams.split(","):
                tag = f"{set_name}_{cam}{'_plain' if plain else ''}{'' if gate or plain else '_nogate'}"
                path = os.path.join(a.out, tag + ".png")
                secs = [render(path, cam, a.res, a.samples, denoise=not a.time, threshold=threshold) for _ in range(max(1, a.repeat))]
                mid = statistics.median(secs)
                if plain:
                    base[cam] = mid
                row = dict(set=set_name, cam=cam, plain=plain, gate=gate, weather=a.weather, res=a.res,
                           samples=a.samples, render_s=mid, all_s=secs, **info)
                if cam in base and not plain:
                    row["x_plain"] = round(mid / base[cam], 2)
                rows.append(row)
                pictures.append(path)
                print(json.dumps(row), flush=True)
    with open(os.path.join(a.out, "results.jsonl"), "a") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    if a.time:
        print("\nset       cam      gate off  gate on   (x plain, render seconds)")
        for r in rows:
            if not r["plain"] and r["gate"]:
                off = next(x for x in rows if x["set"] == r["set"] and x["cam"] == r["cam"] and not x["plain"]
                           and not x["gate"])
                print(f"{r['set']:9} {r['cam']:8} {off['x_plain']:8} {r['x_plain']:8}   plain {base_of(rows, r)} s")
    if shutil.which("montage") and len(pictures) > 1:
        subprocess.run(["montage", *pictures, "-tile", f"{len(a.cams.split(','))}x", "-geometry", "+2+2",
                        os.path.join(a.out, "sheet.png")], check=False)


def base_of(rows, r):
    return next(x["render_s"] for x in rows if x["set"] == r["set"] and x["cam"] == r["cam"] and x["plain"])


if __name__ == "__main__":
    main()
