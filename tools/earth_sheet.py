"""Pictures of the loaders and dumpers put together from modules (task 0891f), in the yard of ``tools/machine_sheet.py``.

    ~/venv/bin/python tools/earth_sheet.py wheel_loader --size 12 --shots corner,side --out /tmp/look                (a quick look)
    ~/venv/bin/python tools/earth_sheet.py wheel_loader --pose raise=30,tip=-30 --cam "6,5,2 -1,0,1.5 40 .7" --out /tmp/look
    ~/venv/bin/python tools/earth_sheet.py wheel_loader --only wheel,axle --shots wheel --grey --out /tmp/look       (some pieces only)
"""
from __future__ import annotations

import argparse
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
import machine_sheet as S                                                                                  # noqa: E402

# a shot: the camera's place and what it looks at in the machine's own length L, width B and height H from its middle on the ground; lens in mm; picture's height by its width
SHOTS = {
    "corner": ((.98, .90, .55), (.02, .02, .46), 38, .68), "rear": ((-1.0, .82, .60), (-.02, 0, .46), 38, .68), "right": ((.95, -.92, .58), (.02, 0, .46), 38, .68), "side": ((0, 3.4, .5), (0, 0, .50), 100, .50), "off": ((0, -3.4, .5), (0, 0, .50), 100, .50),
    "front": ((3.2, 0, .5), (0, 0, .5), 110, 1.0), "back": ((-3.2, 0, .5), (0, 0, .5), 110, 1.0), "above": ((.70, .62, 1.7), (-.05, 0, .42), 34, .72), "low": ((.95, .72, .16), (.05, 0, .42), 34, .66)}


def whole(at, to, lens, shape, B):
    """The camera as far back on its line as it must be to have all of the machine (the points ``B``) in the picture, with a little room round it."""
    import numpy as np
    at, to = np.array(at, float), np.array(to, float)
    f = (to - at) / np.linalg.norm(to - at)
    r = np.cross(f, (0, 0, 1.0))
    r /= np.linalg.norm(r)
    u, t = np.cross(r, f), 18 / lens * .96
    for k in np.arange(1.0, 2.5, .02):
        c = to + (at - to) * k
        d = (B - c) @ f
        if d.min() > 0 and (np.abs((B - c) @ r) < d * t).all() and (np.abs((B - c) @ u) < d * t * shape).all():
            return tuple(c)
    return tuple(at)


def layout(kind, size="", pose=None, **choices):
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import machine_frame as F
    d = V.design("machine_" + kind)
    sp = V.new(d.kind, design=d.id, **({"size": size} if size else {}), **choices)
    return {**sp, **{"to_" + k: v for k, v in (pose or {}).items()}}, F


def put(scene, sp, level="close", colour="", grey=False, only=(), at=(0, 0, 0)):
    """The machine in the scene -> (its object, the model)."""
    import bpy
    from fresing_render.blender import vehicles as B
    from fresing_render.core.vehicles import bake, looks, machine_frame as F, modular as M
    lay = F.FRAME.layout(sp)
    for c in lay.clashes:
        print("does not go:", c.text if hasattr(c, "text") else c)
    pieces = [p for p in lay.pieces() if not only or p.kind in only or p.module.id in only]
    m = M.joined(pieces, lay.axle_list(), level, False, F.BUDGET)
    a, names = bake._arrays(m.parts, m, {})
    me = B._mesh("machine " + level, a, names, m.lamps)
    ob = bpy.data.objects.new(me.name, me)
    scene.collection.objects.link(ob)
    ob.location = at
    sp = {**sp, "dirt": 0.0}
    if colour:
        sp["paint"] = {**sp["paint"], "scheme": "one", "c1": colour}
    for k, v in B.numbers(sp).items():
        ob[k] = v
    ob["fr_far"] = 0
    if grey:
        g, d = (bpy.data.materials.new(n) for n in ("grey", "grey pane"))
        for q, c, r in ((g, (.33, .33, .33, 1), .55), (d, (.10, .10, .10, 1), .25)):
            q.use_nodes = True
            b = next(x for x in q.node_tree.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = c, r
        for i, s in enumerate(me.materials):
            me.materials[i] = d if s and s.name.removeprefix("FR vehicle ") in looks.GLASS else g
    return ob


def pairs(text):
    return {k: float(v) if v.replace(".", "", 1).lstrip("-").isdigit() else v for k, v in (q.split("=") for q in text.split(",") if q)}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kind")
    p.add_argument("--size", default="")
    p.add_argument("--set", default="", help="tool=forks,place=loader_cab_old")
    p.add_argument("--shots", default="")
    p.add_argument("--cam", action="append", default=[], help="at to lens height/width, metres")
    p.add_argument("--pose", default="", help="raise=30,tip=-20,steer=30")
    p.add_argument("--row", default="", help="several side by side: size/set/pose;size/set/pose")
    p.add_argument("--apart", type=float, default=4.0)
    p.add_argument("--only", default="")
    p.add_argument("--out", required=True)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=10)
    p.add_argument("--level", default="close")
    p.add_argument("--colour", default="")
    p.add_argument("--grey", action="store_true")
    p.add_argument("--tag", default="")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    t = time.time()
    scene = S.ready(a.samples)
    cam, sun = S.stage(scene, False, a.grey)
    if not a.grey:
        scene.view_settings.exposure -= .45
    obs, only = [], tuple(x for x in a.only.split(",") if x)
    rows = [q.split("/") + ["", "", ""] for q in a.row.split(";")] if a.row else [[a.size, a.set, a.pose]]
    for i, (size, more, pose, *_r) in enumerate(rows):
        more = {k: v for k, v in (q.split("=") for q in (more or a.set).split(",") if q)}
        sp, _F = layout(a.kind, size or a.size, pairs(pose or a.pose), **more)
        obs.append(put(scene, sp, a.level, a.colour, a.grey, only, (0, -(i - (len(rows) - 1) / 2) * a.apart, 0)))
        print(size or a.size, len(obs[-1].data.polygons), "triangles", round(time.time() - t, 1), "s", flush=True)
    import numpy as np
    B = np.concatenate([np.array([ob.matrix_world @ c for ob in obs for c in map(__import__("mathutils").Vector, ob.bound_box)])])
    from mathutils import Vector
    B = np.array([Vector(c) + ob.location for ob in obs for c in ob.bound_box])
    lo, hi = B.min(0), B.max(0)
    mid, L, H = (lo + hi) / 2, max(hi[0] - lo[0], hi[1] - lo[1]), hi[2] - lo[2]
    print("size", [round(float(x), 2) for x in hi - lo], "x", round(float(lo[0]), 2), round(float(hi[0]), 2))
    place = lambda q: (mid[0] + q[0] * L, mid[1] + q[1] * L, q[2] * H)                                       # noqa: E731
    shots = [(n, whole(place(SHOTS[n][0]), place(SHOTS[n][1]), *SHOTS[n][2:], B), place(SHOTS[n][1]), *SHOTS[n][2:]) for n in a.shots.split(",") if n] + [(f"cam{i}", *S.cam_text(c)) for i, c in enumerate(a.cam)]
    for n, at, to, lens, shape in shots:
        t = time.time()
        f = os.path.join(a.out, "_".join(x for x in (a.tag or a.kind + a.size, "" if a.level == "close" else a.level, "grey" if a.grey else "", n) if x) + ".jpg")
        S.shoot(scene, cam, sun, f, at, to, lens, shape, a.width, *((.55, 62) if a.grey else ()))
        print(f, round(time.time() - t, 1), "s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
