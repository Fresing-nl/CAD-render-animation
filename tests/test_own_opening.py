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


def test_only_the_chosen_storey_and_side():
    blocks = [block_body.box(0, 0, 10, 7, 6.5)]
    for level in ("light", "full"):
        d = block_building.draw(blocks, "row", "nl_today", level=level,
                                fittings={"floor:0.0.1": {"window": own.sample()}})
        tags = [d.place(t) for i, t in zip(d.mesh.look, d.mesh.tag) if d.mesh.looks[i][0].startswith("own")]
        assert tags and all(s.startswith("0.0.1/") for s, _ in tags)
        assert {"lintel", "ledge", "reveal"} <= {what for _, what in tags}
        if level == "light":
            light = len(tags)
        else:
            assert len(tags) > light


def test_workshop_refuses_overlap_and_an_open_door():
    from fresing_render.core import own_workshop, workshop as W
    ws = W.rectangle(9, 6, 5, doors=False)
    o = ws.add_opening("wAB", 3, "window", width=.8)
    ws.add_opening("wAB", 4.1, "window", width=.8)
    with pytest.raises(ValueError, match="narrow"):
        own_workshop.change(W.duplicate(ws), o.id, "one", own.sample())
    door = ws.add_opening("wBC", 3, "door", open=.3)
    with pytest.raises(ValueError, match="Close"):
        own_workshop.change(ws, door.id, "one", dict(own.sample(), kind="door"))


def test_front_flip_and_invalid_shelf_item():
    p = own.sample()
    q = own.capture("window", p["v"], p["t"], p["colours"], front="+Y")
    assert np.array(q["v"])[:, 0] == pytest.approx(p["size"][0]-np.array(p["v"])[:, 0])
    with pytest.raises(ValueError):
        own.checked(dict(p, t=[[0, -1, 1]], colours=["#112233"]))
