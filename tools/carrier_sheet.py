"""Pictures of the self-propelled carriers (task 0889b): any set of choices from any place, in the levels the owner judges (Close-up, Normal, Traffic).

    ~/venv/bin/python tools/carrier_sheet.py --kind yard_transporter --set tonnes=400,load=section --shot corner --out /tmp/look
    ~/venv/bin/python tools/carrier_sheet.py --kind pot_carrier --cam "20,-15,6 -6,0,2 40" --level near --grey

A shot is said in shares of the machine's own length, width and height, so one name works for every size. ``spmt_sheet.py`` has the yard and the camera.
"""
from __future__ import annotations

import argparse
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import spmt_sheet as S                                                                         # noqa: E402

# camera, target (shares of the longest side / of the height from the machine's middle on the ground), lens, the picture's shape
SHOTS = {"corner": ((1.02, -1.02, .36), (.02, 0, .095), 46, .56), "rear": ((-1.02, -1.00, .34), (0, 0, .095), 46, .56), "side": ((0, -3.2, .16), (0, 0, .10), 100, .42), "front": ((2.7, 0, .20), (0, 0, .13), 100, .62),
         "low": ((.95, -.85, .10), (.04, 0, .10), 46, .56), "top": ((.80, -.95, .95), (0, 0, .02), 46, .66)}


def shot(name, lay):
    """A named shot for a machine of this size -> camera, target, lens, shape."""
    (a, b, lens, shape), z = SHOTS[name], lay.size()
    m, L = (z.front + z.rear) / 2, max(z.length + .5 * max(0.0, z.width - .4 * z.length), z.width * 1.15, z.height * 1.75)
    up = max(0.0, z.height / L - .22) * .45                        # a high load: look higher
    return tuple((m + p[0] * L, p[1] * L, (p[2] + up) * L) for p in (a, b)) + (lens, min(1.0, shape + up * 1.1))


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


def wish(text, kind):
    """``a=1,b=x`` -> choices; what is a list of real sizes stays a word."""
    from fresing_render.core import vehicles as V
    sp = V.new(kind)
    words = {f.id for f in V.design_of(sp).frame.fields(sp) if f.sort != "number"}
    return {k: v if k in words else float(v) for k, _, v in (w.partition("=") for w in filter(None, text.split(",")))}


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--kind", default="yard_transporter")
    p.add_argument("--set", action="append", default=[], help="several times: several pictures of each shot, _1, _2 …")
    p.add_argument("--shot", default="")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--name", default="")
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--grey", action="store_true")
    p.add_argument("--beside", type=float, default=0.0, help="all the sets in one picture (--cam), so many metres apart across")
    p.add_argument("--dirt", type=float, default=.12)
    p.add_argument("--colour", default="")
    a = p.parse_args(argv)
    scene, cam, sun = S.ready(a.samples)
    import bpy
    from fresing_render.core import vehicles as V
    os.makedirs(a.out, exist_ok=True)
    sets = a.set or [""]
    if a.beside:
        for i, text in enumerate(sets):
            put(scene, V.new(a.kind, dirt=a.dirt, **wish(text, a.kind)), a.level, (0, i * a.beside, 0), colour=a.colour)
        S.grey(scene, a.grey)
        for k, c in enumerate(a.cam):
            S.shoot(scene, cam, sun, os.path.join(a.out, f"{a.name or a.kind}_cam{k + 1}{'_grey' if a.grey else ''}.jpg"), *S.cam_text(c), a.width, low=a.grey)
        return
    for i, text in enumerate(sets):
        t = time.time()
        root, lay = put(scene, V.new(a.kind, dirt=a.dirt, **wish(text, a.kind)), a.level, colour=a.colour)
        print(f"made in {time.time() - t:.1f} s", flush=True)
        S.grey(scene, a.grey)
        for name, s in [(q, shot(q, lay)) for q in filter(None, a.shot.split(","))] + [(f"cam{k + 1}", S.cam_text(c)) for k, c in enumerate(a.cam)]:
            path = os.path.join(a.out, f"{a.name or a.kind}_{name}{f'_{i + 1}' if len(sets) > 1 else ''}{'_grey' if a.grey else ''}.jpg")
            S.shoot(scene, cam, sun, path, *s, a.width, low=a.grey)
            print(path, flush=True)
        for ob in [*root.children, root]:
            bpy.data.objects.remove(ob)


if __name__ == "__main__":
    main()
