"""The Netherlands' railways from ProRail's lists (task 0906c, ``core/place_prorail.py``, ``core/real_rails_given.py``). The railway
is an invented one (``tools/make_test_prorail.py``)."""

import copy
import gzip
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

import make_test_prorail as T  # noqa: E402

from fresing_render.core import geo, mapdata, place_nl  # noqa: E402
from fresing_render.core import place_prorail as PR  # noqa: E402
from fresing_render.core import rail_line as L  # noqa: E402
from fresing_render.core import real_place as RP  # noqa: E402
from fresing_render.core import real_rail_heights as RH  # noqa: E402
from fresing_render.core import real_rails as RR  # noqa: E402
from fresing_render.core import real_rails_given as GV  # noqa: E402
from fresing_render.core import terrain as TT  # noqa: E402

NAMES = ("A0", "A1", "A2", "B0", "B1", "over", "siding", "s1Q", "s1P", "k1Q", "k1P", "Y0", "Y1", "Y2")


def packed(answers) -> dict:
    return {k: PR.pack(v["features"]) for k, v in answers.items()}


def here(p):
    p = np.asarray(p, float).reshape(-1, 2)
    return np.column_stack(geo.Local(T.LAT, T.LON).xy(*place_nl.from_rd(p[:, 0], p[:, 1])))


@pytest.fixture(scope="module")
def sample():
    return T.made()


@pytest.fixture(scope="module")
def railway(sample):
    return PR.read(packed(sample[0]), T.LAT, T.LON)


def build(railway, street_map, height=lambda X, Y: np.full(X.shape, 4.6), **more):
    t = TT.Terrain.new(T.SIZE, T.SIZE, 1.0, (0.0, 0.0))
    n = t.base.shape
    return RP.make(mapdata.read(json.dumps(street_map).encode()), T.LAT, T.LON, T.SIZE, rails=True, country="NL", prorail=railway,
                   ground=height(*t.grid((slice(0, n[0]), slice(0, n[1])))), **more)


@pytest.fixture(scope="module")
def place(railway, sample):
    return build(railway, sample[1])


def inside(p, by=2.0):
    return p[(np.abs(p) < T.SIZE / 2 - by).all(1)]


def off(rails, p):
    return np.min([RR._off(w.line, p) for i, w in rails.worked.tracks.items() if "/" not in i], 0)


def test_the_sample_is_what_the_maker_writes(sample):
    for name, d in ((T.FILE, sample[0]), (T.MAP_FILE, sample[1])):
        assert json.loads((T.FOLDER / name).read_text(encoding="utf-8")) == json.loads(json.dumps(d))


# ------------------------------------------------------------------------------------------------------- the lists read

def test_every_list_is_read(railway):
    ids = {T._id(n)[:8]: n for n in NAMES}
    got = {ids[t.id.split("-")[1]]: t for t in railway.tracks}
    assert set(got) == set(NAMES) and not railway.notes                      # (the bent ways through the slip are no tracks)
    assert [round(got[n].given.length, 1) for n in ("A0", "Y1", "s1Q")] == [300.0, 190.0, 130.0]
    assert got["A0"].speed == 130.0 and got["over"].speed == 0.0
    assert got["A0"].power == ("wire", 1500.0, 0.0) and got["siding"].power[0] == "none"
    assert {(t.kind, t.n, t.hand) for t in railway.turnouts.values()} == {
        ("simple", 9.0, "left"), ("simple", 9.0, "right"), ("slip", 9.0, ""), ("crossing", 4.5, "")}
    assert railway.slips == {T._id("s1"): "double"} and len(railway.buffers) == 1
    what = [th.what for th in railway.beside]
    assert what.count("mast") == 2 * what.count("mast_beam") == 24 and what.count("platform") == 1
    sig = next(th for th in railway.beside if th.what == "signal")
    assert sig.tags["ref"] == "102" and sig.tags["direction"] == "90"


def test_a_track_is_read_to_the_millimetre(railway, sample):
    truth = here(sample[2]["over"].at(np.linspace(0, sample[2]["over"].length, 60))[0])
    t = next(t for t in railway.tracks if t.id.startswith("prorail-" + T._id("over")[:8]))
    assert L.from_corners(*GV.corners([t.given])).length == pytest.approx(t.given.length, abs=0.01)
    assert RR._off(L.from_corners(*GV.corners([t.given])), truth).max() < 0.002


def test_the_question_names_the_square_and_nothing_else():
    q = PR.question("line", (1, 2, 3, 4), 2000)
    assert q.startswith("Spoorgeometrie/MapServer/11/query?") and "resultOffset=2000" in q and "geometry=1%2C2%2C3%2C4" in q
    box = PR.box_of(T.LAT, T.LON, 1000, 1000)
    assert box[0] < T.E0 - 500 and box[2] > T.E0 + 500 and all(isinstance(v, int) for v in box) and box[2] - box[0] < 1200


@pytest.mark.parametrize("data", [b"", b"<html>", b"[]", b'{"features": 3}', b'{"features": [1]}', b"\x1f\x8bxx", b"\xff\xfe{",
                                  b'{"error": "no"}', b'{"features":[{"attributes":{"a":1}}]}', gzip.compress(b"x" * 50)[:-12],
                                  b"[" * 100000])
def test_an_answer_that_is_none_is_said_in_words(data):
    with pytest.raises(PR.ProRailError, match="the list of tracks"):
        PR.page("line", data)


def test_a_list_that_unpacks_to_too_much_is_refused(monkeypatch):
    monkeypatch.setattr(PR, "UNPACKED_MOST", 1000)
    with pytest.raises(PR.ProRailError, match="too long"):
        PR.page("line", gzip.compress(b" " * 100_000))


def test_odd_rows_are_left_out_and_counted(sample):
    a = copy.deepcopy(sample[0])
    rows = a["line"]["features"]
    n = len(rows)
    rows += [{"attributes": {}}, {"attributes": dict(rows[0]["attributes"], ARGUMENT_BEGIN="x", SIGMATRAJECT_GUID="z")},
             {"attributes": dict(rows[0]["attributes"], SIGMATRAJECT_GUID="y"), "geometry": {"paths": [[["a", 2], [3, 4]]]}},
             dict(rows[1])]                                                  # (the same row twice is one)
    a["post"]["features"].append({"attributes": {"PUIC": 5}, "geometry": None})
    r = PR.read(packed(a), T.LAT, T.LON)
    assert len(r.tracks) == 14 and len(rows) == n + 4
    assert r.notes == ["4 rows of ProRail's lists could not be read: left out."]


def test_without_the_side_lists_there_are_still_tracks(sample):
    r = PR.read({k: v for k, v in packed(sample[0]).items() if PR.BY_KEY[k].need}, T.LAT, T.LON)
    assert len(r.tracks) == 14 and not r.beside


# ----------------------------------------------------------------------------------------------------- a line that is given

def rows_of(line):
    p, h = line.at(line.s)[0], line.heading(line.s)
    return [GV.Row(float(line.L[i]), float(line.k0[i]), float(line.k1[i]), (*map(float, p[i]), float(h[i])),
                   (*map(float, p[i + 1]), float(h[i + 1]))) for i in range(len(line.L))]


@pytest.mark.parametrize("pieces", [
    [(50, 0, 0), (60, 0, 1 / 800), (200, 1 / 800, 1 / 800), (60, 1 / 800, 0), (50, 0, 0)],
    [(50, 0, 0), (200, -1 / 400, -1 / 400), (150, -1 / 900, -1 / 900), (30, 0, 0)],               # two radii without a transition
    [(20, 0, 1 / 500), (100, 1 / 500, 1 / 500), (50, 1 / 500, 1 / 1500), (100, 1 / 1500, 1 / 1500)],     # from bend to bend
    [(30, 0, 0), (100, 1 / 600, -1 / 600), (30, 0, 0)],                                            # through straight
    [(80, 0, 1 / 700), (80, 1 / 700, 0)],                                                          # transitions alone
    [(300, 1 / 12000, 1 / 12000)], [(40, 1 / 300, 1 / 300)], [(100, 0, 0)],
    [(30, 0, 1 / 1200), (30, 1 / 1200, 1 / 600), (100, 1 / 600, 1 / 600)]])                        # a transition cut in two
def test_a_line_becomes_corners_and_lies_where_it_was(pieces):
    ln = L.Line(10.0, 20.0, 0.7, [tuple(map(float, e)) for e in pieces])
    got = L.from_corners(*GV.corners([GV.Given(rows_of(ln))]))
    q = ln.at(np.linspace(0.0, ln.length, 200))[0]
    assert RR._off(got, q).max() < 0.25 and got.length == pytest.approx(ln.length, abs=0.1)
    back = L.from_corners(*GV.corners([GV.Given(rows_of(ln)).turned()]))
    assert RR._off(back, q).max() < 0.25


def test_a_cut_line_keeps_its_places_heights_and_cant():
    ln = L.Line(0.0, 0.0, 0.0, [(50.0, 0.0, 0.0), (60.0, 0.0, 1 / 800), (200.0, 1 / 800, 1 / 800)])
    g = GV.Given(rows_of(ln), (np.array([0.0, 310.0]), np.array([1.0, 4.1])), (np.array([0.0, 50.0, 110.0, 310.0]),
                                                                              np.array([0.0, 0.0, -90.0, -90.0])))
    c = g.cut(80.0, 200.0)
    assert c.length == pytest.approx(120.0)
    assert np.allclose(c.rows[0].a[:2], ln.at(80.0)[0], atol=1e-6) and np.allclose(c.rows[-1].b[:2], ln.at(200.0)[0], atol=1e-6)
    assert np.interp(0.0, *c.heights) == pytest.approx(1.8) and np.interp(0.0, *c.cants) == pytest.approx(-45.0)
    t = c.turned()
    assert np.interp(120.0, *t.heights) == pytest.approx(1.8) and np.interp(120.0, *t.cants) == pytest.approx(45.0)
    assert g.metre(ln.at(123.0)[0]) == pytest.approx(123.0, abs=0.05)


# ------------------------------------------------------------------------------------------------------------- the place

def test_every_track_lies_where_prorail_has_it(place, sample):
    for name, line in sample[2].items():
        p = inside(here(line.at(np.arange(0.0, line.length, 5.0))[0]))
        if len(p):
            assert off(place.rails, p).max() < 0.05, name


def test_turnouts_slips_and_crossings_stand_at_their_places(place):
    r = place.rails
    rows = sorted(p.row for p in r.net.points if p.row != "buffer")
    assert rows == ["NL 1:9", "NL 1:9", "NL 1:9", "diamond 1:4.5", "double slip 1:9"]
    wrong = [q.words for q in r.worked.problems if q.kind not in ("s_bend", "speed", "slope")]        # (as steep as ProRail says)
    assert not wrong and not r.left_out
    tip = here([[T.E0 - 400.0, T.N0 - 100.0], [T.E0 - 240.0, T.N0 - 100.0]])
    at = np.array([r.worked.tracks[p.on].line.at(p.m)[0] for p in r.net.points if p.row == "NL 1:9"])
    for q in tip:
        assert np.sqrt(((at - q) ** 2).sum(1)).min() < 0.1


def test_the_rails_lie_at_prorails_heights_and_lean_as_it_says(place, sample):
    r, seen = place.rails, 0
    for i, w in r.worked.tracks.items():
        if i not in r.given or "/" in i:
            continue
        for m in np.arange(5.0, w.length - 5.0, 20.0):
            p, d, k = w.line.at(m)
            z, lean = RR.given_height(r, i, p, d), RR._given_at(*r.given[i], p, d, "cants")
            if z is None:
                continue
            cant = float(np.interp(m, *w.cant_at))
            assert abs(RH._z(r, i, float(m)) - 0.0005 * abs(cant) - (z - place.zero)) < 0.05       # (the lower rail)
            assert abs(cant - lean) < 3.0
            seen += abs(lean) > 80.0 and lean * float(k) < 0.0                # a left bend: the right rail lies higher
    assert seen > 10


def test_what_prorail_does_not_have_stays_the_maps(place):
    r = place.rails
    assert any(w.track.use == "tram" for w in r.worked.tracks.values())
    assert any("131 m of railway in this square are not ProRail's" in n for n in place.notes)
    ids = {T._id("siding")[:8]}
    d = next(d for d in r.drawn.values() if any(x.split("-")[1:2] and x.split("-")[1] in ids for x in d.things))
    assert any(x.startswith("way/") for x in d.things)                       # the works' siding goes on from ProRail's
    assert not any(t for t in r.worked.tracks if t not in r.drawn and "/" not in t)


def test_nothing_is_drawn_twice(place, sample):
    total = sum(len(inside(w.line.at(np.arange(0.5, w.length, 1.0))[0], 0.0)) for i, w in place.rails.worked.tracks.items()
                if "/" not in i and i in place.rails.given)
    true = 0.0
    for name, line in sample[2].items():
        p = here(line.at(np.arange(0.5, line.length, 1.0))[0])
        true += len(inside(p, 0.0))
    assert abs(total - true - 131.0) < 25.0


def test_bridge_level_crossing_and_masts(place):
    r = place.rails
    spans = [s for d in r.drawn.values() for s in d.spans if s[2] == "bridge"]
    assert len(spans) == 2 and all(35.0 < b - a < 45.0 for a, b, *_ in spans)     # from the map
    c = [c for c in r.level_crossings if c.tags.get("ref") == "41.7"]
    assert len(c) >= 2 and all(x.source == "map" and x.tags["crossing:barrier"] == "half" for x in c)
    posts = [b for b in r.beside if b.what == "mast"]
    assert 14 < len(posts) <= 24
    for b in posts:
        assert b.track and 2.0 < off(r, np.array(b.points[:1]))[0] < 4.5
    assert {b.what for b in r.beside} >= {"mast_beam", "signal", "platform", "platform_edge"}
    assert "Railways: ProRail, CC BY 4.0" in place.credit


def test_without_prorail_nothing_changes(sample):
    a = build(None, sample[1])
    assert not a.rails.given and "ProRail" not in a.credit and not any("ProRail" in n for n in a.notes)


def test_a_square_where_prorail_has_nothing(sample):
    p = build(PR.Railway(), sample[1])
    assert p.rails.worked.tracks and not p.rails.given and any("ProRail has no track in this square" in n for n in p.notes)


def test_a_map_without_any_railway(railway, sample):
    d = dict(sample[1], elements=[e for e in sample[1]["elements"] if "railway" not in e.get("tags", {})])
    p = build(railway, d)
    assert len(p.rails.given) >= 7 and not p.warnings


def test_the_kinds_of_turnout():
    assert PR.row_of(9.0014)[0] == "NL 1:9" and PR.row_of(15)[0] == "NL 1:15"
    row, words = PR.row_of(8.0)
    assert row in ("NL 1:7", "NL 1:9") and "nearest" in words
    assert PR.row_of(0.0) == ("NL 1:9", "ProRail does not say its angle: the usual one")


def test_the_same_twice(railway, sample, place):
    b = build(PR.read(packed(sample[0]), T.LAT, T.LON), sample[1])
    assert [p for p in b.rails.net.points] == [p for p in place.rails.net.points]
    assert math.isclose(sum(w.length for w in b.rails.worked.tracks.values()),
                        sum(w.length for w in place.rails.worked.tracks.values()))


def test_a_crossover_only_the_map_has_leaves_no_stub_and_a_real_siding_stays():
    from fresing_render.core.mapdata import Thing
    ways = [PR.Track(f"t{i}", GV.Given([GV.Row(800.0, 0.0, 0.0, (-400.0, y, 0.0), (400.0, y, 0.0))]), 100.0, ("wire", 1500.0, 0.0),
                     ("", ""), "") for i, y in enumerate((0.0, 9.0))]
    rail = PR.Railway(tracks=ways)

    def line(name, p):
        p = np.array(p, float)
        return Thing(name, "rail", "rail", {"railway": "rail"}, p, tuple((name, k) for k in range(len(p)))), p
    main = [line("m0", [(-400, 0), (400, 0)]), line("m1", [(-400, 9), (400, 9)])]
    stub = line("x", [(-60, 0), (60, 9)])
    works = line("w", [(100, 9), (200, 9), (260, 30), (380, 90)])
    lines, _p, _k, _n = PR.with_map(rail, [*main, stub, works], [])
    names = [th.id for th, _q in lines]
    assert not [n for n in names if n.startswith("x")]
    assert [n for n in names if n.startswith("w")]


def test_a_platforms_openings_stay_rings_of_their_own():
    from fresing_render.core.mapdata import Thing
    hole = np.array([(0, 6), (4, 6), (4, 8), (0, 8)], float)
    edge = np.array([(-50, 3), (50, 3), (50, 11), (-50, 11)], float)
    p = np.array([(-300.0, 0.0), (300.0, 0.0)])
    from fresing_render.core import real_rails as RR
    r = RR.make([(Thing("a", "rail", "rail", {"railway": "rail"}, p, (1, 2)), p)],
                [(Thing("p", "rail_point", "platform", {"railway": "platform"}, None, (), (hole, edge)), [hole, edge])],
                (-500.0, -100.0, 500.0, 100.0), 52.0, 5.0, "NL")
    b = next(q for q in r.beside if q.what == "platform")
    assert b.area and [len(q) for q in b.rings] == [4, 4] and np.allclose(b.rings[0], edge) and np.allclose(b.points, edge)


def test_no_ground_lies_over_the_rails_at_a_bridge_where_the_ground_is_drawn_too_high(place, railway, sample):
    """The free heights are metres off here and there; ProRail's are not: a bridge's ends lay under ground (seen in a real square)."""
    a, b = next(v[:2] for v in place.rails.drawn["t1"].spans if v[2] == "bridge")
    x, y = place.rails.worked.tracks["t1"].line.at(0.5 * (a + b))[0]
    p = build(railway, sample[1], lambda X, Y: np.where(np.hypot(X - x, Y - y) < 12.0, 0.0, 9.0))      # a ditch in high ground
    r, seen = p.rails, 0
    for i, a, b, _w, _z in r.bridges:
        t = r.worked.tracks[i]
        m = np.arange(a - 10.0, b + 10.0, 1.0)
        q = t.line.at(m)[0]
        seen += len(m)
        assert (np.asarray(p.terrain.height(q[:, 0], q[:, 1]), float) < RH._z(r, i, m) - 0.02).all()
    assert seen > 100 and len(r.open) == 2
