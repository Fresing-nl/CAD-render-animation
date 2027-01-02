"""Pictures of a rail vehicle, or of one of its modules (task 0905b).

    ~/venv/bin/python tools/train_sheet.py rail_electric --shots corner,side --out /tmp/look --width 640 --samples 12
    ~/venv/bin/python tools/train_sheet.py rail_electric --cam "14,5,1.7 7,0,2 60 .7" --grey --out /tmp/look      (from any place: at, aim, mm, height by width)
    ~/venv/bin/python tools/train_sheet.py rail_electric --only head --shots face --out /tmp/look                  (only pieces whose role or id begins so)
"""
from __future__ import annotations

import argparse
import functools
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tools")]

# a shot: the camera's place, what it looks at, lens in mm, picture's height by its width (x = the half length over the couplings is added to places written with "e")
SHOTS = {
    "corner": ((19.5, 8.6, 1.75), (2.6, 0, 1.85), 42, .50), "side": ((0, 62, 1.9), (0, 0, 2.15), 110, .30), "face": ((21.0, 0, 1.9), (9.0, 0, 2.05), 105, 1.05), "rear": ((-19.5, 8.6, 1.75), (-2.6, 0, 1.85), 42, .50),
    "cab": ((13.6, 4.6, 1.75), (7.9, .3, 2.25), 38, .80), "high": ((15.5, 7.5, 6.6), (2.6, 0, 2.6), 36, .56), "roof": ((3.4, 5.2, 5.6), (1.6, 0, 3.9), 34, .60), "bogie": ((4.75, 7.6, 1.15), (4.75, 0, .78), 52, .46),
    "bogie_near": ((6.6, 4.3, .95), (4.9, 1.0, .68), 38, .66), "coupling": ((11.6, 1.7, 1.45), (9.1, 0, 1.0), 40, .74), "lamp": ((11.0, 2.4, 1.85), (8.95, 1.05, 1.75), 50, .80), "door": ((7.6, 5.6, 1.9), (6.7, 1.4, 2.0), 48, 1.25),
    "low": ((12.2, 3.6, 1.65), (8.2, .9, 1.75), 26, .75), "panto_up": ((10.2, 5.4, 5.2), (4.9, 0, 4.7), 40, .7),
    "panto": ((9.3, 3.7, 5.0), (5.6, 0, 4.0), 44, .62), "under": ((0, 8.0, 1.2), (0, 0, .85), 48, .42),
}


DIRT = [0.0]
PAINT = {}
SAYS = []


def _lamps():
    from fresing_render.core.vehicles import train_frame
    return train_frame.LAMPS


@functools.lru_cache(1)
def _code():
    """What all of the vehicles' code says, as one short word."""
    import glob
    import hashlib
    h = hashlib.sha1()
    for f in sorted(glob.glob(os.path.join(ROOT, "fresing_render/core/vehicles/**/*.py"), recursive=True)):
        with open(f, "rb") as q:
            h.update(q.read())
    return h.hexdigest()


def model(design, level="close", only="", **choices):
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import train_frame as T
    sp = V.new(V.design(design).kind, design=design, dirt=DIRT[0], seed=3)
    if choices:
        sp = V.change(sp, **choices)
        sp = sp[0] if isinstance(sp, tuple) else sp
    lay = T.FRAME.layout(sp)
    from fresing_render.core.vehicles import modular
    pieces = modular.pieces_at(lay, level)
    if only:
        want = tuple(only.split(","))
        pieces = [p for p in pieces if any(w in repr(p.module.id) or w == p.module.role for w in want)]
    joined, was = modular.joined, modular.model_of

    def kept(p, *a):
        """A module's shape from the last time, when its file has not changed since: none of the vehicles' code, a module draws with others' tables too (task 0905d2: a changed table showed the old shape)."""
        import hashlib
        import pickle
        import tempfile
        if p.module.make is None:
            return was(p, *a)
        h = hashlib.sha1((_code() + repr(sorted(p.v.key())) + p.v.key() + repr(p.share) + repr(a[:2]) + p.module.id + str(p.mirrored)).encode()).hexdigest()
        f = os.path.join(tempfile.gettempdir(), "train_sheet", h)
        if not os.path.exists(f):
            os.makedirs(os.path.dirname(f), exist_ok=True)
            m = was(p, *a)
            m.skin = None
            with open(f + str(os.getpid()), "wb") as q:
                pickle.dump(m, q)
            os.replace(f + str(os.getpid()), f)
        with open(f, "rb") as q:
            return pickle.load(q)
    modular.model_of = kept
    SAYS[:] = [(p.says, modular.spun(kept(p, level, False, T.BUDGET), p).parts) for p in pieces if p.says]
    return sp, joined(pieces, lay.axle_list(), level, False, T.BUDGET)


def put(scene, design, level="close", colour="", state="OFF", grey=False, only="", **choices):
    import bpy
    from fresing_render.blender import lamps as L, vehicles as B
    from fresing_render.core import vehicles as V
    from fresing_render.core.vehicles import bake, looks
    sp, m = model(design, level, only, **choices)
    own, SAYS[:] = [(z, [q for q in ps if q.mat == "number"]) for z, ps in SAYS], []         # what stands on a container: its own number
    a, names = bake._arrays([q for q in m.parts if not (own and q.name.startswith("BOX "))], m, {})
    me = B._mesh(f"{design} {level}", a, names, m.lamps)
    ob = bpy.data.objects.new(me.name, me)
    scene.collection.objects.link(ob)
    sp["paint"] = {**(sp.get("paint") or {}), "scheme": "one", "c1": colour or V.design_of(sp).colour, **PAINT}
    for k, v in B.numbers(sp).items():
        ob[k] = v
    ob["fr_far"] = 0
    print(f"{design} {level}: {sum(len(p.T) for p in m.parts):,} triangles, {len(m.parts)} parts")
    if grey:
        g, d = (bpy.data.materials.new(n) for n in ("grey", "grey pane"))
        for q, c, r in ((g, (.33, .33, .33, 1), .55), (d, (.10, .10, .10, 1), .25)):
            q.use_nodes = True
            b = next(x for x in q.node_tree.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = c, r
        away = bpy.data.materials.new("grey cover")
        away.use_nodes = True
        nt = away.node_tree
        nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], next(x for x in nt.nodes if x.bl_idname == "ShaderNodeOutputMaterial").inputs[0])
        for i, s in enumerate(me.materials):
            key = s.name.removeprefix("FR vehicle ") if s else ""
            me.materials[i] = away if key == "clear" else d if key in looks.GLASS else g
    else:
        marks(scene, ob, sp, m)
        for i, (says, ps) in enumerate(own):
            if not ps:                                             # (no letters far away)
                continue
            a, names = bake._arrays(ps, m, {})
            q = bpy.data.objects.new(f"texts {i}", B._mesh(f"texts {i}", a, names, []))
            scene.collection.objects.link(q)
            for k in ob.keys():
                if k.startswith("fr_v"):
                    q[k] = ob[k]
            for j, z in enumerate(says):
                q[f"fr_v_z{j + 1}"] = z
        L.add(scene, ob, state, lights=state != "OFF")
        if state != "OFF":                                                        # it drives forward: white in front, red behind (the train sets this for its cars)
            ob["fr_lamp_" + _lamps()["rear", "red"]] = 1.0
    return ob


def marks(scene, ob, sp, m):
    """What stands large on the side."""
    import bpy
    from fresing_render.blender import vehicle_marks as K, vehicles as B
    ob[B.SHAPE] = ob.name
    for side, x, z, w, h, y in m.logo:
        img = K.picture(sp, (side, x, z, w, h, y)) if K.choice(sp) else None
        if img is not None:
            fit = min(w, h * img.size[0] / img.size[1])
            q = bpy.data.objects.new("mark", B._logo_mesh(ob, img, side, x, z, fit, fit * img.size[1] / img.size[0], y))
            scene.collection.objects.link(q)


def track(scene, half=60.0):
    """Two rails on sleepers in a bed of stones, so that it stands on something."""
    import bpy
    import numpy as np
    rng = np.random.default_rng(4)

    def mesh(name, V, F, col, rough, metal=0.0):
        me = bpy.data.meshes.new(name)
        me.from_pydata(V, [], F)
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        b = next(q for q in m.node_tree.nodes if q.bl_idname == "ShaderNodeBsdfPrincipled")
        b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value, b.inputs["Metallic"].default_value = (*col, 1), rough, metal
        me.materials.append(m)
        ob = bpy.data.objects.new(name, me)
        scene.collection.objects.link(ob)
        return ob
    box = lambda x0, x1, y0, y1, z0, z1: ([(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)])                # noqa: E731

    def many(name, boxes, *look):
        V, F = [], []
        for b in boxes:
            v, f = box(*b)
            F += [tuple(q + len(V) for q in t) for t in f]
            V += v
        return mesh(name, V, F, *look)
    for s in (1, -1):
        y = s * .7535
        many("rail head", [(-half, half, y - .036, y + .036, -.040, 0)], (.55, .54, .52), .22, 1.0)
        many("rail", [(-half, half, y - .009, y + .009, -.15, -.035), (-half, half, y - .07, y + .07, -.172, -.150)], (.10, .055, .035), .8)
    many("sleepers", [(k * .6 - .13, k * .6 + .13, -1.3, 1.3, -.40, -.18) for k in range(int(-half / .6), int(half / .6))], (.25, .24, .225), .9)
    x, y = np.meshgrid(np.arange(-half, half, .20), np.arange(-3.4, 3.4, .05), indexing="ij")
    z = np.where(np.abs(y) < 1.75, -.235, -.235 - (np.abs(y) - 1.75) * .62) + rng.uniform(-.02, .02, x.shape)
    n = x.shape
    i = (np.arange(n[0] - 1)[:, None] * n[1] + np.arange(n[1] - 1)[None]).ravel()
    bed = mesh("bed", np.stack([x, y, z], -1).reshape(-1, 3).tolist(), np.stack([i, i + n[1], i + n[1] + 1, i + 1], 1).tolist(), (.20, .185, .17), .95)
    V, F = [], []
    k = np.array([(-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]) * .5
    f = np.array([(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    m = 42000
    c = np.stack([rng.uniform(-22, 22, m), rng.uniform(-3.0, 3.0, m), np.zeros(m)], 1)
    c[:, 2] = np.where(np.abs(c[:, 1]) < 1.75, -.225, -.225 - (np.abs(c[:, 1]) - 1.75) * .62)
    q, _r = np.linalg.qr(rng.normal(size=(m, 3, 3)))
    V = (np.einsum("mij,vj->mvi", q, k) * rng.uniform(.025, .055, (m, 1, 1)) + c[:, None]).reshape(-1, 3)
    F = (f[None] + 8 * np.arange(m)[:, None, None]).reshape(-1, 4)
    mesh("stones", V.tolist(), F.tolist(), (.23, .21, .19), .9)
    return bed


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("design")
    p.add_argument("--shots", default="")
    p.add_argument("--cam", action="append", default=[])
    p.add_argument("--out", required=True)
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--level", default="close")
    p.add_argument("--only", default="")
    p.add_argument("--dirt", type=float, default=0.0)
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--grey", action="store_true")
    p.add_argument("--colour", default="")
    p.add_argument("--paint", default="", help="paint as JSON: {\"scheme\": \"halves\", \"c1\": …}")
    p.add_argument("--tag", default="")
    p.add_argument("--set", default="", help="choices as JSON")
    p.add_argument("--turn", type=float, default=42.0)
    p.add_argument("--threads", type=int, default=0)
    p.add_argument("--no-track", action="store_true")
    a = p.parse_args(argv)
    DIRT[0] = a.dirt
    import json
    PAINT.update(json.loads(a.paint) if a.paint else {})
    import machine_sheet as S
    os.makedirs(a.out, exist_ok=True)
    t = time.time()
    scene = S.ready(a.samples)
    if a.threads:
        scene.render.threads_mode, scene.render.threads = "FIXED", a.threads
    cam, sun = S.stage(scene, a.dusk, a.grey)
    floor = scene.objects.get("floor")
    if floor is not None:
        floor.location.z = -.75 if not a.no_track else 0
    if not a.no_track:
        track(scene)
    put(scene, a.design, a.level, a.colour, "DRIVING" if a.dusk else "OFF", a.grey, a.only, **(json.loads(a.set) if a.set else {}))
    shots = [(n, *SHOTS[n]) for n in a.shots.split(",") if n] + [(f"cam{i + 1}", *S.cam_text(c)) for i, c in enumerate(a.cam)]
    for n, at, to, lens, shape in shots:
        S.shoot(scene, cam, sun, os.path.join(a.out, f"{a.tag}{n}{'_grey' if a.grey else ''}{'_dusk' if a.dusk else ''}.jpg"), at, to, lens, shape, a.width, turn=a.turn)
    print(f"{time.time() - t:.0f} s")


if __name__ == "__main__":
    main()
