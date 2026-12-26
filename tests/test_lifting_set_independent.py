"""Independent tests of core/lifting_set.py (task 0479), worked out by hand from the brief and the standards.

EN 818-4 (chain), EN 13414-1 (wire), EN 1492 (round slings), uniform load method:
  1 leg x1.0; 2 legs x1.4 (beta <= 45 deg), x1.0 (45 < beta <= 60); 3-4 legs x2.1 / x1.5; above 60 deg not rated.
ASME B30.9 trigonometric method: N x WLL_leg x cos(beta), N = legs for 1-2, N = 2 for 3-4.
Grade 8 single-leg WLLs: 7 mm 1.5 t, 8 mm 2.0 t, 10 mm 3.15 t, 13 mm 5.3 t, 16 mm 8.0 t, 18 mm 10 t, 20 mm 12.5 t,
22 mm 15 t.
"""

from __future__ import annotations

import json
import math

import pytest

from fresing_render.core import lifting_gear as GEAR
from fresing_render.core import lifting_set as LS

G8 = {7: 1500.0, 8: 2000.0, 10: 3150.0, 13: 5300.0, 16: 8000.0, 18: 10000.0, 20: 12500.0, 22: 15000.0}
EQ = "equalised"   # task 0689: these tests check the EN uniform-load table; "rigid" (two legs carry) is the default now


def _set(legs: int, diameters=None, shackle_t=None, method="uniform"):
    """A hand-made set: crane hook -> master link (big) -> n chain legs (-> shackle) -> lift points."""
    g = LS.Graph()
    g.method = method
    top = g.add("crane_hook")
    ml = g.add("master_link" if legs <= 2 else "quad_set", wll=100.0)  # 100 t: never the limit
    g.link(top, ml)
    legs_ids, shackles = [], []
    for i in range(legs):
        d = (diameters or [10] * legs)[i]
        leg = g.add("chain", grade=8, diameter=d, length=2.0, shorten_links=0)
        g.link(ml, leg, port=i)
        last = leg
        if shackle_t is not None:
            s = g.add("shackle", wll=shackle_t, style="bow")
            g.link(leg, s)
            last = s
            shackles.append(s)
        end = g.add("lift_point", name="ABCD"[i])
        g.link(last, end)
        legs_ids.append(leg)
    return g, legs_ids, shackles


# ---------------------------------------------------------------- factors

@pytest.mark.parametrize("legs, beta, want", [
    (1, 0.0, 1.0),
    (2, 0.0, 1.4), (2, 30.0, 1.4), (2, 45.0, 1.4),        # <= 45: 1.4
    (2, 45.5, 1.0), (2, 60.0, 1.0),                        # 45 < b <= 60: 1.0
    (2, 60.5, None),                                       # above 60: not rated
    (3, 10.0, 2.1), (4, 45.0, 2.1), (4, 50.0, 1.5), (3, 60.0, 1.5),
    (4, 61.0, None),
    (5, 30.0, 2.1),                                        # more than 4 count as 4
])
def test_set_ind_uniform_factors(legs, beta, want):
    got = LS.factor(legs, beta, "uniform")
    if want is None:
        assert got is None
    else:
        assert got == pytest.approx(want)


@pytest.mark.parametrize("legs, beta, want", [
    (1, 0.0, 1.0),
    (2, 30.0, 2 * math.cos(math.radians(30))),    # 2 cos 30 = 1.7321
    (2, 50.0, 2 * math.cos(math.radians(50))),    # 1.2856
    (3, 30.0, 2 * math.cos(math.radians(30))),    # rigid load: only 2 carry
    (4, 40.0, 2 * math.cos(math.radians(40))),    # 1.5321
])
def test_set_ind_trig_factors(legs, beta, want):
    assert LS.factor(legs, beta, "trig") == pytest.approx(want, rel=1e-6)


# ---------------------------------------------------------------- numbers of a leg

@pytest.mark.parametrize("d", sorted(G8))
def test_set_ind_grade8_chain_table(d):
    g = LS.Graph()
    n = g.add("chain", grade=8, diameter=d, length=1.0)
    assert LS.numbers(g.node(n)).wll == pytest.approx(G8[d], rel=1e-3)


def test_set_ind_grade10_is_125_percent_of_grade8():
    # 10 mm: grade 8 3.15 t -> grade 10 ~ 1.25 x 3.15 = 3.94 t (EN 818 grade 10 tables give 4.0 t)
    g = LS.Graph()
    n = g.add("chain", grade=10, diameter=10, length=1.0)
    assert LS.numbers(g.node(n)).wll == pytest.approx(1.25 * 3150.0, rel=0.03)


def test_set_ind_chain_pitch_and_shortening():
    # pitch = 3 d = 0.030 m; 5 whole links off 2.5 m: 2.5 - 5 x 0.03 = 2.35 m
    g = LS.Graph()
    n = g.add("chain", grade=8, diameter=10, length=2.5, shorten_links=5)
    num = LS.numbers(g.node(n))
    assert num.pitch == pytest.approx(0.030, abs=1e-9)
    assert num.length == pytest.approx(2.35, abs=1e-6)


# ---------------------------------------------------------------- ratings

def test_set_ind_four_legs_uniform_30deg():
    # 2.1 x 3150 = 6615 kg; master link 100 t, no shackles
    g, legs, _ = _set(4)
    r = LS.rate(g, angles=30.0, multi=EQ)
    assert r.rating == pytest.approx(6615.0, rel=1e-6)
    assert r.method == "uniform"


def test_set_ind_three_legs_uniform_50deg():
    # 3 legs at 50 deg: 1.5 x 3150 = 4725
    g, _, _ = _set(3)
    assert LS.rate(g, angles=50.0, multi=EQ).rating == pytest.approx(4725.0, rel=1e-6)


def test_set_ind_two_legs_mixed_wll_smallest_counts():
    # 10 mm and 8 mm at 30 deg: 1.4 x min(3150, 2000) = 2800
    g, _, _ = _set(2, diameters=[10, 8])
    assert LS.rate(g, angles=30.0).rating == pytest.approx(2800.0, rel=1e-6)


def test_set_ind_largest_angle_counts():
    # 2 legs, 20 and 50 deg: beta = 50 -> factor 1.0 -> 3150
    g, legs, _ = _set(2)
    r = LS.rate(g, angles={legs[0]: 20.0, legs[1]: 50.0})
    assert r.rating == pytest.approx(3150.0, rel=1e-6)


def test_set_ind_above_60_not_rated():
    g, _, _ = _set(4)
    assert LS.rate(g, angles=65.0).rating is None


def test_set_ind_trig_two_legs():
    # 2 x 3150 x cos 40 = 4826.1
    g, _, _ = _set(2, method="trig")
    r = LS.rate(g, angles=40.0)
    assert r.rating == pytest.approx(2 * 3150 * math.cos(math.radians(40)), rel=1e-6)
    assert r.method == "trig"


def test_set_ind_trig_four_legs_only_two_carry():
    # 4 legs: N = 2 -> 2 x 3150 x cos 30 = 5456.1 (not 4 x ...)
    g, _, _ = _set(4)
    r = LS.rate(g, angles=30.0, method="trig")
    assert r.rating == pytest.approx(2 * 3150 * math.cos(math.radians(30)), rel=1e-6)


def test_set_ind_shackle_limits_four_leg_set():
    # chain alone: 2.1 x 3150 = 6615; each shackle carries its leg's share rating / 2.1, so with 2 t shackles
    # rating = 2.1 x 2000 = 4200, named "limited by the shackle ..."
    g, legs, shackles = _set(4, shackle_t=2.0)
    r = LS.rate(g, angles=30.0, multi=EQ)
    assert r.rating == pytest.approx(4200.0, rel=1e-6)
    assert r.weakest in shackles
    assert "limited by the shackle" in r.words


def test_set_ind_big_shackles_do_not_limit():
    g, legs, shackles = _set(4, shackle_t=4.75)
    r = LS.rate(g, angles=30.0, multi=EQ)
    assert r.rating == pytest.approx(6615.0, rel=1e-6)
    assert r.weakest not in shackles
    # each shackle's need = 6615 / 2.1 = 3150 kg, use 3150 / 4750 = 0.663
    row = r.row(shackles[0])
    assert row.need == pytest.approx(3150.0, rel=1e-6)
    assert row.use == pytest.approx(3150.0 / 4750.0, rel=1e-6)


def test_set_ind_single_leg_with_small_shackle():
    # 1 leg 10 mm (3150) with a 1.5 t shackle: rating 1500, limited by the shackle
    g, _, shackles = _set(1, shackle_t=1.5)
    r = LS.rate(g, angles=0.0)
    assert r.rating == pytest.approx(1500.0, rel=1e-6)
    assert r.weakest == shackles[0]
    assert "shackle" in r.words


def test_set_ind_master_link_limits():
    # 2 legs at 30: 1.4 x 3150 = 4410; a 3 t master link above carries the whole load -> rating 3000
    g, _, _ = _set(2)
    ml = [n for n in g.nodes if n["kind"] == "master_link"][0]
    ml["wll"] = 3.0
    r = LS.rate(g, angles=30.0)
    assert r.rating == pytest.approx(3000.0, rel=1e-6)
    assert r.weakest == ml["id"]


def test_set_ind_uses_at_a_load():
    # 4 legs 30 deg, load 3000 kg: each leg 3000 / 2.1 = 1428.6 kg -> use 1428.6 / 3150 = 0.4535
    g, legs, _ = _set(4)
    r = LS.rate(g, angles=30.0, load=3000.0, multi=EQ)
    assert r.row(legs[0]).use == pytest.approx(3000.0 / 2.1 / 3150.0, rel=1e-4)


def test_set_ind_template_four_legs_rating():
    # template "4 legs", 13 mm grade 8, 6.5 t shackles: 2.1 x 5300 = 11130 (quad set QS8-13 must carry it or limit)
    g = LS.template("4 legs", diameter=13, shackle=6.5)
    r = LS.rate(g, angles=30.0, multi=EQ)
    qs = [n for n in g.nodes if n["kind"] == "quad_set"][0]
    qs_wll = LS.numbers(qs).wll
    assert r.rating == pytest.approx(min(11130.0, qs_wll), rel=1e-3)


def test_set_ind_template_mass_one_leg():
    # "1 leg": 2.5 m of 10 mm chain at 2.2 kg/m (EN 818-2) = 5.5 kg + the shackle's mass
    g = LS.template("1 leg")
    sh = [n for n in g.nodes if n["kind"] == "shackle"][0]
    assert LS.mass(g) == pytest.approx(5.5 + LS.numbers(sh).mass, rel=0.01)


# ---------------------------------------------------------------- graph and problems

def test_set_ind_ids_never_reused():
    g = LS.Graph()
    a = g.add("crane_hook")
    b = g.add("chain", grade=8, diameter=10, length=1.0)
    g.remove(b)
    c = g.add("chain", grade=8, diameter=10, length=1.0)
    assert c not in (a, b)
    g2 = LS.Graph.from_json(g.to_json())
    d = g2.add("shackle", wll=2.0)
    assert d not in (a, b, c)


def test_set_ind_json_round_trip_keeps_everything():
    g = LS.template("spreader")
    g.nodes[1]["pos"] = [1.25, -3.5]
    g.nodes[2]["my_note"] = "kept"
    text = g.to_json()
    g2 = LS.Graph.from_json(text)
    assert json.loads(g2.to_json()) == json.loads(text)
    assert g2.node(g.nodes[1]["id"])["pos"] == [1.25, -3.5]
    assert g2.node(g.nodes[2]["id"])["my_note"] == "kept"


def test_set_ind_json_nan_refused():
    text = LS.template("1 leg").to_json().replace('"length": 2.5', '"length": NaN')
    assert "NaN" in text
    with pytest.raises(ValueError):
        LS.Graph.from_json(text)


@pytest.mark.parametrize("name, ends", [("1 leg", 1), ("2 legs", 2), ("4 legs", 4), ("spreader", 4),
                                         ("hoist", 2)])
def test_set_ind_templates_clean(name, ends):
    g = LS.template(name)
    assert len(LS.ends_of(g)) == ends
    assert LS.problems(g, points=ends) == []


def test_set_ind_problem_loop():
    g, legs, _ = _set(2)
    ml = [n["id"] for n in g.nodes if n["kind"] == "master_link"][0]
    ends = [n["id"] for n in g.nodes if n["kind"] == "lift_point"]
    g.remove(ends[0])
    g.link(legs[0], ml)  # leg back up into the master link
    probs = LS.problems(g)
    assert probs and all(isinstance(p, str) for p in probs)
    assert any("loop" in p.lower() for p in probs)


def test_set_ind_problem_leg_into_leg():
    g = LS.Graph()
    a = g.add("crane_hook")
    l1 = g.add("chain", grade=8, diameter=10, length=1.0)
    l2 = g.add("wire", wll=2.0, length=1.0)
    e = g.add("lift_point", name="A")
    g.link(a, l1)
    g.link(l1, l2)
    g.link(l2, e)
    assert LS.problems(g, points=1)


def test_set_ind_problem_split_that_joins():
    g = LS.Graph()
    a = g.add("crane_hook")
    ml = g.add("master_link", wll=10.0)
    l1 = g.add("chain", grade=8, diameter=10, length=1.0)
    l2 = g.add("chain", grade=8, diameter=10, length=1.0)
    s = g.add("shackle", wll=12.0)
    e = g.add("lift_point", name="A")
    g.link(a, ml)
    g.link(ml, l1, port=0)
    g.link(ml, l2, port=1)
    g.link(l1, s)
    g.link(l2, s)
    g.link(s, e)
    probs = LS.problems(g, points=1)
    assert probs and all(isinstance(p, str) for p in probs)


def test_set_ind_problem_node_without_way_to_start():
    g = LS.template("1 leg")
    g.add("shackle", wll=2.0)  # floating
    assert LS.problems(g, points=1)


def test_set_ind_two_starts_later_version():
    g = LS.template("1 leg")
    h = g.add("hoist_hook")
    l2 = g.add("chain", grade=8, diameter=10, length=1.0)
    e2 = g.add("lift_point", name="B")
    g.link(h, l2)
    g.link(l2, e2)
    probs = LS.problems(g, points=2)
    assert any("Multi-crane lift…" in p for p in probs)          # task 0611: was "comes next"
    assert LS.problems(g, points=2, solving=False) == []


def test_set_ind_ends_versus_points_words():
    g = LS.template("4 legs")
    probs = LS.problems(g, points=6)
    assert any("pick which 4 points" in p for p in probs)
    assert LS.problems(g, points=4) == []


def test_set_ind_shorten_links_on_a_wire_is_a_problem():
    # shorten_links is chain only
    g = LS.Graph()
    a = g.add("crane_hook")
    w = g.add("wire", wll=2.0, length=2.0, shorten_links=3)
    e = g.add("lift_point", name="A")
    g.link(a, w)
    g.link(w, e)
    # said somewhere: by the set's problems or by its rating
    assert LS.problems(g, points=1) or LS.rate(g).problems


def test_set_ind_problems_names_a_leg_without_a_wll():
    # an 11 mm grade 8 chain is in no table and has no WLL: the set cannot be used -> problems() must say so
    # ("Everything that keeps a set from being used"); rate() does say it, problems() did not.
    g = LS.template("1 leg")
    g.nodes[1]["diameter"] = 11
    assert LS.rate(g).rating is None
    assert LS.problems(g, points=1)


def test_set_ind_problems_names_a_leg_shortened_to_nothing():
    # 2.5 m chain shortened by 200 links of 0.03 m = -3.5 m: no leg left
    g = LS.template("1 leg")
    g.nodes[1]["shorten_links"] = 200
    assert LS.problems(g, points=1)


@pytest.mark.parametrize("rubbish", [
    None, {}, [], "text", 42, {"nodes": "x"}, {"nodes": [{"id": 1}], "links": [{"from": 1}]},
    {"nodes": [{"id": "n1", "kind": "chain", "length": float("nan"), "diameter": -3}], "links": []},
    {"nodes": [{"id": "n1", "kind": "nonsense"}], "links": [{"from": "n1", "to": "n9"}]},
    {"nodes": [{"id": "n1", "kind": "crane_hook"}, {"id": "n1", "kind": "lift_point"}], "links": []},
    {"nodes": [None, 3, "x"], "links": [None]},
])
def test_set_ind_problems_never_raise(rubbish):
    probs = LS.problems(rubbish, points=2)
    assert isinstance(probs, list) and probs
    assert all(isinstance(p, str) and p for p in probs)


# ---------------------------------------------------------------- library 1.0 items

def _item(cls):
    return [i for i in GEAR.builtins() if i.data.get("class") == cls][0].data


def test_set_ind_from_old_four_leg_sling_with_2t_shackle():
    # CH8-4L-10: 3.15 t per leg, 4 legs. At 30 deg: 2.1 x 3150 = 6615, but SH-2 (2 t) at each end -> 4200
    sling = _item("CH8-4L-10")
    before = json.dumps(sling, sort_keys=True)
    g = LS.from_old(sling=sling, shackle=_item("SH-2"))
    assert json.dumps(sling, sort_keys=True) == before          # the file's data unchanged
    assert len(LS.ends_of(g)) == 4
    assert LS.problems(g, points=4) == []
    assert LS.rate(g, angles=30.0, multi=EQ).rating == pytest.approx(4200.0, rel=1e-6)


def test_set_ind_from_old_two_leg_wire_no_shackle():
    # WR-2L-20: 4.2 t per leg; at 50 deg: 1.0 x 4200 = 4200 (no master-link WLL in the old file)
    g = LS.from_old(sling=_item("WR-2L-20"))
    assert len(LS.ends_of(g)) == 2
    assert LS.rate(g, angles=50.0).rating == pytest.approx(4200.0, rel=1e-6)
