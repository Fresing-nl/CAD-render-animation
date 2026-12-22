"""Step 6 of 0808: rods keep their length, blade angles against the formulas, a cycle ends where it began, no jump."""
import json
import math
import os
from pathlib import Path

import numpy as np
import pytest

import closed
from bodies import Bodies
from loops import Ball, Joint, Loops, OnLine, Rod, SetupError, Unreachable, leg_lengths, swash

GEO = json.loads((Path(os.environ.get("MODELS_0808", "/root/work0808/models")) / "geo.json").read_text())
G = GEO["swash"]
MM = 1000.0


def test_rods_keep_their_length_over_a_full_turn():
    lp = swash(G)
    lp.solve({"Height": 0.02, "Tilt X": math.radians(7), "Tilt Y": math.radians(-4)})
    worst = 0.0
    for k in range(1, 361):
        lp.solve({"Rotor": math.radians(k)})
        worst = max(worst, max(lp.errors().values()))
    assert worst * MM < 1e-6                                    # asked: 0.01 mm


def test_blade_angle_is_the_exact_formula():
    rng = np.random.default_rng(808)
    lp = swash(G)
    for _ in range(60):
        want = {"Height": rng.uniform(-.04, .04), "Tilt X": rng.uniform(-.17, .17), "Tilt Y": rng.uniform(-.17, .17),
                "Rotor": rng.uniform(-9, 9)}
        got = lp.solve(want)
        ref = closed.swash(G, want["Height"], want["Tilt X"], want["Tilt Y"], want["Rotor"])
        for n, v in ref.items():
            assert abs(math.remainder(got[n] - float(v[0]), 2 * math.pi)) < 1e-9, n


def test_blade_angle_against_the_textbook():
    """First order: right for small moves, and the difference shrinks with the square of the move."""
    ps = np.radians(np.arange(0, 360, 3.0))
    err = []
    for s in (1.0, 0.5, 0.25):
        h, tx, ty = 0.01 * s, math.radians(4) * s, math.radians(2) * s
        exact = closed.swash(G, h, tx, ty, ps)["Blade 1"]
        err.append(np.degrees(np.abs(exact - closed.textbook_blade(G, 0, h, tx, ty, ps)).max()))
    print("textbook differs by (deg)", err)
    assert err[2] < 0.05 and 3.0 < err[0] / err[1] < 5.0 and 3.0 < err[1] / err[2] < 5.0


def test_all_blades_together_then_once_per_turn():
    lp = swash(G)
    v = lp.solve({"Height": 0.03})
    b = [v[f"Blade {k}"] for k in range(1, 5)]
    assert max(b) - min(b) < 1e-12 and math.degrees(b[0]) > 10
    ps = np.radians(np.arange(0, 360, 5.0))
    a = closed.swash(G, 0.0, math.radians(3), 0.0, ps)["Blade 1"]
    F = np.abs(np.fft.rfft(a))
    assert F[1] > 25 * F[2:].max()                              # one up and one down per turn


def test_a_cycle_ends_where_it_began():
    lp = swash(G)
    lp.solve({"Height": 0.02, "Tilt X": 0.1})
    start = dict(lp.v)
    for k in range(1, 241):
        a = 2 * math.pi * k / 240
        lp.solve({"Rotor": a, "Height": 0.02 + 0.02 * math.sin(a), "Tilt X": 0.1 * math.cos(a), "Tilt Y": 0.1 * math.sin(2 * a)})
    for n, v in start.items():
        assert abs(math.remainder(lp.v[n] - v, 2 * math.pi)) < 1e-9, n


def test_big_steps_give_the_same_as_small_ones():
    a, b = swash(G), swash(G)
    want = {"Height": 0.035, "Tilt X": 0.14, "Tilt Y": -0.12, "Rotor": 14.0}
    a.solve(want)
    for k in range(1, 801):
        b.solve({n: v * k / 800 for n, v in want.items()})
    assert max(abs(a.v[n] - b.v[n]) for n in a.v) < 1e-9


def test_out_of_reach_is_refused_in_words_and_stays():
    lp = swash(G)
    lp.solve({"Rotor": 0.7})
    with pytest.raises(Unreachable) as e:
        lp.solve({"Height": 0.25})
    print(e.value)
    assert "Pitch link" in str(e.value) or "Scissor" in str(e.value)
    assert max(lp.errors().values()) < 1e-10                    # the last good place, still closed
    lp.solve({"Height": 0.0})                                   # and back: the same assembly as the CAD
    for n, v in lp.v.items():
        want = 0.7 if n in ("Rotor", "Ring turn") else 0.0
        assert abs(v - want) < 1e-8, n


def fourbar3d(crank=0.1, rod=0.3, rocker=0.25):
    """A crank about x, a rocker about z, a rod with ball ends between them: a real 3D loop."""
    J = [Joint("Crank", "turn", "", (0, 0, 0), (1, 0, 0)), Joint("Rocker", "turn", "", (.2, .2, 0), (0, 0, 1), free=True)]
    pb = np.array([.2 + rocker * math.cos(2.0), .2 + rocker * math.sin(2.0), 0])
    return Loops(J, [Rod("Rod", "Crank", (0, 0, crank), "Rocker", tuple(pb))])


def test_never_the_other_assembly():
    """Every accepted place can be walked back to the CAD place; the refused ones stay before the dead point."""
    rng = np.random.default_rng(1)
    refused = n = 0
    for _ in range(80):
        try:
            lp = fourbar3d(rng.uniform(.05, .3), rocker=rng.uniform(.1, .3))
        except SetupError:
            continue
        n += 1
        ok = 0.0
        try:
            for k in range(1, 37):
                lp.solve({"Crank": math.radians(10 * k)})
                ok = math.radians(10 * k)
        except Unreachable:
            refused += 1
        assert lp.errors()["Rod"] < 1e-10
        lp.solve({"Crank": 0.0})
        assert abs(math.remainder(lp.v["Rocker"], 2 * math.pi)) < 1e-7, ok
    print(f"{n} mechanisms, {refused} stopped at a dead point")
    assert refused > 5 and n - refused > 5


def test_universal_joint():
    """Two forks and a cross: the cross as two worked-out turns, against tan(out) = tan(in) / cos(beta)."""
    beta = math.radians(30)
    ax2 = np.array([math.cos(beta), 0, math.sin(beta)])
    J = [Joint("In", "turn", "", (0, 0, 0), (1, 0, 0)), Joint("Cross", "turn", "In", (0, 0, 0), (0, 1, 0), free=True),
         Joint("Out", "turn", "", (0, 0, 0), tuple(ax2), free=True)]
    e2 = np.cross(ax2, (0, 1, 0))                                # the output fork's pin: a point on it stays on the cross's
    lp = Loops(J, [OnLine("Output fork", "Out", "Cross", tuple(e2), tuple(e2))])
    for d in range(5, 725, 5):
        lp.solve({"In": math.radians(d)})
        ref = math.atan2(math.sin(math.radians(d)), math.cos(math.radians(d)) / math.cos(beta)), \
            math.atan2(math.sin(math.radians(d)), math.cos(math.radians(d)) * math.cos(beta))
        assert min(abs(math.remainder(lp.v["Out"] - r, 2 * math.pi)) for r in ref) < 1e-8, d


def test_too_few_and_too_many_in_words():
    J = [Joint("A", "turn", "", (0, 0, 0), (0, 0, 1)), Joint("B", "turn", "", (1, 0, 0), (0, 0, 1), free=True),
         Joint("C", "turn", "B", (1, 1, 0), (0, 0, 1), free=True)]
    with pytest.raises(SetupError, match="'C'|'B'"):
        Loops(J, [Rod("R", "A", (0, 1, 0), "B", (1, 1, 0))])
    with pytest.raises(SetupError, match="Too much"):
        Loops(J[:2], [Rod("R", "A", (0, 1, 0), "B", (1, 1, 0)), Rod("R2", "A", (0, .5, 0), "B", (1, .5, 0))])


def test_platform_on_six_cylinders():
    g = GEO["gangway"]
    A, B, c = (1e-3 * np.asarray(g[k]) for k in ("A", "B", "centre"))
    R0 = leg_lengths(A, B, np.eye(3), np.zeros(3), c)
    assert np.allclose(R0, np.linalg.norm(A - B, axis=1), atol=1e-12) and np.ptp(R0) < 1e-9


def test_the_other_solver_gives_the_same():
    lp = swash(G)
    bd = Bodies(lp)
    for k in range(1, 25):
        lp.solve({"Rotor": 0.05 * k, "Tilt X": 0.005 * k, "Height": 0.001 * k})
        bd.solve(lp.v)
        P = lp.places()
        for n in lp.order:
            assert np.abs(P[n][0] - bd.P[n][0]).max() < 1e-8 and np.abs(P[n][1] - bd.P[n][1]).max() < 1e-8, n


def test_ball_joint_kind_is_used():
    assert any(isinstance(t, Ball) for t in swash(G).ties)
