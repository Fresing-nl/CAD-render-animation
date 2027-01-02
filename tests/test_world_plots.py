"""1021f · plots, named plants and actual results after fitting."""

SECS = 6      # until a run has recorded it (task 1022)
from test_world_finish import H, WE, WT, SEEN, make, session, accept, finish


def plot(y=17, width=14):
    m = H.made.Map(1)
    m.street([(-60, 0), (60, 0)], "residential", width=6)
    m.area(m.box(0, y, width, 9), building="house")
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
        assert any([.5, 1., 0., 2.15, "door"] in w.more.get("place_bays", []) for w in pl.workshop.walls)
        from fresing_render.core import workshop as W
        assert len(W.from_data(W.to_data(pl.workshop)).rooms) == 3
    assert len(s.layer.take_back(run="run")) == 10
    pl, data, b = make(m)
    rd, _ = finish(pl, b, s.layer)
    assert len(pl.workshop.rooms) == 1 and not rd.things


def test_new_wing_cannot_take_the_hand_terrace():
    _, _, b = make(plot(width=9))
    s = session(b)
    s.layer.hand(b, HOME, "terrace", "concrete")
    got = s.call("world_change_building", dict(pieces=[HOME], volume="extension", **SEEN))
    assert "refused" in got and "terrace" in str(got)
    assert WE.lay(b, s.layer).changed[HOME] == {"terrace": "concrete"}


def test_hand_path_keeps_grass_and_street_trees_clear(monkeypatch):
    from fresing_render.core import place_details, place_fit, place_street, real_shapes

    pl, _, book = make(plot())
    layer = WE.Layer()
    layer.hand(book, HOME, "path", "concrete")
    laid = WE.lay(book, layer)
    path = laid.plots[HOME]["path"][0]
    x, y = path.mean(0)

    def plan(*args, **kwargs):
        return {"pieces": [dict(id=key, kind="tree", place=(u, y, 0), turn=0, variant=1, size=(2, 2, 6))
                           for key, u in (("path", x), ("verge", x+12))]}

    monkeypatch.setattr(place_street, "build", plan)
    rd = place_fit.work_out(lambda: pl, country="NL", street="MANY", details=place_details.Options(),
                            edits=lambda place: WE.write(laid, place))
    assert [p.id for p in rd.things] == ["verge"]
    t = rd.place.terrain
    grass = t.channels["s_grass"]
    grid = real_shapes.Grid.of(t)
    # The 1.3 m walk also reads the adjacent metre grid points.
    assert grass[grid.cell(x-1, y)] == grass[grid.cell(x+1, y)] == 0
    assert grass[grid.cell(x+8, y)] > 0
