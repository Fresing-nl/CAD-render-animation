"""Task 0534 - independent tests of the step rule (written from DESIGN.md 3.1 / 6 and the task's Done-when, not from the code)."""

import numpy as np
import pytest

from fresing_render.core import instructions as I

P = I.Piece
UP = np.array((0.0, 0.0, 1.0))


def base(uid="base", name="FRAME"):
    return P(uid, name, lo=(0, 0, 0), hi=(1, 1, .1), status="base")


def plate(uid, z, win, name=None, file=""):
    return P(uid, name or f"PLATE {uid}", file, lo=(0, 0, z), hi=(1, 1, z + .02), axis=(np.zeros(3), UP), window=win)


def bolt(uid, z0, z1, win=(0, .2), name="ISO 4762 M8", x=.5, y=.5, axis=True):
    return P(uid, name, fastener=True, lo=(x - .005, y - .005, z0), hi=(x + .005, y + .005, z1),
             axis=(np.array((x, y, 0.0)), UP) if axis else None, window=win)


def all_uids(steps):
    return [u for s in steps for u in list(s.uids) + list(s.fasteners)]


def where(steps, uid):
    return [s.number for s in steps if uid in s.uids or uid in s.fasteners]


def check_invariants(pieces, steps):
    got = all_uids(steps)
    assert sorted(got) == sorted(p.uid for p in pieces)          # every uid exactly once
    assert [s.number for s in steps] == list(range(1, len(steps) + 1))
    n = len(pieces)
    assert sum(ln.count for _, ln, _ in I.bill(steps)) == n
    for k in range(1, len(steps) + 1):
        st = I.state_at(steps, k)
        assert set(st) == {p.uid for p in pieces}
        for s in steps:
            for u in list(s.uids) + list(s.fasteners):
                want = "placed" if s.number < k else ("new" if s.number == k else "hidden")
                if k == 1 and s.number == 1 and u in s.uids:
                    want = "placed"      # the base is shown placed in step 1 (documented in state_at); its fasteners are "new"
                assert st[u] == want, (k, s.number, u)


def test_through_bolt_in_a_stack_joins_the_last_plate_fitted():
    ps = [base(), plate("a", .1, (.5, 1)), plate("b", .12, (.25, .5)), bolt("bolt", .09, .16)]
    steps = I.plan(ps)
    assert where(steps, "a") == [2] and where(steps, "b") == [3]
    assert where(steps, "bolt") == [3]
    check_invariants(ps, steps)


def test_nut_and_washer_on_a_long_bolt_land_with_the_piece_they_hold():
    ps = [base(), plate("a", .1, (.5, 1)), plate("b", .12, (.25, .5)),
          bolt("bolt", .09, .20, win=(0, .1)),
          bolt("washer", .14, .145, win=(0, .1), name="DIN 125 M8"),
          bolt("nut", .145, .16, win=(0, .1), name="ISO 4032 M8")]
    steps = I.plan(ps)
    assert where(steps, "washer") == where(steps, "nut") == where(steps, "bolt")
    # the washer / nut sit above plate b: their axis line (+-1.5 x length) must still reach b, else loose Fasten step
    assert where(steps, "bolt") == [3]
    check_invariants(ps, steps)


def test_stud_into_the_base_lands_in_step_one():
    ps = [base(), bolt("stud", .0, .15, win=(.9, 1), name="STUD M8", x=.2, y=.2), plate("a", .1, (.5, .8), )]
    ps[2].lo = (.5, .5, .1); ps[2].hi = (.9, .9, .12)   # plate not on the stud
    steps = I.plan(ps)
    # stud (window start .9 -> fitted before everything) holds the base only
    assert where(steps, "stud") == [1]
    check_invariants(ps, steps)


def test_identical_pieces_in_different_rounds_are_not_one_step():
    ps = [base()] + [P(f"w{i}", "WHEEL", "w.step", lo=(i * .3, 0, .1), hi=(i * .3 + .1, .1, .2), window=w)
                     for i, w in enumerate(((.5, 1), (.5, 1), (.25, .5), (.25, .5)))]
    steps = I.plan(ps)
    assert [s.title for s in steps] == ["Start with", "Fit 2 x WHEEL", "Fit 2 x WHEEL"]
    check_invariants(ps, steps)
    ps2 = [base()] + [P(f"w{i}", "WHEEL", "w.step", lo=(i * .3, 0, .1), hi=(i * .3 + .1, .1, .2), window=(.1 * (i + 1), 1))
                      for i in range(3)]
    steps = I.plan(ps2)
    assert len(steps) == 4 and all(s.title == "Fit WHEEL" for s in steps[1:])


def test_identical_pieces_in_one_round_one_step():
    ps = [base()] + [P(f"w{i}", "WHEEL", "w.step", lo=(i * .3, 0, .1), hi=(i * .3 + .1, .1, .2), window=(.5, 1)) for i in range(5)]
    steps = I.plan(ps)
    assert [s.title for s in steps] == ["Start with", "Fit 5 x WHEEL"]
    assert [(ln.count, ln.name) for ln in steps[1].lines] == [(5, "WHEEL")]


def test_same_name_other_file_are_two_lines_and_two_items():
    ps = [base(), P("a", "SCREW", "a.step", lo=(0, 0, .1), hi=(.1, .1, .2), window=(.5, 1)),
          P("b", "SCREW", "b.step", lo=(.3, 0, .1), hi=(.4, .1, .2), window=(.5, 1))]
    steps = I.plan(ps)
    # different file: must not become "Fit 2 x SCREW" with one line
    lines = [ln for s in steps for ln in s.lines if ln.name == "SCREW"]
    assert sorted((ln.file, ln.count) for ln in lines) == [("a.step", 1), ("b.step", 1)]
    assert len([1 for _, ln, _ in I.bill(steps) if ln.name == "SCREW"]) == 2
    assert not any(s.title.startswith("Fit 2 x") for s in steps)
    check_invariants(ps, steps)


def test_sub_assembly_piece_is_one_line():
    sub = P("sub", "GEARBOX", "g.step", lo=(0, 0, .1), hi=(.2, .2, .3), window=(.5, 1), parts=[(f"p{i}", "g.step") for i in range(7)])
    steps = I.plan([base(), sub])
    ln = steps[1].lines
    assert len(ln) == 1 and ln[0].count == 1 and "sub-assembly, 7 parts" in ln[0].note
    assert I.sub_note(7) == "sub-assembly, 7 parts"
    check_invariants([base(), sub], steps)


def test_stays_go_to_step_one():
    ps = [base(), P("st", "RAIL", lo=(0, 0, .1), hi=(1, .1, .2), status="stays"), plate("a", .3, (.5, 1))]
    steps = I.plan(ps)
    assert sorted(steps[0].uids) == ["base", "st"]
    assert where(steps, "a") == [2]
    check_invariants(ps, steps)


def test_size_limit():
    mk = lambda n: [base()] + [P(f"p{i}", f"P{i}", lo=(i, 0, .1), hi=(i + .5, .5, .2), window=(.5, 1)) for i in range(n - 1)]
    assert len(all_uids(I.plan(mk(I.MAX_PIECES)))) == I.MAX_PIECES
    with pytest.raises(I.TooMany) as e:
        I.plan(mk(I.MAX_PIECES + 1))
    assert "sub-assembly" in str(e.value)
    assert "301" in str(e.value)


@pytest.mark.parametrize("max_steps", [2, 3, 5, 8])
def test_joining_keeps_every_piece_once(max_steps):
    ps = [base()] + [P(f"p{i}", f"PLATE {i}", lo=(i, 0, .1), hi=(i + .5, .5, .2), window=(.5, 1)) for i in range(12)]
    ps += [P(f"q{i}", f"BRACKET {i}", lo=(i, 2, .1), hi=(i + .5, 2.5, .2), window=(.2, .5)) for i in range(6)]
    ps += [bolt("b0", .09, .21, x=.25, y=.25, win=(0, .1))]
    steps = I.plan(ps, max_steps=max_steps)
    # FINDING candidate: the design says 'more than max_steps -> joined'; two rounds cannot go below 1 + 2 steps
    assert len(steps) <= max(max_steps, 3)
    check_invariants(ps, steps)


def test_loose_fastener_is_placed_by_its_round():
    ps = [base(), plate("early", .1, (.8, 1)), plate("mid", .12, (.4, .6)), plate("late", .14, (.1, .3)),
          P("lose", "SCREW", fastener=True, lo=(9, 9, 9), hi=(9.01, 9.01, 9.02), window=(.6, .8), axis=(np.array((9., 9, 0)), UP))]
    steps = I.plan(ps)
    titles = [s.title for s in steps]
    i = titles.index("Fasten")
    # leaves before 'early' (start .8)? its window starts at .6 -> fitted after the piece starting .8, before the piece starting .4
    assert where(steps, "early")[0] < i + 1 < where(steps, "mid")[0]
    assert steps[i].uids == [] and steps[i].fasteners == ["lose"]
    check_invariants(ps, steps)


def test_loose_fastener_with_early_round_is_not_last():
    ps = [base(), plate("a", .1, (.2, .4)), plate("b", .12, (.1, .3)),
          P("lose", "SCREW", fastener=True, lo=(9, 9, 9), hi=(9.01, 9.01, 9.02), window=(.9, 1))]
    steps = I.plan(ps)
    assert [s.title for s in steps][1] == "Fasten"
    check_invariants(ps, steps)


def test_fastener_without_axis_uses_touching_boxes():
    ps = [base(), plate("a", .1, (.5, 1)), plate("b", .12, (.25, .5)), bolt("s", .115, .125, axis=False)]
    steps = I.plan(ps)
    assert where(steps, "s") == [3]
    check_invariants(ps, steps)


def test_fastener_that_runs_past_its_piece_in_the_wrong_direction_is_not_held():
    # bolt axis is x, piece lies far above in z: not held -> Fasten step
    f = P("f", "SCREW", fastener=True, lo=(0, 0, .5), hi=(.02, .01, .51), axis=(np.array((0., 0, .5)), np.array((1., 0, 0))), window=(0, .1))
    ps = [base(), plate("a", .1, (.5, 1)), f]
    steps = I.plan(ps)
    assert [s.title for s in steps if not s.uids] == ["Fasten"]
    check_invariants(ps, steps)


def test_fastener_not_fitted_before_the_piece_it_holds():
    # fastener window starts LATER than the plate's (so it is fitted EARLIER than the plate): it cannot hold it
    ps = [base(), plate("a", .1, (.2, .4)), bolt("early", .09, .13, win=(.7, .9))]
    steps = I.plan(ps)
    assert where(steps, "early") != where(steps, "a") or where(steps, "early") == [1]
    check_invariants(ps, steps)


def test_state_and_bill_on_a_mixed_model():
    ps = [base(), plate("a", .1, (.5, 1)), plate("b", .12, (.25, .5)), bolt("bolt", .09, .16),
          P("w1", "WASHER", fastener=True, lo=(.1, .1, .14), hi=(.12, .12, .141), window=(0, .2)),
          P("sub", "BOX", lo=(0, 0, .2), hi=(.1, .1, .3), window=(0, .25), parts=[("x", "f"), ("y", "f")])]
    steps = I.plan(ps)
    check_invariants(ps, steps)
    rows = I.bill(steps)
    assert [r[0] for r in rows] == list(range(1, len(rows) + 1))
    items = I.items_of(rows)
    by = {p.uid: p for p in ps}
    for s in steps:
        for u, it in I.step_items(s, items, by).items():
            assert 1 <= it <= len(rows)


def test_round_trip():
    ps = [base(), plate("a", .1, (.5, 1)), plate("b", .12, (.25, .5)), bolt("bolt", .09, .16),
          P("sub", "BOX", "b.step", lo=(0, 0, .2), hi=(.1, .1, .3), window=(0, .25), parts=[("x", "f"), ("y", "f")])]
    steps = I.plan(ps)
    st2, by = I.from_data(I.to_data(steps, ps))
    assert [(s.number, s.title, s.uids, s.fasteners) for s in st2] == [(s.number, s.title, s.uids, s.fasteners) for s in steps]
    assert [[(l.count, l.name, l.file, l.note) for l in s.lines] for s in st2] == \
           [[(l.count, l.name, l.file, l.note) for l in s.lines] for s in steps]
    assert set(by) == {p.uid for p in ps} and by["sub"].parts == [("x", "f"), ("y", "f")]
    import json
    json.dumps(I.to_data(steps, ps))      # plain data


def test_empty_and_single():
    assert I.plan([]) == []
    s = I.plan([base()])
    assert len(s) == 1 and s[0].title == "Start with"


def test_no_base_given_uses_biggest():
    ps = [P("small", "S", lo=(0, 0, 0), hi=(.1, .1, .1), window=(.5, 1)), P("big", "B", lo=(0, 0, 0), hi=(2, 2, 2), window=(.5, 1))]
    steps = I.plan(ps)
    assert steps[0].uids == ["big"]
    check_invariants(ps, steps)
