"""The goods wagons (task 0905c2): real sizes, writing that lies on the metal, three levels with one outline, what their choices change."""
from __future__ import annotations

import numpy as np
import pytest

pytest.importorskip("bpy")

import wagon_measure as W                                                              # noqa: E402
from fresing_render.core import vehicles as V                                          # noqa: E402
from fresing_render.core.vehicles import modular, train_frame as F                     # noqa: E402


def pieces(sort, **choices):
    sp = V.new(F.module("start", sort).kind, design=f"rail_{sort}")
    sp = V.change(sp, **choices) if choices else sp
    return F.FRAME.layout(sp[0] if isinstance(sp, tuple) else sp).pieces()


def body(sort, level="near", **choices):
    p = next(q for q in pieces(sort, **choices) if q.module.role == "body")
    return modular.model_of(p, level, False, F.BUDGET)


def named(m, *names):
    return [q for q in m.parts if q.name in names]


@pytest.mark.parametrize("sort", sorted(W.REAL))
def test_it_has_the_real_one_s_sizes(sort):
    wrong = [r[:4] for r in W.sizes(sort) if not r[5]]
    assert not wrong


@pytest.mark.parametrize("sort", W.SORTS)
def test_its_mark_its_number_and_all_text_lie_on_the_metal(sort):
    """The owner saw the mark stand upright on the hopper's leaning flap (28 Dec 2026)."""
    assert W.ink_off(sort) == []


@pytest.mark.parametrize("sort", W.SORTS)
def test_no_broken_shape_and_one_outline_at_the_three_levels(sort):
    for p in pieces(sort):
        if p.module.id not in (*W.MINE, "logs", "pipes", "plates", "coil", "machine", "single", "goods_three"):
            continue
        was = None
        for level in ("close", "near", "light"):
            m = modular.model_of(p, level, False, F.BUDGET)
            Q = np.concatenate([q.V for q in m.parts])
            assert np.isfinite(Q).all() and all(np.isfinite(q.N).all() and len(q.T) and q.T.max() < len(q.V) for q in m.parts), (p.module.id, level)
            box = np.concatenate([Q.min(0), Q.max(0)])
            assert was is None or np.abs(box - was).max() < (.16 if level == "near" else .55), (p.module.id, level, (box - was).round(2))
            was = box if was is None else was


@pytest.mark.parametrize("inside, plate", [("petrol", True), ("gas", True), ("food", False)])
def test_what_is_in_a_tank_says_its_orange_plate(inside, plate):
    m = body("tank", "close", body_inside=inside)
    assert len(named(m, "DANGER PLATE")) == (2 if plate else 0) and bool(named(m, "DANGER SIGN")) == plate


def test_the_choices_change_what_one_sees():
    assert named(body("tank_gas"), "SUN SHIELD") and named(body("tank_gas"), "TANK LINE") and not named(body("tank"), "SUN SHIELD", "TANK LINE")
    assert named(body("tank"), "END LADDER") and named(body("tank", body_walk="side"), "SIDE LADDER")
    looks = {g: {q.mat for q in named(body("open", body_goods=g), "HEAP")} for g in ("coal", "sand", "scrap")}
    assert looks["coal"] == {"coal"} and looks["sand"] == {"sand"} and "rust" in looks["scrap"]
    assert not named(body("open", body_doors="none"), "DOOR LEAF") and len(named(body("open"), "DOOR LEAF")) >= 8
    assert named(body("coils", body_hoods="front"), "STEEL COIL") and not named(body("coils"), "STEEL COIL")
    assert not named(body("coils", body_hoods="front", body_coils="no"), "STEEL COIL")
    assert named(body("flat_stakes"), "STAKE") and max(q.V[:, 2].max() for q in named(body("flat_stakes"), "STAKE")) > 2.4
    assert max(q.V[:, 2].max() for q in named(body("flat_six"), "STAKE")) < 1.3                  # laid down along the floor's edge


def test_a_load_lies_between_the_stakes():
    for sort in ("flat_stakes", "timber"):
        ps = pieces(sort)
        stakes = [q for q in body(sort).parts if q.name == "STAKE"]
        inner = min(np.abs(q.V[:, 1]).min() for q in stakes)
        for p in ps:
            if p.module.role == "load":
                half = max(np.abs(q.V[:, 1]).max() for q in modular.model_of(p, "near", False, F.BUDGET).parts)
                assert half < inner + .002, (sort, p.module.id, half, inner)


def test_no_log_lies_in_another():
    from fresing_render.core.vehicles.trains import goods
    rows = goods.pile(2.4, 2.2, .30, 40)
    assert len(rows) > 25 and max(z + r for _y, z, r in rows) <= 2.2 and max(abs(y) + r for y, _z, r in rows) <= 1.2 + 1e-6
    for i, (y, z, r) in enumerate(rows):
        for y1, z1, r1 in rows[:i]:
            assert np.hypot(y - y1, z - z1) > r + r1 - 1e-6


def test_a_mark_on_a_coarse_round_barrel_is_not_cut_by_its_edges():
    """On the Normal shape the barrel's edges stood through the mark (28 Dec 2026)."""
    from fresing_render.blender import vehicles as B
    ang = np.linspace(-np.pi / 2, np.pi / 2, 19)                                                    # half a barrel of 36 sides
    z = np.linspace(-.21, .53, 33)
    skin = np.repeat(np.interp(z, 1.45 * np.sin(ang), 1.45 * np.cos(ang))[:, None], 49, 1)
    g = B.over(skin, 2, 4) + .002
    laid = np.stack([np.interp(z, z[::4], g[:, i]) for i in range(g.shape[1])], 1)
    assert (laid - skin[:, ::2]).min() > .0015 and (laid - skin[:, ::2]).max() < .016
    plain = np.stack([np.interp(z, z[::4], skin[::4, i]) for i in range(g.shape[1])], 1)
    assert (plain - skin[:, ::2]).min() < -.002                                                     # without it: the edges come through
