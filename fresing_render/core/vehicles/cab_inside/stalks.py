"""Switches fixed to the stationary shroud, with handed indicator and wiper detents."""
from ..kit import Door, Model
from .driver_controls import box, families, legend, mm, rod, tilt


def make(v, style):
    ps, doors = [], {}
    at = tilt(v.lean)[:, 0]*14
    for s, node, text, stop in ((1, "indicator", "L  R", 12), (-1, "wiper", "I II", 10)):
        # Pivot axis parallel to x. The grip angles back towards the fingers.
        def point(y):
            return at + [-.09*(y-45), s*y, 0]

        doors[node] = Door(tuple(mm(point(43))), "x", s*stop)
        ps.append(rod("SWITCH SOCKET", "dark", [point(32), point(53)], 20, 16))
        ps.append(rod(node.upper()+" ARM", "black", [point(43), point(129)], [12, 9], 12, node))
        ps.append(rod(node.upper()+" HANDLE", "interior", [point(y) for y in (112, 122, 185, 192)], [10, 16, 16, 12], 18, node))
        ps.append(rod("END CAP", v.finish, [point(185), point(193)], 14, 16, node))
        collar = node+"_collar"
        doors[collar] = Door(tuple(mm(point(157))), "y", 48*s, node)
        for k in range(7):
            ps.append(rod("STALK KNURL", "bezel", [at+[-10, s*y, 0] for y in (148+k*3, 150+k*3)], 17, 16, collar))
        ps.append(box("STALK INDEX", "plate_white", point(158)+[-17, 0, 0], (1, 14, 2), node=collar))
        ps.append(legend("STALK MARKS", point(133)+[-16.4, 0, 0], text, 6, node=node))
        if style != "work":
            ps.append(rod("STALK RING", "chrome" if style == "show" else "rim", [point(171), point(175)], 16.5, 16, node))
            tip = node+"_tip"
            doors[tip] = Door(tuple(mm(point(192))), "slide", (0, -.003*s, 0), node)
            ps.append(rod("STALK PUSH BUTTON", "black", [point(192), point(199)], 9, 16, tip))
    return Model(ps, doors=doors)


MODULES = tuple(families("stalks", make, ("lean",)))
