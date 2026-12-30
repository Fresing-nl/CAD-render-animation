"""1015e. Work yards and quays. Picture dimensions in metres, never operational clearances."""
from __future__ import annotations

import math
import random

from .garden_life import _Plot, _angle, _at, _box, _edges, _line, _points, _union

# Working guesses pending 1015p. Main stock, secondary stock, along walls, aisle width, items/ha.
WORK = {
    "containers": ("CONTAINER", "tank_container", "PALLET", 7, 85),
    "bulk": ("big_bag", "hopper", "bulk_heap", 6, 90),
    "timber": ("timber_bundle", "dunnage", "planks", 5, 180),
    "steel": ("beam_rack", "steel_coil", "plate_rack", 5, 145),
    "fish": ("fish_boxes", "crab_pots", "nets", 4, 420),
    "offshore base": ("reel", "pipe_bundle", "basket", 6, 115),
    "shipyard": ("pipe_rack", "GAS_RACK", "chain_heap", 6, 105),
    "scrap": ("skip", "IBC", "scrap_heap", 5, 160),
    "builders' merchant": ("PALLET", "concrete_pipe", "blocks", 4, 460),
    "transport firm": ("CONTAINER", "PALLET", "tyres", 7, 75),
    "factory": ("IBC", "PALLET", "skip", 4, 230),
    "workshop": ("PALLET", "GAS_RACK", "ladder", 4, 210),
    "farm yard": ("big_bag", "IBC", "tyres", 4, 170),
    "quay": ("fish_boxes", "basket", "rope_coil", 5, 140),
}
SIZE = {
    "CONTAINER": (6.058, 2.438, 2.591), "PALLET": (1.2, .8, 1.15), "IBC": (1.2, 1., 1.16),
    "GAS_RACK": (1.1, .5, 1.8), "tank_container": (6.06, 2.44, 2.59), "bulk_heap": (7, 3.8, 2.5),
    "big_bag": (1, 1, 1.2), "hopper": (3, 3, 4), "timber_bundle": (5, 1.3, 1.2),
    "dunnage": (2.4, .9, .8), "beam_rack": (6, 1.8, 2), "steel_coil": (1.6, 1.4, 1.6),
    "plate_rack": (4, 2, 1.5), "fish_boxes": (1.2, .8, 1.1), "crab_pots": (1.3, 1, 1),
    "nets": (2, 1.5, 1), "reel": (3.4, 2.3, 3.4), "pipe_bundle": (6, 1.5, 1.3),
    "basket": (2.4, 1.4, 1.4), "pipe_rack": (6, 2, 2), "chain_heap": (2, 1, .6),
    "skip": (3.6, 1.9, 1.6), "scrap_heap": (4, 2.7, 1.8), "concrete_pipe": (2.4, 1.2, 1.2),
    "blocks": (1.6, .8, 1.6), "tyres": (1.5, .82, .72), "ladder": (3, .48, .3),
    "planks": (3.2, .8, .6), "rope_coil": (1.4, 1.4, .6), "broken_pallet": (1.2, .8, .15),
}


def yard(outline, *, work="containers", number=0, amount=1, blocked=(), swept=(), rails=(),
         edits=None, available=None):
    """Lay out storage parallel to the longest boundary. Supplied strips include clearance."""
    ring = _points(outline)
    plot = _Plot(ring, number, blocked, (), edits, available)
    for kind, ways in (("rail", rails), ("swept", swept)):
        for path, width in ways:
            plot.reserve(kind, _line(_points(path), width))
    if plot.free.is_empty():
        plot.out["notes"].append("No working space")
        return plot.out
    rng = random.Random(plot.seed)
    main, other, wall, aisle, density = WORK[work]
    turn = _angle(*max(_edges(ring), key=lambda e: math.dist(*e)))
    x0, y0, x1, y1 = plot.land.rotate(-turn).bounds()
    wide, deep = x1-x0, y1-y0
    target = round(plot.free.area()*density*max(0., min(1.5, amount))/10000)

    def at(x, y):
        return _at((0, 0), turn, x+x0, y+y0)

    # A through way joins double rows. Each row faces a full-width aisle.
    depth = max(SIZE[main][1], SIZE[other][1])
    pitch = aisle + 2*depth + .85
    n = max(1, int((deep-2*SIZE[wall][1])/pitch))
    centres = [deep/2 + (i-(n-1)/2)*pitch for i in range(n)]
    ways = [_box(at(wide/2, deep/2), turn, aisle, deep)]
    ways += [_box(at(wide/2, y), turn, wide, aisle) for y in centres]
    plot.reserve("aisle", _union(ways))
    plot.restore()
    if not target:
        return plot.out

    # Pick a quiet corner, then try the others if it has a track through it.
    corners = [(x, y) for x in (0, wide) for y in (0, deep)]
    rng.shuffle(corners)
    for x, y in corners:
        sx, sy = (-1 if x else 1), (-1 if y else 1)
        if plot.put("forgotten", "broken_pallet", at(x+sx*1.1, y+sy*.87), turn+rng.uniform(-22, 22),
                    SIZE["broken_pallet"], "forgotten behind the stacks", .96):
            plot.put("forgotten/1", "tyres", at(x+sx*2.9, y+sy*.85), turn+7, SIZE["tyres"], "forgotten", .85)
            break

    w, d, _ = SIZE[wall]
    for i in range(max(1, target//7)):
        x = w/2+.18+(i//2)*(w+.35)
        if x > wide-w/2:
            break
        y = d/2+.08
        plot.put(f"wall/{i}", wall, at(x, y if i%2 else deep-y), turn+(180 if i%2 else 0),
                 SIZE[wall], "against wall", rng.uniform(.25, .65))

    # Visit a bay in each row before extending the next bay. Keep row ids independent of missed bays.
    rows = []
    for i, y in enumerate(centres):
        for side in (-1, 1):
            kind = other if (i*2+(side > 0)) % 3 == 1 else main
            for half in (-1, 1):
                rows.append((i, y, side, half, kind))
    rng.shuffle(rows)
    for j in range(math.ceil(wide/min(SIZE[k][0] for k in (main, other)))):
        for i, centre, side, half, kind in rows:
            if len(plot.out["things"]) >= target:
                return plot.out
            w, d, _ = SIZE[kind]
            x = wide/2 + half*(aisle/2 + .3 + w/2 + j*(w+.32))
            if not w/2 < x < wide-w/2:
                continue
            y = centre + side*(aisle/2 + .15 + d/2)
            plot.put(f"row/{i}/{side}/{half}/{j}", kind, at(x, y), turn+(180 if side < 0 else 0),
                     SIZE[kind], f"{work} stock facing aisle", rng.uniform(.08, .42))
    return plot.out
