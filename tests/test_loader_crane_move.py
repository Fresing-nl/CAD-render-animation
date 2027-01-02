"""The way a truck crane lifts something, without a project (task 0897b): ``core/loader_crane_move.py``, the crane's bodies, the slings."""

SECS = 50      # until a run has recorded it (task 1022)
import math
import random
from dataclasses import replace

import bpy  # noqa: F401 - (mathutils comes with it)
import numpy as np
import pytest

from crane_hits import Hits
from fresing_render.core import loader_crane_gear as G, loader_crane_move as L
from fresing_render.core.vehicles import modular
from fresing_render.core.vehicles.cranes import loader, moving as M, _numbers as N

GROUND = -1.03
AT = ("behind_cab", "rear")
FACES = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (0, 2, 6), (0, 6, 4), (1, 5, 7), (1, 7, 3)])      # of a box


def values(size, at, **own):
    return modular.values(loader.MODULE, {**{f.id: modular.first(f) for f in loader.MODULE.fields}, "size": size, **own}, {"frame_z": -GROUND, "crane_at": at})


def yard(c):
    """The ground and the crane's own truck: a cab, a bed."""
    h = L.Heights.flat(GROUND, c.S.main + c.longest + 4)
    f = -c.axis[0] + .02
    b = f - c.S.room - .04
    for x, y, hx, hy, top in ((f + 1.1, -c.y_mid, 1.1, 1.25, 1.9), (b - 2.6, -c.y_mid, 2.6, 1.25, .35)) if c.behind_cab else (
            (f + 5.8, -c.y_mid, 1.1, 1.25, 1.9), (f + 2.3, -c.y_mid, 2.3, 1.25, .35)):
        h.box(x, y, hx, hy, 0, top, "Truck")
    h.own = "Truck"
    return h


def bed(c, high=0.0):
    """A place on the bed that the crane gets near enough to."""
    r = max(L.far_at(c, 2.5 + high)[0] + .6, 3.0)
    return (-r if c.behind_cab else r), -c.y_mid


@pytest.fixture(scope="module")
def made():
    return {(s, a): M.crane_of(values(s, a)) for s in N.ON_TRUCKS for a in AT}


@pytest.mark.parametrize("at", AT)
@pytest.mark.parametrize("size", list(N.ON_TRUCKS))
def test_every_crane_unloads_its_bed(made, size, at):
    c = made[size, at]
    h = yard(c)
    x, y = bed(c)
    t = L.Thing("Pump", x, y, .35, .6, .4, 1.0, .2, 200)
    to = L.Place(x * .3, max(4.2, c.y_out + 1.4), GROUND, 1.1)          # (clear of where the leg folds up)
    m = L.lift(c, h, L.ready_row(c), t, to)
    end = m.load[-1] @ [t.x, t.y, t.z, 1.0]
    assert np.allclose(end[:3], [to.x, to.y, to.z], atol=.002)
    assert math.isclose(math.atan2(m.load[-1][1, 0], m.load[-1][0, 0]), to.yaw - t.yaw, abs_tol=.002)
    st, up = m.st, slice(int(m.marks["leaves"]), int(m.marks["stands"]))
    ring = np.einsum("nij,j->ni", m.load, [t.x, t.y, t.top + t.slings(), 1.0])[:, :3]
    assert np.abs(ring[up] - M.seats(c, st)[up]).max() < .02                  # it hangs in the hook at every picture
    rel = np.degrees(st.b - st.a)
    assert st.ext.min() > -1e-6 and st.ext.max() < c.longest - c.shortest + 1e-6
    assert rel.min() > math.degrees(c.low_rel) - .5 and rel.max() < math.degrees(c.high_rel) + .5
    assert np.degrees(np.abs(np.diff(st.slew)).max() * 25) < 30 and np.degrees(np.abs(np.diff(st.a)).max() * 25) < 25 and np.abs(np.diff(st.ext)).max() * 25 < 1.2
    v = np.diff((m.load @ [t.x, t.y, t.top, 1.0])[:, :3], axis=0) * 25
    assert np.abs(np.diff(v, axis=0)).max() * 25 < 4.0                        # (no jerk)
    f = L.fold(c, h, m.last)
    assert L.is_folded(c, f.last) and np.abs(np.r_[f.st.a[0] - st.a[-1], f.st.slew[0] - st.slew[-1], f.st.ext[0] - st.ext[-1]]).max() < 1e-3


def test_nothing_passes_through_anything_over_a_wall():
    v = values("m", "behind_cab")
    H, c = Hits(v), M.crane_of(v)
    h = yard(c)
    wall = (-1.0, 4.6, 4.0, .12, 0.0, 1.2)
    h.box(*wall, "Wall")
    x, y = bed(c)
    t = L.Thing("Crate", x, y, .35, .5, .4, .8, 0, 400)
    m = L.lift(c, h, L.ready_row(c), t, L.Place(-1.5, 6.6, GROUND, 0))
    k = np.arange(int(m.marks["ready"]), len(m), 14)
    sub = M.State(*(getattr(m.st, f)[k] for f in M.FIELDS))
    unit = np.array([(p, q, r) for p in (-1, 1) for q in (-1, 1) for r in (0, 1)], float)
    box = unit * [t.hx, t.hy, t.high - .02] + [t.x, t.y, t.z + .01]
    moved = np.einsum("nij,kj->nki", m.load[k][:, :3, :3], box) + m.load[k][:, None, :3, 3]
    other = {"load": (moved, FACES), "wall": (unit * [wall[2], wall[3], wall[5] - GROUND] + [wall[0], wall[1], GROUND], FACES)}
    hit = {p: r for p, r in H.at(sub, other).items() if "fold_barrel" not in p}
    assert not hit


def test_what_cannot_be_is_said_and_why(made):
    c = made["m", "behind_cab"]
    h = yard(c)
    x, y = bed(c)
    t = L.Thing("Pump", x, y, .35, .5, .4, 1.0, 0, 300)
    side = L.Place(-1.0, 5.0, GROUND)

    def why(h=h, t=t, to=side):
        with pytest.raises(L.No) as e:
            L.lift(c, h, L.ready_row(c), t, to)
        return str(e.value)
    assert "Too far" in why(to=L.Place(-1.0, 25.0, GROUND)) and "nearer" in why(to=L.Place(-1.0, 25.0, GROUND))
    assert "Too heavy" in why(t=replace(t, kg=30000.0))
    assert "cab" in why(to=L.Place(6.0, -c.y_mid, GROUND))
    high = h.copy()
    high.box(-1.0, 4.4, 9.0, .3, 0, 9.0, "Hall wall")
    assert "'Hall wall'" in why(h=high)
    low = h.copy()
    low.box(-1.0, 4.6, 6.0, .12, 0, 1.75, "Wall")                             # the booms, not the load, are what cannot get over
    said = why(h=low, to=L.Place(-1.0, 5.6, GROUND))
    assert "'Wall'" in said and "too large" not in said


def test_the_side_it_goes_round_and_the_height_can_be_asked(made):
    c = made["m", "rear"]
    h = yard(c)
    t = L.Thing("Crate", 3.6, -c.y_mid, .35, .5, .4, .8, 0, 300)
    to = L.Place(-4.5, 1.0, GROUND)
    ways = {s: L.lift(c, h, L.ready_row(c), t, to, L.Way(side=s)) for s in ("LEFT", "RIGHT")}
    turn = {s: m.st.slew[int(m.marks["stands"])] - m.st.slew[int(m.marks["leaves"])] for s, m in ways.items()}
    assert turn["LEFT"] > 0 > turn["RIGHT"]
    low, high = (L.lift(c, h, L.ready_row(c), t, to, L.Way(height=z)) for z in (0.0, 2.6))
    top = [float((m.load[:, 2, 3]).max()) for m in (low, high)]
    assert top[1] > top[0] + .5 and t.z + top[1] >= 2.6 - .01
    quick = L.lift(c, h, L.ready_row(c), t, to, L.Way(speed=2.0))
    assert len(quick) < .8 * len(low)


def test_by_chance_every_answer_is_a_lift_or_a_sentence(made):
    R, ok = random.Random(8970), 0
    for _i in range(40):
        c = made[R.choice(list(N.ON_TRUCKS)), R.choice(AT)]
        far, h = c.S.main + c.longest, yard(c)
        for k in range(R.randint(0, 4)):
            r, p = R.uniform(3.5, far), R.uniform(0, 6.283)
            h.box(r * math.cos(p), r * math.sin(p), R.uniform(.1, 2), R.uniform(.1, 2), R.uniform(0, 3), R.uniform(-.5, 2.5), f"Box {k}")
        t = L.Thing("Pump", *bed(c), .35, R.uniform(.2, .9), R.uniform(.2, .8), R.uniform(.2, 1.5), 0, R.uniform(50, 900))
        r, p = R.uniform(2.5, far), R.uniform(0, 6.283)
        x, y = r * math.cos(p), r * math.sin(p)
        P = L.Load(t.hx, t.hy, 0, 0).points()
        z = float(h.at(x + P[:, 0], y + P[:, 1]).max())
        try:
            m = L.lift(c, h, L.ready_row(c), t, L.Place(x, y, z))
        except L.No as e:
            s = str(e)
            assert len(s) > 25 and s[0].isupper() and "nan" not in s and "inf" not in s.split(), s
            continue
        ok += 1
        assert np.isfinite(m.load).all() and np.allclose((m.load[-1] @ [t.x, t.y, t.z, 1])[:3], [x, y, z], atol=.003)
    assert ok >= 12


def test_the_moving_crane_folded_is_the_drawn_one():
    """The bodies, put where the folded crane has them, are the crane as 0883j draws it."""
    v = values("m", "behind_cab", pose="folded")
    c = M.crane_of(v)
    P = M.poses(c, M.folded(c))
    got, _hoses, _rest = M.bodies(v, "light")
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for b, ps in got.items():
        for p in ps:
            W = p.V @ P[b][0][:3, :3].T + P[b][0][:3, 3]
            lo, hi = np.minimum(lo, W.min(0)), np.maximum(hi, W.max(0))
    high = float(hi[2])
    assert high < c.p1[1] + c.S.main and hi[1] - lo[1] < 2.6, (lo, hi)         # inside a truck's width


@pytest.mark.parametrize("how", ["chains", "straps"])
def test_slings_hold_the_thing(how):
    unit = np.array([(p, q, r) for p in (-.6, .6) for q in (-.4, .4) for r in (-.9, 0)], float)                # a crate, 0 = its top
    x, y = np.linspace(-.6, .6, 25), np.linspace(-.4, .4, 17)
    s = G.Shape(.6, .4, .9, x, y, np.zeros((25, 17)), unit, FACES)
    g = getattr(G, how)(s, 400.0, 1.0, .5)
    assert .5 <= g.rig < 2.0 and len(g.shapes) == G.STEPS
    rings, points = zip(*g.shapes)
    assert all(np.isfinite(q).all() for q in points) and max(rings) == pytest.approx(g.rig, abs=.02)
    tight, loose = points[int(np.argmax(rings))], points[int(np.argmin(rings))]
    assert tight[:, 2].max() > .5 * g.rig > loose[:, 2].max() * .5 and min(float(q[:, 2].min()) for q in points) > -.96


def test_the_hook_stays_clear_of_the_boom_s_end():
    """Folded, sliding out, and as steep as the outer boom goes (0897b: the independent tester saw the hook inside the boom's end at both)."""
    for size in N.ON_TRUCKS:
        for n in {2, N.SIZES[size].usual}:
            H = Hits(values(size, "behind_cab", extensions=n), "near")
            c = H.c
            H.parts = {k: p for k, p in H.parts.items() if k in ("hook", "outer") or k.startswith("ext")}
            st = M.State.joined([L.ready_row(c)] * 24)
            st.a[:], st.b[:], st.yaw[:] = math.radians(60), np.repeat([c.up, c.up - .1], 12), st.slew + np.tile(np.radians(np.arange(0, 360, 30)), 2)
            assert not H.at(st), (size, n)
        up = L.unfold(c, L.Room(c, yard(c)), L.Way(), 25.0, L.ready_row(c))
        assert not H.at(M.State(*(getattr(up, k)[::4] for k in M.FIELDS))), size


def test_what_the_independent_tester_found():
    """0897b: a place where the thing stands already ran out of memory, a leg folded up into the thing just set down, a thing scraped down the truck's own
    side, "weighs 1.4 t … lifts 1.4 t"."""
    c = M.crane_of(values("xl", "rear"))
    h = yard(c)
    x, y = bed(c)
    t = L.Thing("Pump", x, y, .35, .6, .4, 1.0, .2, 200)
    for to, words in ((L.Place(x, y, .35, .2), "Already there"), (L.Place(x * .3, 4.2, GROUND, 1.1), "support leg on the left folds up"),
                      (L.Place(x, -c.y_mid + 1.25 + .47, GROUND, 0.0), "touch the truck itself")):
        with pytest.raises(L.No, match=words):
            L.lift(c, h, L.ready_row(c), t, to)
    beside = L.replace(t, x=.5, y=c.y_out - c.y_mid, z=.0)
    with pytest.raises(L.No, match="support leg on the left: 'Pump' stands"):
        L.lift(c, h, L.ready_row(c), beside, L.Place(x, 6.0, GROUND, 0.0))
    can = float(c.capacity(math.hypot(x, y)))
    with pytest.raises(L.No) as no:
        L.lift(c, h, L.ready_row(c), L.replace(t, kg=can + 12), L.Place(x * .3, 5.0, GROUND, 1.1))
    a, b = [float(q.replace(",", "")) for q in __import__("re").findall(r"([\d.,]+) (?:kg|t)\b", str(no.value).split("; at")[0] + str(no.value).split("lifts")[1])]
    assert a > b, str(no.value)


@pytest.mark.parametrize("size", ["xs", "m"])
def test_close_by_the_hook_comes_to_the_thing_or_it_is_refused(size):
    """(0897b: the way that leads the empty hook out from under a steep boom ended 1.4 m beside the thing it was to fetch.)"""
    c = M.crane_of(values(size, "behind_cab"))
    h, lifted, near = L.Heights.flat(GROUND, 9.0), 0, 0
    for r in np.arange(1.1, 3.2, .15):
        t = L.Thing("Pump", -r * .7, r * .7, GROUND + 2.6, .2, .2, .4, 0.0, 100)
        try:
            m = L.lift(c, h, L.ready_row(c), t, L.Place(-2.6, -2.6, GROUND, 0.0))
        except L.No as no:
            near += "Too near" in str(no)
            continue
        lifted += 1
        assert math.dist(M.seats(c, m.st)[m.marks["there"]][:2], (t.x, t.y)) < .01, r
    assert lifted > 2 and near > 1
