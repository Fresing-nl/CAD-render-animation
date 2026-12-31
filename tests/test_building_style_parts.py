"""1018t. A style written as data, with no change to the installed styles."""
import json

import pytest

from fresing_render.core import building as B
from fresing_render.core import building_check as C
from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G
from fresing_render.core import building_grow as H
from fresing_render.core import building_kinds as K
from fresing_render.core import building_rows as R
from fresing_render.core import building_styles as ST


@pytest.fixture
def style(monkeypatch):
    def install(layout, kind="row", **spec):
        name = "test_" + kind
        data = dict(ST.raw("plain"), id=name, fits={kind: 1}, kinds={kind: dict(
            layout=layout, **{"w": 10, "d": 9, "storeys": 3, "plan": {"rect": 1}, "margin": .5,
                            "without": ["annex", "next"], "roofs": {"gable": 1}, "pitch": 42,
                            "ridge": {"along": 1}, "plinth": .9, **spec})})
        assert ST.problems(data) == []
        monkeypatch.setitem(ST._files(), (name, 1), data)
        monkeypatch.setattr(ST, "_got", {})
        monkeypatch.setattr(K, "_got", {})
        return name
    return install


def saved(b):
    return B.from_data(json.loads(json.dumps(B.to_data(b))))


def front(b):
    return {(o.storey, o.bay): o for o in B.openings(b, b.parts[0], 0)}


def test_bays_levels_and_mirror(style):
    name = style({"bays": [2, 4, 3], "pier": .36,
                  "levels": [{"h": 4.2, "wall": .55, "finish": "stone_ashlar grey"}, {"h": 3.6}, {"h": 3.1}]},
                 rows=[{"on": "main", "put": "DWW", "over": "*", "rows": "ground"}])
    b = G.make("row", 4, name)
    assert b.parts[0].heights == [4.2, 3.6, 3.1]
    assert [o.u0 + o.u1 for o in front(saved(b)).values() if not o.storey] == pytest.approx([3, 9, 16])
    assert [o.u0 + o.u1 for o in front(G.make("row", 4, name, mirror=True)).values() if not o.storey] == pytest.approx([4, 11, 17])
    assert not C.check(b)
    assert G.change(b, "h", 3.3).parts[0].heights == [3.3] * 3
    assert "stone_ashlar #" in str(D.draw(b).mesh.looks)
    b = G.change(b, "openings/W/w", 3.95)
    assert "pier" in {f.code for f in C.check(b)}


@pytest.mark.parametrize("kind", ["shop", "entrance"])
def test_runs(style, kind):
    name = style({"bays": [2, 4, 3], "runs": [
        {"kind": kind, "first": 1, "last": 2, "storey": 0},
        {"kind": "canopy", "first": 0, "last": 2, "storey": 0, "d": 1.8},
        {"kind": "balcony", "first": 0, "last": 2, "storey": 1, "d": 1.2},
        {"kind": "gallery", "first": 0, "last": 2, "storey": 2, "d": 1.4}]},
        rows=[{"on": "main", "put": "DWW", "over": "*", "rows": "ground"},
              {"on": "main", "put": "B", "over": "*", "rows": 1},
              {"on": "main", "put": "A", "over": "*", "rows": 2}])
    b = saved(G.make("row", 9, name))
    o = front(b)[0, 1]
    assert o.kind == ("door" if kind == "entrance" else "shop")
    assert o.u1 - o.u0 == pytest.approx(7 - G.PIER)
    assert (0, 2) not in front(b)
    assert not C.check(b)
    for level in D.LEVELS:
        d = D.draw(b, level)
        tags = {d.place(t) for t in d.whole().tag}
        assert ("main/0/1", "balcony") in tags and ("main/0/0", "canopy") in tags
        if level != "block":
            assert ("main/0/2", "rail") in tags
    edited = G.change(b, "main/0/0/2", "W")
    assert front(edited)[0, 2].kind == "window"
    assert front(edited)[0, 1].u1 < front(edited)[0, 2].u0


def tower(style, **extra):
    return style({"profile": [1., .8, 1.1],
                  "angles": [{"angle": 0, "storey": 0, "put": "X"}, {"angle": 90, "storey": 1, "put": "l"},
                             {"angle": 191.25, "storey": 2, "put": "l"}], **extra}, "silo", w=6, margin=.05,
                 openings={"l": {"kind": "window", "w": .48, "h": .9, "sill": .85}}, h=3, plinth=0, roofs={"spire": 1})


def test_round(style):
    b = G.make("silo", 4, tower(style))
    assert not b.left_out
    assert [p.taper for p in b.parts] == [1, .8, 1.375]
    assert [p.base for p in b.parts] == [0, 3, 6]
    assert not C.check(saved(b))
    q = b.parts[-1]
    cuts = [(i, o) for i in range(len(q.walls)) for o in B.openings(b, q, i)]
    assert [i for i, o in cuts] == [8, 9]
    assert sum(o.u1-o.u0 for _, o in cuts) == pytest.approx(.48)
    assert B.openings(b, b.parts[1], 4)[0].letter == "l"
    for level in D.LEVELS:
        d = D.draw(b, level)
        assert d.triangles() <= D.MOST[D.LEVELS[level]]
    assert C.check(G.change(b, "main_stage1/taper", 1.1))


@pytest.mark.parametrize("ground", [0, 1.8])
def test_steps(style, ground):
    name = style({"bays": [3, 3, 3], "steps": [{"storey": 0, "bay": 0, "ground": ground, "w": 1.4, "landing": 1.1}]},
                 rows=[{"on": "main", "put": "DWW", "over": "*", "rows": "ground"}])
    b = G.make("row", 1, name)
    assert not b.left_out and not C.check(b)
    d = D.draw(b)
    m = d.whole()
    import numpy as np
    v = m.V[np.repeat([d.place(t) == ("main/0/0/0", "step") for t in m.tag], m.N)]
    assert v[:, 1].min() == pytest.approx(-2.22)
    assert v[v[:, 1] == v[:, 1].min(), 2].max() == pytest.approx(.18 if not ground else 1.62)
    assert C.check(G.change(b, "main/0/0/0", "W"))


def test_stair_to_upper_door(style):
    name = style({"bays": [3, 3, 3], "steps": [{"storey": 1, "bay": 1, "w": 1.4}]},
                 rows=[{"on": "main", "put": "D-W", "over": "*", "rows": 0},
                       {"on": "main", "put": "WDW", "over": "*", "rows": 1}])
    b = G.make("row", 3, name)
    assert front(b)[1, 1].kind == "door"
    assert not C.check(b)
    d = D.draw(b)
    assert ("main/0/1/1", "step") in {d.place(t) for t in set(d.mesh.tag)}


def test_frame(style):
    name = style({"axes": {"x": [1, 5, 9], "y": [1, 4], "size": .18}}, "barn", body="posts", storeys=1, plinth=0)
    b = G.make("barn", 7, name)
    assert not C.check(b) and not b.left_out
    assert not any(w.rows for w in b.parts[0].walls)
    for level in D.LEVELS:
        d = D.draw(b, level)
        m = d.mesh
        import numpy as np
        v = m.V[np.repeat([d.place(t)[1] == "post" for t in m.tag], m.N)]
        assert set(np.round(v[:, 0]*100).astype(int)) == {91, 109, 491, 509, 891, 909}


def test_shared(style):
    name = style({}, chimneys={"at": "shared", "chance": 1, "size": .75, "count": 1})
    bs = R.row(4, "row", name, count=5)
    assert [len(b.parts[0].roof.chimneys) for b in bs] == [1, 0, 1, 0, 0]
    for b in bs:
        assert not C.check(b)
        for c in b.parts[0].roof.chimneys:
            assert c[:2] == [10, 4.5]
        assert G.again(saved(b), number=B.number_of(b)).parts[0].roof.chimneys == b.parts[0].roof.chimneys
    assert not G.beside(bs[0], []).parts[0].roof.chimneys


@pytest.mark.parametrize("face,wall", [("front", 0), ("back", 2)])
def test_dormer(style, face, wall):
    name = style({"bays": [2, 4, 3]}, dormers={"chance": 1, "face": face, "bay": 1, "w": 1.4, "h": 1.1, "letter": "C"})
    b = G.make("row", 2, name)
    d, = b.parts[0].roof.dormers
    assert d["wall"] == wall and d["letter"] == "C" and "C" in b.openings
    o = next(o for o in B.openings(b, b.parts[0], wall) if o.bay == 1 and o.storey == 2)
    assert d["at"] == pytest.approx((o.u0+o.u1)/2, abs=.001)
    assert not C.check(b)
    flat = G.change(b, "roof", "flat")
    assert not flat.parts[0].roof.dormers and flat.left_out


def test_trim(style):
    name = style({"corners": {"w": .12, "d": .022}, "verges": {"front": 1.5, "back": 1.2}}, ridge={"across": 1})
    b = G.make("row", 1, name)
    d = D.draw(b)
    assert ("main/0", "corner") in {d.place(t) for t in d.mesh.tag}
    import numpy as np
    q = d.mesh
    v = q.V[np.repeat([d.place(t)[1] == "roof" for t in q.tag], q.N)]
    assert v[:, 1].min() == pytest.approx(-1.5)
    assert v[:, 1].max() == pytest.approx(10.2)


def test_building_callback(monkeypatch, style):
    name = style({})
    b = G.make("row", 5, name)
    calls = []
    def dress(house, drawn):
        assert house is b
        calls.append(drawn.level)
        return drawn
    monkeypatch.setitem(D.pieces(), "building/" + name, dress)
    for level in D.LEVELS:
        D.draw(b, level)
    assert calls == list(D.LEVELS.values())
