"""The bodies and settings of task 0893c: the pile of logs, loads by the choice, the nine new bodies, what a tippable load tells about itself."""
from __future__ import annotations

import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from fresing_render.core import carried_marks as cm, vehicles as V                     # noqa: E402
from fresing_render.core.vehicles import looks, modular, truck_frame as F              # noqa: E402
from fresing_render.core.vehicles.bodies import _logs as T                             # noqa: E402
from test_truck_bodies_open import LEVELS, piece, span, truck                          # noqa: E402
from test_truck_bodies_open import test_every_choice_draws_as_large_as_it_says as every_choice   # noqa: E402

SPLIT_FROM = "test_truck_bodies_open"
NEW = {"a_frame": "glass", "coil_well": "coils", "gas_bottles": "bottles", "bales": "straw", "plants": "trees", "toilets": "toilets", "side_tipper": "gravel", "grain_tipper": "grain", "push_out": "wood_chips"}
OLD = ("flat", "drop_side", "tipper", "tipper_three", "hook_lift", "skip_loader", "container", "swap", "beavertail", "long_goods", "timber")
TIP = {"tipper": {}, "tipper_three": {}, "hook_lift": {}, "skip_loader": {}, "drop_side": {}, "side_tipper": {}, "grain_tipper": {}, "push_out": {}}


def model(sp, level="near"):
    return modular.model_of(piece(sp), level, False, F.BUDGET)


def named(m, start):
    return [q for q in m.parts if q.name.startswith(start)]


@pytest.mark.parametrize("i", NEW)
def test_every_choice_of_a_new_body(i):
    every_choice(i)


@pytest.mark.parametrize("i", (*OLD, *NEW))
def test_choices_together(i):
    """Three or four choices at once with the load on it: within the triangles, as large as it says, never another body."""
    g, fields = random.Random("0893c" + i), F.module("body", i).fields
    done = 0
    for _ in range(9):
        own = {}
        for f in fields:
            if g.random() < (1 if f.id == "cargo" else .35) and f.sort != "several":
                own[f.id] = g.choice([o.id for o in f.options]) if f.sort == "one" else g.choice((f.lo, f.hi, f.on_step((f.lo + f.hi) / 2)))
        try:
            sp = truck(i, **own)
        except ValueError as e:                                               # too wide without a permit, too high …: said in a sentence
            assert str(e)[0].isupper() and len(str(e)) > 12, (own, e)
            continue
        assert sp["body"] == i, own
        assert V.problems(sp) == [], own
        done += 1
        p = piece(sp)
        for level in LEVELS:
            m = modular.model_of(p, level, False, F.BUDGET)
            assert 0 < sum(len(q.T) for q in m.parts) <= F.BUDGET["body"][LEVELS.index(level)] * 1.02, (own, level)
            assert {q.mat for q in m.parts} <= set(looks.KEYS), own
        lo, hi = span(model(sp))
        assert hi[2] <= p.module.high(p.v) + .03 and max(hi[1], -lo[1]) * 2 <= p.module.width(p.v) + .03 and -lo[0] <= p.v.length + p.module.reach(p.v) + .05, (own, lo, hi)
    assert done >= 3


def test_a_bodys_own_choice_never_brings_another_body():
    with pytest.raises(ValueError, match="Too high"):
        truck("hook_lift", kind="tank", height=2.2)


def test_the_load_is_still_seen_from_far():
    for i, load in NEW.items():
        lo, hi = span(model(truck(i, cargo=load), "light"))
        near = span(model(truck(i, cargo=load)))[1]
        assert hi[2] > near[2] - .35, (i, hi[2], near[2])


# ---------------------------------------------------------------- the pile of logs
@pytest.mark.parametrize("thin,thick,wood", [(.20, .35, "spruce"), (.10, .20, "poles"), (.30, .70, "oak"), (.20, .50, "mixed")])
def test_logs_lie_between_the_stakes_and_on_each_other(thin, thick, wood):
    half, high = 1.10, 1.9
    logs = T.pile(half, high, thin, thick, wood, seed=4)
    assert len(logs) >= 5
    y, z, r = (np.array([getattr(q, n) for q in logs]) for n in "yzr")
    assert (np.abs(y) + r <= half + .03).all() and (z - r >= -.012).all()
    apart = np.hypot(y[:, None] - y, z[:, None] - z) - r[:, None] - r
    np.fill_diagonal(apart, 9)
    assert apart.min() > -.05                                                            # none in another
    touch = np.minimum(apart.min(1), np.minimum(z - r, half - np.abs(y) - r))
    assert (touch < .15 * thick).all(), touch.max()                                               # none in the air


def test_the_same_seed_gives_the_same_pile():
    a, b, c = (T.pile(1.1, 1.6, .2, .35, "spruce", seed=n) for n in (7, 7, 8))
    assert a == b and a != c


def test_the_standard_is_spruce_five_metres_and_full():
    v = piece(truck("timber", cargo="logs")).v
    said = F.module("body", "timber").says(v)
    assert v.wood == "spruce" and said["log_long"] == 5.0 and (said["log_thin"], said["log_thick"]) == (20, 35) and said["fill"] == 100
    m = model(truck("timber"))
    assert F.module("body", "timber").fields and m.parts


def test_a_truck_with_the_old_choice_of_logs_is_read():
    for old in ("short", "long"):
        text = V.text(truck("timber")) if hasattr(V, "text") else None
        assert text is None or V.problems(V.read(text)) == []
        sp = {**truck("timber"), "body_logs": old, "body_cargo": "logs"}
        import json
        got = V.read(json.dumps(sp))
        assert got["body"] == "timber" and V.problems(got) == [] and model(got).parts


def test_every_wood_has_its_own_bark_and_ends():
    seen = {}
    for w in ("spruce", "pine", "birch", "beech", "oak", "poles", "beams", "packs"):
        seen[w] = frozenset(q.mat for q in model(truck("timber", cargo="logs", wood=w), "close").parts)
    assert len(set(seen.values())) >= 7, seen
    snow = {q.mat for q in model(truck("timber", cargo="logs", state="snow")).parts}
    assert "snow" in snow


# ---------------------------------------------------------------- how full, how long, how many
def test_half_full_is_less():
    for i, load in (("flat", "bricks"), ("bales", "straw"), ("gas_bottles", "bottles"), ("timber", "logs")):
        a, b = (sum(len(q.T) for q in model(truck(i, cargo=load, fill=f)).parts) for f in (30, 100))
        assert a < b, i


def test_toilets_get_the_bed_they_need():
    sp = truck("toilets", cargo="toilets", toilets=10)
    assert len(named(model(sp), "TOILET DOOR")) == 10 and piece(sp).v.length >= 7.3
    assert len(named(model(truck("toilets", cargo="toilets", toilets=3)), "TOILET DOOR")) == 3


def test_ramps_and_doors_and_boards_move():
    a, b = (span(model(truck("beavertail", ramps="down", ramp_long=x)))[0][0] for x in (1.8, 2.8))
    assert b < a - .5
    a, b = (np.concatenate([q.V for q in model(truck("push_out", pose="out", pushed=x)).parts if q.node == "push"])[:, 0].mean() for x in (10, 90))
    assert b < a - 2
    left, right = (model(truck("side_tipper", pose=p)) for p in ("left", "right"))
    rim = [np.concatenate([q.V for q in named(m, "TROUGH RIM")]) for m in (left, right)]
    low = [r[r[:, 2].argmin()] for r in rim]
    assert low[0][1] > 1.2 and low[1][1] < -1.2 and all(np.ptp(r[:, 2]) > 1.2 for r in rim)


# ---------------------------------------------------------------- loose material (0898)
def test_a_tippable_body_tells_its_shape_and_how_much_goes_in():
    for i, own in TIP.items():
        p = piece(truck(i, cargo=next(o.id for o in {f.id: f for f in F.module("body", i).fields}["cargo"].options[1:] if o.id in ("gravel", "sand", "rubble", "wood_chips", "grain")), **own))
        got = p.module.holds(p.v)
        assert got, i
        for node, text in got:
            assert cm.read(text)["kind"] == "BED"
            box = cm.container(text)
            assert box is not None, i
            level, heaped = box.shape.level, box.shape.heaped
            least, most = (3, 14) if i in ("drop_side", "side_tipper", "skip_loader") else (4, 32)
            assert least < level < most and heaped >= level, (i, level, heaped)
            z = [q[2] for l in cm.read(text)["lids"] for q in l["corners"]]
            assert not z or max(z) < 4
    small, large = (cm.container(p.module.holds(p.v)[0][1]).shape.level for p in (piece(truck("tipper", height=x)) for x in (.8, 1.6)))
    assert 1.8 < large / small < 2.2


def test_every_lamp_has_a_name_of_its_own():
    """A box with things in its walls on another frame brought a second 'tape_side.L': the app refused the truck."""
    from fresing_render.core import lamps
    things = [["door", {"wall": "right", "at": 4.6}], ["window", {"wall": "right", "at": 2.8}]]
    for i, own in [(i, {}) for i in (*OLD, *NEW)] + [("swap", {"places": things}), ("box", {"places": things})]:
        for level in LEVELS:
            m = model(truck(i, **own), level)
            assert lamps.check(m.lamps) == [], (i, own, level)
            names = {q.name for q in m.lamps}
            assert {q.lamp.rpartition(":")[0] for q in m.parts if q.lamp} <= names, (i, own, level)
