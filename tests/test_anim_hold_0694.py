"""Task 0694 (review 0667 anim #12): Take apart · hold · back keeps its hold only while the take-apart keeps its length
– Put together starts at a set time. Made longer (its time per part), the take-apart's end passes Put together's start:
the step's box now says so in a red line with the start that gives the hold back, and the button's message says how
the hold is made. Before, nothing said it. Spindle unit, Blender as a Python module."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, ops_import, sequence, ui_motion, xviews  # noqa: E402
from fresing_render.core import anim_presets as P  # noqa: E402

SEQ = os.path.join(os.path.dirname(__file__), "data", "test_sequence.step")
UNIT = "SPINDLE.UNIT"


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def test_a_longer_take_apart_says_the_hold_is_gone():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    sc = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=SEQ, quality="draft") == {"FINISHED"}
    unit = next(o for o in sc.objects if o.get("fr_name") == UNIT)
    for x in sc.objects:
        x.select_set(False)
    unit.select_set(True)
    bpy.context.view_layer.objects.active = unit
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    assert bpy.ops.fresing.anim_ready("EXEC_DEFAULT", preset=P.APART) == {"FINISHED"}
    a = animation.active(sc)
    apart, back = a.blocks
    assert ui_motion.hold_problem(a, back) == ""                       # as made: 2 s apart
    assert ui_motion.hold_problem(a, apart) == ""

    apart.seq_part_time *= 3.0                                         # the user makes the take-apart slower
    sequence.sync_duration(apart)
    animation.resolve_times(a)
    end = animation.block_end(apart)
    assert back.start < end                                            # Put together now starts while parts fly out
    said = ui_motion.hold_problem(a, back)
    assert said.startswith(f"Starts at {back.start:.1f} s, before '{animation.block_label(apart)}' above ends "
                           f"({end:.1f} s)")
    assert f"Set Starts to {end + P.HOLD:.1f} s" in said

    back.start = round(end + P.HOLD, 3)                                # as the line says
    assert ui_motion.hold_problem(a, back) == ""
    back.enabled = True
    apart.enabled = False                                              # switched off: nothing to collide with
    back.start = 0.5
    assert ui_motion.hold_problem(a, back) == ""


def test_the_message_says_how_the_hold_is_made(capfd):
    capfd.readouterr()
    assert bpy.ops.fresing.anim_ready("EXEC_DEFAULT", preset=P.APART) == {"FINISHED"}
    out = capfd.readouterr()
    said = out.out + out.err
    assert "2 s after the take-apart" in said and "move Put together's start too" in said, said
