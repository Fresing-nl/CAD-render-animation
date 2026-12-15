"""Task 0624a: the workshops the saw-tooth / roof steel / mezzanine / marking tests share (not a test file)."""

import math

from fresing_render.core import workshop as W
from fresing_render.core import workshop_mezz as MZ


def saw(teeth=0, pitch=25.0, glazing=70.0, flip=False, steel="none"):
    ws = W.rectangle(32.0, 24.0, 7.0, "sawtooth", pitch)
    r = ws.rooms[0]
    r.teeth, r.glazing, r.saw_flip, r.steel = teeth, glazing, flip, steel
    return ws


def shop():
    ws = W.example()
    hall, shop_ = ws.room("hall"), ws.room("shop")
    hall.roof, hall.pitch, hall.steel = "sawtooth", 22.0, "trusses"
    shop_.steel = "rafters"
    ws.mezzanines.append(MZ.along_wall(ws, "shop", "back", 5.0))
    ws.markings += [{"id": "mk1", "kind": "walkway", "points": [[2, 3], [20, 3], [20, 10]], "width": 1.2},
                    {"id": "mk2", "kind": "hatch", "points": [[5, 6], [9, 6], [9, 9], [5, 9]], "line": 0.1},
                    {"id": "mk3", "kind": "zone", "points": [[12, 12], [16, 12], [16, 15], [12, 15]]},
                    {"id": "mk4", "kind": "line", "points": [[1, 20], [24, 20]], "look": "marking_white"}]
    return ws


def flat_convex(part):
    for pts, _uv, _k, _m in part.faces():
        if len(pts) < 3:
            return False
        a, b, c = pts[0], pts[1], pts[2]
        n = (((b[1] - a[1]) * (c[2] - a[2]) - (b[2] - a[2]) * (c[1] - a[1])),
             ((b[2] - a[2]) * (c[0] - a[0]) - (b[0] - a[0]) * (c[2] - a[2])),
             ((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])))
        L = math.sqrt(sum(x * x for x in n)) or 1.0
        for p in pts[3:]:
            if abs(sum(n[i] * (p[i] - a[i]) for i in range(3)) / L) > 1e-6:
                return False
    return True
