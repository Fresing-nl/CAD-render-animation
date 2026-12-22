"""Task 0655e (Lifting W4 P4): a basket across two padeyes of a spreader – one sling round a part, one end up to each.
Written from the brief: the 5 m box beam under SB-10 hangs level with both legs within 2 %, an old set reads the same,
the sling slides round the part until friction holds it; ``core/lifting_set.py`` (the format, the rating),
``core/lifting_wrap.py`` (the hang), ``core/gear_layout.py`` (the canvas's button)."""

import json
import math
import re

import numpy as np
import pytest

from fresing_render.core import gear_layout as GL
from fresing_render.core import gear_points as GP
from fresing_render.core import lifting_gear_list as LIST
from fresing_render.core import lifting_set as LS
from fresing_render.core import lifting_wrap as W
from test_lifting_wrap import box_beam

SB_TOP = [[-0.6, 0.0, 0.26], [0.6, 0.0, 0.26]]
SB_BOTTOM = [[-2.0, 0.0, -0.26], [2.0, 0.0, -0.26]]


def _set(length=6.0, wll=3.0, kind="web_sling", shackle=False, spreader="builtin:SB-10"):
    """A hook, a spreader and one sling choked round a part on its first padeye – as the window makes it."""
    g = LS.Graph()
    sp = g.add("spreader", ref=spreader)
    g.link(g.add("crane_hook"), sp)
    under = sp
    if shackle:
        under = g.add("shackle", wll=4.75)
        g.link(sp, under, 0)
    leg = g.add(kind, wll=wll, length=length)
    g.link(under, leg, None if shackle else 0)
    end = g.add(LS.ROUND_PART, name="A", hitch="choke", wraps=1, turn=0.0, pads=True, part="p", spot=[0, 0, 0.3])
    g.link(leg, end)
    return g, sp, leg, end


def _hang(cog=(0.0, 0.0, 0.0), length=6.0, bottom=SB_BOTTOM, ends=None, ports=(0,), ports2=(1,), top=SB_TOP, spot=0.0,
          wraps=1, **kw):
    V, T, m, c = box_beam()
    ends = ends or [W.End("A", V, T, np.array([spot, 0.0, 0.3]), W.web_sling(3.0, length), "basket", wraps=wraps,
                          pads=True, node="n9")]
    return W.from_spreader(ends, list(ports), m, np.asarray(c, float) + cog, [0.0, 0.0, 10.0], 350.0, [0, 0, 0], top,
                           bottom, 2.0, ports2=list(ports2), **kw), ends, m


def _legs(res, sh):
    return [lg for lg in res.hang.legs if lg.name not in sh.top_legs]


# ---------------------------------------------------------------------------------------------------------------------
# the hang

def test_the_box_beam_under_sb10_hangs_level_with_both_legs_alike():
    (res, sh), ends, m = _hang()
    assert res.problems == [] and not res.blocked
    a, b = _legs(res, sh)
    assert [a.name, b.name] == ["A1", "A2"]
    assert abs(a.force - b.force) <= 0.02 * max(a.force, b.force)              # the brief's 2 %
    assert res.hang.tilts[0] < 0.1 and res.hang.tilts[1] < 0.1
    up = sum(lg.force * math.cos(math.radians(lg.angle)) for lg in (a, b))
    assert up == pytest.approx(m * W.G, rel=1e-3)                              # together they hold the beam
    # each leg goes up to its own padeye; the sling is as long as it is
    pads = [(sh.pose @ sh.rest @ np.r_[q, 1.0])[:3] for q in SB_BOTTOM]
    p = res.paths[0]
    ends_at = [np.asarray(t["point"], float) for t in p.tops]
    assert p.across and sorted(t["end"] for t in p.tops) == [0, 1]
    assert all(min(np.linalg.norm(q - e) for e in ends_at) < 1e-3 for q in pads)
    assert np.linalg.norm(np.diff(p.points, axis=0), axis=1).sum() == pytest.approx(6.0, abs=0.005)
    # the beam lies across the spreader: the sling goes round it, not along it
    assert abs((sh.rest[:3, :3] @ [1.0, 0.0, 0.0])[1]) == pytest.approx(1.0, abs=1e-6)
    # rated as a basket at the legs' angle, and said: legs off the plumb, held at one place
    assert p.rating.factor == pytest.approx(1.4) and 35 < a.angle < 45
    said = " ".join(c[1] for c in p.rating.checks if c[0] == W.AMBER)
    assert "off the plumb" in said and "one place along the part" in said
    assert W.WrapPath.from_data(json.loads(json.dumps(p.data()))).across


def test_padeyes_as_far_apart_as_the_part_is_wide_say_nothing_about_the_plumb():
    (res, sh), _e, _m = _hang(length=5.0, bottom=PLUMB)
    assert res.problems == [] and res.paths[0].rating.factor == pytest.approx(2.0)
    assert sh.checks == {}


def test_shackles_come_off_the_top_of_each_leg():
    (res, sh), _e, _m = _hang(extras=[0.1], extras2=[0.1], between=[["shackle"]], between2=[["shackle"]])
    assert res.problems == []
    pads = [(sh.pose @ sh.rest @ np.r_[q, 1.0])[:3] for q in SB_BOTTOM]
    for t in res.paths[0].tops:
        assert t["target"] == "shackle"
        assert min(np.linalg.norm(q - np.asarray(t["point"], float)) for q in pads) == pytest.approx(0.1, abs=1e-3)
    a, b = _legs(res, sh)
    assert a.force == pytest.approx(b.force, rel=0.02)


def test_a_sling_too_short_says_how_long_it_must_be():
    (res, _sh), _e, _m = _hang(length=3.0)
    assert res.hang is None and "too short for a basket across the two padeyes: it needs at least 4." in res.problems[0]
    (res, _sh), _e, _m = _hang(length=4.5)                                      # it reaches, but far too flat
    assert res.blocked and any("not rated" in c[1] for c in res.paths[0].rating.checks)


def test_a_cog_past_the_slings_width_rolls_over_in_words_and_inside_it_hangs():
    (res, _sh), _e, _m = _hang(cog=(0.02, 0.0, 0.0))                             # inside the 90 mm band
    assert res.problems == [] and res.hang.tilts[0] < 2.0
    (res, _sh), _e, _m = _hang(cog=(0.10, 0.0, 0.0))
    assert res.blocked and res.problems == [W.ACROSS_ROLLS]


PLUMB = [[-0.2, 0, -0.26], [0.2, 0, -0.26]]                                   # as far apart as the beam is wide


@pytest.mark.parametrize("side", (0.0, 0.01, 0.04, -0.04))
def test_padeyes_over_the_parts_sides_hold_a_cog_beside_the_middle(side):
    """Friction holds the sling's middle where it lies: a leg that leaves the beam at its other corner is no slip (the
    first solver shared the free sling anew each round, slipped 150 mm for it and said that the load rolls over)."""
    (res, sh), (e,), _m = _hang(cog=(0.0, side, 0.0), bottom=PLUMB)
    assert res.problems == [] and max(res.hang.tilts) < 1.0 and e.split == 0.0
    a, b = (lg.force for lg in _legs(res, sh))
    # statics: the CoG between two plumb legs 0.4 m apart
    assert max(a, b) / (a + b) == pytest.approx(0.5 + abs(side) / 0.4, abs=0.015)


def test_one_shackle_more_on_one_side_still_hangs_level():
    (res, sh), _e, _m = _hang(extras=[0.1], extras2=[0.0])
    a, b = _legs(res, sh)
    assert res.problems == [] and max(res.hang.tilts) < 0.1 and a.force == pytest.approx(b.force, rel=0.02)


def test_the_sling_slides_until_friction_holds_the_rest(monkeypatch):
    """0602's capstan rule: the legs may differ by e^(mu x angle round the part), more and the sling slides."""
    (res, sh), (e,), _m = _hang(cog=(0.0, 0.02, 0.0), bottom=PLUMB)
    a, b = (lg.force for lg in _legs(res, sh))
    assert e.split == 0.0 and 1.02 < max(a, b) / min(a, b) <= math.exp(e.sling.mu * math.radians(e.wrap.wrap_angle))
    assert any("do not pull alike" in n for n in res.notes) and not any("slid" in n for n in res.notes)
    first = max(a, b) / min(a, b)
    monkeypatch.setitem(W.MU, "web_sling", 0.05)
    (res, sh), (e,), _m = _hang(cog=(0.0, 0.02, 0.0), bottom=PLUMB)
    a, b = _legs(res, sh)
    hard, soft = (a, b) if a.force > b.force else (b, a)
    assert res.problems == [] and e.split != 0.0 and any("until friction held it" in n for n in res.notes)
    assert hard.force / soft.force <= math.exp(0.05 * math.radians(e.wrap.wrap_angle)) * (1 + 1e-6) < first
    assert sum(np.linalg.norm(np.diff(p.points, axis=0), axis=1).sum() for p in res.paths) == pytest.approx(6.0, abs=0.005)
    monkeypatch.setitem(W.MU, "web_sling", 0.005)                               # nothing holds it: said, never drawn as fine
    (res, _sh), _e, _m = _hang(cog=(0.0, 0.02, 0.0), bottom=PLUMB)
    assert res.blocked and ("slides out" in res.problems[0] or res.problems == [W.ACROSS_ROLLS])


def _frame(half):
    """The box beam in two baskets under LF-20, its bottom padeyes ``half`` m either side of the middle."""
    V, T, m, c = box_beam()
    ends = [W.End(nm, V, T, np.array([x, 0.0, 0.3]), W.web_sling(2.0, 5.0), "basket", pads=True, node=f"n{nm}")
            for nm, x in zip("AB", (-2.2, 2.2))]
    f = LS.default_lookup("builtin:LF-20")["rigging"]
    P = [[p[0], math.copysign(half or abs(p[1]), p[1]), p[2]] for p in f["bottom"]]
    left, right = [i for i in range(4) if P[i][0] < 0], [i for i in range(4) if P[i][0] > 0]
    (res, sh), _e, _m = _hang(ends=ends, ports=(left[0], right[0]), ports2=(left[1], right[1]), bottom=P,
                              top=[p[:3] for p in f["top"]])
    return res, sh


def test_two_baskets_across_a_frame_share_the_beam():
    res, sh = _frame(0.3)
    assert res.problems == [] and max(res.hang.tilts) < 0.1
    F = [lg.force for lg in _legs(res, sh)]
    assert len(F) == 4 and max(F) == pytest.approx(min(F), rel=0.02)
    assert not any("one place along the part" in x[1] for p in res.paths for x in p.rating.checks)


def test_a_wide_frame_on_two_top_padeyes_rocks():
    """Worked by hand: the frame turns about its two in-line top padeyes, t = 0.42 m above the bottom ones; half its
    padeyes' distance b, half the beam's width a = 0.2, the CoG h = 0.15 above the corners the legs hold: the frame tilts
    by x, the beam by x b / a, and it is steady only while t > h (b / a)^2 (b < 0.33 m, a little more for the frame's
    own weight)."""
    res, _sh = _frame(None)                                                     # LF-20's own: b = 1.13 m
    assert res.blocked and res.problems == [W.ACROSS_ROLLS]


def test_the_harder_leg_counts_twice():
    legs = [{"force": 1000.0, "angle": 0.0}, {"force": 3000.0, "angle": 0.0}]
    assert W.carried_by("basket", legs) == pytest.approx(4000.0 / W.G)
    assert W.carried_by("basket", legs, across=True) == pytest.approx(6000.0 / W.G)


# ---------------------------------------------------------------------------------------------------------------------
# the set: format, words, rating

def test_an_old_set_reads_and_writes_the_same():
    for g in (LS.beam_round_part_set(), LS.round_part_set(1, hitch="basket"), LS.template("frame on 2 legs"),
              LS.template("4 legs")):
        text = g.to_json()
        h = LS.Graph.from_json(text)
        assert h.to_json() == text and LS.problems(h, solving=False) == []
        assert not any(LS.across(h, n["id"]) for n in h.nodes)
        assert LS.flatten(h).data() == LS.flatten(g).data()
    plan = W.spreader_plan(LS.beam_round_part_set())
    assert plan["ports2"] == {} and plan["top2"] == {}


@pytest.mark.parametrize("shackle", (False, True))
def test_the_button_gives_the_sling_a_second_padeye_and_takes_it_off_again(shackle):
    g, sp, leg, end = _set(shackle=shackle)
    before = g.data()
    assert GL.across_refusal(g, end) == ""
    GL.put_across(g, end)
    assert g.node(end)["hitch"] == "basket" and LS.across(g, end) and LS.across(g, leg)
    assert LS.problems(g) == []
    ways = LS.sling_ways(g, leg)
    assert [(w[0], w[1], len(w[2])) for w in ways] == [(sp, 0, int(shackle)), (sp, 1, int(shackle))]
    assert [k["in"] for k in LS.ins_in_order(g, leg)] == [0, 1]
    assert len([n for n in g.nodes if n["kind"] == "shackle"]) == 2 * int(shackle)
    plan = W.spreader_plan(g)
    assert (plan["ports"][end], plan["ports2"][end]) == (0, 1)
    assert (plan["extra2"][end] > 0.02) == shackle and plan["extra"] == plan["extra2"]
    assert LS.Graph.from_json(g.to_json()).data() == g.data()
    n = len(g.nodes)
    GL.put_across(g, end)                                                     # once more: nothing more
    assert len(g.nodes) == n
    assert GL.take_across(g, end) and not GL.take_across(g, end)
    g.node(end)["hitch"] = "choke"
    after = g.data()
    assert after["nodes"] == before["nodes"] and after["links"] == before["links"]


def test_it_picks_the_nearest_free_padeye():
    g, sp, leg, end = _set(spreader="builtin:LF-20")
    GL.put_across(g, end)
    P = LS.spreader_bottom(g.node(sp))
    a, b = (w[1] for w in LS.sling_ways(g, leg))
    d = [math.dist(P[a], P[i]) for i in range(4) if i != a]
    assert math.dist(P[a], P[b]) == pytest.approx(min(d))


def test_what_cannot_go_across_is_refused_in_words():
    card = LS.beam_round_part_set()                                           # both padeyes taken
    assert "no free bottom padeye" in GL.across_refusal(card, GP.round_parts(card)[0])
    plain = LS.round_part_set(1)
    assert "put a spreader above" in GL.across_refusal(plain, GP.round_parts(plain)[0])
    g, *_x, end = _set()
    g.node(g.parent(end))["kind"] = "chain"
    assert "chain" in GL.across_refusal(g, end)
    with pytest.raises(ValueError, match="chain"):
        GL.put_across(g, end)


def test_problems_say_what_two_ways_up_may_be():
    def words(change):
        g, sp, leg, end = _set()
        GL.put_across(g, end)
        change(g, sp, leg, end)
        g.touch()
        return " ".join(LS.problems(g))
    assert "only a basket round a part hangs from two padeyes" in words(lambda g, s, l, e: g.node(e).update(hitch="choke"))
    assert "Two links use the same port" in words(lambda g, s, l, e: g.ins(l)[1].update(port=0))
    assert "say which end of the sling" in words(lambda g, s, l, e: g.ins(l)[1].pop("in"))

    def hook(g, s, l, e):
        g.ins(l)[1]["from"] = g.starts()[0]["id"]
    assert "bottom padeyes of one spreader" in words(hook)
    # every other piece with two ways in is refused as before
    g = LS.Graph()
    ml = g.add("master_link", wll=5.0)
    g.link(g.add("crane_hook"), ml)
    sh, pt = g.add("shackle", wll=3.0), g.add("lift_point")
    for i in range(2):
        c = g.add("chain", grade=8, diameter=10, length=2.0)
        g.link(ml, c, i)
        g.link(c, sh)
    g.link(sh, pt)
    assert "Two ways meet again" in " ".join(LS.problems(g))


@pytest.mark.parametrize("shackle", (False, True))
def test_the_set_rates_it_as_one_sling(shackle):
    g, sp, leg, end = _set(shackle=shackle, wll=3.0)
    GL.put_across(g, end)
    r = LS.rate(g, angles={leg: 40.0}, hitch={end: 1.4}, load=2100.0)
    assert r.problems == [] and r.rating == pytest.approx(4200.0)              # once, not once per padeye
    assert r.row(leg).use == pytest.approx(0.5) and r.row(leg).share == pytest.approx(1.0)
    if shackle:                                                                # each shackle: its leg's pull
        for n in g.nodes:
            if n["kind"] == "shackle":
                assert r.row(n["id"]).use == pytest.approx(1050.0 / math.cos(math.radians(40.0)) / 4750.0)
    assert LS.rate(g).rating == pytest.approx(1.4 * 3000.0)                    # before it hangs: legs up to 45°
    assert LS.mass(g) == pytest.approx(350.0 + sum(LS.numbers(n).mass or 0.0 for n in g.nodes if n["id"] != sp))
    assert "across two padeyes" in " ".join(i.label for i in LIST.gear(g).items)


def test_a_group_keeps_which_end_is_where():
    """A spreader saved as a set of its own, a basket across its two ends below the group."""
    inner = LS.Graph()
    sp = inner.add("spreader", ref="builtin:SB-10")
    inner.link(inner.add("crane_hook"), sp)
    for i in range(2):
        inner.link(sp, inner.add("lift_point", name="AB"[i]), i)
    g = LS.Graph()
    grp = g.add("group", graph=inner.data())
    g.link(g.add("crane_hook"), grp)
    leg = g.add("web_sling", wll=3.0, length=6.0)
    for i in range(2):
        g.link(grp, leg, i)
        g.links[-1]["in"] = i
    g.link(leg, g.add(LS.ROUND_PART, name="A", hitch="basket"))
    flat = LS.flatten(g)
    assert [w[1] for w in LS.sling_ways(flat, leg)] == [0, 1] and LS.problems(flat, solving=False) == []


# ---------------------------------------------------------------------------------------------------------------------
# the canvas

def test_the_canvas_lays_it_out_and_a_removed_shackle_moves_the_rest_up():
    g, sp, leg, end = _set(shackle=True)
    GL.put_across(g, end)
    xy = GL.layout(g)
    sh = [n["id"] for n in g.nodes if n["kind"] == "shackle"]
    assert xy[sh[0]][1] == xy[sh[1]][1] and xy[sh[0]][0] != xy[sh[1]][0]       # side by side
    assert xy[leg][0] == pytest.approx(sum(xy[s][0] for s in sh) / 2) and xy[leg][1] > xy[sh[0]][1]
    assert GL.fold(g).hide == []
    ok, words = GL.remove(g, sh[1])
    assert ok and "moved up" in words and LS.problems(g) == [] and LS.across(g, end)
    ways = LS.sling_ways(g, leg)
    assert [(w[1], len(w[2])) for w in ways] == [(0, 1), (1, 0)]
    g2 = LS.Graph(g.data())
    d = GL.decide(g2, g2.starts()[0]["id"], moving=leg)
    assert not d.ok or GL.apply(g2, d, moving=leg)                             # a drag never raises
    GL.remove(g, leg)
    assert end not in [n["id"] for n in g.nodes]


# ---------------------------------------------------------------------------------------------------------------------
# what the independent tester found (each failed before its fix)

def _two(cog, lengths=(5.0, 5.0), at=(-1.5, 1.5), half=2.0):
    """The box beam in two baskets, their padeyes ``half`` m along the spreader and 0.2 m either side of it."""
    V, T, _m, _c = box_beam()
    ends = [W.End(n, V, T, np.array([x, 0.0, 0.3]), W.web_sling(3.0, ln), "basket", pads=True, node=n)
            for n, x, ln in zip("AB", at, lengths)]
    top = [p[:3] for p in LS.default_lookup("builtin:LF-20")["rigging"]["top"]]
    B = [[-half, -0.2, -0.2], [-half, 0.2, -0.2], [half, -0.2, -0.2], [half, 0.2, -0.2]]
    (res, sh), ends, _m = _hang(cog=cog, ends=ends, ports=(0, 2), ports2=(1, 3), bottom=B, top=top)
    return res, sh, ends


def _ratios(res, sh, ends):
    """Per sling (its harder leg / its softer leg, what friction holds)."""
    out = []
    for e in ends:
        f = [lg.force for lg in _legs(res, sh) if lg.name in e.leg_names]
        out.append((max(f) / min(f), math.exp(e.sling.mu * math.radians(e.wrap.wrap_angle))))
    return out


def test_two_slings_never_differ_more_than_friction_holds():
    """Both slid in turn and undid each other: 5.0 times was accepted where friction holds 2.2."""
    res, sh, ends = _two((0.0, 0.10, 0.0))
    assert res.problems == [] and ends[0].split != 0.0
    assert all(r <= hold * (1 + 2e-3) for r, hold in _ratios(res, sh, ends))
    res, _sh, _e = _two((0.0, 0.12, 0.0))                                      # a little further: refused in words
    assert res.blocked and res.problems == [W.ACROSS_ROLLS]


def test_the_slide_stops_where_friction_first_holds():
    """A slide that went too far in one step called a load that hangs "would roll over"."""
    (res, sh), ends, _m = _hang(cog=(0.0, 0.08, 0.0), bottom=PLUMB)
    ((ratio, hold),) = _ratios(res, sh, ends)
    assert res.problems == [] and 0.0 < abs(ends[0].split) < 0.1 and res.hang.tilts[0] < 10
    assert hold * 0.9 < ratio <= hold * (1 + 1e-6)                             # just held, not far past it


def test_a_load_that_is_still_moving_is_never_drawn_as_fine(monkeypatch):
    """Stopped after two rounds the sling's place is not known yet: said, where it was drawn as a good hang."""
    monkeypatch.setattr(W, "ACROSS_ROUNDS", 2)
    (res, _sh), _e, _m = _hang(cog=(0.0, 0.05, 0.0), bottom=PLUMB, max_rounds=1)
    assert res.blocked and any("does not come to rest" in p for p in res.problems)
    monkeypatch.setattr(W, "ACROSS_ROUNDS", 24)
    (res, _sh), _e, _m = _hang(cog=(0.0, 0.05, 0.0), bottom=PLUMB, max_rounds=1)
    assert res.problems == [] and res.rounds > 2


def test_a_slope_along_the_part_is_not_a_roll():
    """Slings of 4 and 7 m: the beam slopes 40 degrees along itself, held by two slings - it does not roll."""
    res, _sh, _e = _two((0.0, 0.0, 0.0), (4.0, 7.0), (-1.0, 1.0), 1.0)
    assert W.ACROSS_ROLLS not in res.problems and res.hang.tilts[0] > 30


@pytest.mark.parametrize("bottom", (PLUMB, SB_BOTTOM))
def test_the_length_it_asks_for_is_long_enough(bottom):
    """"It needs at least 1.11 m" was said to a sling of 1.11 m."""
    (res, _sh), _e, _m = _hang(length=1.1, bottom=bottom)
    need = float(re.search(r"at least ([\d.]+) m", res.problems[0]).group(1))
    (res, _sh), _e, _m = _hang(length=need, bottom=bottom)
    assert res.hang is not None and not any("at least" in p for p in res.problems)


@pytest.mark.parametrize("others", (1, 2))
def test_the_shackles_of_one_leg_carry_what_two_drops_carry(others):
    """With three drops or more two of them carry: the sling counted so, its shackles only a third."""
    g = LS.Graph()
    sp = g.add("spreader", ref="builtin:LF-20")
    g.link(g.add("crane_hook"), sp)
    legs, ends = [], []
    for i in range(1 + others):
        s, leg = g.add("shackle", wll=2.0), g.add("web_sling", wll=3.0, length=5.0)
        g.link(sp, s, i)
        g.link(s, leg)
        ends.append(g.add(LS.ROUND_PART, name="ABC"[i], hitch="basket"))
        g.link(leg, ends[-1])
        legs.append(leg)
    GL.put_across(g, ends[0])
    r = LS.rate(g, angles={legs[0]: 40.0}, hitch={e: 1.4 if i == 0 else 2.0 for i, e in enumerate(ends)}, load=4000.0)
    use = [x.use for x in r.rows if x.title == "shackle A"]
    assert len(use) == 2 and use == pytest.approx([4000 / 2 / 2 / math.cos(math.radians(40.0)) / 2000] * 2)
