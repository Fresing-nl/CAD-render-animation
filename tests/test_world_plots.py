"""1021f · plots, named plants and actual results after fitting."""
import numpy as np
import pytest

from test_world_finish import H, WE, WT, SEEN, make, session, accept, finish, place_fit


def plot(y=17):
    m = H.made.Map(1)
    m.street([(-60, 0), (60, 0)], "residential", width=6)
    m.area(m.box(0, y, 14, 9), building="house")
    m.node((22, 16), natural="tree")
    m.area(m.box(-25, -25, 30, 30), landuse="farmland")
    return m


HOME = "building/w2"


def test_offer_cost_clearance_and_hand_priority():
    _, _, book = make(plot())
    s = session(book)
    args = dict(pieces=[HOME], **SEEN)
    accept(s, "world_change_building", **args, setback=2, parked=2, boundary="left hedge")
    assert s.used["changes"] == 4
    s.layer.hand(book, HOME, "setback", -1)
    assert WE.lay(book, s.layer).changed[HOME]["setback"] == -1
    assert "refused" in s.call("world_change_building", dict(**args, setback=1))
    s.layer.take_back(run="run")
    assert WE.lay(book, s.layer).changed[HOME] == {"setback": -1}
    tight = session(make(plot(9))[2])
    for change in (dict(setback=-3), dict(parked=2), dict(parked=1.5), dict(volume="tower")):
        assert "refused" in tight.call("world_change_building", {**args, **change})
