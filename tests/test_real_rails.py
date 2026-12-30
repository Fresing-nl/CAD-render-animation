"""The railway of a real place: from the map's lines to tracks (task 0906a, ``core/real_rails.py``)."""

import json
import math
import random

import numpy as np
import pytest
import rail_maps as RM
from rail_maps import T

from fresing_render.core import rail_line as L
from fresing_render.core import rail_make as MK
from fresing_render.core import rail_net as N
from fresing_render.core import rail_types as RT
from fresing_render.core import real_rails as RR
from fresing_render.core import real_tables as TB

WRONG = ("overlap", "end", "crossing", "close", "height")      # what a net from a map must never say of itself


def shape(p):
    return RT.POINTS[p.row].shape


def off(line, q):
    return RR._off(line, np.asarray(q, float))


@pytest.fixture(scope="module")
def made():
    return {n: RM.rails(json.loads((T.FOLDER / f"{n}.json").read_text(encoding="utf-8")), T.SIZE[n],
                        "DE" if n == "yard" else "NL", (lambda x, y: np.ones(np.shape(x), bool)) if n == "port" else None)
            for n in T.NAMES}


@pytest.mark.parametrize("name", T.NAMES)
def test_the_samples_are_what_the_maker_writes(name):
    assert json.loads((T.FOLDER / f"{name}.json").read_text(encoding="utf-8")) == json.loads(json.dumps(T.made(name)))


@pytest.mark.parametrize("name", T.NAMES)
def test_every_track_lies_where_it_really_lay(made, name):
    """The invented map was drawn, with half a metre of error, from a net that is known: the tracks come out where they lay."""
    r, true = made[name], N.work(T.truth(name))
    half = T.SIZE[name] / 2
    lines = [w.line for i, w in r.worked.tracks.items() if "/" not in i]
    far = []
    for i, w in true.tracks.items():
        if "/" in i:
            continue
        q = w.line.at(np.arange(5.0, w.length - 5.0, 10.0))[0]
        q = q[(np.abs(q) < half - 45.0).all(1)]
        if len(q):
            far.append(np.min([off(ln, q) for ln in lines], 0))
    far = np.concatenate(far)
    assert far.mean() < 0.35 and np.quantile(far, 0.95) < 1.2 and far.max() < 3.2, (far.mean(), far.max())


@pytest.mark.parametrize("name", T.NAMES)
def test_a_net_from_a_map_is_sound(made, name):
    r = made[name]
    w = N.work(N.from_text(N.to_text(r.net)))              # only choices are kept, and they give the same again
    bad = [p.words for p in w.problems if p.kind in WRONG or "apart" in p.words or "without a crossing" in p.words]
    assert not bad, bad
    assert max(d.off for d in r.drawn.values()) < 3.2
    for i, d in r.drawn.items():
        assert i in w.tracks and d.things, i


def test_the_turnouts_are_joined_as_in_the_real_net(made):
    want = {"country": 5, "station": 20, "yard": 19, "port": 5}        # (those inside the square)
    for name, n in want.items():
        got = [p for p in made[name].net.points if shape(p) == "simple"]
        assert len(got) == n, name
        used = [e.partition(":")[0] for t in made[name].net.tracks for e in (t.start, t.end)]
        for p in got:
            assert p.id in used, (name, p.id)
    yard = made["yard"]
    assert sorted(p.row for p in yard.net.points if shape(p) != "simple") == \
        ["buffer"] * 6 + ["derailer", "double slip 1:9", "turntable"]
    assert sum("d1" in (t.start, t.end) for t in yard.net.tracks) == 5
    assert sum(p.row == "buffer" for p in made["station"].net.points) == 2


def test_tracks_side_by_side_are_exactly_parallel(made):
    r = made["station"]
    by = {w.track.name: w for w in r.worked.tracks.values()}
    for a, b in (("Track 3", "Track 4"), ("Track 7", "Track 8")):
        p = by[a].line.at(np.linspace(0.35, 0.65, 9) * by[a].length)[0]
        o = by[b].line.locate(p[:, 0], p[:, 1])[1]
        assert np.ptp(o) < 1e-6 and 3.9 < abs(o[0]) < 4.3


def test_where_every_number_comes_from(made):
    for name, r in made.items():
        for piece, what, value, source, words, _thing in r.facts:
            assert source in ("map", "guess") and what and value and words, (name, piece)
        has = {(f[0], f[1]) for f in r.facts}
        for t in r.net.tracks:
            if t.id in r.drawn and (t.id, "use") not in has:
                assert any(t.id in ids for ids in [*r.drawn]), t.id
        for p in r.net.points:
            assert any(f[0] == p.id for f in r.facts), (name, p.id, p.row)
    use = {f[0]: f for f in made["country"].facts if f[1] == "use"}
    assert {f[2] for f in use.values()} == {"Main line", "Side line", "Yard"}
    assert any("average" in n and "from the map's line" in n for n in made["port"].notes)


def test_what_is_left_out_is_named(made):
    left = made["country"].left_out
    assert any("abandoned" in k for k in left) and any("construction" in k for k in left)
    port = made["port"]
    assert "metro tunnels" in port.left_out and len(port.tunnels) == 1
    assert any("disused" in k for k in port.left_out)


def test_signals_platforms_and_crossings_know_their_track(made):
    r = made["country"]
    assert {b.tags["ref"] for b in r.of("signal")} == {"S2", "S3"}
    assert all(b.track in r.worked.tracks for b in r.beside)
    assert [b.tags["railway:position"] for b in r.of("milestone")] == ["12.4"]
    farm = [c for c in r.level_crossings if c.name == "Farm Lane"]
    assert len(farm) == 2 and all(c.source == "map" and c.tags["crossing:barrier"] == "half" for c in farm)
    paths = [c for c in r.level_crossings if c.foot]
    assert len(paths) == 3
    mill = [q for q in r.passes if q.name == "Mill Road"]
    assert len(mill) == 3 and all(q.over for q in mill)
    assert [q.over for q in r.passes if q.name == "High Bridge Road"] == [False] * len([
        q for q in r.passes if q.name == "High Bridge Road"]) != []


def test_the_same_map_gives_the_same_tracks_in_any_order():
    data = json.loads((T.FOLDER / "country.json").read_text(encoding="utf-8"))
    one = RM.rails(data)

    def mixed(things):
        random.Random(4).shuffle(things)
        return things
    two = RM.rails(data, change=mixed)
    assert N.to_text(one.net) == N.to_text(two.net)
    assert one.notes == two.notes


def test_the_tracks_can_be_changed_by_hand_afterwards(made):
    net = made["country"].net
    long = max((w for i, w in made["country"].worked.tracks.items() if "/" not in i), key=lambda w: w.length)
    p = long.line.side(500.0, 30.0)
    more, pid, tid = MK.branch(net, long.id, 380.0, [tuple(p)], use="industry")
    assert N.work(more).tracks[tid].length > 100.0
    assert len(more.tracks) == len(net.tracks) + 1


# ------------------------------------------------------------------------------------------------------------ little maps

def line(m, *pts, **tags):
    m.way(list(pts), **{**RM.RAIL, **tags})


def test_two_tracks_that_cross_get_a_crossing():
    m = RM.new()
    line(m, (-400, 0), (0, 0), (400, 0))
    line(m, (-200, -200), (0, 0), (200, 200))
    m.node((0, 0), railway="railway_crossing")
    r = RM.rails(m)
    assert [p.row for p in r.net.points if shape(p) == "diamond"] == ["diamond"]
    assert len(r.net.tracks) == 2


def test_a_scissors_and_a_plain_pair():
    m = RM.new()
    line(m, (-450, 0), (-60, 0), (60, 0), (450, 0), usage="main")
    line(m, (-450, 4.5), (-60, 4.5), (60, 4.5), (450, 4.5), usage="main")
    line(m, (-60, 0), (0, 2.25), (60, 4.5), service="crossover")
    r = RM.rails(m)
    assert sorted(shape(p) for p in r.net.points) == ["buffer"] * 4 + ["simple", "simple"]
    link = next(t for t in r.net.tracks if t.start and t.end)
    a, b = (r.net.point(e) for e in (link.start, link.end))
    assert a.row == b.row and a.on != b.on
    assert not [p for p in N.work(r.net).problems if p.kind in WRONG]


def test_a_wye_and_a_track_that_only_touches():
    m = RM.new()
    line(m, (-450, 0), (0, 0), (450, 0))
    line(m, (0, 0), (5, 100), (6, 300))                    # square to it: no turnout leads there
    r = RM.rails(m)
    assert not [p for p in r.net.points if shape(p) == "simple"] and len(r.net.tracks) == 2
    assert any("too sharp an angle" in n for n in r.notes)


@pytest.mark.parametrize("what", ["turntable", "traverser"])
def test_a_turntable_and_a_traverser(what):
    m = RM.new()
    line(m, (-300, 0), (-20, 0), (0, 0), service="yard")
    for a in (-25, 0, 25) if what == "turntable" else ():
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        line(m, (0, 0), (70 * c, 70 * s), service="yard")
    if what == "traverser":
        for y in (-5, 0, 5):
            line(m, (9, y), (80, y), service="yard")
        m.area([(-9.5, -10), (9.5, -10), (9.5, 10), (-9.5, 10)], railway="traverser")
    else:
        m.node((0, 0), railway="turntable")
    r = RM.rails(m)
    t = [p for p in r.net.points if p.row == what]
    assert len(t) == 1 and sum(t[0].id in (k.start, k.end) for k in r.net.tracks) == 4
    assert not [p for p in N.work(r.net).problems if p.kind in WRONG]


def test_a_ring_with_a_way_in():
    m = RM.new()
    pts = [(200 * math.cos(a), 200 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 49)[:-1]]
    line(m, *pts, pts[0])
    line(m, pts[12], (-60, 203), (-120, 212), (-300, 260))
    r = RM.rails(m)
    ring = [t for t in r.net.tracks if t.closed]
    assert len(ring) == 1 and len(r.net.tracks) == 2
    assert abs(r.worked.tracks[ring[0].id].length - 2 * math.pi * 200) < 8.0
    assert sum(shape(p) == "simple" for p in r.net.points) == 1


def test_the_kinds_of_track_come_from_the_map():
    m = RM.new()
    line(m, (-400, -100), (400, -100), gauge=1000)
    line(m, (-400, 0), (400, 0), usage="main", highspeed="yes", maxspeed=300)
    line(m, (-400, 100), (400, 100), railway="narrow_gauge", gauge=760)
    line(m, (-400, 200), (400, 200), gauge="1668")
    line(m, (-400, 300), (400, 300), usage="industrial", service="spur")
    r = RM.rails(m)
    got = {round(w.line.at(100.0)[0][1], -2): w for i, w in r.worked.tracks.items() if "/" not in i}
    assert round(got[-100].gauge, 3) == 1.0 and got[0].track.use == "high_speed"
    assert round(got[100].gauge, 2) == 0.76 and round(got[200].gauge, 3) == 1.668
    assert got[300].track.use == "industry"


def test_miles_an_hour_and_a_speed_no_bend_is_made_for():
    m = RM.new()
    line(m, (-400, 0), (400, 0), maxspeed="60 mph")
    line(m, *[(300 * math.sin(a), -350 + 300 * (1 - math.cos(a))) for a in np.linspace(-1.2, 1.2, 25)], maxspeed=160)
    r = RM.rails(m, country="GB")
    by = sorted(w.speed for i, w in r.worked.tracks.items() if "/" not in i)
    assert by[1] == pytest.approx(96.6, abs=0.5) and by[0] < 90
    assert any(f[1] == "speed" and "made for less" in f[4] for f in r.facts)


def test_which_country():
    assert TB.country_of(52.09, 5.11) == ("NL", True) and TB.country_of(44.0, -30.0)[0] == ""
    m = RM.new()
    line(m, (-400, 0), (400, 0), operator="ProRail")
    assert RM.rails(m, country=None).country == "NL"
    m = RM.new()
    line(m, (-400, 0), (400, 0))
    r = RM.rails(m, country=None)
    assert r.country == "" and any("no row of its own" in n for n in r.notes)
    with pytest.raises(L.RailError):
        RM.rails(m, country="XX")


def test_two_lines_in_one_way():
    """An older map draws one line and says ``tracks=2``."""
    m = RM.new()
    line(m, (-400, 0), (400, 0), usage="main", tracks=2)
    r = RM.rails(m)
    assert len(r.net.tracks) == 2


def test_nothing_and_next_to_nothing():
    r = RM.rails(RM.new())
    assert not r.net.tracks and r.metres == 0.0 and not r.worked.tracks
    m = RM.new()
    line(m, (0, 0), (3, 0))
    line(m, (900, 900), (990, 990))
    r = RM.rails(m)
    assert len(r.net.tracks) <= 1


@pytest.mark.parametrize("family", ["rail", "tram"])
def test_a_turning_loop_comes_back_to_its_own_track(family):
    """A balloon: the track runs into a circle and comes back to itself."""
    R, a = (220.0, math.radians(8)) if family == "rail" else (22.0, math.radians(20))
    d = R / math.sin(a)
    m = RM.new()
    b = np.linspace(-0.5 * math.pi - a, 0.5 * math.pi + a, 25)
    circle = [(d + R * math.cos(v), R * math.sin(v)) for v in b]
    line(m, (-700, 0), (-300, 0), (0, 0), *circle, (0, 0), railway=family)
    r = RM.rails(m, 3000.0)
    assert not [p for p in N.work(r.net).problems if p.kind in WRONG]
    assert max(v.off for v in r.drawn.values()) < 12.0
    assert sum(shape(p) == "simple" for p in r.net.points) == 1, r.notes
    assert not [p for p in r.net.points if shape(p) == "diamond"]


def test_wire_voltage_and_gauge_are_handed_on():
    m = RM.new()
    line(m, (-400, 0), (400, 0), electrified="contact_line", voltage="1500", frequency="0")
    line(m, (-400, 50), (400, 50), electrified="rail", voltage="750")
    line(m, (-400, 100), (400, 100), electrified="no")
    m.way([(-400, 150), (400, 150)], railway="rail", electrified="contact_line", voltage="15000", frequency="16.7")
    r = RM.rails(m)
    got = {round(float(r.worked.tracks[i].line.at(100.0)[0][1]), -1): d.power for i, d in r.drawn.items()}
    assert got == {0: ("wire", 1500.0, 0.0), 50: ("third rail", 750.0, 0.0), 100: ("none", 0.0, 0.0),
                   150: ("wire", 15000.0, 16.7)}
    assert sorted(f[3] for f in r.facts if f[1] == "gauge") == ["guess", "map", "map", "map"]
    assert r.summary.startswith("4 tracks (3.2 km), 1,500 V overhead line, 750 V third rail, 15,000 V 16.7 Hz overhead line")
