"""The examples of task 0895a: a truck and trailer for eight cars, a car park with 40 bays, a garage, a ship's deck for 200 cars. All
invented, sizes usual for their kind. Used by the tests and by ``tasks/0895/make_drawings.py``."""

from __future__ import annotations

import math

from fresing_render.core import park_slots as P

rad = math.radians


def transporter() -> P.Site:
    """A truck with a trailer in the truck's own frame: x ahead, front axle at 0. Upper decks at 2.50 m and 2.45 m; the trailer's upper deck
    comes down at its rear to be driven on. Two ramps at the trailer's rear."""
    low, up, tlow, tup = 0.75, 2.50, 0.60, 2.45
    back, t0, t1 = -9.3, -10.1, -19.6
    down = math.asin((tup - tlow - 0.05) / (t0 - t1))
    decks = (P.Deck("trailer's upper deck", {"road": P.At(), "down": P.At(tilt=down)}, (t0, 0, tup), 0.0, seconds=15, weight=5000),
             P.Deck("ramps", {"road": P.At(ahead=3.6), "out": P.At()}, (t1, 0, tlow), 0.0, "road", seconds=6))
    out, down_, up_ = {"ramps": "out"}, {"trailer's upper deck": "down"}, {"trailer's upper deck": "road"}
    w = 2.3
    lanes = (
        P.Lane("ramps", [(t1 - 3.6, 0, 0), (t1, 0, tlow)], w, needs=out),
        P.Lane("trailer below", [(t1, 0, tlow), (t0, 0, tlow)], w, needs=up_),
        P.Lane("truck below", [(t0, 0, tlow), (back, 0, low), (-0.7, 0, low)], w),
        P.Lane("trailer above", [(t1, 0, tup), (t0, 0, tup)], w, on="trailer's upper deck", needs=down_),
        P.Lane("truck above", [(t0, 0, tup), (back, 0, up), (1.4, 0, up)], w),
    )

    def slot(i, x, z, n, lane, h, **k):
        return P.Slot(i, (x, 0, z), 0.0, n, 2.0, h, 2400, lane=lane, **k)
    slots = (
        slot("1 above the cab", -1.15, up, 5.0, "truck above", 1.50), slot("2 above", -6.45, up, 5.0, "truck above", 1.50),
        slot("3 above", -12.45, tup, 4.5, "trailer above", 1.55, on="trailer's upper deck"),
        slot("4 above", -17.0, tup, 4.5, "trailer above", 1.55, on="trailer's upper deck"),
        slot("5 below", -2.85, low, 4.25, "truck below", 1.62), slot("6 below", -7.15, low, 4.25, "truck below", 1.62),
        slot("7 below", -12.55, tlow, 4.85, "trailer below", 1.70), slot("8 below", -17.25, tlow, 4.5, "trailer below", 1.70),
    )

    def plate(i, a, b, z, on=""):
        return P.Block(i, ((a, -1.15), (b, -1.15), (b, 1.15), (a, 1.15)), z - 0.08, z, on)
    posts = [P.post(f"post {k + 1}{s}", x, y, 0.12, 2.6, 0.5) for k, x in enumerate((-0.5, -9.2, -10.2, -19.3)) for s, y in (("L", 1.24), ("R", -1.24))]
    blocks = (P.Block("cab", ((-0.6, -1.25), (1.4, -1.25), (1.4, 1.25), (-0.6, 1.25)), 0.3, 2.38), plate("truck's lower deck", back, -0.7, low),
              plate("truck's upper deck", back, 1.4, up), plate("trailer's lower deck", t1, t0, tlow),
              plate("trailer's upper deck plate", t1, t0, tup, "trailer's upper deck"), *posts)
    return P.Site("truck and trailer", slots, lanes, decks, blocks, weight=16000)


def eight_cars(x=-32.0) -> list:
    """Three small cars, three cars, two high ones, in two rows behind the trailer."""
    small, car = "Small car", "Car"
    kinds = (("Red", small, 1.47), ("Blue", car, 1.50), ("White", small, 1.66), ("Green", small, 1.47), ("Yellow", small, 1.47),
             ("Black", car, 1.50), ("Silver", car, 1.66), ("Orange", small, 1.47))
    return [P.vehicle(f"{c} car", "car", k, at=(x - 7.0 * (i // 2), -3.0 + 6.0 * (i % 2), 0.0), height=h) for i, (c, k, h) in enumerate(kinds)]


def truck_yard() -> P.Site:
    return P.join(P.yard(90, 24, -30, 0), transporter())


def car_park() -> P.Site:
    """40 bays along one one-way lane: 20 at 90°, 14 at 60°, 6 along a kerb."""
    lane = P.Lane("lane", [(-255, 0, 0), (35, 0, 0), (35, 19, 0), (-3, 19, 0), (-3, 38, 0), (60, 38, 0)], 6.0, open=True)
    pi, k = math.pi, {"lane": "lane"}
    slots = (*P.bays("A", (3, 3), 0, 10, rad(90), side="left", **k), *P.bays("B", (3, -3), 0, 10, rad(90), side="right", **k),
             *P.bays("C", (29, 16.6), pi, 7, rad(60), side="left", **k), *P.bays("D", (29, 21.4), pi, 7, rad(60), side="right", **k),
             *P.bays("K", (1.8, 35.4), 0, 6, 0, 6.2, 2.1, side="right", **k))
    ground = P.Floor("ground", ((-260, -4), (-1, -4), (-1, -9), (42, -9), (42, 48), (-9, 48), (-9, 4), (-260, 4)))
    posts = [P.post(f"lamp {n + 1}", x, y, 0.25, 6.0) for n, (x, y) in enumerate(((1.6, 8.0), (31.0, 8.0), (1.0, 26.0), (31.6, 27.5)))]
    return P.Site("car park", slots, (lane,), (), (*posts, *P.kerb("island", [(39.5, 2), (39.5, 36)])), (ground, ))


def forty_cars() -> list:
    kinds = ("Car", "Small car", "Small car", "Car", "Small car")
    return [P.vehicle(f"Car {k + 1}", "car", kinds[k % 5], at=(-6.0 - 6.2 * k, 0.0, 0.0)) for k in range(40)]


def garage() -> P.Site:
    """A garage 2.8 m wide with a door of 2.6 m, off a yard 9 m deep."""
    wall = (*P.wall("wall left", [(-15, 0), (-1.4, 0)]), *P.wall("wall right", [(1.4, 0), (15, 0)]),
            *P.wall("garage", [(-1.5, 0), (-1.5, 6.6), (1.5, 6.6), (1.5, 0)]), *P.wall("fence", [(-15, -9.1), (15, -9.1)]))
    floors = (P.Floor("yard", ((-15, -9), (15, -9), (15, 0), (-15, 0))), P.Floor("garage", ((-1.4, 0), (1.4, 0), (1.4, 6.5), (-1.4, 6.5))))
    return P.Site("garage", (P.Slot("garage", (0, 3.4, 0), math.pi / 2, 6.1, 2.5, 2.7),), (), (), wall, floors)


def ship() -> P.Site:
    """A deck for 200 cars in eight lanes, over a stern ramp from the quay, where the cars wait in five rows."""
    n, z = 8, 1.6
    ys = [(k - (n - 1) / 2) * 2.45 for k in range(n)]
    ramp = P.Lane("stern ramp", [(-22, 0, 0), (0, 0, z)], 5.0)
    lanes = [P.Lane(f"lane {k + 1}", [(0, 0, z), (4, 0, z), (26, y, z), (137, y, z)], 2.3, 2.2) for k, y in enumerate(ys)]
    rows = [P.Lane(f"row {k + 1}", [(-260, (k - 2) * 3.2, 0), (-46, (k - 2) * 3.2, 0), (-28, 0, 0), (-22.05, 0, 0)], 3.0, open=True) for k in range(5)]
    slots = [q for ln in lanes for q in P.in_lane(ln, [4.1] * 25, 0.3, end=0.6, width=2.0)]
    side = [*P.wall("ship's side left", [(0, 11), (140, 11)], 0.3, 4), *P.wall("ship's side right", [(0, -11), (140, -11)], 0.3, 4),
            *P.wall("bow", [(139, -11), (139, 11)], 0.3, 4)]
    side = [P.Block(b.id, b.outline, b.z0 + z, b.z1 + z) for b in side]
    quay = P.Floor("quay", ((-265, -12), (-21, -12), (-21, 12), (-265, 12)))
    return P.Site("ship's deck", slots, (ramp, *lanes, *rows), (), side, (quay,))


def two_hundred() -> list:
    return [P.vehicle(f"Car {k + 1}", "car", "Small car", at=(-50.0 - 4.9 * (k // 5), (k % 5 - 2) * 3.2, 0.0)) for k in range(200)]
