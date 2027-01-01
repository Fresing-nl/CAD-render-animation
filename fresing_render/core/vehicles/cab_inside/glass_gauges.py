from ._gauges import gauges
from .driver_controls import box, legend


def face(ps, lit, v):
    ps.append(box("WIDE DISPLAY", "gloss", (-5, 0, 0), (8, 360, 140), 4))
    if v.power == "on":
        for y, z, text, size in ((0, 9, "80", 56), (0, -33, "km/h", 12), (120, 26, "12", 19),
                                 (120, -5, "DRIVE", 10), (-111, 21, "14:36", 16), (-111, -17, "AIR  9.2", 10)):
            lit.append(legend("READOUT", (-10, y, z), text, size))
        for i in range(42):
            ps.append(box("LOAD BAR", "sign_green" if i < 29 else "grey", (-10, 164-8*i, 56), (2, 6, 9)))


MODULE = gauges("glass_gauges", "Wide digital", face, 54)
