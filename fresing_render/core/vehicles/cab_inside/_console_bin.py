from .. import kit
from .driver_controls import box, rod


def build(ps, doors, mat):
    ps.append(kit.plate("BIN WALL", mat, kit.rect(-.275, -.18, .275, .18, .04), kit.TOP, 0, .28, .003,
                        holes=[kit.rect(-.258, -.163, .258, .163, .025)]))
    ps.append(box("BIN LINER", "black", (0, 0, 9), (534, 346, 18), 8))
    doors["lid"] = kit.Door((-.27, 0, .285), "y", 66)
    ps.append(rod("BIN HINGE", "steel", [(-270, -152, 285), (-270, 152, 285)], 8))
    ps.append(box("BIN LID", mat, (0, 0, 295), (550, 360, 30), 14, 4, "lid"))
    ps.append(box("LID PULL", "black", (275, 0, 290), (22, 113, 28), 10, 3, "lid"))
