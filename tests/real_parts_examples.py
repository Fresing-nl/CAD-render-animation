"""Twelve invented sites. Local metres. No downloaded features."""
import math

import manifold3d as m


def rect(x, y, w, h):
    return [(x, y), (x+w, y), (x+w, y+h), (x, y+h)]


def ring(x, y, r, n=20):
    return [(x+r*math.cos(i*math.tau/n), y+r*math.sin(i*math.tau/n)) for i in range(n)]


def piece(role, plan, top, shape="flat", rise=0, direction=None, base=0, **tags):
    if len(plan) == 4 and isinstance(plan[0], (float, int)):
        plan = rect(*plan)
    t = {"building:part": role, "height": str(top), "roof:shape": shape, **tags}
    if rise:
        t["roof:height"] = str(rise)
    if base:
        t["min_height"] = str(base)
    if direction:
        t["roof:direction"] = direction
    return dict(rings=[plan], tags=t)


def example(use, colour, roof, wall, *pieces):
    plan = m.CrossSection.batch_boolean([m.CrossSection(p["rings"]) for p in pieces], m.OpType.Add)
    tags = {"building": use, "building:colour": colour, "building:material": wall, "roof:colour": roof,
            "height": str(max(float(p["tags"]["height"]) for p in pieces))}
    outline = dict(id="site", tags=tags, rings=[r.tolist() for r in plan.to_polygons()])
    return outline, [dict(p, id=f"way/{i+1}") for i, p in enumerate(pieces)]


def sites():
    yield "Village church", example("church", "#a0573e", "#42546a", "brick",
        piece("nave", (0, 0, 23, 10), 13, "gabled", 5),
        piece("tower", (-5, 2, 6, 6), 26, "spire", 12),
        piece("choir", [(23, 1), (27, 1), (30, 4), (30, 6), (27, 9), (23, 9)], 10, "hipped", 3, "S"),
        piece("porch", (5, -3, 4, 3), 5, "gabled", 2, "E"))
    yield "Cathedral", example("cathedral", "#d1b994", "#405368", "stone",
        piece("nave", (0, 0, 43, 13), 27, "gabled", 8),
        *(piece("aisle", (0, y, 43, 6), 13, "skillion", 4, d) for y, d in [(-6, "S"), (13, "N")]),
        *(piece("tower", (-6, y, 9, 9), 49, "spire", 21) for y in (-6, 10)),
        piece("wing", (28, -12, 9, 37), 25, "gabled", 7),
        piece("choir", ring(44, 6.5, 8, 12), 21, "pyramidal", 6))
    yield "Mosque", example("mosque", "#eee1bc", "#337878", "stone",
        piece("wing", (-14, -12, 28, 24), 10),
        piece("dome", ring(0, 0, 10, 32), 23, "dome", 10, base=10),
        *(piece("tower", ring(x, -10, 1.8, 12), 32, "cone", 7) for x in (-16, 16)),
        *(piece("dome", ring(x, -14, 2.4), 8, "dome", 2.2) for x in (-10, -5, 0, 5, 10)))
    yield "Castle", example("castle", "#b8ab96", "#3e505e", "stone",
        *(piece("tower", ring(x, y, 4.2), 22, "cone", 8) for x in (0, 24) for y in (0, 18)),
        *(piece("wing", (0, y, 24, 4), 9) for y in (0, 14)),
        *(piece("wing", (x, 0, 4, 18), 9) for x in (0, 20)),
        piece("tower", (6, 9, 12, 10), 24, "hipped", 6))
    yield "Station", example("train_station", "#cc9b73", "#52707a", "brick",
        piece("wing", (0, 0, 40, 8), 11, "hipped", 3),
        piece("wing", (14, -3, 12, 11), 16, "half-hipped", 5, "E"),
        *(piece("wing", (x, 8, 18, 30), 13, "round", 5) for x in (2, 20)))
    yield "Town hall", example("townhall", "#ceb489", "#475362", "stone",
        piece("wing", (0, 0, 34, 11), 15, "mansard", 5),
        piece("tower", (14, -2, 6, 6), 27, "onion", 7),
        *(piece("wing", (x, -1, 7, 15), 17, "hipped", 5) for x in (0, 27)))
    yield "Tower block", example("apartments", "#dfc8a9", "#596466", "concrete",
        piece("wing", (0, 0, 31, 15), 8),
        piece("wing", (5, 2, 21, 12), 43, base=8),
        piece("stair_tower", (13, -2, 5, 5), 46, **{"building:colour": "#954634"}))
    yield "Stadium", example("stadium", "#b7b9b8", "#406272", "concrete",
        *(piece("wing", (0, y, 75, 12), 19, "skillion", 7, d) for y, d in [(0, "S"), (48, "N")]),
        *(piece("wing", (x, 12, 12, 36), 13, "skillion", 4, d) for x, d in [(0, "W"), (63, "E")]))
    yield "Weaving mill", example("industrial", "#985b44", "#596571", "brick",
        piece("wing", (0, 0, 36, 20), 11, "sawtooth", 4, "E"),
        piece("chimney", ring(33, 22, 1.8, 16), 27), piece("wing", (0, -6, 16, 6), 7))
    yield "Market hall", example("commercial", "#cc8c5a", "#445956", "brick",
        piece("wing", (0, 0, 26, 12), 13, "gambrel", 6),
        piece("wing", (0, -5, 26, 5), 6, "skillion", 2, "S"),
        piece("wing", (26, 0, 7, 12), 10, "saltbox", 4, "N"))
    yield "Library", example("school", "#d7cdb5", "#9d4634", "plaster",
        piece("wing", [(0, 0), (26, 2), (25, 12), (0, 9)], 12, "hipped", 4, "S"),
        piece("tower", ring(0, 4, 5, 8), 17, "pyramidal", 6),
        piece("wing", (16, 11, 9, 13), 10, "gabled", 3))
    yield "Canal warehouse", example("warehouse", "#9c5844", "#484e54", "brick",
        *(piece("wing", (x, 0, 8, 23), h, "gabled", 4) for x, h in [(0, 14), (8, 17), (16, 14)]),
        piece("stair_tower", (24, 4, 4, 6), 16, "half-hipped", 3))
