"""Hatches of ships for loose and general cargo (task 0890d): high frames, covers in halves that roll to the sides on their rails or panels that fold up in pairs at the ends; shut, or open with the hold in
sight, empty or with its cargo; between two hatches a small house with vents, the way down into the hold, pipes and hoses along the way at the side."""
import math

import numpy as np

from .. import fit as F, plain as PL, ship_kit as K, steel_house as S
from ...vehicles.kit import part
from ..model import Model
from ..ship_frame import Deck, Field, Number, Option
from ..ship_goods import bottom, fill
from .cargo_heaps import _noise

E = np.array
G = "Deck"
CARGO = {"grain": ("heap_grain", .42), "coal": ("heap_coal", .55), "ore": ("heap_ore", .62)}


def _holds(v):
    """[(from, to)] of the hatches."""
    n = int(v.holds)
    a = v.bed / n
    g = min(.42 * a, v.gap)
    return [(-v.bed / 2 + k * a + g / 2, -v.bed / 2 + (k + 1) * a - g / 2) for k in range(n)]


def _posts(v):
    H = _holds(v)
    return tuple((b[0] + a[1]) / 2 for a, b in zip(H, H[1:]) if b[0] - a[1] > 3)


def _thick(v) -> float:
    return .85 if v.way == "side" else .60


def _pairs(v, x0, x1) -> int:
    """Pairs of folding panels at each end."""
    return max(1, round((x1 - x0) / (4 * 5.2)))


def _panel(v, x0, x1) -> float:
    return (x1 - x0) / (4 * _pairs(v, x0, x1))


def _seen(v) -> float:
    return max(-(v.depth - 1.7), .15 - (v.depth - v.draught))             # (never under the water outside: a sea in the scene runs through an open ship)


def _half(v, x0, x1, s, out, parts):
    """One half of a cover that rolls sideways, ``out`` m from where it is shut."""
    w, h, t = v.across / 2, v.high, _thick(v)
    a, b = sorted((s * (.02 + out), s * (w + .22 + out)))
    z = h + .10
    parts.append(PL.slab("HATCH COVER", "band", x0 - .2, x1 + .2, a, b, z, z + t, .05))
    if K.light():
        return
    n = max(3, round((x1 - x0) / 2.6))
    parts += [PL.slab("COVER RIB", "band", x - .05, x + .05, a + .12, b - .12, z + t, z + t + .07, 0) for x in np.linspace(x0 + .5, x1 - .5, n)]
    e = s * (w + .22 + out)
    parts += [PL.slab("COVER RIB", "band", x - .06, x + .06, *sorted((e, e + s * .09)), z + .08, z + t - .06, 0) for x in np.linspace(x0 + .2, x1 - .2, n + 2)]
    parts += [PL.cyl("COVER WHEEL", "steel", (x, s * (y + out) - .05, h + .10), (x, s * (y + out) + .05, h + .10), .17, 16) for x in (x0 - .30, x1 + .30) for y in (.8, w - .5)]
    parts += [PL.cyl("COVER EYE", "steel", (x, s * (.5 * w + out) - .04, z + t + .10), (x, s * (.5 * w + out) + .04, z + t + .10), .11, 12) for x in (x0 + 1.2, x1 - 1.2)]


def _fold(v, x0, x1, parts):
    """Panels in pairs; open they stand folded on their edges at both ends of the hatch."""
    w, h, t, p, m = v.across / 2 + .18, v.high, _thick(v), _panel(v, x0, x1), _pairs(v, x0, x1)
    if not v.open_:
        for i in range(4 * m):
            a = x0 + i * p
            parts.append(PL.slab("HATCH COVER", "band", a + .03, a + p - .03, -w, w, h + .05, h + .05 + t, .04))
            if not K.light():
                parts += [PL.slab("COVER RIB", "band", a + .25, a + p - .25, y - .04, y + .04, h + .05 + t, h + .11 + t, 0) for y in np.linspace(-.8 * w, .8 * w, 5)]
                parts += [PL.cyl("COVER HINGE", "steel", (a, y - .2, h + .06 + t), (a, y + .2, h + .06 + t), .07, 10) for y in (-.86 * w, .86 * w) if i % 2]
                parts += [PL.cyl("COVER WHEEL", "steel", (a + .5 * p, s * (w + .02), h + .16), (a + .5 * p, s * (w + .12), h + .16), .14, 14) for s in (-1, 1)]
        return
    for e, d in ((x0, 1), (x1, -1)):
        for i in range(2 * m):
            a = e + d * (.10 + i * (t + .16))
            parts.append(PL.slab("HATCH COVER", "band", *sorted((a, a + d * t)), -w, w, h + .12, h + .12 + p, .04))
            if not K.light():
                for face, out in ((a, -d), (a + d * t, d)) if i in (0, 2 * m - 1) else ():    # what one sees of a standing pair: its beams, the eyes to lift it by, its seals
                    if (i == 0) != (out == -d):
                        continue
                    parts += [PL.slab("COVER RIB", "band", *sorted((face, face + out * .09)), y - .04, y + .04, h + .3, h + p - .1, 0) for y in np.linspace(-.92 * w, .92 * w, 9)]
                    parts += [PL.slab("COVER RIB", "band", *sorted((face, face + out * .07)), -.92 * w, .92 * w, h + .12 + q * p - .04, h + .12 + q * p + .04, 0) for q in (.12, .5, .9)]
                    parts += [PL.cyl("COVER EYE", "steel", (face + out * .02, y, h + .12 + q * p), (face + out * .13, y, h + .12 + q * p), .10, 12) for y in (-.72 * w, .72 * w) for q in (.3, .74)]
                    parts += [PL.slab("COVER SEAL", "black", *sorted((face, face + out * .03)), *sorted((s * .96 * w, s * .985 * w)), h + .2, h + p, 0) for s in (-1, 1)]
                if i % 2:
                    parts += [PL.cyl("COVER HINGE", "steel", (a - d * .08, y - .22, h + .12 + p), (a - d * .08, y + .22, h + .12 + p), .09, 10) for y in (-.86 * w, 0, .86 * w)]
                parts += [PL.cyl("COVER WHEEL", "steel", (a + d * t / 2, s * (w + .02), h + .16), (a + d * t / 2, s * (w + .12), h + .16), .14, 14) for s in (-1, 1)]


def _hold(v, x0, x1, i, parts):
    """What one sees in an open hold: its worn walls with their frames, the slopes at its foot, the ladder, the floor – or the cargo."""
    w, z = v.across / 2 - .06, _seen(v)
    a, b = x0 + .06, x1 - .06
    parts += [PL.slab("HOLD WALL", "rusty", a, b, *sorted((s * w, s * (w - .05))), z, .02, 0) for s in (-1, 1)] + [PL.slab("HOLD WALL", "rusty", *sorted((x, x + d * .05)), -w, w, z, .02, 0) for x, d in ((a, 1), (b, -1))]
    if not K.light():
        parts += [PL.slab("HOLD FRAME", "rusty", x - .06, x + .06, *sorted((s * (w - .05), s * (w - .22))), z, -.1, 0) for x in np.arange(a + 1.2, b - .6, 1.6) for s in (-1, 1)]
        parts += F.ladder((a + .30, .55 * w, z), (a + .30, .55 * w, v.high - .1))
    if v.inside == "empty":
        parts.append(PL.slab("HOLD FLOOR", "rusty", a, b, -w, w, z - .05, z, 0))
        if not K.light():
            parts += [PL.slab("HOLD FLOOR SEAM", "gear", x - .02, x + .02, -w, w, z, z + .01, 0) for x in np.arange(a + 3, b - 1, 3.0)]
        return
    tone, slope = CARGO[v.inside]
    s = v.pick(.30, .75, 2.4)
    nx, ny = max(4, int((b - a) / s)), max(4, int(2 * w / s))
    X, Y = np.meshgrid(np.linspace(a, b, nx + 1), np.linspace(-w, w, ny + 1), indexing="ij")
    full = (.35, -.6, .1, -1.5, .2, -.9, .3)[i % 7]                       # they are filled one after the other: not all alike
    Z = full + .8 * v.high - slope * (np.sqrt((X - (a + b) / 2) ** 2 + (1.15 * Y) ** 2 + 2.0) - 1.4)
    low = max(z + .3, full - .32 * slope * (b - a))
    Z = np.maximum(Z, low) + .13 * _noise(X, Y, .5) + .04 * _noise(X + 9, Y, 2.3)
    V = np.stack([X, Y, Z], -1).reshape(-1, 3)
    p, q = (g.ravel() for g in np.meshgrid(np.arange(nx), np.arange(ny), indexing="ij"))
    o = p * (ny + 1) + q
    parts.append(part("HEAP", tone, V, np.concatenate([np.stack([o, o + ny + 1, o + ny + 2], 1), np.stack([o, o + ny + 2, o + 1], 1)]), 60))


def _between(v, x, room, parts, many):
    """Between two hatches: vents, the way down, a winch house where no crane stands on it."""
    w = v.across / 2
    if K.light():
        return
    for s in (-1, 1):
        parts += [PL.rbox("HOLD HATCH", "band", (1.0, 1.0, .9), (x, s * .84 * w, .45), .04, 1), PL.rbox("HOLD HATCH LID", "band", (1.1, 1.1, .10), (x, s * .84 * w, .95), .03, 1), PL.tube("HOLD HATCH WHEEL", "red", [(x + .18 * math.cos(q), s * .84 * w + .18 * math.sin(q), 1.10) for q in np.linspace(0, 6.28, 10, endpoint=False)], .016, 5, closed=True)]
        many.append(("fan", {"wide": 1.0, "high": round(min(2.2, _top(v) - .15), 1)}, [(x, s * .62 * w, 0, 0.0)]))
        if room > 3:
            parts += S.cabinet((x, s * .46 * w, 0), (.8, .5, min(1.5, _top(v) - .1)), 0, "upper")


def _make(v):
    w, h, parts, many = v.across / 2, v.high, [], []
    H = _holds(v)
    for i, (x0, x1) in enumerate(H):
        t = .12
        if v.open_ or not K.light():
            parts += [PL.slab("COAMING", "band", x0, x1, *sorted((s * w, s * (w - t))), 0, h, 0) for s in (-1, 1)] + [PL.slab("COAMING", "band", *sorted((x, x + d * t)), -w, w, 0, h, 0) for x, d in ((x0, 1), (x1, -1))]
        else:
            parts.append(PL.slab("COAMING", "band", x0, x1, -w, w, 0, h, 0))
        edge = [PL.slab("COAMING EDGE", "band", x0 - .32, x1 + .32, *sorted((s * (w - .1), s * (w + .32))), h - .06, h, 0) for s in (-1, 1)] + [PL.slab("COAMING EDGE", "band", *sorted((x + d * .1, x - d * .32)), -w, w, h - .06, h, 0) for x, d in ((x0, 1), (x1, -1))]
        parts += edge if not K.light() else []
        way = v.across / 2 + .05
        if v.way == "side":
            for s in (-1, 1):
                _half(v, x0, x1, s, way if v.open_ else 0, parts)
            for x in (x0 - .30, x1 + .30):                                # the rails they roll on, on brackets over the way at the side
                for s in (-1, 1):
                    far = min(2 * w + .5, v.wide / 2 - .35)
                    parts.append(PL.slab("COVER RAIL", "band", x - .09, x + .09, *sorted((s * (w - 1.2 if v.close else w), s * far)), h - .32, h - .06, 0))
                    if not K.light():
                        parts += [PL.slab("COVER RAIL POST", "band", x - .08, x + .08, *sorted((s * (y - .08), s * (y + .08))), 0, h - .3, 0) for y in (far - .15, (far + w) / 2)] + [PL.tube("COVER RAIL STAY", "band", [(x, s * (far - .2), h - 1.2), (x, s * (far - 1.3), h - .3)], .06, 6)]
        else:
            _fold(v, x0, x1, parts)
        if v.open_:
            _hold(v, x0, x1, i, parts)
        if not K.light():
            n = max(4, round((x1 - x0) / 1.7))
            many.append(("rib", {"high": round(h - .1, 1), "tone": "band"}, [(x, s * w, 0, s * math.pi / 2) for x in np.linspace(x0 + .4, x1 - .4, n) for s in (-1, 1)]))
            many.append(("rib", {"high": round(h - .1, 1), "tone": "band"}, [(x, y, 0, g) for y in np.linspace(-.85 * w, .85 * w, max(3, int(v.across / 2.2))) for x, g in ((x0, math.pi), (x1, 0.0))]))
            parts += [PL.tube("COVER PIPE", "steel", F._soft([
                (x0 + .18, s * w, .55 * h + q), (x0 + .18, s * (w + .20), .55 * h + q),
                (x1 - .18, s * (w + .20), .55 * h + q), (x1 - .18, s * w, .55 * h + q)]), .04, 6) for s in (-1, 1) for q in (0, .14)]
            no = str(len(H) - i)
            for s in (-1, 1):
                parts += F.letters(no, .72 * h, lambda a, c, s=s, x=(x0 + x1) / 2: ((x - s * a, s * (w + .10), .12 * h + c), (0, s, 0)), "mark", "HATCH NUMBER")
    for a, b in zip(H, H[1:]):
        _between(v, (a[1] + b[0]) / 2, b[0] - a[1], parts, many)
    if not K.light() and _pipe_y(v):                                     # along the way at the side: pipes, hydrants, a line one walks inside
        l, y = v.bed / 2, _pipe_y(v)
        parts += [PL.tube("DECK PIPE", m, F.deck_run([(-l, s * (y - q), .28), (l, s * (y - q), .28)]), r, 6) for s in (-1, 1) for m, q, r in (("red", 0, .08), ("upper", .24, .06))]
        parts += [PL.rbox("PIPE STAND", "gear", (.10, .55, .20), (x, s * (y - .12), .10), .01, 0) for x in np.arange(-l + 2, l, 6.0) for s in (-1, 1)]
        for x in [(a[1] + b[0]) / 2 for a, b in zip(H, H[1:])]:
            for s in (-1, 1):
                parts += [PL.cyl("HYDRANT", "red", (x, s * y, .2), (x, s * y, .95), .07, 12), PL.cyl("HYDRANT HEAD", "red", (x - .14, s * y, .92), (x + .14, s * y, .92), .09, 12)] + S.cabinet((x + 1.1, s * (y - .5), 0), (.7, .35, 1.0), 90 * s, "red")
    return PL.trimmed(Model(S._joined(parts), many=K.gather(many)))


def _with(v):
    """The module's values with ``open_`` = what it draws open."""
    v.open_ = v.cover == "open"
    return v


def _cargo(v):
    """What lies in her holds, covers shut or not: over their whole breadth, not only what one sees under the hatch, down to the real floor. Grain and coal fill them, ore makes her deep long before."""
    d = -(v.depth - bottom(v.depth))
    return tuple(c for a, b in _holds(v) for c in fill(v.inside, (b - a) + .7 * v.gap, .86 * v.wide, d, -.2, (a + b) / 2))


def _top(v) -> float:
    return v.high + .20 + _thick(v)


def _pipe_y(v) -> float:
    """How far out the pipes along her deck run: inside the bollards, clear of the hatch; 0 = there is no room for them."""
    y = max(v.across / 2 + .95, v.wide / 2 - 2.3)
    return y if y < v.wide / 2 - .3 else 0.0


def _rooms(v):
    w, out, op = v.across / 2, [], v.cover == "open"
    for a, b in _holds(v):
        if not op:
            out.append((a - .4, b + .4, -w - .45, w + .45, 0, _top(v)))
        else:
            out += [(a - .4, b + .4, s * w - .4, s * w + .4, 0, v.high) for s in (-1, 1)] + [(x - .4, x + .4, -w, w, 0, v.high) for x in (a, b)]
            if v.inside != "empty":
                out.append((a, b, -w, w, 0, v.high + 1.4))
            if v.way == "side":
                out += [(a - .4, b + .4, *sorted((s * (w + .05), s * (2 * w + .5))), v.high - .3, _top(v)) for s in (-1, 1)]
            else:
                n = 2 * _pairs(v, a, b) * (_thick(v) + .16) + .3
                out += [(x0, x1, -w - .3, w + .3, v.high, v.high + _panel(v, a, b) + .3) for x0, x1 in ((a - .1, a + n), (b - n, b + .1))]
        if v.way == "side":
            far = min(2 * w + .5, v.wide / 2 - .3)
            out += [(x - .15, x + .15, *sorted((s * w, s * far)), 0, v.high) for x in (a - .3, b + .3) for s in (-1, 1)]
    H, l, y = _holds(v), v.bed / 2, _pipe_y(v)
    for s in (-1, 1):                                                    # the pipes along her sides; between two hatches the way down, vents, a hydrant
        if y:
            out.append((-l, l, *sorted((s * (y - .5), s * (y + .2))), 0, .3))
        for (_a, a), (b, _b) in zip(H, H[1:]):
            x = (a + b) / 2
            out.append((x - .6, x + .6, *sorted((s * (.46 * w - .55), s * (.84 * w + .6))), 0, min(2.3, _top(v))))
            if y:
                out.append((x - .2, x + 1.6, *sorted((s * (y - .8), s * (y + .2))), 0, 1.15))
    return tuple(out)


def _holes(v):
    w = v.across / 2
    return tuple((a + .02, b - .02, -w + .02, w - .02, _seen(v) - .06, .5) for a, b in _holds(v)) if v.cover == "open" else ()


HATCHES = Deck("cargo_hatches", "Hatches that roll or fold", lambda v: _make(_with(v)), asks=("bed", "wide", "depth", "draught"), weight=0, least=14, normal=1.8, fine=1.4, whole=True, ships=(60, 340), size=lambda v: (v.bed, v.wide - .4, _top(v)), posts=_posts, rooms=_rooms, holes=_holes, far="band",
               floor=lambda v: (_holds(v)[0][0], _holds(v)[-1][1], v.across / 2, _top(v)) if v.cover != "open" else None, mass=lambda v: .22 * v.bed * v.across, cargo=_cargo, fields=(
                   Number("holds", "Hatches", 1, 11, 1, "", True, G), Number("across", "Breadth", 5, 40, .1, "m", True, G), Number("high", "Height of the frames", .8, 4, .1, "m", True, G), Number("gap", "Between two", 1.5, 16, .1, "m", True, G),
                   Field("way", "Covers", (Option("side", "In halves, roll to the sides"), Option("fold", "Panels that fold up")), True, G), Field("cover", "They are", (Option("shut", "Shut"), Option("open", "Open")), True, G),
                   Field("inside", "In the holds", (Option("empty", "Nothing"), Option("grain", "Grain"), Option("coal", "Coal"), Option("ore", "Ore")), True, G)),
               auto={"holds": lambda f: max(1, round(f["bed"] / 30)), "across": lambda f: .47 * f["wide"], "high": lambda f: float(np.clip(.0085 * f["length"], 1.0, 2.2)), "gap": lambda f: float(np.clip(.045 * f["length"], 3, 10))})
MODULES = (HATCHES,)
