"""The diesel forklift of 0891b (branch claude/blissful-goodall-75q6rt, worktree ~/w/fork) -> forklift_<level>.glb + forklift.machine.json.
  ~/venv/bin/python make_forklift.py <out> [levels …]"""
import json, os, pickle, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.expanduser("~/w/fork"), HERE]
import bpy  # noqa: F401  (mathutils)
from fresing_render.core.vehicles import looks, machine_kit as K
from glb import Glb, Palette

from fresing_render.core.vehicles.machine_looks import forklift_diesel as F

PAINT = (.007, .062, .062)                         # RAL 5021 as the machine's own colour, linear


def rows():
    r = {"body": (PAINT, .3, 0), "plate": ((.7, .5, .02), .4, 0), "rubber": ((.012, .012, .012), .85, 0), "mirror": ((.8, .8, .8), .03, 1)}
    r.update({k: (v[0], v[1], v[2]) for k, v in looks.PLAIN.items()})
    return r


def model(level, **pose):
    f = f"/tmp/fork_{level}_{'_'.join(f'{k}{v}' for k, v in pose.items())}.pkl"
    if os.path.exists(f):
        return pickle.load(open(f, "rb"))
    m = K.machine("forklift_diesel", level, **pose)
    pickle.dump(m, open(f, "wb"))
    return m


# node -> (parent, how it moves). Places: metres, Fresing's axes, from the front axle on the ground
def pivots(m):
    out = {"body": np.zeros(3), "mast": np.array(F.PIVOT), "mast_in": np.array(F.PIVOT), "forks": np.array(F.PIVOT), "tilt": FOOT, "tilt_rod": EYE}
    for n in ("wheel_fl", "wheel_fr", "wheel_rl", "wheel_rr"):
        s = 1 if n[-1] == "l" else -1
        out[n] = np.array((0.0, s * F.TR1, F.R)) if n[6] == "f" else np.array((-F.WB, s * F.TR2, F.R))
    return out


FOOT, EYE = np.array((-.385, 0, .610)), np.array((.118, 0, .805))         # the tilt cylinders' pins (forklift_diesel.py)
SOFT = ("CHAIN", "MAST HOSE", "LIFT ROD")                                    # what changes its length: the game stretches it between two points


def machine():
    """The machine file (0679's idea, with two new rows: "aims" = cylinders, "links" = what stretches between two parts)."""
    P = F.PIVOT
    sx, sy, sz, sr = F.SHEAVE
    r = sr - .002
    at = lambda n, x, y, z: {"node": n, "at": [round(x - P[0], 4), round(y - P[1], 4), round(z - P[2], 4)]}
    links = []
    for s in (1, -1):
        links += [{"look": "chain", "width": .034, "deep": .02, "a": at("mast", sx - r, s * sy, 1.30), "b": at("mast_in", sx - r, s * sy, sz)},
                  {"look": "chain", "width": .034, "deep": .02, "a": at("mast_in", sx + r, s * sy, sz), "b": at("forks", sx + r, s * sy, .69)},
                  {"look": "chrome", "width": .045, "deep": .045, "a": at("mast", .104, s * .34, 1.85), "b": at("mast_in", .104, s * .34, 2.372)}]
    for d in (-.02, .02):
        links += [{"look": "hose", "width": .02, "deep": .02, "a": at("mast", sx - r, .13 + d, 1.10), "b": at("mast_in", sx - r, .13 + d, sz)},
                  {"look": "hose", "width": .02, "deep": .02, "a": at("mast_in", sx + r, .13 + d, sz), "b": at("forks", sx + r, .13 + d, .60)}]
    return {"format": "study 0911", "frame": "Fresing: x forward, y left, z up; metres, degrees",
            "functions": [{"id": "lift", "words": "Forks up", "limits": [0, F.LIFT], "speed": .5, "unit": "m"}, {"id": "tilt", "words": "Mast back", "limits": [-6, 8], "speed": 4, "unit": "deg"}],
            "joints": [{"node": "mast", "kind": "turn", "axis": [0, -1, 0], "from": {"tilt": 1.0}}, {"node": "mast_in", "kind": "slide", "axis": [0, 0, 1], "from": {"lift": .5}},
                       {"node": "forks", "kind": "slide", "axis": [0, 0, 1], "from": {"lift": 1.0}}],
            "aims": [{"node": "tilt", "to": at("mast", *EYE), "rest": (EYE - FOOT).tolist()}, {"node": "tilt_rod", "follow": at("mast", *EYE), "from": "tilt", "rest": (EYE - FOOT).tolist()}],
            "links": links, "wheels": [{"node": "wheel_fl", "r": F.R, "drive": True}, {"node": "wheel_fr", "r": F.R, "drive": True}, {"node": "wheel_rl", "r": F.R, "steer": -1}, {"node": "wheel_rr", "r": F.R, "steer": -1}]}


def rigid(a, b):
    """The same points in the same order (a tilted part is sometimes meshed in another order: nothing to compare then)."""
    return np.abs(np.linalg.norm(np.diff(a, axis=0), axis=1) - np.linalg.norm(np.diff(b, axis=0), axis=1)).max() < 1e-4


def check():
    """What the app itself draws at some positions: a few points of every moving piece, for the game to compare with."""
    out = []
    for lift, tilt in ((0, 0), (.6, 0), (.6, 5), (1, -4)):
        m = model("light", lift=lift, tilt=tilt)
        q = {}
        for i, p in enumerate(m.parts):
            if p.node in ("mast", "mast_in", "forks", "tilt", "tilt_rod") and p.name not in SOFT:
                q.setdefault(p.node, {}).setdefault(p.name, p.V)
        rest = {}
        for p in model("light").parts:
            if p.node in q and p.name not in SOFT:
                rest.setdefault(p.node, {}).setdefault(p.name, p.V)
        for n in q:
            same = [k for k in q[n] if k in rest.get(n, {}) and len(q[n][k]) == len(rest[n][k]) and (n == "tilt_rod" or rigid(rest[n][k], q[n][k]))]
            if not same:
                continue
            if n == "tilt_rod":                                      # its eye's end; the other end is inside the barrel
                k_ = [rest[n][k][:, 0] > .06 for k in same]
                rest[n], q[n] = {k: rest[n][k][m_] for k, m_ in zip(same, k_)}, {k: q[n][k][m_] for k, m_ in zip(same, k_)}
            a, b = np.concatenate([rest[n][k] for k in same]), np.concatenate([q[n][k] for k in same])
            k = np.linspace(0, len(a) - 1, 12).astype(int)
            out.append({"lift": lift * F.LIFT, "tilt": tilt, "node": n, "rest": (a[k] - pivots(None)[n]).tolist(), "world": b[k].tolist()})
    return out


def main(out, levels):
    os.makedirs(out, exist_ok=True)
    info = {}
    for lv in levels:
        t0 = time.time()
        m = model(lv)
        g = Glb()
        pal = Palette(g, rows(), looks.GLASS)
        by = {}
        for p in m.parts:
            by.setdefault(p.node, []).append(p)
        for p in by.get("tilt_rod", []):                        # the app draws only the rod's visible piece, new at every pose: a rigid rod goes on inside its barrel
            along = (EYE - FOOT) / np.linalg.norm(EYE - FOOT)
            u = (p.V - FOOT) @ along
            p.V = p.V - np.outer((u < u.min() + .03) * .12, along)
        bend = {id(p) for p in m.parts if p.name in SOFT}
        P = pivots(m)
        nodes, prims0 = {}, 0
        for n, ps in sorted(by.items()):
            c = P.get(n)
            if c is None:
                c = P[n] = np.concatenate([p.V for p in ps]).mean(0)
            rs = [(p.mat, p.V - c, p.N, p.T) for p in ps if id(p) not in bend]
            pr = pal.prims(rs)
            prims0 += len({p.mat for p in ps})
            nodes[n] = (g.mesh(n, pr), c)
        body = g.node("body", nodes["body"][0], nodes["body"][1])
        mast = g.node("mast", nodes["mast"][0], P["mast"], body)
        g.node("mast_in", nodes["mast_in"][0], (0, 0, 0), mast)
        g.node("forks", nodes["forks"][0], (0, 0, 0), mast)
        for n in nodes:
            if n not in ("body", "mast", "mast_in", "forks"):
                g.node(n, nodes[n][0], nodes[n][1], body)
        size = g.save(os.path.join(out, f"forklift_{lv}.glb"))
        info[lv] = {"triangles": g.tris, "bytes": size, "surfaces": sum(len(x["primitives"]) for x in g.d["meshes"]), "surfaces_one_per_look": prims0,
                    "left_out": sorted({p.name for p in m.parts if id(p) in bend}), "seconds": round(time.time() - t0, 1), "places": {k: np.round(v, 4).tolist() for k, v in P.items()}}
        print(lv, info[lv], flush=True)
    json.dump(machine(), open(os.path.join(out, "forklift.machine.json"), "w"), indent=1)
    if "light" in levels:
        json.dump(check(), open(os.path.join(out, "forklift.check.json"), "w"))
    json.dump(info, open(os.path.join(out, f"forklift_{levels[0]}.info.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:] or ["light", "near", "close"])
