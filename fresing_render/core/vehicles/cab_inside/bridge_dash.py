from ._fascia import dashboard
from .driver_controls import box


def build(v, m):
    y = -1000*v.driver_y
    m.parts[:] = [p for p in m.parts if not p.name.startswith(("GLOVE BOX", "CATCH HANDLE", "LID HINGE"))]
    for k in ("glove_lid", "catch"):
        m.doors.pop(k)
    m.parts.extend([box("BRIDGE BEAM", v.finish, (27, 0, -184), (40, min(2120, v.wide*1000-32), 38), 8, 2),
                    box("OPEN SHELF", "black", (-17, y, -92), (156, 420, 14), 6),
                    box("SHELF RAIL", v.finish, (-92, y, -73), (10, 420, 33), 4),
                    box("SHELF MAT", "rubber", (-16, y, -84), (136, 394, 3), 1)])
    for s in (-1, 1):
        m.parts.append(box("SHELF END", v.finish, (-16, y+s*204, -69), (150, 12, 38), 5))


MODULE = dashboard("bridge_dash", "Low bridge with shelf", build, "ash")
