"""1044b – a crane and carrier in one STEP. Work through the same buttons as the picker."""
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from test_deck_cranes import new, registered  # noqa: E402,F401
from fresing_render.blender import build, cable_lift, joints, lifting, print_model  # noqa: E402


def model():
    scene = new(os.path.join(os.path.dirname(__file__), "data", "test_print_crane.step"))
    return scene, {o.get(build.PROP_NAME): o for o in scene.objects}


def test_one_hook_identifies_the_chain(tmp_path):
    scene, parts = model()
    print_model.set_up_test_model(scene)
    assert bpy.ops.fresing.crane_from_hook(hook=parts["HOOK"].name, library=str(tmp_path)) == {"FINISHED"}
    c = cable_lift.crane_at(scene, parts["HOOK"])
    assert c.in_ship and c.root == build.model_root_of(parts["HOOK"])
    assert not lifting.charts_of(c)
    assert lifting.rig_of(c).role["second"] == "Boom bend"
    assert not cable_lift.lifting_root(scene, parts["CRAWLER FRAME"])
    for role, value in (("luff", 0.4), ("knuckle", -0.5), ("hoist", 0.5)):
        j = next(j for j in lifting.own_joints(scene, c) if j.role == role)
        joints.set_value(j, value)
        bpy.context.view_layer.update()
        assert np.linalg.norm(lifting.hook_world(scene, c) - lifting._hook_block_world(scene, c)) < 0.0001


def test_folding_groups_make_their_hook_and_rope(tmp_path):
    scene, parts = model()
    groups = ["HOUSE.ASM", "LOWER BOOM.ASM", "UPPER BOOM.ASM", "HOOK.ASM"]
    assert bpy.ops.fresing.crane_fold(groups="|".join(parts[n].name for n in groups),
                                     rope=parts["HOOK ROPE"].name, library=str(tmp_path)) == {"FINISHED"}
    c = cable_lift.crane_at(scene, parts["HOOK"])
    assert len(c.rope_objects)
    assert {"slew", "luff", "knuckle", "hoist", "swing"} <= {j.role for j in lifting.own_joints(scene, c)}


def test_wrong_rope_creates_nothing(tmp_path):
    scene, parts = model()
    groups = ["HOUSE.ASM", "LOWER BOOM.ASM", "UPPER BOOM.ASM", "HOOK.ASM"]
    assert bpy.ops.fresing.crane_fold(groups="|".join(parts[n].name for n in groups),
                                     rope=parts["CRAWLER FRAME"].name, library=str(tmp_path)) == {"CANCELLED"}
    assert not scene.fresing.joints and not list(tmp_path.iterdir())
