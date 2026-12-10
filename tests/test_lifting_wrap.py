"""Task 0602 (Lifting W1, study 0504): slings round a part – the section, the corners, the hitches, the rating and its
words, the hang with the wraps, the WrapPath handed to the drawing (tasks/0602/WRAP-PATH.md). The test loads are made
here from numbers (the study's pipe, box beam and pipe spool), nothing of any real lift."""

import json
import math
import time

import numpy as np
import pytest

from fresing_render.core import lifting_gear as LG
from fresing_render.core import lifting_hang as HG
from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_wrap as W


# ---------------------------------------------------------------------------------------------------------------------
# Test loads (the study's tasks/0504/models.py)

def _tube(path, r, n=48):
    P = np.asarray(path, float)
    T = np.gradient(P, axis=0)
    T /= np.linalg.norm(T, axis=1)[:, None]
    ref = np.array([0.0, 0.0, 1.0]) if abs(T[0][2]) < 0.9 else np.array([1.0, 0.0, 0.0])
    N = [np.cross(T[0], ref)]
    N[0] /= np.linalg.norm(N[0])
    for i in range(1, len(P)):
        v = N[-1] - T[i] * float(N[-1] @ T[i])
        N.append(v / np.linalg.norm(v))
    N = np.array(N)
    B = np.cross(T, N)
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    V = (P[:, None, :] + r * (np.cos(a)[None, :, None] * N[:, None, :] + np.sin(a)[None, :, None] * B[:, None, :]))
    V = V.reshape(-1, 3)
    F = []
    m = len(P)
    for i in range(m - 1):
        for k in range(n):
            a0, a1 = i * n + k, i * n + (k + 1) % n
            F += [(a0, a1, a1 + n), (a0, a1 + n, a0 + n)]
    V = np.vstack([V, P[0], P[-1]])
    c0, c1 = len(V) - 2, len(V) - 1
    for k in range(n):
        F.append((c0, (k + 1) % n, k))
        F.append((c1, (m - 1) * n + k, (m - 1) * n + (k + 1) % n))
    return V, np.array(F)


def _join(*parts):
    V, F, off = [], [], 0
    for v, f in parts:
        V.append(v)
        F.append(f + off)
        off += len(v)
    return np.vstack(V), np.vstack(F)


def pipe(length=3.0, od=0.610):
    """A pipe along x, its middle at the origin, its bottom on z = 0."""
    r = od / 2
    V, T = _tube([(-length / 2, 0, r), (length / 2, 0, r)], r)
    return V, T, 186.0 * length, np.array([0.0, 0.0, r])


def box_beam(length=5.0, b=0.40, h=0.30, chamfer=0.0):
    hb, hh, c = b / 2, h / 2, chamfer
    if c > 0:
        prof = [(-hb + c, -hh), (hb - c, -hh), (hb, -hh + c), (hb, hh - c), (hb - c, hh), (-hb + c, hh),
                (-hb, hh - c), (-hb, -hh + c)]
    else:
        prof = [(-hb, -hh), (hb, -hh), (hb, hh), (-hb, hh)]
    k = len(prof)
    V = np.array([(x, y, zz + hh) for x in (-length / 2, length / 2) for y, zz in prof])
    F = []
    for i in range(k):
        j = (i + 1) % k
        F += [(i, j, k + j), (i, k + j, k + i)]
    for i in range(1, k - 1):
        F.append((0, i + 1, i))
        F.append((k, k + i, k + i + 1))
    return V, np.array(F), 2100.0, np.array([0.0, 0.0, hh])


def spool(od=0.406, run=5.0, leg=2.2, bend_r=0.61, flange_od=0.60, flange_t=0.05, n=40):
    """A run along x, a 90° bend and a leg along +y, flanges at both ends, lying flat."""
    r = od / 2
    pts = [(-run / 2, 0.0, r), (run / 2 - bend_r, 0.0, r)]
    for k in range(1, 13):
        t = (math.pi / 2) * k / 12
        pts.append((run / 2 - bend_r + bend_r * math.sin(t), bend_r - bend_r * math.cos(t), r))
    pts.append((run / 2, leg, r))
    P = []
    for a, b in zip(pts, pts[1:]):
        a, b = np.array(a), np.array(b)
        m = max(1, int(np.linalg.norm(b - a) / 0.25))
        P += [a + (b - a) * i / m for i in range(m)]
    P.append(np.array(pts[-1]))
    V, T = _join(_tube(P, r, n), _tube([(-run / 2 - flange_t, 0, r), (-run / 2 + 0.002, 0, r)], flange_od / 2, n),
                 _tube([(run / 2, leg - 0.002, r), (run / 2, leg + flange_t, r)], flange_od / 2, n))
    V[:, 2] += flange_od / 2 - r
    L = run - bend_r + math.pi / 2 * bend_r + leg - bend_r
    cx = ((run - bend_r) * (-bend_r / 2) + (math.pi / 2 * bend_r) * (run / 2 - 0.36 * bend_r)
          + (leg - bend_r) * (run / 2)) / L
    cy = ((math.pi / 2 * bend_r) * (0.36 * bend_r) + (leg - bend_r) * (bend_r + (leg - bend_r) / 2)) / L
    return V, T, L * 120.0 + 190.0, np.array([cx, cy, flange_od / 2])


def pipe_curve(r=0.004):
    V, T, _m, _c = pipe()
    sec = W.section(V, T, [0, 0, 0.61])
    return sec, W.Curve(sec.hull, r)


def vertical_sum(res):
    """The legs' pull straight up, N."""
    out = 0.0
    for lg in res.hang.legs:
        d = np.asarray(lg.top, float) - np.asarray(lg.bottom, float)
        out += lg.force * d[2] / np.linalg.norm(d)
    return out


def all_words(res):
    out = list(res.problems) + list(res.notes)
    for p in res.paths:
        out += [p.rating.words] + [c[1] for c in p.rating.checks]
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Sizes

def test_round_sling_lies_as_two_strands_side_by_side():
    s = W.round_sling(2.0, 3.0)
    assert s.kind == "round_sling" and s.strands == 2
    assert s.lay_width == pytest.approx(2 * s.strand_width)
    assert 0.04 <= s.strand_width <= 0.06 and 0.005 <= s.thickness <= 0.009
    assert s.colour == "green" and s.wll == 2000.0
    assert W.round_sling(1.0, 2.0).colour == "violet" and W.round_sling(10.0, 2.0).colour == "orange"
    lay = LG.round_sling_lay(5.0)
    assert lay["strand_width"] == pytest.approx(0.075) and lay["thickness"] == pytest.approx(0.010)


def test_web_sling_is_one_band_30_mm_a_tonne():
    for t, w in ((1, 0.030), (2, 0.060), (3, 0.090), (5, 0.150)):
        s = W.web_sling(t, 3.0)
        assert s.strands == 1 and s.lay_width == pytest.approx(w) and s.strand_width == pytest.approx(w)
    s = W.web_sling(2, 3.0)
    assert s.thickness == pytest.approx(0.006) and s.colour == "green" and s.eye >= 0.25
    assert W.web_sling(3, 3.0).colour == "yellow"
    assert LG.web_sling_sizes(4)["colour"] == "grey"
    assert LG.MODES_WEB == {"straight": 1.0, "choke": 0.8, "basket": 2.0}


def test_chain_sling_takes_its_grade_8_wll_and_link_width():
    s = W.chain_sling(10, 2.0)
    assert s.wll == pytest.approx(LG.chain_wll(10, 8) * 1000) and s.diameter == pytest.approx(0.010)
    assert s.lay_width == pytest.approx(0.0335)
    with pytest.raises(W.WrapError):
        W.chain_sling(11.5, 2.0)


def test_sling_of_reads_a_set_node_and_refuses_a_wire_rope():
    s = W.sling_of({"id": "n1", "kind": "web_sling", "wll": 3, "length": 4.0})
    assert s.kind == "web_sling" and s.wll == 3000 and s.length == 4.0 and s.lay_width == pytest.approx(0.09)
    s = W.sling_of({"id": "n1", "kind": "round_sling", "wll": 2, "length": 3.0, "width": 40, "thickness": 5})
    assert s.strand_width == pytest.approx(0.040) and s.lay_width == pytest.approx(0.080)
    assert s.thickness == pytest.approx(0.005)
    s = W.sling_of({"id": "n1", "kind": "chain", "grade": 8, "diameter": 10, "length": 2.0})
    assert s.kind == "chain" and s.diameter == pytest.approx(0.010)
    with pytest.raises(W.WrapError, match="wire rope sling round a part is not offered yet"):
        W.sling_of({"id": "n1", "kind": "wire", "diameter": 12, "length": 2.0})
    with pytest.raises(W.WrapError, match="does not go round a part"):
        W.sling_of({"id": "n1", "kind": "shackle", "wll": 2})


# ---------------------------------------------------------------------------------------------------------------------
# The section, the axis, the corners

def test_the_section_is_only_round_the_spot_on_the_part():
    a, b = pipe(), pipe()
    bv = b[0].copy()
    bv[:, 1] += 0.8                                    # a second pipe 0.8 m beside it, in the same mesh
    V, T = _join((a[0], a[1]), (bv, b[1]))
    sec = W.section(V, T, [0, 0, 0.61])
    assert len(sec.loops) == 1
    assert np.ptp(sec.hull, axis=0) == pytest.approx([0.61, 0.61], abs=0.005)
    with pytest.raises(W.WrapError, match="pick the spot on the part"):
        W.section(*pipe()[:2], [3.0, 0, 0.3], axis=[1, 0, 0])


def test_the_pipe_is_one_round_of_its_radius():
    V, T, _m, _c = pipe()
    axis, how = W.axis_at(V, T, [0, 0, 0.61])
    assert abs(axis[0]) == pytest.approx(1.0, abs=1e-6) and how.startswith("faces within")
    cs = W.corners(W.section(V, T, [0, 0, 0.61]).hull)
    assert len(cs) == 1 and W.is_round(cs)
    assert math.degrees(cs[0].turn) == pytest.approx(360.0)
    assert cs[0].radius == pytest.approx(0.305, abs=0.002)


def test_a_box_beam_has_four_sharp_corners_and_a_chamfer_counts_as_sharp():
    V, T, _m, _c = box_beam()
    cs = W.corners(W.section(V, T, [0, 0, 0.30]).hull)
    assert len(cs) == 4 and not W.is_round(cs)
    assert all(math.degrees(c.turn) == pytest.approx(90.0) and c.radius <= 0.001 for c in cs)
    V, T, _m, _c = box_beam(chamfer=0.01)
    cs = W.corners(W.section(V, T, [0, 0, 0.30]).hull)
    assert len(cs) == 8                                 # a chamfer is two edges, never a round (makers)
    assert all(math.degrees(c.turn) == pytest.approx(45.0) and c.radius <= 0.001 for c in cs)


def test_a_rounded_corner_reads_its_radius():
    a = np.linspace(0, math.pi / 2, 10)
    R = 0.05
    arc = np.c_[0.2 + R * np.cos(a), 0.2 + R * np.sin(a)]
    hull = W.hull2d(np.vstack([[[-0.25, -0.25], [0.25, -0.25]], arc, [[-0.25, 0.25]]]))
    cs = W.corners(hull)
    big = [c for c in cs if c.radius > 0.01]
    assert len(big) == 1 and big[0].radius == pytest.approx(R, rel=0.1)
    assert math.degrees(big[0].turn) == pytest.approx(90.0, abs=6.0)


def test_the_spools_axis_follows_the_bend():
    V, T, _m, _c = spool()
    a, _ = W.axis_at(V, T, [-1.7, 0, 0.503])
    assert abs(a[0]) > 0.999
    a, _ = W.axis_at(V, T, [2.5, 1.55, 0.503])
    assert abs(a[1]) > 0.999
    for sp in ([-1.7, 0, 0.503], [2.5, 1.55, 0.503]):
        assert float(np.ptp(W.section(V, T, sp).hull[:, 0])) == pytest.approx(0.406, abs=0.005)


def test_a_given_axis_wins_and_the_turn_tips_the_plane():
    V, T, _m, _c = pipe()
    sec = W.section(V, T, [0, 0, 0.61], axis=[1, 0, 0])
    assert sec.how == "given"
    e1, e2, n = W.plane_frame([1, 0, 0], 20.0)
    assert np.cross(e1, e2) == pytest.approx(n)
    assert math.degrees(math.acos(abs(n[0]))) == pytest.approx(20.0, abs=1e-6)


def test_spot_distance_says_when_the_part_changed():
    V, T, _m, _c = pipe()
    assert W.spot_distance(V, T, [0, 0, 0.61]) < 0.001
    assert W.spot_distance(V, T, [0, 0, 0.70]) > W.CHANGED
    assert W.spot_words("A") == (W.AMBER, "The part changed where sling A goes round it – pick the spot again.")
    assert W.spot_words("A", gone=True)[0] == W.RED
    assert "no longer in the model" in W.spot_words("A", gone=True)[1]


# ---------------------------------------------------------------------------------------------------------------------
# Hitches in the plane

@pytest.mark.parametrize("mu", [0.0, 0.15, 0.3])
def test_a_choke_takes_120_degrees_where_it_balances(mu):
    sec, cur = pipe_curve()
    top = cur.P.mean(axis=0) + [0.0, 5.0]
    w = W.choke(cur, top, None, mu)
    assert w.choke_angle == pytest.approx(120.0, abs=0.5)
    assert w.k == pytest.approx(1.0, abs=0.01)
    assert w.wrap_angle == pytest.approx(300.0, abs=1.0)
    assert w.natural and w.slid == 0.0


def test_a_choke_put_away_holds_by_friction_or_slides():
    sec, cur = pipe_curve()
    top = cur.P.mean(axis=0) + [0.0, 5.0]
    held = W.choke(cur, top, 45.0, mu=0.25)
    assert held.slid == 0.0 and held.psi == pytest.approx(45.0)
    assert held.choke_angle < 90.0
    a = math.radians(held.wrap_angle)                  # capstan: the eye's pull within e^(±μα) of the leg's
    assert math.exp(-0.25 * a) <= held.k <= math.exp(0.25 * a)
    slid = W.choke(cur, top, 45.0, mu=0.0)
    assert slid.slid == pytest.approx(45.0, abs=1.0)
    assert slid.choke_angle == pytest.approx(120.0, abs=0.5)


def test_a_basket_leaves_at_the_two_tangent_points():
    sec, cur = pipe_curve()
    c = cur.P.mean(axis=0)
    D = 2.0
    w = W.basket(cur, c + [0.0, D])
    R = 0.305 + 0.004
    assert w.wrap_angle == pytest.approx(180.0 + 2 * math.degrees(math.asin(R / D)), abs=1.0)
    l, r = w.legs
    assert l[0] == pytest.approx(-r[0], abs=0.003) and l[1] == pytest.approx(r[1], abs=0.003)
    for q in w.legs:                                   # the leg is square to the radius there (6° facets)
        a, b = q - c, c + [0.0, D] - q
        assert math.degrees(math.acos(a @ b / np.linalg.norm(a) / np.linalg.norm(b))) == pytest.approx(90.0, abs=4.0)


# ---------------------------------------------------------------------------------------------------------------------
# The rating and its words (the owner's picks 4 and 5)

def test_mode_factors_and_tables():
    assert W.basket_factor(3.0) == 2.0 and W.basket_factor(30.0) == 1.4 and W.basket_factor(55.0) == 1.0
    assert W.basket_factor(61.0) is None
    assert [W.choke_share(a) for a in (125, 100, 70, 40, 10)] == [1.0, 0.87, 0.74, 0.62, 0.49]
    assert W.chain_edge_share(0.025, 0.010) == 1.0
    assert W.chain_edge_share(0.015, 0.010) == 0.7
    assert W.chain_edge_share(0.005, 0.010) == 0.5


def test_check_texts_red_and_amber():
    s = W.round_sling(2.0, 3.0)
    r = W.rate_wrap(s, "basket", [70.0], name="A")
    assert r.wll == 0.0 and W.blocks(r.checks)
    assert r.checks == [(W.RED, "The basket's legs stand 70° from the vertical: above 60° a sling is not rated – a "
                                "longer sling or a spreader.")]
    r = W.rate_wrap(W.chain_sling(10, 2.0), "basket", [0.0])
    assert (W.RED, "A chain sling is not used in a basket here: choke it, or use a round or web sling.") in r.checks
    r = W.rate_wrap(s, "basket", [3.0, 3.0], round_load=True, lean=8.0)
    assert r.factor == 2.0 and not W.blocks(r.checks)
    assert r.checks == [
        (W.AMBER, "A single basket round a round part can roll or slip out: wrap it twice (double wrap), or use two "
                  "slings choked."),
        (W.AMBER, "The basket leans 8° along the part: it may slide along it – hang the hook over the sling, or choke "
                  "it.")]
    r = W.rate_wrap(s, "basket", [3.0, 3.0], round_load=True, wraps=2)
    assert r.checks == [] and "double wrap: the same rating, more grip" in r.words and r.factor == 2.0
    r = W.rate_wrap(s, "choke", choke_angle=100.0, lean=25.0)
    assert r.factor == pytest.approx(0.8 * 0.87)
    assert r.checks == [
        (W.AMBER, "The choke angle is 100° (below 120°): the sling is rated at 87% of its choke rating. Turn the choke "
                  "point towards the hook."),
        (W.AMBER, "The sling leans 25° along the part: it pulls the wrap askew – hang the hook over the sling, or use "
                  "a spreader.")]
    assert r.words == "choke 0.8 × 2 t; choke angle 100° → 87% = 1.39 t"
    r = W.rate_wrap(s, "choke", carried=1700.0, name="B")
    assert r.checks == [(W.RED, "Sling B carries 1.70 t: more than its rating in this hitch (1.60 t).")]
    assert W.blocks(r.checks)
    r = W.rate_wrap(s, "choke", slack=True, name="B")
    assert r.checks == [(W.AMBER, "Sling B is slack: it carries nothing.")] and not W.blocks(r.checks)
    with pytest.raises(W.WrapError, match="Unknown hitch"):
        W.rate_wrap(s, "hitch")


def test_edge_words_and_ticked_pads_turn_them_green():
    sharp = [W.Corner(np.zeros(2), math.pi / 2, 0.0007, 0, 0), W.Corner(np.zeros(2), math.pi / 2, 0.0007, 1, 1)]
    web = W.web_sling(2.0, 3.0)
    r = W.rate_wrap(web, "choke", edges=sharp)
    assert r.checks == [(W.AMBER, "Edge protection needed: the sling lies on an edge of 0.7 mm, sharper than the sling "
                                  "is thick (6 mm).")]
    r = W.rate_wrap(web, "choke", edges=sharp, pads=True)
    assert r.checks == [(W.OK, "Edge protection on the 2 edges (0.7 mm).")]
    r = W.rate_wrap(web, "choke", edges=sharp[:1], pads=True)
    assert r.checks == [(W.OK, "Edge protection on the 1 edge (0.7 mm).")]
    round_edge = [W.Corner(np.zeros(2), math.pi / 2, 0.05, 0, 0)]
    assert W.rate_wrap(web, "choke", edges=round_edge).checks == []
    chain = W.chain_sling(10, 2.0)
    r = W.rate_wrap(chain, "choke", edges=sharp)
    assert r.factor == pytest.approx(0.4)
    assert r.checks == [(W.AMBER, "The chain runs over an edge of 1 mm (chain 10 mm): rated at 50% (EN 818-6). "
                                  "Packing round the edge (R > 2 d) gives it back.")]
    r = W.rate_wrap(W.round_sling(2, 3), "choke", overhang=0.012)
    assert r.checks == [(W.AMBER, "The sling is 100 mm wide and runs 12 mm over the end of the part there: move the "
                                  "spot along the part, or protect the edge.")]
    r = W.rate_wrap(W.round_sling(2, 3), "choke", overhang=0.012, pads=True)
    assert r.checks == [(W.OK, "Edge protection on the part's end, where the sling runs over it.")]


def test_no_word_safe_anywhere():
    import inspect
    import re
    src = inspect.getsource(W).lower()
    assert not re.search(r"\bsafe\b|\bsafely\b", src)


# ---------------------------------------------------------------------------------------------------------------------
# The band's width at the part's end: an endless round sling is TWO strands side by side

def test_the_doubled_round_sling_runs_over_the_end_where_a_narrow_band_does_not():
    V, T, _m, _c = pipe()                              # the pipe ends at x = 1.5; the spot 40 mm from it
    spot = np.array([1.46, 0.0, 0.61])
    e = W.End("A", V, T, spot, W.round_sling(2.0, 3.0))   # lay width 100 mm: 10 mm past the end
    W.prepare(e)
    assert e.overhang == pytest.approx(0.010, abs=0.003)
    single = W.round_sling(2.0, 3.0)
    single.strands, single.lay_width = 1, single.strand_width   # one strand alone (50 mm) would just fit
    e = W.End("A", V, T, spot, single)
    W.prepare(e)
    assert e.overhang == 0.0
    e = W.End("A", V, T, spot, W.web_sling(1.0, 3.0))           # 30 mm
    W.prepare(e)
    assert e.overhang == 0.0
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.round_sling(2.0, 3.0))
    W.prepare(e)
    assert e.overhang == 0.0


# ---------------------------------------------------------------------------------------------------------------------
# Hanging the load with its wraps

def test_one_choke_on_a_pipe_hangs_level_and_the_forces_add_up():
    V, T, m, cog = pipe()
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.round_sling(2.0, 3.0), node="n3")
    res = W.solve([e], m, cog, [0.0, 0.0, 5.0])
    assert not res.problems and res.rounds <= 3
    assert res.hang.tilts[0] < 0.5
    assert vertical_sum(res) == pytest.approx(m * W.G, rel=0.01)
    p = res.paths[0]
    assert p.choke["angle"] == pytest.approx(120.0, abs=1.0)
    assert p.rating.factor == pytest.approx(0.8) and p.rating.wll == pytest.approx(1600.0)
    assert p.rating.checks == [] and not res.blocked
    assert res.factors() == {"n3": pytest.approx(0.8)}


def test_a_basket_on_a_pipe_hangs_its_two_legs_and_says_wrap_twice():
    V, T, m, cog = pipe()
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.round_sling(2.0, 3.0), "basket")
    res = W.solve([e], m, cog, [0.0, 0.0, 5.0])
    assert not res.problems
    assert len(res.hang.legs) == 2
    assert vertical_sum(res) == pytest.approx(m * W.G, rel=0.01)
    p = res.paths[0]
    betas = [lg.angle for lg in res.hang.legs]
    assert betas[0] == pytest.approx(betas[1], abs=0.5)
    assert p.rating.factor == W.basket_factor(max(betas))
    assert (W.AMBER, "A single basket round a round part can roll or slip out: wrap it twice (double wrap), or use "
                     "two slings choked.") in p.rating.checks
    e2 = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.round_sling(2.0, 6.0), "basket", wraps=2)
    assert not W.solve([e2], m, cog, [0.0, 0.0, 5.0]).problems
    e2 = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.round_sling(2.0, 6.0), "basket", wraps=2)
    res2 = W.solve([e2], m, cog, [0.0, 0.0, 5.0])
    assert not any("single basket" in c[1] for c in res2.paths[0].rating.checks)


def test_two_chokes_on_the_spool_settle_and_the_forces_add_up():
    V, T, m, cog = spool()
    ends = [W.End(nm, V, T, np.array([x, y, 0.503]), W.round_sling(4.0, 3.0), "choke", top=np.array([x, y, 3.0]))
            for nm, (x, y) in zip("AB", ((-1.7, 0.0), (2.5, 0.617)))]
    res = W.solve(ends, m, cog, [0.4, 0.8, 5.5])
    assert not res.problems and 2 <= res.rounds <= W.MAX_ROUNDS
    assert res.hang.tilts[0] < 1.0
    assert vertical_sum(res) == pytest.approx(m * W.G, rel=0.01)
    for p in res.paths:
        assert p.choke["angle"] == pytest.approx(120.0, abs=1.0)
    a = res.paths[1].plane["axis"]
    assert abs(a[1]) > 0.99                            # the second sling lies round the leg after the bend


def test_a_web_sling_choked_on_a_box_beam_needs_pads_and_pads_turn_it_green():
    V, T, m, cog = box_beam()
    ends = [W.End(nm, V, T, np.array([x, 0.0, 0.30]), W.web_sling(2.0, 3.0), "choke", top=np.array([x, 0.0, 3.0]))
            for nm, x in (("A", -1.2), ("B", 1.2))]     # under a spreader: the legs straight up
    res = W.solve(ends, m, cog, [0.0, 0.0, 5.0])
    assert not res.problems and not res.blocked
    assert vertical_sum(res) == pytest.approx(m * W.G, rel=0.01)
    for p in res.paths:
        assert p.rating.checks[0][0] == W.AMBER and p.rating.checks[0][1].startswith("Edge protection needed")
        assert any(c["sharp"] and not c["padded"] for c in p.corners)
    ends = [W.End(nm, V, T, np.array([x, 0.0, 0.30]), W.web_sling(2.0, 3.0), "choke", pads=True,
                  top=np.array([x, 0.0, 3.0])) for nm, x in (("A", -1.2), ("B", 1.2))]
    res = W.solve(ends, m, cog, [0.0, 0.0, 5.0])
    assert not res.blocked
    for p in res.paths:
        assert p.rating.checks[0][0] == W.OK and p.rating.checks[0][1].startswith("Edge protection on the")
        assert any(c["sharp"] and c["padded"] for c in p.corners)


def test_two_slings_to_one_hook_lean_along_the_part_and_carry_more():
    V, T, m, cog = box_beam()
    ends = [W.End(nm, V, T, np.array([x, 0.0, 0.30]), W.web_sling(2.0, 3.0), "choke") for nm, x in (("A", -1.2),
                                                                                                    ("B", 1.2))]
    res = W.solve(ends, m, cog, [0.0, 0.0, 5.0])
    assert vertical_sum(res) == pytest.approx(m * W.G, rel=0.01)
    p = res.paths[0]
    assert p.lean == pytest.approx(res.hang.legs[0].angle, abs=1.0) and p.lean > W.LEAN_CHOKE
    assert any(c[0] == W.AMBER and c[1].startswith("The sling leans") for c in p.rating.checks)
    assert res.blocked and p.rating.checks[-1][0] == W.RED     # 1.71 t in each leg at 52°: over its 1.60 t


def test_a_chain_on_a_pipe_keeps_its_rating_and_on_a_beam_edge_halves_it():
    V, T, m, cog = pipe()
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.chain_sling(10, 3.0), "choke")
    p = W.solve([e], m, cog, [0.0, 0.0, 5.0]).paths[0]
    assert p.rating.factor == pytest.approx(0.8)
    V, T, m, cog = box_beam()
    ends = [W.End(nm, V, T, np.array([x, 0.0, 0.30]), W.chain_sling(10, 3.0), "choke") for nm, x in (("A", -1.2),
                                                                                                     ("B", 1.2))]
    res = W.solve(ends, m, cog, [0.0, 0.0, 5.0])
    for p in res.paths:
        assert p.rating.factor == pytest.approx(0.4)
        assert p.choke["passes"] == "hook_on_chain"


def test_a_choke_put_away_from_its_natural_place_says_so():
    V, T, m, cog = pipe()
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.round_sling(2.0, 3.0), choke_at=45.0)
    res = W.solve([e], m, cog, [0.0, 0.0, 5.0])
    p = res.paths[0]
    assert not p.choke["natural"] and p.choke["slid"] == 0.0     # friction holds it where it was put …
    c2 = e.sec.to2(p.choke["point"])[0] - e.sec.centre
    assert math.degrees(math.atan2(c2[1], c2[0])) == pytest.approx(45.0, abs=1.0)
    assert res.hang.tilts[0] == pytest.approx(45.0, abs=2.0)    # … so the round pipe turns till it lies on top
    assert p.choke["angle"] == pytest.approx(120.0, abs=1.0)
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.chain_sling(10, 3.0), choke_at=0.0)
    W.MU["chain"], old = 0.0, W.MU["chain"]           # no friction: it slides to its natural place
    try:
        res = W.solve([e], m, cog, [0.0, 0.0, 5.0])
    finally:
        W.MU["chain"] = old
    assert "The choke of sling A slid 90° round the part from where it was put." in res.notes
    assert res.hang.tilts[0] < 1.0


def test_too_short_and_overloaded_slings_are_said_in_plain_words():
    V, T, m, cog = pipe()
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.round_sling(2.0, 1.5))
    res = W.solve([e], m, cog, [0.0, 0.0, 5.0])
    assert res.hang is None and res.blocked
    assert res.problems == ["Sling A is too short to go round the part: it needs at least 2.02 m."]
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.round_sling(2.0, 1.5), "basket")
    res = W.solve([e], m, cog, [0.0, 0.0, 5.0])
    assert res.problems and res.problems[0].startswith("Sling A is too short to go round the part in a basket")
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.round_sling(0.5, 3.0))
    res = W.solve([e], m, cog, [0.0, 0.0, 5.0])
    assert res.blocked and res.paths[0].rating.checks[-1] == (
        W.RED, f"Sling A carries {m / 1000:.2f} t: more than its rating in this hitch (0.40 t).")
    e = W.End("A", V, T, np.array([3.0, 0.0, 0.3]), W.round_sling(2.0, 3.0), axis=np.array([1.0, 0, 0]))
    res = W.solve([e], m, cog, [0.0, 0.0, 5.0])
    assert res.problems == ["The sling's plane through the spot does not cut the part: pick the spot on the part "
                            "itself."]


# ---------------------------------------------------------------------------------------------------------------------
# The WrapPath (tasks/0602/WRAP-PATH.md)

def _check_path(p, e):
    n = len(p.points)
    assert p.normal.shape == p.side.shape == (n, 3) and p.on_part.shape == (n,)
    assert np.allclose(np.linalg.norm(p.normal, axis=1), 1.0) and np.allclose(np.linalg.norm(p.side, axis=1), 1.0)
    st = p.stretches
    assert st[0]["first"] == 0 and st[-1]["last"] == n - 1
    assert all(a["last"] == b["first"] for a, b in zip(st, st[1:]))
    for s in st:
        if s["what"] == "on_part":
            assert p.on_part[s["first"]:s["last"] + 1].all()
    on = p.points[p.on_part]
    c3 = e.sec.to3(e.sec.centre)[0]
    rad = on - c3 - np.outer((on - c3) @ e.sec.n, e.sec.n)
    for t in p.tops:
        assert np.allclose(p.world()[t["index"]], t["point"], atol=1e-6)
        assert np.allclose(p.points[t["index"]], t["point_rest"], atol=1e-9)
    return rad


def test_the_choke_path_runs_eye_round_through_and_up():
    V, T, m, cog = pipe()
    s = W.round_sling(2.0, 3.0)
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), s, node="n3", top_node="n1")
    res = W.solve([e], m, cog, [0.0, 0.0, 5.0])
    p = res.paths[0]
    rad = _check_path(p, e)
    assert np.linalg.norm(rad, axis=1) == pytest.approx(0.305 + s.thickness / 2, abs=0.002)
    on_n = p.normal[p.on_part]
    assert (np.sum(on_n * rad / np.linalg.norm(rad, axis=1)[:, None], axis=1) > 0.99).all()
    assert np.allclose(np.abs(p.side[p.on_part] @ e.sec.n), 1.0)
    assert [x["what"] for x in p.stretches] == ["free", "on_part", "free", "leg"]
    ch = p.choke
    assert ch["index_eye"] == 0 and ch["index_through"] == len(p.points) - 2
    assert np.allclose(p.points[0], ch["point"]) and np.allclose(p.points[ch["index_through"]], ch["point"])
    assert ch["passes"] == "bight_through_bight" and ch["natural"]
    assert p.tops == [p.tops[0]] and p.tops[0]["role"] == "bight" and p.tops[0]["target"] == "crane_hook"
    assert p.tops[0]["node"] == "n1" and p.tops[0]["index"] == len(p.points) - 1
    assert p.end == "n3" and p.strands == 2 and p.lay_width == pytest.approx(0.1) and p.colour == "green"
    assert p.corners and p.corners[0]["sharp"] is False


def test_the_basket_path_runs_top_down_round_and_up():
    V, T, m, cog = pipe()
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.web_sling(2.0, 3.0), "basket")
    p = W.solve([e], m, cog, [0.0, 0.0, 5.0]).paths[0]
    _check_path(p, e)
    assert [x["what"] for x in p.stretches] == ["leg", "on_part", "leg"]
    assert p.choke is None and len(p.tops) == 2
    assert p.tops[0]["index"] == 0 and p.tops[1]["index"] == len(p.points) - 1
    assert p.tops[0]["role"] == "eye"


def test_a_double_wrap_lies_as_a_helix_a_lay_width_apart():
    V, T, m, cog = pipe()
    s = W.round_sling(2.0, 5.0)
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), s, wraps=2)
    res = W.solve([e], m, cog, [0.0, 0.0, 5.0])
    p = res.paths[0]
    _check_path(p, e)
    along = (p.points[p.on_part] - e.sec.origin) @ e.sec.n
    assert float(np.ptp(along)) >= s.lay_width
    assert abs(float(along.mean())) < 0.6 * s.lay_width
    assert "double wrap" in p.rating.words and p.rating.factor == pytest.approx(0.8)
    # where the two turns pass each other (one turn apart), they lie a lay width × DOUBLE_GAP apart
    ang = np.degrees(np.unwrap(np.arctan2(*(e.sec.to2(p.points[p.on_part]) - e.sec.centre).T[::-1])))
    i = int(np.argmin(np.abs(np.abs(ang - ang[0]) - 360.0)))
    assert abs(along[i] - along[0]) == pytest.approx(W.DOUBLE_GAP * s.lay_width, rel=0.1)


def test_the_path_goes_to_json_and_back():
    V, T, m, cog = box_beam()
    e = W.End("A", V, T, np.array([-1.2, 0.0, 0.30]), W.web_sling(2.0, 3.0), pads=True)
    p = W.solve([e], m, cog, [-1.2, 0.0, 5.0]).paths[0]
    d = json.loads(json.dumps(p.data()))
    q = W.WrapPath.from_data(d)
    assert np.allclose(q.points, p.points) and np.allclose(q.world(), p.world())
    assert q.rating.checks == p.rating.checks and q.choke["passes"] == "band_through_eye"
    assert q.corners[0]["padded"] == p.corners[0]["padded"]
    assert set(d) >= {"end", "name", "kind", "hitch", "wraps", "strands", "strand_width", "lay_width", "thickness",
                      "diameter", "length", "wll", "colour", "points", "normal", "side", "on_part", "stretches",
                      "tops", "choke", "corners", "plane", "pose", "lean", "rating", "notes"}


# ---------------------------------------------------------------------------------------------------------------------
# The set's ends

def test_wrap_ends_and_end_of_read_a_set():
    g = LS.round_part_set(2, "web_sling", wll=2.0, length=3.0)
    ends = W.wrap_ends(g)
    assert [e[0]["name"] for e in ends] == ["A", "B"]
    for end, leg, top in ends:
        assert leg["kind"] == "web_sling" and top["kind"] == "master_link"
    end, leg, top = ends[0]
    end = {**end, "hitch": "basket", "wraps": 2, "turn": 10.0, "pads": True, "choke_at": 30}
    V, T, m, cog = pipe()
    e = W.end_of(end, W.sling_of(leg), V, T, [0, 0, 0.61], top_target=top["kind"], top_node=top["id"])
    assert (e.name, e.hitch, e.wraps, e.turn, e.pads, e.choke_at) == ("A", "basket", 2, 10.0, True, 30.0)
    assert e.top_node == top["id"] and e.node == end["id"]
    with pytest.raises(W.WrapError, match="once or twice"):
        W.end_of({**end, "wraps": 3}, W.sling_of(leg), V, T, [0, 0, 0.61])
    with pytest.raises(W.WrapError, match="Unknown hitch"):
        W.end_of({**end, "hitch": "bridle"}, W.sling_of(leg), V, T, [0, 0, 0.61])


def test_a_wrapped_set_is_rated_with_the_wraps_factors():
    g = LS.round_part_set(2, "round_sling", wll=2.0, length=5.0)
    V, T, m, cog = pipe(length=4.0)
    out = []
    for end, leg, top in W.wrap_ends(g):
        x = -1.2 if end["name"] == "A" else 1.2
        out.append(W.end_of(end, W.sling_of(leg), V, T, [x, 0.0, 0.61], top_node=top["id"]))
    res = W.solve(out, m, cog, [0.0, 0.0, 4.0])
    assert not res.problems
    f = res.factors()
    assert set(f) == {e["id"] for e in g.ends()}
    betas = {LS.flatten(g).parent(e.node): lg.angle for e, lg in zip(out, res.hang.legs)}
    r = LS.rate(g, betas, hitch=f)
    straight = LS.rate(g, betas, hitch={k: 1.0 for k in f})
    assert r.rating == pytest.approx(straight.rating * 0.8, rel=1e-6)
    assert LS.rate(g, betas).rating == pytest.approx(r.rating)   # no wrap worked out yet: the hitch's own 0.8
    assert "round a part:" in r.words


def test_the_wrap_is_quick():
    V, T, m, cog = spool()
    best = 1e9
    for _ in range(3):
        ends = [W.End(nm, V, T, np.array([x, y, 0.503]), W.round_sling(4.0, 3.0), "choke", top=np.array([x, y, 3.0]))
                for nm, (x, y) in zip("AB", ((-1.7, 0.0), (2.5, 0.617)))]
        t = time.perf_counter()
        W.solve(ends, m, cog, [0.4, 0.8, 5.5])
        best = min(best, time.perf_counter() - t)
    assert best < 2.0                                  # 85 ms on the 4-core web machine; a loose box for CI
