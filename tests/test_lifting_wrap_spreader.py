"""Task 0655a (Lifting W4 P0; prep 0655): slings round a part from a spreader's padeyes – the spreader as body 1 of
0602's wrap hang (``core/lifting_wrap.from_spreader``). Written from the owner's answer 2 of 11 Dec (prep 0655's seven
checks kept) and his answer Q2 of 14 Dec (a choke more than 5° off the plumb from its padeye: amber)."""

import time

import numpy as np
import pytest

from fresing_render.core import lifting_wrap as W
from test_lifting_wrap import box_beam, pipe, vertical_sum

BEAM_BOTTOM = [[-1.2, 0.0, 0.0], [1.2, 0.0, 0.0]]
BEAM_TOP = [[-0.4, 0.0, 0.15], [0.4, 0.0, 0.15]]
SP_MASS = 250.0


def _ends(V, T, xs, kind=W.web_sling, wll=2.0, L=3.0, hitch="choke", pads=True):
    return [W.End(nm, V, T, np.array([x, 0.0, 0.30]), kind(wll, L), hitch, pads=pads, node=f"n{i}")
            for i, (nm, x) in enumerate(zip("AB", xs))]


def _top_sum(res, sh):
    return sum(lg.force * float((lg.top - lg.bottom)[2] / np.linalg.norm(lg.top - lg.bottom))
               for lg in res.hang.legs if lg.name in sh.top_legs)


def test_two_chokes_under_a_beam_hang_straight_and_the_top_legs_carry_both():
    V, T, m, cog = box_beam()
    res, sh = W.from_spreader(_ends(V, T, (-1.2, 1.2)), [0, 1], m, cog, [0.0, 0.0, 8.0], SP_MASS, [0, 0, 0],
                              BEAM_TOP, BEAM_BOTTOM, 2.0)
    assert not res.problems and not res.blocked
    assert res.hang.tilts[0] < 0.5 and res.hang.tilts[1] < 0.5
    wl = [lg for lg in res.hang.legs if lg.name not in sh.top_legs]
    assert all(lg.angle < 1.0 for lg in wl)                    # straight down from the padeyes, no lean along
    assert all(p.lean < 1.0 for p in res.paths)
    assert not any(c[1].startswith("The sling leans") for p in res.paths for c in p.rating.checks)
    assert _top_sum(res, sh) == pytest.approx((m + SP_MASS) * W.G, rel=0.01)
    assert all(p.tops[0]["target"] == "spreader" for p in res.paths)
    assert sh.checks == {} and res.spreader is sh


def test_the_same_slings_to_one_hook_lean_and_go_red_but_under_the_beam_they_do_not():
    V, T, m, cog = box_beam()
    hook = W.solve(_ends(V, T, (-1.2, 1.2)), m, cog, [0.0, 0.0, 5.0])
    assert hook.blocked
    two = W.solve(_ends(V, T, (-2.0, 2.0), L=2.0), m, cog, [0.0, 0.0, 5.0])     # 2 m slings 4 m apart to one hook
    assert two.problems and two.problems[0].startswith("Sling A is too short to reach the hook (")
    assert two.problems[0].endswith("short): choose a longer sling, or hang it from a spreader."), two.problems
    res, _ = W.from_spreader(_ends(V, T, (-1.2, 1.2)), [0, 1], m, cog, [0.0, 0.0, 8.0], SP_MASS, [0, 0, 0],
                             BEAM_TOP, BEAM_BOTTOM, 2.0)
    assert not res.blocked


def test_spots_off_the_padeyes_say_so_and_the_spreader_turns_to_the_spots():
    V, T, m, cog = box_beam()
    ends = _ends(V, T, (-1.6, 1.6))
    res, sh = W.from_spreader(ends, [0, 1], m, cog, [0.0, 0.0, 8.0], SP_MASS, [0, 0, 0], BEAM_TOP, BEAM_BOTTOM, 2.0)
    assert not res.problems
    assert set(sh.checks) == {"n0", "n1"} and "off the plumb" in sh.checks["n0"][0][1]
    for p in res.paths:                                         # the plumb check is in each sling's own checks (amber)
        assert (W.AMBER, sh.checks[p.end][0][1]) in p.rating.checks
    assert not res.blocked
    M = W.spreader_rest([[0, -1, 0], [0, 1, 0]], BEAM_BOTTOM, [0, 0, 0], 2.0)   # spots along y: the beam turns 90°
    assert abs(M[1, 0]) == pytest.approx(1.0, abs=1e-9)


def test_an_off_centre_cog_tilts_load_and_spreader_and_the_forces_add_up():
    V, T, m, cog = box_beam()
    cog = np.asarray(cog, float) + [0.6, 0.0, 0.0]
    res, sh = W.from_spreader(_ends(V, T, (-1.2, 1.2)), [0, 1], m, cog, [0.0, 0.0, 8.0], SP_MASS, [0, 0, 0],
                              BEAM_TOP, BEAM_BOTTOM, 2.0)
    assert not res.problems
    f = {lg.name: lg.force for lg in res.hang.legs}
    assert f["B"] > f["A"] * 1.5                                # the heavier end carries more
    assert res.hang.tilts[1] > 1.0                              # the beam on its two top legs tilts
    assert _top_sum(res, sh) == pytest.approx((m + SP_MASS) * W.G, rel=0.01)


def test_a_double_wrapped_basket_from_one_padeye():
    V, T, m, cog = pipe()
    e = W.End("A", V, T, np.array([0.0, 0.0, 0.61]), W.round_sling(2.0, 6.0), "basket", wraps=2, node="n0")
    res, sh = W.from_spreader([e], [0], m, cog, [0.0, 0.0, 9.0], SP_MASS, [0, 0, 0], [[0, 0, 0.15]],
                              [[0.0, 0.0, 0.0]], 2.0)
    assert not res.problems and len(res.hang.legs) == 3
    load = sum(lg.force * float((lg.top - lg.bottom)[2] / np.linalg.norm(lg.top - lg.bottom))
               for lg in res.hang.legs if lg.name not in sh.top_legs)
    assert load == pytest.approx(m * W.G, rel=0.01)
    assert _top_sum(res, sh) == pytest.approx((m + SP_MASS) * W.G, rel=0.01)
    assert res.paths[0].tops[0]["point_rest"] == pytest.approx(res.paths[0].tops[1]["point_rest"])


def test_two_slings_on_a_pipe_under_a_spreader_in_well_under_a_second():
    V, T, m, cog = pipe()
    ends = [W.End(nm, V, T, np.array([x, 0.0, 0.61]), W.round_sling(2.0, 3.0), node=f"n{i}")
            for i, (nm, x) in enumerate(zip("AB", (-1.2, 1.2)))]
    t = time.perf_counter()
    res, _ = W.from_spreader(ends, [0, 1], m, cog, [0.0, 0.0, 8.0], SP_MASS, [0, 0, 0], BEAM_TOP, BEAM_BOTTOM, 2.0)
    s = time.perf_counter() - t
    assert not res.problems and res.rounds <= W.MAX_ROUNDS
    print(f"from_spreader: {s * 1000:.0f} ms, {res.rounds} rounds")
    assert s < 1.0


def _spreader_set(shackles=False):
    from fresing_render.core import lifting_set as LS
    g = LS.Graph()
    hook = g.add("crane_hook")
    sp = g.add("spreader", wll=5.0, mass=SP_MASS, top=BEAM_TOP, bottom=BEAM_BOTTOM, height=0.3, cog=[0, 0, 0],
               top_length=2.0)
    g.link(hook, sp)
    for i in range(2):
        under = sp
        if shackles:
            s = g.add("shackle", wll=3.25, style="bow", pin="safety")
            g.link(sp, s, i)
            under = s
        leg = g.add("web_sling", wll=2.0, length=3.0)
        g.link(under, leg, None if shackles else i)
        end = g.add(LS.ROUND_PART, name="AB"[i], hitch="choke", wraps=1, turn=0.0, pads=True)
        g.link(leg, end)
    return g


def test_spreader_plan_reads_the_padeyes_ports_and_what_hangs_between():
    from fresing_render.core import lifting_set as LS
    g = _spreader_set()
    plan = W.spreader_plan(g)
    ends = [n["id"] for n in g.nodes if n.get("kind") == LS.ROUND_PART]
    assert plan["mass"] == SP_MASS and plan["bottom"] == BEAM_BOTTOM and plan["top_lengths"] == [2.0, 2.0]
    assert [plan["ports"][e] for e in ends] == [0, 1] and all(plan["between"][e] == [] for e in ends)
    plan = W.spreader_plan(_spreader_set(shackles=True))
    assert all(v == ["shackle"] for v in plan["between"].values())
    assert W.spreader_plan(LS.round_part_set(2)) is None
    assert W.wrap_ends(g)[0][2]["kind"] == "spreader"          # the sling's top target is the spreader


LF20_TOP = [[-1.2, 0.0, 0.25], [1.2, 0.0, 0.25]]
LF20_BOTTOM = [[2.9265, 1.1295, -0.17], [-2.9265, 1.1295, -0.17], [-2.9265, -1.1295, -0.17], [2.9265, -1.1295, -0.17]]


def test_a_frame_with_four_padeyes_two_used_hangs_level():
    V, T, m, cog = box_beam()
    ends = _ends(V, T, (2.3, -2.3), L=4.0)
    res, sh = W.from_spreader(ends, [0, 2], m, cog, [0.0, 0.0, 10.0], 1400.0, [0, 0, 0], LF20_TOP, LF20_BOTTOM, 2.5)
    assert not res.problems, res.problems
    assert res.hang.tilts[0] < 0.5 and res.hang.tilts[1] < 0.5            # the beam and the frame hang level
    yaw = np.degrees(np.arctan2(sh.rest[1, 0], sh.rest[0, 0]))
    assert abs(yaw) == pytest.approx(np.degrees(np.arctan2(1.1295, 2.9265)), abs=0.5)   # its diagonal over the spots
    f = [lg.force for lg in res.hang.legs if lg.name not in sh.top_legs]
    assert f[0] == pytest.approx(f[1], rel=0.02)
    assert _top_sum(res, sh) == pytest.approx((m + 1400.0) * W.G, rel=0.01)


def test_a_shackle_between_padeye_and_sling_lengthens_the_leg_and_names_the_top():
    V, T, m, cog = box_beam()
    hook = [0.0, 0.0, 8.0]
    plain, _ = W.from_spreader(_ends(V, T, (-1.2, 1.2)), [0, 1], m, cog, hook, SP_MASS, [0, 0, 0], BEAM_TOP,
                               BEAM_BOTTOM, 2.0)
    res, sh = W.from_spreader(_ends(V, T, (-1.2, 1.2)), [0, 1], m, cog, hook, SP_MASS, [0, 0, 0], BEAM_TOP,
                              BEAM_BOTTOM, 2.0, extras=[0.1, 0.1], between=[["shackle"], ["shackle"]])
    assert not res.problems and not res.blocked
    legs = {lg.name: lg for lg in res.hang.legs}
    legs0 = {lg.name: lg for lg in plain.hang.legs}
    for e in "AB":
        assert legs[e].length == pytest.approx(legs0[e].length + 0.1, abs=1e-9)
    for p in res.paths:
        assert p.tops[0]["target"] == "shackle"
        top = np.asarray(p.tops[0]["point"], float)
        lg = legs[p.name]
        assert np.linalg.norm(top - np.asarray(lg.top, float)) == pytest.approx(0.1, abs=1e-6)   # the bow, under it
    assert _top_sum(res, sh) == pytest.approx((m + SP_MASS) * W.G, rel=0.01)


def test_the_plan_reads_a_shackles_inside_length_and_the_built_in_beam():
    from fresing_render.core import lifting_gear as LG
    from fresing_render.core import lifting_set as LS
    plan = W.spreader_plan(_spreader_set(shackles=True))
    want = LG.shackle_numbers(3.25)["inside_length"] / 1000.0
    assert all(v == pytest.approx(want) for v in plan["extra"].values())
    assert plan["wll"] == pytest.approx(5000.0)
    g = LS.Graph()
    hook = g.add("crane_hook")
    sp = g.add("spreader", ref="builtin:SB-10")
    g.link(hook, sp)
    for i in range(2):
        leg = g.add("web_sling", wll=1.0, length=2.0)
        g.link(sp, leg, i)
        g.link(leg, g.add(LS.ROUND_PART, name="AB"[i], hitch="choke", wraps=1, turn=0.0, pads=True))
    plan = W.spreader_plan(g)
    assert plan["mass"] == pytest.approx(350.0) and plan["wll"] == pytest.approx(10000.0)
    assert [b[0] for b in plan["bottom"]] == [-2.0, 2.0] and all(v == 0.0 for v in plan["extra"].values())


def test_two_spreaders_or_ends_half_under_one_are_said_in_words():
    from fresing_render.core import lifting_set as LS
    g = _spreader_set()
    end = next(n["id"] for n in g.nodes if n["kind"] == LS.ROUND_PART)
    leg = g.parent(end)
    g.links = [k for k in g.links if not (k["to"] == leg)]
    g.link(next(n["id"] for n in g.nodes if n["kind"] == "crane_hook"), leg)
    with pytest.raises(W.WrapError, match="or none of them"):
        W.spreader_plan(g)
    g = LS.Graph()
    ml = g.add("master_link", wll=5.0, mass=2.0)
    g.link(g.add("crane_hook"), ml)
    for i in range(2):
        sp = g.add("spreader", ref="builtin:SB-10")
        g.link(ml, sp, i)
        leg = g.add("web_sling", wll=1.0, length=2.0)
        g.link(sp, leg, 0)
        g.link(leg, g.add(LS.ROUND_PART, name="AB"[i], hitch="choke", wraps=1, turn=0.0))
    with pytest.raises(W.WrapError, match="two spreaders"):
        W.spreader_plan(g)
