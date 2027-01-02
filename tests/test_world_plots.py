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


def test_finished_plot_replay_and_one_undo():
    m = plot()
    _, _, b = make(m)
    changes = dict(setback=2, parked=2, boundary="left hedge", drive="gravel", terrace="concrete",
                   lawn="grass", shed="timber", volume="extension", path="concrete")
    s = session(b)
    accept(s, "world_change_building", pieces=[HOME], **changes)
    accept(s, "world_set_ground", pieces=["ground/w3"], ground="mud")
    for _ in range(2):
        pl, data, _ = make(m)
        b = WE.catalogue(pl, data, b)
        ready, written = finish(pl, b, s.layer)
        assert not written.finish(ready).waits, written.reasons
        assert set(written.done) == {*changes, "ground"}
        assert len(ready.things) == 2
        b = WE.Book.from_text(WE.catalogue(pl, data, b).to_text())
        assert b.piece(HOME).at == (0., 19.)
        assert not WE.lay(b, s.layer).aside
        assert len(pl.workshop.rooms) == 3
        from fresing_render.core import workshop as W
        assert len(W.from_data(W.to_data(pl.workshop)).rooms) == 3
    assert len(s.layer.take_back(run="run")) == 10
    pl, data, b = make(m)
    rd, _ = finish(pl, b, s.layer)
    assert len(pl.workshop.rooms) == 1 and not rd.things
