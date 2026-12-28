"""Supports changed by hand (task 0889d, round 2; no Blender): which are the user's own, the height each finds by itself, what each carries.

``Sup`` = one support: its ``Piece``, ``mine`` (placed or changed by the user), ``set`` = the sizes and materials he typed for this one (nothing in it = by itself),
``auto`` = the sizes it was proposed with, ``home`` = where the app had put it, (kind, x, y) from the load's zero.

``settle(shape, at, lay, sups, top, body)`` gives every support the height and the slope it needs where it stands now and says in ``said`` what is wrong with one.
``merge(auto, own, gone, at)`` = a new proposal with the user's own ones in it. ``share(sups, tonnes, cog, lay)`` = the tonnes on each and what it may carry."""
from __future__ import annotations

import math
from dataclasses import dataclass, field, replace

import numpy as np

from . import heavy_materials as M, heavy_supports as S
from .heavy_supports import Piece

BEAMS, TUBES = ("cross", "along"), ("saddle", "cradle")
HOLDS = ("stool", "tower", "trestle", *TUBES)                          # these touch the load
TITLES = {"stool": "Stool", "cross": "Beam across", "along": "Beam along", "saddle": "Saddle", "cradle": "Cradle", "trestle": "Trestle", "tower": "Jacking tower"}
#: what can be typed for each kind: (key, label, smallest, largest)
SIZES = {
    "stool": (("high", "Height", .02, 8.0), ("long", "Length", .10, 3.0), ("wide", "Width", .10, 3.0), ("head", "Size of the top", .08, 2.0), ("cap", "Top layer", .005, .5)),
    "tower": (("high", "Height", .7, 15.0), ("head", "Size of the top", .1, 2.0), ("cap", "Top layer", .005, .5)),
    "trestle": (("high", "Height", .3, 6.0), ("long", "Length", .3, 4.0), ("wide", "Width", .3, 4.0)),
    "cross": (("high", "Height", .10, 1.5), ("long", "Length", .5, 24.0), ("wide", "Width", .08, 2.4)),
    "saddle": (("long", "Length", .2, 6.0), ("wide", "Width", .4, 12.0)),
    "cradle": (("long", "Length", .2, 6.0), ("wide", "Width", .4, 12.0), ("head", "Size of the pads", .1, 3.0)),
}
SIZES["along"] = SIZES["cross"]
TOWERS = {str(q[0]): q[0] for q in S.TOWERS}
NEAR = 1.3                              # a proposal this near to where one was moved from or taken away is that one
CLOSE = .010                            # m: it touches the load


@dataclass
class Sup:
    piece: Piece
    mine: bool = False
    set: dict = field(default_factory=dict)
    auto: dict = field(default_factory=dict)
    home: tuple | None = None
    said: str = ""
    share: float = 0.0                  # tonnes on it
    can: float = 0.0                    # tonnes it may carry; inf = nothing lies on it
    key: object = None                  # the caller's
    wider: float = 0.0                  # the side it needs to carry its share (``work``)

    def __post_init__(self):
        self.auto = dict(self.auto or self.piece.size)

    @property
    def kind(self):
        return self.piece.kind

    def top_y(self) -> float:
        """Where its top is, across: a leaning one's foot stands beside it."""
        return self.piece.at[1] + self.piece.size.get("lean", 0.0)


# --------------------------------------------------------------------------------------------- one at a time
def _off(cm: float) -> str:
    return f"{abs(cm) * 100:.0f} cm" if abs(cm) >= .02 else f"{abs(cm) * 1000:.0f} mm"


def round_at(shape, x, y, across=True):
    """The round underside over a place, a tube lying along the bed (``across`` False: across it): (radius, its middle's (x, y), height of its middle) or None."""
    i, j = (int(v) for v in shape.cell(x, y))
    if not (0 <= i < shape.n[0] and 0 <= j < shape.n[1]):
        return None
    line, k, zero = (shape.low[i], j, shape.lo[1]) if across else (shape.low[:, j], i, shape.lo[0])
    if not np.isfinite(line[k]):
        return None
    step = shape.step
    a = b = k
    while a > 0 and np.isfinite(line[a - 1]) and abs(line[a - 1] - line[a]) < 3.5 * step + .02:
        a -= 1
    while b < len(line) - 1 and np.isfinite(line[b + 1]) and abs(line[b + 1] - line[b]) < 3.5 * step + .02:
        b += 1
    z, v = line[a:b + 1], zero + (np.arange(a, b + 1) + .5) * step
    if len(z) < 7:
        return None
    c, w = v[int(np.argmin(z))], (v[-1] - v[0]) / 2 + step / 2
    flat = z < z.min() + 1e-3
    if np.ptp(v[flat]) < .3 * w:
        c = float(v[flat].mean())
    for f in (.72, .5, .34):
        use = np.abs(v - c) < f * w
        if use.sum() < 7:
            break
        A = np.stack([2 * v[use], 2 * z[use], np.ones(use.sum())], 1)
        (m, h, q), *_ = np.linalg.lstsq(A, v[use] ** 2 + z[use] ** 2, rcond=None)
        r = math.sqrt(max(0.0, q + m * m + h * h))
        off = np.abs(np.hypot(v[use] - m, z[use] - h) - r).mean()
        if .10 < r < 12 and h > z[use].min() + .5 * r and off < .012 * r + .2 * step and np.ptp(v[use]) > .8 * r:
            return (r, (x, float(m)) if across else (float(m), y), float(h))
    return None


def _beam_size(sup, body) -> dict:
    s = dict(sup.auto)
    s.setdefault("high", .40), s.setdefault("wide", .30), s.setdefault("wood", S.WOOD)
    if body not in M.METAL and "wide" not in sup.set and "section" not in sup.set:
        s["wide"] = max(s["wide"], .60 if body == "mats" else .40)     # wood needs more of it
    for k in ("web", "fl"):
        s.pop(k, None)
    if body in M.METAL and sup.set.get("section") in M.SECTIONS:
        s["high"], s["wide"], s["web"], s["fl"] = M.SECTIONS[sup.set["section"]]
    return {**s, **{k: sup.set[k] for k in ("high", "wide", "long") if k in sup.set}}


def _on_bed(lay, x, y) -> bool:
    x0, x1, half, _z = lay.free()
    return x0 - .05 <= x <= x1 + .05 and abs(y) <= half + .05


def _beam(sup, lay, z_bed, alongs, body) -> tuple:
    p = sup.piece
    size = {**_beam_size(sup, body), "body": body}
    z, said = z_bed, ""
    if p.kind == "cross":
        half = size["long"] / 2
        for q in alongs:
            u = [S.along_of(q, *_end(p, t * half)) for t in np.linspace(-1, 1, 41)]
            if any(abs(a) <= q.size["long"] / 2 and abs(b) <= q.size["wide"] / 2 for a, b in u):
                z = max(z, q.at[2] + q.size["high"] + q.size["wood"])
    if not any(_on_bed(lay, *_end(p, t * size["long"] / 2, p.kind)) for t in np.linspace(-1, 1, 21)):
        said = "lies beside the bed: nothing holds it"
    elif p.kind == "cross" and z == z_bed and abs(math.sin(p.turn)) < .05:
        near = min((abs(p.at[0] - x) for x in S.cross_places(lay)), default=0.0)
        if near > .15 + size["wide"] / 2:
            said = f"lies {_off(near)} beside a cross member of the bed"
    return replace(p, at=(p.at[0], p.at[1], round(z, 4)), size=size), said


def _end(p, u, kind=None) -> tuple:
    a = p.turn + (math.pi / 2 if (kind or p.kind) == "cross" else 0.0)
    return p.at[0] + u * math.cos(a), p.at[1] + u * math.sin(a)


def _straight(turn: float) -> bool:
    """Is it as good as not turned (or half a turn)?"""
    return abs(math.sin(turn)) < .02


def _stool_like(sup, shape, at, lay, beams, z_bed, top, body) -> tuple:
    p, t = sup.piece, sup.set
    x, y = p.at[0], sup.top_y()
    head = t.get("head")
    half = .48 * head if head else None
    z0, on = S.carrier_under(beams, x, p.at[1], z_bed)
    b = shape_room(on, lay)
    new = S.stool(shape, at, x, y, z0, top, sup.auto.get("tube", False), b, True, half, p.kind == "stool" and _straight(p.turn) and body in M.METAL and "high" not in t)
    if new is not None and abs(new.at[1] - p.at[1]) > 1e-3:            # it leans: its foot may stand on something else
        z1, on1 = S.carrier_under(beams, x, new.at[1], z_bed)
        if abs(z1 - z0) > 1e-4:
            again = S.stool(shape, at, x, y, z1, top, sup.auto.get("tube", False), shape_room(on1, lay), True, half, False)
            new, z0, on = (again, z1, on1) if S.carrier_under(beams, x, y, z_bed)[0] == z1 else (S.stool(shape, at, x, y, z0, top, False, b, True, half, False), z0, on)
    said, need = "", None
    foot_y = y if new is None or not new.size.get("lean") else new.at[1]
    if new is not None and not sup.mine and p.kind != "trestle" and new.kind != p.kind and (new.kind == "tower" or new.size["high"] < .9):
        p = replace(p, kind=new.kind)                                  # (the app's own one: the kind follows the height)
    low = shape.under(x - at[0], y - at[1], half) if new is None else None
    if low is not None:                                                # there is a face, but hardly any room under it
        room = at[2] + low["z"] - z0
        size = {**sup.auto, "sx": 0.0, "sy": 0.0, "lean": 0.0, "high": round(max(.02, room), 4)}
        said = "" if room >= .03 else f"has {_off(max(0.0, room))} of room: the load goes into it" if room < 1 else "would stand higher than one is made"
        need = size["high"]
    elif new is None:
        said = "has nothing of the load above it"
        size = {**sup.auto, "sx": 0.0, "sy": 0.0, "lean": 0.0, **{k: v for k, v in p.size.items() if k == "high"}}
    else:
        size, need = dict(new.size), new.size["high"]
    if on is None and not _on_bed(lay, x, foot_y):
        said = "stands beside the bed: nothing is under it"
    if p.turn and (size.get("sx") or size.get("sy")):
        c, s, sx, sy = math.cos(p.turn), math.sin(p.turn), size["sx"], size["sy"]
        size["sx"], size["sy"] = round(sx * c + sy * s, 4), round(sy * c - sx * s, 4)
    if "high" in t:
        if need is not None and not said:
            d = need - t["high"]
            said = f"ends {_off(d)} below the load: it carries nothing" if d > CLOSE else f"is {_off(d)} too high: it goes into the load" if d < -CLOSE else ""
        size["high"] = t["high"]
    h = size["high"]
    if p.kind == "stool":
        size.setdefault("d", shape.foot), size.setdefault("tube", False)
        size["d"] = t.get("wide", max(shape.foot if h < 1.6 else .54, sup.wider))
        if body not in M.METAL and "wide" not in t:
            size["d"] = max(size["d"], .60 if h > .9 else .50) if shape.foot > .4 else size["d"]
        size.pop("dx", None)
        if "long" in t and abs(t["long"] - size["d"]) > 1e-4:
            size["dx"] = t["long"]
            size["tube"] = False
        size = {k: size[k] for k in ("high", "d", "sx", "sy", "lean", "tube", "dx") if k in size}
    elif p.kind == "tower":
        size = {"high": h, "tonnes": TOWERS.get(t.get("section"), 127 if h <= 5.5 else 254), "sx": size.get("sx", 0.0), "sy": size.get("sy", 0.0)}
        if h < .7 and not said:
            said = "is lower than a jacking tower is made: choose a stool here"
            size["high"] = max(h, .7)
    else:
        size = {"high": h, "wide": t.get("wide", .8), "long": t.get("long", .8)}
        if h < .35 and not said:
            said = "is lower than a trestle is made: choose a stool here"
            size["high"] = max(h, .3)
    size.update({k: t[k] for k in ("head", "cap") if k in t})
    size.update(top=top, body=body)
    return replace(p, at=(p.at[0], round(foot_y, 4), round(z0, 4)), size=size), said


def shape_room(on, lay) -> tuple:
    """Where the foot of a leaning stool may stand: on its beam, else on the bed."""
    if on is not None and on.kind == "cross" and _straight(on.turn):
        h = on.size["long"] / 2 - .25
        return on.at[1] - h, on.at[1] + h
    half = lay.free()[2]
    return -half + .2, half - .2


def _tube_like(sup, shape, at, beams, z_bed, top, body) -> tuple:
    p, t = sup.piece, sup.set
    across = abs(math.cos(p.turn)) > .7
    got = round_at(shape, p.at[0] - at[0], p.at[1] - at[1], across)
    if got is None:                                                    # it was put beside the lowest line: a tube over the whole load tells it too
        fn = shape.tube() if across else None
        if fn is not None and abs(p.at[0] - at[0]) < shape.long / 2:
            r, h = fn(p.at[0] - at[0])
            got = (r, (p.at[0] - at[0], 0.0), h) if abs(p.at[1] - at[1]) < r else None
    if got is None:
        z0, on = S.carrier_under(beams, p.at[0], p.at[1], z_bed)       # as high as the room there is
        got = shape.under(p.at[0] - at[0], p.at[1] - at[1], .2)
        r = .8
        size = {"wood": S.WOOD, "long": .8, "wide": 1.36, "r": r, "up": round(max(r + .15, min(r + .45, at[2] + got["z"] - z0 if got else 9.0)), 4), **{k: t[k] for k in ("long", "wide") if k in t}, "top": top, "body": body}
        size["base"] = round(max(.05, size["up"] - r - size["wood"] - .07), 4)
        return replace(p, at=(p.at[0], p.at[1], round(z0, 4)), size=size), "has nothing round above it: choose a stool here"
    r, (cx, cy), h = got
    x, y = (p.at[0], cy + at[1]) if across else (cx + at[0], p.at[1])  # it always lies under the middle of the tube
    z0, on = S.carrier_under(beams, x, y, z_bed)
    size = {**sup.auto, **{k: p.size[k] for k in ("wood",) if k in p.size}}
    size.setdefault("wood", S.WOOD)
    if on is not None:                                                 # on a beam: short, and no wider than it needs
        size["long"], size["wide"] = max(.5, on.size["wide"] + .1), min(size.get("wide", 9.0), max(.8, 1.7 * r))
    size.setdefault("long", 1.7), size.setdefault("wide", max(.8, 1.7 * r))
    size.update({k: t[k] for k in ("long", "wide") if k in t})
    size.pop("pad", None)
    if "head" in t and p.kind == "cradle":
        size["pad"] = t["head"] / 2
    up = at[2] + h - z0
    room = up - r - size["wood"]
    size.update(r=round(r, 4), up=round(up, 4), top=top, body=body)
    size.pop("base", None)
    if room < .38 + .07:
        size["base"] = round(max(.05, room - .07), 4)
    said = f"has {_off(max(0, room + size['wood']))} of room under the tube: it goes into it" if room < .08 else ""
    return replace(p, at=(round(x, 4), round(y, 4), round(z0, 4)), size=size), said


def materials(sup, top, body) -> tuple:
    """(the layer on top, the body) of one support: his own, else the one for all; steel where that cannot be."""
    b = sup.set.get("body", body)
    return sup.set.get("top", top), b if b in M.BODIES and M.may(sup.kind, b) else "steel"


def settle(shape, at, lay, sups, top="timber", body="steel") -> list:
    """Every support as it has to be where it stands. The same objects, changed. Beams first: the others stand on them."""
    z_bed = lay.free()[3]
    alongs, beams = [], []
    for kinds in (("along",), ("cross",)):
        for q in sups:
            if q.kind in kinds:
                q.piece, q.said = _beam(q, lay, z_bed, alongs, materials(q, top, body)[1])
                beams.append(q.piece)
                if q.kind == "along":
                    alongs.append(q.piece)
    for q in sups:
        a, b = materials(q, top, body)
        if q.kind in TUBES:
            q.piece, q.said = _tube_like(q, shape, at, beams, z_bed, a, b)
        elif q.kind in HOLDS:
            q.piece, q.said = _stool_like(q, shape, at, lay, beams, z_bed, a, b)
    return sups


# --------------------------------------------------------------------------------------------- what each carries
def riders(sups, beam) -> list:
    """The supports that stand on a beam."""
    beams = [q.piece for q in sups if q.kind in BEAMS]
    out = []
    for q in sups:
        if q.kind in HOLDS and S.carrier_under(beams, q.piece.at[0], q.piece.at[1], -1e9)[1] is beam.piece:
            out.append(q)
    return out


def _holds_of(p, lay, alongs) -> list:
    """[(from, to)] along a beam: where something carries it."""
    out = []
    n = 161
    half = p.size["long"] / 2
    u = np.linspace(-half, half, n)
    low = [q for q in alongs if q is not p and p.at[2] > q.at[2] + 1e-3]
    x0, x1 = lay.free()[:2]
    trains = [(c - lay.t.width / 2, c + lay.t.width / 2) for c in lay.ys] + ([(lay.half_y - lay.half_wide / 2, lay.half_y + lay.half_wide / 2)] if lay.has_half else [])
    on = []
    for v in u:
        x, y = _end(p, v)
        if low:
            on.append(any(abs(a) <= q.size["long"] / 2 and abs(b) <= q.size["wide"] / 2 for q in low for a, b in [S.along_of(q, x, y)]))
        else:
            on.append(x0 <= x <= x1 and any(a <= y <= b for a, b in trains))
    start = None
    for k, ok in enumerate([*on, False]):
        if ok and start is None:
            start = k
        elif not ok and start is not None:
            out.append((float(u[start]), float(u[k - 1])))
            start = None
    return out


def share(sups, tonnes: float, cog, lay) -> None:
    """The tonnes on every support: a stiff load on supports that all give alike; one that would have to pull carries nothing. A beam carries what stands on it."""
    on = [q for q in sups if q.kind in HOLDS and not q.said.startswith(("ends", "has nothing", "stands beside"))]
    for q in sups:
        q.share = 0.0
        q.can = M.carries(q.piece)[0] if q.kind in HOLDS else math.inf
    while on:
        P = np.array([(q.piece.at[0] - cog[0], q.top_y() - cog[1]) for q in on])
        A = np.concatenate([np.ones((1, len(on))), P.T])
        f = np.linalg.pinv(A, rcond=1e-6) @ np.array([tonnes, 0.0, 0.0])
        if f.min() > -1e-6 * tonnes or len(on) == 1:
            f = np.maximum(f, 0)
            f = f * (tonnes / f.sum()) if f.sum() > 0 else f
            for q, v in zip(on, f):
                q.share = float(v)
            break
        on.pop(int(np.argmin(f)))
    alongs = [q.piece for q in sups if q.kind == "along"]
    for kind in ("cross", "along"):
        for q in [q for q in sups if q.kind == kind]:
            loads = [(S.along_of(q.piece, r.piece.at[0], r.piece.at[1])[0], r.share) for r in riders(sups, q)]
            if kind == "along":                                        # the beams across that lie on it, each on so many
                for c in [c for c in sups if c.kind == "cross" and c.share]:
                    hit = [a for a in alongs if _crosses(c.piece, a) and c.piece.at[2] > a.at[2] + 1e-3]
                    if q.piece in hit:
                        loads.append((S.along_of(q.piece, *c.piece.at[:2])[0], c.share / len(hit)))
            q.share = sum(t for _u, t in loads)
            if q.share > 0:
                used, wrong = M.bends(q.piece, loads, _holds_of(q.piece, lay, alongs))
                q.can = q.share / used if used > 1e-3 else math.inf
                if wrong and not q.said:
                    q.said = wrong
    for q in sups:
        if not q.said and q.share > q.can * 1.005:
            first = M.carries(q.piece)[1] if q.kind in HOLDS else "it bends or is crushed"
            q.said = f"{q.share:.0f} t stand on it, about {q.can:.0f} t is what it may carry ({first})"


def work(shape, at, lay, sups, top, body, tonnes, cog) -> list:
    """``settle`` and ``share``; a stool whose size nobody typed gets as wide as its share needs, up to 1 m."""
    for q in sups:
        q.wider = 0.0
    for _again in range(2):
        settle(shape, at, lay, sups, top, body)
        share(sups, tonnes, (at[0] + cog[0], at[1] + cog[1]), lay)
        small = [q for q in sups if q.kind == "stool" and q.share > q.can and not {"wide", "long", "head"} & q.set.keys()]
        if not small:
            break
        for q in small:
            q.wider = min(1.0, math.ceil(q.piece.size["d"] * math.sqrt(q.share / q.can) * 20 + .4) / 20)
    else:
        settle(shape, at, lay, sups, top, body)
        share(sups, tonnes, (at[0] + cog[0], at[1] + cog[1]), lay)
    return sups


def _crosses(c, a) -> bool:
    return any(abs(u) <= a.size["long"] / 2 and abs(v) <= a.size["wide"] / 2 for t in np.linspace(-1, 1, 41) for u, v in [S.along_of(a, *_end(c, t * c.size["long"] / 2))])


# --------------------------------------------------------------------------------------------- his own ones stay
def _box(p) -> tuple:
    """(half along x, half along y) of its foot."""
    s = p.size
    if p.kind == "stool":
        a, b = (s.get("dx", s["d"]) + .12) / 2, (s["d"] + .12) / 2
    elif p.kind == "tower":
        a, b = next((q[1][0] / 2, q[1][1] / 2) for q in S.TOWERS if q[0] == s.get("tonnes", 127))
    elif p.kind == "cross":
        a, b = s["wide"] / 2, s["long"] / 2
    else:
        a, b = s["long"] / 2, s["wide"] / 2
    c, d = abs(math.cos(p.turn)), abs(math.sin(p.turn))
    return a * c + b * d, a * d + b * c


def overlaps(p, q) -> bool:
    a, b = _box(p), _box(q)
    return abs(p.at[0] - q.at[0]) < a[0] + b[0] - .02 and abs(p.at[1] - q.at[1]) < a[1] + b[1] - .02


def _same_level(p, q) -> bool:
    """Would they stand in each other? A stool on a beam does not; a saddle on the bed and a beam do."""
    low = (*BEAMS, *TUBES)
    if p.kind in BEAMS and q.kind in BEAMS:
        return p.kind == q.kind
    if (p.kind in BEAMS) != (q.kind in BEAMS):
        other = q if p.kind in BEAMS else p
        beam = p if p.kind in BEAMS else q
        return other.kind in low and other.at[2] < beam.at[2] + .05
    return True


def merge(auto, own, gone, at) -> list:
    """``auto`` = the pieces of a new proposal, ``own`` = the user's supports (at their new places), ``gone`` = [(kind, x, y)] from the load's zero that he took away.
    A proposal at the place one of his came from is that one; what would stand in one of his is left out."""
    left = [Sup(p, home=(p.kind, round(p.at[0] - at[0], 3), round(p.at[1] + p.size.get("lean", 0) - at[1], 3))) for p in auto]
    for kind, x, y in [*(q.home for q in own if q.home), *map(tuple, gone)]:
        near = [q for q in left if q.kind == kind or {q.kind, kind} <= {"stool", "tower"} or {q.kind, kind} <= set(TUBES)]
        got = min(near, key=lambda q: math.hypot(q.home[1] - x, q.home[2] - y), default=None)
        if got is not None and math.hypot(got.home[1] - x, got.home[2] - y) < NEAR:
            left.remove(got)
    out = [q for q in left if not any(_same_level(q.piece, o.piece) and overlaps(q.piece, o.piece) for o in own)]
    return [*out, *own]


def convert(sup, kind: str) -> None:
    """Another kind of support at the same place."""
    if kind == sup.kind:
        return
    p = sup.piece
    keep = {k: v for k, v in sup.set.items() if k == "top" or k == "body" and M.may(kind, v)}
    y = sup.top_y()
    size = {}
    if kind in BEAMS:
        size = {"long": 2.4 if kind == "along" else 3.0, "high": .40, "wide": .30, "wood": S.WOOD} if p.kind not in BEAMS else dict(sup.auto)
    elif kind == "stool":
        size = {"high": p.size.get("high", .3), "d": .42, "sx": 0.0, "sy": 0.0, "lean": 0.0, "tube": False}
    elif kind in TUBES and p.kind in TUBES:
        size = dict(sup.auto)
    elif kind in TUBES:
        size = {"r": 1.0, "up": 1.5, "wood": S.WOOD, "long": 1.7}
    else:
        size = {"high": max(.7, p.size.get("high", .9))}
    sup.set, sup.auto = keep, size
    sup.piece = Piece(kind, (p.at[0], y, p.at[2]), dict(size), p.turn if kind not in TUBES else 0.0)
    sup.mine = True


def automatic(sup, at) -> bool:
    """One of his is the app's again: back where it came from, with the sizes it was proposed with. False = he placed it himself: it stays there, with its sizes by themselves."""
    sup.set, home = {}, sup.home
    sup.piece = replace(sup.piece, turn=0.0)
    if home is None:
        return False
    if home[0] != sup.kind:
        convert(sup, home[0])
        sup.set = {}
    sup.piece = replace(sup.piece, at=(home[1] + at[0], home[2] + at[1], sup.piece.at[2]), size={k: v for k, v in sup.piece.size.items() if k != "lean"}, turn=0.0)
    sup.mine = False
    return True
