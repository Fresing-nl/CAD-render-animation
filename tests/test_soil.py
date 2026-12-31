"""The live ground (task 0861a, ``core/soil.py``): the study's checks (0795) on invented shapes, no Blender."""

import math
import time

import numpy as np
import pytest

from fresing_render.core import soil
from tests import steady

KINDS = list(soil.SOILS)


def test_the_kinds_keep_their_numbers():
    assert KINDS == ["Dry sand", "Wet sand", "Clay", "Gravel", "Mud"]


# ---- shapes: each the same left and right ----------------------------------------------------------------------------


def prism(outline, y0, y1):
    """An outline in x, z (anticlockwise) from y0 to y1."""
    m = len(outline)
    v = [(x, y, z) for y in (y0, y1) for x, z in outline]
    f = [t for i in range(m) for t in ((i, (i + 1) % m, m + (i + 1) % m), (i, m + (i + 1) % m, m + i))]
    f += [(0, i + 1, i) for i in range(1, m - 1)] + [(m, m + i, m + i + 1) for i in range(1, m - 1)]
    return np.array(v, float), np.array(f)


def box(lx, ly, lz, at=(0, 0, 0)):
    v, f = prism([(-lx / 2, 0), (lx / 2, 0), (lx / 2, lz), (-lx / 2, lz)], -ly / 2, ly / 2)
    return v + np.array(at), f


def share(depth=0.8, half=0.4, k=1.0, top=0.7):
    """A V share: its nose at x = 0.5, ``depth`` deep, ``half`` its half width at the back."""
    v = [(-0.4, -half, top), (-0.4, half, top), (0.5, 0, top), (-0.4, -half * 0.25, -depth), (-0.4, half * 0.25, -depth),
         (0.3, 0, -depth)]
    f = [(0, 2, 1), (3, 4, 5), (0, 1, 4), (0, 4, 3), (1, 2, 5), (1, 5, 4), (2, 0, 5), (0, 3, 5)]
    return np.array(v) * k, np.array(f)


def skid(side):
    v, f = prism([(1.2, -0.04), (1.6, 0.25), (1.55, 0.3), (1.15, 0.05), (-1.5, 0.05), (-1.5, -0.04)], -0.2, 0.2)
    return v + np.array((0, side * 1.15, 0)), f


def wheel(r=0.5, w=0.3, n=48):
    a = np.arange(n) * 2 * math.pi / n
    return prism([(r * math.cos(q), r * math.sin(q)) for q in a], -w / 2, w / 2)


def at(x, y=0.0, z=0.0, yaw=0.0, pitch=0.0):
    c, s, p, q = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    M = np.eye(4)
    M[:3, :3] = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ np.array([[p, 0, q], [0, 1, 0], [-q, 0, p]])
    M[:3, 3] = x, y, z
    return M


def drive(sim, n, step=0.03, yaw=0.0, start=(0.0, 0.0), after=0, down=0):
    """The tools along a line, ``down`` pictures on the way into the ground, then away for ``after`` pictures."""
    c, s = math.cos(yaw), math.sin(yaw)
    for i in range(n):
        d = max(0, i - down) * step
        M = at(start[0] + d * c, start[1] + d * s, max(0.0, 1.0 - i / down) if down else 0.0, yaw)
        sim.step([M] * len(sim.tools), 0.04)
    for _ in range(after):
        sim.step([None] * len(sim.tools), 0.04)


def trencher(cell=0.025):
    return [soil.Tool(*share(), cell=cell)] + [soil.Tool(*skid(s), press=True, cell=cell) for s in (-1, 1)]


def moved(field):
    """How much soil lies elsewhere than it did, m3."""
    return sum(float(np.abs(t[0].astype(float) - field.undug(*k)).sum()) for k, t in field.tiles.items()) * field.cell ** 2


def column(kind, r, h, cell=0.025, hard=0.0):
    """A round column of loose soil on hard ground."""
    f = soil.Field(kind, cell=cell, hard=hard)
    n = int(2 * r / cell) + 8
    j, i = np.mgrid[-n:n, -n:n]
    S = np.where(np.hypot((i + 0.5) * cell, (j + 0.5) * cell) < r, h, 0).astype(np.float32)
    f.write(-n, -n, S, S.copy(), S > 0)
    s = soil.Sim(f)
    s.awake = set(f.tiles)
    return f, s


def rest(sim, most=1500):
    """Until nothing moves; the number of pictures it took."""
    n = 0
    while sim.awake and n < most:
        sim.step([None if t.last is None else t.last for t in sim.tools], 0.04)
        n += 1
    return n


def grid(field, r):
    """The square 2r x 2r m round the middle."""
    n = int(round(r / field.cell))
    return field.read(-n, -n, 2 * n, 2 * n)[0]


# ---- the soil stays the same -----------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
def test_no_soil_is_lost(kind):
    """To 0.1 % of what was moved, on rolling ground, with hard ground below, a tool that takes some away, and a trench
    that falls in again."""
    f = soil.Field(kind, base=lambda x, y: 0.1 * np.sin(x * 1.1) * np.cos(y * 0.7), hard=lambda x, y: x * 0 - 0.6,
                   falls=0.6, falls_time=2.0)
    tools = trencher() + [soil.Tool(*box(0.2, 0.3, 0.6, (-1.2, 0, -0.3)), takes=0.5)]
    s = soil.Sim(f, tools)
    drive(s, 70, yaw=0.5, down=10, after=40)
    assert s.taken > 0.005 and moved(f) > 0.3
    assert abs(s.amount()) < 1e-3 * moved(f)
    assert abs(s.amount()) < 1e-4                                       # (in fact a few millilitres at most)
    for S, L, _d, top in f.tiles.values():
        assert np.isfinite(S).all() and (L >= 0).all() and top == S.max()


# ---- slopes ----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
def test_a_column_falls_into_a_heap_with_the_soils_slope(kind):
    f, s = column(kind, 0.5, 0.6 if kind != "Mud" else 0.2)
    v = f.volume()
    n = rest(s)
    assert not s.awake and n < 1500
    assert f.volume() == pytest.approx(v, rel=1e-4)
    S = grid(f, 3.0)
    want = f.soil.slope
    gy, gx = np.gradient(S, f.cell)
    a = np.degrees(np.arctan(np.hypot(gx, gy)))
    flank = (S > S.max() * 0.25) & (S < S.max() * 0.75)
    assert np.median(a[flank]) == pytest.approx(want, abs=3.0)
    # round: as wide along the axes as across them
    j, i = np.nonzero(S > S.max() * 0.2)
    x, y = (i + 0.5) * f.cell - 3, (j + 0.5) * f.cell - 3
    ways = np.array([np.max(x * math.cos(q) + y * math.sin(q)) for q in np.arange(8) * math.pi / 4])
    assert np.ptp(ways) < 0.12 * ways.mean()
    assert np.array_equal(S, S[::-1]) or np.abs(S - S[::-1]).max() < 0.02


def test_dry_sand_runs_out_as_in_the_tests():
    """Columns of dry sand (Lube et al. 2004): the taller for its width, the farther it runs, about 1.2 x height / radius
    for low ones. A height map without inertia reaches at least half of it, never more."""
    far = []
    for a in (0.8, 2.0):
        f, s = column("Dry sand", 0.4, 0.4 * a)
        rest(s)
        S = grid(f, 3.0)
        far.append((math.sqrt((S > 0.004).sum() * f.cell ** 2 / math.pi) - 0.4) / 0.4)
    assert 0.4 * 0.8 < far[0] < 1.24 * 0.8 and 0.4 * 2 < far[1] < 1.24 * 2 and far[1] > 1.6 * far[0]


def test_firm_soil_stands_and_breaks_where_it_is_too_high():
    """A slit with upright walls: clay stands at 0.6 m and breaks at 3 m, dry sand falls in."""
    deep = {}
    for kind, d in (("Clay", 0.6), ("Clay", 3.0), ("Dry sand", 0.6)):
        f = soil.Field(kind, cell=0.05)
        s = soil.Sim(f, [soil.Tool(*box(1.0, 0.4, d + 1, (0, 0, -d)), takes=1.0, cell=0.05)])
        s.step([at(0)], 0.04)
        for _ in range(100):
            s.step([None], 0.04)
        x = grid(f, 0.3)
        wide = (grid(f, 2.0)[:, 40] < -0.1).sum() * 0.05
        deep[kind, d] = -x.min() / d, wide
    assert deep["Clay", 0.6][0] > 0.99 and deep["Clay", 0.6][1] < 0.55
    assert deep["Clay", 3.0][1] > 0.8
    assert deep["Dry sand", 0.6][1] > 0.8


# ---- the trench ------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
def test_left_and_right_are_equal(kind):
    f = soil.Field(kind)
    s = soil.Sim(f, trencher())
    drive(s, 70, down=8, after=5)
    S = grid(f, 3.2)
    if f.soil.stand:                                                    # it breaks along a line that is not straight
        S = np.sort(S, axis=1)
        assert np.abs(S - S[::-1]).mean() < 0.004
    else:
        assert np.abs(S - S[::-1]).max() < 0.03 and np.abs(S - S[::-1]).mean() < 0.001


def section(yaw, kind="Dry sand"):
    """The mean cross-section of a trench in this direction, every 2.5 cm from -1.5 to 1.5 m."""
    f = soil.Field(kind)
    s = soil.Sim(f, trencher())
    drive(s, 90, yaw=yaw, after=30)
    c, q = math.cos(yaw), math.sin(yaw)
    x, y = np.meshgrid(np.arange(0.8, 1.4, 0.02), np.arange(-1.5, 1.5, 0.025))
    return f.at(x * c - y * q, x * q + y * c).mean(1), s


def test_a_diagonal_trench_is_the_same_trench():
    a, b, c = (section(q)[0] for q in (0.0, math.pi / 4, 0.3))
    assert a.min() < -0.2 and a.max() > 0.1
    assert np.abs(a - b).max() < 0.06 and np.abs(a - c).max() < 0.06


@pytest.mark.parametrize("k", (1, 3, 8))
def test_a_big_share_heaps_no_higher_for_its_size(k):
    """The prototype's 4 m share pushed up nearly 8 m. The ridge beside a trench: the trench's soil, loosened, in a
    triangle with the soil's slope on both sides."""
    v, t = share(k=k)
    c = soil.cell_for([(v, False)])
    f = soil.Field("Dry sand", cell=c)
    s = soil.Sim(f, [soil.Tool(v, t, cell=c)])
    drive(s, 60, step=0.03 * max(1, k / 2))
    area = 0.5 * k * 0.8 * k
    ridge = math.sqrt(area * f.soil.swell / 2 * math.tan(math.radians(f.soil.slope)))
    high = max(t[3] for t in f.tiles.values())
    assert 0.5 * ridge < high < 1.6 * ridge
    for _ in range(50):
        s.step([None], 0.04)
    assert max(t[3] for t in f.tiles.values()) < ridge


@pytest.mark.parametrize("w", (1.0, 5.0))
def test_a_wide_blade_heaps_no_higher_for_its_width(w):
    c = 0.05
    f = soil.Field("Gravel", cell=c)
    s = soil.Sim(f, [soil.Tool(*box(0.15, w, 1.4, (0, 0, -0.3)), cell=c)])
    drive(s, 60)
    ridge = math.sqrt(w * 0.3 * f.soil.swell / 2 * math.tan(math.radians(f.soil.slope)))
    assert max(t[3] for t in f.tiles.values()) < 2.6 * ridge


def test_a_trench_without_an_end():
    """Memory only where the tool went, and the last metres as quick as the first."""
    c = 0.1
    f = soil.Field("Wet sand", cell=c)
    s = soil.Sim(f, [soil.Tool(*share(k=2), cell=c)])
    count, took = [], []
    for part in range(4):
        t = time.process_time()
        drive(s, 60, step=0.8, yaw=0.4, start=(48 * part * math.cos(0.4) - 500, 48 * part * math.sin(0.4) + 900))
        took.append(time.process_time() - t)
        count.append(len(f.tiles))
    more = np.diff(count)
    assert more.max() <= 1.3 * more.min()                               # as many tiles for every stretch …
    assert count[-1] * soil.TILE ** 2 * c * c < 190 * 14                # … and only a strip of them
    assert min(took[2:]) < 2.0 * min(took[:2])
    assert sum(a.nbytes for t in f.tiles.values() for a in t[:2]) < 190 * 14 / c ** 2 * 8
    assert abs(s.amount()) < 1e-3 * moved(f)


# ---- odd movements ---------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ("Dry sand", "Wet sand", "Clay"))      # (mud creeps on for a minute)
def test_a_tool_that_stands_still_changes_nothing(kind):
    f = soil.Field(kind)
    s = soil.Sim(f, trencher())
    drive(s, 40)
    n = rest(s)
    assert n < 1500 and not s.awake
    old = dict(f.tiles)
    for _ in range(20):
        assert s.step([t.last for t in s.tools], 0.04) == set()
    assert f.tiles == old or all(f.tiles[k] is old[k] for k in old)
    assert len(f.tiles) == len(old)


def test_a_tool_that_turns_on_the_spot():
    f = soil.Field("Dry sand")
    s = soil.Sim(f, [soil.Tool(*share())])
    high = []
    for i in range(126):
        s.step([at(0, yaw=i * 0.1)], 0.04)
        high.append(max(t[3] for t in f.tiles.values()))
    S = grid(f, 3.0)
    assert np.argwhere(np.abs(S) > 1e-3).min() > 20                     # it stays round the tool
    assert max(high) < 0.6 and high[-1] <= high[62] + 0.03              # two turns heap no higher than one
    assert abs(s.amount()) < 1e-3 * moved(f)


def test_twice_through_its_own_trench():
    f = soil.Field("Dry sand")
    s = soil.Sim(f, [soil.Tool(*share())])
    drive(s, 80, after=20)
    first = f.read(20, -80, 40, 160)[0]
    drive(s, 80, after=20)
    second = f.read(20, -80, 40, 160)[0]
    assert second.min() == pytest.approx(first.min(), abs=0.1)
    assert second.max() < first.max() + 0.08
    assert abs(s.amount()) < 1e-3 * moved(f)


def test_a_tool_that_leaves_the_ground():
    f = soil.Field("Dry sand")
    s = soil.Sim(f, trencher())
    drive(s, 40)
    for i in range(60):
        s.step([at(39 * 0.03, z=i * 0.03)] * 3, 0.04)
    rest(s)
    old = dict(f.tiles)
    drive(s, 10)                                                        # (and in again: that is another cut)
    assert not all(f.tiles[k] is old[k] for k in old)
    S = np.stack([t[0] for t in old.values()])
    slope = math.tan(math.radians(f.soil.slope))
    for k, more in ((4, 1.15), (1, 1.4)):                               # nothing is left standing (one cell: a crumb's worth)
        steep = max(np.abs(S[:, k:] - S[:, :-k]).max(), np.abs(S[..., k:] - S[..., :-k]).max()) / (k * f.cell)
        assert steep < slope * more


def test_a_jump_cuts_nothing_on_the_way():
    for far in (5.0, 300.0):
        f = soil.Field("Dry sand")
        s = soil.Sim(f, [soil.Tool(*share())])
        drive(s, 10)
        s.step([at(far)], 0.04)
        for _ in range(10):
            s.step([at(far)], 0.04)
        assert f.at(np.linspace(1.9, far - 1.9, 50), 0 * np.linspace(1.9, far - 1.9, 50)) == pytest.approx(0, abs=1e-6)
        assert f.at([far], [0.0])[0] < -0.5
        assert 0.1 < max(t[3] for t in f.tiles.values()) < 0.9
        assert abs(s.amount()) < 1e-3 * moved(f)


def test_a_quick_tool_cuts_the_whole_way():
    """1 m in one picture: no islands are left between."""
    f = soil.Field("Wet sand")
    s = soil.Sim(f, [soil.Tool(*share())])
    drive(s, 6, step=1.0)
    x = np.linspace(0, 5, 201)
    assert f.at(x, 0 * x).max() < -0.2 and np.abs(np.diff(f.at(x[:180], 0 * x[:180]))).max() < 0.06


def test_a_tool_over_the_ground_does_nothing():
    f = soil.Field("Dry sand", base=lambda x, y: 0.2 * np.sin(x))
    s = soil.Sim(f, [soil.Tool(*box(1, 1, 1))])
    for i in range(10):
        assert s.step([at(i * 0.1, z=0.25)], 0.04) == set()
    assert not f.tiles and s.amount() == 0


def test_a_pipe_under_the_ground_loosens_it():
    f = soil.Field("Clay")
    s = soil.Sim(f, [soil.Tool(*box(0.4, 0.1, 0.1, (0, 0, -0.4)))])
    drive(s, 40)
    S = grid(f, 1.5)
    assert 0.02 < S.max() < 0.2 and S.min() > -0.05                     # it rises a little, no trench to the sky
    assert abs(s.amount()) < 1e-3 * moved(f)


# ---- what the independent tester found ------------------------------------------------------------------------------


def inside(sim, tool):
    """How far the soil stands into a tool, per cell it covers: 0 = up to its underside."""
    i0, j0, lo, top = tool._zlo
    S = sim.f.read(i0, j0, lo.shape[1], lo.shape[0])[0]
    m = np.isfinite(lo) & (S < top)                                     # (soil may lie on it)
    return (S - lo)[m]


@pytest.mark.parametrize("kind,h", (("Wet sand", 0.6), ("Clay", 2.0)))
def test_a_step_in_the_terrain_stands(kind, h):
    """It fell down along its whole length, 50 m in 2 s, once a tool came near."""
    f = soil.Field(kind, base=lambda x, y: np.where(x > 1, h, 0.0))
    s = soil.Sim(f, [soil.Tool(*box(0.6, 0.8, 1, (0, 0, -0.2)))])
    drive(s, 50)
    for _ in range(50):
        s.step([None], 0.04)
    assert max(abs(k[1]) for k in f.tiles) <= 3 and abs(s.amount()) < 1e-4
    x, y = np.full(9, 1.3), np.linspace(2, 10, 9)
    assert f.at(x, y) == pytest.approx(h) and f.at(x, -y) == pytest.approx(h)


def test_a_tool_pushes_no_soil_into_another():
    s = soil.Sim(soil.Field("Dry sand"), trencher())
    drive(s, 60)
    assert all((inside(s, t) > 0.03).mean() < 0.01 for t in s.tools)
    for way in (lambda i: (at(-1.5 + i * 0.03), at(1.5 - i * 0.03)), lambda i: (at(i * 0.03, -0.3), at(i * 0.03, 0.3))):
        s = soil.Sim(soil.Field("Dry sand"), [soil.Tool(*box(0.5, 0.5, 1, (0, 0, -0.3))) for _ in "ab"])
        for i in range(39):
            s.step(way(i), 0.04)
        assert all((inside(s, t) > 0.05).mean() < 0.01 for t in s.tools)
        assert abs(s.amount()) < 1e-4


def test_soil_runs_over_a_low_blade():
    """It stood as a wall a metre above it."""
    for top in (0.2, 0.5):
        f = soil.Field("Dry sand")
        s = soil.Sim(f, [soil.Tool(*box(0.15, 3, 0.3 + top, (0, 0, -0.3)))])
        drive(s, 100)
        assert top - 0.1 < max(float(f.at([x], [0.0])[0]) for x in np.arange(3.05, 3.4, 0.025)) < top + 0.2
        assert np.ptp(f.at(np.arange(1.0, 2.0, 0.025), np.zeros(40))) < 0.06      # and lies even behind it


def test_soil_lies_in_an_open_channel():
    """No comb of slots inside it."""
    parts = [box(0.6, 0.6, 0.03, (0, 0, -0.3)), box(0.03, 0.6, 0.4, (-0.285, 0, -0.3)), box(0.03, 0.6, 0.4, (0.285, 0, -0.3))]
    n = np.cumsum([0] + [len(v) for v, _t in parts])
    s = soil.Sim(soil.Field("Dry sand"), [soil.Tool(np.concatenate([v for v, _t in parts]),
                                                    np.concatenate([t + k for (_v, t), k in zip(parts, n)]))])
    drive(s, 60)
    x = np.arange(1.77 - 0.1, 1.77 + 0.2, 0.025)
    S = s.f.at(x, 0 * x)
    assert np.abs(np.diff(S)).max() < 0.05 and S.min() > -0.25


def test_a_dredge_head_under_the_ground_takes_the_soil():
    f = soil.Field("Dry sand")
    s = soil.Sim(f, [soil.Tool(*box(0.3, 0.3, 0.3, (0, 0, -0.45)), takes=1.0)])
    for _ in range(150):
        s.step([at(0)], 0.04)
    assert s.taken > 0.2 and f.at([0.0], [0.0])[0] == pytest.approx(-0.45, abs=0.03) and f.at([0.4], [0.0])[0] < -0.1


@pytest.mark.parametrize("kind,deg", (("Dry sand", 40), ("Wet sand", 45), ("Mud", 10)))
def test_a_steep_hill_stays_a_hill(kind, deg):
    """What was dug runs down and stops; nothing eats its way up."""
    f = soil.Field(kind, base=lambda x, y: y * math.tan(math.radians(deg)))
    s = soil.Sim(f, [soil.Tool(*box(0.6, 0.6, 1, (0, 0, -0.3)))])
    drive(s, 40, after=200)
    ys = [k[1] for k, t in f.tiles.items() if np.abs(t[0] - f.undug(*k)).max() > 1e-3]
    assert -9 <= min(ys) and max(ys) <= 1 and len(f.tiles) < 45


def test_no_single_cell_stays_a_pit():
    f = soil.Field("Wet sand")
    s = soil.Sim(f, trencher())
    drive(s, 200, after=60)
    S = f.read(-40, -80, 320, 160)[0]
    c = S[1:-1, 1:-1]
    ring = np.min([S[1 + a:159 + a, 1 + b:319 + b] for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b], 0)
    assert (ring - c).max() < 0.03


def test_a_part_drawn_far_from_its_origin():
    v, t = box(0.6, 0.6, 1, (0, 0, -0.3))
    got = []
    for o in (0.0, 1000.0):
        f = soil.Field("Dry sand")
        s = soil.Sim(f, [soil.Tool(v + np.array((o, 0, 0)), t)])
        drive(s, 10, start=(-o, 0))
        s.step([at(5 - o)], 0.04)
        assert f.at([2.5], [0.0])[0] == 0 and f.at([5.0], [0.0])[0] == pytest.approx(-0.3, abs=0.01)
        got.append(grid(f, 1.0))
    assert np.abs(got[0] - got[1]).max() < 1e-3


def test_half_a_turn_in_one_picture():
    f = soil.Field("Clay")
    s = soil.Sim(f, [soil.Tool(*box(0.7, 0.1, 0.6, (0.7, 0, -0.2)), takes=1.0)])
    s.step([at(0)], 0.04)
    s.step([at(0, yaw=math.pi)], 0.04)
    side = f.at([0.0, 0.0], [0.7, -0.7])
    assert side.min() < -0.15 and side.max() == 0                       # over one side, whichever


def test_tools_belong_to_their_sim():
    t = soil.Tool(*share())
    a, b, c = (soil.Sim(soil.Field("Dry sand"), [q]) for q in (t, t, soil.Tool(*share())))
    for i in range(20):
        a.step([at(i * 0.03)], 0.04)
        b.step([at(5 - i * 0.05)], 0.04)
        c.step([at(i * 0.03)], 0.04)
    assert np.array_equal(grid(a.f, 2.0), grid(c.f, 2.0)) and t.last is None


def test_answers_in_words():
    with pytest.raises(ValueError, match="No soil is called 'sand'"):
        soil.Field("sand")
    assert soil.Field(3).soil.name == "Gravel"
    with pytest.raises(ValueError, match="face without its corners"):
        soil.Tool(np.zeros((3, 3)), [(0, 1, 5)])
    assert soil.cell_for([(np.zeros((0, 3)), False), (share()[0], False)]) == 0.025
    f = soil.Field("Dry sand", hard=lambda x, y: x * float("nan"))      # no height there: none
    s = soil.Sim(f, [soil.Tool(*share(), takes=float("nan"))])
    for dt in (float("nan"), float("inf"), 0.04):
        s.step([at(0)], dt)
    assert f.at([0.0], [0.0])[0] < -0.7 and s.taken == 0


def test_a_film_without_a_movement_is_the_ground_at_the_start():
    film = soil.Film(soil.Sim(soil.Field("Dry sand"), [soil.Tool(*share())]), [[at(i * 0.03)] for i in range(10)])
    assert film.work(9) and film.sim.f.tiles
    film.change([])
    assert film.work(0) and not film.sim.f.tiles


# ---- what the user sets ----------------------------------------------------------------------------------------------


def test_hard_ground_is_not_cut():
    f = soil.Field("Dry sand", hard=lambda x, y: -0.3 + 0 * x)
    s = soil.Sim(f, trencher())
    drive(s, 60, after=10)
    low = min(float(t[0].min()) for t in f.tiles.values())
    assert -0.3001 < low < -0.25


def test_hard_ground_over_the_soil_stays_as_it_is():
    f = soil.Field("Dry sand", hard=0.5)
    s = soil.Sim(f, trencher())
    drive(s, 20)
    assert all(np.abs(t[0]).max() < 1e-6 for t in f.tiles.values())


def test_a_tool_that_takes_the_soil_away():
    """A suction pipe: no heap, and where it stands the sand runs in to it in a funnel."""
    f = soil.Field("Dry sand")
    s = soil.Sim(f, [soil.Tool(*box(0.3, 0.3, 2.0, (0, 0, -0.8)), takes=1.0)])
    for _ in range(150):
        s.step([at(0)], 0.04)
    S = grid(f, 3.0)
    assert S.max() < 0.005 and S.min() == pytest.approx(-0.8, abs=0.05)
    r = math.sqrt((S < -0.05).sum() * f.cell ** 2 / math.pi)
    assert 0.8 < r < 1.6                                                # 0.8 m deep at 33 degrees: about 1.3 m
    assert s.taken == pytest.approx(-f.volume(), rel=1e-4) and s.taken > 0.5


def fell(share_, seconds=12.0, time_=6.0, dt=0.04, kind="Wet sand"):
    f = soil.Field(kind, falls=share_, falls_time=time_)
    s = soil.Sim(f, [soil.Tool(*share())])
    drive(s, 60)
    deep = [-float(f.at([0.9], [0.0])[0])]
    for _ in range(int(seconds / dt)):
        s.step([None], dt)
        deep.append(-float(f.at([0.9], [0.0])[0]))
    return deep, f, s


def test_a_trench_falls_in_again():
    open_, half, full = (fell(q) for q in (0.0, 0.5, 1.0))
    a, b, c = (q[0][-1] for q in (open_, half, full))
    assert a > 0.2 and 0.4 * a < b < 0.8 * a and c < 0.12 * a
    for _d, f, s in (half, full):
        assert abs(s.amount()) < 1e-3 * moved(open_[1])
        assert not s.falling and not s.awake                            # done: it costs nothing any more
    S = grid(full[1], 2.5)
    assert np.abs(S[60:140, 110:160]).max() < 0.1                       # the heaps are gone too
    steps = -np.diff(full[0])
    assert steps.max() < 0.06                                           # little by little
    assert abs(fell(1.0, dt=0.02)[0][-1] - c) < 0.05                    # whatever the picture rate


def test_a_wheel_leaves_a_track():
    f = soil.Field("Wet sand")
    s = soil.Sim(f, [soil.Tool(*wheel(), press=True)])
    for i in range(80):
        s.step([at(i * 0.03, z=0.45, pitch=i * 0.06)], 0.04)
    x = np.arange(0.4, 1.6, 0.025)
    assert np.abs(f.at(x, 0 * x) + 0.047).max() < 0.005                 # even, nearly 5 cm deep
    assert s.packed > 0.4 * 2.4 * 0.3 * 0.05
    assert abs(s.amount()) < 1e-3 * moved(f)


def test_the_height_it_counts_from():
    """Ground 2,000 m up: the same trench to a hundredth of a millimetre (32-bit numbers)."""
    got = []
    for z in (0.0, 2000.0):
        f = soil.Field("Dry sand", base=lambda x, y, z=z: z + 0.1 * np.sin(x), z0=z)
        s = soil.Sim(f, [soil.Tool(*share())])
        for i in range(30):
            s.step([at(i * 0.03, z=z)], 0.04)
        got.append(grid(f, 2.0))
    assert np.abs(got[0] - got[1]).max() < 1e-4


# ---- parts -----------------------------------------------------------------------------------------------------------


def test_a_tool_is_the_same_however_its_faces_are_cut():
    v, t = box(1.0, 0.6, 0.5, (0, 0, -0.3))
    k = 4                                                               # each face in 16
    vv, tt = [], []
    for a, b, c in v[t]:
        p = lambda i, j: a + (b - a) * i / k + (c - a) * j / k
        for i in range(k):
            for j in range(k - i):
                tt.append(range(len(vv), len(vv) + 3))
                vv += [p(i, j), p(i + 1, j), p(i, j + 1)]
                if i + j < k - 1:
                    tt.append(range(len(vv), len(vv) + 3))
                    vv += [p(i + 1, j), p(i + 1, j + 1), p(i, j + 1)]
    got = []
    for shape in ((v, t), (np.array(vv), np.array([list(q) for q in tt]))):
        f = soil.Field("Dry sand")
        drive(soil.Sim(f, [soil.Tool(*shape)]), 25)
        got.append(grid(f, 2.0))
    assert np.abs(got[0] - got[1]).max() < 0.01


def test_odd_parts():
    with pytest.raises(ValueError, match="no surface"):
        soil.Tool(np.zeros((0, 3)), np.zeros((0, 3), int), name="Tooth")
    with pytest.raises(ValueError, match="broken points"):
        soil.Tool([(0, 0, 0), (1, 0, 0), (0, float("nan"), 0)], [(0, 1, 2)])
    f = soil.Field("Dry sand")
    odd = [soil.Tool(*box(0.004, 0.004, 1, (0, 0, -0.5))),              # smaller than a cell
           soil.Tool([(0, 0, -0.3), (1, 0, -0.3), (0, 1, -0.3)], [(0, 1, 2)]),      # one face
           soil.Tool([(0, 0, 0), (0, 0, 0), (0, 0, 0)], [(0, 1, 2)])]   # no size at all
    s = soil.Sim(f, odd)
    for i in range(10):
        s.step([at(i * 0.05), at(3 + i * 0.05), at(-3)], 0.04)
    assert abs(s.amount()) < 1e-5 and f.at([0.2], [0.0])[0] < -0.05


def test_places_that_make_no_sense():
    f = soil.Field("Dry sand")
    s = soil.Sim(f, [soil.Tool(*share())])
    s.step([at(0)], 0.04)
    old = dict(f.tiles)
    bad = at(0)
    bad[0, 3] = float("nan")
    for M in (bad, np.eye(3), None):
        s.step([M], 0.0)
        assert s.tools[0].last is None and len(f.tiles) == len(old)
    s.step([], 0.04)
    s.step([at(0)], -1.0)
    assert np.isfinite(grid(f, 2.0)).all()


def test_the_cell_that_fits():
    assert soil.cell_for([(share()[0], False)]) == 0.025
    assert soil.cell_for([(share(k=3)[0], False)]) in (0.05, 0.10)
    assert soil.cell_for([(share(k=10)[0], False)]) == 0.25
    assert soil.cell_for([(share(k=10)[0], False), (skid(1)[0], True)]) == 0.025
    assert soil.cell_for([(wheel(w=0.8)[0], True)]) == 0.05
    assert soil.cell_for([(box(30, 30, 30)[0], False), (box(0.01, 0.01, 0.01)[0], False)]) in (0.05, 0.10)
    assert all(abs(0.5 / c - round(0.5 / c)) < 1e-9 for c in soil.CELLS)      # they fit the app's terrain


# ---- a film ----------------------------------------------------------------------------------------------------------


def film(n=40, **kw):
    f = soil.Field("Clay", base=lambda x, y: 0.05 * np.sin(x), falls=0.3, falls_time=3.0)
    path = [[at(i * 0.05, yaw=0.01 * i)] * 3 if i < 30 else [None] * 3 for i in range(n)]
    return soil.Film(soil.Sim(f, trencher()), path, **kw), path


def shot(fi):
    return {k: (t[0].copy(), t[1].copy()) for k, t in fi.sim.f.tiles.items()}, fi.sim.crumbs()


def same(a, b):
    return (a[0].keys() == b[0].keys() and all(np.array_equal(p, q) for k in a[0] for p, q in zip(a[0][k], b[0][k]))
            and np.array_equal(a[1], b[1]))


def test_a_jump_gives_what_playing_gives():
    """To the last bit, crumbs too: played, jumped to, backwards, stopped halfway, with few states kept."""
    fi, _p = film(every=5)
    play = {}
    for k in range(40):
        assert fi.work(k)
        play[k] = shot(fi)
    for k in (37, 3, 22, 21, 0, 39):
        fi.work(k)
        assert same(shot(fi), play[k])
    fresh, _p = film(every=50)
    fresh.work(31)
    assert same(shot(fresh), play[31])
    slow, _p = film(every=7)
    n = 0
    while not slow.work(20, budget=0.0):
        n += 1
        assert n < 1000
    assert same(shot(slow), play[20])


def test_another_movement_keeps_what_came_before():
    fi, path = film()
    fi.work(39)
    new = [list(p) for p in path]
    for i in range(18, 30):
        new[i] = [at(i * 0.05, 0.2)] * 3
    assert fi.change(new) == 18
    assert max(fi.marks) < 18
    fi.work(35)
    other = soil.Film(soil.Sim(soil.Field("Clay", base=fi.sim.f.base, falls=0.3, falls_time=3.0), trencher()), new)
    other.work(35)
    assert same(shot(fi), shot(other))
    assert fi.change(new[:10]) == 10 and fi.work(35) and fi.k == 9
    assert soil.Film(soil.Sim(soil.Field()), []).work(5)


def test_kept_states_stay_small():
    f = soil.Field("Dry sand")
    path = [[at(i * 0.05)] for i in range(240)]
    fi = soil.Film(soil.Sim(f, [soil.Tool(*share())]), path, every=1, limit_mb=30)
    fi.work(239)
    assert fi.memory_mb() < 45 and 8 <= len(fi.marks) < 240
    a = shot(fi)
    fi.work(100)
    fi.work(239)
    assert same(shot(fi), a)


# ---- crumbs ----------------------------------------------------------------------------------------------------------


def test_crumbs_come_off_and_go():
    f = soil.Field("Clay")
    s = soil.Sim(f, trencher())
    drive(s, 40)
    c = s.crumbs()
    assert 100 < len(c) <= soil.ALIVE + 200 and np.isfinite(c).all()
    assert (c[:, 3] >= 0).all() and c[:, 3].max() < 0.06
    assert (c[:, 2] >= f.at(c[:, 0], c[:, 1]) - 1e-4).all()             # none under the ground
    assert np.abs(c[:, 1]).max() < 2.5
    s.step([None] * 3, 0.04)
    rest(s)
    for _ in range(101):
        s.step([None] * 3, 0.04)
    assert len(s.crumbs()) == 0
    q = soil.Sim(soil.Field("Clay"), trencher(), crumbs=False)
    drive(q, 5)
    assert len(q.crumbs()) == 0


# ---- speed -----------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind,yaw", [(k, 0.0) for k in KINDS] + [("Dry sand", math.pi / 4), ("Clay", math.pi / 4)])
def test_25_ms_a_picture_for_the_trencher(kind, yaw):
    """Study 0795: 30 – 58 ms in the prototype, and 1.5 x that for a diagonal trench. Processor time on the yardstick;
    the median of 10 pictures in the middle of the trench, the best of four such stretches."""
    s = soil.Sim(soil.Field(kind, base=lambda x, y: 0.05 * np.sin(x * 1.3) * np.cos(y)), trencher())
    drive(s, 45, yaw=yaw)
    best, yard = 1e9, 1e9
    i = 45
    for _ in range(4):
        took = []
        for _k in range(10):
            M = at(i * 0.03 * math.cos(yaw), i * 0.03 * math.sin(yaw), yaw=yaw)
            t = time.process_time()
            s.step([M] * 3, 0.04)
            s.crumbs()
            took.append(time.process_time() - t)
            i += 1
        best = min(best, float(np.median(took)))
        yard = min(yard, steady.yardstick())
    assert steady.scaled(best, yard) < 0.025


@pytest.mark.parametrize("on", [0.08, 0.6, 0.85, 1.0, 1.3])
def test_a_wheel_that_rolls_fast_presses_no_holes(on):
    """At 1 m a picture a small wheel turns by a little more than half a turn: that looks like rolling back, and it was moved round the axis of
    that – half a metre down between two pictures, a dark oval in its print at every other one (task 0879b)."""
    r = 0.3
    v, f = wheel(r, 0.3)
    sim = soil.Sim(soil.Field("Dry sand", cell=0.05), [soil.Tool(v, f, press=True, cell=0.05)])
    for k in range(int(8.0 / on)):
        sim.step([at(on * k, 0.0, r - 0.03, pitch=on * k / r)], 0.04)
    x = np.arange(1.0, on * (int(8.0 / on) - 1) - 1.0, 0.05)
    z = sim.f.at(x, 0 * x)
    assert -0.045 < z.min() and z.max() < -0.01, (on, z.min(), z.max())
