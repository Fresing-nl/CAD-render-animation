"""Task 1015a beside 0863f: a Dutch place with its true ground and roofs has its gardens too, none of them under a house, and the
gardens do not change the houses. Invented village, invented servers: no network."""

import sys
from pathlib import Path

import manifold3d as m3
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import extra_faults  # noqa: E402
from fresing_render.blender import place_fetch as F  # noqa: E402
from fresing_render.core import place_fit as PF, place_store as P  # noqa: E402
from test_place_fetch import app, fetch, only_here, srv  # noqa: E402,F401 (fixtures)


def flat(ring):
    q = np.asarray(ring, float)
    x, y = q.T
    return m3.CrossSection([q if x @ np.roll(y, -1) > y @ np.roll(x, -1) else q[::-1]])


def test_gardens_behind_houses_with_their_true_roofs(srv):  # noqa: F811
    sq = srv.polder()
    kept = fetch(P.wants(sq, F.policy()), sq).kept
    assert kept.roofs is not None and kept.fine
    on, off = PF.work_out(kept.make), PF.work_out(kept.make, gardens=False)
    read = on.place.counts["roofs"]
    assert read > 20 and off.place.counts["roofs"] == read
    assert len(on.extras.gardens) > 10 and not off.extras.gardens
    houses = [(h.ring.mean(0), flat(h.ring)) for h in on.place.raw.houses]
    for g in (st for st in on.place.terrain.stamps if st.id in on.extras.gardens):
        out, mid = flat(g.outline), np.mean(g.outline, 0)
        under = [h for c, h in houses if np.hypot(*(c - mid)) < 80 and (out ^ h).area() > 0.5]
        assert len(under) <= 1, (g.id, "its lawn runs on under its own house only")
    assert extra_faults.faults(on.place, on.extras, on.pieces) == []
    assert [h.ring.tolist() for h in on.place.raw.houses] == [h.ring.tolist() for h in off.place.raw.houses]
