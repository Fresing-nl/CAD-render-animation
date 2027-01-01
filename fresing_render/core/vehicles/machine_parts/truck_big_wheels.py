"""The wheels of the big forklifts and of the rough-ground one (task 0891c, group B): deep industrial treads on steel rims, twin wheels in front, long
bars that bite into soft ground. Drawn as the left wheel, its outer side +y."""
from __future__ import annotations

import math
from types import SimpleNamespace

import numpy as np

from ..machine_arm import Node, Put
from ..machine_frame import Run, Shape
from . import _lift as L
from . import truck_small_hidden as H
from ._lift import K, around, circle, few, revolve, tube, turned
from .truck_big_cab import LIMIT, slab, drawn

LUG = [(-.40, 1.004), (-.41, .60), (-.24, .12), (-.10, -.10), (.13, -.10), (.13, .10), (.26, .30), (.36, .62), (.36, 1.004)]      # a block of a port's tyre: from the shoulder past the middle
BAR = [(-.52, 1.004), (-.50, .72), (-.10, -.05), (.17, -.05), (.17, .06), (-.10, .66), (-.10, 1.004)]                               # a tractor's bar, leaning


def tight(prof, d=.005):
    if not K.close():
        return prof
    return _tight(prof, d)


def _tight(prof, d):
    """A turned profile with a second ring close beside every blunt corner: the bend's light stays there and does not run over the flat beside it."""
    if not K.close():
        return prof
    P = np.asarray(prof, float)
    way = np.roll(P, -1, 0) - P
    long = np.linalg.norm(way, axis=1)
    way = way / np.maximum(long, 1e-9)[:, None]
    turn = np.degrees(np.arccos(np.clip(np.einsum("ij,ij->i", np.roll(way, 1, 0), way), -1, 1)))
    out, n = [], len(P)
    for i in range(n):
        out.append(tuple(P[i]))
        if long[i] > .026 and P[i][0] > 0:
            if 2 < turn[i] < 33:
                out.append(tuple(P[i] + way[i] * d))
            if 2 < turn[(i + 1) % n] < 33:
                out.append(tuple(P[(i + 1) % n] - way[i] * d))
    return out


def across(o):
    """The same block on the other side, half a step on."""
    return [(u + .5, -v) for u, v in o[::-1]]


def nuts(n, circle_, y, d, mat="zinc", studs=True):
    """A ring of wheel nuts on washers, the studs' ends out of them."""
    if not K.close():
        return around([revolve("WHEEL NUT", mat, [(0, .95 * d), (.56 * d, .85 * d), (.62 * d, 0)], 4, "y", 20).moved(t=(circle_, y, 0))], n)
    P = [revolve("WHEEL NUT", mat, [(0, .95 * d), (.42 * d, .95 * d), (.56 * d, .80 * d), (.56 * d, .16 * d), (.78 * d, .15 * d), (.78 * d, 0)], 6, "y", 20)]
    if studs and K.close():
        P.append(revolve("WHEEL STUD", mat, [(0, 1.45 * d), (.26 * d, 1.45 * d), (.30 * d, 1.38 * d), (.30 * d, .9 * d)], 8, "y", 30))
    return around([p.moved(t=(circle_, y, 0)) for p in P], n)


def cap_bolt(at, r):
    """A bolt's head of few triangles: a hub has a dozen, and there are six wheels."""
    o = [(0, r * .9), (r * .85, r * .9), (r, r * .7), (r, 0)] if K.close() else [(0, r * .9), (r, 0)]
    return revolve("BOLT", "zinc", o, 6 if K.close() else 5, "y", 20).moved(t=at)


def valve(r, y):
    return few([tube("VALVE", "brass", [(0, y, r), (0, y + .035, r - .012)], .005, 6), tube("VALVE CAP", "plastic", [(0, y + .033, r - .011), (0, y + .044, r - .015)], .0066, 6)])


def rim(m, q, b, face, dish, hand=10, hand_r=.075):
    """A rim with its lock ring, and the dish in it: from the rim's well at ``face`` to the flat where it is bolted at ``dish``; round holes in its slope."""
    n = 44 if m.close else 22 if m.near else 11
    t = .012
    out = [(q + .004, b * .80), (q + .020, b * .90), (q + .014, b * .915), (q - .004, b * .885), (q - .012, b * .83), (q - .016, b * .60), (q - .036, b * .45), (q - .036, face + .02)]
    flat = q * .66
    s = 1 if dish > face else -1
    prof = out + [(q - .040, face), (flat + .035, dish - s * .028), (flat + .010, dish - s * .004), (flat, dish), (0, dish), (0, dish - t * 2), (q - .02, min(face, dish) - .03), (q - .02, -b * .80), (q + .018, -b * .90), (q + .004, -b * .80)]
    if not m.close:                                                  # the same rim in as few bends as one sees
        prof = [(q + .004, b * .80), (q + .020, b * .90), (q - .012, b * .83), (q - .036, b * .45), (q - .040, face), (flat + .015, dish), (0, dish), (0, dish - t * 2), (q - .02, min(face, dish) - .03), (q - .02, -b * .80),
                (q + .018, -b * .90), (q + .004, -b * .80)]
    m.add(turned("RIM", "rim", tight(prof), n, 32))
    if m.near:
        if m.close:
            m.add(turned("LOCK RING", "rim", [(q - .010, b * .805), (q + .012, b * .84), (q + .014, b * .87), (q - .006, b * .85)], n, 32))
        if m.close:                                                    # the holes one reaches the inner tyre's valve through
            a, z = np.array([q - .040, face]), np.array([flat + .035, dish - s * .028])
            c, d = (a + z) / 2, z - a
            k = np.linalg.norm(d)
            nrm = np.array([-d[1], d[0]]) / k
            nrm = nrm if nrm[1] > 0 else -nrm
            F = np.stack([[0, 0, 1.0], [d[0] / k, d[1] / k, 0], [nrm[0], nrm[1], 0]], 1)
            F[:, 0] = np.cross(F[:, 1], F[:, 2])
            hole = slab("RIM HOLE", "dark", circle(0, 0, min(k * .30, .03), 10), L.FLAT, -.001, .0012, 0).moved(F, (c[0], c[1], 0))
            m.add(*around([hole], 8, math.pi / 8))
    return flat


def big(m, v, twin):
    """An industrial tyre, 8.25-15 to 18.00-33."""
    R, w, b = v.tyre_r, v.tyre_w, v.tyre_w / 2
    q = R * .455
    if m.light:
        H.light_wheel(m, R, w, q, -b * .25 if v.driven and twin else b * .45, "rim")
        return
    k = R / .56
    m.add(rubber(R, w, q + .006, [(LUG, .1), (across(LUG), .1)], int(round(20 + 4 * min(k, 1.5 if m.close else .9))), deep=.030 * k, crown=.030, text="" if not m.close else "HEAVY DUTY   %d.00-%d" % (round(w * 39.4), round(q * 78.7)), n=48 if m.close else 30 if m.near else 11, bulge=.012))
    if v.driven:
        dish, hub, end = (-b * .30 if twin else b * .10), .275 * R, (b * .45 if twin else b * .62)
        rim(m, q, b, b * .05 if twin else b * .30, dish)
        nn = 32 if m.close else 14 if m.near else 8
        m.add(turned("HUB", "greypaint", tight([(0, end), (hub * .52, end), (hub * .60, end - .006), (hub * .62, end - .022 * k), (hub * .90, end - .030 * k), (hub * .98, end - .040 * k), (hub, end - .055 * k), (hub, dish + .03 * k), (hub * 1.06, dish + .02 * k), (hub * 1.06, dish), (0, dish)] if m.close else
                                              [(0, end), (hub * .60, end - .006), (hub * .62, end - .030 * k), (hub, end - .045 * k), (hub, dish)]), nn))
        if m.near:                                                     # the planets' cover with its own ring of bolts, the oil plug
            m.add(*few(around([cap_bolt((hub * .77, end - .026 * k, 0), .013 * k)], 12)))
            m.add(few([revolve("OIL PLUG", "zinc", [(0, .012), (.011, .012), (.013, .008), (.013, 0)], 6, "y", 20).moved(t=(0, end, 0))]))
            m.add(*nuts(10 if R < .7 else 16 if m.close else 12, q * .66 * .86 + (.012 if R > .7 else 0), dish, .019 * k ** .7))
    else:
        dish, hub = b * .42, .20 * R
        rim(m, q, b, b * .20, dish)
        nn = 30 if m.close else 14 if m.near else 7
        e = b * .80
        m.add(turned("HUB", "greypaint", tight([(0, e), (hub * .50, e), (hub * .62, e - .008), (hub * .66, e - .030), (hub * .92, e - .034), (hub, e - .046), (hub, dish), (0, dish)]), nn))
        if m.near:
            m.add(*few(around([cap_bolt((hub * .79, e - .033, 0), .011 * k)], 6)))
            m.add(*nuts(10 if R < .7 else 16 if m.close else 12, q * .66 * .84, dish, .019 * k ** .7))
    if m.close:
        m.add(valve(q - .05, b * .45))


def afar(m, v):
    """What one sees of a steered wheel from far away, as it stands: the far shape's own wheels do not turn, and lie round this one while it is straight."""
    if not v.driven:
        R = v.tyre_r
        m.boxes.append(((1.80 * R, v.tyre_w - .01, .80 * R), (0, 0, 0)))


def rubber(R, w, rim, blocks, count, deep, crown, n, bulge, text=""):
    """``machine_kit.tyre``; from some way off its own plain form – few rings, plain lugs –, nothing thinned by a share: that tears a tyre's flat side."""
    if K.close():
        return K.tyre(R, w, rim, blocks, count, deep=deep, crown=crown, n=n, bulge=bulge, text=text)
    b, H_, P = w / 2, R - rim, 2 * math.pi * R / count
    fall = lambda v: crown * b * (np.abs(v) / b) ** 2.6                                             # noqa: E731
    half = [(rim - .004, b * .76), (rim + .016, b * .86), (rim + .46 * H_, b * (1 + bulge)), (R - deep - fall(b * .9) - .004, b * .93)]
    out = [K._revolved("TYRE", "solid_rubber", [(half[0][0], -half[0][1]), (rim + .46 * H_, -b), (half[-1][0], -half[-1][1]), (R - deep, 0), *half[::-1]], 32, 42)]
    ps = []
    for o, _k in blocks:
        q = K.cross(np.asarray(o, float) * [P, b]).simplify(.016 * R).to_polygons()[0]
        p = slab("TYRE BLOCK", "solid_rubber", np.asarray(q), L.FLAT, -.010, deep, 0, both=False, angle=35)
        keep = p.V[p.T][:, :, 2].max(1) > 0                          # (their feet stand in the tyre)
        ps.append(K._wrapped(K.part("TYRE BLOCK", "solid_rubber", p.V, p.T[keep], 35), R - deep, fall))
    return [*out, *([K._around(K.joined(ps), count)] if ps else [])]


@drawn("wheel")
def outer(m, v):
    """The outer one of a pair in front, deep and hollow; a rear one, its hub standing out."""
    afar(m, v)
    big(m, v, True)


@drawn("wheel")
def single(m, v):
    big(m, v, False)


@drawn("tyre")
def second(m, v):
    """The inner one of a pair: its tread and the rim one sees past the outer one."""
    R, w, b = v.tyre_r, v.tyre_w, v.tyre_w / 2
    q, k = R * .455, R / .56
    if m.light:
        m.add(H.ring("TYRE", "solid_rubber", [(q, -.80 * b), (R, -.84 * b), (R, .84 * b), (q, .80 * b)]), H.ring("DISC", "rim", [(q, .80 * b), (0, .2 * b)]))
        return
    m.add(rubber(R, w, q + .006, [(LUG, .1), (across(LUG), .1)] if m.close else [], int(round(20 + 4 * min(k, 1.5))), deep=.030 * k, crown=.030, n=36 if m.close else 24 if m.near else 11, bulge=.012))
    n = 28 if m.close else 14
    m.add(turned("RIM", "rim", tight([(q + .004, b * .80), (q + .018, b * .90), (q - .006, b * .86), (q - .016, b * .3), (q * .45, b * .2), (q * .45, -b * .5), (q - .016, -b * .5), (q - .016, -b * .80), (q + .018, -b * .90), (q + .004, -b * .80)] if m.close else
                                     [(q + .018, b * .90), (q - .006, b * .86), (q - .016, b * .3), (q * .45, b * .2), (q * .45, -b * .5), (q - .016, -b * .5), (q + .018, -b * .90)]), n))


@drawn("wheel")
def rough(m, v):
    """A tyre for soft ground: high leaning bars, a round shoulder, a wide rim with its dish."""
    afar(m, v)
    R, w, b = v.tyre_r, v.tyre_w, v.tyre_w / 2
    q, k = R * (.50 if v.driven else .505), R / .52
    if m.light:
        H.light_wheel(m, R, w, q, b * .2, "rim")
        return
    m.add(rubber(R, w, q + .004, [(BAR, .1), (across(BAR), .1)], 17 if v.driven else 16, deep=.040 * k, crown=.075, n=48 if m.close else 30 if m.near else 11, bulge=.02, text="" if not m.close else "INDUSTRIAL   %d/70-%d" % (round(w * 100) * 10, round(q * 78.7))))
    front = v.driven
    dish = b * (.12 if front else .34)
    n = 48 if m.close else 22 if m.near else 11
    f = q * .60
    m.add(turned("RIM", "rim", tight([(q + .002, b * .82), (q + .020, b * .90), (q + .013, b * .92), (q - .008, b * .87), (q - .014, b * .62), (q - .034, b * .50), (q - .038, b * .20), (f + .045, dish - .022), (f + .016, dish - .003), (f, dish), (0, dish), (0, dish - .022),
                                    (q - .03, -b * .1), (q - .02, -b * .80), (q + .018, -b * .90), (q + .002, -b * .80)]), n))
    hub, e = R * (.235 if front else .19), b * (.62 if front else .70)
    m.add(turned("HUB", "greypaint", tight([(0, e), (hub * .42, e), (hub * .50, e - .006), (hub * .52, e - .020), (hub * .88, e - .026), (hub, e - .040), (hub, dish + .02), (hub * 1.08, dish + .012), (hub * 1.08, dish), (0, dish)]), 40 if m.close else 20 if m.near else 7))
    if m.near:
        m.add(*around([cap_bolt((hub * .71, e - .023, 0), .010)], 8 if front else 6), *nuts(8 if v.tyre_w < .42 else 10, (hub * 1.08 + f) / 2, dish, .018))
        m.add(few([revolve("OIL PLUG", "zinc", [(0, .010), (.010, .010), (.012, .007), (.012, 0)], 6, "y", 20).moved(t=(0, e, 0))]))
    if m.close:
        m.add(valve(q - .05, b * .45))


# --------------------------------------------------------------------------------------------- what they stand on
def halves(v) -> tuple:
    """Half the distance between the wheels' middles: in front (the outer ones), behind."""
    return round((v.width - v.tyre_w) / 2, 4), round((min(v.width, max(v.width * .97, 0)) - v.rear_w) / 2, 4)


def rows(twin):
    def of(v):
        a, b = halves(v)
        return [(0.0, a, True, False, True, twin), (-v.wheelbase, b, False, True, False, False)]
    return of


def steered(v) -> SimpleNamespace:
    """The steered axle, from its middle outwards, as ``truck_small.steered``: a box (half ``mid`` / ``mouth`` long, ``c`` wide), an arm that swings a little in it,
    the wheel's king pin ``e`` inside the wheel's middle, its lug ``lug`` behind the pin with the rod that steers it."""
    g = min(max(v.rear_r / .30, 1.0), 2.3)
    e, half, y = v.rear_w / 2 + .005, .026 * g, halves(v)[1]
    slip = math.atan2(half + .004, v.rear_r * .37)                   # so far the arm must turn out of the tyre's plane
    return SimpleNamespace(g=g, e=e, half=half, slip=slip, y=y, c=v.clear - .012, z=v.rear_r * .985, long=y - e - .012, lug=.050 * g, mid=.085 * g, mouth=e + .028 + half)


def steering(v, r) -> None:
    """On each steered wheel its hub with the fork round the king pin; on that pin the arm into the axle and the rod, both of which follow the wheel."""
    q, x = steered(v), -v.wheelbase
    size = {"long": round(q.long, 4), "wide": round(.42 * v.rear_w / 2 - .02, 3), "r": round(v.rear_r * .145, 3), "thick": round(q.e, 4), "high": round(q.g, 3)}
    for a, n in ((1, "l"), (-1, "r")):
        w = "wheel_r" + n
        pin_, lug = (x, a * (q.y - q.e), q.z), (x - q.lug, a * (q.y - q.e), q.z)
        r.puts.append(Put("truck_knuckle", {**size, "part": 0}, w, (x, a * q.y, q.z), "axle", (1, a)))

        def swings(p, at, a=a, w=w):
            """How far the arm turns on its wheel: it points at the axle's middle, and out of the tyre's way when that stands across."""
            P = at(w, (x, a * (q.y - q.e), q.z), "body")
            t = math.atan2(a * (P[0] - x), q.y - a * P[1])           # the wheel's own angle
            to = math.atan2(-a * (P[0] - x), a * P[1])               # towards the middle
            s_ = 1.0 if t > 0 else -1.0
            free = q.slip - (math.pi / 2 - abs(t))                   # out of the tyre's plane, seen from straight across
            return math.degrees((s_ * free if free > s_ * to else to) - t)
        r.nodes[f"steer_{n}"] = Node(f"steer_{n}", "Steering arm", w, pin_, "z", swings)
        r.nodes[f"rod_{n}"] = Node(f"rod_{n}", "Steering rod", w, lug, "z", swings)
        r.puts.append(Put("truck_knuckle", {**size, "part": 2}, f"steer_{n}", pin_, "axle", (1, a)))
        r.puts.append(Put("truck_knuckle", {**size, "part": 3}, f"rod_{n}", lug, "axle", (1, a)))


def inside(v) -> float:
    """The inner side of the front wheels, from the middle."""
    return v.width / 2 - v.tyre_w * (2 if v.run == "big_twin" else 1) - (.03 if v.run == "big_twin" else 0)


ROWS = ("wheelbase", "width", "tyre_r", "tyre_w", "rear_r", "rear_w")
SIZE = ("tyre_r", "tyre_w", "tyre", "driven")
MODULES = (
    Shape("big_outer", "Wheel, the outer one of a pair", outer, asks=SIZE, budget=LIMIT["wheel"]), Shape("big_single", "Wheel of a big truck", single, asks=SIZE, budget=LIMIT["wheel"]), Shape("big_second", "Wheel, the inner one of a pair", second, asks=SIZE, budget=LIMIT["tyre"]), Shape("rough_wheel", "Wheel for soft ground", rough, asks=SIZE, budget=LIMIT["wheel"]),
    Run("big_twin", "Twin wheels in front", None, weight=3, asks=ROWS, wheels=rows(True), steers=("rear",), angle={"rear": 70.0}, wheel="big_outer", second="big_second", beam=False, gives=("twin",)),
    Run("big_four", "Four wheels", None, weight=2, asks=ROWS, wheels=rows(False), steers=("rear",), angle={"rear": 70.0}, wheel="big_single", second="big_second", beam=False),
    Run("rough_four", "Four wheels for soft ground", None, weight=1, asks=ROWS, wheels=rows(False), steers=("rear",), angle={"rear": 52.0}, wheel="rough_wheel", second="big_second", beam=False))
