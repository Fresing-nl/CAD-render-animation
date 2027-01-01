from .. import kit
from .driver_controls import box


def build(ps, doors, mat):
    ps.append(kit.plate("TRAY RIM", mat, kit.rect(-.205, -.215, .205, .215, .035), kit.TOP, 0, .06, .003,
                        holes=[kit.rect(-.192, -.202, .192, .202, .024)]))
    ps.append(box("TRAY MAT", "rubber", (0, 0, 7), (390, 410, 14), 6, 2))
    for i in range(-10, 11):
        ps.append(box("NON SLIP RIB", "black", (i*17, 0, 15), (6, 365, 3), 1))
