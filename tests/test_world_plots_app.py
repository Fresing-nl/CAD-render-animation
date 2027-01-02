"""1021f · identical local and linked changes through Make and Review."""

SECS = 66      # until a run has recorded it (task 1022)
import json

import bpy
import pytest

from test_make_place import app, scene  # noqa: F401
from test_world_plots import plot, HOME, SEEN
from test_world_ai import layer, book
from fresing_render.blender import ai_level, helper, make_place as MP, maker_things, maker_workshop
from fresing_render.blender import review_proposals as P, review_things, world_ai as WA, workspaces
from fresing_render.core import helper_tools as H, mapdata, place_store, real_place


def start():
    sc = scene()
    workspaces.use_all(sc)
    review_things._WHO.update(id="w-1021abcd", name="Test")
    ai_level.write(H.PICTURES, False, "")
    lat, lon = 52.37, 4.9
    data = mapdata.read(json.dumps(plot().data(lat, lon)).encode())
    def make():
        return MP.make_now(sc, lambda: real_place.make(data, lat, lon, 100, step=1.),
                           place_store.Square.of(lat, lon, 100), "NL")
    make()
    return helper.session(sc, H.Run("Plot"), ai_level=H.PICTURES), make


def loose():
    return [ob[maker_things.TAG] for ob in maker_things.objects(scene()) if ob[maker_things.TAG].startswith("plot:")]


def test_local_and_linked_plot(monkeypatch):
    ses, make = start()
    roof = book().piece(HOME).values["roof_look"]
    op = bpy.ops.fresing.world_plot
    # A setback refits the ground. Pending controls belong to the next Make.
    saved = MP.made(scene())
    fit = WA.PF.work_out
    options = []

    def capture(*args, **kwargs):
        rd = fit(*args, **kwargs)
        options.append(rd.details.options)
        return rd

    maker = scene().fresing.maker
    maker.place_month = 9
    maker.place_detail_outlines = False
    with monkeypatch.context() as patch:
        patch.setattr(WA.PF, "work_out", capture)
        assert op(field="setback", piece=HOME, metres=2) == {"FINISHED"}
    maker.place_month = saved["world"]["month"]
    maker.place_detail_outlines = "outlines" in saved["ground_details"]
    assert options[-1].month == saved["world"]["month"]
    assert options[-1].enabled == frozenset(saved["ground_details"])
    assert book().piece(HOME).at == (0., 19.)
    assert book().piece(HOME).values["roof_look"] == roof
    assert layer().rows[0].by == "hand"
    assert "refused" in helper.call(ses, "world_change_building", dict(pieces=[HOME], setback=1, **SEEN))
    got = helper.call(ses, "world_change_building", dict(pieces=[HOME], volume="extension", drive="gravel",
                                                         boundary="left hedge", path="concrete", parked=2, **SEEN))
    assert got["cost"] == 6
    card = P.S["cards"][got["card"]]
    before, after = WA.compare(scene(), P.S["cards"][got["card"]])
    assert (before != after).any() and not loose()
    P.accept(scene(), got["card"])
    assert len(loose()) == 2 and len(maker_workshop.get(scene()).rooms) == 2
    assert not MP.changes(scene())
    make()
    assert len(loose()) == 2 and book().piece(HOME).at == (0., 19.)
    # A failed write must leave the two cars and their collection available for Undo.
    coll = maker_things.collection(scene())
    def fail_stamp(*args, **kwargs):
        raise RuntimeError("interrupted stamp")
    with monkeypatch.context() as patch:
        patch.setattr(MP, "_stamp", fail_stamp)
        with pytest.raises(RuntimeError, match="interrupted stamp"):
            WA.by_hand(scene(), HOME, "parked", 1)
    assert len(loose()) == 2 and maker_things.collection(scene()) == coll
    WA.take_back(scene(), card["run"])
    assert not loose() and len(maker_workshop.get(scene()).rooms) == 1
    assert book().piece(HOME).at == (0., 19.)
    assert maker_things.collection(scene()) == coll
    assert op(field="drive", piece=HOME, value="asphalt") == {"FINISHED"}
    assert book().piece(HOME).values["drive"] == "asphalt"


def test_one_tree_visible_and_named():
    ses, make = start()
    name = next(p.name for p in book() if p.kind == "tree")
    change = dict(pieces=[name], plants="conifer", height=7, **SEEN)
    assert "refused" in helper.call(ses, "world_set_plants", change)
    for x in (20, 25):
        got = helper.call(ses, "world_look", dict(x=x, y=16, height=28, direction=0, view="above", width=256))
        assert name in [q["name"] for q in got["seen"]], got.keys()
    got = helper.call(ses, "world_set_plants", change)
    assert "card" in got, got
    before, after = WA.compare(scene(), P.S["cards"][got["card"]])
    assert (before != after).any() and not loose()
    P.accept(scene(), got["card"])
    assert loose() == ["plot:"+name]
    make()
    assert loose() == ["plot:"+name]
    assert book().piece(name).values == {"plants": "conifer", "height": 7}
    assert bpy.ops.fresing.world_plot(field="gone", piece=name) == {"FINISHED"}
    assert not loose()
