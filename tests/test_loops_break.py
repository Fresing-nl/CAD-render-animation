"""Task 0857d: written by someone who did not write the solver, to break ``core/loops.py``.

Own models, own kinematics (matrices, below) and own answers: closed formulas, or a walk in very fine steps along the tangent.
What it must hold to is ``tasks/0857/LOOPS-API.md``."""

import math
from dataclasses import replace

import numpy as np
import pytest

from fresing_render.core.loops import Ball, Joint, Loops, MustWalk, OnLine, OnPlane, Rod, SetupError, Unreachable

Z = (0.0, 0.0, 1.0)


# -- own kinematics ----------------------------------------------------------------------------------------------------------

def _unit(d):
    d = np.asarray(d, float)
    return d / np.linalg.norm(d)


def _where(joints, v):
    """{joint: (R, t)} and {joint: (a point of its axis now, its direction now, kind)}; joints in riding order."""
    P, axis = {"": (np.eye(3), np.zeros(3))}, {}
    for j in joints:
        R, t = P[j.on]
        d, o, x = _unit(j.d), np.asarray(j.o, float), float(v[j.name])
        axis[j.name] = (R @ o + t, R @ d, j.kind)
        if j.kind == "slide":
            P[j.name] = (R, t + R @ d * x)
        else:
            K = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]])
            Q = np.eye(3) + math.sin(x) * K + (1 - math.cos(x)) * K @ K
            P[j.name] = (R @ Q, R @ (o - Q @ o) + t)
    return P, axis


def _system(joints, ties, free, v):
    """(how far every tie is open in metres, how that changes with every worked-out value)"""
    P, axis = _where(joints, v)
    on = {j.name: j.on for j in joints}

    def chain(n):
        return {n} | chain(on[n]) if n else set()

    r, A = [], []
    for t in ties:
        pb = t.pa if t.pb is None else t.pb
        a, b = P[t.a][0] @ np.asarray(t.pa, float) + P[t.a][1], P[t.b][0] @ np.asarray(pb, float) + P[t.b][1]
        e = a - b
        if isinstance(t, Rod):
            drawn = np.linalg.norm(np.subtract(t.pa, t.pb)) if t.length is None else t.length
            r.append(np.linalg.norm(e) - drawn - (v[t.name] if t.reach != "fixed" else 0.0))
            E = [e / np.linalg.norm(e)]
        else:
            if isinstance(t, Ball):
                E = np.eye(3)
            elif isinstance(t, OnPlane):
                E = [_unit(t.normal)]
            else:
                u = _unit(np.cross(_unit(t.d), np.eye(3)[int(np.abs(_unit(t.d)).argmin())]))
                E = [u, np.cross(_unit(t.d), u)]
            E = [P[t.b][0] @ u for u in E]
            r += [u @ e for u in E]
            b = a
        ca, cb = chain(t.a), chain(t.b)
        for u in E:
            row = [0.0] * len(free)
            for c, n in enumerate(free):
                if n == t.name:
                    row[c] = -1.0
                elif (n in ca) != (n in cb):
                    o, d, kind = axis[n]
                    x, side = (a, 1.0) if n in ca else (b, -1.0)
                    row[c] = side * (u @ (d if kind == "slide" else np.cross(d, x - o)))
            A.append(row)
    return np.array(r), np.array(A)


def _open(joints, ties, v):
    return float(np.abs(_system(joints, ties, [], v)[0]).max())


def _fine(joints, ties, free, v, want):
    """Follow the answer along its tangent, no value more than 0.02 a step. -> (share of the way, values)"""
    v, start, s = dict(v), dict(v), 0.0
    r, A = _system(joints, ties, free, v)
    far = max(max(abs(want[n] - start[n]) for n in want), 1e-9)
    while s < 1.0:
        up, down = dict(v), dict(v)
        for n in want:
            up[n] += 1e-6 * (want[n] - start[n])
            down[n] -= 1e-6 * (want[n] - start[n])
        slope = -np.linalg.solve(A, _system(joints, ties, [], up)[0] - _system(joints, ties, [], down)[0]) / 2e-6
        h = min(0.02 / max(far, float(np.abs(slope).max())), 1.0 - s)
        while True:
            to = 1.0 if s + h > 1.0 - 1e-14 else s + h
            w = {**v, **{n: start[n] + (want[n] - start[n]) * to for n in want}}
            for n, x in zip(free, slope):
                w[n] += x * (to - s)
            good = False
            for _ in range(8):
                r, B = _system(joints, ties, free, w)
                if np.abs(r).max() < 1e-13:
                    good = np.linalg.norm(np.linalg.solve(A, B) - np.eye(len(free))) < 0.4
                    break
                dx = -np.linalg.solve(B, r)
                if np.abs(dx).max() > 0.01:
                    break
                for n, x in zip(free, dx):
                    w[n] += x
            if good:
                break
            h /= 2.0
            if h < 1e-9:
                return s, v
        v, s, A = w, to, B
    return 1.0, v


def _random(g, k):
    """k worked-out values in one or two chains, one or two given joints, ties of every kind between them."""
    def p():
        return tuple(g.uniform(-0.5, 0.5, 3))

    J, T, tips = [], [], [""] * int(g.integers(1, min(k, 2) + 1))
    given = [f"G{i}" for i in range(int(g.integers(1, 3)))]
    for i, n in enumerate(given):
        J.append(Joint(n, str(g.choice(["turn", "slide"])), given[i - 1] if i and g.random() < 0.4 else "", p(), tuple(g.normal(size=3))))
    for i in range(k):
        c = i % len(tips)
        on = tips[c] or (str(g.choice(given)) if g.random() < 0.3 else "")
        J.append(Joint(f"F{i}", str(g.choice(["turn", "slide"])), on, p(), tuple(g.normal(size=3)), free=True))
        tips[c] = f"F{i}"
    left, i = k, 0
    while left:
        a, b = tips[i % len(tips)], str(g.choice(given)) if i % 3 != 1 else ("" if len(tips) == 1 else tips[(i + 1) % 2])
        what = int(g.integers(0, 8))
        if what == 0 and left >= 3:
            T, left = T + [Ball(f"T{i}", a, p(), b)], left - 3
        elif what == 1 and left >= 2:
            T, left = T + [OnLine(f"T{i}", a, p(), b, tuple(g.normal(size=3)))], left - 2
        elif what == 2:
            T, left = T + [OnPlane(f"T{i}", a, p(), b, tuple(g.normal(size=3)))], left - 1
        elif what == 3:
            T, left = T + [Rod(f"T{i}", a, p(), b, p(), reach="free"), Rod(f"U{i}", a, p(), b, p())], left - 1
        else:
            T, left = T + [Rod(f"T{i}", a, p(), b, p())], left - 1
        i += 1
    return J, T


def _four(a, b, c, d, th, off=(0.0, 0.0, 0.0), scale=1.0, pre="", lo=-math.inf, hi=math.inf):
    """Crank a, coupler b, rocker c, base d; the crank drawn at the angle th."""
    A = np.array([a * math.cos(th), a * math.sin(th)])
    e = np.array([d, 0.0]) - A
    r = float(np.linalg.norm(e))
    x = (b * b - c * c + r * r) / (2 * r)
    B = A + x * e / r + math.sqrt(b * b - x * x) * np.array([-e[1], e[0]]) / r

    def p(x, y):
        return tuple(scale * np.array([x, y, 0.0]) + np.asarray(off, float))

    return ([Joint(pre + "C", "turn", "", p(0, 0), Z), Joint(pre + "R", "turn", "", p(d, 0), Z, free=True, lo=lo, hi=hi)],
            [Rod(pre + "L", pre + "C", p(*A), pre + "R", p(*B))])


def _side_rod(a, d, th, how):
    """Two equal cranks and a rod as long as their distance: the wheels of a locomotive. The second turns as the first."""
    p = np.array([a * math.cos(th), a * math.sin(th), 0.0])
    q = p + [d, 0.0, 0.0]
    C, R = Joint("C", "turn", "", (0, 0, 0), Z), Joint("R", "turn", "", (d, 0, 0), Z, free=True)
    if how == "rod":
        return [C, R], [Rod("L", "C", tuple(p), "R", tuple(q))]
    return [C, Joint("K", "turn", "C", tuple(p), Z, free=True), R], [OnLine("Pin", "K", tuple(q), "R", Z)]


def _steps(lp, most):
    """Count the solver's steps; more than ``most`` = as good as hanging."""
    step, n = lp._step, [0]

    def counted(*a, **k):
        n[0] += 1
        if n[0] > most:
            pytest.fail(f"more than {most} steps")
        return step(*a, **k)

    lp._step = counted
    return n


# -- never another way of assembling -------------------------------------------------------------------------------------------

@pytest.mark.parametrize("how, degrees, tries", [("rod", 1, 15), ("rod", 3, 25), ("rod", 7.2, 25), ("pin", 1, 7), ("pin", 3, 10)])
def test_two_wheels_and_their_side_rod_never_cross_over(how, degrees, tries):
    """At its dead point (rod and cranks in one line) it may wait or go straight on: R = C. Never the crossed assembly."""
    g, wrong = np.random.default_rng(3), []
    for _ in range(tries):
        a, d, th = 0.1, 0.1 * g.uniform(1.2, 10), g.uniform(0.3, 2.8)
        film = Loops(*_side_rod(a, d, th, how)).film({"C": np.radians(degrees) * np.arange(int(230 / degrees))})
        v = film.at(film.frames - 1)
        if abs(v["R"] - v["C"]) > 1e-6:
            wrong.append((round(d, 3), round(th, 3), [s.frame for s in film.stops]))
    assert not wrong, f"{len(wrong)} of {tries} went on crossed; (rod, start angle, frames refused): {wrong[:3]}"


def test_a_refused_slider_asked_again_does_not_cross_over():
    g, wrong = np.random.default_rng(9), 0
    for _ in range(60):
        lp = Loops(*_side_rod(0.1, 0.1 * g.uniform(1.2, 10), g.uniform(0.3, 2.8), "rod"))
        for _again in range(3):
            try:
                v = lp.solve({"C": 4.0})
            except Unreachable as e:
                v = e.values
        wrong += abs(v["R"] - v["C"]) > 1e-6
    assert not wrong, f"{wrong} of 60"


@pytest.mark.parametrize("d, long, degrees", [(0.6, 1e-4, 3), (0.6, 3e-4, 7.2), (1.0, 3e-4, 2), (1.5, 3e-4, 1)])
def test_a_crank_that_cannot_go_past_stays_there(d, long, degrees):
    """The rod is 0.1 - 0.3 mm longer than the wheels are apart: for 3 - 6 degrees of crank round 0 nothing closes."""
    a, b, th = 0.2, d + long, math.radians(90)
    # At 0 the crank's pin is d - a from the other wheel; rod and second crank folded reach no nearer than b - a.
    blocked = math.degrees(math.acos((a * a + d * d - (b - a) ** 2) / (2 * a * d)))      # half of the stretch, by the cosine rule
    assert blocked > 1.4
    film = Loops(*_four(a, b, a, d, th)).film({"C": np.radians(np.arange(0, 330, degrees))})
    v = film.at(film.frames - 1)
    assert math.degrees(v["C"] + th) <= 360 - blocked, f"passed {2 * blocked:.1f} degrees where nothing closes"


def test_hundreds_of_random_mechanisms_against_a_fine_walk():
    n = {"ok": 0, "stop": 0}
    for seed in range(330):
        g = np.random.default_rng(seed)
        J, T = _random(g, int(g.integers(1, 7)))
        try:
            lp = Loops(J, T)
        except SetupError:
            continue
        want = {m: float(g.uniform(-1, 1) * 0.8) for m in lp.given}
        drawn = lp.values()
        assert _open(J, T, drawn) < 1e-9
        try:
            v = lp.solve(want)
        except Unreachable as e:
            n["stop"] += 1
            assert _open(J, T, e.values) < 1e-9 and e.values == lp.values() and 0.0 <= e.share < 1.0
            lp.solve({m: 0.0 for m in want})               # and back home
            assert max(abs(x) for x in lp.values().values()) < 1e-6
            continue
        n["ok"] += 1
        assert _open(J, T, v) < 1e-9
        if n["ok"] % 3 == 0:
            share, w = _fine(J, T, lp.free, drawn, want)
            assert share == 1.0 and max(abs(v[m] - w[m]) for m in lp.free) < 1e-7, seed
    assert n["ok"] > 90 and n["stop"] > 40, n


def test_a_platform_pushed_about_by_its_cylinders():
    def ring(r, z, angles):
        return [(r * math.cos(math.radians(a)), r * math.sin(math.radians(a)), z) for a in angles]

    J, on = [], ""
    for n, kind, d in (("x", "slide", (1, 0, 0)), ("y", "slide", (0, 1, 0)), ("z", "slide", Z), ("rz", "turn", Z),
                       ("ry", "turn", (0, 1, 0)), ("rx", "turn", (1, 0, 0))):
        J.append(Joint(n, kind, on, (0, 0, 1), d, free=True))
        on = n
    feet, tops = ring(1.0, 0.0, (-8, 8, 112, 128, 232, 248)), ring(0.6, 1.0, (-50, 50, 70, 170, 190, 290))
    T = [Rod(f"cyl{i}", "", feet[i], "rx", tops[i], reach="given") for i in range(6)]
    lp, g, ok = Loops(J, T), np.random.default_rng(12), 0
    for i in range(24):
        old, want = lp.values(), {f"cyl{k}": float(x) for k, x in enumerate(g.uniform(-0.4, 0.4, 6))}
        try:
            v = lp.solve(want)
        except Unreachable as e:
            assert _open(J, T, e.values) < 1e-9
            continue
        ok += 1
        share, w = _fine(J, T, lp.free, old, want)
        assert share == 1.0 and max(abs(v[n] - w[n]) for n in lp.free) < 1e-7
    assert ok > 12
    # the other way round: placed by hand, upside down and seven turns round, the strokes are distances
    J2, T2 = [replace(j, free=False) for j in J], [replace(t, reach="free") for t in T]
    v = Loops(J2, T2).solve({"rx": math.pi, "rz": 44.0, "z": 0.5})
    R, t = _where(J2, v)[0]["rx"]
    for i in range(6):
        length = np.linalg.norm(R @ np.array(tops[i]) + t - feet[i])
        assert v[f"cyl{i}"] == pytest.approx(length - np.linalg.norm(np.subtract(tops[i], feet[i])), abs=1e-9)


# -- what it says ----------------------------------------------------------------------------------------------------------------

def test_the_millimetres_of_one_rod():
    """One rod, one rocker: the least it can be off is |distance - rod| - rocker, or the rocker's far side."""
    g, n = np.random.default_rng(5), 0
    for _ in range(900):
        a, b, c, d = g.uniform(0.1, 0.5, 4)
        try:
            lp = Loops(*_four(a, b, c, d, th := float(g.uniform(0.2, 6.0))))
        except (SetupError, ValueError):
            continue
        w = float(g.uniform(-3, 3))
        try:
            lp.solve({"C": w})
        except Unreachable as e:
            r = math.hypot(d - a * math.cos(th + w), a * math.sin(th + w))
            lo, hi = abs(r - c), r + c                     # the distances the rod's two ends can have
            if e.why == "dead":
                assert lo - 1e-6 < b < hi + 1e-6
            else:
                n += 1
                assert (e.why, e.name) == ("short" if b < lo else "long", "L")
                assert e.missing == pytest.approx(lo - b if b < lo else b - hi, abs=1e-7)
    assert n > 40


@pytest.mark.parametrize("short, long", [(0.1, 0.5), (0.05, 1.0), (0.3, 0.3)])
@pytest.mark.parametrize("gap", [0.1, 0.3])
def test_the_millimetres_of_two_rods_end_to_end(short, long, gap):
    """A pin on two rods whose far ends are pulled ``gap`` too far apart: as close as they come, each lacks half of it."""
    x, y = math.sqrt(short ** 2 - 0.04 ** 2), math.sqrt(long ** 2 - 0.04 ** 2)
    lp = Loops([Joint("Pull", "slide", "", (0, 0, 0), (1, 0, 0)), Joint("x", "slide", "", (0, 0, 0), (1, 0, 0), free=True),
                Joint("y", "slide", "x", (0, 0, 0), (0, 1, 0), free=True)],
               [Rod("One", "", (0, 0, 0), "y", (x, 0.04, 0)), Rod("Two", "Pull", (x + y, 0, 0), "y", (x, 0.04, 0))])
    with pytest.raises(Unreachable) as e:
        lp.solve({"Pull": short + long + gap - (x + y)})
    assert e.value.why == "short" and e.value.missing == pytest.approx(gap / 2, rel=0.02)


def test_limits_are_kept_and_left_again():
    g = np.random.default_rng(12)
    for _ in range(25):
        th, lo, hi = float(g.uniform(0.3, 6)), -float(g.uniform(0.02, 0.4)), float(g.uniform(0.02, 0.4))
        lp, loose = Loops(*_four(0.09, 0.31, 0.2, 0.3, th, lo=lo, hi=hi)), Loops(*_four(0.09, 0.31, 0.2, 0.3, th))
        for _k in range(8):
            x = float(g.uniform(-3, 3))
            try:
                v = lp.solve({"C": x})
            except Unreachable as e:
                v, end = e.values, loose.solve({"C": x})["R"]
                assert e.why == "limit" and e.missing == pytest.approx(max(end - hi, lo - end, 0.0), abs=1e-7)
            assert lo - 2e-9 <= v["R"] <= hi + 2e-9
            assert loose.solve({"C": v["C"]})["R"] == pytest.approx(v["R"], abs=1e-7)


def test_a_saved_place_of_a_machine_that_changed_is_refused():
    """The note: ``put`` raises ``Unreachable`` when the machine changed. The coupler is 50 mm longer now."""
    J, T = _four(0.09, 0.31, 0.2, 0.3, 0.8)
    saved = Loops(J, T).solve({"C": 1.0})
    lp = Loops(J, [replace(T[0], length=0.36)])
    try:
        now = lp.put(saved)
    except Unreachable:
        return
    assert now == pytest.approx(saved, abs=1e-3), f"taken without a word, turned by {math.degrees(now['R'] - saved['R']):.1f} degrees"


# -- sizes, films, odd input -------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("scale, off", [(1e-4, 0), (1e-3, 1e3), (1, 1e5), (1e4, 0)])
def test_tiny_huge_and_far_away(scale, off):
    want = Loops(*_four(0.09, 0.31, 0.2, 0.3, 0.8)).solve({"C": 5.0})
    J, T = _four(0.09, 0.31, 0.2, 0.3, 0.8, (off, off, off), scale)
    lp = Loops(J, T)
    assert lp.solve({"C": 5.0}) == pytest.approx(want, abs=1e-6)
    assert max(lp.errors().values()) < 1e-6
    try:
        lp.solve({"C": float("nan")})
    except SetupError:
        assert lp.solve({"C": 0.0})["R"] == pytest.approx(0.0, abs=1e-6)


def test_a_small_loop_beside_one_a_hundred_metres_away():
    small, far = _four(0.09, 0.31, 0.2, 0.3, 0.8, scale=0.02, pre="a"), _four(0.09, 0.31, 0.2, 0.3, 0.8, (100, 0, 0), pre="b")
    want = Loops(*_four(0.09, 0.31, 0.2, 0.3, 0.8)).solve({"C": 5.0})
    v = Loops(small[0] + far[0], small[1] + far[1]).solve({"aC": 5.0, "bC": 5.0})
    assert v["aR"] == pytest.approx(want["R"], abs=1e-6) and v["bR"] == pytest.approx(want["R"], abs=1e-6)


def test_a_film_does_not_depend_on_who_asked_first_and_jump_agrees():
    jumped = 0
    for seed in range(1000, 1026):
        g = np.random.default_rng(seed)
        J, T = _random(g, int(g.integers(1, 5)))
        try:
            lp = Loops(J, T)
        except SetupError:
            continue
        if not lp._used:                                   # (its jump: the next test)
            continue
        wave = np.sin(np.linspace(0, g.uniform(1, 7), 24))
        rows = {n: wave * float(g.uniform(-1, 1)) for n in lp.given}
        film = lp.film(rows)
        whole = [film.at(k) for k in range(24)]
        lp.reset()
        other = lp.film(rows)
        assert other.at(23) == whole[23] and other.at(7) == whole[7]
        for k in (9, 23):
            try:
                v = lp.film(rows).jump(k)
            except MustWalk:
                continue
            jumped += 1
            assert v == pytest.approx(whole[k], abs=1e-7), (seed, k)
    assert jumped > 10


def _on_a_ship(size=1.0):
    J, T = _four(0.09, 0.31, 0.2, 0.3, 0.8, scale=size)
    return Loops([Joint("Ship", "slide", "", (0, 0, 0), (1, 0, 0)), *(replace(j, on="Ship") for j in J)], T)


@pytest.mark.parametrize("rows", [{}, {"Ship": [0.0, 1.0, 2.0]}])
def test_jump_in_a_film_that_moves_no_tie(rows):
    film = _on_a_ship().film(rows)
    k = film.frames - 1
    try:
        assert film.jump(k) == pytest.approx(film.at(k), abs=1e-9)
    except MustWalk:
        pass


def test_a_joint_that_carries_the_whole_machine_needs_no_steps():
    """A 30 mm linkage on a ship that sails 1 km: nothing in the ring moves (5 mm steps took 12 s)."""
    lp = _on_a_ship(0.1)
    _steps(lp, 2000)
    assert lp.solve({"Ship": 1000.0})["R"] == pytest.approx(0.0, abs=1e-6)


def test_a_senseless_number_does_not_hang():
    lp = Loops(*_four(0.09, 0.31, 0.2, 0.3, 0.8))
    _steps(lp, 20000)
    try:
        lp.solve({"C": 1e300})
    except (SetupError, Unreachable):
        pass
