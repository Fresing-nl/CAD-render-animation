"""Independent checks of the wake's core (task 0838a), written from tasks/0838/WAKE-API.md by a tester that did not write
``core/wake.py``: its own brute force (every sampled moment of the trail point's way), never the module's ``exact``."""

import math
import os
import subprocess
import sys
import warnings

import numpy as np
import pytest

from fresing_render.core import vessel_work as VW
from fresing_render.core import wake as W

DT = 0.04
SHIP = W.Hull(119.84, 13.5, ((5.5, 6.5, 3.4), (5.5, -6.5, 3.4)))
CREW = W.Hull(24.0, 3.0, ((0.0, 1.0, 0.8), (0.0, -1.0, 0.8)))
RIB = W.Hull(9.0, 1.5, ((0.0, 0.0, 0.4),))


def summed(v, start=0.0):
    return start + np.concatenate([[0.0], np.cumsum((v[1:] + v[:-1]) / 2.0 * DT)])


def sail(rate, speed, seconds, t0=0.0, x0=0.0, y0=0.0):
    """Bow first at ``speed`` m/s, turning ``rate`` rad/s (functions of the time since the start, or numbers)."""
    a = np.arange(0.0, seconds, DT)
    r, u = (np.array([f(q) for q in a], float) if callable(f) else np.full(len(a), float(f)) for f in (rate, speed))
    psi = summed(r)
    return W.track(t0 + a, summed(u * np.cos(psi), x0), summed(u * np.sin(psi), y0), psi, u, 0.0 * u)


def legs(n, long, radius, speed=5.0):
    """Parallel survey legs, 2 x radius apart, with half circles between."""
    a, b = long / speed, math.pi * radius / speed

    def rate(q):
        k = int(q // (a + b))
        return 0.0 if q % (a + b) < a or k >= n - 1 else speed / radius * (1 if k % 2 == 0 else -1)
    return sail(rate, speed, n * (a + b) - b)


def stern_way(tr, hull, fine=5):
    """(t, x, y, s, U) of the middle of the transom of a vessel ahead or astern, the lead-in included, finely sampled."""
    x, y = tr.x - hull.length / 2 * np.cos(tr.psi), tr.y - hull.length / 2 * np.sin(tr.psi)
    s = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    q = np.linspace(tr.t[0], tr.t[-1], (len(tr.t) - 1) * fine + 1)
    out = [q, *(np.interp(q, tr.t, a) for a in (x, y, s, tr.speed))]
    U0 = float(tr.speed[0])
    if U0 > 0.5 * W.KNOT:
        k = int(np.searchsorted(s, 0.5))
        c = math.atan2(y[k] - y[0], x[k] - x[0])
        back = np.arange(-900.0, 0.0, 0.1)
        lead = (tr.t[0] + back, x[0] + U0 * back * math.cos(c), y[0] + U0 * back * math.sin(c), U0 * back, 0 * back + U0)
        out = [np.concatenate(p) for p in zip(lead, out)]
    return out


def passed(way, x, y, reach, rise=(1.0, 0.02)):
    """Every passage at a place, oldest first: (distance, time, way sailed). A passage = a local minimum of the distance."""
    r = np.hypot(way[1] - x, way[2] - y)
    turn = np.nonzero(np.diff(np.sign(np.diff(r))))[0] + 1
    out, low, at, high = [], np.inf, 0, None
    for i in (0, *turn, len(r) - 1):
        if high is None:
            if r[i] < low:
                low, at = r[i], i
            elif r[i] > low + rise[0] + rise[1] * low:
                out.append(at)
                high = r[i]
        elif r[i] > high:
            high = r[i]
        elif r[i] < high - rise[0] - rise[1] * r[i]:
            low, at, high = r[i], i, None
    if high is None:
        out.append(at)
    return [(float(r[i]), float(way[0][i]), float(way[3][i])) for i in out if r[i] <= reach]


@pytest.mark.parametrize("tr, hull", [
    (sail(lambda q: 5 / 300 if 50 < q < 140 else 0.0, 5.0, 220.0, t0=-500.0, x0=5e4, y0=-5e4), SHIP),
    (sail(0.025, -5.0, 100.0), SHIP),
    (sail(lambda q: 0.5 if 8 < q < 8 + 2 * math.pi else 0.0, 5.0, 30.0), RIB),
    (legs(2, 400.0, 30.0), CREW)], ids=["bend far out", "astern bend", "tight u-turn", "two legs"])
def test_the_map_against_every_moment_of_the_way(tr, hull):
    p, way = W.passages(tr, hull), stern_way(tr, hull)
    rng = np.random.default_rng(1)
    i = rng.integers(np.searchsorted(way[0], tr.t[0]), len(way[0]) - 200, 150)
    a, r = rng.uniform(0, 2 * math.pi, 150), rng.uniform(0, 6 * hull.hb, 150)
    x, y = way[1][i] + r * np.cos(a), way[2][i] + r * np.sin(a)
    last, first = p.read(x, y), p.read(x, y, "first")
    seen = 0
    for k in range(150):
        want = passed(way, x[k], y[k], p.reach - 6)
        if not want or len(want) != len(passed(way, x[k], y[k], p.reach + 10, (3.0, 0.08))) or want[-1][1] >= tr.t[-1]:
            continue                                            # (a passage's rim, or past the film: either answer is right)
        if len(p.layers) == 1 and len(want) > 1:
            continue
        for got, (d, T, s) in zip((last, first), (want[-1], want[0]) if len(want) > 1 else (want[-1],)):
            assert abs(abs(got.d[k]) - d) < 1.5, (x[k], y[k])   # (a point's own number where two passages meet)
            slack = 2.0 + 0.2 * d                               # (m along the way; how exact beside a bend: the next test)
            assert abs(got.s[k] - s) < slack and abs(got.T[k] - T) < slack / 5.0 + 0.2, (x[k], y[k])
            seen += 1
    assert seen > 70


@pytest.mark.parametrize("hull, radius", [(RIB, 10.0), (CREW, 30.0), (SHIP, 100.0), (SHIP, 300.0)],
                         ids=["RIB R 10", "crew boat R 30", "ship R 100", "ship R 300"])
def test_on_a_straight_leg_after_a_bend_the_way_is_square_to_the_trail(hull, radius):
    """50 m into a straight leg the answer needs no brute force: s and T of a place are those of its foot on the leg."""
    end = 20.0 + math.pi / 2 * radius / 5.0
    tr = sail(lambda q: 5.0 / radius if 20.0 < q < end else 0.0, 5.0, end + 40.0)
    p, i = W.passages(tr, hull), int(np.searchsorted(tr.t, end + 0.1))
    c, s = math.cos(tr.psi[-1]), math.sin(tr.psi[-1])
    x, y = tr.x[i] - hull.length / 2 * c + 50.0 * c, tr.y[i] - hull.length / 2 * s + 50.0 * s
    for off in (-40.0, -20.0):                                  # (the outside of the bend: only this leg passes there)
        r = p.read(x - off * s, y + off * c)
        assert float(r.d) == pytest.approx(off, abs=0.1)
        assert float(r.s) == pytest.approx(float(p.way_at(tr.t[i])) + 50.0, abs=1.0)
        assert float(r.T) == pytest.approx(tr.t[i] + 10.0, abs=0.2)


def own_trail(tr, hull, behind=3.0):
    """The share of the film in which the water she sailed over ``behind`` seconds ago has less than half its white."""
    p, way = W.passages(tr, hull), stern_way(tr, hull)
    gone = []
    for t in np.arange(tr.t[0] + behind + 1.0, tr.t[-1], 1.0):
        i = int(np.searchsorted(way[0], t - behind))
        f = W.fields(p, way[1][i], way[2][i], t, hull, water=True)
        gone.append(float(f["foam"]) < 0.5 * float(W.foam(0.0, behind, way[4][i], hull)))
    return float(np.mean(gone))


@pytest.mark.parametrize("tr, hull", [
    (legs(2, 400.0, 20.0), SHIP),
    (legs(3, 400.0, 20.0), SHIP),
    (legs(4, 300.0, 40.0), CREW),
    (sail(lambda q: 0.25 if q < 8 * math.pi else -0.25, 10.0, 15 * math.pi), RIB)],   # (not back to the start: a third time)
    ids=["2 legs 40 m", "3 legs 40 m", "4 legs 80 m", "one figure of eight R 40"])
def test_the_white_right_behind_her_is_always_there(tr, hull):
    """No place here is sailed over more than twice: her own fresh wake must show at every moment."""
    assert own_trail(tr, hull) < 0.02


def test_holding_with_small_shakes_sails_no_way():
    t = np.arange(0.0, 80.0, DT)
    on = t > 30.0                                               # 6 cm/s: the size of a good holding vessel's shakes
    u = 5.0 * np.clip((30.0 - t) / 10.0, 0, 1) + on * 0.06 * np.sin(t)
    v = on * 0.06 * np.cos(1.7 * t)
    tr = W.track(t, summed(u), summed(v), 0 * t, u, v)
    p = W.passages(tr, SHIP)
    way = p.way_at(t[t > 31.0])
    true = float(np.hypot(np.diff(tr.x), np.diff(tr.y))[t[1:] > 31.0].sum())
    assert true < 5.0
    assert way[-1] - way[0] < 10.0


def test_from_ahead_over_a_stop_to_sideways_nothing_jumps():
    t = np.arange(0.0, 60.0, DT)
    u, v = 2.0 * np.clip((30.0 - t) / 10.0, 0, 1), 1.5 * np.clip((t - 32.0) / 10.0, 0, 1)
    tr = W.track(t, summed(u), summed(v), 0 * t, u, v)
    p = W.passages(tr, SHIP)
    assert np.diff(p.way_at(t)).max() < 2.0                     # m a frame, at most 2 m/s
    stern = tr.x[(np.abs(t - 31.0)).argmin()] - SHIP.length / 2
    c = [float(W.fields(p, stern - 15.0, 0.0, q, SHIP, load=0.8, water=True)["churn"]) for q in t[(t > 30.5) & (t < 35.0)]]
    assert np.abs(np.diff(c)).max() < 0.1


def test_closed_form_and_map_are_one_water():
    rng = np.random.default_rng(3)
    for i in range(14):
        L = float(rng.choice([6, 24, 120, 300]))
        h = W.Hull(L, L / 8, ((0.0, 0.0, L / 30),), trail=float(rng.choice([0.2, 1.0, 2.0])))
        cur = tuple(rng.uniform(-1, 1, 2)) if i % 2 else (0.0, 0.0)
        tr = W.ahead([rng.uniform(-100, 100)], [float(rng.choice([3, 5, 10, 20, 45, -8]))], rng.uniform(-9, 9),
                     *rng.uniform(-5e4, 5e4, 2), cur)
        a, b = W.passages(tr, h), W.passages(tr, h, always_map=True)
        assert (a.kind, b.kind) == ("STRAIGHT", "MAP")
        back, off = rng.uniform(0, 850 * a.U * min(h.trail, 1.0), 300), rng.uniform(-0.93, 0.93, 300) * a.reach
        c, s = math.cos(a.course), math.sin(a.course)
        x, y = a.x0 - back * c - off * s, a.y0 - back * s + off * c
        r, q = a.read(x, y), b.read(x, y)
        assert np.abs(r.d - q.d).max() < 0.02 and np.abs(r.T - q.T).max() < 0.1
        f, g = (W.fields(p, x, y, a.t0, h, 0.7, water=True) for p in (a, b))
        assert all(np.abs(f[k] - g[k]).max() < 0.05 for k in f if k not in ("age", "xs"))


@pytest.mark.parametrize("length", [5.0, 24.0, 120.0])
def test_below_froude_045_the_waves_are_kelvins(length):
    """On her way, behind her, a slow vessel's waves are one wave of the length a ship of that speed makes (2 pi U^2 / g); all
    of them lie in the wedge; the taller the faster (up to a hull's hump), never taller than a seventh of their length."""
    h = W.Hull(length, length / 8)
    before = 0.0
    for U in np.linspace(0.12, 0.44, 5) * math.sqrt(9.81 * length):
        lam = 2 * math.pi * U * U / 9.81
        x = np.linspace(1.2 * length, 1.2 * length + 6 * lam, 1500)
        z = W.kelvin(x, 0.0, U, h)
        k = 2 * math.pi / lam
        A = np.stack([f(n * k * x) for n in (1, 2) for f in (np.cos, np.sin)], axis=1)     # (narrower crests: twice k)
        A = np.concatenate([A, A * ((x - x.mean()) / np.ptp(x))[:, None]], axis=1)         # (they get lower)
        left = z - A @ np.linalg.lstsq(A, z, rcond=None)[0]
        assert np.std(left) < 0.08 * np.std(z), U
        X, Y = np.meshgrid(np.linspace(0.1, 6 * length, 120), np.linspace(0.0, 4 * length, 90))
        Z = np.abs(W.kelvin(X, Y, U, h))
        assert Z[Y > X * math.tan(math.asin(1 / 3)) + 1e-6].max() == 0.0
        assert Z.max() < lam / 7 and (Z.max() > before or U > 0.3 * math.sqrt(9.81 * length))
        before = Z.max()


def test_a_current_that_turns_carries_the_wake():
    t = np.arange(0.0, 120.0, DT)
    cx, cy, psi, u = 0.5 * np.sin(t / 20), np.cos(t / 30), 3.0 + 0.01 * t, 0 * t + 4.0      # (over pi on the way)
    x, y = summed(u * np.cos(psi) + cx, 100.0), summed(u * np.sin(psi) + cy, -7.0)
    p = W.passages(W.track(t, x, y, psi, u, 0 * t, current=(cx, cy)), SHIP)
    mx, my = summed(cx), summed(cy)                             # how far the water itself went
    for now in (1500, 2990):
        for back in (250, 1200):
            i = now - back
            px = x[i] - SHIP.length / 2 * math.cos(psi[i]) + mx[now] - mx[i]
            py = y[i] - SHIP.length / 2 * math.sin(psi[i]) + my[now] - my[i]
            ox, oy = p.shift_at(t[now])
            r = p.read(px + ox, py + oy)
            assert abs(float(r.d)) < 0.1 and t[now] - float(r.T) == pytest.approx(back * DT, abs=0.05)


def test_no_nan_and_no_warning_at_odd_sizes_and_speeds():
    x, y = np.meshgrid(np.linspace(-900, 300, 50), np.linspace(-250, 250, 41))
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for hull in (W.Hull(0.5, 0.1), W.Hull(2000.0, 300.0), W.Hull(5.0, 20.0), *(W.Hull(24.0, 3.0, ((0, 0, 0),), trail=q)
                                                                                   for q in (0.0, 0.01, 2.0))):
            for tr in (sail(0.05, 5.0, 8.0), W.ahead([3.0], [45.0]), W.ahead([-9.0, 4.0], [6.0, -6.0]),
                       W.track([0, DT], [0, 0.2], [0, 0], [0, 0]), W.track([5], [0], [0], [1], [0.0], [2.0])):
                p = W.passages(tr, hull)
                for t in (tr.t[0], tr.t[-1], tr.t[-1] + 700.0):
                    f = W.fields(p, x, y, float(t), hull, load=0.8)
                    assert all(np.isfinite(v).all() for v in f.values())
                    assert all(0.0 <= f[k].min() and f[k].max() <= 1.0001 for k in ("foam", "bubbles", "slick", "churn"))


def test_a_missing_list_is_refused_in_words():
    z = [0.0, 1.0]
    for args, kw in (((z, None, z, z), {}), ((z, z, z, None), {}), ((z, z, z, z), {"current": None})):
        with pytest.raises(W.WakeError):
            W.track(*args, **kw)


def test_pictures_of_any_size_come_back_bit_for_bit():
    rng = np.random.default_rng(0)
    for h, w in ((1, 1), (15, 3), (16, 4), (17, 5), (33, 1), (50, 101)):
        for a in (np.full((h, w, 4), 7.0, "<f4"), rng.integers(0, 2 ** 32, (h, w, 4), dtype="<u4").view("<f4")):
            assert W.exr_array(W.exr_bytes(a)).tobytes() == a.tobytes()


def small_turn():
    return sail(0.2, 3.0, 10.0)


def test_damaged_pictures_are_made_anew(tmp_path):
    tr = small_turn()
    m = W.passages(tr, RIB, folder=str(tmp_path)).map
    path, rng = m.files["last"], np.random.default_rng(5)
    with open(path, "rb") as f:
        whole = f.read()
    table = whole.index(b"screenWindowWidth\0float\0") + 24 + 4 + 4 + 1     # where the list of the blocks' places starts
    bad = [whole[:300], b"", whole[:-1], bytes(len(whole)), whole[:table + 7] + b"\xff" + whole[table + 8:]]
    for _ in range(25):
        k = int(rng.integers(len(whole) - 40))
        bad.append(whole[:k] + bytes(rng.integers(0, 256, 30, dtype=np.uint8)) + whole[k + 30:])
    for b in bad:
        with open(path, "wb") as f:
            f.write(b)
        again = W.passages(tr, RIB, folder=str(tmp_path)).map
        assert np.array_equal(again.last, m.last)


def test_two_programs_writing_at_once_leave_one_whole_map(tmp_path):
    say = ("import sys; sys.path[:0] = [{0!r}, {1!r}]\nimport test_wake_independent as I\n"
           "for _ in range(12): I.W.write_map(I.W.passages(I.small_turn(), I.RIB).map, {2!r}, 'k' * 64)")
    here = os.path.dirname(os.path.abspath(__file__))
    code = say.format(os.path.dirname(here), here, str(tmp_path))
    for run in [subprocess.Popen([sys.executable, "-c", code]) for _ in range(2)]:
        assert run.wait(60) == 0
    m = W.read_map(str(tmp_path), "k" * 64)
    assert m is not None and np.array_equal(m.last, W.passages(small_turn(), RIB).map.last)
    assert not [n for n in os.listdir(tmp_path) if n.endswith(".part")]
