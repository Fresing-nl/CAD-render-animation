"""Task 0689 (fix wave 14 Dec, row A of review 0667): lifting ratings – rounded corners, the basket, 4-leg sets.

Every case of the review's row A by hand (core only, no Blender; the app's side in ``test_lifting_ratings_0689_app.py``):

* slings #2 – a box whose corners are rounded (R 5 / 12 / 30 mm, 2 / 3 / 4 / 8 facets a quarter) is read as four round
  corners of that radius, never as one pipe and never as eight or twelve sharp edges: a 10 mm chain over them EN 818-6
  (R ≤ d 0.5, R > d 0.7, R > 2 d 1.0), a 7 mm thick round sling asks edge protection only on R 5;
* slings #1 – a basket's use is the MASS it lifts against factor × WLL (the factor holds the angle): case C 47.6 %, and
  a 3900 kg box at 93 % is not red;
* slings #3 – a choke angle of 119.6° is not "120° (below 120°)";
* gear #1 – 3 or 4 legs at one node are rated as the plan's C3 row rates them (the project's "3 / 4 legs" rule; two
  legs carry by default): case B of the review (5 t box, CoG 0.4 / 0.2 m off) gives the window C3's own 104 %;
* gear #2 – equal legs that set the rating are named as a group ("the 4 chain legs, two carry"), never "chain leg A"
  (the hang had left leg A slack).
"""

from __future__ import annotations

import math

import numpy as np
import pytest

from fresing_render.core import lifting as LC
from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_wrap as W
from fresing_render.core import units

from test_lifting_wrap import _tube, box_beam

G = W.G


# ---------------------------------------------------------------------------------------------------------------------
# slings #2: rounded corners

def rounded_box(rc, n, b=0.30, h=0.30, length=2.0):
    """A b x h box (m) along x whose four long edges are rounded with radius ``rc``, each quarter in ``n`` facets (the
    importer: fine ~22° → 4–5, draft ~28.6° → 4, normal ~36° → 3 a quarter). Its bottom at z = 0."""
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


def _edge_case(rc, n, sling):
    V, T, cog = rounded_box(rc, n)
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.30]), sling, node="A")
    res = W.solve([e], 800.0, cog, np.array([0.0, 0.0, 3.3]))
    assert not res.problems
    return res.paths[0], e


CASES = [(rc, n) for rc in (0.005, 0.012, 0.030) for n in (2, 3, 4, 8)]


@pytest.mark.parametrize("rc,n", CASES)
def test_a_rounded_box_reads_as_four_round_corners_of_its_radius(rc, n):
    V, T, _cog = rounded_box(rc, n)
    sec = W.section(V, T, np.array([0.0, 0.0, 0.30]))
    cs = W.corners(sec.hull)
    big = [c for c in cs if math.degrees(c.turn) > W.SHARP_TURN]
    assert len(big) == 4 and not W.is_round(cs)
    for c in big:
        assert math.degrees(c.turn) == pytest.approx(90.0, abs=0.01)
        assert c.radius == pytest.approx(rc, rel=0.01)       # chord / 2 sin(step / 2): the facets' own circle


@pytest.mark.parametrize("rc,n", CASES)
def test_a_chain_over_a_rounded_corner_follows_en_818_6(rc, n):
    d = 0.010
    hand = 0.5 if rc <= d else 0.7 if rc <= 2 * d else 1.0      # R ≤ d 0.5, R > d 0.7, R > 2 d 1.0
    path, _e = _edge_case(rc, n, W.chain_sling(10.0, 3.0))
    assert path.rating.factor == pytest.approx(0.8 * hand)          # choke 0.8 × the edge's share


@pytest.mark.parametrize("rc,n", CASES)
def test_a_textile_sling_asks_protection_only_on_an_edge_sharper_than_it_is_thick(rc, n):
    s = W.round_sling(2.0, 3.0)
    path, _e = _edge_case(rc, n, s)
    asks = any(c[0] == W.AMBER and c[1].startswith("Edge protection needed") for c in path.rating.checks)
    assert asks == (rc < s.thickness)                                # 2 t round sling: 7 mm thick under load
    assert s.thickness == pytest.approx(0.007, abs=0.0005)


def test_the_pipe_and_the_sharp_box_read_as_before():
    """The outlines with no flat side (a pipe) and with sharp corners (a box) keep their reading."""
    V, T = _tube([(-1.5, 0, 0.15), (1.5, 0, 0.15)], 0.15, 48)
    cs = W.corners(W.section(V, T, np.array([0.0, 0.0, 0.30])).hull)
    assert W.is_round(cs) and len(cs) == 1
    assert cs[0].radius == pytest.approx(0.15, rel=0.01)
    V, T, _m, _cog = box_beam(length=2.0, b=0.40, h=0.40)
    cs = W.corners(W.section(V, T, np.array([0.0, 0.0, 0.40])).hull)
    assert len(cs) == 4 and all(c.radius < 0.001 for c in cs) and not W.is_round(cs)


def test_a_chamfer_is_two_sharp_corners_not_a_round():
    """Makers: a chamfer is no round – one short edge between two flats reads as two sharp corners."""
    c = 0.020
    hull = np.array([(0, 0), (0.3, 0), (0.3, 0.3 - c), (0.3 - c, 0.3), (0, 0.3)], float)
    cs = W.corners(hull)
    sharp = [x for x in cs if abs(math.degrees(x.turn) - 45.0) < 0.1]
    assert len(sharp) == 2 and all(x.radius <= 0.001 for x in sharp)


def test_a_half_round_end_meets_its_flat_at_a_sharp_edge():
    """A D-shaped section (a half circle on a flat): the round keeps its radius, the two edges where it meets the flat
    are sharp."""
    R = 0.10
    arc = [(R * math.cos(a), R * math.sin(a)) for a in np.linspace(0.0, math.pi, 25)]
    cs = W.corners(np.array(arc, float))
    rounds = [x for x in cs if x.radius > 0.01]
    assert len(rounds) == 1 and rounds[0].radius == pytest.approx(R, rel=0.01)
    assert sum(1 for x in cs if x.radius < 0.001 and math.degrees(x.turn) > 80) == 2


# ---------------------------------------------------------------------------------------------------------------------
# slings #1: the basket counts its angle once

def _box_case(m=2000.0, length=2.0, wll=3.0):
    V, T, _m, cog = box_beam(length=2.0, b=0.40, h=0.40)
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.40]), W.web_sling(wll, length), "basket", node="A")
    return W.solve([e], m, cog, np.array([0.0, 0.0, 0.4 + length]))


def test_a_basket_carries_the_mass_it_lifts():
    """Case C: a 3 t web sling 2 m in a basket round a box 400 x 400, 2000 kg, the hook over the middle. Hand: the legs
    stand β = 30.97° (the band round the box), factor 1.4 (5° < β ≤ 45°) → 4200 kg; the basket lifts 2000 kg = 47.6 %
    (EN 1492-1 / EN 13414-1: factor × WLL is the mass). Before: 2 T / g = 2332 kg = 55.5 %."""
    res = _box_case()
    legs = res.hang.legs
    beta = max(lg.angle for lg in legs)
    assert beta == pytest.approx(30.97, abs=0.05)
    T_hand = 2000.0 * G / (2 * math.cos(math.radians(beta)))
    assert all(lg.force == pytest.approx(T_hand, rel=0.002) for lg in legs)
    assert res.paths[0].rating.factor == 1.4 and res.paths[0].rating.wll == pytest.approx(4200.0)
    assert W.carried_by("basket", legs) == pytest.approx(2000.0, rel=1e-3)
    assert W.carried_by("basket", legs) / res.paths[0].rating.wll == pytest.approx(0.476, abs=0.001)
    assert W.carried_by("choke", legs[:1]) == pytest.approx(T_hand / G)      # a choke: its leg's tension
    dicts = [{"force": lg.force, "angle": lg.angle} for lg in legs]        # the rigging's stored legs
    assert W.carried_by("basket", dicts) == pytest.approx(2000.0, rel=1e-3)


def test_a_basket_at_93_percent_is_not_red():
    """Case D: the same box at 3900 kg – 3900 / 4200 = 92.9 %: amber at most, never 'carries more than its rating', and
    Put on is not blocked. At 4300 kg (102 %) it is red."""
    res = _box_case(m=3900.0)
    assert not res.blocked
    assert not any(c[0] == W.RED for c in res.paths[0].rating.checks)
    res = _box_case(m=4300.0)
    assert res.blocked
    assert any("carries 4.30 t: more than its rating in this hitch (4.20 t)" in c[1] for c in res.paths[0].rating.checks)


# ---------------------------------------------------------------------------------------------------------------------
# slings #3: the words just below 120°

def test_a_choke_just_below_120_says_its_angle():
    units.set_current(units.METRIC_CHOICE)
    rr = W.rate_wrap(W.round_sling(2.0, 3.0), "choke", choke_angle=119.6)
    text = " ".join(c[1] for c in rr.checks)
    assert "The choke angle is 119.6° (below 120°)" in text and "is 120° (below" not in text
    assert "119.6°" in rr.words and rr.factor == pytest.approx(0.8 * 0.87)
    rr = W.rate_wrap(W.round_sling(2.0, 3.0), "choke", choke_angle=100.0)
    assert "The choke angle is 100° (below 120°)" in " ".join(c[1] for c in rr.checks)


# ---------------------------------------------------------------------------------------------------------------------
# gear #1 / #2: 3 and 4 legs as the plan's C3 row

def test_multi_factor_by_hand():
    c30, c45 = math.cos(math.radians(30)), math.cos(math.radians(45))
    assert LS.multi_factor(4, 30.0, "rigid") == pytest.approx(2 * c30)          # 1.732 < 2.1
    assert LS.multi_factor(4, 30.0, "equalised") == pytest.approx(2.1)          # 4 cos 30° = 3.46: the marking
    assert LS.multi_factor(4, 30.0, "dnv") == pytest.approx(2.1)                # 4 cos 30° / 1.25 = 2.77
    assert LS.multi_factor(3, 45.0, "dnv") == pytest.approx(3 * c45 / 1.25)     # 1.697 < 2.1
    assert LS.multi_factor(4, 50.0, "rigid") == pytest.approx(2 * math.cos(math.radians(50)))
    assert LS.multi_factor(2, 30.0, "rigid") == pytest.approx(1.4)             # 2 legs: the EN table as before
    assert LS.multi_factor(4, 61.0, "rigid") is None
    with pytest.raises(ValueError):
        LS.multi_factor(4, 30.0, "both")


def test_four_legs_are_rated_as_two_carrying_by_default():
    g = LS.template("4 legs", shackle=4.75)                    # chain 10 mm grade 8: 3.15 t a leg
    r = LS.rate(g, 30.0)
    assert r.rating == pytest.approx(2 * math.cos(math.radians(30)) * 3150.0)     # 5456 kg, was 2.1 x = 6615 kg
    assert LS.TWO_CARRY in r.words
    assert LS.rate(g, 30.0, multi="equalised").rating == pytest.approx(6615.0)
    assert LS.rate(g, 50.0, method="trig").rating == pytest.approx(2 * 3150 * math.cos(math.radians(50)))
    with pytest.raises(ValueError):
        LS.rate(g, 30.0, multi="both")


def _case_b():
    """The review's case B: a box 3.0 x 2.0 x 1.0 m, 5 t, CoG (+0.4, +0.2) m off its middle, four lift points at the top
    corners, chain legs 3.5 m (hook straight over the CoG); returns points, hook, angles."""
    pts = [(1.5, 1.0, 1.0), (-1.5, 1.0, 1.0), (-1.5, -1.0, 1.0), (1.5, -1.0, 1.0)]
    cog = (0.4, 0.2)
    far = max(math.hypot(x - cog[0], y - cog[1]) for x, y, _z in pts)
    hook = (cog[0], cog[1], 1.0 + math.sqrt(3.5 ** 2 - far ** 2))   # the longest reach takes the 3.5 m leg
    ang = [math.degrees(math.atan2(math.hypot(hook[0] - x, hook[1] - y), hook[2] - z)) for x, y, z in pts]
    return pts, hook, ang


def test_case_b_the_window_gives_c3s_use():
    """The window (``rate``'s use at the load) and the plan's C3 row (``lifting.multi_leg``, rigid) on the same geometry
    give the same leg use – 104 % at 5 t: the window is red where the sheet is red (before: 76 % green)."""
    pts, hook, ang = _case_b()
    g = LS.template("4 legs", shackle=4.75)
    legs = [n["id"] for n in g.nodes if n["kind"] == "chain"]
    angles = dict(zip(legs, ang))
    r = LS.rate(g, angles, load=5000.0)
    beta = max(ang)
    hand = 5000.0 / (2 * math.cos(math.radians(beta)) * 3150.0)    # two legs carry: (W/2) / cos β against 3.15 t
    c3 = LC.multi_leg(5000.0, pts, hook, leg_wll=3150.0, mode="rigid")
    leg_use = c3.parts[0].use                                      # the leg force against the leg's WLL
    assert c3.use == pytest.approx(leg_use)                         # … sets C3 (the assembly's marking: 76 %)
    assert hand == pytest.approx(1.04, abs=0.01)
    assert 5000.0 / r.rating == pytest.approx(hand, rel=1e-6)
    assert leg_use == pytest.approx(hand, rel=1e-3)
    assert max(r.row(x).use for x in legs) == pytest.approx(hand, rel=1e-6)
    old = LS.rate(g, angles, load=5000.0, multi="equalised")
    assert 5000.0 / old.rating == pytest.approx(5000.0 / (2.1 * 3150.0))       # 75.6 %: the old window's green


def test_equal_legs_are_named_as_a_group():
    """gear #2: equal legs set the rating – 'limited by the 4 chain legs, two carry', not 'chain leg A'."""
    g = LS.template("4 legs", shackle=10.0)                     # big shackles: the legs limit
    r = LS.rate(g, 30.0, load=5000.0)
    assert LS.weakest_words(r) == "limited by the 4 chain legs, two carry"
    r = LS.rate(g, 30.0, load=5000.0, multi="equalised")
    assert LS.weakest_words(r) == "limited by the 4 chain legs"
    small = LS.template("4 legs", shackle=1.0)                  # a small shackle limits: it is named
    w = LS.weakest_words(LS.rate(small, 30.0))
    assert w.startswith("limited by shackle")
