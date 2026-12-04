"""Study 0503 – checks of the top-down layout and the drop rules (plain Python).

    cd tasks/0503 && PYTHONPATH=../.. ~/venv/bin/python -m pytest -q test_topdown.py
"""
import itertools
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sets as S  # noqa: E402
import topdown as TD  # noqa: E402

LS = TD.use()
ALL = dict(S.SETS)
ALL.update({f"card {t}": (lambda t=t: LS.template(t)) for t in LS.TEMPLATES})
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
    TD.remove(g, a)                              # a leg in a chain: the spreader moves up to the master link
    assert sorted(TD.parents(g, sp)) == sorted([ml, b])
    n0 = len(g.nodes)
    TD.remove(g, ml)                             # the master link: its other leg goes, the spreader is still hung
    assert g.node(sp) is None or TD.parents(g, sp)       # (by nothing left: it went with them)
    assert len(g.nodes) < n0
