"""Drum settings and words (task 0492; 0486 F4, F7, F8, F10): the first layer follows the cable's diameter, no radius
below half a diameter, fleet warning 0 = off, the message when a change takes the Build off."""
from __future__ import annotations

import os
import sys

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
bpy = pytest.importorskip("bpy")

import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import paths, spool  # noqa: E402

MODEL = os.path.join(HERE, "data", "test_spool.step")


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("spoolset"))
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="normal") == {"FINISHED"}
    spool.set_up_test_model(sc)
    yield sc
    fresing_render.unregister()


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def test_first_layer_follows_the_diameter(made):
    sc = made
    sp = spool.find(sc, "Drum")
    it = paths.find(sc, "Wire")
    d0 = float(it.diameter)
    barrel = float(sp.barrel)
    assert barrel == pytest.approx(float(sp.r1) - 0.5 * d0, abs=1e-6) and barrel > 0.0
    try:
        for d in (0.03, 0.1, 0.3):
            it.diameter = d
            update()
            sp = spool.find(sc, "Drum")
            assert float(sp.r1) == pytest.approx(barrel + 0.5 * d, abs=1e-5), (d, sp.r1)
        it.diameter = d0
        update()
        assert float(spool.find(sc, "Drum").r1) == pytest.approx(barrel + 0.5 * d0, abs=1e-5)
    finally:
        paths.find(sc, "Wire").diameter = d0


def test_an_old_projects_r1_opens_the_same(made):
    """No barrel stored (a project from before): r1 is read as it is and the barrel worked out from it once."""
    sc = made
    sp = spool.find(sc, "Drum")
    r1 = float(sp.r1)
    sp.barrel = 0.0
    sp.r1_was = 0.0
    spool.changed(sc, sp)
    sp = spool.find(sc, "Drum")
    assert float(sp.r1) == pytest.approx(r1, abs=1e-6)
    assert float(sp.barrel) == pytest.approx(r1 - 0.5 * spool.diameter(sc, sp), abs=1e-6)


def test_a_first_layer_below_half_a_diameter_is_refused(made):
    sc = made
    sp = spool.find(sc, "Drum")
    d = spool.diameter(sc, sp)
    sp.r1 = 0.001
    sp = spool.find(sc, "Drum")
    assert float(sp.r1) == pytest.approx(0.5 * d, abs=1e-6)
    sp.r1 = 0.15 + 0.5 * d             # back to the barrel
    assert not spool.find(sc, "Drum").problem


def test_fleet_warning_zero_is_off(made):
    sc = made
    sp = spool.find(sc, "Drum")
    old = float(sp.fleet_limit)
    try:
        sp.fleet_limit = 0.0
        sp = spool.find(sc, "Drum")
        assert not spool._fleet_over(sp, 0.3, 0.2)
        sp.fleet_limit = 0.02617994
        assert spool._fleet_over(spool.find(sc, "Drum"), 0.3, 0.2)
        assert not spool._fleet_over(spool.find(sc, "Drum"), 1e-9, 0.0)
    finally:
        spool.find(sc, "Drum").fleet_limit = old


def test_read_again_with_a_rope_too_thick_says_so(made):
    sc = made
    it = paths.find(sc, "Wire")
    d0 = float(it.diameter)
    sp = spool.find(sc, "Drum")
    try:
        it.diameter = 0.3
        update()
        with pytest.raises(spool.SpoolError, match="too thick"):
            spool._setup(sc, spool.find(sc, "Drum"), read=True)
    finally:
        paths.find(sc, "Wire").diameter = d0
        update()
        spool._setup(sc, spool.find(sc, "Drum"), read=True)


def test_a_change_that_takes_the_build_off_says_so(made):
    from fresing_render.blender import animation
    sc = made
    a = sc.fresing.animations[spool.TEST_ANIMATION]
    animation.bake(sc, a)
    assert sc.fresing.anim_baked
    sc.fresing.last_message = ""
    sp = spool.find(sc, "Drum")
    old = sp.groove
    sp.groove = "LEBUS" if old == "SPIRAL" else "SPIRAL"
    try:
        assert not sc.fresing.anim_baked
        assert "Build was taken off" in sc.fresing.last_message, sc.fresing.last_message
    finally:
        spool.find(sc, "Drum").groove = old
        animation.clear_keys(sc)


def test_too_thick_shows_in_the_status(made):
    sc = made
    it = paths.find(sc, "Wire")
    d0 = float(it.diameter)
    try:
        it.diameter = 0.3
        update()
        text, icon = spool.status(sc, spool.find(sc, "Drum"))
        assert icon == "ERROR" and "too thick" in text, text
    finally:
        paths.find(sc, "Wire").diameter = d0
        update()
