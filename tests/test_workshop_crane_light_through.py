"""Task 0831a: no part of a small workshop crane (or of a jib with a chain hoist) runs through another over the whole
travel – 200 random cranes of every kind (``test_workshop_crane_light.cranes``): what the joints move, and the trailing
cables with their carriers where the joints leave them. A file of its own: it is the longest of these checks."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("bpy")                                       # (mathutils' BVH trees)

from fresing_render.core import workshop_crane as wc  # noqa: E402
from fresing_render.core import workshop_crane_kinds as wk  # noqa: E402
from fresing_render.core import workshop_crane_light as wl  # noqa: E402
from test_workshop_crane_kinds import moved  # noqa: E402
from test_workshop_crane_kinds_through import Body, cuts  # noqa: E402
from test_workshop_crane_light import cable_mesh, corners_of, cranes, places  # noqa: E402


class Loose:
    """A trailing cable's piece at a joint value, as a piece of its own."""

    def __init__(self, piece, value, feed):
        self.at = None
        if getattr(piece, "feed", None) is not None:
            self.mesh = cable_mesh(feed, value)
        else:
            m = piece.mesh
            self.mesh = wc.Mesh(m.v + np.outer(piece.carry["share"] * value, feed.way), m.t, m.s)


def through(c, more=()):
    """[(what, in what, joint values)]: the parts of two groups that cut each other, at every corner of the joints' limits
    and between them."""
    ps = wc.parts(c)
    feeds = {f.key: f for f in wc.sizes(c).feeds}
    lim = {j["key"]: j["limits"] for j in wc.rig(c)}
    plain = {g: Body([p for p in pp if getattr(p, "feed", None) is None and getattr(p, "carry", None) is None])
             for g, pp in ps.items()}
    slack = [(g, p) for g, pp in ps.items() for p in pp if getattr(p, "feed", None) is not None or
             getattr(p, "carry", None) is not None]
    bad, seen = [], {}
    for at in corners_of(lim) + list(more):
        m = places(c, **at)
        now = [(g, b.at(m[g])) for g, b in plain.items()]
        for g, p in slack:
            key = p.feed.key if getattr(p, "feed", None) is not None else p.carry["key"]
            k = (p.name, at[key])
            if k not in seen:
                seen[k] = Body([Loose(p, at[key], feeds[key])])
            now.append((p.name, seen[k].at(m[g])))
        for i, (a, x) in enumerate(now):
            for b, y in now[i + 1:]:
                if {a, b} in ({"trolley", "rope"}, {"hook", "rope"}):            # (the chain comes out of the one and
                    continue                                                     # ends in the other)
                if b == f"{a} carriers":                                         # (the cable lies in its carriers)
                    continue
                if cuts(x, y):
                    bad.append((a, b, {k: round(float(v), 3) for k, v in at.items()}))
    return bad


@pytest.mark.parametrize("kind", wl.KINDS + wk.JIBS)
@pytest.mark.parametrize("part", range(4))
def test_no_part_runs_through_another(kind, part):
    for c in cranes(kind, 200, 2)[part::4]:
        assert through(c) == [], c
