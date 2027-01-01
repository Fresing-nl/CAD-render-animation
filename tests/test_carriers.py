"""The other self-propelled carriers (task 0889b): every choice, every size, both looks; triangles, places and what moves are measured, not asked."""
from __future__ import annotations

SECS = 67      # until a run has recorded it (task 1022)

import math
import random
from functools import lru_cache

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import vehicles as V                                                 # noqa: E402
from fresing_render.core.vehicles import assembly, modular, spec as SP                        # noqa: E402
from fresing_render.core.vehicles.heavy_kinds import _carrier as K                            # noqa: E402

KINDS = ("yard_transporter", "steel_table", "beam_carrier", "reel_carrier", "tube_carrier", "factory_platform", "factory_robot", "air_platform", "pot_carrier", "slab_carrier", "cassette_platform", "roll_trailer")
_PIECE: dict = {}


def frame(sp):
    return V.design_of(sp).frame


def lay(kind, **kw):
    sp = V.new(kind, **kw)
    got = frame(sp).layout(sp)
    assert not got.clashes, (kind, kw, [c.text for c in got.clashes])
    return got


def values(f):
    return [o.id for o in f.options] if f.sort != "number" else [f.lo, f.hi]


@lru_cache(None)
def _model(key, level):
    return modular.model_of(_PIECE[key], level, False, K.BUDGET)


def points(got, level="light", kinds=None, node=None, but=(), leave=()):
    """Every point of the machine in its own metres."""
    out = []
    for p in got.pieces():
        if (kinds and p.kind not in kinds) or (node and p.node != node) or p.module.id in leave:
            continue
        _PIECE[p.key] = p
        for q in _model(p.key, level).parts:
            if not any(w in q.name for w in but):
                out.append(q.V @ p.matrix[:3, :3].T + p.matrix[:3, 3])
    return np.concatenate(out) if out else np.zeros((0, 3))


def test_they_are_there_and_not_offered_yet():
    for k in KINDS:
        d = V.design_of(V.new(k))
        assert d.id == k and not d.offered and SP.get(k).title and d.about


@pytest.mark.parametrize("kind", KINDS)
def test_every_choice_works(kind):
    sp, refused = V.new(kind), []
    for f in frame(sp).fields(sp):
        for v in values(f):
            try:
                t = V.change(V.new(kind), **{f.id: v})
            except ValueError as e:
                assert len(str(e)) > 20, e
                refused.append((f.id, v, str(e)))
                continue
            got = frame(t).layout(t)
            assert not got.clashes and got.value(f.id) == v, (f.id, v, [c.text for c in got.clashes])
    assert len(refused) <= 3, refused


def _cases():
    for k in KINDS:
        sp = V.new(k)
        fs = {f.id: f for f in frame(sp).fields(sp)}
        loads = [o.id for o in fs["load"].options]
        sizes = values(fs["tonnes"]) if "tonnes" in fs else [None]
        for look in ("ribbed", "smooth"):
            for i, size in enumerate((sizes[0], None, sizes[-1])):
                yield k, look, size, loads[(i + 1) % len(loads)]


@pytest.mark.parametrize("kind,look,size,load", list(_cases()))
def test_triangles_and_places(kind, look, size, load):
    sp = V.new(kind)
    for f, v in (("look", look), ("tonnes", size), ("load", load)):
        if v is not None:
            sp = V.change(sp, **{f: v})
    got = frame(sp).layout(sp)
    assert not got.clashes
    total = {}
    for level, n in (("near", 1), ("light", 2)):
        k = 0
        for p in got.pieces():
            _PIECE[p.key] = p
            m = sum(len(q.T) for q in _model(p.key, level).parts)
            assert m <= K.BUDGET[p.kind][n], (level, p.key[:60], m)
            k += m
        total[level] = k
    assert total["near"] <= 90000 and total["light"] <= 12000, total
    P, z = points(got, "near"), got.size()
    assert not np.isnan(P).any()
    assert -.03 < P[:, 2].min() < .03                                                         # on the ground, never in it
    lo, hi = P.min(0), P.max(0)
    hose = 45 if kind == "air_platform" else .25                                              # its air hose runs away over the floor
    assert z.rear - hose < lo[0] and hi[0] < z.front + .25 and max(-lo[1], hi[1]) < z.width / 2 + (hose if hose > 1 else .50) and hi[2] < z.height + .6, (lo, hi, z)
    assert lo[0] < z.rear + 1.2 and hi[0] > z.front - 1.2


@pytest.mark.parametrize("kind", KINDS)
def test_the_load_stands_on_it(kind):
    """What it carries touches what carries it: not in the air, not sunk into the table."""
    sp = V.new(kind)
    f = next(f for f in frame(sp).fields(sp) if f.id == "load")
    for o in f.options:
        t = V.change(V.new(kind), load=o.id)
        got = frame(t).layout(t)
        L = points(got, "near", kinds=("load",), leave=("load_pallet", "cassette"))
        if o.id == "none" or not len(L):
            continue
        if kind == "pot_carrier":
            assert abs(L[:, 2].max() + L[:, 2].min()) / 2 > 1 and L[:, 2].min() > .05         # hangs free of the ground
        else:
            under = {"steel_table": points(got, "near", kinds=("load",), leave=("load_slabs", "load_coils", "load_tube", "load_pipes")), "cassette_platform": points(got, "near", kinds=("load",), leave=("load_container", "load_coils"))}.get(kind)
            top = got.load_at[2] if under is None else under[:, 2].max()
            assert abs(L[:, 2].min() - top) < .06, (o.id, L[:, 2].min(), top)


def _turn(axis, deg, at):
    a, c = math.radians(deg), np.asarray(at, float)
    u = np.array({"x": (1, 0, 0), "y": (0, 1, 0), "z": (0, 0, 1)}[axis], float)
    x = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
    M = np.eye(4)
    M[:3, :3] = np.eye(3) + math.sin(a) * x + (1 - math.cos(a)) * x @ x
    M[:3, 3] = c - M[:3, :3] @ c
    return M


@pytest.mark.parametrize("kind,choices", [("pot_carrier", dict(load="pot", raised=24, tip=70, bend=20)), ("pot_carrier", dict(raised=-20, bend=-30)), ("slab_carrier", dict(load="slabs", lift=.35, bend=25)), ("factory_platform", dict(lift=.2)),
                                          ("roll_trailer", dict(load="transformer", bend=-35)), ("cassette_platform", dict(load="coils", bend=30))])
def test_in_parts_it_stands_as_it_is_drawn_whole(kind, choices):
    """The hinges are where they should be: the parts drawn at rest, moved by the pose the app gives them, are the machine drawn in one."""
    sp = V.new(kind, **choices)
    F = frame(sp)
    whole, rest, pose = F.layout(sp), F.drawn(sp, True), F.layout(sp).pose()
    nodes = rest.nodes()

    def moved(n):
        if n not in nodes:
            return np.eye(4)
        d, s = nodes[n], pose.get(n, 0.0)
        M = np.eye(4)
        if d.how == "slide":
            M[:3, 3] = np.array(d.far) * s
        else:
            M = _turn(d.how, d.far * s, d.pivot)
        return moved(d.on) @ M if d.on else M
    but = ("CYLINDER", "ROD", "HOSE", "PIPE", "BOOT", "GAITER")                                # drawn as they stand; they stretch
    names = sorted({p.node for p in whole.pieces()})
    assert names == sorted({p.node for p in rest.pieces()})
    for n in names:
        a, b = points(whole, "near", node=n, but=but), points(rest, "near", node=n, but=but)
        on = next((p.on for p in rest.pieces() if p.node == n and p.on), "")
        M = moved(n) if n in nodes else moved(on)
        b = b @ M[:3, :3].T + M[:3, 3]
        assert a.shape == b.shape and np.abs(a - b).max() < .004, (n, np.abs(a - b).max() if a.shape == b.shape else (a.shape, b.shape))


def test_wheels_stand_square_to_one_point():
    for kind in KINDS:
        sp = V.new(kind)
        if not any(f.id == "wheels" for f in frame(sp).fields(sp)):
            continue
        sp = V.change(sp, wheels="left")
        got = frame(sp).layout(sp)
        r = got.value("radius")
        for c in got.corners:
            a, to = math.radians(c.turn), np.array([got.middle[0] - c.x, r - c.y])
            assert abs(math.cos(a) * to[0] + math.sin(a) * to[1]) / np.linalg.norm(to) < 1e-3, (kind, c)


@pytest.mark.parametrize("kind", KINDS)
def test_anything_random_stands(kind):
    g = random.Random(7)
    for i in range(40):
        sp = V.new(kind)
        for f in g.sample(list(frame(sp).fields(sp)), min(4, len(frame(sp).fields(sp)))):
            v = g.choice([o.id for o in f.options]) if f.sort != "number" else round(f.lo + f.step * g.randint(0, round((f.hi - f.lo) / f.step)), 4)
            try:
                sp = V.change(sp, **{f.id: v})
            except ValueError as e:
                assert len(str(e)) > 20, e
            got = frame(sp).layout(sp)
            assert not got.clashes, (sp, [c.text for c in got.clashes])
        seeded = frame(sp).random(sp, i, lambda n: None)
        assert not frame(seeded).layout(seeded).clashes, seeded


def test_what_does_not_go_says_so():
    for kind, bad, word in (("yard_transporter", dict(wheels="left", radius=3.0), "between its own wheels"), ("pot_carrier", dict(load="pot", raised=-26.0), "in the ground"), ("pot_carrier", dict(load="pot", tip=90.0, raised=-10.0), "raised"),
                            ("roll_trailer", dict(feet="20", tonnes=120), "20 feet")):
        sp = {**V.new(kind), **bad}
        c = frame(sp).layout(sp).clashes
        assert c and word in " ".join(q.text for q in c), (kind, bad, [q.text for q in c])


def test_load_numbers_say_what_they_are_worth():
    for kind in KINDS:
        n, words = lay(kind).per_pair(30.0)
        assert n > 0 and words.endswith(K.SAID)


def test_every_wheel_rolls_and_shapes_are_shared():
    for kind in KINDS:
        got = lay(kind)
        w = assembly.put_together(got.pieces(), got.axle_list(), got.size(), K.BUDGET, K.FAR, "", True)
        assert len(w.shapes) <= 16, (kind, len(w.shapes))
        if kind != "air_platform":
            assert len(got.axle_list()) >= 2, kind


def test_the_steps_of_size_are_the_real_ones():
    for t, long, wide in (("60", 10.7, 6.7), ("100", 11.3, 7.6), ("170", 12.3, 8.4)):         # tasks/0889/REF-heavy.md part 2
        z = lay("pot_carrier", tonnes=t).size()
        assert abs(z.length - long) < .6 and abs(z.width - wide) < .1
    for ft, long in (("20", 6.1), ("40", 12.35), ("62", 18.9)):
        P = points(lay("roll_trailer", feet=ft), "near", kinds=("table",))
        assert abs(np.ptp(P[:, 0]) - long) < .1 and abs(P[:, 2].max() - .73) < .01


def test_the_note_says_what_is_there():
    """``tasks/0889/CARRIER-API.md``: its example runs, its table names every machine, load and choice as they are."""
    import os
    import re
    text = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tasks", "0889", "CARRIER-API.md"), encoding="utf-8").read()
    exec(text.partition("```python\n")[2].partition("```")[0], {})                             # noqa: S102 – our own note
    rows = {r.split("|")[1].strip().strip("`"): r for r in text.splitlines() if r.startswith("| `")}
    assert set(rows) == set(KINDS)
    for k, r in rows.items():
        fs = {f.id: f for f in frame(V.new(k)).fields(V.new(k))}
        first, loads, moves = r.split("|")[2:5]
        assert {o.id for o in fs["load"].options} - {"none"} == set(re.findall(r"`(\w+)`", loads)), k
        assert set(re.findall(r"`(\w+)`", first)) - {"tube", "across"} <= set(fs), k
        for n in ("rear", "arms", "pot", "tongs"):
            if f"`{n}`" in moves:
                assert n in lay(k, load="pot" if k == "pot_carrier" else "none").ways(), (k, n)
