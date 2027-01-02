"""Supports under a load changed by hand (task 0889d, round 2): core/vehicles/heavy_edit.py and heavy_materials.py. In the scene: test_vehicle_supports_hand.py."""

SECS = 11      # until a run has recorded it (task 1022)
import math
from dataclasses import replace

import numpy as np
import pytest

pytest.importorskip("bpy")                                            # (mathutils)

from fresing_render.core.vehicles import heavy_edit as E, heavy_loads as HL, heavy_materials as M, heavy_supports as S, looks, support_shapes as SS  # noqa: E402
from test_heavy_supports import FLAT, of, shape  # noqa: E402


def drum():
    v = HL.new("separator")
    parts, w = HL.draw(v, "near"), HL.tonnes(v)
    return S.Shape([(p.V[p.T], w / len(parts)) for p in parts], w)


def ready(load, **over):
    plan = S.plan(load, **over)
    sups = E.merge(plan.pieces, [], [], plan.at)
    E.work(load, plan.at, plan.lay, sups, "timber", "steel", load.tonnes, load.cog)
    return plan, sups


def again(load, plan, sups, top="timber", body="steel"):
    return E.work(load, plan.at, plan.lay, sups, top, body, load.tonnes, load.cog)


def moved(q, x, y):
    q.piece = replace(q.piece, at=(x, y, q.piece.at[2]))


def gap(load, plan, q):
    """How far its top ends below the load, reckoned from the load's own shape."""
    low = load.under(q.piece.at[0] - plan.at[0], q.top_y() - plan.at[1], .12)
    return plan.at[2] + low["z"] - q.piece.at[2] - q.piece.size["high"]


def test_every_load_shares_its_weight_and_the_sum_is_right():
    for kind in ("ship_section", "transition_piece", "transformer", "separator", "column", "monopile"):
        load = of(kind)
        plan, sups = ready(load)
        on = [q for q in sups if q.kind in E.HOLDS]
        assert abs(sum(q.share for q in on) - load.tonnes) < .01 * load.tonnes and min(q.share for q in on) >= 0
        assert not [q.said for q in sups if q.said], (kind, [q.said for q in sups if q.said])
        # they balance: the middle of what they carry is the centre of gravity
        c = sum(np.array([q.piece.at[0], q.top_y()]) * q.share for q in on) / load.tonnes
        assert np.allclose(c, (plan.at[0] + load.cog[0], plan.at[1] + load.cog[1]), atol=.02), kind


def test_a_moved_stool_finds_its_height():
    load = shape((-5, 5, -1.5, 1.5, .5, 3), (-5, 0, -1.5, 1.5, 0, .5))
    plan, sups = ready(load)
    q = next(q for q in sups if q.kind == "stool")
    seen = set()
    for x in np.linspace(plan.at[0] - 4.5, plan.at[0] + 4.5, 19):
        moved(q, float(x), .9)
        again(load, plan, sups)
        assert abs(gap(load, plan, q)) < .006 or q.said, (x, q.piece, q.said)
        seen.add(round(q.piece.size["high"], 2))
    assert max(seen) - min(seen) > .45, "it stands under both faces, on a beam and beside one"


def test_a_typed_height_is_kept_and_what_is_wrong_is_said():
    load = shape(FLAT)
    plan, sups = ready(load)
    q = next(q for q in sups if q.kind == "stool")
    need = q.piece.size["high"]
    q.set["high"] = need - .05 if need > .1 else .02
    again(load, plan, sups)
    assert q.piece.size["high"] == q.set["high"] and "carries nothing" in q.said and q.share == 0
    q.set["high"] = need + .2
    again(load, plan, sups)
    assert "goes into the load" in q.said and q.share > 0
    q.set.clear()
    again(load, plan, sups)
    assert not q.said and abs(q.piece.size["high"] - need) < 1e-6


def test_what_is_too_weak_says_so():
    load = shape(FLAT, tonnes=200)
    plan, sups = ready(load)
    q = next(q for q in sups if q.kind == "stool")
    q.set.update(body="soft", wide=.3)
    again(load, plan, sups)
    assert q.share > q.can and "may carry" in q.said and "softwood" in q.said
    q.set.pop("wide")                                                 # by itself it gets as wide as it needs
    again(load, plan, sups)
    assert q.share <= q.can and not q.said


def test_a_thin_beam_that_sticks_out_bends():
    load = shape((-5, 5, -4, 4, 0, 3), tonnes=200)
    plan, sups = ready(load)
    b = max((q for q in sups if q.kind == "cross"), key=lambda q: q.share)
    strong = b.can
    b.set["section"] = "HEB 200"
    again(load, plan, sups)
    assert b.can < strong and (b.piece.size["high"], b.piece.size["wide"]) == (.2, .2)
    b.set = {"body": "concrete"}
    again(load, plan, sups)
    assert b.can < strong


def test_a_cradle_stands_anywhere_under_a_drum_and_a_saddle_on_a_beam():
    load = drum()
    plan, sups = ready(load)
    q = next(q for q in sups if q.kind == "saddle")
    for kind in ("cradle", "saddle"):
        E.convert(q, kind)
        for x in (-4.5, -3.5, -2.0):
            moved(q, plan.at[0] + x, .4)
            again(load, plan, sups)
            assert q.kind == kind and not q.said and abs(q.piece.size["r"] - 1.8) < .03 and abs(q.piece.at[1] - plan.at[1]) < .03, (kind, x, q.piece, q.said)
    E.convert(q, "stool")
    again(load, plan, sups)
    assert q.kind == "stool" and abs(gap(load, plan, q)) < .02


def test_his_own_stay_and_automatic_again_brings_the_others_back():
    load = shape(FLAT, tonnes=120)
    plan, sups = ready(load)
    q = next(q for q in sups if q.kind == "stool")
    home = q.home
    moved(q, q.piece.at[0], q.piece.at[1] + (.7 if q.piece.at[1] < 0 else -.7))
    q.mine, q.set = True, {"body": "blocks", "wide": .7}
    gone = [next(o.home for o in sups if o.kind == "stool" and o is not q)]
    new = S.plan(load, S.transporter(load.long, load.wide, load.high, load.tonnes, "normal", 12), plan.style, place=plan.at)
    got = E.merge(new.pieces, [q], gone, new.at)
    assert sum(o is q for o in got) == 1 and q.set == {"body": "blocks", "wide": .7}
    for h in (home, *gone):                                           # neither the one he moved nor the one he took away comes back there
        assert not any(o.kind == "stool" and not o.mine and math.dist(o.home[1:], h[1:]) < .3 for o in got)
    assert not any(a is not b and a.kind == b.kind == "stool" and E.overlaps(a.piece, b.piece) for a in got for b in got)
    assert E.automatic(q, plan.at) and not q.mine and not q.set and math.dist(q.piece.at[:2], (home[1] + plan.at[0], home[2] + plan.at[1])) < 1e-6
    own = E.Sup(S.Piece("stool", (0, 0, 1.5), {"high": .3, "d": .4}), True, {"wide": .8})
    assert not E.automatic(own, plan.at) and own.mine and not own.set, "one he added himself has no place to go back to"


def test_two_beams_carry_what_stands_on_them():
    load = of("ship_section")
    plan, sups = ready(load)
    beams = [q for q in sups if q.kind == "cross"]
    assert sum(len(E.riders(sups, b)) for b in beams) == sum(q.kind == "stool" for q in sups)
    assert abs(sum(b.share for b in beams) - load.tonnes) < .02 * load.tonnes


@pytest.mark.parametrize("body", list(M.BODIES))
def test_every_material_is_drawn_and_weighs(body):
    size = {"stool": dict(high=.9, d=.5, dx=.8, sx=.05, sy=0., lean=0., tube=False), "cross": dict(long=4, high=.5, wide=.5, wood=.03), "along": dict(long=4, high=.4, wide=.3, wood=.03),
            "saddle": dict(r=2, up=2.6, long=1.2, wide=3, wood=.03), "cradle": dict(r=1.2, up=1.4, long=.5, wide=2, wood=.03, base=.1), "trestle": dict(high=1.2, wide=.8, long=.8),
            "tower": dict(high=3, tonnes=127, sx=0, sy=0)}
    b = M.BODIES[body]
    assert b.kg_from and b.press_from
    for kind in b.kinds:
        for top in M.TOPS:
            p = S.Piece(kind, (0, 0, 0), {**size[kind], "body": body, "top": top})
            parts = SS.draw(p, "near")
            V = np.concatenate([q.V for q in parts])
            assert {q.mat for q in parts} <= set(looks.KEYS) and np.isfinite(V).all() and V[:, 2].min() > -.02
            high = p.size.get("high", 0) + (p.size.get("wood", 0) if kind in E.BEAMS else 0)
            if high:
                assert abs(V[:, 2].max() - high) < (.06 if kind in E.BEAMS and body in M.METAL else .03), (kind, top, V[:, 2].max())      # (a beam's eyes)
            assert M.weight(p) > 0
            if kind in E.HOLDS:
                assert 0 < M.carries(p)[0] < 1e4


def test_heavier_materials_weigh_more():
    w = {b: M.weight(S.Piece("stool", (0, 0, 0), {"high": .8, "d": .6, "body": b})) for b in M.BODIES}
    assert w["soft"] < w["hard"] < w["mats"] < w["concrete"] and abs(w["concrete"] - .6 * .6 * .8 * 2.4) < 1e-6
    p = S.Piece("cross", (0, 0, 0), {"long": 10.0, "high": .3, "wide": .3, "web": .011, "fl": .019, "wood": .03})
    assert abs(M.steel_area(p) * 7850 - 114) < 5, "an HEB 300 weighs 117 kg a metre"
