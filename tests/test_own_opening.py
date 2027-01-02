"""Private copies of facade parts, in metres."""
import numpy as np
import pytest

from fresing_render.core import block_body, block_building, own_opening as own


def test_frame_bands_and_front():
    v = [[x, y, z] for x in (4, 4.08, 5.12, 5.2) for y in (2, 2.1) for z in (5, 6.6)]
    p = own.capture("window", v, [[0, 12, 13], [0, 13, 1]], ["#112233"]*2, frame=.08, stretch="width")
    assert p["front"] == "-Y"
    assert p["size"] == pytest.approx((1.2, .1, 1.6))
    v = own.stretched(p, 1.8, 1.6)
    assert v[::4, 0] == pytest.approx([0, .08, 1.72, 1.8])
    assert np.ptp(v[:, 1]) == pytest.approx(.1)


def test_dont_squash_a_fixed_window():
    blocks = [block_body.box(0, 0, 9, 6, 6.5)]
    p = own.sample()
    d = block_building.draw(blocks, "row", "nl_today", fittings={"side:0.0": {"window": p}})
    assert any(k == "own" for k, _ in d.mesh.looks)
    assert not any(k == "own" for k, _ in block_building.draw(blocks, "row", "nl_today").mesh.looks)
