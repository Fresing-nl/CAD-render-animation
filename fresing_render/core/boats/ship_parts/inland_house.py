"""The after end of an inland ship (task 0890d): the family's rooms, low and as broad as the gangways leave, with large windows; in front of them the wheelhouse on its lifting column, down for the
low bridges and up to see over the cargo; on the roof the skipper's car, and the small crane that puts it on the quay."""
import math
from dataclasses import replace

import numpy as np

from .. import fit as F, plain as PL, ship_bridge as SB, ship_kit as K, steel_house as S
from ..cabin import Cabin, Ring
from ..model import Model, Move
from ..ship_frame import Field, House, Number, Option, Unit

E = np.array
G = "House"
STAGE = "wheelhouse_stage"                                             # the lower half of its lift: what the wheelhouse rides on
WHEEL = "wheelhouse"                                                     # the node that goes up and down
UP = 2.30                                                                # inside the wheelhouse, floor to roof


def _k(v) -> float:
    return float(np.clip(v.beam / 11.4, .62, 1.12))


def _cab(v) -> tuple:
    """(back, front, half its breadth at the back, at the front, its floor when it is down)"""
    k = _k(v)
    l = v.long / 2
    x1 = l - .75 * k
    return x1 - 4.15 * k, x1, min(2.55 * k, v.wide / 2 - .8), min(1.9 * k, v.wide / 2 - 1.2), .42


def _rooms_at(v) -> tuple:
    """(back, front, half breadth, height) of the family's rooms."""
    x0 = _cab(v)[0]
    return -v.long / 2, x0 - .55, v.wide / 2, 2.55 if v.beam > 7 else 2.30


def most(v) -> float:
    """How far the wheelhouse can go up."""
    return round(min(5.6, .50 * v.beam + .1) * 2) / 2


def _lift(v) -> float:
    return min(v.lift, most(v))


def _on(parts, n0, node=WHEEL):
    for p in parts[n0:]:
        if p.node == "body":
            p.node = node


def _doors(C, L):
    """A door aft on each side of the wheelhouse."""
    for i, side in ((0, "s"), (4, "p")):
        C.door(0, i, .55 / L + .06 if i == 0 else 1 - .55 / L - .06, .72, 1.86, .05, node=f"wheelhouse_door_{side}", title="Wheelhouse door")


def _wheelhouse(v, parts, lamps, moves):
    """The wheelhouse with what is in it and on it: all of it moves."""
    x0, x1, wb, wf, z = _cab(v)
    z += _lift(v)
    n0 = len(parts)
    lean, sill, head = .26, .86, UP - .24
    cut = 1.0 * _k(v)
    P = [(x0, -wb), (x1 - cut, -wb), (x1, -wf), (x1, wf), (x1 - cut, wb), (x0, wb)]
    way = [(-.4, -.5), (.35, -.8), (1, -.3), (1, .3), (.35, .8), (-.4, .5)]

    def ring(h, d):
        return Ring(h, tuple((x + a * d, y + b * d) for (x, y), (a, b) in zip(P, way)), .10)
    C = Cabin([ring(z, 0), ring(z + sill, 0), ring(z + head, lean), ring(z + UP, lean)], .10, .06, mat="upper", roof="upper", open_to=z + .75)
    if K.light():
        for i, n in ((0, 2), (1, 1), (2, 2), (3, 1), (4, 2), (5, 2)):
            C.row(1, i, n, .05, .95, .04, .04, r=.05, frit=.01, glass="clear")
        D = Cabin(C.rings, .10, .06, mat="upper", roof="upper", open_to=z + .75)      # (its doors are not drawn, their joints are there: task 0969)
        _doors(D, x1 - cut - x0)
        C.moves.update(D.moves)
    else:
        C.row(1, 2, 2 if wf < 1.6 else 3, .03, .97, .03, .035, r=.06, frit=.015, glass="clear")
        for i in (1, 3):
            C.row(1, i, 1, .03, .97, .06, 0, r=.06, frit=.015, glass="clear")
        C.row(1, 5, 3, .03, .97, .06, .05, r=.06, frit=.015, glass="clear")
        L = x1 - cut - x0
        for i, side in ((0, "s"), (4, "p")):                              # a door aft on each side, two panes before it
            C.window(1, i, *((.42, .03, .69, .97) if i == 0 else (.31, .03, .58, .97)), r=.06, frit=.015, glass="clear")
            C.window(1, i, *((.72, .03, .97, .97) if i == 0 else (.03, .03, .28, .97)), r=.06, frit=.015, glass="clear")
        _doors(C, L)
    parts += C.parts()
    for n, q in C.moves.items():
        moves[n] = replace(q, on=WHEEL)
    roof = z + UP
    R = S.offset(E(ring(roof, lean).outline), .30)
    parts += [S.extruded("WHEELHOUSE ROOF EDGE", "band", R, roof - .02, roof + .07), S.extruded("WHEELHOUSE ROOF", "upper", S.offset(R, -.05), roof + .02, roof + .09), S.extruded("WHEELHOUSE FLOOR", "interior", S.offset(E(P), -.07), z + .01, z + .05), S.extruded("WHEELHOUSE CEILING", SB.LINING, S.offset(E(ring(roof, lean).outline), -.10), roof - .08, roof - .05)]
    parts += [PL.slab("WHEELHOUSE FRAME", "gear", x0 + .1, x1 - .25, s * wf * .55 - .08, s * wf * .55 + .08, z - .24, z, 0) for s in (-1, 1)]
    if not K.light():
        parts += SB.console(x1 - .35, -wf + .10, wf - .10, z + .05, 4)
        parts += SB.chair(x1 - 1.95, 0, z + .05)
        parts += [PL.slab("COUCH", "seat", x0 + .15, x0 + .85, -wb + .25, wb - 1.1, z + .05, z + .48, .05), PL.slab("COUCH", "seat", x0 + .15, x0 + .33, -wb + .25, wb - 1.1, z + .48, z + .98, .05), PL.slab("TABLE", "timber", x0 + 1.05, x0 + 1.6, -wb + .5, -wb + 1.5, z + .72, z + .76, .01),
                  PL.cyl("TABLE FOOT", "steel", (x0 + 1.32, -wb + 1.0, z + .05), (x0 + 1.32, -wb + 1.0, z + .72), .04, 8), PL.cyl("MUG", "white", (x0 + 1.4, -wb + .8, z + .76), (x0 + 1.4, -wb + .8, z + .86), .04, 10), PL.slab("CEILING LAMP", SB.LAMP, x0 + 1.4, x0 + 1.6, -.5, .5, roof - .11, roof - .08, 0)]
        for (x, y, turn), pose, look in (((x1 - 1.72, .02, 0.0), "PANEL", 1), ((x0 + 1.9, .62 * wb, 40.0), "STANDING", 2)):
            parts += F.turned(SB.person(pose, look), z=turn, t=(x if pose != "PANEL" else x1 - 1.42, y, z + .05))
        # what stands on its roof: rail, radars, aerials, horn, search lights, the blue board to starboard
        q = S.offset(E(ring(roof, lean).outline), .12)
        parts.append(PL.tube("ROOF RAIL", "steel", [(*a, roof + .24) for a in q], .018, 6, closed=True))
        parts += [PL.tube("ROOF RAIL", "steel", [(*a, roof + .08), (*a, roof + .24)], .014, 5) for a in q]
    zr, xm = roof + .09, x0 + .95 * _k(v)
    parts += [PL.tube("RADAR MAST", "upper", [(xm, s * .75, zr), (xm - .15, s * .38, zr + 1.25)], .05, 5 if K.light() else 10) for s in (-1, 1)] + [PL.rbox("RADAR SHELF", "upper", (.75, 1.5, .06), (xm - .1, 0, zr + 1.27), .01, 0)]
    radars, search = ((xm - .1, 0, zr + 1.30), (xm + 1.7, -.9, zr)), (("p", (x1 - .1, .55 * wf, zr)), ("s", (x1 - .1, -.55 * wf, zr)))
    for n, at, title in zip("ab", radars, ("Radar", "Second radar")):      # (their joints at every level, also where they are not drawn: keys on them stay, task 0969)
        moves[f"radar_{n}"] = Move(at, (0, 0, 1), free=True, on=WHEEL, title=title)
    for n, at in search:
        moves[f"search_{n}"] = Move(at, (0, 0, 1), title="Search light", on=WHEEL)
    if not K.light():
        got, _mv = F.radar(radars[0], 2.1, "radar_a")
        parts += got
        got, _mv = F.radar(radars[1], 1.5, "radar_b")
        parts += got
        for y, h in ((-1.25, 2.4), (-.55, 1.5), (.55, 1.5), (1.25, 2.9)):
            parts += F.whip((xm - .9, y, zr), h)
        parts += F.dome((xm + .5, 1.1, zr), .24, .30) + F.dome((xm - .9, 0, zr), .13, .16) + F.horn((x1 - .55, .45, zr + .12)) + F.horn((x1 - .55, .70, zr + .12))
        parts += [PL.rbox("AIR PLANT", "white", (.85, .62, .26), (xm + 1.4, .9, zr + .14), .06, 2), PL.rbox("CAMERA", "black", (.16, .08, .08), (x1 + .20, 0, zr + .08), .02, 1)]
        for n, at in search:
            lp, _mv = F.search(parts, f"search.{n}", at, .15, f"search_{n}")
            lamps.append(lp)
        parts += [PL.tube("WIPER", "black", [(x1 + .25 * lean + .05, y, z + sill + .10), (x1 + .60 * lean + .05, y + .35, z + sill + .72)], .012, 4) for y in (-.6 * wf, 0, .6 * wf)]
        yb = -(wb + .62)                                                  # the blue board: ships meet starboard to starboard when it is shown
        parts += [PL.rbox("BLUE BOARD FRAME", "white", (.05, 1.06, 1.06), (x0 + .55, yb, z + 1.55), .01, 0), PL.rbox("BLUE BOARD", "box_sky", (.055, .94, .94), (x0 + .55, yb, z + 1.55), .01, 0), PL.tube("BLUE BOARD ARM", "black", [(x0 + .55, -wb + .02, z + 1.55), (x0 + .55, yb + .5, z + 1.55)], .03, 7)]
        parts += [PL.cyl("BLUE BOARD LIGHT", "black", (x0 + .55 + q, yb, z + 2.24), (x0 + .55 + .14 * (1 if q > 0 else -1), yb, z + 2.24), .10, 14) for q in (-.02, .02)] + [PL.cyl("BLUE BOARD LIGHT GLASS", "white", (x0 + .55 + .141 * q, yb, z + 2.24), (x0 + .55 + .15 * q, yb, z + 2.24), .08, 14) for q in (-1, 1)] + [PL.cyl("BLUE BOARD LIGHT FOOT", "black", (x0 + .55, yb, z + 2.07), (x0 + .55, yb, z + 2.2), .02, 6)]
    # her lamps: side lights on the wheelhouse, a masthead lamp aft over it (a long ship shows two)
    s1 = x1 - cut + .2
    lamps += [F.nav(parts, "side.L", "side_red", (s1, wb + .34, z + UP - .02), d=.16, h=.2, board=True), F.nav(parts, "side.R", "side_green", (s1, -wb - .34, z + UP - .02), d=.16, h=.2, board=True)]
    parts += [PL.rbox("LAMP ARM", "upper", (.25, .55, .05), (s1, s * (wb + .20), z + UP - .16), .01, 0) for s in (-1, 1)]
    top = zr + 1.95
    if v.length > 110:                                                    # Rhine rules, 3.08: only a ship over 110 m has a second one, higher than the first
        top += .9
        lamps.append(F.nav(parts, "masthead.aft", "masthead", (xm + .22, 0, top), d=.16, h=.2))
    parts.append(PL.cyl("RADAR MAST", "upper", (xm + .1, 0, zr + 1.2), (xm + .1, 0, top - .13), .04, 8))
    lamps.append(F.flood(parts, "flood.fore", (x1 + lean + .22, 0, roof - .06), (1, 0, -.5), .3, .2))
    _on(parts, n0)
    half, low = most(v) / 2, min(_lift(v), most(v) / 2)
    moves[STAGE] = Move((0, 0, z), (0, 0, 1), "slide", -low, half - low, title="Wheelhouse up, first half")
    moves[WHEEL] = Move((0, 0, z), (0, 0, 1), "slide", low - _lift(v), half + low - _lift(v), on=STAGE, title="Wheelhouse up, second half")


def _column(v, parts, moves):
    """What carries the wheelhouse: a square column in three pieces that slide out of each other; the casing it stands in."""
    x0, x1, wb, wf, z = _cab(v)
    xc, up = (x0 + x1) / 2 - .1, _lift(v)
    a = .62 * _k(v)
    parts.append(PL.slab("LIFT WELL", "upper", x0 + .1, x1 - .45, -wf * .92, wf * .92, 0, .16, .02))
    parts.append(PL.rbox("LIFT COLUMN", "upper", (2 * a, 2 * a, 1.36), (xc, 0, -.28), .03, 1))
    half = most(v) / 2                                                   # two stages, as real ones have: in one piece it would go through her bottom
    for name, mat, r, top, node in (("LIFT COLUMN", "gear", .84 * a, .37 + min(up, half), STAGE), ("LIFT ROD", "steel", .68 * a, z + up - .24, WHEEL)):
        parts.append(PL.rbox(name, mat, (2 * r, 2 * r, half + .30), (xc, 0, top - half / 2 - .15), .02, 1, node=node))
    if not K.light():
        parts += [PL.tube("LIFT CABLES", "rubber", [(xc - a - .2, .4, .2), (xc - a - .45, .4, .16 + .5 * up), (xc - a - .15, .35, z + up - .2)], .05, 6, spline=4)]


def _windows(v, W, high):
    """Large ones, as a house on land has them, and the doors."""
    shut = []
    n = len(W.P)
    for i in range(n):
        _o, _u, nn, L = W.edge(i)
        if L < 1.0:
            continue
        if nn[0] < -.9:                                                   # aft: a door in the middle, a window on each side
            W.door(i, .5 * L, .0)
            for s in (.24, .76):
                W.window(i, s * L, 1.48, min(1.9, .26 * L), .95, .10)
        elif nn[0] > .9:
            W.door(i, .22 * L if v.wide < 6 else .16 * L, 0.0)
        else:
            d = .86 * L if nn[1] > 0 else .14 * L                         # the way in from the gangway, well forward or well aft
            W.door(i, d, 0.0)
            step = 2.45
            m = max(1, int((L - 2.6) / step))
            a = (0 if nn[1] > 0 else 2.0) + (L - 2.0 - m * step) / 2
            for q in range(m):
                W.window(i, a + (q + .5) * step, 1.50, 1.55 if q % 3 != 1 else .85, .92, .10)
        shut.append(i)
    return shut


def _roof(v) -> dict:
    """What stands where on the roof: the car, the crane, the funnels."""
    x0, x1, w, h = _rooms_at(v)
    long = x1 - x0
    has = v.car != "none" and long > 8.2 and w > 2.6
    return {"car": ((x0 + 3.05, .5 * w - .25, h) if has else None), "crane": ((x0 + 3.4, -w + .75, h) if has else None)}


def _house(v):
    parts, many, moves, lamps = [], [], {}, []
    x0, x1, w, h = _rooms_at(v)
    c = min(.9, .2 * w)
    P = [(x0 + c, -w), (x1, -w), (x1, w), (x0 + c, w), (x0, w - c), (x0, -w + c)]
    W = S.Walls(P, 0, h - .06, r=.12, thick=.12, back=1.6)
    _windows(v, W, h)
    parts += W.parts()
    many += W.many
    parts += S.deck_plate(S.offset(E(P), .16), h, .10, "deck", "band", .05)
    k = _k(v)
    at = _roof(v)
    _column(v, parts, moves)
    _wheelhouse(v, parts, lamps, moves)
    lamps.append(S.rooms_lit(parts, (round((x0 + x1) / 2, 3), 0.0, 1.2)))
    if at["car"]:
        x, y, z = at["car"]
        many.append(("road_car", {"tone": v.car}, [(x, y, z + .06, math.pi if v.length < 100 else 0.0)]))
        parts += [PL.slab("CAR TRACK", "steel", x - 2.6, x + 2.6, y + s * .74 - .16, y + s * .74 + .16, z, z + .06, 0) for s in (-1, 1)]
        got, mv, _r = F.crane(at["crane"], 1.42, (0.0, 74.0, -152.0), "crane", "crane")
        parts += got
        moves.update(mv)
    if K.light():
        return Model(S._joined(parts), (), lamps, moves, [], (), K.gather(many))
    # the edge of the roof: rails, with a gap where the car goes over; the way up
    e = [(x1 - .1, w - .02, h), (x0 + c, w - .02, h), (x0 + .04, w - c, h), (x0 + .04, -w + c, h), (x0 + c, -w + .02, h), (x1 - .1, -w + .02, h)]
    many += K.guard(e, 1.0)
    y = .30 * w
    parts += F.ladder((x0 - .04, -y, .1), (x0 - .04, -y, h + .9))
    # exhausts, sky lights, air plant, boxes with flowers, a table and chairs under a sail, bottles of gas
    xe = x1 - .75
    for s in (-1, 1):
        parts += [PL.cyl("EXHAUST", "steel", (xe, s * .74 * w, h), (xe, s * .74 * w, h + 1.25 * k), .15, 16), PL.cyl("EXHAUST RIM", "black", (xe, s * .74 * w, h + 1.25 * k), (xe - .06, s * .74 * w, h + 1.36 * k), .16, 16), PL.rbox("EXHAUST FOOT", "upper", (.6, .6, .35), (xe, s * .74 * w, h + .18), .04, 1)]
        parts += F.vent((xe - .8, s * .55 * w, h), .75, .12, 180, "upper")
    if x1 - x0 > 8:
        xs = x1 - 2.6
        parts += [PL.slab("SKYLIGHT", "upper", xs - .6, xs + .6, -.9, .1, h, h + .22, .03), PL.slab("SKYLIGHT PANE", "glass", xs - .5, xs + .5, -.8, .0, h + .22, h + .25, 0), PL.rbox("AIR PLANT", "white", (.9, .42, .72), (xs + .2, .55 * w, h + .42), .04, 1), PL.cyl("AIR FAN", "dark", (xs + .2, .55 * w - .22, h + .44), (xs + .2, .55 * w - .235, h + .44), .27, 18)]
        parts += [PL.slab("SUN PANEL", "night_blue", xs - 1.6 - 1.05 * q, xs - .62 - 1.05 * q, -.42 * w, -.42 * w + 1.6, h + .10, h + .14, 0) for q in range(2 if at["car"] else 4) if xs - 1.6 - 1.05 * q > x0 + 1]
    for s in (-1, 1):
        parts += F.raft((x1 - 1.6, s * (w - .55), h + .32), 0, 1.0, .25) if s < 0 else []
        parts += F.lifebuoy((x1 + .05, s * .45 * w, 1.35), (1, 0, 0))
    parts += [PL.rbox("FLOWER BOX", "timber", (.24, 1.1, .24), (x0 - .16, s * .62 * w, .92), .02, 1) for s in (-1, 1)] + [PL.rbox("FLOWERS", "box_green", (.20, 1.0, .16), (x0 - .16, s * .62 * w, 1.10), .07, 2) for s in (-1, 1)]
    for s in (-1, 1):
        lamps.append(F.flood(parts, f"flood.aft.{s}", (x0 - .12, s * .35 * w, h - .15), (-1, 0, -.8), .22, .15))
    parts += S.cabinet((x1 + .02, -.90 * w, .4), (.55, .22, .75), 0, "red") + S.cabinet((x1 + .02, .70 * w, .4), (.7, .25, .9), 0, "white")
    return PL.trimmed(Model(S._joined(parts), (), lamps, moves, [], (), K.gather(many)))


def _all_rooms(v):
    x0, x1, w, h = _rooms_at(v)
    c0, c1, wb, _wf, z = _cab(v)
    up = _lift(v)
    out = [(x0 - .3, x1 + .3, -w - .16, w + .16, 0, h + 1.45), (c0 - .3, c1 + .55, -wb - 1.2, wb + .6, 0 if up < 1 else z + up - .3, z + up + UP + 3.1), (c0, c1 - .3, -wb * .9, wb * .9, 0, z + up)]
    at = _roof(v)
    if at["car"]:
        out.append((x0, x0 + 7.5, -w, w, 0, h + 5.7))
    out.append((c0 + .3, c1 - .3, -.7, .7, -max(1.0, most(v) / 2 + .2), 0))               # what lifts the wheelhouse goes down into her
    out.append((x0 + .2, x1 - .2, -w - .75, w + .75, 1.0, 2.1))               # windows that stand open
    return tuple(out)


def _size(v):
    R = _all_rooms(v)
    return v.long, v.wide, max(r[5] for r in R)


COLOURS = (("steel_blue", "Blue"), ("silver", "Silver"), ("anthracite", "Dark grey"), ("night_blue", "Night blue"), ("box_red", "Red"), ("box_white", "White"))
HOUSE = House("river_house", "Rooms, lifting wheelhouse and car", _house, weight=.0, normal=1.5, fine=1.1, asks=("beam", "length"), places=("aft",), share=.8, ships=(30, 140), size=_size, rooms=_all_rooms, mass=lambda v: .11 * v.long * v.wide * 2.6,
              roof=lambda v: (_rooms_at(v)[0], _rooms_at(v)[0] + .1, .1, _rooms_at(v)[3]), eye=lambda v: (_cab(v)[1] - 1.2, _cab(v)[4] + _lift(v) + 1.72), high=lambda v: 1.5, far="upper",
              fields=(Number("floors", "Floors", 1, 1, 1, "", True, G), Number("wide", "Breadth", 2.4, 18, .1, "m", True, G), Number("long", "Length with the wheelhouse", 8, 26, .1, "m", True, G), Number("lift", "Wheelhouse lifted by", 0, 6, .5, "m", True, G),
                      Field("car", "Car on the roof", (*(Option(i, t) for i, t in COLOURS), Option("none", "No car", .8)), True, G)),
              auto={"floors": lambda f: 1, "wide": lambda f: f["beam"] - 1.45 * float(np.clip(f["beam"] / 11.4, .74, 1.15)), "long": lambda f: float(np.clip(.158 * f["length"], 8.0, 21)), "lift": lambda f: 1.5 if f["beam"] > 7 else .5})


# --------------------------------------------------------------------------------------------- a car as it stands on a deck, close enough to walk past
def _car(v):
    """A family car: its body rounded in plan and leaning in above the waist, arches, wheels with rims, panes, lamps, mirrors, plates without a number."""
    import manifold3d as m3

    from ...vehicles.kit import part, rounded
    from ..cabin import ccw
    from ..hull import arrays
    if K.light():
        return Model([PL.slab("CAR", v.tone, -2.1, 2.1, -.88, .88, .25, .85, 0), PL.slab("CAR", "glass", -1.5, .7, -.72, .72, .85, 1.42, 0)])
    seg = 2 if PL.plain() else 6

    def prism(P, w):
        return m3.CrossSection([ccw(E(P))]).extrude(2 * w).rotate([90, 0, 0]).translate([0, w, 0])
    L = [(-2.16, .30), (-2.20, .62), (-2.14, .92), (-1.92, 1.02), (.98, 1.00), (1.70, .90), (2.06, .78), (2.17, .58), (2.14, .30), (2.0, .21), (-2.0, .21)]
    plan = m3.CrossSection([ccw(rounded(E([(-2.2, -.90), (2.2, -.90), (2.2, .90), (-2.2, .90)]), .42, seg))])
    body = prism(L, 1.2) ^ plan.extrude(3)
    sill = m3.Manifold.hull_points([(x, s * y, z) for s in (-1, 1) for x in (-2.3, 2.3) for y, z in ((.80, .15), (.90, .50), (.90, .72), (.82, 1.10))])
    body = body ^ sill
    for x in (-1.32, 1.36):
        body = body - m3.Manifold.cylinder(2.4, .37, .37, 10 * seg if seg > 2 else 14).rotate([90, 0, 0]).translate([x, 1.2, .32])
    top = m3.Manifold.hull_points([(x, s * y, z) for s in (-1, 1) for x, y, z in ((-1.98, .72, .98), (-1.86, .80, .98), (.98, .80, .98), (1.12, .66, .98), (-1.50, .56, 1.40), (-1.30, .62, 1.45), (.10, .62, 1.47), (.28, .55, 1.42))])
    roof = m3.Manifold.hull_points([(x, s * y, z) for s in (-1, 1) for x, y, z in ((-1.52, .575, 1.385), (.30, .57, 1.40), (-1.28, .55, 1.475), (.08, .55, 1.49))])
    out = []
    for n, m, M in (("CAR", v.tone, body), ("CAR GLASS", "glass", top), ("CAR ROOF", v.tone, roof)):
        V, T = arrays(M)
        out.append(part(n, m, V, T, 40))
    for s in (-1, 1):                                                      # the posts between the panes
        for a, b in (((1.02, .775, .99), (.24, .60, 1.42)), ((-.30, .815, .99), (-.38, .635, 1.45)), ((-1.18, .815, .99), (-1.06, .635, 1.45)), ((-1.93, .76, .99), (-1.47, .585, 1.41))):
            out.append(PL.tube("CAR POST", v.tone if b[0] in (.24, -1.47) else "black", [(a[0], s * a[1], a[2]), (b[0], s * b[1], b[2])], .032, 6))
        for x in (-1.32, 1.36):
            out += [PL.cyl("CAR WHEEL", "rubber", (x, s * .66, .32), (x, s * .88, .32), .32, 24, bevel=.03), PL.cyl("CAR RIM", "silver", (x, s * .875, .32), (x, s * .89, .32), .215, 20), PL.cyl("CAR HUB", "black", (x, s * .885, .32), (x, s * .90, .32), .05, 10)]
            if not PL.plain():
                out += [PL.slab("CAR SPOKE GAP", "black", x - .02, x + .02, *sorted((s * .885, s * .894)), .32 + .08, .32 + .19, 0).moved(E([[math.cos(q), 0, math.sin(q)], [0, 1, 0], [-math.sin(q), 0, math.cos(q)]]), E([x, 0, .32]) - E([[math.cos(q), 0, math.sin(q)], [0, 1, 0], [-math.sin(q), 0, math.cos(q)]]) @ E([x, 0, .32])) for q in np.arange(5) * 2 * math.pi / 5]
        out += [PL.rbox("CAR MIRROR", "black", (.12, .17, .12), (.80, s * .94, 1.02), .03, 1), PL.rbox("CAR LAMP", "clear", (.16, .38, .11), (2.02, s * .60, .70), .03, 1), PL.rbox("CAR LAMP", "box_red", (.10, .34, .13), (-2.12, s * .66, .78), .03, 1)]
        out += [PL.slab("CAR SEAM", "black", x - .006, x + .006, *sorted((s * .885, s * .903)), .38, .96, 0) for x in (.98, -.33, -1.12)] + [PL.rbox("CAR HANDLE", v.tone, (.16, .02, .03), (x, s * .905, .86), .008, 0) for x in (-.18, -1.0)]
    out += [PL.slab("CAR SILL", "black", -1.0, 1.0, -.86, .86, .17, .27, 0), PL.rbox("CAR GRILLE", "black", (.05, .9, .16), (2.15, 0, .46), .02, 1), PL.rbox("CAR PLATE", "white", (.02, .5, .11), (2.18, 0, .36), 0, 0), PL.rbox("CAR PLATE", "yellow", (.02, .5, .11), (-2.20, 0, .52), 0, 0)]
    return Model(S._joined(out))


CAR = Unit("road_car", "Car", _car, fields=(Field("tone", "Colour", tuple(Option(i, t) for i, t in COLOURS)),), size=lambda v: (4.42, 1.9, 1.5), fine=4.0, normal=2.0)
MODULES = (HOUSE, CAR)
