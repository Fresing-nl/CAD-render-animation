"""How cars come into a closed body and stand in it (task 0893b; no Blender): a rear wall that is the ramp or a lift as wide as the body, both with a tip that folds out;
a deck inside that goes up and down on four posts; and all of it as places for the planner (``core/park_slots``). ``d`` = metres behind the front wall."""
from __future__ import annotations

import math
from dataclasses import replace

import numpy as np

from .. import interior_fittings as fittings
from ..kit import Door, rect
from . import _fittings as H, _rooms as R
from ._closed import FLOOR, SUB, rear_frame, tape

HINGE = .008                             # the wall that comes down turns about its outer edge: nothing of it dips into the sill
BEHIND = .054                            # how far behind the rear frame a lift's wall lies
REST = .036                              # the inner deck let down lies this much over the floor: over the wheel tracks' edges
HEAD, SILL = .17, .012                   # the rear frame's head; the opening begins this much above the floor
THICK, GAP, EDGE, LIP = .065, .06, .10, .60        # the inner deck; air over a car; from its ends to the walls; its rear end runs out thin, for the wheels
LEAST = 1.12                             # metres a low car is high


def plate_long(top) -> float:
    """How long the wall that comes down is, hinge to upper edge."""
    return top - HEAD - .03 - FLOOR - SILL


def tip_long(v, top) -> float:
    p = plate_long(top)
    return round(min(p - .12, max(.5, whole(v, top) - p)), 3)


def whole(v, top) -> float:
    """The way from the hinge to the road: long enough that a car does not touch with its belly at the top – an ordinary one into a box, a low one onto two decks."""
    return getattr(v, "way_long", None) or (6.6 if top > 2.75 else 5.6)


def boards(v, top) -> float:
    """What the wall and its tip are too short for: loose boards that hook in at the end, one before each wheel."""
    n = whole(v, top) - plate_long(top) - tip_long(v, top)
    return round(n, 3) if n > .25 else 0.0


def drop(v) -> float:
    """The hinge's height above the road."""
    return v.frame_z + FLOOR + SILL


def slope(v, top) -> float:
    """How steep the ramp lies, radians."""
    return math.asin(min(.8, (drop(v) - .02) / (plate_long(top) + tip_long(v, top) + boards(v, top))))


def reach(v, top) -> float:
    """Metres behind the body."""
    n = plate_long(top) + tip_long(v, top)
    return (n if getattr(v, "way", "lift") == "lift" and v.lift_at != "ramp" else (n + boards(v, top)) * math.cos(slope(v, top))) + .06 + (BEHIND if getattr(v, "way", "lift") == "lift" else 0)


def rear(b, v, is_open: bool, at="floor", up=0.0):
    """The rear frame with its wall that comes down. ``way`` ramp: it lies on the road; lift: it lies level and goes up and down in two columns, ``at`` road / floor / deck (``up`` = that deck's
    height above the floor). -> the frame's opening."""
    fr = y1, z0, zt = rear_frame(b, "alu", buffer=False, head=HEAD)
    lift, p, t = getattr(v, "way", "lift") == "lift", plate_long(b.top), tip_long(v, b.top)
    L = b.L + (BEHIND if lift else 0)                                        # (a lift's wall lies behind the frame: it must pass the sill on its way down)
    hi, node = z0 + p, "way"
    put = dict(node=node)
    b.box("WAY PLATE", "body", (L - .046, L - .006), (-y1 + .010, y1 - .010), (z0 + .004, hi), .004, zone=2, **put)
    b.box("WAY FACE", "alu", (L - .054, L - .045), (-y1 + .014, y1 - .014), (z0 + .008, hi - .004), 0, seg=0, **put)
    tip = dict(node="way_tip")
    b.box("WAY TIP", "alu", (L - .098, L - .062), (-y1 + .06, y1 - .06), (hi - t, hi - .012), .004, **tip)
    if b.near:
        f, g = H.Face(b, node, rear=True), H.Face(b, "way_tip", rear=True)
        if lift and b.v.close:
            fittings.platform(b, L, y1, z0, hi, t)
        for y in (-y1 + .012, y1 - .052):
            b.box("WAY EDGE", "alu", (L - .060, L + .002), (y, y + .040), (z0 + .004, hi), .005, **put)
        for z in np.arange(z0 + .16, hi - t - .05, .16 if b.v.close else .64):   # the grip
            b.box("WAY GRIP", "alu", (L - .060, L - .053), (-y1 + .08, y1 - .08), (z, z + .014), .002, **put)
        for z in np.arange(hi - t + .10, hi - .05, .16 if b.v.close else .64):   # (the tip's upper face looks at the plate while it is folded)
            b.box("WAY GRIP", "alu", (L - .063, L - .057), (-y1 + .10, y1 - .10), (z, z + .014), .002, **tip)
        for y in (-.80, 0, .80):
            b.box("TIP RIB", "alu", (L - .116, L - .096), (y - .03, y + .03), (hi - t + .06, hi - .05), .004, **tip)
            b.rod("WAY HINGE", "steel", [(L - .054, y - .12, hi - .004), (L - .054, y + .12, hi - .004)], .012, b.v.pick(10, 4, 4), **tip)
            b.rod("WAY HINGE", "steel", [(L + HINGE, y - .12, z0 - .002), (L + HINGE, y + .12, z0 - .002)], .021, b.v.pick(10, 4, 4), node="way_lift" if lift else "body")
        for q in np.linspace(z0 + .35, hi - .30, 4):                          # stiffeners outside
            b.box("WAY RIB", "body", (L - .008, L + .006), (-y1 + .012, y1 - .012), (q - .030, q + .030), .004, zone=2, **put)
        f.box("WAY CATCH", "galv", (y1 - .13, y1 - .07), (L - .008, L + .020), (hi - .17, hi - .05), .006)
        f.box("PULL HANDLE", "black", (.38, .52), (L - .008, L + .024), (z0 + 1.10, z0 + 1.135), .006)
        g.heads([(y1 - .16, L - .098, z) for z in (hi - t + .10, hi - .14)], .010, "steel", "bolt", out="in")
    far = 90.0 if lift and at != "ramp" else 90 + math.degrees(slope(v, b.top))
    b.hinge(node, (L + HINGE, 0, z0), "y", far, 1.0 if is_open else 0.0)
    b.hinge("way_tip", (L - .054, 0, hi - .004), "y", 180.0, 1.0 if is_open else 0.0)
    b.doors["way_tip"] = replace(b.doors["way_tip"], on=node)
    extra = boards(v, b.top) if is_open and (not lift or at == "ramp") else 0
    if extra:                                                                # hooked in at the tip's end, down to the road
        c, s, n = math.cos(slope(v, b.top)), math.sin(slope(v, b.top)), p + t
        at_ = lambda u, w: (L + HINGE + u * c + (w + .028) * s, z0 - u * s + (w + .028) * c)      # noqa: E731
        o = [at_(n - .10, .004), at_(n - .10, .030), at_(n + .03, .062), at_(n + extra - .02, .050), at_(n + extra, .030), at_(n + .03, .012)]
        for y in (.76,):
            b.across("LOADING BOARD", "alu", o, y - .20, y + .20, both=True)
            for w in (y - .205, y + .205) if b.near else ():
                b.across("LOADING BOARD", "alu", [at_(n - .02, .010), at_(n - .02, .092), at_(n + extra - .10, .080), at_(n + extra - .02, .034)], w - .012, w + .012, both=True)
            if b.v.close:
                for u in np.arange(n + .12, n + extra - .10, .12):
                    b.across("WAY GRIP", "alu", [at_(u, .040), at_(u, .066), at_(u + .012, .066), at_(u + .012, .040)], y - .18, y + .18, both=True)
    if lift:                                                                 # the columns, the slides and the cylinders' chains
        to = {"road": -(drop(v) - THICK), "deck": up}.get(at, 0.0) or -(drop(v) - THICK)
        b.hinge("way_lift", (L, 0, z0), "slide", (0, 0, to), 1.0 if is_open and at not in ("floor", "ramp") and (at == "road" or up) else 0.0)
        b.doors[node] = replace(b.doors[node], on="way_lift")
        low, d0, h = -v.frame_z + .20, b.L + .002, b.h                      # a guide behind each rear post, open towards the middle; a shoe with rollers runs in it and carries the wall's hinge
        o = [(d0, h - .078), (d0, h), (d0 + .100, h), (d0 + .100, h - .078), (d0 + .070, h - .078), (d0 + .070, h - .070), (d0 + .092, h - .070), (d0 + .092, h - .008), (d0 + .008, h - .008), (d0 + .008, h - .070), (d0 + .030, h - .070), (d0 + .030, h - .078)]
        b.upright("LIFT GUIDE", "alu", o if b.near else rect(d0, h - .078, d0 + .10, h, 0), low, b.top - .118, both=True)
        if b.near:
            on = dict(both=True, node="way_lift")
            b.box("LIFT SHOE", "dark", (d0 + .012, d0 + .088), (h - .066, h - .012), (z0 + .10, z0 + .46), .004, **on)
            b.box("LIFT ARM", "steel", (d0 + .034, d0 + .066), (y1 - .008, h - .060), (z0 - .035, z0 + .46), .004, **on)
            b.rod("LIFT PIN", "steel", [(L + HINGE, y1 - .060, z0), (L + HINGE, h - .062, z0)], .016, b.v.pick(12, 3, 3), **on)
            up_ = to if is_open and at not in ("floor", "ramp") and (at == "road" or up) else 0.0
            b.box("LIFT CHAIN", "steel", (d0 + .042, d0 + .058), (h - .050, h - .030), (z0 + .455 + up_, b.top - .16), 0, both=True, seg=0)
            b.box("LIFT HEAD", "chassis", (d0 - .001, d0 + .104), (h - .074, h + .002), (b.top - .165, b.top - .114), .006, both=True)
            b.box("LIFT GUIDE FOOT", "chassis", (d0 - .001, d0 + .104), (h - .082, h + .002), (low - .006, low + .020), .004, both=True)
            b.box("GUIDE BRACKET", "chassis", (b.L - .10, d0 + .001), (h - .070, h - .004), (z0 - .30, z0 - .175), .004, both=True)
            b.box("LIFT SWITCH", "black", (b.L - .60, b.L - .51), (b.h - R.IN - .05, b.h - R.IN + .002), (FLOOR + 1.1, FLOOR + 1.28), .008)
            for k, m in enumerate(("mark_green", "yellow_hose", "red_hose")) if b.v.close else ():
                b.rod("LIFT SWITCH", m, [(b.L - .555, b.h - R.IN - .062, FLOOR + 1.14 + .05 * k), (b.L - .555, b.h - R.IN - .048, FLOOR + 1.14 + .05 * k)], .013, 10)
    elif b.near:                                                             # springs that take its weight
        for s in (1, -1):
            b.rod("WAY SPRING", "black", [(L - .152, s * (b.h - R.IN - .032), z0 + 1.35), (L - .152, s * (b.h - R.IN - .032), z0 + .35)], .030, 12)
            b.box("WAY SPRING", "galv", (L - .175, L - .130), (s * (b.h - R.IN - .04) - .020, s * (b.h - R.IN - .04) + .042 if s > 0 else s * (b.h - R.IN - .04) + .020), (z0 + 1.32, z0 + 1.42), .003)
    tape(b, b.h - .009, .188, (L + .010, y1, FLOOR + .10, zt - .07) if not is_open else None, b.h - .0105)
    return fr


# --------------------------------------------------------------------------------------------- the deck inside
def deck_at(top) -> float:
    """Its upper face above the frame: as much air under it as over it."""
    return round((FLOOR + SILL + THICK + top - .075) / 2, 4)


def clear(top, decks: int) -> float:
    """How high a car may be on each deck."""
    return (top - .075 - deck_at(top) if decks > 1 else top - .075 - FLOOR - SILL) - GAP


def inner_deck(b, d0, d1, z, down=0.0, node="inner_deck", far=None):
    """A deck of aluminium planks with two wheel tracks, on four posts with chains; ``down`` = 0 … 1 let down onto the floor; ``far`` = metres it goes when that is somewhere else (+ up)."""
    y = b.h - R.IN - .055
    put = dict(node=node)
    e = d1 - LIP + .02
    b.across("INNER DECK", "alu", [(d0, z - THICK + .012), (d1, z - THICK + .012), (d1, z - THICK + .024), (e, z - .004), (d0, z - .004)], -y, y, **put)
    if b.near:
        for s in (1, -1):
            b.box("DECK SIDE", "alu", (d0 - .004, d1 + .004), (s * y - .03, s * y + .03), (z - THICK, z + .025), .005, **put)
        for q in np.arange(d0 + .35, d1 - .1, .55 if b.v.close else 1.10):
            b.box("DECK RIB", "alu", (q - .025, q + .025), (-y + .03, y - .03), (z - THICK, z - THICK + .024), .003, **put)
        R.track(b, d0 + .02, e, z, node=node)
        for d in (d0 + .16, d1 - .16):
            b.box("DECK POST", "galv", (d - .040, d + .040), (b.h - R.IN - .026, b.h - R.IN + .002), (FLOOR, b.top - .136), .003, both=True)
            for s in (1, -1):
                b.box("DECK SLIDE", "steel", (d - .058, d + .058), (s * (y + .0145) - .012, s * (y + .0145) + .012), (z - THICK, z + .045), .004, **put)
                for q in (d - .052, d + .052) if b.v.close else ():          # rollers beside the post
                    b.rod("DECK ROLLER", "black", [(q, s * (y + .026), z - .010), (q, s * (y + .046), z - .010)], .011, 10, **put)
            if b.v.close:
                H.Face(b).heads([(d, b.h - R.IN - .026, q) for q in np.arange(FLOOR + .20, b.top - .2, .15)], .008, "dark", "dot", out="in")
    b.hinge(node, (d0, 0, z), "slide", (0, 0, -(z - THICK - FLOOR - REST) if far is None else far), down)


def lay(d0, d1, n, most=R.CAR[0]) -> list:
    """(front, length) of ``n`` cars one behind the other."""
    if not n:
        return []
    long = min(most, (d1 - d0 - .10 * (n - 1)) / n)
    gap = (d1 - d0 - n * long) / (n + 1) if n > 1 else 0
    return [(d0 + gap * (k > 0) + k * (long + (.10 if n > 1 and gap < .10 else gap)), long) for k in range(n)]


def places(v, top, rows, decks=1, x0=0.0, name="Car box", weight=1900.0, up=None):
    """The same for the planner: ``rows`` = ((deck 0 / 1, front, length), …) as ``lay`` gives them; x0 = x of the body's front wall. -> ``park_slots.Site`` in the truck's own frame, z = 0 the road. The planner
    drives cars, it does not carry them: a lift lies tilted like a ramp for it (``lift_at`` ramp), and the inner deck comes down."""
    from ...import park_slots as P
    f, L, n = v.frame_z, v.length, plate_long(top) + tip_long(v, top) + boards(v, top)
    z0, zu, wide = f + FLOOR + SILL, f + (deck_at(top) if up is None else up), 2.20
    end, foot = x0 - L, x0 - L - n * math.cos(slope(v, top))
    box = lambda a, b, w=1.10: ((x0 - b, -w), (x0 - a, -w), (x0 - a, w), (x0 - b, w))          # noqa: E731
    two, room = decks > 1, clear(top, decks)
    out = {"way": "out"}
    D, B, S, N = [], [], [], []
    low_z = f + FLOOR + REST + THICK
    if two:                                                                  # the deck comes down to the ramp, the lower cars go in under it
        D.append(P.Deck("inner deck", {"road": P.At(), "down": P.At(low_z - zu)}, (x0, 0, zu), 0.0, seconds=20))
        B.append(P.Block("inner deck", box(EDGE, L - LIP - .22), zu - THICK, zu - .005, on="inner deck"))
        N.append(P.Lane("inner deck", [(end, 0, z0), (end + LIP, 0, low_z), (x0 - EDGE, 0, low_z)], wide, needs={**out, "inner deck": "down"}))
    D.append(P.Deck("way", {"road": P.At(ahead=n), "out": P.At()}, (end, 0, z0), 0.0, seconds=12))
    N.append(P.Lane("ramp", [(foot, 0, 0), (end, 0, z0)], wide, needs=out))
    N.append(P.Lane("floor", [(end, 0, z0), (x0 - EDGE, 0, z0)], wide, needs={**out, **({"inner deck": "road"} if two else {})}))
    k, above = [0, 0], tuple(f"U{q + 1}" for q in range(sum(1 for r in rows if r[0])))
    for deck, d, long in rows:
        k[deck] += 1
        on = "inner deck" if deck else ""
        S.append(P.Slot(f"{'U' if deck else 'L'}{k[deck]}", (x0 - d - long / 2, 0, zu if deck else z0), 0.0, long, wide, room, weight, lane="inner deck" if deck else "floor", on=on,
                        needs={**out, **({"inner deck": "down" if deck else "road"} if two else {})}, after=() if deck else above, title=f"Place {k[deck]}, {'upper deck' if deck else 'floor'}"))
    B += [P.Block("floor", box(0, L - .60), f + .05, z0 - .005), P.Block("cab", ((x0 + .1, -1.2), (x0 + 1.9, -1.2), (x0 + 1.9, 1.2), (x0 + .1, 1.2)), .4, 3.0),
          *(P.Block(f"side {w}", tuple(sorted(((x0, s * 1.20), (end, s * 1.20)))) + ((x0, s * 1.26), (end, s * 1.26)), f, top + f) for w, s in (("left", 1), ("right", -1)))]
    return P.Site(name, tuple(S), tuple(N), tuple(D), tuple(B))
