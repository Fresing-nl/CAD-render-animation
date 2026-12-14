"""Task 0667 (slings review) – the numbers of a sling round a part against hand calculations (core only, no Blender).

Run: cd /home/user/CAD-render-animation && PYTHONPATH=. ~/venv/bin/python -m pytest -q tasks/0667/slings/proofs/test_hand_calcs.py -s

Two invented cases per number: (A) a pipe Ø300 x 3 m, 1200 kg, two round slings 2 t x 3 m choked at x = -0.9 and +0.6
(off the balance point), hook over the CoG; (B) a choke put away from its natural place (friction holds it: a smaller
choke angle); (C) a square box 400 x 400 x 2000, one web sling 3 t x 2 m in a basket round its middle; (D) the same box
with the hitch rated near its limit (the basket use). Metric and imperial words.

The ``xfail(strict=True)`` tests are the FINDINGS: they pass when the app is fixed.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tests"))
sys.path.insert(0, ROOT)

from test_lifting_wrap import _tube, box_beam  # noqa: E402

from fresing_render.core import lifting_wrap as W  # noqa: E402
from fresing_render.core import units  # noqa: E402

G = W.G
OUT = []


def say(*a):
    OUT.append(" ".join(str(x) for x in a))
    print(*a)


# ---------------------------------------------------------------------------------------------------------------------
# A. two chokes on a pipe Ø300, off the balance point

def _pipe_case(xs=(-0.9, 0.6), m=1200.0):
    r = 0.15
    V, T = _tube([(-1.5, 0, r), (1.5, 0, r)], r, 48)
    cog = np.array([0.0, 0.0, r])
    ends = [W.End(nm, V, T, np.array([x, 0.0, 2 * r]), W.round_sling(2.0, 3.0), node=nm) for nm, x in zip("AB", xs)]
    hook = np.array([0.0, 0.0, 2 * r + 3.0])
    return W.solve(ends, m, cog, hook), m, r


def test_A_two_chokes_on_a_pipe_hand_numbers():
    res, m, r = _pipe_case()
    assert not res.problems
    s = W.round_sling(2.0, 3.0)
    # --- hand: a frictionless choke round a circle of R' = r + t/2: three pulls 120° apart; the strands leave C as
    # tangents at 60° either side of "down", so C lies d = R'/sin 60° from the centre; the loop = 2 tangents + 300° arc
    Rp = r + s.thickness / 2
    d = Rp / math.sin(math.radians(60))
    zc = r + d                                             # the choke point's height (centre at z = r)
    loop = 2 * Rp / math.tan(math.radians(60)) + math.radians(300) * Rp
    L = s.length - loop                                    # each leg: the sling's length less its loop
    half = (0.6 - (-0.9)) / 2
    mid = (-0.9 + 0.6) / 2                                 # -0.15: the hook sits over the chokes' middle (equal legs)
    zH = zc + math.sqrt(L * L - half * half)               # hook in the pipe's frame
    tilt = math.degrees(math.atan2(abs(mid), zH - r))      # the CoG must hang straight under the hook
    # leg directions in the pipe's frame, turned by the tilt into the world, then statics T1 d1 + T2 d2 = (0, m g)
    v = np.array([mid, zH - r])                            # CoG -> hook in the pipe's frame: vertical once hung
    for sgn in (1.0, -1.0):
        th = sgn * math.radians(tilt)
        Rm = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
        if abs((Rm @ v)[0]) < 1e-9:
            break
    dA = Rm @ np.array([half, zH - zc]) / L                # leg A: from its choke (x = -0.9) up to the hook
    dB = Rm @ np.array([-half, zH - zc]) / L
    TA, TB = np.linalg.solve(np.array([[dA[0], dB[0]], [dA[1], dB[1]]]), [0.0, m * G])
    betaA, betaB = (math.degrees(math.acos(dA[1])), math.degrees(math.acos(dB[1])))
    app = {lg.name: lg for lg in res.hang.legs}
    rows = [
        ("tilt °", res.hang.tilts[0], tilt),
        ("leg A angle to vertical °", app["A"].angle, betaA),
        ("leg B angle to vertical °", app["B"].angle, betaB),
        ("leg A tension kN", app["A"].force / 1000, TA / 1000),
        ("leg B tension kN", app["B"].force / 1000, TB / 1000),
        ("choke angle A °", res.paths[0].choke["angle"], 120.0),
        ("factor A (0.8 x share 1.0)", res.paths[0].rating.factor, 0.8 * 1.0),
        ("WLL A in choke kg", res.paths[0].rating.wll, 0.8 * 2000.0),
        ("use A % (carried / WLL)", 100 * app["A"].force / G / res.paths[0].rating.wll, 100 * TA / G / 1600.0),
        ("use B % (carried / WLL)", 100 * app["B"].force / G / res.paths[1].rating.wll, 100 * TB / G / 1600.0),
    ]
    for name, got, hand in rows:
        say(f"A | {name} | app {got:.4f} | hand {hand:.4f}")
    assert res.hang.tilts[0] == pytest.approx(tilt, abs=0.05)
    assert app["A"].force == pytest.approx(TA, rel=0.005) and app["B"].force == pytest.approx(TB, rel=0.005)
    assert res.paths[0].rating.wll == pytest.approx(1600.0)
    # the words, metric and imperial
    units.set_current(units.METRIC_CHOICE)
    w_m = res.paths[0].rating.words
    say("A | words metric |", w_m, "|", [c[1] for c in res.paths[0].rating.checks])
    assert w_m == "choke 0.8 × 2 t = 1.60 t"
    units.set_current(units.IMPERIAL_CHOICE)
    try:
        r2, _m, _r = _pipe_case()
        w_i = r2.paths[0].rating.words
        say("A | words imperial |", w_i, "|", [c[1] for c in r2.paths[0].rating.checks])
        assert "lb" in w_i and " t" not in w_i.replace("× ", "")
        assert round(1600 / 0.45359237) == 3527
    finally:
        units.set_current(units.METRIC_CHOICE)


# ---------------------------------------------------------------------------------------------------------------------
# B. a choke put away from its natural place: a smaller angle, the ASME share

def test_B0_a_choke_put_aside_on_a_hook_hang_rolls_back_to_120():
    """Reachability: with one hook the load turns until the choke lies on top again (0602's open point) – the ASME
    share below 120° is never reached through Put on / Hang (no spreader for wraps yet), so B is checked on
    ``rate_wrap`` itself."""
    r = 0.15
    V, T = _tube([(-1.5, 0, r), (1.5, 0, r)], r, 48)
    for at in (150.0, 200.0):
        e = W.End("A", V, T, np.array([0.0, 0.0, 2 * r]), W.round_sling(2.0, 3.0), choke_at=at, node="A")
        res = W.solve([e], 600.0, np.array([0.0, 0.0, r]), np.array([0.0, 0.0, 3.3]))
        say(f"B0 choke put at {at:g}° | angle as hung {res.paths[0].choke['angle']:.2f}° | factor "
            f"{res.paths[0].rating.factor}")
        assert res.paths[0].choke["angle"] == pytest.approx(120.0, abs=0.01)


@pytest.mark.parametrize("ang,share", [(100.0, 0.87), (75.0, 0.74)])
def test_B_choke_angle_share_hand(ang, share):
    s = W.round_sling(3.0, 3.0)
    rr = W.rate_wrap(s, "choke", choke_angle=ang, carried=1500.0)
    say(f"B | choke angle {ang:g}° | app factor {rr.factor:.4f} WLL {rr.wll:.0f} kg | hand 0.8 x {share} = "
        f"{0.8 * share:.4f}, {0.8 * share * 3000:.0f} kg | use app {1500 / rr.wll:.1%} hand {1500 / (0.8 * share * 3000):.1%}"
        f" | {rr.words}")
    assert rr.factor == pytest.approx(0.8 * share) and rr.wll == pytest.approx(0.8 * share * 3000.0)


@pytest.mark.xfail(strict=True, reason="FINDING K1: an angle just under 120° prints as '120° (below 120°)'")
def test_B_words_just_below_120():
    rr = W.rate_wrap(W.round_sling(2.0, 3.0), "choke", choke_angle=119.6)
    words = [c[1] for c in rr.checks]
    say("B | 119.6° |", rr.factor, words)
    assert not any("is 120° (below 120°)" in w for w in words)


# ---------------------------------------------------------------------------------------------------------------------
# C. a web sling in a basket round a square box 400 x 400 x 2000 (sharp corners), hook over the CoG

def _box_case(m=2000.0, length=2.0, pads=False, wll=3.0):
    V, T, _m, cog = box_beam(length=2.0, b=0.40, h=0.40)
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.40]), W.web_sling(wll, length), "basket", pads=pads, node="A")
    return W.solve([e], m, cog, np.array([0.0, 0.0, 0.4 + length])), cog


def test_C_basket_round_a_box_hand_numbers_and_pads():
    res, cog = _box_case()
    assert not res.problems
    s = W.web_sling(3.0, 2.0)
    legs = res.hang.legs
    beta = max(lg.angle for lg in legs)
    # hand: the band runs round the bottom and up both sides; it leaves at the top corners (hull grown by t/2)
    o = s.thickness / 2
    # unknowns β, leg: the leg leaves the top corner's round (radius t/2) as its tangent and meets the hook over the
    # middle; the band = bottom + 2 sides + 2 bottom quarter rounds + 2 top rounds of β + 2 legs
    lo, hi = 1.0, 80.0
    for _ in range(80):
        b = 0.5 * (lo + hi)
        br = math.radians(b)
        leg = (s.length - (0.4 + 2 * 0.4 + math.pi * o + 2 * br * o)) / 2
        if leg * math.sin(br) > 0.2 + o * math.cos(br):
            hi = b
        else:
            lo = b
    beta_h = 0.5 * (lo + hi)
    T_h = 2000.0 * G / (2 * math.cos(math.radians(beta_h)))
    f_h = 2.0 if beta_h <= 5 else 1.4 if beta_h <= 45 else 1.0
    wll_h = f_h * 3000.0
    use_right = 2000.0 / wll_h                         # EN 13414-1 / EN 1492: M x WLL is the MASS the hitch may lift
    carried_app = sum(lg.force for lg in legs) / G     # what lifting_wrap.solve hands rate_wrap as "carried"
    use_app = carried_app / res.paths[0].rating.wll    # lifting_rig._wrap_results: use = carried / wll
    rows = [
        ("leg angle β °", beta, beta_h),
        ("leg tension kN", legs[0].force / 1000, T_h / 1000),
        ("basket factor", res.paths[0].rating.factor, f_h),
        ("WLL in basket kg", res.paths[0].rating.wll, wll_h),
        ("carried kg (the hitch's load)", carried_app, 2000.0),
        ("use %", 100 * use_app, 100 * use_right),
    ]
    for name, got, hand in rows:
        say(f"C | {name} | app {got:.3f} | hand {hand:.3f}")
    say("C | checks without pads |", res.paths[0].rating.checks)
    assert beta == pytest.approx(beta_h, abs=0.15)
    assert res.paths[0].rating.factor == f_h
    assert any(c[0] == W.AMBER and c[1].startswith("Edge protection needed") for c in res.paths[0].rating.checks)
    res2, _c = _box_case(pads=True)
    say("C | checks with pads |", res2.paths[0].rating.checks)
    assert any(c[0] == W.OK and c[1].startswith("Edge protection on the") for c in res2.paths[0].rating.checks)
    units.set_current(units.IMPERIAL_CHOICE)
    try:
        r3, _c = _box_case()
        say("C | imperial |", r3.paths[0].rating.words, "|", [c[1] for c in r3.paths[0].rating.checks])
    finally:
        units.set_current(units.METRIC_CHOICE)


@pytest.mark.xfail(strict=True, reason="FINDING W1: a basket's use counts the legs' tension sum against a factor that "
                                       "already holds the angle (1.4 = 2 cos 45°) – the angle is counted twice")
def test_D_basket_use_is_the_mass_against_the_basket_rating():
    res, _cog = _box_case()
    p = res.paths[0]
    carried_app = sum(lg.force for lg in res.hang.legs) / G
    assert carried_app == pytest.approx(2000.0, rel=0.01)          # the hitch lifts 2000 kg


@pytest.mark.xfail(strict=True, reason="FINDING W1: a basket within its rating (use 93 % by the standard) is refused red "
                                       "– 'carries more than its rating' – and Put on the load is blocked")
def test_D_a_basket_at_93_percent_is_not_red():
    # 3 t web sling, factor 1.4 -> 4200 kg; a 3900 kg box is 93 % of it
    res, _cog = _box_case(m=3900.0)
    p = res.paths[0]
    beta = max(lg.angle for lg in res.hang.legs)
    say(f"D | box 3900 kg, β {beta:.1f}°, factor {p.rating.factor}, WLL {p.rating.wll:.0f} kg, mass / WLL "
        f"{3900 / p.rating.wll:.1%}, app carried {sum(lg.force for lg in res.hang.legs) / G:.0f} kg, checks "
        f"{p.rating.checks}, blocked {res.blocked}")
    assert not res.blocked


# ---------------------------------------------------------------------------------------------------------------------
# E. the edge checks (the sling's "minimum bend" rules): textile – an edge sharper than the sling is thick; chain –
# EN 818-6 R > 2d 1.0, R > d 0.7, R <= d 0.5. Wire rope round a part (where D/d would apply) is refused.

def _rounded_box(rc, b=0.30, h=0.30, length=2.0, n=8):
    prof = []
    for cx, cy, a0 in ((b / 2 - rc, -h / 2 + rc, -90), (b / 2 - rc, h / 2 - rc, 0), (-b / 2 + rc, h / 2 - rc, 90),
                       (-b / 2 + rc, -h / 2 + rc, 180)):
        for k in range(n + 1):
            a = math.radians(a0 + 90.0 * k / n)
            prof.append((cx + rc * math.cos(a), cy + rc * math.sin(a)))
    k = len(prof)
    V = np.array([(x, y, z + h / 2) for x in (-length / 2, length / 2) for y, z in prof])
    F = []
    for i in range(k):
        j = (i + 1) % k
        F += [(i, j, k + j), (i, k + j, k + i)]
    for i in range(1, k - 1):
        F.append((0, i + 1, i))
        F.append((k, k + i, k + i + 1))
    return V, np.array(F), np.array([0.0, 0.0, h / 2])


def _edge_case(rc, n, sl):
    V, T, cog = _rounded_box(rc, n=n)
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.30]), sl, node="A")
    res = W.solve([e], 800.0, cog, np.array([0.0, 0.0, 3.3]))
    return res.paths[0], e


def test_E_edge_table():
    """The table of the review: a 300 x 300 box whose four corners are rounded (radius rc), each quarter in n facets
    (the importer: draft ~28.6° -> 4, normal ~36° -> 3, fine ~22° -> 5 facets a quarter)."""
    for rc in (0.005, 0.012, 0.030):
        for n in (2, 3, 4, 8):
            ch, e = _edge_case(rc, n, W.chain_sling(10.0, 3.0))
            rs, _e = _edge_case(rc, n, W.round_sling(2.0, 3.0))
            hand_c = 0.5 if rc <= 0.010 else 0.7 if rc <= 0.020 else 1.0
            hand_t = "amber" if rc < 0.007 else "none"
            got_t = "amber" if any("Edge protection needed" in c[1] for c in rs.rating.checks) else "none"
            read = ", ".join(f"{math.degrees(c.turn):.0f}°/R{c.radius * 1000:.1f}" for c in e.edges[:3])
            say(f"E | R {rc * 1000:g} mm, {n} facets a quarter ({90 / n:.1f}°) | read as: {len(e.edges)} corners "
                f"[{read}{' …' if len(e.edges) > 3 else ''}] round={W.is_round(e.edges)} | chain 10 mm: app "
                f"{ch.rating.factor / 0.8:.2f} hand {hand_c} | round sling 7 mm: app {got_t} hand {hand_t} | basket "
                f"words: {'single basket' in ' '.join(c[1] for c in W.rate_wrap(W.round_sling(2.0, 3.0), 'basket', round_load=W.is_round(e.edges)).checks)}")


@pytest.mark.xfail(strict=True, reason="FINDING W2: a box whose corners are all rounded and finely faceted reads as ONE "
                                       "round part (R ~190 mm): no edge share for a chain over R 12 mm (EN 818-6: 0.7)")
def test_E_chain_over_a_12_mm_round_corner_is_rated_0_7():
    ch, e = _edge_case(0.012, 4, W.chain_sling(10.0, 3.0))
    assert ch.rating.factor == pytest.approx(0.8 * 0.7)


@pytest.mark.xfail(strict=True, reason="FINDING W2: a 5 mm round edge under a 7 mm thick round sling asks no edge "
                                       "protection when the box's corners are all rounded")
def test_E_textile_on_a_5_mm_round_edge_needs_protection():
    rs, e = _edge_case(0.005, 4, W.round_sling(2.0, 3.0))
    assert any("Edge protection needed" in c[1] for c in rs.rating.checks)
