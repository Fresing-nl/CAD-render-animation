"""Drivers' places (task 0891a), plain ones: a roof guard, half a cab, a closed cab, a cabin of its own, a canopy, standing, walking behind it."""
from __future__ import annotations

from ..forklifts import low_seat
from ..kit import Model
from ..machines import levers, pane, post, rail
from ..parts import steering
from . import forklift_35 as F35, tele_turning as TT, telehandler_17 as T17
from ._kit import SIDE, TOP, Bench, Mount, Place, bar, frame_of, math, np, plate, rbox, rounded, tube  # noqa: F401

ASKS = ("seat", "room", "floor", "deck", "top", "width", "under", "tyre_r")
REAL = (*ASKS, "wheelbase", "look")


def driver(b, x, z, floor, wx, wz, y=0.0, w=.48):
    """Seat with its cushion's base at (x, z), steering wheel at (wx, wz), column, pedals, levers."""
    b.add(*(p.moved(t=(x, y, z - .225)) for p in low_seat(w)))
    a = math.radians(-28)
    R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    T = np.array([[0, 0, 1.0], [0, 1, 0], [-1, 0, 0]])
    b.add(*(p.moved(R @ T, (wx, y, wz)) for p in steering(.165, b.near)), tube("STEERING COLUMN", "black", [(wx, y, wz - .03), (wx + .15, y, max(floor + .02, wz - .42))], .032, 10))
    b.steer = ((wx, y, wz), tuple((R @ T @ np.array([1.0, 0, 0])).tolist()))
    if b.near:
        b.add(*(rbox("PEDAL", "black", (.08, .07, .015), (wx + .08, y + q, floor + .08), .004, 1) for q in (-.18, .10)), rbox("INSTRUMENTS", "gloss", (.05, .18, .11), (wx + .20, y + .02, wz + .02), .012, 1))
        b.add(*levers(x + .22, y - w / 2 - .06, z + .12, 3))


def finish(b) -> Model:
    m = b.done()
    m.steer = getattr(b, "steer", ())
    return m


def lines_of(v) -> dict:
    """The side view of a guard: where its posts stand and its roof lies."""
    x0, x1, w, y = frame_of(v)
    h, R = v.top - v.deck, v.tyre_r + .09                             # (its front foot stands on the fender where the wheel is under it)
    foot = max(v.floor + .12, v.tyre_r + math.sqrt(max(R * R - x1 * x1, 0.0))) if x1 > -R else v.floor + .12
    return {"x0": x0, "x1": x1, "w": w - .03, "zr": v.top - .035, "front": [(x1, min(foot, v.deck)), (x1 - .05, v.deck + .10), (x1 - .05 - .34 * h * .75, v.top - .035)],
            "rear": [(x0, v.deck - .04), (x0 + .02, v.deck + .30 * h), (x0 + .28 * h, v.top - .035)]}


def guard_posts(v, b, a=.055, bend=.12):
    q = lines_of(v)
    for s in (1, -1):
        for P in (q["front"], q["rear"]):
            pts = [(x, s * (q["w"] - (.02 if z > v.top - .1 else 0)), z) for x, z in P]
            b.add(post("GUARD POST", "black", pts, a, .07, (1, 0, .3), .012, bend))
    xf, xr = q["front"][-1][0], q["rear"][-1][0]
    w = q["w"]
    for x in (xf, xr):
        b.add(rbox("GUARD FRAME", "black", (.07, 2 * w, .055), (x, 0, q["zr"]), .010, 1))
    for s in (1, -1):
        b.add(rbox("GUARD FRAME", "black", (xf - xr, .05, .055), ((xf + xr) / 2, s * (w - .025), q["zr"]), .010, 1))
    return q, xf, xr, w


def seat_on_hood(v, b):
    x0, x1, _w, y = frame_of(v)
    driver(b, x0 + .46 * (x1 - x0), v.deck + .02, v.floor, x1 - .26 * (x1 - x0), v.deck + .24, y)


def guard(v):
    if v.look == F35.LOOK:
        return F35.place(v, "guard")
    b = Bench(v)
    _q, xf, xr, w = guard_posts(v, b)
    for x in np.linspace(xr, xf, v.pick(9, 9, 5))[1:-1]:
        b.add(rbox("GUARD BAR", "black", (.012, 2 * w - .06, .034), (x, 0, v.top - .035), .003, 1 if v.near else 0))
    seat_on_hood(v, b)
    b.boxes = [((xf - xr, 2 * w, .05), ((xf + xr) / 2, 0, v.top - .03))]
    return finish(b)


def between(name, P, Q, wp, wq, out, mat="clear"):
    """A flat pane across the machine between two lines (x, z), half widths ``wp`` and ``wq``."""
    P, Q = np.array(P, float), np.array(Q, float)
    L = np.linalg.norm(Q - P)
    u = (Q - P) / L
    p = pane(name, [(-wp, 0), (wp, 0), (wq, L), (-wq, L)], np.eye(3), 1e-9 if out > 0 else -1e-9)
    F = np.stack([[0, 1.0, 0], [u[0], 0, u[1]], np.cross([0, 1.0, 0], [u[0], 0, u[1]])], 1)
    p.mat = mat
    return p.moved(F, (P[0], 0, P[1]))


def half_cab(v):
    """The guard with a front and a rear pane and glass in the roof, open at the sides."""
    if v.look == F35.LOOK:
        return F35.place(v, "half")
    b = Bench(v)
    q, xf, xr, w = guard_posts(v, b, .065)
    f, r = q["front"], q["rear"]
    b.add(between("SCREEN", f[1], f[2], w - .05, w - .07, 1), between("REAR SCREEN", r[1], r[2], w - .05, w - .07, -1))
    b.add(pane("ROOF GLASS", [(xr + .04, -w + .05), (xf - .04, -w + .05), (xf - .04, w - .05), (xr + .04, w - .05)], TOP, v.top - .03))
    if v.near:
        b.add(tube("WIPER", "black", [(f[1][0] + .03, .05, f[1][1] + .02), ((f[1][0] + f[2][0]) / 2 + .03, .16, (f[1][1] + f[2][1]) / 2)], .008, 6))
        b.add(*(rbox("GUARD BAR", "black", (.016, 2 * w - .10, .025), (x, 0, v.top - .05), .003, 1) for x in np.linspace(xr, xf, 6)[1:-1]))
    seat_on_hood(v, b)
    b.boxes = [((xf - xr, 2 * w, .05), ((xf + xr) / 2, 0, v.top - .03))]
    return finish(b)


def door_panel(v, b, name, o, y, side, node):
    """A framed glass door in the side view ``o`` at ``y``; hinged at its rear edge."""
    c = rounded(o, .06, v.pick(6, 4, 1))
    from ..kit import cross, m3
    hole = cross(c).offset(-.045, m3.JoinType.Round, 2.0, 16).to_polygons()[0]
    b.add(plate(name, "black", c, SIDE, y - .014, y + .014, .003 if v.near else 0, node, holes=[hole]))
    g = pane(name + " GLASS", hole, SIDE, .001 * side, node=node)
    b.add(g.moved(t=(0, y, 0)))


def closed(v):
    """The guard with panes all round and a door on both sides; the left one opens."""
    from ..kit import Door
    if v.look == F35.LOOK:
        return F35.place(v)
    b = Bench(v)
    q, xf, xr, w = guard_posts(v, b, .07)
    f, r = q["front"], q["rear"]
    b.add(between("SCREEN", f[1], f[2], w - .05, w - .07, 1), between("REAR SCREEN", r[1], r[2], w - .05, w - .07, -1))
    b.add(pane("ROOF GLASS", [(xr + .04, -w + .05), (xf - .04, -w + .05), (xf - .04, w - .05), (xr + .04, w - .05)], TOP, v.top - .03))
    if v.near:
        b.add(*(rbox("GUARD BAR", "black", (.016, 2 * w - .10, .025), (x, 0, v.top - .05), .003, 1) for x in np.linspace(xr, xf, 6)[1:-1]))
        b.add(tube("WIPER", "black", [(f[1][0] + .03, .05, f[1][1] + .02), ((f[1][0] + f[2][0]) / 2 + .03, .16, (f[1][1] + f[2][1]) / 2)], .008, 6))
    low = v.deck + .06
    o = [(f[0][0] - .05, max(low, f[0][1])), (f[1][0] - .045, f[1][1] + .02), (f[2][0] - .02, f[2][1] - .06), (r[2][0] + .06, r[2][1] - .06), (r[1][0] + .08, r[1][1]), (r[0][0] + .08, low)]
    for s in (1, -1):
        node = "door_fl" if s > 0 else "door_fr"
        n0 = len(b.out)
        door_panel(v, b, "CAB DOOR", o, s * (w + .012), s, node)
        x, z = (o[0][0] + o[1][0]) / 2 - .16, v.deck + .30
        b.add(rbox("DOOR HANDLE", "steel", (.12, .03, .025), (x, s * (w + .035), z), .006, 1, node))
        turn = 72.0 if s > 0 and v.doors == "open" else 0.0
        at = (min(x for x, _ in o), s * (w + .012), low)
        if turn:
            a = math.radians(s * turn)
            R = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
            b.out[n0:] = [p.moved(R, np.array(at) - R @ np.array(at)) for p in b.out[n0:]]
        b.doors[node] = Door(at, "z", s * 75.0)
    seat_on_hood(v, b)
    b.boxes = [((xf - xr, 2 * w, .05), ((xf + xr) / 2, 0, v.top - .03)), ((x1x0(v)[0] * .6, 2 * w * .98, (v.top - v.deck) * .5), (x1x0(v)[1], 0, v.top - .4 * (v.top - v.deck)))]
    return finish(b)


def x1x0(v):
    x0, x1, _w, _y = frame_of(v)
    return x1 - x0, (x0 + x1) / 2


def cabin(v):
    """A cabin of its own on the floor: posts, panes, a lower panel, a door on the left."""
    if v.look == T17.LOOK:
        return T17.place(v)
    if v.look == TT.LOOK:
        return TT.place(v)
    from ..kit import Door
    b = Bench(v)
    x0, x1, w, y = frame_of(v)
    z0, zt = v.floor, v.top
    h = zt - z0
    f = [(x1 - .06, z0 + .02), (x1, z0 + .30 * h), (x1 - .16 * h, zt - .05)]
    r = [(x0 + .02, z0 + .02), (x0 + .02, zt - .05)]
    a = .06
    for s in (1, -1):
        yy = y + s * (w - .035)
        b.add(post("CAB POST", "black", [(p[0] - a / 2, yy, p[1]) for p in f], a, a, (1, 0, .2), .012, .10), post("CAB POST", "black", [(p[0] + a / 2, yy, p[1]) for p in r], a + .02, a, (1, 0, 0), .012, .05))
    b.add(rbox("CAB FLOOR", "black", (x1 - x0 - .02, 2 * w, .06), ((x0 + x1) / 2 - .02, y, z0 + .03), .012, 1))
    b.add(rbox("CAB ROOF", "body", (f[2][0] - x0 + .06, 2 * w + .02, .08), ((f[2][0] + x0) / 2, y, zt - .04), .03, 3))
    mid = z0 + .42 * h
    fr = lambda z: np.interp(z, [f[0][1], f[1][1], f[2][1]], [f[0][0], f[1][0], f[2][0]])         # noqa: E731
    b.add(between("SCREEN", (fr(mid), mid), (fr(zt - .08), zt - .08), w - .06, w - .06, 1).moved(t=(0, y, 0)), between("LOWER SCREEN", (fr(z0 + .08), z0 + .08), (fr(mid - .03), mid - .03), w - .06, w - .06, 1).moved(t=(0, y, 0)))
    b.add(rbox("SCREEN BAR", "black", (.03, 2 * w - .07, .035), (fr(mid) - .015, y, mid - .015), .006, 1))
    b.add(between("REAR SCREEN", (x0 + .02, mid), (x0 + .02, zt - .10), w - .06, w - .06, -1).moved(t=(0, y, 0)), rbox("CAB BACK", "black", (.03, 2 * w - .06, mid - z0 - .04), (x0 + .03, y, (mid + z0) / 2 + .02), .006, 1))
    o = [(x0 + .10, z0 + .08), (f[0][0] - .09, z0 + .08), (fr(mid) - .085, mid), (f[2][0] - .08, zt - .11), (x0 + .10, zt - .11)]
    for s in (1, -1):
        node = "door_fl" if s > 0 else "door_fr"
        yy = y + s * (w - .012)
        n0 = len(b.out)
        door_panel(v, b, "CAB DOOR" if s > 0 else "CAB SIDE", o, yy, s, node if s > 0 else "body")
        if s < 0:
            continue
        b.add(rbox("DOOR HANDLE", "steel", (.025, .03, .16), (x0 + .16, yy + .028, z0 + .45 * h), .006, 1, node))
        at = (o[2][0], yy, z0 + .1)                                   # hinged in front
        turn = 70.0 if v.doors == "open" else 0.0
        if turn:
            t = math.radians(turn)
            R = np.array([[math.cos(t), math.sin(t), 0], [-math.sin(t), math.cos(t), 0], [0, 0, 1]])
            b.out[n0:] = [p.moved(R, np.array(at) - R @ np.array(at)) for p in b.out[n0:]]
        b.doors[node] = Door(at, "z", -75.0)
    b.add(rbox("SEAT PEDESTAL", "black", (.42, .42, .24), (x0 + .42 * (x1 - x0), y, z0 + .18), .02, 1))
    driver(b, x0 + .42 * (x1 - x0), z0 + .36, z0 + .06, x1 - .36 * min(1, (x1 - x0) / 1.5), z0 + .78, y, .46)
    b.boxes = [((x1 - x0 - .12, 2 * w, h * .98), ((x0 + x1) / 2 - .04, y, (z0 + zt) / 2))]
    return finish(b)


def canopy(v):
    """Four posts with a roof, the seat on the floor: small diggers and dumpers."""
    if v.look == T17.LOOK:
        return T17.place(v, "canopy")
    b = Bench(v)
    x0, x1, w, y = frame_of(v)
    for s in (1, -1):
        for x in (x0 + .06, x1 - .06):
            b.add(rail("CANOPY POST", "black", [(x, y + s * (w - .04), v.floor), (x, y + s * (w - .04), v.top - .05)], .026))
    b.add(rbox("CANOPY", "body", (x1 - x0, 2 * w, .06), ((x0 + x1) / 2, y, v.top - .03), .025, 3), rbox("SEAT PEDESTAL", "black", (.42, .42, .26), (x0 + .42 * (x1 - x0), y, v.floor + .13), .02, 1))
    driver(b, x0 + .42 * (x1 - x0), v.floor + .30, v.floor, x1 - .34 * min(1, (x1 - x0) / 1.4), v.floor + .72, y, .44)
    b.boxes = [((x1 - x0, 2 * w, .05), ((x0 + x1) / 2, y, v.top - .03))]
    return finish(b)


def standing(v):
    """A place to stand: a floor plate, a pad to lean on, a small wheel, a guard overhead."""
    b = Bench(v)
    _q, xf, xr, w = guard_posts(v, b, .055)
    for x in np.linspace(xr, xf, 7)[1:-1]:
        b.add(rbox("GUARD BAR", "black", (.012, 2 * w - .06, .034), (x, 0, v.top - .035), .003, 0))
    x0, x1, _w, y = frame_of(v)
    b.add(rbox("LEANING PAD", "seat", (.10, .42, .42), (x0 + .40 * (x1 - x0), y, v.deck + .24), .04, 2), rbox("PAD FOOT", "black", (.06, .10, .10), (x0 + .40 * (x1 - x0) - .02, y, v.deck + .03), .01, 1))
    b.add(tube("STEERING WHEEL", "dark", [(x1 - .25 + .11 * math.cos(t), y + .12 + .11 * math.sin(t), v.deck + .22) for t in np.linspace(0, 2 * math.pi, 20, endpoint=False)], .012, 8, closed=True, node="steer"),
          tube("STEERING COLUMN", "black", [(x1 - .25, y + .12, v.deck + .20), (x1 - .22, y + .12, v.floor + .02)], .03, 10))
    b.steer = ((x1 - .25, y + .12, v.deck + .22), (0.0, 0.0, 1.0))
    return finish(b)


def tiller(v):
    """Nobody on it: a tiller behind it to walk with."""
    b = Bench(v)
    x, z = v.rear, v.deck
    b.add(rbox("TILLER FOOT", "black", (.14, .20, .12), (x + .10, 0, z + .05), .03, 2), tube("TILLER", "black", [(x + .06, 0, z + .08), (x - .16, 0, z + .50), (x - .26, 0, z + .62)], .022, 12))
    a = np.linspace(0, 2 * math.pi, 20, endpoint=False)
    b.add(tube("TILLER GRIP", "black", [(x - .32 + .07 * math.cos(t), .15 * math.sin(t), z + .66 + .05 * math.cos(t)) for t in a], .014, 8, closed=True), rbox("TILLER HEAD", "red_hose", (.05, .06, .03), (x - .39, 0, z + .60), .01, 2))
    return finish(b)


def roofs(v) -> dict:
    if v.look == F35.LOOK:
        return F35.mounts(v)
    q = lines_of(v)
    xf, xr, w = q["front"][-1][0], q["rear"][-1][0], q["w"]
    f, r = q["front"][1], q["rear"][1]
    return {"roof_front": Mount((xf - .02, 0, v.top - .008), (0, 0, 1), w - .05), "roof_rear": Mount((xr + .02, 0, v.top - .008), (0, 0, 1), w - .05),
            "post_l": Mount((f[0] - .01, w + .03, f[1] + .16), (0, 1, 0), .12), "post_r": Mount((f[0] - .01, -w - .03, f[1] + .16), (0, -1, 0), .12), "post_rear": Mount((r[0], w + .03, r[1] + .02), (0, 1, 0), .14)}


def cabin_mounts(v) -> dict:
    if v.look in T17.WEARS:
        return (T17 if v.look == T17.LOOK else TT).mounts(v)
    x0, x1, w, y = frame_of(v)
    h = v.top - v.floor
    return {"roof_front": Mount((x1 - .16 * h - .04, y, v.top - .002), (0, 0, 1), w - .06), "roof_rear": Mount((x0 + .10, y, v.top - .002), (0, 0, 1), w - .06),
            "post_l": Mount((x1 - .16 * h * (.32 - .05 / h) / (.70 - .05 / h) - .04, y + w - .006, v.floor + .62 * h), (0, 1, 0), .10), "post_rear": Mount((x0 + .05, y + w - .006, v.floor + .35 * h), (0, 1, 0), .14)}


def canopy_mounts(v) -> dict:
    if v.look in T17.WEARS:
        return (T17 if v.look == T17.LOOK else TT).mounts(v)
    x0, x1, w, y = frame_of(v)
    return {"roof_front": Mount((x1 - .08, y, v.top - .002), (0, 0, 1), w - .06), "roof_rear": Mount((x0 + .08, y, v.top - .002), (0, 0, 1), w - .06)}


MODULES = (
    Place("guard", "Roof guard", guard, version=2, weight=5, budget=F35.MOST["cab"], asks=REAL, mounts=roofs, gives=("roof",)), Place("half", "Half a cab", half_cab, version=2, weight=2, budget=F35.MOST["cab"], asks=REAL, mounts=roofs, gives=("roof",)),
    Place("cab", "Closed cab", closed, version=3, weight=3, budget=F35.MOST["cab"], asks=(*REAL, "doors"), mounts=roofs, gives=("roof", "door")), Place("cabin", "Cab", cabin, version=2, weight=6, budget=T17.MOST["cab"], asks=(*REAL, "doors", "n"), mounts=cabin_mounts, gives=("roof", "door")),
    Place("canopy", "Canopy", canopy, version=2, weight=1, budget=T17.MOST["cab"], asks=(*REAL, "n"), mounts=canopy_mounts, gives=("roof",)), Place("stand", "Standing", standing, weight=.6, asks=(*ASKS, "look"), mounts=roofs, gives=("roof",)),
    Place("walk", "Walking behind it", tiller, weight=.6, asks=("rear", "deck"), roof=False, high=lambda v: v.deck + .72))
