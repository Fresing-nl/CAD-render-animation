"""How a joint follows others: by a curve through points, two leaders at once, stopping at its limits (task 0857b).
No Blender.

Three layers, each usable alone:

* **Points and ready shapes.** A curve is a list of points (leader's value, follower's value) in what the user reads
  (degrees / mm). ``shape`` gives the points of a cam with a dwell, a Geneva step, a valve lift or a sine; ``problems``
  says in words what is wrong with a list; ``smooth`` turns the points into an ``Fn``. Between two points the curve is
  a cubic with Steffen's slopes: it goes through every point, never beyond the two points it lies between (no
  overshoot), a rest stays a rest, two points give a straight line. Before the first and after the last point the
  follower stays where it is – or, repeating, the curve starts again every turn.

* **``Fn``** – a function of one number as straight pieces (``xs`` rising, ``ys``), straight on beyond its ends, or
  repeating: then ``xs`` spans one round and every round starts where the last one ended (``rise``; 0 for a cam, 90°
  for a Geneva wheel). It is what a Blender driver curve with straight keys and a Cycles modifier draws, so what is
  worked out here and what Blender plays is the same sum. ``through`` puts one behind another, ``plus`` adds two.

* **``Value``** – a follower's value from the joints that move by themselves (its *tops*), through its whole chain of
  leaders: numbers x tops + a constant + curves of such sums. ``channels`` writes it as at most two parts, each one a
  curve of a plain sum: the two driver channels a joint's arrow has (its rotation or location, and its delta).
  What does not fit raises ``TooMuch`` with a sentence.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

TURN = 2.0 * math.pi
TOL = 0.001                 # degrees / mm: how far the straight pieces may lie beside the smooth curve
TOL_SHARE = 2e-5            # … or this share of the curve's height, when that is more (200 mm: 0.004)
MOST_PIECES = 256           # between two points at most (a 1 m rise: 0.012 mm beside)
MOST_KEYS = 20000           # a curve longer than this is refused
MOST_ROUNDS = 360           # rounds unrolled to fit two repeats together
MOST_POINTS = 400
NARROW = 0.001              # degrees / mm: no piece shorter than this is cut from a snap (Blender's keys are 32-bit)
BIGGEST = 1e7               # degrees / mm: a point further out than this is a slip of the hand
CLOSE = 1e-4                # degrees / mm: two points nearer than this are one place


class TooMuch(Exception):
    """This cannot be worked out as Blender's own curves; the text says it to the user."""


# ---------------------------------------------------------------------------------------------------------------------
# a function of one number
# ---------------------------------------------------------------------------------------------------------------------

class Fn:
    """Straight pieces through (xs, ys), straight on beyond the ends; ``repeat``: again and again, each round from
    where the last one ended."""
    __slots__ = ("xs", "ys", "repeat")

    def __init__(self, xs, ys, repeat: bool = False):
        self.xs, self.ys = np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)
        self.repeat = bool(repeat)
        if repeat and abs(self.rise) <= 1e-9 * max(float(np.ptp(self.ys)), 1e-12):
            self.ys = self.ys.copy()
            self.ys[-1] = self.ys[0]                    # (rounding: a cam that comes back does not creep)

    @property
    def span(self) -> float:
        return float(self.xs[-1] - self.xs[0])

    @property
    def rise(self) -> float:
        """What one round adds."""
        return float(self.ys[-1] - self.ys[0])

    def __call__(self, x):
        xv = np.asarray(x, dtype=float)
        if self.repeat:
            n = np.floor((xv - self.xs[0]) / self.span)
            out = np.interp(xv - n * self.span, self.xs, self.ys) + n * self.rise
        else:
            out = np.interp(xv, self.xs, self.ys)
            lo, hi = self.slopes()
            out = np.where(xv < self.xs[0], self.ys[0] + (xv - self.xs[0]) * lo, out)
            out = np.where(xv > self.xs[-1], self.ys[-1] + (xv - self.xs[-1]) * hi, out)
        return float(out) if np.ndim(out) == 0 else out

    def slopes(self) -> tuple:
        """(before the first key, after the last)."""
        x, y = self.xs, self.ys
        return float((y[1] - y[0]) / (x[1] - x[0])), float((y[-1] - y[-2]) / (x[-1] - x[-2]))

    # ---- made from others ----

    def then(self, k: float, c: float = 0.0) -> "Fn":
        """k x this + c."""
        return Fn(self.xs, k * self.ys + c, self.repeat)

    def of(self, k: float, c: float = 0.0) -> "Fn":
        """x -> this(k x + c), k not 0."""
        xs = (self.xs - c) / k
        return Fn(xs, self.ys, self.repeat) if k > 0 else Fn(xs[::-1], self.ys[::-1], self.repeat)

    def sloped(self, k: float) -> "Fn":
        """This + k x."""
        return Fn(self.xs, self.ys + k * self.xs, self.repeat)

    def rounds(self, first: int, n: int) -> tuple:
        """The keys of ``n`` rounds from round ``first`` on (repeating only)."""
        _enough(n * (len(self.xs) - 1))
        i = np.arange(first, first + n)[:, None]
        xs = (self.xs[None, :-1] + i * self.span).reshape(-1)
        ys = (self.ys[None, :-1] + i * self.rise).reshape(-1)
        end = first + n - 1
        return np.append(xs, self.xs[-1] + end * self.span), np.append(ys, self.ys[-1] + end * self.rise)

    def begun(self, share: float) -> "Fn":
        """The same repeating curve, its round begun ``share`` (0 … 1) of a round later."""
        a = float(self.xs[0]) + share * self.span
        xs, ys = self.rounds(0, 2)
        on = (xs > a) & (xs < a + self.span)
        y = float(np.interp(a, xs, ys))
        return Fn(np.concatenate([[a], xs[on], [a + self.span]]), np.concatenate([[y], ys[on], [y + self.rise]]), True)

    def range_over(self, lo: float, hi: float) -> tuple:
        """(lowest, highest) value while x goes from ``lo`` to ``hi``."""
        lo, hi = min(lo, hi), max(lo, hi)
        if self.repeat and hi - lo > 2.0 * self.span and self.rise == 0.0:
            return float(self.ys.min()), float(self.ys.max())
        at = [lo, hi]
        if self.repeat:
            a = math.floor((lo - self.xs[0]) / self.span)
            b = math.floor((hi - self.xs[0]) / self.span)
            for n in {a, a + 1, b - 1, b}:              # (the highest of a rising repeat lies in its last rounds)
                at += list(self.xs + n * self.span)
        else:
            at += list(self.xs)
        ys = self(np.array([x for x in at if lo <= x <= hi]))
        return float(np.min(ys)), float(np.max(ys))


def held(lo: float, hi: float) -> Fn:
    """Stays between ``lo`` and ``hi``."""
    lo, hi = min(lo, hi), max(lo, hi)
    if hi - lo < 1e-9:
        return Fn([lo - 1.0, lo + 1.0], [lo, lo])
    s = max(hi - lo, 1e-3)
    return Fn([lo - s, lo, hi, hi + s], [lo, lo, hi, hi])


def _enough(n) -> None:
    if n > MOST_KEYS:
        raise TooMuch("Together these curves get too long to work out: let the joint follow by a plain ratio, or "
                      "without 'Repeats each turn'")


def _tidy(xs, ys):
    """Rising keys, those on a straight line between their neighbours left out."""
    xs, ys = np.asarray(xs, dtype=float), np.asarray(ys, dtype=float)
    order = np.argsort(xs, kind="stable")
    xs, ys = xs[order], ys[order]
    keep = np.append(True, np.diff(xs) > 1e-12 * max(1.0, float(np.abs(xs).max())))
    xs, ys = xs[keep], ys[keep]
    if len(xs) > 2:
        s = np.diff(ys) / np.diff(xs)
        off = np.abs(np.diff(s)) * np.minimum(np.diff(xs)[:-1], np.diff(xs)[1:])
        keep = np.concatenate([[True], off > 1e-12 * max(1e-3, float(np.ptp(ys))), [True]])
        xs, ys = xs[keep], ys[keep]
    return xs, ys


def _knots_between(g: Fn, lo: float, hi: float) -> np.ndarray:
    """The x of ``g``'s keys in [lo, hi]."""
    if not g.repeat:
        return g.xs[(g.xs >= lo) & (g.xs <= hi)]
    a = math.floor((lo - g.xs[0]) / g.span)
    b = math.floor((hi - g.xs[0]) / g.span)
    _enough((b - a + 1) * len(g.xs))
    xs, _ys = g.rounds(a, b - a + 1)
    return xs[(xs >= lo) & (xs <= hi)]


def _cuts(xs, ys, g: Fn) -> np.ndarray:
    """Where the line through (xs, ys) crosses a key of ``g``: its x there."""
    knots = _knots_between(g, float(ys.min()), float(ys.max()))
    if not len(knots):
        return np.zeros(0)
    lo, hi = np.minimum(ys[:-1], ys[1:]), np.maximum(ys[:-1], ys[1:])
    i0, i1 = np.searchsorted(knots, lo, "right"), np.searchsorted(knots, hi, "left")
    n = np.maximum(i1 - i0, 0)
    _enough(int(n.sum()) + len(xs))
    seg = np.repeat(np.arange(len(n)), n)
    if not len(seg):
        return np.zeros(0)
    k = np.arange(len(seg)) - np.repeat(np.cumsum(n) - n, n) + i0[seg]
    return xs[seg] + (knots[k] - ys[seg]) * (xs[seg + 1] - xs[seg]) / (ys[seg + 1] - ys[seg])


def through(f: Fn, g: Fn) -> Fn:
    """x -> g(f(x))."""
    if f.repeat:
        if f.rise == 0.0:
            xs = np.concatenate([f.xs, _cuts(f.xs, f.ys, g)])
            xs = np.unique(np.clip(xs, f.xs[0], f.xs[-1]))
            ys = g(np.interp(xs, f.xs, f.ys))
            return Fn(*_tidy_round(xs, ys), True)
        if g.repeat:                                    # both go on for ever: rounds that fit together
            share = abs(f.rise) / g.span
            for n in range(1, MOST_ROUNDS + 1):
                if round(n * share) >= 1 and abs(n * share - round(n * share)) < 2e-7 * n:
                    break
            else:
                raise TooMuch("The two curves repeat at lengths that never fit together: change the ratio between "
                              "them, or take 'Repeats each turn' off one of them")
            fx, fy = f.rounds(0, n)
            xs = np.unique(np.concatenate([fx, _cuts(fx, fy, g)]))
            return Fn(*_tidy_round(xs, g(np.interp(xs, fx, fy))), True)
        if any(abs(s) > 1e-12 for s in g.slopes()):
            raise TooMuch("A joint that follows by a curve that goes on every turn cannot lead another joint's table")
        # beyond these rounds g stands still (a round may swing far past the one after it: by its lowest and highest)
        at = [(x - y) / f.rise for x in (g.xs[0], g.xs[-1]) for y in (float(f.ys.min()), float(f.ys.max()))]
        a, b = math.floor(min(at)) - 2, math.ceil(max(at)) + 2
        fx, fy = f.rounds(a, b - a)
        xs = np.unique(np.concatenate([fx, _cuts(fx, fy, g)]))
        return _ended(xs, g(np.interp(xs, fx, fy)))
    lo, hi = f.slopes()                                 # f goes straight on: far enough to meet every key of g
    far = [f.xs[0], f.xs[-1]]
    if g.repeat:
        if abs(lo) > 1e-12 or abs(hi) > 1e-12:
            raise TooMuch("A joint moved by a table cannot lead a curve that repeats each turn")
        far = [f.xs[0] - 1.0, f.xs[-1] + 1.0]
    else:
        for side, s in ((0, lo), (1, hi)):
            x0, y0 = (f.xs[0], f.ys[0]) if side == 0 else (f.xs[-1], f.ys[-1])
            reach = 0.0
            if abs(s) > 1e-12:
                w = (np.array([g.xs[0], g.xs[-1]]) - y0) / s
                reach = max(0.0, float((-w if side == 0 else w).max()))
            step = max(1.0, 0.1 * reach, 0.1 * f.span)
            far[side] = x0 - reach - step if side == 0 else x0 + reach + step
    fx = np.unique(np.concatenate([f.xs, far]))
    fy = f(fx)
    xs = np.unique(np.concatenate([fx, _cuts(fx, fy, g)]))
    return Fn(*_tidy(xs, g(f(xs))))


def _tidy_round(xs, ys):
    """One round's keys: its first and last always stay."""
    a, b = xs[0], xs[-1]
    x, y = _tidy(xs, ys)
    if x[-1] != b:
        x, y = np.append(x, b), np.append(y, ys[-1])
    if x[0] != a:
        x, y = np.append(a, x), np.append(ys[0], y)
    return x, y


def _ended(xs, ys) -> Fn:
    """Stays at its first and last value beyond the ends."""
    s = max(1.0, 0.1 * float(xs[-1] - xs[0]))
    return Fn(*_tidy(np.concatenate([[xs[0] - s], xs, [xs[-1] + s]]), np.concatenate([[ys[0]], ys, [ys[-1]]])))


def plus(f: Fn, g: Fn) -> Fn | None:
    """x -> f(x) + g(x); None when the two do not fit in one (then they stay two)."""
    if f.repeat != g.repeat:
        return None
    if f.repeat:
        share = f.span / g.span
        for n in range(1, 25):                          # n rounds of f = m rounds of g
            m = round(n * share)
            if m >= 1 and abs(n * share - m) < 1e-9 * n:
                break
        else:
            return None
        if n * len(f.xs) + m * len(g.xs) > MOST_KEYS // 4:
            return None
        a = f.xs[0]
        fx, _y = f.rounds(0, n)
        i0 = math.floor((a - g.xs[0]) / g.span)
        gx, _y = g.rounds(i0, m + 1)
        xs = np.unique(np.concatenate([fx, gx[(gx > a) & (gx < fx[-1])]]))
        ys = f(xs) + g(xs)
        ys[-1] = ys[0] + n * f.rise + m * g.rise
        return Fn(*_tidy_round(xs, ys), True)
    xs = np.unique(np.concatenate([f.xs, g.xs]))
    s = max(1.0, 0.1 * float(xs[-1] - xs[0]))
    xs = np.concatenate([[xs[0] - s], xs, [xs[-1] + s]])
    return Fn(*_tidy(xs, f(xs) + g(xs)))


# ---------------------------------------------------------------------------------------------------------------------
# points, smooth between them
# ---------------------------------------------------------------------------------------------------------------------

def tidy_points(points) -> list:
    """The points in the leader's order."""
    return sorted(((float(x), float(y)) for x, y in points), key=lambda p: p[0])


def used_points(points, repeat: bool = False, turn: float = 360.0) -> list:
    """The points that count, in order: of two at one place the first, and none more than a turn after the first
    (``problems`` says which are left out). None at all: one at 0."""
    out = []
    for x, y in tidy_points(points):
        if out and x - out[-1][0] < CLOSE or repeat and out and x - out[0][0] > turn + CLOSE:
            continue
        out.append((x, y))
    return out or [(0.0, 0.0)]


def problems(points, repeat: bool = False, turn: float = 360.0, unit: str = "°") -> str:
    """'' or what is wrong with these points, in words (the curve is drawn all the same, from ``used_points``)."""
    pts = tidy_points(points)
    if len(pts) < 2:
        return "A curve needs two points or more"
    for (a, _), (b, _) in zip(pts, pts[1:]):
        if b - a < CLOSE:
            return f"Two points at {_num(a)}{unit}: only the first counts. Move or remove one"
    if repeat and pts[-1][0] - pts[0][0] > turn + CLOSE:
        return (f"The points go from {_num(pts[0][0])}{unit} to {_num(pts[-1][0])}{unit}, more than one turn: those "
                "after the first turn do not count")
    return ""


def _num(v: float) -> str:
    return f"{v:.3f}".rstrip("0").rstrip(".") if abs(v) >= 5e-4 else "0"


def slopes(xs, ys, closed: bool = False) -> np.ndarray:
    """Steffen's slopes (Astron. Astrophys. 239, 1990): through every point, never beyond two neighbours. ``closed``:
    the last point is the first one a round later."""
    h, s = np.diff(xs), np.diff(ys) / np.diff(xs)
    if len(xs) == 2 and not closed:
        return np.array([s[0], s[0]])
    if closed:
        h, s = np.concatenate([[h[-1]], h, [h[0]]]), np.concatenate([[s[-1]], s, [s[0]]])
    p = (s[:-1] * h[1:] + s[1:] * h[:-1]) / (h[:-1] + h[1:])
    mid = (np.sign(s[:-1]) + np.sign(s[1:])) * np.minimum(np.minimum(np.abs(s[:-1]), np.abs(s[1:])), 0.5 * np.abs(p))
    if closed:
        return mid

    def end(s0, s1, h0, h1):
        q = s0 * (1.0 + h0 / (h0 + h1)) - s1 * h0 / (h0 + h1)
        if q * s0 <= 0.0:
            return 0.0
        return 2.0 * s0 if abs(q) > 2.0 * abs(s0) else q
    return np.concatenate([[end(s[0], s[1], h[0], h[1])], mid, [end(s[-1], s[-2], h[-1], h[-2])]])


def whole_round(points, repeat: bool, turn: float) -> list:
    """The points that count, two at least; repeating and not a whole turn long: closed with the first point a turn
    later."""
    pts = used_points(points, repeat, turn)
    if repeat and turn - (pts[-1][0] - pts[0][0]) > CLOSE:
        pts.append((pts[0][0] + turn, pts[0][1]))
    elif repeat:
        pts[-1] = (pts[0][0] + turn, pts[-1][1])
    elif len(pts) == 1:
        pts.append((pts[0][0] + 1.0, pts[0][1]))
    return pts


def exact(points, x, repeat: bool = False, turn: float = 360.0):
    """The smooth curve itself at ``x`` (what ``smooth`` draws in straight pieces)."""
    pts = np.array(whole_round(points, repeat, turn))
    xs, ys = pts[:, 0], pts[:, 1]
    m = slopes(xs, ys, repeat)
    x = np.asarray(x, dtype=float)
    n = np.floor((x - xs[0]) / turn) if repeat else 0.0
    u = np.clip(x - n * turn, xs[0], xs[-1])
    i = np.clip(np.searchsorted(xs, u, "right") - 1, 0, len(xs) - 2)
    return _cubic((u - xs[i]) / (xs[i + 1] - xs[i]), xs[i + 1] - xs[i], ys[i], ys[i + 1], m[i], m[i + 1]) \
        + n * (ys[-1] - ys[0])


def _cubic(t, h, y0, y1, m0, m1):
    d = y1 - y0
    return y0 + t * (h * m0 + t * ((3.0 * d - h * (2.0 * m0 + m1)) + t * (h * (m0 + m1) - 2.0 * d)))


def smooth(points, repeat: bool = False, turn: float = 360.0, tol: float = 0.0) -> Fn:
    """The points as an ``Fn`` in the same units, at most ``tol`` beside the smooth curve (0: ``TOL``)."""
    pts = np.array(whole_round(points, repeat, turn))
    xs, ys = pts[:, 0], pts[:, 1]
    tol = tol or max(TOL, TOL_SHARE * float(np.ptp(ys)))
    m = slopes(xs, ys, repeat)
    h, d = np.diff(xs), np.diff(ys)
    bend = np.maximum(np.abs(6.0 * d / h - 4.0 * m[:-1] - 2.0 * m[1:]), np.abs(-6.0 * d / h + 2.0 * m[:-1] + 4.0 * m[1:]))
    n = np.clip(np.ceil(np.sqrt(bend * h / (8.0 * tol)) - 1e-6), 1, MOST_PIECES).astype(int)
    n = np.maximum(np.minimum(n, np.floor(h / NARROW).astype(int)), 1)
    out_x, out_y = [], []
    for i in range(len(h)):
        t = np.arange(n[i]) / n[i]
        out_x.append(xs[i] + t * h[i])
        out_y.append(_cubic(t, h[i], ys[i], ys[i + 1], m[i], m[i + 1]))
    x, y = np.append(np.concatenate(out_x), xs[-1]), np.append(np.concatenate(out_y), ys[-1])
    _enough(len(x))
    return Fn(*_tidy_round(x, y), True) if repeat else _ended(x, y)


# ---- ready shapes ----

SHAPES = (
    ("CAM", "Cam with a rest", "Up, rests at the top, down again, rests at the bottom: a disc cam"),
    ("GENEVA", "Geneva step", "Stands still, then turns one slot on: a pin wheel that drives a slotted wheel"),
    ("VALVE", "Valve lift", "Shut for most of the turn, then opens and closes in one smooth bump"),
    ("SINE", "Sine", "Up and down evenly, without a rest: an eccentric, a shaker"),
)


def shape(kind: str, size: float = 20.0, start: float = 0.0, moving: float = 90.0, rest: float = 90.0,
          slots: int = 4) -> list:
    """The points of a ready shape over one turn (degrees of the leader, mm or degrees of the follower). ``start`` =
    the leader's angle where it begins to move; ``moving`` = how long the way up (and the way down) takes; ``rest`` =
    the rest at the top (a cam). A Geneva step needs only ``slots`` (its size is a slot: 360 / slots, turned round by a
    negative ``size``)."""
    s = float(start)
    if kind == "GENEVA":
        n = max(3, int(slots))
        half = 90.0 - 180.0 / n                         # the pin is in the slot this far before and after the middle
        lam = math.sin(math.pi / n)
        step = math.copysign(360.0 / n, size or 1.0)
        pts = []
        for a in np.linspace(-half, half, 2 * max(20 if n == 3 else 12, math.ceil(half / 3.0)) + 1):
            r = math.radians(a)
            turned = math.degrees(math.atan2(lam * math.sin(r), 1.0 - lam * math.cos(r)))
            pts.append((s + half + float(a), step * (0.5 + turned * n / 360.0)))
        pts[0], pts[-1] = (s, 0.0), (s + 2.0 * half, step)
        return pts + [(s + 360.0, step)]
    if kind == "SINE":
        return [(s + a, float(size) * 0.5 * (1.0 - math.cos(math.radians(a)))) for a in range(0, 361, 15)]
    up = min(max(float(moving), 1.0), 179.5)
    if kind == "VALVE":
        return [(s, 0.0), (s + up, float(size)), (s + 2.0 * up, 0.0), (s + 360.0, 0.0)]
    top = min(max(float(rest), 0.0), 359.0 - 2.0 * up)
    pts = [(s, 0.0), (s + up, float(size))]
    if top > 0.01:
        pts.append((s + up + top, float(size)))
    return pts + [(s + 2.0 * up + max(top, 0.0), 0.0), (s + 360.0, 0.0)]


# ---------------------------------------------------------------------------------------------------------------------
# a follower's value from the joints that move by themselves
# ---------------------------------------------------------------------------------------------------------------------

@dataclass
class Part:
    """``fn``(the sum of k x top + c); ``fn`` None: the sum itself."""
    ks: dict                                            # top's name -> number
    c: float
    fn: Fn | None = None

    def __call__(self, values: dict):
        x = self.c + sum(k * np.asarray(values[n], dtype=float) for n, k in self.ks.items())
        return x if self.fn is None else self.fn(x)


class Value:
    """numbers x tops + ``c`` + curves of such sums."""
    __slots__ = ("ks", "c", "curves")

    def __init__(self, ks: dict | None = None, c: float = 0.0, curves: tuple = ()):
        self.ks = {n: float(k) for n, k in (ks or {}).items() if k != 0.0}
        self.c = float(c)
        self.curves = tuple(curves)                     # (((top, k), …) with the first k 1, Fn) in the tops' order

    def tops(self) -> list:
        out = dict.fromkeys(self.ks)
        for inner, _f in self.curves:
            out.update(dict.fromkeys(n for n, _k in inner))
        return list(out)

    def __call__(self, values: dict):
        x = self.c + sum(k * np.asarray(values[n], dtype=float) for n, k in self.ks.items())
        for inner, f in self.curves:
            x = x + f(sum(k * np.asarray(values[n], dtype=float) for n, k in inner))
        return float(x) if np.ndim(x) == 0 else x

    def scaled(self, k: float, c: float = 0.0) -> "Value":
        if k == 0.0:
            return Value({}, c)
        return Value({n: k * v for n, v in self.ks.items()}, k * self.c + c,
                     tuple((i, f.then(k)) for i, f in self.curves))

    def plus(self, other: "Value") -> "Value":
        ks = dict(self.ks)
        for n, k in other.ks.items():
            ks[n] = ks.get(n, 0.0) + k
            if abs(ks[n]) < 1e-12 * max(abs(k), 1e-300):
                del ks[n]
        curves = list(self.curves)
        for inner, g in other.curves:
            for i, (mine, f) in enumerate(curves):
                if _same(mine, inner):
                    both = plus(f, g)
                    if both is not None:
                        curves[i] = (mine, both)
                        break
            else:
                curves.append((inner, g))
        return Value(ks, self.c + other.c, tuple(curves))

    def through(self, g: Fn) -> "Value":
        """``g`` of this value."""
        if not self.curves:
            if not self.ks:
                return Value({}, g(self.c))
            names = sorted(self.ks)
            k = self.ks[names[0]]
            return Value({}, 0.0, ((tuple((n, self.ks[n] / k) for n in names), g.of(k, self.c)),))
        if len(self.curves) == 1:
            inner, f = self.curves[0]
            k = self._along(inner)
            if k is not None:
                f = (f if k == 0.0 else f.sloped(k)).then(1.0, self.c)
                return Value({}, 0.0, ((inner, through(f, g)),))
        raise TooMuch("That is too much at once: a curve and a second leader together cannot also drive a curve, or "
                      "stop at limits. Give one of the two to a joint of its own")

    def _along(self, inner):
        """k when this value's plain sum is k x the sum ``inner`` (0: it has none), else None."""
        if not self.ks:
            return 0.0
        k = self.ks.get(inner[0][0], 0.0)
        return k if k and _same(tuple(sorted((n, v / k) for n, v in self.ks.items())), inner) else None

    def channels(self) -> list:
        """One or two ``Part``s that add up to this value, as Blender draws them best: a repeat that goes on (a Geneva
        wheel) is a curve that comes back + an even slope. ``TooMuch`` when it takes more than two."""
        if len(self.curves) != 1 or not self.curves[0][1].repeat:
            return self.merged()
        inner, f = self.curves[0]
        k = f.rise / f.span
        ks = dict(self.ks)
        for n, v in inner:
            ks[n] = ks.get(n, 0.0) + k * v
        ks = {n: v for n, v in ks.items() if abs(v) > 1e-12 * max(abs(k), abs(self.ks.get(n, 0.0)), 1e-300)}
        if not ks:
            return [Part(dict(inner), 0.0, f.sloped(-k).then(1.0, self.c))]
        return [Part(dict(inner), 0.0, f.sloped(-k)), Part(ks, self.c)]

    def merged(self) -> list:
        """One or two ``Part``s that add up to this value; ``TooMuch`` when it takes more."""
        if not self.curves:
            return [Part(dict(self.ks), self.c)]
        curves, ks, c = list(self.curves), dict(self.ks), self.c
        if ks:
            for i, (inner, f) in enumerate(curves):
                k = self._along(inner)
                if k:
                    curves[i], ks = (inner, f.sloped(k)), {}
                    break
        if not ks:
            curves[0] = (curves[0][0], curves[0][1].then(1.0, c))
        out = [Part(dict(inner), 0.0, f) for inner, f in curves] + ([Part(ks, c)] if ks else [])
        if len(out) > 2:
            raise TooMuch("That is too much at once: this joint would add up more than two curves. Let one of its "
                          "leaders follow by a plain ratio")
        return out


def _same(a, b) -> bool:
    return len(a) == len(b) and all(n == m and abs(k - v) <= 1e-9 * max(abs(k), abs(v))
                                    for (n, k), (m, v) in zip(a, b))
