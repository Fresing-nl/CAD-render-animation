"""Doors, windows, hatches … set freely in the walls of a truck body (task 0893a): the walls and what one can do on them, the truck round them, the shapes, and
that trucks saved before look as they did."""
from __future__ import annotations

import json
import os
import random
import re

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                       # noqa: E402
from fresing_render.core.vehicles import body_places as P, modular, truck_frame as F   # noqa: E402
import truck_body_prints                                             # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))


def wall(i="right", long=6.0, high=2.2, **kw):
    return P.Wall(i, long, high, under=((.2, 3.0, False), (.2, 1.6, True), (4.2, 5.8, True)), **kw)


def board(got=(), **kw):
    return P.Board({"left": wall("left"), "right": wall("right", **kw), "roof": P.Wall("roof", 6.0, 2.2), "rear": P.Wall("rear", 2.55, 2.2, ends=(.11, .11))}, got)


def truck(body="box", design="truck_town", **own):
    sp = V.change(V.new("truck", design=design), body=body)
    return V.change(sp, **own) if own else sp


def body_piece(sp):
    return next(p for p in F.FRAME.layout(sp).pieces() if p.kind == "body")


# --------------------------------------------------------------------------------------------- the walls
def test_a_door_finds_its_place_and_the_next_one_another():
    b = board()
    for _ in range(3):
        b = P.Board(b.walls, b.add("door", "right"))
    assert not b.faults and [i.wall for i in b.items] == ["right"] * 3
    rooms = sorted(i.room() for i in b.items)
    assert all(a[1] <= c[0] + 1e-3 for a, c in zip(rooms, rooms[1:]))
    with pytest.raises(ValueError, match=r"^Hinged door: 1\.14 m are needed with its frame, on the right there is no such place left$"):
        for _ in range(9):
            b = P.Board(b.walls, b.add("door", "right"))


def test_a_place_is_the_free_one_nearest_to_where_it_was_put():
    b = P.Board(board().walls, [["door", {"wall": "right", "at": 2.0}]])
    got = P.Board(b.walls, b.add("door", "right", at=2.3)).items[1]
    assert got.at == pytest.approx(3.15, abs=.051) and got.room()[0] >= b.items[0].room()[1] - 1e-3
    up = P.Board(b.walls, b.add("vent", "right", at=2.1, up=2.0))              # above the door there is no room: beside it at that height
    assert not up.faults
    assert P.Board(b.walls, b.move(0, at=9)).items[0].at == pytest.approx(6 - .16 - .075 - .95, abs=.051)


def test_what_cannot_be_says_why():
    door = {"wall": "right", "at": 1.0}
    for got, k, text in (
            ([["door", door], ["window", {"wall": "right", "at": 1.5}]], 1, "Window on the right at 1.50 m needs the room of the hinged door on the right at 1.00 m"),
            ([["sliding", {"wall": "right", "at": 1.0}], ["window", {"wall": "right", "at": 2.6}]], 1, "Window on the right at 2.60 m: the sliding door on the right at 1.00 m runs over it when it opens"),
            ([["door", {"wall": "right", "at": 5.4}]], 0, "Hinged door on the right at 5.40 m: there it stands over the rear end of the wall; from 0.27 m to 4.81 m it can be"),
            ([["awning", {"wall": "rear"}]], 0, "An awning does not go at the rear, but on the right or on the left"),
            ([["door", {"wall": "front"}]], 0, "This body has no wall at the front"),
            ([["window", {"wall": "right", "at": 1.0, "up": 2.0}]], 0, "Window on the right at 1.00 m ends 2.25 m above the floor; the wall takes openings up to 2.20 m"),
            ([["step", {"wall": "right", "at": 3.3}]], 0, "Fold-out step on the right at 3.30 m: there is no room under the floor there: a wheel stands in the way")):
        assert board(got).faults == {k: text}


def test_a_step_under_a_door_where_there_is_room():
    b = board([["door", {"wall": "right", "at": .4}], ["door", {"wall": "right", "at": 1.9}], ["door", {"wall": "right", "at": 3.1}], ["window", {"wall": "right", "at": 4.6}], ["door", {"wall": "left", "at": 2.95}],
               ["door", {"wall": "left", "at": .4, "step": "none"}]])
    assert not b.faults, b.faults
    kind = {(i.wall, i.at): i.step[:1] for i in b.items}
    assert kind == {("right", .4): ("deep",), ("right", 1.9): ("slim",), ("right", 3.1): (), ("right", 4.6): (), ("left", 2.95): (), ("left", .4): ()}


def test_a_leaf_opens_as_far_as_there_is_room():
    b = board([["door", {"wall": "right", "at": .4}], ["window", {"wall": "right", "at": 1.6}], ["door", {"wall": "left", "at": .4}]])
    assert [i.swing for i in b.items] == [P.NEAR, P.NEAR, P.FAR]
    c = board([["door", {"wall": "right", "at": 1.6, "hinge": "rear"}], ["window", {"wall": "right", "at": .3}]])
    assert c.items[0].swing == P.FAR


def test_spread_mirror_and_the_whole_side():
    b = board([["door", {"wall": "right", "at": .4}], ["window", {"wall": "right", "at": 1.7}], ["hatch", {"wall": "right", "at": 4.0}]])
    s = P.Board(b.walls, b.spread("right"))
    r = [i.room() for i in s.items]
    gaps = [r[0][0] - .16, r[1][0] - r[0][1], r[2][0] - r[1][1], 5.84 - r[2][1]]
    assert max(gaps) - min(gaps) < .11 and not s.faults
    m = P.Board(b.walls, b.mirror(1))
    assert (m.items[3].wall, m.items[3].at, m.items[3].wide) == ("left", 1.7, .9)
    w = P.Board(m.walls, m.mirror_wall("right"))
    assert sorted((i.sort, i.at) for i in w.on("left")) == sorted((i.sort, i.at) for i in w.on("right")) and len(w.items) == 6
    with pytest.raises(ValueError, match="Only what stands on the left or the right has another side"):
        P.Board(b.walls, [["hatch", {"wall": "roof"}]]).mirror(0)
    assert board([["door", {"wall": "right", "at": .4}]]).spread("left") == [["door", {"wall": "right", "at": .4}]]


def test_free_stretches():
    b = board([["door", {"wall": "right", "at": 1.0}]])
    assert b.free("right") == [(.16, .89), (2.025, 5.84)]
    assert b.free("right", sort="door")[0][0] == pytest.approx(2.135)
    low = P.Board(b.walls, [["vent", {"wall": "right", "at": 2.0, "up": .1}]])
    assert low.free("right", up=1.0, high=.5) == [(.16, 5.84)] and len(low.free("right")) == 2
    assert b.pluses("right") and b.can("right") and "lamp" not in b.can("roof")


# --------------------------------------------------------------------------------------------- the mouse
def test_hit_and_drag():
    b = board([["door", {"wall": "right", "at": 1.0}], ["window", {"wall": "right", "at": 3.0}]])
    assert b.hit("right", 1.4, 1.0) == (0, "move") and b.hit("right", 1.94, 1.0) == (0, "rear") and b.hit("right", 1.4, 1.98) == (0, "top")
    assert b.hit("right", 2.5, 1.0) is None and b.hit("left", 1.4, 1.0) is None
    d = b.drag(0, "move", 1.4, 1.0)
    at = [P.Board(b.walls, d.to(1.4 + dx, 1.0)).items[0].at for dx in (.01, .06, .31, 1.2, 3.4, -9)]
    assert at[:3] == [1.0, 1.05, 1.3] and at[3] < 1.95 and at[4] > 3.9 and at[5] == pytest.approx(.3)        # it jumps over the window
    d = b.drag(0, "rear", 1.95, 1.0)
    assert P.Board(b.walls, d.to(2.12, 1.0)).items[0].wide == pytest.approx(1.10)
    assert P.Board(b.walls, d.to(9, 1.0)).items[0].wide == pytest.approx(1.30)                       # as wide as doors are
    d = b.drag(1, "bottom", 3.4, 1.15)
    it = P.Board(b.walls, d.to(3.4, 1.0)).items[1]
    assert (it.up, it.top) == (1.0, pytest.approx(1.65))
    assert len(b.outline(0)) == 4 and b.marks(0) and b.items[0].at == 1.0


def test_dragging_always_gives_one_that_can_be():
    r = random.Random(4)
    b = board([["door", {"wall": "right", "at": 1.0}], ["window", {"wall": "right", "at": 3.0}], ["sliding", {"wall": "left", "at": 1.0}], ["hatch", {"wall": "right", "at": 4.6}]])
    for k in range(4):
        for part in ("move", "front", "rear", "top", "bottom"):
            i = b.item(k)
            d = b.drag(k, part, i.at + i.wide / 2, i.up + i.high / 2)
            for _ in range(25):
                assert not P.Board(b.walls, d.to(r.uniform(-1, 8), r.uniform(-1, 4))).faults


# --------------------------------------------------------------------------------------------- random walls
def test_random_walls():
    """Nothing in one another or outside the wall; every refusal a sentence. (5,000 of them: ``tests/test_body_places_break.py``.)"""
    r = random.Random(1)
    for _ in range(300):
        b = board()
        for _k in range(r.randint(2, 9)):
            s = r.choice(P.SORTS)
            try:
                got = b.add(s.id, r.choice(["", *s.walls]), r.choice([None, r.uniform(0, 7)]), r.choice([None, None, r.uniform(0, 2)]), **({"wide": round(r.uniform(*s.wide[:2]), 2)} if r.random() < .4 else {}))
            except ValueError as e:
                assert re.match(r"[A-Z].{12,}[^.]$", str(e)), str(e)
                continue
            b = P.Board(b.walls, got)
            assert not b.faults, (b.faults, got)
        for i in b.items:
            a, e, lo, hi = i.room()
            A, E, Z0, Z1 = b.walls[i.wall].span
            if i.sort != "step":
                assert a >= A - .003 and e <= E + .003 and lo >= Z0 - .003 and hi <= Z1 + .07, i
                for q in b.items:
                    if q.number > i.number and q.wall == i.wall and q.sort != "step":
                        c, f, z0, z1 = q.room()
                        assert not (a < f - .004 and c < e - .004 and lo < z1 - .004 and z0 < hi - .004), (i, q)


# --------------------------------------------------------------------------------------------- on a truck
def test_the_example_in_the_note():
    text = open(os.path.join(HERE, "..", "tasks", "0893", "PLACES-API.md"), encoding="utf-8").read()
    one, two = re.findall(r"```python\n(.*?)```", text, re.S)[:2]
    ns: dict = {}
    exec(one, ns)                                                    # noqa: S102
    assert V.board(ns["sp"]).listed() == [["door", {"wall": "right", "at": .4}], ["window", {"wall": "right", "at": 3.0, "up": 1.2}], ["door", {"wall": "left", "at": .4}]]
    exec(two, ns)                                                    # noqa: S102
    assert V.board(ns["sp"]).items[0].at == pytest.approx(1.7)
    for s in P.SORTS:
        assert f"| `{s.id}` | {s.label} |" in text, s.id


def test_trucks_saved_before_look_the_same():
    was = json.load(open(os.path.join(HERE, "data", "truck_bodies_quick.json"), encoding="utf-8"))
    now = truck_body_prints.prints()
    assert set(was) == set(now)
    for k, (n, t, x, y, z) in was.items():
        m, u, *more = now[k]
        assert (n, t) == (m, u) and np.allclose((x, y, z), more, rtol=1e-5, atol=.11), (k, was[k], now[k])


def test_a_saved_text_without_the_new_choices_is_read():
    sp = truck(body_side_door="both")
    old = {k: v for k, v in sp.items() if k not in ("body_places", "body_frame", "body_skin", "body_rails", "body_rings", "body_kick", "body_lights", "body_partition", "body_partition_at", "body_deck", "body_deck_up", "body_posts")}
    got = V.read(V.write(old)) if isinstance(V.write(old), str) else V.read(old)
    assert not V.problems(got) and body_piece(got).v.places is None
    assert len(F.make(got).parts) == len(F.make(sp).parts)
    assert [i.wall for i in V.board(got).items] == ["right", "left"]


def test_the_short_choice_and_the_list():
    sp = truck(body_side_door="right")
    more = V.change(sp, body_places=V.board(sp).add("window", "left"))
    assert [i.sort for i in V.board(more).items] == ["door", "window"] and V.board(more).items[0].at == .38
    assert "body_side_door" not in [f.id for f in V.fields(more)]
    got, said = V.change_said(more, body_side_door="left")            # the short one again
    assert got.get("body_places") is None and [i.wall for i in V.board(got).items] == ["left"], said


def test_what_gives_way_and_what_is_refused():
    sp = truck(body_length=6.2, body_places=[["door", {"wall": "right", "at": 4.8}], ["window", {"wall": "left", "at": 1.0}]])
    got, said = V.change_said(sp, body_length=5.0)
    assert V.board(got).items[0].at < 3.9 and V.board(got).items[1].at == 1.0
    assert any(t.startswith("Hinged door at 4.80 m moved to ") for t in said), said
    with pytest.raises(ValueError, match="needs the room of"):
        V.change(sp, body_places=[["door", {"wall": "right", "at": 1.0}], ["door", {"wall": "right", "at": 1.2}]])
    with pytest.raises(ValueError, match="The rear is one large door"):
        V.change(sp, body_places=[["door", {"wall": "rear"}]])
    rear = V.change(sp, body_rear="wall", body_places=[["window", {"wall": "rear", "at": .5}], ["door", {"wall": "right", "at": 1.0}]])
    got, said = V.change_said(rear, rear=["lamps", ["tail_lift", {"kind": "doors"}]])          # its platform stands against the rear
    assert [i.sort for i in V.board(got).items] == ["door"] or V.board(got).items[0].up > 1.5, said
    assert said


def test_the_cooling_unit_and_the_cab_are_kept_free():
    sp = truck("reefer", body_unit="front")
    assert V.board(sp).why_not("window", "front")
    under = V.change(sp, body_unit="under")
    it = P.Board(V.board(under).walls, V.board(under).add("window", "front")).items[0]
    lay = F.FRAME.layout(under)
    assert it.up + .21 + lay.frame_z > lay.top
    over = truck("furniture", body_over="yes")
    assert V.board(over).why_not("vent", "front") == "The body goes on over the cab there"


def test_things_travel_to_another_body():
    sp = truck(body_places=[["sliding", {"wall": "left", "at": 1.0}]])
    got = V.change(sp, body="reefer")
    assert [(i.sort, i.wall, i.at) for i in V.board(got).items] == [("sliding", "left", 1.0)]
    gone, said = V.change_said(got, body="flat")
    assert V.board(gone) is None and any("sliding door" in t for t in said), said


def test_a_partition_does_not_stand_in_a_door():
    sp = truck(body_places=[["door", {"wall": "right", "at": 2.2}]], body_partition="wall")
    at = V.value(sp, "body_partition_at")
    assert not 2.17 < at < 3.18
    with pytest.raises(ValueError, match="stands in an opening: hinged door on the right at 2.20 m"):
        V.change(sp, body_partition_at=2.5, body_places=sp["body_places"])
    assert V.value(truck(body_deck="full"), "body_deck_up") == pytest.approx(1.2)


# --------------------------------------------------------------------------------------------- the shapes
MANY = [["door", {"wall": "right", "at": .4}], ["sliding", {"wall": "right", "at": 1.7, "open": 100}], ["window", {"wall": "right", "at": 4.7, "open": 50}], ["hatch", {"wall": "right", "at": 4.8, "up": .1}],
        ["flap", {"wall": "left", "at": 1.8, "open": 100}], ["shutter", {"wall": "left", "at": .4, "wide": 1.0, "open": 50}], ["double", {"wall": "left", "at": 4.5, "wide": 1.2}], ["awning", {"wall": "left", "at": 1.0, "open": 100}],
        ["hatch", {"wall": "roof", "at": 1.0, "open": 100}], ["window", {"wall": "roof", "at": 2.5}], ["vent", {"wall": "roof", "at": 4.5}], ["ladder", {"wall": "rear", "at": 2.0}], ["door", {"wall": "rear", "at": .4, "hinge": "front"}],
        ["lamp", {"wall": "rear", "at": 1.55}], ["window", {"wall": "front", "at": .8}]]


@pytest.mark.parametrize("look", ("smooth", "posts", "ribbed"))
def test_a_body_full_of_things_within_its_limits(look):
    got = [e for e in MANY if e[0] != "awning"]
    sp = truck(body_length=6.2, body_height=2.8, body_look=look, body_rear="wall", body_places=got, body_partition="door", body_deck="half", body_rails="two", body_rings=12, body_lights="strip", body_kick=.4)
    assert not V.problems(sp)
    for level, most in zip(("close", "near", "light"), F.BUDGET["body"]):
        m = modular.model_of(body_piece(sp), level, False, F.BUDGET)
        assert sum(len(p.T) for p in m.parts) <= most, level
        assert all(np.isfinite(p.V).all() and np.isfinite(p.N).all() for p in m.parts)
    names = {p.name for p in modular.model_of(body_piece(sp), "near", False, F.BUDGET).parts}
    assert {"SLIDING LEAF", "SHUTTER", "SIDE FLAP", "WINDOW", "ROOF VENT", "LADDER RUNG", "WORK LAMP", "PARTITION DOOR", "SECOND FLOOR", "LASHING RAIL", "KICK PLATE", "INSIDE LAMP"} <= names


def faces_out(sp, k, which):
    """The leaf of thing ``k``: its lowest and highest point, shut and open."""
    out = []
    for share in (0, 100):
        got = [[i, dict(own)] for i, own in sp["body_places"]]
        got[k][1]["open"] = share
        m = modular.model_of(body_piece(V.change(sp, body_places=got)), "near", False, F.BUDGET)
        W = np.concatenate([p.V for p in m.parts if p.node.startswith(which)])
        out.append((W.min(0), W.max(0)))
    return out


@pytest.mark.parametrize("sort, own, axis, sign", (
    ("door", {"wall": "right", "at": 1.0}, 1, -1), ("door", {"wall": "left", "at": 1.0, "hinge": "front"}, 1, 1), ("double", {"wall": "left", "at": 1.0}, 1, 1),
    ("flap", {"wall": "right", "at": 1.0}, 1, -1), ("flap", {"wall": "left", "at": 1.0, "hinge": "bottom"}, 1, 1), ("hatch", {"wall": "roof", "at": 1.0}, 2, 1), ("hatch", {"wall": "roof", "at": 1.0, "hinge": "front"}, 2, 1),
    ("window", {"wall": "front", "at": .8}, 0, 1), ("hatch", {"wall": "rear", "at": .8}, 0, -1), ("door", {"wall": "rear", "at": .8}, 0, -1), ("door", {"wall": "rear", "at": .8, "hinge": "front"}, 0, -1)))
def test_what_opens_opens_outwards(sort, own, axis, sign):
    sp = truck(body_length=6.2, body_height=2.9, body_rear="wall", body_places=[[sort, own]])
    (a0, a1), (b0, b1) = faces_out(sp, 0, "place1")
    out = (b1 - a1)[axis] if sign > 0 else (a0 - b0)[axis]
    inwards = (a0 - b0)[axis] if sign > 0 else (b1 - a1)[axis]
    assert out > .15 and inwards < .05, (out, inwards)


def test_a_side_door_of_a_quick_choice_opens_outwards_too():
    """(It turned inwards through the wall until 0893a.)"""
    m = modular.model_of(body_piece(truck(body_side_door="both", body_open="side")), "near", False, F.BUDGET)
    for node, s in (("side_door_l", 1), ("side_door_r", -1)):
        y = np.concatenate([p.V[:, 1] * s for p in m.parts if p.node == node])
        assert y.min() > 1.2


def test_a_sliding_door_uncovers_its_opening_and_stays_beside_the_wall():
    sp = truck(body_length=6.2, body_places=[["sliding", {"wall": "right", "at": 1.0}]])
    (a0, a1), (b0, b1) = faces_out(sp, 0, "place1")
    assert (a1 - b1)[0] == pytest.approx(1.2, abs=.01) and abs(a0[1] - b0[1]) < 1e-3
    at = V.board(sp).items[0]
    assert b1[0] < -(at.end - .04) and b0[0] > -at.room()[1] - .04


def test_the_wall_is_open_where_something_stands():
    sp = truck(body_length=6.2, body_places=[["door", {"wall": "right", "at": 1.0, "open": 100}], ["window", {"wall": "right", "at": 3.4}]], body_look="ribbed")
    from mathutils.bvhtree import BVHTree
    m = modular.model_of(body_piece(sp), "near", False, F.BUDGET)
    still = [p for p in m.parts if p.name.startswith("BOX") or "RIB" in p.name]
    for x, z, free in ((1.5, 1.2, True), (3.9, 1.6, True), (3.0, 1.2, False), (3.9, .7, False)):
        hit = any(BVHTree.FromPolygons(p.V.tolist(), p.T.tolist()).ray_cast((-x, -3, z), (0, 1, 0), 2.5)[0] is not None for p in still if p.node == "body")
        assert hit != free, (x, z)


def test_the_sticker_goes_beside_the_things():
    sp = truck(body_length=6.2, body_places=[["window", {"wall": "right", "at": .5}], ["door", {"wall": "right", "at": 1.7}]])
    m = modular.model_of(body_piece(sp), "near", False, F.BUDGET)
    right = next(q for q in m.logo if q[0] < 0)
    assert -right[1] - right[3] / 2 > 2.7 and -right[1] + right[3] / 2 < 6.2
    full = truck(body_length=6.2, body_places=[["flap", {"wall": "right", "at": .5, "wide": 5.0}]])
    assert [q[0] for q in modular.model_of(body_piece(full), "near", False, F.BUDGET).logo] == [1]


def test_equal_things_are_one_shape():
    a, b = truck(body_places=[["door", {"wall": "right"}]]), truck(body_places=[["door", {"wall": "right", "at": V.board(truck(body_places=[["door", {"wall": "right"}]])).items[0].at}]])
    assert body_piece(a).key == body_piece(b).key


def test_a_number_gives_the_same_truck_and_no_things():
    for n in range(12):
        sp = V.random_spec(n, {"design": "truck_town"})
        assert sp.get("body_places") is None and sp == V.random_spec(n, {"design": "truck_town"})


@pytest.mark.parametrize("body, sorts", (("box", ("hatch",)), ("furniture", ("hatch", "window")), ("reefer", ("door", "vent", "hatch"))))
def test_sixteen_things_keep_within_the_limit(body, sorts):
    sp = truck(body, body_length=7.2, body_places=[], **({"body_rear": "wall"}))
    for k in range(60):
        b = V.board(sp)
        w = ("left", "right", "roof", "rear")[k % 4]
        s = sorts[k // 4 % len(sorts)]
        if len(b.items) < 16 and s in b.can(w):
            sp = V.change(sp, body_places=b.add(s, w, open=100 if s != "vent" else None) if s != "vent" else b.add(s, w))
    assert len(V.board(sp).items) >= 12
    assert len(V.board(sp).items) < 16 or V.board(sp).can("right") == [] and "At most 16" in V.board(sp).why_not("vent")
    for level, most in zip(("close", "near", "light"), F.BUDGET["body"]):
        assert sum(len(p.T) for p in modular.model_of(body_piece(sp), level, False, F.BUDGET).parts) <= most, level


def test_a_wheelbase_never_takes_the_things_without_a_word():
    sp = truck(body_length=6.2, body_places=[["door", {"wall": "right", "at": 1.0}]])
    for w in (2.6, 3.0, 5.5, 6.5):
        try:
            got, said = V.change_said(sp, wheelbase=w)
        except ValueError:
            continue
        assert V.board(got) is not None and V.board(got).items or any("hinged door" in t.lower() for t in said), (w, said)


def test_the_tape_makes_way():
    """Its corner goes on the side where something stands; on a closed rear wall it is cut. Without a thing it is as before."""
    def tapes(*things, **own):
        m = modular.model_of(body_piece(truck(body_length=6.2, body_places=[list(t) for t in things], **own)), "near", False, F.BUDGET)
        return {k: [q for q in m.lamps if q.kind == "tape_" + k] for k in ("white", "red")}
    plain, high = tapes(), tapes(("lamp", {"wall": "right", "at": .20, "up": 2.0}))
    side = {s: [sum(q.at[1] * k > 0 for q in t["white"]) for k in (1, -1)] for s, t in (("plain", plain), ("lamp", high))}
    assert side == {"plain": [5, 5], "lamp": [5, 3]}
    with pytest.raises(ValueError, match="over the left end of the wall"):
        tapes(("door", {"wall": "rear", "at": .15}), body_rear="wall")
    wall, door = tapes(body_rear="wall"), tapes(("door", {"wall": "rear", "at": .25}), body_rear="wall")
    assert len(plain["red"]) == len(wall["red"]) == 6
    long = [sum(max(q.w, q.h) for q in t["red"]) for t in (wall, door)]
    assert long[1] < long[0] - .7 and len({q.name for q in door["red"]}) == len(door["red"])


def test_the_vehicle_window_sets_them():
    """Through the page of ``page.py``: every sort can be added, changed and taken out again; what another click says does not undo it."""
    from fresing_render.core.vehicles import page as PG
    p = PG.Page(truck(body_length=7.2))
    for s in ("door", "window", "sliding", "lamp", "ladder", "vent", "awning", "hatch", "step"):
        assert p.add("body_places", s) and not p.said, (s, p.said)
    assert p.choose("body_places.0.open", 60) and p.choose("body_places.0.step", "none") and p.choose("body_places.1.hinge", "fixed")
    got = PG.entries(p.sp, "body_places")
    assert (got[0][1]["open"], got[0][1]["step"], got[1][1]["hinge"]) == (60, "none", "fixed")
    assert p.take("body_places", 6) and [i for i, _o, _x in PG.entries(p.sp, "body_places")] == ["door", "window", "sliding", "lamp", "ladder", "vent", "hatch", "step"]
    assert PG.entries(p.sp, "body_places")[0] == got[0]
    was = p.sp
    assert not p.choose("body_places.0.at", 14.0) and p.said and p.sp == was
    for i, own, o in PG.entries(p.sp, "body_places"):
        assert set(own) <= {f.id for f in o.fields}, i


@pytest.mark.parametrize("level", ("close", "near", "light"))
def test_no_part_is_empty_however_far_it_stands_open(level):
    """(An awning's cloth was gone far off: too thin for the light shape.)"""
    for s in P.SORTS:
        for share in ((0, 5, 60, 100) if s.opens else (0,)):
            sp = truck(body_length=7.2, body_rear="wall", body_places=[[s.id, {"wall": s.walls[0], **({"open": share} if s.opens else {})}]])
            for p in modular.model_of(body_piece(sp), level, False, F.BUDGET).parts:
                assert len(p.V) and len(p.T), (s.id, share, p.name)
