"""Pictures of excavators' attachments (task 0908e): contact sheets while drawing, and the page for the owner's OK.

    ~/venv/bin/python tools/attachment_sheet.py contact --out /tmp/x --only cable,rock_bucket --tonnes 22 [--colour] [--pose open=30] [--level light]
"""
from __future__ import annotations

import argparse
import math
import os
import sys
import time

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]

import numpy as np

YELLOW, GREY = "#E8A200", "#808080"


def scene_of(width, height, samples):
    import bpy
    import fresing_render                                             # noqa: F401
    import vehicle_sheet as VS
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    cam, sun = VS._stage(scene)
    r, c = scene.render, scene.cycles
    r.engine, c.samples, c.use_denoising = "CYCLES", samples, True
    r.resolution_x, r.resolution_y, r.resolution_percentage = width, height, 100
    r.image_settings.file_format, r.image_settings.quality = "JPEG", 84
    return scene, cam, sun


def look_at(cam, sun, at, eye):
    from mathutils import Matrix, Vector
    at, eye = Vector(at), Vector(eye)
    cam.matrix_world = Matrix.Translation(eye) @ (eye - at).to_track_quat("Z", "Y").to_matrix().to_4x4()
    side = Vector((eye.x - at.x, eye.y - at.y, 0)).normalized()
    sun.matrix_world = (Matrix.Rotation(math.radians(38), 3, "Z") @ side + Vector((0, 0, .95))).to_track_quat("Z", "Y").to_matrix().to_4x4()


def paint_of(colour) -> dict:
    from fresing_render.blender import vehicles as B
    from fresing_render.core import vehicles as V
    d = V.design("machine_digger")
    return B.numbers(V.change(V.new(d.kind, design=d.id), paint={"scheme": "one", "c1": colour}))


def draw(scene, pieces, colour, name="thing", level="near", at=(0, 0, 0)):
    """Pieces as one mesh with the app's own materials."""
    import bpy
    from fresing_render.blender import build, vehicles as B
    from fresing_render.core.vehicles import machine_frame as F, modular as M
    V, N, T, mats, n = [], [], [], [], 0
    for q in pieces:
        for p in M.placed(M.model_of(q, level, False, F.BUDGET), q).parts:
            if len(p.T):
                V.append(p.V)
                N.append(p.N)
                T.append(np.asarray(p.T) + n)
                mats += [p.mat] * len(p.T)
                n += len(p.V)
    V, N, T = np.concatenate(V), np.concatenate(N), np.concatenate(T)
    me = build._new_mesh(name, V.astype("f4"), N.astype("f4"), T.astype("i4"))
    me.materials.clear()
    have, slot = np.unique(mats, return_inverse=True)
    for k in have:
        me.materials.append(B.material(k))
    me.polygons.foreach_set("material_index", slot.astype(np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(T), bool))
    B._attribute(me, "rest", "FLOAT_VECTOR", "POINT", (V + (6.0, 0, 3.0)).astype("f4"))
    B._attribute(me, "spray", "FLOAT", "POINT", np.zeros(len(V), "f4"))
    B._attribute(me, "zone", "FLOAT", "FACE", np.zeros(len(T), "f4"))
    ob = bpy.data.objects.new(name, me)
    for k, v in paint_of(colour).items():
        ob[k] = v
    ob["fr_v_dirt"] = 0.0
    ob.location = at
    scene.collection.objects.link(ob)
    return ob, len(T)


DOWN = np.array([[0, 0, 1.0, 0], [0, 1.0, 0, 0], [-1.0, 0, 0, 0], [0, 0, 0, 1.0]])      # as it hangs from a stick that hangs


def contact(ids, tonnes, folder, pose, own, colour, level, width, samples, name, cols=4, turn=-32.0, under="", lie=False):
    """All of them in one picture, each as big as the others."""
    import bpy
    from mathutils import Matrix
    from fresing_render.core.vehicles import tool_row as R
    t0 = time.time()
    rows_ = math.ceil(len(ids) / cols)
    cell = width / cols
    scene, cam, sun = scene_of(width, round(cell * .92 * rows_), samples)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = cols * 1.0
    up = math.radians(24)
    for k, i in enumerate(ids):
        i, _, more = i.partition(":")
        two = [(a, num(b)) for a, b in (q.split("=") for q in more.split("+") if q)]
        m = R.F.module("tool", i)
        P = {q: v for q, v in [*pose.items(), *two] if q in {x.id for x in m.moves} and not isinstance(v, str)}
        O = {q: v for q, v in [*own.items(), *two] if q in {f.id for f in m.fields} and (isinstance(v, str) or q not in {x.id for x in m.moves})}
        if lie:
            a = R.lying(i, tonnes, O, P)
        else:
            A = R.Alone(i, tonnes, O, P)
            e = np.ptp(A.points(), axis=0)
            hangs = any(n.id == "tool_hang" for n in A.rig.nodes.values()) or e[2] > 2.2 * e[0]
            a = R.Alone(i, tonnes, O, P, under, np.eye(4) if hangs else DOWN)
        for f in a.faults():
            print("   ", i, f)
        Q = a.points()
        c, h = (Q.min(0) + Q.max(0)) / 2, np.linalg.norm(Q.max(0) - Q.min(0)) / 2
        ob, tris = draw(scene, a.pieces(), YELLOW if colour else GREY, i, level)
        s = .47 / h
        x, y = (k % cols - (cols - 1) / 2), (rows_ - 1) / 2 - k // cols
        ob.matrix_world = Matrix.Translation((x, y * .92 * math.sin(up) * 0 - y * 0, y * .92 / math.cos(up) + 5)) @ Matrix.Scale(s, 4) @ Matrix.Rotation(math.radians(turn), 4, "Z") @ Matrix.Translation(tuple(-c))
        print(f"{i}: {np.round(Q.max(0) - Q.min(0), 2)} m, {tris} triangles", flush=True)
    d = 30
    look_at(cam, sun, (0, 0, 5), (0, -d * math.cos(up), 5 + d * math.sin(up)))
    fl = bpy.data.objects.get("floor")
    fl.location.z = -20
    scene.render.filepath = os.path.join(folder, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print(f"{name}: {time.time() - t0:.0f} s", flush=True)


def num(x):
    try:
        return float(x)
    except ValueError:
        return x


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("what", choices=("contact",))
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="")
    p.add_argument("--tonnes", type=float, default=22.0)
    p.add_argument("--pose", default="")
    p.add_argument("--own", default="")
    p.add_argument("--under", default="")
    p.add_argument("--level", default="near")
    p.add_argument("--name", default="contact")
    p.add_argument("--cols", type=int, default=4)
    p.add_argument("--turn", type=float, default=-32.0)
    p.add_argument("--width", type=int, default=1400)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--colour", action="store_true")
    p.add_argument("--lie", action="store_true")
    a = p.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    pairs = lambda t: {k: num(v) for k, v in (q.split("=") for q in t.split(",") if q)}      # noqa: E731
    contact(a.only.split(","), a.tonnes, a.out, pairs(a.pose), pairs(a.own), a.colour, a.level, a.width, a.samples, a.name, a.cols, a.turn, a.under, a.lie)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
