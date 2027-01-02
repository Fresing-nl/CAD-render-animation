"""1046a – only the outside skin survives, including where a bridge crosses a gap."""
import numpy as np
import pytest

from fresing_render.core import block_body as body
from fresing_render.core.building import BuildingError


def test_bridge():
    blocks = [body.box(0, 0, 4, 6, 6), body.box(8, 0, 12, 6, 6), body.box(0, 0, 12, 6, 9, base=6)]
    skin = body.envelope(blocks)
    assert sum(f.area for f in skin if f.normal[2] > .99) == pytest.approx(72)
    assert sum(f.area for f in skin if f.normal[2] < -.99 and f.points[0, 2] > 1) == pytest.approx(24)
    assert not any(4 < f.centre[0] < 8 and f.centre[2] < 6 and abs(f.normal[1]) > .99 for f in skin)


def test_partial_overlap_and_pull():
    a = body.box(0, 0, 10, 10, 6)
    b = body.box(8, 2, 14, 8, 9)
    skin = body.envelope([a, b])
    assert sum(f.area for f in skin if f.normal[2] > .99) == pytest.approx(124)
    side = next(f for f in skin if f.key.startswith("0.") and f.normal[0] > .99)
    assert side.area == pytest.approx(24)
    changed = body.pull([a, b], side.key, -1)
    assert max(np.array(changed[0]["v"])[:, 0]) == 9
    assert max(np.array(a["v"])[:, 0]) == 10
    assert side.key in {f.key for f in body.envelope(changed)}
    with pytest.raises(BuildingError):
        body.pull([a, b], side.key, -11)


def test_mesh_and_slope():
    block = body.box(0, 0, 9, 6, 4, rise=2, radius=2)
    assert any(.9 < f.normal[2] < .99 for f in body.envelope([block]))
    assert len(body.envelope([block])) > 8
    block["t"].pop()
    with pytest.raises(BuildingError, match="closed"):
        body.envelope([block])
