"""Closed trailer bodies (task 0884e): every state of every one – the sizes it says, parts that move about their own hinge, depth, what gives way."""
from __future__ import annotations

SECS = 191      # until a run has recorded it (task 1022)

import bpy                                          # noqa: F401 – first: it brings mathutils
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, spec, trailer_frame as F
from fresing_render.core.vehicles.parts import opened

BODIES = ("curtain", "box", "box_step", "box_low", "reefer", "livestock", "walking", "cover", "race")
STARTS = [d for d in V.designs_of("", offered=False) if spec.get(d.kind).group == "trailer" and F.FRAME.layout(V.new(d.kind, design=d.id)).B.id in BODIES]
NEW = {"semi_curtain_volume", "semi_curtain_coil", "semi_curtain_cover", "semi_box_double", "semi_box_furniture", "semi_box_town", "semi_box_low", "semi_reefer_two", "semi_livestock_three",
       "semi_livestock_low", "semi_walking_chips", "semi_walking_painted", "semi_race_team"}


def make(i, **own):
    d = V.design(i)
    sp = V.new(d.kind, design=i)
    return V.change(sp, **own) if own else sp


def layout(sp):
    return F.FRAME.layout(sp)


def points(parts, *nodes):
    return np.concatenate([p.V for p in parts if not nodes or p.node in nodes])


def every_state(sp):
    """As it comes, each state of its body by itself, and all of them at once."""
    B = layout(sp).B
    shown = {f.id for f in V.fields(sp)}
    ways = [(f.id, o.id) for f in B.states if f.id in shown for o in f.options[1:]]
    return [sp, *(V.change(sp, **{a: b}) for a, b in ways), V.change(sp, **{a: b for a, b in ways})]


def test_all_starts_are_there_and_wait_for_the_owner():
    assert NEW <= {d.id for d in STARTS}
    assert {layout(make(d.id)).B.id for d in STARTS} == set(BODIES)
    for d in STARTS:
        assert d.about.endswith(".") and V.problems(make(d.id)) == [] and spec.legal(make(d.id)) == [], d.id


@pytest.mark.parametrize("i", [d.id for d in STARTS])
def test_every_state_keeps_its_size_and_is_the_same_in_parts(i):
    for sp in every_state(make(i)):
        what = {f.id: sp.get(f.id) for f in layout(sp).B.states}
        assert V.problems(sp) == [] and V.read(V.write(sp)) == sp, what
        size, m, q = layout(sp).size(), F.make(sp, "light"), F.make(sp, "light", True)
        P = points(m.parts)
        lo, hi = P.min(0), P.max(0)
        assert lo[0] > size.rear - .12 and hi[0] < size.front + .12 and -.04 < lo[2] and hi[2] < size.height + .05, (what, lo, hi, size)
        assert max(-lo[1], hi[1]) < size.width / 2 + .06, (what, lo, hi, size)
        A = points(opened(q.parts, q.doors, F.pose(sp)))
        assert A.shape == P.shape and np.abs(A - P).max() < 1e-4, what
        assert set(q.doors) <= {p.node for p in q.parts}, what


@pytest.mark.parametrize("i", [d.id for d in STARTS])
def test_every_moving_part_has_a_plain_name_and_really_moves(i):
    sp = make(i)
    m = F.make(sp, "light", True)
    names = {r["node"]: r["name"] for r in layout(sp).moves()}
    for n in m.doors:
        assert names[n] and names[n][0].isupper() and "_" not in names[n], n
        assert np.abs(points(opened(m.parts, m.doors, {n: 1.0}), n) - points(m.parts, n)).max() > .15, n


@pytest.mark.parametrize("i", [d.id for d in STARTS])
def test_each_level_is_planned_not_thinned(i):
    """The close shape within its limit, the near one at most a little thinned, the far one light."""
    p = next(p for p in layout(make(i)).pieces() if p.kind == "body")
    tris = []
    for level in ("close", "near", "light"):
        with kit.at_level(level):
            tris.append(kit.triangles(p.module.make(p.v.at(level, False)).parts))
    assert tris[0] <= F.BUDGET["body"][0] and tris[1] <= F.BUDGET["body"][1] * 1.6 and tris[2] <= F.BUDGET["body"][2] * 1.7, tris
    assert tris[0] >= tris[1] > tris[2]


def test_a_longer_body_gets_more_posts_not_wider_ones():
    for i, name in (("semi_curtain_long", "SIDE POST"), ("semi_livestock_three", "SIDE POST"), ("semi_walking_chips", "COVER BOW")):
        got = []
        for long in (9.0, 13.0):
            parts = [p for p in F.make(make(i, length=long), "near").parts if p.name == name]
            got.append((len(parts), max(float(np.ptp(p.V[:, 0])) for p in parts)))
        assert got[1][0] > got[0][0] and got[1][1] == pytest.approx(got[0][1], abs=.004), (i, got)


def test_what_is_only_there_sometimes_is_only_shown_then():
    ids = lambda sp: {f.id for f in V.fields(sp)}                                                      # noqa: E731
    a = make("semi_box_long")
    assert "side_door" not in ids(a) and "side_door" in ids(V.change(a, body_side="both"))
    assert "doors" in ids(a) and "doors" not in ids(V.change(a, body_rear="roller")) and "roller" in ids(V.change(a, body_rear="roller"))
    b = make("semi_curtain_long")
    assert "roof_up" not in ids(b) and "roof_up" in ids(V.change(b, body_roof="lift")) and "drop" in ids(make("semi_curtain_boards"))
    assert "body_goods" not in ids(make("semi_walking_chips", body_load="none"))


def test_coils_stand_in_an_open_well():
    sp = make("semi_curtain_coil")
    d0, d1, deep = layout(sp).F.trough(layout(sp))
    assert d1 - d0 == pytest.approx(7.23, abs=.01) and deep == .30
    floor = layout(sp).floor
    coils = points([p for p in F.make(sp, "near").parts if "COIL" in p.name])
    assert floor - deep - .02 < coils[:, 2].min() < floor - .05
    with pytest.raises(ValueError, match="open well"):
        V.change(make("semi_curtain_long"), body_load="coils", frame="ladder")


def test_two_decks_higher_than_four_metres_only_when_it_is_said():
    sp = make("semi_box_double")
    assert layout(sp).size().height > 4.8 and spec.legal(sp) == []
    with pytest.raises(ValueError):
        V.change(make("semi_box_furniture"), body_height=3.9)


def test_the_low_deck_lies_between_the_wheels():
    sp = make("semi_box_low")
    q = layout(sp)
    assert q.floor == .30 and q.size().height <= 4.0
    parts = F.make(sp, "near").parts
    house = [p for p in parts if p.name == "WHEEL HOUSE"]
    wheels = points([p for p in parts if p.node.startswith("wheel_")])
    assert min(np.abs(p.V[:, 1]).min() for p in house) == pytest.approx(.805, abs=.002)                  # 1.61 m between them
    assert np.abs(wheels[:, 1]).min() > .84


def test_the_ramp_reaches_the_ground():
    for i in ("semi_livestock_three", "semi_livestock_low"):
        P = points(F.make(make(i, tail="down"), "light").parts, "ramp")
        assert abs(P[:, 2].min()) < .06, i


def test_the_platform_lies_flat_at_both_decks():
    for i in ("semi_box_low", "semi_race_team"):
        low, high = (points([p for p in F.make(make(i, platform=h), "light").parts if p.name == "PLATFORM"]) for h in ("low", "high"))
        assert np.ptp(low[:, 2]) < .06 and np.ptp(high[:, 2]) < .06 and high[:, 2].min() > low[:, 2].max() + 1.2, i


# -- depth: no part is a line of paint, no opening a black patch

@pytest.mark.parametrize("i", [d.id for d in STARTS])
def test_pieces_have_a_thickness_of_their_own(i):
    for p in layout(make(i)).pieces():
        if p.kind != "body":
            continue
        with kit.at_level("near"):
            parts = p.module.make(p.v.at("near", False)).parts
        for q in parts:
            if q.name.split()[0] in ("FRAME", "SIDE", "REAR", "DOOR", "HINGE", "LOCK", "CORNER", "ROOF", "PLANK", "RAMP", "PLATFORM", "SLIDE", "WINDOW"):
                assert np.ptp(q.V, 0).min() >= .0015, (i, q.name, np.ptp(q.V, 0))
