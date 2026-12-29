"""Pictures of the train that builds track, with the track half built round it (task 0907c).

    ~/venv/bin/python tools/track_train_sheet.py --cam "14,9,1.7 -6,0,1.4 40 .5" --grey --out /tmp/look         (at, aim, mm, height by width; x = metres ahead of the crawler)
    ~/venv/bin/python tools/track_train_sheet.py --shots whole,lay,gantry --set '{"wagons": "3"}' --people --out /tmp/look --width 1600 --samples 48
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

SHOTS = {
    "whole": ((17.5, 10.5, 3.2), (-15.0, 0, .9), 30, .46), "side": ((-16.5, 95, 2.2), (-16.5, 0, 1.75), 72, .16), "high": ((19, 13, 11), (-14, 0, .8), 30, .55),
    "lay": ((-9.6, 5.4, 1.35), (-3.1, .3, .75), 34, .62), "gantry": ((-32.0, 8.6, 3.5), (-45.0, 0, 2.2), 32, .55), "clip": ((-18.6, 6.2, 1.5), (-27.0, .2, 1.1), 34, .52), "behind": ((-86, 7.5, 3.0), (-60, 0, 1.4), 36, .5),
}


def cars(**choices):
    """(design, choices, u of the vehicle's middle) of the train, its front first."""
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import train_frame as T
    unit = T.module("unit", "track_train")
    v = type("Choice", (), {"wagons": "2", "kind": "concrete", "gantry": "layer", **choices})()
    face, out = None, []
    for design, given, _turned in unit.cars(v):
        sp = V.new("rail_wagon", design="rail_" + design)
        if given:
            sp = V.change(sp, **given)
            sp = sp[0] if isinstance(sp, tuple) else sp
        lay = T.FRAME.layout(sp)
        x = -lay.pivot["front"] if face is None else face - lay.length / 2
        face = x - lay.length / 2
        out.append(("rail_" + design, given, x))
    return out


def track(scene, front=26.0, back=-110.0, kind="concrete", grey=False):
    """The levelled ballast, the rails that lie ready and their way into place, the sleepers that are down already."""
    import bpy
    import numpy as np
    from fresing_render.core import rail_lay, rail_profiles, rail_shapes
    from fresing_render.core.vehicles.trains._works import KINDS
    rng = np.random.default_rng(4)

    def look(name, col, rough, metal=0.0, noise=0.0):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        nt = m.node_tree
        b = next(q for q in nt.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (*((.33,) * 3 if grey else col), 1), rough, 0 if grey else metal
        if noise and not grey:
            t, r = nt.nodes.new("ShaderNodeTexNoise"), nt.nodes.new("ShaderNodeMix")
            r.data_type = "RGBA"
            t.inputs["Scale"].default_value = noise
            r.inputs[6].default_value, r.inputs[7].default_value = (*[c * .65 for c in col], 1), (*[min(1, c * 1.3) for c in col], 1)
            nt.links.new(t.outputs[0], r.inputs[0])
            nt.links.new(r.outputs[2], b.inputs["Base Color"])
        return m

    def mesh(name, V, F, mats, which=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in V], [], [tuple(int(i) for i in f) for f in F])
        for m in mats:
            me.materials.append(m)
        if which is not None:
            me.polygons.foreach_set("material_index", which)
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        return ob
    LOOK = {"rail": look("t rail", (.13, .062, .035), .75, 0, 9), "concrete": look("t concrete", (.36, .345, .315), .85, 0, 7), "pad": look("t pad", (.03, .03, .032), .6), "steel": look("t clip", (.055, .045, .04), .5, .7), "timber": look("t timber", (.09, .06, .04), .8, 0, 8)}
    head = look("t head", (.20, .12, .075), .5, .5)
    stone = look("t stone", (.23, .215, .195), .95, 0, 14)
    g = rail_lay.GROUND
    # ---- rails: the section along its way
    o = np.array(rail_profiles.outline("60E1", "close").p, float)
    o[:, 1] -= o[:, 1].max()
    us = np.concatenate([np.arange(front, 10, -1.0), np.arange(10, -21, -.2), np.arange(-21, back, -2.0)])
    yz = rail_lay.rail(us)
    n = len(o)
    for sg in (1, -1):
        V = [(u, sg * (y + a), z + b) for u, (y, z) in zip(us, yz) for a, b in o]
        F = [(i * n + k, i * n + (k + 1) % n, (i + 1) * n + (k + 1) % n, (i + 1) * n + k) for i in range(len(us) - 1) for k in range(n)]
        w = [1 if min(o[k][1], o[(k + 1) % n][1]) > -.012 else 0 for _i in range(len(us) - 1) for k in range(n)]
        mesh("rail", V, F, [LOOK["rail"], head], w)
    # ---- sleepers
    for var in range(3):
        s = rail_shapes.tie(KINDS[kind], var, "close", "NEW").arrays()
        co, first = s["co"].copy(), np.concatenate([[0], np.cumsum(s["counts"])[:-1]])
        co[:, 2] += g - co[:, 2].min()
        F = [s["loops"][a:a + c] for a, c in zip(first, s["counts"])]
        names = [rail_shapes.MATS[i] for i in range(len(rail_shapes.MATS))]
        ob = mesh("sleeper", co, F, [LOOK.get(m, LOOK["steel"]) for m in names], s["mat"].astype(np.int32))
        ob.data.polygons.foreach_set("use_smooth", np.zeros(len(F), bool))
        places = [u for i, u in enumerate(rail_lay.places(0.0, back, front)) if i % 3 == var and abs(u - rail_lay.SET) > .35]
        for u in places:
            q = bpy.data.objects.new("sleeper", ob.data)
            q.location = (u, rng.uniform(-.008, .008), 0)
            scene.collection.objects.link(q)
        bpy.data.objects.remove(ob)
    # ---- the bed: flat and rolled before the machine, stones on it; beside it the slope and the ground
    x, y = np.meshgrid(np.arange(back, front, .5), np.concatenate([np.arange(-9, -2.6, .4), np.arange(-2.6, 2.61, .1), np.arange(3.0, 9.1, .4)]), indexing="ij")
    top = lambda q: np.where(np.abs(q) < 2.0, g - .012, np.maximum(g - .012 - (np.abs(q) - 2.0) * .62, g - .55))                                                                               # noqa: E731
    z = top(y) + rng.uniform(-.008, .008, x.shape)
    m = x.shape
    i = (np.arange(m[0] - 1)[:, None] * m[1] + np.arange(m[1] - 1)[None]).ravel()
    mesh("bed", np.stack([x, y, z], -1).reshape(-1, 3), np.stack([i, i + m[1], i + m[1] + 1, i + 1], 1), [stone])
    k = np.array([(-1, -1, -.7), (1, -.8, -.8), (.9, 1, -.8), (-.8, 1, -.7), (-.7, -.9, .7), (.7, -.7, .8), (.8, .7, .6), (-.9, .8, .7)]) * .5
    f = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    long, count = 6.0, 21000
    c = np.stack([rng.uniform(0, long, count), rng.uniform(-2.9, 2.9, count), np.zeros(count)], 1)
    c[:, 2] = top(c[:, 1]) + rng.uniform(-.004, .010, count)
    q, _r = np.linalg.qr(rng.normal(size=(count, 3, 3)))
    V = (np.einsum("mij,vj->mvi", q, k) * rng.uniform(.024, .056, (count, 1, 1)) + c[:, None]).reshape(-1, 3)
    F = (f[None] + 8 * np.arange(count)[:, None, None]).reshape(-1, 4)
    ob = mesh("stones", V, F, [stone])
    for i in range(int((front - back) / long) + 1):
        w = bpy.data.objects.new("stones", ob.data)
        w.location.x = back + i * long
        scene.collection.objects.link(w)
    bpy.data.objects.remove(ob)
    soil = look("t soil", (.17, .135, .09), 1.0, 0, 1.2)
    mesh("soil", [(-500, -500, g - .5), (500, -500, g - .5), (500, 500, g - .5), (-500, 500, g - .5)], [(0, 1, 2, 3)], [soil])


PEOPLE = ((4.05, .62, 0, "1.80", 1.30), (-8.4, 2.95, 200, "1.75"), (-13.9, 3.15, 330, "1.85"), (-36.5, 3.0, 150, "1.75"), (-25.4, -2.9, 90, "1.80"))     # u, y, which way they look, height, the floor's


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--shots", default="")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--width", type=int, default=900)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--set", default="", help="the train's choices as JSON")
    p.add_argument("--cars", type=int, default=9, help="only the first so many vehicles")
    p.add_argument("--only", default="", help="only these vehicles of it, counted from 0")
    p.add_argument("--no-track", action="store_true")
    p.add_argument("--colour", default="")
    p.add_argument("--dirt", type=float, default=0.0)
    p.add_argument("--grey", action="store_true")
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--people", action="store_true")
    p.add_argument("--turn", type=float, default=42.0)
    p.add_argument("--tag", default="")
    a = p.parse_args(argv)
    import machine_sheet as S
    import train_sheet as TS
    os.makedirs(a.out, exist_ok=True)
    t = time.time()
    TS.DIRT[0] = a.dirt
    scene = S.ready(a.samples)
    cam, sun = S.stage(scene, a.dusk, a.grey)
    floor = scene.objects.get("floor")
    if floor is not None:
        import bpy
        bpy.data.objects.remove(floor)
    choices = json.loads(a.set) if a.set else {}
    if not a.no_track:
        track(scene, kind=choices.get("kind", "concrete"), grey=a.grey)
    want = [int(q) for q in a.only.split(",")] if a.only else None
    for i, (design, given, x) in enumerate(cars(**choices)[:a.cars]):
        if want is not None and i not in want:
            continue
        before = set(scene.collection.objects)
        TS.put(scene, design, a.level, a.colour, "DRIVING" if a.dusk else "OFF", a.grey, "", **given)
        for ob in set(scene.collection.objects) - before:
            if ob.parent is None:
                ob.location.x += x
        print(design, "at", round(x, 2))
    if a.people:
        from fresing_render.blender import people as P
        for k, (x, y, h, high, *z) in enumerate(PEOPLE):
            P.add_person(scene, (x, y, z[0] if z else -.42 if abs(y) < 2 else -.42 - min(.5, (abs(y) - 2) * .62)), f"Worker {k + 1}", math.radians(h), high)
    shots = [(n, *SHOTS[n]) for n in a.shots.split(",") if n] + [(f"cam{i + 1}", *S.cam_text(c)) for i, c in enumerate(a.cam)]
    for n, at, to, lens, shape in shots:
        S.shoot(scene, cam, sun, os.path.join(a.out, f"{a.tag}{n}{'_grey' if a.grey else ''}{'_dusk' if a.dusk else ''}.jpg"), at, to, lens, shape, a.width, turn=a.turn)
    print(f"{time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
