"""Task 0893a, written by a tester who did not write the code, from the brief and tasks/0893/PLACES-API.md: doors, windows and hatches set freely in
a truck's closed bodies. What stands where is judged here by its own arithmetic (``judge``) and from the finished mesh, never by the board itself.
The tests named ``test_fault_…`` showed a fault when they were written (25 Dec 2026); the others held."""
import collections
import copy
import json
import math
import random
import re
import time

import pytest

pytest.importorskip("bpy")
import numpy as np  # noqa: E402

from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import bake, body_places as P, kit, modular, spec, truck_frame as F  # noqa: E402

NAN, INF = float("nan"), float("inf")
CODE = re.compile(r"Traceback|None|nan\b|\binf\b|NaN|float|integer|KeyError|IndexError|TypeError|object|<|\{|\}|\[|\]|_|\"")


def sentence(e) -> bool:
    """One readable sentence: no Python, no technical names."""
    s = str(e)
    return 8 < len(s) < 240 and "\n" not in s and not CODE.search(s)


# ------------------------------------------------------------------------------------------------ my own arithmetic
def way(i):
    """Where a sliding leaf runs."""
    return None if i.sort != "sliding" else (i.at - i.wide, i.at) if i.hinge == "front" else (i.at + i.wide, i.at + 2 * i.wide)


def rects(i):
    r = [(i.at, i.at + i.wide, i.up, i.up + i.high)]
    return r + ([(*way(i), i.up, i.up + i.high)] if way(i) else [])


def hit(p, q, t=1.5e-3):
    return p[0] < q[1] - t and q[0] < p[1] - t and p[2] < q[3] - t and q[2] < p[3] - t


def judge(b) -> list:
    """What is wrong on a board: outside the wall, in another, in a place that is kept."""
    out = []
    for w in b.walls.values():
        its = [i for i in b.items if i.wall == w.id]
        steps, rest = [i for i in its if i.sort == "step"], [i for i in its if i.sort != "step"]
        for n, i in enumerate(rest):
            for r in rects(i):
                if r[0] < -2e-3 or r[1] > w.long + 2e-3 or r[2] < -2e-3 or r[3] > w.high + (.065 if i.sort == "awning" else .035 if w.id == "roof" else 2e-3):               # (on the roof 3 cm are free up to its edge)
                    out.append(("outside the wall", i, w.long, w.high))
                out += [("where it is kept free", i, k) for k in w.kept if hit(r, (k.a, k.e, k.lo, k.hi))]
                out += [("in one another", i, j) for j in rest[n + 1:] if any(hit(r, q) for q in rects(j))]
        for n, i in enumerate(steps):
            if i.at < -2e-3 or i.at + i.wide > w.long + 2e-3:
                out.append(("step outside", i))
            out += [("steps in one another", i, j) for j in steps[n + 1:] if hit((i.at, i.at + i.wide, 0, 1), (j.at, j.at + j.wide, 0, 1))]
    return out


SETS = [s.id for s in P.SORTS]


def walls(r) -> dict:
    out = {}
    for w in ("left", "right", "rear", "front", "roof"):
        long, high = (round(r.uniform(2.5, 9.6), 2), round(r.uniform(1.6, 2.9), 2)) if w in ("left", "right") else (2.48, round(r.uniform(1.6, 2.9), 2)) if w != "roof" else (round(r.uniform(2.5, 9.6), 2), 2.19)
        kept = tuple(P.Keep(a, a + round(r.uniform(.2, 1.6), 2), lo, lo + round(r.uniform(.2, 1.4), 2), "something stands there")
                     for a, lo in ((round(r.uniform(0, long), 2), round(r.uniform(-.2, high), 2)) for _ in range(r.choice((0, 0, 1, 2)))))
        out[w] = P.Wall(w, long, high, kept)
    return out


def an_edit(r, b):
    """One edit a page can do, as a function."""
    w, sort = r.choice(list(b.walls)), r.choice(SETS)
    at, up, its = r.uniform(-1, 11), r.choice((None, r.uniform(-.5, 3))), b.items
    if not its or r.random() < .45:
        return "add", lambda: b.add(sort, w, **r.choice(({}, {"at": at}, {"at": at, "up": up})))
    i = r.choice(its)
    part = r.choice(("move", "front", "rear", "top", "bottom"))
    return r.choice((("move", lambda: b.move(i.number, at, up, r.choice(("", w)))), ("resize", lambda: b.resize(i.number, wide=round(r.uniform(.1, 3), 2))),
                     ("resize", lambda: b.resize(i.number, high=round(r.uniform(.1, 3), 2))), ("mirror", lambda: b.mirror(i.number)),
                     ("mirror_wall", lambda: b.mirror_wall(r.choice(("left", "right")))), ("spread", lambda: b.spread(i.wall)), ("take_out", lambda: b.take_out(i.number)),
                     ("drag", lambda: b.drag(i.number, part, i.at, i.up).to(at, r.uniform(-.5, 3)))))


# ------------------------------------------------------------------------------------------------ 1. random walls
def test_5000_random_walls_never_two_in_one_place():
    refused, made = collections.Counter(), 0
    for seed in range(5000):
        r = random.Random(seed)
        W, got = walls(r), []
        for _ in range(7):
            before = copy.deepcopy(got)
            b = P.Board(W, got)
            what, do = an_edit(r, b)
            try:
                new = do()
            except ValueError as e:
                assert sentence(e), (seed, what, str(e))
                refused[what] += 1
                assert got == before
                continue
            assert got == before, ("the list was changed in place", seed, what)
            if len(new) > 16:
                break
            now = P.Board(W, new)
            wrong = judge(now)
            assert not wrong, (seed, what, new, wrong[0])
            assert len(now.items) + len(now.faults) == len(new)
            n = len(now.items) - len(b.items)
            assert what in ("mirror_wall", "mirror") or n == {"add": 1, "take_out": -1}.get(what, 0), (seed, what)
            again = P.Board(W, json.loads(json.dumps(new)))
            assert [i.data() for i in again.items] == [i.data() for i in now.items]
            got, made = new, made + 1
    assert made > 15000 and sum(refused.values()) > 1000, (made, refused)


def test_fault_a_list_the_board_gives_is_taken_by_the_board():
    """A kept place that ends on a tenth of a millimetre: ``up`` is rounded the other way, and the thing just added is refused."""
    b = P.Board({"right": P.Wall("right", 6.0, 2.2, (P.Keep(0, 6, 1.2346, 3, "the unit hangs there"),))}, [])
    new = b.add("flap", "right")
    assert not P.Board(b.walls, new).faults, new


def trucks(r, body="", **more):
    """A truck with a closed body, random things in it."""
    sp = V.change(V.new("truck", design="truck_town"), body=body or r.choice(("box", "reefer", "furniture")), body_places=[])
    n = more.pop("n", r.randint(1, 8))
    for ch in ({"body_length": round(r.uniform(4.4, 7.5) / .05) * .05}, {"body_rear": r.choice(("wall", "wall", "double", "roller"))}, more):
        try:
            sp = V.change(sp, **ch)
        except ValueError:
            pass
    for _ in range(3 * n):
        if len(sp["body_places"]) >= n:
            break
        b = V.board(sp)
        w = r.choice([w for w in b.walls if not b.walls[w].closed])
        s = r.choice([s for s in P.SORTS if w in s.walls])
        own = {**({"hinge": r.choice(s.hinge)[0]} if s.hinge else {}), **({"open": r.choice((0, 30, 100))} if s.opens else {})}
        try:
            sp = V.change(sp, body_places=b.add(s.id, w, at=r.uniform(0, 8), **own))
        except ValueError:
            pass
    return sp


def test_real_trucks_take_every_list_unchanged():
    n = 0
    for seed in range(120):
        r = random.Random(seed)
        sp = trucks(r)
        for _ in range(8):
            b = V.board(sp)
            what, do = an_edit(r, b)
            try:
                new = do()
            except ValueError as e:
                assert sentence(e), str(e)
                continue
            if len(new) > 16 or any(e[1].get("wall") == "roof" for e in new if not isinstance(e, str)):          # (the roof: its own test below)
                continue
            keep = {k: v for k, v in sp.items()}
            q, said = V.change_said(sp, body_places=new)
            assert q["body_places"] == new and not V.problems(q), (seed, what, new, said)
            assert sp == keep
            t = V.read(V.write(q))
            assert [i.data() for i in V.board(t).items] == [i.data() for i in V.board(q).items] and not judge(V.board(t))
            assert {k: v for k, v in q.items() if k not in ("body_places", "made")} == {k: v for k, v in sp.items() if k not in ("body_places", "made")} or said, (seed, what)
            sp, n = q, n + 1
    assert n > 150


def test_not_more_than_16():
    sp = V.change(town(), body_places=[["vent", {"wall": "roof", "at": .6 + .5 * k, "up": u}] for k in range(8) for u in (.3, 1.0)])
    with pytest.raises(ValueError):
        V.change(sp, body_places=[*sp["body_places"], ["vent", {"wall": "right", "at": 3.0}]])
    assert "16" in V.why_not(sp, "body_places", "vent")


def test_fault_at_16_the_board_says_so():
    """With 16 there the page still offers every sort and shows "+"; ``add`` gives a list of 17, which is then refused as "'17 things' is not known"."""
    sp = V.change(town(), body_places=[["vent", {"wall": "roof", "at": .6 + .5 * k, "up": u}] for k in range(8) for u in (.3, 1.0)])
    b = V.board(sp)
    assert len(b.items) == 16
    try:
        n = len(b.add("window", "right"))
    except ValueError as e:
        assert sentence(e) and "16" in str(e)
    else:
        assert n <= 16


def town(**more):
    return V.change(V.new("truck", design="truck_town"), **{"body": "box", "body_length": 6.2, **more})


@pytest.mark.parametrize("own", [{"wide": -1}, {"wide": .1}, {"high": .2}, {"open": 500}, {"hinge": "x"}], ids=str)
def test_fault_an_impossible_size_is_said_as_such(own):
    """The list is refused with "Doors and windows: 'door' is not known" – the door is known, its size is what is wrong."""
    sp = town()
    try:
        V.change(sp, body_places=V.board(sp).add("door", "right", **own))
    except ValueError as e:
        assert "is not known" not in str(e), str(e)


@pytest.mark.parametrize("do", [lambda b: b.add("window", "right", at=NAN), lambda b: b.add("window", "right", at=INF), lambda b: b.move(0, NAN), lambda b: b.resize(0, at=NAN),
                                lambda b: b.drag(0, "move", 1, 1).to(INF, 1), lambda b: b.drag(0, "move", 1, 1).to(NAN, NAN)], ids=["add nan", "add inf", "move nan", "resize nan", "drag inf", "drag nan"])
def test_fault_a_place_that_is_no_number(do):
    sp = V.change(town(), body_places=[["door", {"wall": "right", "at": 1.0}]])
    try:
        do(V.board(sp))
    except ValueError as e:
        assert sentence(e), str(e)


# ------------------------------------------------------------------------------------------------ 2. older texts
# per part of the body: triangles, its box (near, split); per door: hinge, axis, how far – written with the code before this task (662a6eb3)
OLD = [
    ({'body': 'box'}, {'body': (2236, -6.285, -1.3, -0.028, 0.015, 1.3, 2.598), 'rear_door_l': (620, -6.259, -0.009, 0.158, -6.148, 1.287, 2.456), 'rear_door_r': (608, -6.259, -1.287, 0.158, -6.148, -0.005, 2.456)},
     {'rear_door_l': (-6.245, 1.287, 0.0, 'z', 267.0), 'rear_door_r': (-6.245, -1.287, 0.0, 'z', 267.0)}),
    ({'body': 'box', 'body_side_door': 'right', 'body_open': 'side'}, {'body': (2804, -6.285, -1.515, -0.52, 0.015, 1.3, 2.598), 'side_door_r': (292, -2.262, -1.526, 0.218, -1.306, -1.272, 2.192), 'rear_door_l': (620, -6.259, -0.009, 0.158, -6.148, 1.287, 2.456), 'rear_door_r': (608, -6.259, -1.287, 0.158, -6.148, -0.005, 2.456)},
     {'side_door_r': (-1.336, -1.277, 0.0, 'z', 168.0), 'rear_door_l': (-6.245, 1.287, 0.0, 'z', 267.0), 'rear_door_r': (-6.245, -1.287, 0.0, 'z', 267.0)}),
    ({'body': 'box', 'body_side_door': 'both', 'body_open': 'all', 'body_length': 5.6}, {'body': (3348, -5.685, -1.515, -0.52, 0.015, 1.515, 2.598), 'side_door_l': (292, -2.262, 1.272, 0.218, -1.306, 1.526, 2.192), 'side_door_r': (292, -2.262, -1.526, 0.218, -1.306, -1.272, 2.192), 'rear_door_l': (620, -5.647, 1.277, 0.158, -4.352, 1.45, 2.456), 'rear_door_r': (608, -5.647, -1.45, 0.158, -4.367, -1.277, 2.456)},
     {'side_door_l': (-1.336, 1.277, 0.0, 'z', 168.0), 'side_door_r': (-1.336, -1.277, 0.0, 'z', 168.0), 'rear_door_l': (-5.645, 1.287, 0.0, 'z', 267.0), 'rear_door_r': (-5.645, -1.287, 0.0, 'z', 267.0)}),
    ({'body': 'box', 'body_side_door': 'left', 'body_rear': 'roller', 'body_look': 'posts'}, {'body': (3088, -6.285, -1.289, -0.52, 0.015, 1.319, 2.598), 'side_door_l': (292, -1.365, 1.213, 0.218, -0.388, 1.276, 2.192)},
     {'side_door_l': (-1.336, 1.277, 0.0, 'z', 168.0)}),
    ({'body': 'reefer', 'body_side_door': 'both', 'body_open': 'all'}, {'body': (5044, -7.285, -1.54, -0.52, 0.624, 1.54, 2.748), 'side_door_l': (292, -4.906, 1.297, 0.218, -3.95, 1.551, 2.192), 'side_door_r': (292, -4.906, -1.551, 0.218, -3.95, -1.297, 2.192), 'rear_door_l': (652, -7.247, 1.302, 0.158, -5.927, 1.522, 2.596), 'rear_door_r': (640, -7.247, -1.522, 0.158, -5.942, -1.302, 2.596)},
     {'side_door_l': (-3.98, 1.302, 0.0, 'z', 168.0), 'side_door_r': (-3.98, -1.302, 0.0, 'z', 168.0), 'rear_door_l': (-7.245, 1.312, 0.0, 'z', 267.0), 'rear_door_r': (-7.245, -1.312, 0.0, 'z', 267.0)}),
    ({'body': 'reefer', 'body_side_door': 'left', 'body_length': 5.6}, {'body': (4104, -5.685, -1.325, -0.52, 0.624, 1.344, 2.748), 'side_door_l': (292, -3.337, 1.238, 0.218, -2.36, 1.301, 2.192), 'rear_door_l': (652, -5.659, -0.009, 0.158, -5.502, 1.312, 2.596), 'rear_door_r': (640, -5.659, -1.312, 0.158, -5.502, -0.005, 2.596)},
     {'side_door_l': (-3.308, 1.302, 0.0, 'z', 168.0), 'rear_door_l': (-5.645, 1.312, 0.0, 'z', 267.0), 'rear_door_r': (-5.645, -1.312, 0.0, 'z', 267.0)}),
    ({'body': 'furniture', 'body_side_doors': 'one', 'body_open': 'side'}, {'body': (3144, -7.285, -1.515, -0.52, 0.015, 1.3, 2.898), 'side_door1_r': (292, -2.827, -1.567, 0.218, -1.676, -1.272, 2.422), 'rear_door_l': (652, -7.259, -0.009, 0.158, -7.148, 1.287, 2.756), 'rear_door_r': (640, -7.259, -1.287, 0.158, -7.148, -0.005, 2.756)},
     {'side_door1_r': (-1.706, -1.277, 0.0, 'z', 168.0), 'rear_door_l': (-7.245, 1.287, 0.0, 'z', 267.0), 'rear_door_r': (-7.245, -1.287, 0.0, 'z', 267.0)}),
    ({'body': 'furniture', 'body_side_doors': 'two', 'body_length': 5.6}, {'body': (3448, -5.685, -1.319, -0.52, 0.015, 1.3, 2.898), 'side_door1_r': (292, -1.735, -1.276, 0.218, -0.558, -1.213, 2.422), 'side_door2_r': (292, -4.265, -1.276, 0.218, -3.088, -1.213, 2.422), 'rear_door_l': (652, -5.659, -0.009, 0.158, -5.548, 1.287, 2.756), 'rear_door_r': (640, -5.659, -1.287, 0.158, -5.548, -0.005, 2.756)},
     {'side_door1_r': (-1.706, -1.277, 0.0, 'z', 168.0), 'side_door2_r': (-4.236, -1.277, 0.0, 'z', 168.0), 'rear_door_l': (-5.645, 1.287, 0.0, 'z', 267.0), 'rear_door_r': (-5.645, -1.287, 0.0, 'z', 267.0)}),
    ({'body': 'furniture', 'body_side_doors': 'none', 'body_look': 'band'}, {'body': (2624, -7.285, -1.3, -0.028, 0.015, 1.3, 2.898), 'rear_door_l': (652, -7.259, -0.009, 0.158, -7.148, 1.287, 2.756), 'rear_door_r': (640, -7.259, -1.287, 0.158, -7.148, -0.005, 2.756)},
     {'rear_door_l': (-7.245, 1.287, 0.0, 'z', 267.0), 'rear_door_r': (-7.245, -1.287, 0.0, 'z', 267.0)}),
]


@pytest.mark.parametrize("n", range(9))
def test_older_texts_give_the_same_body(n):
    said, parts, doors = OLD[n]
    sp = V.read(json.dumps({"kind": "truck", "design": "truck_town", **said}))
    assert not V.problems(sp)
    m = modular.model_of(piece(sp), "near", True, F.BUDGET)
    got = {}
    for node in {q.node for q in m.parts}:
        qs = [q for q in m.parts if q.node == node]
        got[node] = (sum(len(q.T) for q in qs), *np.min([q.V.min(0) for q in qs], 0), *np.max([q.V.max(0) for q in qs], 0))
    # (task 0893d drew the bodies in more detail on purpose: the triangles differ, and hinges, locks and frame brackets stand a little further out; places and sizes stay. Its width is counted over the hinges since: the shell, and
    # with it the doors' hinges, stands 2.55 cm further in, and the grab handle is folded)
    assert got.keys() == parts.keys() and all(np.allclose(got[k][1:], parts[k][1:], atol=.040) or k == "body" and np.allclose(got[k][1:], parts[k][1:], atol=[.040, .060, .11, .040, .060, .040]) for k in parts)
    assert m.doors.keys() == doors.keys()
    for k, d in m.doors.items():
        x, y, z = doors[k][:3]
        assert np.allclose(d.pivot, (x, y - np.sign(y) * .0255, z), atol=2e-3) and d.how == doors[k][3] and abs(abs(d.far) - doors[k][4]) < .2


def test_random_vehicles_are_as_before():
    """The number of a random vehicle keeps its choices; none gets things by itself."""
    lot = [V.random_spec(i, {"design": "truck_town", "version": 1}) for i in range(200)]      # version 1 of the uses: before the concrete mixer (0894b)
    c = collections.Counter(s["body"] for s in lot)
    assert (c["box"], c["curtain"], c["container"], c["reefer"], c["furniture"], c["livestock"]) == (30, 56, 21, 32, 12, 8)      # (as main gave them before 0893a landed, 0.2.705)
    assert not any(s.get("body_places") for s in lot)


# ------------------------------------------------------------------------------------------------ 3. broken and strange texts
D1 = {"wall": "right", "at": 1.0}
STRANGE = ["", 0, 1, True, {}, {"a": 1}, "x", "door", ["gun"], [["gun", {}]], [["door", {"wall": "attic"}]], [["door", {"wall": "front"}]], [["door", {**D1, "at": NAN}]], [["door", {**D1, "at": INF}]],
           [["door", {**D1, "at": -5}]], [["door", {**D1, "at": "2"}]], [["door", {**D1, "at": 1e300}]], [["door", {**D1, "at": 10 ** 400}]], [["door", {**D1, "wide": NAN}]], [["door", {**D1, "wide": -1}]],
           [["door", {**D1, "high": 0}]], [["door", {**D1, "open": 500}]], [["door", {**D1, "hinge": "x"}]], [["door", {**D1, "foo": 2}]], [["door", {**D1, "at": None}]], [["door", {"wall": ["right"], "at": 1}]],
           [["door", {**D1, "at": [1]}]], [["door", {**D1, "at": True}]], [["door", D1, 3]], [["door", None]], [[]], [None], [["door", []]], [[["door"], {}]], [{"door": 1}], [["door", {1: 2}]],
           [["window", {"wall": "right", "at": 1 + .01 * i}] for i in range(17)], [["vent", {"wall": "roof", "at": .3 + .2 * i, "up": .1}] for i in range(16)], [["door", D1], ["door", D1]], [["door", {**D1, "step": "yes"}]],
           (("door", (("wall", "right"), ("at", 1.0))),), (["door", D1],), [("door", D1)], ["door"], ["door", "door"], [["door"]], [["gun", D1], ["window", {"wall": "right", "at": 3}]]]


@pytest.mark.parametrize("n", range(len(STRANGE)))
def test_strange_texts_never_crash(n):
    sp = town()
    try:
        V.change(sp, body_places=copy.deepcopy(STRANGE[n]))
    except ValueError as e:
        assert "\n" not in str(e) and "Traceback" not in str(e)
    t = {**sp, "body_places": STRANGE[n]}
    t.pop("body_side_door", None)
    for text in (json.dumps(t) if n != 35 else json.dumps(t, skipkeys=True),):
        q = V.read(text)
        said = V.problems(q)
        assert all(isinstance(s, str) and s for s in said)
        assert not judge(V.board(q))
        V.value(q, "body_places"), F.FRAME.layout(q).clashes, V.write(q), spec.shape_key(q)
        for level in ("near", "light"):
            m = modular.model_of(piece(q), level, False, F.BUDGET)
            assert all(np.isfinite(p.V).all() for p in m.parts)
        r, _ = V.change_said(q, body_length=5.6)                                    # the next click tidies it up
        assert not V.problems(r)


# ------------------------------------------------------------------------------------------------ 4. the shapes
def piece(sp):
    return next(p for p in F.FRAME.layout(sp).pieces() if p.kind == "body")


HALF = {"box": 1.275, "reefer": 1.3, "furniture": 1.275}
HIGH = {"box": 2.5, "reefer": 2.65, "furniture": 2.8}
OF_THINGS = ("SIDE DOOR", "DOOR ", "GRAB", "SLID", "SHUTTER", "SIDE FLAP", "FLAP", "GAS", "WINDOW", "VENT", "WORK LAMP", "LAMP BR", "LADDER", "AWNING", "STEP", "ROOF VENT", "CORNER POST")
SKIN = {"BOX WALL", "BOX LINING", "BOX WALL INNER", "BOX SIDE RIBS", "BOX FRONT", "ROOF SHEET", "ROOF LINING", "ROOF BOW", "REAR WALL"}


def flat(X, wall, L, h, top):
    """Points of the mesh as (along the wall, above the floor, out of the wall)."""
    x, y, z = X.T
    return {"left": (-x, z - .21, y - h), "right": (-x, z - .21, -y - h), "rear": (h - y, z - .21, -x - L), "front": (h - y, z - .21, x), "roof": (-x, h - .18 - y, z - top)}[wall]


def cover(pts, parts, wall, L, h, top, depth=.12):
    """Which parts a pin meets that is pushed straight through the wall at each point."""
    out = [set() for _ in pts]
    for p in parts:
        if not len(p.T):
            continue
        a, u, o = flat(p.V, wall, L, h, top)
        T = p.T[o[p.T].max(1) > -depth]
        A = np.stack([a[T], u[T]], -1)
        if not len(A):
            continue
        lo, hi = A.min((0, 1)), A.max((0, 1))
        for k, q in enumerate(np.asarray(pts, float)):
            if (q < lo).any() or (q > hi).any():
                continue
            d1, d2, r = A[:, 1] - A[:, 0], A[:, 2] - A[:, 0], q - A[:, 0]
            det = d1[:, 0] * d2[:, 1] - d1[:, 1] * d2[:, 0]
            ok = np.abs(det) > 1e-10
            s, t = (r[ok, 0] * d2[ok, 1] - r[ok, 1] * d2[ok, 0]) / det[ok], (d1[ok, 0] * r[ok, 1] - d1[ok, 1] * r[ok, 0]) / det[ok]
            if ((s > 1e-6) & (t > 1e-6) & (s + t < 1 - 1e-6)).any():
                out[k].add(p.name)
    return out


def in_the_way(sp, m) -> list:
    """Openings the wall still stands in, and holes where nothing was set."""
    b, h, out = V.board(sp), HALF[sp["body"]], []
    L, top = b.walls["right"].long, .10 + (sp.get("body_height") or HIGH[sp["body"]])
    parts = [q for q in m.parts if q.node == "body"]
    r = random.Random(1)
    for w, wall in b.walls.items():
        if wall.closed:
            continue
        its = [i for i in b.items if i.wall == w]
        for i in its:
            if P.sort_of(i.sort).hole:
                g = [(i.at + .04 + (i.wide - .08) * x, i.up + .04 + (i.high - .08) * z) for x in (0, .3, .5, .8, 1) for z in (0, .3, .5, .8, 1)]
                wrong = {n for c in cover(g, parts, w, L, h, top, .10) for n in c if n in SKIN}
                if wrong:
                    out.append(("the wall stands in the opening", sorted(wrong), i.sort, w, i.at))
        free = [(a, u) for a, u in ((r.uniform(.2, wall.long - .2), r.uniform(.05, wall.high - .2)) for _ in range(25)) if not any(i.at - .12 < a < i.end + .12 and i.up - .12 < u < i.top + .12 for i in its)]
        out += [("a hole where nothing was set", w, q) for q, c in zip(free, cover(free, parts, w, L, h, top)) if not c & SKIN]
    return out


def leaves(m) -> dict:
    """The largest panel of each door."""
    out = {}
    for q in m.parts:
        if q.node != "body" and len(q.T) and q.name in ("SIDE DOOR", "SLIDING LEAF", "SIDE FLAP", "BOX DOOR", "WINDOW"):
            s = float(np.linalg.norm(np.ptp(q.V, axis=0)))
            if q.node not in out or s > out[q.node][0]:
                out[q.node] = (s, q)
    return {n: q for n, (_, q) in out.items()}


def in_one_another(m) -> list:
    L, out = list(leaves(m).items()), []
    for n, (a, A) in enumerate(L):
        for b, B in L[n + 1:]:
            if (A.V.min(0) < B.V.max(0)).all() and (B.V.min(0) < A.V.max(0)).all():
                v = (kit.manifold(A) ^ kit.manifold(B)).volume()
                if v > 2e-5:
                    out.append((a, b, f"{v * 1e3:.1f} litres"))
    return out


def test_the_shapes_of_random_bodies():
    for seed in range(40):
        r = random.Random(seed)
        sp = trucks(r)
        if seed % 3 == 0:
            sp = V.change(sp, body_open="closed", body_places=[[e[0], {k: v for k, v in e[1].items() if k != "open"}] for e in sp["body_places"]])
        m = modular.model_of(piece(sp), "near", False, F.BUDGET)
        b, h = V.board(sp), HALF[sp["body"]]
        L, top = b.walls["right"].long, .10 + (sp.get("body_height") or HIGH[sp["body"]])
        assert all(np.isfinite(q.V).all() and np.isfinite(q.N).all() for q in m.parts)
        if len(b.items) < 6:                                                         # (more: the test on thinning below)
            assert not in_the_way(sp, m), (seed, in_the_way(sp, m)[0])
        assert len(set(m.doors)) == len(m.doors) and set(m.doors) <= {q.node for q in m.parts}
        moving = {i.number for i in b.items if P.sort_of(i.sort).opens and i.hinge != "fixed" and i.sort not in ("shutter", "awning", "step")}
        for k in moving:
            assert any(n in m.doors for n in (f"place{k + 1}", f"place{k + 1}a")), (seed, b.items[k])
        shut = sp.get("body_open") in (None, "closed") and not any(i.open for i in b.items)
        for q in m.parts:
            if shut and len(q.V):
                lo, hi = q.V.min(0), q.V.max(0)
                if sp["body"] != "reefer":                                           # (its cooling unit hangs before the front)
                    assert hi[0] < .10, (seed, q.name)
                assert lo[0] > -L - .10 and lo[1] > -h - .10 and hi[1] < h + .10 and hi[2] < top + .10, (seed, q.name, lo, hi)
        for i in b.items:
            for n in (f"place{i.number + 1}", f"place{i.number + 1}a", f"place{i.number + 1}b"):
                q = leaves(m).get(n)
                if q is not None:
                    o = flat(q.V, i.wall, L, h, top)[2]
                    assert o.min() > -.08, ("the leaf goes in", seed, i)
                    assert i.open < .9 or i.sort == "sliding" or i.hinge == "fixed" or o.max() > .10, ("the leaf does not come out", seed, i)


@pytest.mark.parametrize("level, most", [("close", 80000), ("near", 9000), ("light", 900)])
def test_triangles_with_up_to_16_things(level, most):
    for seed in range(6 if level == "close" else 12):
        sp = trucks(random.Random(seed), n=16, body_length=7.2)
        assert kit.triangles(modular.model_of(piece(sp), level, False, F.BUDGET).parts) <= most, (seed, len(sp["body_places"]))


def test_fault_eight_doors_keep_within_the_limit_and_stay_open():
    """A body with 8 doors is over the limit before thinning; thinned it is still over it, and the lining goes across the openings."""
    sp = town(body_places=[])
    for k in range(8):
        for w in (("left", "right") if k % 2 else ("right", "left")):
            try:
                sp = V.change(sp, body_places=V.board(sp).add("door", w, open=100))
                break
            except ValueError:
                pass
    assert len(sp["body_places"]) == 8
    m = modular.model_of(piece(sp), "near", False, F.BUDGET)
    assert kit.triangles(m.parts) <= 9000 and not in_the_way(sp, m), (kit.triangles(m.parts), in_the_way(sp, m)[:2])


def test_fault_eleven_open_hatches_are_open():
    sp = town(body_places=[])
    for k in range(11):
        sp = V.change(sp, body_places=V.board(sp).add("hatch", "left" if k % 2 else "right", open=100))
    m = modular.model_of(piece(sp), "near", False, F.BUDGET)
    assert not in_the_way(sp, m), in_the_way(sp, m)[:3]


@pytest.mark.parametrize("name, things, more", [
    ("two doors that open towards each other", [["door", {"wall": "right", "at": 1.0, "hinge": "rear", "open": 100}], ["door", {"wall": "right", "at": 3.2, "hinge": "front", "open": 100}]], {}),
    ("two roof hatches that open towards each other", [["hatch", {"wall": "roof", "at": 1.0, "hinge": "rear", "open": 100}], ["hatch", {"wall": "roof", "at": 2.4, "hinge": "front", "open": 100}]], {}),
    ("a side door and the rear doors along the side", [["door", {"wall": "right", "at": 3.75, "hinge": "rear"}]], {"body_open": "all"})], ids=lambda x: x if isinstance(x, str) else "")
def test_fault_open_leaves_are_not_in_one_another(name, things, more):
    sp = town(body_places=things, **more)
    assert not V.problems(sp)
    got = in_one_another(modular.model_of(piece(sp), "near", False, F.BUDGET))
    assert not got, (name, got)


def test_fault_a_door_and_a_step_under_it_draw_one_step():
    """Door first, then a step of its own under it: the door's own steps are drawn too. The other way round the door leaves them out."""
    d, s = ["door", {"wall": "right", "at": 1.0}], ["step", {"wall": "right", "at": 1.0}]

    def steps(l):
        b = V.board(town(body_places=l))
        return sum(bool(i.step) for i in b.items if i.sort == "door")
    assert steps([d, s]) == steps([s, d])


def test_fault_the_partition_stands_in_no_opening():
    """With no free place left the partition put there by itself stands in the doors, and nothing says so (2.50 m typed is refused there)."""
    sp = town(body_places=[["shutter", {"wall": "right", "at": .4, "wide": 2.4}], ["shutter", {"wall": "right", "at": 3.3, "wide": 2.4}], ["sliding", {"wall": "left", "at": 2.3}]], body_open="rear")
    try:
        q, said = V.change_said(sp, body_partition="wall")
    except ValueError as e:
        assert sentence(e)
        return
    p = [p for p in modular.model_of(piece(q), "close", False, F.BUDGET).parts if p.name == "PARTITION"]
    d = [-float(x.V[:, 0].mean()) for x in p]
    assert said or V.problems(q) or not any(i.at < x < i.end for x in d for i in V.board(q).items), d


# ------------------------------------------------------------------------------------------------ 5. giving way
def kept_or_said(sp, **ch):
    """A change after which nothing is gone without a sentence of its own, and only what is in the way is gone."""
    before = V.write(sp)
    q, said = V.change_said(sp, **ch)
    assert V.write(sp) == before
    assert not V.problems(q)
    for n, v in ch.items():
        assert q.get(n) == v, ("what was said now did not stay", n, v, q.get(n))
    assert all(sentence(s) for s in said), said
    assert not any("as this vehicle usually has them" in s for s in said), ("everything else was reset", said)
    a, b = (collections.Counter(e if isinstance(e, str) else e[0] for e in x.get("body_places") or []) for x in (sp, q))
    gone = sum((a - b).values())
    if gone and q["body"] == sp["body"]:
        assert sum(" went: " in s for s in said) >= gone, ("things vanished", dict(a - b), said)
    names = {f.id: f.label for f in V.fields(sp)} if V.fields(sp) else {}
    for n in names:
        if n in ch or n in ("body_places", "made") or sp.get(n) == q.get(n) or sp.get(n) is None or V.field_of(q, n) is None:
            continue
        assert said, ("changed without a word", n, sp.get(n), q.get(n))
    return q, said


def full(**more):
    """A box with a closed rear wall and things in every wall, and choices of its own."""
    sp = town(body_rear="wall", body_look="posts", body_height=2.4, body_lights="strip")
    for sort, wall in (("door", "right"), ("window", "left"), ("hatch", "left"), ("vent", "roof"), ("window", "rear"), ("ladder", "rear")):
        sp = V.change(sp, body_places=V.board(sp).add(sort, wall))
    return V.change(sp, **more) if more else sp


@pytest.mark.parametrize("ch", [{"body_length": 4.0}, {"body_length": 3.8}, {"body_length": 7.0}, {"body_height": 2.0}, {"body_height": 2.05}, {"body_height": 2.8}, {"rear": ["tail_lift"]}, {"cab": "sleeper"}, {"wheelbase": 3.6}, {"height": "normal"},
                                {"body": "curtain"}, {"body": "reefer"}, {"body": "furniture"}, {"body": "flat"}, {"body_open": "side"}, {"body_open": "all"}, {"body_partition": "wall"}, {"body_deck": "full"}], ids=str)
def test_giving_way(ch):
    try:
        kept_or_said(full(), **ch)
    except ValueError as e:
        assert sentence(e)


def test_giving_way_on_a_reefer():
    sp = V.change(V.new("truck", design="truck_town"), body="reefer", body_length=5.6, body_places=[["window", {"wall": "left", "at": 2.0}], ["vent", {"wall": "roof", "at": 3.0}]])
    for ch in ({"body_unit": "under"}, {"cab": "sleeper"}, {"body": "box"}, {"body_length": 4.4}):
        try:
            sp, _ = kept_or_said(sp, **ch)
        except ValueError as e:
            assert sentence(e)


def test_fault_two_things_in_the_rear_wall_and_rear_doors_again():
    """One thing in the rear wall goes with a sentence. With two both have the same reason: everything goes – the window in the SIDE, the length, the walls' look."""
    for n in (1, 2):
        sp = town(body_rear="wall", body_look="posts", body_places=[["window", {"wall": "right", "at": 3.0}], ["vent", {"wall": "rear", "at": 1.8}], ["window", {"wall": "rear", "at": .8}]][:n + 1])
        q, said = kept_or_said(sp, body_rear="double")
        assert [e[0] for e in q["body_places"]] == ["window"] and q["body_look"] == "posts" and q["body_length"] == 6.2, said


def test_fault_a_furniture_box_over_the_cab_with_two_things_in_front():
    for n in (1, 2):
        sp = V.change(V.new("truck", design="truck_town"), body="furniture", body_look="band", body_places=[["window", {"wall": "right", "at": 3.0}], ["vent", {"wall": "front", "at": 1.75}], ["vent", {"wall": "front", "at": 1.3}]][:n + 1])
        q, said = kept_or_said(sp, body_over="yes")
        assert [e[0] for e in q["body_places"]] == ["window"] and q["body_look"] == "band", said


def test_fault_open_at_the_rear_with_a_closed_rear_wall():
    """A vent in the closed rear wall, then "Open: rear": without the vent the wall becomes a roller door; with it every choice is lost."""
    sp = town(body_rear="wall", body_look="posts", body_places=[["window", {"wall": "right", "at": 3.0}], ["vent", {"wall": "rear", "at": 1.8}]])
    try:
        q, said = kept_or_said(sp, body_open="rear")
    except ValueError as e:
        assert sentence(e)
        return
    assert "window" in [e[0] for e in q["body_places"]] and q["body_look"] == "posts", said


def test_fault_side_doors_open_with_only_a_vent_set():
    """Before: "Door in the side: on the right instead of none". Now with any list without an opening (also an empty one) every choice is lost."""
    for things in ([], [["vent", {"wall": "right", "at": 4.85}]]):
        sp = town(body_look="posts", body_places=things)
        try:
            q, said = kept_or_said(sp, body_open="side")
        except ValueError as e:
            assert sentence(e)
            continue
        assert q["body_look"] == "posts" and q["body_length"] == 6.2, said


def test_fault_the_short_choice_says_what_it_takes_away():
    sp = town(body_places=[["door", {"wall": "right", "at": 1.0}], ["window", {"wall": "left", "at": 3.0}]])
    for o in ("none", "left"):
        q, said = V.change_said(sp, body_side_door=o)
        assert said or q.get("body_places"), ("the window went without a word", o)


@pytest.mark.parametrize("design", ["truck_long_round", "truck_site", "truck_electric", "truck_old_bonnet"])
def test_fault_what_the_board_offers_on_the_roof_can_be_set(design):
    """A vent stands 8 cm over the roof of a high furniture box: the board offers it and gives a list, then the click is refused ("Too high") – and on
    truck_old_bonnet the furniture box turns into a refrigerated body."""
    sp = V.change(V.new("truck", design=design), body="furniture")
    b = V.board(sp)
    if "vent" not in b.can("roof") or b.why_not("vent", "roof"):
        return
    try:
        new = b.add("vent", "roof")
    except ValueError:
        return
    q, said = V.change_said(sp, body_places=new)
    assert q["body"] == "furniture", said


# ------------------------------------------------------------------------------------------------ and more
def test_equal_lists_share_one_shape():
    sp = town()
    a = spec.shape_key(V.change(sp, body_places=[["door", {"wall": "right", "at": 1.0}]]))
    assert a == spec.shape_key(V.change(sp, body_places=(("door", {"at": 1.0, "wall": "right"}),)))
    b = V.board(V.change(sp, body_places=[["door", {"wall": "right", "at": 1.0}]]))
    assert a == spec.shape_key(V.change(sp, body_places=b.move(0, 2.0)[:0] + b.listed()))
    x = V.board(V.change(sp, body_places=b.move(0, 2.0)))
    assert a == spec.shape_key(V.change(sp, body_places=x.move(0, 1.0)))


def test_a_drag_that_goes_nowhere_changes_nothing():
    for seed in range(40):
        b = V.board(trucks(random.Random(seed)))
        for i in b.items:
            assert b.drag(i.number, "move", i.at + .1, i.up + .1).to(i.at + .1, i.up + .1) == b.listed()


def test_a_board_and_a_mouse_step_are_quick():
    sp = trucks(random.Random(1), n=16, body_length=7.2)
    b = V.board(sp)
    i = next(i for i in b.items if i.sort != "step")
    d = b.drag(i.number, "move", i.at, i.up)
    best = {"board": 1.0, "drag": 1.0}
    for k in range(60):
        t = time.process_time()
        P.Board(b.walls, sp["body_places"])
        best["board"] = min(best["board"], time.process_time() - t)
        t = time.process_time()
        d.to(.1 * k, .5)
        best["drag"] = min(best["drag"], time.process_time() - t)
    assert max(best.values()) < .010, best                                         # (0.2 ms each on the web machine)


def test_every_part_that_moves_can_be_baked():
    sp = town(body_places=[["window", {"wall": "right", "at": 2.0, "hinge": "fixed"}], ["window", {"wall": "right", "at": 4.0}], ["door", {"wall": "left", "at": 4.0}], ["double", {"wall": "left", "at": 1.0}]])
    r = bake.bake_piece(piece(sp), F.BUDGET, 0, True, ("near", "light"))
    for n in r["meta"]["doors"]:
        assert f"near:{n}" in r and math.isfinite(sum(r["meta"]["pivots"][n]))


def lamp_box(lights="round", **hatch):
    return town(body_length=3.8, body_look="posts", body_posts=3, body_lights=lights,
                body_places=[["hatch", dict(wall="roof", at=.4, open=100, **hatch)], ["lamp", dict(wall="right", at=1.8)]])


def clear_lamps(sp, m):
    h = HALF[sp["body"]]
    for i in V.board(sp).items:
        if i.wall == "roof":
            for p in m.parts:
                if p.name == "INSIDE LAMP":
                    x, y = flat(p.V, "roof", 0, h, 0)[:2]
                    assert not hit((x.min(), x.max(), y.min(), y.max()), (i.at, i.end, i.up, i.top))
    for p in m.parts:
        if p.name == "WALL POST":
            for q in m.parts:
                if q.name in ("WORK LAMP", "LAMP BRACKET", "LAMP CABLE"):
                    assert np.any(p.V.max(0) < q.V.min(0)) or np.any(q.V.max(0) < p.V.min(0))


@pytest.mark.parametrize("lights, own", [("round", {}), ("strip", {"up": .1}), ("none", {})])
def test_lamps_clear_of_hatch_and_posts(lights, own):
    sp = lamp_box(lights, **own)
    for level in ("close", "near"):
        m = modular.model_of(piece(sp), level, False, F.BUDGET)
        assert len([p for p in m.parts if p.name == "WALL POST"]) == 6
        assert len([l for l in m.lamps if l.name.startswith("inside")]) == (0 if lights == "none" else 2)
        clear_lamps(sp, m)
        right = sorted(-p.V[:, 0].mean() for p in m.parts if p.name == "WALL POST" and p.V[0, 1] < 0)
        assert right == pytest.approx([.98, 1.747, 2.8])
        if lights == "round":
            lamp = next(l for l in m.lamps if l.name == "inside_1")
            assert np.linalg.norm(np.array(lamp.at[:2]) - [-.7, 0]) == pytest.approx(.426)


@pytest.mark.parametrize("body,length", [("box", 3.8), ("reefer", 4.2), ("furniture", 4.8)])
def test_sixteen_doors(body, length):
    sp = town(body=body, body_length=length, body_places=[
        ["door", dict(wall=w, at=d, up=u, wide=.5, high=1, open=100)]
        for w in ("left", "right") for u in (0, 1.15) for d in (.3, 1, 1.7, 2.4)])
    for level, limit in zip(("close", "near", "light"), F.BUDGET["body"]):
        m = modular.model_of(piece(sp), level, False, F.BUDGET)
        panels = [p for p in m.parts if p.name == "SIDE DOOR"]
        assert len({p.node for p in panels}) == 16
        if level == "close":
            assert all(len(p.T) == 96 for p in panels)  # rounded leaves with their handle cut-outs
        assert kit.triangles(m.parts) <= limit


def test_say_when_there_is_no_room_for_lamps_or_posts():
    with pytest.raises(ValueError, match="no room.*posts.*left"):
        town(body_length=3.8, body_look="posts", body_posts=20, body_places=[
            ["lamp", dict(wall="left", at=.3 + j * .7, wide=.6)] for j in range(4)])
    with pytest.raises(ValueError, match="no room.*inside lamps"):
        town(body_length=3.8, body_lights="strip", body_places=[
            ["hatch", dict(wall="roof", at=.4 + j, high=1.2, up=u)] for j, u in enumerate((.01, .99))])


def separate(groups):
    """Between fittings, never within one assembly (the screws go into their own fittings)."""
    seen = []
    for group in groups:
        for p in group:
            for q in seen:
                if np.all(p.V.max(0) > q.V.min(0)) and np.all(q.V.max(0) > p.V.min(0)):
                    assert (kit.manifold(p) ^ kit.manifold(q)).volume() < 1e-10, (p.name, q.name)
        seen.extend(group)


@pytest.mark.parametrize("seed", range(300))
def test_lamps_doors_and_lift(seed):
    r = random.Random(seed)
    body = r.choice(list(HALF))
    sp = town(body=body, body_height=2.4, body_length=round(r.uniform(5, 7) * 20) / 20,
              body_lights=r.choice(["round", "strip"]), body_places=[],
              rear=["lamps", ["tail_lift", {"kind": r.choice(["doors", "under"])}]],
              **(dict(body_look="posts", body_posts=r.randint(3, 12)) if body == "box" else {}))
    for sort, wall, at, own in (
            ("door", r.choice(["left", "right"]), r.uniform(.35, 2), dict(open=r.choice([30, 100]))),
            ("lamp", r.choice(["left", "right"]), r.uniform(3.1, 4.4), dict(wide=r.uniform(.12, .4))),
            ("hatch", "roof", r.uniform(.35, 3.8), dict(up=r.uniform(.1, 1.4), open=r.choice([30, 100])))):
        sp = V.change(sp, body_places=V.board(sp).add(sort, wall, at=at, **own))
    assert len(V.board(sp).items) == 3 and not V.problems(sp)
    box = piece(sp)
    lift = next(p for p in F.FRAME.layout(sp).pieces() if p.module.id == "tail_lift")
    for j, level in enumerate(("close", "near", "light")):
        m = modular.model_of(box, level, False, F.BUDGET)
        clear_lamps(sp, m)
        raised = modular.model_of(lift, level, False, F.BUDGET)
        assert kit.triangles(m.parts) <= F.BUDGET["body"][j]
        assert kit.triangles(raised.parts) <= F.BUDGET[lift.kind][j]
        parts = modular.placed(m, box).parts
        separate([[p for p in parts if p.node == "place1"],
                  [p for p in parts if p.node == "place3"],
                  [p for p in parts if p.name in ("WORK LAMP", "LAMP BRACKET", "LAMP CABLE")],
                  [p for p in parts if p.name == "INSIDE LAMP"],
                  modular.placed(raised, lift).parts])
