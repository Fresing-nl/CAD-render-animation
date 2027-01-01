"""Task 0858f, by the independent tester: the sums of a load on several cranes at sea against the tester's OWN statics – shares,
hook and lift-point places, the weight for a moment, how far two sides move against each other. Nothing here asks the code under
test for an expected answer. Every load, crane and motion is invented. (In Blender: ``_b``, ``_c``.)"""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

from fresing_render.core import lead_motions as LM
from fresing_render.core import lifting as L
from fresing_render.core import lifting_multi as MM
from fresing_render.core import lifting_multi_sea as S
from fresing_render.core import lifting_sea as LS
from fresing_render.core import lifting_ship as K

LIB = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render", "data", "lifting")
G = 9.80665


# =====================================================================================================================
# the tester's own statics: a rigid body on tight ropes, in balance (Newton on forces, moments and rope lengths)
# =====================================================================================================================

def rot(w):
    w = np.asarray(w, float)
    a = float(np.linalg.norm(w))
    if a < 1e-14:
        return np.eye(3)
    k = w / a
    X = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(a) * X + (1 - math.cos(a)) * X @ X


def balance(mass, cog, legs, hooks, M0):
    """``legs``: [(crane, lift point at rest, length)], all tight. ``M0``: a pose near by. Returns (pose, {crane: kg up},
    what is left of the equations)."""
    cog, P = np.asarray(cog, float), np.array([p for _k, p, _l in legs], float)
    H, ln = np.array([hooks[k] for k, _p, _l in legs], float), np.array([n for _k, _p, n in legs])
    R, g = M0[:3, :3].copy(), M0[:3, :3] @ cog + M0[:3, 3]

    def res(x, R, g):
        Q = rot(x[3:6]) @ R
        c = g + x[:3]
        q = (P - cog) @ Q.T + c
        d = H - q
        n = np.linalg.norm(d, axis=1)
        u = d / n[:, None]
        T = x[6:]
        F = (T[:, None] * u).sum(axis=0) - [0, 0, 1.0]
        return np.r_[F, np.cross(q - c, T[:, None] * u).sum(axis=0), n - ln]
    T = np.full(len(legs), 1.0 / len(legs))
    for _ in range(60):
        x = np.r_[np.zeros(6), T]
        r = res(x, R, g)
        J = np.array([(res(x + h, R, g) - res(x - h, R, g)) / 2e-6 for h in np.eye(len(x)) * 1e-6]).T
        dx = np.linalg.lstsq(J, -r, rcond=1e-9)[0]
        s = min(1.0, 0.3 / max(1e-12, float(np.abs(dx[:6]).max())))
        R, g, T = rot(s * dx[3:6]) @ R, g + s * dx[:3], T + s * dx[6:]
        if float(np.abs(dx).max()) < 1e-11:
            break
    x = np.r_[np.zeros(6), T]
    left = float(np.abs(res(x, R, g)).max())
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, g - R @ cog
    d = H - ((P - cog) @ R.T + g)
    share = {k: 0.0 for k in hooks}
    for (k, _p, _n), t, v in zip(legs, T, d):
        share[k] += mass * t * v[2] / np.linalg.norm(v)
    return M, share, left


def at(M, p):
    return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]


# =====================================================================================================================
# the lifts and the ships
# =====================================================================================================================

def crane(key, place):
    return MM.Crane.from_item(key, os.path.join(LIB, "AT-100"), place=place, limit=0.75, limit_by="Tester")


def lift_of(cog, lugs, places, mass=8000.0):
    """``lugs``: [(crane, point, length)]."""
    keys = list(dict.fromkeys(k for k, _p, _l in lugs))
    lf = MM.Lift("L", MM.Load("Load", mass, cog), [crane(k, places[k]) for k in keys],
                 [MM.Hold(k, p, n, f"lug {i}") for i, (k, p, n) in enumerate(lugs)], plumb_limit=5.0, plumb_by="Tester")
    return lf


SHAPES = {
    # name: (CoG, legs)
    "even": ((0.0, 0.0, 1.0), [("W", (-5, 0, 1.4), 5.0), ("E", (5, 0, 1.4), 5.0)]),
    "cog off": ((1.6, 0.0, 1.0), [("W", (-5, 0, 1.4), 5.0), ("E", (5, 0, 1.4), 5.0)]),
    "low lugs": ((0.7, 0.0, 1.0), [("W", (-5, 0, 0.4), 6.0), ("E", (5, 0, 0.4), 6.0)]),
    "high lugs, legs differ": ((-0.8, 0.0, 1.0), [("W", (-4, 0, 3.0), 4.0), ("E", (6, 0, 2.2), 7.0)]),
    "two legs each": ((0.9, 0.0, 1.0), [("W", (-5, -1, 1.4), 5.0), ("W", (-5, 1, 1.4), 5.0), ("E", (5, -1, 1.4), 5.0),
                                         ("E", (5, 1, 1.4), 5.0)]),
    "two legs, one crane's differ": ((0.9, 0.1, 1.0), [("W", (-5, -1, 1.4), 5.0), ("W", (-5, 1, 1.4), 5.3),
                                                        ("E", (5, -1, 1.4), 5.0), ("E", (5, 1, 1.4), 5.0)]),
    "three cranes": ((0.3, 0.2, 1.0), [("W", (-5, -2, 1.4), 5.0), ("E", (5, -2, 1.4), 5.0), ("N", (0, 4, 1.4), 5.5)]),
}
PLACES = {"W": (-5.0, -12.0), "E": (5.0, -12.0), "N": (0.0, 16.0)}


def hooks_over(legs, up=1.0):
    """Every hook plumb over the middle of its lift points, its legs tight with the load ``up`` m over its place."""
    out = {}
    for k in dict.fromkeys(k for k, _p, _l in legs):
        mine = [(np.array(p, float), n) for kk, p, n in legs if kk == k]
        m = np.mean([p for p, _n in mine], axis=0)
        h = np.mean([math.sqrt(max(n * n - float(((p - m)[:2] ** 2).sum()), 0.01)) for p, n in mine])
        out[k] = m + [0.0, 0.0, h + up]
    return out


def leaned(p, roll, pitch, about, shift=(0, 0, 0)):
    """A place on a ship that has list ``roll`` (about x) and trim ``pitch`` (about y), degrees."""
    r, q = math.radians(roll), math.radians(pitch)
    Rx = np.array([[1, 0, 0], [0, math.cos(r), -math.sin(r)], [0, math.sin(r), math.cos(r)]])
    Ry = np.array([[math.cos(q), 0, math.sin(q)], [0, 1, 0], [-math.sin(q), 0, math.cos(q)]])
    return Ry @ Rx @ (np.asarray(p, float) - about) + about + shift


ABOUT = np.array([0.0, 8.0, -3.0])
CASES = [(s, roll, pitch, ashore) for s, roll, pitch, ashore in [
    ("even", 0, 0, ()), ("even", 6, 0, ()), ("even", 0, 5, ()), ("even", 4, -3, ("E",)),
    ("cog off", -7, 2, ()), ("cog off", 0, -6, ()), ("cog off", 3, 2, ("W",)), ("cog off", 0.5, -1, ("E",)),
    ("low lugs", 5, 0, ()), ("low lugs", 0, 4, ()), ("low lugs", 2, 2, ("E",)),
    ("high lugs, legs differ", 6, 4, ()), ("high lugs, legs differ", -2, -3, ("W",)),
    ("two legs each", 3, 3, ()), ("two legs each", 0, -5, ()), ("two legs each", 1.5, 1, ("E",)),
    ("two legs, one crane's differ", 2, 3, ()), ("two legs, one crane's differ", -1, 2, ("W",)),
    ("three cranes", 4, 2, ()), ("three cranes", 2, 1, ("N",)), ("three cranes", 0, -4, ()), ("three cranes", -3, 3, ("W",))]]


@pytest.mark.parametrize("shape,roll,pitch,ashore", CASES)
def test_shares_and_places_against_own_statics(shape, roll, pitch, ashore):
    cog, legs = SHAPES[shape]
    lf = lift_of(cog, legs, PLACES)
    still = hooks_over(legs)
    M0 = np.eye(4)
    M0[2, 3] = 1.0
    B, share0, r0 = balance(8000.0, cog, legs, still, M0)
    sea = {k: (h if k in ashore else leaned(h, roll, pitch, ABOUT, (0.0, 0.0, 0.25))) for k, h in still.items()}
    start = B.copy()
    start[:3, 3] += np.mean([sea[k] - still[k] for k in still], axis=0)
    want, share, r1 = balance(8000.0, cog, legs, sea, start)
    assert max(r0, r1) < 1e-8, "the tester's own statics did not settle"
    s = S.Sea({}, 0.1, 10)
    got = s._shares(lf, sea, [B], still)
    assert abs(sum(got.values()) - 8000.0) < 8.0
    for k in share:
        assert got[k] == pytest.approx(share[k], abs=16.0), (k, got, share)
    P = S.carried(lf, {k: v[None] for k, v in still.items()}, {k: v[None] for k, v in sea.items()}, B[None, None])[0, 0]
    for k, p, n in legs:
        assert np.linalg.norm(at(P, p) - at(want, p)) < 0.004, (k, at(P, p) - at(want, p))
        assert abs(np.linalg.norm(sea[k] - at(P, p)) - n) < 0.002


# ---- a ship that moves -----------------------------------------------------------------------------------------------

def ship(n=1200, dt=0.1, heave=0.8, roll=4.0, pitch=2.0, lst=2.0, trim=-1.0, seed=0):
    t = np.arange(n) * dt
    r = np.random.default_rng(seed)
    ph = r.uniform(0, 6.28, 6)
    w = lambda T, a: np.sin(2 * math.pi * t / T + a)                                   # noqa: E731
    z = heave * (0.6 * w(8.0, ph[0]) + 0.4 * w(6.1, ph[1]))
    ro = lst + roll * (0.7 * w(9.0, ph[2]) + 0.3 * w(11.3, ph[3]))
    pi = trim + pitch * (0.6 * w(7.0, ph[4]) + 0.4 * w(5.7, ph[5]))
    o = ABOUT
    ride = LS.ride_at(t, np.full(n, o[0]), np.full(n, o[1]), o[2] + z, np.radians(ro), np.radians(pi), np.zeros(n), 0.0, o)
    mine = lambda p: np.array([leaned(p, a, b, o, (0, 0, c)) for a, b, c in zip(ro, pi, z)])       # noqa: E731
    return ride, mine, dt, n


def part(name, side, ride=None, mode=K.OFF, on="", other=None, winch=None):
    return S.Part(S.Who(name, side, side or "the quay", mode, on, on or "the seabed"), ride, other, winch, K.Unit())


def held_lift(shape):
    cog, legs = SHAPES[shape]
    lf = lift_of(cog, legs, PLACES)
    still = hooks_over(legs)
    sv = {c.key: c.hook_to(still[c.key], c.start) for c in lf.cranes}
    lf.set_motions({c.key: {} for c in lf.cranes}, LM.Sequence("L", [], [], 60.0), sv)
    got = lf.hooks(lf.joint_values(50.0))
    for k in still:
        assert np.linalg.norm(got[k] - still[k]) < 0.01
    return lf, cog, legs, got


@pytest.mark.parametrize("shape,ashore", [("cog off", ()), ("cog off", ("E",)), ("even", ("W",)), ("low lugs", ("E",)),
                                          ("high lugs, legs differ", ("E",)), ("three cranes", ()), ("three cranes", ("N",))])
def test_what_the_sea_adds_against_every_moment(shape, ashore):
    """The least and the most share, the weight factor and the most kg for a moment: against own statics at EVERY moment and an
    acceleration by plain differences."""
    lf, cog, legs, still = held_lift(shape)
    big = shape == "three cranes"
    ride, mine, dt, n = ship(n=400 if big else 700, heave=0.5, roll=2.5, pitch=1.5)
    parts = {k: part(k, "", None) if k in ashore else part(k, "Anna", ride) for k in still}
    M0 = np.eye(4)
    M0[2, 3] = 1.0
    B, base, r0 = balance(8000.0, cog, legs, still, M0)
    H = {k: np.tile(h, (n, 1)) if k in ashore else mine(h) for k, h in still.items()}
    for k in still:
        assert np.allclose(S.tracks(parts, still, dt, n)[k], H[k], atol=1e-6)
    share, M, worst_r = {k: [] for k in still}, B, r0
    for i in range(n):
        hs = {k: H[k][i] for k in still}
        M = B.copy()
        M[:3, 3] += np.mean([hs[k] - still[k] for k in still], axis=0)
        M, s, r = balance(8000.0, cog, legs, hs, M)
        worst_r = max(worst_r, r)
        for k in still:
            share[k].append(s[k])
    assert worst_r < 1e-7
    got = S.Sea(parts, dt, n).added(lf, 50.0)
    for k in still:
        z, s = H[k][:, 2], np.array(share[k])
        acc = np.gradient(np.gradient(z, dt), dt)
        acc[1:-1] = (z[2:] - 2 * z[1:-1] + z[:-2]) / dt ** 2
        acc[0], acc[-1] = acc[1], acc[-2]
        a = got[k]
        assert a.share == pytest.approx(base[k], rel=0.003)
        assert a.low == pytest.approx(min(s.min(), base[k]), rel=0.005) and a.high == pytest.approx(max(s.max(), base[k]), rel=0.005)
        assert a.factor == pytest.approx(1 + max(0.0, acc.max()) / G, abs=0.003)
        assert a.most == pytest.approx(max((s * (1 + acc / G)).max(), base[k]), rel=0.005), (k, a)


@pytest.mark.parametrize("shape,ashore", [("even", ("E",)), ("three cranes", ("N",)), ("low lugs", ("W",))])
def test_between_against_plain_differences(shape, ashore):
    lf, _cog, _legs, still = held_lift(shape)
    ride, mine, dt, n = ship(n=1500)
    start = 300
    parts = {k: part(k, "", None) if k in ashore else part(k, "Anna", ride) for k in still}
    b = S.between(parts, still, dt, n, start)
    best = 0.0
    for a in still:
        for q in ashore:
            if a in ashore:
                continue
            d = (mine(still[a]) - still[q])[start:]
            up = float(np.abs(d[:, 2] - d[:, 2].mean()).max())
            if up > best:
                best, want = up, d
    side = want[:, :2] - (want[:, :2].max(axis=0) + want[:, :2].min(axis=0)) / 2
    assert b.up == pytest.approx(best, abs=0.02) and b.left == pytest.approx(b.up)
    assert b.side == pytest.approx(np.linalg.norm(side, axis=1).max(), abs=0.005)
    assert not b.held and S.between_row(b).status == L.RED


def test_a_strong_winch_against_the_quay_takes_the_heave_out_and_not_the_sideways():
    lf, _cog, _legs, still = held_lift("cog off")
    ride, mine, dt, n = ship(n=2000)
    w = K.Winch(60.0, 60.0, 0.0, 2)
    parts = {"W": part("W", "Anna", ride, K.ACTIVE, "", None, w), "E": part("E", "", None)}
    T = S.tracks(parts, still, dt, n, 200)
    z = T["W"][200:, 2]
    bare = mine(still["W"])
    assert np.ptp(z) < 0.05 * np.ptp(bare[:, 2]) and np.allclose(T["W"][:, :2], bare[:, :2], atol=1e-9)
    b = S.between(parts, still, dt, n, 200)
    assert b.held and b.left < 0.1 * b.up and S.between_row(b).status == L.AMBER


def test_mates_give_the_same_rope():
    lf, _cog, _legs, still = held_lift("cog off")
    ride, mine, dt, n = ship(n=1500)
    parts = {"W": part("W", "Anna", ride, K.ACTIVE, "", None, K.Winch(9.0, 8.0, 0.05, 2)),
             "E": part("E", "Anna", ride, K.ACTIVE, "", None, K.Winch(1.0, 2.0, 0.3, 2))}
    T = S.tracks(parts, still, dt, n, 200)
    rope = {k: mine(still[k])[:, 2] - T[k][:, 2] for k in still}
    assert np.allclose(rope["W"], rope["E"], atol=1e-9) and np.ptp(rope["W"]) > 0.3
    v = np.abs(np.diff(rope["W"])) / dt
    assert v.max() <= 1.0 / 2 * 1.02, "faster than the weaker winch can"


def test_the_load_stays_on_what_it_stands_on():
    """While all of it stands, ``carried`` puts it where the thing under it is; half standing: between the two; no jump."""
    cog, legs = SHAPES["cog off"]
    lf = lift_of(cog, legs, PLACES)
    still = hooks_over(legs, 0.0)
    B, _s, _r = balance(8000.0, cog, legs, still, np.eye(4))
    n = 41
    w = np.r_[np.ones(10), np.linspace(1, 0, 21), np.zeros(10)]
    V = np.tile(np.eye(4), (n, 1, 1))
    V[:, 2, 3] = 0.3
    hs = {k: np.tile(h, (n, 1)) for k, h in still.items()}
    hw = {k: v + [0.0, 0.0, 0.1] for k, v in hs.items()}
    P = S.carried(lf, hs, hw, np.tile(B, (n, 1, 1, 1)), w, V)[:, 0]
    assert np.allclose(P[:10, 2, 3], B[2, 3] + 0.3, atol=1e-6) and np.allclose(P[31:, 2, 3], B[2, 3] + 0.1, atol=1e-4)
    assert np.abs(np.diff(P[:, 2, 3])).max() < 0.2 / 20 * 1.05


def test_every_nth_moment_is_near_enough():
    """The slow hang worked out every 0.2 s only: off by less than 2 mm between."""
    lf, cog, legs, still = held_lift("three cranes")
    ride, mine, dt, n = ship(n=120, dt=0.04)
    M0 = np.eye(4)
    M0[2, 3] = 1.0
    B, _s, _r = balance(8000.0, cog, legs, still, M0)
    hs = {k: np.tile(h, (n, 1)) for k, h in still.items()}
    hw = {k: hs[k] if k == "N" else mine(h) for k, h in still.items()}
    P = S.carried(lf, hs, hw, np.tile(B, (n, 1, 1, 1)), every=5)[:, 0]
    for i in range(0, n, 7):
        for k, p, ln in legs:
            assert abs(np.linalg.norm(hw[k][i] - at(P[i], p)) - ln) < 0.003, (i, k)


# ---- words ------------------------------------------------------------------------------------------------------------

def test_no_words_that_sign_off():
    names, sides = ("A", "B"), ("", "Anna", "Berta")
    modes, out = (K.OFF, K.PASSIVE, K.ACTIVE, K.TENSION), []
    for sa in sides:
        for sb in sides:
            for ma in modes:
                for mb in modes:
                    for on in ("", "Berta"):
                        who = [S.Who("A", sa, sa or "the quay", ma, on, on or "the seabed"),
                               S.Who("B", sb, sb or "the quay", mb, "", "the seabed")]
                        w = S.agree(who)
                        out.append(w)
                        if S.held(who):
                            assert not w and len({x.side for x in who}) > 1
    lf, _c, _l, still = held_lift("cog off")
    ride, _m, dt, n = ship(n=400)
    sea = S.Sea({"W": part("W", "Anna", ride), "E": part("E", "", None)}, dt, n)
    lf.sea = sea
    worst = {k: type("F", (), {"worst": {}})() for k in still}
    out += [r.words for rows in sea.rows(lf, worst).values() for r in rows]
    assert not [(w, s) for s in out for w in L.FORBIDDEN_WORDS if w.lower() in s.lower()]
    assert not [r for rows in sea.rows(lf, worst).values() for r in rows if r.status not in (L.RED, L.AMBER)]


def test_a_lift_without_the_sea_has_no_new_rows():
    lf, *_ = held_lift("cog off")
    assert lf.sea is None
    worst = {k: type("F", (), {"worst": {"C1": 1}})() for k in ("W", "E")}
    lf.add_sea(worst)
    assert all(w.worst == {"C1": 1} for w in worst.values())


# ---- an upending, a spreader ------------------------------------------------------------------------------------------

@pytest.mark.parametrize("ashore", [(), ("Tail",)])
def test_an_upending_at_sea(ashore):
    """The slider from 0 to 100 % in 60 s on a moving ship: no leg longer than it is, the main crane's legs tight while the load
    hangs, after the hand-over the CoG plumb under the main hook, no jump."""
    import test_lifting_multi_indep as T
    lf = T.vessel()
    MM.propose(lf, T.upend(lf))
    n, dt = 301, 0.2
    ride, mine, _dt, _n = ship(n=n, dt=dt, heave=0.4, roll=2.0, pitch=1.0)
    p = np.linspace(0.0, 100.0, n)
    ms = [lf.moment(x) for x in p]
    still = {k: np.array([m.hooks[k] for m in ms]) for k in ("Main", "Tail")}
    pose = lambda k: np.array([ride.place(h)[i] for i, h in enumerate(still[k])])                 # noqa: E731
    sea = {k: still[k] if k in ashore else pose(k) for k in still}
    w = np.array([min(1.0, m.resting / lf.mass) for m in ms])
    w[w < 1e-6] = 0.0
    P = S.carried(lf, still, sea, np.array([[m.poses[0]] for m in ms]), w)[:, 0]
    hang = np.flatnonzero(w == 0.0)
    assert len(hang) > 200
    for i in hang[::3]:
        for h in lf.holds:
            d = np.linalg.norm(sea[h.crane][i] - at(P[i], h.point))
            assert d < h.length + 0.003, (p[i], h.name, d)
            if h.crane == "Main" and ms[i].share["Main"] > 200.0:
                assert d > h.length - 0.003, (p[i], h.name, d)
        tail = next(h for h in lf.holds if h.crane == "Tail")
        if np.linalg.norm(sea["Tail"][i] - at(P[i], tail.point)) < tail.length - 0.01:        # (slack: the main hook holds all)
            assert np.linalg.norm((at(P[i], lf.load.cog) - sea["Main"][i])[:2]) < 0.01, p[i]
    g = np.array([at(M, lf.load.cog) for M in P])[hang[0]:hang[-1] + 1]
    assert np.abs(np.diff(g, axis=0)).max() < 0.35
    rows = S.Sea({k: part(k, "", None) if k in ashore else part(k, "Anna", ride) for k in still}, dt, n).rows(lf, lf.worst())
    assert {k: [r.id for r in v] for k, v in rows.items()} == {k: ["SEA"] + ["BETWEEN"] * bool(ashore) for k in still}


def test_a_spreader_at_sea():
    """A skid under a spreader between a ship and a quay: every leg and link its own length."""
    import test_lifting_multi_indep as T
    lf = MM.Lift("S", MM.Load("Skid", 6000.0, (1.0, 0.0, 2.0)), [crane("West", (-5.0, -10.0)), crane("East", (5.0, -10.0))],
                 [MM.Hold("West", (-5.0, 0.0, 8.0), 4.0, "W", body=1), MM.Hold("East", (5.0, 0.0, 8.0), 4.0, "E", body=1)],
                 spreaders=[T.LH.Body(1000.0, (0.0, 0.0, 8.0), "spreader")],
                 links=[MM.Link((1, (-3.0, 0.0, 7.8)), (0, (-3.0, 0.0, 3.0)), 4.8, "a"),
                        MM.Link((1, (3.0, 0.0, 7.8)), (0, (3.0, 0.0, 3.0)), 4.8, "b")])
    ride, mine, dt, n = ship(n=12, dt=1.0, heave=0.4, roll=3.0, pitch=2.0)
    still = {"West": np.array([-5.0, 0.0, 12.0]), "East": np.array([5.0, 0.0, 12.0])}
    hs = {k: np.tile(h, (n, 1)) for k, h in still.items()}
    hw = {"West": mine(still["West"]), "East": hs["East"]}
    P = S.carried(lf, hs, hw, np.tile(np.array(lf.hang(still, [np.eye(4)] * 2).poses), (n, 1, 1, 1)))
    for i in range(n):
        for h in lf.holds:
            assert np.linalg.norm(hw[h.crane][i] - at(P[i, 1], h.point)) == pytest.approx(4.0, abs=0.003)
        for ln in lf.links:
            assert np.linalg.norm(at(P[i, 1], ln.top[1]) - at(P[i, 0], ln.bottom[1])) == pytest.approx(4.8, abs=0.003)
