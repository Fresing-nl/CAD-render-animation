from ._gauges import dial, gauges
from .driver_controls import box


def face(ps, lit, v):
    for s in (-1, 1):
        dial(ps, s*84, 0, 130, "SPEED" if s > 0 else "REVS", v.finish, v.power == "on")
        for i in (-1, 1):
            ps.append(box("POD RETURN", "black", (-24, s*84+i*75, 0), (54, 9, 138), 4, 2))


MODULE = gauges("pods_gauges", "Recessed twin pods", face, 65)
