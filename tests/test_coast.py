"""Task 0873a: the typical beach's sums (core/coast.py) – no Blender: the levels where they belong, the bars, no steps, the
same beach from the same number, choices refused in words, the coast beyond the terrain, the time a full 1 x 1 km takes."""


import numpy as np
import pytest
import steady

from fresing_render.core import coast as C
from fresing_render.core import terrain as T


def across(c, x=0.0, step=0.5):
    """(s, m above mean sea level) from the landward edge to the outer edge."""
    y = np.arange(c.tiles[1] * T.TILE * c.step, c.tiles[3] * T.TILE * c.step + 0.1, step)
    return y - c.at[1] + c.stand, c.level_at(np.full(len(y), x), y)


def at(c, s, z, where):
    return float(np.interp(where, s, z))


@pytest.mark.parametrize("dunes", C.DUNES)
def test_levels_across_the_beach(dunes):
    c = C.Coast(dunes=dunes)
    s, z = across(c, x=0.0)
    assert abs(at(c, s, z, 0.0) - C.FOOT) < 0.05
    assert abs(at(c, s, z, c.dry) - C.HIGH) < 0.12 and abs(at(c, s, z, c.width) - C.LOW) < 0.12
    assert abs(c.width - 140.0) < 1e-9 and abs(c.dry + c.wet - c.width) < 1e-9
    x = np.linspace(-120, 120, 241)
    top = max(c.level_at(x, np.full(241, -v - c.stand)).max() for v in np.arange(0.0, c.belt, 2.0))
    lo, hi = {"NONE": (3.2, 4.8), "LOW": (6.0, 10.5), "HIGH": (12.0, 21.0)}[dunes]
    assert lo < top < hi
    wet = (s > c.dry) & (s < c.width)
    assert np.polyfit(s[wet], z[wet], 1)[0] == pytest.approx(-1 / 40, rel=0.1)        # 1 in 40
    assert (z[s > 0] < C.FOOT + 0.1).all()                                            # nothing rises again on the beach


@pytest.mark.parametrize("n", [0, 1, 2, 3])
def test_so_many_bars_each_with_its_trough(n):
    c = C.Coast(bars=n, sea=600.0)
    assert not c.notes
    s, z = across(c)
    on = s > c.width + 5
    s, z = s[on], z[on]
    tops = [i for i in range(1, len(z) - 1) if z[i - 1] < z[i] >= z[i + 1]]
    assert len(tops) == n
    for i in tops:
        assert z[i] < C.LOW - 0.2                                     # under water at low tide too
        back = (s < s[i]) & (s > s[i] - 90)
        assert z[back].min() < z[i] - 0.15                            # the trough lies on the land's side


def test_no_step_anywhere():
    for kw in ({}, {"dunes": "HIGH", "bars": 3, "sea": 600.0, "seed": 9}, {"dunes": "NONE", "slope": 12.0, "width": 60.0}):
        c = C.Coast(**kw)
        t = C.make(c)
        dx, dy = np.abs(np.diff(t.base, axis=1)).max(), np.abs(np.diff(t.base, axis=0)).max()
        assert max(dx, dy) < 1.3 * t.step                             # nowhere steeper than a dune's steepest face
        s, z = across(c, x=0.0, step=0.05)
        assert np.abs(np.diff(z)).max() < 0.07


def test_the_machine_stands_at_nought_and_the_beach_goes_with_it():
    c = C.Coast(seed=5)
    assert abs(float(c.height(0.0, 0.0))) < 1e-3
    d = C.Coast(seed=5, at=(1000.0, -300.0))
    x, y = np.linspace(-60, 60, 25), np.linspace(-90, 200, 25)
    assert np.allclose(c.height(x, y), d.height(x + 1000.0, y - 300.0), atol=1e-9)
    assert np.allclose(d.track(), np.array(c.track()) + (1000.0, -300.0), atol=20.0)
    t = C.make(d)
    assert t.rect[0] < 1000.0 < t.rect[2] and abs(float(t.height(1000.0, -300.0))) < 1e-2


def test_one_number_one_beach():
    a, b, c = (C.make(C.Coast(seed=n)) for n in (4, 4, 5))
    assert np.array_equal(a.base, b.base) and np.array_equal(a.paint, b.paint)
    assert np.abs(a.base - c.base).max() > 0.5


@pytest.mark.parametrize("tide,level", [("LOW", -0.7), ("MIDDLE", 0.0), ("HIGH", 1.0), ("TYPED", 0.4)])
def test_the_water_level_and_the_places(tide, level):
    c = C.Coast(tide=tide, level=0.4)
    assert c.sea_level == pytest.approx(level) and c.world() == pytest.approx(level - c.zero)
    x, y = c.place("INLAND")
    assert abs(float(c.level_at(x, y)) - C.FIELD) < 0.2
    x, y = c.place("WATER_LINE")
    assert abs(float(c.level_at(x, y)) - level) < 0.02
    x, y = c.place("IN_WATER")
    assert abs(float(c.level_at(x, y)) - (level - 1.0)) < 0.03


def test_the_bed_ends_at_one_depth():
    for kw in ({}, {"bars": 3, "sea": 500.0}, {"sea": 40.0}):
        c = C.Coast(**kw)
        t = C.make(c)
        assert t.base.min() > -c.edge_depth - c.zero - 1e-3              # nowhere under the sea's own bed beside it
        assert np.ptp(t.base[-1]) < 1e-4 and float(t.base[-1, 0]) == pytest.approx(-c.edge_depth - c.zero, abs=1e-4)


def test_grounds_add_up_and_lie_where_they_belong():
    c = C.Coast(seed=2)
    t = C.make(c)
    assert np.allclose(t.paint.sum(0), 1.0, atol=1e-5) and t.paint.min() >= 0
    X, Y = t.grid(t.whole())
    s = Y + c.stand
    assert t.paint[C.SAND][s > c.width + 15].min() > 0.999            # sand alone under water
    assert t.paint[C.GRASS][s > 12].max() == 0.0 and t.paint[C.GRASS][s < -15].max() > 0.5
    shells = t.paint[C.SHELLS]
    assert shells.max() > 0.5 and np.abs(s[shells > 0.2] - c.dry).min() < 6 and s[shells > 0].max() < c.width
    assert t.slots[C.SHELLS].name == "Shells"
    grass, bush = c.plants_at(X, Y)
    assert grass[s > 12].max() == 0.0 and grass.max() > 0.8 and bush.max() > 0.5
    assert grass[s < -c.belt - 10].max() == 0.0 and t.paint[C.GRASS][s < -c.belt - 15].min() > 0.99      # the meadow
    way = (np.abs(X - c.way(np.maximum(-s, 0))) < 2.0) | (np.abs(X) < C.GAP / 2)
    assert grass[way].max() == 0.0 and bush[way].max() == 0.0          # nothing grows on the way down


@pytest.mark.parametrize("gap", [True, False])
@pytest.mark.parametrize("dunes", C.DUNES)
def test_the_way_down_can_be_driven(dunes, gap):
    c = C.Coast(dunes=dunes, gap=gap)
    t = np.arange(0.0, c.belt + 40.0, 0.5)
    z = c.level_at(c.way(t), -t - c.stand)
    assert np.abs(np.diff(z)).max() / 0.5 < 0.08 and z.max() < 5.5
    assert not C.Coast(entrance=False).track()
    x0, x1 = c.farm()[0][0], c.farm()[-1][0]
    assert x1 - x0 > c.along and c.track()[0][1] == c.farm()[0][1]


@pytest.mark.parametrize("dunes", ["LOW", "HIGH"])
@pytest.mark.parametrize("entrance", [True, False])
def test_a_machine_of_20_m_goes_through_the_gap(dunes, entrance):
    """From the field to the sea along straight lines 20 m apart and all between: gentle, and level across the machine."""
    c = C.Coast(dunes=dunes, entrance=entrance, seed=6)
    (x0, y0), _mid, (x1, y1) = c.line(1.0)
    assert x0 == x1 == 0.0
    x, y = np.meshgrid(np.linspace(-10, 10, 41), np.arange(y0, y1, 0.5))
    z = c.level_at(x, y)
    through = -y[:, 0] - c.stand
    dunes_ = (through > 5) & (through < c.belt)
    assert np.abs(np.diff(z, axis=0)).max() / 0.5 < 0.10
    assert np.ptp(z[dunes_], axis=1).max() < 0.25                       # the floor is level from side to side
    # with the gap closed the same line goes over the dunes
    shut = C.Coast(dunes=dunes, entrance=entrance, gap=False, seed=6)
    assert shut.level_at(x, y)[dunes_].max() > z[dunes_].max() + 2.0


def test_the_land_behind_is_nearly_flat_and_above_every_water_level():
    for dunes in C.DUNES:
        c = C.Coast(dunes=dunes, land=300.0, seed=4)
        x, t = np.meshgrid(np.arange(-120, 120, 2.0), np.arange(c.belt + 10, c.belt + 300, 2.0))
        z = c.level_at(x, -t - c.stand)
        assert np.ptp(z) < 0.4 and z.min() > C.LIMITS["level"][1] + 0.5
        assert np.abs(np.diff(z, axis=0)).max() / 2.0 < 0.03
        assert c.rect[1] == pytest.approx(-c.stand - c.belt - 300.0)


def test_choices_that_do_not_fit_are_said_or_refused():
    c = C.Coast(width=60.0, slope=40.0)
    assert c.width == pytest.approx(c.wet + C.DRY_LEAST) and "at least 88 m wide" in c.notes[0]
    assert "1 of the 3 sand bars fits" in C.Coast(bars=3, sea=150.0).notes[0]
    assert "none of the 2 sand bars fit in" in C.Coast(bars=2, sea=60.0).notes[0]
    assert "at most 1 km" in C.Coast(sea=800.0, width=300.0).notes[0]
    for kw in ({"dunes": "BIG"}, {"tide": "SPRING"}, {"width": 5.0}, {"bars": 4}, {"sea": float("nan")}, {"along": "x"},
               {"seed": -1}, {"slope": True}, {"at": (1.0,)}, {"at": None}, {"level": 40.0}, {"land": 10.0}):
        with pytest.raises(C.CoastError) as e:
            C.Coast(**kw)
        assert len(str(e.value)) > 15


def test_choices_kept_and_read_back():
    import json
    c = C.Coast(dunes="HIGH", bars=3, tide="TYPED", level=-0.3, seed=12, at=(3.0, 4.0))
    d = json.loads(json.dumps(c.to_data()))
    assert C.Coast.from_data({**d, "from_a_newer_app": 1}) == c
    with pytest.raises(C.CoastError):
        C.Coast.from_data({**d, "dunes": "x"})
    with pytest.raises(C.CoastError):
        C.Coast.from_data([])


def test_beyond_meets_the_ground():
    for kw in ({}, {"along": 700.0, "sea": 600.0}):                    # at 0.5 m and at 1 m between the points
        c = C.Coast(**kw)
        t = C.make(c)
        b = C.beyond(c, t.rect)
        X, Y = np.meshgrid(b.xs, b.ys)
        x0, y0, x1, y1 = t.rect
        q = b.quads
        mx, my = X.ravel()[q].mean(1), Y.ravel()[q].mean(1)
        assert not ((mx > x0) & (mx < x1) & (my > y0)).any()           # nothing lies over the ground
        assert np.allclose(b.z.ravel()[b.rim], t.height(X.ravel()[b.rim], Y.ravel()[b.rim]), atol=2e-3)
        rx, ry = X.ravel()[b.rim], Y.ravel()[b.rim]
        assert ((rx == x0) | (rx == x1) | (ry == y0)).all() and rx.min() == x0 and rx.max() == x1 and ry.max() == y1
        a = np.cross(np.c_[X.ravel(), Y.ravel(), b.z.ravel()][q[:, 1]] - np.c_[X.ravel(), Y.ravel(), b.z.ravel()][q[:, 0]],
                     np.c_[X.ravel(), Y.ravel(), b.z.ravel()][q[:, 3]] - np.c_[X.ravel(), Y.ravel(), b.z.ravel()][q[:, 0]])
        assert (a[:, 2] > 0).all()                                     # every face looks up


def test_the_falling_tide_leaves_it_wet():
    c = C.Coast(tide="LOW")
    y = np.array([c.width - 1, c.width - 0.5 * c.wet, 0.3 * c.dry]) - c.stand
    x = np.zeros(3)
    w = c.wet_at(x, y, c.height(x, y))
    assert w[0] > 0.9 and 0.2 < w[1] <= 1.0 and w[2] == 0.0


def test_a_full_kilometre_is_worked_out_quickly():
    c = C.Coast(dunes="HIGH", bars=3, sea=760.0, along=1000.0)
    x0, y0, x1, y1 = c.rect
    assert x1 - x0 >= 1000 and y1 - y0 >= 1000 and c.step == 1.0
    assert C.make(c).points > 1_000_000
    best = steady.best(lambda: C.make(c), 3)
    assert steady.scaled(*best) < 3.0                                  # 0.6 s on the web machine
