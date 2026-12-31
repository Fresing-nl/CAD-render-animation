"""Task 0883c: the crew cab's four doors, and the parts that fit both of its cabs (what every cab must keep is in ``test_vehicle_cabs*.py`` and ``test_slots.py``)."""
from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

import numpy as np                                                   # noqa: E402

from fresing_render.core import lamps as L, vehicles as V             # noqa: E402
from fresing_render.core.vehicles import cab_kit, kit, slots as SL, truck_frame as TF   # noqa: E402

KINDS = ("long_square", "town")
DOORS = ("door_fl", "door_fr", "door_rl", "door_rr")


def new(kind, **kw):
    return V.new("truck", design="truck_" + kind, **kw)


def mine(kind, slot):
    """The parts for a slot that are more than a place holder."""
    f = V.field_of(new(kind), slot)
    return [o.id for o in f.options if o.id not in (SL.STANDARD, SL.NONE) and not o.id.startswith("plain")]


@pytest.mark.parametrize("split", [False, True])
def test_four_doors_that_open(split):
    m = cab_kit.cab("town", "crew", "near", split=split, open_doors=() if split else DOORS)
    assert set(DOORS) <= set(m.doors)
    if split:                                                        # each door with its pane, handle and lining, the rear ones behind the front ones
        for d in DOORS:
            assert {"CAB DOOR", "DOOR GLASS", "DOOR HANDLE", "DOOR LINING"} <= {p.name for p in m.parts if p.node == d}, d
        reach = {d: np.concatenate([p.V[:, 0] for p in m.parts if p.node == d and p.name == "CAB DOOR"]) for d in DOORS}
        assert reach["door_rl"].max() < reach["door_fl"].min() and reach["door_rr"].max() < reach["door_fr"].min()
    else:
        shut = cab_kit.cab("town", "crew", "near")
        wide = lambda q: max(np.abs(p.V[:, 1]).max() for p in q.parts if p.name == "CAB DOOR")       # noqa: E731
        assert wide(m) > wide(shut) + .6


@pytest.mark.parametrize("size", ["day", "long_day", "sleeper"])
def test_the_other_sizes_have_two(size):
    assert not {"door_rl", "door_rr"} & set(cab_kit.cab("town", size, "near").doors)


@pytest.mark.parametrize("kind", KINDS)
def test_there_is_a_choice(kind):
    for slot in ("bumper", "headlamps", "grille"):
        assert len(mine(kind, slot)) >= 2, slot
        assert not [p for p in mine(kind, slot) if V.why_not(new(kind), slot, p)]


def positive_share(y):
    """Fraction of each triangle on the positive side of the centre plane.

    At the lone vertex on one side, multiply the two fractions of the
    edges up to the plane. The other side gets the rest of the triangle.
    """
    lo, mid, hi = np.sort(y, axis=1).T
    share = np.where(lo >= 0, 1., 0.)
    share[(lo == 0) & (hi == 0)] = .5
    cut = (lo < 0) & (hi > 0)
    one = cut & (mid <= 0)
    two = cut & (mid > 0)
    share[one] = hi[one] ** 2 / ((hi[one] - lo[one]) * (hi[one] - mid[one]))
    share[two] = 1 - lo[two] ** 2 / ((lo[two] - hi[two]) * (lo[two] - mid[two]))
    return share


@pytest.mark.parametrize("level", ["close", "near", "light"])
@pytest.mark.parametrize("kind", KINDS)
def test_left_is_as_right(kind, level):
    """A part that lies across the front is the same on both sides: a lamp's opening was once closed on the left only."""
    for slot in ("bumper", "grille", "visor"):
        for i in mine(kind, slot):
            f = TF.FRAME.layout(new(kind, **{slot: i})).parts.fits[slot]
            area = {}
            with kit.at_level(level):
                parts = f.part.make(f.v.at(level, False)).parts
            for p in parts:
                a, y = p.V[p.T], p.V[p.T][:, :, 1]
                s = np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1) / 2
                q = area.setdefault(p.name, [0.0, 0.0])
                right = positive_share(y)
                q[0] += (s * right).sum()
                q[1] += (s * (1 - right)).sum()
            assert not {n: v for n, v in area.items() if abs(v[0] - v[1]) > (.07 if level == "light" else .03) * max(v)}, i


@pytest.mark.parametrize("kind", KINDS)
def test_every_front_has_its_lamps(kind):
    """Any bumper with any lamps: still a dipped and a main beam, indicators and small lamps on each side, where the rules want them."""
    for b in mine(kind, "bumper"):
        for h in mine(kind, "headlamps"):
            m = TF.make(new(kind, bumper=b, headlamps=h), "near")
            assert {"dipped", "main", "front_position", "indicator"} <= {q.kind for q in m.lamps}, (b, h)
            assert L.check(m.lamps) == [], (b, h)
            low = [q for q in m.lamps if q.kind == "dipped"]
            assert len(low) == 2 and all(abs(q.at[1]) > .72 for q in low), (b, h)
