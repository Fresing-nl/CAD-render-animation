"""Machines on wheels behind a van (task 0884i): generator, compressor, light tower, cable drum, cable winch, a board with an arrow for road works.
Real sizes: tasks/0884/REF-trailers.md i. x = 0 the bed's front edge, z = 0 its top."""
from __future__ import annotations

import math

import numpy as np

from ..chassis import _steel as S
from ..kit import FRONT, plate
from ..spec import Field, Number, Option
from ..trailer_chassis._kit import Bench, Door, revolve
from ..trailer_frame import Body
from . import _small as K, _tools as G

OWN = (("own_floor", "It stands on the light frame without a floor"),)
_opt = lambda i, label, *o: Field(i, label, tuple(Option(*q) for q in o))                              # noqa: E731
_n = lambda s, a, b, c: s.v.pick(a, b, c)                              # noqa: E731


def _fork_pockets(s, d, w):
    for q in (-.35, .35):
        s.box("FORK POCKET", "dark", (d + q - .09, d + q + .09), (-w - .002, w + .002), (.03, .10), .004, 0)


def _engine(s, d0, d1, z, node="body"):
    """An engine as one sees it under an open hood: block, head, cooler, filter, pipes."""
    L = d1 - d0
    s.box("ENGINE BLOCK", "castiron", (d0 + .26 * L, d0 + .72 * L), (-.17, .17), (z, z + .34), .025, 1, node=node)
    s.box("ENGINE HEAD", "grey", (d0 + .28 * L, d0 + .70 * L), (-.11, .11), (z + .34, z + .47), .02, 1, node=node)
    s.box("COOLER", "black", (d0 + .02, d0 + .10), (-.32, .32), (z, z + .52), .01, node=node)
    if not s.near:
        return
    for q in np.linspace(-.28, .28, 12 if s.v.close else 7):
        s.box("COOLER FIN", "alu", (d0 + .10, d0 + .106), (q - .004, q + .004), (z + .03, z + .49), 0, 0, node=node)
    s.add(revolve("ENGINE FAN", "black", [(0, -.02), (.21, -.02), (.21, .02), (0, .02)], _n(s, 24, 14, 8), "x", node=node).moved(t=(s.x(d0 + .17), 0, z + .26)))
    s.add(S.turned("AIR FILTER", "black", [(0, 0), (.09, 0), (.095, .02), (.095, .24), (.08, .26), (0, .26)], (s.x(d0 + .34 * L), .24, z + .42), (s.x(d0 + .9 * L), .24, z + .42), _n(s, 20, 12, 6), node=node))
    s.add(S.turned("OIL FILTER", "mark_blue", [(0, 0), (.045, 0), (.048, .01), (.048, .13), (0, .14)], (s.x(d0 + .5 * L), -.20, z + .20), (s.x(d0 + .5 * L), -.20, z - 1), _n(s, 16, 10, 6), node=node))
    s.tube("ENGINE PIPE", "steel", [(d0 + .36 * L, -.12, z + .42), (d0 + .36 * L, -.22, z + .44), (d0 + .62 * L, -.24, z + .44), (d0 + .70 * L, -.24, z + .52)], .028, 10, node=node, spline=3)
    s.tube("ENGINE HOSE", "black", [(d0 + .10, .20, z + .46), (d0 + .22 * L, .20, z + .52), (d0 + .32 * L, .06, z + .44)], .025, 8, node=node, spline=3)


# --------------------------------------------------------------------------------------------- generator, compressor
def _hood_line(L, H, r, seg):
    return K.curve((.0, .0, 0), (.0, H, r), (L, H, r), (L, .0, 0), seg=seg)


def generator(v):
    """A sound-proofed box: doors in both sides, a panel at the rear, a lifting eye on top."""
    s = Bench(v, zone=1)
    L, w, H, t = v.long, v.wide / 2, v.height, .022
    n = max(1, round((L - .5) / 1.05))
    bay = np.linspace(.32, L - .32, n + 1)
    holes = [K.hole(a + .03, b - .03, .16, H - .20, .03, K._pick(s, 3)) for a, b in zip(bay[:-1], bay[1:])]
    line = _hood_line(L, H, .07, K._pick(s, 5))
    K.sides(s, "MACHINE WALL", "body", line, 2 * w, t, holes, holes)
    K.bent(s, "MACHINE HOOD", "body", line, 2 * (w - t), t)
    K.edging(s, "MACHINE EDGE", "body", line, 2 * w, .014)
    s.box("MACHINE BASE", "black", (-.02, L + .02), (-w - .015, w + .015), (.0, .13), .012)
    _fork_pockets(s, L / 2, w + .015)
    for q, side in ((1, "l"), (-1, "r")):
        for k, (a, b) in enumerate(zip(bay[:-1], bay[1:])):
            K.side_leaf(s, f"hatch_{k + 1}{side}", q, w, a + .03, b - .03, .16, H - .20, "body", "front" if k % 2 == 0 else "rear", 150.0, .03, name="MACHINE DOOR")
            if s.near:                                                # louvres the air goes in through
                for z in np.arange(.30, min(.75, H * .55), .055):
                    s.box("LOUVRE", "black", (a + .22, b - .14), K.span(q, w + .001, w + .009), (z - .013, z + .013), .003, node=f"hatch_{k + 1}{side}")
    _engine(s, .30, L - .75, .16)
    s.box("ALTERNATOR", "grey", (L - .80, L - .30), (-.22, .22), (.16, .58), .05, 2 if v.close else 1)
    # the panel: a window over the gauges, below it the sockets
    s.box("CONTROL PANEL", "black", (L - .004, L + .012), (-w * .72, w * .10), (H * .52, H - .16), .010)
    s.box("CONTROL SCREEN", "glass", (L + .010, L + .016), (-w * .62, -w * .25), (H * .66, H * .80), .004)
    for j in range(4 if s.near else 0):
        c = -w * .60 + j * w * .19
        s.add(revolve("SOCKET", "mark_blue" if j < 3 else "lens_red", [(0, .05), (.036, .045), (.040, .0)], _n(s, 18, 10, 5), "x").moved(np.diag([-1.0, -1, 1]), t=(s.x(L), c, H * .34)))
        s.box("PANEL KNOB", "lens_red" if j == 0 else "plate_white", (L + .010, L + .026), (c - .014, c + .014), (H * .57, H * .60), .004)
    for z in np.arange(.24, H - .22, .07) if s.near else ():          # the air goes out at the front
        s.box("LOUVRE", "black", (-.010, .002), (-w * .75, w * .75), (z - .015, z + .018), .003)
    s.tube("EXHAUST", "steel", [(L * .30, -w * .45, H - .03), (L * .30, -w * .45, H + .10), (L * .30 + .05, -w * .45, H + .16)], .034, 12)
    s.side_plate("LIFTING EYE", "yellow_hose", K.curve((L / 2 - .10, H - .01, 0), (L / 2 - .04, H + .13, .03), (L / 2 + .04, H + .13, .03), (L / 2 + .10, H - .01, 0), seg=2), (-.008, .008), both=False, holes=[[(L / 2 + .024 * math.cos(q), H + .075 + .024 * math.sin(q)) for q in np.linspace(0, 2 * math.pi, 12, endpoint=False)]] if s.near else ())
    return s.ready([(0, L, w, 0, H)])


_HATCHES = {f"hatch_{k}{q}": f"Door {k}, {side}" for k in range(1, 5) for q, side in (("l", "left"), ("r", "right"))}


def compressor(v):
    """A low machine whose whole hood lifts up over the axle; behind it the taps for the hoses."""
    s = Bench(v, zone=1)
    L, w, H = v.long, v.wide / 2, v.height
    split = H * .42
    seg = K._pick(s, 5)
    s.box("MACHINE BASE", "black", (.012, L - .012), (-w + .022, w - .022), (.0, .10), .012)
    for q in (1, -1):                                                 # the lower half
        s.box("MACHINE SILL", "body", (.02, L - .02), K.span(q, w - .035, w), (.02, split - .006), .010)
    s.box("MACHINE SILL", "body", (.0, .035), (-w + .02, w - .02), (.02, split - .006), .010)
    s.box("MACHINE SILL", "body", (L - .035, L), (-w + .02, w - .02), (.02, split - .006), .010)
    low = [(0, split + .004, 0)]
    top = {"round": K.curve(*low, (.02, H * .86, .25), (L * .30, H, .5), (L - .12, H * .97, .30), (L, split + .004, 0), seg=seg), "square": K.curve(*low, (.0, H, .09), (L, H, .09), (L, split + .004, 0), seg=seg)}[v.look]
    wall = K.span(1, w - .022, w)
    for q in (1, -1):
        s.side_plate("MACHINE HOOD", "body", top, K.span(q, *wall), both=False, node="hood")
    K.bent(s, "MACHINE HOOD", "body", top, 2 * w - .044, .022, node="hood")
    K.edging(s, "MACHINE EDGE", "body", top, 2 * w, .020, node="hood")
    if s.near:
        for q in (1, -1):
            for z in np.arange(split + .10, H * .84, .055):
                s.box("LOUVRE", "black", (L * .52, L * .84), K.span(q, w + .001, w + .009), (z - .012, z + .012), .003, node="hood")
        for y in np.linspace(-w * .6, w * .6, 9):
            s.box("LOUVRE", "black", (-.012, .004), (y - .022, y + .022), (.14, split - .05), .003)
        s.tube("HOOD HANDLE", "black", [(L + .004, -.12, split + .07), (L + .045, -.12, split + .07), (L + .045, .12, split + .07), (L + .004, .12, split + .07)], .011, 8, node="hood")
    s.m.doors["hood"] = Door((s.x(.04), 0.0, split), "y", -52.0)
    _engine(s, .10, L * .62, .12)
    s.add(S.turned("OIL VESSEL", "body", [(0, 0), (.10, .01), (.155, .05), (.155, .55), (.10, .59), (0, .60)], (s.x(L * .80), .30, .32), (s.x(L * .80), -.30, .32), _n(s, 28, 16, 8)))
    s.box("CONTROL PANEL", "black", (L * .90, L - .05), (-.36, .02), (split - .03, split + .16), .010)
    for j in range(3):                                                # taps
        y = .10 + .15 * j
        s.add(S.turned("AIR TAP", "steel", [(0, 0), (.020, 0), (.020, .05), (.030, .05), (.030, .075), (.017, .078), (.017, .11), (0, .11)], (s.x(L - .01), y, split * .55), (s.x(L + 1), y, split * .55), _n(s, 14, 8, 5)))
        if s.near:
            s.box("AIR TAP LEVER", "lens_red", (L + .03, L + .10), (y - .008, y + .008), (split * .55 + .03, split * .55 + .038), .002)
    return s.ready([(0, L, w, 0, H * .9)])


# --------------------------------------------------------------------------------------------- the light tower
def _mast(v):
    """(height of the folded mast, sections, how far each of them slides)."""
    n = 6
    stow = v.height
    return stow, n, max(.05, (_tower_high(v) - v.floor - stow) / (n - 1))


def _tower_high(v):
    return v.mast_high or 7.0


def light_tower(v):
    s = Bench(v, zone=1)
    L, w = v.long, v.wide / 2
    H = .98
    line = K.curve((.0, .0, 0), (.0, H * .80, .10), (.24, H, .12), (L * .58, H, .06), (L * .58, .0, 0), seg=K._pick(s, 5))
    K.sides(s, "MACHINE WALL", "body", line, 2 * w * .80, .022, *(2 * [[K.hole(.16, L * .52, .18, H * .72, .03, K._pick(s, 3))]]))
    K.bent(s, "MACHINE HOOD", "body", line, 2 * w * .80 - .044, .022)
    K.edging(s, "MACHINE EDGE", "body", line, 2 * w * .80, .014)
    s.box("MACHINE BASE", "black", (-.01, L), (-w * .84, w * .84), (.0, .10), .012)
    for q, i in ((1, "hatch_l"), (-1, "hatch_r")):
        K.flap_up(s, i, q, w * .80, .16, L * .52, .18, H * .72, "body", 100.0, louvres=5, name="MACHINE DOOR")
    _engine(s, .10, L * .55, .12)
    stow, n, step = _mast(v)
    m = L * .74                                                       # the mast stands behind the machine
    s.box("MAST FOOT", "galv", (m - .15, m + .15), (-.15, .15), (.0, .16), .010)
    s.box("MAST WINCH", "black", (m + .10, m + .26), (-.11, .11), (.40, .62), .02)
    for k in range(n):
        r = .078 - .0095 * k
        node = "body" if k == 0 else f"mast_{k}"
        z0, z1 = .10 + .012 * k, stow - .30 + .035 * k
        s.box("MAST", "galv", (m - r, m + r), (-r, r), (z0, z1), .010, 1, node=node)
        s.box("MAST COLLAR", "galv", (m - r - .012, m + r + .012), (-r - .012, r + .012), (z1 - .07, z1 - .015 + .004 * (n - k)), .006, node=node)
        if k:
            s.m.doors[node] = Door((s.x(m), 0, z1), "slide", (0.0, 0.0, step), f"mast_{k - 1}" if k > 1 else "")
    top, z = f"mast_{n - 1}", stow - .30 + .035 * n + .02
    s.box("LAMP BAR", "galv", (m - .03, m + .03), (-w * .72, w * .72), (z - .03, z + .03), .006, node=top)
    s.tube("LAMP POST", "galv", [(m, 0, z - .08), (m, 0, z + .24)], .026, 8, node=top)
    s.box("LAMP BAR", "galv", (m - .025, m + .025), (-w * .72, w * .72), (z + .21, z + .25), .006, node=top)
    k = int(v.heads)
    for j in range(k):                                                # flat LED heads looking down and out
        row, col = divmod(j, max(1, k // 2) if k > 2 else k)
        many = max(1, k // 2) if k > 2 else k
        y = (col - (many - 1) / 2) * (2 * w * .72 / max(many, 1.6))
        look = 1 if col % 2 else -1
        zz = z + .23 * row - .04
        s.box("LAMP HEAD", "black", (m + look * .055 - .035, m + look * .055 + .035), (y - .17, y + .17), (zz - .02, zz + .19), .012, node=top)
        s.box("LAMP GLASS", "lens_white", (m + look * .092 - .004, m + look * .092 + .004), (y - .155, y + .155), (zz - .005, zz + .175), .003, node=top)
        if s.near:
            for q in np.linspace(-.13, .13, 6):
                s.box("LAMP FIN", "black", (m + look * .006, m + look * .024), (y + q - .004, y + q + .004), (zz, zz + .17), 0, 0, node=top)
    if s.near:                                                        # the curled cable beside the mast
        a = np.linspace(0, 2 * math.pi * 14, 14 * (8 if v.close else 6))
        s.tube("CURLED CABLE", "black", [(m - .16 + .035 * math.cos(q), .10 + .035 * math.sin(q), .30 + (stow - .75) * i / len(a)) for i, q in enumerate(a)], .006, 4)
    K.steadies(s, .16, L - .16, w * .80, .06, K.GROUND(v), out=.42)
    return s.ready([(0, L * .58, w * .8, 0, H), (m - .1, m + .1, .1, 0, stow), (m - .1, m + .1, w * .72, stow - .1, stow + .3)])


_MASTS = {f"mast_{k}": 1.0 for k in range(1, 6)}
_TOWER = {("mast", "up"): {**_MASTS, **{n: 1.0 for n in K.STEADY_NAMES}}, ("machine", "open"): {"hatch_l": 1.0, "hatch_r": 1.0}}
_HATCH_AWAY = {("machine", "open"): {n: 1.0 for n in _HATCHES}}
_MACHINE = Field("machine", "Its doors", (Option("shut", "Shut", 1), Option("open", "Open", 0)))


# --------------------------------------------------------------------------------------------- the cable drum
def _across(v):
    return v.across or 1.8


def _drum_z(v):
    return max(_across(v) / 2 - v.floor + .16, .30)                       # its middle above the bed, carried clear of the road


def cable_reel(s, d, z, R, wide, core, full, skin, node="drum", flange="wood"):
    """A drum of boards: two flanges, a core, the cable turn beside turn."""
    n = _n(s, 48, 32, 12)
    for q in (1, -1):
        a = q * wide / 2
        s.add(revolve("DRUM FLANGE", flange, [(.05, a), (R, a), (R, a + q * .055), (.05, a + q * .055)], n, "y", node=node, closed=True).moved(t=(s.x(d), 0, z)))
        if s.near:
            for y in np.linspace(-R * .92, R * .92, max(5, round(R / .11))):            # the joints of its boards
                h = math.sqrt(max(0, R * R - y * y)) * .985
                s.box("DRUM JOINT", "dark", (d - h, d + h), K.span(q, wide / 2 + .0545, wide / 2 + .0562), (z + y - .003, z + y + .003), 0, 0, node=node)
            s.add(revolve("DRUM RING", "galv", [(R - .003, a - q * .002), (R + .005, a - q * .002), (R + .005, a + q * .057), (R - .003, a + q * .057)], n, "y", node=node, closed=True).moved(t=(s.x(d), 0, z)))
            s.add(S.bolts("DRUM BOLT", "steel", [(s.x(d + core * .8 * math.cos(t)), a + q * .055, z + core * .8 * math.sin(t)) for t in np.arange(6) * math.pi / 3], (0, q, 0), .045, .020, node=node))
        s.add(revolve("DRUM HUB", "steel", [(.045, a + q * .055), (.13, a + q * .055), (.13, a + q * .063), (.045, a + q * .063)], _n(s, 24, 14, 6), "y", node=node, closed=True).moved(t=(s.x(d), 0, z)))
    r = core + (R * .90 - core) * full
    if full <= 0:
        s.add(revolve("DRUM CORE", flange, [(0, -wide / 2), (core, -wide / 2), (core, wide / 2), (0, wide / 2)], n, "y", node=node).moved(t=(s.x(d), 0, z)))
        return
    t = min(.065, (R - core) * .22)
    k = max(2, round(wide / t)) if s.near else 1
    if s.near:
        y = np.linspace(-wide / 2, wide / 2, k * (4 if s.v.close else 2) + 1)
        prof = [(r - t * .5 * (1 - abs(math.sin(math.pi * k * (q / wide + .5)))) * .9, q) for q in y]
    else:
        prof = [(r, -wide / 2), (r, wide / 2)]
    s.add(revolve("DRUM CABLE", skin, [(0, -wide / 2), *prof, (0, wide / 2)], n, "y", 50, node).moved(t=(s.x(d), 0, z)))


def drum_carrier(v):
    """Two arms that take a drum by its axle and swing it up off the road."""
    s = Bench(v, "body", zone=1)
    L, w, R = v.long, v.wide / 2, _across(v) / 2
    d, z = L * .56, _drum_z(v)
    arm = w - .09
    foot = (d - .80, .05)
    for q in (1, -1):
        s.side_plate("DRUM ARM", "body", [(foot[0] - .09, foot[1] - .07), (foot[0] + .12, foot[1] - .08), (d + .10, z - .12), (d + .13, z + .02), (d + .06, z + .10), (d - .10, z + .06), (foot[0] - .10, foot[1] + .10)], K.span(q, arm - .035, arm + .035), both=False, node="arms", bevel=.006 if v.close else 0)
        s.side_plate("ARM FOOT", "body", [(foot[0] - .14, -.01), (foot[0] + .14, -.01), (foot[0] + .07, .15), (foot[0] - .07, .15)], K.span(q, arm - .075, arm - .050), both=False)
        s.side_plate("ARM FOOT", "body", [(foot[0] - .14, -.01), (foot[0] + .14, -.01), (foot[0] + .07, .15), (foot[0] - .07, .15)], K.span(q, arm + .050, arm + .075), both=False)
        s.tube("ARM PIN", "steel", [(foot[0], q * (arm - .09), foot[1]), (foot[0], q * (arm + .09), foot[1])], .030, _n(s, 16, 10, 5))
        s.box("AXLE LATCH", "yellow_hose", (d - .07, d + .07), K.span(q, arm - .045, arm + .045), (z + .055, z + .085), .006, node="arms")
        s.tube("ARM RAM", "chassis", [(foot[0] - .42, q * (arm - .13), .03), (foot[0] - .10, q * (arm - .13), .12)], .035, _n(s, 16, 10, 5))
    s.tube("ARM TIE", "body", [(foot[0] - .02, -arm, foot[1] + .02), (foot[0] - .02, arm, foot[1] + .02)], .045, _n(s, 14, 10, 5), node="arms")
    turn = min(80.0, math.degrees(2 * math.asin(min(.6, (z + v.floor - R + .0) / (2 * math.hypot(d - foot[0], z - foot[1]))))) + 0.0)
    s.m.doors["arms"] = Door((s.x(foot[0]), 0.0, foot[1]), "y", turn)
    if v.full != "none":
        s.tube("DRUM AXLE", "steel", [(d, -arm - .06, z), (d, arm + .06, z)], .038, _n(s, 16, 10, 5), node="arms")
        cable_reel(s, d, z, R, 2 * arm - .30, R * .48, {"empty": 0.0, "half": .5, "full": 1.0}[v.full], {"black": "black", "red": "red_hose", "orange": "orange_plate"}[v.skin], "arms", "wood" if v.made == "wood" else "body")
    for e in (.18, L - .06):
        s.box("DRUM CROSS", "body", (e - .05, e + .05), (-w + .03, w - .03), (-.03, .06), .008)
    s.box("PUMP BOX", "black", (.10, .46), (-.22, .22), (.06, .36), .02)
    s.tube("PUMP LEVER", "steel", [(.30, .24, .16), (.22, .28, .52)], .012, 6)
    return s.ready([(d - R * .9, d + R * .9, arm - .15, z - R * .9, z + R * .9)] if v.full != "none" else [(0, L, w * .8, 0, .3)])


# --------------------------------------------------------------------------------------------- the cable winch
def cable_winch(v):
    """An engine under a hood, a drum with rope that is laid evenly, a driver's panel, two shields that hold it against the pull."""
    s = Bench(v, zone=1)
    L, w = v.long, v.wide / 2
    H = 1.02
    e = L * .46
    line = K.curve((.0, .0, 0), (.0, H, .10), (e, H, .06), (e, .0, 0), seg=K._pick(s, 5))
    K.sides(s, "MACHINE WALL", "body", line, 1.7 * w, .022, *(2 * [[K.hole(.12, e - .10, .18, H * .74, .03, K._pick(s, 3))]]))
    K.bent(s, "MACHINE HOOD", "body", line, 1.7 * w - .044, .022)
    K.edging(s, "MACHINE EDGE", "body", line, 1.7 * w, .014)
    for q, i in ((1, "hatch_l"), (-1, "hatch_r")):
        K.flap_up(s, i, q, .85 * w, .12, e - .10, .18, H * .74, "body", 100.0, louvres=5, name="MACHINE DOOR")
    _engine(s, .08, e - .05, .10)
    s.box("MACHINE BASE", "black", (-.01, L), (-w * .9, w * .9), (.0, .07), .010)
    d, R, wide = L * .70, .40, 1.15 * w
    z = R + .13
    n = _n(s, 40, 28, 10)
    s.add(revolve("ROPE DRUM", "steel", [(0, -wide / 2 - .002), (.17, -wide / 2 - .002), (.17, wide / 2 + .002), (0, wide / 2 + .002)], n, "y", node="drum").moved(t=(s.x(d), 0, z)))
    for q in (1, -1):
        s.add(revolve("DRUM FLANGE", "body", [(0, q * wide / 2), (R, q * wide / 2), (R, q * (wide / 2 + .016)), (0, q * (wide / 2 + .016))], n, "y", node="drum").moved(t=(s.x(d), 0, z)))
        s.side_plate("DRUM STAND", "body", [(d - .28, .05), (d + .28, .05), (d + .10, z + .10), (d - .10, z + .10)], K.span(q, wide / 2 + .05, wide / 2 + .065), both=False)
        s.tube("DRUM AXLE", "steel", [(d, q * (wide / 2 + .01), z), (d, q * (wide / 2 + .10), z)], .045, _n(s, 18, 10, 5))
        s.box("GEARBOX", "grey", (d - .13, d + .13), K.span(q, wide / 2 + .065, wide / 2 + .15), (z - .13, z + .13), .03) if q > 0 else None
    k = max(3, round(wide / .024)) if s.near else 1
    y = np.linspace(-wide / 2, wide / 2, k * 2 + 1)
    s.add(revolve("WINCH ROPE", "galv", [(0, -wide / 2)] + [(.300 + (.012 if j % 2 else 0), q) for j, q in enumerate(y)] + [(0, wide / 2)], n, "y", 50, node="drum").moved(t=(s.x(d), 0, z)))
    s.m.doors["drum"] = Door((s.x(d), 0.0, z), "y", -360.0)
    g = L - .22                                                       # the guide that lays the rope: a screw, on it two rollers
    s.tube("GUIDE SCREW", "steel", [(g, -wide / 2 - .05, z - .05), (g, wide / 2 + .05, z - .05)], .020, _n(s, 14, 8, 5))
    for q in (1, -1):
        s.side_plate("DRUM STAND", "body", [(g - .10, .05), (g + .06, .05), (g + .04, z), (g - .04, z)], K.span(q, wide / 2 + .05, wide / 2 + .065), both=False)
        s.tube("ROPE ROLLER", "chrome", [(g + .05, q * .045, z - .14), (g + .05, q * .045, z + .12)], .026, _n(s, 16, 10, 5))
    s.box("GUIDE SLIDE", "body", (g - .05, g + .09), (-.10, .10), (z - .17, z - .02), .010)
    s.tube("WINCH ROPE", "galv", [(d + .10, .0, z + .285), (g + .05, 0, z + .02), (L + .14, 0, z - .03)], .010, 6)
    s.box("ROPE END", "steel", (L + .13, L + .22), (-.022, .022), (z - .055, z - .005), .008)
    s.box("CONTROL PANEL", "black", (e + .02, e + .14), (-.85 * w, -.35 * w), (H * .62, H * .96), .015)
    s.box("CONTROL SCREEN", "glass", (e + .138, e + .144), (-.78 * w, -.56 * w), (H * .74, H * .88), .003)
    sh = min(.62, v.floor + .30)                                      # the shields at the rear fold down into the ground's edge
    for q, i in ((1, "shield_l"), (-1, "shield_r")):
        s.box("SHIELD ARM", "body", (L - .04, L + .02), K.span(q, w * .62, w * .74), (.02, sh), .006, node=i)
        s.box("SHIELD", "body", (L + .0, L + .03), K.span(q, w * .30, w * .95), (sh - .30, sh + .003), .008, node=i)
        s.m.doors[i] = Door((s.x(L), q * w * .68, .02), "y", (90.0 + math.degrees(math.asin(min(.98, (v.floor + .02) / sh)))))
    return s.ready([(0, e, .85 * w, 0, H), (d - R, d + R, wide / 2, .1, z + R)])


_WINCH_AWAY = {("shields", "down"): {"shield_l": 1.0, "shield_r": 1.0}, ("machine", "open"): {"hatch_l": 1.0, "hatch_r": 1.0}}


# --------------------------------------------------------------------------------------------- the arrow board
def arrow_board(v):
    """A board as wide as the trailer, red and white below, above it lamps in an arrow; folded forward for the road."""
    s = Bench(v, zone=1)
    L, w, H = v.long, v.wide / 2, v.height
    d, z0 = L * .72, .34
    s.box("BATTERY BOX", "body", (.10, .72), (-w * .55, w * .55), (.0, .42), .02)
    s.box("BATTERY LID", "body", (.085, .735), (-w * .55 - .015, w * .55 + .015), (.40, .45), .012)
    for q in (1, -1):
        s.box("BOARD STAND", "galv", (d - .05, d + .05), K.span(q, w * .45, w * .45 + .08), (.0, z0 + .05), .008)
        s.box("BOARD FRAME", "galv", (d - .01, d + .04), K.span(q, w * .45 + .002, w * .45 + .06), (z0, z0 + H - .06), .006, node="board")
    s.box("SIGN BOARD", "yellow_hose" if v.look == "yellow" else "plate_white", (d + .04, d + .062), (-w + .02, w - .02), (z0, z0 + H), .012, 1, node="board")
    n = max(6, round((2 * w - .1) / .22))                             # red and white, slanting to the way past
    way = {"left": 1, "right": -1, "both": 0}[v.points]
    if s.near:
        ys = np.linspace(-w + .05, w - .05, n + 1)
        for j in range(0, n, 2):
            lean = .10 * (way or (1 if ys[j] < 0 else -1))
            a, b = ys[j], ys[j + 1]
            P = [(a, z0 + .04), (b, z0 + .04), (min(w - .05, max(-w + .05, b + lean)), z0 + .30), (min(w - .05, max(-w + .05, a + lean)), z0 + .30)]
            s.add(plate("SIGN STRIPE", "red_hose", P, FRONT, s.x(d + .064), s.x(d + .060), 0, "board"))
    c = z0 + .34 + (H - .40) / 2                                      # the arrow: lamps on a dark field
    s.box("ARROW FIELD", "black", (d + .058, d + .070), (-w + .08, w - .08), (z0 + .36, z0 + H - .05), .008, node="board")
    r, reach, up = .062 if H > 1.4 else .050, w - .26, (H - .62) / 2
    spots = {(round(y, 3), 0.0) for y in np.linspace(-reach, reach, 7)}
    for q in ((way,) if way else (1, -1)):
        spots |= {(round(q * (reach - f * up * 1.1), 3), round(e * f * up, 3)) for f in (.5, 1.0) for e in (1, -1)}
    for k, (y, z) in enumerate(sorted(spots)):
        s.add(revolve("ARROW LAMP", "lens_amber", [(0, .030), (r * .7, .024), (r, .006), (r, 0)], _n(s, 20, 12, 6), "x", node="board").moved(np.diag([-1.0, -1, 1]), t=(s.x(d + .070), y, c + z)))
        if s.near:
            s.add(revolve("ARROW LAMP RING", "black", [(r, 0), (r + .010, 0), (r + .010, .020), (r, .020)], _n(s, 20, 12, 6), "x", node="board").moved(np.diag([-1.0, -1, 1]), t=(s.x(d + .070), y, c + z)))
    s.tube("BOARD RAM", "chrome", [(d - .28, 0, .06), (d - .02, 0, z0 + .30)], .022, 10) if v.board != "folded" else None
    s.m.doors["board"] = Door((s.x(d), 0.0, z0), "y", -86.0)
    return s.ready([(d, d + .07, w, z0, z0 + H), (.1, .7, w * .55, 0, .45)])


_ARROW_AWAY = {("board", "folded"): {"board": 1.0}}
_open = lambda v: v.machine == "open"                                  # noqa: E731

MODULES = (
    Body("generator", "Generator", G.opens(_HATCH_AWAY)(generator), weight=.3, asks=("long", "wide", "height"), height=(1.0, 2.1, .01, 1.35), dense=.2, needs=OWN, high=lambda v: v.height + .19, states=(_MACHINE,), away=_HATCH_AWAY, special=_open,
         aside=lambda v: 1.05 if _open(v) else .03, back=lambda v: .60 if _open(v) else .06, mass=lambda v: .30 + .55 * v.long, moving=_HATCHES),
    Body("compressor", "Compressor", G.opens({("machine", "open"): {"hood": 1.0}})(compressor), weight=.3, asks=("long", "wide", "height"), height=(.75, 1.40, .01, .95), dense=.2, needs=OWN, fields=(_opt("look", "Hood", ("round", "Rounded", 1), ("square", "Square", 1)),),
         high=lambda v: v.height + .02 if not _open(v) else v.height * .42 + .79 * v.long + .62 * v.height, states=(_MACHINE,), away={("machine", "open"): {"hood": 1.0}}, special=_open, back=lambda v: .13, aside=lambda v: .012, mass=lambda v: .15 + .45 * v.long, moving={"hood": "Hood"}),
    Body("light_tower", "Light tower", G.opens(_TOWER)(light_tower), weight=.3, asks=("long", "wide", "height", "floor"), height=(1.55, 2.10, .01, 1.85), dense=.2, needs=OWN,
         fields=(Number("mast_high", "Height of the lamps, mast up", 5.0, 9.5, .05, "m"), _opt("heads", "Lamps", ("4", "Four", 2), ("6", "Six", 1), ("2", "Two", 1))),
         high=lambda v: v.height + .30 if v.mast != "up" else _tower_high(v) - v.floor + .35, states=(_opt("mast", "Mast", ("down", "Down, for the road", 1), ("up", "Up, on its four legs", 0)), _MACHINE), away=_TOWER,
         special=lambda v: v.mast == "up" or _open(v), aside=lambda v: .34, mass=.75, moving={**{n: f"Mast, section {k + 1}" for k, n in enumerate(_MASTS)}, "hatch_l": "Door, left", "hatch_r": "Door, right", **K.STEADY_NAMES}),
    Body("drum_carrier", "Arms for a cable drum", G.opens({("arms", "down"): {"arms": 1.0}})(drum_carrier), weight=.3, asks=("long", "wide", "floor"), closed=True, dense=.7, needs=OWN,
         fields=(Number("across", "Across the drum", 1.0, 2.5, .05, "m"), _opt("full", "Cable on it", ("full", "Full", 2), ("half", "Half used", 1), ("empty", "Empty drum", 1), ("none", "No drum", .5)), _opt("skin", "Cable", ("black", "Black", 2), ("red", "Red", 1), ("orange", "Orange", 1)),
                 _opt("made", "Drum of", ("wood", "Wood", 2), ("steel", "Steel, painted", 1))),
         high=lambda v: max(.4, _drum_z(v) + _across(v) / 2) + .03, states=(_opt("arms", "Arms", ("up", "Up, for the road", 1), ("down", "Down, the drum on the road", 0)),), away={("arms", "down"): {"arms": 1.0}}, special=lambda v: v.arms == "down",
         back=lambda v: max(0.0, v.long * .56 + _across(v) / 2 + .30 - v.long), mass=lambda v: .55 + (0 if v.full == "none" else .16 * _across(v) ** 3), moving={"arms": "Arms with the drum"}),
    Body("cable_winch", "Winch that pulls cables in", G.opens(_WINCH_AWAY)(cable_winch), weight=.3, asks=("long", "wide", "floor"), dense=.2, needs=OWN, high=lambda v: 1.06, states=(_opt("shields", "Shields", ("up", "Up", 1), ("down", "Down, against the ground", 0)), _MACHINE), away=_WINCH_AWAY,
         special=lambda v: v.shields == "down" or _open(v), aside=lambda v: .62 if _open(v) else 0.0, back=lambda v: .23 if v.shields != "down" else .55, mass=1.35, moving={"drum": "Rope drum", "shield_l": "Shield, left", "shield_r": "Shield, right", "hatch_l": "Door, left", "hatch_r": "Door, right"}),
    Body("arrow_board", "Board with an arrow, for road works", G.opens(_ARROW_AWAY)(arrow_board), weight=.3, asks=("long", "wide", "height"), height=(1.2, 2.6, .05, 1.85), dense=.2, needs=OWN,
         fields=(_opt("points", "Pass on the", ("right", "Right", 1), ("left", "Left", 1), ("both", "Either side", .5)), _opt("look", "Board", ("white", "White", 1), ("yellow", "Yellow", 1))), high=lambda v: .34 + v.height + .02 if v.board != "folded" else .56,
         states=(_opt("board", "The board", ("up", "Up", 1), ("folded", "Folded forward, for the road", 0)),), away=_ARROW_AWAY, mass=.25, moving={"board": "The board"}),
)
