"""A deep, narrow slot in the live ground (task 0869a, ``soil.Slot``): walls that hold, soil that comes up, the slot shut
behind the part, and what lies under the ground. Invented shapes, no Blender."""

import math
import time

import numpy as np
import pytest

from fresing_render.core import soil
from tests import steady
from tests.test_soil import KINDS, at, box, moved, prism, rest, share

SHUT = [k for k in KINDS if soil.SOILS[k].shuts]


def boom(depth=8.0, width=1.0, lean=5.0, thick=1.2, up=1.5):
    """A digging boom that leans back: at the ground from x = 0 on, its tip ``lean`` m behind and ``depth`` m deep."""
    k = lean / depth
    return prism([(-lean, -depth), (-lean + thick, -depth), (thick + up * k, up), (up * k, up)], -width / 2, width / 2)


def digger(kind, slot=None, depth=8.0, width=1.0, lean=None, base=None, **kw):
    slot = slot or soil.Slot()
    v, t = boom(depth, width, depth * 0.5 if lean is None else lean)
    c = soil.cell_for([(v, False, slot)])
    return soil.Sim(soil.Field(kind, base=base, cell=c, **kw), [soil.Tool(v, t, cell=c, slot=slot)])


def go(sim, metres, step=0.1, yaw=0.0, start=(0.0, 0.0), down=20, z=0.0, first=0.0, see=None):
    """Down into the ground at ``start``, then ``metres`` on. Returns where it ends."""
    c, s = math.cos(yaw), math.sin(yaw)
    d = 0.0
    top = float(np.ptp(sim.tools[0].points[2])) + 0.2
    for k in range(down):
        sim.step([at(start[0], start[1], z + top * (1 - k / down), yaw)] * len(sim.tools), 0.04)
    for k in range(int(round(metres / step)) + 1):
        d = first + k * step
        sim.step([at(start[0] + d * c, start[1] + d * s, z, yaw)] * len(sim.tools), 0.04)
        if see:
            see(d)
    return d


def across_at(f, x, y=0.0, yaw=0.0, reach=6.0):
    """The ground square across a slot, as a ``Profile``, and how far each of its places lies to the left."""
    q = (np.arange(-round(reach / f.cell), round(reach / f.cell)) + 0.5) * f.cell
    return f.profile(x - q * math.sin(yaw), y + q * math.cos(yaw)), q


# ---- 1: the walls hold -------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("depth,width", [(8.0, 1.0), (10.0, 0.3), (5.0, 3.0)])
def test_the_walls_stand_upright_round_the_part(kind, depth, width):
    s = digger(kind, depth=depth, width=width, lean=2.0)
    f = s.f
    go(s, 5.0)
    for x in (5.0 - 2.0 + 0.3, 5.0 - 1.0):
        p, q = across_at(f, x)
        inside = np.abs(q) < width / 2 - f.cell / 2
        beside = (np.abs(q) > width / 2 + f.cell / 2) & (np.abs(q) < width / 2 + soil.BERM)
        want = -depth if x < 3.5 else -depth / 2
        assert (p.top[inside] < want * 0.8).all() and p.open[inside].all() and p.slot[inside].all()
        assert (np.abs(p.top[beside]) < 0.12).all() and not p.slot[beside].any()
    assert (f.read(-400, -400, 800, 800)[0] > -depth - 0.01).all()


@pytest.mark.parametrize("yaw", [0.0, 0.4, math.pi / 4, 2.0])
def test_a_wall_is_straight_in_any_direction(yaw):
    """``Field.walls`` puts the cells on both sides of a wall onto it."""
    s = digger("Clay", depth=4.0, width=0.8)
    go(s, 6.0, yaw=yaw)
    n = int(9 / s.f.cell)
    dx, dy = s.f.walls(-n, -n, 2 * n, 2 * n)
    m = (np.arange(2 * n) - n + 0.5) * s.f.cell
    x, y = m[None] + dx, m[:, None] + dy
    a, t = x * math.cos(yaw) + y * math.sin(yaw), -x * math.sin(yaw) + y * math.cos(yaw)
    on = ((dx != 0) | (dy != 0)) & (a > 0.5) & (a < 4.0)
    assert on.sum() > 80
    assert np.abs(np.abs(t[on]) - 0.4).max() < 0.02
    assert np.hypot(dx, dy).max() < 1.5 * s.f.cell
    wall = s.f.profile(np.array([2 * math.cos(yaw) - 0.35 * math.sin(yaw)]), np.array([2 * math.sin(yaw) + 0.35 * math.cos(yaw)])).wall
    assert abs(float(wall[0]) - 0.05) < s.f.cell                        # 5 cm inside the left wall


def test_a_box_behind_holds_it_open():
    s = digger("Dry sand", soil.Slot(within=2.0, hold=3.0), depth=4.0, lean=1.0)
    d = go(s, 9.0)
    back = d - 1.0
    assert s.f.at([back - 2.8], [0.05])[0] == pytest.approx(-4.0, abs=0.02)
    assert s.f.at([back - 5.3], [0.05])[0] > -0.6


# ---- 2: behind it --------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", SHUT)
def test_it_falls_shut_behind_it_and_leaves_a_shallow_dip(kind):
    s = digger(kind, soil.Slot(within=4.0), lean=2.0)
    d = go(s, 12.0)
    back, f = d - 2.0, s.f
    tops = [f.at([back - q], [0.05])[0] for q in (0.0, 1.0, 2.0, 3.0, 4.2)]
    assert tops[0] < -7.5 and all(b > a + 0.5 for a, b in zip(tops, tops[1:4]))
    p, q = across_at(f, back - 5.0)
    assert -1.0 < p.top.min() < 0.02 and not p.open.any()               # a dip, no crater
    assert (p.top[np.abs(q) < 0.4] < 0.1).all()
    assert np.abs(p.top[np.abs(q) > 5]).max() < 0.02                    # … and nothing far beside it
    assert (p.loose[np.abs(q) < 0.4] > 1).all()                         # loose soil on top
    assert rest(s) < (400 if kind != "Mud" else 1400)                  # (mud creeps on for a while)


def test_clay_stays_open_and_a_share_between():
    for kind, slot, left in (("Clay", soil.Slot(within=3), 1.0), ("Dry sand", soil.Slot(within=3, shuts=0), 1.0),
                             ("Dry sand", soil.Slot(within=3, shuts=0.5), 0.55), ("Clay", soil.Slot(within=3, shuts=1), 0.0)):
        s = digger(kind, slot, depth=6.0, lean=2.0)
        go(s, 9.0)
        for _ in range(60):
            s.step([s.tools[0].last], 0.04)
        p, q = across_at(s.f, 2.0)
        mid = np.abs(q) < 0.4
        assert -p.top[mid].mean() / 6.0 == pytest.approx(left, abs=0.08)
        assert p.open[mid].all() == (left > 0) and np.allclose(p.bottom[mid], -6.0, atol=0.02)


def test_how_far_it_is_shut_goes_by_metres_not_by_time():
    out = []
    for step in (0.02, 0.2):
        s = digger("Wet sand", soil.Slot(within=4), depth=4.0, lean=1.0)
        go(s, 8.0, step=step)
        out.append(np.array([s.f.at([8.0 - 1.0 - q], [0.05])[0] for q in (0.5, 1.5, 2.5, 3.5)]))
    assert np.abs(out[0] - out[1]).max() < 0.25


# ---- the books, what comes up ------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", KINDS)
@pytest.mark.parametrize("slot", [soil.Slot(within=3), soil.Slot(within=2, shuts=0.4, up=0.3, heaps="right"),
                                  soil.Slot(within=3, up=0.5, heaps="away")], ids=["usual", "right", "away"])
def test_no_soil_is_lost(kind, slot):
    s = digger(kind, slot, depth=4.0, base=lambda x, y: 0.2 * np.sin(x * 0.8) + 0.1 * y, hard=lambda x, y: x * 0 - 3.7)
    go(s, 8.0, yaw=0.5)
    for _ in range(30):
        s.step([None], 0.04)
    assert abs(s.amount()) < 1e-3 * moved(s.f) and abs(s.amount()) < 1e-3
    for S, L, _d, top in s.f.tiles.values():
        assert np.isfinite(S).all() and (L >= 0).all() and top == S.max()
    assert all((t[1] >= 0).all() for t in s.f.slots.values())


def test_what_comes_up_lies_where_it_was_asked():
    dug = 5.0 * 1.0
    for heaps, up in (("both", 0.1), ("both", 0.3), ("left", 0.2), ("right", 0.2), ("away", 0.25)):
        s = digger("Dry sand", soil.Slot(within=50, up=up, heaps=heaps), depth=5.0, lean=1.0)      # (measured before the dip comes)
        go(s, 14.0)
        c = s.f.cell
        S = s.f.read(int(4 / c), int(-8 / c), int(3 / c), int(16 / c))[0]
        y = (np.arange(S.shape[0]) + 0.5) * c - 8
        sec = np.maximum(S, 0).mean(1) * c / soil.SOILS["Dry sand"].swell
        left, right = sec[y > 0].sum(), sec[y < 0].sum()
        want = {"both": (up / 2, up / 2), "left": (up, 0), "right": (0, up), "away": (0, 0)}[heaps]
        assert left == pytest.approx(want[0] * dug, abs=0.08) and right == pytest.approx(want[1] * dug, abs=0.08)
        if heaps == "away":
            assert s.taken == pytest.approx(up * dug * 15.7, rel=0.05)     # (with the boom's own length)
        else:
            assert s.taken == 0


def test_the_heap_is_as_steep_as_its_soil():
    for kind in ("Dry sand", "Clay"):
        s = digger(kind, depth=6.0, lean=2.0)
        go(s, 12.0)
        rest(s)
        p, q = across_at(s.f, 5.0)
        m = (q > 0.8) & (p.top > 0.15)
        slope = np.degrees(np.arctan(np.abs(np.diff(p.top[m])) / s.f.cell))
        assert np.median(slope) < soil.SOILS[kind].slope + 6 and p.top.max() > 0.3


# ---- 4, 5: the depth changes; what lies under the ground ---------------------------------------------------------------


def test_the_depth_changes_while_it_goes():
    """4 m, then 8 m, then up and out: the profile knows all of it when the slot is shut again."""
    s = digger("Dry sand", soil.Slot(within=3), lean=1.0)
    way = lambda x: float(np.interp(x, [0, 8, 11, 18, 23], [4.0, 4.0, 0.0, 0.0, 8.5]))      # noqa: E731
    for k in range(20):
        s.step([at(0, 0, 9 - 5 * k / 20)], 0.04)
    for x in np.arange(0, 28.05, 0.1):
        s.step([at(x, 0, way(x))], 0.04)
    f = s.f
    assert not s.open and not s.f.profile(np.arange(-3, 28, 0.1), np.full(310, 0.05)).open.any()
    deep = f.profile(np.array([4.0, 6.0, 14.0, 16.0]), np.full(4, 0.05))
    assert np.allclose(deep.bottom, (-4, -4, -8, -8), atol=0.05)
    assert (deep.top > -1.0).all() and deep.slot.all()
    x = np.arange(17.5, 22, 0.25)
    up = f.profile(x, np.full(len(x), 0.05))
    b = up.bottom[np.isfinite(up.bottom)]
    assert len(b) > 8 and (np.diff(b) > -0.02).all() and b[-1] > -2
    assert np.isnan(f.profile(np.array([26.0]), np.array([0.05])).bottom[0])


def test_the_profile_tells_disturbed_soil_from_the_rest():
    s = digger("Wet sand", soil.Slot(within=3), base=lambda x, y: 100 + 0.05 * x, z0=100.0, depth=6.0, lean=2.0)
    for k in range(150):
        s.step([at(0.1 * k, 0, 100.0 + max(0, 7 - k / 3))], 0.04)
    p, q = across_at(s.f, 5.0)
    mid, far = np.abs(q) < 0.4, np.abs(q) > 5
    assert p.slot[mid].all() and not p.slot[np.abs(q) > 0.6].any() and not p.open.any()
    assert np.allclose(p.bottom[mid], -6.0, atol=0.05) and np.isnan(p.bottom[far]).all()
    assert np.allclose(p.firm[mid], p.bottom[mid])                      # all of the shut slot is disturbed
    assert np.allclose(p.undug, 0.25, atol=0.01) and np.allclose(p.firm[far], p.undug[far])
    heap = (np.abs(q) > 1.0) & (p.top > p.undug + 0.1)
    assert heap.any() and np.allclose(p.firm[heap], p.undug[heap], atol=0.05)      # a heap lies on ground nobody touched
    assert (p.firm <= p.top + 1e-6).all()


# ---- odd ways ------------------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["Dry sand", "Clay", "Mud"])
def test_standing_still_changes_nothing(kind):
    s = digger(kind, depth=5.0)
    go(s, 5.0)
    rest(s)
    old, slots = dict(s.f.tiles), dict(s.f.slots)
    for _ in range(50):
        assert not s.step([s.tools[0].last], 0.04)
    assert all(s.f.tiles[k] is t for k, t in old.items()) and all(s.f.slots[k] is t for k, t in slots.items())


@pytest.mark.parametrize("away", [False, True])
def test_pulled_out_straight_up_it_falls_shut(away):
    s = digger("Dry sand", soil.Slot(within=3), depth=5.0)
    d = go(s, 6.0)
    assert s.f.at([d - 2.4], [0.05])[0] < -4.5
    for k in range(40):
        s.step([None if away else at(d, 0, 0.2 * k)], 0.04)
    for _ in range(170):                                                # it stands over the ground, or is gone
        s.step([s.tools[0].last], 0.04)
    assert not s.open and not any((t[3] != 0).any() for t in s.f.slots.values())
    assert min(float(t[0].min()) for t in s.f.tiles.values()) > -1.0
    assert abs(s.amount()) < 1e-3


def test_across_its_own_slot():
    for kind in ("Dry sand", "Clay"):
        s = digger(kind, soil.Slot(within=2), depth=4.0, width=0.6, lean=1.0)
        go(s, 12.0)
        go(s, 12.0, yaw=math.pi / 2, start=(5.0, -6.0))
        rest(s)
        p = s.f.profile(np.array([5.05, 5.05, 5.05, 2.0]), np.array([-3.0, 0.05, 3.0, 0.05]))
        assert p.slot.all() and np.allclose(p.bottom, -4, atol=0.05)
        # (in clay both stay open, but where they cross each one's heaps spill into the other)
        assert (p.top > -1.2).all() if kind == "Dry sand" else (p.top < -2).all() and p.top[1] < -3.9 and p.open.all()
        assert abs(s.amount()) < 1e-3 * moved(s.f)


def test_two_machines_behind_each_other():
    """The second goes deeper through the slot of the first: each shuts its own."""
    slot = soil.Slot(within=2)
    a, b = boom(4.0, 1.0, 1.0), boom(6.0, 1.0, 1.0)
    c = soil.cell_for([(a[0], False, slot)])
    s = soil.Sim(soil.Field("Dry sand", cell=c), [soil.Tool(*a, cell=c, slot=slot), soil.Tool(*b, cell=c, slot=slot)])
    for k in range(20):
        s.step([at(0, 0, 6 - 6 * k / 20), None], 0.04)
    for k in range(200):
        s.step([at(0.1 * k, 0), at(0.1 * k - 8, 0) if k > 70 else None], 0.04)
    x = np.array([19.9 - 4.5, 5.0])
    p = s.f.profile(x, np.full(2, 0.05))
    assert np.allclose(p.bottom, (-4, -6), atol=0.05) and (p.top > -1.3).all()
    assert abs(s.amount()) < 1e-3 * moved(s.f)


def test_a_machine_that_leans_keeps_its_boom_in_the_slot():
    lean = math.radians(8)
    v, t = boom(6.0, 1.0, 1.0)
    s = soil.Sim(soil.Field("Dry sand", cell=0.1), [soil.Tool(v, t, cell=0.1, slot=soil.Slot())])
    R = np.eye(4)
    R[1:3, 1:3] = [[math.cos(lean), -math.sin(lean)], [math.sin(lean), math.cos(lean)]]
    for k in range(80):
        s.step([at(0.1 * k, 0, max(0, 7 - k * 0.35)) @ R], 0.04)
    w = np.concatenate([v[t].mean(1), v]) @ s.tools[0].last[:3, :3].T + s.tools[0].last[:3, 3]
    w = w[w[:, 2] < -0.3]
    assert (s.f.at(w[:, 0], w[:, 1] * 0.94) <= w[:, 2] + 0.25).all()


def test_a_bend():
    s = digger("Dry sand", soil.Slot(within=3), depth=4.0, width=0.8, lean=2.0)
    r = 8.0
    go(s, 0.0)
    for a in np.arange(0, 1.6, 0.01):
        s.step([at(r * math.sin(a), r * (1 - math.cos(a)), 0, a)], 0.04)
    q = np.arange(0.4, 0.9, 0.1)
    p = s.f.profile(r * np.sin(q), r * (1 - np.cos(q)))
    assert p.slot.all() and (p.bottom < -3.9).all() and (p.top > -1.0).all()
    d = np.arange(-3, 3, 0.05)
    p = s.f.profile((r + d) * math.sin(0.6), r - (r + d) * math.cos(0.6))
    assert 0.7 < p.slot.sum() * 0.05 < 1.3                              # its tail swings out a little


def test_the_ground_that_falls_in_again_leaves_standing_walls_alone():
    s = digger("Clay", depth=3.0, falls=1.0, falls_time=1.0)
    go(s, 5.0)
    for _ in range(100):
        s.step([s.tools[0].last], 0.04)
    p, q = across_at(s.f, 2.0)
    assert (p.top[np.abs(q) < 0.4] < -2.9).all() and abs(s.amount()) < 1e-3


def test_beside_other_tools():
    """A share over the shut slot, and one beside the open one: no soil lost, the wall stands."""
    v, t = share()
    slot = soil.Slot(within=2)
    b = boom(4.0, 1.0, 1.0)
    s = soil.Sim(soil.Field("Dry sand", cell=0.1), [soil.Tool(*b, cell=0.1, slot=slot), soil.Tool(v, t, cell=0.1),
                                                   soil.Tool(*box(2.0, 0.5, 0.5, (0, 0, -0.1)), press=True, cell=0.1)])
    for k in range(120):
        d = 0.1 * k
        s.step([at(d, 0, max(0, 5 - k * 0.3)), at(d - 7, 0), at(d - 2, 1.0)], 0.04)
    p, q = across_at(s.f, 11.9 - 1.0)
    assert (p.top[np.abs(q) < 0.4] < -3).all()
    assert abs(s.amount()) < 1e-3 * moved(s.f)


# ---- words, sizes ----------------------------------------------------------------------------------------------------------


def test_answers_in_words():
    for kw in (dict(heaps="up"), dict(width=0), dict(width=float("nan")), dict(across=(0, 0, 0))):
        with pytest.raises(ValueError, match="[Ss]lot|Heaps"):
            soil.Slot(**kw)


def test_the_cell_that_fits_a_slot():
    wheel_ = box(0.5, 0.05, 0.5)[0]
    for width, cell in ((0.3, 0.05), (0.6, 0.1), (1.0, 0.1), (3.0, 0.25)):
        assert soil.cell_for([(boom(8, width)[0], False, soil.Slot()), (wheel_, True)]) == cell
        assert soil.cell_for([(boom(8, 1.0)[0], False, soil.Slot(width=width))]) == cell


def test_which_way_is_across():
    assert soil.across([at(0.1 * k, 0) for k in range(5)]) == (0.0, 1.0, 0.0)
    assert soil.across([at(0.1 * k, 0.1 * k, yaw=math.pi / 4 + 0.1) for k in range(5)]) == (0.0, 1.0, 0.0)
    assert soil.across([None, at(0, 0), at(0, 0.1), None, at(5, 5), at(5, 5.2)]) == (-1.0, 0.0, 0.0)
    assert soil.across([at(0, 0)] * 3) == (0.0, 1.0, 0.0)
    # a wobble back before it goes forward does not swap left and right (found by the tester of task 0920)
    assert soil.across([at(0, 0), at(-0.01, 0)] + [at(0.1 * k, 0) for k in range(1, 9)]) == (0.0, 1.0, 0.0)
    assert soil.across([at(0.1 * k, 0) for k in range(9)] + [at(0.79, 0)]) == (0.0, 1.0, 0.0)
    # nor does a turn on the spot with the tool in the air, 5 m from the middle, turn the slot
    turn = [at(5 - 5 * math.cos(a), -5 * math.sin(a), z=9.0, yaw=a) for a in np.radians(np.arange(0, 91, 3))]
    box = np.array([(x, y, z) for x in (-.6, .6) for y in (-.3, .3) for z in (-3, 3)])
    way = [at(-6 + 0.1 * k, 0, z=0.0) for k in range(61)]
    assert soil.across(way + turn, box, lambda x, y: np.zeros(len(x))) == (0.0, 1.0, 0.0)
    v, t = boom(4.0, 1.0, 1.0)                                          # a part drawn along y does the same
    s = soil.Sim(soil.Field("Clay", cell=0.1), [soil.Tool(v[:, (1, 0, 2)] * (-1, 1, 1), t, cell=0.1, slot=soil.Slot(across=(-1, 0, 0)))])
    go(s, 5.0, yaw=0.0)
    assert s.tools[0].width == pytest.approx(1.0) and s.f.slots


# ---- a film ------------------------------------------------------------------------------------------------------------------


def state(fi):
    f = fi.sim.f
    return ({k: tuple(a.copy() for a in t[:3]) for k, t in f.tiles.items()},
            {k: tuple(a.copy() for a in t) for k, t in f.slots.items()}, fi.sim.taken)


def same(a, b):
    return a[2] == b[2] and all(p.keys() == q.keys() and all(np.array_equal(x, y) for k in p for x, y in zip(p[k], q[k]))
                                for p, q in zip(a[:2], b[:2]))


def test_a_jump_gives_what_playing_gives():
    path = [[at(0, 0, 5 - k * 0.5)] for k in range(10)] + [[at(0.1 * k, 0.002 * k * k, yaw=0.04 * k)] for k in range(60)] + [[None]] * 15
    played = soil.Film(digger("Wet sand", soil.Slot(within=2), depth=4.0, width=0.5, lean=1.0), path)
    shots = {}
    for k in range(len(path)):
        played.work(k)
        if k in (3, 12, 33, 47, 71, 84):
            shots[k] = state(played)
    jumped = soil.Film(digger("Wet sand", soil.Slot(within=2), depth=4.0, width=0.5, lean=1.0), path, every=7)
    for k in (47, 12, 84, 3, 71, 33):
        jumped.work(k)
        assert same(state(jumped), shots[k])


def test_200_m_of_slot_in_time_and_memory():
    """The brief: 8 m deep, at most 25 ms a picture and under 200 MB. Processor time on the yardstick."""
    s = digger("Dry sand", lean=5.0)
    path = [[at(0, 0, 10 - k * 0.4)] for k in range(25)] + [[at(0.1 * k * 0.8, 0.1 * k * 0.6, yaw=math.atan2(0.6, 0.8))] for k in range(2000)]
    fi = soil.Film(s, path)
    yard, took, k = steady.yardstick(), [], 25
    fi.work(k)
    while k < len(path) - 1:
        t = time.process_time()
        fi.work(k + 125 if k + 125 < len(path) else len(path) - 1)
        took.append((time.process_time() - t) / min(125, len(path) - 1 - k))
        k = min(k + 125, len(path) - 1)
        yard = min(yard, steady.yardstick())
    ground = sum(a.nbytes for t in s.f.tiles.values() for a in t[:3]) + sum(a.nbytes for t in s.f.slots.values() for a in t)
    print("ms", [round(q * 1e3, 1) for q in took], "MB", fi.memory_mb(), ground / 1e6)
    assert steady.scaled(float(np.median(took)), yard) < 0.025
    assert fi.memory_mb() + ground / 1e6 < 200
    assert s.f.profile(np.array([80.0]), np.array([60.0])).bottom[0] == pytest.approx(-8, abs=0.05)


# ---- what the independent tester found (each failed before) -------------------------------------------------------------


def total(sim):
    return sum(float(np.abs(t[0] - sim.f.undug(*k)).sum()) for k, t in sim.f.tiles.items()) * sim.f.cell ** 2


def test_mud_beside_a_slot_keeps_its_numbers():
    """A slot that only cuts through a heap has no depth: that gave cells without a height in mud."""
    s = digger("Mud", soil.Slot(within=2), depth=5, lean=1)
    go(s, 6)
    for k in range(80):
        s.step([at(0.1 * k, 1.5, max(0, 4 - 0.1 * k))], 0.04)
    assert all(np.isfinite(t[0]).all() and np.isfinite(t[1]).all() for t in s.f.tiles.values())
    assert abs(s.amount()) < 1e-3 * total(s)


@pytest.mark.parametrize("kind,depth", [("Dry sand", 0.8), ("Dry sand", 4.0), ("Clay", 0.8)])
def test_soil_a_blade_pushes_into_an_open_slot_runs_level(kind, depth):
    c = 0.1
    lean = depth * 0.5
    s = soil.Sim(soil.Field(kind, cell=c), [soil.Tool(*boom(depth, 0.6, lean), cell=c, slot=soil.Slot(within=60, heaps="away")),
                                            soil.Tool(*box(0.3, 3, 1.5), cell=c)])
    for k in range(120):
        s.step([at(max(0, 0.1 * (k - 20)), 0, max(0, 6 - 0.3 * k)), None], 0.04)
    x = np.arange(-1.45, 1.5, 0.1)
    before = s.f.at(x * 0 + 5.05, x)
    for k in range(110):
        s.step([s.tools[0].last, at(5, -6 + k * 0.05, -0.3, math.pi / 2)], 0.04)
    for _k in range(200):
        s.step([s.tools[0].last, None], 0.04)
    after = s.f.at(x * 0 + 5.05, x)
    inside = np.abs(x) < 0.3
    assert after[inside].mean() > before[inside].mean() + 0.1           # it came in
    steep = 1.2 * math.tan(math.radians(s.f.soil.slope)) * c + 0.03
    assert np.abs(np.diff(after[inside])).max() < steep                 # … and lies as its soil lies
    assert abs(s.amount()) < 1e-3 * total(s)


@pytest.mark.parametrize("thick,width,step", [(0.02, 0.3, 0.06), (0.05, 1.0, 0.1), (0.05, 1.0, 0.2), (0.08, 1.0, 0.083)])
@pytest.mark.parametrize("yaw", [0.0, 0.6])
def test_a_part_thinner_than_a_cell_leaves_nothing_standing(thick, width, step, yaw):
    sl = soil.Slot(within=50)
    v, t = box(thick, width, 6, (0, 0, -4))
    c = soil.cell_for([(v, False, sl)])
    s = soil.Sim(soil.Field("Dry sand", cell=c), [soil.Tool(v, t, cell=c, slot=sl)])
    go(s, 3, step=step, yaw=yaw, down=10)
    q = np.arange(0.3, 2.7, c / 2)
    assert (s.f.at(q * math.cos(yaw), q * math.sin(yaw)) < -3).all()


@pytest.mark.parametrize("shuts", [0.915, 0.92, 0.925, 0.93, 0.94])
def test_nearly_shut_is_shut_or_open_all_along(shuts):
    s = digger("Dry sand", soil.Slot(within=2, shuts=shuts), depth=8, lean=1)
    go(s, 7, step=0.15)
    x, y = np.meshgrid(np.arange(1, 4, s.f.cell) + 0.02, np.arange(-0.4, 0.45, s.f.cell))
    assert s.f.profile(x, y).open.mean() in (0.0, 1.0)


def test_a_part_that_jumped_leaves_a_slot_that_shuts_in_time():
    s = digger("Dry sand", soil.Slot(within=6), depth=6, lean=1)
    go(s, 8)
    x = np.arange(1.0, 7)
    a = s.f.at(x, x * 0 + 0.05)
    s.step([at(60)], 0.04)
    b = s.f.at(x, x * 0 + 0.05)
    assert np.abs(b - a).max() < 0.1                                    # not at one stroke
    for _k in range(int((6 + 3) / soil.AWAY / 0.1)):                    # … though the part stands still at its new place
        s.step([at(60)], 0.1)
    assert s.f.at(x, x * 0 + 0.05).min() > -0.8
    assert s.f.at([60.0 - 0.9], [0.05])[0] < -4 and abs(s.amount()) < 1e-3 * total(s)


def test_up_and_down_on_the_spot_shuts_nothing():
    s = digger("Dry sand", soil.Slot(within=4), depth=6, lean=1)
    go(s, 8)
    x = np.arange(1.0, 6)
    a = s.f.at(x, x * 0 + 0.05)
    for k in range(41):
        s.step([at(8, 0, 2 * math.sin(math.pi * k / 40))], 0.04)
    for k in range(200):
        s.step([at(8, 0, 0.001 * (k % 2))], 0.04)
    assert np.array_equal(a, s.f.at(x, x * 0 + 0.05))


@pytest.mark.parametrize("wrong", [dict(up=math.nan), dict(shuts=math.nan), dict(within=math.nan), dict(within=-1),
                                   dict(hold=math.nan), dict(hold=-2), dict(within=math.inf)])
def test_settings_that_are_no_numbers_are_refused_in_words(wrong):
    with pytest.raises(ValueError, match="slot"):
        soil.Slot(**wrong)


def test_the_ground_between_two_legs_stays():
    a, b = boom(6, 1, 1), box(0.4, 1, 7, (6, 0, -6))
    v, t = np.concatenate([a[0], b[0]]), np.concatenate([a[1], b[1] + len(a[0])])
    s = soil.Sim(soil.Field("Dry sand", cell=0.1), [soil.Tool(v, t, cell=0.1, slot=soil.Slot())])
    for k in range(21):
        s.step([at(0, 0, 8 - 0.4 * k)], 0.04)
    x = np.arange(1.55, 5.6, 0.1)
    assert np.abs(s.f.at(x, x * 0 + 0.05)).max() < 1e-6
    assert s.f.at([6.0], [0.05])[0] == pytest.approx(-6, abs=0.01)


def test_the_walls_across_a_slot_that_is_shut_are_known():
    """There the old slot's walls were taken for the new one's."""
    s = digger("Dry sand", soil.Slot(within=2), depth=4, width=1.0, lean=1)
    c = s.f.cell
    go(s, 9, start=(-4.0, 0.0))
    for _k in range(150):
        s.step([None], 0.1)                                             # the first one is shut
    go(s, 6, yaw=1.2, start=(-6 * math.cos(1.2) + 0.8, -6 * math.sin(1.2)))
    x, y = np.meshgrid((np.arange(-60, 60) + 0.5) * c, (np.arange(-60, 60) + 0.5) * c)
    p = s.f.profile(x, y)
    k = p.open
    edge = k & ~(np.roll(k, 1, 0) & np.roll(k, -1, 0) & np.roll(k, 1, 1) & np.roll(k, -1, 1))
    edge[0] = edge[-1] = edge[:, 0] = edge[:, -1] = False
    across = -(x - 0.8) * math.sin(1.2) + y * math.cos(1.2)
    on = edge & (np.abs(y) < 0.5) & (np.abs(across) > 0.3)
    assert on.sum() > 5 and np.isfinite(p.wall[on]).all()
    assert np.abs(p.wall[on] - (0.5 - np.abs(across[on]))).max() < 0.01


def test_a_leaning_part_heaps_no_higher_than_an_upright_one_needs():
    s = digger("Clay", depth=5, lean=1)
    r, q = np.eye(4), 0.5
    r[1:3, 1:3] = [[math.cos(q), -math.sin(q)], [math.sin(q), math.cos(q)]]
    for k in range(90):
        s.step([at(0.1 * max(0, k - 20), 0, max(0, 6 - 0.3 * k)) @ r], 0.04)
    assert max(t[3] for t in s.f.tiles.values()) < 3.2 and abs(s.amount()) < 1e-3 * total(s)


@pytest.mark.parametrize("kind", ["Dry sand", "Clay"])
def test_a_jump_gives_the_same_with_a_blade_that_fills_the_slot(kind):
    c, gone = 0.1, [None, None]
    path = [[at(0, 0, 4 - 0.4 * k), None] for k in range(11)] + [[at(0.1 * k), None] for k in range(50)]
    path += [[at(4.9), at(2.5, -3 + 0.1 * k, -0.3, math.pi / 2)] for k in range(25)] + [gone] * 15

    def film(**kw):
        return soil.Film(soil.Sim(soil.Field(kind, cell=c), [soil.Tool(*boom(3, 0.6, 1), cell=c, slot=soil.Slot(within=3, up=0.3)),
                                                             soil.Tool(*box(0.3, 3, 1.5), cell=c)]), path, **kw)

    def state(f):
        f = f.sim.f
        return ({k: t[0].tobytes() + t[1].tobytes() for k, t in f.tiles.items()},
                {k: b"".join(a.tobytes() for a in t) for k, t in f.slots.items()})

    a, b = film(), film(every=7)
    seen = {}
    for k in range(len(path)):
        a.work(k)
        seen[k] = state(a) if k in (30, 66, 80, 100) else None
    assert any(t[5].any() for t in a.sim.f.slots.values()) or kind == "Dry sand"
    for k in (80, 30, 100, 66):
        b.work(k)
        assert state(b) == seen[k]


@pytest.mark.parametrize("yaw", [0.0, 0.3, 0.9])
def test_on_a_bend_the_wall_has_no_notches(yaw):
    """Task 0920: a leaning boom's upper end goes beside its foot on a bend; the cells it digs alone were drawn as dark bars."""
    s = digger("Wet sand", soil.Slot(shuts=0.0), depth=4.0, width=0.85, lean=3.0)
    f, x, y, a = s.f, 0.0, 0.0, yaw
    for k in range(20):
        s.step([at(x, y, 4.5 * (1 - k / 20), a)], 0.04)
    for _k in range(120):                                               # a bend of 60 m radius
        a += 0.1 / 60
        x, y = x + 0.1 * math.cos(a), y + 0.1 * math.sin(a)
        s.step([at(x, y, 0.0, a)], 0.04)
    n = 160
    i0, j0 = int(x / f.cell) - n // 2, int(y / f.cell) - n // 2
    H = f.read(i0, j0, n, n)[0]
    F_, K = f.foot(i0, j0, H), f.read_slots(i0, j0, n, n)[3]
    I, J = np.meshgrid((np.arange(n) + i0 + 0.5) * f.cell - x, (np.arange(n) + j0 + 0.5) * f.cell - y)
    along = I * math.cos(a) + J * math.sin(a)
    m = (K != 0) & (along < -3.5) & (along > -7.0)
    assert m.sum() > 100 and (H[m] > -3.7).sum() > 1                    # (they are there: dug by the upper end alone)
    assert F_[m].max() < -3.7
    assert np.array_equal(F_[K == 0], H[K == 0])                        # nothing beside the slot is touched
    whole = f.foot(i0, j0, H)[40:90, 40:90]
    part = f.foot(i0 + 38, j0 + 38, H[38:92, 38:92])[2:-2, 2:-2]        # the same from the tile beside it
    assert np.array_equal(whole, part)
