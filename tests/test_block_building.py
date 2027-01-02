"""Public examples exercise the same surfaces in the view and film."""
import numpy as np
import pytest

from fresing_render.core import block_body as body, block_building as bb


def places(d, what):
    return {d.place(tag)[0].split("/")[0] for tag in set(d.whole().tag) if d.place(tag)[1] == what}


@pytest.mark.parametrize("level", ["block", "light", "full", "close"])
def test_wing_covers_bottom_only(level):
    blocks = [body.box(0, 0, 9, 8, 6), body.box(0, -6, 9, 0, 3)]
    d = bb.draw(blocks, "row", "nl_today", level=level)
    assert "0.0.0" not in places(d, "glass")
    assert "0.0.1" in places(d, "glass")
    assert "1.4.0" not in places(d, "glass")
    assert d.triangles() == d.whole().triangles()
    assert np.isfinite(d.whole().V).all()


def test_pull_and_cover_keep_the_edit():
    blocks = [body.box(0, 0, 10, 8, 6)]
    edits = {"0.0.1": "blank", "0.2.0": "gate"}
    a = bb.draw(blocks, edits=edits)
    b = bb.draw(body.pull(blocks, "0.2", 7), edits=edits)
    assert len(b.slots) > len(a.slots)
    for d in (a, b):
        assert "0.0.1" not in places(d, "glass")
        assert "0.0.0" in places(d, "glass")
        assert "0.2.0" in places(d, "gate") | places(d, "door")
    covered = bb.draw(blocks + [body.box(0, -4, 10, 0, 6)], edits=edits)
    assert any("covered" in line for line in covered.said)


def test_next_door_and_a_hill():
    blocks = [body.box(0, 0, 10, 8, 6)]
    d = bb.draw(blocks, street=(15, 4), ground=lambda x, y: -.6,
                neighbours=[([(0, -6), (10, -6), (10, 0), (0, 0)], 3)])
    assert "0.0.0" not in places(d, "glass")
    assert "0.0.1" in places(d, "glass")
    assert "0.2.0" in places(d, "door")
    assert places(d, "plinth") and places(d, "step")
    assert d.whole().V[:, 2].min() <= -.6


def test_gable_filled_and_gate_refused():
    blocks = [body.box(0, 0, 8, 5, 6, rise=2)]
    d = bb.draw(blocks, edits={"0.2.1": "gate", "0.0.0": "shop", "0.4.0": "glass", "0.6.1": "it_old_town"})
    assert any("gate" in line for line in d.said)
    assert "0.2.1" not in places(d, "door")
    assert "0.4.0" in places(d, "glass")
    assert d.whole().V[:, 2].max() >= 8


def test_plinth_runs_under_round_corner():
    d = bb.draw([body.box(0, 0, 10, 8, 6, radius=2)], ground=lambda x, y: y/8-1)
    assert {"0.2", "0.8", "0.16"} <= places(d, "plinth")


def test_no_coping_against_the_upper_wall():
    blocks = [body.box(0, 0, 10, 8, 6), body.box(10, 0, 17, 8, 3)]
    d = bb.draw(blocks)
    pack = d.whole()
    keep = pack.tag % bb.D.STEP == bb.D.WHAT["coping"]
    centres = np.add.reduceat(pack.V, np.cumsum(np.r_[0, pack.N[:-1]]), axis=0)/pack.N[:, None]
    x, y, z = centres[keep].T
    assert np.any((x > 16.9) & (abs(z-3) < .1))
    assert not np.any((abs(x-10) < .1) & (y > .1) & (y < 7.9) & (abs(z-3) < .1))
