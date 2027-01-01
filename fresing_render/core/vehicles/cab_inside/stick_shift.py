from ..cab_room import loft
from ..kit import Door
from ._shift import selector
from .driver_controls import box, mm, rod


def draw(ps, doors, v):
    high = v._got.get("stick_height", 490)
    # Heel of the shaft is on the other side of the parking brake.
    ps.append(box("GAITER FOOT", "black", (84, 0, 8), (200, 170, 16), 6, 2))
    rings = []
    for i in range(12):
        w = 72-4*i+6*(i%2)
        rings.append(mm([(69+x, y, 14+9*i) for x, y in ((-w, -w), (w, -w), (w, w), (-w, w))]))
    ps.append(loft("GEAR GAITER", "rubber", rings))
    doors["selector"] = Door((.069, 0, .09), "y", 9)
    ps.append(rod("SHIFT ROD", "steel", [(69, 0, 85), (69, 0, high-106), (41, 0, high-45), (41, 0, high)], 12, 18, "selector"))
    ps.append(rod("SELECTOR GRIP", v.material, [(41, 0, high+k) for k in (-54, -23, 14, 30)],
                  [17, 30, 35, 24], 24, "selector"))
    for y in (-14, 0, 14):
        ps.append(rod("GATE MARK", "plate_white", [(29, y, high+30), (53, y, high+30)], 1.3, 6, "selector"))
    ps.append(rod("GATE BAR", "plate_white", [(41, -14, high+30), (41, 14, high+30)], 1.3, 6, "selector"))


MODULE = selector("stick_shift", "Floor stick", draw)
