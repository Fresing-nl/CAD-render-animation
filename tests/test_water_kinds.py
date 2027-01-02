"""Task 1035i: the waters' rules (``core/water_kinds``, ``core/water_field``) – no Blender. What each water looks like follows from
what is in it, so the tests ask for what one sees: which colour, how far down, no line where two meet."""
from __future__ import annotations

SECS = 2      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

from fresing_render.core import water_kinds as K


def hue(c):
    r, g, b = c
    return "blue" if b >= max(r, g) else "green" if g >= r else "brown"


def test_every_water_is_as_clear_as_such_waters_are_measured():
    assert len(K.KINDS) >= 18 and K.ORDER[0] == "SPRING"
    for k in K.KINDS.values():
        o = K.pick(k.id).optics()
        assert k.clear[0] <= o.secchi <= k.clear[1], (k.id, o.secchi)
        assert k.bed in K.BEDS and k.title and k.what
        assert all(0.0 < c < 0.6 for c in o.deep) and all(0.0 < c <= 1.0 for c in o.glow)
        assert all(c > 0.0 for c in o.down + o.up)


@pytest.mark.parametrize("kind, want", [("OCEAN", "blue"), ("MEDITERRANEAN", "blue"), ("SPRING", "blue"), ("NORTH_SEA", "green"),
                                        ("ALPINE", "green"), ("FJORD", "green"), ("ALGAE", "green"), ("GLACIER", "green"),
                                        ("PEAT", "brown"), ("FLOOD", "brown"), ("ESTUARY", "brown")])
def test_the_deep_colour(kind, want):
    assert hue(K.pick(kind).optics().deep) == want


def test_white_sand_turns_shallow_water_turquoise_by_itself():
    o = K.pick("LAGOON").optics()
    r, g, b = K.seen(o, K.BEDS["white sand"], 3.0)
    assert g > 2.0 * r and b > 1.5 * r and g > 0.15                             # turquoise and bright
    dark = K.seen(o, K.BEDS["weed"], 3.0)
    assert sum(dark) < 0.3 * (r + g + b)                                        # the same water over weed: dark
    deep = K.seen(o, K.BEDS["white sand"], 60.0)
    assert deep == pytest.approx(o.deep, abs=0.003) and hue(deep) == "blue"
    assert K.seen(o, K.BEDS["white sand"], 0.0) == pytest.approx(K.BEDS["white sand"])


def test_the_bed_goes_out_of_sight_steadily_and_never_gets_brighter_than_it_is():
    for k in K.KINDS.values():
        o = K.pick(k.id).optics()
        d = np.linspace(0.0, 1.5 * K.bed_shows_to(o), 60)
        t = K.left(o, d)
        assert (np.diff(t, axis=0) <= 1e-12).all() and t.max() <= 1.0
        assert K.left(o, K.bed_shows_to(o)).max() == pytest.approx(0.02, rel=1e-6)
        assert (K.left(o, 1.0, 0.4) <= K.left(o, 1.0)).all()                    # at a slant one sees less far


@pytest.mark.parametrize("kind", ["LAGOON", "PEAT", "RIVER", "OCEAN", "POOL", "PINK"])
@pytest.mark.parametrize("metres", [0.05, 0.4, 2.0, 9.0, 40.0])
def test_a_typed_clarity_is_what_comes_out(kind, metres):
    assert K.pick(kind, metres).optics().secchi == pytest.approx(metres, rel=0.02)


def test_clearer_than_water_can_be():
    assert K.pick("OCEAN", 500.0).clear == K.CLEAREST
    assert K.with_clarity(K.Stuff(algae=1.0), 1e9) in (K.PURE,) or K.optics(K.with_clarity(K.Stuff(algae=1.0), 1e9)).secchi > 60.0


def test_a_map_of_points_is_the_same_as_one_by_one():
    v = [k.stuff.values() for k in K.KINDS.values()]
    deep, down, up, clear = K.many(v + v)
    for i, k in enumerate(list(K.KINDS.values()) * 2):
        o = K.optics(k.stuff)
        assert deep[i] == pytest.approx(o.deep, rel=0.02) and clear[i] == pytest.approx(o.secchi, rel=0.02)
        assert down[i] == pytest.approx(o.down, rel=0.03) and up[i] == pytest.approx(o.up, rel=0.03)


def test_a_brown_river_goes_into_a_blue_sea_without_a_line():
    """From above, along a line across the fan and one out to sea: between two points 1 m apart the colour never jumps."""
    sea, river = np.array(K.pick("MEDITERRANEAN").stuff().values()), np.array(K.pick("FLOOD").stuff().values())
    x, y = np.arange(-80.0, 80.5, 1.0), np.arange(1.0, 321.0, 1.0)
    X, Y = np.meshgrid(x, y)
    share = K.plume(X, Y, (0.0, 0.0), (0.0, 1.0), 16.0, seed=3)
    assert share.shape == X.shape and 0.0 <= share.min() and share.max() <= 1.0
    assert share[2, 80] > 0.9 and share[2, 0] < 0.01 and share[-1].max() < 0.40
    deep = K.many(K.blend(sea, river, share))[0].reshape(X.shape + (3,))
    eye = np.power(deep, 1.0 / 2.2)                                             # as bright as it looks
    whole = np.abs(eye[2, 80] - eye[2, 0]).max()
    for way in (0, 1):                                                          # (right at the mouth the banks still stand beside it)
        assert np.abs(np.diff(eye, axis=way)).max() < 0.40 * whole
        assert np.abs(np.diff(eye[30:], axis=way)).max() < 0.25 * whole
    reach = y[(share.max(axis=1) > 0.5)].max()
    assert 20.0 < reach < 320.0                                                 # "over tens of metres"
    assert (share == K.plume(X, Y, (0.0, 0.0), (0.0, 1.0), 16.0, seed=3)).all()


def test_one_river_from_clear_to_dark():
    p = K.pick("SPRING", stops=((0.5, "RIVER", 1.4), (1.0, "PEAT", 0.0)))
    v = K.along(p, np.linspace(0.0, 1.0, 101))
    clear = K.many(v)[3]
    assert clear[0] == pytest.approx(K.pick("SPRING").optics().secchi, rel=0.05)
    assert clear[50] == pytest.approx(1.4, rel=0.05) and clear[-1] == pytest.approx(K.pick("PEAT").optics().secchi, rel=0.05)
    assert (np.abs(np.diff(np.log(clear))) < 0.12).all()                        # nowhere a line


def test_the_lee_of_a_bank():
    h = np.zeros((60, 120))
    h[:, :20] = 12.0                                                            # a high bank in the west
    water = np.zeros_like(h, bool)
    water[:, 20:] = True
    lee = K.shelter(h, water, 1.0, 0.0)                                         # the wind blows to the east, over it
    row = lee[30, 20:]
    assert row[0] < 0.4 and row[-1] > row[0] + 0.3 and (np.diff(row) > -0.05).all()
    open_ = K.shelter(h, water, 1.0, 180.0)[30, 20:80]                          # and to the west: the water lies open
    assert open_.min() > 0.9


def test_a_pick_comes_back_from_its_text():
    p = K.pick("RIVER", 1.23456, K.Cover(leaves=0.4, ice=0.2), ((0.9, "FLOOD", 0), (0.1, "SPRING", 9.0)), True, "a „river“")
    q = K.read(p.text())
    assert q.text() == p.text() and q.kind == "RIVER" and q.guess and q.why == p.why
    assert [s[0] for s in q.stops] == [0.1, 0.9] and q.cover == p.cover
    assert K.read(K.pick("SALT").text()).cover is None                          # the kind's own stays the kind's own
    for bad in ("", " ", "{", "[]", "null", "7", '{"kind":"LEMONADE"}', '{"kind":"PEAT","clear":"much"}', '{"kind":"PEAT","on":3}',
                '{"kind":"PEAT","stops":[[1]]}', '{"kind":["PEAT"]}', None, 5):
        assert K.read(bad) is None if isinstance(bad, (str, type(None), int)) else True
        assert K.colours(bad) is None


@pytest.mark.parametrize("a", [dict(kind="MILK"), dict(kind="PEAT", clear=-1), dict(kind="PEAT", clear=float("nan")),
                               dict(kind="PEAT", clear="far"), dict(kind="PEAT", stops=((2.0, "PEAT", 0),)),
                               dict(kind="PEAT", stops=((0.2, "MILK", 0),)), dict(kind="PEAT", stops=(3,)),
                               dict(kind="PEAT", cover=K.Cover(ice=float("inf")))])
def test_what_cannot_be_is_said_in_words(a):
    with pytest.raises(K.PickError) as e:
        K.pick(**a)
    assert " " in str(e.value)


@pytest.mark.parametrize("tags, what", [
    ({"waterway": "ditch"}, "ditch"), ({"waterway": "canal"}, "canal"), ({"natural": "water", "water": "pond"}, "pond"),
    ({"natural": "water"}, "lake"), ({"leisure": "swimming_pool"}, "pool"), ({"natural": "coastline"}, "sea"),
    ({"waterway": "river", "tidal": "yes"}, "estuary"), ({"natural": "water", "salt": "yes"}, "salt"),
    ({"landuse": "salt_pond"}, "salt"), ({"waterway": "stream"}, "stream"), ({"water": "lagoon"}, "lagoon"),
    ({"natural": "spring"}, "spring"), ({}, "lake"), (None, "lake"), ({"waterway": None, "water": 7}, "lake")])
def test_what_the_map_calls_it(tags, what):
    assert K.what_of(tags) == what


@pytest.mark.parametrize("a, kind", [
    (dict(what="ditch", country="NL", month=7), "DITCH"), (dict(what="ditch", country="NL", month=2), "CANAL"),
    (dict(what="canal", country="NL"), "CANAL"), (dict(what="river", country="DE", width=300), "RIVER"),
    (dict(what="river", country="CH", height=1500, slope=0.03), "ALPINE"), (dict(what="stream", glacier=True, month=7), "GLACIER"),
    (dict(what="stream", ground="peat bog"), "PEAT"), (dict(what="river", flood=True), "FLOOD"),
    (dict(what="lake", country="CH", height=1800), "ALPINE"), (dict(what="spring"), "SPRING"), (dict(what="pool"), "POOL"),
    (dict(what="sea", lat=40.0, lon=5.0), "MEDITERRANEAN"), (dict(what="sea", lat=53.0, lon=4.0), "NORTH_SEA"),
    (dict(what="sea", lat=61.0, lon=6.0), "FJORD"), (dict(what="sea", lat=5.0, lon=-30.0), "OCEAN"),
    (dict(what="lagoon", lat=-17.0), "LAGOON"), (dict(what="sea", lat=20.0, lon=-75.0, ground="white sand"), "LAGOON"),
    (dict(what="harbour"), "HARBOUR"), (dict(what="estuary"), "ESTUARY"), (dict(what="salt"), "SALT"),
    (dict(what="pond", month=8), "ALGAE"), (dict(what="pond", month=2, lat=-35.0), "ALGAE")])          # summer in the south
def test_the_app_guesses(a, kind):
    p = K.guess(**a)
    assert p.kind == kind and p.guess and p.why
    assert "a guess" in K.words(p) and K.title(kind) in K.words(p)
    assert K.guess(**a).text() == p.text()


def test_a_guess_knows_the_month():
    leaves = K.guess("pond", month=10, trees=True)
    assert leaves.lies().leaves > 0.0 and K.guess("pond", month=7, trees=True).lies().leaves == 0.0
    assert K.guess("pond", month=4, trees=True).lies().pollen > 0.0
    assert K.guess("lake", month=1, temperature=-3.0).lies().ice < 0.5 < K.guess("lake", month=1, temperature=-12.0).lies().ice
    assert K.guess("lake", month=7, temperature=-3.0).lies().ice == 0.0
    assert K.guess("ditch", country="NL", month=1).lies().ice == 0.0            # a Dutch January as it mostly is
    for junk in (dict(month="x"), dict(month=99), dict(height=None), dict(area=None, width=None), dict(ground=None)):
        assert K.guess("lake", **junk).kind in K.KINDS


def test_words():
    w = K.words(K.pick("PEAT", 1.2, K.Cover(leaves=0.3)))
    assert "Peat water" in w and "1.2 m" in w and "leaves" in w and "guess" not in w
    assert K.words(None) and math.isfinite(K.coldest(52.0, 0.0))


def test_moor_brook_over_pale_sand():
    # Bed return, excluding reflected sky. The same optics feed the field texture.
    o = K.pick("PEAT").optics()
    red, green, blue = K.left(o, .2)
    assert .35 < red < .6 and .7*red < green < .9*red and blue < .01
    assert K.left(o, 1.).max() < .02
    for kind in K.ORDER:
        value = K.pick(kind)
        deep, down, up, _ = K.many([value.stuff().values()])
        for depth in (.2, 1.):
            np.testing.assert_allclose(np.exp(-(down+up)*depth)[0],
                                       K.left(value.optics(), depth), atol=.006)


def test_peat_keeps_amber_midtones_against_blue_sky():
    # Shadowed gravel with a small sky reflection. The old loss of green
    # turned the intermediate depths magenta before the bed went dark.
    o = K.pick("PEAT").optics()
    bed = np.array([.31, .245, .16])
    sky = np.array([.18, .32, .62])
    rgb = .97*K.seen(o, bed, np.array([.2, .4, .55])) + .03*sky
    assert np.all(rgb[:, 0] > rgb[:, 1])
    assert np.all(rgb[:, 1] > rgb[:, 2])
    assert rgb[0, 1] > .55*rgb[0, 0]
    assert (rgb[0] > rgb[-1]).all()
