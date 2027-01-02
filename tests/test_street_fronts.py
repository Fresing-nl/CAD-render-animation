"""One street, including a reported level, and the same plots made again."""

SECS = 2      # until a run has recorded it (task 1022)
import json
import sys
from pathlib import Path

import pytest

from fresing_render.core import mapdata, real_place, world_edits as E, workshop, street_fronts as F

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import make_test_places as sample  # noqa: E402


def street():
    m = sample.Map(46)
    m.street([(-64, 0), (64, 0)], "residential", name="Harbour Lane")
    for i in range(10):
        tags = {"building__levels": 2} if i == 0 else {}
        m.area(m.box(-49.5 + 11*i, 13, 9, 8), building="house", **tags)
    return real_place.make(mapdata.read(json.dumps(m.data()).encode()), sample.LAT, sample.LON, 150, step=1.0)


def test_confirm_and_remake():
    pl = street()
    book = E.catalogue(pl, pl.raw.map)
    layer = E.Layer()
    cards = F.cards(book, layer, pl.workshop)
    assert len(cards) == 10
    assert [c.piece.at[0] for c in cards] == sorted(c.piece.at[0] for c in cards)
    c = cards[0]
    c.set("levels", 3)
    c.set("roof", "gable")
    c.set("dormers", 2)
    c.set("door", "left")
    c.set("ground", 2)
    c.set("upper", 4)
    c.set("shop", True)
    with pytest.raises(ValueError, match="map"):
        F.batch(book, layer, cards, "fronts-1")
    assert not layer.rows
    c.confirm()
    rows = F.batch(book, layer, cards, "fronts-1")
    assert all(r.by == "hand" and r.piece == c.piece.name for r in rows)
    layer = E.Layer.from_data(json.loads(json.dumps(layer.to_data())))
    assert not layer.notes
    again = street()
    base = E.catalogue(again, again.raw.map, known=book)
    laid = E.lay(base, layer)
    assert not laid.aside
    E.write(laid, again)
    ws = again.workshop
    assert len(ws.openings) == 11
    assert ws.openings[0].kind == "door"
    assert ws.openings[1].sill == .35
    wall, = [w for w in ws.walls if w.more.get("front_dormers")]
    part = workshop.parts(ws, "simple")["wall " + wall.id]
    assert "glass" in part.K
    assert F.cards(base, layer, ws)[0].values == c.values


def test_peak_and_door_positions():
    pl = street()
    book = E.catalogue(pl, pl.raw.map)
    layer = E.Layer()
    card = F.cards(book, layer, pl.workshop)[0]
    for count in range(4):
        for door in F.OPTIONS["door"]:
            card.set("ground", count)
            card.set("door", door)
            assert F._pattern(card.pattern())["door"] == door
    card.set("levels", 3)
    card.confirm()
    card.set("levels", 4)
    assert card.pending() == ["levels"]
    card.reset()
    card.set("roof", "peak")
    card.confirm()
    F.batch(book, layer, [card], "fronts-peak")
    E.write(E.lay(book, layer), pl)
    ws = pl.workshop
    wall, = [w for w in ws.walls if w.more.get("front_gable_end")]
    assert "glass" in workshop.parts(ws, "simple")["wall " + wall.id].K
    assert F.cards(book, layer, ws)[0].values["roof"] == "peak"


def test_outside_lists_cannot_set_roof_details():
    pl = street()
    book = E.catalogue(pl, pl.raw.map)
    card = F.cards(book, E.Layer(), pl.workshop)[0]
    rows = [dict(piece=card.piece.name, field=field, to=value, wall=card.side)
            for field, value in (("gable_end", True), ("dormers", 2))]
    data = {"fresing": "changes to a place", "format": 1, "place": {"lat": book.lat, "lon": book.lon}, "rows": rows}
    got = E.read_file(json.dumps(data).encode(), book)
    assert not got.rows and len(got.aside) == 2
    assert all("Only the user" in reason for _, reason in got.aside)
