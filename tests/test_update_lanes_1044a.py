"""Five individual drawn routes on repeated assemblies and a sixth in the next revision."""
import json

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, reimport  # noqa: E402
from fresing_render.demo_model import geom as G  # noqa: E402
from fresing_render.importer import step_reader  # noqa: E402


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield bpy.context.scene
    fresing_render.unregister()


def lanes(folder, count):
    model = G.Asm("Machine")
    lane = G.Asm("Lane")
    lane.add(G.Part("Left", G.box(0, 0, 0, 100, 100, 100)))
    lane.add(G.Part("Right", G.box(2000, 0, 0, 100, 100, 100)))
    lane.add(G.Part("Roller", G.cyl(150, 100, (1000, 0, 150), (0, 1, 0))))
    for i in range(count):
        m = np.eye(4)
        m[1, 3] = 500 * i
        model.add(lane, m)
    path = str(folder) + ".step"
    G.write_step(model, path)
    step_reader.read_step(path, str(folder), quality="draft", workers=0)
    return str(folder)


def wire(scene):
    from fresing_render.blender import drawn, paths
    bpy.context.view_layer.update()
    for i, lane in enumerate(sorted((o for o in scene.objects if o.get(build.PROP_NAME) == "Lane"),
                                    key=lambda o: o.matrix_world.translation.y)):
        a, b, wheel = sorted(lane.children, key=lambda o: o.get(build.PROP_NAME))
        def spot(ob, direction):
            poly = next(f for f in ob.data.polygons if f.normal.x * direction > .99)
            return drawn.spot(ob, poly.index, ob.matrix_world @ poly.center, poly.normal)
        hit = wheel.matrix_world @ Vector((1, .05, .3))
        paths.draw_cable(scene, spot(a, 1), [(wheel, hit, False)], spot(b, -1), name=f"Line {i+1}", diameter=.012)
    assert len(scene.fresing.cables) == 5


def test_one_more_lane(scene, tmp_path):
    from fresing_render.blender import update_losses, update_motion, paths
    root = build.build(lanes(tmp_path / "five", 5))
    wire(scene)
    b = lanes(tmp_path / "six", 6)
    before = update_losses.preview(scene, root, b)
    assert len(before.lanes) == 1
    reimport.update_model(bpy.context, root, b)
    assert len(scene.fresing.cables) == 5
    assert len(update_motion.report(scene)["lanes"]) == 1
    assert bpy.ops.fresing.route_new_lane() == {"FINISHED"}
    assert len(scene.fresing.cables) == 6
    cable = scene.fresing.cables[-1]
    assert cable.diameter == pytest.approx(.012, abs=.0001)
    assert all("#6/" in p["uid"] for p in (json.loads(cable[paths.ROUTE])["start"], json.loads(cable[paths.ROUTE])["end"]))
    assert bpy.ops.fresing.route_new_lane() == {"CANCELLED"}
