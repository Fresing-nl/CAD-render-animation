"""Task 0737 without Blender: how large a look's picture is, how sharp, where it lands, and that it meets itself."""

import ast
from pathlib import Path

import numpy as np
import pytest

from fresing_render.core import web3d as core
from fresing_render.core import web3d_size as ws
from fresing_render.core import workshop_looks as WL

EVERY = [*WL.LOOKS, *WL.FIXED.values(), *WL.YARD.values()]
BOXES = [(0, 0, 16, 6), (0, 0, 3, 2.5), (-4.1, 0, 60, 8.3), (0.2, 0.1, 120, 80), (0, 0, 0.3, 0.2)]


def rules():
    for lk in EVERY:
        for recipe in {lk.recipe, WL.ROOF_RECIPES.get(lk.recipe, lk.recipe)}:
            r = ws.workshop_rule(recipe, lk.id, lk.numbers)
            if r is not None:
                yield f"{lk.id}:{recipe}", r


def test_every_structured_look_has_a_rule_and_plain_paint_has_none():
    names = {n.partition(":")[0] for n, _ in rules()}
    assert {"brick", "block", "sandwich", "trapezoid", "corrugated", "concrete_panel", "timber", "concrete", "bitumen",
            "fibre_cement", "roller_slats", "sectional_panels", "tread", "marking_yellow", "yard_concrete"} <= names
    assert not {"frame", "hardware", "steel", "handrail", "glass_clear", "gutter"} & names


NEW_0820B = {"cassette", "cassette_mix", "perforated", "standing_seam", "larch", "plaster", "brick_painted",
             "cast_concrete", "half_paint", "brick_white", "roof_tiles", "roof_green", "roof_solar", "floor_tiles",
             "wood_blocks", "door_timber"}


def test_the_looks_of_0820b_have_a_rule():
    have = {n.partition(":")[0] for n, _ in rules()}
    assert NEW_0820B <= have, sorted(NEW_0820B - have)


def test_every_recipe_has_a_rule_or_a_line_that_says_why_not():
    """Task 0881c: a recipe added later without a size on the page (or a reason) fails here. The recipes are read from
    the sources of blender/maker_looks*.py (no Blender needed)."""
    recipes = set()
    for f in sorted((Path(__file__).parent.parent / "fresing_render" / "blender").glob("maker_looks*.py")):
        for node in ast.parse(f.read_text()).body:
            if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "RECIPES" for t in node.targets):
                recipes |= {k.value for k in node.value.keys}
    assert {"brick", "solar", "powder"} <= recipes
    missing = []
    for r in sorted(recipes - set(ws.NO_SIZE)):
        own = [lk for lk in EVERY if lk.recipe == r or WL.ROOF_RECIPES.get(lk.recipe) == r]
        if not own or any(ws.workshop_rule(r, lk.id, lk.numbers) is None for lk in own):
            missing.append(r)
    assert not missing, missing
    assert set(ws.NO_SIZE) <= recipes


@pytest.mark.parametrize("size", [512, 1024, 2048])
def test_tiles_are_sharp_enough_small_enough_and_whole_steps(size):
    for name, r in rules():
        for box in BOXES:
            t = ws.plan(r, box, size)
            assert max(t.w, t.h) <= ws.MAX_SIDE, (name, box, t)
            assert t.w * t.h <= 1.06 * size * size, (name, box, t)                      # never more pixels than before
            for unit, p, once in ((r.unit_u, t.pu, t.whole), (r.unit_v, t.pv, t.clamp_v)):
                if unit > 0 and not once:
                    assert p / unit == pytest.approx(round(p / unit), abs=1e-6), (name, box, t)
            if t.whole:
                assert t.ppm >= 0.97 * ws.NEED_WHOLE, (name, box, t)
            if t.clamp_v:                                                             # drawn once: the faces fit in it
                assert t.v0 <= box[1] + 1e-6 and t.v0 + t.pv >= box[3] - 1e-6, (name, box, t)
            elif size >= 1024 and r.unit_u <= 6.0:
                assert t.ppm >= 0.9 * min(r.need, size / max(r.unit_u, r.unit_v, 1e-6)), (name, box, t)


def test_a_repeating_tile_meets_itself():
    rnd = np.random.default_rng(1)
    t = ws.Tile(4.0, 2.0, 128, 64, eu=16, ev=8)
    y, x = np.mgrid[0:72, 0:144]
    a = (np.sin(x / 40.0) + np.cos(y / 30.0) + 0.001 * rnd.random((72, 144)))[..., None].astype(np.float32)
    b = ws.join_edges(a, t)
    assert b.shape == (64, 128, 1)
    step = np.abs(np.diff(b[..., 0], axis=1)).max()
    assert np.abs(b[:, 0, 0] - b[:, -1, 0]).max() < 2.5 * step
    assert np.abs(b[0, :, 0] - b[-1, :, 0]).max() < 2.5 * np.abs(np.diff(b[..., 0], axis=0)).max()
    assert np.array_equal(b[8:, 16:], a[8:64, 16:128])                                  # the rest is as baked


def test_a_whole_tile_is_left_alone():
    a = np.random.default_rng(2).random((32, 32, 4)).astype(np.float32)
    assert np.array_equal(ws.join_edges(a, ws.Tile(1, 1, 32, 32)), a)


@pytest.mark.parametrize("t", [ws.Tile(2.0, 3.0, 64, 96, 1.0, 0.5), ws.Tile(4.0, 6.0, 64, 96, 0.0, 0.25, clamp_v=True),
                               ws.Tile(16.0, 12.0, 64, 48, -3.0, -2.0, clamp_v=True, whole=True)])
def test_the_transform_puts_a_spot_on_its_place_in_the_picture(t):
    tr = t.transform()["KHR_texture_transform"]
    for u, v in ((t.u0, t.v0), (t.u0 + 0.3 * t.pu, t.v0 + 0.8 * t.pv)):
        gl = np.array([u / core.TILE_M, 1.0 - v / core.TILE_M]) * core.UV_Q          # as Gltf.mesh stores it
        x, y = gl * tr["scale"] + tr["offset"]
        want = ((u - t.u0) / t.pu, 1.0 - (v - t.v0) / t.pv)                          # glTF: v = 0 is the picture's top
        assert (x - want[0]) % 1.0 == pytest.approx(0, abs=1e-6) or (x - want[0]) % 1.0 == pytest.approx(1, abs=1e-6)
        if t.clamp_v:
            assert y == pytest.approx(want[1], abs=1e-6)
        else:
            assert (y - want[1] + 0.5) % 1.0 == pytest.approx(0.5, abs=1e-6)


def test_a_picture_material_is_whole_pictures():
    assert ws.picture_tile(0.13, 512).pu == pytest.approx(0.26)
    t = ws.picture_tile(1.0, 1024)
    assert (t.pu, t.w, t.eu) == (1.0, 1024, 0)
    assert ws.picture_tile(15.0, 512).w == 1440 and ws.picture_tile(100.0, 512).w == 2048
    assert ws.picture_tile(15.0, 512, most=512).w == 512                                # a pack look keeps its cap
