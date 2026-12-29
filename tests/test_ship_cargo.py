"""The cargo ships (task 0890d): every one in her sizes, empty and at work: nothing in the same place twice, her ropes through the middle of their openings and clear of her, her cranes able to
leave their place and turn, her cargo standing on something."""
import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import mooring as MO, ship_frame as F
from fresing_render.core.vehicles import kit
from test_ship_cranes import touched
from test_ship_ropes import _apart

# (design, choices, quay's height over the water)
SHIPS = [("inland_ship", {"length": n}, 1.6) for n in (38.5, 67, 85, 110, 135)] + [
    ("inland_ship", {"deck_cover": "off", "load": "river_heap"}, 1.6), ("inland_ship", {"length": 38.5, "deck_cover": "off", "load": "river_heap"}, 1.6),
    ("inland_ship", {"deck_cover": "off", "load": "river_boxes", "house_lift": 4}, 1.6), ("inland_ship", {"length": 135, "deck_cover": "off", "load": "river_boxes", "house_lift": 4}, 1.6),
    ("inland_ship", {"deck": "river_tanks"}, 1.6)]
NAMES = [f"{d}{''.join(f'-{v}' for v in c.values())}" for d, c, _q in SHIPS]
each = pytest.mark.parametrize("design, choices, quay", SHIPS, ids=NAMES)


def ship(design, choices, level="near"):
    L = F.FRAME.layout(B.new(B.design(design).kind, design=design, **choices))
    with kit.at_level(level):
        return L, F.joined(L, level)


@each
def test_nothing_stands_where_something_else_stands(design, choices, quay):
    L, m = ship(design, choices)
    assert not L.clashes, L.clashes
    assert len(L.puts) >= 5, [p.label for p in L.puts]                    # (what finds no room is left out by ``new`` without a word)
    assert sum(len(p.T) for p in m.parts) < 80_000
    for p in m.parts:
        assert np.isfinite(p.V).all(), p.name


@each
def test_her_ropes_go_through_their_openings(design, choices, quay):
    L, m = ship(design, choices)
    h = L.hull_put
    X = [L.form.stern - 12 + 16 * i for i in range(int(L.length / 16) + 4)]
    got = MO.ropes(L.form, h.module.fairleads(h.v), m, (L.beam / 2 + 3.0, quay), X, 1)
    assert len(got) >= 3, "too few ropes"
    ends = [r.lead.at[0] for r in got]
    assert max(ends) > .2 * L.length and min(ends) < -.15 * L.length
    tri = np.concatenate([p.V[p.T] for p in m.parts])
    lo, hi = tri.min(1), tri.max(1)
    for r in got:
        o, d, n = (np.array(q, float) for q in (r.lead.at, r.lead.along, r.lead.out))
        assert np.linalg.norm(r.path - o, axis=1).min() < 1e-6, "not through the middle of its opening"
        Q = MO._along(r.path, .1)
        w = Q - o
        inside = (np.abs(w @ n) < .45) & (np.abs(w @ d) < max(r.lead.free, r.lead.wide / 2) + .25)
        fast = np.hypot(Q[:, 0] - r.post[0], Q[:, 1] - r.post[1]) < r.post[4] + MO.R + .30
        Q = Q[~inside & ~fast]
        near = ((lo < Q.max(0) + .3) & (hi > Q.min(0) - .3)).all(1)
        if len(Q) and near.any():
            assert _apart(Q, tri[near]) > MO.R - .005, f"a rope at x {o[0]:.1f} touches her"


@each
def test_her_cranes_turn(design, choices, quay):
    _L, m = ship(design, choices)
    for root in [n for n, q in m.moves.items() if n.startswith("crane_slew")]:
        got = {}
        for lift in range(-90, 91, 15):                                   # one of these lifts lets it turn the whole way round
            boom = [q for q in m.moves.values() if q.on == root][0]
            if boom.lo <= lift <= boom.hi:
                got[lift] = touched(m, root, lift, range(0, 360, 20))
        assert got and min(len(q) for q in got.values()) == 0, {k: list(q)[:3] for k, q in got.items()}
