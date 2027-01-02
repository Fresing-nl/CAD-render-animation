"""What is drawn of the things beside a track (task 0904f2). No Blender.

``things(b, ground, parts)`` puts the parts down (``rail_wire_parts.Parts``) of a worked-out ``rail_side.Beside`` and returns the lamps that
change; ``platform(s, ground, …)`` is one platform's own mesh (``rail_work_mesh.Mesh``; ``SLOTS``: which stuff its materials are).
``ground(X, Y)`` -> heights of places, None: as far under the rails as is usual."""

from __future__ import annotations

import math

import numpy as np

from . import rail_bed as RD
from . import rail_country as RC
from . import rail_side as SD
from . import rail_side_types as ST
from . import rail_work_mesh as WM
from .rail_wire_parts import DRY, Parts

VERSION = 2
Z = np.array([0.0, 0.0, 1.0])
ZINC, GREY, DARK = (0.42, 0.43, 0.43, 1.0), (0.225, 0.235, 0.235, 0.0), (0.050, 0.054, 0.058, 0.0)
BOX = (0.300, 0.325, 0.310, 0.0)            # a cabinet's paint
DOOR = (0.085, 0.120, 0.105, 0.0)
CONCRETE = (0.36, 0.35, 0.33, 0.0)
BLUE = (0.012, 0.045, 0.190, 0.0)
WHITE = (0.72, 0.72, 0.70, 0.0)
FENCE = {"fence_mesh": (0.030, 0.085, 0.045, 0.0), "fence_pales": ZINC, "fence_wood": (0.2, 0.15, 0.1, 0.0), "fence_rail": ZINC}
LONG = {"fence_mesh": 2.5, "fence_pales": 2.75, "fence_wood": 2.5, "fence_rail": 2.0}
WALL = {"wall_metal": (0.175, 0.235, 0.205, 0.0), "wall_glass": (0.165, 0.180, 0.185, 0.0)}
STRIP = {"white": WHITE, "yellow": (0.68, 0.43, 0.02, 0.0), "buff": (0.47, 0.34, 0.18, 0.0)}
SLOTS = {"rubber": "paving", "paint": "line", "rail": "studs"}      # ``rail_work_mesh.MATS`` -> what a platform means by it
SLAB, DEEP = 0.62, 0.14                     # m an edge slab goes back, is thick
RAMP = 8.0                                  # metres along per metre up


def _x(face) -> np.ndarray:
    """The part's own x of something that looks to ``face``."""
    return np.cross(np.asarray(face, float), Z)


class Under:
    """Heights of the ground beside the tracks: the bed itself where a thing stands in it."""

    def __init__(self, ground=None):
        self.ground = ground
        self.sec: dict = {}

    def at(self, t, off, P) -> np.ndarray:
        """``off`` m beside the middle of track ``t``; ``P`` (n, 3) on the level of its rails."""
        P = np.asarray(P, float).reshape(-1, 3)
        s = self.sec.setdefault(t.id, RD.section(t))
        a = np.abs(np.broadcast_to(np.asarray(off, float), (len(P),)))
        bed = P[:, 2] - np.where(a <= s.crown, s.top, np.minimum(s.top + (a - s.crown) * (s.down - s.top) / max(s.foot - s.crown, 1e-9), s.down))
        if self.ground is None:
            return bed
        g = np.asarray(self.ground(P[:, 0], P[:, 1]), float)
        return np.where(a < s.foot, bed, np.where(np.isfinite(g), g, bed))


def things(b: SD.Beside, ground=None, parts: Parts | None = None) -> tuple:
    """(the parts, [(place, face, m wide, colour, first frame, last frame), …] = lamps that go on and off)."""
    q, u = parts or Parts(), Under(ground)
    lamps: list = []
    for i, v in enumerate(b.things):
        q.now, q.run, q.paint = 100000 + i, DRY, ZINC
        t = b.T[v.track]
        g = float(u.at(t, v.off, v.at)[0])
        globals()["_" + v.kind](q, b, v, g, lamps)
    q.run = DRY
    for s in b.strips:
        if s.kind.group == "fence":
            _fence(q, b, s, u)
        elif s.kind.group == "wall":
            _wall(q, b, s, u)
        else:
            furniture(q, b, s, u)
    q.paint = CONCRETE
    for t, off, m, long in b.lids:
        if len(m):
            w = t.at(m)
            d = w.ahead / np.linalg.norm(w.ahead, axis=1)[:, None]
            n = np.stack([-d[:, 1], d[:, 0], 0 * d[:, 0]], 1)
            P = w.mid + n / np.linalg.norm(n, axis=1)[:, None] * off
            P[:, 2] = u.at(t, off, P)
            q.many("trough", P, d, np.cross(d, np.cross(Z, d)), (long / SD.TROUGH, 1.0, 1.0), CONCRETE, 99999)
    return q, lamps


# ---------------------------------------------------------------------------------------------------- one thing each

def _heads(q, v, sig, at, face, lamps, fixed=None):
    """A head's lamps: glass and hood each, and what of them shines when."""
    x = _x(face)
    q.paint = ZINC
    spots = []
    for r, up, colour in sig.lamps:
        p = at - x * r + Z * up + face * 0.0025
        q.put("lens", p, x, Z, (sig.size,) * 3)
        spots.append((p + face * 0.004, colour))
    rows = fixed or v.lit
    for i, (f, aspect) in enumerate(rows):
        end = rows[i + 1][0] if i + 1 < len(rows) else math.inf
        for k in sig.lit[aspect]:
            p, colour = spots[k]
            _shine(q, p, face, sig.size, ST.LAMPS[colour], -math.inf if i == 0 else f, end, lamps)


def _shine(q, p, face, size, colour, a, b, lamps):
    if a == -math.inf and b == math.inf:
        was, q.paint = q.paint, (*colour, 0.0)
        q.put("lamp_disc", p, _x(face), Z, (size,) * 3)
        q.paint = was
    elif b > a:
        lamps.append((p, face, size, colour, a, b))


def _signal(q, b, v, g, lamps):
    sig = ST.signal(b.country_of(b.T[v.track]))
    face = -v.ahead
    at = v.at + Z * sig.middle
    p, x = v.at.copy(), _x(face)
    q.run = (g, -1.0e5)
    low = {"head_rim": 0.71, "head_square": 0.53, "head_wide": 0.75, "head_oval": 0.66, "head_stack": 0.76}[sig.shape]
    foot = np.array([p[0], p[1], g + 0.12])
    q.put("sig_foot", foot, x)
    top = at[2] + 0.80 * low
    q.rod("finish", foot, (p[0], p[1], top), 0.070)
    q.put("tube_cap", (p[0], p[1], top), x, Z, (0.070,) * 3)
    q.put(sig.shape, at + face * 0.30, x)
    _heads(q, v, sig, at + face * 0.30, face, lamps)
    floor = at[2] - low - 0.35 - (sig.second or 0.0)
    if sig.digit:
        q.put("digit_box", at + face * 0.30 - Z * (low + 0.36), x)
        floor -= 0.55
    if sig.second:
        o = at + face * 0.30 - Z * (low + 0.55)
        q.put("head_disc", o, x)
        one = ST.Signal(((0.0, 0.0, "red"),), {"stop": (0,)}, "head_disc", size=sig.size)
        _heads(q, v, one, o, face, lamps, ((0, "stop"),))
    if floor - g > 1.6:
        q.put("sig_stage", (p[0], p[1], floor), x)
        n = max(1, round(floor - g - 0.15))
        for i in range(n):
            q.put("ladder", (p[0], p[1], g + 0.12 + i * (floor - g - 0.15) / n), x, Z, (1.0, 1.0, (floor - g - 0.15) / n))
    if b.country_of(b.T[v.track]) in ("DE", "NL", "FR", "BE") and floor - g > 2.2:
        q.put("mast_board", (p[0], p[1], g + 1.95), x)
    was, q.paint = q.paint, WHITE
    if b.country_of(b.T[v.track]) in ("GB", "US", ""):
        q.put("board_km", (*(p + face * 0.076)[:2], g + 1.70), x, Z, (0.9, 1.0, 0.6))
    q.paint = was


def _low_signal(q, b, v, g, lamps):
    face = -v.ahead
    at = np.array([v.at[0], v.at[1], g + 0.62])
    q.put("low_box", at, _x(face))
    _heads(q, v, ST.LOW, at, face, lamps)


def _post(q, p, g, top, r=0.030):
    q.run = (g, -1.0e5)
    q.rod("finish", (p[0], p[1], g - 0.45), (p[0], p[1], top), r)
    q.put("tube_cap", (p[0], p[1], top), (1.0, 0.0, 0.0), Z, (r,) * 3)
    q.run = DRY


def _speed(q, b, v, g, lamps):
    shape, colour, _how = ST.BOARDS.get(b.country_of(b.T[v.track]), ST.BOARDS[""])
    face, z = -v.ahead, max(g + 2.05, v.at[2] + 1.45)
    _post(q, v.at, g, z + 0.28)
    at = np.array([v.at[0], v.at[1], z]) + face * 0.055
    q.paint = (*colour, 0.0)
    q.put(shape, at, _x(face))
    high = {1: 0.34, 2: 0.30}.get(len(v.text), 0.225) * (0.80 if shape == "board_round" else 1.0)
    q.text(v.text, at, _x(face), Z, high, face=0.0014)


def _km(q, b, v, g, lamps):
    face = v.left * (-1.0 if v.off * v.way > 0 else 1.0)
    z = g + 1.30
    _post(q, v.at, g, z + 0.24, 0.024)
    at = np.array([v.at[0], v.at[1], z]) + face * 0.047
    q.put("board_km", at, _x(face))
    a, c = v.text.split("/")
    q.text(a, at + Z * 0.095, _x(face), Z, min(0.135, 0.36 / max(len(a), 1)), face=0.0002)
    q.text(c, at - Z * 0.105, _x(face), Z, 0.135, face=0.0002)


def _balise(q, b, v, g, lamps):
    t = b.T[v.track]
    up = v.up if v.up is not None else Z
    q.put("balise", v.at - up * (t.rail.height + RD.PAD), v.ahead, up)


def _cabinet(q, b, v, g, lamps):
    out = v.left * (1.0 if v.off * v.way > 0 else -1.0)
    q.paint, q.run = BOX, (g, -1.0e5)
    q.put("cabinet", (v.at[0], v.at[1], g), _x(out))


def _house(q, b, v, g, lamps):
    face = v.left * (-1.0 if v.off * v.way > 0 else 1.0)
    row = RC.of(b.country_of(b.T[v.track]))
    q.paint, q.run = (*row.door, 0.), (g, -1.0e5)
    q.put("house", (v.at[0], v.at[1], g), _x(face))
    if row.house != "flat":
        q.put(row.house, (v.at[0], v.at[1], g+2.86), _x(face))


def _crossbuck(q, b, v, g, lamps):
    row = RC.of(b.country_of(b.T[v.track]))
    q.paint, q.run = ZINC, (g, -1.e5)
    outward = v.left * (1 if v.off*v.way > 0 else -1)
    q.put("cross_" + row.crossing, (v.at[0], v.at[1], g), _x(outward))


def _trough(q, b, v, g, lamps):
    q.paint = CONCRETE
    q.put("trough", (v.at[0], v.at[1], g), v.ahead)


def _end_board(q, b, v, g, lamps):
    face, z = -v.ahead, v.at[2] + 1.35
    _post(q, v.at, g, z + 0.20)
    at = np.array([v.at[0], v.at[1], z]) + face * 0.055
    q.put("board_end", at, _x(face))
    q.put("lens", at + face * 0.002, _x(face), Z, (0.13,) * 3)
    _shine(q, at + face * 0.004, face, 0.13, ST.LAMPS["red"], -math.inf, math.inf, lamps)


# ---------------------------------------------------------------------------------------------------- fences and noise walls

def _open(b, s, P, clear) -> np.ndarray:
    """Where a fence or a wall may stand: not on another track, not on a road, in the water, on a bridge or in a tunnel."""
    ok = np.ones(len(P), bool)
    for o in b.T.values():
        if o is not s.track:
            _m, y, past = o.line.locate_near(P[:, 0], P[:, 1], clear + 1.0)
            ok &= ~(np.hypot(np.where(np.isfinite(y), y, 1e9), np.where(np.isfinite(past), past, 1e9)) < clear)
    if b.busy is not None:
        ok &= ~np.asarray(b.busy(P[:, 0], P[:, 1]), bool)
    for r in b.strips:
        if r.type is not None:
            ok &= ~r.covers(P[:, 0], P[:, 1], 0.05)
    return ok


def _spots(s, long):
    n = max(1, round((s.m[-1] - s.m[0]) / long))
    return np.linspace(s.m[0], s.m[-1], n + 1)


def _covered(b, s, m) -> np.ndarray:
    on = np.zeros(len(m), bool)
    for a, c in b.cover.get(s.track.id, ()):
        on |= s.track.within(m, a, c)
    return on


def row(q, kind, P, high, on=None, sag=0.05):
    """A fence of ``kind`` along places on the ground (n, 3), ``on`` (n - 1): which of its panels are there."""
    P = np.asarray(P, float)
    on = np.ones(len(P) - 1, bool) if on is None else on
    if not on.any():
        return
    A, B = P[:-1][on], P[1:][on]
    d = B - A
    long = np.linalg.norm(d, axis=1)
    x = d / long[:, None]
    z = Z - x * x[:, 2:]
    colour = FENCE[kind]
    size = np.stack([long / LONG[kind], np.ones(len(A)), np.full(len(A), high)], 1)
    up = np.zeros(len(A)) if kind in ("fence_wood", "fence_rail") else np.full(len(A), sag)
    q.many(kind, A + Z * up[:, None], x, z, size, colour)
    posts = np.zeros(len(P), bool)
    posts[:-1] |= on
    posts[1:] |= on
    if kind in ("fence_mesh", "fence_pales"):

        f = np.zeros((len(P), 3))
        f[:-1], f[-1] = P[1:] - P[:-1], P[-1] - P[-2]
        q.many("fence_post", P[posts], f[posts] / np.linalg.norm(f[posts], axis=1)[:, None], Z, (1.0, 1.0, high + 0.10), colour)

    else:                                                  # the last post of every stretch
        for i in np.flatnonzero(posts & ~np.append(on, False)):
            was, q.paint = q.paint, colour
            if kind == "fence_wood":
                q.put("fence_stake", P[i], (1.0, 0.0, 0.0), Z, (1.0, 1.0, high))
            else:
                q.rod("finish", P[i] - Z * 0.02, P[i] + Z * high, 0.022)
            q.paint = was


def _line(s, m, u):
    P, _d, _out = s.at(m, 0.5 * (np.interp(m, s.m, s.lo) + np.interp(m, s.m, s.hi)))
    rails = P[:, 2].copy()
    P[:, 2] = u.at(s.track, 0.5 * (s.lo[0] + s.hi[0]), P)
    return P, rails


def _fence(q, b, s, u):
    m = _spots(s, LONG[s.kind.id])
    P, _r = _line(s, m, u)
    ok = _open(b, s, P, SD.CLEAR) & ~_covered(b, s, m)
    row(q, s.kind.id, P, s.high, ok[:-1] & ok[1:])


def _wall(q, b, s, u):
    """Panels of 4 m between posts, stacked from a beam on the ground to its height over the rails; its top steps where the line climbs."""
    kind = s.kind.id
    unit = 2.0 if kind == "wall_stone" else 4.0
    m = _spots(s, unit)
    P, rails = _line(s, m, u)
    if s.sg > 0:                                           # its face to the track
        P, rails, m = P[::-1], rails[::-1], m[::-1]
    ok = _open(b, s, P, SD.CLEAR) & ~_covered(b, s, m)
    on = np.flatnonzero(ok[:-1] & ok[1:])
    if not len(on):
        return
    A, B = P[on], P[on + 1]
    x = B - A
    x[:, 2] = 0.0
    long = np.linalg.norm(x, axis=1)
    x /= long[:, None]
    ground, base = np.minimum(A[:, 2], B[:, 2]), np.maximum(A[:, 2], B[:, 2]) + 0.06
    top = 0.5 * (rails[on] + rails[on + 1]) + s.high
    n = np.maximum(np.ceil((top - base) / 0.5 - 1e-6), 1).astype(int)
    if len(on) > 2:                                        # no single panel stands a step higher or lower than both beside it
        z = np.round((top - n * 0.5) / 0.25) * 0.25
        base = np.maximum(base, z)
    colour, sx = WALL.get(kind, CONCRETE), long / unit
    at = lambda z: np.stack([A[:, 0], A[:, 1], z], 1)                                                # noqa: E731
    if kind == "wall_stone":
        for j in range(int(n.max())):
            k = j < n
            turn = np.where((np.arange(len(on)) * 7 + j * 3) % 4 < 2, 1.0, -1.0)       # every other one the other way round: no pattern
            q.many(kind, (at(base - 0.06 + 0.5 * j) + x * (long * (turn < 0))[:, None])[k], (x * turn[:, None])[k], Z, np.stack([sx, 0 * sx + 1, 0 * sx + 1], 1)[k], ZINC)
        return
    q.many("wall_foot", at(base), x, Z, np.stack([sx, 0 * sx + 1, base - ground + 0.35], 1), CONCRETE)
    first = 0
    if kind == "wall_glass":
        q.many("wall_concrete", at(base), x, Z, np.stack([sx, 0 * sx + 1, 0 * sx + 1], 1), CONCRETE)
        first = 1
        h = np.maximum(n - 1, 1) * 0.5
        q.many(kind, at(base + 0.5), x, Z, np.stack([sx, 0 * sx + 1, h / 0.5], 1), colour)
    for j in range(first, int(n.max()) if first == 0 else 0):
        k = j < n
        q.many(kind, at(base + 0.5 * j)[k], x[k], Z, np.stack([sx, 0 * sx + 1, 0 * sx + 1], 1)[k], colour)
    tops = base + 0.5 * np.maximum(n, 2 if first else 1)
    posts: dict = {}
    for i, (a, c) in enumerate(zip(on, on + 1)):
        for j in (a, c):
            posts[j] = max(posts.get(j, -1e9), tops[i])
    j = np.array(sorted(posts))
    f = np.vstack([P[1:] - P[:-1], P[-1:] - P[-2:-1]])[j]
    f[:, 2] = 0.0
    low = P[j, 2] - 0.4
    q.many("wall_post", np.stack([P[j, 0], P[j, 1], low], 1), f / np.linalg.norm(f, axis=1)[:, None], Z,
           np.stack([np.ones(len(j)), np.ones(len(j)), np.array([posts[i] for i in j]) + 0.03 - low], 1), ZINC)


# ---------------------------------------------------------------------------------------------------- platforms

def guides(s) -> list:
    """[(m from the track's side edge to a guide strip's middle, from the back?)]: two on an island wide enough, else one."""
    if "guide" in s.long.without:
        return []
    g = s.type.guide[0]
    wide = float((s.hi - s.lo).min())
    out = [(g, False)] if wide > g + 0.3 else []
    if s.other and out and wide - 2 * g >= 2.40:
        out.append((g, True))
    return out


def ends(s) -> list:
    """Metres of ramp at its beginning and its end (0 = it ends upright). The rest is level."""
    long = s.m[-1] - s.m[0]
    r = min(RAMP * max(s.high, 0.1), 0.25 * long)
    return [r if e == "ramp" or s.other and s.kind.group == "platform" else 0.0 for e in s.long.ends]


def level(s) -> tuple:
    a, c = ends(s)
    return float(s.m[0] + a), float(s.m[-1] - c)


def stairs(s) -> list:
    """Metres along the track where stairs go down at the back of a platform (none on an island: its ramps do)."""
    if s.other or "stairs" in s.long.without or s.high < 0.35:
        return []
    a, c = level(s)
    return [a + 0.22 * (c - a)] + ([a + 0.80 * (c - a)] if c - a > 150.0 else [])


STAIR_WIDE = 2.4


def furniture(q, b, s, u):
    """Lamps, shelters, benches, bins, signs, the tiles of the guide strips, the railing at the back."""
    a, c = level(s)
    wide = lambda m: float(np.interp(m, s.m, s.hi) - np.interp(m, s.m, s.lo))                         # noqa: E731
    no = s.long.without
    long = c - a
    lines = guides(s)
    free = (max(g for g, _f in lines) + 0.5 * s.type.guide[1] + 0.60) if lines else 0.9      # from here on things may stand
    down = stairs(s)
    q.paint = DARK

    def spot(m, y):
        """A place ``y`` m from the edge on the platform: (place, ahead, out)."""
        P, d, out = s.at(np.array([m]), np.array([np.interp(m, s.m, s.lo) + y]))
        P[0, 2] += s.high
        return P[0], np.array([*d[0], 0.0]), np.array([*out[0], 0.0])

    def row_y(m):
        w = wide(m)
        if s.other:
            y = max(0.5 * w, free if len(lines) < 2 else 0.0)
            return y if w - y > 0.8 else None
        return max(w - 0.55, 0.6)

    taken = [(m - 0.5 * STAIR_WIDE - 0.8, m + 0.5 * STAIR_WIDE + 0.8) for m in down]
    busy = lambda m, h: any(p < m + h and m - h < r for p, r in taken)                                # noqa: E731
    if "lamps" not in no:
        equipment = RC.of(b.country_of(s.track))
        lamp = "plat_lamp" if equipment.lamp == "flat" else "lamp_" + equipment.lamp
        n = max(1, round(long / equipment.spacing))
        for i in range(n):
            m = a + (i + 0.5) * long / n
            y = row_y(m)
            if y is None:
                continue
            while busy(m, 0.3) and m < c - 1.0:
                m += 0.5
            p, _d, out = spot(m, y)
            q.put(lamp, p, _x(-out))
            if s.other and equipment.lamp == "flat":
                q.put(lamp, p, _x(out))
            taken.append((m - 0.35, m + 0.35))
    if "shelter" not in no and s.kind.id == "platform":
        for f in ((0.40, 0.72) if long > 90.0 else (0.5,)):
            if long < 25.0:
                break
            m = a + f * long
            for h in (0, 2, -2, 4, -4, 6, -6, 8, -8, 10, -10):
                w = wide(m + h)
                y = 0.5 * w + 0.20 if s.other else w - 1.10
                room = y - 0.55 >= free - 0.1 if not s.other else w - 2 * free > 1.35
                if not busy(m + h, 2.9) and room:
                    p, _d, out = spot(m + h, y)
                    q.put("shelter", p, _x(-out))
                    taken.append((m + h - 2.9, m + h + 2.9))
                    break
    if "benches" not in no:
        n = max(1, int(long / 38.0))
        for i in range(n):
            m = a + (i + 0.27) * long / n
            w = wide(m)
            y = 0.5 * w + 0.05 if s.other else w - 0.50
            for h in (0, 1.5, -1.5, 3, -3, 5, -5):
                if not busy(m + h, 1.7) and (w - 2 * free > 0.5 if s.other else y > free):
                    p, _d, out = spot(m + h, y)
                    q.put("bench", p, _x(-out))
                    p, _d, _o = spot(m + h + 1.45, y)
                    q.put("bin", p, _x(-out))
                    taken.append((m + h - 1.2, m + h + 1.8))
                    break
    if "signs" not in no:
        n = max(1, round(long / 60.0))
        for i in range(n):
            m = a + (i + 0.62) * long / n
            y = row_y(m)
            if y is None:
                continue
            for h in (0, 1.5, -1.5, 3, -3, 5, -5):
                if not busy(m + h, 0.4) and a < m + h < c:
                    p, d, out = spot(m + h, y)
                    for way in ((1, -1) if s.other else (1,)):
                        o = -out * way
                        x = np.cross(o, Z)
                        q.paint = BLUE
                        q.put("track_sign", p, x)
                        for f in (x, -x):
                            q.text(str(s.number + (0 if way > 0 else 1)), p + o * 0.35 + Z * 2.73, _x(f), Z, 0.30, WHITE, face=0.0305)
                    q.paint = DARK
                    taken.append((m + h - 0.4, m + h + 0.4))
                    break
    if lines:                                              # studs where the strip begins, ends and where one leaves it for the stairs
        q.paint = STRIP[s.type.guide[3]]
        for g, back in lines:
            yy = (lambda m: wide(m) - g) if back else (lambda m: g)                                     # noqa: B023, E731
            for m in (a + 1.0, c - 1.0):
                for dm in (-0.3, 0.3):
                    p, d, _o = spot(m + dm, yy(m + dm))
                    q.put("tile_studs", p, d)
        for m in down:
            g = lines[0][0]
            w = wide(m)
            p, d, _o = spot(m, g)
            q.put("tile_plain", p, d)
            for k in range(int((w - 0.95 - g) / 0.6)):
                y = g + 0.6 * (k + 1)
                p, d, _o = spot(m, y)
                q.put("tile_plain", p, d, Z, (0.5, 1.0, 1.0))
            for k in range(int(STAIR_WIDE / 0.6)):
                p, d, _o = spot(m - 0.5 * STAIR_WIDE + 0.3 + 0.6 * k, w - 0.55)
                q.put("tile_studs", p, d)
    q.paint = GREY
    for i in range(int(long / 45.0)):
        m = a + (i + 0.45) * long / max(1, int(long / 45.0))
        if wide(m) > free + 0.1:
            p, d, _o = spot(m, min(free - 0.32 + 0.0 * m, wide(m) - 0.5))
            q.put("cover", p, d)
    if "fence" in no:
        return
    at_back = lambda m: s.at(m, np.interp(m, s.m, s.hi) - 0.10)[0] + Z * (s.high + np.where(m < a, (m - a) / RAMP, np.where(m > c, (c - m) / RAMP, 0.0)))[:, None]  # noqa: E731
    if not s.other:
        cuts = [s.m[0]] + [v for m in down for v in (m - 0.5 * STAIR_WIDE, m + 0.5 * STAIR_WIDE)] + [s.m[-1]]
        for p, r in zip(cuts[::2], cuts[1::2]):
            if r - p > 0.5:
                row(q, "fence_rail", at_back(np.linspace(p, r, max(2, round((r - p) / 2.0) + 1))), 1.05)
    for m, r, inw in ((s.m[0], ends(s)[0], 0.12), (s.m[-1], ends(s)[1], -0.12)):          # an upright end: a railing across
        if r == 0.0:
            mm = np.array([m + inw])
            lo, hi = np.interp(mm, s.m, s.lo) + 0.35, np.interp(mm, s.m, s.hi) - (0.35 if s.other else 0.10)
            A, B = s.at(mm, lo)[0][0], s.at(mm, hi)[0][0]
            A[2] += s.high
            B[2] += s.high
            row(q, "fence_rail", np.linspace(A, B, max(2, round(np.linalg.norm(B - A) / 2.0) + 1)), 1.05)



def platform(s, ground=None) -> WM.Mesh:
    """One platform: slabs along its edges, walls, paving, lines, ribbed guide strips, ramps, stairs."""
    M = WM.Mesh(int(s.m[0]) + 7)
    u = Under(ground)
    a, c = level(s)
    zz = lambda m: s.high + np.where(m < a, (m - a) / RAMP, np.where(m > c, (c - m) / RAMP, 0.0))       # noqa: E731
    n = max(2, int(math.ceil((s.m[-1] - s.m[0]) / 2.0)) + 1)
    m = np.unique(np.concatenate([np.linspace(s.m[0], s.m[-1], n), [a, c]]))
    lo, hi = np.interp(m, s.m, s.lo), np.interp(m, s.m, s.hi)
    P, d, out = s.at(m, 0.0 * m)
    left = out                                             # ``Mesh.sweep``'s sideways: away from the track
    level_z = P + Z * zz(m)[:, None]
    low = [u.at(s.track, float(np.mean(v)), s.at(m, v)[0]) - level_z[:, 2] - 0.35 for v in (lo, hi)]
    step = s.type.step
    lev = (m >= a - 1e-6) & (m <= c + 1e-6)

    def ring(y0, y1, z0, z1, on=slice(None)):
        """A bar's section per place: from ``y0`` to ``y1`` beside the track, ``z0`` to ``z1`` over the platform's floor."""
        y0, y1, z0, z1 = (np.broadcast_to(np.asarray(v, float), m.shape)[on] for v in (y0, y1, z0, z1))
        return np.stack([np.stack([y0, z0], -1), np.stack([y0, z1], -1), np.stack([y1, z1], -1), np.stack([y1, z0], -1)], 1)

    def bar(y0, y1, z0, z1, mat, on=slice(None), **kw):
        M.sweep(level_z[on], left[on], ring(y0, y1, z0, z1, on), mat, along=m[on], **kw)
    edges = [(lo, 1.0, 0)] + ([(hi, -1.0, 1)] if s.other else [])
    back = hi - (0.0 if not s.other else SLAB)
    for e, w, k in edges:
        bar(*sorted_(e + w * step, e + w * (step + 0.22)), low[k], -DEEP - 0.002, "concrete")
        k_m = np.arange(a, c - 0.5, 1.0)                   # its slabs, a metre each
        mid = np.append(k_m[1:], c) * 0.5 + k_m * 0.5
        half = 0.5 * np.diff(np.append(k_m, c)) - 0.003
        E = np.interp(mid, s.m, s.lo if k == 0 else s.hi)
        O, dd, oo = s.at(mid, E + w * 0.5 * SLAB)
        O[:, 2] += s.high - 0.5 * DEEP
        slope = np.gradient(O[:, 2], mid) if len(mid) > 1 else 0.0 * mid
        X = np.column_stack([dd, slope]) * half[:, None]
        M.boxes(O, X, np.column_stack([oo, 0 * mid]) * 0.5 * (SLAB - 0.004), Z * 0.5 * DEEP, "concrete", 0.007)
        for on in (m <= a + 1e-6, m >= c - 1e-6):          # beside a ramp: a kerb
            if on.sum() > 1:
                bar(*sorted_(e + w * step, e + w * (step + 0.25)), -DEEP - 0.01, 0.0, "concrete", on)
        bw = s.type.band
        if k == 0 or s.other:
            y = e + w * bw[0]
            _band(M, s, bar, y, bw[1], lev, bw[2])
    if not s.other:
        bar(hi - 0.22, hi, low[1], -0.06, "concrete")
        bar(hi - 0.25, hi + 0.04, -0.06, 0.035, "concrete")
        back = hi - 0.25
    # paving: between the slabs; beside the ramps from kerb to kerb
    for on in (m <= a + 1e-6, lev, m >= c - 1e-6):
        if on.sum() > 1:
            f = SLAB if on is lev else step + 0.25
            b_ = back if not s.other or on is lev else hi - step - 0.25
            y0, y1 = (lo + f)[on], b_[on]
            V = np.empty((on.sum(), 2, 3))
            for j, y in enumerate((y0, y1)):
                V[:, j, :2] = level_z[on][:, :2] + left[on] * y[:, None]
                V[:, j, 2] = level_z[on][:, 2] - 0.002
            i = np.arange(on.sum() - 1)
            F = np.stack([2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2], 1)
            q = V.reshape(-1, 3)
            if np.cross(q[F[0, 1]] - q[F[0, 0]], q[F[0, 2]] - q[F[0, 0]])[2] < 0:
                F = F[:, ::-1]
            at = np.stack([np.repeat(m[on], 2), np.stack([y0, y1], 1).ravel(), np.full(2 * on.sum(), 0.5)], 1)
            M.add(q, F, "rubber", at, 0.0, closed=False)
    for g, far in guides(s):
        y = hi - g if far else lo + g
        _guide(M, s, bar, y, lev, level_z, left, m)
    for i, r in ((0, ends(s)[0]), (-1, ends(s)[1])):       # what closes its ends
        if r == 0.0:
            y0, y1 = lo[i] + step, hi[i] - (step if s.other else 0.0)
            p = level_z[i]
            o, dd = np.append(left[i], 0.0), np.append(d[i], 0.0) * (1 if i == 0 else -1)
            z0 = min(low[0][i], low[1][i])
            M.boxes(p + o * 0.5 * (y0 + y1) + dd * 0.11 + Z * 0.5 * (z0 - 0.02), o * 0.5 * (y1 - y0), dd * 0.11, Z * 0.5 * (-0.02 - z0), "concrete")
    for v in stairs(s):
        _stairs(M, s, v, u)
    return M


def sorted_(a, b):
    return (a, b) if np.mean(b - a) >= 0 else (b, a)


def _band(M, s, bar, y, wide, lev, colour):
    bar(y - 0.5 * wide, y + 0.5 * wide, -0.004, 0.0016, "paint", lev, own=0.2 if colour == "white" else 0.8)


def _guide(M, s, bar, y, lev, level_z, left, m):
    """The strip a stick finds: four (or eight) round ribs along it, or studs (the shader's)."""
    _g, wide, how, colour = s.type.guide
    a, c = level(s)
    on = lev & (m >= a + 1.0) & (m <= c - 1.0) if (lev & (m >= a + 1.0) & (m <= c - 1.0)).sum() > 1 else lev
    own = {"white": 0.2, "yellow": 0.8, "buff": 0.5}[colour]
    if how == "studs":
        bar(y - 0.5 * wide, y + 0.5 * wide, -0.004, 0.0012, "rail", on, own=own)
        return
    n = max(2, round(wide / 0.075))
    prof, w = [(-0.5 * wide, 0.001)], wide / n
    for i in range(n):
        x = -0.5 * wide + (i + 0.5) * w
        prof += [(x - 0.018, 0.001), (x - 0.012, 0.0055), (x + 0.012, 0.0055), (x + 0.018, 0.001)]
    prof += [(0.5 * wide, 0.001), (0.5 * wide, -0.010), (-0.5 * wide, -0.010)]
    p = np.array(prof)[None] + np.stack([np.broadcast_to(y, m.shape)[on], 0 * m[on]], 1)[:, None]
    M.sweep(level_z[on], left[on], p, "paint", along=m[on], own=own)


def _stairs(M, s, v, u):
    """Steps down at the back, a railing on both sides."""
    y0 = float(np.interp(v, s.m, s.hi))
    P, d, out = s.at(np.array([v]), np.array([y0]))
    p, d, o = P[0], np.append(d[0], 0.0), np.append(out[0], 0.0)
    top = p[2] + s.high
    n = 2
    for _ in range(6):                                     # where its foot stands
        q = p + o * n * SD.STAIR[1]
        g = float(u.at(s.track, y0 + n * SD.STAIR[1], q[None])[0])
        n = max(2, int(math.ceil((top - g) / SD.STAIR[0])))
    rise = (top - g) / n
    for i in range(n - 1):
        z = top - rise * (i + 1)
        M.boxes(p + o * (0.04 + SD.STAIR[1] * (i + 0.5)) + Z * (0.5 * (z + g - 0.4) - p[2]), d * 0.5 * STAIR_WIDE, o * 0.5 * SD.STAIR[1], Z * 0.5 * (z - g + 0.4), "concrete", 0.006)
        M.boxes(p + o * (0.04 + SD.STAIR[1] * (i + 1) - 0.035) + Z * (z + 0.0008 - p[2]), d * 0.5 * STAIR_WIDE, o * 0.025, Z * 0.0012, "paint")
    far = SD.STAIR[1] * (n - 1)
    for w in (-1, 1):
        x = d * w * (0.5 * STAIR_WIDE - 0.08)
        A, B = p + x + o * 0.10 + Z * (top - p[2]), p + x + o * (far - 0.02) + Z * (top - rise * (n - 1) - p[2])
        for h in (0.92, 0.50):
            M.bars([A + Z * h], [B + Z * h], WM.tube(0.021, 12), Z, "zinc", True)
            if h > 0.9:
                M.bars([A + Z * h - o * 0.10], [A + Z * h], WM.tube(0.021, 12), Z, "zinc", True)
        k = max(2, int(far / 1.0) + 1)
        f = np.linspace(0.0, 1.0, k)[:, None]
        T = A * (1 - f) + B * f
        M.bars(T - Z * 0.12, T + Z * 0.92, WM.tube(0.021, 12), o, "zinc", True)


__all__ = ("SLOTS", "Under", "furniture", "guides", "level", "platform", "row", "stairs", "things", "ST")
