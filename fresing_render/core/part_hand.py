"""A library part in the hand (task 0859b): what is typed while it hangs on the mouse, how a drawn line catches, how a clicked
round face becomes a seat, the lines of its drawing. No Blender, tested in ``tests/test_parts_app.py``."""
from __future__ import annotations

import json
import math

import numpy as np

from .parts import Typed, num, numbers, shapes

CATCH_DEG = 8.0                           # a line nearer than this to an axis runs along it
ROUND = 0.01                              # m: a drawn length in steps of 10 mm
MANY = 40                                 # points of a line at most (a pipe line reads no more)
STARTERS = ("beam", "bolt", "pipe", "wheel", "gears")        # the panel's strip before anything was used


# ---- typing ------------------------------------------------------------------------------------------------------------

def key(typed: str, char: str, lines: bool, examples=()) -> str:
    """What a typed character does: "turn" (R), "line" (L, for a kind that is drawn as a line), "text", "" (nothing). R and L
    are commands only as long as nothing is typed. Keep a possible first letter of an example until the hand
    knows whether it stands alone ("RHS", "L 100", "right")."""
    if not char or not char.isprintable():
        return ""
    if not typed:
        if char in "rRlL" and any(word.lower().startswith(char.lower()) for word in examples):
            return "text"
        if char in "rR":
            return "turn"
        if lines and char in "lL":
            return "line"
        if char.isspace():
            return ""
    return "text"


def only_length(text: str):
    """The length in mm when a text is one bare number ("2400", "2,5 m"), else None."""
    ns = numbers(text)
    t = text.strip().lower()
    if len(ns) != 1 or ns[0].mm <= 0 or not t or not (t[0].isdigit() or t[0] in ".,"):
        return None
    rest = t.lstrip("0123456789., ").strip()
    return ns[0].mm if rest in ("", ns[0].unit) else None


def read(kind, text: str, s: dict, **options) -> Typed:
    """``kind.read`` that never throws: a user types anything."""
    try:
        return kind.read(text, s, **options)
    except Exception:  # noqa: BLE001 - a kind's slip on odd text is no reason to lose the part in the hand
        return Typed(s, kind.hint())


def changed(kind, was: dict, now: dict) -> list:
    """The settings that differ, as they are called: ["Size 210"]."""
    out = []
    for f in kind.fields:
        if f.lo is not None and abs(float(was[f.key]) - float(now[f.key])) > 1e-6:
            out.append(kind.called(f.key, now[f.key], now))
    return out


def anyway(kind, s: dict, wanted: dict | None) -> str:
    """The words of the button: "Make it M13 anyway"."""
    names = changed(kind, s, wanted) if wanted else []
    return f"Make it {names[0]} anyway" if names else "Make it anyway"


# ---- a line drawn --------------------------------------------------------------------------------------------------------

def takes_three(kind, s: dict) -> bool:
    """Whether a line of three points gives another part than one of two (a pipe with its bend)."""
    try:
        A, B, C = (0, 0, 0), (3000, 0, 0), (3000, 3000, 0)
        three = kind.drawn(s, [A, B, C])[0].s
        return all(kind.drawn(s, two)[0].s != three for two in ([A, B], [A, C]))     # (a cylinder reads the first and the last)
    except Exception:  # noqa: BLE001
        return False


def most_points(kind, s: dict) -> int:
    """How many points a line of this kind takes: 2, 3 (a pipe with its bend) or ``MANY`` (a pipe line, a handrail, a fence)."""
    if not takes_three(kind, s):
        return 2
    P = [(0, 0, 0), (3000, 0, 0), (3000, 3000, 0), (6000, 3000, 0)]
    try:
        return MANY if kind.drawn(s, P)[0].s != kind.drawn(s, P[:3])[0].s else 3
    except Exception:  # noqa: BLE001
        return 3


def along_axis(a, o, d, axes, limit: float = CATCH_DEG):
    """The point on one of the lines ``axes`` through ``a`` that the mouse's ray (``o``, ``d``) points at, when the ray passes
    it within ``limit`` degrees as seen from ``a``; None = it points at none of them. Metres."""
    a, o, d = (np.asarray(x, float) for x in (a, o, d))
    d = d / np.linalg.norm(d)
    best = None
    for u in axes:
        u = np.asarray(u, float) / np.linalg.norm(u)
        w, b = a - o, float(u @ d)
        n = 1.0 - b * b
        if n < 0.03:                                                    # looked at along the axis
            continue
        t = (b * float(w @ d) - float(w @ u)) / n                       # on the line, nearest to the ray
        p = a + u * t
        s = float((p - o) @ d)
        if abs(t) < 1e-4 or s <= 0:
            continue
        off = math.degrees(math.atan2(float(np.linalg.norm(o + d * s - p)), abs(t)))
        if off <= limit and (best is None or off < best[0]):
            best = off, p, u if t >= 0 else -u
    return None if best is None else (best[1], best[2])


def on_level(a, o, d):
    """Where the ray meets the level through ``a``, or None (looked at from the side, or away from it)."""
    a, o, d = (np.asarray(x, float) for x in (a, o, d))
    if abs(d[2]) < 0.05 * np.linalg.norm(d):
        return None
    t = (a[2] - o[2]) / d[2]
    return o + d * t if t > 0 else None


def line_to(a, o, d, before=None, exact: bool = False, length: float | None = None):
    """The next point of a line that stands at ``a`` when the mouse's ray is (``o``, ``d``) and nothing is under it: along X, Y, Z,
    along the piece before or square to it, else on the level of ``a``. Its length in whole steps of 10 mm unless ``exact``;
    ``length`` (m) = typed. None = nowhere."""
    axes = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
    if before is not None:
        u = np.asarray(before, float) / np.linalg.norm(before)
        axes.append(u)
        axes += [c for c in (np.cross(u, x) for x in ((0, 0, 1), (1, 0, 0))) if np.linalg.norm(c) > 0.1]
    a = np.asarray(a, float)
    got = None if exact else along_axis(a, o, d, axes)
    p = got[0] if got is not None else on_level(a, o, d)
    if p is None:
        got = along_axis(a, o, d, axes, 90.0)
        p = None if got is None else got[0]
    return None if p is None else at_length(a, p, length, exact)


def at_length(a, p, length: float | None = None, exact: bool = False):
    """``p`` moved along the line from ``a`` to the typed length, or to whole steps."""
    a, p = np.asarray(a, float), np.asarray(p, float)
    L = float(np.linalg.norm(p - a))
    if L < 1e-6:
        return p
    want = length if length else L if exact else max(ROUND, round(L / ROUND) * ROUND)
    return a + (p - a) * (want / L)


# ---- a round face ----------------------------------------------------------------------------------------------------------

def round_face(points, origin, along) -> tuple:
    """(from, to, diameter) of a round face: its ends along the axis measured from ``origin``, metres."""
    P = np.asarray(points, float) - np.asarray(origin, float)
    u = np.asarray(along, float) / np.linalg.norm(along)
    t = P @ u
    r = np.linalg.norm(P - np.outer(t, u), axis=1)
    return float(t.min()), float(t.max()), round(2.0 * float(r.max()), 6)


def on_shaft(lo: float, hi: float, width: float) -> tuple:
    """A wheel ``width`` m wide on a shaft that runs from ``lo`` to ``hi`` past the click (0): (the way out, +1 or −1; how far the
    shaft counts from its inner end). It sits with its middle at the click and catches at the shaft's end."""
    way = 1.0 if hi <= -lo else -1.0                                    # out at the nearer end
    out, inner = (hi, -lo) if way > 0 else (-lo, hi)
    L = out + inner
    end = min(L, max(width, inner + width / 2.0))
    return way, (L if L - end < 0.25 * width else end)


def through(kind, s: dict, depth: float, room: bool = True) -> tuple:
    """(settings, what there is to say) of a bolt as long as its hole wants it (``depth`` mm): the shortest that exists. Without
    ``room`` behind the hole it gets no nut. Other kinds stay as they are."""
    if not hasattr(kind, "grip") or not depth > 0:
        return s, ""
    note = ""
    if not room and s.get("nut") != "none":
        s, note = kind.settle(dict(s, nut="none")).s, "No room for a nut behind the hole: it has none"
    for L in sorted(kind.table("length", s)):
        t = kind.with_(s, length=L).s
        if (L if t["nut"] == "none" else kind.grip(t)) >= depth - 0.5:
            return t, note
    return s, note


# ---- its drawing -------------------------------------------------------------------------------------------------------------

_DRAWN: dict = {}
LAMP = np.array((-0.4, -0.5, 0.77))


def drawing(kind, s: dict) -> tuple:
    """(corners of its triangles (3n, 3), light 0 … 1 per corner (3n,), its edges (2m, 3)), metres, float32, in its own frame. Kept."""
    k = kind.id, kind.version, json.dumps(s, sort_keys=True)
    got = _DRAWN.pop(k, None)
    if got is None:
        pos, light, edges = [], [], []
        for ps in kind.parts(s).values():
            for _look, pieces in ps.values():
                m = shapes.mesh_of(pieces)
                pos.append(m.v[m.t].reshape(-1, 3))
                light.append((0.45 + 0.55 * np.clip(m.n @ LAMP * 0.5 + 0.5, 0, 1))[m.t].ravel())
                edges.append(m.v[border(m.t, len(m.v))].reshape(-1, 3))
        got = tuple((np.concatenate(x) * f).astype(np.float32) for x, f in ((pos, 0.001), (light, 1.0), (edges, 0.001)))
        while len(_DRAWN) >= 24:
            _DRAWN.pop(next(iter(_DRAWN)))
    _DRAWN[k] = got
    return got


def border(t, n: int) -> np.ndarray:
    """(m, 2) the edges one triangle has alone: where a CAD face ends (its points are its own)."""
    e = np.sort(np.concatenate([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]]), axis=1).astype(np.int64)
    u, c = np.unique(e[:, 0] * n + e[:, 1], return_counts=True)
    one = u[c == 1]
    return np.stack([one // n, one % n], axis=1)



RATE: dict = {}                             # True (it goes on a shaft or in a hole) / False -> seconds per object, as the last one took on this PC


def seconds(objects: int, seat: bool = False) -> float:
    """What putting a part into a project of this many objects takes, about. It is Blender's own time for a project that grows, by the
    number of objects; until one was put down here: 3 s at 25,000, twice that on a shaft (measured on a 4-core web machine, task 0859b)."""
    return RATE.get(seat, (6.0 if seat else 3.0) / 25000.0) * objects


def took(objects: int, seat: bool, t: float) -> None:
    """One was put down in ``t`` seconds (in a small project it says nothing about a big one)."""
    if objects > 2000:
        RATE[seat] = t / objects


def takes(objects: int, seat: bool = False) -> str:
    """"takes about 3 s" for a big project, "" when it is done at once."""
    t = seconds(objects, seat)
    return "" if t < 0.6 else f"takes about {num(round(t))} s" if t >= 1.0 else "takes about a second"
