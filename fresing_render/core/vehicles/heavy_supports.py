"""What stands between a transporter's bed and its load, and which transporter a load needs (task 0889d; no Blender).

``Shape(parts)`` = a load read from its triangles: how low it is at every place (``low``), how far it reaches to each side at every height. Its own axes:
x along its long side, y to the left, z up; 0 = the middle of its box, its lowest point.
``plan(shape, …)`` -> ``Plan``: the transporter's choices, where the load stands over it, every ``Piece`` with its place and sizes, what a line carries, where the
centre of gravity lies. ``stool(shape, …)`` = one support at one place, for a piece that was moved or added.

Places of pieces: a transporter's own (``spmt_frame.Layout``): x = 0 its first line, y = 0 its middle, z = 0 the ground.
**It looks right; it is no transport plan** (``spmt.SAID``)."""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import spec as SP, spmt
from .spmt_frame import FRAME

WOOD = .03                              # the mat under every beam and stool: steel never lies on steel
TOP = .06                               # the timber or rubber under the load, at least
PLAN_LINE = 32.0                        # tonnes a line is planned for, its own weight in it
BEAM_HIGH = (.30, .40, .50, .60)
TALLEST = 2.6                           # a stool higher than this becomes a tower
REACH = 6.0                             # the highest place a support goes up to
STICKS_OUT = .30                        # a cross beam over the bed's side
STAND_ROOM = 1.15                       # … when stands are to come under its ends
STYLES = ("auto", "beams", "along", "saddles", "cradles")
# jacking towers: tonnes, foot frame, barrel (square, high), height at most (REF-heavy.md, part 4)
TOWERS = ((127, (1.20, 1.10), (.60, .25), 6.0), (254, (2.25, 2.05), (1.15, .50), 10.0), (508, (2.80, 2.30), (1.70, .70), 15.0))


@dataclass(frozen=True)
class Piece:
    """One support. ``at`` = the middle of its underside; ``size`` = its numbers, by name (what they are: ``support_shapes.py``)."""
    kind: str
    at: tuple
    size: dict = field(default_factory=dict)
    turn: float = 0.0                   # radians, seen from above, against the clock

    def moved(self, d):
        return replace(self, at=tuple(float(a + b) for a, b in zip(self.at, d)))


# --------------------------------------------------------------------------------------------- a load, read
def raster(T, lo, step, n, deepest=False):
    """Triangles (k, 3, 3) seen along their third axis: (heights (n0, n1), which triangle), the lowest (or highest) at every cell's middle; inf / -inf, -1 = nothing."""
    s = -1.0 if deepest else 1.0
    out, who = np.full(n[0] * n[1], np.inf), np.full(n[0] * n[1], -1)
    if not len(T):
        return out.reshape(n) * s, who.reshape(n)
    P = (T[:, :, :2] - lo) / step - .5
    a, b = np.ceil(P.min(1) - 1e-9).astype(int), np.floor(P.max(1) + 1e-9).astype(int)
    a, b = np.maximum(a, 0), np.minimum(b, np.array(n) - 1)
    m = np.maximum(b - a + 1, 0)
    count = m[:, 0] * m[:, 1]
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    keep = np.nonzero((count > 0) & (np.abs(det) > 1e-9))[0]
    ends = np.cumsum(count[keep])
    i = 0
    while i < len(keep):                                              # (a few million cells at a time)
        j = max(i + 1, int(np.searchsorted(ends, (ends[i - 1] if i else 0) + 4_000_000)))
        k = keep[i:j]
        c = count[k]
        t = np.repeat(k, c)
        q = np.arange(c.sum()) - np.repeat(np.cumsum(c) - c, c)
        x, y = a[t, 0] + q // m[t, 1], a[t, 1] + q % m[t, 1]
        dx, dy = x - P[t, 0, 0], y - P[t, 0, 1]
        u, v = (dx * e2[t, 1] - dy * e2[t, 0]) / det[t], (e1[t, 0] * dy - e1[t, 1] * dx) / det[t]
        ok = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)
        t, u, v, cell = t[ok], u[ok], v[ok], (x * n[1] + y)[ok]
        z = s * (T[t, 0, 2] + u * (T[t, 1, 2] - T[t, 0, 2]) + v * (T[t, 2, 2] - T[t, 0, 2]))
        order = np.lexsort((z, cell))
        cell, first = np.unique(cell[order], return_index=True)
        z, t = z[order][first], t[order][first]
        near = z < out[cell]
        out[cell[near]], who[cell[near]] = z[near], t[near]
        i = j
    return out.reshape(n) * s, who.reshape(n)


class Shape:
    """A load read from ``parts`` = [((k, 3, 3) triangles in metres, tonnes)] with ``tonnes`` and ``cog`` (x, y, z) in the same axes."""

    def __init__(self, parts, tonnes: float, cog=None, step: float | None = None):
        parts = [(np.asarray(t, float), float(w)) for t, w in parts if len(t)]
        if not parts:
            raise ValueError("It shows no shape: there is nothing to carry")
        T = np.concatenate([t for t, _w in parts])
        lo, hi = T.min((0, 1)), T.max((0, 1))
        self.zero = np.array([*(lo[:2] + hi[:2]) / 2, lo[2]])
        T = T - self.zero
        self.long, self.wide, self.high = (float(v) for v in hi - lo)
        if min(self.long, self.wide) < .02:
            raise ValueError("It has no underside to stand on")
        self.tonnes = max(.01, float(tonnes))
        self.cog = np.asarray(cog, float) - self.zero if cog is not None else np.array([0, 0, self.high / 2])
        small = min(self.long, self.wide)
        self.foot = .42 if small >= 2.2 else round(min(.42, max(.14, .19 * small)), 2)                      # the side of a stool under it
        self.step = step or min(.25, max(.03, max(self.long, self.wide) / 420))
        self.lo = -np.array([self.long, self.wide]) / 2
        self.n = tuple(max(1, math.ceil(v / self.step - 1e-6)) for v in (self.long, self.wide))
        self.low, who = raster(T, self.lo, self.step, self.n)
        ends = np.cumsum([len(t) for t, _w in parts])
        of = np.searchsorted(ends, np.maximum(who, 0), side="right")
        flat = np.array([np.prod(np.maximum(1e-3, np.ptp(t.reshape(-1, 3)[:, :2], 0))) for t, _w in parts])
        heavy = np.array([w for _t, w in parts]) >= .004 * sum(w for _t, w in parts)
        strong = heavy & (flat > .02) | (flat > .08 * self.long * self.wide)      # a pipe, a bracket or a hose carries nothing
        self.strong = strong[of] & (who >= 0) if strong.any() else who >= 0
        # how far it reaches to the left and to the right at every place along it and every height
        self.tall = max(1, math.ceil(self.high / self.step - 1e-6))
        S = T[:, :, [0, 2, 1]]
        self.side = {1: raster(S, np.array([self.lo[0], 0.0]), self.step, (self.n[0], self.tall), True)[0],
                     -1: raster(S * (1, 1, -1), np.array([self.lo[0], 0.0]), self.step, (self.n[0], self.tall), True)[0]}

    def feet(self):
        """(x from, x to) between the outer feet of a load that stands on feet, not on a floor; None for the others."""
        down = ((self.low < .10) & self.strong).any(1)
        if down.sum() < 2:
            return None
        i = np.nonzero(down)[0]
        gap = int(np.diff(i).max())
        if gap * self.step < .3 * self.long:
            return None
        k = int(np.argmax(np.diff(i)))
        xs = self.lo[0] + (i + .5) * self.step
        return float((xs[0] + xs[k]) / 2), float((xs[k + 1] + xs[-1]) / 2)

    # ---- asked at one place
    def cell(self, x, y):
        return np.floor((np.asarray(x) - self.lo[0]) / self.step).astype(int), np.floor((np.asarray(y) - self.lo[1]) / self.step).astype(int)

    def patch(self, x, y, half):
        i0, j0 = self.cell(x - half, y - half)
        i1, j1 = self.cell(x + half, y + half)
        s = (slice(max(0, int(i0)), max(0, int(i1) + 1)), slice(max(0, int(j0)), max(0, int(j1) + 1)))
        return self.low[s], self.strong[s], (int(i1) - int(i0) + 1) * (int(j1) - int(j0) + 1), s

    def under(self, x, y, half=None):
        """How the load lies over a square: {"z" its lowest point there, "slope" (x, y) metres a metre, "good" 0 … 1} or None: nothing to stand under."""
        half = half or .48 * self.foot
        z, strong, cells, s = self.patch(x, y, half)
        ok = np.isfinite(z)
        if not ok.any():
            return None
        low = float(z[ok].min())
        i, j = np.nonzero(ok & (z < low + 1.2 * half + .05))
        if len(i) < max(2, .35 * cells):
            return None
        v = z[i, j]
        X, Y = (i - i.mean()) * self.step, (j - j.mean()) * self.step
        A = np.stack([X, Y, np.ones(len(X))], 1)
        c, *_ = np.linalg.lstsq(A, v, rcond=None)
        off = np.abs(A @ c - v)
        near = off < .02 + .06 * half
        if near.sum() < .35 * cells:
            return None
        slope = math.hypot(c[0], c[1])
        good = float(near.sum() / cells) * float(strong[i, j].mean()) * max(0.0, 1 - slope / .9)
        if good < .2:
            return None
        here = self.cell(x, y)
        mid = float(c[2] + c[0] * (here[0] - s[0].start - i.mean()) * self.step + c[1] * (here[1] - s[1].start - j.mean()) * self.step)
        return {"z": low, "mid": max(low, mid), "slope": (float(c[0]), float(c[1])), "good": good}

    def lowest(self, x0, x1, y0, y1):
        """The load's lowest point over a rectangle; inf = nothing there."""
        i0, j0 = self.cell(x0, y0)
        i1, j1 = self.cell(x1, y1)
        got = self.low[max(0, int(i0)):max(0, int(i1) + 1), max(0, int(j0)):max(0, int(j1) + 1)]
        return float(got.min()) if got.size else math.inf

    def tube(self):
        """A round body lying lengthwise: ``fn(x)`` -> (radius, height of its middle), or None. It may taper."""
        got = []
        ys = self.lo[1] + (np.arange(self.n[1]) + .5) * self.step
        for f in np.linspace(.06, .94, 23):
            z = self.low[min(self.n[0] - 1, int(f * self.n[0]))]
            ok = np.isfinite(z)
            if ok.sum() < 8:
                continue
            c = ys[ok].mean()
            w = np.ptp(ys[ok]) / 2 + self.step / 2
            use = ok & (np.abs(ys - c) < .72 * w)
            if use.sum() < .55 * ok.sum() or w < .12:
                continue
            # y² + z² = 2 y c + 2 z m + k
            A = np.stack([2 * ys[use], 2 * z[use], np.ones(use.sum())], 1)
            (cy, m, k), *_ = np.linalg.lstsq(A, ys[use] ** 2 + z[use] ** 2, rcond=None)
            r = math.sqrt(max(0.0, k + cy * cy + m * m))
            off = np.abs(np.hypot(ys[use] - cy, z[use] - m) - r)
            if m > 0 and abs(r / w - 1) < .12 and off.mean() < .012 * r + .2 * self.step and abs(cy) < .1 * r + self.step:
                got.append((float(self.lo[0] + f * self.long), r, m))
        if len(got) < 15:
            return None
        x, r, m = np.array(got).T
        r_line, m_line = np.polyfit(x, r, 1), np.polyfit(x, m, 1)
        ok = np.abs(np.polyval(r_line, x) - r) < .06 * r.mean()
        if ok.sum() < 15:
            return None
        return lambda at: (float(np.interp(at, x, r)), float(np.interp(at, x, m)))


# --------------------------------------------------------------------------------------------- which transporter
def rows_for(wide: float, high: float, bed: float) -> dict:
    """Trains side by side for a load so wide and high: they stand under about three quarters of it."""
    want = max(.74 * wide, .28 * high)
    if want <= 1.35 * bed:
        return {"trains": "one"}
    n = min(4, max(2, math.ceil((want + .9) / (bed + 3.0))))
    gap = round((want - n * bed) / (n - 1), 1)
    return {"trains": {2: "two", 3: "three", 4: "four"}[n], **({"beside": "coupled"} if gap < .8 else {"beside": "apart", "gap": min(12.0, gap)})}


def transporter(long, wide, high, tonnes, kind="normal", lines=0, trains="auto") -> dict:
    """The choices of a transporter that can carry it: ``core.vehicles.new("spmt", …)``. A ``ValueError`` in words when none can."""
    t = spmt.TYPES[kind]
    rows = rows_for(wide, high, t.width) if trains == "auto" else {"trains": trains, **({"beside": "coupled"} if trains in ("two", "three", "four") else {})}
    if trains == "auto" and lines == 0:                              # too heavy for so few trains: another one beside it
        while tonnes / (PLAN_LINE - t.own) > {"one": 1, "two": 2, "three": 3, "four": 4}[rows["trains"]] * min(100, max(24, 1.3 * long / t.spacing)) and rows["trains"] != "four":
            rows = {"trains": {"one": "two", "two": "three", "three": "four"}[rows["trains"]], "beside": "coupled"}
    many = {"one": 1, "two": 2, "three": 3, "four": 4}[rows["trains"]]
    n = lines
    if not n:
        n = max(4, math.ceil(tonnes / (PLAN_LINE - t.own - .4) / many), math.ceil(.62 * long / t.spacing))
        n += n % 2
        if n > 100:
            if tonnes / (t.tonnes - t.own - .5) / many > 100:
                raise ValueError(f"{tonnes:.0f} t is more than four trains of 100 lines carry: type its real weight, or split it over two transporters")
            n = 100
    got = SP.new("spmt", type=kind, lines=int(n), **rows)
    lay = FRAME.layout(got)
    if tonnes > lay.most:
        raise ValueError(f"{lay.count:g} lines carry {lay.most:.0f} t; it weighs {tonnes:.0f} t: {lay.per_line(tonnes)[1].split(': ')[-1].split('.')[0]}")
    return got


# --------------------------------------------------------------------------------------------- the pieces
@dataclass
class Plan:
    spec: dict
    lay: object
    at: tuple                           # where the load's zero stands, in the transporter's axes
    pieces: list
    style: str
    said: list
    tonnes: float

    def per_line(self) -> tuple:
        return self.lay.per_line(self.tonnes + sum(weight(p) for p in self.pieces))


def weight(p: Piece) -> float:
    """About how many tonnes a piece weighs."""
    from . import heavy_materials as M
    return M.weight(p)


def beam_high(tonnes_each: float) -> float:
    return BEAM_HIGH[0 if tonnes_each < 25 else 1 if tonnes_each < 70 else 2 if tonnes_each < 140 else 3]


def cross_places(lay) -> list:
    """The x of the cross beams of the bed, front to back: a beam across finds steel there in every train."""
    xs = sorted({s["x"] for s in lay.grid() if s["over"] == "cross beam"}, reverse=True)
    return xs or sorted({s["x"] for s in lay.grid()}, reverse=True)


def stool(shape: Shape, at, x, y, z0, top="timber", tube=False, room=None, force=False, half=None, may_lean=True):
    """The support that stands at (x, y) on something ``z0`` high (transporter's axes) up to the load standing at ``at``: a ``Piece``, or None.
    ``room`` = (y0, y1) where its foot may stand; ``half`` = half the side of its top; a face that slopes to the side gets a stool that leans square to it."""
    u, v = x - at[0], y - at[1]
    got = shape.under(u, v, half)
    if got is None and force:
        got = shape.under(u, v, .24 * shape.foot) or shape.under(u, v, .83 * shape.foot)
    if got is None:
        return None
    h = at[2] + got["z"] - z0
    if h < TOP - .012 or h > REACH + 6 * force:
        return None
    sx, sy = got["slope"]
    a = {"high": round(h, 4), "d": shape.foot if h < 1.6 else .54, "top": top, "sx": 0.0, "sy": 0.0, "lean": 0.0, "tube": bool(tube and h > .45)}
    steep = math.hypot(sx, sy)
    if steep > .02:
        a["sx"], a["sy"] = round(max(-.5, min(.5, sx)), 4), round(max(-.5, min(.5, sy)), 4)
        a["high"] = round(max(TOP, at[2] + got["mid"] - z0), 4)                                             # to the middle of its top, which slopes
    if may_lean and abs(sy) > .20 and abs(sx) < .2 and h > .7:                                                      # it leans: its foot goes out to where the face looks
        n = np.array([sy, -1.0]) / math.hypot(sy, 1)                                                       # square to the face, downwards (y, z)
        foot = float(np.clip(n[0] / -n[1] * a["high"], -.75 * a["high"], .75 * a["high"]))
        if room is not None:
            foot = float(np.clip(y + foot, *room)) - y
        a["lean"], y = round(-foot, 4), y + foot
        if _through(shape, at, x, y, z0, a):
            return None
    kind = "tower" if h > TALLEST and not a["lean"] else "stool"
    if kind == "tower":
        a = {"high": a["high"], "tonnes": 127 if h <= 5.5 else 254, "top": top, "sx": a["sx"], "sy": a["sy"]}
    return Piece(kind, (round(x, 4), round(y, 4), round(z0, 4)), a)


def _through(shape, at, x, y, z0, a) -> bool:
    """Does a leaning stool run through the load below its own top?"""
    for f in np.linspace(.1, .85, 7):
        c, z = y + a["lean"] * f - at[1], z0 + a["high"] * f - at[2]
        if shape.lowest(x - at[0] - .2, x - at[0] + .2, c - .24, c + .24) < z + .02:
            return True
    return False


def _spread(n: int, half: float) -> list:
    return [0.0] if n == 1 else [half * (2 * k / (n - 1) - 1) for k in range(n)]


def _row(shape, at, x, z0, half, want: int, top, tube) -> list:
    """The stools on one cross beam (from −half to half over the bed's middle): about ``want`` of them, evenly to both sides."""
    ys = np.arange(-half + .25, half - .25 + 1e-6, min(.1, .25 * shape.foot))
    got = {}
    for y in ys:
        p = stool(shape, at, x, float(y), z0, top, tube, (-half + .25, half - .25))
        if p is not None and p.kind == "stool" or p is not None and want <= 4:
            under = shape.under(x - at[0], float(y) - at[1])
            got[round(float(y), 3)] = (p, under["good"] - .05 * p.size["high"] - .3 * abs(p.size.get("lean", 0)))
    if not got:
        return []
    low = min(p.size["high"] for p, _g in got.values())
    deep = {k: v for k, v in got.items() if v[0].size["high"] < low + 1.3}                              # not under a wing when there is a floor
    if max(deep) - min(deep) > 1.4:
        got = deep
    out, used = [], []
    y0, y1 = min(got), max(got)
    for y in _spread(max(2, want), 1.0):
        aim = (y0 + y1) / 2 + y * .42 * (y1 - y0) * (1.0 if want > 2 else .86)
        free = [k for k in got if all(abs(k - u) > 1.78 * shape.foot for u in used)]
        if not free:
            break
        k = max(free, key=lambda q: got[q][1] - .8 * abs(q - aim))
        used.append(k)
        out.append(got[k][0])
    lowest = min(got, key=lambda q: got[q][0].size["high"])                    # a keel stands on its own blocks, always
    if got[lowest][0].size["high"] < min(p.size["high"] for p in out) - .15 and all(abs(lowest - u) > 1.4 * shape.foot for u in used):
        out.append(got[lowest][0])
    return out


def _hull_holds(points, c, by=.05) -> bool:
    """Does (x, y) ``c`` lie inside the outline of ``points``, at least ``by`` from its edge?"""
    P = np.unique(np.round(np.asarray(points, float), 4), axis=0)
    if len(P) < 3:
        return False
    a = np.sort(np.arctan2(*(P - c).T[::-1]))
    far = np.hypot(*(P - c).T).max()
    return bool(np.diff(np.r_[a, a[0] + 2 * math.pi]).max() < math.pi - by / max(by, far))


def plan(shape: Shape, sp: dict | None = None, style="auto", top="timber", kind="normal", lines=0, trains="auto", higher=0.0, tube_stools=False, place=None) -> Plan:
    """Everything between a load and a transporter. ``sp`` = one that is there already. ``higher`` = metres the load is lifted above the lowest it can stand (stools get longer,
    then towers). ``place`` = where the load stands already (it stays there)."""
    said = []
    if sp is None:
        sp = transporter(shape.long, shape.wide, shape.high, shape.tonnes * 1.04 + .3, kind, lines, trains)
        far = shape.feet()
        if far and not lines:                                        # its feet stand at its ends: the bed reaches under them
            need = math.ceil((far[1] - far[0] + 1.2) / spmt.TYPES[kind].spacing) + 1
            if need > sp["lines"]:
                sp = SP.new("spmt", **{**{k: sp[k] for k in ("type", "trains", "beside", "gap") if sp.get(k) is not None}, "lines": min(100, need + need % 2)})
    lay = FRAME.layout(sp)
    if lay.clashes:
        raise ValueError(lay.clashes[0].text)
    if shape.tonnes > lay.most:
        raise ValueError(f"This transporter carries {lay.most:.0f} t; the load weighs {shape.tonnes:.0f} t")
    x0, x1, half, z = lay.free()
    round_ = shape.tube()
    own = style == "auto"
    if own:
        style = "beams" if round_ is None else "cradles" if shape.wide < 1.6 else "saddles"
        if round_ is None and (shape.long < .62 * (x1 - x0) and shape.tonnes / lay.count > 4 and shape.wide > 1.7 or shape.long < 2.6 * lay.t.spacing):
            style = "along"
    if style in ("saddles", "cradles") and round_ is None:
        raise ValueError("It is not a tube that lies down: saddles and cradles need one. Choose beams")
    mid = min(max(lay.middle[0], x0 + min(shape.long, x1 - x0) / 2), x1 - min(shape.long, x1 - x0) / 2) if lay.on_bed else lay.middle[0]
    ax = mid - shape.cog[0]
    swing = max(0.0, (x1 - x0) / 2 - .4)                              # the centre of gravity over the middle of the lines, exactly, as in reality
    ax, ay = float(np.clip(ax, mid - swing - shape.long, mid + swing + shape.long)), float(np.clip(-shape.cog[1], -.4, .4))
    fixed = None
    if place is not None:
        ax, ay, fixed = (float(v) for v in place)
    if style in ("saddles", "cradles"):
        got = _tube_plan(shape, lay, ax, ay, z, round_, style, top, higher, said, fixed)
    else:
        try:
            got = _beam_plan(shape, lay, ax, ay, z, style, top, higher, tube_stools, said, fixed)
        except ValueError:
            if not own or style == "along":
                raise
            style = "along"                                          # its feet stand between the bed's cross members: long beams first, then a beam across lies anywhere
            got = _beam_plan(shape, lay, ax, ay, z, style, top, higher, tube_stools, said, fixed)
    at, pieces = got
    out = Plan(sp, lay, at, pieces, style, said, shape.tonnes)
    feet = [q for p in pieces if p.kind in ("stool", "tower", "saddle", "cradle") for q in _feet(p)]
    if not _hull_holds(feet, np.array([at[0] + shape.cog[0], at[1] + shape.cog[1]])):
        said.append("Its centre of gravity lies outside its supports: it would tip. Add a stool beside it")
    return out


def _feet(p) -> list:
    """Where a piece holds the load, (x, y): the corners of what touches it."""
    x, y = p.at[0], p.at[1] + p.size.get("lean", 0.0)
    a, b = (p.size["long"] / 2, .42 * p.size["r"]) if p.kind in ("saddle", "cradle") else (.21, .21)
    if p.turn and p.kind in ("saddle", "cradle"):
        c, s = abs(math.cos(p.turn)), abs(math.sin(p.turn))
        a, b = a * c + b * s, a * s + b * c
    return [(x + i * a, y + j * b) for i in (1, -1) for j in (1, -1)]


def _pick(xs, u0, u1, want) -> list:
    """``want`` of the places ``xs`` spread evenly from u0 to u1, no two alike, not next to each other when there is room."""
    can = [x for x in xs if u0 - 1e-6 <= x <= u1 + 1e-6]
    if len(can) < 2:
        mid = (u0 + u1) / 2
        can = sorted(xs, key=lambda x: abs(x - mid))[:2]
    want = min(want, len(can))
    out = []
    for t in np.linspace(min(can), max(can), want):
        free = [x for x in can if all(abs(x - u) > .40 for u in out)]
        if free:
            out.append(min(free, key=lambda x: abs(x - t)))
    return sorted(out, reverse=True)


def _beam_plan(shape, lay, ax, ay, z, style, top, higher, tube, said, fixed=None) -> tuple:
    xs = cross_places(lay)
    reach = lay.half_reach if hasattr(lay, "half_reach") else lay.wide / 2
    inset = min(.25, .16 * shape.long)
    lo, hi = ax - shape.long / 2 + inset, ax + shape.long / 2 - inset
    want = max(2, math.ceil(shape.tonnes / 110), math.ceil(shape.long / 5.2))
    pieces = []
    if style == "along":                                             # two or more long beams spread a short heavy load over many lines
        a = beam_high(shape.tonnes / 4)
        long = min(xs[0] - xs[-1] + 1.0, max(shape.long + 2.0, .8 * (lay.x1 - lay.x0 - lay.on_bed)))
        for y in lay.ys:
            for s in (1, -1):
                pieces.append(Piece("along", (round((xs[0] + xs[-1]) / 2, 4), round(y + s * lay.t.pair, 4), z), {"long": round(long, 3), "high": a, "wide": .30, "wood": WOOD}))
        z += a + WOOD
        mid = (xs[0] + xs[-1]) / 2                                    # on these a beam across lies anywhere
        n = max(3, 2 * round((hi - lo) / .5) + 1)
        xs = sorted((float(x) for x in np.linspace(lo, hi, n) if abs(x - mid) < long / 2 - .15), reverse=True)
    each = shape.tonnes / want
    b = beam_high(each)
    half = max(reach + STICKS_OUT, min(shape.wide / 2 + .15, reach + 1.6))
    if fixed is not None:                                            # the highest beam there is room for
        b = next((h for h in reversed(BEAM_HIGH) if h <= b and z + h + WOOD + TOP <= fixed + .012), None)
        if b is None:
            raise ValueError("There is no room for beams under it where it stands")
    z0 = z + b + WOOD
    at = (float(ax), float(ay), z0 + TOP + higher if fixed is None else fixed)
    # a beam goes where the load has something over it
    rows = {}
    for x in xs:
        if lo - .3 <= x <= hi + .3 or len(xs) <= 4:
            got = _row(shape, at, x, z0, half, 2 if each < 90 or shape.wide < 4 else 4, top, tube)
            if len(got) >= 2 or got and abs(got[0].at[1] - ay) < .3 and shape.wide < 1.5:
                rows[x] = got
    if shape.tube() is None:                                         # flat feet and a round belly: it stands on its feet, a saddle holds the belly (``_far_end``)
        from .heavy_edit import round_at

        def belly(x, got):
            c = round_at(shape, x - at[0], 0.0)
            if c is None:
                return False
            r, (_u, v), h = c
            return all(abs(q.at[1] - at[1] - v) < r and abs(at[2] + h - math.sqrt(r * r - (q.at[1] - at[1] - v) ** 2) - q.at[2] - q.size["high"]) < .04 for q in got)
        flat = {x: got for x, got in rows.items() if not belly(x, got)}
        if len(flat) >= 2:
            rows = flat
    if len(rows) < 2:
        raise ValueError("No two places were found under it where beams can carry it: its underside is too narrow, too steep or more than 6 m above its lowest point")
    low = min(p.size["high"] for got in rows.values() for p in got)
    deep = {x: got for x, got in rows.items() if min(p.size["high"] for p in got) < low + .30}           # it stands on its feet where it has some
    if len(deep) >= 2 and max(deep) - min(deep) > .4 * (max(rows) - min(rows)):
        rows = deep
    for x in _pick(list(rows), min(rows), max(rows), want):
        pieces.append(Piece("cross", (round(x, 4), 0.0, z), {"long": round(2 * half, 3), "high": b, "wide": .30 if b < .5 else .36, "wood": WOOD}))
        pieces += rows[x]
    pieces += _far_end(shape, at, lay, pieces, cross_places(lay))
    return at, pieces


def _far_end(shape, at, lay, pieces, xs) -> list:
    """Its flat faces lie at one end and its weight beside them: a saddle under the other end, where that is round."""
    from .heavy_edit import round_at
    held = [p.at[0] for p in pieces if p.kind in ("stool", "tower")]
    c, edge = at[0] + shape.cog[0], .08 * shape.long
    if min(held) + edge <= c <= max(held) - edge:
        return []
    s = 1 if c > (min(held) + max(held)) / 2 else -1
    z = lay.free()[3]
    x0, x1 = min(xs) + .3, max(xs) - .3
    aim = min(max(at[0] + s * shape.long * .31, x0), x1)              # about as far out as such a drum's own saddles
    for x in sorted((x for x in np.arange(x0, x1 + .01, .1) if (x - c) * s > .5), key=lambda x: abs(x - aim)):
        got = round_at(shape, x - at[0], 0.0)
        if got is not None and got[0] > .3 and at[2] + got[2] - got[0] - z > .12:
            r, (_u, v), h = got
            return [Piece("saddle", (round(float(x), 4), round(at[1] + v, 4), z), {"r": round(r, 4), "up": round(at[2] + h - z, 4), "wide": round(max(.8, min(lay.wide - .1, 1.7 * r)), 3), "long": 1.0, "wood": WOOD})]
    return []


def _tube_plan(shape, lay, ax, ay, z, round_, style, top, higher, said, fixed=None) -> tuple:
    xs = cross_places(lay)
    reach = lay.wide / 2
    n = max(2, math.ceil(shape.tonnes / 420), math.ceil(shape.long / 32))
    spot = [ax + shape.cog[0] + v for v in _spread(n, min(.34 * shape.long, (xs[0] - xs[-1]) / 2 - .3))]
    long = lay.t.spacing + .30                                       # it lies on two cross beams of the bed
    mids = [(a + b) / 2 for a, b in zip(xs, xs[1:])] or xs
    used, r_max = [], shape.wide / 2
    for x in spot:
        free = [m for m in mids if all(abs(m - u) > long + .2 for u in used)]
        if free:
            used.append(min(free, key=lambda m: abs(m - x)))
    if len(used) < 2:
        raise ValueError("The transporter is too short for two saddles: give it more lines")
    base = .38 + WOOD
    lift = base + .10 + (0 if r_max > 1 else .12) + higher
    at = (float(ax), float(ay), z + lift if fixed is None else fixed)
    half = max(reach, min(r_max * .8, reach + 1.2))
    pieces = []
    for x in used:
        r, m = round_(x - ax)
        pieces.append(Piece("saddle" if style == "saddles" else "cradle", (round(x, 4), round(ay, 4) if abs(ay) > .02 else 0.0, z),
                            {"r": round(r, 4), "up": round(at[2] + m - z, 4), "long": round(long, 3), "wide": round(2 * half, 3), "top": top, "wood": WOOD}))
    return at, pieces


# --------------------------------------------------------------------------------------------- one piece again
def stands_under(pieces, lay, low: float) -> tuple:
    """Stands on the ground under the ends of the beams or saddles: they take the load when the bed goes down. ``low`` = the bed's height at which it lies on them (with the mat under every beam).
    Returns (the stands, the beams made long enough for it [(old, new)]). ValueError in words when what lies on the bed cannot be left standing."""
    reach, z = lay.wide / 2, lay.free()[3]
    if any(p.kind == "along" for p in pieces):
        raise ValueError("Its beams lie along the bed: nothing could stand under them. Choose 'Beams across' and carry it once more")
    rows = [p for p in pieces if p.kind in ("cross", "saddle", "cradle")]
    if not rows:
        raise ValueError("There is no beam to put stands under")
    if len(rows) > 4:                                                # the outer ones and two between carry it
        xs = sorted({p.at[0] for p in rows})
        keep = {xs[round(k)] for k in np.linspace(0, len(xs) - 1, 4)}
        rows = [p for p in rows if p.at[0] in keep]
    out, longer = [], []
    for p in rows:
        key = "long" if p.kind == "cross" else "wide"
        half = p.size[key] / 2
        if half < reach + STAND_ROOM - .01:
            half = reach + STAND_ROOM
            new = Piece(p.kind, p.at, {**p.size, key: round(2 * half, 3)})
            longer.append((p, new))
        y = (reach + .16 + half) / 2 + .04
        for s in (1, -1):
            out.append(Piece("trestle", (p.at[0], round(s * y + (p.at[1] if p.kind != "cross" else 0), 4), 0.0),
                             {"high": round(low + p.at[2] - z, 4), "wide": round(min(1.1, half - reach - .12), 3), "long": 1.0 if p.kind == "cross" else round(p.size["long"] + .2, 3)}))
    return out, longer


def along_of(p, x, y) -> tuple:
    """(x, y) as (along a beam, across it) from its middle."""
    a = p.turn + (math.pi / 2 if p.kind == "cross" else 0.0)
    dx, dy = x - p.at[0], y - p.at[1]
    return dx * math.cos(a) + dy * math.sin(a), dy * math.cos(a) - dx * math.sin(a)


def carrier_under(pieces, x, y, z_bed) -> tuple:
    """What a new support stands on at (x, y): (height, the beam's piece or None)."""
    best, on = z_bed, None
    for p in pieces:
        if p.kind in ("cross", "along"):
            u, v = along_of(p, x, y)
            top = p.at[2] + p.size["high"] + p.size.get("wood", 0)
            if abs(v) <= p.size["wide"] / 2 + .1 and abs(u) <= p.size["long"] / 2 and top > best:
                best, on = top, p
    return best, on


def top_of(p: Piece) -> float:
    s = p.size
    return p.at[2] + (s["up"] if p.kind in ("saddle", "cradle") else s.get("high", 0) + s.get("wood", 0))
