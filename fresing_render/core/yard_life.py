"""1015e. Work yards and quays. Picture dimensions in metres, never operational clearances."""
from __future__ import annotations

import math
import random

from .garden_life import _Plot, _angle, _at, _box, _contains, _edges, _line, _points, _union

# 1015p picture ranges per hectare (outside land, including traffic space).
# A 40 ft position can take two 20 ft boxes. Wall stock uses its own quota.
WORK = {
    "containers": (12, ("container", 170, 300), ("container", 0, 0), ("chassis", 4, 12)),
    "bulk": (8, ("hopper", 1, 2), ("conveyor", 1, 1), ("bulk_heap", 3, 7)),
    "timber": (8, ("timber_bundle", 25, 55), ("log_cradle", 6, 15), ("dunnage", 5, 12)),
    "steel": (5, ("beam_rack", 12, 24), ("steel_coil", 12, 35), ("plate_rack", 8, 20)),
    "fish": (4, ("fish_boxes", 15, 40), ("crab_pots", 5, 16), ("fishing_net", 4, 10)),
    "offshore base": (8, ("reel", 5, 12), ("pipe_bundle", 6, 16), ("lifting_basket", 10, 25)),
    "shipyard": (8, ("plate_rack", 8, 16), ("scaffold", 4, 12), ("gas_rack", 3, 8)),
    "scrap": (8, ("waste_skip", 4, 10), ("handler", 1, 3), ("scrap_heap", 5, 10)),
    "builders' merchant": (5, ("pallet_stack", 60, 150), ("concrete_pipes", 5, 12), ("big_bags", 12, 32)),
    "transport firm": (30, ("trailer", 24, 45), ("tractor", 6, 16), ("pallet_stack", 3, 8)),
    "factory": (5, ("pallet_stack", 15, 45), ("return_rack", 3, 9), ("waste_skip", 2, 6)),
    "workshop": (5, ("pallet_stack", 6, 18), ("beam_rack", 3, 8), ("waste_skip", 2, 5)),
    "farm yard": (8, ("bales", 6, 18), ("feed_bin", 1, 4), ("wrapped_stack", 3, 10)),
    "quay": (8, ("mooring_rope", 8, 18), ("lifting_basket", 5, 16), ("fishing_net", 4, 10)),
}
SIZE = {
    "container": (6.058, 2.438, 2.591), "chassis": (12.2, 2.5, 1.3),
    "log_cradle": (5, 2.5, 1.8), "handler": (5, 2.5, 3.2), "trailer": (2.55, 13.6, 4),
    "tractor": (2.5, 6, 3.6), "scaffold": (3, 1.2, 1.3), "return_rack": (1.5, 1, 1.6),
    "feed_bin": (2.8, 2.8, 6), "bales": (2.5, 1.3, 1.3), "wrapped_stack": (2.4, 1.2, 1.2),
    "conveyor": (8, 1.8, 3), "pallet_stack": (1.2, .8, 1.15),
    "gas_rack": (1.1, .5, 1.8), "bulk_heap": (7, 3.8, 2.5),
    "big_bags": (2.1, 2.1, 1.2), "hopper": (3.4, 3.4, 5), "timber_bundle": (5, 1.3, 1.2),
    "dunnage": (2.4, .9, .8), "beam_rack": (6, 1.8, 2), "steel_coil": (1.6, 1.4, 1.6),
    "plate_rack": (4, 2, 1.5), "fish_boxes": (1.2, .8, 1.1), "crab_pots": (1.3, 1, 1),
    "fishing_net": (2, 1.5, 1), "reel": (3.4, 2.3, 3.4), "pipe_bundle": (6, 1.5, 1.3),
    "lifting_basket": (2.4, 1.4, 1.4),
    "waste_skip": (3.6, 1.9, 1.6), "scrap_heap": (4, 2.7, 1.8), "concrete_pipes": (2.4, 2.3, 1.5),
    "cloth": (.6, .5, .07), "mooring_rope": (1.4, 1.4, .6), "broken_pallet": (1.2, .8, .15),
}

# 1015d has no vehicles or farm stock. Prefer an equivalent load or implement to a spelling match.
SUBSTITUTES = {
    "chassis": "grillage", "timber_bundle": "dunnage", "log_cradle": "pipe_rack",
    "scrap_heap": "chain_heap", "handler": "grab", "trailer": "container", "tractor": "container",
    "return_rack": "lifting_basket", "bales": "big_bags", "wrapped_stack": "big_bags", "feed_bin": "silo",
    "broken_pallet": "pallet_stack",
}
CHOICES = {"broken_pallet": {"state": "broken", "count": 1}, "bulk_heap": {"walls": "bay"},
           "bales": {"count": 1}, "wrapped_stack": {"count": 1}}


def yard(outline, *, work="containers", number=0, amount=1, blocked=(), swept=(), rails=(),
         edits=None, available=None, gate=None, map_origin=(0, 0)):
    """Lay out storage parallel to the longest boundary. Supplied strips include clearance."""
    ring = _points(outline)
    plot = _Plot(ring, number, blocked, (), edits, available, SUBSTITUTES, CHOICES, map_origin)
    for kind, ways in (("rail", rails), ("swept", swept)):
        for path, width in ways:
            plot.reserve(kind, _line(_points(path), width))
    if plot.free.is_empty():
        plot.out["notes"].append("No working space")
        return plot.out
    rng = random.Random(plot.seed)
    aisle, stock, secondary, fence = WORK[work]
    turn = _angle(*max(_edges(ring), key=lambda e: math.dist(*e)))
    x0, y0, x1, y1 = plot.land.rotate(-turn).bounds()
    wide, deep = x1-x0, y1-y0
    occupancy = rng.random()
    hectares = plot.land.area()/10000
    scale = max(0., min(1.5, amount))*hectares
    limit = min(plot.free.area(), plot.land.area()*(.35+.15*occupancy))

    def quota(row):
        return int((row[1]+(row[2]-row[1])*occupancy)*scale + rng.random())

    def at(x, y):
        return _at((0, 0), turn, x+x0, y+y0)

    # A through way joins double rows. Each row faces a full-width aisle.
    main, other, wall = stock[0], secondary[0], fence[0]
    depth = max(SIZE[main][1], SIZE[other][1])
    pitch = aisle + 2*depth + .85
    coping = 4 if work == "quay" else 0
    walk = 1.8
    plot.reserve("walk", _box(at(wide/2, deep-walk/2), turn, wide, walk))
    if coping:
        plot.reserve("coping", _box(at(wide/2, coping/2), turn, wide, coping))
    n = max(1, int((deep-coping-walk)/pitch))
    centres = [(deep+coping-walk)/2 + (i-(n-1)/2)*pitch for i in range(n)]
    cross = 8 if work != "containers" else 12
    ways = [_box(at(wide/2, deep/2), turn, cross, deep)]
    ways += [_box(at(wide/2, y), turn, wide, aisle) for y in centres]
    if gate is not None:
        ways.append(_line([gate, at(wide/2, centres[0])], cross))
    lanes = _union(ways)
    plot.reserve("aisle", lanes)
    plot.restore()
    if not scale:
        return plot.out

    # A continuous route for a 3 m load. Inset the swept area so a pinched
    # connection or a thin obstruction cannot join two otherwise separate lanes.
    entry = gate if gate is not None else at(wide/2, 0)
    access = (plot.land ^ lanes).offset(-1.5).decompose()
    reachable = _union(p for p in access if not (p ^ _box(entry, turn, 3.2, 3.2)).is_empty())
    if reachable.is_empty():
        plot.out["notes"].append("No continuous loading route from gate")
    used = sum(t["size"][0]*t["size"][1] for t in plot.out["things"])

    def put(key, kind, p, angle, why, wear, align=None):
        nonlocal used
        w, d, _ = SIZE[kind]
        if used+w*d > limit or not plot.put(key, kind, p, angle, SIZE[kind], why, wear, align=align):
            return False
        actual = plot.out["things"][-1]["size"]
        used += actual[0]*actual[1]
        return True

    # Pick a quiet corner, then try the others if it has a track through it.
    corners = [(x, y) for x in (0, wide) for y in (coping, deep-walk)]
    rng.shuffle(corners)
    for x, y in corners:
        sx, sy = (-1 if x else 1), (1 if y == coping else -1)
        if put("forgotten", "broken_pallet", at(x+sx*1.65, y+sy*1.45), turn+rng.uniform(-22, 22),
               "forgotten behind the stacks", .96):
            put("forgotten/1", "cloth", at(x+sx*3.3, y+sy*.85), turn+7, "forgotten", .85)
            break

    w, d, _ = SIZE[wall]
    left = quota(fence)
    # Quay gear stays on the landward side. Heaps face out of their retaining bays.
    for i in range(2*int(wide/w)):
        if not left:
            break
        x = w/2+.18+(i//2)*(w+.35)
        if x > wide-w/2 or (coping and i%2):
            continue
        y = d/2+.08
        if put(f"wall/{i}", wall, at(x, y if i%2 else deep-walk-y), turn+(180 if i%2 else 0),
               "against wall", rng.uniform(.25, .65), "back"):
            left -= 1

    rows = [(i, y, side, half) for i, y in enumerate(centres) for side in (-1, 1) for half in (-1, 1)]
    rng.shuffle(rows)
    for row in (stock, secondary):
        kind = row[0]
        left = quota(row)
        w, d, _ = SIZE[kind]
        tiers = {(i, side): rng.randint(1, 4) if work == "containers" else 1 for i, _, side, _ in rows}
        for j in range(int(wide/(2*w))+1):
            if not left:
                break
            for i, centre, side, half in rows:
                x = wide/2 + half*(cross/2 + .3 + w/2 + j*(w+.32))
                if not w/2 < x < wide-w/2 or rng.random() < .08:
                    continue
                y = centre + side*(aisle/2 + .15 + d/2)
                approach = _box(at(x, centre+side*(aisle/2-1.6)), turn, min(w, 3), .12)
                if not _contains(reachable, approach):
                    continue
                key = f"row/{kind}/{i}/{side}/{half}/{j}"
                if put(key, kind, at(x, y), turn+(180 if side < 0 else 0),
                       f"{work} stock facing aisle", rng.uniform(.08, .42), "front"):
                    plot.out["things"][-1]["tiers"] = tiers[i, side]
                    left -= 1
                    if not left:
                        break
    return plot.out
