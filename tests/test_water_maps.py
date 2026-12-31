"""Task 1035i: the waters on nasty maps (``map_faults``' own) and on twenty maps by chance – every body gets a guess, and what is
worked out for the drawing is a number everywhere. No Blender, no network."""
from __future__ import annotations

SECS = 28      # until a run has recorded it (task 1022)

import random

import numpy as np
import pytest

import test_nasty_maps as N
from fresing_render.core import terrain as T
from fresing_render.core import water as W
from fresing_render.core import water_field as F
from fresing_render.core import water_kinds as K

WILD = ["", "yes", "no", "7", "ditch;canal", "MOAT", "water", "\u200b", "x" * 300, None, 3.5, "salt", "tidal", "river"]
KEYS = ["natural", "water", "waterway", "salt", "tidal", "landuse", "leisure", "amenity", "harbour", "estuary", "place", "sport"]


def drawn(t, seed: int) -> int:
    """Every body of the ground with a water picked, by chance; returns how many had one that changes over the body."""
    r, n = random.Random(seed), 0
    for st in [s for s in t.stamps if hasattr(s, "look")]:
        stops = tuple((r.random(), r.choice(K.ORDER), r.choice((0, 0.3, 4.0))) for _ in range(r.randrange(4))) \
            if getattr(st, "KIND", "") == "river" else ()
        st.look = K.pick(r.choice(K.ORDER), r.choice((0, 0, 0.1, 3.0, 70.0)), stops=stops).text()
    w = W.sync(t)
    for b in w.bodies:
        got = F.layout(t, b, t.stamp(b.id), r.uniform(0.0, 360.0))
        assert got is not None and got[0].kind in K.KINDS
        assert F.about(t, t.stamp(b.id))
        if got[1] is not None:
            f, n = got[1], n + 1
            for a in (f.deep, f.down, f.up, f.wind, f.secchi):
                assert np.isfinite(a).all() and (a >= 0.0).all()
            assert f.deep.max() < 1.0 and f.wind.max() <= 1.0 and max(f.deep.shape[:2]) <= F.MOST + 1
    sea = F.sea_field(t, K.pick("MEDITERRANEAN"), 0.0)
    assert sea is None or np.isfinite(sea.deep).all()
    return n


def nasty(m):
    """Rivers that cross themselves, end nowhere, are one metre long; a pond like a star, a lake on the edge, one in a wood."""
    m.way([(-190, -40), (0, 0), (60, 60), (0, 90), (-20, -90), (190, -120)], **{"waterway": "river", "name": "Knot"})
    m.way([(10, 10), (10.5, 10.5)], **{"waterway": "stream"})
    m.way([(0, 0), (0, 0.2), (0, 0.4), (80, 5)], **{"waterway": "canal", "width": "1e9"})
    m.way([(-150, 100), (-60, 100), (-60, 160), (-150, 160), (-150, 100)], **{"natural": "water", "water": "pond"})
    m.way([(150, 100), (400, 100), (400, 160), (150, 160), (150, 100)], **{"natural": "water"})


def test_a_nasty_map():
    pl = N.make(nasty, ground=lambda X, Y: 0.02 * X + 0.6 * np.sin(X / 9.0) * np.cos(Y / 7.0))
    assert len(W.sync(pl.terrain).bodies) >= 2
    drawn(pl.terrain, 1)


def chance(seed: int):
    r = random.Random(seed)

    def draw(m):
        for _ in range(r.randrange(1, 4)):
            x, y = r.uniform(-190, 190), r.uniform(-190, 190)
            m.way([(x + r.uniform(-90, 90) * k, y + r.uniform(-90, 90) * k) for k in range(r.randrange(2, 6))],
                  **{"waterway": r.choice(("river", "stream", "canal", "ditch")), "width": str(r.choice((1, 3, 12, 40)))})
        for _ in range(r.randrange(0, 4)):
            x, y, s = r.uniform(-160, 160), r.uniform(-160, 160), r.uniform(2, 50)
            m.way([(x, y), (x + s, y + r.uniform(-5, 5)), (x + s, y + s), (x, y + s), (x, y)], **{"natural": "water"})
    hill, turn = r.uniform(0.0, 9.0), r.uniform(20.0, 90.0)
    return N.make(draw, ground=lambda X, Y: hill * np.sin(X / turn + seed) * np.cos(Y / turn))


@pytest.mark.parametrize("block", range(4))
def test_twenty_maps_by_chance(block):
    for seed in range(block * 5, block * 5 + 5):
        drawn(chance(seed).terrain, seed)


def test_wild_tags_and_places_always_get_a_guess():
    r = random.Random(7)
    for _ in range(1500):
        what = K.what_of({k: r.choice(WILD) for k in r.sample(KEYS, r.randrange(0, 5))})
        assert what in K.WHAT
        p = K.guess(what, country=r.choice(("NL", "", "??", "NO")), lat=r.uniform(-90, 90), lon=r.uniform(-180, 180),
                    height=r.uniform(-400, 8000), slope=r.choice((0, 0.001, 5.0)), ground=r.choice(("", "peat", "sand", "7")),
                    month=r.randrange(1, 13), area=10 ** r.uniform(0, 10), width=r.uniform(0, 900), glacier=r.random() < 0.2,
                    trees=r.random() < 0.5, flood=r.random() < 0.1, temperature=r.choice((None, -30.0, 40.0)))
        assert p.guess and K.read(p.text()).text() == p.text() and K.words(p)


def test_a_body_without_a_pick_is_left_alone():
    t = T.Terrain.new(64.0, 64.0, 1.0)
    W.add_body(t, W.Pond(outline=((-9, -9), (9, -9), (9, 9), (-9, 9)), level=-0.5, id="pond 1"))
    b = W.sync(t).bodies[0]
    assert F.layout(t, b, t.stamp("pond 1"), 0.0) is None
