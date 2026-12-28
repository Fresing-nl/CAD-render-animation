"""Task 0656a, the independent check: lift points and slings round a part in one set, against statics written here from
scratch (NumPy only, from the hung geometry: leg tops and bottoms, CoG, mass). Written by a helper that did not write
``core/lifting_mixed``. The last ones are the faults it found (fixed since)."""

import copy
import math
import re

import numpy as np
import pytest

from fresing_render.core import lifting as C
from fresing_render.core import lifting_mixed as X
from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_snap as SN
from test_lifting_mixed import _end, _plan, _point

G = 9.80665
M = 2100.0
COG = np.array([0.0, 0.0, 0.15])
HOOK = [0.0, 0.0, 8.0]


def _unit(lg):
    d = np.asarray(lg.top, float) - np.asarray(lg.bottom, float)
    return d / np.linalg.norm(d)


def _statics(h, mass):
    """(leg forces that hold the load's weight without turning it about its CoG, how much is left over ÷ the weight)."""
    legs = [lg for lg in h.legs if lg.taut]
    A = np.array([np.r_[_unit(lg), np.cross(np.asarray(lg.bottom) - h.cogs[0], _unit(lg))] for lg in legs]).T
    b = np.array([0.0, 0.0, mass * G, 0.0, 0.0, 0.0])
    f, _r, rank, _s = np.linalg.lstsq(A, b, rcond=None)
    assert rank == len(legs)                                   # statics alone gives them
    return legs, f, float(np.abs(A @ f - b).max()) / (mass * G)


def _hangs_right(mx, mass=M):
    h = mx.wrap.hang
    legs, f, left = _statics(h, mass)
    assert left < 0.005
    assert np.allclose([lg.force for lg in legs], f, atol=0.005 * mass * G)
    assert sum(lg.force * _unit(lg)[2] for lg in h.legs) == pytest.approx(mass * G, rel=0.01)
    assert np.linalg.norm((h.cogs[0] - h.hook)[:2]) < 0.003    # the CoG under the hook
    pose = np.asarray(h.poses[0])
    for p in mx.points:                                        # the leg starts at its shackle's crown, at its own length
        lg = mx.leg(p.name)
        assert np.allclose((pose @ np.r_[p.crown, 1.0])[:3], lg.bottom, atol=6e-4)
        assert np.linalg.norm(p.crown - p.point.centre) == pytest.approx(p.shackle.inside if p.shackle else 0.0)
        if lg.taut:
            assert np.linalg.norm(lg.top - lg.bottom) == pytest.approx(p.length + p.extra, abs=0.002)


def _planned_enough(mx, mode, mass=M):
    n = len(X.supports(mx))
    rule = {"rigid": 0.5, "equalised": 1.0 / n, "dnv": 1.25 / n}[mode] if n >= 3 else 0.0
    for name, legs in X.supports(mx):
        up = sum(lg.force * _unit(lg)[2] for lg in legs)
        cos = min(_unit(lg)[2] for lg in legs) if len(legs) == 1 else 1.0      # (a basket's factor holds its angle)
        assert mx.planned[name] >= max(up, rule * mass * G) / cos * (1 - 1e-6), (name, mode)


@pytest.mark.parametrize("hitch", ["choke", "basket"])
def test_two_supports_level_and_tilted_hold_by_my_own_statics(hitch):
    rng = np.random.default_rng(656)
    tilts = []
    for k in range(8):
        strap = k % 2 == 1
        e = _end("A", -rng.uniform(0.4, 1.5), rng.uniform(3.2, 4.0) + (1.5 if hitch == "basket" else 0.0), hitch=hitch)
        p = _point("1", rng.uniform(0.5, 1.8), rng.uniform(-0.1, 0.1), z=rng.uniform(0.1, 0.6),
                   L=rng.uniform(1.6, 2.6) if strap else 6.0, pitch=0.0 if strap else 0.03)
        cog = np.array([rng.uniform(-0.2, 0.2), rng.uniform(-0.03, 0.03), 0.1])
        mx = X.solve([e], [p], M, cog, [cog[0], cog[1], 8.0], say_level=False)
        assert not mx.problems, (k, mx.problems)
        _hangs_right(mx)
        _planned_enough(mx, "rigid")
        tilts.append(mx.tilt)
        if not strap:                                          # whole links, never longer than made
            q = mx.points[0]
            links = (6.0 - q.length) / 0.03
            assert links >= 0 and links == pytest.approx(round(links), abs=1e-6)
    assert max(tilts) > 5.0                                    # tilted ones were among them


@pytest.mark.parametrize("mode", ["rigid", "equalised", "dnv"])
def test_three_and_four_supports_never_planned_below_c3_or_their_own_force(mode):
    rng = np.random.default_rng(3)
    for k in range(5):
        x = rng.uniform(0.8, 1.7)
        pts = [_point("1", x, 0.18, L=6.0), _point("2", x + rng.uniform(-0.2, 0.2), -0.18, L=6.0)]
        ends = [_end("A", -rng.uniform(0.7, 1.2), 3.4)]
        if k % 2:
            ends.append(_end("B", -1.6, 3.8 if k == 1 else 5.4, hitch="choke" if k == 1 else "basket"))
        mx = X.solve(ends, pts, M, COG, HOOK, mode=mode, say_level=False, level=k != 2)
        assert not mx.problems, mx.problems
        _planned_enough(mx, mode)
        assert sum(lg.force * _unit(lg)[2] for lg in mx.wrap.hang.legs) == pytest.approx(M * G, rel=0.01)
        if k % 2 == 0:
            _hangs_right(mx)


def _set(kinds):
    g = LS.Graph()
    h, q = g.add("crane_hook"), g.add("quad_set", wll=20.0, mass=4.0)
    g.link(h, q)
    legs, shackles, ends = [], [], []
    for i, k in enumerate(kinds):
        if k == "wrap":
            w = g.add("web_sling", wll=2.0, length=3.4)
            r = g.add(LS.ROUND_PART, name="A", hitch="choke")
            g.link(q, w, i), g.link(w, r)
            legs.append(w), shackles.append(None), ends.append(r)
        else:
            c, s = g.add("chain", grade=8, diameter=10, length=6.0), g.add("shackle", wll=2.0, style="bow")
            p = g.add("lift_point", name=str(i))
            g.link(q, c, i), g.link(c, s), g.link(s, p)
            legs.append(c), shackles.append(s), ends.append(p)
    return g, legs, shackles, ends


@pytest.mark.parametrize("mode", ["rigid", "equalised", "dnv"])
def test_the_windows_number_is_never_milder_than_with_lift_points_only(mode):
    mx = X.solve([_end("A", -1.0, 3.4)], [_point("1", 1.5, 0.18, L=6.0), _point("2", 1.5, -0.18, L=6.0)], M, COG, HOOK,
                 mode=mode)
    lgs = [mx.leg(n) for n in "A12"]
    W = M * G
    g, legs, sh, ends = _set(["wrap", "point", "point"])       # fed as ``gear_rating.from_wrapped`` does
    r = LS.rate(g, {x: lg.angle for x, lg in zip(legs, lgs)}, load=M, multi=mode, hitch={ends[0]: mx.wrap.factors()["nA"]},
                pull={x: mx.planned[n] / W for x, n in zip(legs, "A12")},
                derate={s: row["share"] for s, row in zip(sh[1:], mx.rows)})
    g2, legs2, sh2, _e = _set(["point"] * 3)
    r2 = LS.rate(g2, {x: lg.angle for x, lg in zip(legs2, lgs)}, load=M, multi=mode,
                 pull={x: lg.force / W for x, lg in zip(legs2, lgs)})
    use = {x.node: x.use for x in r.rows}
    use2 = {x.node: x.use for x in r2.rows}
    assert r.rating <= r2.rating * (1 + 1e-9)
    for a, b in list(zip(legs, legs2))[1:] + list(zip(sh, sh2))[1:]:
        assert use[a] >= use2[b] * (1 - 1e-9)


def test_under_a_beam_each_takes_its_padeye_plumb_and_the_top_legs_carry_the_beam_too():
    mx = X.solve([_end("A", -1.2)], [_point("1", 1.2, port=1)], M, COG, HOOK, plan=_plan([[-1.2, 0, 0], [1.2, 0, 0]]))
    h, tops = mx.wrap.hang, mx.wrap.spreader.top_legs
    low = [lg for lg in h.legs if lg.name not in tops]
    assert sum(lg.force * _unit(lg)[2] for lg in low) == pytest.approx(M * G, rel=0.01)
    assert sum(lg.force * _unit(lg)[2] for lg in h.legs if lg.name in tops) == pytest.approx((M + 250.0) * G, rel=0.01)
    a, p = mx.leg("A"), mx.leg("1")
    assert max(a.angle, p.angle) < 1.0
    assert np.linalg.norm(p.top - a.top) == pytest.approx(2.4, abs=1e-3) and p.top[0] > a.top[0]


@pytest.mark.parametrize("axis, share", [((0, 1, 0), 1.0), ((1, 0, 0), 0.7), ((1, 0, -0.8), 0.5)])
def test_a_side_pull_takes_from_the_shackle(axis, share):
    p = _point("1", 1.2)
    p.point = SN.LiftPoint("1", p.point.centre, axis, 0.022, 0.016)
    mx = X.solve([_end("A", -0.8)], [p], M, COG, HOOK)
    row, lg = mx.rows[0], mx.leg("1")
    pose = np.asarray(mx.wrap.hang.poses[0])
    out = math.degrees(math.asin(abs(float((pose[:3, :3] @ p.point.axis) @ _unit(lg)))))
    assert row["share"] == share and row["side_angle"] == pytest.approx(out, abs=2.0)
    assert row["use"] == pytest.approx(lg.force / G / (2000.0 * share), rel=1e-6)


@pytest.mark.parametrize("change, want", [
    (dict(L=6.0, pitch=0.0), "off level"), (dict(L=1.0), "off level"), (dict(shackle=55.0), "does not go through"),
    (dict(z=2.4), "its sling is slack"), (dict(z=6.0), "too short to reach the hook"),
    (dict(z=-1.0), "would roll over")])
def test_odd_input_is_answered_in_words(change, want):
    mx = X.solve([_end("A", -0.8)], [_point("1", 1.2, **change)], M, COG, [0.0, 0.0, 5.0])
    said = " ".join(mx.problems + [w for w, _s in mx.words])
    assert want in said, said
    assert "nan" not in said


def test_no_shackle_and_no_wll_are_said_too():
    """Task 0926: these two only had to say something that is not "nan" – an empty answer passed."""
    mx = X.solve([_end("A", -0.8)], [_point("1", 1.2, shackle=None)], M, COG, [0.0, 0.0, 5.0])
    row = mx.rows[0]
    assert row["taut"] and row["share"] == 1.0 and row["use"] == pytest.approx(mx.leg("1").force / G / 2000.0)
    assert "shackle" not in " ".join(w for w, _s in row["words"])                # nothing said of one that is not there
    mx = X.solve([_end("A", -0.8)], [_point("1", 1.2, wll=0.0)], M, COG, [0.0, 0.0, 5.0])
    row = mx.rows[0]
    assert "WLL of its sling is not known" in " ".join(w for w, _s in row["words"]) and row["status"] == "warn"
    assert row["use"] == pytest.approx(mx.leg("1").force / G / 2000.0)           # its shackle's alone


def test_a_length_that_is_offered_levels_a_single_strap():
    for L in (1.4, 2.6, 6.0):
        mx = X.solve([_end("A", -0.8)], [_point("1", 1.2, L=L, pitch=0.0)], M, COG, HOOK)
        again = X.solve([_end("A", -0.8)], [_point("1", 1.2, L=round(mx.levels["1"], 2), pitch=0.0)], M, COG, HOOK)
        assert mx.tilt > 1.0 and again.tilt <= 0.5
        for x in (mx, again):                              # (task 0926: off level or not, the slings hold the load)
            assert sum(lg.force * _unit(lg)[2] for lg in x.wrap.hang.legs) == pytest.approx(M * G, rel=0.01)


# ---------------------------------------------------------------------------------------------------------------------
# the faults found

def test_a_point_with_the_slings_name_keeps_both_planned_forces():
    mx = X.solve([_end("A", -0.5, 3.4)], [_point("A", 2.0, L=6.0)], M, COG, [0.0, 0.0, 5.0])
    choke = next(lg for lg in mx.wrap.hang.legs if lg.name == "A")
    assert choke.force > 0.8 * M * G
    assert max(mx.planned.values()) >= choke.force * (1 - 1e-6)      # got 0.30 W for a sling that pulls 0.82 W


@pytest.mark.parametrize("mode", ["equalised", "dnv"])
def test_riggings_row_is_never_milder_than_c3(mode):
    pts = [_point(n, x, y, L=6.0, wll=3150.0) for n, x, y in (("1", 1.0, 0.18), ("2", 1.0, -0.18), ("3", 1.4, 0.0))]
    mx = X.solve([_end("A", -1.0, 3.4)], pts, M, COG, HOOK, mode=mode)
    lgs = [mx.leg(n) for n in "A123"]
    c3 = C.multi_leg(M, [lg.bottom for lg in lgs], mx.wrap.hang.hook, leg_wll=3150.0, mode=mode)
    assert max(r["planned"] / G / 3150.0 for r in mx.rows) >= max(p.use for p in c3.parts) * (1 - 1e-6)


def test_no_length_is_only_said_when_there_is_none():
    def hang(L):
        return X.solve([_end("A", -1.94, 3.62)], [_point("1", 0.771, -0.005, z=0.635, L=L, pitch=0.0)], M,
                       [-0.065, 0.0, 0.2], [-0.065, 0.0, 8.0])
    assert hang(1.10).tilt < 0.6                                     # this one is not said to be off level at all
    mx = hang(3.59)                                                  # 45 degrees off
    assert not any("no length" in w for w, _s in mx.words)


def test_the_lengths_as_said_level_the_load():
    def hang(a, b):
        return X.solve([_end("A", -1.0, 3.4)], [_point("1", 1.2, 0.12, L=a, pitch=0.0),
                                                _point("2", 1.4, -0.12, L=b, pitch=0.0)], M, COG, HOOK)
    mx = hang(3.0, 2.7)
    assert set(mx.levels) == {"1", "2"} and "would level it" in X.tilt_words(mx)
    said = [float(x.removesuffix(" m")) for x in re.findall(r"[\d.]+ m", X.tilt_words(mx))]
    assert said == [pytest.approx(mx.levels[n]) for n in "12"]       # what is said is what was hung
    assert hang(*said).tilt <= X.TILT_SAID


def test_a_chain_length_that_is_offered_can_be_made():
    mx = X.solve([_end("A", -0.3)], [_point("1", 0.3)], M, COG, [0.0, 0.0, 5.0])
    assert mx.tilt > 1.0
    for p in mx.points:
        if p.name in mx.levels:
            links = (p.nominal - mx.levels[p.name]) / p.pitch
            q = copy.copy(p)
            q.length = p.nominal - round(links) * p.pitch
            assert links == pytest.approx(round(links), abs=0.02)
            assert X.solve([_end("A", -0.3)], [q], M, COG, [0.0, 0.0, 5.0], level=False).tilt <= X.TILT_SAID
    assert mx.levels or "whole links" in X.tilt_words(mx)


def test_a_bridle_below_a_sling_is_refused_in_words():
    from fresing_render.core import lifting_wrap as W
    g = LS.Graph()
    hook, link = g.add("crane_hook"), g.add("master_link", wll=5.0, mass=2.0)
    top, low = g.add("chain", grade=8, diameter=13, length=2.0), g.add("master_link", wll=5.0, mass=2.0)
    g.link(hook, link), g.link(link, top, 0), g.link(top, low)
    pts = {}
    for i in range(2):
        c, p = g.add("chain", grade=8, diameter=10, length=2.0), g.add("lift_point", name=str(i + 1))
        g.link(low, c, i), g.link(c, p)
        pts[p] = SN.LiftPoint(str(i + 1), (1.0 + i, 0.0, 0.36), (0.0, 1.0, 0.0), 0.022, 0.016)
    with pytest.raises(W.WrapError, match="below another sling"):
        X.point_legs(g, pts)
