"""Task 0873b: ten nasty pairs of sheets for ``core/place_nl.py``, by a tester who did not write it (no Blender, no network).

A made-up ground (``beach`` and its relatives, metres above NAP) is the truth. The land sheet is that ground with holes, the
bed sheet the same ground – often of another day – seen through points 20 m apart. Every pair has something wrong with it:

1. gaps in both sheets            2. sheets of other dates         3. a quay and a breakwater    4. low groynes
5. a sheet cut off in the surf    6. sheets that nearly meet       7. the water's surface in the land heights
8. a channel in a mud flat        9. an island, a polder           10. hardly any heights, wrong units, wrong shapes

Everything here is invented: no data and no name of a real place.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))

import make_test_coast as made  # noqa: E402
import steady  # noqa: E402

from fresing_render.core import geotiff as G  # noqa: E402
from fresing_render.core import mapdata as M  # noqa: E402
from fresing_render.core import place_nl as N  # noqa: E402
from fresing_render.core import real_shapes as P  # noqa: E402

TIDE = N.Tide("a made-up place", 0.05, -0.75, 1.0, "made up")
NAN = np.nan
DRY = -0.55                                     # the land sheet has nothing below this: water


# ---- the made-up world ----------------------------------------------------------------------------------------------

def square(w=400.0, d=None, step=1.0, x0=-200.0, y0=-200.0):
    a = G.Area((x0, y0, x0 + w, y0 + (d or w)), step)
    x, y = np.meshgrid(a.x0 + np.arange(a.nx) * step, a.y0 + np.arange(a.ny) * step)
    return a, x, y


def beach(x, y):
    """Sea in the south with a trough and a bar, a beach, a dune 10 m high, flat land behind it."""
    s = y - 25 * np.sin(x / 60)
    z = np.where(s > 0, np.minimum(s / 40, 3.0), s / 60)
    return z + 7 * np.exp(-((s - 130) / 28) ** 2) - 0.9 * np.exp(-((s + 70) / 20) ** 2) + np.exp(-((s + 120) / 22) ** 2)


def coarse(f, x, y, spacing=20.0):
    """``f`` known only at points ``spacing`` apart, straight lines between them, as ``geotiff.Heights`` reads such a file."""
    u, v = x / spacing - 0.5, y / spacing - 0.5
    i, j = np.floor(u), np.floor(v)
    total, weight = np.zeros(x.shape), np.zeros(x.shape)
    for di in (0, 1):
        for dj in (0, 1):
            z = f((i + di + 0.5) * spacing, (j + dj + 0.5) * spacing)
            w = abs(1 - di - (u - i)) * abs(1 - dj - (v - j)) * np.isfinite(z)
            total += np.where(w > 0, z, 0.0) * w
            weight += w
    return np.where(weight >= 0.5, total / np.maximum(weight, 1e-9), NAN)


def below(f, top, off=0.0):
    """The bed sheet's points of ``f``: only where the ground is lower than ``top``, all of them ``off`` metres wrong."""
    return lambda x, y: np.where(f(x, y) > top, NAN, f(x, y) + off)


def dry(z):
    return np.where(z < DRY, NAN, z)


def join(a, land, bed, water="mean", **kw):
    return N.join(a, land, bed, water, TIDE, **kw)


# ---- what is measured ------------------------------------------------------------------------------------------------

def _pairs(m, axis, op):
    return op(m[:-1], m[1:]) if axis == 0 else op(m[:, :-1], m[:, 1:])


def border_step(c, walls=None):
    """The largest height between two neighbours of different kinds (m), true walls left out."""
    most = 0.0
    for axis in (0, 1):
        use = _pairs(c.kind, axis, np.not_equal)
        if walls is not None:
            use = use & ~_pairs(walls, axis, np.logical_or)
        d = np.abs(np.diff(c.z.astype(float), axis=axis))
        most = max(most, float(np.where(use, d, 0.0).max()))
    return most


def walls_of(z, step=1.0, over=1.0):
    return P.grow(np.hypot(*np.gradient(z, step)) > over, 2)


def land_kept(c, land):
    """Every measured land height is in the result as it was."""
    ok = np.isfinite(land)
    wrong = ok & ~(np.abs(c.z - np.where(ok, land, 0.0)) < 1e-3)
    return float(wrong.sum() / max(ok.sum(), 1))


def well(c, low, high):
    """What always holds: no holes, nothing over or under the heights that went in, shares and words that fit."""
    assert np.isfinite(c.z).all() and c.z.shape == c.area.shape == c.kind.shape == c.sea.shape
    assert low - 0.05 <= c.z.min() and c.z.max() <= high + 0.05
    assert set(np.unique(c.kind)) <= set(N.KINDS)
    assert abs(sum(c.share(k) for k in N.KINDS) - 1) < 1e-9
    assert not (c.sea & (c.z >= c.level)).any()
    assert c.words().startswith("This ground: ") and "nan" not in c.words() + " ".join(c.notes)
    assert ("filled in" in c.words()) == bool(c.share(N.FILLED, N.HOLE))
    assert any(f[0] == "water level" for f in c.facts)


# ---- 1. gaps in both sheets --------------------------------------------------------------------------------------------

def _gaps(step=1.0, w=400.0, d=None, x0=-200.0, y0=-200.0, off=0.2):
    a, x, y = square(w, d, step, x0, y0)
    t = beach(x, y)
    land, bed = dry(t), coarse(below(beach, -1.2, off), x, y)
    rng = np.random.default_rng(1)
    for _ in range(14):
        cx, cy, r = rng.uniform(-200, 200), rng.uniform(-200, 200), rng.uniform(5, 30)
        hole = np.hypot(x - cx, y - cy) < r
        land[hole] = bed[hole] = NAN
    return a, x, y, t, land, bed


@pytest.mark.parametrize("step,w,d", [(1.0, 400, None), (0.5, 200, 300), (2.0, 300, 500)])
def test_1_gaps_in_both_sheets(step, w, d):
    a, _x, _y, t, land, bed = _gaps(step, w, d, -w / 2, -(d or w) / 2)
    c = join(a, land, bed)
    well(c, min(np.nanmin(bed), np.nanmin(land)), np.nanmax(land))
    assert land_kept(c, land) == 0
    empty = np.isnan(land) & np.isnan(bed)
    assert c.share(N.FILLED, N.HOLE) == pytest.approx(empty.mean(), abs=1e-9)
    assert np.isin(c.kind[empty], (N.FILLED, N.HOLE)).all()
    assert border_step(c) < 0.45 * max(step, 1)                 # (the dune's own slope: 0.24 a metre)
    assert np.sqrt(np.mean((c.z - t)[empty] ** 2)) < 0.6
    assert abs(c.sea.mean() - (t < c.level).mean()) < 0.02


def test_1_the_same_again_and_with_the_square_moved():
    a, _x, _y, _t, land, bed = _gaps()
    before = land.copy(), bed.copy()
    c, again = join(a, land, bed, detail=0.1), join(a, land, bed, detail=0.1)
    assert np.array_equal(c.z, again.z) and np.array_equal(c.kind, again.kind) and c.facts == again.facts
    assert np.array_equal(land, before[0], equal_nan=True) and np.array_equal(bed, before[1], equal_nan=True)
    c = join(a, land, bed)
    for dx, dy in ((1, 0), (7, 13), (40, 30)):
        a2, _x, _y, _t, land2, bed2 = _gaps(x0=-200.0 + dx, y0=-200.0 + dy)
        e = np.abs(c.z[dy:, dx:] - join(a2, land2, bed2).z[:401 - dy, :401 - dx])
        assert e[60:-60, 60:-60].max() < 0.06, (dx, dy)


# ---- 2. sheets of other dates ------------------------------------------------------------------------------------------

def test_2_bars_moved_and_the_bed_higher():
    """The bed sheet lies 1.5 m too high and its bar elsewhere: it goes down to the land, further out it stays."""
    a, x, y = square()
    t = beach(x, y)
    bed = coarse(lambda p, q: below(beach, 0.0, 1.5)(p, q) + 1.2 * np.exp(-((q + 90) / 15) ** 2), x, y)
    c = join(a, dry(t), bed)
    well(c, np.nanmin(bed), t.max())
    assert land_kept(c, dry(t)) == 0 and border_step(c) < 0.15
    far = y < -150
    assert np.abs(c.z - bed)[far].max() < 0.3 and (c.kind[far] == N.BED).all()


@pytest.mark.parametrize("name,add,off", [("the bed 1.5 m lower", 0.0, -1.5), ("sand put on the beach since", 3.0, 0.0)])
def test_2_a_beach_that_changed_keeps_its_measured_heights(name, add, off):
    """The land heights slope from the water up to the dune: that is a beach, not a water surface, however deep the older
    bed lies under it."""
    a, x, y = square()
    t = beach(x, y) + add * np.exp(-((y + 30) / 70) ** 4)
    bed = coarse(below(beach, 1.0, off), x, y)
    c = join(a, dry(t), bed)
    lost = land_kept(c, dry(t))
    assert lost < 0.01, f"{name}: {100 * lost:.0f} % of the measured land heights are gone"
    assert border_step(c) < 0.3


# ---- 3. a quay and a breakwater ----------------------------------------------------------------------------------------

def _harbour(x, y):
    z = np.minimum(beach(x, y), 6.0)
    z = np.where(y < -10, -5.0, np.where(y < 40, 4.0, z))
    return np.where((abs(x - 60) < 4) & (y < 0), 3.2, z)


@pytest.mark.parametrize("bed_from", [0, 20])
def test_3_quay_and_breakwater_stand_upright(bed_from):
    a, x, y = square()
    t = _harbour(x, y)
    bed = coarse(lambda p, q: np.where((q > -10 - bed_from) | (abs(p - 60) < bed_from), NAN, below(_harbour, -1, 0.2)(p, q)), x, y)
    c = join(a, dry(t), bed)
    well(c, -5, t.max())
    assert land_kept(c, dry(t)) == 0
    assert c.z[60, 260] == pytest.approx(3.2, abs=1e-3) and c.z[195, 100] == pytest.approx(4.0, abs=1e-3)
    assert c.z[60, 252:256].max() < -4 and c.z[60, 265:269].max() < -4        # the sea on both sides, right up to it
    assert c.z[186:189, 100].max() < -4
    assert (c.sea == (t < c.level)).all()


def test_3_a_bed_sheet_that_climbs_the_quay():
    """The bed sheet has points on the quay too: its straight lines from there to the next point are no slope in the water."""
    a, x, y = square()
    t = _harbour(x, y)
    c = join(a, dry(t), coarse(_harbour, x, y))
    assert land_kept(c, dry(t)) == 0
    front = c.z[180:189, 100]                                    # the 10 m of water in front of the quay, truly -5
    assert front.max() < c.level, f"dry ground up to {front.max():+.1f} m in the harbour, in front of the quay"


# ---- 4. low groynes ----------------------------------------------------------------------------------------------------

def _groyne(top, slope):
    a, x, y = square()

    def bottom(p, q):
        return np.where(q < 0, np.maximum(q / slope, -3), beach(p, q))
    t = np.where((abs(x) < 5) & (y > -150) & (y < 20), top, bottom(x, y))
    return a, x, y, t, coarse(below(bottom, -0.6), x, y)


@pytest.mark.parametrize("top", [0.8, 1.2, 2.2])
def test_4_a_low_groyne_in_deep_water_is_there(top):
    """A dam of stones, 10 m wide, its top near high tide, 3 m of water beside it: measured land, not a water surface."""
    a, x, y, t, bed = _groyne(top, 20)
    c = join(a, dry(t), bed)
    on = (abs(x) < 5) & (y > -149) & (y < -10)
    assert np.abs(c.z - t)[on].max() < 0.05, f"the groyne's top lies at {np.median(c.z[on]):+.1f} m, not {top:+.1f} m"


def test_4_a_groyne_in_shallow_water_is_no_ridge():
    """The same dam where the water is 1 m deep: the measured bed beside it stays, it is not lifted for 80 m round it."""
    a, x, y, t, bed = _groyne(1.4, 80)
    c = join(a, dry(t), bed)
    beside = (abs(x) > 20) & (abs(x) < 40) & (y > -140) & (y < -80)
    assert np.isfinite(bed[beside]).all()
    up = (c.z - t)[beside].mean()
    assert abs(up) < 0.25, f"20 to 40 m beside the groyne the measured bed was moved {up:+.2f} m"


# ---- 5. a sheet cut off in the surf --------------------------------------------------------------------------------------

@pytest.mark.parametrize("at", [60, 120])
def test_5_the_land_sheet_ends_in_a_straight_line(at):
    """… in the middle of the beach, or of the dune; the bed begins far out."""
    a, x, y = square()
    t = beach(x, y)
    land = np.where(y < at + 0.3 * x, NAN, dry(t))
    bed = coarse(lambda p, q: np.where(q > -60, NAN, beach(p, q) + 0.4), x, y)
    c = join(a, land, bed)
    well(c, np.nanmin(bed), t.max())
    empty = np.isnan(land) & np.isnan(bed)
    assert land_kept(c, land) == 0 and border_step(c) < 0.3
    assert (c.kind[empty] == N.FILLED).all() and f"{100 * empty.mean():.0f} % had no height" in c.words()


def test_5_the_bed_sheet_ends_in_mid_water():
    a, x, y = square()
    t = beach(x, y)
    bed = coarse(lambda p, q: np.where((q < -100) | (beach(p, q) > -1), NAN, beach(p, q) + 0.2), x, y)
    c = join(a, dry(t), bed)
    well(c, np.nanmin(bed), t.max())
    assert border_step(c) < 0.3 and c.sea[:80].all()              # the open sea beyond the sheet is still sea


# ---- 6. sheets that nearly meet ----------------------------------------------------------------------------------------

@pytest.mark.parametrize("off", [-0.8, 0.8])
@pytest.mark.parametrize("top", [-0.6, -0.8])
def test_6_sheets_that_end_side_by_side(top, off):
    """The bed ends within metres of the land heights and lies 0.8 m off them (three years of sand): no cliff on the beach."""
    a, x, y = square()
    t = beach(x, y)
    c = join(a, dry(t), coarse(below(beach, top, off), x, y))
    step = border_step(c)
    assert step < 0.35, f"a step of {step:.2f} m between two points 1 m apart; the beach itself has 0.03"


# ---- 7. the water's surface in the land heights ------------------------------------------------------------------------

def _seen(bed_to):
    """Flat at +0.2 with 3 cm of noise wherever the ground is lower; the bed sheet reaches to ``bed_to`` metres north."""
    a, x, y = square()

    def deep(p, q):
        return np.where(q > 0, beach(p, q), np.maximum(q / 8, -6))
    t = deep(x, y)
    land = np.maximum(t, 0.2) + np.random.default_rng(0).normal(0, 0.03, t.shape)
    return a, x, y, t, join(a, land, coarse(lambda p, q: np.where(q > bed_to, NAN, deep(p, q)), x, y))


def test_7_the_water_surface_is_not_the_ground():
    _a, _x, y, t, c = _seen(-2)
    out = y < -30
    assert np.abs(c.z - t)[out].max() < 0.7 and c.sea[out].all()
    assert np.isin(c.kind[out], (N.BED, N.MOVED)).all()                   # (within 80 m it may be moved to meet the land)
    assert any("saw the water" in n for n in c.notes)


@pytest.mark.parametrize("bed_to", [-2, -60])
def test_7_no_cliff_where_the_flat_water_goes_on(bed_to):
    """Where the bed is shallow or its sheet ends, the same flat water must not stand beside the bed as a cliff."""
    _a, _x, _y, _t, c = _seen(bed_to)
    step = border_step(c)
    assert step < 0.6, f"a cliff of {step:.1f} m in the water"


# ---- 8. a channel in a mud flat ----------------------------------------------------------------------------------------

def _mud(x, y):
    z = 0.2 + 0.25 * np.sin(x / 70) * np.cos(y / 90) + (y + 100) / 800
    return z - 5 * np.exp(-((y - 60 * np.sin(x / 80)) / 14) ** 2)


def test_8_a_channel_in_a_mud_flat():
    a, x, y = square()
    t = _mud(x, y)
    land, bed = dry(t), coarse(below(_mud, -0.8, 0.1), x, y)
    seas = []
    for water in ("low", "mean", "high"):
        c = join(a, land, bed, water)
        well(c, np.nanmin(bed), t.max())
        assert c.sea[(t < -2.5) & (abs(x) < 190)].mean() > 0.95
        seas.append(c.sea.mean())
    assert seas[0] < seas[1] < seas[2] == 1.0 and np.array_equal(join(a, land, bed, "low").z, c.z)
    assert land_kept(c, land) < 0.01


def test_8_the_channels_banks_are_mud_not_quays():
    a, x, y = square()
    t = _mud(x, y)
    c = join(a, dry(t), coarse(below(_mud, -0.8, 0.1), x, y))
    step = border_step(c)
    assert step < 1.0, f"a wall of {step:.1f} m along the channel; its banks fall 0.3 m a metre and lie under high tide"


# ---- 9. an island, a polder --------------------------------------------------------------------------------------------

def test_9_an_island_and_a_bank_that_just_shows():
    a, x, y = square()

    def ground(p, q):
        return -4 + 6.5 * np.exp(-(np.hypot(p - 20, q) / 60) ** 2) + 3.6 * np.exp(-(np.hypot(p + 130, q + 90) / 30) ** 2)
    t = ground(x, y)
    c = join(a, dry(t), coarse(below(ground, -1, 0.3), x, y))
    well(c, -4, t.max())
    assert land_kept(c, dry(t)) == 0 and border_step(c) < 0.5
    assert abs(c.sea.mean() - (t < c.level).mean()) < 0.01


def _polder(x, y, breach=False):
    """A dyke 6 m high along y = 10, a polder at -2 with a ditch behind it; a gap in the dyke when it is breached."""
    z = np.where(y < -20, np.maximum(-4, (y + 20) / 12), 0) + 6 * np.exp(-((y - 10) / 14) ** 2)
    z = np.where(y > 30, np.maximum(z - 2 * np.clip((y - 30) / 20, 0, 1), -2), z)
    z = np.where(abs(y - 80) < 4, -3.2, z)
    return np.where(breach & (abs(x) < 12) & (y > -30) & (y < 60), np.minimum(z, -2.2), z)


def _polder_land(x, y, breach=False):
    t = _polder(x, y, breach)
    land = np.where((y > 20) & (abs(y - 80) >= 4), t, dry(t))                 # dry under NAP; the ditch is water
    return t, np.where(breach & (abs(x) < 12) & (y < 60), NAN, land)


@pytest.mark.parametrize("breach", [False, True])
def test_9_a_polder_is_sea_only_when_the_dyke_is_open(breach):
    a, x, y = square()
    t, land = _polder_land(x, y, breach)
    bed = coarse(lambda p, q: np.where(q > 20, NAN, below(lambda u, v: _polder(u, v, breach), -1)(p, q)), x, y)
    for water in ("mean", "high"):
        c = join(a, land, bed, water)
        well(c, -4.05, t.max())
        assert c.sea[260:].mean() == (1.0 if breach else 0.0) and c.sea[:170].all()


def test_9_a_polder_whose_ditch_the_bed_sheet_covers():
    """The bed sheet goes on over the land; the ditch and a pond have no land height, so the bed's counts there. They are
    still not the sea: a closed dyke 6 m high lies between."""
    a, x, y = square()
    t, land = _polder_land(x, y)
    land[np.hypot(x - 50, y - 130) < 15] = NAN
    c = join(a, land, coarse(_polder, x, y))
    assert c.sea[:170].all()
    assert not c.sea[260:].any(), f"{100 * c.sea[260:].mean():.0f} % of the polder is sea"


# ---- 10. hardly any heights, wrong units, wrong shapes -----------------------------------------------------------------

def test_10_hardly_any_heights():
    a, x, y = square()
    t = beach(x, y)
    none = np.full(a.shape, NAN)
    few = np.random.default_rng(3).random(a.shape) < 0.02
    c = join(a, np.where(few, dry(t), NAN), np.where(few[::-1], coarse(below(beach, -1.2), x, y), NAN))
    well(c, t.min(), t.max())
    assert c.share(N.FILLED) > 0.95 and np.sqrt(np.mean((c.z - t) ** 2)) < 0.5
    one = none.copy()
    one[300, 200] = 4.0
    two = coarse(lambda p, q: np.where((abs(p - 10) < 5) & (abs(q + 90) < 5), -3.0, NAN), x, y)       # one sounding
    c = join(a, one, two)
    well(c, -3, 4)
    assert c.z[300, 200] == 4 and c.z[110, 210] < -2.8 and "more than 99 % had no height" in c.words()
    assert (np.diff(c.z[115:300, 200]) > -0.02).all()                      # straight on from one to the other
    assert (join(a, one, None).z == 4).all() and np.allclose(join(a, None, two).z, -3)
    c = join(a, None, coarse(beach, x, y))
    well(c, t.min(), t.max())
    assert c.share(N.BED) == 1 and any("no land heights" in n for n in c.notes) and abs(c.sea.mean() - (t < 0.05).mean()) < 0.02
    c = join(a, dry(t), None)
    assert any("no measured sea bed" in n for n in c.notes) and land_kept(c, dry(t)) == 0 and not c.share(N.BED, N.MOVED)


def _pair():
    a, x, y = square(300)
    return a, dry(beach(x, y)), coarse(below(beach, -0.2), x, y)


@pytest.mark.parametrize("nothing", [-9999.0, 3.4028234663852886e38, np.inf, -np.inf, -32768.0])
def test_10_unfilled_numbers_for_nothing_here(nothing):
    a, land, bed = _pair()
    c = join(a, np.where(np.isnan(land), nothing, land), np.where(np.isnan(bed), nothing, bed))
    assert np.array_equal(c.z, join(a, land, bed).z)


def test_10_refused_in_words():
    a, land, bed = _pair()
    none = np.full(a.shape, NAN)
    for args in ((land[:-1], bed), (land, bed.T[:-1]), (land.ravel(), bed), (None, None), (none, none), (land, bed * 100),
                 (land, bed, "ebb"), (land, bed, None), (land, bed, NAN), (land, bed, 9), (land, bed, [1])):
        with pytest.raises(N.CoastError) as e:
            join(a, *args)
        assert len(str(e.value)) > 20 and "\n" not in str(e.value)
    for detail in (-1, 2, NAN, "x"):
        with pytest.raises(N.CoastError):
            join(a, land, bed, detail=detail)
    for args in ((91, 4), (NAN, 4), (40, 5), (52, 5, 0), (52, 5, 1e9), (52, 5, 1000, None, 0.3), (52, 5, 1000, "x")):
        with pytest.raises(N.CoastError):
            N.plan(*args)


@pytest.mark.parametrize("overlap", [True, False])
def test_10_depths_counted_downwards_are_refused(overlap):
    """+3 m where the land sheet saw water, deeper further out: a hill in the sea."""
    a, x, y = square(300)
    depths = -coarse(below(beach, 1.5 if overlap else -1.0), x, y)
    with pytest.raises(N.CoastError):
        join(a, dry(beach(x, y)), depths)


def test_10_land_in_centimetres_is_refused():
    a, land, bed = _pair()
    with pytest.raises(N.CoastError):
        join(a, land * 100, bed)                                 # a dune 1000 m high


def test_10_another_number_for_nothing_in_the_land():
    """-999 is no height in this country: a hole, or refused – never a pit of 999 m."""
    a, land, bed = _pair()
    try:
        c = join(a, np.where(np.isnan(land), -999.0, land), bed)
    except N.CoastError:
        return
    assert c.z.min() > -80, f"the ground goes down to {c.z.min():.0f} m"


# ---- made-up detail, the whole place, the time -------------------------------------------------------------------------

def test_detail_only_when_asked_and_said():
    a, land, bed = _pair()
    plain, c = join(a, land, bed), join(a, land, bed, detail=0.3)
    d = np.abs(c.z - plain.z)
    assert 0.02 < d.max() <= 0.31 and d[c.kind == N.LAND].max() == 0
    assert any("made up" in f[3] and f[2] == "guess" for f in c.facts) and not any("made up" in f[3] for f in plain.facts[:-1])


@pytest.mark.parametrize("w,d,step,water", [(400, 400, 1.0, "low"), (300, 500, 2.0, "high"), (400, 400, 1.0, 0.4)])
def test_the_place_keeps_the_bed_and_the_level(w, d, step, water):
    m = M.read(json.dumps(made.street_map()).encode())
    p = N.plan(made.LAT, made.LON, w, d, step)
    q = N.make(m, p, *made.sheets(p.area, p.to_file), water, TIDE)
    c, z = q.coast, q.terrain.base + q.zero
    assert np.abs(z - c.z)[c.sea].max() < 1e-3 and np.abs(z - c.z)[c.kind == N.LAND].max() < 1e-3
    assert q.sea + q.zero == pytest.approx(TIDE.level(water), abs=1e-3)
    assert "Sea bed: " in q.credit and any(f.what == "water level" for f in q.facts)


def test_a_square_kilometre_in_time():
    a, x, y = square(1000, x0=-500, y0=-500)
    land, bed = dry(beach(x, y)), coarse(below(beach, -0.6, -0.4), x, y)
    t, yard = steady.best(lambda: join(a, land, bed), tries=2)
    assert steady.scaled(t, yard) < 5
