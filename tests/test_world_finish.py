"""1021e – compare the layer with the place after crossings, extras, planting and dressing."""
import json

import numpy as np
import pytest
import world_help as H

from fresing_render.core import helper_tools as HT, mapdata, place_fit, real_place, roads, workshop_site
from fresing_render.core import world_check as WC, world_edits as WE, world_tools as WT

SEEN = {"why": "seen", "source": "photo", "sure": "likely"}


def make(m, side=100):
    data = mapdata.read(json.dumps(m.data(52.37, 4.90)).encode())
    pl = real_place.make(data, 52.37, 4.90, side, step=1.)
    return pl, data, WE.catalogue(pl, data)


def session(book, **options):
    return WT.WorldSession(book, WE.Layer(), HT.MemorySink(), HT.Run("look", id="run"), **options)


def accept(s, tool, **args):
    answer = s.call(tool, {**args, **SEEN})
    assert "card" in answer, answer
    card = answer["card"]
    WT.accept(s.layer, s.sink.cards[card]["proposals"], s.run.id)
    s.sink.accept(card)


def finish(pl, book, layer):
    laid = WE.lay(book, WE.Layer.from_data(layer.to_data()))
    assert not laid.aside
    written = WE.write(laid, pl)
    ready = place_fit.work_out(lambda: pl, country="NL")
    return ready, written


def test_turn_without_translation():
    m = H.made.Map(1)
    m.area(m.box(1, 5, 10, 7), building="house")
    pl, data, book = make(m)
    name = "building/w1"
    before = WE.Book.from_text(book.to_text())
    before.pieces[name].shape[0] = np.roll(before.pieces[name].shape[0][::-1], 1, axis=0)
    assert not WE.hand_notes(before, book)
    workshop_site.move_building(pl.workshop, workshop_site.buildings(pl.workshop)[0], 0, 0, 30)
    now = WE.catalogue(pl, data, book)
    assert not WE.hand_changes(book, now)
    assert any(n == name and "outline" in note for n, note in WE.hand_notes(before, now))


@pytest.mark.parametrize("kind", ["hedge", "fence"])
def test_removed_way_does_not_return_as_mesh(kind):
    m = H.made.Map(1)
    m.way([(-18, 10), (18, 10)], barrier=kind)
    pl, data, book = make(m)
    assert place_fit.work_out(lambda: make(m)[0]).extras.fences
    s = session(book)
    accept(s, "world_take_away", pieces=["fence/w1"])
    ready, written = finish(pl, book, s.layer)
    assert not ready.extras.fences
    assert "fence/w1" not in WE.catalogue(pl, data, book).pieces
    assert written.finish(ready).done == {"gone": 1}


@pytest.mark.parametrize("hand", [True, False])
def test_chosen_markings_survive_country(hand):
    m = H.made.Map(1)
    m.street([(-152, 0), (152, 0)], "residential", width=7)
    pl, data, book = make(m, 300)
    name = "street/w1"
    s = session(book)
    if hand:
        s.layer.hand(book, name, "markings", "centre")
        assert "refused" in s.call("world_set_street", dict(street=name, markings="edges", **SEEN))
    else:
        accept(s, "world_set_street", street=name, markings="centre")
    ready, written = finish(pl, book, s.layer)
    assert roads.roads(pl.terrain)[0].markings == "centre"
    assert WE.catalogue(pl, data, book).pieces[name].values["markings"] == "centre"
    assert written.finish(ready).done == {"markings": 1}


def test_real_check_answers_plain_and_actionable():
    m = H.made.Map(1)
    m.street([(-55, 0), (55, 0)], "residential", width=7)
    for x in range(-36, 37, 12):
        m.area(m.box(x, 15, 9, 7), building="house", roof__shape="flat")
    pl, data, book = make(m)
    ready = place_fit.work_out(lambda: pl)
    post = WC.Piece("Church Lane/bollard/1/4", "post", (0, 0, 0))
    findings = WC.check(ready, pieces=[post])
    assert {"roof_row", "street"} <= {f.code for f in findings}
    s = session(WE.Book.from_text(WE.catalogue(pl, data, book).to_text()), check=lambda: findings)
    answer = s.call("world_check")
    rows = json.loads(json.dumps(answer, allow_nan=False))["found"]
    assert any(r["piece"] == "cannot be edited" and r["witness"] == post.name for r in rows)
    assert any(r["piece"].startswith("building/") and r["other"].startswith("building/") for r in rows)
    assert any("street/w1" in (r["piece"], r["other"]) for r in rows)
    for row in rows:
        for name in (row["piece"], row["other"]):
            if name and name != "cannot be edited":
                assert "refused" not in s.call("world_piece", {"piece": name})
