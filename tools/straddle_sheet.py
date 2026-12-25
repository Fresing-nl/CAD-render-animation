"""Pictures of the straddling machines (task 0889e): any set of choices from any place, in the levels the owner judges (Close-up, Normal, Traffic).

    ~/venv/bin/python tools/straddle_sheet.py --kind boat_lift --set tonnes=35,load=motor --shot corner --out /tmp/look
    ~/venv/bin/python tools/straddle_sheet.py --kind yard_gantry --cam "20,-15,6 -6,0,6 40" --level near --grey

A shot is said in shares of the machine's own length, width and height, so one name works for every size. ``spmt_sheet.py`` has the yard and the camera.
"""
from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spmt_sheet as S                                                                         # noqa: E402

# camera, target (shares of long / wide / high from the machine's middle on the ground), lens, the picture's shape
SHOTS = {"corner": ((1.55, -1.75, .30), (0, 0, .47), 38, .80), "rear": ((-1.55, -1.70, .32), (0, 0, .47), 38, .80), "side": ((0, -4.6, .45), (0, 0, .49), 70, .80), "front": ((4.2, 0, .42), (0, 0, .49), 70, .95),
         "top": ((1.3, -1.5, 1.75), (0, 0, .42), 38, .78)}


def shot(name, lay):
    """A named shot for a machine of this size -> camera, target, lens, shape."""
    (a, b, lens, shape), z = SHOTS[name], lay.size()
    m, L = (z.front + z.rear) / 2, max(z.length, z.width, z.height * .9)
    return tuple((m + p[0] * L, p[1] * L, p[2] * z.height) for p in (a, b)) + (lens, shape)


def put(scene, sp, level="close", at=(0, 0, 0), heading=0.0, colour=""):
    """The machine in the scene: one mesh per shape, one object per place."""
    import bpy
    from mathutils import Matrix
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bake, modular
    d = V.design_of(sp)
    lay = d.frame.layout(sp)
    if lay.clashes:
        raise SystemExit("; ".join(c.text for c in lay.clashes))
    root = bpy.data.objects.new(d.title, None)
    scene.collection.objects.link(root)
    sp = {**sp, "paint": {"scheme": "one", "c1": colour or d.colour}}
    nums, made, count = B.numbers(sp), {}, 0
    for p in lay.pieces():
        me = made.get(p.key)
        if me is None:
            m = modular.model_of(p, level, False, d.frame.limits[0])
            a, names = bake._arrays(m.parts, m, {})
            me = made[p.key] = B._mesh(f"{level} {p.module.id}", a, names, m.lamps)
        count += len(me.polygons)
        ob = bpy.data.objects.new(p.module.label, me)
        scene.collection.objects.link(ob)
        ob.parent, ob.matrix_local = root, Matrix(p.matrix.tolist())
        for k, v in nums.items():
            ob[k] = v
        ob["fr_v_at"], ob["fr_v_sg"] = tuple(p.at), (p.turn[0] - 1, p.turn[1] - 1, 0)
    root.matrix_world = Matrix.Translation(at) @ Matrix.Rotation(heading, 4, "Z")
    print(f"{d.title}: {count} triangles ({level})", flush=True)
    return root, lay


def wish(text):
    out = {}
    for w in filter(None, text.split(",")):
        k, _, v = w.partition("=")
        try:
            out[k] = float(v)
        except ValueError:
            out[k] = v
    return out


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--kind", default="boat_lift")
    p.add_argument("--set", default="")
    p.add_argument("--shot", default="")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--name", default="")
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--grey", action="store_true")
    p.add_argument("--dirt", type=float, default=.12)
    p.add_argument("--colour", default="")
    a = p.parse_args(argv)
    scene, cam, sun = S.ready(a.samples)
    from fresing_render.core import vehicles as V
    t = time.time()
    _root, lay = put(scene, V.new(a.kind, dirt=a.dirt, **wish(a.set)), a.level, colour=a.colour)
    print(f"made in {time.time() - t:.1f} s", flush=True)
    S.grey(scene, a.grey)
    os.makedirs(a.out, exist_ok=True)
    for name, s in [(q, shot(q, lay)) for q in filter(None, a.shot.split(","))] + [(f"cam{k + 1}", S.cam_text(c)) for k, c in enumerate(a.cam)]:
        path = os.path.join(a.out, f"{a.name or a.kind}_{name}{'_grey' if a.grey else ''}.jpg")
        S.shoot(scene, cam, sun, path, *s, a.width, low=a.grey)
        print(path, flush=True)


if __name__ == "__main__":
    main()
