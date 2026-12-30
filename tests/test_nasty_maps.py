"""Task 0863a: ten nasty made-up maps, written by someone who did not write the code. What real map data does – streets
cut in tiny pieces, knots, wrong relations, coasts with gaps, wild numbers, holes in the heights, broken files – must give a
place without faults (``map_faults``), and what is not drawn must be said. A test that fails here shows a fault of the code.

Everything is invented and lies in the open Atlantic (44 N 30 W), but for the few squares at the date line and the poles.
No Blender, no network."""

from __future__ import annotations

import gzip
import json
import math
import random
import sys
import time
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import make_test_places as made  # noqa: E402
import map_faults  # noqa: E402
from fresing_render.core import geo  # noqa: E402
from fresing_render.core import mapdata as M  # noqa: E402
from fresing_render.core import real_place as RP  # noqa: E402
from fresing_render.core import real_shapes as P  # noqa: E402
from fresing_render.core import terrain as T  # noqa: E402
from fresing_render.core import water as W  # noqa: E402

LAT, LON = made.LAT, made.LON
SIZE = 300.0                                    # m asked for: the ground really covers 384 m x 384 m, ± 192


# ------------------------------------------------------------------------------------------------------------- helpers

def answer(draw, lat=LAT, lon=LON) -> bytes:
    """The map service's answer for what ``draw(map)`` draws in metres round (lat, lon)."""
    m = made._new(1)
    draw(m)
    d = m.data()
    if (lat, lon) != (LAT, LON):
        xy = np.array(list(m.nodes))
        la, lo = geo.Local(lat, lon).ll(xy[:, 0], xy[:, 1])
        for e, a, b in zip(d["elements"], la, lo):       # (the nodes come first, in this order)
            e["lat"], e["lon"] = float(a), float(b)
    return json.dumps(d).encode()


def heights(f, size=SIZE) -> np.ndarray:
    t = T.Terrain.new(size, size, 1.0)
    X, Y = t.grid(t.whole())
    return f(X, Y)


def make(draw, ground=None, lat=LAT, lon=LON, size=SIZE, **kw):
    ground = heights(ground, size) if callable(ground) else ground
    data = draw if isinstance(draw, bytes) else answer(draw, lat, lon)
    return RP.make(M.read(data), lat, lon, size, ground=ground, grass=False, **kw)


def sq(x, y, r) -> list:
    return [(x - r, y - r), (x + r, y - r), (x + r, y + r), (x - r, y + r)]


def road(pl, name):
    return next(r for r in map_faults.roads_of(pl) if r.id == name)


def named(pl, name) -> list:
    return [r for r in map_faults.roads_of(pl) if r.id == name or r.id.startswith(name + " ")]


def said(pl) -> str:
    return " | ".join([*pl.left_out, *pl.notes, *pl.warnings]).lower()


def at(pl, x, y) -> float:
    j, i = P.Grid.of(pl.terrain).cell(x, y)
    return float(pl.terrain.h[j, i])


def body(pl, bid):
    return next(b for b in W.sync(pl.terrain).bodies if b.id == bid)


def wet(pl, x, y) -> bool:
    """Does water stand at this place – a lake, a river, or the sea (the ground under its level)?"""
    j, i = (int(v) for v in P.Grid.of(pl.terrain).cell(x, y))
    for b in W.sync(pl.terrain).bodies:
        r, c = j - b.win[0].start, i - b.win[1].start
        if 0 <= r < b.wet.shape[0] and 0 <= c < b.wet.shape[1] and b.wet[r, c]:
            return True
    return pl.sea is not None and "sea" in pl.water_areas and at(pl, x, y) < pl.sea


def wet_m2(pl) -> float:
    return sum(float(b.wet.sum()) for b in W.sync(pl.terrain).bodies) * pl.terrain.step ** 2


def crosses_itself(pl) -> list:
    out = []
    for r in map_faults.roads_of(pl):
        q = r.line().xy
        i, j, _t, _u = P.crossings(q[:-1], q[1:], q[:-1], q[1:])
        if (np.abs(i - j) > 1).any():
            out.append(r.id)
    return out


def on_top(pl, share=0.3) -> list:
    """[(road, road)]: one runs along on the other's carriageway for a good part of its length."""
    out, roads = [], map_faults.roads_of(pl)
    for a in roads:
        ln = a.line()
        xy = ln.at(np.linspace(0.0, ln.length, max(int(ln.length), 2)))[0]
        for b in roads:
            if a is not b:
                _s, o, past, _n = b.locate(xy[:, 0], xy[:, 1], far=1e9)
                if (np.abs(o) + np.maximum(past, 0) < 0.25 * b.width).mean() > share:
                    out.append((a.id, b.id))
    return out


def loose_ends(pl) -> list:
    """[(road, other)]: an end that lies on another road's carriageway and is not joined to it (two roads that carry on in
    each other share their ends: that is fine)."""
    out, roads = [], map_faults.roads_of(pl)
    for a in roads:
        for e in (0, 1):
            p = np.array(a.points[-e], float)
            if a.joins[e]:
                continue
            for b in roads:
                if b is a or any(np.abs(np.array(b.points[k]) - p).max() < 0.1 for k in (0, -1)):
                    continue
                _s, o, past, _n = b.locate(p[:1], p[1:], far=1e9)
                if abs(float(o[0])) < b.half - 0.5 and float(past[0]) <= 0:
                    out.append((a.id, b.id))
    return out


def outside(pl) -> list:
    """What of a place lies outside its ground."""
    x0, y0, x1, y1 = pl.terrain.rect
    things = [(r.id, r.line().xy) for r in map_faults.roads_of(pl)]
    things += [(s.id, np.array(s.points)) for s in pl.terrain.stamps if s.KIND == "river"]
    things += [(s.id, np.array([s.seed])) for s in pl.terrain.stamps if s.KIND == "lake"]
    things += [("bridge " + b.id, np.array(b.points)) for b in pl.bridges]
    things += [("tunnel " + b.name, np.array(b.points)) for b in pl.tunnels]
    things += [("crossing", np.array([c.at])) for c in pl.crossings]
    if pl.workshop.nodes:
        things.append(("buildings", np.array(list(pl.workshop.nodes.values()))))
    e = 1e-6
    return [n for n, q in things if q[:, 0].min() < x0 - e or q[:, 0].max() > x1 + e or q[:, 1].min() < y0 - e
            or q[:, 1].max() > y1 + e]


def wrong_facts(pl) -> list:
    """Numbers said that are not the numbers built."""
    out = []
    stamps = {s.id: s for s in pl.terrain.stamps}
    rooms = {}
    for r in pl.workshop.rooms:
        rooms.setdefault(r.name, r)
    for f in pl.facts:
        n = f.value.split()[0]
        s = stamps.get(f.piece)
        if s is not None and f.what == "width" and "drawn" not in f.words and abs(float(n) - s.width) > 0.01 * s.width:
            out.append((f.piece, "width", n, s.width))
        if s is not None and s.KIND == "lake" and f.what == "level" and abs(float(n) - s.level) > 0.006:
            out.append((f.piece, "level", n, s.level))
        r = rooms.get(f.piece)
        if r is not None and f.what == "height":
            top = float(n)
            if not (r.eaves - 0.06 <= top and (r.roof != "flat" or abs(r.eaves - top) < 0.06)):
                out.append((f.piece, "height", n, r.eaves))
    if pl.counts["guesses"] != sum(f.source == "guess" for f in pl.facts):
        out.append(("guesses", pl.counts["guesses"]))
    return out


def deck_steps(pl) -> list:
    """[(bridge, end, deck height, the road's height there)] where a road reaches a bridge's end at another height."""
    out = []
    for b in pl.bridges:
        for e in (0, -1):
            p = np.array(b.points[e])
            for r in map_faults.roads_of(pl):
                s, o, past, _n = r.locate(p[:1], p[1:], far=1e9)
                if abs(float(o[0])) <= r.half and float(past[0]) < 0.5:
                    z = float(r.z_centre(s)[0])
                    if abs(z - b.levels[e]) > 0.5:
                        out.append((b.id, r.id, round(b.levels[e], 2), round(z, 2)))
    return out


# ------------------------------------------------------------------------------------------------------- the ten maps

def tiny_pieces(m):
    """1: streets the map cuts every few metres, a mini roundabout, two lanes 9 m apart with tiny links, a way of no
    length."""
    m.street([(-180, 0), (-20, 0)], "tertiary", name="Long")
    m.street([(-20, 0), (-13, 0)], "tertiary", name="Long")
    ring = made.ring(-7, 0, 6, 12)
    ring[6] = (-13, 0)
    ring[0] = (-1, 0)
    for k in range(12):                                  # every piece of the roundabout a way of its own, about 3 m
        m.street([ring[k], ring[(k + 1) % 12]], "tertiary", junction="roundabout", oneway="yes")
    m.street([(-1, 0), (5, 0)], "tertiary", name="Long")
    m.street([(5, 0), (180, 0)], "tertiary", name="Long")
    m.street([ring[3], (-7, 90)], "residential", name="North")
    m.street([(-180, 100), (180, 100)], "primary", name="There", oneway="yes")
    m.street([(180, 109), (-180, 109)], "primary", name="Back", oneway="yes")
    for x in (-100, -7, 100):
        m.street([(x, 100), (x, 109)], "primary_link")
    m.street([(-7, 90), (-7, 100)], "residential", name="North")
    m.way([(50, 50), (50, 50)], highway="residential", name="Nothing")
    m.way([(60, 50)], highway="residential", name="Point")


def knot(m):
    """2: two dozen arms at one node, a street drawn on past its crossing by 3 m, one that crosses itself without a node,
    one drawn twice (its nodes a hand beside), streets partly on one line, one that ends 0.3 m before the next."""
    for k in range(24):
        a = 2 * math.pi * k / 24
        m.street([(-90, -90), (-90 + 70 * math.cos(a), -90 + 70 * math.sin(a))], "residential", name=f"Star {k}")
    m.street([(100, -180), (100, -100), (100, -97)], "tertiary", name="Past")
    m.street([(40, -100), (100, -100)], "residential", name="West")
    m.street([(100, -100), (180, -100)], "residential", name="East")
    m.street([(-180, 40), (-60, 40), (-60, 120), (-120, 120), (-120, 5)], "residential", name="Knot")
    m.street([(20, 20), (180, 20)], "residential", name="Twice")
    m.street([(20.1, 20.1), (180.1, 20.1)], "residential", name="Twice too")
    m.street([(0, 80), (80, 80), (180, 80)], "tertiary", name="Shared")
    m.street([(0, 80), (80, 80), (110, 180)], "residential", name="Off")
    m.street([(0, 150), (60, 150)], "tertiary", name="Bar")
    m.street([(30, 185), (30, 150.3)], "residential", name="Short of it")


def decks(m):
    """3: three bridges over each other over a railway, bridges that end on crossings, a ramp far too short, a street marked
    as lying under another with neither bridge nor tunnel, a tunnel, layers that are no numbers."""
    m.way([(-100, -190), (-100, 190)], railway="rail", layer="abc")
    for k in range(3):
        m.street([(-160, 60 + 20 * k), (-40, 100 - 20 * k)], "residential", name=f"Deck {k}", bridge="yes", layer=k + 1)
    m.street([(-40, -60), (0, -60)], "tertiary", name="Over")
    m.street([(0, -60), (60, -60)], "tertiary", name="Over", bridge="viaduct", layer=1)
    m.street([(60, -60), (76, -60)], "tertiary", name="Over end")
    m.street([(0, -150), (0, -60), (0, 20)], "secondary", name="Along")
    m.street([(76, -150), (76, -60), (76, 20)], "secondary", name="Beyond")
    m.street([(30, -190), (30, 30)], "residential", name="Low")
    m.street([(110, 100), (190, 100)], "residential", name="Ground")
    m.street([(150, 40), (150, 160)], "residential", name="Under", layer=-1)
    m.street([(100, 180), (180, 180)], "residential", name="Hole", tunnel="yes", layer=-1)


def lakes(m):
    """4: an island in a lake on an island in a lake (members in any order and direction), an outline named twice in its
    relation, one with a missing member, one that crosses itself, waters on waters, an outline that is not closed."""
    a = m.way([(-180, 20), (-20, 20), (-20, 180)])
    b = m.way([(-180, 20), (-180, 180), (-20, 180)])
    m.rel([(m.area(sq(-100, 100, 10)), "inner"), (b, "outer"), (m.area(sq(-100, 100, 60)), "inner"),
           (m.area(sq(-100, 100, 35)), "outer"), (a, "")], natural="water", water="lake", name="Rings")
    o = m.area(sq(60, 140, 30))
    m.rel([(o, "outer"), (o, "outer")], natural="water", name="Named twice")
    s = [m.way(p) for p in ([(110, 110), (180, 110)], [(180, 110), (180, 180)], [(180, 180), (110, 180)])]
    m.rel([(s[2], "outer"), (s[0], "outer"), (9999, "outer"), (s[1], "outer")], natural="water", name="A side missing")
    m.area([(-180, -120), (-100, -40), (-100, -120), (-180, -40)], natural="water", name="Crosses itself")
    m.area(sq(-30, -80, 25), natural="water")
    m.area(sq(-20, -70, 25), natural="water", water="pond")
    m.area(sq(40, -80, 2), natural="water", water="pond")
    m.way(sq(120, -80, 30), natural="water", name="Not closed")


def hillside(m):
    """5: on a slope of 2 %: a lake with a ditch in and out, a lake with houses on its shore, one with a street through."""
    m.area(sq(-110, 100, 35), natural="water", water="lake")
    m.way([(-190, 100), (0, 100)], waterway="ditch")
    m.area(sq(-110, -100, 30), natural="water", water="lake")
    m.area(m.box(-70, -100, 14, 40), building="house", name="Shore house")
    m.area(sq(100, 0, 60), natural="water", water="lake")
    m.street([(100, -190), (100, 190)], "tertiary", name="Causeway")


def rivers(m):
    """6: falling rivers with outlines – one 30 m wide whose middle line runs on for kilometres, one 160 m wide –, a wide
    one that is a line only, one drawn from its mouth to its source, one in a ring, one called as the app calls its lakes."""
    m.way([(-1500, 120), (1500, 120)], waterway="river", name="Long")
    m.area([(-1500, 105), (1500, 105), (1500, 135), (-1500, 135)], natural="water", water="river")
    m.way([(190, 60), (-190, 60)], waterway="river", name="Uphill")
    m.way([(-120, -10), (-60, -10), (-60, 30), (-120, 30), (-120, -10)], waterway="stream", name="Ring")
    m.way([(0, 20), (180, 20)], waterway="river", name="Lake", width="abc")
    m.way([(-190, -120), (190, -120)], waterway="river", name="Broad", width="160 m")


def shore(m):
    """7: a coast in pieces with its second half drawn the wrong way, an island in the sea, a pier, a house on the water,
    the sea as an area too, a river into it."""
    m.way([(-250, 0), (-100, 10), (0, 0)], natural="coastline")
    m.way([(0, 0), (90, -12), (250, 0)], natural="coastline")
    m.area(sq(-110, -100, 40), natural="coastline", place="island", name="Isle")
    m.way([(60, 20), (60, -110)], man_made="pier")
    m.area(m.box(120, -60, 24, 16), building="yes", name="On stilts")
    sea = m.area([(-250, 0), (-100, 10), (0, 0), (90, -12), (250, 0), (250, -250), (-250, -250)])
    m.rel([(sea, "outer"), (m.area(sq(-110, -100, 40)), "inner")], natural="water", water="sea")
    m.way([(-40, 190), (-40, -30)], waterway="river", name="Mouth")
    m.street([(-190, 60), (190, 60)], "tertiary", name="Front")


WILD = ("9999", "-5", "abc", "1e9", "0", "nan", "12 ft", "0.5", "1e400", "3;4")


def houses(m):
    """8: numbers nobody can build, outlines that cross themselves or have no width, parts in a building, two on one place,
    a house in a courtyard, one not closed, one at the square's edge, tanks."""
    for k, h in enumerate(WILD):
        m.area(m.box(-175 + 30 * k, 170, 12, 9), building="house", height=h)
        m.area(m.box(-175 + 30 * k, 140, 12, 9), building="house", building__levels=h)
        m.area(m.box(-175 + 30 * k, 110, 12, 9), building="house", height="8", roof__shape="gabled", roof__height=h)
    m.area([(-150, 60), (-130, 80), (-130, 60), (-150, 80)], building="yes", name="Bow")
    m.area([(-100, 60), (-60, 60), (-60, 60.05), (-100, 60.05)], building="yes", name="Thin")
    m.area(m.box(-20, 70, 20, 12), building="yes", name="Whole")
    m.area(m.box(-20, 70, 8, 8), building__part="yes", height="20")
    m.area(m.box(40, 70, 20, 12), building="yes", name="Same")
    m.area(m.box(40, 70, 20, 12), building="yes", name="Same")
    o, i = m.area(sq(-120, -40, 40)), m.area(sq(-120, -40, 12), building="yes", name="Inside")
    m.rel([(o, "outer"), (i, "inner")], building="yes", name="Block")
    m.way(m.box(0, -40, 30, 20), building="yes", name="Not closed")
    m.area(m.box(189, -40, 20, 12), building="yes", name="Edge")
    for k, h in enumerate(("9999", "-1", "")):
        m.area(made.ring(-60 + 60 * k, -130, 15, 24), man_made="storage_tank", height=h, name=f"Tank {k}")


def slope(m):
    """9: streets, a stream and a house on a slope of 30 % whose heights have a hole."""
    m.street([(-180, 0), (180, 0)], "tertiary", name="Up")
    m.street([(0, -180), (0, 0)], "residential", name="Level")
    m.street([(0, 0), (0, 180)], "residential", name="Level")
    m.way([(180, 80), (-180, 80)], waterway="stream", name="Fall")
    m.area(m.box(-40, -60, 12, 9), building="house")


def slope_ground(X, Y):
    z = 100 + 0.3 * X
    return np.where(np.hypot(X + 100, Y) < 20, np.nan, z)


def far_and_wide(m):
    """10: points at the other side of the earth, names in every script and twice, thousands of points, tags without sense."""
    r = random.Random(4)
    m.street([(-150, 100), (9.0e6, 5.0e6), (150, 60), (-9.0e6, 8.0e6)], "primary", name="Round the world")
    m.area([(0, -100), (9.0e6, -100), (0, -9.0e6)], natural="water", name="Half an ocean")
    m.way([(-150, 40), (-120, 20), (-100, -9.0e6)], barrier="hedge")
    m.street([(-190 + k * 0.1, 140 + r.uniform(-0.2, 0.2)) for k in range(3800)], "residential", name="Grüße 名前 – улица")
    m.area([(-100 + 40 * (1 + r.uniform(-0.03, 0.03)) * math.cos(k * math.pi / 2000),
             -80 + 40 * (1 + r.uniform(-0.03, 0.03)) * math.sin(k * math.pi / 2000)) for k in range(4000)], natural="water")
    for k in range(3):
        m.area(m.box(-60 + 40 * k, 0, 20, 12), building="yes", name="家 – yard")
        m.street([(-180, 170 + 6 * k), (180, 170 + 6 * k)], "service", name="Straße", width="-3", lanes="0", oneway="maybe")
    m.area(sq(100, 0, 40), landuse="no such thing")
    m.area(sq(100, 0, 20), landuse="", natural="")


def tilt(X, Y):
    return 50 - 0.02 * X


MAPS = {"tiny_pieces": (tiny_pieces, None), "knot": (knot, None), "decks": (decks, None), "lakes": (lakes, None),
        "hillside": (hillside, tilt), "rivers": (rivers, lambda X, Y: 50 - 0.03 * X), "shore": (shore, None),
        "houses": (houses, None), "slope": (slope, slope_ground), "far_and_wide": (far_and_wide, None)}
_made: dict = {}


def place(name):
    """The place of one of the ten, made once; a crash comes again in every test that asks for it."""
    if name not in _made:
        t0 = time.perf_counter()
        try:
            pl = make(MAPS[name][0], MAPS[name][1])
        except Exception as e:
            pl = e
        _made[name] = pl, time.perf_counter() - t0
    if isinstance(_made[name][0], Exception):
        raise _made[name][0]
    return _made[name][0]


# --------------------------------------------------------------------------------------------- what holds for every map

@pytest.mark.parametrize("name", MAPS)
def test_it_is_made_without_a_crash_or_a_long_wait(name):
    pl = place(name)
    assert _made[name][1] < 30.0
    assert all(isinstance(s, str) and s and "\n" not in s for s in [*pl.notes, *pl.warnings, *pl.left_out])


@pytest.mark.parametrize("name", MAPS)
def test_no_faults(name):
    assert map_faults.faults(place(name)) == []


@pytest.mark.parametrize("name", MAPS)
def test_nothing_lies_outside_and_every_number_is_the_one_built(name):
    pl = place(name)
    assert outside(pl) == [] and wrong_facts(pl) == []


@pytest.mark.parametrize("name", MAPS)
def test_no_road_crosses_itself_lies_on_another_or_ends_on_one_unjoined(name):
    pl = place(name)
    assert (crosses_itself(pl), on_top(pl), loose_ends(pl)) == ([], [], [])


@pytest.mark.parametrize("name", MAPS)
def test_roads_are_no_steeper_than_a_road_can_be(name):
    for r in map_faults.roads_of(place(name)):
        L = r.line().length
        s = np.linspace(0.0, L, max(int(L), 2))
        z = r.z_centre(s)
        assert float(np.abs(np.diff(z) / np.diff(s)).max()) < 1.5 * r.max_grade + 0.02, r.id


# ------------------------------------------------------------------------------------------------------------ streets

def test_two_streets_that_meet_with_an_arm_under_12_m_are_made():
    pl = make(lambda m: (m.street([(-100, 0), (0, 0)], "residential", name="A"),
                         m.street([(0, 0), (0, 11)], "residential", name="B")))
    assert pl.counts["road_m"] > 100


def test_a_street_drawn_3_m_past_its_crossing_is_still_joined_there():
    def draw(m):
        m.street([(0, -100), (0, 0), (0, 3)], "tertiary", name="Past")
        m.street([(-100, 0), (0, 0)], "residential", name="West")
        m.street([(0, 0), (100, 0)], "residential", name="East")
    pl = make(draw)
    assert map_faults.faults(pl, store=False) == [] and len(pl.crossings) == 1


NETS = {
    "three streets that cross 5 m apart": (
        ("primary", [(-36.1, 145.3), (-47.0, -119.4), (83.6, -136.3)]),
        ("service", [(-162.5, 37.6), (166.0, -18.8)]),
        ("service", [(148.1, 49.3), (28.6, 152.5), (-122.4, -158.9)])),
    "three streets that cross 5 m apart, all 4 m wide or more": (
        ("residential", [(-132.4, 88.4), (120.3, -36.5)]),
        ("unclassified", [(46.7, 120.0), (37.9, -103.2)]),
        ("service", [(-57.1, -85.2), (117.0, 63.1)])),
    "a street that crosses a bent one twice": (
        ("primary", [(107.3, 84.7), (105.3, -47.2), (-100.8, -148.4), (-162.9, -158.8)]),
        ("track", [(41.3, -162.7), (146.6, 134.3)]))}


@pytest.mark.parametrize("net", NETS)
def test_streets_that_cross_near_another_crossing_are_all_joined(net):
    """The smallest of some hundred random street nets (no node shared, every end 20 m or more from another street)."""
    pl = make(lambda m: [m.street(p, kind, name=f"N{k}") for k, (kind, p) in enumerate(NETS[net])])
    assert map_faults.faults(pl, store=False) == []


def test_a_street_that_crosses_itself_without_a_node_is_cut_there():
    pl = make(lambda m: m.street([(-100, 0), (60, 0), (60, 60), (0, 60), (0, -80)], "residential", name="Knot"))
    assert crosses_itself(pl) == [] and len(pl.crossings) == 1


def test_a_street_drawn_twice_is_one_street():
    def draw(m):
        m.street([(-100, 0), (100, 0)], "residential", name="A")
        m.street([(-99.9, 0.1), (100.1, 0.1)], "residential", name="A")
    pl = make(draw)
    assert on_top(pl) == [] and pl.counts["road_m"] < 210, pl.counts


@pytest.mark.parametrize("y", [0.0, 0.3])
def test_a_street_that_ends_on_another_without_a_common_node_is_joined(y):
    """Exactly on its line, and a hand before it."""
    def draw(m):
        m.street([(-100, 0), (100, 0)], "tertiary", name="A")
        m.street([(0, 90), (0, y)], "residential", name="B")
    pl = make(draw)
    assert loose_ends(pl) == [] and len(pl.crossings) == 1


def test_every_street_of_a_plain_roundabout_is_joined_to_it():
    """Four streets at 90 degrees, each sharing a node with the ring: nothing nasty at all."""
    def draw(m):
        ring = made.ring(0, 0, 12, 12)
        m.street([*ring, ring[0]], "tertiary", junction="roundabout", oneway="yes")
        for k in (0, 3, 6, 9):
            m.street([ring[k], (ring[k][0] * 8, ring[k][1] * 8)], "residential", name=f"Arm {k}")
    pl = make(draw)
    assert loose_ends(pl) == [] and sum(len(c.arms) - 1 for c in pl.crossings) == 4


# ------------------------------------------------------------------------------------------------------------ bridges

def test_a_bridge_that_ends_on_a_crossing_meets_the_streets_at_its_deck():
    """Its end is a crossing in the middle of a street that runs on: that street must be up at the deck there."""
    def draw(m):
        m.street([(-30, 0), (30, 0)], "residential", name="Over", bridge="yes", layer=1)
        m.street([(0, -150), (0, 150)], "tertiary", name="Low")
        m.street([(30, -150), (30, 0), (30, 150)], "secondary", name="Along")
    pl = make(draw)
    assert len(pl.bridges) == 1 and deck_steps(pl) == []


def test_a_ramp_too_short_for_its_bridge_is_said_or_reaches_it():
    def draw(m):
        m.street([(-150, 0), (-15, 0)], "residential", name="A")
        m.street([(-15, 0), (15, 0)], "residential", name="Over", bridge="yes", layer=1)
        m.street([(15, 0), (31, 0)], "residential", name="Ramp")
        m.street([(31, -150), (31, 0), (31, 150)], "residential", name="Cross")
        m.street([(0, -150), (0, 150)], "residential", name="Low")
    pl = make(draw)
    assert deck_steps(pl) == [] or "bridge" in said(pl) or "ramp" in said(pl), deck_steps(pl)


def test_a_street_marked_as_the_lower_one_without_a_bridge_is_joined_or_led_under():
    def draw(m):
        m.street([(-100, 0), (100, 0)], "residential", name="A")
        m.street([(0, -80), (0, 80)], "residential", name="B", layer=-1)
    assert map_faults.faults(make(draw), store=False) == []


def test_a_bridge_that_starts_on_the_street_it_crosses():
    def draw(m):
        m.street([(-150, 0), (0, 0), (150, 0)], "tertiary", name="A")
        m.street([(0, 0), (0, 60), (60, 60), (60, -60)], "residential", name="Loop", bridge="yes", layer=1)
    assert map_faults.faults(make(draw), store=False) == []


def test_bridges_stand_clear_over_each_other():
    b = {x.id: x for x in place("decks").bridges}
    z = [min(b[f"Deck {k}"].levels) for k in range(3)]
    assert z[0] > 6.0 and z[1] - z[0] > 5.0 and z[2] - z[1] > 5.0
    assert [t.name for t in place("decks").tunnels] == ["Hole"] and "tunnels" in place("decks").left_out


# ------------------------------------------------------------------------------------------------------------- waters

def test_water_is_where_the_map_has_it_and_islands_are_dry():
    pl = place("lakes")
    assert wet(pl, -170, 100) and not wet(pl, -150, 100) and wet(pl, -125, 100) and not wet(pl, -100, 100)
    assert wet(pl, 145, 145) and wet(pl, -170, -80) and wet(pl, -110, -80) and not wet(pl, -140, -50)
    assert wet(pl, -40, -90) and wet(pl, -10, -60)
    assert "past the edge" in said(pl) and "waters under" in said(pl)


def test_a_lake_named_twice_in_its_relation_is_there():
    def draw(m):
        o = m.area(sq(0, 0, 60))
        m.rel([(o, "outer"), (o, "outer")], natural="water")
    assert wet(make(draw), 0, 0)


@pytest.mark.parametrize("tags", [dict(natural="water"), dict(building="yes"), dict(landuse="forest")])
def test_an_outline_that_is_not_closed_is_drawn_or_said(tags):
    def draw(m):
        m.way(sq(0, 0, 25), **tags)
        m.street([(-100, 80), (100, 80)], "residential", name="A")
    m = M.read(answer(draw))
    pl = make(draw)
    assert len(m.things) == 2 or m.notes or pl.left_out, "it is gone without a word"


def test_a_ditch_out_of_a_lake_does_not_empty_it_over_the_country():
    def draw(m):
        m.area(sq(0, 0, 35), natural="water", water="lake")
        m.way([(0, 0), (190, 0)], waterway="ditch")
    pl = make(draw, lambda X, Y: 50 - 0.01 * X)
    assert wet_m2(pl) < 1.5 * 70 * 70, f"{wet_m2(pl):.0f} m2 under water, the map has {70 * 70}"


def test_a_canal_through_a_lake_does_not_empty_it_over_the_country():
    def draw(m):
        m.area(sq(0, 0, 35), natural="water", water="lake")
        m.way([(-190, 0), (190, 0)], waterway="canal")
    assert map_faults.faults(make(draw, lambda X, Y: 50 - 0.01 * X), store=False) == []


def test_a_house_on_the_shore_does_not_empty_the_lake():
    def draw(m):
        m.area(sq(0, 0, 30), natural="water", water="lake")
        m.area(m.box(40, 0, 14, 40), building="house")
    pl = make(draw, lambda X, Y: 50 - 0.05 * X)
    assert map_faults.faults(pl, store=False) == []


def test_a_street_through_a_lake_leaves_water_on_both_sides():
    def draw(m):
        m.area(sq(0, 0, 60), natural="water", water="lake")
        m.street([(0, -150), (0, 150)], "tertiary", name="Causeway")
    pl = make(draw)
    assert wet(pl, -40, 0) and wet(pl, 40, 0)


def test_a_falling_river_is_as_wide_as_the_map_draws_it():
    """Its middle line runs on outside the square, as a river's line always does."""
    def draw(m):
        m.way([(-1500, 0), (1500, 0)], waterway="river", name="Long")
        m.area([(-1500, -15), (1500, -15), (1500, 15), (-1500, 15)], natural="water", water="river")
    pl = make(draw, lambda X, Y: 20 - 0.03 * X)
    r = next(s for s in pl.terrain.stamps if s.KIND == "river")
    assert 24 < r.width < 36, f"{r.width:.1f} m wide, the map has 30 m"


@pytest.mark.parametrize("how", ["outline", "line"])
def test_a_wide_river_is_drawn_or_said(how):
    def draw(m):
        m.way([(-190, 0), (190, 0)], waterway="river", name="Broad", **({"width": "170"} if how == "line" else {}))
        if how == "outline":
            m.area([(-250, -85), (250, -85), (250, 85), (-250, 85)], natural="water", water="river")
    pl = make(draw, (lambda X, Y: 20 - 0.03 * X) if how == "outline" else None)
    assert wet(pl, 0, 0) or "river" in said(pl) or "water" in said(pl), "a river 170 m wide is gone without a word"


def test_a_river_drawn_uphill_does_not_hang_in_the_air():
    def draw(m):
        m.way([(-190, 0), (190, 0)], waterway="river", name="Up")
    pl = make(draw, lambda X, Y: 20 + 0.1 * X)
    r = next(s for s in pl.terrain.stamps if s.KIND == "river")
    q = np.array(r.points)
    over = max(z - 0.1 * x for x, z in zip(q[:, 0], r.levels))        # (the picked point's ground is 0)
    assert over < 2.0 or "uphill" in said(pl), f"its water stands {over:.0f} m over the ground"


def test_a_river_with_the_name_of_a_lake():
    """The app names its lakes "lake 1", "lake 2" …: a street or river of that name must not stop the project's opening."""
    def draw(m):
        m.area(sq(-80, 0, 30), natural="water")
        m.way([(50, -190), (50, 190)], waterway="river", name="lake 1")
    pl = make(draw)
    assert map_faults.faults(pl, store=False) == []
    T.from_store(pl.to_data()["terrain"])


def test_the_sea_lies_right_of_its_coast_and_the_island_in_it_is_dry():
    pl = place("shore")
    assert wet(pl, 0, -150) and wet(pl, 0, -40) and wet(pl, 170, -100) and wet(pl, -170, -100)
    assert not wet(pl, 0, 120) and not wet(pl, -110, -100)
    assert wet(pl, 60, -60) and len(pl.raw.jetties) == 1     # the narrow pier stands on piles over the water (task 1015a)
    assert road(pl, "Front").line().length > 370


@pytest.mark.parametrize("coast", [[[(-250, 0), (0, 5)]], [[(-250, 0), (-30, 0)], [(30, 0), (250, 0)]],
                                   [[(-250, 0), (0, 0)], [(250, 0), (0, 0)]]])
def test_a_coast_that_ends_has_a_gap_or_turns_round_is_said(coast):
    pl = make(lambda m: [m.way(p, natural="coastline") for p in coast])
    assert map_faults.faults(pl) == [] and "coast line" in said(pl)


def test_a_coast_drawn_backwards_does_not_drown_a_hill_without_a_word():
    pl = make(lambda m: m.way([(250, 0), (-250, 0)], natural="coastline"), lambda X, Y: np.maximum(0.2 * Y, -2.0) + 3.0)
    assert not wet(pl, 0, 150) or "coast" in said(pl), "the sea lies where the ground is 30 m high"


# ---------------------------------------------------------------------------------------------------------- buildings

def test_wild_numbers_give_buildings_that_can_stand():
    pl = place("houses")
    assert all(1.0 < r.eaves <= 60.0 for r in pl.workshop.rooms)
    f = {x.piece: x for x in pl.facts if x.what == "height"}
    tall = [x for x in f.values() if float(x.value.split()[0]) > 55]
    assert tall and all("the most the tool builds" in x.words for x in tall if x.piece.startswith("House"))
    assert f["Tank 1"].source == f["Tank 2"].source == "guess" and float(f["Tank 1"].value.split()[0]) <= 20


def test_a_tank_drawn_lower_than_the_map_says_is_said():
    f = next(x for x in place("houses").facts if x.piece == "Tank 0" and x.what == "height")
    assert f.source != "map" or "drawn" in f.words, (f.value, f.source, f.words, "the map says 9999 m")


def test_a_building_in_a_courtyard_is_drawn_or_said():
    def draw(m):
        o, i = m.area(sq(0, 0, 40)), m.area(sq(0, 0, 15), building="yes", name="Inside")
        m.rel([(o, "outer"), (i, "inner")], building="yes", name="Block")
    pl = make(draw)
    names = {r.name.split(" ")[0] for r in pl.workshop.rooms}
    assert "Inside" in names or any("building" in k for k in pl.left_out), f"only {sorted(names)}, nothing said"


def test_what_is_no_building_is_said():
    pl = place("houses")
    out = pl.left_out
    assert out["buildings too small"][0] >= 1 and out["buildings on another building"][0] == 1
    assert out["buildings cut by the square's edge"][0] == 1


# ------------------------------------------------------------------------------------------------- heights with holes

def test_a_hole_in_the_heights_is_filled_from_its_rim_not_with_a_table_mountain():
    pl = make(lambda m: m.street([(-150, 120), (150, 120)], "residential", name="A"), slope_ground)
    step = max(float(np.abs(np.diff(pl.terrain.base, axis=k)).max()) for k in (0, 1))
    assert step < 6.0, f"a cliff of {step:.0f} m on a slope of 0.3 m per metre"


def test_a_hole_in_the_heights_is_said():
    pl = make(lambda m: m.street([(-150, 120), (150, 120)], "residential", name="A"), slope_ground)
    assert "height" in said(pl) or "hole" in said(pl)


def test_heights_without_one_number_are_refused():
    with pytest.raises(RP.PlaceError):
        make(lambda m: m.street([(0, 0), (50, 0)], "residential"), lambda X, Y: X * np.nan)


@pytest.mark.parametrize("value", [1e30, 1e300, np.inf, -np.inf])
def test_heights_of_no_planet_are_refused_or_filled(value):
    def ground(X, Y):
        z = 10.0 + 0 * X
        z[190:195, 190:195] = value
        return z
    try:
        with np.errstate(all="ignore"):
            pl = make(lambda m: m.street([(-150, 60), (150, 60)], "residential"), ground)
            got = map_faults.faults(pl)
    except RP.PlaceError:
        return
    assert got == []


# ------------------------------------------------------------------------------------------------- odd places on earth

@pytest.mark.parametrize("lat, lon", [(0.0, 180.0), (0.0, -180.0), (-17.0, 179.9995), (89.9995, 10.0), (90.0, 0.0), (-90.0, 0.0),
                                      (85.0, -179.9999), (0.0, 0.0)])
def test_the_date_line_and_the_poles(lat, lon):
    def draw(m):
        m.street([(-150, 0), (150, 0)], "residential", name="A")
        m.area(sq(60, 60, 15), natural="water")
        m.area(m.box(-60, 60, 20, 12), building="yes")
    pl = make(draw, lat=lat, lon=lon)
    assert map_faults.faults(pl) == [] and pl.counts["buildings"] == 1 and wet(pl, 60, 60)
    assert abs(pl.counts["road_m"] - 300) <= 1


@pytest.mark.parametrize("lat, lon", [(0.0, 180.0), (-17.0, 179.9995), (52.0, -179.9995)])
def test_the_square_to_ask_for_at_the_date_line_is_not_the_whole_earth(lat, lon):
    s, w, n, e = RP.box_of(lat, lon, 300, 300)
    assert n - s < 0.01 and (e - w) % 360.0 < 0.02, f"asks the map for {w:.4f} … {e:.4f}: {e - w:.0f} degrees"


# ------------------------------------------------------------------------------------------------------- broken files

def test_a_file_cut_anywhere_gives_a_map_or_one_plain_sentence():
    d = json.loads(answer(lakes))
    raw = json.dumps(d).encode()
    xml = ['<?xml version="1.0" encoding="UTF-8"?><osm version="0.6">']
    for e in d["elements"]:
        tags = "".join(f'<tag k="{k}" v="{v}"/>' for k, v in e.get("tags", {}).items())
        if e["type"] == "node":
            xml.append(f'<node id="{e["id"]}" lat="{e["lat"]!r}" lon="{e["lon"]!r}">{tags}</node>')
        elif e["type"] == "way":
            xml.append(f'<way id="{e["id"]}">' + "".join(f'<nd ref="{n}"/>' for n in e["nodes"]) + tags + "</way>")
    xml = "\n".join(xml + ["</osm>"]).encode()
    r = random.Random(7)
    for data in (raw, xml, gzip.compress(raw)):
        for _ in range(60):
            n = r.randrange(1, len(data) - 1)
            try:
                m = M.read(data[:n])
            except M.MapError as e:
                assert 10 < len(str(e)) < 300 and "\n" not in str(e)
            else:
                assert m.notes, n


def test_garbage_in_every_field_of_the_answer():
    d = json.loads(answer(lambda m: (lakes(m), decks(m))))
    odd = [None, True, 5, -1, 1e300, "x", "", [], {}, [None], "12", 12.5, 10 ** 30, {"a": 1}, [[1]], "\u0000", "1e400"]
    r = random.Random(11)
    for n in range(12):
        els = json.loads(json.dumps(d["elements"]))
        for e in r.sample(els, len(els) // 6):
            k = r.choice(list(e))
            if isinstance(e[k], (list, dict)) and e[k] and r.random() < 0.7:
                inner = e[k]
                j = r.randrange(len(inner)) if isinstance(inner, list) else r.choice(list(inner))
                inner[j] = r.choice(odd)
            else:
                e[k] = r.choice(odd)
        els += [r.choice(odd) for _ in range(5)]
        try:
            m = M.read(json.dumps({"elements": els, "remark": r.choice(odd), "osm3s": r.choice(odd)}).encode())
            assert m.notes
            if n < 3:
                RP.make(m, LAT, LON, SIZE, grass=False)
        except (M.MapError, RP.PlaceError) as e:
            assert "\n" not in str(e)


def test_names_in_every_script_come_through_and_none_twice():
    pl = place("far_and_wide")
    ids = [r.id for r in map_faults.roads_of(pl)]
    assert "Grüße 名前 – улица" in ids and len(ids) == len(set(ids)) and len(named(pl, "Straße")) >= 3
    assert "'no such thing'" in said(pl)
    assert wet(pl, 100, -150) and wet(pl, -100, -80)
    json.dumps(pl.to_data(), ensure_ascii=False).encode("utf-8")


def test_a_name_with_half_a_letter_can_be_saved():
    """JSON may hold half of a two-part letter; a project's text is written as UTF-8."""
    d = json.loads(answer(lambda m: m.street([(-100, 0), (100, 0)], "residential", name="XY")))
    raw = json.dumps(d).replace('"XY"', '"Caf\\ud83d"').encode()
    pl = make(raw)
    for r in map_faults.roads_of(pl):
        r.id.encode("utf-8")
