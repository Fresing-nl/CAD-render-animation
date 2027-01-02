"""A pivot belongs to the picked shaft or hole, even on a different part from the mover."""

SECS = 28      # until a run has recorded it (task 1022)
import json
import random

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
import update_models as um  # noqa: E402
from fresing_render.blender import build, joints, reimport  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def revision(folder, x, radius=.05, holes=(.05,), name="Shaft", turn=0):
    """Stored import with round face records like the STEP reader's. Metres."""
    um.write(um.asm("Machine", um.box("Frame", (1 + x, .2, .03)),
                    um.box(name, (2 * radius, 2 * radius, .2), at=(x, 0, .03), turn=turn)), str(folder))
    path = folder / "tree.json"
    tree = json.loads(path.read_text())
    mesh = tree["meshes"][1]
    mesh.update(axes=[[u, .05, 0, 0, 0, 1, radius] for u in holes],
                axis_faces=[v for i in range(len(holes)) for v in (4 + 2 * i, 2, i)],
                axis_radii=[radius] * len(holes), key=repr((radius, holes)))
    path.write_text(json.dumps(tree))
    return str(folder)


def part(scene, name="Shaft"):
    return next(o for o in scene.objects if o.get(build.PROP_NAME) == name)


def start(scene, tmp_path):
    root = build.build(revision(tmp_path / "start", .2))
    bpy.context.view_layer.update()
    shaft = part(scene)
    o, d, desc = joints.axis_from_hit(shaft, 4, shaft.matrix_world @ Vector((.1, .05, .1)), Vector((1, 0, 0)))
    assert "round" in desc
    joints.create(scene, "ROTATE", [shaft], o, d, ref=shaft, name="Spin")
    return root


def check_spin(scene, x, u=.05, name="Shaft"):
    j = joints.find(scene, "Spin")
    joints.set_value(j, 1.2)
    bpy.context.view_layer.update()
    centre = part(scene, name).matrix_world @ Vector((u, .05, .1))
    assert (centre - Vector((x + u, .05, .13))).length < .0001


def test_shaft_keeps_its_centre(scene, tmp_path):
    root = start(scene, tmp_path)
    reimport.update_model(bpy.context, root, revision(tmp_path / "longer", .7))
    check_spin(scene, .7)


@pytest.mark.parametrize("holes", [(), (.02, .08)])
def test_missing_or_ambiguous_round_face_named(scene, tmp_path, holes):
    root = start(scene, tmp_path)
    reimport.update_model(bpy.context, root, revision(tmp_path / "changed", .7, .07, holes))
    assert any("Spin" in n.text and "pick" in n.text.lower() for n in scene.fresing.report_notes)


def test_thirty_changes(scene, tmp_path):
    rng = random.Random(1044)
    root = start(scene, tmp_path)
    for i in range(30):
        x, u = rng.uniform(.1, 2), rng.uniform(.04, .08)
        folder = revision(tmp_path / str(i), x, rng.uniform(.05, .09), (u,))
        root = reimport.update_model(bpy.context, root, folder)["root"]
        check_spin(scene, x, u)


def test_before_after_and_reopen(scene, tmp_path):
    from fresing_render.blender import update_losses
    root = start(scene, tmp_path)
    b = revision(tmp_path / "longer", .7)
    before = update_losses.preview(scene, root, b)
    assert "moved along" in str(before.motion) and "Spin" in str(before.motion)
    root = reimport.update_model(bpy.context, root, b)["root"]
    assert "moved along" in scene["fr_update_motion"]
    title = scene.fresing.report_title
    assert bpy.ops.fresing.report_clear() == {"FINISHED"}
    assert not scene.fresing.report_title
    assert bpy.ops.fresing.report_clear(reopen=True) == {"FINISHED"}
    assert scene.fresing.report_title == title
    c = revision(tmp_path / "missing", .8, .06, ())
    before = update_losses.preview(scene, root, c)
    assert "Spin" in str(before.motion) and "pick" in str(before.motion).lower()
    reimport.update_model(bpy.context, root, c)
    assert "look at this" in scene["fr_update_motion"]


def test_changed_lifting_point_and_label_are_called_out(scene, tmp_path):
    from fresing_render.blender import update_losses, update_motion
    root = start(scene, tmp_path)
    load = scene.fresing.lifting.loads.add()
    point = load.points.add()
    point.obj = part(scene)
    point.co = (.05, .05, .2)
    label = scene.fresing.callouts.add()
    label.part = part(scene)
    label.text = "Pin"
    measure = scene.fresing_measure.items.add()
    measure.name = "Diameter"
    measure.picks.add().part = part(scene)
    from fresing_render.blender import cameras
    camera = cameras.add_camera(scene, name="Detail")
    cameras.set_focus(camera, scene, part(scene), (.25, .05, .13))
    step = scene.fresing.animations.add().blocks.add()
    step.aim_uid = part(scene)[build.PROP_UID]
    b = revision(tmp_path / "larger", .7, .07)
    before = update_losses.preview(scene, root, b)
    for kind in ("Lift point", "Label", "Measurement", "Camera", "Step"):
        assert any(r[0] == kind and r[2] == "look at this" for r in before.motion)
    reimport.update_model(bpy.context, root, b)
    for kind in ("Lift point", "Label", "Measurement", "Camera", "Step"):
        assert any(r[0] == kind and r[2] == "look at this" for r in update_motion.report(scene)["rows"])


def test_picked_flat_slide_and_rollback(scene, tmp_path, monkeypatch):
    from fresing_render.blender import update_losses, update_motion
    root = build.build(revision(tmp_path / "start", .2))
    bpy.context.view_layer.update()
    shaft = part(scene)
    o, d, _ = joints.axis_from_hit(shaft, 10, shaft.matrix_world @ Vector((.1, .05, .1)), Vector((1, 0, 0)))
    joints.create(scene, "SLIDE", [shaft], o, d, ref=shaft, name="Feed")
    b = revision(tmp_path / "next", .7)
    assert update_losses.preview(scene, root, b).motion[0][2] == "moved along"
    with monkeypatch.context() as m:
        def fail(*args):
            raise RuntimeError("after rebuilding")
        m.setattr(reimport, "_lost_notes", fail)
        with pytest.raises(reimport.UpdateFailed, match="as it was before"):
            reimport.update_model(bpy.context, root, b)
    assert joints.axis_world(joints.find(scene, "Feed"))[0].x == pytest.approx(.3)
    root = reimport.update_model(bpy.context, root, b)["root"]
    j = joints.find(scene, "Feed")
    assert joints.axis_world(j)[0].x == pytest.approx(.8)
    reimport.update_model(bpy.context, root, revision(tmp_path / "wide", .7, .07))
    assert joints.find(scene, "Feed").motion.get(update_motion.CHECK)


def test_flipping_preserves_the_pick(scene, tmp_path):
    from fresing_render.blender import update_motion
    start(scene, tmp_path)
    j = joints.find(scene, "Spin")
    joints.flip(scene, j)
    assert j.motion.get(update_motion.PICK) == part(scene)[build.PROP_UID]


def test_both_copies_report_the_move_once(scene, tmp_path):
    from fresing_render.blender import copy, update_losses, update_motion
    root = start(scene, tmp_path)
    copy.paste(scene, [root])
    b = revision(tmp_path / "longer", .7)
    before = update_losses.preview(scene, root, b)
    reimport.update_model(bpy.context, root, b)
    for rows in (before.motion, update_motion.report(scene)["rows"]):
        assert sorted((r[1], r[2]) for r in rows if r[0] == "Joint") == [
            ("Spin", "moved along"), ("Spin (2)", "moved along")]
