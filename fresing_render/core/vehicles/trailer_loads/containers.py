"""Containers, swap bodies and tank containers (task 0884f). x = 0 the front, z = 0 what it stands on. ISO 668: 2.438 m wide, 2.591 or 2.896 high; EN 284: swap bodies."""
from __future__ import annotations

import numpy as np

from .. import trailer_walls as TW
from ..spec import Field, Option
from ..trailer_bodies import _tools as G
from ..trailer_chassis._kit import Bench, Door
from ..trailer_frame import REAR_DOORS, Load

W, TALL, LOW = 2.438, 2.896, 2.591
TUNNEL = (.53, 3.32, .118)               # the slot a frame's neck goes into, on 40 ft and longer: half its width, its length, its height


def corners(s, d0, d1, z0, z1, w=W, name="CORNER CASTING"):
    """Eight castings with their holes: to the side, to the end, above."""
    for d, a, b, e in ((d0, d0, d0 + .178, -1), (d1, d1 - .178, d1, 1)):
        for z in (z0, z1 - .118):
            s.box(name, "body", (a, b), (w / 2 - .162, w / 2), (z, z + .118), .012, both=True)
            q, m = (a + b) / 2, z + .059
            if s.near:
                s.box("CASTING HOLE", "dark", (q - .040, q + .040), (w / 2 - .004, w / 2 + .001), (m - .031, m + .031), .001, 0, both=True)
                s.box("CASTING HOLE", "dark", tuple(sorted((d - e * .004, d + e * .001))), (w / 2 - .112, w / 2 - .050), (m - .031, m + .031), .001, 0, both=True)
                if z > z0:
                    s.box("CASTING HOLE", "dark", (q - .062, q + .062), (w / 2 - .113, w / 2 - .049), (z1 - .004, z1 + .001), .001, 0, both=True)


def goods(s, kind, d0, d1, half, z, high, node="body"):
    """What stands inside: pallets with cartons, or cartons from wall to wall."""
    if kind == "none" or not s.near:
        return
    g, step = G.draw(5, 100 * d1), .82
    n = max(1, int((d1 - d0) / step))
    show = range(n) if s.v.close and n < 9 else range(max(0, n - 3), n)          # (behind the last rows nobody looks)
    for k in show:
        a = d1 - (n - k) * step
        for y in (half / 2 + .005, -half / 2 - .005):
            h = high * (.9 if kind == "cartons" else float(g.choice([.45, .62, .80])))
            w = half / 2 - .02
            if kind == "pallets":
                for q in (a + .02, a + .36, a + .68):
                    s.box("PALLET", "wood", (q, q + .10), (y - w, y + w), (z, z + .14), .003, 0, node=node)
                s.box("PALLET", "wood", (a + .01, a + .79), (y - w, y + w), (z + .115, z + .144), .003, 0, node=node)
                lift = .145
            else:
                lift = .002
            m = max(1, round((h - lift) / .34))
            for q in range(m):
                z0, z1 = z + lift + (h - lift) * q / m, z + lift + (h - lift) * (q + 1) / m
                for i in (-1, 0, 1) if k == n - 1 or s.v.close else (0,):
                    c, b = (y + i * w * 2 / 3, w / 3) if k == n - 1 or s.v.close else (y, w)
                    s.box("CARTON", "carton", (a + .02, a + .78), (c - b + .003, c + b - .003), (z0 + .002, z1 - .002), .006, 0, node=node)


def shell(s, L, H, kind, inside):
    """The box: posts, rails, pressed walls that are seen from inside too, a wooden floor on cross members, doors on their hinges."""
    long, y, zone = L > 9, W / 2, 1
    s.zone = zone
    corners(s, 0, L, 0, H)
    tunnel = long and kind != "tank"
    for d in (0.0, L):
        a, b = (d + .01, d + .118) if d == 0 else (d - .118, d - .01)
        s.box("CORNER POST", "body", (a, b), (y - .12, y - .004), (.1, H - .1), .010, both=True)
    s.box("BOTTOM RAIL", "body", (.17, L - .17), (y - .05, y - .004), (.012, .165), .006, both=True)
    s.box("TOP RAIL", "body", (.17, L - .17), (y - .06, y - .004), (H - .075, H - .008), .006, both=True)
    flat = kind == "cooled"
    if flat:                                                             # smooth walls, thick, a cooler set in the front
        s.box("CONTAINER WALL", "body", (.10, L - .10), (y - .075, y - .012), (.15, H - .07), .004, both=True)
        for d in np.arange(1.2, L - .5, 1.2) if s.near else ():
            s.box("WALL JOINT", "alu", (d - .02, d + .02), (y - .012, y - .008), (.17, H - .08), .001, 0, both=True)
        s.box("COOLER FRAME", "body", (.012, .10), (-y + .12, y - .12), (.13, H - .10), .006)
        s.box("COOLER GRILLE", "dark", (.004, .014), (-.80, .80), (.55, 1.15), .004)
        for z in np.arange(.60, 1.13, .055) if s.v.close else ():
            s.box("COOLER SLAT", "grey", (-.004, .006), (-.78, .78), (z - .006, z + .010), .001, 0)
        s.box("COOLER PANEL", "alu", (.0, .013), (-.95, .95), (1.55, H - .28), .008)
        s.box("COOLER CONTROL", "black", (-.006, .012), (.30, .86), (1.24, 1.48), .008)
        for q in (-.45, .45):
            s.tube("COOLER FAN", "dark", [(-.003, q, 1.55 + (H - 1.83) / 2), (.004, q, 1.55 + (H - 1.83) / 2)], .22, s.v.pick(28, 16, 8))
    else:
        TW.ribbed(s, "CONTAINER WALL", "body", .12, L - .12, y - .012, .16, H - .07)
        TW.ribbed(s, "CONTAINER WALL", "body", -y + .11, y - .11, .012, .16, H - .07, .25, .045, end=1)
    s.box("FRONT RAIL", "body", (.008, .07), (-y + .1, y - .1), (H - .08, H - .008), .006)
    for y0, y1 in (((-y + .16, -TUNNEL[0] - .01), (TUNNEL[0] + .01, y - .16)) if tunnel else ((-y + .16, y - .16),)):
        s.box("FRONT RAIL", "body", (.008, .07), (y0, y1), (.012, .165), .006)
    if kind == "open":
        s.box("COVER", "tarp", (.02, L - .03), (-y + .03, y - .03), (H - .006, H + .018), .010, 1)
        for d in np.arange(.6, L - .3, .6) if s.near else ():
            s.tube("ROOF BOW", "galv", [(d, -y + .05, H - .03), (d, 0, H - .012), (d, y - .05, H - .03)], .016, 6)
            s.box("COVER EYE", "steel", (d - .015, d + .015), (y - .004, y + .003), (H - .16, H - .02), .002, 0, both=True)
    else:
        s.box("CONTAINER ROOF", "body", (.05, L - .05), (-y + .04, y - .04), (H - .045, H - .020), .004)
        for d in np.arange(.45, L - .3, .30) if s.near and not flat else ():       # pressed across
            s.box("ROOF RIB", "body", (d - .05, d + .05), (-y + .10, y - .10), (H - .021, H - .007), .006, 1)
    s.box("CONTAINER FLOOR", "alu" if flat else "wood", (.05, L - .06), (-y + .04, y - .04), (.122, .15), 0, 0)
    for d in np.arange(.45, L - .15, .305) if s.near else ():
        if tunnel and d < TUNNEL[1] + .05:
            s.box("FLOOR MEMBER", "body", (d - .022, d + .022), (TUNNEL[0] + .03, y - .05), (.02, .121), 0, 0, both=True)
        elif s.v.close or int(d / .305) % 2:
            s.box("FLOOR MEMBER", "body", (d - .022, d + .022), (-y + .05, y - .05), (.02, .121), 0, 0)
    if tunnel:
        s.box("TUNNEL WALL", "body", (.05, TUNNEL[1]), (TUNNEL[0], TUNNEL[0] + .03), (.012, .121), .002, both=True)
    s.box("DOOR HEAD", "body", (L - .10, L - .02), (-y + .1, y - .1), (H - .11, H - .008), .006)
    s.box("DOOR SILL", "body", (L - .10, L - .02), (-y + .1, y - .1), (.012, .15), .006)
    s.zone = 0
    G.door_leaves(s, L - .012, W - .02, .158, H - .118, "body", lining="body")
    goods(s, inside, .3, L - .25, y - .11, .152, H - .38)


def _iso(long, only_tall=False):
    def make(v):
        s = Bench(v)
        H = _high(v, only_tall)
        shell(s, long, H, v.kind, v.inside)
        return s.ready([(0, long, W / 2, 0, H)])
    return make


def _high(v, only_tall=False):
    return TALL if only_tall or v.tall == "high" else LOW


def tank_in_frame(v):
    """A tank container: a round vessel in a frame of 20 ft, for liquids of every kind."""
    s = Bench(v, zone=1)
    L, H, y = 6.058, LOW, W / 2
    corners(s, 0, L, 0, H)
    r, zc = 1.13, .16 + 1.13
    for d in (.0, L):
        a, b = (d + .02, d + .13) if d == 0 else (d - .13, d - .02)
        s.box("FRAME POST", "body", (a, b), (y - .13, y - .01), (.1, H - .1), .010, both=True)
        for z in (.03, H - .14):
            s.box("FRAME BEAM", "body", (a, b), (-y + .15, y - .15), (z, z + .11), .010)
        m = (a + b) / 2
        for q in (1, -1):
            s.tube("FRAME BRACE", "body", [(m, q * (y - .10), H - .60), (m, q * (y - .62), H - .10)], .045, 8)
            s.tube("FRAME BRACE", "body", [(m, q * (y - .10), .60), (m, q * (y - .62), .10)], .045, 8)
    for z in (.06, H - .06):
        s.tube("FRAME RAIL", "body", [(.15, y - .07, z), (L - .15, y - .07, z)], .045, 8, both=True)
    s.zone = 0
    look = "stainless" if v.look == "bare" else "body"
    G.shell(s, "TANK SHELL", look, .42, L - .42, zc, r, s.v.pick(56, 40, 14), .20)
    for d in np.linspace(.42, L - .42, 6) if s.near else ():
        G.hoop(s, d, zc, r, .05, .006, "alu" if look == "body" else "stainless")
    for d in (.62, L - .62):
        s.side_plate("FRAME SADDLE", "body", [(d - .10, .10), (d + .10, .10), (d + .06, .52), (d - .06, .52)], (.62, .66))
    top = zc + r
    TW.manhole(s, L / 2, top - .01, .27)
    s.box("VALVE BOX", "stainless", (L / 2 + .55, L / 2 + 1.05), (-.24, .24), (top - .05, top + .10), .012)
    G.catwalk(s, L / 2 - .3, L - .10, H - .10, -.85, -.42, rail=False)
    TW.ladder(s, L + .012, -.62, .25, H - .1, .34)
    s.tube("OUTLET", "stainless", [(L - .75, 0, zc - r + .02), (L - .30, 0, .28), (L - .05, 0, .28)], .055, 14)
    s.tube("OUTLET CAP", "stainless", [(L - .06, 0, .28), (L + .0, 0, .28)], .080, 16)
    s.tube("VALVE LEVER", "red_hose", [(L - .20, .05, .32), (L - .20, .26, .36)], .012, 6)
    s.box("DATA PLATE", "alu", (L - .015, L - .008), (.62, .95), (.70, .95), .002)
    return s.ready([(0, L, y, 0, H)])


# --------------------------------------------------------------------------------------------- swap bodies
LONG, GRID = {"745": 7.45, "715": 7.15, "782": 7.82}, 5.853
SWAP_H = 2.67


def swap(v):
    """A lorry's body that stands on four legs of its own; its locks lie as a 20 ft container's."""
    s = Bench(v)
    L, w, H, f, mid = LONG[v.size], 2.55, SWAP_H, .17, LONG[v.size] / 2
    y = w / 2
    for d in (mid - GRID / 2, mid + GRID / 2):
        s.box("SWAP CASTING", "chassis", (d - .089, d + .089), (y - .218, y - .056), (0, .118), .010, both=True)
        s.box("CASTING HOLE", "dark", (d - .040, d + .040), (y - .060, y - .0555), (.030, .090), 0, 0, both=True)
        s.box("SWAP BEARER", "chassis", (d - .06, d + .06), (-y + .22, y - .22), (.02, f - .031), .006)
    for d in np.arange(.35, L - .2, .55 if s.near else 1.8):
        s.box("SWAP BEARER", "chassis", (d - .025, d + .025), (-y + .06, y - .06), (f - .10, f - .031), .003)
    s.box("SWAP SILL", "chassis", (0, L), (y - .055, y - .003), (.055, f), .010, both=True)
    s.box("SWAP SILL", "chassis", (0, .06), (-y + .056, y - .056), (.055, f), .010)
    s.box("SWAP FLOOR", "plywood", (.03, L - .05), (-y + .06, y - .06), (f - .03, f), 0, 0)
    for d in (mid - 2.45, mid + 2.45) if s.near else ():               # where a grab takes it
        s.box("GRAB EDGE", "yellow_hose", (d - .20, d + .20), (y - .010, y + .001), (.058, .105), .002, both=True)
    s.zone = 1
    if v.kind == "box":
        s.box("SWAP SIDE", "body", (.04, L - .09), (y - .040, y - .006), (f, H - .06), .002, 0, both=True)
        s.box("SWAP FRONT", "body", (.004, .045), (-y + .05, y - .05), (f, H - .06), .002, 0)
        for d in np.arange(1.24, L - .6, 1.24) if s.near else ():
            s.box("SWAP JOINT", "alu", (d - .020, d + .020), (y - .010, y - .001), (f + .01, H - .07), .003, both=True)
    else:
        TW.curtain(s, .10, L - .12, y - .012, f - .06, H - .09)
        TW.ribbed(s, "SWAP FRONT", "body", -y + .06, y - .06, .008, f - .05, H - .07, .25, .03, end=1)
        for q in np.linspace(.9, L - .9, 3) if s.near else ():
            s.box("SWAP POST", "alu", (q - .04, q + .04), (y - .11, y - .06), (f, H - .09), .006, both=True)
    s.box("SWAP RAIL", "alu", (0, L - .06), (y - .06, y), (H - .10, H), .014, both=True)
    s.box("SWAP RAIL", "alu", (0, .06), (-y + .061, y - .061), (H - .10, H - .004), .012)
    s.box("SWAP CORNER", "alu", (0, .075), (y - .075, y), (f, H - .1), .018, 2 if s.v.close else 1, both=True)
    s.box("SWAP CORNER", "alu", (L - .12, L - .056), (y - .055, y), (f, H - .1), .010, both=True)
    s.box("SWAP ROOF", "body" if v.kind == "box" else "tarp", (.03, L - .06), (-y + .05, y - .05), (H - .035, H - .012), 0, 0)
    s.zone = 0
    G.door_leaves(s, L - .008, w - .01, f + .006, H - .01, "body")
    goods(s, v.inside, .3, L - .25, y - .10, f + .001, H - .45)
    # four legs in brackets under the frame: folded they lie along it
    long, k, yl = min(1.32, v.floor + .031), .045, y - .13
    for tag, d, q in (("f", mid - GRID / 2 + .40, 1), ("r", mid + GRID / 2 - .40, -1)):
        s.box("LEG BRACKET", "chassis", (d - .085, d + .085), (yl - .065, yl + .065), (-.01, .115), .008, both=True)
        n = "swap_leg_" + tag
        s.tube("SWAP LEG", "galv", [(d - q * .02, yl, k), (d + q * long, yl, k)], .036, v.pick(16, 10, 6), both=True, node=n)
        s.box("SWAP LEG FOOT", "galv", tuple(sorted((d + q * long, d + q * (long + .014)))), (yl - .08, yl + .08), (k - .06, k + .06), .004, both=True, node=n)
        s.tube("SWAP LEG STAY", "galv", [(d + q * .75, yl, k), (d + q * .30, yl - .09, k + .02)], .014, 6, both=True, node=n)
        s.m.doors[n] = Door((s.x(d), 0.0, k), "y", q * 90.0)
    return s.ready([(0, L, y, 0, H)])


_LOCKS = (("locks", "A container needs a frame with locks for it"),)
_DOORS = Field("doors", "Its doors", (Option("closed", "Closed", 1), Option("open", "Open all the way", 0)))
_AWAY = {("doors", "open"): {"door_rl": 1.0, "door_rr": 1.0}}
_LEGS = {**_AWAY, ("swap_legs", "down"): {"swap_leg_f": 1.0, "swap_leg_r": 1.0}}
_KIND = Field("kind", "Container", (Option("dry", "Closed, pressed steel", 5), Option("cooled", "Cooled", 1), Option("open", "Open top with a cover", 1)))
_TALL = Field("tall", "How high", (Option("plain", "2.59 m", 1), Option("high", "2.90 m", 1)))
_IN = Field("inside", "Inside", (Option("none", "Empty", 2), Option("pallets", "Pallets", 1), Option("cartons", "Cartons to the roof", 1)))
_OPEN = {"states": (_DOORS,), "away": _AWAY, "special": lambda v: v.doors == "open", "aside": lambda v: .10 if v.doors == "open" else 0.0, "moving": REAR_DOORS, "on": "locks", "needs": _LOCKS, "close": True}


def _mass(empty, full):
    return lambda v: empty if v.inside == "none" else full * (.6 if v.inside == "cartons" else 1)


def _one(i, label, long, weight, empty, full, only_tall=False):
    return Load(i, label, G.opens(_AWAY)(_iso(long, only_tall)), weight=weight, fields=(_KIND, _IN) if only_tall else (_KIND, _TALL, _IN), size=lambda v: (long, W, _high(v, only_tall) + (.018 if v.kind == "open" else 0)), mass=_mass(empty, full), **_OPEN)


MODULES = (
    _one("c20", "20 ft container", 6.058, 2, 2.2, 14.0), _one("c30", "30 ft container", 9.125, .5, 3.0, 18.0), _one("c40", "40 ft container", 12.192, 4, 3.8, 20.0),
    _one("c45", "45 ft container, high", 13.716, 2, 4.8, 20.0, True),
    Load("tank20", "Tank container, 20 ft", tank_in_frame, weight=1, fields=(Field("look", "Its skin", (Option("painted", "Painted", 1), Option("bare", "Bare stainless steel", 1))),), on="locks", needs=_LOCKS, size=lambda v: (6.058, W, LOW), mass=24.0, close=True),
    Load("swap", "Swap body on legs", G.opens(_LEGS)(swap), weight=1.5, asks=("floor",), on="locks", needs=_LOCKS, size=lambda v: (LONG[v.size], 2.55, SWAP_H), mass=_mass(2.7, 12.0), away=_LEGS, special=lambda v: v.doors == "open" or v.swap_legs == "down", aside=lambda v: .10 if v.doors == "open" else 0.0,
         fields=(Field("size", "Length", (Option("745", "7.45 m", 3), Option("715", "7.15 m", 1), Option("782", "7.82 m", 1))), Field("kind", "Built as", (Option("box", "Box", 1), Option("curtain", "Curtain sides", 1))), _IN),
         states=(_DOORS, Field("swap_legs", "Its legs", (Option("folded", "Folded", 1), Option("down", "Down", 0)))), moving={**REAR_DOORS, "swap_leg_f": "Swap body's front legs", "swap_leg_r": "Swap body's rear legs"}, close=True),
)
