"""Random joints of the model for 3D printing, tried by somebody who did not write them (task 1010).

Made-up machines of boxes, cylinders and plates go through ``print_model.work`` and ``write_set``; every joint the result
calls working is then tried on the triangles of the **written STL files**, with this file's own moves: does it go
together, does it run through its whole travel, do the screw and its driver have room, does it hold when it is pulled,
does it stop where it should. Nothing of the module's own checks is used. The long run: ``tasks/1010/random_joints.py``."""

from __future__ import annotations

import math
import os
import re
import struct
import subprocess
import sys
import tempfile
import zipfile
from xml.etree import ElementTree as ET

import manifold3d as mf
import numpy as np
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from fresing_render.core import print_model as pm  # noqa: E402

LOSS = 0.15                     # mm a printer may take from a gap
EPS = 0.005                     # mm³ of overlap that is rounding
M = mf.Manifold


# ---- made-up machines, in mm on the print ----------------------------------------------------------------------------

def box(x0, y0, z0, x1, y1, z1):
    return M.cube((x1 - x0, y1 - y0, z1 - z0)).translate((x0, y0, z0))


def cyl(r, z0, z1, n=40):
    return M.cylinder(z1 - z0, r, r, n).translate((0, 0, z0))


def bbox(m):
    b = np.array(m.bounding_box(), float)
    return b[:3], b[3:]


def onto(z, x=None):
    """4 x 4 that turns the joint's frame (z = axis) so that its axis is ``z``."""
    z = np.asarray(z, float) / np.linalg.norm(z)
    x = np.asarray(x if x is not None else ((1, 0, 0) if abs(z[0]) < 0.8 else (0, 1, 0)), float)
    x = x - z * (x @ z)
    x /= np.linalg.norm(x)
    T = np.eye(4)
    T[:3, 0], T[:3, 1], T[:3, 2] = x, np.cross(z, x), z
    return T


def put(m, T):
    return m.transform(np.asarray(T, float)[:3, :4])


def limits(r, kind="TURN", size=20.0):
    """Narrow, wide, one side only, none (rad, or mm for a slide)."""
    c = r.choice(["narrow", "mid", "wide", "low only", "high only", "none"], p=[.2, .35, .15, .1, .1, .1])
    if kind == "SLIDE":
        t = float(r.uniform(.15, .8) * size)
        a = float(r.uniform(0, .6) * t) if r.random() < .5 else 0.0
        return {"narrow": (-a / 4, t / 4 - a / 4), "mid": (-a, t - a), "wide": (0.0, 1.5 * t), "low only": (-t, None),
                "high only": (None, t), "none": (None, None)}[c]
    f = math.radians
    a, b = r.uniform(3, 12), r.uniform(20, 70)
    return {"narrow": (-f(a), f(r.uniform(3, 12))), "mid": (-f(r.uniform(0, 40)), f(b)), "wide": (-f(r.uniform(60, 100)), f(b + 30)),
            "low only": (-f(b), None), "high only": (None, f(b)), "none": (None, None)}[c]


def fork(r, s):
    """An arm between two plates."""
    w, t, c = r.uniform(1.0, .22 * s + 1.2), r.uniform(.8, 4), r.uniform(0, 1.0)
    h, L, off = r.uniform(.12, .28) * s + 1, s * r.uniform(.6, 1), r.uniform(-.25, .25)
    d = off * h
    P = [box(-h * 1.5, -h + d, z0, h, h + d, z0 + t) for z0 in (w / 2 + c, -w / 2 - c - t)]
    P.append(box(-h * 1.5 - s * .3, -h + d, -w / 2 - c - t, -h * 1.2, h + d, w / 2 + c + t))
    C = [box(-h * .8, -h * .8 + d, -w / 2, L, h * .8 + d, w / 2)]
    if r.random() < .4:
        C.append(cyl(h, -w / 2, w / 2))
    return P, C, "TURN", limits(r), "AUTO"


def lap(r, s):
    """Two bars that lie side by side."""
    t, u, h, L = r.uniform(1, .25 * s), r.uniform(1, .25 * s), r.uniform(.1, .25) * s + 1, s * r.uniform(.6, 1)
    d = r.uniform(-.3, .3) * h
    return [box(-L * .7, -h, -t, h, h, 0)], [box(-h, -h + d, r.uniform(0, .4), L, h + d, u)], "TURN", limits(r), "AUTO"


def flap(r, s):
    """Two plates end to end, the axis at the seam."""
    w, t, L = s * r.uniform(.3, .9), r.uniform(1, .3 * s), s * r.uniform(.5, 1)
    y, c = r.uniform(-.6, .6) * t, r.uniform(.1, 1)
    return [box(-L, y - t / 2, -w / 2, -c, y + t / 2, w / 2)], [box(c, y - t / 2, -w / 2, L, y + t / 2, w / 2)], "TURN", limits(r), "AUTO"


def table(r, s):
    """One stands on the other."""
    a, b, t, u = s * r.uniform(.25, .5), s * r.uniform(.25, .5), r.uniform(2, .5 * s), r.uniform(2, .5 * s)
    x, y = r.uniform(-.2, .2, 2) * a
    P = cyl(a, -t, 0) if r.random() < .5 else box(-a + x, -a + y, -t, a + x, a + y, 0)
    g = r.uniform(0, .4)
    C = cyl(b, g, g + u) if r.random() < .3 else box(-b - x, -b * .7 - y, g, b * r.uniform(1, 2) - x, b * .7 - y, g + u)
    return [P], [C], "TURN", limits(r), r.choice(["AUTO", "TURNTABLE"])


def wheel(r, s):
    """A wheel between two plates."""
    a, w, t, c = s * r.uniform(.25, .5), r.uniform(1.5, .3 * s + 1.6), r.uniform(.8, 3), r.uniform(.2, 1.5)
    h = r.uniform(.3, .8) * a + 1
    P = [box(-h, -a - 4, z0, h, h, z0 + t) for z0 in (w / 2 + c, -w / 2 - c - t)] + \
        [box(-h, -a - 4, -w / 2 - c - t, h, -a - 1.5, w / 2 + c + t)]
    C = [cyl(a, -w / 2, w / 2)] + ([cyl(r.uniform(.8, 1.5), -w / 2 - c - t, w / 2 + c + t, 24)] if r.random() < .5 else [])
    return P, C, "TURN", (None, None), "AUTO"


def one_side(r, s):
    """A wheel beside one plate."""
    a, w, t, c = s * r.uniform(.25, .5), r.uniform(1.5, .3 * s + 1.6), r.uniform(1, 5), r.uniform(0, 1.0)
    h = r.uniform(.3, 1.1) * a + 1
    return [box(-h, -a - 6, -w / 2 - c - t, h, h, -w / 2 - c)], [cyl(a, -w / 2, w / 2)], "TURN", (None, None), "AUTO"


def slider(r, s):
    """A block on a rail, in a channel or inside a tube open at both ends."""
    w, t, u, L, l2 = s * r.uniform(.2, .5) + 2, r.uniform(1.5, .25 * s + 2), r.uniform(1.5, .25 * s + 2), s, s * r.uniform(.25, .6) + 2
    c, z = r.uniform(0, .5), r.uniform(-.2, .2) * s
    P = [box(-w / 2, -t, -L / 2, w / 2, 0, L / 2)]
    how = r.choice(["on", "channel", "tube"])
    b = w / 2 if how == "on" else w / 2 - 1.5 - c
    if how != "on" and b > 1.5:
        P += [box(x, -t, -L / 2, x + 1.5, u + 2 * c + (1.5 if how == "tube" else 0), L / 2) for x in (-w / 2, w / 2 - 1.5)]
        if how == "tube":
            P.append(box(-w / 2, u + 2 * c, -L / 2, w / 2, u + 2 * c + 1.5, L / 2))
    else:
        b = w / 2
    C = [box(-b, c, z - l2 / 2, b, c + u, z + l2 / 2)]
    if how == "tube":
        C = [box(-b, c, z - l2 / 2, b, c + u, L / 2 + r.uniform(2, 8))]
    return P, C, "SLIDE", limits(r, "SLIDE", L - l2), "AUTO"


def rocker(r, s):
    """A long set that rocks under a fork and stands on the ground (y = up in the joint's frame)."""
    w, t, h = r.uniform(2, .15 * s + 2), r.uniform(1.6, 4), r.uniform(.15, .3) * s + 3
    L, k = s, r.uniform(.12, .2) * s + 2
    C = [box(-L / 2, -h - k, -w * 1.2, L / 2, -h, w * 1.2), box(-k * .7, -h - .5, -w / 2, k * .7, k * .5, w / 2)]
    P = [box(-k, -k * .8, z0, k, k * 1.6, z0 + t) for z0 in (w / 2 + .5, -w / 2 - .5 - t)] + \
        [box(-k * 1.5, k * 1.1, -w / 2 - .5 - t, k * 1.5, k * 1.1 + 4, w / 2 + .5 + t)]
    a = math.radians(r.uniform(4, 12))
    return P, C, "TURN", (-a, a), r.choice(["AUTO", "LOOSE"])


def hung(r, s):
    a, b = s * r.uniform(.1, .25) + 1, s * r.uniform(.1, .25) + 1
    d = s * r.uniform(.3, .8) + 3
    return [box(-a, -a, 0, s, a, r.uniform(1.5, 6))], [box(-b, -b, -d - 2 * b, b, b, -d)], "SLIDE", (-.6 * d, 0.0), "THREAD"


SHAPES = {"fork": fork, "lap": lap, "flap": flap, "table": table, "wheel": wheel, "one_side": one_side, "slider": slider,
          "rocker": rocker, "hung": hung}
ORDER = ["fork", "slider", "table", "lap", "wheel", "flap", "slider", "one_side", "rocker", "fork", "table", "hung"]
UP = {"rocker": "lying", "hung": "down"}


def axis_of(r, name):
    """(the joint's axis, the direction its x goes) in the machine."""
    if name == "hung":
        return (0, 0, 1), (1, 0, 0)
    a = r.uniform(0, 2 * math.pi) if r.random() < .3 else r.integers(4) * math.pi / 2
    flat = (math.cos(a), math.sin(a), 0)
    if name == "rocker":
        return flat, (-flat[1], flat[0], 0)                 # its y is up in the machine
    c = r.random()
    if c < (.3 if name != "table" else .65):
        return (0, 0, 1 if r.random() < .7 else -1), flat
    if c < .93:
        return flat, (0, 0, 1) if r.random() < .25 else (flat[1], -flat[0], 0)
    return (math.cos(a) * .8, math.sin(a) * .8, .6), (-math.sin(a), math.cos(a), 0)


def machine(seed: int) -> tuple:
    """(job, meshes, what it is) of a random machine: 1–3 joints, side by side or on each other."""
    r = np.random.default_rng(seed)
    n = int(r.choice([1, 2, 3], p=[.55, .3, .15]))
    chain = r.random() < .5
    ratio = float(r.choice([20, 50, 75, 100]))
    bodies, joints, what = {0: []}, [], []
    for i in range(n):
        name = ORDER[(seed + 5 * i) % len(ORDER)]
        s = float(np.exp(r.uniform(math.log(9 if i == 0 else 12), math.log(60))))
        P, C, kind, (lo, hi), style = SHAPES[name](r, s)
        T = onto(*axis_of(r, name))
        on = i if chain else 0
        P, C = [put(m, T) for m in P], [put(m, T) for m in C]
        at = np.zeros(3)
        if i:
            lo_p, hi_p = bbox(M.compose(P + C))
            if chain:                                        # its fixed side on the far end of the last moving one
                a, b = bbox(M.compose(bodies[i]))
                pa, pb = bbox(M.compose(P))
                k = int(np.argmax(b - a))
                at = (a + b) / 2 - (pa + pb) / 2
                at[k] = b[k] - pa[k] - .5
            else:                                            # beside the others, a little room between
                a, b = bbox(M.compose([m for ms in bodies.values() for m in ms]))
                k = int(r.integers(2))
                at[k] = b[k] - lo_p[k] + r.uniform(.5, 6)
        P, C = [m.translate(tuple(at)) for m in P], [m.translate(tuple(at)) for m in C]
        bodies[on] += P
        bodies[i + 1] = C
        joints.append({"name": f"{name} {i + 1}", "kind": kind, "origin": at, "axis": T[:3, 2], "parent": on, "child": i + 1,
                       "lo": lo, "hi": hi, "style": str(style)})
        what.append(f"{name} {s:.0f} mm")
    st = {"ratio": ratio, "gap": float(r.choice([.1, .2, .2, .3, .4, .5])),
          "pin": str(r.choice(["SCREW", "SCREW", "SCREW", "FILAMENT", "ROD", "PLACE"])),
          "how": str(r.choice(["GROUP", "ASSEMBLY", "SPACE", "ONE"])), "printer": str(r.choice(["H2S", "H2S", "RESIN"])), "strip": False}
    job, meshes = as_job(bodies, joints, st)
    return job, meshes, f"{'chain' if chain and n > 1 else 'beside' if n > 1 else 'single'}: " + ", ".join(what)


COLOURS = [(.9, .7, .1), (.2, .2, .25), (.8, .8, .8)]


def as_job(bodies, joints, st) -> tuple:
    """The job as the app hands it over: metres of the real machine."""
    k = st["ratio"] / 1000.0
    low = min(bbox(m)[0][2] for ms in bodies.values() for m in ms)
    parts, meshes = [], []
    for b, ms in bodies.items():
        for i, m in enumerate(ms):
            q = m.translate((0, 0, -low)).to_mesh64()
            meshes.append((np.asarray(q.vert_properties)[:, :3] * k, np.asarray(q.tri_verts)))
            parts.append({"name": f"PART {b}-{i + 1}", "mesh": len(meshes) - 1, "at": np.eye(4).tolist(), "group": f"Kind {i % 2}",
                          "assembly": f"SET {b}", "colour": list(COLOURS[i % 2]), "bolt": False, "body": b})
    out = []
    for j in joints:
        o = (np.asarray(j["origin"], float) - (0, 0, low)) * k
        f = k if j["kind"] == "SLIDE" else 1.0
        out.append({**j, "origin": o.tolist(), "axis": [float(x) for x in j["axis"]],
                    "lo": None if j["lo"] is None else j["lo"] * f, "hi": None if j["hi"] is None else j["hi"] * f})
    return {"parts": parts, "joints": out, "settings": {"name": "Random", **st}, "left": []}, meshes


# ---- the written files ------------------------------------------------------------------------------------------------

def stl(path):
    data = open(path, "rb").read()
    n = struct.unpack("<I", data[80:84])[0]
    assert len(data) == 84 + 50 * n, path
    P = np.frombuffer(data, np.dtype([("n", "<f4", 3), ("p", "<f4", (3, 3)), ("a", "<u2")]), n, 84)["p"].reshape(-1, 3)
    V, inv = np.unique(P, axis=0, return_inverse=True)
    return V.astype(float), inv.reshape(-1, 3)


def tight_mesh(T) -> bool:
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]]).astype(np.int64)
    n = int(T.max()) + 1
    a, b = e[:, 0] * n + e[:, 1], e[:, 1] * n + e[:, 0]
    return len(np.unique(a)) == len(a) and np.array_equal(np.sort(a), np.sort(b))


def body_of(V, T):
    return M(mf.Mesh64(np.ascontiguousarray(V, float), np.asarray(T, np.uint64)))


def beds(folder) -> dict:
    ns = "{http://schemas.microsoft.com/3dmanufacturing/core/2015/02}"
    out = {}
    for f in sorted(os.listdir(folder)):
        if not f.endswith(".3mf"):
            continue
        with zipfile.ZipFile(os.path.join(folder, f)) as z:
            root = ET.fromstring(z.read("3D/3dmodel.model"))
        obs = {}
        for o in root.iter(ns + "object"):
            V = np.array([[float(v.get(k)) for k in "xyz"] for v in o.iter(ns + "vertex")])
            T = np.array([[int(t.get(k)) for k in ("v1", "v2", "v3")] for t in o.iter(ns + "triangle")])
            obs[o.get("id")] = (o.get("name"), V, T)
        out[f] = []
        for it in root.iter(ns + "item"):
            name, V, T = obs[it.get("objectid")]
            X = np.array(it.get("transform").split(), float).reshape(4, 3)
            out[f].append((name, V @ X[:3] + X[3], T))
    return out


def vol(a, b) -> float:
    p, q = bbox(a)
    s, t = bbox(b)
    return 0.0 if (p >= t).any() or (q <= s).any() else max(0.0, (a ^ b).volume())


def gap(a, b, far=.6) -> float:
    """0 = they touch, ``far`` = that or more."""
    p, q = bbox(a)
    s, t = bbox(b)
    if (p >= t + far).any() or (q <= s - far).any():
        return far
    return 0.0 if vol(a, b) > EPS else a.min_gap(b, far)


class Try:
    """One written machine and every fault found on it: [(which of the six, joint, words)]."""

    def __init__(self, res, got, folder):
        self.res, self.got, self.folder, self.bad, self.seen = res, got, folder, [], []
        self.pieces, self.by = [], {}
        self.names = {}
        space = res["settings"]["space"]
        if got["wrong"]:
            self.say(6, "", f"wrong: {got['wrong'][:2]}")
        for p, row in zip(res["pieces"], got["pieces"]):
            V, T = stl(os.path.join(folder, row["file"]))
            if not tight_mesh(T):
                self.say(6, p.name, "its STL is not closed")
            size = np.ptp(V, axis=0)
            if (size > np.array(space) + .01).any():
                self.say(6, p.name, f"bigger than the bed: {size.round(1)}")
            m = body_of(V, T)
            cs = [c for c in m.decompose() if abs(c.volume()) > .02]
            want = max(1, len(p.sides))
            if len(cs) != want or m.volume() <= 0:
                self.say(6, p.name, f"{len(cs)} bodies in one file ({', '.join(f'{c.volume():.2f}' for c in cs[:4])} mm³)")
            X = np.asarray(p.turn, float)
            q = np.asarray(p.solid.to_mesh64().vert_properties)[:, :3]
            a = (q @ X[:3, :3].T + X[:3, 3]).min(0)
            m = m.translate(tuple(a)).transform(np.linalg.inv(X)[:3, :4])
            for c in (m.decompose() if len(p.sides) > 1 else [m]):
                b = max(p.sides, key=lambda e: (e[1] ^ c).volume())[0] if len(p.sides) > 1 else p.body
                if b >= 0:
                    self.pieces.append((p.name, b, c))
        for _n, b, m in self.pieces:
            self.by.setdefault(b, []).append(m)
        self.by = {b: M.batch_boolean(ms, mf.OpType.Add) for b, ms in self.by.items()}
        self.links = {m.link.name: m for m in res["made"]}
        self.plates(space)

    def say(self, no, name, words):
        self.bad.append((no, name, words))

    def plates(self, space):
        seen = 0
        for f, rows in beds(self.folder).items():
            if f.startswith("Gap test"):
                continue
            seen += len(rows)
            ms = []
            for name, V, T in rows:
                if not tight_mesh(T):
                    self.say(6, name, "its 3MF body is not closed")
                if V.min() < -.01 or (V.max(0) > np.array(space) + .01).any():
                    self.say(6, name, f"outside the bed: {V.min(0).round(1)} to {V.max(0).round(1)}")
                ms.append((name, body_of(V, T), V.min(0), V.max(0)))
            for i, a in enumerate(ms):
                for b in ms[:i]:
                    if (a[2] < b[3]).all() and (b[2] < a[3]).all() and gap(a[1], b[1], .5) < .5:
                        self.say(6, a[0], f"closer than 0.5 mm to {b[0]} on {f}")
        if seen != len(self.res["pieces"]):
            self.say(6, "", f"{len(self.res['pieces'])} pieces, {seen} on the beds")

    # ---- moves
    def under(self, body) -> set:
        out = {body}
        while True:
            more = {m.link.child for m in self.links.values() if m.link.parent in out} - out
            if not more:
                return out
            out |= more

    @staticmethod
    def at(m, q, v):
        d = np.asarray(q.axis, float) / np.linalg.norm(q.axis)
        if q.kind == "SLIDE":
            return m.translate(tuple(d * v))
        return m.transform(spin(q.origin, d, v)) if v else m

    def hardware(self, m, row) -> list:
        """What is bought, with the sizes of the standards: [(what, solid, body it stays with or None = floats, way in)]."""
        q, out = m.link, []
        text = " ".join(w for w, _n in m.bought)
        F = onto(q.axis)
        F[:3, 3] = q.origin
        both = (q.parent, q.child)
        if m.option == "ROD":
            z = np.array([bbox(put(h, np.linalg.inv(F))) for h in m.holes.values()])[:, :, 2]
            r = .875 if "filament" in text else 1.0
            return [("rod", put(cyl(r, z.min() + .1, z.max() - .1, 32), F), q.child, None)]
        head = None
        for h in m.hard:
            if h.way is None:
                continue
            A, B = verts(h.solid), verts(h.way)
            c = (A.min(0) + A.max(0)) / 2
            e = (B.min(0) + B.max(0)) / 2 - c
            e /= np.linalg.norm(e)
            c = c - e * (c @ e)
            seat = (A @ e).min() - (0 if "pin" in h.what else .02)      # (theirs begins 0.02 off its seat)
            G = onto(e)
            G[:3, 3] = c + e * seat
            on = both[h.on]
            if "head" in h.what:
                head = (G, on)
                out.append(("head", put(cyl(1.9, .02, 2.0, 32), G), on, put(cyl(2.0, .02, 37, 32), G)))
            elif "nut" in h.what:
                nut = (G, on)
                out.append(("nut", put(cyl(2.16, .02, 1.6, 32), G), on, put(cyl(2.16, .02, 15, 32), G)))
            elif "washer" in h.what:
                out.append(("washer", put(cyl(2.5, .02, .3, 32), G), on, None))
            elif "pin" in h.what:
                n = float(re.search(r"cut to (\d+) mm", m.how).group(1))
                r = .875 if "filament" in text else 1.0
                out.append(("pin", put(cyl(r, .1 - n, .1, 32), G), on, put(cyl(r, .1, 35, 32), G)))
            else:
                self.say(1, q.name, f"a bought part nobody knows: {h.what}")
        if head:
            G, on = head
            n = float(re.search(r"M2 x (\d+) screw", text).group(1))
            if "CUT" in m.option:
                n = float((G[:3, 3] - nut[0][:3, 3]) @ G[:3, 2]) + 1.6 + .3
            tapped = None if "nut" in text else (both[1 - both.index(on)] if q.kind == "TURN" else q.child)
            out.append(("shaft", put(cyl(1.0, -n, .05, 32), G), on, None))
            if tapped is not None:
                out.append(("core", put(cyl(.84, -n, .05, 32), G), tapped, None))
            self.tapped = tapped
        return out

    # ---- the six questions
    def joint(self, m, row):
        q, name = m.link, m.link.name
        P, C = self.by.get(q.parent), self.by.get(q.child)
        if P is None or C is None:
            return self.say(6, name, "a side of it has no piece")
        self.words(m, row)
        if m.style == "THREAD":
            return None
        self.tapped = None
        hard = self.hardware(m, row)
        lo, hi = (q.lo, q.hi) if q.lo is not None and q.hi is not None and row["stops"] else (-math.pi, math.pi)
        self.together(m, row, P, C, hard, lo, hi)
        self.screw_in(m, row, hard, lo, hi)
        self.travel(m, row, P, C, hard, lo, hi)
        self.pulled(m, row, P, C, hard, lo, hi)
        self.stop(m, row, P, C, hard, lo, hi)

    def words(self, m, row):
        how = row["how"]
        if m.place and re.search(r"\bglue\b", how.replace("no glue", "")):
            self.say(6, m.link.name, f"glue in a joint printed in place: {how}")
        if (m.option.startswith("SCREW") or "TAP" in m.option) and "screw" not in how:
            self.say(6, m.link.name, f"no word of its screw: {how}")

    def together(self, m, row, P, C, hard, lo, hi):
        q = m.link
        if m.place:
            c = self.at(C, q, 0.0)
            if gap(P, c) <= 0:
                self.say(1, q.name, "printed in place, but its two sides are one")
            return
        rod = [h[1] for h in hard if h[0] == "rod"]
        named = re.search(r"put it together first, with only (.*?), then glue the other pieces on", m.how)
        if named:
            few = {x.strip() for x in re.split(r", | and ", named.group(1))}
            mine = [(n, b, s) for n, b, s in self.pieces if b in (q.parent, q.child)]
            held = {b for n, b, _s in mine if n in few}
            pick = [(n, b, s) for n, b, s in mine if b not in held or n in few]
            P, C = (M.batch_boolean([s for _n, b, s in pick if b == x], mf.OpType.Add) for x in (q.parent, q.child))
            rest = [x for x in mine if x[1] in held and x[0] not in few]
            self.later(q, pick, rest, lo, hi)
        if rod:
            C = C + rod[0]
        way = m.way[1]
        room = 0.0
        F = onto(q.axis)[:3, :3]
        first = [(F @ np.asarray(way), m.ways[m.way[2]][1])] if way is not None else []
        for d, v in first + [(d, v) for v in dict.fromkeys((min(max(0.0, lo), hi), lo, hi)) for d in rays(F)]:
            g = out_along(P, self.at(C, q, v), d, max(room, .02))
            room = max(room, g)
            if room >= LOSS - .012:
                break
        row["my way"] = round(room, 3)
        if room <= 0:
            self.say(1, q.name, "there is no straight way in")
        elif room < LOSS - .012 and not row["warn"]:
            self.say(1, q.name, f"goes in with {room:.3f} mm only, and nothing is said")

    def later(self, q, pick, rest, lo, hi):
        """The pieces glued on afterwards: can they still get there once the joint is together?"""
        for v in dict.fromkeys((min(max(0.0, lo), hi), lo, hi)):
            stay = [(n, b, self.at(s, q, v) if b == q.child else s) for n, b, s in pick]
            todo = [(n, b, self.at(s, q, v) if b == q.child else s) for n, b, s in rest]
            again = True
            while todo and again:
                again = False
                for x in list(todo):
                    others = M.compose([s for y in stay + todo if y is not x for s in [y[2]]])
                    if any(out_along(others, x[2], d, 0.0, 0.5, True) > 0 for d in rays(np.eye(3))):
                        todo.remove(x)
                        again = True
            if not todo:
                return
        self.say(1, q.name, f"glued on afterwards, but there is no way to its place: {', '.join(t[0] for t in todo)}")

    def screw_in(self, m, row, hard, lo, hi):
        q = m.link
        for what, solid, on, way in hard:
            if way is None:
                continue
            best = None
            for v in np.linspace(lo, hi, 9 if q.kind == "SLIDE" else 25):
                w = self.at(way, q, v) if on == q.child else way
                hit = set()
                for b, s in self.by.items():
                    x = self.at(s, q, v) if b in self.under(q.child) else s
                    if vol(x, w) > EPS * 4:
                        hit.add(b)
                if best is None or len(hit) < len(best):
                    best = hit
                if not hit:
                    break
            own = best & {q.parent, q.child}
            if own:
                self.say(1, q.name, f"no way in for the {what} ({m.option}): body {own} of the joint itself is in front of it")
            elif best and "screw in before" not in m.how:
                self.say(1, q.name, f"no way in for the {what} ({m.option}): body {best} is in front of it, and nothing is said")

    def travel(self, m, row, P, C, hard, lo, hi):
        q = m.link
        a, b = bbox(C)
        far = np.linalg.norm(np.maximum(abs(a - q.origin), abs(b - q.origin)))
        n = int(min(181, max(9, (hi - lo) * (far if q.kind == "TURN" else 1.0) / .5))) + 1
        mine = self.under(q.child)
        leans = [np.eye(4)]
        if m.style == "LOOSE" and q.side:
            F = onto_like(q)
            u = m.neck
            axis = F[:3, :3] @ np.array([-math.sin(u), math.cos(u), 0.0])
            leans += [np.vstack([spin(q.origin, axis, s * q.side), [0, 0, 0, 1]]) for s in (-1, 1)]
        room, where = .6, None
        clash: dict = {}
        for v in np.linspace(lo, hi, n):
            for t in leans:
                c = self.at(put(C, t) if t is not leans[0] else C, q, v)
                g = gap(P, c)
                if g < room:
                    room, where = g, v
                if t is not leans[0]:
                    continue
            for b1 in mine:                                    # the rest of the machine
                x = self.at(self.by[b1], q, v)
                for b2, s in self.by.items():
                    if b2 not in mine and (b1, b2) != (q.child, q.parent) and not self.tied(b1, b2):
                        w = vol(x, s)
                        if w > clash.get((b1, b2), (.05, 0))[0]:
                            clash[(b1, b2)] = (w, v)
        unit = (lambda v: f"{math.degrees(v):.0f}°") if q.kind == "TURN" else (lambda v: f"{v:.1f} mm")
        row["my least"] = round(room, 3)
        if room <= 0:
            self.say(2, q.name, f"its two sides touch at {unit(where)} (the sheet says {row['least']:.3f})")
        elif room < LOSS and not row["warn"]:
            self.say(2, q.name, f"{room:.3f} mm at {unit(where)}: touches when 0.15 is lost, and nothing is said")
        elif row["least"] is not None and row["least"] > room + .03:
            self.say(2, q.name, f"the sheet says {row['least']:.3f} mm of room, the files have {room:.3f} at {unit(where)}")
        said = any(k == "bump" and n_ == q.name for k, n_, _t in self.res["notes"])
        for (b1, b2), (w, v) in clash.items():
            if not said:
                self.say(2, q.name, f"body {b1} runs {w:.2f} mm³ into body {b2} at {unit(v)}, and nothing is said")
        # hardware: this joint's and the others'
        for m2, r2 in zip(self.res["made"], self.got["joints"]):
            if m2.style == "THREAD" or m2.place:
                continue
            keep = self.tapped
            hs = hard if m2 is m else self.hardware(m2, r2)
            tapped, self.tapped = self.tapped, keep
            worst: dict = {}
            for what, solid, on, _w in hs:
                for v in np.linspace(lo, hi, min(n, 37)):
                    h = self.at(solid, q, v) if on in mine else solid
                    for b, s in self.by.items():
                        if what == "shaft" and b == tapped or what == "core" and b != tapped:
                            continue
                        if m2 is not m and (b in mine) == (on in mine):
                            continue                           # does not move against it now
                        if what in ("pin", "rod") and b == on:
                            continue
                        w = vol(self.at(s, q, v) if b in mine else s, h)
                        if w > worst.get((what, b), (.02, 0))[0]:
                            worst[(what, b)] = (w, v)
            for (what, b), (w, v) in worst.items():
                if said and m2 is not m:
                    continue                                   # it is said that this way runs against the machine
                self.say(2, q.name, f"the {what} of {m2.link.name} ({m2.option}) is {w:.2f} mm³ inside body {b} at {unit(v)}")

    def tied(self, a, b) -> bool:
        return any({m.link.parent, m.link.child} == {a, b} and m.style == "THREAD" for m in self.links.values())

    def pulled(self, m, row, P, C, hard, lo, hi):
        q = m.link
        F = onto_like(q)[:3, :3]
        on = {q.parent: [], q.child: []}
        loose = []
        floats = any(h[0] == "nut" for h in hard)
        for what, s, b, _w in hard:
            if what == "core":
                continue
            if self.tapped is not None:
                on[self.tapped].append(s)
            elif floats:
                loose.append(s)
            else:
                on[b].append(s)
        P1, C1 = (M.batch_boolean([x, *on[b]], mf.OpType.Add) for x, b in ((P, q.parent), (C, q.child)))
        H = M.batch_boolean(loose, mf.OpType.Add) if loose else None
        steps = np.r_[np.arange(.25, 3, .25), np.arange(3, 10.1, .5)]
        free = []
        for k in range(3):
            for s in (1, -1):
                d = F[:, k] * s
                for v in (dict.fromkeys((lo, min(max(lo, 0.0), hi), hi)) if q.kind == "SLIDE" and k < 2 or q.kind == "TURN"
                          else [hi if s > 0 else lo]):
                    c = self.at(C1, q, v)
                    first = next((x for x in steps if vol(P1, c.translate(tuple(d * x))) > .02), None)
                    if first is None and H is not None:
                        x1 = next((x for x in steps if vol(H, c.translate(tuple(d * x))) > .02), None)
                        x2 = next((x for x in steps if vol(H.translate(tuple(d * x)), P1) > .02), None)
                        first = None if x1 is None or x2 is None else x1 + x2
                    if first is None:
                        free.append((("x", "y", "axis")[k] + ("+" if s > 0 else "-"), v))
                        break
        if free and not row["warn"]:
            self.say(3, q.name, f"comes apart when pushed {', '.join(f for f, _v in free)} ({m.option or 'in place'})")
        elif free:
            self.seen.append((q.name, f"comes apart {', '.join(f for f, _v in free)}, and it is said: {row['warn']}"))
        for what, s, b, _w in hard:                            # what the head and the nut lie on
            if what not in ("head", "nut"):
                continue
            best = math.inf
            h = next((x[1] for x in hard if x[0] == "washer"), s) if what == "head" else s
            for v in (np.linspace(lo, hi, 9) if q.kind == "SLIDE" else (0.0,)):
                w = self.at(h, q, v) if q.kind == "SLIDE" else h
                side = P if q.kind == "SLIDE" else self.by[b]
                G = next(x[3] for x in hard if x[0] == what)
                e = (np.mean(bbox(G), 0) - np.mean(bbox(s), 0))
                e /= np.linalg.norm(e)
                best = min(best, vol(side, w.translate(tuple(-e * .08))) / .06)
            row[f"{what} mm2"] = round(best, 2)
            if best < 1.3:
                self.say(3, q.name, f"the {what} lies on {best:.2f} mm² only ({m.option})")

    def stop(self, m, row, P, C, hard, lo, hi):
        q = m.link
        if q.lo is None or not row["stops"]:
            return
        lim = P if not hard else M.batch_boolean([P] + [h[1] for h in hard if h[2] == q.parent and h[0] != "core"], mf.OpType.Add)
        mov = C if self.tapped != q.child else M.batch_boolean([C] + [h[1] for h in hard if h[0] != "core"], mf.OpType.Add)
        past = np.radians(np.arange(.5, 40.1, .5)) if q.kind == "TURN" else np.arange(.1, 6.01, .1)
        over = []
        for end, s in ((lo, -1), (hi, 1)):
            x = next((x for x in past if vol(lim, self.at(mov, q, end + s * x)) > .02), None)
            over.append(None if x is None else round(math.degrees(x) if q.kind == "TURN" else x, 1))
        row["over"] = over
        most = 15 if q.kind == "TURN" else 1.0
        full = q.kind == "TURN" and hi - lo > math.radians(320)
        if any(o is None or o > most for o in over) and not full:
            if "nothing stops it" in row["note"]:
                self.seen.append((q.name, row["note"]))
                return
            self.say(4, q.name, f"stops only {over} {'°' if q.kind == 'TURN' else 'mm'} past its limits (None = not within "
                                f"{40 if q.kind == 'TURN' else 6})")

    def all(self):
        for m, row in zip(self.res["made"], self.got["joints"]):
            self.joint(m, row)
        return self.bad


def verts(m):
    return np.asarray(m.to_mesh64().vert_properties)[:, :3]


def onto_like(q):
    """The joint's frame as the model has it (its x is where ``neck`` is counted from)."""
    z = np.asarray(q.axis, float) / np.linalg.norm(q.axis)
    return onto(z, (1, 0, 0) if abs(z[0]) < .8 else (0, 1, 0))


def spin(at, axis, a):
    k = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
    at = np.asarray(at, float)
    return np.c_[R, at - R @ at]


def rays(F) -> list:
    a = [F @ np.array(v, float) for v in ((0, 0, 1), (0, 0, -1))]
    a += [F @ np.array([math.cos(t), math.sin(t), 0]) for t in np.arange(24) * math.pi / 12]
    return a + [F @ (np.array([x, y, z]) / 3 ** .5) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]


def out_along(P, C, d, beat=0.0, step=.3, rough=False) -> float:
    """The smallest room while C goes straight out of P along ``d``; 0 = it does not."""
    d = np.asarray(d, float)
    (a, b), (lo, hi) = bbox(C), bbox(P)
    t = [((hi[k] - a[k]) if d[k] > 0 else (b[k] - lo[k])) / abs(d[k]) for k in range(3) if abs(d[k]) > 1e-6]
    far = max(0.0, min(t))
    at = np.arange(0.0, far + step, step)
    for s in np.r_[at[1:30:3], at[30::7]]:
        if vol(P, C.translate(tuple(d * s))) > (EPS if not rough else .05):
            return 0.0
    if rough:
        return 1.0
    room = .3
    for s in at:
        room = min(room, gap(P, C.translate(tuple(d * s)), .3))
        if room <= 0 or room < beat:
            return room if room > 0 else 0.0
    return room


def played(job, meshes, **kw) -> tuple:
    """(the result, what was tried on its files)."""
    res = pm.work(job, meshes, **kw)
    folder = tempfile.mkdtemp(prefix="random_")
    got = pm.write_set(res, folder)
    t = Try(res, got, folder)
    t.all()
    return res, t


# ---- the tests ----------------------------------------------------------------------------------------------------------

GOOD = (1, 12, 22, 24, 33, 36, 40, 42, 59, 73, 109, 110, 116, 135)           # every style, 19 joints; all went well on 30 Dec 2026


@pytest.mark.parametrize("seed", GOOD)
def test_a_random_joint_goes_together_moves_holds_and_stops(seed):
    job, meshes, _what = machine(seed)
    res, tried = played(job, meshes, scales=False)
    assert not tried.bad, tried.bad
    assert len(res["made"]) == len(job["joints"]), [(q.name, w) for q, w, _f in res["refused"]]


# (what the 214 joints of 30 Dec 2026 brought up; each of these failed then)
FAULTS = {102: "the slide's screw ends in the far wall of the fixed tube", 126: "the slide's M2 x 10 stands on the ground of its hole",
          5: "the screw's end comes out of the fixed part into the next machine",
          117: "the arm with the tongue is thrown away when the pieces are fitted", 68: "an open edge in the written file"}


@pytest.mark.parametrize("seed", FAULTS)
def test_what_went_wrong_in_the_random_joints(seed):
    job, meshes, _what = machine(seed)
    _res, tried = played(job, meshes, scales=False)
    assert not tried.bad, tried.bad


PLAIN = {"ratio": 50.0, "gap": .2, "pin": "SCREW", "how": "GROUP", "printer": "H2S", "strip": False}


def one_joint(name, kind, at, axis, parent, child, lo, hi):
    return {"name": name, "kind": kind, "origin": at, "axis": axis, "parent": parent, "child": child, "lo": lo, "hi": hi, "style": "AUTO"}


@pytest.mark.parametrize("room", (0.0, 0.1))
def test_a_block_on_a_long_rail_is_a_slide(room):
    """The rail goes on more than 6 mm past the travel, the block lies on it: refused ("no straight way in")."""
    job, meshes = as_job({0: [box(-30, -6, -6, 30, 6, 0)], 1: [box(-10, -6, room, 10, 6, 16)]},
                         [one_joint("Slide", "SLIDE", (0, 0, 0), (1, 0, 0), 0, 1, -8.0, 8.0)], PLAIN)
    res, tried = played(job, meshes, scales=False)
    assert res["made"] and not tried.bad, ([w for _q, w, _f in res["refused"]], tried.bad)


def test_a_body_made_bigger_does_not_take_for_ever():
    """``swell`` of a body of 304 triangles (machine 56, tried at 1 : 90) ran for a quarter of an hour. In a program of its own."""
    code = ("import sys, numpy as np; sys.path.insert(0, sys.argv[1])\n"
            "from fresing_render.core import print_joints as pj, print_solid as ps\n"
            "d = np.load(sys.argv[2]); pj.swell(ps.solid(d['V'], d['T']), float(d['g']))")
    subprocess.run([sys.executable, "-c", code, ROOT, os.path.join(ROOT, "tasks", "1010", "swell_hangs.npz")], timeout=12, check=True)


def test_what_a_moving_part_carries_is_looked_at_too():
    """The arm on the turning table runs into the wall the table's own fixed part has: nobody said so."""
    f = math.radians
    job, meshes = as_job({0: [box(-30, -10, -6, 10, 10, 0), box(-34, -30, -6, -28, 30, 40)],
                          1: [box(-8, -8, .3, 8, 8, 20), box(4, -8, 12, 20, -4.6, 20), box(4, 4.6, 12, 20, 8, 20)],
                          2: [box(13, -4, 13, 40, 4, 19)]},
                         [one_joint("Table", "TURN", (0, 0, 0), (0, 0, 1), 0, 1, f(-170), f(100)),
                          one_joint("Arm", "TURN", (16, 0, 16), (0, 1, 0), 1, 2, f(-10), f(30))], PLAIN)
    _res, tried = played(job, meshes, scales=False)
    assert not tried.bad, tried.bad
