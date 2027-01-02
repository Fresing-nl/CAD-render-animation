"""Further checks of 0892f small boats, split to keep the groups short."""

SECS = 68      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from test_boat_small_craft import BOATS, made

SPLIT_FROM = "test_boat_small_craft"


@pytest.mark.parametrize("name", list(BOATS))
def test_no_piece_runs_away_from_her(name):
    """A size taken for a share of a wall once gave the houseboat a window bar 270 m long."""
    for lv in ("close", "near", "light"):
        m = made(name, lv)
        hull = np.concatenate([p.V for p in m.parts if p.name.startswith("HULL")])
        reach = np.abs(hull[:, 0]).max() * 1.3 + 1.0
        for p in m.parts:
            assert np.abs(p.V[:, 0]).max() < reach and np.abs(p.V[:, 1]).max() < reach, (lv, p.name)


@pytest.mark.parametrize("name", ["sloop", "open_boat", "rowing_boat", "canoe", "sailing_dinghy", "harbour_launch"])
def test_her_stern_has_no_hole(name):
    """A stern that leans in lower down was once cut open by the hollow behind it (the sloop, the rowing boat): seen from behind, her own skin stands before whatever is inside."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    skin = [p for p in made(name, "close").parts if p.name.startswith("HULL")]
    tree = BVHTree.FromPolygons(np.concatenate([p.V for p in skin]).tolist(), np.concatenate([p.T + n for p, n in zip(skin, np.cumsum([0, *[len(p.V) for p in skin]]))]).tolist())
    back = min(p.V[:, 0].min() for p in skin)
    seen = 0
    for z in np.arange(.0, .40, .03):
        for y in (0, .04, .15, .3, -.3):
            hit = tree.ray_cast(Vector((back - 1, y, z)), Vector((1, 0, 0)))
            if hit[0] is not None and hit[1].z < .8 and abs(y) < .2 * np.ptp(skin[0].V[:, 1]):
                seen += 1
                assert hit[0].x < back + (.45 if name != "canoe" else 1.2), (y, z, tuple(hit[0]))
    assert seen > 15


@pytest.mark.parametrize("name", ["canoe", "kayak"])
def test_a_paddle_goes_over_her_side(name):
    """Its shaft runs outside her, never through her."""
    m = made(name, "close")
    hull = inside_of([p for p in m.parts if p.name.startswith("HULL")])
    for node in {p.node for p in m.parts if p.node.startswith("paddle")}:
        shaft = np.concatenate([p.V[p.T].mean(1) for p in m.parts if p.node == node and p.name.startswith("OAR")])
        assert not hull(shaft).any(), node


def inside_of(skin):
    """-> inside(points): which lie inside the closed skin (rays to one side, counted)."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromPolygons(np.concatenate([p.V for p in skin]).tolist(), np.concatenate([p.T + n for p, n in zip(skin, np.cumsum([0, *[len(p.V) for p in skin]]))]).tolist())

    def inside(P):
        out = []
        for q in P:
            n, d, q = 0, Vector((.013, .017, 1)).normalized(), Vector(q)
            while (h := tree.ray_cast(q, d))[0] is not None:
                n, q = n + 1, h[0] + d * 1e-5
            out.append(n % 2 == 1)
        return np.array(out)
    return inside
