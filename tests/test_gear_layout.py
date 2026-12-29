"""Task 0545 – the top-down layout and the drop rules of the gear canvas (``core/gear_layout.py``, plain Python).
The study's 32 checks (0503 ``test_topdown.py``) and more: every template, a frame hung by two, a spreader under a
spreader, 41 and 190 nodes – no overlap, no crossing, centred; the remove rules; copy / paste; the strip."""
import itertools
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gear_sets as S  # noqa: E402
from fresing_render.core import gear_layout as TD  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402

ALL = dict(S.SETS)
ALL.update({f"card {t}": (lambda t=t: LS.template(t)) for t in LS.TEMPLATES + LS.MORE_TEMPLATES})
ALL.update({"40": lambda: S.big(40), "200": lambda: S.big(200)})


def spans(g, s, d):
    """Per gap between two rows: the horizontal piece of every parent's connector (its x range)."""
    out = {}
    for n in g.nodes:
        p = n["id"]
        ks = TD.kids(g, p)
        if not ks:
            continue
        for c in ks:
            gap = d[c] - 1                  # the connector turns in the gap just above the child
            lo, hi = min(s[p], s[c]), max(s[p], s[c])
            out.setdefault(gap, {}).setdefault(p, [lo, hi])
            r = out[gap][p]
            r[0], r[1] = min(r[0], lo), max(r[1], hi)
    return out


@pytest.mark.parametrize("name", sorted(ALL))
def test_layout_rows_columns_and_no_crossing(name):
    g = ALL[name]()
    s, d = TD.slots(g)
    assert set(s) == {n["id"] for n in g.nodes}
    for k in g.links:                                   # every piece below the piece it hangs from
        assert d[k["to"]] > d[k["from"]]
    rows = {}
    for x, r in d.items():
        rows.setdefault(r, []).append(s[x])
    for r, xs in rows.items():                          # no two nodes in one place
        xs = sorted(xs)
        assert all(b - a >= 1 - 1e-9 for a, b in zip(xs, xs[1:])), (r, xs)
    for gap, per in spans(g, s, d).items():             # connectors of different parents never overlap
        for (p1, a), (p2, b) in itertools.combinations(per.items(), 2):
            if set(TD.kids(g, p1)) & set(TD.kids(g, p2)):
                continue                                # both hang the same spreader: they meet on purpose
            assert a[1] < b[0] + 1e-9 or b[1] < a[0] + 1e-9, (name, gap, p1, a, p2, b)


@pytest.mark.parametrize("name", sorted(ALL))
def test_children_centred(name):
    g = ALL[name]()
    s, d = TD.slots(g)
    for n in g.nodes:
        ks = TD.kids(g, n["id"])
        if ks and all(len(TD.parents(g, c)) == 1 for c in ks):
            mid = sum(s[c] for c in ks) / len(ks)
            assert abs(s[n["id"]] - mid) < 1e-9, (name, n["id"], s[n["id"]], mid)


def test_spreader_under_two_legs_is_centred_under_both():
    g = S.s_spreader_two_legs()
    s, _d = TD.slots(g)
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    a, b = TD.parents(g, sp)
    assert abs(s[sp] - (s[a] + s[b]) / 2) < 1e-9


def test_drop_add_between_refuse():
    g = LS.template("4 legs")
    q = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    hook = g.starts()[0]["id"]
    leg = TD.kids(g, q)[0]
    sh = TD.kids(g, leg)[0]
    lp = TD.kids(g, sh)[0]
    # a shackle on the crane hook (4 places, 1 taken): added beside
    d = TD.decide(g, hook, "shackle")
    assert d.ok and d.how == "add"
    # a swivel on a shackle that holds the lift point: in between
    d = TD.decide(g, sh, "swivel")
    assert d.ok and d.how == "between" and d.child == lp
    nid = TD.apply(g, d, "swivel")
    assert TD.kids(g, sh) == [nid] and TD.kids(g, nid) == [lp]
    # a leg on a leg
    assert "cannot hang straight from" in TD.decide(g, leg, "round_sling").message
    # on a lift point
    assert TD.decide(g, lp, "shackle").message == "A lift point is an end: nothing hangs below it."
    # a lift point on a full shackle: refused (lift points do not go in between)
    m = TD.decide(g, nid, "lift_point").message
    assert "full: drop the lift point" in m
    # a leg in between a shackle and its leg-free child is fine; between a shackle and a leg it is refused
    g2 = LS.template("1 leg", shackle=None)
    leg2 = next(n["id"] for n in g2.nodes if n["kind"] == "chain")
    assert TD.decide(g2, leg2, "shackle").how == "between"
    # the quad set is full (4): a shackle refused with the split hint
    assert "Put a master link or a quad set in between" in TD.decide(g, q, "shackle").message
    # a start on a node
    assert "is a start" in TD.decide(g, sh, "crane_hook").message
    assert not LS.problems(g)


def test_move_branch_and_loop():
    g = S.b_hoist_two_legs()
    ml = next(n["id"] for n in g.nodes if n["kind"] == "master_link")
    hoist = next(n["id"] for n in g.nodes if n["kind"] == "hoist")
    hook = g.starts()[0]["id"]
    leg = TD.kids(g, ml)[0]
    assert "loop" in TD.decide(g, leg, moving=ml).message
    d = TD.decide(g, hook, moving=ml)            # the master link with its legs onto the hook (3 places left)
    assert d.ok and d.how == "add"
    TD.apply(g, d, moving=ml)
    assert TD.parents(g, ml) == [hook]
    assert TD.kids(g, hoist) == []               # the hoist now ends in the air: G1 says so
    assert any("ends in the air" in p for p in LS.problems(g))


def test_remove_rules():
    g = S.b_hoist_two_legs()
    hoist = next(n["id"] for n in g.nodes if n["kind"] == "hoist")
    ml = TD.kids(g, hoist)[0]
    sh = TD.parents(g, hoist)[0]
    ok, msg = TD.remove(g, hoist)                # in a chain: the rest moves up
    assert ok and TD.kids(g, sh) == [ml] and "moved up" in msg
    n0 = len(g.nodes)
    ok, msg = TD.remove(g, ml)                   # several below: it and everything only below it
    assert ok and len(g.nodes) == n0 - 7
    ok, msg = TD.remove(g, g.starts()[0]["id"])
    assert not ok and "stays" in msg
    g = S.s_spreader_two_legs()                  # a spreader hung by two legs
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    a, b = TD.parents(g, sp)
    ml = TD.parents(g, a)[0]
    TD.remove(g, a)                              # a leg the frame also hangs from goes alone (task 0545)
    assert TD.parents(g, sp) == [b] and TD.parents(g, b) == [ml]
    n0 = len(g.nodes)
    TD.remove(g, ml)                             # the master link: in a chain now (one leg left) – the rest moves up
    assert TD.parents(g, b) == [TD.parents(g, b)[0]] and len(g.nodes) == n0 - 1


# ---------------------------------------------------------------------------------------------------------------------
# task 0545: more than the study's

def test_every_set_has_no_problems_but_tandem():
    for name, make in ALL.items():
        p = LS.problems(make())
        if name in ("w", "r"):                             # task 0604b: their spots are picked in the window
            p = [x for x in p if not x.endswith(": pick the spot on the part.")]
        assert p == [] or (name == "h" and "Multi-crane lift…" in p[0]), (name, p)   # task 0611: was "comes next"


@pytest.mark.parametrize("n", [40, 200])
def test_big_sets_lay_out_fast_and_whole(n):
    import time
    g = S.big(n)
    t0 = time.perf_counter()
    s, d = TD.slots(g)
    ms = (time.perf_counter() - t0) * 1000
    assert len(s) == len(g.nodes) and ms < 200, ms
    cols, rows = TD.size(g)
    assert rows == max(d.values()) + 1 and cols >= 10


def test_frame_on_two_legs_card_is_centred_under_both_legs_in_padeye_order():
    g = LS.template("frame on 2 legs")
    s, d = TD.slots(g)
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    a, b = TD.parents(g, sp)
    assert s[a] < s[b] and abs(s[sp] - (s[a] + s[b]) / 2) < 1e-9
    assert d[sp] == d[a] + 1


def test_children_left_to_right_in_port_order():
    g = LS.template("4 legs")
    q = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    for k in g.outs(q):                                 # turn the port order round
        k["port"] = 3 - k["port"]
    s, _d = TD.slots(g)
    xs = [s[c] for c in TD.kids(g, q)]
    assert xs == sorted(xs)
    assert [g.node(c)["id"] for c in TD.kids(g, q)] == [k["to"] for k in sorted(g.outs(q), key=lambda k: k["port"])]


def test_layout_in_units_and_hide_leaves_a_branch_out():
    g = LS.template("4 legs")
    P = TD.layout(g, col=200, row=100)
    hook = g.starts()[0]["id"]
    assert P[hook][1] == 0 and all(y % 100 == 0 for _x, y in P.values())
    q = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    legs = TD.kids(g, q)
    s, _d = TD.slots(g, hide=legs[1:])                  # the fold of 0548: one leg shown
    assert set(s) == {hook, q} | {legs[0]} | TD.below(g, legs[0])


def test_master_link_full_says_quad_set():
    g = LS.template("2 legs")
    ml = next(n["id"] for n in g.nodes if n["kind"] == "master_link")
    m = TD.decide(g, ml, "chain").message
    assert "full: it takes 2 below it" in m and "needs a quad set" in m


def test_new_piece_in_between_on_every_single_place_kind():
    for kind in ("shackle", "hook", "swivel", "hoist"):
        g = LS.template("1 leg", shackle=None)
        leg = next(n["id"] for n in g.nodes if n["kind"] == "chain")
        lp = TD.kids(g, leg)[0]
        d = TD.decide(g, leg, kind)
        assert d.ok and d.how == "between" and d.child == lp, kind
        nid = TD.apply(g, d, kind)
        assert TD.kids(g, leg) == [nid] and TD.kids(g, nid) == [lp] and LS.problems(g) == [], kind


def test_lift_point_gets_the_next_letter():
    g = LS.template("2 legs")
    ml = next(n["id"] for n in g.nodes if n["kind"] == "master_link")
    for x in TD.only_below(g, TD.kids(g, ml)[1]):
        g.remove(x)
    d = TD.decide(g, ml, "chain")
    leg = TD.apply(g, d, "chain")
    lp = TD.apply(g, TD.decide(g, leg, "lift_point"), "lift_point")
    assert g.node(lp)["name"] == "B"


def test_remove_a_leg_a_frame_also_hangs_from():
    g = LS.template("frame on 2 legs")
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    a, b = TD.parents(g, sp)
    ok, msg = TD.remove(g, a)
    assert ok and "other leg" in msg and TD.parents(g, sp) == [b]
    assert g.node(sp) is not None and LS.problems(g) == []


def test_move_a_frame_hung_by_two_hangs_it_by_one():
    g = LS.template("frame on 2 legs")
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    hook = g.starts()[0]["id"]
    d = TD.decide(g, hook, moving=sp)
    assert d.ok and d.how == "add"
    TD.apply(g, d, moving=sp)
    assert TD.parents(g, sp) == [hook]
    assert any("ends in the air" in p for p in LS.problems(g))      # the two legs above: G1 says so


def test_in_between_above_a_frame_hung_by_two_is_refused():
    g = LS.template("frame on 2 legs")
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    a = TD.parents(g, sp)[0]
    d = TD.decide(g, a, "shackle")
    assert not d.ok and "more than one leg" in d.message


def test_copy_and_paste_a_branch():
    g = LS.template("4 legs")
    q = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    leg = TD.kids(g, q)[0]
    data = TD.copy_branch(g, leg)
    assert len(data["nodes"]) == 3
    d, top = TD.paste_branch(g, data, q)                # the quad set is full
    assert top is None and not d.ok and "full" in d.message
    hook = g.starts()[0]["id"]
    d, top = TD.paste_branch(g, data, hook)             # the hook has 3 free places
    assert d.ok and top is not None and TD.parents(g, top) == [hook]
    names = sorted(n["name"] for n in g.ends())
    assert names == ["A", "B", "C", "D", "E"]
    g2 = LS.template("1 leg", shackle=None)
    leg2 = next(n["id"] for n in g2.nodes if n["kind"] == "chain")
    one = {"nodes": [{"id": "x", "kind": "shackle", "wll": 2.0}], "links": [], "top": "x"}
    d, top = TD.paste_branch(g2, one, leg2)             # one shackle alone: in between
    assert d.ok and d.how == "between" and top is not None and LS.problems(g2) == []
    d, top = TD.paste_branch(g2, TD.copy_branch(g, TD.kids(g, TD.kids(g, q)[0])[0]), top)  # shackle + lift point
    assert not d.ok and "does not go in between" in d.message


def test_nearest_and_reach():
    boxes = {"a": (0, 0, 100, 50), "b": (200, 0, 300, 50)}
    assert TD.nearest(boxes, (50, 20), 10) == "a"
    assert TD.nearest(boxes, (250, 80), 40) == "b"
    assert TD.nearest(boxes, (150, 300), 40) is None
    assert TD.nearest(boxes, (50, 20), 10, skip=("a",)) is None


def test_same_shape_ignores_pos_only():
    a = LS.template("4 legs")
    b = LS.Graph(a.data())
    b.nodes[0]["pos"] = [1, 2]
    assert TD.same_shape(a, b)
    b.links[0]["port"] = 3
    assert not TD.same_shape(a, b)


def test_words():
    g = LS.template("4 legs")
    sh = next(n["id"] for n in g.nodes if n["kind"] == "shackle")
    d = TD.decide(g, sh, "swivel")
    assert TD.snap_words(g, d, "swivel") == "Swivel snapped in under the shackle (put in between)."
    assert TD.hover_words(g, d) == "Snaps in under the shackle (in between)"


def test_the_strip_groups_and_my_items():
    groups = TD.strip_items()
    assert [t for t, _ in groups] == ["Hooks and fixed points", "Links and shackles", "Legs and slings",
                                      "Hoists and swivels", "Heave units", "Spreaders", "Ends"]
    kinds = {k for _t, its in groups for k, _l, _n in its}
    assert kinds == set(LS.KINDS) - {"group"}

    class Item:
        def __init__(self, data, path, builtin=False):
            self.data, self.path, self.builtin = data, path, builtin
    mine = [Item({"kind": "lifting_frame", "name": "My frame 3 t"}, "/lib/frame.json"),
            Item({"kind": "sling", "name": "My slings", "rigging": {"material": "round"}}, "/lib/s.json"),
            Item({"kind": "rigging_set", "name": "4-leg 10 mm"}, "/lib/set.json"),
            Item({"kind": "crane"}, "/lib/crane.json"), Item({"kind": "shackle", "name": "x"}, "builtin:SH-2", True)]
    groups = TD.strip_items(mine)
    assert groups[-1][0] == "My items"
    assert [(k, lab, n["ref"]) for k, lab, n in groups[-1][1]] == [
        ("spreader", "My frame 3 t", "/lib/frame.json"), ("round_sling", "My slings", "/lib/s.json"),
        ("group", "4-leg 10 mm", "/lib/set.json")]
    tip = TD.tooltip("shackle", "Bow shackle", TD.DEFAULTS["shackle"])
    assert tip == "Bow shackle – WLL 4.75 t"
    assert "WLL" in TD.tooltip("chain", "Chain leg", TD.DEFAULTS["chain"])


def test_gear_layout_needs_no_blender():
    import ast
    import pathlib
    src = pathlib.Path(TD.__file__).read_text()
    mods = {a.name for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Import) for a in n.names}
    mods |= {n.module or "" for n in ast.walk(ast.parse(src)) if isinstance(n, ast.ImportFrom)}
    assert not {m for m in mods if m.split(".")[0] in ("bpy", "gpu", "blf", "mathutils")}


# --------------------------------------------------------------------------------------------------------------------
# task 0548: the fold "× n" – alike branches drawn once

def _spreaders(n: int, legs: int = 4):
    """hook → quad set → n × (chain leg → spreader → ``legs`` round slings → lift points): legs under spreaders."""
    G = LS.Graph()
    h = G.add("crane_hook", wll=20.0)
    q = G.add("quad_set", ref="builtin:QS8-10")
    G.link(h, q)
    for o in range(n):
        leg = G.add("chain", grade=8, diameter=10, length=1.5, shorten_links=0)
        G.link(q, leg, o)
        sp = G.add("spreader", **TD.SPREADER)
        G.link(leg, sp)
        for k in range(legs):
            sl = G.add("round_sling", wll=2.0, length=1.2)
            G.link(sp, sl, k)
            G.link(sl, G.add("lift_point", name=TD.next_letter(G)))
    return G


def test_four_alike_legs_fold_into_one_with_x4():
    g = LS.template("4 legs")
    qs = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    legs = TD.kids(g, qs)
    assert TD.alike(g) == [(qs, legs)]                   # the lift points' own names (A … D) are no difference
    f = TD.fold(g)
    assert f.badge == {legs[0]: 4} and f.hide == legs[1:]
    shown, _d = TD.slots(g, f.hide)
    assert set(shown) == {n["id"] for n in g.nodes} - f.hidden and len(shown) == 14 - 9
    assert TD.size(g, f.hide) == (1, 5) and TD.size(g) == (4, 5)


def test_two_alike_legs_stay_open():
    g = LS.template("2 legs")
    assert len(TD.alike(g)) == 1 and len(TD.alike(g)[0][1]) == 2
    f = TD.fold(g)
    assert f.groups == [] and f.hide == [] and f.badge == {}


def test_a_leg_that_differs_in_one_number_is_left_out():
    g = LS.template("4 legs")
    qs = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    legs = TD.kids(g, qs)
    g.node(legs[2])["length"] = g.node(legs[2]).get("length", 2.0) + 0.5      # a longer leg stays its own
    f = TD.fold(g)
    assert f.badge == {legs[0]: 3} and f.hide == [legs[1], legs[3]]
    assert legs[2] not in f.hidden
    # a different shackle below one leg: also not alike
    g2 = LS.template("4 legs")
    sh = TD.kids(g2, legs[1])[0]
    g2.node(sh)["wll"] = 8.5
    assert TD.fold(g2).badge == {legs[0]: 3}


def test_nested_repeats_legs_under_spreaders():
    g = _spreaders(2)                                   # 2 spreaders stay open, each folds its 4 legs
    f = TD.fold(g)
    assert len(f.groups) == 2 and sorted(f.badge.values()) == [4, 4]
    g3 = _spreaders(3)                                  # 3 spreaders fold too: one drawn, its legs folded inside
    f3 = TD.fold(g3)
    qs = next(n["id"] for n in g3.nodes if n["kind"] == "quad_set")
    top = TD.kids(g3, qs)[0]
    sp = TD.kids(g3, top)[0]
    leg = TD.kids(g3, sp)[0]
    assert f3.badge == {top: 3, leg: 4}                 # the inner groups of the hidden spreaders have no badge
    assert TD.size(g3, f3.hide) == (1, 6) and TD.size(g3) == (12, 6)
    assert len(TD.mirrors(g3, leg, f3)) == 12           # a drawn sling stands for 4 × 3
    assert len(TD.mirrors(g3, sp, f3)) == 3
    assert TD.mirrors(g3, qs, f3) == [qs]               # the quad set itself stands for nothing else
    assert TD.repeats_words(g3, leg, f3) == "Changes go to all 12 round slings – unfold to change one."
    assert TD.repeats_words(g3, qs, f3) == ""


def test_unfold_and_fold_again():
    g = LS.template("4 legs")
    qs = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    folded = TD.fold(g)
    opened = TD.fold(g, opened={qs})
    assert opened.hide == [] and opened.badge == {} and TD.size(g, opened.hide) == (4, 5)
    assert TD.fold(g, opened=set()).hide == folded.hide           # fold again: the same as before
    assert TD.fold(g, on=False).hide == []
    g3 = _spreaders(3)
    q3 = next(n["id"] for n in g3.nodes if n["kind"] == "quad_set")
    inner = TD.fold(g3, opened={q3})                    # the spreaders open: each still folds its own legs
    assert sorted(inner.badge.values()) == [4, 4, 4]


def test_an_edit_goes_to_every_repeat_and_they_stay_alike():
    g = _spreaders(3)
    f = TD.fold(g)
    qs = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    sling = TD.kids(g, TD.kids(g, TD.kids(g, qs)[0])[0])[0]
    n_before = len(g.nodes)
    for x in TD.mirrors(g, sling, f):                   # a shackle in between below every sling (12)
        d = TD.decide(g, x, "shackle")
        assert d.ok and d.how == "between", d
        TD.apply(g, d, "shackle")
    assert len(g.nodes) == n_before + 12
    f2 = TD.fold(g)
    assert sorted(f2.badge.values()) == [3, 4] and len(f2.hide) == len(f.hide)
    # remove: a drawn sling's places go with it
    for x in TD.mirrors(g, sling, f2):
        assert TD.remove(g, x)[0]
    assert sum(1 for n in g.nodes if n["kind"] == "round_sling") == 0
    assert sorted(TD.fold(g).badge.values()) == [3, 4]  # the shackles now hang from the spreaders: still alike


def test_a_frame_hung_by_two_is_no_branch():
    g = S.s_spreader_two_legs()
    for n in g.nodes:
        if n["kind"] == "spreader":
            assert TD.branch(g, n["id"]) is None
    legs = [n["id"] for n in g.nodes if n["kind"] in LS.LEGS and TD.kids(g, n["id"])
            and g.kind(TD.kids(g, n["id"])[0]) == "spreader"]
    assert all(TD.branch(g, x) is None for x in legs)


def test_fold_speed_and_columns_of_the_190_node_set():
    import time
    g = S.big(200)
    t0 = time.perf_counter()
    f = TD.fold(g)
    TD.slots(g, f.hide)
    ms = (time.perf_counter() - t0) * 1000
    assert TD.size(g) == (52, 9) and TD.size(g, f.hide) == (2, 9)
    assert ms < 200, ms


# ---------------------------------------------------------------------------------------------------------------------
# task 0604b: "Round a part" and "Web sling" on the canvas – the refusals in the owner's words (answers of 11 Dec)

def _ids(g, kind):
    return [n["id"] for n in g.nodes if n.get("kind") == kind]


def test_round_part_and_web_sling_are_in_the_strip_with_their_defaults():
    groups = dict(TD.strip_items())
    assert [k for k, _l, _n in groups["Ends"]] == ["lift_point", "round_part"]
    assert ("web_sling", "Web sling") in [(k, lab) for k, lab, _n in groups["Legs and slings"]]
    assert TD.DEFAULTS["round_part"] == {"hitch": "choke", "wraps": 1, "turn": 0.0, "pads": False}
    assert TD.DEFAULTS["web_sling"] == {"wll": 2.0, "length": 3.0}
    assert "goes round a part" in TD.tooltip("round_part", "Round a part", {})
    assert TD.tooltip("web_sling", "Web sling", TD.DEFAULTS["web_sling"]) == "Web sling – WLL 2 t"


def test_a_round_part_snaps_in_right_below_a_sling_and_takes_the_next_letter():
    g = LS.round_part_set(2, "web_sling")
    leg = _ids(g, "web_sling")
    TD.remove(g, _ids(g, "round_part")[1])
    d = TD.decide(g, leg[1], "round_part")
    assert d.ok and d.how == "add"
    nid = TD.apply(g, d, "round_part")
    assert g.node(nid)["name"] == "B" and g.node(nid)["hitch"] == "choke"
    assert LS.problems(g, solving=False) == []
    assert TD.next_letter(g) == "C"
    for k in ("round_sling", "chain"):                    # every sling that goes round a part
        h = LS.Graph()
        top = h.add("crane_hook")
        s = h.add(k, **TD.DEFAULTS[k])
        h.link(top, s)
        assert TD.decide(h, s, "round_part").ok


def test_nothing_hangs_below_a_round_part():
    g = LS.round_part_set(1)
    end = _ids(g, "round_part")[0]
    for kind in ("shackle", "chain", "lift_point", "round_part"):
        d = TD.decide(g, end, kind)
        assert not d.ok and d.message == "Round a part is an end: nothing hangs below it."
    assert LS.ROUND_PART_IS_END == "Round a part is an end: nothing hangs below it."


def test_a_round_part_hangs_only_from_a_sling_never_a_shackle_or_a_ring():
    g = LS.template("1 leg")
    sh = _ids(g, "shackle")[0]
    TD.remove(g, _ids(g, "lift_point")[0])
    d = TD.decide(g, sh, "round_part")
    assert not d.ok and d.message == "Put a sling above it: a sling goes round the part, a shackle does not."
    d = TD.decide(g, _ids(g, "crane_hook")[0], "round_part")
    assert not d.ok and "a crane hook does not" in d.message
    h = LS.Graph()
    top = h.add("crane_hook")
    ml = h.add("master_link", ref="builtin:ML8-10")
    h.link(top, ml)
    d = TD.decide(h, ml, "round_part")
    assert not d.ok and d.message == "Put a sling above it: a sling goes round the part, a master link does not."
    w = h.add("wire", diameter=16, length=3.0)
    h.link(ml, w, 0)
    d = TD.decide(h, w, "round_part")
    assert not d.ok and "wire rope sling round a part is not offered yet" in d.message


def test_no_connector_goes_between_a_sling_and_its_round_part():
    g = LS.round_part_set(1)
    leg = _ids(g, "round_sling")[0]
    for kind in ("shackle", "hook", "swivel", "master_link"):
        d = TD.decide(g, leg, kind)
        assert not d.ok and d.message == ("The round sling goes round the part itself: nothing goes between a sling "
                                          "and its round part.")
    d = TD.decide(g, leg, "round_part")                    # a second end on the same sling
    assert not d.ok and "is full" in d.message


def test_lift_points_and_round_parts_go_in_one_set():
    """Task 0656a (they were refused until then)."""
    g = LS.round_part_set(2)                               # round parts: a lift point beside one
    TD.remove(g, _ids(g, "round_part")[1])
    leg = _ids(g, "round_sling")[1]
    assert TD.decide(g, leg, "lift_point").ok
    h = LS.template("2 legs")                              # lift points: a round part beside one
    TD.remove(h, _ids(h, "lift_point")[1])
    sh = _ids(h, "shackle")[1]
    d = TD.decide(h, sh, "round_part")
    assert not d.ok and "Put a sling above it" in d.message      # below a shackle – the plain rule first
    TD.remove(h, sh)
    assert TD.decide(h, _ids(h, "chain")[1], "round_part").ok
    # a pasted branch that brings the other kind of end
    data = TD.copy_branch(h, _ids(h, "chain")[0])
    d, new = TD.paste_branch(g, data, _ids(g, "crane_hook")[0])
    assert d.ok and new is not None
    # the core says the same for a set made by hand
    k = LS.round_part_set(1)
    leg = _ids(k, "round_sling")[0]
    p = k.add("lift_point", name="Z")
    c = k.add("chain", grade=8, diameter=10, length=2.0, shorten_links=0)
    k.link(_ids(k, "crane_hook")[0], c), k.link(c, p)
    assert LS.wrap_refusals(k) == [] and leg
    assert not any("not both" in w for w in LS.problems(k, solving=True))


def test_round_parts_below_a_spreader_are_allowed():
    """Task 0655b (turned round from 0604b's refusal): a round part may hang below a spreader's padeye – dropped there,
    a spreader put in between, a sling moved under one. What W4 does not hang is still refused in words."""
    assert LS.WRAP_UNDER_SPREADER not in LS.wrap_refusals(LS.template("beam 2 round part"))
    g = LS.Graph()
    top = g.add("crane_hook")
    sp = g.add("spreader", **TD.SPREADER)
    g.link(top, sp)
    s = g.add("round_sling", wll=2.0, length=2.0)
    g.link(sp, s, 0)
    d = TD.decide(g, s, "round_part")
    assert d.ok, d.message
    # a spreader put in between a fixed point (one place below) and its round sling
    h = LS.Graph()
    fp = h.add("fixed_point", wll=10.0)
    sl = h.add("round_sling", wll=2.0, length=2.0)
    h.link(fp, sl)
    h.link(sl, h.add("round_part", name="A", hitch="choke"))
    assert TD.decide(h, fp, "spreader").ok
    assert TD.decide(h, fp, "shackle").ok
    # moving a sling with its round part under a spreader
    m = LS.round_part_set(1)
    sp2 = m.add("spreader", **TD.SPREADER)
    m.link(_ids(m, "crane_hook")[0], sp2)
    d = TD.decide(m, sp2, moving=_ids(m, "round_sling")[0])
    assert d.ok, d.message
    e = g.add("round_part", name="A", hitch="choke")
    g.link(s, e)
    assert LS.wrap_refusals(g) == []
    assert not [p for p in LS.problems(g, solving=True) if "spreader" in p]
    # refused: one of two slings moved under a spreader (the other still from the master link) …
    half = "Hang every sling round a part from the spreader, or none of them."
    two = LS.round_part_set(2)
    sp3 = two.add("spreader", **TD.SPREADER)
    two.link(_ids(two, "master_link")[0], sp3, 1)
    d = TD.decide(two, sp3, moving=_ids(two, "round_sling")[0])
    assert not d.ok and d.message == half
    # … and slings from two spreaders
    both = "Slings round a part from two spreaders in one set are not worked out – use one spreader."
    k = LS.template("beam 2 round part")
    ml = k.add("master_link", wll=14.0, mass=2.0)
    k.links = [x for x in k.links if not (k.kind(x["from"]) == "crane_hook")]
    k._ver += 1
    k.link(_ids(k, "crane_hook")[0], ml)
    k.link(ml, _ids(k, "spreader")[0], 0)
    sp4 = k.add("spreader", **TD.SPREADER)
    k.link(ml, sp4, 1)
    d = TD.decide(k, sp4, moving=_ids(k, "web_sling")[1])
    assert not d.ok and d.message == both
    w = _ids(k, "web_sling")[1]                        # made by hand, the core says the same
    k.links = [x for x in k.links if x["to"] != w]
    k._ver += 1
    k.link(sp4, w, 0)
    assert both in LS.wrap_refusals(k) and both in LS.problems(k, solving=True)


def test_a_set_with_web_slings_and_round_parts_reads_back_unchanged_from_its_text():
    g = LS.round_part_set(2, "web_sling", wraps=2)
    again = LS.Graph.from_json(g.to_json())
    assert TD.same_shape(g, again)
    assert LS.problems(again, solving=False) == []
    assert [n["kind"] for n in again.nodes] == [n["kind"] for n in g.nodes]


def test_the_round_part_templates():
    for name, n in (("round part", 1), ("2 round part", 2)):
        g = LS.template(name)
        ends = [x for x in g.nodes if x["kind"] == "round_part"]
        assert len(ends) == n and all(e["hitch"] == "choke" for e in ends)
        assert [e["name"] for e in ends] == ["A", "B"][:n]
        assert LS.problems(g, solving=False) == []
    assert {x["kind"] for x in LS.template("2 round part", sling="web_sling").nodes} >= {"web_sling", "round_part"}
    assert "round part" in LS.ROUND_TEMPLATES and "2 round part" in LS.ROUND_TEMPLATES
    # task 0655b (owner's answer 1 of 14 Dec): Beam + 2 slings round a part – SB-10, two web slings 1 t x 2 m choked, pads
    b = LS.template("beam 2 round part")
    assert LS.BEAM_ROUND in LS.ROUND_TEMPLATES
    assert [n["kind"] for n in b.nodes] == ["crane_hook", "spreader"] + ["web_sling", "round_part"] * 2
    assert _ids(b, "spreader") and b.node(_ids(b, "spreader")[0])["ref"] == "builtin:SB-10"
    assert all(b.node(i)["wll"] == 1.0 and b.node(i)["length"] == 2.0 for i in _ids(b, "web_sling"))
    assert all(b.node(i)["hitch"] == "choke" and b.node(i)["pads"] for i in _ids(b, "round_part"))
    assert sorted(k.get("port") for k in b.links if b.kind(k["from"]) == "spreader") == [0, 1]
    assert all(p.endswith(": pick the spot on the part.") for p in LS.problems(b))
    # solving, a fresh card only asks for its spots – never one of the 0604b refusals
    assert all(p.endswith(": pick the spot on the part.") for p in LS.problems(LS.template("2 round part")))


@pytest.mark.parametrize("source", ["builtin", "project", "own"])
def test_two_padeyes_take_two_drops_even_on_a_copy(source):
    from fresing_render.core import lifting_own as LO

    beam = LS.default_lookup("builtin:SB-10")
    items = {LO.project_ref("Yard beam"): LO.project_copy(beam)["item"], "my/beam": beam}
    lookup = LS.chain_lookup(items.get, LS.default_lookup)
    ref = {"builtin": "builtin:SB-10", "project": LO.project_ref("Yard beam"), "own": "my/beam"}[source]
    g = LS.beam_round_part_set(ref)
    [sp] = _ids(g, "spreader")
    drop = TD.decide(g, sp, "chain", lookup=lookup)
    assert not drop.ok and "takes 2 below" in drop.message
    assert TD.cap(g, sp, lookup=lookup) == 2
    assert LS.problems(g, solving=False, lookup=lookup) == []
    branch = TD.copy_branch(g, g.children(sp)[0])
    decision, added = TD.paste_branch(g, branch, sp, lookup=lookup)
    assert not decision.ok and added is None and len(g.outs(sp)) == 2

    # A set already over capacity is caught by the same rule, even without a drop.
    g.link(sp, g.add("chain"), 2)
    assert any("takes 2 links below it, not 3" in p for p in LS.problems(g, solving=False, lookup=lookup))


def test_own_spreader_with_a_free_third_padeye_takes_a_chain():
    g = LS.beam_round_part_set("my/three")
    [sp] = _ids(g, "spreader")
    bottom = [[x, 0, 0] for x in (-2, 2, 0)]
    lookup = {"my/three": {"rigging": {"bottom": bottom}}}.get
    assert TD.cap(g, sp, lookup=lookup) == 3
    drop = TD.decide(g, sp, "chain", lookup=lookup)
    assert drop.ok and drop.how == "add"
    TD.apply(g, drop, "chain")
    assert not TD.decide(g, sp, "chain", lookup=lookup).ok


def test_an_old_set_that_already_mixes_ends_can_still_be_edited():
    g = LS.round_part_set(1)
    p = g.add("lift_point", name="Z")
    s = g.add("shackle", wll=4.75)
    g.link(_ids(g, "crane_hook")[0], s)
    g.link(s, p)
    d = TD.decide(g, _ids(g, "crane_hook")[0], "chain")     # not made worse: the plain rules decide
    assert d.ok
