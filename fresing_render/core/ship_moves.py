"""What big ships do (task 0890f), without Blender: how deep a ship may go, how she lies at every picture, a load that comes in afloat, is lifted by her
deck and rides along, the water that runs off, legs, a gangway that holds still, and which of her parts work together. Notes: ``tasks/0890/MOVES-API.md``.

**It is a picture, not a stability calculation** (``SAID``). Everything is said on the ship as she lies at rest: x ahead, y to port, z up, z = 0 the still
water. ``S`` = (pictures, 4, 4) what her own movement does to whatever stands on her.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

SAID = "It is a picture, not a stability calculation"
CLEAR = 1.5                         # m of water between the load's keel and what it will stand on, while it comes in
MARGIN = 3.0                        # m of the raised bow and the towers that stay out of the water
DEEPEST = 14.0                      # m of water over a deck that goes under: what the largest of them do
DRY = 1.0                           # m of freeboard an ordinary ship keeps when she takes ballast
SINKS = {"heavy_transport", "heavy_transport_open"}            # designs whose deck goes under water on purpose
G = 9.81


def ease(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3 - 2 * u)


def base_name(node: str) -> str:
    """A part's name without the number a second one of its sort gets (``leg_2`` -> ``leg``); a ramp's leaves keep theirs."""
    head, _, last = node.rpartition("_")
    return head if head and last.isdigit() and not (head == "ramp") else node


# ------------------------------------------------------------------------------------------------- how deep she may go

@dataclass
class Limits:
    """``deck`` = how high her free deck stands over the water, ``most`` = how many metres deeper than afloat she may lie, ``why`` in words."""
    deck: float
    most: float
    why: str
    sinks: bool
    free: tuple                     # (x0, x1, y0, y1): where a load may stand
    draught: float = 0.0

    @property
    def over(self) -> float:
        """The most water she may have over her deck (below 0: her deck stays dry)."""
        return self.most - self.deck


def boxes(lay) -> list:
    """[(x0, x1, y0, y1, z0, z1)] of what stands on her deck: house, towers, stores, cranes. Not her hull, drive, deck or a load."""
    return [tuple(float(v) for v in b) for p in lay.puts if p.module.role in ("house", "thing") for b in p.boxes]


def open_deck(lay) -> tuple:
    """(x0, x1, y0, y1, z): the largest free rectangle of her loading deck, between house, towers and what is stored on it."""
    a = lay.areas["main"]
    z, x0, x1 = float(a.z), float(a.x0), float(a.x1)
    B = [b for b in boxes(lay) if b[4] < z + 3.0 and b[5] > z + .05 and b[1] > x0 and b[0] < x1]
    xs = sorted({x0, x1, *(min(max(q, x0), x1) for b in B for q in b[:2])})
    best = (0.0, None)
    for i, p in enumerate(xs):
        for q in xs[i + 1:]:
            at = np.linspace(p, q, 9)
            half = min(float(lay.form.edge(x)) for x in at[1:-1])          # (her corners are round: the ends may stick out a little)
            ys = [-half, half]
            on = [b for b in B if b[0] < q - .05 and b[1] > p + .05]
            ys = sorted({*ys, *(float(np.clip(v, -half, half)) for b in on for v in b[2:4])})
            for c, d in ((c, d) for j, c in enumerate(ys) for d in ys[j + 1:]):
                size = (q - p) * (d - c) * (1.0 if d + c < .3 * half and d + c > -.3 * half else .6)      # rather in the middle than along one side
                if size > best[0] and not any(b[2] < d - .05 and b[3] > c + .05 for b in on):
                    best = (size, (p, q, c, d, z))
    return best[1] or tuple(float(v) for v in lay.free_deck())


def limits(lay) -> Limits:
    x0, x1, y0, y1, z = open_deck(lay) if lay.sp.get("design") in SINKS else (float(v) for v in lay.free_deck())
    deck = z
    draught = float(lay.size().deep)
    if lay.sp.get("design") in SINKS:
        tops = [float(a.z) for a in lay.areas.values() if a.z > z + 2]
        towers = [b[5] for p in lay.puts if p.module.role == "thing" and p.module.id == "casing" for b in map(lambda q: tuple(map(float, q)), p.boxes)]
        low = min([*tops, *([max(towers)] if towers else [])], default=z + 12.0)
        most = min(max(low - MARGIN, deck + 1.0), deck + DEEPEST)
        return Limits(deck, round(most, 2), f"her raised bow and her towers stay {MARGIN:g} m out of the water", True, (x0, x1, y0, y1), draught)
    return Limits(deck, max(round(min(deck - DRY, .35 * draught), 2), 0.0), f"she keeps at least {DRY:g} m of her side out of the water", False, (x0, x1, y0, y1), draught)


# ------------------------------------------------------------------------------------------------- where she lies

def track(n: int, start: float, steps) -> np.ndarray:
    """(n,) a value at pictures 1 … n: ``start``, then for each (f0, f1, to, eased?) of ``steps`` on its way to ``to``."""
    out = np.full(n, float(start))
    f = np.arange(1, n + 1, dtype=float)
    for f0, f1, to, *soft in steps:
        i = min(max(int(f0), 1), n) - 1
        was = out[i]
        u = np.clip((f[i:] - f0) / max(f1 - f0, 1), 0, 1)
        out[i:] = was + (to - was) * (ease(u) if not soft or soft[0] else u)
    return out


def leans(trim, heel) -> np.ndarray:
    """(n, 3, 3): bow up by ``trim`` and port side up by ``heel``, radians."""
    a, b = np.atleast_1d(np.asarray(trim, float)), np.atleast_1d(np.asarray(heel, float))
    a, b = np.broadcast_arrays(a, b)
    ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b)
    o, i = np.zeros_like(ca), np.ones_like(ca)
    P = np.stack([np.stack([ca, o, -sa], -1), np.stack([o, i, o], -1), np.stack([sa, o, ca], -1)], -2)          # about y: x goes up
    R = np.stack([np.stack([i, o, o], -1), np.stack([o, cb, -sb], -1), np.stack([o, sb, cb], -1)], -2)
    return P @ R


def poses(down, trim=0.0, heel=0.0, heave=0.0) -> np.ndarray:
    """(n, 4, 4) her movement: ``down`` metres deeper, leaning (radians) about her middle at the water."""
    down = np.atleast_1d(np.asarray(down, float))
    out = np.tile(np.eye(4), (len(down), 1, 1))
    out[:, :3, :3] = leans(np.broadcast_to(trim, down.shape), np.broadcast_to(heel, down.shape))
    out[:, 2, 3] = np.asarray(heave) - down
    return out


def wave_share(down, up, most: float) -> np.ndarray:
    """How much of the waves' movement she makes: half of it with her deck deep under, none on her legs."""
    return (1 - .5 * np.clip(np.asarray(down, float) / max(most, 1.0), 0, 1)) * (1 - ease(np.asarray(up, float) / .3))


# ------------------------------------------------------------------------------------------------- water on her deck

@dataclass
class Water:
    high: np.ndarray                # (n,) m of water that stands on the deck over the sea, or over the plates once they are out of it
    runs: np.ndarray                # (n,) m³/s that run over each metre of its edge
    wet: np.ndarray                 # (n,) m over her afloat waterline: up to here she has been under water
    shine: np.ndarray               # (n,) 0 … 1 how wet that is still
    out: np.ndarray                 # (n,) m the deck stands out of the water (below 0: under it)


HEAD = .45                          # m of water that stands on the deck at the most when it comes up: a film shows in seconds what takes hours
SCUPPERS = .018                     # m/s of it that her scuppers and freeing ports take: without them the last of it would stand there for minutes


def water(deck: float, S, free, fps: float, rim=None) -> Water:
    """What stands on the deck as it comes up, and how it runs over its edges as over a weir (1.7 h^1.5 m³/s per metre): half of it gone in 3 to 4 s."""
    x0, x1, y0, y1 = free
    C = np.array([[x, y, deck, 1.0] for x in (x0, x1) for y in (y0, y1)])
    z = np.einsum("nij,kj->nki", S, C)[:, :, 2]
    mid, low = z.mean(1), z.min(1)
    n = len(S)
    h, runs, now = np.zeros(n), np.zeros(n), 0.0
    for i in range(n):
        if i and mid[i] > mid[i - 1] + 1e-6 and mid[i] < 0:             # on its way up the water cannot leave at once: it stands a little over the sea
            now = HEAD * float(ease(1 + mid[i] / 1.5))
        elif mid[i] < 0:
            now = max(now - .35 / fps * max(now, .02) ** 1.5 * 3, 0.0)
        else:
            now = max(now - (.35 * now ** 1.5 + SCUPPERS) / fps, 0.0) if now > .006 else 0.0
        h[i], runs[i] = now, 1.7 * now ** 1.5
    # The clear rectangle can stop at a tower, well short of the stern.
    if rim is not None:
        x, y = rim
        low = (S[:, 2, :1] * x - np.abs(S[:, 2, 1:2]) * y).min(1) + S[:, 2, 2] * deck + S[:, 2, 3]
    dip = np.maximum(deck - low / np.maximum(S[:, 2, 2], 1e-6), 0.0)
    wet = np.maximum.accumulate(dip)
    shine, left = np.zeros(n), 0.0
    for i in range(n):
        left = 0.0 if wet[i] < .02 else 1.0 if dip[i] > wet[i] - .02 or mid[i] < 0 else max(left - 1 / (240.0 * fps), .45)
        shine[i] = left
    return Water(h, runs, wet, shine, low)


# ------------------------------------------------------------------------------------------------- a load that comes in afloat

@dataclass
class Load:
    """A load at rest: ``bottom`` = its lowest point's height, ``at`` = its middle seen from above (x, y), ``size`` = (along her, across her), all as
    it stands at home; ``draught`` = how deep it lies afloat; ``bed`` = the height on her it stands on (deck and cribbing)."""
    at: tuple
    size: tuple
    bottom: float
    draught: float
    bed: float


def turned(at, yaw: float, z: float) -> np.ndarray:
    """(4, 4) a movement that turns by ``yaw`` about the upright through ``at`` = ((x, y) before, (x, y) after) and lifts by ``z``."""
    (a, b), c, s = at, math.cos(yaw), math.sin(yaw)
    M = np.eye(4)
    M[:2, :2] = [[c, -s], [s, c]]
    M[:2, 3] = np.asarray(b, float) - M[:2, :2] @ np.asarray(a, float)
    M[2, 3] = z
    return M


def _upright(M) -> np.ndarray:
    """The nearest true movement to a mix of two."""
    U, _s, V = np.linalg.svd(M[:3, :3])
    out = M.copy()
    out[:3, :3] = U @ np.diag([1, 1, np.linalg.det(U @ V)]) @ V
    return out


def carry(S, load: Load, ways, start: tuple | None, free, heave=0.0, beam: float | None = None) -> dict:
    """The load at every picture. ``ways`` = [(first picture, (m, 3) x, y, turn picture by picture)] where tugs take it; ``start`` = (x, y, turn) at the
    first picture (None = at home); ``heave`` = (n,) or a number its own movement on the waves. It floats where its keel is over what stands under it and
    rides on her where it is not. -> {"M": (n, 4, 4) movement from home, "rides": (n,) bool, "stuck": [pictures where a tug wanted it but it stood],
    "scrapes": least water under its keel over her while it was towed (inf = never over her)}"""
    n = len(S)
    inv = np.linalg.inv(S)
    want = np.full((n, 3), np.nan)
    for f, way in ways:
        i = max(int(f), 1) - 1
        m = max(0, min(len(way), n - i))
        want[i:i + m] = np.asarray(way, float)[:m]
    heave = np.broadcast_to(np.asarray(heave, float), (n,))
    home = np.array([*load.at, 0.0])
    at = np.array(start if start is not None else home, float)
    M, rides, stuck, scrapes = np.zeros((n, 4, 4)), np.zeros(n, bool), [], math.inf
    lift = -load.draught - load.bottom                                 # from home to lying in the water
    kept = None
    x0, x1, y0, y1 = free
    hx, hy = load.size[0] / 2, load.size[1] / 2

    def under(i, xy):
        """How far its keel, afloat, is over what it would stand on; inf beside her."""
        p = inv[i] @ np.array([xy[0], xy[1], -load.draught + heave[i], 1.0])
        if not (x0 - hx < p[0] < x1 + hx and y0 - hy < p[1] < y1 + hy):
            return math.inf
        return float(p[2] - load.bed)
    for i in range(n):
        asked = want[i] if np.isfinite(want[i, 0]) else None
        if kept is None and asked is not None:
            at = asked.copy()
        gap = under(i, at)
        if kept is not None and gap > 0:                               # the water takes it
            q = S[i] @ kept
            c = q @ np.array([*load.at, 0, 1.0])
            at = np.array([c[0], c[1], math.atan2(q[1, 0], q[0, 0])])
            kept = None
        if kept is None and gap <= 0:                                  # her deck takes it
            p = inv[i] @ np.array([at[0], at[1], 0, 1.0])
            kept = turned((load.at, p[:2]), at[2], load.bed - load.bottom)
        if kept is not None:
            M[i], rides[i] = S[i] @ kept, True
            if asked is not None and np.hypot(*(asked[:2] - at[:2])) > .02:
                stuck.append(i + 1)
            continue
        A = turned((load.at, at[:2]), at[2], lift + heave[i])
        if gap < .6:                                                   # near her deck it moves with the water she makes
            w = float(ease(1 - gap / .6))
            p = inv[i] @ np.array([at[0], at[1], 0, 1.0])
            B = S[i] @ turned((load.at, p[:2]), at[2], load.bed - load.bottom + gap)
            A = _upright((1 - w) * A + w * B)
        M[i] = A
        if asked is not None:
            scrapes = min(scrapes, gap)
    return {"M": M, "rides": rides, "stuck": stuck, "scrapes": scrapes}


def rides_from(rides) -> int | None:
    """The first picture from which it stays aboard to the end."""
    off = np.nonzero(~np.asarray(rides))[0]
    return None if len(off) and off[-1] == len(rides) - 1 else int(off[-1]) + 2 if len(off) else 1


# ---- the way in

SIDES = ("PORT", "STARBOARD", "ASTERN")
_OUT = {"PORT": (0.0, 1.0), "STARBOARD": (0.0, -1.0), "ASTERN": (-1.0, 0.0)}


def blocked(side: str, spot, size, high: float, boxes_, room: float = .5) -> tuple | None:
    """The first of ``boxes_`` in the way of a load of ``size`` whose keel goes ``high`` over the water at rest, straight in from ``side`` to ``spot``."""
    a, b = size[0] / 2 + room, size[1] / 2 + room
    x0, x1, y0, y1 = spot[0] - a, spot[0] + a, spot[1] - b, spot[1] + b
    far = 1e6
    if side == "PORT":
        y1 = far
    elif side == "STARBOARD":
        y0 = -far
    else:
        x0 = -far
    for q in boxes_:
        if q[5] > high + .05 and q[0] < x1 and q[1] > x0 and q[2] < y1 and q[3] > y0:
            return q
    return None


def choose_side(asked: str, spot, size, high: float, boxes_, near=None) -> str:
    """The side a load comes from: the one asked for, else the free one nearest to where it lies. ValueError in words."""
    if asked in SIDES:
        if blocked(asked, spot, size, high, boxes_) is not None:
            word = {"PORT": "from port", "STARBOARD": "from starboard", "ASTERN": "from astern"}[asked]
            raise ValueError(f"The load cannot come in {word}: her house, a tower or stores stand in its way. Pick another side, or put the load where the way to it is free")
        return asked
    order = list(SIDES)
    if near is not None:
        order.sort(key=lambda s: -float(np.dot(np.asarray(near[:2], float) - np.asarray(spot[:2], float), _OUT[s])))
    for s in order:
        if blocked(s, spot, size, high, boxes_) is None:
            return s
    raise ValueError("Nothing of her deck is free enough for this load: her house and towers stand in its way on every side. Put it on the open part of the deck")


def standing(lay) -> list:
    """``boxes`` and the raised ends of her hull: everything that is in the way of what floats over her deck."""
    z = float(lay.areas["main"].z)
    half = float(lay.beam) / 2
    return boxes(lay) + [(float(a.x0), float(a.x1), -half, half, z, float(a.z)) for a in lay.areas.values() if float(a.z) > z + 2]


def way_in(side: str, spot, size, beam: float, stern: float, start=None, far: float = 60.0, turn: float = 0.0, bow: float | None = None, room: float = 0.0,
           back: bool = False) -> np.ndarray:
    """(m, 3) x, y, turn along the way, half a metre apart: from ``start`` (x, y, turn), else ``far`` metres clear of her, straight in to ``spot``.
    With ``room`` it goes round her, that far off her sides and ends (``bow`` = her foremost x), by the shorter way, ``back`` = by the longer one."""
    u = np.array(_OUT[side])
    half = size[0] / 2 if side == "ASTERN" else size[1] / 2
    edge = (-stern if side == "ASTERN" else beam / 2)                  # how far her hull goes to that side
    spot = np.asarray(spot[:2], float)
    # clear of her: its near side a quarter of its size and 6 m off her
    clear = spot + u * max(edge + half + 6.0 - float(spot @ u), 1.0)
    if start is None:
        first = clear + u * far
        P = np.stack([first, spot])
        yaw0 = turn
    else:
        first, yaw0 = np.asarray(start[:2], float), float(start[2])
        if room > 0:
            box = (stern - room, (bow if bow is not None else -stern) + room, -beam / 2 - room, beam / 2 + room)
            P = _rounded(np.r_[_round_her(first, clear, u, box, back), spot[None]], min(25.0, room / 2))
        else:
            k = max(np.hypot(*(clear - first)) * .5, 1.0)
            t = np.linspace(0, 1, 60)[:, None]
            d0 = clear - first
            d0 = d0 / max(np.hypot(*d0), 1e-6)
            a, b = first + d0 * k * .6, clear + u * k * .6
            P = np.r_[(1 - t) ** 3 * first + 3 * (1 - t) ** 2 * t * a + 3 * (1 - t) * t * t * b + t ** 3 * clear, spot[None]]
    q = np.r_[0.0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    s = np.linspace(0, q[-1], max(int(q[-1] / .5), 2) + 1)
    xy = np.stack([np.interp(s, q, P[:, 0]), np.interp(s, q, P[:, 1])], -1)
    d = math.remainder(turn - yaw0, 2 * math.pi)
    before = max(q[-1] - np.hypot(*(spot - clear)), 1e-6)               # it is turned before it comes over her
    yaw = yaw0 + d * (ease(s / before) if start is not None else np.ones_like(s))
    return np.c_[xy, yaw]


def _round_her(first, clear, u, box, back: bool) -> np.ndarray:
    """Corners from ``first`` to where the way in begins, along the rectangle ``box`` round her."""
    x0, x1, y0, y1 = box
    C = np.array([(x0, y0), (x1, y0), (x1, y1), (x0, y1)])
    L = np.r_[0.0, np.cumsum([x1 - x0, y1 - y0, x1 - x0, y1 - y0])]

    def along(p):
        """How far round the rectangle the point next to ``p`` lies, and that point."""
        to = [(abs(p[1] - y0), 0, p[0] - x0), (abs(p[0] - x1), 1, p[1] - y0), (abs(p[1] - y1), 2, x1 - p[0]), (abs(p[0] - x0), 3, y1 - p[1])]
        _d, i, q = min(to)
        return L[i] + float(np.clip(q, 0, L[i + 1] - L[i]))

    def at(s):
        i = min(int(np.searchsorted(L, s % L[-1], side="right")) - 1, 3)
        return C[i] + (C[(i + 1) % 4] - C[i]) * (s % L[-1] - L[i]) / (L[i + 1] - L[i])
    enter = clear.copy()
    enter[0 if abs(u[0]) > .5 else 1] = (x0 if u[0] < -.5 else x1) if abs(u[0]) > .5 else (y1 if u[1] > 0 else y0)
    a, b, whole = along(first), along(enter), L[-1]
    ahead = (b - a) % whole
    forth = (ahead <= whole / 2) != back
    out = [first]
    if x0 < first[0] < x1 and y0 < first[1] < y1:                       # from close by: straight away from her first
        out.append(at(a))
    if forth:
        out += [at(a + d) for d in sorted((q - a) % whole for q in L[:4]) if 1e-6 < d < ahead]
    else:
        out += [at(a - d) for d in sorted((a - q) % whole for q in L[:4]) if 1e-6 < d < whole - ahead]
    return np.array([*out, enter])


def _rounded(P, r: float) -> np.ndarray:
    """A polyline with its corners cut round, ``r`` metres before and after each."""
    P = np.asarray(P, float)
    P = P[np.r_[True, np.hypot(*np.diff(P, axis=0).T) > .5]]
    out = [P[0]]
    t = np.linspace(0, 1, 9)[:, None]
    for a, b, c in zip(P[:-2], P[1:-1], P[2:]):
        ab, bc = np.hypot(*(b - a)), np.hypot(*(c - b))
        p, q = b + (a - b) * min(r / ab, .45), b + (c - b) * min(r / bc, .45)
        out += list((1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q)
    return np.array([*out, P[-1]])


def leave(off, bend: float, r: float = 13.0) -> tuple:
    """(ahead, to its left, turned by) of a tug that has run ``off`` metres from its place: straight on, or first round a curve of ``bend`` radians."""
    off = np.asarray(off, float)
    if abs(bend) < 1e-6:
        return off, np.zeros_like(off), np.zeros_like(off)
    way = r * abs(bend)
    a, on, sign = np.minimum(off, way) / r, np.maximum(off - way, 0), math.copysign(1.0, bend)
    return r * np.sin(a) + on * np.cos(a), sign * (r * (1 - np.cos(a)) + on * np.sin(a)), sign * a


def touches(P, yaw, size, boxes_, gap: float = 0.0) -> np.ndarray:
    """(m,) does a rectangle of ``size`` at the places ``P`` (m, 2), turned by ``yaw``, lie over one of ``boxes_`` seen from above?"""
    out = np.zeros(len(P), bool)
    c, s = np.cos(yaw), np.sin(yaw)
    a, b = size[0] / 2 + gap, size[1] / 2 + gap
    ex, ey = np.abs(c) * a + np.abs(s) * b, np.abs(s) * a + np.abs(c) * b
    for q in boxes_:
        mx, my, hx, hy = (q[0] + q[1]) / 2, (q[2] + q[3]) / 2, (q[1] - q[0]) / 2, (q[3] - q[2]) / 2
        dx, dy = P[:, 0] - mx, P[:, 1] - my
        out |= (np.abs(dx) < ex + hx) & (np.abs(dy) < ey + hy) & (np.abs(dx * c + dy * s) < a + np.abs(c) * hx + np.abs(s) * hy) & (np.abs(-dx * s + dy * c) < b + np.abs(s) * hx + np.abs(c) * hy)
    return out


def tugs_touch(way, turn: float, spots, tug, boxes_, away: float) -> bool:
    """Does a tug run through ``boxes_`` on the way in, or when it has let go? ``tug`` = (long, wide)."""
    yaw = way[:, 2] - turn
    c, s = np.cos(yaw), np.sin(yaw)
    for x, y, h, bend in spots:
        if touches(np.stack([way[:, 0] + c * x - s * y, way[:, 1] + s * x + c * y], -1), yaw + h, tug, boxes_, 1.0).any():
            return True
        f, w, t = leave(np.linspace(0, away, 60), bend)
        e = yaw[-1] + h
        P = np.stack([way[-1, 0] + c[-1] * x - s[-1] * y + f * math.cos(e) - w * math.sin(e), way[-1, 1] + s[-1] * x + c[-1] * y + f * math.sin(e) + w * math.cos(e)], -1)
        if touches(P, e + t, tug, boxes_, 1.0).any():
            return True
    return False


def plan(asked: str, spot, size, keel: float, boxes_, beam: float, stern: float, bow: float, turn: float, start=None, tugs: int = 0, tug=(14.0, 6.0), deep: float = 1.5,
         down: float = 0.0, away: float = 90.0) -> dict:
    """{"side", "way", "turn", "tugs": [spot of ``tug_spots``], "tight": the tugs have no free way}: the first way in on which neither the load nor a tug
    meets ``boxes_``. ``keel`` = the load's keel over her at rest, ``down`` = how much deeper she lies, ``start`` = (x, y, turn) or None. ValueError in words."""
    choose_side(asked, spot, size, keel, boxes_, start)                 # (says why when no side is free at all)
    sides = [asked] if asked in SIDES else [s for s in SIDES if blocked(s, spot, size, keel, boxes_) is None]
    if start is not None:
        sides.sort(key=lambda s: -float(np.dot(np.asarray(start[:2], float) - np.asarray(spot[:2], float), _OUT[s])))
    high = [q for q in boxes_ if q[5] > keel + .05]
    wet = [q for q in boxes_ if q[5] > down - deep - .5]
    left = None
    for side in sides:
        spots = tug_spots(tugs, side, size, beam, tug[0], spot, wide_t=tug[1], boxes_=wet)
        reach = max([math.hypot(size[0], size[1]) / 2, *(math.hypot(x, y) + tug[0] / 2 for x, y, _h, _b in spots)]) + 8.0
        for room, back in ((0.0, False), (reach, False), (reach, True)) if start is not None else ((0.0, False),):
            way = way_in(side, spot, size, beam, stern, start, turn=turn, bow=bow, room=room, back=back)
            if touches(way[:, :2], way[:, 2] - turn, size, high).any():
                continue
            got = {"side": side, "way": way, "turn": turn, "tugs": spots, "tight": tugs_touch(way, turn, spots, tug, wet, away)}
            if not got["tight"]:
                return got
            left = left or got
    if left is None:
        raise ValueError("There is no way for the load from where it lies to her deck that is clear of her house and her towers: put it further away from her, beside her deck")
    return left


def timed(way, frames: int, slow: float = .35) -> np.ndarray:
    """(frames + 1, 3) the way picture by picture: it sets off gently, comes in slower than it set off and stops."""
    way = np.asarray(way, float)
    q = np.r_[0.0, np.cumsum(np.hypot(*np.diff(way[:, :2], axis=0).T))]
    u = np.linspace(0, 1, max(int(frames), 1) + 1)
    v = np.interp(u, [0, .12, .45, .9, 1.0], [0.0, 1.0, 1.0, slow, 0.0])
    s = np.r_[0.0, np.cumsum(.5 * (v[1:] + v[:-1]))]
    s = s / max(s[-1], 1e-9) * q[-1]
    return np.stack([np.interp(s, q, way[:, k]) for k in range(3)], -1)


def tug_spots(n: int, side: str, size, beam: float, tug: float, spot, wide_t: float = 6.0, boxes_=()) -> list:
    """[(x, y, heading, how much it turns when it leaves)] of ``n`` tugs round a load, from its middle: the first ones ahead on a line, the others behind it,
    holding back. ``spot`` = where the load will stand on her: the tugs ahead lie clear of her other side by then. In over the stern they stay short of
    what stands before them (``boxes_``) and leave over her sides; without room for that all of them are behind the load."""
    u = -np.array(_OUT[side])                                           # the way in
    w = np.array([-u[1], u[0]])
    half, wide = (size[0] / 2, size[1] / 2) if side == "ASTERN" else (size[1] / 2, size[0] / 2)
    ahead, front = half + tug / 2 + 25.0, (n + 1) // 2
    if side != "ASTERN":
        ahead = max(ahead, beam / 2 - float(np.asarray(spot[:2]) @ u) + tug / 2 + 6.0)
    else:
        room = min((q[0] for q in boxes_ if q[0] > spot[0]), default=1e6) - spot[0] - half
        line = min(25.0, room - tug - 16.0)
        ahead, front = half + tug / 2 + line, front if line >= 6 else 0
    out = []
    for k in range(n):
        lead = k < front
        i, many = (k, front) if lead else (k - front, n - front)
        off = 0.0 if many == 1 else (i - (many - 1) / 2) * max(min(1.1 * wide, 45.0, (2 * wide - wide_t) / (many - 1)), wide_t + 4.0)
        p = u * (ahead if lead else -(half + tug / 2 + 18.0)) + w * off
        look = u if lead else -u
        bend = math.copysign(math.pi / 2, off if off else 1.0) if lead and side == "ASTERN" else 0.0
        out.append((float(p[0]), float(p[1]), math.atan2(look[1], look[0]), bend))
    return out


def held_back(spots, start, long: float, wide: float, half: float, hull, gap: float = 3.0) -> tuple:
    """(how much nearer to the load each tug waits while she is still up, is there room at all?): a load that starts close beside her leaves no place for the
    tugs ahead of it. ``start`` = (x, y, turn) of its middle, ``half`` = from there to its edge on their way, ``hull`` = (x0, x1, y0, y1)."""
    out, room = [], True
    c, s = math.cos(start[2]), math.sin(start[2])
    t = np.linspace(-long / 2, long / 2, 9)
    for x, y, h, _bend in spots:
        e = h + start[2]
        u, v = np.array([math.cos(e), math.sin(e)]), np.array([-math.sin(e), math.cos(e)])
        p = np.array([start[0] + c * x - s * y, start[1] + s * x + c * y])
        most = max(math.hypot(x, y) - long / 2 - half - 4.0, 0.0)
        for back in np.arange(0.0, 400.0, .5):
            Q = np.concatenate([p + u * (t - back)[:, None] + v * q for q in (-wide / 2, 0.0, wide / 2)])
            if not ((Q[:, 0] > hull[0] - gap) & (Q[:, 0] < hull[1] + gap) & (Q[:, 1] > hull[2] - gap) & (Q[:, 1] < hull[3] + gap)).any():
                break
        room &= back <= most
        out.append(float(min(back, most)))
    return out, bool(room)


def to_bed(values: dict, moves: dict, points: dict, depth: float) -> dict:
    """The parts' ``values`` {part: (stowed, at work)} with every pipe's head on a seabed ``depth`` under her water line: the joint that lets the pipe
    down is turned as far as that takes, at most to its stop. ``moves`` = {part: (hinge, move, part it rides on)}, ``points`` = {part: (m, 3) on her}."""
    def chain(n):
        out = [n]
        while moves[out[0]][2] in moves and moves[out[0]][2] in values:
            out.insert(0, moves[out[0]][2])
        return out
    out = dict(values)
    for n in values:
        ride = chain(n)
        if _get(moves[n][1], "how") != "turn" or len(ride) < 2 or abs(values[n][1]) < 1 or any(_get(moves[q][1], "how") == "turn" and abs(values[q][1]) >= 1 for q in ride[:-1]):
            continue
        rest = [chain(q) for q in values if n in chain(q) and q in points]
        way = math.copysign(1.0, values[n][1])
        stop = float(_get(moves[n][1], "hi" if way > 0 else "lo"))

        def low(a):
            z = np.inf
            for c in rest:
                A = np.eye(4)
                for q in c:
                    A = A @ moved(moves[q][1], moves[q][0], a if q == n else values[q][1])[0]
                z = min(z, float((points[c[-1]] @ A[2, :3]).min() + A[2, 3]))
            return z
        a, b = 0.0, stop
        if not rest or low(b) > -depth:
            out[n] = (values[n][0], b if rest else values[n][1])
            continue
        if low(a) > -depth:
            for _ in range(30):
                m = (a + b) / 2
                a, b = (m, b) if low(m) > -depth else (a, m)
        out[n] = (values[n][0], a)
    return out


# ------------------------------------------------------------------------------------------------- her parts that work

@dataclass
class Work:
    """Parts that do one thing together: ``values`` = {part: (at rest or stowed, at work)}, ``when`` = {part: (from, to)} its share of the step."""
    id: str
    title: str
    kind: str
    values: dict = field(default_factory=dict)
    when: dict = field(default_factory=dict)

    def at(self, share, node: str):
        a, b = self.values[node]
        lo, hi = self.when.get(node, (0.0, 1.0))
        return a + (b - a) * ease((np.asarray(share, float) - lo) / max(hi - lo, 1e-6))


def _get(m, k, usual=None):
    return m.get(k, usual) if isinstance(m, dict) else getattr(m, k, usual)


def _far(m) -> float:
    lo, hi = float(_get(m, "lo", 0)), float(_get(m, "hi", 0))
    return lo if abs(lo) > abs(hi) else hi


def works(moves: dict) -> list:
    """Her works from her parts ({name: a ``Move`` or its fields}). A part that turns without end (propeller, radar) is none."""
    free = {n: m for n, m in moves.items() if not _get(m, "free") and base_name(n).partition("_")[0] not in ("rudder", "thruster", "pod", "search", "radar", "drive", "jet", "door", "engine")
            and "Thruster" not in (_get(m, "title") or "") and "Pod" != _get(m, "title")}
    out, used = [], set()

    def tail(n, base):
        return n[len(base):] if n.startswith(base) else ""

    def take(id_, title, kind, values, when=None):
        out.append(Work(id_, title, kind, values, when or {}))
        used.update(values)
    leaves = [n for n in ("ramp_1", "ramp_2", "ramp_3") if n in free]
    if "ramp_1" in leaves:
        down = float(_get(free["ramp_1"], "hi")) > 1                     # (a ship chosen with her ramp down is drawn so: 0 is on the quay, the other end is up)
        ends = {n: (0.0, 0.0) if n == "ramp_3" else (_far(free[n]), 0.0) if down else (0.0, _far(free[n])) for n in leaves}
        take("ramp", "Ramp", "ramp", ends, {"ramp_1": (0, 1.0), "ramp_2": (.1, .8), "ramp_3": (.6, 1.0)})
    for n in sorted(free):
        if n in used:
            continue
        m, b = free[n], base_name(n)
        t = _get(m, "title") or n
        if n == "side_ramp" or b == "side_ramp":
            take(n, "Side ramp", "ramp", {n: (_far(m), 0.0) if float(_get(m, "hi")) > 1 else (0.0, _far(m))})
        elif b in ("ramp", "bow_door", "stern_ramp"):
            take(n, t, "ramp", {n: (0.0, _far(m) * (.92 if _get(m, "how") == "turn" else 1))})
    legs = sorted(n for n in free if base_name(n) == "leg")
    if legs:
        take("legs", "Legs", "legs", {n: (0.0, float(_get(free[n], "lo"))) for n in legs})
    for slew in sorted(n for n in free if base_name(n) == "gangway_slew"):
        end = tail(slew, "gangway_slew")
        parts = [slew, "gangway_rise" + end, "gangway_out" + end]
        if all(p in free for p in parts):
            take("gangway" + end, "Gangway" + (f" {end[1:]}" if end else ""), "gangway", {p: (0.0, 0.0) for p in parts})
    slews = sorted((n for n in free if n not in used and base_name(n).endswith("_slew")), key=lambda n: (len(n), n))
    for k, slew in enumerate(slews):
        stem, end = base_name(slew)[:-5], slew[len(base_name(slew)):]
        parts = {slew: (0.0, 0.0)}
        when = {slew: (.35, 1.0)}
        for more, share in (("_boom", .62), ("_jib", .30)):
            n = stem + more + end
            if n in free:
                parts[n], when[n] = (0.0, share * float(_get(free[n], "hi"))), (0.0, .7) if more == "_boom" else (.3, 1.0)
        take(slew.replace("_slew", ""), "Crane" + (f" {k + 1}" if len(slews) > 1 else ""), "crane", parts, when)
    pipe = [n for n in free if n not in used and (n.startswith("pipe") or "pipe" in (_get(free[n], "title") or "").lower() or "draghead" in (_get(free[n], "title") or "").lower())]
    if pipe:
        values, when = {}, {}
        for n in pipe:
            m, t = free[n], (_get(free[n], "title") or n).lower()
            lo, hi = float(_get(m, "lo")), float(_get(m, "hi"))
            if "frame" in t or "over the side" in t:
                values[n], when[n] = (lo, hi if "over" in t else lo + .9 * (hi - lo)), (0.0, .35)
            elif "down" in t:
                values[n], when[n] = (lo, hi), (.35, .65)
            elif "slope" in t:
                values[n], when[n] = (0.0, lo + .62 * (hi - lo)), (.6, 1.0)
            else:
                values[n], when[n] = (0.0, 0.0), (.6, 1.0)
        take("pipe", "Dredge pipe", "pipe", values, when)
    hatch = sorted(n for n in free if n not in used and n.startswith("hatch"))
    if hatch:
        many = max(len({n.split("_")[1] for n in hatch}), 1)
        rows = sorted({n.split("_")[1] for n in hatch}, key=lambda q: int(q) if q.isdigit() else 0)
        wide = 1.0 if many == 1 else .5
        when = {n: ((1 - wide) * rows.index(n.split("_")[1]) / max(many - 1, 1), (1 - wide) * rows.index(n.split("_")[1]) / max(many - 1, 1) + wide) for n in hatch}
        take("hatches", "Hatches", "hatches", {n: (0.0, _far(free[n])) for n in hatch}, when)
    for n in sorted(free):
        if n in used or _get(free[n], "on", "body") not in ("body", "", None) and _get(free[n], "on") in used:
            continue
        lo, hi = float(_get(free[n], "lo", 0)), float(_get(free[n], "hi", 0))
        if hi - lo > 1e-6 and not (lo <= -170 and hi >= 170):
            take(n, _get(free[n], "title") or n.replace("_", " ").capitalize(), "other", {n: (0.0, _far(free[n]))})
    return out


def turn_of(axis, angle) -> np.ndarray:
    """(…, 3, 3) turned by ``angle`` (radians, any shape) about ``axis``."""
    a = np.asarray(axis, float)
    x, y, z = a / np.linalg.norm(a)
    K = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    s, c = np.sin(angle)[..., None, None], (1 - np.cos(angle))[..., None, None]
    return np.eye(3) + s * K + c * (K @ K)


def moved(move, at, value) -> np.ndarray:
    """(n, 4, 4) what a part's value does to it on the part it rides on; ``at`` = its hinge there."""
    v = np.atleast_1d(np.asarray(value, float))
    out = np.tile(np.eye(4), (len(v), 1, 1))
    at, axis = np.asarray(at, float), np.asarray(_get(move, "axis"), float)
    if _get(move, "how") == "slide":
        out[:, :3, 3] = v[:, None] * axis / np.linalg.norm(axis)
    else:
        R = turn_of(axis, np.radians(v))
        out[:, :3, :3], out[:, :3, 3] = R, at - np.einsum("nij,j->ni", R, at)
    return out


# ------------------------------------------------------------------------------------------------- legs

def jack(n: int, steps, drop: float, lo: float) -> tuple:
    """((n,) the legs' slide, (n,) metres her hull stands out of the water, said). ``steps`` = [(f0, f1, metres out of the water)]; ``drop`` = metres from
    the feet to the seabed as she floats; ``lo`` = as far as a leg slides. Feet down first, then the hull goes up; back in the other order. Legs that are
    too short go down as far as they can and lift nothing."""
    legs, up, said = np.zeros(n), np.zeros(n), []
    now, out = 0.0, False
    reach = -lo - drop
    short = reach < 0
    if short:
        said.append(f"her legs are {-reach:.0f} m too short for the water there: they end over the seabed and lift nothing")
        reach, drop = 0.0, -lo
    for f0, f1, air in steps:
        i = min(max(int(f0), 1), n) - 1
        go = air > 0
        if air > reach + .01:
            if not short:
                said.append(f"her legs reach {reach:.1f} m out of the water there, not {air:.1f} m")
            air = reach
        u = np.clip((np.arange(i + 1, n + 1) - f0) / max(f1 - f0, 1), 0, 1)
        if not out and not go:
            continue
        if not out:
            down, rise = ease(u / .5), ease((u - .52) / .48)
        elif not go:
            down, rise = 1 - ease((u - .5) / .5), 1 - ease(u / .48)
        else:
            down, rise = np.ones_like(u), None
        h = now + (air - now) * ease(u) if rise is None else max(now, air) * rise
        up[i:], legs[i:] = h, -drop * down - h
        now, out = air if go else 0.0, go
    return legs, up, said


# ------------------------------------------------------------------------------------------------- a gangway that holds still

def reach(moves, hinges, tip, goals, first=None, rounds: int = 25) -> tuple:
    """((n, 3) slew, rise, out; (n,) metres its tip is from where it should be). ``moves`` = the three, each riding on the one before; ``hinges`` on the
    ship; ``tip`` = its tip at rest, ``goals`` (n, 3) where it should be, all on the ship. Kept within the moves' ends."""
    goals = np.atleast_2d(np.asarray(goals, float))
    n = len(goals)
    lo = np.array([float(_get(m, "lo")) for m in moves])
    hi = np.array([float(_get(m, "hi")) for m in moves])
    tip4 = np.array([*tip, 1.0])

    def at(v):
        M = np.tile(np.eye(4), (len(v), 1, 1))
        for k, m in enumerate(moves):
            M = M @ moved(m, hinges[k], v[:, k])
        return np.einsum("nij,j->ni", M, tip4)[:, :3]
    best, miss = None, np.full(n, np.inf)
    a0, b0 = tip4[:2] - np.asarray(hinges[0])[:2], goals[:, :2] - np.asarray(hinges[0])[:2]
    guess = np.degrees(np.arctan2(b0[:, 1], b0[:, 0]) - math.atan2(a0[1], a0[0]))
    guess = (guess + 180) % 360 - 180
    for start in ([guess] if first is None else [np.full(n, float(first[0])), guess]):
        v = np.clip(np.stack([start, np.full(n, np.clip(0, lo[1], hi[1])), np.full(n, np.clip(0, lo[2], hi[2]))], -1), lo, hi)
        step = np.array([.01, .01, .001])
        for _ in range(rounds):
            e = goals - at(v)
            J = np.stack([(at(v + step * (np.arange(3) == k)) - at(v - step * (np.arange(3) == k))) / (2 * step[k]) for k in range(3)], -1)
            d = np.linalg.solve(np.einsum("nki,nkj->nij", J, J) + 1e-9 * np.eye(3), np.einsum("nki,nk->ni", J, e)[..., None])[..., 0]
            v = np.clip(v + np.clip(d, [-25, -10, -4], [25, 10, 4]), lo, hi)
            if np.abs(d).max() < 1e-7:
                break
        off = np.linalg.norm(goals - at(v), axis=1)
        if best is None:
            best, miss = v, off
        else:
            better = off < miss - 1e-6
            best, miss = np.where(better[:, None], v, best), np.where(better, off, miss)
    return best, miss
