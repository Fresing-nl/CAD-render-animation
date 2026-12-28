"""Reach there (task 0894h): the pump in a project brings the end of its hose to the 3D cursor."""
import math

import bpy
import numpy as np
import pytest
from mathutils import Vector

import fresing_render
from fresing_render.blender import vehicle_pump as VP, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import truck_frame as F
from fresing_render.core.vehicles.bodies import concrete_pump as CP, pump_arm as PA, pump_reach as R


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def pump(app):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sp = V.change(V.new("truck", design="truck_site"), axles="6x4", cab="day")
    root = B.add(bpy.context.scene, V.change(sp, body="concrete_pump", body_size="24"), (12.0, -7.0, 0.0), math.radians(35))
    bpy.context.view_layer.update()
    bpy.context.view_layer.objects.active = root
    root.select_set(True)
    return root


def hose_end(root):
    lay = F.FRAME.layout(B.spec(root))
    st = CP.of(lay.body_values())
    x, y, z = R.hose_end(st.site, st.pose)
    return root.matrix_world @ Vector((x + lay.body_front - PA.TURRET, y, z))


def test_the_hose_ends_at_the_cursor(pump):
    want = pump.matrix_world @ Vector((-4.0, 9.0, 3.2))
    bpy.context.scene.cursor.location = want
    assert bpy.ops.fresing.veh_pump_reach() == {"FINISHED"}
    assert B.spec(pump)["body_pose"] == "point"
    assert (hose_end(pump) - want).length < .03


def test_what_it_cannot_reach_is_said_and_changes_nothing(pump):
    before = B.spec(pump)
    for at, word in (((0, 40, 1), "Too far"), ((-3, 6, -2), "under the ground"), ((F.FRAME.layout(before).body_front - PA.TURRET, .5, 9), "Too near")):
        with pytest.raises(ValueError, match=word):
            VP.reach(bpy.context.scene, pump, pump.matrix_world @ Vector(at))
    assert B.spec(pump) == before


def test_only_for_a_pump(pump):
    pump.select_set(False)
    bpy.context.view_layer.objects.active = None
    assert not bpy.ops.fresing.veh_pump_reach.poll()


def test_its_logo_moves_with_the_leg_and_the_arm(pump):
    B.change(bpy.context.scene, pump, paint={"scheme": "cab", "c1": "RAL 5005", "c2": "RAL 9016", "kit": "Halmerick", "logo_at": ["side", "boom", "hopper"]})
    logos = [o for o in bpy.data.objects if B.LOGO in o]
    assert len(logos) == 4 + 4 + 1 or len(logos) == 2 + 4 + 1
    assert np.isfinite([c for o in logos for c in o.matrix_world.translation]).all()
