"""Set up a vehicle, the finder (task 0847a): which parts are wheels, which are arms, uprights, dampers – no Blender.

Input: the vehicle's parts as ``auto_contacts.Part`` (mesh + CAD round faces + place), z up, in the CAD pose, metres.
Output: a spec of ``vehicle_rig.py`` that the user looks through and corrects.

* **Wheels** (``wheels``): round parts whose axis lies level, of the biggest size that stands on the ground; everything
  round on the same axis at the same place belongs to the wheel (rim, disc), and so do equal pieces spread evenly round it
  (treads, nuts) and a sub-assembly that fits inside the tyre. Two tyres beside each other on one side = a twin wheel.
* **Suspension** (``suspension``): the shapes decide – an arm has a round hole lying along the vehicle (a trailing arm:
  across it), an axle reaches from wheel to wheel, a damper is slim and stands up – and a part's name only breaks a tie.
* Ball joints are read from round balls' own faces; without one the arm's far end is taken.
"""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

from . import axis_radii
from . import vehicle_rig as V

GROUND = 0.03                   # m: wheels whose lowest points lie this close stand on one ground
ROUND = 0.04                    # a round part's two extents differ at most by this share
SAME = 0.25                     # wheels of one vehicle differ at most by this share before "is this a wheel?" is asked
NAMES = {
    "lower_arm": r"lower.*(arm|wishbone|link)|onderste.*arm|querlenker.*unten|unterer.*lenker|\blca\b",
    "upper_arm": r"upper.*(arm|wishbone|link)|bovenste.*arm|querlenker.*oben|oberer.*lenker|\buca\b",
    "arm": r"trailing|swing.?arm|langsarm|längslenker|laengslenker|schwinge",
    "knuckle": r"upright|knuckle|fusee|achsschenkel|radträger|hub.?carrier|stub.?axle|spindle|kingpin|king.?pin",
    "spring": r"spring|veer|feder(?!bein)|coil", "leaf": r"leaf|blad.?veer|blattfeder|parabel",
    "damper": r"damper|shock|absorber|strut|demper|dämpfer|daempfer|federbein|coil.?over",
    "tie_rod": r"tie.?rod|track.?rod|spoorstang|spurstange", "rack": r"\brack\b|tandheugel|zahnstange",
    "beam": r"axle|\bas\b|achse|beam", "steering_wheel": r"steering.?wheel|stuurwiel|\bstuur\b|lenkrad",
    "front": r"front|voor|vorn", "rear": r"rear|back|achter|hinten|heck",
}
RX = {k: re.compile(v, re.I) for k, v in NAMES.items()}


def named(p, what: str) -> bool:
    return bool(RX[what].search(p.name.replace("_", " ")))


class P:
    """One part seen in the vehicle's frame."""

    def __init__(self, i: int, part, M: np.ndarray):
        self.i, self.key, self.name, self.part = i, part.key, part.name, part
        W = M @ np.asarray(part.matrix, float)
        self.W = W
        self.pts = np.asarray(part.shape.points, float) @ W[:3, :3].T + W[:3, 3]
        self.lo = self.pts.min(0) if len(self.pts) else np.zeros(3)
        self.hi = self.pts.max(0) if len(self.pts) else np.zeros(3)
        self.c, self.size = (self.lo + self.hi) / 2, self.hi - self.lo
        self._ax = self._balls = self._main = None

    def move(self, d) -> None:
        """The frame's origin was found: the part's numbers from there."""
        self.pts, self.lo, self.hi, self.c = self.pts + d, self.lo + d, self.hi + d, self.c + d
        self.W = V.shift(d) @ self.W
        self._ax = self._balls = self._main = None

    @property
    def volume(self) -> float:
        return float(np.prod(np.maximum(self.size, 1e-3)))

    def axes(self) -> tuple:
        """(points, directions, own radii) of its round faces."""
        if self._ax is None:
            s = self.part.shape
            if s.axes is None or s.axis_faces is None or not len(s.axis_faces):
                self._ax = np.zeros((0, 3)), np.zeros((0, 3)), np.zeros(0)
            else:
                af = np.asarray(s.axis_faces)
                ok = (af[:, 2] >= 0) & (af[:, 2] < len(s.axes))
                r = axis_radii.per_face(s.axes.ravel(), af.ravel(), s.axis_radii)[ok]
                a = np.asarray(s.axes, float)[af[ok, 2]]
                R = self.W[:3, :3]
                self._ax = a[:, :3] @ R.T + self.W[:3, 3], a[:, 3:6] @ R.T, r
        return self._ax

    def balls(self) -> list:
        """[(centre, radius)] of its ball faces: every point of the face at one distance from the centre, and rings of
        points at three heights or more (two rings lie on a ball too: a plain pin's face)."""
        if self._balls is None:
            out, s = [], self.part.shape
            if s.axis_faces is not None and s.axes is not None:
                seen = set()
                for t0, n, a in np.asarray(s.axis_faces):
                    if n < 24 or not 0 <= a < len(s.axes):
                        continue
                    q = self.pts[np.unique(np.asarray(s.tris)[t0:t0 + n])]
                    A = np.column_stack([2 * q, np.ones(len(q))])
                    sol, _res, rank, _sv = np.linalg.lstsq(A, (q * q).sum(1), rcond=None)
                    if rank < 4:
                        continue
                    c = sol[:3]
                    r = math.sqrt(max(0.0, sol[3] + c @ c))
                    if r < 0.003 or np.abs(np.linalg.norm(q - c, axis=1) - r).max() > 0.02 * r:
                        continue
                    d = V.unit(self.W[:3, :3] @ np.asarray(s.axes[a][3:6], float))
                    if len(np.unique(np.round((q - c) @ d / r, 2))) < 4:
                        continue
                    k = tuple(np.round(c, 3))
                    if k not in seen:
                        seen.add(k)
                        out.append((c, r))
            self._balls = out
        return self._balls

    def main(self) -> tuple:
        """(middle, direction, length, thickness) along its longest direction."""
        if self._main is None:
            c = self.pts.mean(0)
            q = self.pts - c
            if len(q) > 4000:
                q = q[:: len(q) // 4000 + 1]
            _u, _s, vt = np.linalg.svd(q, full_matrices=False)
            d = vt[0]
            t = (self.pts - c) @ d
            rest = np.linalg.norm((self.pts - c) - np.outer(t, d), axis=1)
            self._main = c + d * (t.min() + t.max()) / 2, d, float(np.ptp(t)), 2 * float(rest.max())
        return self._main

    def ends(self) -> tuple:
        """Its two ends along its longest direction: ball centres where it has them, else a cross hole, else the tips."""
        c, d, L, w = self.main()
        out = []
        for s in (-1.0, 1.0):
            tip = c + d * s * L / 2
            near = [b for b, r in self.balls() if np.linalg.norm(b - tip) < max(0.2 * L, 2.2 * r) and
                    (b - c) @ d * s > 0.25 * L]
            if near:
                out.append(min(near, key=lambda b: float(np.linalg.norm(b - tip))))
                continue
            o, a, r = self.axes()
            best = None
            for q, v, rr in zip(o, a, r):
                if abs(v @ d) < 0.3 and rr < 0.5 * w + 1e-6:
                    foot = q + v * ((c - q) @ v)
                    if (foot - c) @ d * s > 0.3 * L and (best is None or (foot - c) @ d * s > (best - c) @ d * s):
                        best = foot
            out.append(best if best is not None else tip)
        return out[0], out[1]


def round_about_y(p: P) -> float:
    """The part's radius when it is round all the way about a level line across the vehicle (y) through its middle,
    else 0: its two extents agree, no point stands out of the circle and the rim goes all the way round."""
    ex, ez = p.size[0], p.size[2]
    if min(ex, ez) < 0.02 or abs(ex - ez) > ROUND * max(ex, ez):
        return 0.0
    R = max(ex, ez) / 2
    q = p.pts[:, [0, 2]] - p.c[[0, 2]]
    rr = np.hypot(q[:, 0], q[:, 1])
    if rr.max() > 1.06 * R:
        return 0.0
    rim = q[rr > 0.93 * R]
    if len(rim) < 8:
        return 0.0
    bins = np.unique((np.arctan2(rim[:, 1], rim[:, 0]) // (math.pi / 4)).astype(int))
    return float(R) if len(bins) >= 8 else 0.0


def _y_mostly(parts) -> np.ndarray | None:
    """The level direction most of the big round faces lie along: across the vehicle."""
    votes: list = []
    for part in parts:
        s = part.shape
        if s.axes is None or not len(s.axes):
            continue
        R = np.asarray(part.matrix, float)[:3, :3]
        k = int(np.argmax(s.axes[:, 6]))
        d, r = V.unit(R @ s.axes[k, 3:6]), float(s.axes[k, 6])
        if abs(d[2]) > 0.09 or r < 0.03:
            continue
        ext = np.ptp(np.asarray(s.points, float) @ R.T, axis=0)
        if r < 0.3 * ext[2]:                           # a wheel's own size, not a bolt hole in a long frame
            continue
        d = V.unit([d[0], d[1], 0.0])
        for v in votes:
            if abs(v[0] @ d) > 0.9995:
                v[1] += r
                break
        else:
            votes.append([d, r])
    return max(votes, key=lambda v: v[1])[0] if votes else None


@dataclass
class Wheel:
    """A wheel proposed: its parts (indices), centre, tyre radius and width, how far above the ground, ticked or why not."""
    parts: list
    at: np.ndarray
    r: float
    w: float
    gap: float = 0.0
    on: bool = True
    why: str = ""
    axis: np.ndarray = field(default_factory=lambda: np.array([0.0, 1.0, 0.0]))
    twin: bool = False


def _exact(w: Wheel, ps: list) -> None:
    """The mesh is a little smaller than the CAD (flat facets): the wheel's axis, radius and middle from its round
    faces, where they say nearly the same."""
    w.axis = _axis_of(ps, w.at)
    for p in ps:
        o, d, r = p.axes()
        for q, v, rr in zip(o, d, r):
            if abs(v[1]) > 0.98 and w.r < rr < 1.02 * w.r:
                foot = q + v * ((w.at[1] - q[1]) / v[1])
                if np.linalg.norm(foot - w.at) < 0.02 * w.r:
                    w.r, w.at = float(rr), foot


def _axis_of(ps: list, at) -> np.ndarray:
    """The wheel's own axis from its CAD faces (camber and toe), else straight across."""
    best = None
    for p in ps:
        o, d, r = p.axes()
        for q, v, rr in zip(o, d, r):
            v = V.unit(v)
            if abs(v[1]) > 0.98 and np.linalg.norm(np.cross(np.asarray(at) - q, v)) < 0.004 and \
                    (best is None or rr > best[0]):
                best = (rr, v if v[1] > 0 else -v)
    return best[1] if best else np.array([0.0, 1.0, 0.0])


def _evenly(ps: list, at) -> bool:
    """Three or more equal pieces spread evenly round the line across through ``at``?"""
    n = len(ps)
    if n < 3:
        return False
    v = np.array([p.c for p in ps]) - at
    r = np.hypot(v[:, 0], v[:, 2])
    if r.min() < 1e-3 or np.ptp(r) > 0.03 * r.max() + 1e-4:
        return False
    a = np.sort(np.arctan2(v[:, 2], v[:, 0]))
    gaps = np.diff(np.concatenate([a, [a[0] + 2 * math.pi]]))
    return bool(np.ptp(gaps) < 0.12 * (2 * math.pi / n) + 0.01)


def _tyres(ps: list) -> list:
    """[(radius, [parts], y from, y to, x, z)]: every round thing's biggest pieces, one entry per axis line and place."""
    rounds = [(round_about_y(p), p) for p in ps]
    rounds = [(r, p) for r, p in rounds if r > 0.0]
    used, out = set(), []
    for r, p in sorted(rounds, key=lambda t: -t[0]):
        if p.i in used:
            continue
        same = [(q_r, q) for q_r, q in rounds if q.i not in used and
                math.hypot(q.c[0] - p.c[0], q.c[2] - p.c[2]) < 0.004 + 0.012 * r and
                q.lo[1] < p.hi[1] + 1e-4 and q.hi[1] > p.lo[1] - 1e-4 and q_r > 0.9 * r]
        used.update(q.i for _r, q in same)
        qs = [q for _r, q in same]
        lo, hi = min(q.lo[1] for q in qs), max(q.hi[1] for q in qs)
        out.append((r, qs, lo, hi, float(p.c[0]), float(p.c[2])))
    return out


def _treads(ps: list, tyres: list) -> list:
    """Tyres made of equal pieces round a rim: the rim's entry grows to them."""
    out = []
    kinds: dict = {}
    for p in ps:
        kinds.setdefault((len(p.pts), len(p.part.shape.tris), round(p.volume ** 0.0, 0)), []).append(p)
    groups = [g for g in kinds.values() if 3 <= len(g) <= 400]
    for r, qs, lo, hi, x, z in tyres:
        at = np.array([x, (lo + hi) / 2, z])
        for g in groups:
            near = [p for p in g if p.i not in {q.i for q in qs} and math.hypot(p.c[0] - x, p.c[2] - z) < 2.6 * r and
                    p.lo[1] < hi + 0.6 * (hi - lo) and p.hi[1] > lo - 0.6 * (hi - lo) and
                    math.hypot(p.c[0] - x, p.c[2] - z) > 0.5 * r]
            byy: dict = {}
            for p in near:
                byy.setdefault((round(p.c[1], 2), round(math.hypot(p.c[0] - x, p.c[2] - z), 2)), []).append(p)
            for ring in byy.values():
                if _evenly(ring, at):
                    q = np.concatenate([p.pts for p in ring])
                    rr = float(np.hypot(q[:, 0] - x, q[:, 2] - z).max())
                    if rr > r:
                        r, qs = rr, qs + ring
                        lo, hi = min(lo, float(q[:, 1].min())), max(hi, float(q[:, 1].max()))
        out.append((r, qs, lo, hi, x, z))
    return out


def _with_wheel(ps: list, tyre: list, r: float, lo: float, hi: float, at, trees: dict) -> list:
    """The indices of everything that rolls with a tyre."""
    out = {p.i for p in tyre}
    w = max(hi - lo, 0.15 * r)
    near = [p for p in ps if p.i not in out and math.hypot(p.c[0] - at[0], p.c[2] - at[2]) < 1.05 * r and
            p.hi[1] > lo - 0.5 * w and p.lo[1] < hi + 0.5 * w]
    inside = [p for p in near if lo - 0.6 * w < p.c[1] < hi + 0.6 * w and p.size[1] < 2.5 * w]
    rest: dict = {}
    for p in inside:
        rr = round_about_y(p)
        if rr and math.hypot(p.c[0] - at[0], p.c[2] - at[2]) < 0.004 + 0.012 * r:
            out.add(p.i)
        else:
            rest.setdefault((len(p.pts), len(p.part.shape.tris), round(p.c[1], 2)), []).append(p)
    for g in rest.values():                                             # nuts, spokes, treads
        if _evenly(g, at):
            out.update(p.i for p in g)
    # the tyre's own sub-assembly, when all of it fits inside the tyre
    up = trees.get(tyre[0].key) or ()
    by = {}
    for p in ps:
        for a in trees.get(p.key) or ():
            by.setdefault(a, []).append(p)
    for a in up:                                                        # nearest first
        g = by.get(a, [])
        if len(g) > 1 and all(np.hypot(p.pts[:, 0] - at[0], p.pts[:, 2] - at[2]).max() < 1.03 * r and
                              p.lo[1] > lo - 0.5 * w and p.hi[1] < hi + 0.5 * w for p in g):
            out.update(p.i for p in g)
        else:
            break
    return sorted(out)


def wheels(ps: list, trees: dict | None = None) -> list:
    """The wheels proposed (``ps``: parts with y across the vehicle), ticked ones first by place."""
    tyres = _treads(ps, _tyres(ps))
    if not tyres:
        return []
    inside = lambda a, b: (a is not b and a[0] < 0.97 * b[0] and math.hypot(a[4] - b[4], a[5] - b[5]) < 0.3 * b[0] and   # noqa: E731
                           a[2] < b[3] + 0.3 * b[0] and a[3] > b[2] - 0.3 * b[0])
    tyres = [t for t in tyres if not any(inside(t, b) for b in tyres)]
    big = max(t[0] for t in tyres)
    bottoms = [(t[5] - t[0], t[0]) for t in tyres if t[0] > 0.3 * big]
    z0 = max((b for b, _r in bottoms), key=lambda b: (sum(r for c, r in bottoms if abs(c - b) < GROUND), -b))
    low = [t for t in tyres if abs(t[5] - t[0] - z0) < max(GROUND, 0.06 * t[0]) and t[0] > 0.3 * big]
    if not low:
        return []
    usual = float(np.median([t[0] for t in low]))
    out = []
    for r, qs, lo, hi, x, z in tyres:
        gap = z - r - z0
        if r < 0.45 * usual or r > 2.6 * usual or abs(gap) > 0.6 * usual:
            continue
        at = np.array([x, (lo + hi) / 2, z])
        w = Wheel(_with_wheel(ps, qs, r, lo, hi, at, trees or {}), at, r, hi - lo, gap)
        if abs(gap) > max(GROUND, 0.06 * r):
            w.on, w.why = False, f"stands {abs(gap) * 1000:.0f} mm {'above' if gap > 0 else 'below'} the others' ground"
        _exact(w, [ps[k] for k in w.parts])
        out.append(w)
    return _pairs(_twins(out))


def _twins(ws: list) -> list:
    """Two equal tyres close beside each other on one side = one wheel."""
    out: list = []
    for w in sorted(ws, key=lambda w: w.at[1]):
        for v in out:
            if v.on == w.on and math.hypot(v.at[0] - w.at[0], v.at[2] - w.at[2]) < 0.05 * v.r and abs(v.r - w.r) < 0.05 * v.r:
                gap = (w.at[1] - w.w / 2) - (v.at[1] + v.w / 2)
                if gap < 0.35 * min(w.w, v.w) + 0.02 and gap < 0.6 * v.r:
                    lo, hi = v.at[1] - v.w / 2, w.at[1] + w.w / 2
                    v.parts = sorted(set(v.parts) | set(w.parts))
                    v.at, v.w, v.twin = np.array([v.at[0], (lo + hi) / 2, v.at[2]]), hi - lo, True
                    break
        else:
            out.append(w)
    return out


def _pairs(ws: list) -> list:
    """A round thing with no partner on the other side and of another size than the rest is listed, not ticked."""
    on = [w for w in ws if w.on]
    if len(on) > 2:
        mid = middle(on)
        for w in on:
            twin = [v for v in on if v is not w and abs(v.at[0] - w.at[0]) < 0.5 * w.r and
                    abs((v.at[1] - mid) + (w.at[1] - mid)) < 0.25 * w.r and abs(v.r - w.r) < 0.1 * w.r]
            alone = abs(w.at[1] - mid) < 0.5 * w.w
            usual = float(np.median([v.r for v in on]))
            if not twin and not alone and abs(w.r - usual) > SAME * usual:
                w.on, w.why = False, "has no partner on the other side"
    return ws


def middle(ws: list) -> float:
    """y of the vehicle's middle: half-way between the outermost wheels of the axles that have two."""
    mids = []
    for w in ws:
        ys = [v.at[1] for v in ws if abs(v.at[0] - w.at[0]) < 0.5 * w.r]
        if max(ys) - min(ys) > w.r:
            mids.append((max(ys) + min(ys)) / 2)
    return float(np.median(mids)) if mids else float(np.mean([w.at[1] for w in ws])) if ws else 0.0


# ---------------------------------------------------------------------------------------------------- the frame

@dataclass
class Found:
    """What the finder saw: the parts in the vehicle's frame, the wheels, and ``frame`` (4 x 4: vehicle → input)."""
    ps: list
    wheels: list
    frame: np.ndarray


def _frame(R: np.ndarray, o=(0.0, 0.0, 0.0)) -> np.ndarray:
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, o
    return M


def look(parts: list, trees: dict | None = None, forward=None) -> Found:
    """The wheels and the vehicle's frame. ``forward``: a direction the front must point to (the user turned it round);
    None: guessed from names (front / rear, a steering wheel), else along +x / +y of the model.

    ``trees``: part key -> its sub-assemblies' ids, nearest first."""
    y = _y_mostly(parts)
    tries = [y] if y is not None else []
    tries += [v for v in (np.array([0.0, 1.0, 0.0]), np.array([1.0, 0.0, 0.0]))
              if not any(abs(v @ t) > 0.9995 for t in tries)]
    best = None
    for d in tries:
        x = np.cross(d, V.Z)
        if x @ np.array([1.0, 0.9, 0.0]) < 0:                           # +x (or +y) of the model, not against it
            x, d = -x, -d
        R = np.column_stack([x, d, V.Z])
        ps = [P(i, p, _frame(R.T)) for i, p in enumerate(parts)]
        ws = wheels(ps, trees)
        n = sum(w.on for w in ws)
        if best is None or n > best[0]:
            best = (n, R, ps, ws)
        if n >= 3:
            break
    _n, R, ps, ws = best
    if float(np.asarray(forward, float) @ R[:, 0]) < 0 if forward is not None else _backwards(ps, ws):
        R = R @ np.diag([-1.0, -1.0, 1.0])
        ps = [P(i, p, _frame(R.T)) for i, p in enumerate(parts)]
        ws = wheels(ps, trees)
    on = [w for w in ws if w.on] or ws
    o = np.zeros(3)
    if on:
        front = max(w.at[0] for w in on)
        o = np.array([float(np.mean([w.at[0] for w in on if w.at[0] > front - 0.5 * w.r])), middle(on),
                      float(np.median([w.at[2] - w.r for w in on]))])
        for p in ps:
            p.move(-o)
        for w in ws:
            w.at = w.at - o
    return Found(ps, sorted(ws, key=_order), _frame(R, R @ o))


def rounds(found: Found) -> list:
    """The wheel list as plain data (kept in the spec under "round": ticked or not, and why not)."""
    return [{"parts": [found.ps[k].key for k in w.parts], "at": _lst(w.at), "r": round(w.r, 6), "w": round(w.w, 6),
             "axis": _lst(w.axis), "twin": bool(w.twin), "on": bool(w.on), "why": w.why, "gap": round(w.gap, 6)}
            for w in found.wheels]


def again(parts: list, frame, data: list) -> Found:
    """The parts read again in a frame that is known, with the wheel list ``rounds`` gave."""
    M = np.linalg.inv(np.asarray(frame, float).reshape(4, 4))
    ps = [P(i, p, M) for i, p in enumerate(parts)]
    by = {p.key: p.i for p in ps}
    ws = [Wheel([by[k] for k in d["parts"] if k in by], np.array(d["at"], float), float(d["r"]), float(d["w"]),
                float(d.get("gap") or 0.0), bool(d["on"]), str(d.get("why") or ""), np.array(d["axis"], float),
                bool(d.get("twin"))) for d in data]
    return Found(ps, [w for w in ws if w.parts], np.asarray(frame, float).reshape(4, 4))


def carry(new: dict, old: dict) -> dict:
    """``new`` (the axles after a tick changed) with what the user set at the axles whose wheels stayed the same."""
    wheels_of = lambda a: {s: frozenset(a["sides"][s]["wheel"]["parts"]) for s in V.sides_of(a)}       # noqa: E731
    before = [(wheels_of(a), a) for a in old.get("axles") or []]
    for i, a in enumerate(new["axles"]):
        was = next((b for w, b in before if w == wheels_of(a)), None)
        if was is not None:
            new["axles"][i] = dict(was, name=a["name"])
    if len(new["axles"]) == 1:
        new["axles"][0]["steered"] = False
    for k in ("steering_wheel", "rack", "max_steer", "crab", "steering", "speeds", "coupling", "hitch", "ride", "name"):
        if old.get(k):
            new[k] = old[k]
    return new


def signature(p: P) -> list:
    """Where a part is and how big: another number after a model update = its points are worked out again."""
    return [round(float(x), 5) for x in (*p.lo, *p.hi)]


def _order(w: Wheel) -> tuple:
    return not w.on, -round(w.at[0], 2), -w.at[1]


def _backwards(ps: list, ws: list) -> bool:
    """Do the names say the front points to −x here?"""
    f = [p.c[0] for p in ps if named(p, "front") and not named(p, "rear")]
    r = [p.c[0] for p in ps if named(p, "rear") and not named(p, "front")]
    if len(f) > 1 and len(r) > 1:
        return float(np.mean(f)) < float(np.mean(r))
    sw = [p for p in ps if named(p, "steering_wheel")]
    on = [w.at[0] for w in ws if w.on]
    if sw and on:
        # the driver looks past the steering wheel at the road: the wheel's axis leans towards the driver, upwards
        o, d, rr = sw[0].axes()
        if len(rr):
            a = d[int(np.argmax(rr))]
            a = a if a[2] > 0 else -a
            if abs(a[0]) > 0.1:
                return bool(a[0] > 0)
    return False


# ---------------------------------------------------------------------------------------------------- axles and suspension

def axles(ws: list) -> list:
    """The ticked wheels by axle, front to back: [{"L" / "R" / "M": Wheel}]."""
    on = sorted((w for w in ws if w.on), key=lambda w: -w.at[0])
    rows: list = []
    for w in on:
        if rows and abs(rows[-1][0].at[0] - w.at[0]) < 0.5 * min(w.r, rows[-1][0].r):
            rows[-1].append(w)
        else:
            rows.append([w])
    out = []
    for row in rows:
        d: dict = {}
        if len(row) == 1 and abs(row[0].at[1]) < 0.6 * row[0].w:
            d["M"] = row[0]
        else:
            for w in sorted(row, key=lambda w: -abs(w.at[1])):
                s = "L" if w.at[1] >= 0 else "R"
                if s in d:                                              # a second tyre further in: a wide twin
                    v = d[s]
                    lo = min(v.at[1] - v.w / 2, w.at[1] - w.w / 2)
                    hi = max(v.at[1] + v.w / 2, w.at[1] + w.w / 2)
                    d[s] = Wheel(sorted(set(v.parts) | set(w.parts)), np.array([v.at[0], (lo + hi) / 2, v.at[2]]), v.r,
                                 hi - lo, v.gap, True, "", v.axis, True)
                else:
                    d[s] = w
        out.append(d)
    return out


def _lst(v) -> list:
    return [round(float(x), 6) for x in v]


def spec_of(found: Found, name: str = "Vehicle") -> dict:
    """The spec of what was found: axles, the first one steered, each axle's likely suspension with its parts."""
    ps = found.ps
    rolling = {i for w in found.wheels if w.on for i in w.parts}
    free = [p for p in ps if p.i not in rolling]
    out = {"format": V.FORMAT, "name": name, "frame": [float(x) for x in found.frame.ravel()], "axles": []}
    rows = axles(found.wheels)
    xs = [float(np.mean([w.at[0] for w in row.values()])) for row in rows]
    two = len(rows) > 3 and xs[0] - xs[1] < xs[1] - xs[2]               # (two front axles close together: both steer)
    for i, row in enumerate(rows):
        a = {"name": "Front" if i == 0 else "Rear" if i == len(rows) - 1 else f"Axle {i + 1}", "steered": len(rows) > 1 and
             (i == 0 or i == 1 and two), "suspension": V.NONE, "sides": {}}
        for s, w in row.items():
            a["sides"][s] = {"wheel": {"parts": [ps[k].key for k in w.parts], "at": _lst(w.at), "r": round(w.r, 6),
                                       "w": round(w.w, 6), "axis": _lst(w.axis), "twin": w.twin}, "points": {}}
        out["axles"].append(a)
    taken: set = set()
    for a, row in zip(out["axles"], rows):
        suspension(a, row, free, taken)
    sw = steering_wheel(free)
    if sw:
        out["steering_wheel"] = sw
    rack = _rack(out, free, taken)
    if rack:
        out["rack"] = {"parts": rack}
    return out


def steering_wheel(ps: list, clicked=()) -> dict | None:
    """The steering wheel by its name (or as clicked): parts, centre, the axis towards the driver."""
    hits = list(clicked) or [p for p in ps if named(p, "steering_wheel") and not named(p, "rack")]
    if not hits:
        return None
    p = max(hits, key=lambda q: q.volume)
    o, d, r = p.axes()
    if len(r):
        k = int(np.argmax(r))
        at, a = o[k], V.unit(d[k])
        t = (p.pts - at) @ a
        ring = np.linalg.norm(p.pts - at - np.outer(t, a), axis=1)
        at = at + a * float(np.median(t[ring > 0.8 * ring.max()]))
    else:
        c = p.pts.mean(0)
        _u, _s, vt = np.linalg.svd(p.pts - c, full_matrices=False)
        at, a = c, vt[2]                                                # a flat ring: square to its plane
    if a @ np.array([-1.0, 0.0, 1.0]) < 0:                              # towards the driver: back and up
        a = -a
    return {"parts": [q.key for q in hits], "at": _lst(at), "axis": _lst(a), "ratio": V.RATIO}


@dataclass
class _Corner:
    """The parts round one wheel, and what was made of them."""
    w: Wheel
    s: float
    ps: list
    got: dict = field(default_factory=dict)


def _long_ok(p: P, r: float) -> bool:
    return p.size[0] < 5.0 * r and p.size[1] < 6.0 * r and p.size[2] < 4.0 * r


def _corner(w: Wheel, side: str, free: list, taken: set) -> _Corner:
    s = V.SIDES[side]
    r = w.r
    ps = [p for p in free if p.i not in taken and _long_ok(p, r) and p.hi[0] > w.at[0] - 3.2 * r and
          p.lo[0] < w.at[0] + 3.2 * r and (side == "M" or (p.c[1] * s > 0.06 * abs(w.at[1]) and
                                                           min(p.lo[1] * s, p.hi[1] * s) > -0.05 * abs(w.at[1])))]
    return _Corner(w, s, ps)


def _hole(p: P, want: np.ndarray, r: float, limit: float) -> list:
    """Its small round faces along ``want`` (within ``limit`` degrees), one per line: [(point, direction, radius)] –
    the point at the middle of the part's length there."""
    o, d, rr = p.axes()
    out: list = []
    for q, v, k in zip(o, d, rr):
        v = V.unit(v)
        if k > 0.35 * r or V.angle_between(v, want) > limit:
            continue
        v = v if v @ want > 0 else -v
        foot = q + v * ((p.c - q) @ v)
        if not any(np.linalg.norm(foot - f[0]) < 0.004 and V.angle_between(v, f[1]) < 2 for f in out):
            out.append((foot, v, float(k)))
    return out


def _in_box(q, p: P, grow: float) -> bool:
    return bool(np.all(q > p.lo - grow) and np.all(q < p.hi + grow))


def _arm(p: P, c: _Corner) -> tuple | None:
    """(inner pivot line's point, direction) when the part can be a wishbone: longer across than high, with a round hole
    along the vehicle at its inner end."""
    r, s = c.w.r, c.s
    if p.size[1] < 0.35 * r or p.size[1] < 1.1 * p.size[2] or not p.lo[0] - 0.3 * r < c.w.at[0] < p.hi[0] + 0.3 * r:
        return None
    ins = [h for h in _hole(p, V.X, r, V.SKEW_ALONG) if h[0][1] * s < p.c[1] * s]
    if not ins:
        return None
    h = min(ins, key=lambda h: h[0][1] * s)
    out = max(p.lo[1] * s, p.hi[1] * s)
    return h if out - h[0][1] * s > 0.3 * r else None


def _outer(p: P, inner, c: _Corner, knuckle) -> tuple:
    """(the arm's outer joint, was it a guess): a ball at its far end, on the arm or on the upright; a round hole there;
    else the arm's far tip."""
    s = c.s
    far = max(p.lo[1] * s, p.hi[1] * s)
    span = far - inner[0][1] * s
    near = lambda q: q[1] * s > far - 0.35 * span                       # noqa: E731
    for owner in [p] + ([knuckle] if knuckle is not None else []):
        balls = [b for b, _r in owner.balls() if near(b) and _in_box(b, p, 0.02)]
        if balls:
            return max(balls, key=lambda b: b[1] * s), False
    holes = [h[0] for d in (V.Z, V.X) for h in _hole(p, d, c.w.r, 30.0) if near(h[0])]
    if holes:
        return max(holes, key=lambda b: b[1] * s), False
    q = p.pts[p.pts[:, 1] * s > far - 0.06 * span]
    return (q.min(0) + q.max(0)) / 2, True


def _slim(p: P, r: float) -> bool:
    """Tall and slim: a damper's part, a spring."""
    _c, d, L, w = p.main()
    return L > 0.35 * r and w < 0.75 * L and abs(d[2]) > 0.55


def _reaches_hub(p: P, c: _Corner) -> bool:
    """Does the part go into the wheel, near its axle?"""
    w, s = c.w, c.s
    face = abs(w.at[1]) - w.w / 2 if s and abs(w.at[1]) > 1e-6 else -w.w / 2
    out = max(p.lo[1] * s, p.hi[1] * s)
    q = p.pts
    d = np.hypot(q[:, 0] - w.at[0], q[:, 2] - w.at[2])
    return out > face - 0.02 and bool((d[q[:, 1] * s > min(out, face) - 0.05] < 0.45 * w.r).any()) and p.size[0] < 3.2 * w.r


def suspension(a: dict, row: dict, free: list, taken: set) -> None:
    """Fill one axle's suspension: the kind the parts look like, their roles and points."""
    cs = {s: _corner(w, s, free, taken) for s, w in row.items()}
    for s, c in cs.items():
        _roles(c)
        d = a["sides"][s]
        for role in ("knuckle", "lower_arm", "upper_arm", "arm", "tie_rod"):
            if c.got.get(role):
                d[role] = [p.key for p in c.got[role]]
    kinds = {s: _kind(c) for s, c in cs.items()}
    beam = _beam(row, free, taken) if set(row) == {"L", "R"} else None
    got = set(kinds.values())
    if beam is not None and not got & {V.WISHBONE, V.STRUT}:
        a["suspension"] = V.RIGID
        _rigid(a, row, cs, beam, free, taken)
    elif len(got) == 1:
        a["suspension"] = got.pop()
    else:                                                               # the two sides differ: the simpler of the two
        a["suspension"] = V.SIMPLE if got - {V.NONE} else V.NONE
    for s, c in cs.items():
        points(a, s, c)
        taken.update(p.i for ps in c.got.values() for p in ps)


def _roles(c: _Corner) -> None:
    r, w = c.w.r, c.w
    arms = [(p, h) for p in c.ps for h in [_arm(p, c)] if h is not None and not _slim(p, r)]
    low = [t for t in arms if t[1][0][2] < w.at[2]]
    high = [t for t in arms if t[1][0][2] >= w.at[2]]
    pick = lambda ts, what: max(ts, key=lambda t: (named(t[0], what), t[0].volume))[0] if ts else None     # noqa: E731
    lo, up = pick(low, "lower_arm"), pick(high, "upper_arm")
    if lo is None and up is not None and len(high) == 1 and up.c[2] < w.at[2] + 0.1 * r:
        lo, up = up, None                                               # one arm a little above the wheel's middle
    used = {p.i for p in (lo, up) if p is not None}
    trail = [p for p in c.ps if p.i not in used and _trailing(p, c) is not None]
    tr = max(trail, key=lambda p: (named(p, "arm"), p.volume)) if trail and lo is None else None
    if tr is not None:
        used.add(tr.i)
    slim = [p for p in c.ps if p.i not in used and _slim(p, r) and not _reaches_hub(p, c)]
    slim = [p for p in slim if p.c[2] > w.at[2] - 0.6 * r]
    hub = [p for p in c.ps if p.i not in used and p.i not in {q.i for q in slim} and _reaches_hub(p, c)]
    knuckle = max(hub, key=lambda p: (named(p, "knuckle"), p.volume)) if hub else None
    if knuckle is not None:
        used.add(knuckle.i)
    face = abs(w.at[1]) - w.w / 2
    on_hub = [p for p in c.ps if p.i not in used and p.i not in {q.i for q in slim} and p.c[1] * c.s > face - 0.12 * r and
              math.hypot(p.c[0] - w.at[0], p.c[2] - w.at[2]) < 0.9 * r and p.size.max() < 1.6 * r]
    used.update(p.i for p in on_hub)
    ties = []
    for p in c.ps:
        if p.i in used or _slim(p, r):
            continue
        _m, d, L, th = p.main()
        if abs(d[1]) > 0.8 and L > 0.4 * r and th < 0.3 * L and max(p.lo[1] * c.s, p.hi[1] * c.s) > 0.55 * face and \
                abs(p.c[0] - w.at[0]) < 1.1 * r:
            ties.append(p)
    c.got = {"lower_arm": [lo] if lo else [], "upper_arm": [up] if up else [], "arm": [tr] if tr else [],
             "knuckle": ([knuckle] if knuckle else []) + on_hub,
             "tie_rod": [max(ties, key=lambda p: (named(p, "tie_rod"), p.volume))] if ties else []}
    _dampers(c, slim)


def _trailing(p: P, c: _Corner) -> tuple | None:
    """The round hole across the vehicle a trailing arm turns about: well before or behind the wheel's axle, and the arm
    reaches the wheel."""
    r, w = c.w.r, c.w
    if p.size[0] < 0.5 * r or p.size[2] > 1.3 * p.size[0] or \
            not (p.lo[0] - 0.1 * r < w.at[0] < p.hi[0] + 0.1 * r and p.lo[2] - 0.2 * r < w.at[2] < p.hi[2] + 0.2 * r):
        return None
    hs = [h for h in _hole(p, V.Y, r, V.SKEW_TRAILING) if abs(h[0][0] - w.at[0]) > 0.5 * r]
    return max(hs, key=lambda h: abs(h[0][0] - w.at[0])) if hs else None


def _dampers(c: _Corner, slim: list) -> None:
    """The slim standing parts: those on the damper's line, split into the lower part, the upper part and the spring."""
    c.got.update(damper_low=[], damper_high=[], spring=[])
    if not slim:
        return
    lead = max(slim, key=lambda p: (named(p, "damper"), p.main()[2]))
    m, d, _L, w = lead.main()
    d = d if d[2] > 0 else -d
    line = [p for p in slim if np.linalg.norm(np.cross(p.main()[0] - m, d)) < 0.4 * max(w, p.main()[3])]

    def hollow(p):
        t = (p.pts - m) @ d
        rr = np.linalg.norm(p.pts - m - np.outer(t, d), axis=1)
        return named(p, "spring") and not named(p, "damper") or (len(line) > 1 and rr.min() > 0.55 * rr.max())
    springs = [p for p in line if hollow(p)]
    rods = [p for p in line if p not in springs]
    c.got["spring"] = springs
    c.got["spring"] += [p for p in slim if p not in line and named(p, "spring") and not named(p, "leaf")]
    if len(rods) == 1:
        c.got["damper_high"] = rods
    elif rods:
        low = min(rods, key=lambda p: float(((p.pts - m) @ d).min()))
        top = max(rods, key=lambda p: float(((p.pts - m) @ d).max()))
        for p in rods:
            nearer = abs(((p.c - low.c) @ d)) < abs(((p.c - top.c) @ d))
            c.got["damper_low" if p is low or (p is not top and nearer) else "damper_high"].append(p)
    c.line = (m, d)


def _kind(c: _Corner) -> str:
    g = c.got
    if g["lower_arm"] and g["upper_arm"]:
        return V.WISHBONE
    if g["lower_arm"] and (g["damper_high"] or g["damper_low"]) and g["knuckle"]:
        return V.STRUT
    if g["arm"]:
        return V.TRAILING
    return V.SIMPLE if g["damper_high"] or g["spring"] else V.NONE


def _beam(row: dict, free: list, taken: set):
    """The part that reaches from wheel to wheel through (nearly) the axle's line."""
    L, R = row["L"], row["R"]
    half, x, z, r = (L.at[1] - R.at[1]) / 2, (L.at[0] + R.at[0]) / 2, (L.at[2] + R.at[2]) / 2, L.r
    out = [p for p in free if p.i not in taken and p.hi[1] > 0.55 * half and p.lo[1] < -0.55 * half and
           p.size[0] < 2.4 * r and p.lo[0] < x < p.hi[0] and p.size[2] < 2.4 * r and p.lo[2] < z + 0.35 * r and
           p.hi[2] > z - 0.35 * r and p.size[1] < 2.6 * half]
    return max(out, key=lambda p: (named(p, "beam"), p.volume)) if out else None


def _rigid(a: dict, row: dict, cs: dict, beam: P, free: list, taken: set) -> None:
    """A rigid axle: the beam and what sits on it (leaf springs ride along), the track rod."""
    r = row["L"].r
    x = (row["L"].at[0] + row["R"].at[0]) / 2
    half = (row["L"].at[1] - row["R"].at[1]) / 2
    parts, leaves, rods = [beam], [], []
    for c in cs.values():
        c.got["arm"] = c.got["lower_arm"] = c.got["upper_arm"] = []     # (links of the axle: they stay with the body)
        if c.got["knuckle"] and c.got["knuckle"][0].i == beam.i:
            c.got["knuckle"] = c.got["knuckle"][1:]
    got = {p.i for c in cs.values() for r, ps in c.got.items() for p in ps if r != "tie_rod"} | {beam.i}
    for p in free:
        if p.i in got or p.i in taken:
            continue
        _m, d, L, th = p.main()
        across = p.hi[1] > 0.45 * half and p.lo[1] < -0.45 * half
        if across and abs(d[1]) > 0.95 and th < 0.2 * L and abs(p.c[0] - x) < 1.2 * r and abs(p.c[2] - row["L"].at[2]) < r:
            rods.append(p)
        elif p.lo[0] < x < p.hi[0] and abs(d[0]) > 0.9 and L > 1.2 * r and p.size[2] < 0.6 * L and p.size[1] < 0.6 * r and \
                p.lo[2] < beam.hi[2] + 0.3 * r and p.size[0] < 6 * r and (named(p, "leaf") or named(p, "spring") or
                                                                         p.hi[2] < row["L"].at[2] + 1.2 * r):
            leaves.append(p)
    for s, c in cs.items():
        for role in ("arm", "lower_arm", "upper_arm", "tie_rod"):
            a["sides"][s].pop(role, None)
        if c.got["tie_rod"]:
            c.got["tie_rod"] = []
        a["sides"][s]["knuckle"] = [p.key for p in c.got["knuckle"]]
    a["beam"] = {"parts": [p.key for p in parts]}
    if leaves:
        a["beam"]["springs"] = [p.key for p in leaves]
    taken.update(p.i for p in parts + leaves)
    if rods:
        rod = max(rods, key=lambda p: (named(p, "tie_rod"), p.volume))
        a["beam"]["track_rod"] = [rod.key]
        taken.add(rod.i)
        e = sorted(rod.ends(), key=lambda q: -q[1])
        for s, q in zip(("L", "R"), e):
            a["sides"][s]["points"]["tie_out"] = _lst(q)


def points(a: dict, side: str, c: _Corner) -> None:
    """The points of one wheel's suspension from its parts (as found, or after the user changed them)."""
    d, g, w = a["sides"][side], c.got, c.w
    pt = d.setdefault("points", {})
    knuckle = g["knuckle"][0] if g.get("knuckle") else None
    guess = []
    for role, short in (("lower_arm", "lca"), ("upper_arm", "uca")):
        if not g.get(role):
            continue
        p = g[role][0]
        h = _arm(p, c)
        if h is None:
            hs = _hole(p, V.X, w.r, 60.0)
            h = min(hs, key=lambda q: q[0][1] * c.s) if hs else None
        if h is None:
            continue
        o, v, _r = h
        t = (p.pts - o) @ v                                             # the hole's line over the arm's length
        pt[f"{short}_in_f"], pt[f"{short}_in_r"] = _lst(o + v * float(t.max())), _lst(o + v * float(t.min()))
        q, was = _outer(p, h, c, knuckle)
        pt[f"{short}_out"] = _lst(q)
        if was:
            guess.append(short)
    if g.get("arm"):
        p = g["arm"][0]
        h = _trailing(p, c)
        if h is None:
            hs = [q for q in _hole(p, V.Y, w.r, 60.0) if abs(q[0][0] - w.at[0]) > 0.3 * w.r]
            h = max(hs, key=lambda q: abs(q[0][0] - w.at[0])) if hs else None
        if h is not None:
            pt["arm_pivot"], pt["arm_axis"] = _lst(h[0]), _lst(h[1])
    if knuckle is not None:                                             # a king pin: an upright round face
        o, dd, rr = knuckle.axes()
        best = None
        for q, v, k in zip(o, dd, rr):
            v = V.unit(v)
            if abs(v[2]) > 0.93 and k < 0.35 * w.r and (best is None or k > best[2]):
                best = (q, v if v[2] > 0 else -v, float(k))
        if best is not None:
            q = best[0] + best[1] * ((w.at - best[0]) @ best[1])
            pt["kingpin"], pt["kingpin_top"] = _lst(q), _lst(q + best[1])
    rods = list(g.get("damper_low") or []) + list(g.get("damper_high") or [])
    if rods or g.get("spring"):
        low = (g.get("damper_low") or rods or g["spring"])[0]
        high = (g.get("damper_high") or rods or g["spring"])[0]
        lo, hi = min(low.ends(), key=lambda q: q[2]), max(high.ends(), key=lambda q: q[2])
        pt["spring_low"], pt["spring_top"] = _lst(lo), _lst(hi)
        if a["suspension"] == V.STRUT:
            pt["strut_top"] = _lst(hi)
            d["knuckle"] = [p.key for p in g["knuckle"]] + [p.key for p in g.get("damper_low") or []]
        else:
            on = {r: g[r][0] for r in ("lower_arm", "upper_arm", "arm", "knuckle") if g.get(r)}
            if on:
                d["damper_on"] = min(on, key=lambda r: _apart(lo, on[r]))
    for role in ("damper_low", "damper_high", "spring"):
        if g.get(role) and not (role == "damper_low" and a["suspension"] == V.STRUT):
            d[role] = [p.key for p in g[role]]
    if g.get("tie_rod"):
        e = sorted(g["tie_rod"][0].ends(), key=lambda q: q[1] * c.s)
        pt["tie_in"], pt["tie_out"] = _lst(e[0]), _lst(e[1])
    if guess:
        d["guess"] = guess
    else:
        d.pop("guess", None)


def _apart(q, p: P) -> float:
    return float(np.linalg.norm(np.maximum(0.0, np.maximum(p.lo - q, q - p.hi)))) + 1e-3 * p.volume


def _rack(spec: dict, free: list, taken: set) -> list:
    """The steering rack: a slim part across the middle whose ends lie at the tie rods' inner ends."""
    for i in V.steered(spec):
        a = spec["axles"][i]
        ins = [np.asarray(a["sides"][s]["points"]["tie_in"]) for s in V.sides_of(a) if "tie_in" in a["sides"][s]["points"]]
        if not ins or a["suspension"] == V.RIGID:
            continue
        for p in free:
            _m, d, L, th = p.main()
            if p.i not in taken and abs(d[1]) > 0.95 and th < 0.4 * L and \
                    all(_in_box(q, p, 0.03) for q in ins):
                return [p.key]
    return []


def use_parts(found: Found, spec: dict, i: int, side: str, role: str, keys: list) -> None:
    """The user's own choice: ``keys`` are this role's parts at one wheel; its points are worked out again. A part taken
    from another role leaves that one. ``role`` "beam" / "track_rod": the axle's; "steering_wheel" / "rack": the
    vehicle's (``i``, ``side`` unused)."""
    by = {p.key: p for p in found.ps}
    ps = [by[k] for k in keys if k in by]
    for lst in V.part_lists(spec):
        if any(k in keys for k in lst):
            lst[:] = [k for k in lst if k not in keys]
    if role == "steering_wheel":
        sw = steering_wheel(found.ps, ps)
        if sw:
            sw["ratio"] = (spec.get("steering_wheel") or {}).get("ratio") or V.RATIO
            spec["steering_wheel"] = sw
        else:
            spec.pop("steering_wheel", None)
        return
    if role == "rack":
        spec["rack"] = {"parts": [p.key for p in ps]}
        return
    a = spec["axles"][i]
    if role in ("beam", "track_rod"):
        a.setdefault("beam", {})["parts" if role == "beam" else "track_rod"] = [p.key for p in ps]
        if role == "track_rod" and ps:
            for s, q in zip(("L", "R"), sorted(ps[0].ends(), key=lambda q: -q[1])):
                if s in a["sides"]:
                    a["sides"][s]["points"]["tie_out"] = _lst(q)
        return
    d = a["sides"][side]
    d[role] = [p.key for p in ps]
    read_points(found, spec, i, side)


def read_points(found: Found, spec: dict, i: int, side: str) -> None:
    """Work one wheel's points out again from the parts its spec names now."""
    by = {p.key: p for p in found.ps}
    a = spec["axles"][i]
    d = a["sides"][side]
    keep = {k: v for k, v in d.get("points", {}).items() if a["suspension"] == V.RIGID and k == "tie_out"}
    d["points"] = keep
    wd = d["wheel"]
    w = Wheel([], np.asarray(wd["at"], float), float(wd["r"]), float(wd.get("w") or 0.2))
    c = _Corner(w, V.SIDES[side], [])
    c.got = {r: [by[k] for k in d.get(r) or [] if k in by] for r in ("knuckle", "lower_arm", "upper_arm", "arm",
                                                                      "damper_low", "damper_high", "spring", "tie_rod")}
    points(a, side, c)


def measure_wheel(found: Found, d: dict) -> None:
    """A wheel's middle, radius and width from its parts as they stand now (after a model update)."""
    ps = [p for p in found.ps if p.key in set(d["parts"])]
    if not ps:
        return
    big = [p for p in ps if round_about_y(p) > 0.9 * float(d["r"])] or ps
    lo, hi = np.min([p.lo for p in big], 0), np.max([p.hi for p in big], 0)
    w = Wheel([], (lo + hi) / 2, max(hi[0] - lo[0], hi[2] - lo[2]) / 2, float(hi[1] - lo[1]))
    _exact(w, ps)
    d.update(at=_lst(w.at), r=round(float(w.r), 6), w=round(w.w, 6), axis=_lst(w.axis))


def use_wheel(found: Found, keys: list) -> str:
    """The clicked parts are one wheel: added to the list (ticked), in place of any wheel that holds one of them.
    Returns '' or why not."""
    ps = [p for p in found.ps if p.key in set(keys)]
    if not ps:
        return "Click a wheel's parts in the 3D view first"
    lo, hi = np.min([p.lo for p in ps], 0), np.max([p.hi for p in ps], 0)
    size = hi - lo
    if abs(size[0] - size[2]) > 0.1 * max(size[0], size[2]) or min(size[0], size[2]) < 0.02:
        return "The clicked parts are not round together, seen from the side: click only the wheel's own parts"
    at = (lo + hi) / 2
    tyre = max(ps, key=lambda p: max(p.size[0], p.size[2]))
    r = max(size[0], size[2]) / 2
    idx = {p.i for p in ps}
    if len(ps) == 1:
        idx |= set(_with_wheel(found.ps, [tyre], r, float(lo[1]), float(hi[1]), at, {}))
    others = [w.r and w.at[2] - w.r for w in found.wheels if w.on]
    gap = float(at[2] - r - (min(others) if others else at[2] - r))
    found.wheels[:] = [w for w in found.wheels if not idx & set(w.parts)]
    w = Wheel(sorted(idx), at, float(r), float(size[1]), gap)
    _exact(w, ps)
    found.wheels.append(w)
    found.wheels.sort(key=_order)
    return ""
