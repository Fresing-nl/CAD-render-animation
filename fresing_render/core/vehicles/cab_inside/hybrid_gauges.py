from ._gauges import dial, gauges
from .driver_controls import box, legend


def face(ps, lit, v):
    for s in (-1, 1):
        dial(ps, s*133, 0, 115, "SPEED" if s > 0 else "REVS", v.finish, v.power == "on")
    ps.append(box("INFORMATION DISPLAY", "gloss", (-5, 0, 0), (8, 150, 95), 3))
    if v.power == "on":
        lit.extend([legend("ROAD SPEED", (-10, 0, 13), "80", 39), legend("DRIVE", (-10, 0, -24), "km/h   D12", 10)])


MODULE = gauges("hybrid_gauges", "Hybrid display", face)
