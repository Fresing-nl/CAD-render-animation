"""The control house of a dredger with a cutter (task 0890e3): right behind the winches, glass all round, so that whoever works her sees the ladder, both side wires and the spuds. A small one has a
cabin on a plinth, a large one a tower of three floors with walks and stairs behind it. On its roof the mast with the signs for a vessel that cannot give way."""
import math

import numpy as np

from .. import dredge_gear as D, fit as F, plain as PL, ship_bridge as SB, ship_kit as K, steel_house as S
from ..cabin import Cabin, Ring
from ..model import Model
from ..ship_frame import Field, House, Number, Option
from ...vehicles.kit import part
from . import heavy_hull as H
from .dredge_house import _flight, _walk

E = np.array
G = "House"
FLOOR, ROOM = 2.5, 2.42
WALK = 1.62                                                             # the walks behind a tower


def plan(v) -> dict:
    n = int(v.floors)
    aft = WALK if n > 1 else .0
    l, w = (v.long + aft) / 2, v.wide / 2                               # (its length is that of its walls)
    base = (n - 1) * FLOOR if n > 1 else .82
    return {"n": n, "x0": -l + aft, "x1": l, "w": w, "t": base, "z1": base + ROOM, "l": l, "mast": 2.9 if v.length < 30 else 3.6}


def total(v) -> float:
    return plan(v)["z1"] + .30


def _box(x0, x1, w):
    return [(x0, -w), (x1, -w), (x1, w), (x0, w)]


def _make(v):
    q = plan(v)
    parts, many, lamps, moves = [], [], [], {}
    lamps.append(S.rooms_lit(parts, ((q["x0"] + q["x1"]) / 2, 0, q["t"] + .5) if q["w"] > 1.75 else (q["x0"] + .35, 0, q["t"] + .5)))
    _cabin(v, q, parts, many, lamps, moves)
    if q["n"] > 1:
        _tower(v, q, parts, many, lamps)
    else:
        _plinth(v, q, parts, many)
    _roof(v, q, parts, many, lamps, moves)
    logo = [(((q["x0"] + q["x1"]) / 2, s * q["w"], .5 * q["t"]), (0, s, 0), 1.6 * q["w"], .4 * q["t"]) for s in (1, -1)]
    return PL.trimmed(Model(S._joined(parts), (), lamps, moves, logo, (), K.gather([a for a in many if len(a[2])])))


def _crew(q) -> tuple:
    """Where the one who works her stands: (x, y, z, which way) – in a large room beside the desks with the hands on the console, in a small one (no room for a chair) between them."""
    return q["x1"] - 1.17, -.98 if q["w"] > 1.75 else 0.0, q["t"] + .10, 0.0


def _cabin(v, q, parts, many, lamps, moves):
    """Glass on all four sides from the knee up, leaning out so that the sky does not shine in it."""
    x0, x1, w, t, z1 = q["x0"], q["x1"], q["w"], q["t"], q["z1"]
    lean = .34
    sill, head = .62, ROOM - .20

    def ring(z, d):
        return Ring(z, ((x0 - .30 * d, -w - .55 * d), (x1 + d, -w - .55 * d), (x1 + d, w + .55 * d), (x0 - .30 * d, w + .55 * d)), .07)
    C = Cabin([ring(t, 0), ring(t + sill, 0), ring(t + head, lean), ring(z1, lean)], .07, mat="upper", roof="upper", open_to=t + sill)
    wide, long = 2 * w, x1 - x0
    for i in range(4):                                                  # 0 starboard, 1 front, 2 port, 3 back
        L = long if i in (0, 2) else wide
        n = max(2, round(L / (1.15 if i != 1 else 1.25)))
        if K.light():
            n = min(n, 2)
        door = {3: L - .80, 2: None}.get(i) if q["n"] > 1 else {2: L - .60}.get(i)
        if door is None:
            C.row(1, i, n, .04, .96, .10 / L, .11 / L, r=.05, frit=.02, glass="clear")
            continue
        C.door(0, i, door / L, .72, 1.90, .06, node="house_door", title="Door of the control house")
        a, b = .10, door - .48                                         # the panes beside the door
        n = max(1, round((b - a) / 1.15))
        for k in range(n):
            C.window(1, i, (a + k * (b - a) / n) / L, .04, (a + (k + 1) * (b - a) / n - .10) / L, .96, r=.05, frit=.02, glass="clear")
    parts += C.parts()
    moves.update(C.moves)
    # the roof: a plate that shades the panes, its edge in a colour one knows her by
    R = _box(x0 - .55, x1 + lean + .55, w + .65)
    parts += [S.extruded("HOUSE ROOF", "upper", R, z1 - .01, z1 + .20), S.extruded("ROOF EDGE", "orange", S.offset(R, .035), z1 + .03, z1 + .17)]
    parts.append(S.extruded("HOUSE ROOF", "deck", S.offset(R, -.10), z1 + .19, z1 + .22))
    if K.light():
        return
    z = t + .10
    c = (x0 + x1) / 2
    parts += [PL.slab("CONTROL FLOOR", "interior", x0 + .04, x1 - .04, -w + .04, w - .04, z - .06, z, 0), PL.slab("CONTROL CEILING", SB.LINING, x0, x1 + .4 * lean, -w, w, z1 - .10, z1 - .06, 0)]
    parts += [PL.slab("CEILING LAMP", SB.LAMP, c - .10, c + .10, s * .45 * w - .35, s * .45 * w + .35, z1 - .13, z1 - .10, 0) for s in (-1, 1)]
    h = min(.62 * w, 1.15)
    seat = x1 - (1.55 if q["n"] > 1 else 1.35)
    parts += _desk(v, x1 - .12, h, z) + (SB.chair(seat, 0, z) if w > 1.75 else [])
    for s in (-1, 1):                                                  # a desk at each hand with the levers of ladder, winches and spuds
        y = s * .58
        parts += [PL.slab("LEVER DESK", "upper", seat - .32, seat + .42, y - .13, y + .13, z + .52, z + .86, .03), PL.slab("LEVER DESK TOP", "dark", seat - .28, seat + .38, y - .10, y + .10, z + .86, z + .875, 0), PL.cyl("LEVER DESK FOOT", "steel", (seat, y, z), (seat, y, z + .52), .05, 10)]
        if not PL.plain():
            parts += [q_ for g in (0, .18) for q_ in (PL.tube("LEVER", "steel", [(seat + .05 + g, y, z + .87), (seat + .09 + g, y, z + 1.02)], .010, 6), PL.cyl("LEVER BELLOWS", "rubber", (seat + .05 + g, y, z + .87), (seat + .058 + g, y, z + .915), .032, 12), PL.cyl("LEVER KNOB", "lining", (seat + .088 + g, y, z + 1.01), (seat + .096 + g, y, z + 1.06), .022, 10))]
    if q["n"] > 1:
        parts += [PL.slab("CUPBOARD", "timber", x0 + .12, x0 + .55, -w + .35, w - 1.5, z, z + .60, .01), PL.slab("COUCH", "seat", c - .7, c + .5, w - .72, w - .14, z + .1, z + .46, .05)]
    if not PL.plain():
        many += [("person", {"pose": "PANEL", "look": 0}, [_crew(q)])]
        parts += [PL.tube("WIPER", "black", [(x1 + .30 * lean + .06, y, t + sill + .25), (x1 + .72 * lean + .07, y + .30, t + sill + .95)], .013, 4) for y in np.linspace(-w * .75, w * .6, max(2, round(w / .75)))]
    for s in (-1, 1):
        lamps.append(F.flood(parts, f"flood.fore.{s}", (x1 + lean + .48, s * .8 * w, z1 - .10), (1, 0, -.75), .34, .26))
        lamps.append(F.flood(parts, f"flood.aft.{s}", (x0 - .48, s * .8 * w, z1 - .10), (-1, 0, -.75), .34, .26))


def _desk(v, x, h, z) -> list:
    """Her console: a sloping desk, on it three screens of whoever cuts – from above how far she has swung and what is cut; from the side her ladder, the ground and how deep; what the pump draws and
    presses, and the lamps that warn – each drawn, not a picture. ``x`` = its front face."""
    a, up = math.radians(14), math.radians(70)
    out = [SB._along("CONSOLE", "upper", [(x - .92, z + .12), (x - .06, z + .12), (x - .06, z + 1.02), (x - .30, z + 1.02), (x - .95, z + .86)], -h, h), PL.slab("CONSOLE FOOT", "dark", x - .82, x - .10, -h + .04, h - .04, z, z + .13, 0),
           SB._slope(x - .94, z + .865, a, -h + .04, h - .04, .60, "dark", "CONSOLE DESK", .006)]
    w = min(.56, (2 * h - .12) / 3 - .04)                                # how broad a screen is; three times as broad as two are high
    t = w * .66
    d, n = E([math.cos(up), 0, math.sin(up)]), E([-math.sin(up), 0, math.cos(up)])
    for i in range(3):
        c = E([x - .40, (1 - i) * (w + .045), z + 1.03])
        at = lambda u, q, lift=.004, c=c: c + E([0, -u * w, 0]) + d * q * t + n * lift                 # noqa: E731 – u to the right (-.5 … .5), q up (0 … 1), as one sees it who sits before it

        def flat(name, mat, P, lift, at=at):
            V = E([at(u, q, lift) for u, q in P])
            return part(name, mat, V, E([(0, j, j + 1) for j in range(1, len(P) - 1)]), 30)
        out += [D.beam("SCREEN CASE", "black", c - d * .02 - n * .022, c + d * (t + .02) - n * .022, w + .03, .040, (0, 1.0, 0)), flat("SCREEN", "frit", [(-.5, 0), (.5, 0), (.5, 1), (-.5, 1)][::-1], .001), D.beam("SCREEN FOOT", "gear", c - n * .03 - [0, 0, .05], c + d * .1 - n * .03, .12, .03, (0, 1.0, 0))]
        if PL.plain():
            continue
        line = lambda name, mat, P, r=.0032: PL.tube(name, mat, [tuple(at(u, q, .003)) for u, q in P], r, 4)         # noqa: E731
        word = lambda s, u, q, high, mat="lit_white": H.decal(lambda e, f: (at(u + e / w, q + f / t, .002), n), H.word(s, high)[0], mat, "SCREEN WORDS", .001)      # noqa: E731
        if i == 0:                                                      # from above: the fan her cutter goes over, what is done already, the ladder where it is now
            fan = lambda r, b0, b1, m=13: [(r * math.sin(b) * t / w, .06 + r * math.cos(b)) for b in np.linspace(b0, b1, m)]                                          # noqa: E731
            out.append(flat("SCREEN CUT", "lit_amber", [*fan(.80, -.62, .16), *fan(.62, -.62, .16)[::-1]][::-1], .002))
            out += [line("SCREEN FAN", "lit_green", fan(r, -.62, .62)) for r in (.44, .62, .80)] + [line("SCREEN FAN", "lit_green", [(0, .06), *fan(.80, b, b, 1)]) for b in (-.62, .62)] + [line("SCREEN LADDER", "lit_white", [(0, .06), *fan(.80, .16, .16, 1)], .0055)]
            out += word("SWING", -.36, .90, .020)
        elif i == 1:                                                    # from the side: the water, her ladder, the ground in steps, how deep
            deep = plan_deep(v)
            q1 = .74 - .52 * min(1.0, deep / 25)
            out += [line("SCREEN WATER", "lit_green", [(-.47, .74), (.47, .74)], .0045), line("SCREEN GROUND", "lit_amber", [(-.47, q1 - .06), (.20, q1 - .06), (.20, q1 + .08), (.34, q1 + .08), (.34, q1 + .20), (.47, q1 + .20)], .0045)]
            out += [line("SCREEN LADDER", "lit_white", [(-.34, .78), (.16, q1)], .0055), PL.cyl("SCREEN CUTTER", "lit_red", at(.16, q1, .002), at(.16, q1, .005), .016, 12)]
            out += word(f"{deep:.1f} M", .24, .86, .034) + word("DEPTH", -.36, .90, .020)
        else:                                                           # two dials and their needles, a row of lamps
            for u, b, s in ((-.25, -.5, "VACUUM"), (.25, .35, "DELIVERY")):
                g = .30
                arc = [(u + g * math.sin(b_) * t / w, .50 + g * math.cos(b_)) for b_ in np.linspace(-2.1, 2.1, 17)]
                out += [line("SCREEN DIAL", "lit_green", arc[:13]), line("SCREEN DIAL", "lit_red", arc[12:]), line("SCREEN NEEDLE", "lit_white", [(u, .50), (u + .85 * g * math.sin(b) * t / w, .50 + .85 * g * math.cos(b))], .0045)] + word(s, u, .20, .018)
            out += [flat("SCREEN LAMP", "lit_amber" if j == 4 else "lit_green", [(e + a_, .05 + b_) for a_, b_ in ((-.045, 0), (-.045, .07), (.045, .07), (.045, 0))], .002) for j, e in enumerate(np.linspace(-.38, .38, 7))]
        y = c[1]
        out += [PL.cyl("KNOB", m, (x - .56 - .10 * r, y - .12 + .05 * j, z + .955 - .025 * r), (x - .565 - .10 * r, y - .12 + .05 * j, z + .980 - .025 * r), .013, 8) for r in range(2) for j, m in enumerate(("red", "green", "white", "steel", "steel", "yellow"))]
    return out


def plan_deep(v) -> float:
    """What her screen says she digs at now."""
    return float(getattr(v, "digs", 0) or .8 * (v.cuts[0] if getattr(v, "cuts", ()) else 14))


def _words(name, h, x0, x1, w, z):
    """Her name on both sides of the band, and before."""
    c = (x0 + x1) / 2
    out = []
    for s in (-1, 1):
        out += H.decal(lambda a, b, s=s: (E([c - s * a, s * w, z + b]), E([0, s, 0])), H.word(name, h)[0], "white", "NAME", .010)
    return out + H.decal(lambda a, b: (E([x1, a, z + b]), E([1.0, 0, 0])), H.word(name, h)[0], "white", "NAME", .010)


def _tower(v, q, parts, many, lamps):
    x0, x1, w, n, t = (q[a] for a in ("x0", "x1", "w", "n", "t"))
    W = S.Walls(_box(x0, x1, w), 0, t - .02, r=.10)
    for i in range(4):
        _o, _u, nn, L = W.edge(i)
        for f in range(n - 1):
            z = f * FLOOR
            if nn[0] < -.9:
                W.door(i, L - .80 if f else L * .5, z + .05)            # out onto the walk, past the stair
                continue
            for s in ((L * .28, L * .72) if L > 3.2 else (L * .5,)):
                W.window(i, s, z + 1.45 - (.18 if f == n - 2 else 0), .78, .72, r=.10)
    parts += W.parts()
    many += W.many
    # the band under the panes with her name on it
    h = .62
    parts += [S.extruded("HOUSE BAND", "band", _box(x0 - .012, x1 + .012, w + .012), t - .10 - h, t - .10)]
    if not K.light():
        size = min(.34, 1.5 * w / max(3.0, .62 * len(v.name)))
        parts += _words(v.name, size, x0, x1 + .012, w + .012, t - .10 - h / 2 - size / 2)
    # walks and stairs behind it, one flight over the other: up along the aft edge, back beside it
    lane, run = .74, 2.0
    y1 = w - .12 if w < 2.0 else w - .75                                # where each flight comes up
    y0 = y1 - run
    xs = x0 - WALK + .08 + lane / 2
    for f in range(1, n):
        z = f * FLOOR
        hole = (x0 - WALK + .05, x0 - WALK + .10 + lane, y0 + .32 * run, y1 + .02)
        parts += _walk([(x0 - WALK, x0, -w, w)], hole, z, .09)
        many += K.guard([(x0 - .05, -w + .05, z), (x0 - WALK + .05, -w + .05, z), (x0 - WALK + .05, w - .05, z), (x0 - .05, w - .05, z)])
        many += K.guard([(hole[1] + .05, y0 + .32 * run, z), (hole[1] + .05, y1 - .02, z)])
        if K.light():
            continue
        for s in (-1, 1):
            parts.append(K.side("GALLERY BRACKET", "upper", [(x0, z - .08), (x0 - WALK + .1, z - .08), (x0 - WALK + .1, z - .17), (x0, z - .85)], s * (w - .10) - .02, s * (w - .10) + .02))
        parts += _flight((xs, y0, z - FLOOR), (xs, y1, z), .60)
    if K.light():
        return
    parts += [PL.tube("GALLERY POST", "upper", [(x0 - WALK + .05, s * (w - .06), 0), (x0 - WALK + .05, s * (w - .06), t - .09)], .045, 8) for s in (-1, 1)]
    xb = (x0 + x1) / 2 if x1 - x0 > 3.2 else x0 + .43                    # (on the wall between the windows, the boxes under them)
    parts += [m for s in (-1, 1) for m in F.lifebuoy((xb, s * w, 1.42), (0, s, 0), .24)] + S.cabinet((x0 + .30 * (x1 - x0), -w, .22), (.5, .2, .68), -90, "red")
    parts += S.cabinet((x1, .0, .15), (.62, .26, .78), 0, "white")
    if not PL.plain():
        parts += S.pipes([(x1 - .13, w + .05, .1), (x1 - .13, w + .05, t - .85)], .028, 3, .075, "upper", (-1, 0, 0))
        parts += [PL.slab("PIPE CLIP", "steel", x1 - .33, x1 - .08, w, w + .09, z, z + .03, 0) for z in np.arange(.6, t - .9, .9)]
        parts += [m for z in np.arange(1, n) * FLOOR - .02 for m in (PL.slab("RAIN STRIP", "upper", x0, x1 + .03, -w - .03, w + .03, z - .03, z, 0),)]
    lamps.append(F.flood(parts, "flood.stairs", (x0 - .10, -w + .5, FLOOR - .25), (-1, 0, -1), .22, .18))


def _plinth(v, q, parts, many):
    x0, x1, w, t = (q[a] for a in ("x0", "x1", "w", "t"))
    parts += [PL.slab("PLINTH", "upper", x0 + .04, x1 - .04, -w + .04, w - .04, 0, t - .06, .03), PL.slab("PLINTH EDGE", "band", x0 - .04, x1 + .04, -w - .04, w + .04, t - .07, t + .01, .01)]
    if K.light():
        return
    # a landing on the port side with steps down, the door behind it
    y = w + .04
    parts += [PL.slab("LANDING", "gear", x0 + .10, x0 + 1.10, y, y + .72, t - .06, t, .01)] + [PL.slab("LANDING BRACKET", "workgear", x0 + g - .025, x0 + g + .025, y, y + .60, t - .30, t - .05, 0) for g in (.2, 1.0)]
    parts += K.stair((x0 + 1.95, y + .36, 0), (x0 + 1.10, y + .36, t), .62)
    many += K.guard([(x0 + .12, y + .05, t), (x0 + .12, y + .69, t), (x0 + 1.06, y + .69, t)], .95)
    parts += F.louvre((x1 - .03, 0, .16), 1.1, .46, 0, 5, "upper") + F.louvre((x0 + .7, -w + .03, .16), .8, .46, -90, 5, "upper")
    parts += S.cabinet((x0 + 1.75, -w + .04, .10), (.5, .18, .60), -90, "red")


def _roof(v, q, parts, many, lamps, moves):
    """The mast: masthead and anchor lamps, red - white - red one over the other, by day a ball, a diamond and a ball; which side one passes her; aerials, a small radar."""
    x0, x1, w, z = q["x0"], q["x1"], q["w"], q["z1"] + .21
    H = q["mast"]
    c = (x0 + .30 * (x1 - x0), 0.0)
    parts += [PL.tube("HOUSE MAST", "white", [(*c, z), (*c, z + H)], .06, 10), PL.tube("MAST YARD", "white", [(c[0], -min(w, 1.25), z + .62 * H), (c[0], min(w, 1.25), z + .62 * H)], .032, 8), PL.tube("MAST YARD", "white", [(c[0], -.62, z + .90 * H), (c[0], .62, z + .90 * H)], .026, 8)]
    lamps.append(F.nav(parts, "anchor", "round_white", (*c, z + H + .16), d=.13, h=.17))
    for i, (kind, n) in enumerate((("round_red", "ram.low"), ("round_white", "ram.mid"), ("round_red", "ram.high"))):
        zz = z + H * (.70 + .11 * i)
        lamps.append(F.nav(parts, n, kind, (c[0] + .20, 0, zz), d=.12, h=.16, function="ram"))
        parts.append(PL.tube("LAMP ARM", "white", [(c[0], 0, zz - .11), (c[0] + .20, 0, zz - .11)], .016, 5))
    if q["n"] > 1:                                                      # (it turns, so it is there at every level)
        lp, mv = F.search(parts, "search", (x1 + .1, -.55 * w, z), .16, "search")
        lamps.append(lp)
        moves.update(mv)
    if K.light():
        return
    b = min(w, 1.25)
    yard = z + .62 * H
    r = .22 if v.length < 45 else .30
    if v.signs == "yes":                                                # they hang from the yard, one under the other
        y = b - .12
        for i in range(3):
            zz = yard - .12 - r * (1.1 + 2.35 * i) * .86
            if not PL.plain():                                          # signs of net over hoops, as they are made to fold away
                q_ = (lambda t: (math.cos(t), math.sin(t))) if i != 1 else (lambda t: (max(0, 1 - abs(t) / (math.pi / 2)), t / (math.pi / 2)))
                T_ = np.linspace(-math.pi / 2, math.pi / 2, 9 if i != 1 else 3)
                g = r * (.86 if i != 1 else 1.0)
                parts += [PL.tube("DAY SIGN", "black", [(c[0] + g * q_(t)[0] * math.cos(a), y + g * q_(t)[0] * math.sin(a), zz + g * q_(t)[1]) for t in T_], .009, 4) for a in np.arange(10) * math.pi / 5]
                parts += [PL.tube("DAY SIGN", "black", [(c[0] + g * q_(t)[0] * math.cos(a), y + g * q_(t)[0] * math.sin(a), zz + g * q_(t)[1]) for a in np.arange(14) * math.pi / 7], .008, 4, closed=True) for t in np.linspace(-1.15, 1.15, 6)]
                continue
            if i == 1:
                parts += [F.outward(F.revolve("DAY SIGN", "black", [(0, -r), (r * .8, 0), (0, r)], 4, "z", 5)).moved(t=(c[0], y, zz))]
            else:
                a = np.linspace(-math.pi / 2, math.pi / 2, 7 if PL.plain() else 11)
                parts += [F.outward(F.revolve("DAY SIGN", "black", [(r * .86 * math.cos(t), r * .86 * math.sin(t)) for t in a], 10 if PL.plain() else 18, "z", 60)).moved(t=(c[0], y, zz))]
        parts.append(PL.tube("SIGN LINE", "steel", [(c[0], y, yard), (c[0], y, z + .1)], .006, 4))
    got = [F.whip((c[0], -b * f, yard), h_) for f, h_ in ((.95, 1.6), (.60, .9))]
    parts += [m for g in got for m in g]
    parts += [PL.cyl("WIND VANE", "white", (c[0], .45 * b, yard), (c[0], .45 * b, yard + .28), .035, 6), PL.tube("MAST STAY", "steel", [(*c, z + .85 * H), (x1 - .1, w * .8, z)], .008, 4), PL.tube("MAST STAY", "steel", [(*c, z + .85 * H), (x1 - .1, -w * .8, z)], .008, 4)]
    parts += [PL.cyl("RADAR FOOT", "white", (c[0] + .16, 0, z + .46 * H), (c[0] + .16, 0, z + .46 * H + .20), .11, 14), PL.slab("RADAR ARM", "white", c[0] + .10, c[0] + .22, -.62, .62, z + .46 * H + .20, z + .46 * H + .30, .02), PL.slab("RADAR SHELF", "white", c[0], c[0] + .30, -.14, .14, z + .46 * H - .03, z + .46 * H, 0)]
    parts += S.cabinet((x1 - .9, -.3 * w, z), (.9, .7, .45), 0, "white") + F.horn((x1 - .2, .5 * w, z + .22)) + [PL.cyl("HORN POST", "upper", (x1 - .3, .5 * w, z), (x1 - .3, .5 * w, z + .22), .03, 6)]
    if q["n"] > 1:
        many += K.guard([(x0 - .40, -w - .45, z), (x1 + .70, -w - .45, z), (x1 + .70, w + .45, z), (x0 - .40, w + .45, z), (x0 - .40, -w - .45, z)], .95)
        parts += F.ladder((x0 - .62, .30 * w - .4 if w > 2 else 0, q["t"] + .1), (x0 - .62, .30 * w - .4 if w > 2 else 0, z + .9), .40, "rail")


def _rooms(v):
    q = plan(v)
    x0, x1, w, t = (q[a] for a in ("x0", "x1", "w", "t"))
    z1 = total(v)
    out = [(x0 - .05, x1 + .32, -w - .22, w + .22, 0, t), (x0 - .66, x1 + .95, -w - .72, w + .72, max(t, 2.3) if q["n"] > 1 else t, z1 + (1.15 if q["n"] > 1 else .55)), (x0 + .30 * (x1 - x0) - .5, x0 + .30 * (x1 - x0) + .5, -min(w, 1.25) - .35, min(w, 1.25) + .35, z1, z1 + q["mast"] + .35)]
    if q["n"] > 1:
        out.append((x0 - WALK - .02, x0, -w - .05, w + .05, 0, t + 1.15))
    else:
        out.append((x0 + .05, x0 + 2.2, w, w + .85, 0, t + 1.1))
    return tuple(out)


def _floors(f):
    return 1 if f["length"] < 30 else 2 if f["length"] < 45 else 3


def _why(v) -> tuple:
    most = 2 if v.length < 30 else 4
    return (f"A control house of {int(v.floors)} floors is too tall for a pontoon of {v.length:g} m; it takes {most}",) if v.floors > most else ()


MODULE = House("cutter_house", "Control house behind the winches", _make, normal=2.0, fine=1.0, places=("fore", "aft", "middle"), ships=(14, 90), share=.5, weight=0, asks=("beam", "length", "name", "digs", "cuts"), rooms=_rooms, size=lambda v: (2 * plan(v)["l"], v.wide, total(v)),
               roof=lambda v: (plan(v)["x0"] + 1.6, plan(v)["x1"] - .3, plan(v)["w"] - .3, total(v) - .10), eye=lambda v: (plan(v)["x1"], plan(v)["t"] + 1.6), high=lambda v: .45 * total(v), mass=lambda v: .13 * v.long * v.wide * total(v) + 1.5, why=_why,
               fields=(Number("floors", "Floors with the control room", 1, 4, 1, "", True, G), Number("wide", "Breadth", 2.0, 9, .1, "m", True, G), Number("long", "Length", 2.0, 11, .1, "m", True, G), Field("signs", "Day signs on its mast", (Option("yes", "Ball, diamond, ball: she works"), Option("no", "None")), True, G)),
               auto={"floors": _floors, "wide": lambda f: round(min(float(np.interp(f["length"], (16, 30, 45, 60), (2.1, 2.7, 4.4, 5.2))), f["beam"] - 2.4), 1), "long": lambda f: round(float(np.interp(f["length"], (16, 29.9, 30, 45, 60), (2.1, 2.7, 2.9, 4.5, 5.4))), 1)})
