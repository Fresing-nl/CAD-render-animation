"""What the drawn passenger cars really measure, beside real ones (task 0905d1; ``tasks/0905/REF-looks.md`` says where each number comes from).

    ~/venv/bin/python tests/coach_measure.py            the tables for the picture page"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import train_measure as T  # noqa: E402

SAME = [("Wheels, back to back", 1360, "S", 2), ("Wheel rim, width", 135, "S", 6)]
LAMPS = [("Head lamps apart", (1000, 9999), "S", 0), ("Head lamps above the rail", (1500, 2000), "S", 0), ("Top lamp above the low ones", (600, 9999), "S", 0), ("Coupler middle above the rail", 1025, "S", 10)]
DOOR = [("Door, free width", 1300, "O", 40), ("Door, height", (1900, 2100), "P", 0), ("Door button above the floor", (800, 1200), "S", 0)]
# design: what, the real size in mm, where it is from: O = published, S = standard, P = photo or drawing (± 50), how far ours may be from it
CARS = {
    "rail_regional_end": [("Length", 21680, "O", 5), ("Width", 2880, "O", 20), ("Height over the roof units", 4300, "O", 60), ("Floor at the doors", 760, "O", 10), ("Axles in a bogie apart", 2300, "O", 2), ("Wheel", 850, "O", 2),
                          *SAME, *LAMPS, *DOOR, ("Window, lower edge above the floor", (650, 900), "P", 0)],
    "rail_double_mid": [("Length", 27000, "O", 50), ("Width", 3020, "O", 20), ("Height", 4670, "O", 20), ("Axles in a bogie apart", 2500, "O", 2), ("Wheel", 920, "O", 2), *SAME, *DOOR],
    "rail_fast_end": [("Length", 25835, "O", 5), ("Width", 2950, "O", 20), ("Height", 3890, "O", 60), ("Bogie middles apart", 17375, "O", 2), ("Axles in a bogie apart", 2500, "O", 2), ("Wheel", 920, "O", 2), *SAME, *LAMPS],
    "rail_coach": [("Length", 26400, "O", 5), ("Width", 2825, "O", 20), ("Height", 4050, "O", 20), ("Bogie middles apart", 19000, "O", 2), ("Axles in a bogie apart", 2500, "O", 2), ("Wheel", 920, "O", 2), *SAME, ("Windows on a side", (11, 14), "O", 0),
                   ("Window, lower edge above the floor", (650, 900), "P", 0)],
}


def sizes(design) -> dict:
    """{what: millimetres} for ``CARS``: what a car has of it."""
    lay, ps = T.loco(design)
    names = {q.name for _p, m in ps for q in m.parts}
    b = lambda *n, **k: T.box(ps, *n, **k)                                                                  # noqa: E731
    span = lambda q, i: float((q[1][i] - q[0][i]) * 1000)                                                    # noqa: E731
    left = (.3, 3)
    ax = sorted({round(float(q.x), 3) for q in lay.axle_list()})
    wheel = b("WHEEL TREAD", y=(0, 2), x=(ax[-1] - .7, ax[-1] + .7))
    body = b("BODY SIDE", whole=True)
    top = max(b("ROOF SKIN")[1][2], b("ROOF UNIT", whole=True)[1][2] if "ROOF UNIT" in names else 0)
    pane = b("WINDOW GLASS", y=left)
    out = {"Length": lay.length * 1000, "Width": span(body, 1), "Height": b("ROOF SKIN")[1][2] * 1000, "Height over the roof units": top * 1000, "Axles in a bogie apart": (ax[-1] - ax[-2]) * 1000,
           "Wheel": T.tyre(ps, wheel), "Wheels, back to back": wheel[0][1] * 2000, "Wheel rim, width": span(wheel, 1)}
    if len(ax) == 4:
        out["Bogie middles apart"] = (ax[3] + ax[2] - ax[0] - ax[1]) * 500
    if design != "rail_double_mid":
        out["Window, lower edge above the floor"] = (pane[0][2] - (lay.pieces()[0].v.entry or lay.pieces()[0].v.floor)) * 1000
        out["Windows on a side"] = sum(q.name == "WINDOW GLASS" and q.V[:, 1].mean() > 0 for _p, m in ps for q in m.parts)
    if "CAR DOOR" in names:
        from fresing_render.core.vehicles.trains import body_car as C
        v = lay.pieces()[0].v
        x, h = C.Plan(v).doors[0]
        d = b("CAR DOOR", y=left, x=(lay.body_x + x - h - .05, lay.body_x + x + h + .05))
        out["Door, free width"], out["Door, height"] = span(d, 0), span(d, 2)
        step = v.entry if getattr(v, "entry", None) else v.floor
        out["Floor at the doors"] = step * 1000
        k = b("DOOR BUTTON", y=left)
        out["Door button above the floor"] = ((k[0][2] + k[1][2]) / 2 - step) * 1000
    if "HEAD LAMP COVER" in names:
        lamps = [q for _p, m in ps for q in m.lamps if q.function.endswith("white") or "white" in q.name or q.name.startswith(("head", "top"))]
        low, high = [q for q in lamps if q.name.startswith("head")], [q for q in lamps if q.name.startswith("top")]
        out["Head lamps apart"] = abs(low[0].at[1] - low[1].at[1]) * 1000
        out["Head lamps above the rail"], out["Top lamp above the low ones"] = low[0].at[2] * 1000, (high[0].at[2] - low[0].at[2]) * 1000
    if "COUPLER RING" in names:
        q = b("COUPLER RING")
        out["Coupler middle above the rail"] = float(q[0][2] + q[1][2]) * 500
    return out


def table(design):
    return T.table(sizes(design), CARS[design])


if __name__ == "__main__":
    for d in sys.argv[1:] or CARS:
        print(d)
        for n, real, ours, off, src, good in table(d):
            print(f"  {n:40s} {real if isinstance(real, int) else ' - '.join(map(str, real)):>12} {ours:7,d} {off:+5d}  {src}{'' if good else '  !!'}")
