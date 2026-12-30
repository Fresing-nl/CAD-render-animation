"""Vehicle lifts and garage things (task 0899a): every kind, size and choice by itself."""
import functools
import math
import os
import re

import numpy as np
import pytest

import bpy  # noqa: F401  (mathutils)
from fresing_render.core import lifts as L
from fresing_render.core.lifts import _kit as K
from fresing_render.core.lifts import looks

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def every():
    """Each size as a new one, and each other option of every choice at each size."""
    out = []
    for k in L.kinds():
        for s in k.sizes:
            for more in [{}, *({c.id: o} for c in k.choices for o in c.ids()[1:])]:
                try:
                    out.append(L.new(k.id, size=s, **more))
                except ValueError:
                    pass
    return out


@functools.lru_cache(400)
def _near(text):
    return L.build(L.read(text), "near")


def near(sp):
    """The Normal shapes, made once for all tests here."""
    return _near(L.write(sp))


ALL = every()
KINDS = [k.id for k in L.kinds()]


def of(kind):
    return [sp for sp in ALL if sp["kind"] == kind]


def heights(it, n=7):
    return [it.low + (it.high - it.low) * i / (n - 1) for i in range(n)]


def test_every_kind_of_the_brief_is_there():
    assert {k.id for k in L.kinds("lift")} == {"two_post", "four_post", "scissor", "in_ground", "columns", "platform", "pit", "moto", "parking", "car_elevator"}
    assert {k.id for k in L.kinds("beside")} == {"trolley_jack", "bottle_jack", "jack_stand", "gearbox_jack", "engine_crane", "engine_stand", "tyre_changer", "balancer",
                                                 "brake_tester", "aligner", "ramps", "oil_drain", "exhaust_rail"}
    assert set(L.found()) == {k.id for k in L.kinds()}


@pytest.mark.parametrize("kind", KINDS)
def test_limits_nodes_and_looks_at_every_level(kind):
    for sp in of(kind):
        it = L.lift(sp)
        nodes = it.nodes(it.low)
        for level, most in K.LEVELS.items():
            b = near(sp) if level == "near" else L.build(sp, level)
            assert 0 < b.triangles() <= most * it.share, (sp, level, b.triangles())
            assert {p.node for p in b.parts} <= {"body", *nodes}, sp
            assert {p.mat for p in b.posed(it.high)} <= looks.KEYS, sp
            for p in b.parts:
                assert np.isfinite(p.V).all() and np.isfinite(p.N).all() and len(p.T), (sp, p.name)
                assert p.T.max() < len(p.V)


@pytest.mark.parametrize("kind", KINDS)
def test_same_size_and_place_at_every_level(kind):
    for sp in of(kind)[:3]:
        box = []
        for level in K.LEVELS:
            b = L.build(sp, level)
            V = np.concatenate([p.V for p in b.posed(b.lift.high) if p.name != "CABLE"])
            box.append((V.min(0), V.max(0)))
        for lo, hi in box[1:]:
            assert np.abs(lo - box[0][0]).max() < .30 and np.abs(hi - box[0][1]).max() < .30, (sp, box)


@pytest.mark.parametrize("kind", KINDS)
def test_moves_whole(kind):
    """Nothing jumps, nothing bends that is stiff, ropes and hoses keep their length and their number of points."""
    for sp in of(kind):
        it = L.lift(sp)
        hs = heights(it, 41)
        lines = [it.lines(h) for h in hs]
        for a, b in zip(lines, lines[1:]):
            for p, q in zip(a, b, strict=True):
                assert p.name == q.name and p.P.shape == q.P.shape
                if not p.winds:
                    assert abs(p.length - q.length) < 2e-3, (sp, p.name, p.length, q.length)
                assert np.abs(p.P - q.P).max() < .45, (sp, p.name)
        steps = [it.nodes(h) for h in hs]
        for M in steps:
            for n, P in M.items():
                assert np.allclose(P[:3, :3] @ P[:3, :3].T, np.eye(3), atol=1e-6) and np.linalg.det(P[:3, :3]) > .99, (sp, n)
        for a, b in zip(steps, steps[1:]):
            assert a.keys() == b.keys()
            for n in a:
                assert np.abs(a[n][:3, 3] - b[n][:3, 3]).max() < (it.high - it.low) / 40 * 3 + 1e-6, (sp, n)


@pytest.mark.parametrize("kind", KINDS)
def test_rods_stay_in_their_barrels(kind):
    """A cylinder's rod never leaves the barrel and never sticks out of its foot."""
    for sp in of(kind):
        b = near(sp)
        it = b.lift
        bar = {p.node[:-7]: p for p in b.parts if p.name == "BARREL" and p.node.endswith(".barrel")}
        rod = {p.node[:-4]: p for p in b.parts if p.name == "ROD" and p.node.endswith(".rod")}
        assert bar.keys() == rod.keys()
        for h in heights(it):
            M = it.nodes(h)
            for n in bar:
                far = float(np.linalg.norm(M[n + ".rod"][:3, 3] - M[n + ".barrel"][:3, 3]))
                r0, r1 = far + rod[n].V[:, 0].min(), far + rod[n].V[:, 0].max()
                b0, b1 = bar[n].V[:, 0].min(), bar[n].V[:, 0].max()
                assert r0 > b0 - .035, (sp, n, h, "sticks out of the foot", r0, b0)
                assert r0 < b1 - .02, (sp, n, h, "left the barrel", r0, b1)
                assert r1 > b1 - .02, (sp, n, h, "its eye is inside", r1, b1)


@pytest.mark.parametrize("kind", KINDS)
def test_nothing_is_drawn_twice_and_both_sides_are_there(kind):
    """The right post's carriage was once drawn on the left one: twice there (black), none on the right."""
    for sp in of(kind):
        b = near(sp)
        parts = b.posed(b.lift.high)
        C = np.concatenate([np.concatenate([p.V[p.T].mean(1), np.ptp(p.V[p.T], axis=1)], 1) for p in parts]).round(4) + 0.0
        big = C[C[:, 3:].max(1) > .01]
        assert len(big) - len(np.unique(big, axis=0)) <= 8, (sp, len(big) - len(np.unique(big, axis=0)))
        side = {}
        for p in parts:
            side.setdefault(p.node, []).append(p.V[:, 1])
        mid = {n: (min(v.min() for v in q) + max(v.max() for v in q)) / 2 for n, q in side.items() if n != "body"}
        for n, y in mid.items():
            m = re.sub(r"_l$", "_r", n)
            if m != n and abs(y) > .1:
                assert m in mid and mid[m] * y < 0, (sp, n, y, mid.get(m))


def _top(b, h, names):
    return max(float(p.V[:, 2].max()) for p in b.posed(h) if p.name in names)


@pytest.mark.parametrize("kind, names, off", [("two_post", ("PAD RUBBER",), 0), ("four_post", ("TRACK",), 0), ("scissor", ("PLATFORM", "TRACK"), 0), ("platform", ("TRACK",), 0),
                                              ("moto", ("TABLE",), 0), ("trolley_jack", ("SADDLE RUBBER",), 0), ("bottle_jack", ("SADDLE",), 0), ("jack_stand", ("SADDLE",), .02),
                                              ("gearbox_jack", ("ARM TIP",), 0), ("oil_drain", ("BOWL",), 0), ("car_elevator", ("PLATFORM PLATE",), 0)])
def test_the_number_is_the_height(kind, names, off):
    for sp in of(kind):
        b = near(sp)
        for h in heights(b.lift, 3):
            h = b.lift.clamp(h)
            assert abs(_top(b, h, names) - h) < .004 + off, (sp, h, _top(b, h, names))


def test_nothing_goes_through_the_floor():
    for sp in ALL:
        b = near(sp)
        holes = b.lift.holes()
        for h in heights(b.lift, 3):
            for p in b.posed(h):
                if sp["kind"] == "in_ground" and p.name in ("RAM", "SLOT RAIL"):
                    continue                                                                     # the shaft below the pan is not drawn
                V = p.V[p.V[:, 2] < -.052]
                for x, y, z in V[:: max(1, len(V) // 40)]:
                    assert any(x0 - .06 <= x <= x1 + .06 and y0 - .40 <= y <= y1 + .40 and z >= -d - .04 for x0, y0, x1, y1, d in holes), (sp, p.name, h, x, y, z)


def test_arms_reach_the_points():
    sp = L.new("two_post", size="5", points=[(1.0, .72), (1.1, -.70), (-1.2, .68), (-1.3, -.72)])
    it = L.lift(sp)
    M = it.nodes(1.5)
    for i, (x, y) in {"lf": (1.0, .72), "rf": (1.1, -.70), "lr": (-1.2, .68), "rr": (-1.3, -.72)}.items():
        assert np.allclose(M["pad_" + i][:2, 3], (x, y), atol=1e-6)
    assert it.aim([(3, .7), (3, -.7), (-3, .7), (-3, -.7)]) is None
    assert "reach" in L.fits(sp, 5, 2, 2, 2000, points=[(3, .7), (3, -.7), (-3, .7), (-3, -.7)])


@pytest.mark.parametrize("level", ["near", "light"])
def test_arms_hold_together_at_their_longest(level):
    """Each pull of an arm still sits at least 4 cm in the one before it (0899a: a pad once floated beside its arm)."""
    for size in L.get("two_post").sizes:
        sp = L.new("two_post", size=size, arms={i: (40, 1.0) for i in ("lf", "rf", "lr", "rr")})
        b = L.build(sp, level)
        M = b.lift.nodes(1.5)
        for i in ("lf", "rr"):
            back = np.linalg.inv(M["arm_" + i])
            ends = []
            for n in ["arm_" + i, *sorted({p.node for p in b.parts if p.node.startswith(f"arm_{i}.")}), "pad_" + i]:
                x = np.concatenate([p.V @ (back @ M[n])[:3, :3].T + (back @ M[n])[:3, 3] for p in b.parts if p.node == n and p.name != "FOOT GUARD"])[:, 0]
                ends.append((x.min(), x.max()))
            assert len(ends) > 2 and all(q[0] < p[1] - .04 for p, q in zip(ends, ends[1:])), (size, i, ends)


def test_fits_says_why_not():
    sp = L.new("two_post", size="3.5")
    assert L.fits(sp, 5.9, 2.05, 2.5, 3400) == ""
    assert "3.5 t" in L.fits(sp, 5.9, 2.05, 2.5, 7500)
    assert "wide" in L.fits(sp, 5.9, 2.6, 2.5, 3000)
    assert "wheels" in L.fits(L.new("four_post", size="12"), 8, 2.5, 3, 9000, wheels=[(2.5, 1.0), (-6.0, 1.0)])
    assert L.fits(L.new("trolley_jack"), 4, 2, 1.5, 1000)
    assert L.highest(sp, 1.5) == L.lift(sp).high and L.highest(sp, 2.6) < 1.4


@pytest.mark.parametrize("size, right", [("truck2", [1.85]), ("truck3", [3.0, 6.5])])
def test_rams_need_an_axle_each(size, right):
    """``truck3`` with one axle was accepted and then stopped with an IndexError while it was built (second AI, 0976/i)."""
    L.build(L.new("in_ground", size=size, axles=right), "light")
    for wrong in ([], right[:-1], right + [9.0], right[:-1] + ["x"], right[:-1] + [math.nan], 3.0):
        with pytest.raises(ValueError, match=rf"{len(right)} axles?\b"):
            L.new("in_ground", size=size, axles=wrong)
        with pytest.raises(ValueError, match=rf"{len(right)} axles?\b"):
            L.build({**L.new("in_ground", size=size), "axles": wrong}, "light")


@pytest.mark.parametrize("size", list(L.get("columns").sizes))
def test_columns_need_an_axle_for_each_pair(size):
    """Eight columns with two axles were four columns that said they carry 60 t (second AI, 0976/i)."""
    n = L.get("columns").sizes[size]
    right = list(n["axles"])
    assert L.lift(L.new("columns", size=size, axles=right)).takes()["load"] == n["load"]
    for wrong in ([], right[:-1], right + [9.0]):
        with pytest.raises(ValueError, match=rf"{len(right)} axles\b"):
            L.new("columns", size=size, axles=wrong)
    with pytest.raises(ValueError, match="axles"):                                              # another size takes its own places again: axles=None
        L.change(L.new("columns", size="4x7.5", axles=[2, -2]), size="8x7.5")
    assert "axles" not in L.change(L.new("columns", size="4x7.5", axles=[2, -2]), size="8x7.5", axles=None)


def test_what_it_takes_is_what_its_posts_carry():
    """The load is counted from the columns that stand there, never only read from the size."""
    for size, n in L.get("columns").sizes.items():
        it = L.get("columns").make({**L.new("columns", size=size), "axles": [1.9, -1.9]})
        t = it.takes()
        assert t["load"] == len(t["wheels"]) * n["each"] == 4 * n["each"] and it.share == 1


def test_arms_and_points_that_do_not_go():
    """The same fault at the two-post lift: its lists are refused when chosen, not when it is built."""
    for wrong in ([(1.0, .7)], [(3, .7), (3, -.7), (-3, .7), (-3, -.7)], [(1, .7), (1, -.7), (-1, .7), 5], 7):
        with pytest.raises(ValueError, match="points"):
            L.new("two_post", size="5", points=wrong)
    for wrong in ({"front": (40, 1)}, {"lf": 40}, {"lf": (40, "x")}, [40, 1]):
        with pytest.raises(ValueError, match="arm"):
            L.new("two_post", size="5", arms=wrong)


def test_the_text_and_what_is_refused():
    for sp in ALL:
        assert L.read(L.write(sp)) == sp and L.problems(sp) == []
    assert L.read("x") is None and L.read("[1]") is None
    with pytest.raises(ValueError, match="5 t at most"):
        L.new("two_post", size="8", link="none")
    with pytest.raises(ValueError, match="no size"):
        L.new("two_post", size="99")
    with pytest.raises(ValueError, match="no choice"):
        L.new("pit", wings=2)
    with pytest.raises(ValueError, match="2.4 – 6 m"):
        L.new("car_elevator", rise=20)
    new = L.read('{"kind":"two_post","size":"5","fmt":2,"later":1}')
    assert new["later"] == 1 and new["link"] == "above" and L.problems(new) == []


def test_numbers_at_their_ends():
    """Every number at its lowest and its highest: it is built, or refused with a sentence."""
    for k in L.kinds():
        for n in k.numbers:
            for v in (n.low, n.high):
                sp = L.new(k.id, **{n.id: v})
                it = L.lift(sp)
                assert it.low <= it.high
                b = L.build(sp, "light")
                assert all(np.isfinite(p.V).all() for h in (it.low, it.high) for p in b.posed(h)), (k.id, n.id, v)


def test_places_are_the_planners_words():
    words = {"id", "at", "heading", "slope", "length", "width", "height", "weight", "enter", "lane", "on", "needs", "after", "free", "stand", "prefer", "title"}
    for k in L.kinds():
        d = L.places(L.new(k.id))
        lanes, decks = {q["id"] for q in d["lanes"]}, {q["id"] for q in d["decks"]}
        t = L.lift(L.new(k.id)).takes()
        assert bool(d["slots"]) == bool(t and t["how"] != "point")
        for s in d["slots"]:
            assert set(s) <= words and s["lane"] in lanes | {""} and s.get("on", "") in decks | {""} and set(s.get("needs", {})) <= decks
            assert set(s["enter"]) <= {"forwards", "backwards"} and s["length"] > 1 and s["width"] > .2
            assert math.isfinite(sum(s["at"]))
        for q in d["blocks"]:
            assert q["z1"] > q["z0"] and len(q["outline"]) == 4


def test_no_make_is_named():
    """No maker's name in what the user or a picture shows."""
    makes = re.compile(r"\b(maha|nussbaum|stertil|autop|consul|hofmann|rotary|ravaglioli|w(ö|oe)hr|klaus|bendpak|blitz|finkbeiner|omcn|sherpa|draper|hunter|corghi|nederman)\b", re.I)
    folder = os.path.join(HERE, "fresing_render", "core", "lifts")
    for f in os.listdir(folder):
        if f.endswith(".py"):
            with open(os.path.join(folder, f), encoding="utf-8") as t:
                assert not makes.search(t.read()), f


def test_the_note_runs():
    with open(os.path.join(HERE, "tasks", "0899", "LIFTS-API.md"), encoding="utf-8") as t:
        text = t.read()
    for code in re.findall(r"```python\n(.*?)```", text, re.S):
        exec(compile(code, "LIFTS-API.md", "exec"), {})                                          # noqa: S102
    for k in L.kinds():
        assert f"`{k.id}`" in text, k.id
