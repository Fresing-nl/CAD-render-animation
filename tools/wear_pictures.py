"""Task 0921a: one chain hoist, one crane and one CAD machine at the ready ones of "How worn, how dirty", the same camera, and
the seconds each picture took to draw.

    ~/venv/bin/python tools/wear_pictures.py <out folder> --what hoist|crane|mill [--steps NEW,NEARLY,SLIGHT,HARD,WORN]
        [--px 1200] [--samples 64] [--bare]          --bare: the wear taken out of the looks altogether (what all new must cost)
    ~/venv/bin/python tools/wear_pictures.py <out folder> --sheet <what>        one picture of the five, with their names

Blender as a Python module, no graphics card.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]
STEPS = "NEW,NEARLY,SLIGHT,HARD,WORN"


def _thing(sc, name: str, mesh, look: tuple):
    import bpy
    from fresing_render.blender import build, materials
    me = bpy.data.meshes.new(name)
    me.from_pydata(mesh.verts.tolist(), [], mesh.tris.tolist())
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(30.0))
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    ob[build.PROP_KIND], ob[build.PROP_NAME] = "part", name
    me.materials.append(materials.ensure_material(*look))
    return ob


def hoist(sc):
    """The chain hoist CH-5 of the gear library under a painted beam, its hook half way down."""
    import bpy
    import crane_pictures as P
    from fresing_render.blender import condition
    from fresing_render.core import lifting_shapes as S
    up = np.eye(4)
    up[2, 3] = 1.75
    body = S.hoist(0.60, 5.0).moved(up)
    out, d = body.points["out"], 0.010
    fall = [out + [0.03 * s, 0.0, 0.0] for s in (-1, 1)]
    end = out[2] - 0.22
    links = [S.chain_link(d).moved(M) for a in fall for M in S.chain_along(a, (a[0], a[1], end), d)]
    hand = body.points["hand"]
    loop = [S.chain_link(0.005).moved(M) for s in (-1, 1)
            for M in S.chain_along(hand + [0.105 * s, 0.0, 0.0], hand + [0.105 * s, 0.0, -0.95], 0.005)]
    block = S.box((0.0, out[1], end - 0.05), (0.13, 0.07, 0.13))
    low = np.eye(4)
    low[:3, 3] = (0.0, out[1], end - 0.115 - 3.25 * 0.024)
    paint, steel = ("Hoist paint", "paint_satin", "RAL 2004"), ("Hoist steel", "steel_raw", "")
    beam = S.join(S.box((0, 0, 1.94), (1.5, 0.16, 0.014)), S.box((0, 0, 2.03), (1.5, 0.010, 0.17)), S.box((0, 0, 2.12), (1.5, 0.16, 0.014)),
                  S.plate_ring((0, 0, 1.80), 0.032, 0.06, 0.022), S.box((0, 0, 1.895), (0.09, 0.022, 0.09)))
    obs = [_thing(sc, "HOIST BODY", body, paint), _thing(sc, "HOIST BLOCK", block, paint),
           _thing(sc, "LOAD CHAIN", S.join(*links), steel), _thing(sc, "HAND CHAIN", S.join(*loop), steel),
           _thing(sc, "HOIST HOOK", S.hook(0.024, True, "eye_latch").moved(low), steel),
           _thing(sc, "RUNWAY BEAM", beam, ("Beam paint", "paint_satin", "RAL 5010"))]
    bpy.context.view_layer.update()
    P.camera(sc, (1.0, -2.3, 1.25), (0.0, -0.05, 1.42), 72.0)

    def wear(level):
        for ob in obs:
            ob[condition.CO.CHOICE] = level
            condition.dress(sc, [ob], "GEAR" if "CHAIN" in ob.name or "HOOK" in ob.name else "THING")
    return wear


def crane(sc):
    import crane_pictures as P
    from fresing_render.blender import condition
    c, _ld, _t = P.set_up(sc, "KB-20", os.path.join(P.DATA, "lifting"))
    lo, hi = P._bounds([o for o in condition.parts_of(sc, c.root) if "CHASSIS" in o.name or "CAB" in o.name])
    t = (lo + hi) / 2
    P.camera(sc, (t[0] + 6.2, t[1] - 9.0, 1.7), (t[0], t[1], 1.55), 38.0)
    return lambda level: condition.set_machine(sc, c.root, level)


def mill(sc):
    """The invented test mill of the repository as it comes in from its STEP file."""
    import bpy
    import crane_pictures as P
    from fresing_render.blender import build, condition
    bpy.ops.fresing.import_step(filepath=os.path.join(P.DATA, "test_mill.step"), quality="fine")
    root = build.model_roots(sc)[0]
    lo, hi = P._bounds([o for o in condition.parts_of(sc, root)])
    t = (lo + hi) / 2
    P.camera(sc, t + np.array([0.62, -0.95, 0.30]) * 1.75 * float(np.linalg.norm(hi - lo)) / 1.2, t, 50.0)
    return lambda level: condition.set_machine(sc, root, level)


def sheet(out: str, what: str, steps: list) -> str:
    from fresing_render.core import condition as CO
    cmd = ["montage"]
    for k in steps:
        cmd += ["-label", CO.LABELS[k], os.path.join(out, f"{what}_{k.lower()}.png")]
    path = os.path.join(out, f"{what}.jpg")
    subprocess.run([*cmd, "-pointsize", "34", "-tile", "5x1" if what == "hoist" else "3x2", "-geometry", "+8+8", "-quality", "88", path], check=True)
    return path


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("out")
    ap.add_argument("--what", choices=("hoist", "crane", "mill"), default="hoist")
    ap.add_argument("--steps", default=STEPS)
    ap.add_argument("--px", type=int, default=1200)
    ap.add_argument("--samples", type=int, default=64)
    ap.add_argument("--sheet", default="")
    ap.add_argument("--bare", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    if a.sheet:
        print(sheet(a.out, a.sheet, a.steps.split(",")))
        return 0
    import bpy
    import crane_pictures as P
    from fresing_render.blender import condition
    sc = P.start()
    wear = globals()[a.what](sc)
    if a.what != "crane":
        bpy.ops.fresing.light_look(look="PRODUCT")
    else:
        bpy.ops.fresing.light_look(look="PRODUCT")
        sc.fresing.background = "QUAY"
    if a.bare:
        condition.wire = lambda *x, **k: None
    took = {}
    for level in a.steps.split(","):
        wear(level)
        bpy.context.view_layer.update()
        took[level] = round(P.still(sc, os.path.join(a.out, f"{a.what}_{level.lower()}.png"), a.px, a.samples, tall=a.what == "hoist"), 1)
        print(a.what, level, took[level], "s", flush=True)
    print(json.dumps(took))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
