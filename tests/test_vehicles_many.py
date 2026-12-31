"""Task 0836g without Blender: many vehicles at once, the page's logic, the pictures."""
import json
import math

import bpy  # noqa: F401 - brings mathutils
import numpy as np
import pytest

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, many as M, page as PG, paint, picture, spec as S

SEMI = ("trailer",)


def boxes(puts):
    return [M.outline(p.x, p.y, p.heading, S.design_of(p.spec).size(p.spec)) for p in puts]


def nobody_touches(puts):
    A = boxes(puts)
    return not any(M.touch(A[i], A[j]) for i in range(len(A)) for j in range(i))


def test_the_same_number_gives_the_same_vehicles():
    a = M.ask(way="QUEUE", seed=5, number=12, only=SEMI, line=((-400, 0), (0, 0)))
    one, two = M.plan(a, {"line": a["line"]}), M.plan(a, {"line": a["line"]})
    assert one == two and len(one[0]) == 12
    other = M.plan({**a, "seed": 6}, {"line": a["line"]})[0]
    assert [p.spec["design"] for p in other] != [p.spec["design"] for p in one[0]]
    assert M.plan(M.read(M.write(a)), {"line": a["line"]}) == one


def test_a_queue_stands_nose_to_tail_and_says_when_the_line_is_too_short():
    a = M.ask(way="QUEUE", seed=1, number=10, only=SEMI, line=((-60, 0), (0, 0)))
    puts, words = M.plan(a, {"line": a["line"]})
    assert len(puts) == 10 and "longer" in words[0]                      # the number counts, and it says so
    assert nobody_touches(puts)
    assert all(p.spec["state"] == M.WAITING for p in puts)


def test_bays_lie_beside_the_line_and_what_is_wider_stays_out():
    got = M.bays_beside((0, 0), (35, 0), 3.5, 90, False, 18.0)
    assert len(got) == 10 and all(abs(b.inward - math.pi / 2) < 1e-6 for b in got)
    assert len(M.bays_beside((0, 0), (35, 0), 3.5, 45, False, 18.0)) < 10
    other = M.bays_beside((0, 0), (35, 0), 3.5, 90, True, 18.0)
    assert all(math.sin(b.inward) < -.99 for b in other)
    a = M.ask(way="BAYS", seed=2, filled=1.0, bay=3.5, deep=18.0, only=SEMI)
    puts, _w = M.plan(a, {"bays": got})
    assert puts and nobody_touches(puts) and all(p.spec["state"] == M.PARKED for p in puts)
    narrow = M.bays_beside((0, 0), (35, 0), 2.4, 90, False, 18.0)
    assert not M.plan({**a, "bay": 2.4}, {"bays": narrow})[0]


def test_what_stands_there_is_left_alone():
    a = M.ask(way="QUEUE", seed=1, number=4, only=SEMI, line=((-200, 0), (0, 0)))
    ways = {"line": a["line"]}
    free = M.plan(a, ways)[0]
    there = boxes(free[1:2])
    left = M.plan(a, ways, there)[0]
    assert len(left) < len(free) and not any(M.touch(b, there[0]) for b in boxes(left))
    assert free[2].i not in [p.i for p in M.plan(a, ways, (), {free[2].i})[0]]


def test_only_the_asked_colours():
    ways = {"line": [(-400, 0), (0, 0)]}
    ask = dict(way="QUEUE", seed=3, number=8, only=SEMI, line=((-400, 0), (0, 0)))
    assert {p.spec["paint"]["scheme"] for p in M.plan(M.ask(**ask, scheme="white"), ways)[0]} == {"white"}
    assert {p.spec["paint"]["c1"] for p in M.plan(M.ask(**ask, colour="RAL 3020"), ways)[0]} == {"RAL 3020"}


def test_many_share_their_shapes_and_a_shuffle_brings_no_new_ones():
    """500 vehicles, each of its own shape, took a minute to place and two to shuffle."""
    def drawn(seed, only):
        return [M.draw(M.ask(seed=seed, only=only), i, M.PARKED) for i in range(300)]
    for only in (("truck",), SEMI):
        one, two = drawn(1, only), drawn(2, only)
        shapes, more = ({S.shape_key(sp) for sp in x} for x in (one, two))
        assert 60 < len(shapes) <= M.LOOKS and len(shapes | more) <= M.LOOKS
        assert not any(V.problems(sp) for sp in one)
        assert len({sp["plate"] for sp in one}) > 280 and len({sp["dirt"] for sp in one}) > 20
        assert len({(S.shape_key(sp), json.dumps(sp["paint"])) for sp in one}) > 1.3 * len(shapes)      # the same shape, another paint


# ---- the page
def test_the_page_draws_every_field_of_every_kind():
    for d in S._DESIGNS.values():
        sp = PG.sample(d)
        names = [f.id for _h, fs in PG.groups_of(sp) for f in fs]
        assert len(names) == len(set(names)) == len(V.fields(sp))
        for f in V.fields(sp):
            assert isinstance(PG.said_of(sp, f.id), str) and f.sort in ("one", "number", "several", "carried", "text")


def test_locks_hold_and_random_fits():
    p = PG.Page(PG.sample(PG.designs("trailer")[3]))
    p.colour("c1", "RAL 5010")
    p.lock("paint")
    was = dict(p.sp["paint"])
    seen = set()
    for seed in range(1, 15):
        p.random(seed)
        seen.add(p.sp["design"])
        assert p.sp["paint"] == was and p.group == "trailer" and not S.problems(p.sp)
    assert len(seen) > 4
    p.lock("design")
    d = p.sp["design"]
    p.random(99)
    assert p.sp["design"] == d


def test_several_selected_take_only_what_was_touched():
    ds = PG.designs("trailer")
    a, b = PG.sample(ds[0]), {**PG.sample(ds[4]), "dirt": .9}
    p = PG.Page(a, ["a", "b"])
    p.colour("c1", "RAL 6018")
    got = p.for_vehicle(b)
    assert got["design"] == b["design"] and got["dirt"] == .9 and got["paint"]["c1"] == "RAL 6018"
    p.pick_design(ds[7].id)
    assert p.for_vehicle(b)["design"] == ds[7].id


def test_a_number_goes_on_its_step_and_back_to_automatic():
    sp = PG.sample(V.design("truck_long_round"))
    p = PG.Page(sp)
    f = S.field_of(sp, "wheelbase")
    auto = S.value(sp, "wheelbase")
    p.choose("wheelbase", auto + 1.1 * f.step)
    assert p.sp["wheelbase"] == pytest.approx(auto + f.step)
    p.choose("wheelbase", None)
    assert p.sp.get("wheelbase") is None


def test_typed_colours():
    assert PG.colour_of("5010") == "RAL 5010" and PG.colour_of("ral 3020") == "RAL 3020" and PG.colour_of("1a2b3c") == "#1A2B3C"
    assert PG.colour_of("bluish") == ""
    sp = PG.sample(PG.designs("trailer")[0])
    assert "Cab" not in PG.scheme_label(sp, "cab") and all(PG.scheme_label(sp, s) for s in paint.schemes(sp))


def test_a_picture_shows_the_vehicle_in_its_paint(tmp_path):
    d = V.design("semi_curtain_long")
    red = {**PG.sample(d), "paint": {"scheme": "one", "c1": "RAL 3020"}}
    a = picture.shape(red)
    im = picture.draw(a, red, 96)
    assert im.shape[:2] == (96, 96)
    seen = im[..., 3] > .5
    assert .08 < seen.mean() < .9 and not seen[0].any() and not seen[-1].any()
    c = im[seen][:, :3].mean(0)
    assert c[0] > 1.4 * c[2]
    blue = {**red, "paint": {"scheme": "one", "c1": "RAL 5010"}}
    assert picture.key(red) != picture.key(blue) and np.abs(picture.draw(a, blue, 96) - im).max() > .2
    assert bake is not None


def test_no_two_paint_buttons_read_the_same():
    for design in ("van_large", "truck_town", "semi_curtain_long"):
        sp = PG.sample(V.design(design))
        names = [PG.scheme_label(sp, n) for n in PG.paint.schemes(sp)]
        assert len(set(names)) == len(names)
