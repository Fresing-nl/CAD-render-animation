"""What is drawn of an overhead line or a third rail (task 0904f): parts put down (``Parts``) and wires as lines (``Lines``). No Blender.

``overhead(o, ground)`` / ``third(o)`` fill them from a worked-out ``rail_wire.Overhead``. A part is a name of ``rail_beside_shapes.PARTS``
with a place, a turn and a stretch; a wire is a line with a thickness. ``blender/rail_beside.py`` puts both in the scene."""

from __future__ import annotations

import math

import numpy as np

from . import rail_ballast as RB
from . import rail_bed as RD
from . import rail_beside_shapes as BS
from . import rail_mast_shapes  # noqa: F401 - more parts: before ``KIND``
from . import rail_shapes as RS
from . import rail_side_shapes  # noqa: F401 - and more
from . import rail_wire as RW
from . import rail_wire_fixed as FX

def _cross(a, b):
    """``np.cross``, ten times as fast for two single vectors (a line of 25 km asks 13,000 times)."""
    if np.ndim(a) == 1 and np.ndim(b) == 1:
        (p, q, r), (x, y, z) = a, b
        return np.array([q * z - r * y, r * x - p * z, p * y - q * x])
    return np.cross(a, b)


KIND = {n: i for i, n in enumerate(BS.PARTS)}
Z = np.array([0.0, 0.0, 1.0])
COLOURS = {"zinc": (0.42, 0.43, 0.43, 1.0), "green": (0.060, 0.115, 0.080, 0.0), "grey": (0.085, 0.092, 0.098, 0.0)}   # last: bare metal
CONCRETE = (0.36, 0.35, 0.33, 0.0)
PAIR = 0.020                # m each of two contact wires lies beside their middle
RUN_IN = 1.85               # m before a wire's end its insulator sits
DRY = (-1.0e5, -1.0e5)       # ``Parts.run`` of what no water runs down
BLACK = (0.022, 0.022, 0.023, 0.0)
STEP = 0.45                 # m two arms at one post stand apart along the track


class Parts:
    """Places of parts; ``arrays()`` = what a scene needs."""

    def __init__(self):
        self.kind, self.at, self.x, self.z, self.size, self.own, self.colour, self.runs = [], [], [], [], [], [], [], []
        self.now, self.paint = 0, COLOURS["zinc"]
        self.run = DRY                                     # z of the ground it stands on, z of what lets rust run down it
        self.blocks: list = []                             # many of one kind at once

    def put(self, name: str, at, x=(1.0, 0.0, 0.0), z=Z, size=(1.0, 1.0, 1.0)):
        """``x`` / ``z``: where the part's own x and z point (z counts, x is set square to it)."""
        self.kind.append(KIND[name])
        self.at.append(at)
        self.x.append(x)
        self.z.append(z)
        self.size.append(size)
        self.own.append(self.now)
        self.colour.append(self.paint)
        self.runs.append(self.run)

    def many(self, name: str, at, x, z=Z, size=(1.0, 1.0, 1.0), colour=None, own=None):
        """The same as ``put`` for a row of places (n x 3); ``x``, ``z``, ``size``, ``colour`` for each or once."""
        at = np.asarray(at, float).reshape(-1, 3)
        n = len(at)
        if n:
            def all_(v, w):
                return np.broadcast_to(np.asarray(v, float), (n, w))
            self.blocks.append((np.full(n, KIND[name], np.int32), at, all_(x, 3), all_(z, 3), all_(size, 3),
                                np.broadcast_to(np.asarray(self.now if own is None else own, np.int32), n), all_(self.paint if colour is None else colour, 4),
                                all_(self.run, 2)))

    def text(self, words: str, at, x, z=Z, high=0.10, colour=BLACK, thick=0.0010, face=0.0):
        """Digits (and "-") round a middle, on a board that looks to the part's own + y, ``face`` m before ``at``."""
        x, z, at = np.asarray(x, float), np.asarray(z, float), np.asarray(at, float)
        y = _cross(z, x)
        was, self.paint = self.paint, colour
        for i, c in enumerate(words):                      # to somebody who looks at it the part's x runs to the left
            self.put(f"digit_{c}", at + y * face - x * ((i - 0.5 * (len(words) - 1)) * 0.68 * high), x, z, (high, thick, high))
        self.paint = was

    def rod(self, mat: str, a, b, r: float):
        a, b = np.asarray(a, float), np.asarray(b, float)
        d = b - a
        long = math.sqrt(d @ d)
        if long > 1e-4:
            d = d / long
            self.put("rod_" + mat, a, (1.0, 0.0, 0.0) if abs(d[0]) < 0.9 else (0.0, 1.0, 0.0), d, (r, r, long))

    def arrays(self) -> dict:
        n = len(self.kind)
        rows = [(np.asarray(self.kind, np.int32), *(np.asarray(v, float).reshape(n, 3) for v in (self.at, self.x, self.z, self.size)),
                 np.asarray(self.own, np.int32), np.asarray(self.colour, float).reshape(n, 4), np.asarray(self.runs, float).reshape(n, 2)), *self.blocks]
        kind, at, x, z, size, own, colour, run = (np.concatenate(v) for v in zip(*rows))
        n = len(kind)
        z = z / np.linalg.norm(z, axis=1)[:, None]
        x = x - z * (x * z).sum(1)[:, None]
        x = x / np.linalg.norm(x, axis=1)[:, None]
        rng = np.random.default_rng(904)
        return dict(kind=kind, at=at, quat=quats(x, _cross(z, x), z), size=size, own=own, colour=colour, tone=rng.random(n), run=run)


def quats(x, y, z) -> np.ndarray:
    """(w, x, y, z) of frames given by their axes (n x 3 each)."""
    m = np.stack([x, y, z], -1)
    q = np.empty((len(m), 4))
    d = np.stack([m[:, 0, 0], m[:, 1, 1], m[:, 2, 2]], -1)
    q[:, 0] = np.sqrt(np.maximum(0, 1 + d.sum(1)))
    q[:, 1] = np.copysign(np.sqrt(np.maximum(0, 1 + d[:, 0] - d[:, 1] - d[:, 2])), m[:, 2, 1] - m[:, 1, 2])
    q[:, 2] = np.copysign(np.sqrt(np.maximum(0, 1 - d[:, 0] + d[:, 1] - d[:, 2])), m[:, 0, 2] - m[:, 2, 0])
    q[:, 3] = np.copysign(np.sqrt(np.maximum(0, 1 - d[:, 0] - d[:, 1] + d[:, 2])), m[:, 1, 0] - m[:, 0, 1])
    half = q[:, 0] < 1e-3                                  # half a turn: the signs come from the largest one
    for i in np.flatnonzero(half):
        a = int(np.argmax(d[i]))
        v = m[i][:, a] + np.eye(3)[a]
        v = v / np.linalg.norm(v)
        q[i] = (0.0, *v)
    return q / np.linalg.norm(q, axis=1)[:, None]


class Lines:
    """Wires: each a row of points with a thickness (m) and a material ("copper" | "wire" | "steel")."""

    def __init__(self):
        self.P, self.r, self.mat, self.n = [], [], [], []

    def add(self, points, r: float, mat: str = "wire"):
        P = np.asarray(points, float)
        if len(P) > 1:
            self.P.append(P)
            self.n.append(np.array([len(P)]))
            self.r.append(np.full(len(P), r))
            self.mat.append(np.full(len(P), BS.MAT[mat], np.int32))

    def pairs(self, a, b, r: float, mat: str = "wire"):
        """Many straight pieces at once: from ``a[i]`` to ``b[i]``."""
        a, b = np.asarray(a, float), np.asarray(b, float)
        if len(a):
            self.P.append(np.stack([a, b], 1).reshape(-1, 3))
            self.n.append(np.full(len(a), 2))
            self.r.append(np.full(2 * len(a), r))
            self.mat.append(np.full(2 * len(a), BS.MAT[mat], np.int32))

    def arrays(self) -> dict:
        if not self.P:
            return dict(at=np.zeros((0, 3)), r=np.zeros(0), mat=np.zeros(0, np.int32), n=np.zeros(0, int))
        return dict(at=np.concatenate(self.P), r=np.concatenate(self.r), mat=np.concatenate(self.mat), n=np.concatenate(self.n))


def _smooth(points, more=2) -> np.ndarray:
    """Corners cut: a cable has none."""
    p = np.asarray(points, float)
    for _ in range(more):
        q = np.empty((2 * len(p) - 2, 3))
        q[0::2], q[1::2] = 0.75 * p[:-1] + 0.25 * p[1:], 0.25 * p[:-1] + 0.75 * p[1:]
        p = np.vstack([p[:1], q, p[-1:]])
    return p


def numbers(o: RW.Overhead, km0: float = 0.0) -> dict:
    """(frame, post) -> (kilometre, number in it): what a post's plate says. Counted along the track that leads, the posts of
    one place one after the other; ``km0``: the kilometre the tracks begin at."""
    out, seen = {}, {}
    for i in sorted(range(len(o.frames)), key=lambda i: (o.frames[i].path, o.frames[i].track, o.frames[i].auto)):
        f = o.frames[i]
        km = int(km0 + f.auto / 1000.0)
        for j in range(len(f.posts)):
            if j not in f.same:
                seen[km] = seen.get(km, 0) + 1
                out[(i, j)] = (km, seen[km])
    return out


def _level(v) -> np.ndarray:
    v = np.array([v[0], v[1], 0.0])
    return v / max(float(np.linalg.norm(v)), 1e-9)


class _Builder:
    def __init__(self, o: RW.Overhead, ground, parts: Parts, lines: Lines, km0: float = 0.0):
        self.o, self.ground, self.q, self.l = o, ground, parts, lines
        self.number = numbers(o, km0)
        self.thick = 1.0                                   # of the beam here, times an HE 160
        self.low: dict = {}                                # (frame, post) -> (top of its foot, z; its length)
        self.tops: dict = {}                               # (frame, post) -> (top of the post, z)
        self.need: dict = {}                               # … -> z it must reach for another gate that uses it too
        for f in o.frames:
            for j, one in f.same.items():
                top = max([self._levels(f)[-1], *(float(e[2][2]) + 0.35 for e in f.ends if e[0] == j)])
                self.need[one] = max(top, self.need.get(one, top))

    # -------------------------------------------------------------------------------------------- one place

    @staticmethod
    def _levels(f: RW.Frame) -> tuple:
        """(the rails' tops, the carrying wire, the underside of a beam, how high that is, the posts' tops) at a gate, z in m."""
        k = f.kind
        z0 = max(float(h.mid[2]) for h in f.holds) if f.holds else float(f.p[2])
        above = k.above if k.bearer else 0.0
        zb = z0 + k.height + above                         # the carrying wire
        under = zb + (0.42 if k.insulator == "short" else 0.74)      # of a beam
        deep = 0.60 if f.over == "lattice" else 0.16
        if f.over in ("beam", "lattice", "half"):
            top = under + deep + 0.12
        elif f.over == "ropes":
            top = zb + (2.6 + 0.05 * (f.posts[0] - f.posts[-1]) if k.bearer else 0.9)
        else:
            top = zb + (0.42 if k.bearer else 1.0)
        return z0, zb, under, deep, top

    def track(self, h):
        return self.o.w.tracks[self.o.paths[h.path].where(h.s)[0]]

    def _girth(self, k, i, j, z) -> tuple:
        """Half a post's depth across the track and along it, at a height."""
        low, long = self.low.get((i, j), (z, 1.0))
        t = min(max((z - low) / long, 0.0), 1.0)
        if k.post == "concrete":
            return 0.200 - 0.075 * t, 0.200 - 0.075 * t
        if k.post == "round":
            v = 0.090 if t < 0.283 else 0.075 - 0.013 * (t - 0.285) / 0.715
            return v, v
        if k.post == "lattice":
            return 0.24 - 0.10 * t, 0.17 - 0.05 * t
        return 0.120, 0.120

    def frame(self, i: int, f: RW.Frame):
        q, k = self.q, f.kind
        q.run, self.i = DRY, i
        q.now, q.paint = i, COLOURS[self.o.wire.colour or k.colour]
        if f.over == "fixed":
            for h in f.holds:
                for c, _b, state in h.wires:
                    if state != "end" and h.fixed is not None:
                        FX.hanger(self, f, h, c)
            return
        if not f.posts:
            return
        z0, zb, self.under, deep, top = self._levels(f)
        for j, b in enumerate(f.posts):
            self._post(i, f, j, f.p + f.n * b, z0, top)
        if f.over in ("beam", "lattice"):
            self._beam(f, f.posts[0], f.posts[-1], self.under + 0.5 * deep, f.over)
        elif f.over == "half":
            self._half(f, self.under + 0.08, top)
        elif f.over == "ropes":
            self._ropes(f, zb, top)
        q.run = DRY
        for h in f.holds:
            n = len(h.wires)
            for w, (c, b, state) in enumerate(h.wires):
                d = f.a * ((w - 0.5 * (n - 1)) * 2 * STEP + (0.0 if n > 1 or not self._twin(f, h) else STEP * (1 if h.b > 0 else -1)))
                if state == "end":
                    continue
                if f.over == "ropes":
                    self._from_ropes(f, h, c, b)
                elif k.hold == "drop" or f.over in ("beam", "lattice") and k.bearer:
                    self._drop(f, h, c, b, d, state)
                elif not k.bearer:
                    self._bracket(f, h, c, d)
                else:
                    self._arm(f, h, c, b, d, state)

    @staticmethod
    def _twin(f, h) -> bool:
        return any(g is not h and abs(g.b - h.b) < 1.6 for g in f.holds)

    def _post(self, i, f, j, p, z0, top):
        q, k = self.q, f.kind
        ends = [e for e in f.ends if e[0] == j]
        if ends:
            top = max(top, max(float(e[2][2]) for e in ends) + 0.35)
        top = max(top, self.need.get((i, j), top))
        low = self.ground(p[0], p[1]) if self.ground is not None else None
        if low is None or not math.isfinite(low):          # nobody knows: as deep as the bed of the track it stands at
            h = min(f.holds, key=lambda h: abs(h.b - f.posts[j]), default=None)
            low = z0 - (RD.section(self.track(h)).down if h is not None else 0.75)
        up = 0.0 if k.post == "round" else 0.14            # how far the foot's block looks out of the ground
        low = float(low) + up
        on = f.foot.get(j)                                 # it stands on a bridge
        if on is not None:
            low = on[0]
        long = top - low
        side = 1.0 if f.posts[j] >= 0.5 * (f.posts[0] + f.posts[-1]) and (len(f.posts) > 1 or f.posts[j] > 0) else -1.0
        out = f.a * -side                                  # the part's own y then looks to the track
        at = np.array([p[0], p[1], low])
        if j in f.same:                                    # it stands there already
            self.tops[(i, j)] = self.tops.get(f.same[j], np.array([p[0], p[1], top]))
            for _j, c, b, come in ends:
                self._end(f, k, at, c, b, come, low)
            return
        self.tops[(i, j)] = np.array([p[0], p[1], top])
        if on is not None and on[1] == "bracket":
            FX.bracket(self, f, j, at, f.n * on[2])
        elif on is not None and on[1] == "raised":
            FX.over_duct(self, f, at, f.n * on[2])
        self.low[(i, j)] = (low, long)
        mark = self.under - 0.35 if f.over in ("beam", "lattice", "half") else top - 0.9 if k.bearer else DRY[1]
        q.run = (low - up, mark)
        y = _cross(Z, out)
        foot = {"round": "tram", "concrete": "round"}.get(k.post, k.post)
        q.put("foot_bridge" if on is not None else "foot_" + foot, at, out)
        if k.post == "lattice":
            q.put("post_lattice", at, out, size=(1.0, 1.0, long / BS.LATTICE))
        elif k.post in ("round", "concrete"):
            if k.post == "round":
                q.put("post_round", at, out, size=(1.0, 1.0, long))
                q.put("cap_round", at + Z * long, out)
                q.put("post_door", at + Z * 0.62, out)
                q.put("post_collar", at + Z * 0.2825 * long, out)
            else:
                q.put("post_concrete", at, out, size=(1.0, 1.0, long))
        else:
            wide = 1.0 if f.over != "" and f.posts[0] - f.posts[-1] > 9.0 or ends else 0.92
            q.put("post_h", at, out, size=(wide, wide, long))
        for z, name in ((2.35, "warn"), (1.80, "number")):
            r = self._girth(k, i, j, low + z)[0]
            here = at + Z * z + y * (r - 0.120 + (0.007 if k.post in ("round", "concrete") else 0.0))
            q.put(name, here, out)
            if k.post in ("round", "concrete"):
                q.put("band", at + Z * z, out, size=(r / 0.150, r / 0.150, 0.6))
            elif k.post == "h":
                q.put("strap", here, out)
        for row, z in zip(self.number[(i, j)], (0.062, -0.062)):
            q.text(str(row), here + Z * z, out, high=0.080, face=0.1230)
        self._earth(f, k, i, j, at, out, y, z0, low)
        for _j, c, b, come in ends:
            self._end(f, k, at, c, b, come, low)

    def _earth(self, f, k, i, j, at, out, y, z0, low):
        """Bond a bridge mast to its plate. On land run to the nearest rail (AC) or a rod in the ground."""
        if k.post == "lattice" or k.volts < 1000:
            return
        lug = at + out * 0.095 + y * 0.150 + Z * 0.215 if k.post == "h" else at + out * 0.250 + Z * 0.13
        if j in f.foot:
            bolt = at + out * 0.22 + y * 0.20 + Z * 0.06
            start = at + y * 0.12 + out * 0.095 + Z * 0.215 if k.post == "h" else at + out * 0.20 + Z * 0.13
            self.l.add(_smooth([start, lug, bolt + Z * 0.055, bolt]), 0.0075, "wire")
            return
        if k.volts <= 3000 or not f.holds:
            if k.post == "h":
                self.l.add(_smooth([lug, lug + y * 0.05 - Z * 0.10, at + out * 0.285 + y * 0.325 + Z * 0.16, at + out * 0.285 + y * 0.325 + Z * 0.01]), 0.0075, "wire")
            return
        h = min(f.holds, key=lambda h: abs(h.b - f.posts[j]))
        t = self.track(h)
        far = float((np.array([at[0], at[1], 0.0]) - (h.mid[0], h.mid[1], 0.0)) @ _level(h.left))
        sg = 1.0 if far > 0 else -1.0
        if abs(far) < 1.6 or abs(far) > 6.0:
            return
        e, web = h.mid + h.ahead * float(out @ h.ahead) * 0.35, 0.5 * t.apart + 0.009
        bolt = e + h.left * sg * web - h.up * 0.085
        self.q.put("bond", bolt, -h.ahead * sg, h.up)

        def lying(u, z):
            return e + h.left * sg * u + Z * z
        edge = at + out * 0.25 + y * 0.43 if k.post == "h" else at + out * 0.36 + y * 0.10
        row = [lug, lug + (y if k.post == "h" else out) * 0.05 - Z * 0.09, edge + Z * 0.035, edge - Z * 0.10 + y * 0.10]
        if abs(far) > 2.95:
            row += [lying(2.55, 0.30 * (low - 0.14 - z0) - 0.15), lying(1.95, -0.205)]
        row += [lying(1.30, -0.19), lying(web + 0.16, -0.155), bolt + h.left * sg * 0.055 - h.up * 0.02, bolt + h.left * sg * 0.02]
        self.l.add(_smooth(row, 2), 0.0085, "wire")

    def _end(self, f, k, at, c, b, come, low):
        """A wire's end: insulators, the plate both pull at, the wheel, the stack of weights, the stay to the other side."""
        q = self.q
        side = _cross(Z, come)
        if k.bearer:
            zm = 0.5 * (c[2] + b[2])
            hub = np.array([at[0], at[1], zm]) + come * 0.62
        else:
            hub = np.array([at[0], at[1], c[2]]) + come * 0.62
        j = min(range(len(f.posts)), key=lambda n: abs(f.posts[n] - float((at - f.p) @ f.n)))
        thick = self._girth(k, self.i, j, hub[2] - 0.25)[1]
        wheel = np.array([at[0], at[1], hub[2] - 0.25]) + come * (thick + 0.335)
        if k.post in ("round", "concrete"):
            for z in (-0.05, 0.05):
                q.put("band", np.array([at[0], at[1], wheel[2] + z]), come, size=(thick / 0.150, thick / 0.150, 0.8))
        q.put("wheel", wheel, come)
        eye = hub + come * 0.55
        self.l.add([wheel + Z * 0.25 + come * 0.0, eye], 0.008, "steel")
        name = "insulator_short" if k.insulator == "short" else "insulator_long"
        long = 0.20 if k.insulator == "short" else 0.52
        if k.bearer:
            q.put("yoke", eye, -come, Z)
        for z in ((c[2], b[2]) if k.bearer else (c[2],)):
            a = np.array([eye[0], eye[1], z]) + (come * 0.15 if k.bearer else 0.0)
            q.put(name, a + come * 0.10, side, come)
            q.rod("steel", a, a + come * 0.11, 0.008)
            low_ = z == c[2]                               # on to where ``run`` begins, a pair of wires side by side
            on, r, mat = (c if low_ else b) + come * RUN_IN, k.r_contact if low_ else k.r_bearer, "copper" if low_ else "wire"
            for t in ((-PAIR, PAIR) if low_ and k.contact == 2 else (0.0,)):
                self.l.add([a + come * (0.09 + long), on + side * t], r, mat)
            q.put("wire_grip", a + come * (0.12 + long), side, come)
        hang = wheel + come * 0.243
        stack = np.array([hang[0], hang[1], max(low + 2.45, hang[2] - 3.2)])
        self.l.add([hang, stack], 0.008, "steel")
        q.put("weights", stack, side)
        q.put("weight_guard", np.array([hang[0], hang[1], low + 0.10]), come)
        for s in (-0.23, 0.23):                            # the rails the stack slides between
            q.rod("finish", hang + side * s - Z * 0.5, np.array([hang[0], hang[1], low + 0.35]) + side * s, 0.013)
            q.rod("finish", hang + side * s - Z * 0.5, np.array([at[0], at[1], hang[2] - 0.5]) + side * s * 0.5, 0.012)
            q.rod("finish", np.array([hang[0], hang[1], low + 0.35]) + side * s, np.array([at[0], at[1], low + 0.35]) + side * s * 0.5, 0.012)
        away = np.array([at[0], at[1], 0.0]) - come * 0.55 * (hub[2] - low)
        gz = self.ground(away[0], away[1]) if self.ground is not None else None
        away[2] = (low - 0.14 if gz is None or not math.isfinite(gz) else float(gz)) + 0.06
        q.put("stay_block", away, side)
        up = _dir(away + Z * 0.08, np.array([at[0], at[1], hub[2]]) - come * 0.12)
        q.put("turnbuckle", away + Z * 0.08 + up * 0.35, side, up)
        self.l.add([np.array([at[0], at[1], hub[2]]) - come * 0.12, away + Z * 0.08], 0.012, "steel")

    def _beam(self, f, y1, y0, z, over):
        """From post to post, a little past both."""
        q = self.q
        a = f.p + f.n * (y0 + 0.12)
        a = np.array([a[0], a[1], z])
        long = y1 - y0 - 0.24
        self.thick = 1.0
        if over == "beam":
            self.thick = thick = 1.5 if long > 12.5 else 1.0          # wider ones are a heavier beam
            q.put("beam_h", a, f.a, size=(thick, long, thick))
            if long > 10.0:
                for u in np.arange(1, math.ceil(long / 12.0)) / math.ceil(long / 12.0) if long > 12.0 else (0.36,):
                    q.put("splice", a + f.n * long * float(u), f.a, size=(thick, thick, thick))
            q.put("beam_seat", np.array([*(f.p + f.n * y0)[:2], z]), f.a)
            q.put("beam_seat", np.array([*(f.p + f.n * y1)[:2], z]), -f.a)
        else:
            n = max(1, round(long / BS.TRUSS))
            for i in range(n):
                q.put("beam_lattice", a + f.n * (i * long / n), f.a, size=(1.0, long / n / BS.TRUSS, 1.0))
            q.put("lattice_seat", np.array([*(f.p + f.n * y0)[:2], z]), f.a)
            q.put("lattice_seat", np.array([*(f.p + f.n * y1)[:2], z]), -f.a)

    def _half(self, f, z, top):
        """A stiff arm from one post over its track, held by a bar from the post's top."""
        q = self.q
        self.thick = 0.8
        y = f.posts[0]
        far = min(h.b + h.off for h in f.holds) if y > 0 else max(h.b + h.off for h in f.holds)
        sg = -1.0 if y > 0 else 1.0
        long = abs(far - y) + 1.55 - 0.12
        a = np.array([*(f.p + f.n * (y + sg * 0.12))[:2], z])
        q.put("beam_h", a, f.a * sg, size=(0.8, long, 0.8))
        q.put("beam_seat", np.array([*(f.p + f.n * y)[:2], z]), f.a * sg)
        q.rod("finish", a + f.n * sg * long * 0.72 + Z * 0.06, np.array([*(f.p + f.n * y)[:2], top - 0.05]) + f.n * sg * 0.1, 0.016)

    # -------------------------------------------------------------------------------------------- one wire held

    def _insulator(self, k, at, d) -> float:
        """An insulator from ``at`` along ``d``; its length."""
        self.q.put("insulator_short" if k.insulator == "short" else "insulator_long", at, (1.0, 0.0, 0.0) if abs(d[0]) < 0.9 else (0.0, 1.0, 0.0), d)
        return 0.20 if k.insulator == "short" else 0.52

    def _clamps(self, f, h, c):
        a = _level(h.ahead)
        n = _cross(Z, a)
        for s in ((-PAIR, PAIR) if f.kind.contact == 2 else (0.0,)):
            self.q.put("clamp_contact", c + n * s, a)

    def _drop(self, f, h, c, b, d, state):
        """From a beam: the carrying wire on an insulator, beside it a tube down with the arm that pulls the contact wire."""
        q, k = self.q, f.kind
        up = np.array([b[0], b[1], self.under]) + d
        out = float(np.linalg.norm(d)) > 0.05                # beside the beam, not under it: a bar from the beam out to it

        def bar(p):
            if f.over == "lattice":                        # under both of its lower angles
                e = d if out else f.a * 0.0
                q.rod("finish", p - d - f.a * 0.27 - Z * 0.036, p - d + (e * 1.12 if out and float(e @ f.a) > 0.27 else f.a * 0.27) - Z * 0.036, 0.024)
                if out and float(e @ f.a) < 0:
                    q.rod("finish", p - d - Z * 0.036, p + d * 0.12 - Z * 0.036, 0.024)
                for s in (-0.195, 0.195):
                    q.put("clamp_beam", p - d + f.a * s, f.a, size=(0.45, 1.0, 1.0))
                return
            if out:
                q.rod("finish", p - d * 1.12 - Z * 0.036, p + d * 0.12 - Z * 0.036, 0.024)
                q.put("tube_cap", p + d * 0.12 - Z * 0.036, f.n, d, (0.024, 0.024, 0.024))
            q.put("clamp_beam", p - d if out else p, f.a, size=(self.thick, 1.0, 1.0))
        bar(up)
        long = self.under - b[2] - 0.09
        if long > 0.02:
            name, one = ("insulator_short", 0.20) if k.insulator == "short" else ("insulator_long", 0.52)
            ins = min(one, long)
            q.put(name, up - Z * ins, f.a, Z, (1.0, 1.0, ins / one))
            if long > ins:
                q.rod("steel", up - Z * long, up - Z * ins, 0.010)
        q.put("saddle", b + d, h.ahead)
        sg = 1.0 if (h.off if state == "hold" else 1.0) >= 0 else -1.0
        sg *= 1.0 if h.left @ f.n > 0 else -1.0
        n = f.n * sg
        foot = c + d + n * 1.55
        foot[2] = c[2] + 0.14
        head = np.array([foot[0], foot[1], self.under])
        if not (f.posts[-1] - 0.05 < float((foot - f.p) @ f.n) < f.posts[0] + 0.05) or any(abs(float((foot - f.p) @ f.n) - x) < 0.3 for x in f.posts):
            head = foot = None                             # the post itself is there
            j = min(range(len(f.posts)), key=lambda t: abs(f.posts[t] - float((c - f.p) @ f.n) - 1.2 * sg * 1.0))
            root = np.array([*(f.p + f.n * f.posts[j])[:2], c[2] + 0.40]) + d * 0.2
        else:
            bar(head)
            q.rod("finish", foot, head, 0.030)
            q.put("tube_cap", foot, f.a, -Z, (0.030, 0.030, 0.030))
            q.put("ring", foot + Z * 0.26, _cross(n, Z), Z, (0.8, 0.8, 1.0))
            q.put("ring", foot + Z * 0.90, _cross(n, Z), Z, (0.8, 0.8, 0.8))
            q.rod("finish", foot + Z * 0.9, head - d + n * (0.7 if f.posts[-1] + 0.3 < float((head + n * 0.7 - f.p) @ f.n) < f.posts[0] - 0.3 else -0.7), 0.014)
            root = foot + Z * 0.26
        tip = c + d + n * 1.0 + Z * 0.27
        tip[2] = c[2] + 0.27
        run = tip - root
        far = float(np.linalg.norm(run))
        if far > 0.30:
            u = run / far
            at = root + u * (0.05 if head is not None else 0.14)
            got = self._insulator(k, at, u)
            q.rod("finish", root, at, 0.016)
            q.rod("alu", at + u * (got - 0.01), tip, 0.016)
        q.put("steady", c + d, f.a * sg)
        self._clamps(f, h, c + d)

    def _arm(self, f, h, c, b, d, state):
        """Slanting tubes from a post: one to the carrying wire, one above it, one level that holds the contact wire's arm."""
        q, k = self.q, f.kind
        y = f.posts[h.post]
        P = f.p + f.n * y
        n = f.n * (1.0 if float((c - P) @ f.n) > 0 else -1.0)
        L = abs(float((c - P) @ n))
        i, j, round_ = self.i, h.post, k.post in ("round", "concrete")
        base = np.array([P[0], P[1], 0.0]) + d * 0.35 + n * (0.13 + self._girth(k, i, j, c[2])[0] - 0.120)
        turn = np.array([c[0], c[1], 0.0]) + d - base      # from the bracket to the wire, level
        L = float(np.linalg.norm(turn))
        n = turn / L

        def at(u, z):
            return base + n * u + Z * z
        zt, zl = b[2] + 0.10, c[2] + 0.02
        bracket = _cross(n, Z)
        for z in (zt, zl):
            if round_:
                thick = self._girth(k, i, j, z)[0]
                q.put("band", np.array([P[0], P[1], z]) + d * 0.35, bracket, size=(thick / 0.150, thick / 0.150, 1.0))
                q.put("post_fork", base - n * 0.007 + Z * z, bracket)
            else:
                q.put("post_ring", base - n * 0.13 + Z * z, bracket)
        if k.volts >= 15000:
            q.put("bird_guard", at(0.03, zt + 0.055), bracket)
        head = at(L, b[2] + 0.075)

        def tube(a, e, r):
            u = (e - a) / np.linalg.norm(e - a)
            g = self._insulator(k, a, u)
            q.rod("alu", a + u * (g - 0.02), e, r)
            return a + u * g, u
        tube(at(0.04, zt), head, 0.021)
        low, u = tube(at(0.04, zl), head + Z * -0.03, 0.030)
        q.put("saddle", b + d, h.ahead)
        zr = c[2] + 0.42
        t = (zr - low[2]) / max(u[2], 0.05)         # where the level tube leaves the slanting one
        start = low + u * max(t, 0.06)
        zr = float(start[2])
        reach = float((start - base) @ n)
        toward = (-1.0 if float((h.left * h.off) @ n) < 0 else 1.0) if state == "hold" else 1.0
        end = L + 1.12 if toward > 0 else max(L + 0.12, reach + 0.6)
        q.put("ring", start, bracket, u, (0.8, 0.8, 1.0))
        q.rod("alu", start, at(end, zr), 0.019)
        q.put("tube_cap", at(end, zr), bracket, n, (0.019, 0.019, 0.019))
        q.put("ring", at(end - 0.05, zr), Z, n, (0.53, 0.53, 0.5))
        self.l.add([head + Z * -0.06, at(end - 0.05, zr)], 0.0035, "steel")
        joint = c + d + n * toward
        if toward < 0 and L - 1.0 < reach:
            q.rod("alu", joint + Z * 0.27, low + u * 0.2, 0.016)
        q.put("steady", c + d, _cross(n * toward, Z), size=(1.0, 1.0, 1.0))
        q.rod("alu", joint + Z * 0.25, np.array([joint[0], joint[1], zr]), 0.011)
        q.put("ring", np.array([joint[0], joint[1], zr]), Z, n, (0.53, 0.53, 0.7))
        q.rod("steel", joint + Z * 0.235 - n * toward * 0.12, at(float((joint - base) @ n) - toward * 0.42, zr), 0.0025)      # holds it down in the wind
        self._clamps(f, h, c + d)

    def _bracket(self, f, h, c, d):
        """A tram's arm: one tube from the post, a rope from the post's top, the wire on a short bridle."""
        q = self.q
        P = np.array([*(f.p + f.n * f.posts[h.post])[:2], 0.0])
        turn = np.array([c[0], c[1], 0.0]) - P
        L = float(np.linalg.norm(turn))
        n = turn / L
        z = c[2] + 0.62

        def at(u, zz):
            return P + n * u + Z * zz + d * 0.4
        q.put("ring", at(0.0, z), n, Z, (1.7, 1.7, 1.3))
        q.rod("finish", at(0.07, z), at(L + 0.55, z + 0.10), 0.026)
        self.l.add([P + Z * (c[2] + 0.92) + n * 0.06, at(0.72 * L, z + 0.08)], 0.006, "steel")
        for s in (-1, 1):
            self.l.add([at(L + 0.42 * s, z + 0.08), c + d * 0.4 + n * 0.13 * s + Z * 0.20], 0.0035, "wire")
        q.put("insulator_short", c + d * 0.4 - n * 0.13 + Z * 0.20, _cross(n, Z), n, (0.6, 0.6, 1.3))
        q.rod("steel", c + d * 0.4 + Z * 0.04, c + d * 0.4 + Z * 0.20, 0.008)
        self._clamps(f, h, c + d * 0.4)

    def _ropes(self, f, zb, top):
        """Wires from post to post: a slack one that carries, two level ones that hold (a tram: one)."""
        k, q = f.kind, self.q
        a, b = (np.array([*(f.p + f.n * y)[:2], 0.0]) for y in (f.posts[0], f.posts[-1]))
        n = b - a
        L = float(np.linalg.norm(n))
        n = n / L
        self.span = (a, n, L)
        name = "insulator_short" if k.insulator == "short" else "insulator_long"
        one = 0.20 if k.insulator == "short" else 0.52
        if not k.bearer:
            zc = zb + 0.10
            pts = sorted((float((c - a) @ n), c[2] + 0.10) for h in f.holds for c, _b, _s in h.wires)
            if not pts:
                pts = [(0.5 * L, zc)]
            rise = lambda u: 0.085 * u                                                                       # noqa: E731
            row = [(0.07, pts[0][1] + rise(pts[0][0])), *pts, (L - 0.07, pts[-1][1] + rise(L - pts[-1][0]))]
            self.l.add([a + n * u + Z * z for u, z in row], 0.004, "wire")
            for (u0, z0), (u1, z1) in ((row[0], row[1]), (row[-1], row[-2])):
                e = _dir(a + n * u0 + Z * z0, a + n * u1 + Z * z1)
                q.put(name, a + n * u0 + Z * z0 + e * 0.9, _cross(e, Z), e, (0.6, 0.6, 1.0))
            return
        z1 = top - 0.12
        low = zb + 0.75
        self.rope = lambda u: low + (z1 - low) * (2.0 * u / L - 1.0) ** 2
        u = np.linspace(0.1, L - 0.1, 25)
        self.l.add([a + n * x + Z * self.rope(x) for x in u], 0.0075, "wire")
        for z, r in ((zb + 0.16, 0.0055), (zb - k.above + 0.40, 0.0055)):
            self.l.add([a + n * 0.1 + Z * z, b - n * 0.1 + Z * z], r, "wire")
            for p, e in ((a, n), (b, -n)):
                q.put(name, p + Z * z + e * 0.8, f.a, e)
        for p, e, x in ((a, n, 0.8), (b, -n, L - 0.8)):
            v = _dir(p + e * 0.8 + Z * self.rope(x), p + e * 1.4 + Z * self.rope(x + (0.6 if e is n else -0.6)))
            q.put(name, p + e * 0.8 + Z * self.rope(x), f.a, v)
        del one

    def _from_ropes(self, f, h, c, b):
        k, q = f.kind, self.q
        if not k.bearer:
            q.rod("steel", c + Z * 0.04, c + Z * 0.115, 0.009)
            self._clamps(f, h, c)
            return
        a, n, L = self.span
        z = self.rope(float((b - a) @ n))
        got = min(0.52, z - b[2] - 0.10)
        if got > 0.1:
            q.put("insulator_long", np.array([b[0], b[1], b[2] + 0.10]), f.a, Z, (1.0, 1.0, got / 0.52))
            q.rod("steel", np.array([b[0], b[1], b[2] + 0.09 + got]), np.array([b[0], b[1], z]), 0.007)
        q.put("saddle", b, h.ahead)
        sg = (1.0 if h.off >= 0 else -1.0) * (1.0 if h.left @ f.n > 0 else -1.0)
        q.put("steady", c, f.a * sg)
        joint = c + f.n * sg + Z * 0.27
        q.rod("steel", joint, np.array([joint[0], joint[1], c[2] + 0.40]), 0.008)
        self._clamps(f, h, c)

    # -------------------------------------------------------------------------------------------- along the track

    def run(self, r: RW.Run):
        k, l = r.kind, self.l
        for j in range(len(r.frames) - 1):
            c0, c1, b0, b1 = r.contact[j], r.contact[j + 1], r.bearer[j], r.bearer[j + 1]
            e0, e1 = r.state[j] == "end", r.state[j + 1] == "end"
            d = _level(c1 - c0)
            if e0:                                         # to the insulators before the post
                c0, b0 = c0 + d * RUN_IN, b0 + d * RUN_IN
            if e1:
                c1, b1 = c1 - d * RUN_IN, b1 - d * RUN_IN
            L = float(np.linalg.norm(c1 - c0))
            if L < 0.5:
                continue
            n = max(2, round(L / k.dropper))
            u = (np.arange(n) + 0.5) / n if k.bearer else np.linspace(0, 1, 9)[1:-1]
            U = np.concatenate([[0.0], u, [1.0]])[:, None]
            bow = (4.0 * U * (1.0 - U))[:, 0]
            C = c0 + U * (c1 - c0)
            C[:, 2] -= RW.sag(k, L) * bow
            side = _cross(Z, d)
            for s in ((-PAIR, PAIR) if k.contact == 2 else (0.0,)):
                l.add(C + side * s, k.r_contact, "copper")
            stiff = [self.o.frames[f].over == "fixed" for f in r.frames[j:j + 2]]
            if all(stiff):
                FX.rail(l, C)
                continue
            if not k.bearer:
                continue
            slack = RW.bearer_sag(L) if not any(stiff) else min(RW.bearer_sag(L), 0.25)
            B = b0 + U * (b1 - b0)
            B[:, 2] -= slack * bow
            B[:, 2] = np.maximum(B[:, 2], C[:, 2] + 0.12)
            fine = np.linspace(0.0, 1.0, max(3, 2 * n + 1))[:, None]
            Bf = b0 + fine * (b1 - b0)
            Bf[:, 2] -= slack * (4.0 * fine * (1.0 - fine))[:, 0]
            l.add(Bf, k.r_bearer, "wire")
            keep = C[1:-1, 2] + 0.15 < B[1:-1, 2] if any(stiff) else np.ones(n, bool)
            self.q.run = DRY
            if e0:
                keep &= u * L > 6.0
            if e1:
                keep &= (1 - u) * L > 6.0
            foot, head = C[1:-1][keep], B[1:-1][keep]
            if k.contact == 2:
                foot = foot + side * PAIR * np.where(np.arange(len(foot)) % 2, 1.0, -1.0)[:, None]
            d3 = (c1 - c0) / L
            self.q.many("clip_low", foot, d3, own=r.frames[j])
            self.q.many("clip_high", head, d3, own=r.frames[j])
            if k.helper and not e0 and not e1:
                H = C + 0.42 * (B - C)
                H[:, 2] = np.minimum(H[:, 2], C[:, 2] + 0.45)
                l.add(H[1:-1], 0.0058, "copper")
                l.pairs(H[1:-1][keep][::2], head[::2], 0.0032, "copper")
                l.pairs(foot, H[1:-1][keep], 0.0028, "copper")
            else:
                l.pairs(foot, head, 0.0028, "copper")

    def feeder(self, p: RW.Path):
        """The thick wire on the posts' tops along the track that leads."""
        if p.line is None or not p.line.feeder:
            return
        own = [(s, i) for s, i in p.sup if self.o.frames[i].path == p.i and not self.o.frames[i].stop and self.o.frames[i].over in ("beam", "lattice", "half")]
        if len(own) < 3 or len(own) < 0.6 * len(p.sup):
            return
        row = [(s, i, self.tops.get((i, len(self.o.frames[i].posts) - 1))) for s, i in own]
        q = self.q
        pts = []
        for _s, i, top in row:
            f = self.o.frames[i]
            q.now, q.paint = i, COLOURS[self.o.wire.colour or f.kind.colour]
            q.put("insulator_short", top, f.a, Z, (1.2, 1.2, 1.2))
            pts.append(top + Z * 0.255)
        if p.closed:
            pts.append(pts[0])
        roofs = [self.o.works.of[p.i] and any(self.o.works.roof(p, v) is not None for v in np.arange(s0, s1, 3.0)) for (s0, *_a), (s1, *_b) in zip(row, row[1:])]
        for a, b, roof in zip(pts, pts[1:], [*roofs, False]):
            L = float(np.linalg.norm(b - a))
            if L > 1.6 * p.line.span or roof:              # (through a tunnel it goes as a cable along the wall)
                continue
            u = np.linspace(0, 1, 9)[:, None]
            P = a + u * (b - a)
            P[:, 2] -= 2.6e-4 * L * L * (4 * u * (1 - u))[:, 0]
            self.l.add(P, 0.0085, "wire")

    def switches(self, runs):
        """Where one wire takes over from another: a switch on every second such post."""
        seen = {}
        for r in runs:
            for f, st in zip(r.frames, r.state):
                if st == "end":
                    seen[f] = seen.get(f, 0) + 1
        for n, f in enumerate(sorted(seen)):
            F = self.o.frames[f]
            if n % 2 or F.stop or not F.kind.bearer or F.over not in ("beam", "lattice", ""):
                continue
            j = F.ends[0][0]
            top = self.tops.get((f, j))
            if top is None or F.kind.feeder and j == len(F.posts) - 1:
                continue
            q = self.q
            q.now, q.paint = f, COLOURS[self.o.wire.colour or F.kind.colour]
            q.run = DRY
            q.put("switch", top, F.a)
            low = self.low.get((f, j), (self._low(top) + 0.14, 0.0))[0] - 0.14
            more = self._girth(F.kind, f, j, low + 0.2)[1] - 0.120             # a post that is thicker below
            rod, foot = top + F.a * (0.17 + more), low + 1.55
            high = 0.30 * (top[2] - foot) + foot
            for a, b in ((0.0, top[2] - high), (top[2] - high + 0.45, top[2] - foot)):
                q.rod("steel", rod - Z * a, rod - Z * b, 0.012)
            q.put("rod_insulated", rod - Z * (top[2] - high + 0.45), F.a)
            n = max(2, round((top[2] - foot) / 1.7))
            for u in np.arange(n) + 0.5:
                z = top[2] - (top[2] - foot) * float(u) / n
                q.put("rod_guide", np.array([rod[0], rod[1], z]), F.a, size=(1.0 + 12.0 * more, 1.0, 1.0))
            q.put("switch_box", np.array([top[0], top[1], low + 1.35]) + F.a * more, F.a)

    def _low(self, p) -> float:
        g = self.ground(p[0], p[1]) if self.ground is not None else None
        return float(g) if g is not None and math.isfinite(g) else p[2] - 8.0


def _dir(a, b):
    d = np.asarray(b, float) - np.asarray(a, float)
    return d / np.linalg.norm(d)


def overhead(o: RW.Overhead, ground=None, parts: Parts | None = None, lines: Lines | None = None, km0: float = 0.0) -> tuple:
    """Everything of the overhead line. ``ground(x, y)`` -> the ground's height (None: as far under the rails as is usual); ``km0``:
    the kilometre the tracks begin at (the numbers on the posts)."""
    parts, lines = parts or Parts(), lines or Lines()
    b = _Builder(o, ground, parts, lines, km0)
    for i, f in enumerate(o.frames):
        b.frame(i, f)
    for r in o.runs:
        b.run(r)
    for p in o.paths:
        b.feeder(p)
    b.switches(o.runs)
    parts.run = DRY
    return parts, lines


# ---------------------------------------------------------------------------------------------------- third rail

def third_pieces(o: RW.Overhead, track: str) -> list:
    """[(from, to, side)] metres of a track where its third rail lies, + = left: on the wished side, on the other one where another track
    is in the way, nowhere where both sides are."""
    t, k = o.w.tracks[track], o.third[track]
    p, s0, way = o.of[track]
    n = max(1, round(t.length / k.every))
    m = (np.arange(n) + 0.5) * t.length / n
    w = t.at(m)
    near = 0.5 * t.apart + t.rail.head / 2 + k.middle
    free = np.ones((2, n), bool)
    d = w.ahead[:, :2] / np.linalg.norm(w.ahead[:, :2], axis=1)[:, None]
    for q in o.paths:
        F, S, B = q.cast(w.mid[:, :2], d)
        if q is p:
            keep = np.array([p.around(float(s), s0 + (m[f] if way > 0 else t.length - m[f])) > 8.0 for f, s in zip(F, S)], bool)
            F, B = (F[keep], B[keep]) if len(F) else (F, B)
        for j, sg in enumerate((1, -1)):
            free[j, F[np.abs(B - sg * near) < near + 0.35]] = False
    wish = 0 if dict(o.wire.sides).get(track, 1.0) > 0 else 1
    side = np.where(free[wish], 1 - 2 * wish, np.where(free[1 - wish], 2 * wish - 1, 0))
    out, i = [], 0
    edges = np.linspace(0.0, t.length, n + 1)
    while i < n:
        j = i
        while j + 1 < n and side[j + 1] == side[i]:
            j += 1
        if side[i] and j - i >= 2:
            out.append((float(edges[i]), float(edges[j + 1]), int(side[i])))
        i = j + 1
    return out


def _on_sleepers(w, t, m):
    """The metres ``m`` moved to the nearest sleepers of a track that has any."""
    if not t.sleeper.long:
        return m
    ties = w.own_sleepers(t.id)
    return np.unique(ties[np.argmin(np.abs(ties[None] - m[:, None]), axis=1)]) if len(ties) > 1 else m


def _stands(t, y: float) -> float:
    """m (z) of what lies ``y`` beside a track's middle: a sleeper's end, the ballast, the slab, the street."""
    k = t.type
    if k.bed == "slab":
        return -RS.seat(k) - 0.12
    c = RB.section(k)
    if c is None:
        return 0.0
    return c.top if y < c.end - 0.05 else float(RB.height(k, "SLIGHT", y)) - 0.05


def third(o: RW.Overhead, parts: Parts | None = None) -> Parts:
    """The third rails of a net."""
    parts = parts or Parts()
    parts.paint = COLOURS["zinc"]
    for i, k in o.third.items():
        t = o.w.tracks[i]
        if t.use.id == "metro":
            from .vehicles.city_fleet import for_line
            if for_line(o.w.net.country, t.track, "metro").kind == "rubber":
                # Both guides are live. Do not add a hood through the tyres.
                w = t.at(np.linspace(0., t.length, max(2, math.ceil(t.length / 1.5) + 1)))
                delta = np.diff(w.mid, axis=0)
                length = np.linalg.norm(delta, axis=1)
                size = np.stack((length, np.ones_like(length), np.ones_like(length)), 1)
                for sg in (-1, 1):
                    parts.many("tyre_strip", w.mid[:-1] if sg > 0 else w.mid[1:], delta * sg / length[:, None], w.up[:-1], size)
                continue
        off = 0.5 * t.apart + t.rail.head / 2 + k.middle
        for a, b, sg in third_pieces(o, i):
            n = max(1, round((b - a) / k.every))
            m = _on_sleepers(o.w, t, np.linspace(a, b, n + 1))
            w = t.at(m)
            P = w.mid + w.left * (sg * off) + w.up * k.face
            stand = _stands(t, off) if not k.below else _stands(t, off + 0.07)
            foot = k.face - (0.28 if not k.below else 0.34)     # its underside
            for j in range(len(m)):
                parts.put("third_foot" if not k.below else "third_arm", P[j] - (w.up[j] * 0.105 if not k.below else 0), w.ahead[j] * sg, w.up[j])
                if foot - stand > 0.004:
                    at = w.mid[j] + w.left[j] * (sg * (off + (0.07 if k.below else 0.0))) + w.up[j] * stand
                    parts.put("third_seat", at, w.ahead[j] * sg, w.up[j], (1.0, 1.0, foot - stand))
            n = len(m) - 1
            for j in range(n):
                e, f = P[j], P[j + 1]
                x, L = _dir(e, f), float(np.linalg.norm(f - e))
                if sg < 0:                                  # the part's own +y looks away from the track
                    e, x = f, -x
                if k.below:
                    parts.put("third_hood", e, x, w.up[j], (L, 1.0, 1.0))
                    continue
                lead, last = j == 0 and a > 0.1, j == n - 1 and b < t.length - 0.1
                if lead or last:
                    h = min(2.0, 0.7 * L) / 1.0             # the end that dips, then the rest plain
                    dip = e if (lead and sg > 0) or (last and sg < 0) else e + x * L
                    into = x if dip is e else -x
                    parts.put("third_end", dip + into * h, -into, w.up[j], (h, 1.0, 1.0))
                    parts.put("third_rail", (e + x * h) if dip is e else e, x, w.up[j], (L - h, 1.0, 1.0))
                else:
                    parts.put("third_rail", e, x, w.up[j], (L, 1.0, 1.0))
                if k.boards and j % 12 < 6:
                    parts.put("third_board", e, x, w.up[j], (L * 0.985, 1.0, 1.0))
    return parts
