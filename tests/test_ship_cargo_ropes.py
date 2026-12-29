"""Cut from test_ship_cargo.py (no file over 5 minutes): the ropes of the cargo ships run through the middle of their openings and clear of her."""
import bpy  # noqa: F401  (mathutils)
import numpy as np

from fresing_render.core.boats import mooring as MO
from test_ship_cargo import ship, some
from test_ship_ropes import _apart

SPLIT_FROM = "test_ship_cargo"  # a lane run that picks that file picks this one too


@some(lambda d, c: c.get("deck_inside", "empty") == "empty")                # (what lies in her hold meets no rope)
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
