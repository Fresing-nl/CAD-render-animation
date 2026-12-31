"""Pictures of the frame's forklifts and warehouse trucks (task 0891c) while drawing, and for the owner's page.

    ~/venv/bin/python tools/truck_sheet.py reach_1_6t --out <folder> --shots corner,rear,side [--grey] [--level near] [--set to_lift=3,size=2] [--width 900]
    ~/venv/bin/python tools/truck_sheet.py reach_1_6t --out <folder> --cam "0.2 0 1;1 .8 .3;600"      a view of one's own: where, from which way, millimetres of lens x distance

``<start>`` = one of the ready machines of ``machine_frame.starts()``. Views fit the whole truck; ``high:`` before one = only what stands under 2.4 m."""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):                          # one thread each: beside other programs they wait for each other (100 s instead of 8)
    os.environ.setdefault(_k, "1")
sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
WAY = {"corner": (1, .85, .42), "corner_r": (1, -.85, .42), "rear": (-1, .75, .38), "rear_r": (-1, -.75, .38), "side": (.04, 1, .10), "side_r": (.04, -1, .10), "front": (1, .02, .10), "back": (-1, .02, .10), "top": (-.02, .01, 1), "low": (.9, .8, .04), "high": (-.6, .7, 1.1)}


def text_of(start: str, given: dict) -> dict:
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import machine_frame as F
    sp = V.change(F.starts()[start][1], dirt=0.12)
    f = lambda sp, k: next((q for q in V.fields_of(sp) if q.id == k), None) if hasattr(V, "fields_of") else None                         # noqa: E731,F841
    for k, x in given.items():
        if k == "wear":                                                # "muddy", "dusty" …
            from fresing_render.core.vehicles import paint
            sp = paint.worn(x, sp)
            continue
        try:
            x = float(x) if k not in ("size", "arm_stages", "tool_load") else x
        except ValueError:
            pass
        sp = V.change(sp, **{k: x})
        if sp.get(k) != x:
            raise SystemExit(f"{k}={x!r} did not stay: {sp.get(k)!r}")
    return sp


def points(sp, only=None):
    import numpy as np
    from fresing_render.core.vehicles import machine_frame as F, modular as M
    P = np.concatenate([p.V for pc in F.FRAME.layout(sp).pieces() if only is None or only(pc) for p in M.placed(M.model_of(pc, "light", False, F.BUDGET), pc).parts if len(p.V)])
    return P


def put(scene, sp, level="close", grey=False, at=(0, 0, 0)):
    """A machine of the frame in the scene at any level, "close" too."""
    import bpy
    from fresing_render.blender import lamps as L, vehicles as B
    from fresing_render.core.vehicles import bake, looks, machine_frame as F
    m = F.make(sp, level)
    a, names = bake._arrays(m.parts, m, {})
    me = B._mesh(f"{sp['design']} {level}", a, names, m.lamps)
    ob = bpy.data.objects.new(me.name, me)
    scene.collection.objects.link(ob)
    ob.location = at
    for k, v in B.numbers(sp).items():
        ob[k] = v
    ob["fr_far"] = 0
    if not grey:
        L.add(scene, ob, "OFF", lights=False)
        return ob
    for name, c, r in (("grey", .33, .55), ("grey pane", .10, .25), ("grey cover", None, 0)):
        q = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        q.use_nodes = True
        nt = q.node_tree
        if c is None:
            nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], next(x for x in nt.nodes if x.bl_idname == "ShaderNodeOutputMaterial").inputs[0])
        else:
            b = next(x for x in nt.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (c, c, c, 1), r
    for i, s in enumerate(me.materials):
        key = s.name.removeprefix("FR vehicle ") if s else ""
        me.materials[i] = bpy.data.materials["grey cover" if key == "clear" else "grey pane" if key in looks.GLASS else "grey"]
    return ob


def shoot(todo, folder, width=900, samples=16, grey=False, level="close", tall=.75, dusk=False):
    """``todo`` = [(name, start, {choices}, view), …]; a view = a name of ``WAY``, or "x y z;dx dy dz;size in metres"."""
    import bpy
    import numpy as np
    from mathutils import Vector
    import machine_sheet as MS
    from fresing_render.blender import vehicles as B
    B.FOLDER[0] = ""
    scene = MS.ready(samples)
    cam, sun = MS.stage(scene, dusk, grey)
    last, ob, lens = None, None, 60.0
    k = 36.0 / lens
    for name, start, given, view in todo:
        t = time.time()
        sp = start if isinstance(start, dict) else text_of(start, given)
        if last != (start, given):
            if ob is not None:
                bpy.data.objects.remove(ob)
            ob, last = put(scene, sp, level, grey), (start, given)
        short = view.startswith("low:")
        view_ = view.removeprefix("low:")
        if ";" in view_:
            at, way, size = (q.split() for q in view_.split(";"))
            at, way = Vector([float(q) for q in at]), Vector([float(q) for q in way]).normalized()
            far = float(size[0]) / k
        else:
            P, way = points(sp), Vector(WAY[view_]).normalized()
            P = P[P[:, 2] < 2.45] if short else P
            x = way.cross(Vector((0, 0, 1))).normalized() if abs(way.z) < .99 else Vector((0, 1, 0))
            y = x.cross(way).normalized() * -1
            a, b, d = P @ np.array(x), P @ np.array(y), P @ np.array(way)
            at = x * float(a.max() + a.min()) / 2 + y * float(b.max() + b.min()) / 2 + way * float(d.max() + d.min()) / 2
            far = max(float(np.ptp(a)) / k, float(np.ptp(b)) / k / tall) * 1.10 + float(np.ptp(d)) / 2
        eye = at + way * far
        eye.z = max(eye.z, .12)
        MS.shoot(scene, cam, sun, os.path.join(folder, name + ".jpg"), tuple(eye), tuple(at), lens, tall, width)
        print(f"{name}: {time.time() - t:.0f} s", flush=True)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("start")
    p.add_argument("--out", required=True)
    p.add_argument("--shots", default="corner,rear")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--set", default="")
    p.add_argument("--level", default="close")
    p.add_argument("--width", type=int, default=900)
    p.add_argument("--samples", type=int, default=16)
    p.add_argument("--tall", type=float, default=.75)
    p.add_argument("--grey", action="store_true")
    a = p.parse_args(argv)
    import bpy                                                         # noqa: F401
    os.makedirs(a.out, exist_ok=True)
    given = dict(q.split("=") for q in a.set.split(",") if q)
    views = ([] if a.cam and a.shots == "corner,rear" else [q for q in a.shots.split(",") if q]) + a.cam
    names = [q.replace(":", "_") if ";" not in q else f"cam{k}" for k, q in enumerate(views)]
    shoot([(f"{a.start}_{n}" + ("_grey" if a.grey else ""), a.start, given, q) for n, q in zip(names, views)], a.out, a.width, a.samples, a.grey, a.level, a.tall)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
