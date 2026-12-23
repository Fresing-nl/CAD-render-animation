"""Task 0479 (Lifting G1): a set of lifting gear as a node graph – the format, the refusals, the templates, the
ratings (uniform load method and trigonometric), the weakest item, old 1.0 files read as a graph."""

import json
import math

import pytest

from fresing_render.core import lifting_gear as LG
from fresing_render.core import lifting_library as LL
from fresing_render.core import lifting_set as LS

EQ = "equalised"   # task 0689: these tests check the EN uniform-load table; "rigid" (two legs carry) is the default now


def chain_set(legs=2, shackle=None, method="uniform"):
    """crane hook → master link (quad set for 3–4) → legs → (shackles) → lift points, all inline."""
    g = LS.Graph()
    g.method = method
    top = g.add("crane_hook", pos=[0, 0])
    ml = g.add("quad_set" if legs > 2 else "master_link", wll=20.0, pos=[0, -1])
    g.link(top, ml)
    for i in range(legs):
        leg = g.add("chain", grade=8, diameter=10, length=2.0, pos=[i, -2])
        g.link(ml, leg, port=i if legs > 1 else None)
        last = leg
        if shackle:
            s = g.add("shackle", wll=shackle[i] if isinstance(shackle, (list, tuple)) else shackle, pos=[i, -3])
            g.link(leg, s)
            last = s
        e = g.add("lift_point", pos=[i, -4])
        g.link(last, e)
    return g


# ---------------------------------------------------------------------------------------------------------------------
# format

def test_json_round_trip_keeps_everything_and_the_canvas():
    g = LS.template("4 legs", shackle=4.75)
    g.node("n1")["pos"] = [12.5, -3.25]
    g.extra["note"] = "kept"
    text = g.to_json()
    back = LS.Graph.from_json(text)
    assert back.data() == g.data()
    assert back.node("n1")["pos"] == [12.5, -3.25]
    assert json.loads(back.to_json()) == json.loads(text)


def test_ids_are_never_reused():
    g = LS.template("2 legs")
    last = g.nodes[-1]["id"]
    g.remove(last)
    new = g.add("lift_point")
    assert new != last
    assert len({n["id"] for n in g.nodes}) == len(g.nodes)


def test_nan_is_refused_on_reading():
    with pytest.raises(ValueError):
        LS.Graph.from_json('{"nodes": [{"id": "n1", "kind": "crane_hook", "pos": [NaN, 0]}], "links": []}')


@pytest.mark.parametrize("name", LS.TEMPLATES)
def test_every_template_is_a_good_set(name):
    g = LS.template(name)
    assert LS.problems(g) == []
    ends = LS.ends_of(g)
    assert len(ends) == {"1 leg": 1, "2 legs": 2, "4 legs": 4, "spreader": 4, "hoist": 2}[name]
    assert LS.problems(g, len(ends)) == []
    r = LS.rate(g, 30)
    assert r.rating and r.rating > 0 and r.weakest
    back = LS.Graph.from_json(g.to_json())
    assert back.data() == g.data()


def test_templates_with_wire_and_round_slings_and_without_shackles():
    for material in ("wire", "round_sling"):
        g = LS.template("2 legs", material=material, wll=2.0)
        assert LS.problems(g) == []
        assert LS.rate(g, 30).rating == pytest.approx(2800.0)
    g = LS.template("4 legs", shackle=None)
    assert not any(n["kind"] == "shackle" for n in g.nodes) and LS.problems(g) == []


# ---------------------------------------------------------------------------------------------------------------------
# refusals – a list of plain sentences, never an exception

def words(g, *a, **k):
    return " | ".join(LS.problems(g, *a, **k))


def test_refuses_a_loop():
    g = chain_set(1)
    g.link("n4", "n2")                      # the lift point back to the master link
    assert "loop" in words(g)


def test_refuses_a_set_that_splits_and_joins_again():
    g = chain_set(2)
    plate = g.add("shackle", wll=8.5)
    g.links = [k for k in g.links if g.kind(k["to"]) != "lift_point"]
    g.link("n3", plate)
    g.link("n5", plate)
    end = g.add("lift_point")
    g.link(plate, end)
    assert "not solved yet" in words(g)


def test_refuses_a_leg_into_a_leg():
    g = LS.Graph()
    a = g.add("crane_hook")
    b = g.add("chain", diameter=10, length=2)
    c = g.add("wire", wll=2, length=2)
    d = g.add("lift_point")
    g.link(a, b), g.link(b, c), g.link(c, d)
    assert "runs straight into" in words(g)


def test_refuses_a_node_with_no_way_to_a_start():
    g = chain_set(1)
    lost = g.add("shackle", wll=2)
    end = g.add("lift_point")
    g.link(lost, end)
    w = words(g)
    assert "No way up to the start from the shackle, the lift point" in w


def test_refuses_more_or_fewer_ends_than_points():
    g = chain_set(4)
    assert "pick which 4 points" in words(g, 6)
    assert "pick 4 points, or take 1 leg off" in words(g, 3)
    assert LS.problems(g, 4) == []


def test_two_starts_are_allowed_in_the_format_but_not_solved():
    g = chain_set(1)
    h = g.add("hoist_hook")
    leg = g.add("round_sling", wll=2, length=2)
    e = g.add("lift_point")
    g.link(h, leg), g.link(leg, e)
    assert "Multi-crane lift…" in words(g)
    assert LS.problems(g, solving=False) == []        # the library keeps such a set


def test_other_refusals():
    assert "empty" in words(LS.Graph())
    g = LS.Graph({"nodes": [{"id": "n1", "kind": "crane_hook"}, {"id": "n1", "kind": "lift_point"}], "links": []})
    assert "share the id" in words(g)
    g = LS.Graph({"nodes": [{"id": "n1", "kind": "teleporter"}], "links": []})
    assert "newer Fresing Render" in words(g) and "update the app" in words(g)
    g = LS.Graph({"nodes": [{"id": "n1", "kind": "lift_point"}], "links": []})
    assert "no start" in words(g)
    g = chain_set(1)
    g.node("n2")["pos"] = [1]
    assert "[x, y]" in words(g)
    g = chain_set(1)
    g.link("n1", "n9")
    assert "not in the set" in words(g)
    g = chain_set(1)
    other = g.add("shackle", wll=2)
    g.link(other, "n1")
    assert "is a start" in words(g)
    g = chain_set(1)
    g.method = "guess"
    assert "rating method" in words(g)
    g = LS.Graph()
    a = g.add("crane_hook")
    b = g.add("shackle", wll=2)
    g.link(a, b)
    assert "ends in the air" in words(g)
    g = chain_set(2)
    for k in g.outs("n2"):
        k["port"] = 0
    assert "same port" in words(g)
    g = chain_set(1)
    s = g.add("chain", diameter=10, length=2)
    g.link("n3", s)                         # a leg with two links below it
    assert "takes 1 link" in words(g)


def test_problems_never_raise_on_rubbish():
    for d in (None, {}, {"nodes": "x"}, {"nodes": [1, None, "a"], "links": [5]},
              {"nodes": [{"id": "n1", "kind": "crane_hook"}], "links": [{"from": "n1"}]}):
        assert isinstance(LS.problems(d), list)


# ---------------------------------------------------------------------------------------------------------------------
# groups

def test_a_group_node_is_flattened_and_rated():
    inner = LS.template("2 legs", shackle=4.75)
    g = LS.Graph()
    top = g.add("crane_hook")
    grp = g.add("group", graph=inner.data(), name="Two legs")
    e1, e2 = g.add("lift_point"), g.add("lift_point")
    g.link(top, grp), g.link(grp, e1, port=0), g.link(grp, e2, port=1)
    assert LS.problems(g) == []
    flat = LS.flatten(g)
    assert any("/" in n["id"] for n in flat.nodes) and len(LS.ends_of(flat)) == 2
    assert LS.rate(g, 30).rating == pytest.approx(LS.rate(inner, 30).rating)
    g.node(grp).pop("graph")
    g.node(grp)["ref"] = "nowhere"
    assert "cannot be found" in words(g)


# ---------------------------------------------------------------------------------------------------------------------
# ratings – uniform load method (EN 818-4 / EN 13414-1 / EN 1492) and trigonometric (ASME B30.9)

@pytest.mark.parametrize("legs,beta,f", [(1, 0, 1.0), (1, 45, 1.0), (2, 0, 1.4), (2, 45, 1.4), (2, 46, 1.0),
                                         (2, 60, 1.0), (2, 61, None), (3, 45, 2.1), (3, 60, 1.5), (4, 0, 2.1),
                                         (4, 45, 2.1), (4, 46, 1.5), (4, 60, 1.5), (4, 61, None)])
def test_uniform_load_factors(legs, beta, f):
    assert LS.factor(legs, beta, "uniform") == f


def test_trigonometric_factors():
    assert LS.factor(2, 0, "trig") == pytest.approx(2.0)
    assert LS.factor(2, 60, "trig") == pytest.approx(1.0)
    assert LS.factor(4, 45, "trig") == pytest.approx(2 * math.cos(math.radians(45)))   # 3–4 legs: two carry
    assert LS.factor(4, 61, "trig") is None


def test_the_study_numbers_of_a_four_leg_chain_set():
    g = LS.template("4 legs", shackle=4.75)                   # grade 8, 10 mm: 3.15 t per leg
    assert LS.rate(g, 0, multi=EQ).rating == pytest.approx(6615.0)
    assert LS.rate(g, 45, multi=EQ).rating == pytest.approx(6615.0)
    assert LS.rate(g, 46, multi=EQ).rating == pytest.approx(4725.0)
    assert LS.rate(g, 60, multi=EQ).rating == pytest.approx(4725.0)
    r = LS.rate(g, 61, multi=EQ)
    assert r.rating is None and "not rated" in " ".join(r.problems + [r.words])
    t = LS.rate(g, 50, method="trig")
    assert t.rating == pytest.approx(2 * 3150 * math.cos(math.radians(50)), rel=1e-3)
    assert "trigonometric" in t.words


def test_the_weakest_item_is_named():
    g = LS.template("4 legs", shackle=2.0)
    r = LS.rate(g, 40, multi=EQ)
    assert r.rating == pytest.approx(4200.0, rel=1e-3)        # a 2 t shackle on a leg that carries 1/2 of the load
    assert "limited by the shackle A" in r.words
    assert g.kind(r.weakest) == "shackle"
    assert r.row(r.weakest).use == pytest.approx(1.0)               # at the rating the shackle is fully used


def test_mixed_wlls_the_smallest_leg_counts():
    g = chain_set(2)
    g.node("n3")["diameter"] = 13                              # 5.3 t
    r = LS.rate(g, 30)
    assert r.rating == pytest.approx(1.4 * 3150.0)


def test_each_node_has_its_use_with_a_load():
    g = LS.template("2 legs", shackle=4.75)
    r = LS.rate(g, 30, load=2000.0)
    uses = {x.node: x.use for x in r.rows if x.use is not None}
    assert uses and all(0 < u < 100 for u in uses.values())


def test_grade_10_is_a_quarter_more():
    g8 = LS.template("1 leg", grade=8, shackle=None)
    g10 = LS.template("1 leg", grade=10, shackle=None)
    assert LS.rate(g10, 0).rating == pytest.approx(1.25 * LS.rate(g8, 0).rating, rel=0.03)
    assert LG.chain_wll(10, 10) == pytest.approx(LS.GRADE10 * LG.chain_wll(10, 8), rel=0.03)


def test_a_ref_to_the_catalogue_is_read():
    g = LS.Graph()
    a = g.add("crane_hook")
    b = g.add("shackle", ref="builtin:SHBS-6.5")
    c = g.add("lift_point")
    g.link(a, b), g.link(b, c)
    assert LS.numbers(g.node(b)).wll == pytest.approx(6500.0)
    g.node(b)["ref"] = "builtin:nothing"
    assert LS.numbers(g.node(b)).problems


# ---------------------------------------------------------------------------------------------------------------------
# old files

def test_an_old_1_0_sling_set_is_read_as_a_graph_without_changing_it():
    items = {i.data["class"]: i.data for i in LG.builtins()}
    sling = next(d for d in items.values() if d["kind"] == "sling" and d["rigging"]["legs"] == 4)
    before = json.dumps(sling, sort_keys=True)
    g = LL.graph_of(sling)
    assert json.dumps(sling, sort_keys=True) == before
    assert LS.problems(g) == [] and len(LS.ends_of(g)) == 4
    kinds = [n["kind"] for n in g.nodes]
    assert kinds[0] == "crane_hook" and kinds.count("lift_point") == 4
    r = LS.rate(g, 30, multi=EQ)
    assert r.rating == pytest.approx(2.1 * LL.wll_of(sling), rel=1e-3)


def test_todays_three_fields_read_as_a_graph():
    items = [i.data for i in LG.builtins()]
    sling = next(d for d in items if d["kind"] == "sling" and d["rigging"]["legs"] == 2)
    shackle = next(d for d in items if d["kind"] == "shackle")
    beam = next(d for d in items if d["kind"] == "spreader_beam")
    g = LS.from_old(sling, shackle, beam)
    kinds = [n["kind"] for n in g.nodes]
    assert "spreader" in kinds and "shackle" in kinds and LS.problems(g) == []
    assert LS.rate(g, 30).rating > 0


# ---------------------------------------------------------------------------------------------------------------------
# task 0545: a frame hung by two, port order, pos no longer used

def test_a_frame_hung_by_two_legs_is_a_set():
    g = LS.template("frame on 2 legs")
    assert LS.problems(g) == []
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    ins = LS.ins_in_order(g, sp)
    assert [k["in"] for k in ins] == [0, 1] and all(g.kind(k["from"]) == "chain" for k in ins)
    r = LS.rate(g, angles=30, load=3000)
    ml = next(n["id"] for n in g.nodes if n["kind"] == "master_link")
    # the two legs above it rated as one 2-leg sling: 1.4 × 3150 = 4410 kg, 350 kg of it the frame itself (task 0833a)
    assert r.rating == pytest.approx(1.4 * 3150 - 350)
    assert r.row(sp).need == pytest.approx(r.rating)              # the frame carries everything below it
    assert r.row(ml).need == pytest.approx(r.rating + 350)        # the link above it the frame too
    drop = next(k["to"] for k in g.outs(sp))
    assert r.row(drop).need == pytest.approx(r.rating / 2)        # 4 drops on a rigid load: two carry
    assert len(LS.ends_of(g)) == 4


def test_a_frame_hung_by_two_refusals():
    g = LS.template("frame on 2 legs")
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    ins = g.ins(sp)
    ins[1]["in"] = 0
    assert any("same top padeye" in p for p in LS.problems(g))
    ins[1]["in"] = 5
    assert any("top padeyes 0 to 1" in p for p in LS.problems(g))
    ins[1].pop("in")
    assert any("say which top padeye" in p for p in LS.problems(g))
    ins[1]["in"] = -1
    assert any("whole number 0 or more" in p for p in LS.problems(g))
    ins[1]["in"] = 1
    assert LS.problems(g) == []
    # hung by two that are not legs
    g2 = LS.template("frame on 2 legs")
    sp2 = next(n["id"] for n in g2.nodes if n["kind"] == "spreader")
    ml = next(n["id"] for n in g2.nodes if n["kind"] == "master_link")
    k = g2.ins(sp2)[1]
    k["from"] = ml
    assert any("each must be a leg" in p for p in LS.problems(g2))
    # more legs than top padeyes
    g3 = LS.template("frame on 2 legs")
    sp3 = next(n["id"] for n in g3.nodes if n["kind"] == "spreader")
    q = g3.add("chain", grade=8, diameter=10, length=2.0)
    g3.link(next(n["id"] for n in g3.nodes if n["kind"] == "crane_hook"), q)
    g3.link(q, sp3)
    g3.links[-1]["in"] = 1
    assert any("hangs from 2 legs at most, not 3" in p for p in LS.problems(g3))
    # anything else than a spreader still may not join again
    g4 = LS.template("2 legs")
    legs = [n["id"] for n in g4.nodes if n["kind"] == "chain"]
    sh = g4.children(legs[1])[0]
    g4.link(legs[0], sh)
    assert any("Two ways meet again" in p for p in LS.problems(g4))


def test_a_frame_hung_by_two_reads_both_ways():
    """A 1.1 set file: an older reader keeps every field (``in`` too) and says plain words; this one reads it back."""
    g = LS.template("frame on 2 legs")
    t = g.to_json()
    back = LS.Graph.from_json(t)
    assert back.to_json() == t
    assert any("in" in k for k in back.links)
    old = LS.Graph.from_json(t)
    old.links = [{x: v for x, v in k.items() if x != "in"} for k in old.links]      # an older app drops nothing,
    assert any("top padeye" in p for p in LS.problems(old))                         # but without 'in' it is refused


def test_children_are_in_port_order():
    g = LS.Graph()
    h = g.add("crane_hook")
    q = g.add("quad_set", ref="builtin:QS8-10")
    g.link(h, q)
    a, b, c = (g.add("chain", grade=8, diameter=10, length=2.0) for _ in range(3))
    g.link(q, a, 2)
    g.link(q, b)
    g.link(q, c, 0)
    assert g.children(q) == [c, a, b]


def test_pos_is_never_written_and_still_read():
    for name in LS.TEMPLATES + LS.MORE_TEMPLATES:
        g = LS.template(name)
        assert all("pos" not in n for n in g.nodes), name
    assert all("pos" not in n for n in LS.from_old(sling={"rigging": {"legs": 2}, "wll": 2.0}).nodes)
    g = LS.template("2 legs")
    g.nodes[0]["pos"] = [3.0, -1.0]
    assert LS.problems(g) == [] and LS.Graph.from_json(g.to_json()).nodes[0]["pos"] == [3.0, -1.0]


def test_the_master_link_takes_two_and_says_quad_set():
    g = LS.template("2 legs")
    ml = next(n["id"] for n in g.nodes if n["kind"] == "master_link")
    leg = g.add("chain", grade=8, diameter=10, length=2.0)
    g.link(ml, leg)
    lp = g.add("lift_point", name="C")
    g.link(leg, lp)
    assert any("takes 2 links below it, not 3. A set with 3 or 4 legs needs a quad set." in p for p in LS.problems(g))


def test_a_groups_inner_set_needs_a_start():
    inner = LS.template("4 legs").data()
    inner["nodes"] = [n for n in inner["nodes"] if n["kind"] != "crane_hook"]
    inner["links"] = [k for k in inner["links"] if k["from"] != "n1"]
    g = LS.Graph()
    h = g.add("crane_hook")
    gr = g.add("group", name="4-leg", graph=inner)
    g.link(h, gr)
    for i in range(4):
        p = g.add("lift_point", name="ABCD"[i])
        g.link(gr, p, i)
    assert any("4-leg" in p and "start" in p for p in LS.problems(g))


def test_the_set_keeps_its_lookups_right_through_changes():
    """Task 0545: node / outs / ins come from an index made again when the set changes."""
    g = LS.template("4 legs")
    q = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    kids = g.children(q)
    assert len(kids) == 4 and g.node(q)["kind"] == "quad_set"
    x = g.add("shackle", wll=2.0)
    g.link(q, x, 4)
    assert g.children(q)[-1] == x and g.parent(x) == q and g.node(x)["wll"] == 2.0
    g.remove(kids[0])
    assert kids[0] not in g.children(q) and g.node(kids[0]) is None
    for k in g.outs(q):                                     # ports changed in place: read in their new order
        k["port"] = 10 - (k.get("port") or 0)
    assert [k["port"] for k in g.outs(q)] == sorted(k["port"] for k in g.outs(q))
    k = next(k for k in g.outs(q) if k["to"] != x)
    old = k["to"]
    k["to"] = x                                             # a link moved in place: touch()
    g.touch()
    assert old not in g.children(q) and g.ins(x) and len(g.ins(old)) == 0
    g.links = [k for k in g.links if k["to"] != x]          # a new list: seen without touch()
    assert x not in g.children(q)


# ---------------------------------------------------------------------------------------------------------------------
# Task 0602: a web sling and the end "Round a part"

def test_web_sling_and_round_part_are_kinds_of_the_gear_window_since_0604b():
    assert LS.WEB_SLING in LS.KINDS and LS.ROUND_PART in LS.KINDS        # 0604b folded them in
    assert LS.LEGS == ("chain", "wire", "round_sling", "web_sling") and LS.LATER == ()
    assert set(LS.KINDS) == set(LS.KNOWN)
    assert LS.SLINGS == LS.LEGS and LS.END_KINDS == ("lift_point", "round_part")
    assert LS.TITLES["web_sling"] == "Web sling" and LS.TITLES["round_part"] == "Round a part"


def test_a_round_part_set_reads_and_rates():
    for kind in ("round_sling", "web_sling", "chain"):
        g = LS.round_part_set(2, kind, wll=2.0, length=3.0)
        assert LS.problems(g, solving=False) == []
        assert [e["name"] for e in g.ends()] == ["A", "B"]
        assert [e["name"] for e in LS.ends_of(g)] == ["A", "B"]
        h = LS.Graph.from_json(g.to_json())
        assert h.data() == g.data()
    g = LS.round_part_set(1, "web_sling", wll=2.0, length=3.0)
    assert LS.problems(g) == ["Round a part A: pick the spot on the part."]
    end = g.ends()[0]
    end.update(part="Pipe", spot=[0.0, 0.0, 0.61])
    assert LS.problems(g) == []
    assert LS.problems(g, points=0) == []                  # only lift points count as picked points
    r = LS.rate(g, 0.0)
    assert r.rating == pytest.approx(1600.0)                # 2 t × choke 0.8
    assert r.words.endswith("; round a part: web sling A choke 0.8.")
    assert LS.rate(g, 0.0, hitch={end["id"]: 0.696}).rating == pytest.approx(0.696 * 2000)
    end["hitch"] = "basket"
    assert LS.rate(g, 0.0).rating == pytest.approx(4000.0)  # basket 2.0, legs parallel
    assert LS.mass(g) == pytest.approx(LS.numbers(g.node(g.parent(end["id"]))).mass)


def test_web_sling_numbers():
    nm = LS.numbers({"id": "n1", "kind": "web_sling", "wll": 3, "length": 4.0})
    assert nm.wll == 3000.0 and nm.length == 4.0 and nm.diameter == 0.0
    assert nm.mass == pytest.approx(4.0 * 0.35 * 3)
    assert LS.hitch_factor({"hitch": "choke"}, "web_sling") == 0.8
    assert LS.hitch_factor({"hitch": "basket"}, "round_sling") == 2.0
    assert LS.hitch_factor({"hitch": "basket"}, "chain") is None


def test_round_part_refusals_in_plain_words():
    g = LS.round_part_set(1, "chain", diameter=10, length=2.0, hitch="basket")
    assert "A chain sling is not used in a basket here: choke it, or use a round or web sling." in LS.problems(
        g, solving=False)
    r = LS.rate(g, 0.0)
    assert r.rating is None and r.problems == [
        "A chain sling is not used in a basket here: choke it, or use a round or web sling."]
    g = LS.round_part_set(1, "round_sling")
    end = g.ends()[0]
    end.update(hitch="bridle", wraps=3, turn="x", pads="yes", spot=[1, 2])
    out = LS.problems(g, solving=False)
    assert out == ["Round a part A: its hitch must be choke or basket, not 'bridle'.",
                   "Round a part A: a sling goes round a part once or twice (double wrap).",
                   "Round a part A: its turn must be a number of degrees.",
                   "Round a part A: 'pads' is yes or no.",
                   "Round a part A: its spot must be [x, y, z] in metres."]
    g = LS.Graph()
    top = g.add("crane_hook")
    w = g.add("wire", diameter=12, length=2.0)
    g.link(top, w)
    e = g.add("round_part", name="A")
    g.link(w, e)
    assert ("Round a part A: a wire rope sling round a part is not offered yet – use a round sling, a web sling or "
            "a chain.") in LS.problems(g, solving=False)
    g = LS.Graph()
    top = g.add("crane_hook")
    s = g.add("shackle", wll=2.0)
    g.link(top, s)
    e = g.add("round_part", name="A")
    g.link(s, e)
    below = g.add("lift_point")
    g.link(e, below)
    out = LS.problems(g, solving=False)
    assert "Round a part A is an end: nothing hangs below it." in out
    assert "Put a sling above round a part A: a sling goes round the part, a shackle does not." in out
    g2 = LS.Graph()
    t2 = g2.add("crane_hook")
    a = g2.add("web_sling", wll=2.0, length=2.0)
    b = g2.add("round_sling", wll=2.0, length=2.0)
    g2.link(t2, a)
    g2.link(a, b)
    g2.link(b, g2.add("round_part", name="A"))
    assert LS.problems(g2, solving=False) == ["The web sling A runs straight into the round sling A: put a connector "
                                              "(a master link, a shackle or a hook) between two legs."]
