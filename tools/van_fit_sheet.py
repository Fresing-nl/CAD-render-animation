"""Pictures of what goes in and on a van (task 0887f): one thing at a time, and whole vans, on 0887b's large van.

    ~/venv/bin/python tools/van_fit_sheet.py --make                                       (the vans once, kept on disk: about 1 minute)
    ~/venv/bin/python tools/van_fit_sheet.py --set '{"at_front": ["bar"]}' --shot front --out /tmp/look/bar.jpg [--dusk] [--grey] [--open rear,slide]
    ~/venv/bin/python tools/van_fit_sheet.py --jobs jobs.json                              ([{"set": …, "shot": …, "out": …, …}, …]: one empty project for all of them)

0887b's van is no module of the frame yet and its doors do not open: this tool puts it in as one (``adapter``) and swings its doors itself (``opened``).
"""
from __future__ import annotations

import argparse
import json
import os
import pickle
import sys
import time

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
KEEP = os.environ.get("VAN_FIT_KEEP", "/tmp/van_fit_keep")
TAIL = {"medium_high": -4.893, "long_high": -5.743}
RIDE = .05
# a shot: camera, what it looks at, lens, height by width. x is counted from the front axle; "r" = from the van's end
SHOTS = {
    "front": ((4.9, -3.0, 1.35), (.55, -.05, .80), 50, .66), "nose": ((3.6, -1.5, 1.05), (.92, -.02, .66), 50, .66), "roof_front": ((3.9, -2.7, 3.55), (-1.35, .04, 2.50), 82, .60),
    "roof": ((2.6, -4.6, 4.2), (-2.75, -.02, 2.50), 64, .60), "roof_rear": (("r", -3.6, 2.6, 3.6), ("r", .75, 0, 2.52), 66, .62), "rear": (("r", -4.6, 2.4, 1.55), ("r", .3, 0, 1.25), 45, .72),
    "tail": (("r", -2.6, 1.5, 1.0), ("r", .1, 0, .60), 45, .66), "door": ((-1.3, -5.6, 1.75), (-2.25, -.2, 1.35), 40, .72), "inside": (("r", -2.4, .50, 1.68), ("r", 2.4, -.02, 1.28), 26, .80), "inside_l": (("r", -2.1, -.85, 1.70), ("r", 1.75, .45, 1.22), 30, .74),
    "inside_r": (("r", -2.1, .85, 1.70), ("r", 1.75, -.45, 1.22), 30, .74), "corner": ((6.7, -4.7, 1.75), (-1.35, .10, 1.28), 56, .62), "back": (("r", -5.7, -4.1, 1.95), ("r", 2.1, 0, 1.25), 53, .62), "right": ((-2.0, -13, 1.6), (-2.0, 0, 1.35), 70, .55),
    "right_near": ((1.2, -7.2, 1.9), (-2.35, -.6, 1.42), 45, .62), "rear_r": (("r", -4.3, -2.6, 1.75), ("r", .4, -.1, 1.45), 45, .74), "side": ((-.2, -5.2, 1.3), (-2.0, -.9, .8), 45, .60), "low_side": ((1.8, -4.2, 1.0), (-1.75, -.9, .55), 50, .60)}


def cached(size, glazed, level="close"):
    """0887b's van: its parts and lamps, made once."""
    f = os.path.join(KEEP, f"{size}_{'glass' if glazed else 'plain'}_{level}.pickle")
    if not os.path.exists(f):
        from fresing_render.core.vehicles import kit
        from fresing_render.core.vehicles.vans_new import large
        with kit.at_level(level):
            m = large.make(size, level, glazed=glazed, ride=RIDE)
        os.makedirs(KEEP, exist_ok=True)
        with open(f + ".new", "wb") as h:
            pickle.dump((m.parts, m.lamps), h)
        os.replace(f + ".new", f)
    with open(f, "rb") as h:
        return pickle.load(h)




def split(p, hit):
    """Triangles that go and those that stay."""
    from dataclasses import replace
    out = []
    for keep in (hit, ~hit):
        T = p.T[keep]
        u, back = np.unique(T, return_inverse=True)
        out.append(replace(p, V=p.V[u], N=p.N[u], uv=p.uv[u] if p.uv is not None else None, T=back.reshape(T.shape)) if len(T) else None)
    return out


REAR = ("REAR DOOR", "REAR GLASS", "HANDLE BOWL", "DOOR HANDLE", "HINGE PIN", "HINGE BOLT", "PLATE BOWL", "NUMBER PLATE", "PLATE LAMP", "BADGE")
SLIDE = ("SLIDING DOOR", "SLIDE GUARD", "HANDLE BOWL", "DOOR HANDLE", "SIDE MARKER")
MINE = ("MARK", "WARNING PLATE", "LETTERS", "PLATE HOLDER", "REAR LADDER", "LADDER HOLDER", "LADDER RUNG", "RUNG TREAD", "WINDOW GRILLE", "GRILLE FOOT", "FLASHER", "SIDE STRIPE", "SIDE MARK")
SHELL = ("INNER", "JOINT", "BODY")


def cut_at(p, x):
    """The part's triangles cut in two where they cross the plane at x, so that a mark ends at the door's edge."""
    from dataclasses import replace
    V, N, uv, T = list(p.V), list(p.N), None if p.uv is None else list(p.uv), []

    def mid(i, j):
        f = (x - V[i][0]) / (V[j][0] - V[i][0])
        for A in (V, N) + (() if uv is None else (uv,)):
            A.append(A[i] + f * (A[j] - A[i]))
        return len(V) - 1
    for t in p.T.tolist():
        side = [V[i][0] > x for i in t]
        if len(set(side)) == 1 or min(abs(V[i][0] - x) for i in t) < 1e-6:
            T.append(t)
            continue
        k = next(k for k in range(3) if side.count(side[k]) == 1)
        a, b, c = t[k], t[(k + 1) % 3], t[(k + 2) % 3]
        m, n = mid(a, b), mid(a, c)
        T += [[a, m, n], [m, b, c], [m, c, n]]
    return replace(p, V=np.array(V), N=np.array(N), uv=None if uv is None else np.array(uv), T=np.array(T))


def without(parts, inside):
    """The sheets' backs without what reaches into an opening."""
    out = []
    for p in parts:
        if p.name.startswith(SHELL) and p.node == "body":
            V = p.V[p.T]
            hit = np.zeros(len(V), bool)
            for a in ((1, 0, 0), (0, 1, 0), (0, 0, 1), (.5, .5, 0), (0, .5, .5), (.5, 0, .5), (1 / 3,) * 3, (.7, .15, .15), (.15, .7, .15), (.15, .15, .7)):
                hit |= inside(np.einsum("nij,i->nj", V, np.array(a)))
            if hit.any():
                p = split(p, ~hit)[0]
        if p is not None:
            out.append(p)
    return out


def hinged(parts, lamps, tail, doors, z=RIDE):
    """The doors standing open: what lies in a leaf's field is taken along; its inner side gets a board."""
    from dataclasses import replace
    from fresing_render.core.vehicles.kit import rbox
    t = tail
    lean = lambda Z: .055 * np.clip((Z - z - 1.1) / 1.2, 0, 1)                                    # noqa: E731
    if "rear" in doors:                                            # first what of the shell's back reaches into the room, through its lining
        parts = without(parts, lambda P: (P[:, 0] > t + .10) & (P[:, 0] < -1.62) & (P[:, 2] > .62 + z) & (P[:, 2] < 2.38 + z) & (np.abs(P[:, 1]) < .885 - .105 * (P[:, 2] - .557 - z) / 1.83))
        parts = without(parts, lambda P: (P[:, 0] < t + .22) & (np.abs(P[:, 1]) < .80) & (P[:, 2] > .59 + z) & (P[:, 2] < 2.34 + z))
        for s in (1, -1):
            pin, a = np.array([t + .055, s * .845, 0]), np.radians(-s * 158 if "wide" in doors else -s * 100)
            c, n = np.cos(a), np.sin(a)
            R = np.array([[c, -n, 0], [n, c, 0], [0, 0, 1]])
            new = []
            for p in parts:
                C = p.V[p.T].mean(1)
                on = (C[:, 0] < t + .16 + lean(C[:, 2])) & (C[:, 1] * s > 0) & (C[:, 2] > .50 + z)
                if not p.name.startswith((*REAR, *MINE)) or p.name in FIT or p.node != "body" or not on.any():
                    new.append(p)
                    continue
                go, stay = split(p, on)
                if stay is not None:
                    new.append(stay)
                new.append(go.moved(t=-pin).moved(R, pin))
            parts = new
            board = [rbox("DOOR LINER", "van_trim", (.012, .66, .70), (t + .075, s * .42, .93 + z), .02, 2)]
            board += [rbox("DOOR LINER", "body", (.030, y, h), (t + .066 + float(lean(np.array(zz + z))), s * yy, zz + z), .012, 2) for y, h, yy, zz in ((.80, .10, .425, .56), (.80, .09, .425, 1.335), (.78, .20, .415, 2.23),
                      (.080, .72, .045, .93), (.080, .72, .785, .93), (.080, .80, .045, 1.75), (.090, .80, .770, 1.75))]
            parts += [p.moved(t=-pin).moved(R, pin) for p in board]
            lamps = [replace(q, at=tuple((np.array(q.at) - pin) @ R.T + pin), aim=tuple(R @ np.array(q.aim))) if q.name.startswith("flash_rear") and q.at[1] * s > 0 else q for q in lamps]
        O = [(-.79, 2.26 + z), (-.79, 2.30 + z), (-.64, 2.392 + z), (.64, 2.392 + z), (.79, 2.30 + z), (.79, 2.26 + z), (.80, 2.26 + z), (.80, 2.306 + z), (.645, 2.400 + z), (-.645, 2.400 + z), (-.80, 2.306 + z), (-.80, 2.26 + z)]
        from fresing_render.core.vehicles.kit import FRONT, plate
        parts.append(plate("DOOR FRAME", "van_trim", O, FRONT, t + .13, -1.61))                       # the ceiling's cover
        rim = [(.60, .010, -.80), (.60, .010, .80), (2.32, .10, .76), (2.36, .11, .70), (2.36, .11, -.70), (2.32, .10, -.76)]
        from fresing_render.core.vehicles.kit import bar
        P = [(t + .035 + float(lean(np.array(q + z))), y, q + z) for q, _x, y in rim]
        parts += [bar("DOOR SEAL", "rubber", P, [(-.016, -.03), (.016, -.03), (.016, .02), (-.016, .02)], [1.0, 0, 0], closed=True), bar("DOOR FRAME", "body", [(x + .06, y * 1.02, q + (.012 if q > 1 else -.012)) for x, y, q in P],
                  [(-.05, -.03), (.09, -.03), (.09, .010), (-.05, .010)], [1.0, 0, 0], closed=True)]
    if "slide" in doors:
        parts = without(parts, lambda P: (P[:, 1] < -.70) & (P[:, 0] < -1.50) & (P[:, 0] > -3.02) & (P[:, 2] > .30 + z) & (P[:, 2] < 2.06 + z))
        new = []
        parts = [cut_at(cut_at(p, -1.468), -3.047) if p.name.startswith(MINE) and p.node == "body" and len(p.T) else p for p in parts]
        for p in parts:
            C = p.V[p.T].mean(1)
            on = (C[:, 1] < -.70) & (C[:, 0] < -1.468) & (C[:, 0] > -3.047) & (C[:, 2] > .295 + z) & (C[:, 2] < 2.125 + z)
            if not p.name.startswith((*SLIDE, *MINE)) or p.name in FIT or p.node != "body" or not on.any():
                new.append(p)
                continue
            go, stay = split(p, on)
            if stay is not None:
                new.append(stay)
            new.append(go.moved(t=(-1.50, -.085, 0)))
        parts = new
        parts += [rbox("DOOR FRAME", "body", (.05, .09, 1.76), (x, -.885, 1.20 + z), .012, 2).moved(np.array([[1, 0, 0], [0, 1, .055], [0, 0, 1.0]]), (0, -.055 * 1.2, 0)) for x in (-1.482, -3.03)]
        parts += [rbox("DOOR FRAME", "body", (1.58, .09, .06), (-2.255, -.845, 2.08 + z), .012, 2), rbox("DOOR FRAME", "black", (1.56, .15, .025), (-2.255, -.905, .555 + z), .006, 2), rbox("DOOR FRAME", "black", (1.56, .15, .02), (-2.255, -.915, .33 + z), .006, 2),
                  rbox("DOOR FRAME", "van_trim", (1.56, .015, .20), (-2.255, -.850, .44 + z), .004, 1), rbox("DOOR LINER", "van_trim", (1.42, .012, .80), (-3.75, -.985, .85 + z), .02, 2)]
    return parts, lamps


READY = []
FIT = set()


def adapter():
    """0887b's van as the frame's large one."""
    from dataclasses import replace
    from fresing_render.core.vehicles import van_frame as F
    from fresing_render.core.vehicles.kit import Model
    old = F.module("van", "large")

    def make(v):
        size = "long_high" if v.wheelbase > 4 else "medium_high"
        parts, lamps = cached(size, v.rear_doors != "doors")
        parts = [replace(p, mat="van_trim") if p.mat == "trim" else p for p in parts if p.name not in ("LOAD FLOOR", "BULKHEAD")]
        from fresing_render.core.vehicles.kit import rbox
        t = TAIL[size]
        parts += [rbox("LOAD FLOOR", "van_trim", (-1.62 - t - .04, 1.74, .02), ((-1.62 + t + .04) / 2, 0, .595), 0, 0)]
        for s in (1, -1):
            parts.append(rbox("WHEEL BOX", "van_trim", (.90, .25, .24), (-v.wheelbase, s * .80, .72), .05, 3))
        if v.wall != "none":
            parts.append(rbox("BULKHEAD", "van_trim", (.025, 1.78, 1.55), (-1.585, 0, 1.38), .02, 2))
            parts.append(rbox("BULKHEAD", "van_trim", (.025, 1.60, .30), (-1.585, 0, 2.26), .02, 2))
        return Model(list(parts), None, list(lamps))

    def seam(v):
        q = old.seam(v)
        t = v.rear + .093
        return replace(q, front=1.0, width=2.04, floor=.607, half=.905, half_top=.80, tail=t + .10, ceiling=.10, boxes=(.67, .50), arch=.46, top=(-1.42, v.rear + .26, .72), dip=.027, panel=.093, free=((-.350, -.005, .985, 1.115), (-.565, -.435, 1.245, 1.355)), side=(-1.47, -3.04),
                       glass=(.085, .752, 1.422 - .0, 2.056), mounts={"bumper": F.Mount((1.0, 0.0, .55), (1.0, 0.0, 0.0), .9, .25), "grille": F.Mount((.945, 0.0, .945), (1.0, 0.0, 0.0), .9, .25)})
    F.drop("van", "large")
    F.add(replace(old, make=make, seam=seam, roofs={**old.roofs, "high": replace(old.roofs["high"], high=2.535)}, opens=("slide", "rear", "work"), floors={}))
    return F


def whole(sp, doors=(), near=False):
    """The van of a text as one model, without the frame's own wheels (0887b's has them)."""
    from fresing_render.core.vehicles import van_frame as F
    from fresing_render.core.vehicles.modular import joined
    from fresing_render.core.vehicles import modular
    lay = F.FRAME.layout(sp)
    ps = [p for p in lay.pieces() if p.kind in ("cab", "thing")]
    if near:                                                       # what stands on the floor or at a wall, moved to the rear doors for its picture
        from dataclasses import replace
        long = {id(q.thing): q.length for q in lay.puts}
        ps = [replace(p, at=(round(lay.end + .24 + long[id(p.module)], 4), *p.at[1:])) if p.kind == "thing" and p.module.where in ("floor", "wall") else p for p in ps]
    big = {**F.BUDGET, "cab": (10 ** 7,) * 4}
    names = set()
    for p in ps:
        if p.kind == "thing" and p.module.where in ("wall", "floor", "inside"):
            names |= {q.name for q in modular.model_of(p, "close", False, big).parts}
    FIT.clear(), FIT.update(names)
    m = joined(ps, lay.axle_list(), "close", False, big)
    size = "long_high" if lay.wb > 4 else "medium_high"
    m.parts, m.lamps = hinged(m.parts, m.lamps, TAIL[size], doors)
    return m, lay


def add(scene, sp, doors=(), state="OFF", grey=False, at=(0, 0, 0), near=False):
    import bpy
    from fresing_render.blender import lamps as L, vehicles as B
    from fresing_render.core.vehicles import bake, looks
    m, lay = whole(sp, doors, near)
    a, names = bake._arrays(m.parts, m, {})
    me = B._mesh("van", a, names, m.lamps)
    ob = bpy.data.objects.new("van", me)
    scene.collection.objects.link(ob)
    ob.location = at
    for k, v in B.numbers(sp).items():
        ob[k] = v
    ob["fr_far"] = 0
    if grey:
        g, d, away = (bpy.data.materials.new(n) for n in ("grey", "pane", "away"))
        for q, c in ((g, .33), (d, .10)):
            q.use_nodes = True
            b = next(x for x in q.node_tree.nodes if x.bl_idname == "ShaderNodeBsdfPrincipled")
            b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (c, c, c, 1), .55
        away.use_nodes = True
        nt = away.node_tree
        nt.links.new(nt.nodes.new("ShaderNodeBsdfTransparent").outputs[0], next(x for x in nt.nodes if x.bl_idname == "ShaderNodeOutputMaterial").inputs[0])
        for i, s in enumerate(me.materials):
            key = s.name.removeprefix("FR vehicle ") if s else ""
            me.materials[i] = away if key == "clear" else d if key in looks.GLASS else g
    else:
        L.add(scene, ob, "DRIVING" if state == "HIGH" else state, lights=state != "OFF")
        if state == "HIGH":                                        # no state of the app has the main beam on: here it is
            ob["fr_lamp_high"] = 1.0
    return ob, lay


def spec(sets, colour="RAL 9016"):
    from fresing_render.core import vehicles as V
    sp = V.new("van", design="van_large", dirt=0.0, seed=3, roof="high", at_rear=[], at_front=[], on_roof=[], left=[], right=[], floor=[], outside=[], inside=[])
    sp.update({"rear_doors": "doors", **sets})
    sp["paint"] = {**sp["paint"], "scheme": "one", "c1": colour}
    return sp


def one(job, samples):
    import bpy
    import van_sheet as VS
    if READY:                                                      # the picture before this one registered the app
        import fresing_render
        fresing_render.unregister()
    READY.append(1)
    scene = VS.ready(job.get("samples", samples))
    dusk, grey = bool(job.get("dusk")), bool(job.get("grey"))
    cam, sun = VS.stage(scene, dusk, grey)
    if dusk:
        scene.view_settings.exposure = 1.15
    sp = spec(job.get("set", {}), job.get("colour", "RAL 9016"))
    if job.get("trade"):
        from fresing_render.core.vehicles.van_fit._trades import trade
        sp, said = trade(sp, job["trade"])
        for c in said:
            print("   !", job["trade"], c, flush=True)
    if job.get("paint"):
        sp["paint"] = {**sp["paint"], **job["paint"]}
    ob, lay = add(scene, sp, tuple(job.get("open", ())), job.get("state") or ("WORKING" if dusk else "OFF"), grey, near=job.get("near", False))
    for c in lay.clashes:
        print("   !", c.text, flush=True)
    at, to, lens, shape = job["cam"] if "cam" in job else SHOTS[job.get("shot", "corner")]
    at, to = ([lay.end + q[1], *q[2:]] if q[0] == "r" else q for q in (at, to))
    if job.get("open") and not dusk or job.get("fill"):
        s = bpy.data.objects.new("fill", bpy.data.lights.new("fill", "AREA"))
        s.data.energy, s.data.size = job.get("fill", 110), 1.6
        s.location = (lay.end - 1.4, 0, 2.3)
        s.rotation_euler = (0, -1.25, 0)
        scene.collection.objects.link(s)
    os.makedirs(os.path.dirname(job["out"]) or ".", exist_ok=True)
    VS.shoot(scene, cam, sun, job["out"], at, to, lens, job.get("shape", shape), job.get("width", 640), *((.55, 62) if grey else (job.get("low", .95), job.get("turn", 42))))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--make", action="store_true")
    p.add_argument("--set", default="{}")
    p.add_argument("--shot", default="corner")
    p.add_argument("--open", default="")
    p.add_argument("--out", default="/tmp/look.jpg")
    p.add_argument("--dusk", action="store_true")
    p.add_argument("--grey", action="store_true")
    p.add_argument("--width", type=int, default=640)
    p.add_argument("--samples", type=int, default=12)
    p.add_argument("--jobs", default="")
    p.add_argument("--part", default="0/1", help="which share of the jobs: 0/2 and 1/2 side by side")
    a = p.parse_args(argv)
    import bpy  # noqa: F401 - first: the vehicles need its mathutils
    if a.make:
        from concurrent.futures import ProcessPoolExecutor
        with ProcessPoolExecutor(4) as pool:
            for f in [pool.submit(cached, s, g) for s in TAIL for g in (True, False)]:
                f.result()
        return 0
    adapter()
    jobs = json.load(open(a.jobs)) if a.jobs else [{"set": json.loads(a.set), "shot": a.shot, "open": a.open.split(",") if a.open else [], "out": a.out, "dusk": a.dusk, "grey": a.grey, "width": a.width}]
    k, n = map(int, a.part.split("/"))
    for job in jobs[k::n]:
        t = time.time()
        one(job, a.samples)
        print(job["out"], round(time.time() - t, 1), "s", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
