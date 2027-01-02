"""Task 0905h: a camera inside a metro car or a tram, and the car's inside with it – made for that one car, gone again at Automatic."""

SECS = 63      # until a run has recorded it (task 1022)
import json

import bpy
import pytest

import fresing_render
from fresing_render.blender import ops_vehicles as O, vehicle_inside as VI, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import spec as SP


@pytest.fixture(scope="module", autouse=True)
def app(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    was, B.FOLDER[0] = B.FOLDER[0], str(tmp_path_factory.mktemp("shapes"))
    yield
    B.FOLDER[0] = was
    fresing_render.unregister()


def new(design, **kw):
    return V.new(V.design(design).kind, design=design, seed=2, **kw)


def shown(scene, root) -> int:
    B.set_level(root, "NEAR")
    bpy.context.view_layer.update()
    return sum(len(i.object.data.polygons) for i in bpy.context.evaluated_depsgraph_get().object_instances if i.is_instance and i.object.type == "MESH")


def test_the_camera_takes_a_seat_and_the_car_gets_its_inside():
    scene = bpy.context.scene
    root = B.add(scene, new("rail_tram_short", body_people="none"), (3.0, 5.0, 0.0), 1.2, name="Tram")
    text, usual = root[B.TEXT], shown(scene, root)
    eyes = VI.places(root)
    assert [e.id for e in eyes] and len({e.id for e in eyes}) == len(eyes)
    cam = VI.add_camera(scene, root, eyes[0])
    B.change(scene, root, quality=SP.FULL)
    full = shown(scene, root)
    assert full > usual + 100_000 and scene.camera == cam and cam.parent == root
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    at = cam.matrix_world.translation.copy()
    for way in ((0, 0, 1), (0, 0, -1), (0, 1, 0), (0, -1, 0)):                    # something of the car on every side of it
        d = (root.matrix_world.to_3x3() @ __import__("mathutils").Vector(way))
        hit, loc, *_ = scene.ray_cast(dg, at, d)
        assert hit and (loc - at).length < 3.0, way
    root.location.x += 7.0                                                       # it rides along
    bpy.context.view_layer.update()
    assert abs((cam.matrix_world.translation - at).x - 7.0) < 1e-4
    B.change(scene, root, quality=None)
    assert root[B.TEXT] == text and shown(scene, root) == usual and cam.parent == root


@pytest.mark.parametrize("design", ["rail_metro_end", "rail_metro_mid", "rail_metro_tube", "rail_tram_end", "rail_tram_mid", "rail_tram_short", "rail_tram_old"])
def test_every_car_one_can_ride_in_has_places(design):
    from fresing_render.core.vehicles.trains.saloon.eyes import eyes, plan_of
    sp = new(design)
    assert SP.can_be_full(sp)
    P, piece = plan_of(sp)
    got = eyes(sp)
    assert "end" in {e.id for e in got}
    assert ("cab" in {e.id for e in got}) == (design in ("rail_metro_end", "rail_metro_tube", "rail_tram_end", "rail_tram_old"))
    for e in (e for e in got if e.id != "cab"):
        x, y, z = (a - b for a, b in zip(e.at, piece.at))
        assert abs(x) < P.L - .15 and abs(y) < P.S.half(z) - .15 and P.bed + .9 < z < P.ceiling - .15, e


def test_a_car_without_an_inside_says_so():
    from fresing_render.core.vehicles.trains.saloon.eyes import eyes
    for design in ("rail_regional_mid", "rail_electric"):
        assert not SP.can_be_full(new(design)) and eyes(new(design)) == []
    assert VI.FRESING_OT_veh_inside.bl_idname == "fresing.veh_inside" and O._Selected in VI.FRESING_OT_veh_inside.__mro__
    assert json.loads(SP.write(V.change(new("rail_tram_short"), quality="full")))["quality"] == "full"


def test_the_pc_checks_trial():
    for ob in list(bpy.context.scene.objects):
        bpy.data.objects.remove(ob)
    assert "unchanged" in VI.trial(bpy.context.scene)


def test_the_button_changes_the_car_and_adds_the_camera_together():
    """The camera comes with the inside: not when the change is refused."""
    class Op:
        said = []

        def report(self, kind, text):
            self.said.append(text)
    scene = bpy.context.scene
    root = B.add(scene, new("rail_tram_short"), (30.0, 0.0, 0.0))
    n, eye = len(bpy.data.cameras), VI.places(root)[0]
    got = O._changed(Op(), bpy.context, [(root, SP.change(B.spec(root), quality=SP.FULL))], [], lambda c: VI.add_camera(c.scene, root, eye))
    assert got == {"FINISHED"} or got == {"RUNNING_MODAL"}
    if got == {"FINISHED"}:
        assert len(bpy.data.cameras) == n + 1 and SP.is_full(B.spec(root))
