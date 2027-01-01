"""A truck and its trailer as one on the vehicle page (task 0884m): the row, what fits, taking off, swapping, random, paint, the bend, the file."""
import json
import math

import numpy as np
import pytest

pytest.importorskip("bpy")
from fresing_render.core.vehicles import combination as C, own as OW, page as PG, paint, picture as P, spec as S  # noqa: E402


def truck(**more):
    return S.change(PG.sample(S.design("truck_long_round")), **more)


def trailer(i="semi_curtain_long"):
    return PG.sample(S.design(i))


def pair(i="semi_curtain_long", **more):
    p = PG.Page(truck(**more))
    assert p.hang(1, trailer(i)), p.said
    return p


# ---------------------------------------------------------------- the row
def test_a_trailer_is_added_swapped_and_taken_off():
    p = PG.Page(truck())
    was = S.write(p.sp)
    assert not p.may_hang() and p.hang(1, trailer())
    assert [q["kind"] for q in p.row][0] == "truck" and p.at == 1 and p.group == "trailer" and p.lead == "truck"
    assert not S.problems(p.whole) and p.sp["legs"] == "up"                         # behind a truck its legs are up
    assert p.hang(1, trailer("semi_tank_fuel")) and p.row[1]["design"] == "semi_tank_fuel" and len(p.row) == 2
    p.take_off(1)
    assert len(p.row) == 1 and p.at == 0 and S.write(p.whole) == was
    for _ in range(3):
        assert p.back()
    assert S.write(p.whole) == was and p.at == 0 and not p.back()


def test_what_is_chosen_goes_to_the_one_that_is_shown():
    p = pair()
    before = C.alone(p.whole)
    assert p.choose("dirt", .7) and p.sp["dirt"] == .7 and C.alone(p.whole) == before
    p.look_at(0)
    assert p.choose("axles", "6x2") or p.said
    assert p.row[1]["dirt"] == .7 and p.sp["kind"] == "truck"
    p.look_at(1)
    p.choose("state", "BRAKE") if "BRAKE" in S.STATES else p.choose("state", S.STATES[1])
    assert len({q["state"] for q in p.row}) == 1                                    # one set of lamps


def test_the_truck_gives_way_for_its_trailer_and_says_so():
    p = PG.Page(PG.sample(S.design("truck_town")))
    t = trailer()
    assert "fifth wheel" in p.does_not_hang(1, t)
    assert p.hang(1, t) and p.whole["body"] == "tractor" and any("tractor" in w for w in p.said)
    assert not S.problems(p.whole)


def test_what_cannot_be_is_refused_and_nothing_changes():
    p = PG.Page(PG.sample(S.design("truck_old_bonnet")))
    was = p.whole
    assert p.does_not_hang(1, trailer()) and not p.hang(1, trailer())
    assert p.said and p.whole is was and not p.past
    van = PG.Page(PG.first("van"))
    assert not C.pulls(van.whole)
    q = pair()
    assert "semi-trailer" in q.may_hang() and not q.hang(2, trailer())


def test_a_grey_choice_of_a_trailer_looks_at_the_truck_too():
    """The page's sentence and the rules of the whole say the same, for every option of every choice."""
    p, grey = pair("semi_box_ribbed"), 0
    for f in S.fields(p.sp):
        for o in f.options if f.sort == "one" else ():
            why = p.why_not(f.id, o.id)
            assert why == p.why_not(f.id, o.id)
            if not why:
                assert not S.problems(C.nest([p.row[0], S.change(p.sp, **{f.id: o.id})])), (f.id, o.id)
            grey += bool(why)
    assert grey


def test_a_longer_neighbour_never_breaks_the_whole():
    p = pair("semi_flat_step")
    f = S.field_of(p.sp, "length")
    for v in np.linspace(f.lo, f.hi, 9):
        p.choose("length", float(v))
        assert not S.problems(p.whole), v
    p.look_at(0)
    for f in S.fields(p.sp):
        for o in f.options[:6] if f.sort == "one" else ():
            p.look_at(0)
            p.choose(f.id, o.id)
            assert not S.problems(p.whole), (f.id, o.id, p.said)


def test_another_design_keeps_the_trailer_when_it_fits():
    p = pair()
    p.look_at(0)
    p.pick_design("truck_long_square")
    assert p.whole["design"] == "truck_long_square" and len(p.row) == 2
    p.pick_design("truck_old_bonnet")
    assert not S.problems(p.whole) and (len(p.row) == 2 or any("trailer went" in w for w in p.said))
    p.pick_group("van")
    assert len(p.row) == 1 and p.lead == "van"


def test_two_trailers_behind_each_other():
    """No design that pulls another trailer is on offer yet; the row is ready for it."""
    link = S.change(PG.sample(S.design("trailer_link_box")), long_set="yes")
    p = PG.Page(truck())
    if not p.hang(1, link):
        pytest.skip(p.said[0])
    assert not p.may_hang()
    if not p.hang(2, S.change(trailer("semi_box_ribbed"), long_set="yes")):
        pytest.skip(p.said[0])
    assert len(p.row) == 3 and p.at == 2 and len(C.apart(p.whole)) == 3 and C.bend(p.whole).outer < 25
    p.take_off(1)
    assert len(p.row) == 2 and p.row[1]["design"] == "semi_box_ribbed"              # it moved up
    assert not S.problems(p.whole)


# ---------------------------------------------------------------- random
@pytest.mark.parametrize("what", ("truck", "trailer", "both"))
def test_random_fits_and_leaves_the_others_alone(what):
    p, seen = pair(), set()
    for seed in range(25):
        was = [C.alone(q) for q in p.row]
        p.at = {"truck": 0, "trailer": 1, "both": 0}[what]
        p.random(seed, all_=what == "both")
        assert not S.problems(p.whole) and len(p.row) == 2
        if what == "trailer":
            assert C.alone(p.whole) == was[0]
        if what == "truck":
            assert p.row[1]["design"] == was[1]["design"] and p.row[1]["paint"] == was[1]["paint"]
        seen.add(tuple(q["design"] for q in p.row))
    assert len(seen) > 2


def test_locks_are_each_vehicles_own():
    p = pair()
    p.lock("paint")
    pt = p.sp["paint"]
    p.look_at(0)
    assert "paint" not in p.locks
    for seed in range(8):
        p.random(seed, all_=True)
        assert p.row[1]["paint"] == pt
    p.hold(1)
    t = C.alone(p.row[1])
    for seed in range(8):
        p.random(seed, all_=True)
        assert C.alone(p.row[1]) == t
    p.look_at(1)
    with pytest.raises(ValueError):
        p.random(3)
    p.hold(0)
    with pytest.raises(ValueError):
        p.random(3, all_=True)


def test_random_for_one_group_of_the_trailer():
    p = pair("semi_flat_long")
    for heading in ("Things", "Axles and steering", PG.PAINT):
        lead = C.alone(p.whole)
        p.random(4, heading)
        assert not S.problems(p.whole) and C.alone(p.whole) == lead


# ---------------------------------------------------------------- paint
def test_the_trucks_paint_runs_on_and_follows():
    p = pair()
    p.same_paint(True)
    assert C.runs_on(p.sp)
    p.look_at(0)
    p.set_paint(scheme="line", c1="RAL 3020", c2="RAL 9010")
    assert p.row[1]["paint"]["c1"] == "RAL 3020" and p.row[1]["paint"]["scheme"] == "line"
    parts = C.apart(p.whole)
    ends = [paint.span(sp) for sp, _x in parts]                                     # one length for both, each in its own coordinates
    assert ends[0][1] == pytest.approx(ends[1][1], abs=1e-3) and ends[0][0] == pytest.approx(ends[1][0] + parts[1][1], abs=1e-3)
    assert ends[0][1] == pytest.approx(C.size(p.whole)[0], abs=.02)
    assert not any("trailer" in sp for sp, _x in parts)
    back = C.together([sp for sp, _x in parts])
    assert S.write(back) == S.write(p.whole)
    p.look_at(1)
    p.colour("c1", "RAL 5010")
    assert not C.runs_on(p.sp) and p.row[0]["paint"]["c1"] == "RAL 3020"


# ---------------------------------------------------------------- the bend
def test_the_bend_against_sums_by_hand():
    """A single truck: the circle its front corner makes, from its wheelbase, overhang, width and steering lock."""
    sp = truck()
    z = S.design_of(sp).size(sp)
    front, *_, = [a.x for a in S.design_of(sp).frame.layout(sp).axle_list()]
    lay = S.design_of(sp).frame.layout(sp).axle_list()
    wb, y = lay[0].x - lay[1].x, lay[0].y
    R = wb / math.tan(C.STEER) + y                                                 # the inner wheel is the one at its end
    b = C.bend(sp)
    assert b.outer == pytest.approx(math.hypot(R + z.width / 2, wb + z.front - front), rel=.01)
    assert b.inner == pytest.approx(R - z.width / 2, rel=.02) and b.ring


def test_a_trailer_cuts_the_corner():
    p = pair()
    a, b = C.bend(C.alone(p.whole)), C.bend(p.whole)
    assert b.wide > a.wide + 2 and b.inner < a.inner and len(b.boxes) == 2 and b.ring
    assert C.bend(trailer()) is None
    img = C.bend_picture(p.whole, 112)
    assert img.shape == (112, 112, 4) and .2 < img[..., 3].mean() < .9
    assert not C.bend_picture(trailer(), 56).any()
    assert "across" in C.bend_words(p.whole)[0] and "ring" in C.bend_words(p.whole)[1]


def test_every_trailer_on_offer_has_a_bend():
    for d in PG.designs("trailer"):
        p = PG.Page(truck())
        assert p.hang(1, PG.sample(d)), (d.id, p.said)
        b = C.bend(p.whole)
        assert b is not None and 6 < b.outer < 20 and 0 <= b.inner < b.outer, d.id


# ---------------------------------------------------------------- its picture
def test_the_picture_has_both_and_the_nearer_one_in_front():
    def box(x0, x1, mat=0):
        V = np.array([(x, y, z) for x in (x0, x1) for y in (-1.2, 1.2) for z in (0, 3)], float)
        T = np.array([(0, 1, 3), (0, 3, 2), (4, 6, 7), (4, 7, 5), (0, 4, 5), (0, 5, 1), (2, 3, 7), (2, 7, 6), (1, 5, 7), (1, 7, 3), (0, 2, 6), (0, 6, 4)])
        return {"V": V, "T": T, "mat": np.full(12, P.looks.KEYS.index("body")), "zone": np.zeros(12), "meta": {}}
    red, blue = (truck(paint={"scheme": "one", "c1": c}, dirt=0.0) for c in ("RAL 3020", "RAL 5010"))
    one = P.draw_row([(box(-4, 1), red, 0.0)], 96)
    two = P.draw_row([(box(-4, 1), red, 0.0), (box(-9, 0), blue, -4.5)], 96)
    swap = P.draw_row([(box(-9, 0), blue, 0.0), (box(-4, 1), red, 4.5)], 96)
    assert one.shape == two.shape == (96, 96, 4)
    on = two[..., 3] > .5
    reds = on & (two[..., 0] > two[..., 2])
    assert reds.sum() > 200 and (on & ~reds).sum() > 200 and np.abs(two - swap).max() < .02      # the order does not matter: the nearer one wins


def test_the_pictures_key_says_what_is_behind_it():
    p = pair()
    k = P.key(p.whole)
    assert k != P.key(C.alone(p.whole))
    p.set_paint(scheme="one", c1="RAL 6018")
    assert P.key(p.whole) != k


# ---------------------------------------------------------------- the file
def test_a_combination_is_saved_and_read_back(tmp_path):
    p = pair("semi_low_ramps")
    p.choose("state", S.STATES[-1])
    path = OW.save(p.whole, str(tmp_path), "My low loader", "0.2.720")
    got = OW.load(path)
    assert [q["design"] for q in C.row(got)] == [q["design"] for q in p.row] and {q["state"] for q in C.row(got)} == {"AUTO"}
    d = json.loads(open(path, encoding="utf-8").read())
    assert d["type"] == "truck"
    q = PG.Page(truck())
    assert q.put(got, path) and len(q.row) == 2 and q.own == path
    q.look_at(1)
    assert q.put(trailer("semi_tank_silo")) and q.row[1]["design"] == "semi_tank_silo" and q.row[0]["kind"] == "truck"      # a trailer comes in the trailer's place
    assert " + " in C.title(got) and C.size(got)[0] > 12


def test_several_at_once_stay_single():
    p = PG.Page(pair().whole, ["a", "b"])
    assert len(p.row) == 1 and p.may_hang() and not p.hang(1, trailer())
    for seed in range(12):
        p.random(seed)
        assert len(p.row) == 1 and "trailer" not in p.for_vehicle(truck())


def test_the_trailers_groups_are_the_briefs():
    want = ["Kind", "Length and bed", "Axles and steering", "Front", "Things", "Load", "Condition"]
    for d in PG.designs("trailer"):
        assert [h for h, _f in PG.groups_of(PG.sample(d))] == want, d.id


def test_the_own_logo_of_a_trailer_is_saved_with_its_kits_name(monkeypatch):
    from fresing_render.core.vehicles import own as OW
    monkeypatch.setattr(OW, "kit_names", lambda: ["Mine"])
    p = PG.Page(PG.sample(S.design("truck_long_round")))
    assert p.hang(1, PG.sample(S.design("semi_curtain_long")))
    w = p.whole
    w = {**w, "trailer": {**w["trailer"], "mark": "logo"}}
    got = OW.read_file(OW.text(w, "Pair")).sp
    assert got["trailer"]["paint"]["kit"] == "Mine" and "kit" not in got["paint"]
    monkeypatch.setattr(OW, "kit_names", None)                          # an older file: no name in it
    f = OW.read_file(OW.text(w, "Pair"))
    assert f.unnamed and f.sp["trailer"]["mark"] == "none" and any("brand kit" in x for x in f.said())
