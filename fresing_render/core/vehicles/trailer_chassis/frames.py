"""The frames: from the front to the rear (task 0884a, the twenty of 0836d1 taken apart).

``lay(q)`` says where its beds, axles and free stretches are; ``make(v)`` draws beams, bearers and floor. x = 0 the king pin (or the eye), z = 0 the
road. Fronts with a neck of their own: ``fronts.py``. More of them: 0884g. What is on them is drawn by ``_under.py`` (0884d): ``Bench.girder``, ``U.member``, ``U.service``.
"""
from __future__ import annotations

import numpy as np

from ..spec import Field, Option
from ..trailer_frame import Chassis, Deck, Lay
from ..bodies import fifth_wheel
from ..chassis._kit import Bench as TruckBench
from . import _under as U
from ._kit import SIDE, Bench, bearers, deck, plate, revolve

END = .42                                # metres before the rear edge that the lamp bar and its arms need


def _front_axles(q) -> tuple:
    """The axles that turn with a drawbar: near the bed's front edge."""
    if not q.C.turns or q.semi:
        return ()
    a = q.front_d + max(q.tyre.r + .22, .75)
    return tuple(round(a + k * q.pitch, 4) for k in range(q.nf))


def _rail(v):
    """(paint, height) of the edge of the bed: what the body wants."""
    return {"alu": ("alu", .15), "steel": ("chassis", .17), "painted": ("body", .17), "box": ("chassis", .15)}.get(v.edge, ("chassis", .15))


# --------------------------------------------------------------------------------------------- the level one
def lay_ladder(q):
    rear = q.whole - q.ahead
    return Lay((Deck(q.front_d, rear, q.floor),), rear, (*_front_axles(q), *q.group(rear)), ((q.front_d + .05, rear - END),))


def _ladder_lines(v, a, b):
    """The beams' upper and lower edge [(d, z)]."""
    t, p, neck = v.floor - .030, v.pin + .014, 1.75
    deep = min(.44 if v.floor >= 1.26 and b - a > 8 else .38, t - .62)
    if v.ahead > 0:
        return [(a + .04, t), (b - .04, t)], [(a + .04, p), (neck, p), (neck + .95, t - deep), (b - 1.3, t - deep), (b - .04, t - .26)]
    return [(a + .04, t), (b - .04, t)], [(a + .04, t - .24), (a + .5, t - .24), (b - .9, t - .24), (b - .04, t - .20)]


def _ladder(s, v, a, b, y=.60):
    """Two welded beams with a low neck over the truck (none behind a drawbar), bearers, floor, a rail round it."""
    rail, h = _rail(v)
    w = v.wide - (.02 if v.edge == "box" else 0)
    t, neck = v.floor - .030, 1.75
    top, bottom = _ladder_lines(v, a, b)
    s.girder(top, bottom, y)
    U.service(s, top, bottom, y, [d for d in v.axles if d < b], v.tyre_r, a + 3.0 if v.ahead <= 0 and v.front_lines else a)
    bearers(s, neck + .5 if v.ahead > 0 else a + .3, b - .2, t - .012, 2.40 if w > 2.45 else w - .1, .55, .085, beam=y)
    if s.near and v.ahead > 0:                                        # over the neck: arms from the beams out to the side
        k = max(2, round((neck + .2 - a) / .55))
        for d in np.linspace(a + .35, neck, k):
            s.box("NECK BEARER", s.frame, (d - .023, d + .023), (y + .006, w / 2 - .05), (t - .080, t - .001), .003, both=True)
    s.box("FLOOR", "wood", (a + .04, b - .04), (-w / 2 + .05, w / 2 - .05), (t, v.floor), .002, 0)
    s.box("SIDE RAIL", rail, (a + .04, b - .04), (w / 2 - .055, w / 2), (v.floor + .012 - h, v.floor + .012), .012, both=True)
    s.box("END RAIL", rail, (a + .005, a + .06), (-w / 2 + .056, w / 2 - .056), (v.floor - h * .7, v.floor + .011), .010)
    if s.near and v.edge == "painted":                                # the floor's boards show
        for q in np.linspace(-w / 2 + .075, w / 2 - .075, 13)[1:-1]:
            s.box("FLOOR JOINT", "dark", (a + .06, b - .06), (q - .003, q + .003), (v.floor, v.floor + .0012), 0, 0)


def ladder(v):
    s = Bench(v)
    a, b = -v.ahead, v.rear
    _ladder(s, v, a, b)
    return s.ready([(a, b, v.wide / 2, v.floor - .16, v.floor), (a, b - .1, .62, max(.62, v.floor - .47), v.floor - .03) if v.ahead <= 0 else (1.75, b - .1, .62, v.floor - .47, v.floor - .03)])


# --------------------------------------------------------------------------------------------- a step behind the neck
def lay_step(q):
    rear, a = q.whole - q.ahead, q.neck + (.55 if q.own("frame", q.F)["slope"] == "slope" else 0)
    return Lay((Deck(q.front_d, q.neck, q.neck_z, "neck"), Deck(a, rear, q.floor)), rear, q.group(rear), ((a + .10, rear - .35),))


def _step_lines(v):
    a, r, b, first = v.neck + (.55 if v.slope == "slope" else 0), v.rear, v.floor - .045, v.axles[0]
    thin = max(.05, min(.14, b - 2 * v.tyre_r + .012 - .035))
    return [(a, b), (r - .04, b)], [(a, b - .28), (max(a + .3, first - .85), b - .28), (max(a + .6, first - .55), b - thin), (r - .04, b - thin)]


def step(v):
    s = Bench(v)
    a, r, b = v.neck + (.55 if v.slope == "slope" else 0), v.rear, v.floor - .045
    first = v.axles[0]
    top, bottom = _step_lines(v)
    s.girder(top, bottom, .55)
    U.service(s, top, bottom, .55, v.axles, v.tyre_r, a, members=False)
    bearers(s, a + .3, r - .2, b - .010, v.wide - .15, beam=.55, flat=(first - v.tyre_r - .05, v.axles[-1] + v.tyre_r + .05, max(.012, min(.08, b - .02 - 2 * v.tyre_r))))
    deck(s, a, r, v.floor, v.wide)
    if v.slope == "slope":
        for y in (.55, -.55):
            s.box("DECK STRIP", "steel", (a, r - .06), (y - .03, y + .03), (v.floor - .04, v.floor + .005), .002, 0)
    return s.ready([(a, r, v.wide / 2, v.floor - .16, v.floor), (a, first - .7, .60, v.floor - .32, v.floor - .16)])


# --------------------------------------------------------------------------------------------- for containers
def lay_container(q):
    rear = q.whole - q.ahead
    return Lay((), rear, q.group(rear), ((q.front_d, rear - .60),), seat=(q.front_d, rear - .238), spots=(_MIDDLE,))


_MIDDLE = 2.83                          # a 20 ft container alone stands behind the neck: metres from the king pin to its front


def _locks(s, places, z):
    from ..trailer_walls import twist_locks
    twist_locks(s, places, z, 1.13)


def _container_lines(v):
    a, r, bed, p, first = -v.ahead, v.rear, v.floor, v.pin, v.axles[0]
    top = bed + .125                                                  # the neck lies in the tunnel of the container's floor
    return [(a + .08, top), (2.55, top), (2.75, bed - .02), (r - .05, bed - .02)], [(a + .08, p + .014), (2.0, p + .014), (2.9, bed - .37), (first - .9, bed - .43), (r - 1.5, bed - .37), (r - .05, bed - .23)]


def container(v):
    s = Bench(v)
    a, r, bed, p = -v.ahead, v.rear, v.floor, v.pin
    top = bed + .125                                                  # the neck lies in the tunnel of the container's floor
    lines = _container_lines(v)
    s.girder(*lines, .45, .15)
    U.service(s, *lines, .45, v.axles, v.tyre_r, a, members=False)
    for d in [a + .15, a + 1.4, 1.0, 2.2, *np.linspace(3.6, r - .6, max(3, round((r - 4.2) / 1.4)))]:
        z = top - .015 if d < 2.6 else bed - .04
        U.member(s, d, .45, p + .02 if d < 2.6 else z - .22, z, s.frame)
    s.box("BOLSTER", s.frame, (a, a + .16), (-1.21, 1.21), (max(bed - .16, p - .05), bed - .003), .012)       # (over the truck's frame)
    front20 = r - .238 - 6.058 + .09
    for d in (_MIDDLE + .09, front20, _MIDDLE + 6.058 - .09, r - .10):                       # (flat over a wheel)
        low = min(.20, bed - 2 * v.tyre_r - .02) if any(abs(d - q) < v.tyre_r + .16 for q in v.axles) else .20
        low = .06 if d < 3 else low                                   # (the legs hang there)
        s.box("BOLSTER", s.frame, (d - .09, d + .09), (-1.22, 1.22), (bed - max(.03, low), bed - .012), .012 if low > .06 else .004)
    for y in (1, -1):
        s.side_plate("BOLSTER ARM", s.frame, [(front20 - .06, bed - .19), (front20 + .06, bed - .19), (front20 + .03, bed - .35), (front20 - .03, bed - .35)], (y * .45, y * .47), both=False)
    _locks(s, (a + .07, _MIDDLE + .09, front20, _MIDDLE + 6.058 - .09, r - .32), bed)
    s.box("RUBBER BUFFER", "rubber", (r - .01, r + .02), (1.02, 1.20), (bed - .19, bed - .03), .010, both=True)
    return s.ready([(a, 2.6, .52, p, top), (2.6, r, .52, bed - .39, bed)])


def lay_straight(q):
    rear = q.whole - q.ahead
    return Lay((), rear, (*_front_axles(q), *q.group(rear)), ((q.front_d, rear - .45),), seat=(q.front_d, rear - .092), spots=tuple(round(rear - .092 - 6.058 - 6.134 * k, 4) for k in range(max(1, int((rear - q.front_d - .1) / 6.2)))))


def _straight_lines(v):
    a, r, bed, p, low = -v.ahead, v.rear, v.floor, v.pin, v.floor - .43
    return [(a + .01, bed - .03), (r - .04, bed - .03)], [(a + .01, p + .015), (1.1, p + .015), (1.75, low), (r - .9, low), (r - .04, bed - .30)] if v.ahead > 0 else [(a + .01, low + .1), (r - .9, low + .1), (r - .04, bed - .30)]


def container_straight(v):
    s = Bench(v)
    a, r, bed = -v.ahead, v.rear, v.floor
    low, lines = bed - .43, _straight_lines(v)
    s.girder(*lines, .45, .16)
    U.service(s, *lines, .45, v.axles, v.tyre_r, a + 3.0 if v.front_lines else a, members=False)
    n = max(1, int((r - a - .1) / 6.2))                               # how many 20 ft boxes find their locks
    locks = [x for k in range(n) for x in (r - .092 - (k + 1) * 6.058 - k * .076 + .09, r - .092 - k * 6.134 - .09)]
    for d in locks:
        s.box("BOLSTER", s.frame, (d - .09, d + .09), (-1.215, 1.215), (bed - .18, bed - .012), .010)
        for y in (1, -1):
            s.side_plate("BOLSTER ARM", s.frame, [(d - .08, bed - .17), (d + .08, bed - .17), (d + .05, bed - .36), (d - .05, bed - .36)], (y * .46, y * .62), both=False)
    for d in np.linspace(a + .06, r - .6, max(3, round((r - a) / 1.0))):
        if min(abs(d - x) for x in locks) > .16:
            U.member(s, d, .45, max(bed - .18, v.pin + .03 if v.ahead > 0 and d < 1.2 else 0), bed - .040, s.frame)
    _locks(s, locks, bed)
    return s.ready([(a, r, .53, low, bed), *((d - .1, d + .1, 1.21, bed - .18, bed) for d in locks)])


# --------------------------------------------------------------------------------------------- for tanks and tipping bodies
def lay_narrow(q):
    rear = q.whole - q.ahead
    return Lay((Deck(q.front_d, rear, q.floor),), rear, (*_front_axles(q), *q.group(rear)), ((q.front_d, rear - .42),))


def _tank_lines(v):
    a, r, z, p = -v.ahead, v.rear, v.floor, v.pin
    return [(a + .06, z), (1.80, z), (1.95, z - .09), (r - .22, z - .09)], [(a + .06, p + .014), (1.5, p + .014), (2.2, z - .30), (r - .95, z - .30), (r - .22, z - .22)] if v.ahead > 0 else [(a + .06, z - .3), (1.8, z - .3), (1.95, z - .3), (r - .22, z - .22)]


def tank(v):
    s = Bench(v)
    a, r, z = -v.ahead, v.rear, v.floor
    lines = _tank_lines(v)
    s.girder(*lines, .56, .13)
    U.service(s, *lines, .56, v.axles, v.tyre_r, a + 3.0 if v.front_lines else a)
    for d in (a + .10, 1.3, r - .35):
        U.member(s, d, .55, z - .05 if d < 1.8 else z - .21, z - .005 if d < 1.8 else z - .10, s.frame)
    return s.ready([(a + .1, r - .2, .62, z - .28, z - .08)])


def _tipper_lines(v):
    a, r, z, p, low = -v.ahead, v.rear, v.floor, v.pin, v.floor - .40
    return [(a, z), (r - .33, z)], [(a, p + .014), (min(1.35, v.axles[0] - 2.3), p + .014), (min(2.2, v.axles[0] - 1.5), low), (r - 1.1, low), (r - .33, z - .25)] if v.ahead > 0 else [(a, z - .3), (r - 1.1, z - .3), (r - .33, z - .25)]


def tipper(v):
    s = Bench(v)
    a, r, z = -v.ahead, v.rear, v.floor
    low, lines = z - .40, _tipper_lines(v)
    s.girder(*lines, .44, .15)
    U.service(s, *lines, .44, v.axles, v.tyre_r, a + 3.0 if v.front_lines else a, members=False)
    n = max(4, round((r - a) / 1.35))
    for d in np.linspace(a + .05, r - .55, n):
        U.member(s, d, .44, z - .09 if d < 1.4 and v.ahead > 0 else z - .24, z - .02, s.frame)
    h = r - .42
    s.tube("TIP SHAFT", "steel", [(h, -.62, z - .15), (h, .62, z - .15)], .045, 12)
    for y in (.52, -.52):
        s.side_plate("TIP BLOCK", s.frame, [(h - .16, z - .26), (h + .16, z - .26), (h + .08, z - .07), (h - .08, z - .07)], (y - .02, y + .02), both=False)
    return s.ready([(a, r - .3, .52, low, z)])


# --------------------------------------------------------------------------------------------- that pulls out
SPLIT = 4.55


def _tubes(s, d0, d1, n, z0, z1, w, name="INNER BEAM"):
    """Telescopic tubes between two parts, one in the other, their collars and locks."""
    step = (d1 - d0) / n
    for k in range(n):
        q, a, b = k * .035, d0 + step * k, d0 + step * (k + 1)
        s.box(name, s.frame, (a - .3, b + (.3 if k == n - 1 else 0)), (-w + q, w - q), (z0 + q, z1 - q), .010)
        if k < n - 1:
            s.box("BEAM COLLAR", s.frame, (b - .16, b), (-w + q - .025, w - q + .025), (z0 + q - .025, z1 - q + .025), .010)
            s.box("BEAM LOCK", "steel", (b - .40, b - .30), (w - q, w - q + .05), ((z0 + z1) / 2 - .05, (z0 + z1) / 2 + .05), .008, both=True)
        for j in range(3 if s.near else 0):
            d = a + step * (j + .5) / 3
            s.box("PIN HOLE", "dark", (d - .04, d + .04), (w - q - .001, w - q + .002), ((z0 + z1) / 2 - .04, (z0 + z1) / 2 + .04), .001, 0, both=True)


def lay_extend(q):
    rear = q.whole - q.ahead + q.pull
    split = min(SPLIT, q.whole - q.ahead - 6.6)
    return Lay((Deck(q.front_d, split, q.floor), Deck(split + q.pull, rear, q.floor, "floor")), rear, q.group(rear), ((q.front_d + .05, split), (split + q.pull, rear - .35)), split=(split,)) if q.pull else \
        Lay((Deck(q.front_d, rear, q.floor),), rear, q.group(rear), ((q.front_d + .05, rear - .35),), split=(split,))


def _extend_low(v):
    r, z, b = v.rear, v.floor, v.joint[0] + v.pull
    return [(b, z - .63), (r - 1.0, z - .53), (r - .1, z - .27)]


def extend(v):
    s = Bench(v)
    a, r, z, p, c = -v.ahead, v.rear, v.floor, v.pin + .015, v.joint[0]
    t, e = z - .040, v.pull
    s.side_plate("MAIN BEAM", s.frame, [(a + .05, t), (c, t), (c, z - .61), (2.95, z - .61), (1.75, p), (a + .05, p)], (-.24, .24), both=False, bevel=.006)
    s.box("BEAM MOUTH", s.frame, (c - .12, c + (.02 if e else 0)), (-.29, .29), (z - .65, t - .012), .010)
    bearers(s, a + .4, c - .25, t - .008, v.wide - .15, .6, .10, beam=.25)
    U.box_beam(s, 3.0, c - .20, .24, [(2.9, z - .61), (c, z - .61)], .50)
    if s.near:                                                        # the king pin's box: a rib on both sides, the lower flange
        for d in (1.75, 2.95):
            s.box("BEAM RIB", s.frame, (d - .006, d + .006), (.235, .33), ((p if d < 2 else z - .61) + .01, t - .10), .001, both=True)
        s.box("BEAM FLANGE", s.frame, (2.95, c - .13), (-.28, .28), (z - .622, z - .608), .003)
    deck(s, a, c, z, v.wide)
    if e:
        _tubes(s, c, c + e, int(v.tubes), z - .55, t - .07, .195)
        for q, m in ((0, "red_hose"), (1, "yellow_hose"), (2, "black")):          # coiled hoses along the beam
            s.tube("BEAM HOSE", m, [(c, .23 + q * .03, z - .56 + q * .02), (c + e, .23 + q * .03, z - .56 + q * .02)], .012, 6)
    b = c + e
    s.side_plate("REAR BEAM", s.frame, [(b, t), (r - .1, t), (r - .1, z - .27), (r - 1.0, z - .53), (b, z - .63)], (-.27, .27), both=False, bevel=.006)
    bearers(s, b + .25, r - .2, t - .008, v.wide - .15, .6, .10, beam=.28)
    U.box_beam(s, b + .05, v.axles[0] - v.tyre_r - .25, .27, _extend_low(v), .52)
    if s.near:
        U.valve(s, v.axles[0] - v.tyre_r - .12, .40, z - .30)
        U.tail_pipes(s, v.axles[0] - v.tyre_r - .12, .40, z - .30, [(d - .43, q * .30, U.at(_extend_low(v), d - .43) + .02) for d in v.axles for q in (1, -1)])
    deck(s, b, r, z, v.wide)
    w = v.wide / 2
    return s.ready([(a, c, w, z - .16, z), (b, r, w, z - .16, z), (2.6, b, .24, z - .59, z - .16), (b, r - 1, .27, z - .59, z - .16)])


BOGIE = .60                              # metres behind the last axle of a pole trailer's bogie


def lay_pole(q):
    rear = q.whole - q.ahead + q.pull
    ax = q.group(rear)
    mid = (ax[0] + ax[-1]) / 2
    return Lay((Deck(q.front_d, q.neck, q.neck_z, "neck"), Deck(ax[0] - .65, rear, _bogie(q), "bogie")), rear, ax, (), split=(7.3,), seat=(.35, round(mid, 4)))


def _bogie(q):
    return round(2 * q.tyre.r - .012 + .19, 3)


def pole(v):
    s = Bench(v)
    r, ax, z = v.rear, v.axles, 2 * v.tyre_r - .012 + .19
    end, a0 = ax[0] - .9, v.neck + .3
    if v.pull:
        n, L0 = int(v.tubes), min(7.3, end - v.pull + .2)
        s.box("BEAM", s.frame, (a0, L0), (-.25, .25), (.53, .97), .03, 2)
        s.box("BEAM COLLAR", s.frame, (L0 - .16, L0), (-.285, .285), (.495, 1.005), .015)
        _tubes(s, L0, end, n, .565, .935, .215, "BEAM")
    else:
        s.box("BEAM", s.frame, (a0, end), (-.25, .25), (.53, .97), .03, 2)
    U.box_beam(s, a0 + .3, (min(7.3, end - v.pull + .2) if v.pull else end) - .3, .25, [(a0, .53), (end, .53)], .40)
    if s.near:
        U.box_beam(s, end - .1, ax[0] - v.tyre_r + .1, .30, [(end - .2, .52), (r, .60)], .40)
        for d in np.arange(ax[0] - .45, r - .2, .68):                 # cross beams under the bogie's deck
            U.bearer(s, float(d), z - .025, v.wide - .16, .09, s.frame)
    w = v.wide / 2
    s.side_plate("BOGIE BEAM", s.frame, [(end - .2, .52), (r - .5, .60), (r - .1, .74), (r - .1, z - .015), (end - .2, .98)], (-.30, .30), both=False, bevel=.008)
    s.box("BOGIE DECK", "alu", (ax[0] - .64, r - .01), (-w + .065, w - .065), (z - .025, z), .004)
    s.box("BOGIE SIDE", s.frame, (ax[0] - .65, r), (w - .075, w), (z - .135, z + .007), .010, both=True)
    for d in (ax[0] - .65, r - .06):
        s.box("BOGIE END", s.frame, (d, d + .06), (-w + .076, w - .076), (z - .135, z + .007), .008)
    s.box("POWER PACK", "black", (r - .62, r - .15), (-1.05, -.35), (z, z + .50), .03, 2)
    return s.ready([(a0 - .3, end, .25, .53, .97), (ax[0] - .65, r, w, z - .135, z)])


# --------------------------------------------------------------------------------------------- low and heavy
def lay_well(q):
    b0, b1 = q.neck, q.neck + q.bed
    ax = tuple(round(b1 + .90 + max(0, q.tyre.r - .389) + k * q.pitch, 4) for k in range(q.n))
    # At 45 degrees the outer twin sweeps 661 mm behind the last pin.
    guard = .80 if q.N.id == "goose_off" and q.sp.get("steering") == "led" else .58
    rear = round(ax[-1] + guard, 4)
    return Lay((Deck(b0, b1, q.floor, "bed"), Deck(b1 + .53, rear, bogie_deck(q), "bogie")), rear, ax, ())


def bogie_deck(q):
    return max(1.0, round(2 * q.tyre.r - .012 + .20, 3))


def well(v):
    s = Bench(v)
    b0, b1, w, z, r, deck_z = v.neck, v.neck + v.bed, v.wide / 2, v.floor, v.rear, v.bogie_z
    s.box("BED BEAM", s.frame, (b0 - .05, b1), (.30, .62), (.125, z - (.026 if v.full else .01)), .012, both=True)
    s.box("BED EDGE", s.frame, (b0, b1), (w - .13, w), (.15, z + .012), .012, both=True)
    if v.full:
        from . import _detachable
        _detachable.well(s, v)
    else:
        s.box("BED FLOOR", "wood", (b0 + .15, b1 - .15), (.64, w - .14), (z - .05, z), .003, 0, both=True)
        s.box("BED FLOOR", "steel", (b0 + .1, b1 - .1), (.30, .63), (z - .02, z + .003), .002, 0, both=True)
        s.box("BED FLOOR", "wood", (b0 + .15, b1 - .15), (-.29, .29), (z - .05, z - .01), .003, 0)
        if s.near:
            for y in np.linspace(.64, w - .14, 5)[1:-1]:
                s.box("FLOOR JOINT", "dark", (b0 + .15, b1 - .15), (y - .004, y + .004), (z, z + .0012), 0, 0, both=True)
            for k, d in enumerate(np.arange(b0 + .5, b1 - .3, .82)):
                d = float(d)
                s.box("BED BEARER", s.frame, (d - .04, d + .04), (.6, w - .02), (.16, z - .05), .004, both=True)
                s.box("BED BEARER", s.frame, (d - .035, d + .035), (-.31, .31), (.15, z - .052), .003)
                if s.close and k % 2 == 0:                                # lugs to lash to, let into the steel strips; seams under the beams
                    s.box("LASHING CUP", "dark", (d + .30, d + .46), (.40, .52), (z + .003, z + .0042), 0, 0, both=True)
                    s.add(U.tube("LASHING LUG", "steel", [U.X(d + .33, .46, z + .006), U.X(d + .35, .46, z + .022), U.X(d + .41, .46, z + .022), U.X(d + .43, .46, z + .006)], .011, 8), both=True)
            for q, m in enumerate(("red_hose", "yellow_hose", "black")):  # the pipes and the oil to the bogie, along the left beam
                s.tube("AIR PIPE" if q < 2 else "OIL PIPE", m, [(b0 + .15, .285 - .030 * q, .165), (b1 - .15, .285 - .030 * q, .165)], .007 if q < 2 else .012, 6 if s.close else 4)
    if v.full:
        for lo, hi in ((b0, b0 + .14), (b1 - .14, b1)):
            s.box("BED END", s.frame, (lo, hi), (-w + .131, w - .131), (.13, .235), .006)
            s.box("END CAP", s.frame, (lo, hi), (-w + .131, w - .131), (.30, z), .005)
    else:
        s.box("BED END", s.frame, (b0 - .02, b0 + .14), (-w + .131, w - .131), (.13, z + .06), .012)
        s.box("BED END", s.frame, (b1 - .14, b1 + .03), (-w + .131, w - .131), (.13, z + .06), .012)
    a = b1 + .03                                                      # the bogie: a slope up, a deck with a trough for a digger's arm
    beam = [(a, .13), (a + .30, .13), (a + .55, .62), (r - .30, .66), (r - .05, .78), (r - .05, deck_z - .02), (a + .52, deck_z - .02), (a, z + .05)]
    s.side_plate("BOGIE BEAM", s.frame, beam, (.42, .60), bevel=.008)
    s.side_plate("BOGIE SLOPE", s.frame, [(a, z + .05), (a + .50, deck_z), (a + .50, deck_z - .04), (a, z - .02)], (.42, w - .04))
    s.box("BOGIE DECK", s.frame, (a + .50, r), (.40, w - .04), (deck_z - .03, deck_z), .004, both=True)
    s.box("BOGIE GRIP", "alu", (a + .60, r - .1), (.62, w - .12), (deck_z, deck_z + .004), .001, 0, both=True)
    s.box("BOGIE SIDE", s.frame, (a + .50, r), (w - .06, w), (deck_z - .13, deck_z + .004), .010, both=True)
    s.box("BOGIE FLOOR", "chassis", (a + .50, r - .2), (-.42, .42), (.70, .73), .003)
    if v.full:
        for d in np.arange(a + .66, r - .11, .070):
            s.box("GRIP RIDGE", "galv", (d, d + .012), (.65, w - .15), (deck_z + .004, deck_z + .010), .002, both=True)
        for d in np.linspace(a + .75, r - .3, 7):
            s.box("OUTER BEARER", s.frame, (d - .035, d + .035), (.43, w - .07), (deck_z - .11, deck_z - .031), .003, both=True)
        s.box("TROUGH WALL", "chassis", (a + .50, r - .2), (.40, .42), (.70, deck_z - .031), .003, both=True)
    elif s.near:
        for d in np.linspace(a + .75, r - .30, max(3, round((r - a) / .70))):
            U.bearer(s, float(d), deck_z - .031, 2 * w - .14, min(.10, max(.05, deck_z - .032 - 2 * v.tyre_r + .012 - .03)), s.frame) if deck_z - .14 > .73 else None
        U.box_beam(s, a + .60, r - .35, .60, [(a + .55, .62), (r - .30, .66)], deck_z - .70, step=1.36)
    s.box("BOGIE REAR", s.frame, (r - .06, r - .001), (-w + .061, w - .061), (deck_z - .20, deck_z + .004), .010)
    s.box("MUD FLAP", "black", (r - .073, r - .060), (.80, w - .065), (.18, deck_z - .12), .003, both=True)
    far = [plate("w", s.frame, [(-d, h) for d, h in ((a, .13), (a, z + .05), (a + .5, deck_z), (r, deck_z), (r, .75), (a + .5, .62))], SIDE, -w, w)]
    return s.ready([(b0, b1, w, .13, z)], far, _detachable.travel(*v.unhook) if v.full and not v.split else None)


HEAVY = 1.175                            # the deck of heavy modules, in the middle of their stroke


def lay_modules(q):
    ax = tuple(round(q.neck + q.pitch / 2 + k * q.pitch, 4) for k in range(q.n))
    rear = round(ax[-1] + q.pitch / 2, 4)
    return Lay((Deck(q.neck, rear, q.floor),), rear, ax, ())


def _module(s, v, d0, d1, places, z, coupling=True):
    """One module: a spine, cross beams, the steel deck, its lines of swinging axles' turntables."""
    w = v.wide / 2
    s.box("SPINE", s.frame, (d0, d1), (-.42, .42), (z - .555, z - .02), .012)
    s.box("DECK", s.frame, (d0 + .01, d1 - .01), (-w + .069, w - .069), (z - .030, z), .004)
    s.box("DECK EDGE", s.frame, (d0 + .01, d1 - .01), (w - .07, w), (z - .19, z), .008, both=True)
    for f in (.25, .50, .73) if s.near else ():
        y = w * f + .375 * (1 - f)
        s.box("DECK SLOT", "dark", (d0 + .15, d1 - .15), (y - .020, y + .020), (z, z + .0015), 0, 0, both=True)
    n = max(1, round((d1 - d0) / 1.5))
    for d in np.linspace(d0, d1, n + 1) if s.v.level != "light" else (d0, d1):
        q = min(max(d, d0 + .08), d1 - .08)
        s.side_plate("CROSS BEAM", s.frame, [(q - .07, z - .03), (q + .07, z - .03), (q + .05, z - .30), (q - .05, z - .30)], (.42, w - .05))
        if s.near:
            s.box("LASHING PLATE", "galv", (q - .06, q + .06), (w - .002, w + .012), (z - .15, z - .05), .004, both=True)
    if s.near:                                                        # on the spine: seams, lids, oil and air; on the cross beams a flange below
        U.box_beam(s, d0 + .05, d1 - .05, .42, [(d0, z - .555), (d1, z - .555)], .42, step=1.5)
        for d in np.linspace(d0, d1, n + 1) if s.close else ():
            q = float(min(max(d, d0 + .08), d1 - .08))
            s.box("CROSS BEAM FOOT", s.frame, (q - .09, q + .09), (.42, w * .72), (z - .312, z - .300), .002, both=True)
        if s.close:
            s.tube("OIL PIPE", "black", [(d0 + .05, .465, z - .13), (d1 - .05, .465, z - .13)], .014, 8 if s.close else 4, both=True)
        for y in (.30, -.30) if s.close else ():
            for h in (z - .435, z - .12):
                s.tube("COUPLING PIN", "steel", [(d1 + .02, y - .085, h), (d1 + .02, y + .085, h)], .028, 12)
    if coupling:
        for y in (.30, -.30) if s.v.level != "light" else ():
            for h in (z - .435, z - .12):
                s.box("COUPLING EYE", "steel", (d1 - .03, d1 + .07), (y - .05, y + .05), (h - .07, h + .07), .012)
        s.box("MODULE GAP", "dark", (d1 - .010, d1 + .010), (-w - .001, w + .001), (z - .2, z + .001), 0, 0)


def modules_(v):
    s, z, ax, p = Bench(v), v.floor, v.axles, v.pitch
    k = -(-len(ax) // 5)                                              # modules of up to five lines, coupled
    at, n = 0, len(ax)
    for j in range(k):
        m = n // k + (j < n % k)
        _module(s, v, ax[at] - p / 2, ax[at + m - 1] + p / 2, ax[at:at + m], z, j < k - 1)
        at += m
    a, r = ax[0] - p / 2, v.rear
    return s.ready([(a, r, v.wide / 2, z - .19, z), (a, r, .42, z - .555, z - .19)])


def lay_bridge(q):
    p, b0 = q.pitch, q.neck
    front = tuple(round(b0 + p / 2 + k * p, 4) for k in range(q.nf))
    e0 = b0 + q.nf * p
    e1 = e0 + q.bed
    back = tuple(round(e1 + p / 2 + k * p, 4) for k in range(q.n))
    rear = round(back[-1] + p / 2, 4)
    return Lay((*((Deck(b0, e0, HEAVY, "bogie"),) if q.nf else ()), Deck(round(e0 + 1.3, 4), round(e1 - 1.3, 4), q.floor, "bed"), Deck(round(e1, 4), rear, HEAVY, "bogie")), rear, (*front, *back), ())


def bridge(v):
    s, ax, p, z, f = Bench(v), v.axles, v.pitch, HEAVY, v.floor
    b0 = v.neck
    e0 = b0 + v.front_lines * p
    e1, w = e0 + v.bed, v.wide / 2
    if v.front_lines:
        _module(s, v, b0, e0, ax[:v.front_lines], z)
    _module(s, v, e1, v.rear, ax[v.front_lines:], z, False)
    low = f - .32                                                     # deep side beams that swing down behind the first module and up again
    side = [(e0 + .06, z + .02), (e0 + .55, z + .02), (e0 + 1.25, f + .22), (e1 - 1.25, f + .22), (e1 - .55, z + .02), (e1 - .06, z + .02), (e1 - .06, .62), (e1 - .42, .60), (e1 - 1.05, low), (e0 + 1.05, low), (e0 + .42, .60), (e0 + .06, .62)]
    for y in (w - .14, -w + .14):
        s.side_plate("BRIDGE BEAM", s.frame, side, (y - .14, y + .14), both=False, bevel=.014)
    for d in (e0 + .06, e1 - .40):
        s.box("BRIDGE HEAD", s.frame, (d, d + .34), (-w + .20, w - .20), (.64, z), .015)
    for d in np.linspace(e0 + 1.35, e1 - 1.35, max(4, round((e1 - e0) / 1.2)) if s.near else 4):
        s.box("BRIDGE BEARER", s.frame, (d - .09, d + .09), (-w + .26, w - .26), (f - .28, f - .02), .008)
    if s.near:                                                        # stiffeners outside, a lashing lug in each field
        for d in np.linspace(e0 + 1.35, e1 - 1.35, max(3, round((e1 - e0) / 2.0))):
            s.box("BRIDGE RIB", s.frame, (d - .010, d + .010), (w - .002, w + .013), (low + .04, f + .19), .001, both=True)
            if s.close:
                s.add(U.tube("LASHING LUG", "steel", [U.X(d + .40, w - .01, f + .10), U.X(d + .41, w + .030, f + .10), U.X(d + .49, w + .030, f + .10), U.X(d + .50, w - .01, f + .10)], .011, 8), both=True)
        U.lines(s, [(e0 + 1.1, w - .32, f - .20), (e1 - 1.1, w - .32, f - .20)])
    s.box("BRIDGE FLOOR", "wood", (e0 + 1.3, e1 - 1.3), (-w + .29, w - .29), (f - .05, f), .003, 0)
    if s.near:
        for y in np.linspace(-w + .30, w - .30, 10)[1:-1]:
            s.box("FLOOR JOINT", "dark", (e0 + 1.31, e1 - 1.31), (y - .004, y + .004), (f, f + .0012), 0, 0)
    far = [plate("w", s.frame, [(-d, h) for d, h in side], SIDE, -w, w)]
    boxes = [(e1, v.rear, w, z - .19, z)] + ([(b0, e0, w, z - .19, z)] if v.front_lines else [])
    return s.ready(boxes, far)


# --------------------------------------------------------------------------------------------- behind a car; for a second trailer
def lay_tray(q):
    rear = q.whole - q.ahead
    return Lay((Deck(q.front_d, rear, q.floor),), rear, q.group(rear), ())


def tray(v):
    s = Bench(v, "galv")
    a, r, z, w = -v.ahead, v.rear, v.floor, v.wide / 2
    for y in (w * .62, -w * .62):
        s.box("TRAY BEAM", "galv", (a + .02, r - .02), (y - .025, y + .025), (z - .12, z - .025), .006)
    for d in np.linspace(a + .1, r - .1, max(3, round((r - a) / .7))):
        s.box("CROSS BEARER", "galv", (d - .02, d + .02), (-w + .03, w - .03), (z - .075, z - .025), .004)
    s.box("FLOOR", "wood", (a + .02, r - .02), (-w + .03, w - .03), (z - .022, z), .002, 0)
    if s.close:
        U.bolts(s, "TRAY BOLT", [(d, y, z) for d in np.linspace(a + .1, r - .1, max(3, round((r - a) / .7))) for y in (-w * .8, -w * .3, w * .3, w * .8)], (0, 0, 1), .018, .004, "galv")
        U.bolts(s, "TRAY BOLT", [(d, w, z - .055) for d in np.linspace(a + .1, r - .1, max(3, round((r - a) / .7)))], (0, 1, 0), .017, .008, "galv", both=True)
        U.hose(s, "CABLE LOOM", "black", [(a + .08, w * .62 - .035, z - .08), (r - .12, w * .62 - .035, z - .08)], .008)
    s.box("SIDE RAIL", "galv", (a, r), (w - .030, w), (z - .09, z + .008), .006, both=True)
    for d in (a, r - .03):
        s.box("END RAIL", "galv", (d, d + .03), (-w + .031, w - .031), (z - .09, z + .007), .006)
    return s.ready([(a, r, w, z - .10, z)])


TAIL = 1.0                               # metres from the middle of a link trailer's axles to its rear edge


def lay_link(q):
    rear = q.whole - q.ahead
    ax = q.group(rear)
    bed = _link_end(ax, q.tyre.r)
    return Lay((Deck(q.front_d, round(bed, 4), q.floor),), rear, ax, ((q.front_d + .05, bed),))


def _link_end(ax, r):
    """Where a link trailer's bed ends: before its wheels, and clear of the second trailer's front, which swings 2.04 m round the fifth wheel."""
    return min(ax[0] - r - .30, (ax[0] + ax[-1]) / 2 - 2.07)


def _fifth_wheel(s, d, z):
    """The trucks' own (``bodies/fifth_wheel.py``), its plate at z; under it a mounting plate on two angles."""
    if s.near:
        b = TruckBench(s.v)
        fifth_wheel.coupling(b, s.v)
        s.add([p.moved(t=(s.x(d), 0, z - .175)) for p in b.out])
        s.box("MOUNTING PLATE", s.frame, (d - .48, d + .48), (-.50, .50), (z - .175, z - .154), .003)
        U.bolts(s, "FRAME BOLT", [(d + a, y, z - .154) for a in (-.40, -.28, .28, .40) for y in (-.46, .46)], (0, 0, 1), .024, .015)
        return
    s.add(revolve("FIFTH WHEEL", "steel", [(0, -.05), (.44, -.05), (.46, -.02), (.46, 0), (0, 0)], 28, "z").moved(t=(s.x(d), 0, z)))
    s.box("FIFTH WHEEL SLOT", "dark", (d + .05, d + .47), (-.05, .05), (z - .03, z + .002), 0, 0)
    s.box("FIFTH WHEEL STAND", s.frame, (d - .20, d + .20), (.36, .44), (z - .17, z - .04), .008, both=True)


def _link_lines(v):
    b, r, z = _link_end(v.axles, v.tyre_r), v.rear, v.pin - .17
    return [(b - .6, z), (r - .04, z)], [(b - .6, z - .34), (v.axles[0] - .3, z - .24), (r - .04, z - .20)]


def link(v):
    """A bed that ends before the wheels; over them the fifth wheel of the next trailer."""
    s = Bench(v)
    ax, a, r, p = v.axles, -v.ahead, v.rear, v.pin
    b = _link_end(ax, v.tyre_r)
    _ladder(s, v, a, b)
    z = p - .17
    lines = _link_lines(v)
    s.girder(*lines, .44)
    U.service(s, *lines, .44, ax, v.tyre_r, b - .6)
    _fifth_wheel(s, (ax[0] + ax[-1]) / 2, p)
    return s.ready([(a, b, v.wide / 2, v.floor - .16, v.floor), (1.75, b, .62, v.floor - .47, v.floor - .03), (b, r, .5, z - .24, z), ((ax[0] + ax[-1]) / 2 - .45, (ax[0] + ax[-1]) / 2 + .45, .45, z, p)])


def lay_dolly(q):
    rear = q.whole - q.ahead
    return Lay((), rear, q.group(rear), ())


def dolly(v):
    s = Bench(v)
    a, r, z = -v.ahead, v.rear, 1.0
    s.girder([(a, z), (r - .04, z)], [(a, z - .22), (r - .04, z - .22)], .44)
    s.box("CROSS MEMBER BEAM", s.frame, (a, a + .10), (-.52, .52), (z - .24, z), .008)
    U.service(s, [(a, z), (r - .04, z)], [(a, z - .22), (r - .04, z - .22)], .44, v.axles, v.tyre_r, a)
    U.member(s, r - .12, .44, z - .205, z - .015, s.frame)
    d = (v.axles[0] + v.axles[-1]) / 2
    _fifth_wheel(s, d, z + .17)
    return s.ready([(a, r, .52, z - .22, z), (d - .45, d + .45, .45, z, z + .17)])


# --------------------------------------------------------------------------------------------- the list
_SLOPE = Field("slope", "Down to the bed", (Option("wall", "A step", 1), Option("slope", "A slope", 1)))
_TUBES = Field("tubes", "How often it pulls out", (Option("1", "Once", 3), Option("2", "Twice", 1), Option("3", "Three times", .5)))
_SMALL = ("235/75R17.5x2", "215/75R17.5x2")
_BIG = ("385/65R22.5", "385/55R22.5", "445/45R19.5", "295/80R22.5x2")
_ALL = ("ahead", "rear", "floor", "wide", "pin", "axles", "tyre_r", "paint")
_BAR = {"bar": True, "out": .02}


def _on_arms(y, z, neck):
    """Side markers on arms from the beams, ``z`` below the bed; before ``neck`` the beams are flat: right under it."""
    return lambda q, d: (q.floor - (.035 if d < neck and q.semi else z), y)



MODULES = (
    Chassis("ladder", "Level bed", ladder, weight=9, asks=("ahead", "rear", "floor", "wide", "pin", "edge", "axles", "front_lines", "tyre_r", "paint"), low=lambda v, d: U.at(_ladder_lines(v, -v.ahead, v.rear)[1], d), lay=lay_ladder, numbers={"length": (4.0, 13.7, .01, 13.6), "floor": (.80, 1.60, .01, 1.27)}, lines=(1, 5), over=.19,
            tyres=(*_BIG, *_SMALL), gives=("floor", "level"), usual={"stand": "square"}),
    Chassis("step", "Low bed behind a neck", step, weight=2, asks=("neck", "rear", "floor", "wide", "axles", "tyre_r", "paint"), low=lambda v, d: U.at(_step_lines(v)[1], d), fields=(_SLOPE,), lay=lay_step,
            numbers={"length": (8.0, 16.0, .01, 13.5), "floor": (.60, 1.20, .01, .92)}, fronts=("step",), tyres=(*_SMALL, "445/45R19.5"), lines=(1, 6), over=.09, widens=.60, legs=lambda q: q.neck_z - .24, girder=.55, out=.02,
            nose=lambda q: {"head_z": q.neck_z - .06, "lamp_z": q.neck_z + .02, "lamp_y": 1.12}, gives=("floor", "low"), usual={"body": "open", "guards": "none", "lamps": "small", "frame_paint": "body"}),
    Chassis("container", "For containers, 20 to 45 ft, low neck", container, weight=3, asks=("ahead", "rear", "floor", "pin", "axles", "tyre_r", "paint"), low=lambda v, d: U.at(_container_lines(v)[1], d), lay=lay_container, numbers={"length": (12.5, 13.7, .01, 13.7), "floor": (1.05, 1.50, .01, 1.09)},
            tyres=_BIG, lines=(2, 4), over=.09, over_pin=0.0, legs=lambda q: q.floor - .07, girder=.45, under=lambda q: min(.80, q.floor - .45), top=lambda q: q.floor + .14, nose=lambda q: {"head_z": q.floor + .085, "lamp_z": q.floor - .08, "lamp_y": 1.10, "out": .02},
            marks=lambda q, d: (q.floor - .016, .50) if d < 2.4 else (q.floor - .19, .45), gives=("locks", "narrow_nose"), usual={"body": "bare", "load": "c40", "stand": "square", "ahead": 1.70, "coupling_z": 1.08, "tyre": "385/55R22.5", "frame_paint": "body"}),
    Chassis("container_straight", "For containers, straight and high", container_straight, weight=1, asks=("ahead", "rear", "floor", "pin", "axles", "front_lines", "tyre_r", "paint"), low=lambda v, d: U.at(_straight_lines(v)[1], d), lay=lay_straight,
            numbers={"length": (6.3, 13.7, .01, 7.61), "floor": (1.20, 1.60, .01, 1.35)}, fronts=("straight", "level"), tyres=_BIG, lines=(1, 4), over=.09, legs=lambda q: q.floor - .17, girder=.45, top=lambda q: q.floor + .04, out=.01,
            nose=lambda q: {"head_z": q.floor - .08, "lamp_z": q.floor - .10, "lamp_y": 1.10, "lamps_at": .60, "out": .02}, marks=_on_arms(.45, .10, -9), gives=("locks", "narrow_nose"),
            usual={"body": "bare", "load": "c20", "stand": "wheel", "ahead": .86, "frame_paint": "body"}),
    Chassis("tank", "Narrow frame for a tank or a silo", tank, weight=1.5, asks=("ahead", "rear", "floor", "pin", "axles", "front_lines", "tyre_r", "paint"), low=lambda v, d: U.at(_tank_lines(v)[1], d), lay=lay_narrow, numbers={"length": (6.0, 13.7, .01, 11.2), "floor": (1.20, 1.45, .01, 1.22)}, tyres=_BIG, lines=(1, 4),
            over=.06, over_pin=.065, legs=lambda q: q.floor - .10, girder=.56, nose=lambda q: {"head_z": q.floor + .09, "lamp_z": q.floor + .09, "lamp_y": 1.04, "bar": True, "out": .05}, marks=_on_arms(.56, .12, 2.0),
            gives=("saddles", "narrow_nose"), usual={"body": "tank_fuel", "ahead": 1.20}),
    Chassis("tipper", "Frame for a tipping body", tipper, weight=2, asks=("ahead", "rear", "floor", "pin", "axles", "front_lines", "tyre_r", "paint"), low=lambda v, d: U.at(_tipper_lines(v)[1], d), lay=lay_narrow, numbers={"length": (6.5, 12.5, .01, 9.5), "floor": (1.22, 1.45, .01, 1.27)}, tyres=_BIG, lines=(1, 4),
            over=.06, over_pin=.065, legs=lambda q: q.floor - .15, girder=.44, out=-.05, nose=lambda q: {"head_z": q.floor - .05, "lamp_z": q.floor - .05, "lamp_y": 1.10, **_BAR}, marks=_on_arms(.44, .12, 1.9),
            gives=("tips",), usual={"body": "tipper_round", "ahead": 1.05}),
    Chassis("extend", "Bed that pulls out", extend, weight=1, asks=("ahead", "rear", "floor", "wide", "pin", "pull", "joint", "axles", "tyre_r", "paint"), low=lambda v, d: U.at(_extend_low(v), d), fields=(_TUBES,), lay=lay_extend,
            numbers={"length": (11.0, 13.7, .01, 13.6), "floor": (1.10, 1.60, .01, 1.27)}, tyres=(*_BIG, *_SMALL), lines=(2, 5), over=.19, pull=(8.0, 7.0, .5), girder=.27, under=lambda q: q.floor - .63,
            marks=lambda q, d: (q.floor - .10, 0.0) if q.deck_at(d) else (q.floor - .47, .20), gives=("floor", "spine", "pulls"), usual={"body": "open", "frame_paint": "body", "steering": "self"}),
    Chassis("pole", "Beam that pulls out, for poles and blades", pole, weight=.5, asks=("neck", "rear", "wide", "pull", "axles", "tyre_r", "paint"), low=lambda v, d: U.at([(v.axles[0] - 1.1, .52), (v.rear - .5, .60), (v.rear - .1, .74)], d), fields=(_TUBES,), lay=lay_pole, numbers={"length": (11.5, 16.0, .01, 13.65)}, fronts=("platform",),
            tyres=_SMALL, lines=(2, 6), over=.18, pull=(8.0, 7.0, .5), legs=lambda q: q.neck_z - .24, girder=.30, under=lambda q: .52, out=.04, nose=lambda q: {"head_z": q.neck_z - .06, "lamp_z": q.neck_z - .06, "lamp_y": 1.12},
            marks=lambda q, d: ((q.deck_at(d).z - .07 if d > q.neck else q.neck_z - .09), 0.0) if q.deck_at(d) else (.75, .20), gives=("beam", "bogie", "spine", "boards", "pulls"),
            usual={"frame_paint": "body", "body": "bolsters", "permit": "yes", "steering": "bogie", "guards": "none", "lamps": "small", "overhang": 1.03}),
    Chassis("well", "Deep bed before the wheels", well, full=True, weight=1, asks=("unhook", "neck", "bed", "floor", "wide", "rear", "bogie_z", "axles", "tyre_r", "paint"), low=lambda v, d: U.at([(v.neck + v.bed + .58, .62), (v.rear - .30, .66), (v.rear - .05, .78)], d), lay=lay_well, numbers={"bed": (4.0, 12.0, .05, 7.55), "floor": (.25, .60, .005, .375)}, fronts=("goose", "goose_off"),
            tyres=_SMALL, lines=(1, 8), over=.18, widens=.60, legs=lambda q: 1.05, girder=.51, under=lambda q: .13, out=.04, nose=lambda q: {"head_z": q.pin + .12, "lamp_z": q.pin + .12, "lamp_y": 1.13, "bar": True, "out": .04},
            marks=lambda q, d: (q.pin + .12, .50) if d < q.neck else (q.floor - .095, 0.0) if d < q.neck + q.bed else (q.at.decks[-1].z - .06, 0.0), gives=("floor", "bed", "boards", "deep"),
            usual={"frame_paint": "body", "body": "open", "stand": "ram", "permit": "yes", "guards": "none", "lamps": "small", "width": 2.74, "ahead": 1.15, "steering": "led", "axles": 3}),
    Chassis("modules", "Heavy modules, one level deck", modules_, weight=.4, asks=("neck", "floor", "wide", "axles", "pitch", "rear", "paint"), lay=lay_modules, numbers={"floor": (1.0, 1.40, .005, HEAVY)}, fronts=("heavy",), axle=("swing",),
            tyres=("215/75R17.5x2",), lines=(2, 20), over=.20, legs=lambda q: .66, girder=.42, under=lambda q: q.floor - .555, out=.06, nose=lambda q: {"head_z": q.pin + .12, "lamp_z": q.pin + .12, "lamp_y": 1.13, "bar": True, "out": .04},
            marks=lambda q, d: (1.30, .70) if d < q.neck - .15 else ((q.deck_at(d).z - .10 if q.deck_at(d) and q.deck_at(d).z > 1 else q.floor - .05), 0.0),
            gives=("floor", "boards"), usual={"frame_paint": "body", "body": "open", "stand": "prop", "permit": "yes", "guards": "none", "lamps": "small", "width": 3.0, "ahead": 1.10, "steering": "lines", "axles": 8}),
    Chassis("bridge", "Heavy modules, a deep bed between them", bridge, weight=.2, asks=("neck", "bed", "floor", "wide", "axles", "front_lines", "pitch", "rear", "paint"), lay=lay_bridge,
            numbers={"bed": (6.0, 16.0, .1, 9.6), "floor": (.42, .80, .01, .52)}, fronts=("heavy",), axle=("swing",), tyres=("215/75R17.5x2",), lines=(2, 12), front_lines=(2, 6), over=.20, legs=lambda q: .66, girder=.42, under=lambda q: .2, out=.06,
            nose=lambda q: {"head_z": q.pin + .12, "lamp_z": q.pin + .12, "lamp_y": 1.13, "bar": True, "out": .04}, marks=lambda q, d: (1.30, .70) if d < q.neck - .15 else ((q.deck_at(d).z - .10 if q.deck_at(d) and q.deck_at(d).z > 1 else q.floor - .05), 0.0),
            gives=("floor", "bed", "boards", "deep", "walls"), usual={"frame_paint": "body", "body": "open", "stand": "prop", "permit": "yes", "guards": "none", "lamps": "small", "width": 3.0, "ahead": 1.10, "steering": "lines", "axles": 5}),
    Chassis("tray", "Light bed, behind a car", tray, weight=.6, asks=("ahead", "rear", "floor", "wide"), lay=lay_tray, numbers={"length": (1.8, 8.0, .05, 4.0), "floor": (.38, .95, .01, .68)}, fronts=("level",), axle=("torsion", "beside"),
            tyres=("195/70R14", "155/80R13", "195/55R10"), lines=(1, 3), over=.04, legs=lambda q: q.floor - .10, girder=.50, under=lambda q: q.floor - .12, gives=("floor", "light"),
            usual={"body": "open", "lamps": "small", "guards": "each", "width": 1.8, "stand": "jockey"}),
    Chassis("link", "Bed before the wheels, a second trailer behind it", link, weight=.3, fronts=("straight",), asks=("ahead", "rear", "floor", "wide", "pin", "edge", "axles", "front_lines", "tyre_r", "paint"), low=lambda v, d: U.at(_link_lines(v)[1], d), lay=lay_link,
            numbers={"length": (7.0, 12.5, .01, 9.9), "floor": (1.10, 1.45, .01, 1.27)}, tyres=_BIG, lines=(2, 3), over=.0, gives=("floor", "level", "second"), couplings=lambda q: {"fifth_wheel": (q.over_d + (q.n - 1) * q.pitch / 2, q.pin)},
            usual={"overhang": .92, "long_set": "yes"}),
    Chassis("dolly", "Small dolly that carries the next semi-trailer", dolly, weight=.2, asks=("ahead", "rear", "axles", "tyre_r", "paint"), low=lambda v, d: .78, lay=lay_dolly, numbers={"length": (2.2, 4.0, .01, 2.7)}, fronts=("level",), tyres=_BIG, lines=(1, 3), over=.0, flat=1.15, nose=lambda q: {"lamp_z": .89, "lamp_y": .95, "bar": True}, marks=lambda q, d: (.90, .44),
            girder=.44, legs=lambda q: .9, top=lambda q: 1.17, gives=("second", "dolly"), couplings=lambda q: {"fifth_wheel": (q.over_d + (q.n - 1) * q.pitch / 2, 1.17)}, usual={"body": "bare", "overhang": .92, "long_set": "yes", "axles": 2}),
)
