"""What the drawn metro cars and trams really measure, beside real ones (task 0905d2; ``tasks/0905/REF-looks.md`` says where each number comes from).

    ~/venv/bin/python tests/city_measure.py            the tables for the picture page"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy  # noqa: E402,F401  (first: the package needs its mathutils)
import train_measure as T  # noqa: E402

SAME = [("Wheels, back to back", 1360, "S", 2), ("Wheel rim, width", 135, "S", 6)]
DOOR = [("Door, free width", 1300, "O", 40), ("Door, height", (1850, 2120), "P", 0), ("Door button above the floor", (800, 1200), "S", 0)]
STREET = [("Lower edge above the rail", (150, 380), "P", 0), ("Head lamps above the street", (500, 1200), "S", 0), ("Indicators above the street", (350, 1500), "S", 0)]
# design: what, the real size in mm, where it is from: O = published, S = standard, P = photo or drawing (± 50), how far ours may be from it
CARS = {
    "rail_metro_end": [("Length", 20296, "O", 5), ("Width", 3005, "O", 20), ("Height", 3770, "O", 20), ("Floor at the doors", 1100, "O", 10), ("Wheel", 840, "O", 4), ("Doors on a side", 4, "O", 0), *SAME, *DOOR],
    "rail_metro_mid": [("Length", 18890, "O", 5), ("Width", 3005, "O", 20), ("Height", 3770, "O", 20), ("Wheel", 840, "O", 4), ("Doors on a side", 4, "O", 0), ("Windows on a side", (4, 7), "P", 0), *SAME],
    "rail_metro_tube": [("Length", 16660, "O", 80), ("Width", 2680, "O", 10), ("Height", 2883, "O", 10), ("Axles in a bogie apart", 2050, "O", 2), ("Wheel", 740, "O", 4), *SAME, ("Door, height", (1850, 2120), "P", 0)],
    "rail_tram_mid": [("Width", (2300, 2650), "O", 0), ("Height", (3510, 3600), "O", 0), ("Floor at the doors", (290, 360), "O", 0), *DOOR, STREET[0]],
    "rail_tram_end": [("Width", (2300, 2650), "O", 0), ("Height", (3510, 3600), "O", 0), ("Axles in a bogie apart", (1800, 1900), "O", 0), ("Wheel", (600, 660), "O", 0), *SAME, *STREET],
    "rail_tram_old": [("Length", (14000, 15400), "O", 0), ("Width", (2540, 2740), "O", 0), ("Axles in a bogie apart", (1800, 1900), "O", 0), ("Wheel", (600, 660), "O", 0), *SAME, *STREET[1:]],
}


def sizes(design) -> dict:
    """{what: millimetres} for ``CARS``: what a car has of it."""
    lay, ps = T.loco(design)
    names = {q.name for _p, m in ps for q in m.parts}
    b = lambda *n, **k: T.box(ps, *n, **k)                                                                  # noqa: E731
    span = lambda q, i: float((q[1][i] - q[0][i]) * 1000)                                                    # noqa: E731
    left = (.3, 3)
    body = b("BODY SIDE", whole=True)
    v = next(p.v for p in lay.pieces() if p.module.role == "body")
    out = {"Length": lay.length * 1000, "Width": span(body, 1), "Height": max([body[1][2], *(b(n)[1][2] for n in ("ROOF SKIN", "ROOF EDGE TRIM") if n in names)]) * 1000, "Lower edge above the rail": body[0][2] * 1000,
           "Windows on a side": sum(q.name == "WINDOW GLASS" and q.V[:, 1].mean() > 0 for _p, m in ps for q in m.parts)}
    ax = sorted({round(float(q.x), 3) for q in lay.axle_list()})
    if ax and "WHEEL TREAD" in names:
        wheel = b("WHEEL TREAD", y=(0, 2), x=(ax[-1] - .7, ax[-1] + .7))
        out |= {"Axles in a bogie apart": (ax[-1] - ax[-2]) * 1000, "Wheel": T.tyre(ps, wheel), "Wheels, back to back": wheel[0][1] * 2000, "Wheel rim, width": span(wheel, 1)}
    if len(ax) == 4:
        out["Bogie middles apart"] = (ax[3] + ax[2] - ax[0] - ax[1]) * 500
    if "CAR DOOR" in names:
        from fresing_render.core.vehicles.trains import body_car, body_tram
        at = (body_tram if "tram" in design else body_car).places(v)
        x, h = at[0], v.door_wide / 2
        d = b("CAR DOOR", y=left, x=(lay.body_x + x - h - .05, lay.body_x + x + h + .05))
        step = v.entry or v.floor
        k = b("DOOR BUTTON", y=left)
        out |= {"Doors on a side": len(at), "Door, free width": span(d, 0), "Door, height": span(d, 2), "Floor at the doors": step * 1000, "Door button above the floor": ((k[0][2] + k[1][2]) / 2 - step) * 1000}
    lamps = [q for _p, m in ps for q in m.lamps]
    low, turn = [q.at[2] for q in lamps if q.name.startswith(("head", "top"))], [q.at[2] for q in lamps if q.kind == "indicator"]
    if low and turn:
        out["Head lamps above the street"], out["Indicators above the street"] = min(low) * 1000, max(turn) * 1000
    return out


def table(design):
    return T.table(sizes(design), CARS[design])


if __name__ == "__main__":
    for d in sys.argv[1:] or CARS:
        print(d)
        for n, real, ours, off, src, good in table(d):
            print(f"  {n:40s} {real if isinstance(real, int) else ' - '.join(map(str, real)):>12} {ours:7,d} {off:+5d}  {src}{'' if good else '  !!'}")
