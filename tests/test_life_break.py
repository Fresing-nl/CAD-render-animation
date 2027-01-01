"""1015e independent tests. Use projections of convex footprints to catch even a
thin path through an object. None of the planner's clipping code is used here."""

SECS = 12      # until a run has recorded it (task 1022)

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_nasty_maps as N  # noqa: E402
from fresing_render.core import extra_pieces, garden_life, place_extras, yard_life  # noqa: E402

EPS = 1e-5  # metres


def axes(p):
    normal = (np.roll(p, 1, axis=0) - p)[:, ::-1] * [-1, 1]
    length = np.linalg.norm(normal, axis=1)
    return (normal[length > EPS] / length[length > EPS, None]).T


def check(plan, boundary, keep=()):
    """Boundary is convex. Test cut-outs separately as obstructions."""
    json.dumps(plan, allow_nan=False)
    directions = axes(np.asarray(boundary))
    bounds = boundary @ directions
    occupied = []
    objects = plan["things"]
    assert len({obj["id"] for obj in objects}) == len(objects)
    for name, ring in [("keep clear", k) for k in keep] + [(o["id"], o["outline"]) for o in objects]:
        p = np.asarray(ring)
        lo, hi = p.min(axis=0), p.max(axis=0)
        if name != "keep clear":
            assert (hi > lo).all()
            assert (p @ directions >= bounds.min(axis=0) - EPS).all(), name
            assert (p @ directions <= bounds.max(axis=0) + EPS).all(), name
            for other, q, low, high in occupied:
                if (lo >= high - EPS).any() or (hi <= low + EPS).any():
                    continue
                normals = np.column_stack([axes(p), axes(q)])
                a, b = p @ normals, q @ normals
                gap = np.maximum(b.min(axis=0) - a.max(axis=0), a.min(axis=0) - b.max(axis=0))
                assert gap.max() >= -EPS, (other, name, gap.max(), p, q)
        occupied.append((name, p, lo, hi))
    return len(objects)


@pytest.mark.parametrize("name", N.MAPS)
def test_a_house_in_each_of_the_ten_maps(name):
    # Most of these maps have no eligible home. Add one with a street on dry land.
    draw, ground = N.MAPS[name]
    x, y = {"shore": (43, 165), "rivers": (45, 165), "far_and_wide": (92, 20),
            "slope": (-96, 120), "knot": (148, -160)}.get(name, (120 - 2 * list(N.MAPS).index(name), -160))

    def with_home(m):
        draw(m)
        m.area(m.box(x, y, 10, 9, turn=0.15), building="house", name="Test house")
        m.street([(x - 28, y + 7), (x + 28, y + 15)], "residential")

    place = N.make(with_home, ground)
    place_extras.build(place.terrain, place)
    house = next(h for h in place.raw.houses if h.thing.tags.get("name") == "Test house")
    piece, = (g for g in extra_pieces.pieces(place.terrain)
              if isinstance(g, extra_pieces.Garden) and math.dist(g.door[:2], (x, y)) < 6)
    plan = garden_life.from_piece(piece, house, amount=2, height=place.terrain.height)
    assert check(plan, piece.outline, [house.ring])


@pytest.mark.parametrize("w,h", [(4, 5), (2, 30), (8, 14), (26, 9), (50, 100)])
def test_garden_with_a_notch_a_hole_and_a_path(w, h):
    # The notch can fit *between* the corners of a single item.
    box = [(0, 0), (w, 0), (w, h), (0, h)]
    a, b = w * 0.4, w * 0.4 + 0.07
    notch = [(b, h), (b, h / 3), (a, h / 3), (a, h)]
    ring = box[:3] + notch + box[3:]
    hole = N.sq(0.7 * w, h * 0.8, 0.2)
    path = [(0, h / 2), (w, h / 2)]
    strip = [(0, h / 2 - .45), (w, h / 2 - .45), (w, h / 2 + .45), (0, h / 2 + .45)]
    count = 0
    for i in range(12):
        plan = garden_life.garden(ring[::1 if i % 2 else -1], door=(.2 * w, 0), gate=(.2 * w, h),
                                  number=i, tidy="Messy", amount=2, paths=[(path, .9)], blocked=[hole])
        count += check(plan, box, [notch, hole, strip])
    if w >= 8:
        assert count > 12


def test_a_diagonal_crane_rail_and_cross_traffic():
    box = [(0, 0), (80, 0), (80, 60), (0, 60)]
    # Direction (4,3), rail plus clearance 2 m wide.
    rail = [(-.6, .8), (79.4, 60.8), (80.6, 59.2), (.6, -.8)]
    sweep = [(38, 0), (42, 0), (42, 60), (38, 60)]
    store = N.sq(17, 47, 5)
    for i in range(3):
        plan = yard_life.yard(box, rails=[([box[0], box[2]], 2)], swept=[([(40, 0), (40, 60)], 4)],
                              blocked=[store], amount=2, number=i)
        assert check(plan, box, [rail, sweep, store]) >= 3
