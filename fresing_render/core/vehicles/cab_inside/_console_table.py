from ..kit import Door
from .driver_controls import box, rod


def build(ps, doors, mat):
    ps.append(box("DINETTE FOOT", "black", (0, 0, 14), (320, 220, 28), 12, 3))
    ps.append(rod("TABLE POST", "steel", [(0, 0, 25), (0, 0, 598)], 43, 32))
    ps.append(rod("RELEASE COLLAR", "black", [(0, 0, 560), (0, 0, 610)], 58, 32))
    doors["top"] = Door((0, 0, .61), "slide", (0, 0, .09))
    ps.append(box("REMOVABLE TOP", mat, (0, 0, 625), (405, 445, 30), 14, 4, "top"))
    ps.append(box("TABLE EDGE", "black", (0, 0, 614), (408, 448, 9), 4, 3, "top"))
