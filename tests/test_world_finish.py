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


def test_unresolved_changes_need_a_question_even_after_reload():
    from fresing_render.core.extra_pieces import Garden
    m = H.made.Map(2)
    m.area(m.box(1, 5, 10, 7), building="house")
    pl, data, _ = make(m)
    pl.terrain.stamps.append(Garden(outline=((-20, -20), (-10, -20), (-10, -10), (-20, -10))))
    before = WE.Book.from_text(WE.catalogue(pl, data).to_text())
    assert not WE.hand_notes(before, WE.catalogue(pl, data))
    pl.terrain.paint[0][5, 5] = .25
    pl.terrain.slots[0].look = "another colour"
    pl.terrain.stamps.pop()
    workshop_site.move_building(pl.workshop, workshop_site.buildings(pl.workshop)[0], 0, 0, 30)
    now = WE.catalogue(pl, data, before)
    notes = WE.hand_notes(before, now, question=["one ground face"])
    assert len(notes) == 5
    assert all("kept only by the question" in w for _, w in notes)
    s = session(now, unresolved=notes)
    assert "Ask" in s.call("world_take_away", {"pieces": ["building/w1"], **SEEN})["refused"]
    assert not s.sink.cards
    with pytest.raises(WE.EditError, match="Ask"):
        WE.lay(before, s.layer, unresolved=notes)


def test_one_way_in_two_spans_and_its_neighbour():
    m = H.made.Map(1)
    m.way([(-18, 10), (100, 10), (100, 30), (-18, 30)], barrier="hedge")
    m.way([(-18, -10), (18, -10)], barrier="hedge")
    pl, data, book = make(m)
    baseline = place_fit.work_out(lambda: make(m)[0])
    first, second = (book.pieces[f"fence/w{k}"].thing for k in (1, 2))
    assert list(baseline.extras.fence_sources.values()).count(first) == 2
    layer = WE.Layer()
    layer.hand(book, "fence/w1", "gone", True)
    ready, report = finish(pl, book, layer)
    assert not report.done
    assert list(ready.extras.fence_sources.values()) == [second]
    assert set(ready.pieces) == set(ready.extras.fences)
    assert report.finish(ready).done == {"gone": 1}
    assert [p.thing for p in WE.catalogue(pl, data, book) if p.kind == "fence"] == [second]
    # The source was not edited and a fresh make without this row restores both spans.
    layer.take_back(piece="fence/w1", by="hand")
    again, report = finish(make(m)[0], book, layer)
    assert not report.finish(again).done
    assert again.extras.fence_sources == baseline.extras.fence_sources


def test_a_missed_source_or_a_late_overwrite_is_never_done():
    m = H.made.Map(1)
    m.way([(-18, 10), (18, 10)], barrier="hedge")
    m.street([(-60, 0), (60, 0)], "residential", width=7)
    pl, _, book = make(m)
    layer = WE.Layer()
    layer.hand(book, "fence/w1", "gone", True)
    layer.hand(book, "street/w2", "markings", "centre")
    written = WE.write(WE.lay(book, layer), pl)
    assert not written.done
    pl.raw.removed_fences.clear()
    ready = place_fit.work_out(lambda: pl)
    roads.roads(pl.terrain)[0].markings = "none"
    assert written.finish(ready).waits == {"gone": 1, "markings": 1}
    assert not written.done and set(written.reasons) == {1, 2}
    s = session(book, written=written, check=lambda: [])
    s.layer = layer
    assert [r["number"] for r in s.call("world_check")["not_confirmed"]] == [1, 2]


def test_the_first_lot_on_houses():
    m = H.made.Map(1)
    for x in (-30, -10, 10, 30):
        m.area(m.box(x, 15, 12, 8), building="house", roof__shape="flat")
    pl, data, book = make(m)
    layer = WE.Layer()
    p = book.pieces["building/w1"]
    for field, value in dict(kind="shop", style="nl_thirties", storeys=3, roof="gable", pitch=32,
                             walls="brick red", roof_look="tiles_pan red", year=1950, care="old").items():
        layer.hand(book, p.name, field, value)
    layer.hand(book, p.name, "windows", ["WDW", "WWW", "W-W"], wall=p.walls[0][0])
    layer.hand(book, p.name, "shop", True, wall=p.walls[1][0])
    layer.hand(book, "building/w2", "eaves", 9.2)
    layer.hand(book, "building/w3", "number", 321)
    layer.hand(book, "building/w4", "gone", True)
    ready, report = finish(pl, book, layer)
    report.finish(ready)
    assert report.waits == dict(kind=1, style=1, year=1, care=1)
    assert report.done == dict(storeys=1, roof=1, pitch=1, walls=1, roof_look=1, windows=1, shop=1, eaves=1, number=1, gone=1)
    after = WE.catalogue(pl, data, book)
    v = after.pieces[p.name].values
    assert (v["storeys"], v["roof"], v["pitch"], v["walls"], v["roof_look"]) == (3, "gable", 32, "brick red", "tiles_pan red")
    assert after.pieces["building/w2"].values["eaves"] == 9.2
    assert "building/w4" not in after.pieces and len(pl.workshop.openings) > 8


def test_ground_yard_and_wood_are_read_from_the_final_paint():
    m = H.made.Map(1)
    for x, use in zip((-30, 0, 30), ("meadow", "industrial", "forest")):
        m.area(m.box(x, 0, 24, 28), landuse=use)
    pl, _, book = make(m)
    layer = WE.Layer()
    for name in ("ground/w1", "yard/w2"):
        layer.hand(book, name, "ground", "gravel")
        layer.hand(book, name, "wear", .7)
    for f, value in (("plants", "conifer"), ("density", .75), ("height", 6)):
        layer.hand(book, "trees/w3", f, value)
    ready, report = finish(pl, book, layer)
    report.finish(ready)
    assert report.done == {"ground": 2, "plants": 1, "density": 1}
    assert report.waits == {"wear": 2, "height": 1}
    t = pl.terrain
    j, i = (v // 2 for v in t.shape)
    assert t.paint[WE.SLOT_KINDS.index("gravel")][j, [i-30, i]].tolist() == [1, 1]
    assert t.channels["s_conifers"][j, i+30] == pytest.approx(.75, abs=.01)
    assert t.channels["s_woods"][j, i+30] == 0


def test_props_and_fence_styles_are_drawn_or_named():
    m = H.made.Map(1)
    m.street([(-60, 0), (60, 0)], "residential", width=7)
    m.way([(-18, 30), (18, 30)], barrier="fence")
    pl, data, book = make(m)
    layer = WE.Layer()
    layer.hand(book, "street/w1", "surface", "concrete")
    layer.hand(book, "street/w1", "along", {"thing": "TREE", "every": 10., "side": "right"})
    layer.hand(book, "fence/w2", "fence", "hedge")
    layer.hand(book, "fence/w2", "height", 2.4)
    thing, mesh, hedge = layer.add([
        WE.make_row(book, None, "thing/t", "put", {"what": "PALLET", "x": 4, "y": 17}),
        WE.make_row(book, None, "fence/m", "put", {"style": "mesh", "points": [[-20, -30], [20, -30]]}),
        WE.make_row(book, None, "fence/h", "put", {"style": "hedge", "points": [[-20, -40], [20, -40]]}),
    ], "run")
    laid = WE.lay(book, layer)
    layer.add([WE.make_row(book, laid, thing.piece, "at", [9, 20]), WE.make_row(book, laid, thing.piece, "turn", 45)])
    ready, report = finish(pl, book, layer)
    report.finish(ready)
    assert report.done == {"surface": 1, "put": 1}
    assert report.waits == dict(along=1, fence=1, height=1, put=2, at=1, turn=1)
    assert mesh.piece in ready.pieces and hedge.no in report.reasons
    assert WE.catalogue(pl, data, book).pieces["street/w1"].values["surface"] == "concrete"
    pallet = next(q for q in report.things if q.name == thing.piece)
    assert (pallet.x, pallet.y, pallet.turn) == (9, 20, 45)


def test_painted_track_refuses_lines_before_a_card_is_offered():
    m = H.made.Map(2)
    m.street([(-60, 0), (60, 0)], "track", surface="gravel")
    _, _, book = make(m)
    s = session(book)
    reply = s.call("world_set_street", dict(street="street/w1", markings="centre", **SEEN))
    assert "no separate markings" in reply["refused"] and not s.sink.cards


def test_painted_patch_and_plant_witnesses_are_editable():
    m = H.made.Map(2)
    m.area(m.box(0, 0, 80, 80), landuse="industrial")
    pl, data, book = make(m)
    ready = place_fit.work_out(lambda: pl)
    s = session(book, check=lambda: WC.check(ready))
    bare = next(f for f in s.call("world_check")["found"] if f["code"] == "bare")
    assert bare["piece"] == "yard/w1"

    m = H.made.Map(2)
    m.node((10, 10), natural="tree")
    m.area(m.box(-20, -20, 24, 24), landuse="forest")
    m.area(m.box(20, -20, 24, 24), landuse="farmland")
    pl, data, book = make(m)
    baseline = place_fit.work_out(lambda: make(m)[0])
    tree = next(p for p in WC.pieces_of(baseline) if p.name.startswith("trees/"))
    candidate, = book.check_names(tree.name)
    assert book.piece(candidate).refs["layer"] == "trees"
    layer = WE.Layer()
    layer.hand(book, "tree/n1", "gone", True)
    layer.hand(book, "trees/w1", "gone", True)
    layer.hand(book, "ground/w2", "number", 1)
    ready, report = finish(pl, book, layer)
    assert report.finish(ready).done == {"gone": 2, "number": 1}
    assert not [p for p in WC.pieces_of(ready) if p.kind == "tree"]


def test_a_shared_witness_never_picks_one_owner_by_chance():
    m = H.made.Map(1)
    for x in (-20, 20):
        m.area(m.box(x, 0, 10, 7), building="house")
    _, _, book = make(m)
    a, b = H.houses(book, front=False)
    witness = a.refs["check"][0]
    b.refs["check"].append(witness)
    extra = WC.Finding("overlap", "shared", (0, 0, 0), "wrong", (1, 0, 0), (-1, 0, 0), witness, "move")
    s = session(WE.Book.from_text(book.to_text()), check=lambda: [extra])
    row, = s.call("world_check")["found"]
    assert row["piece"] == "cannot be edited" and set(row["pieces"]) == {a.name, b.name}


def test_country_defaults_still_apply_where_no_choice_was_made():
    m = H.made.Map(1)
    m.street([(-60, 0), (60, 0)], "residential", width=7, sidewalk="both")
    pl, data, book = make(m)
    road, = roads.roads(pl.terrain)
    road.markings = "centre"
    ready = place_fit.work_out(lambda: pl, country="NL")
    assert road.cycle and road.markings == "none"
    before = WE.catalogue(ready.place, data, book)
    after = WE.catalogue(ready.place, data, before)
    assert not WE.hand_changes(before, after) and not WE.hand_notes(before, after)


def test_openings_do_not_change_when_only_room_order_changes():
    m = H.made.Map(1)
    m.area(m.box(1, 5, 10, 7), building="house")
    pl, data, book = make(m)
    ws = pl.workshop
    ws.add_opening(ws.walls[0].id, 3., "window", width=1., height=1., sill=1.)
    before = WE.catalogue(pl, data, book)
    room, = ws.rooms
    room.nodes = room.nodes[::-1]
    assert not WE.hand_notes(before, WE.catalogue(pl, data, before))
