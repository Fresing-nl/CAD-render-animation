"""Five individual drawn routes on repeated assemblies and a sixth in the next revision."""

SECS = 42      # until a run has recorded it (task 1022)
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


def lanes(folder, count, revision=None):
    model = G.Asm("Machine")
    if revision is not None:
        add_machine(model, revision)
    lane = G.Asm("Lane")
    lane.add(G.Part("Left", G.box(0, 0, 0, 100, 100, 100)))
    lane.add(G.Part("Right", G.box(2000, 0, 0, 100, 100, 100)))
    lane.add(G.Part("Pulley" if revision and revision >= 2 else "Roller", G.cyl(150, 100, (1000, 0, 150), (0, 1, 0))))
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


def add_machine(model, rev):
    """Millimetres. Independent shaft on a longer frame, arm with two chain wheels and a cylinder."""
    y = (0, 1, 0)
    x = 2000 if rev else 1500
    model.add(G.Part("Frame", G.box(0, 3000, 850, x + 250, 1400, 100)))
    model.add(G.Part("Shaft", G.cyl(80 if rev < 2 else 115, 200, (x, 3100, 1100), y)))
    for i in range(2):
        model.add(G.Part(f"Block {i}", G.box(0, 3000 + 1000*i, 0, 4000, 450, 800)))
    arm = G.Asm("Arm")
    arm.add(G.Part("Pivot", G.cyl(60, 300, (0, 3800, 2000), y)))
    arm.add(G.Part("Arm plate", G.box(0, 3800, 1900, 2500, 50, 200)))
    arm.add(G.Part("Head", G.cyl(300, 180, (0, 3900, 2000), y)))
    arm.add(G.Part("Nose", G.cyl(250 if rev < 2 else 280, 180, (2500, 3900, 2000), y)))
    arm.add(G.Part("Eye", G.cyl(30, 200, (2000, 4000, 2000), y)))
    model.add(arm)
    model.add(G.Part("Base", G.cyl(30, 200, (1000, 4000, 1000), y)))
    model.add(G.Part("Barrel", G.cyl(60, 800, (1000, 4100, 1000), (1, 0, 1))))
    model.add(G.Part("Rod", G.cyl(30, 750, (1470, 4100, 1470), (1, 0, 1))))
    if rev >= 1:
        model.add(G.Part("Cover", G.box(0, 3400, 1000, 200, 300, 40)))
    if rev < 3:
        model.add(G.Part("Bracket", G.box(0, 3300, 1200, 50, 175, 70)))


def test_three_revisions(scene, tmp_path):
    from fresing_render.blender import cylinders, joints, paths, tracks, update_losses
    s = scene.fresing
    root = build.build(lanes(tmp_path / "r0", 5, 0))
    s.model_count = 1

    def ob(name):
        return next(o for o in scene.objects if o.get(build.PROP_NAME) == name)

    def pin(name):
        o = ob(name)
        polygon = o.data.polygons[o.data["fr_axis_faces"][0]]
        p, d, _ = joints.axis_from_hit(o, polygon.index, o.matrix_world @ polygon.center, polygon.normal)
        return p, d, o

    wire(scene)
    for name, ref in [("Shaft", "Shaft"), ("Arm", "Pivot")]:
        p, d, obj = pin(ref)
        joints.create(scene, "ROTATE", [ob(name)], p, d, name=name, ref=obj)
    cylinders.create(scene, [ob("Barrel")], [ob("Rod")], pin("Base"), pin("Eye"), name="Raise")
    for i in range(2):
        assert bpy.ops.fresing.track_make(block=ob(f"Block {i}").name) == {"FINISHED"}
    assert bpy.ops.fresing.digging_chain_make(wheels=ob("Head").name + ";" + ob("Nose").name) == {"FINISHED"}
    wanted = {j.name for j in s.joints}
    for rev in range(1, 4):
        folder = lanes(tmp_path / f"r{rev}", 5, rev)
        preview = update_losses.preview(scene, root, folder)
        assert preview.motion
        root = reimport.update_model(bpy.context, root, folder)["root"]
        assert {j.name for j in s.joints} == wanted, [n.text for n in s.report_notes]
        assert len(s.tracks) == 3 and all(t.run and tracks.status(scene, t)[1] == "OK" for t in s.tracks)
        assert len(s.cylinders) == 1 and len(s.cables) == 5
        for c in s.cables:
            assert not paths.broken(scene, c)
            assert ("Pulley" if rev >= 2 else "Roller") in json.loads(c[paths.ROUTE])["wheels"][0]["uid"]
        for j in s.joints:
            lead = joints.leader(scene, j) or j
            centre = None
            if j.kind == "ROTATE":
                part = ob("Pivot") if j.name == "Arm" else joints.members(j)[0]
                local = Vector(tracks.wheel_axis(part)[0])
                centre = part.matrix_world @ local
            joints.set_value(lead, .12)
            bpy.context.view_layer.update()
            bpy.context.view_layer.update()
            if centre is not None:
                assert (part.matrix_world @ local - centre).length < .0001, (rev, j.name)
            joints.set_value(lead, 0)
            bpy.context.view_layer.update()
            bpy.context.view_layer.update()
