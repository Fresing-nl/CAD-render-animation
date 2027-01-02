"""The water's edge (task 0864a): the numbers of the wet band and the foam (``core/water_edge.py``), and the same as the
nodes of ``blender/water_edge.py`` work them out."""

SECS = 10      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

from fresing_render.core import sea as C
from fresing_render.core import water_edge as W


def _sea(bft=5.0):
    hs, tp, _g = C.wind_sea(bft)
    d = C.drawn(C.Spec(hs=hs, tp=tp, chop=0.5, wind_bft=bft))
    return d, W.rows_for(d.rows), hs


ROWS = _sea()[1]


def test_round_two_diagnostic_wave_rows():
    d, rows, hs = _sea()
    rng = np.random.default_rng(3)
    x, y, t = rng.uniform(-200, 200, 4000), rng.uniform(-200, 200, 4000), rng.uniform(0, 300, 4000)
    geo = C.as_drawn(C.geometry_rows(d.rows), d.lam).height(x, y, t)
    assert np.std(W.swing(x, y, t, rows)[0] - geo) < 0.05 * hs
    assert np.std(W.swing(x, y, t, rows[:W.ROWS])[0] - geo) < 0.11 * hs           # round two comparison


def test_the_highest_crest_of_a_minute():
    t = np.arange(0.0, 60.0, 0.1)
    rng = np.random.default_rng(1)
    tops = [W.swing(*p, t + p[0], ROWS)[0].max() for p in rng.uniform(-300, 300, (80, 2))]
    assert abs(np.mean(tops) / W.reach(ROWS) - 1.0) < 0.12


def test_what_makes_foam():
    assert W.makes_foam(-9.0, 3.0, 120.0, 2.0)                # a quay wall
    assert W.makes_foam(-25.0, 14.0, 7.0, 2.0)                # a monopile
    assert not W.makes_foam(-25.0, 14.0, 0.8, 2.0)            # a slim pile (0578)
    assert not W.makes_foam(0.0, 5.0, 4.0, 2.0)               # a machine on the water's plane
    assert not W.makes_foam(-0.1, 5.0, 4.0, 2.0)
    assert not W.makes_foam(-9.0, -3.0, 40.0, 2.0)            # it lies under water
    assert W.strength(2.0) < 0.15 < 0.5 < W.strength(5.0) < W.strength(8.0) == 1.0


def _up(low):
    """A plate moved up and down, its height ``low``."""
    rows = np.zeros((len(low), 4))
    rows[:, 2], rows[:, 3] = 1.0, low
    return rows, [(x, y, z) for x in (0.0, 2.0) for y in (0.0, 1.0) for z in (0.0, 0.5)]


def test_lifts():
    rate = 25.0
    low = np.concatenate([np.full(25, 2.0), np.linspace(2.0, -1.0, 50), np.full(25, -1.0), np.linspace(-1.0, 2.0, 25),
                          np.full(1600, 2.0)])
    P = W.lifts(*_up(low), rate, 0.5)
    assert P.shape == (len(low), 2, 4) and np.abs(P[:, :, :3]).max() == 0.0
    L = P[:, :, 3]
    assert L[:75].max() == 0.0                                 # going down it is wet by the water alone
    up = 125
    assert L[up, 0] == pytest.approx(3.0, abs=0.13) and 2.4 < L[up, 1] < 3.0
    assert np.all(np.diff(L[up:, 1]) <= 1e-9) and L[up + 500, 1] < 0.3
    assert np.abs(np.diff(L, axis=0)).max() < 0.15             # nothing jumps
    assert L[-1].max() == 0.0                                  # dry again after a minute
    assert W.lifts(*_up(low + 5.0), rate, 0.5).max() == 0.0    # never in the water


def test_a_boom_is_wet_at_the_end_that_was_in_the_water():
    """10 m long, its hinge 4 m up: the tip dips to -1.3 m, then swings up over the hinge."""
    a = np.radians(np.concatenate([np.linspace(0.0, -32.0, 50), np.linspace(-32.0, 35.0, 75)]))
    rows = np.stack([np.sin(a), 0 * a, np.cos(a), np.full(len(a), 4.0)], 1)
    L = W.lifts(rows, [(x, 0.0, 0.0) for x in (0.0, 10.0)], 25.0, 0.5)
    tip, hinge = (L[-1] @ np.array((x, 0.0, 0.0, 1.0)) for x in (10.0, 1.0))
    z = rows[-1] @ np.array((10.0, 0.0, 0.0, 1.0))
    assert z - tip[0] < -0.9 and z - tip[1] < 0.35 * z         # back where it was: under water; the shine dies away
    assert 3.4 < rows[-1] @ np.array((1.0, 0.0, 0.0, 1.0)) - hinge[0]


def test_a_rolling_part_does_not_flicker():
    f = np.arange(1500)
    a = 0.3 * np.sin(f / 90)
    rows = np.stack([np.sin(a), 0 * a, np.cos(a), 1.5 * np.sin(f / 60)], 1)
    L = W.lifts(rows, [(x, y, z) for x in (0.0, 3.0) for y in (0.0, 1.0) for z in (0.0, 2.0)], 25.0, 0.8)
    assert L[..., 3].max() > 1.0 and np.abs(np.diff(L[..., 3], axis=0)).max() < 0.06


def test_slab():
    """A box: its sides cut to the slab, no top and bottom; the area is right."""
    from itertools import product
    P = np.array(list(product((0.0, 2.0), (0.0, 3.0), (-5.0, 5.0))))
    quads = [(0, 1, 3, 2), (4, 5, 7, 6), (0, 1, 5, 4), (2, 3, 7, 6), (0, 2, 6, 4), (1, 3, 7, 5)]
    T = [t for a, b, c, d in quads for t in ((a, b, c), (a, c, d))]
    pts, tr = W.slab(P, T, -1.0, 1.0)
    a = pts[tr]
    area = 0.5 * np.linalg.norm(np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]), axis=1).sum()
    assert area == pytest.approx(2.0 * 10.0) and pts[:, 2].min() == -1.0 and pts[:, 2].max() == 1.0
    assert W.section_width(pts) == pytest.approx(math.hypot(2, 3), rel=0.02)
    assert len(W.slab(P + [0, 0, 20], T, -1.0, 1.0)[1]) == 0


def test_calm_contact_never_grows_a_band_of_its_own():
    """The old shader's three soft widths gave a flat sea 9 cm of wet paint."""
    tracker = W.Contact()
    for _ in range(2):
        now, top, film, _ = tracker.step(np.zeros(40), np.zeros(40), 0.04)
        assert np.array_equal(now, top) and np.array_equal(now, film)


@pytest.mark.parametrize("bft", [0, 3, 6])
@pytest.mark.parametrize("motion", ["lying", "sailing", "rolling", "wall", "pile"])
def test_wet_reach_in_part_coordinates(bft, motion):
    """No wash from the ship's own roll. No borrowing a neighbouring column's crest."""
    d, _, _ = _sea(bft)
    x, y = np.linspace(-19.5, 19.5, 40), np.full(40, 4.)
    if motion == "pile":
        angle = np.arange(40) * (math.pi / 20)
        x, y = 0.5 * np.cos(angle), 0.5 * np.sin(angle)
    t = np.arange(0, 20, 0.1)[:, None]
    roll = 0.15 * np.sin(2 * t) if motion == "rolling" else t * 0
    heave = 0.5 * np.cos(t) if motion == "rolling" else t * 0
    # Drawn surface at the moving probe, independent of the contact integrator.
    sea = C.as_drawn(C.geometry_rows(d.rows), d.lam)
    z = sea.height(x + t * (4 if motion == "sailing" else 0), y * np.cos(roll), t)
    z = np.broadcast_to(z, (len(t), len(x)))
    body = (z - heave - y * np.sin(roll)) / np.cos(roll)
    contact = W.Contact()
    readings = np.array([contact.step(a, b, 0.1) for a, b in zip(body, z)])
    now, high, shine, spray = readings.transpose(1, 0, 2)
    wave = np.maximum.accumulate(z) - np.minimum.accumulate(z)
    assert np.array_equal(now, body)
    assert np.all(high >= shine) and np.all(shine >= body)
    assert np.all(high <= np.maximum.accumulate(body) + 0.03 * wave + 1e-10)
    assert not spray.any()
    if bft:
        assert (high > body + 0.001).any()


def test_trace_drains_and_dries_from_above():
    def test_sun(sun):
        c = W.Contact()
        c.step([1, 0], [1, 0], 0)
        return np.array([c.step([0, 0], [0, 0], 1, sun) for _ in range(301)])
    bright, shade = test_sun(1), test_sun(0)
    assert not bright[..., 1].any()                                # next door stays dry
    assert np.all(np.diff(bright[:, 1, 0]) <= 0)
    assert bright[10, 2, 0] < 0.25 < bright[10, 1, 0]
    assert bright[119, 1, 0] == 0 < shade[119, 1, 0]
    assert shade[299, 1, 0] == 0


def test_spray_only_on_the_cells_touched():
    c = W.Contact()
    dry = np.zeros(4)
    _, top, film, drops = c.step(dry, dry, 0.04, spray=np.array([0, 0, 2, 0]))
    assert np.array_equal(drops, [0, 0, 2, 0])
    assert not top.any() and not film.any()
    assert not c.step(dry, dry, 0.04)[3].any()


def test_shader_softens_inside_the_reach_only():
    pytest.importorskip("bpy")
    from num_nodes import Num

    from fresing_render.blender import water_edge as E
    z = np.linspace(-1, 2, 301)
    for noise in (0, 0.4, 1):
        film, wet = E.numbers(Num({}), z, -0.5, 0.6, 0.3, 0, noise, noise)
        assert np.all(wet[z < -0.5] == 1) and np.all(film[z < -0.5] == 1)
        assert np.all(wet[z >= 0.6] == 0) and np.all(film[z >= 0.3] == 0)
        assert np.all(film <= wet) and np.max(np.abs(np.diff(wet))) < 0.04


def test_repeated_frame_replaces_the_hit_and_rewind_forgets_it():
    c = W.Contact()
    c.step([0], [0], 0)
    c.step([1], [1], 0.1)
    first = c.step([0.3], [0.3], 0)
    second = c.step([0.3], [0.3], 0)
    assert np.array_equal(first, second) and 0.3 < second[1][0] <= 0.309
    assert not np.any(c.step([0], [0], -0.1))
