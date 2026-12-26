"""Task 0803a: the swinging load through the rest of the app – both ways of reading where the rope hangs from, a model
update, the render queue, the web 3D page's Film and sliders. (Undo and redo: ``tools/ui_test_swing_undo.py``.)"""

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, joints, lead_motions, lifting, swing  # noqa: E402
from fresing_render.core import lead_motions as lm  # noqa: E402
from fresing_render.core import web3d as core  # noqa: E402
from fresing_render.core import web3d_env as env  # noqa: E402
from fresing_render.core import web3d_lead as lead  # noqa: E402

CRANE_A = os.path.join(HERE, "data", "test_crane_a.step")
CRANE_B = os.path.join(HERE, "data", "test_crane_b.step")


@pytest.fixture()
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield bpy.context.scene
    swing.FORCE_PASS[0] = False
    fresing_render.unregister()


def test_from_the_keys_as_in_a_pass_through_the_frames(scene):
    """A crane only joints move: its slew, luff, telescope and hoist worked out from their keys give the same swing as
    reading every frame."""
    from swing_scenes import mobile, step
    c, _ld, a, hoist = mobile(scene, "LIVELY")
    pre = lifting.prefix(c)
    luff, tele = joints.find(scene, pre + "Luff"), joints.find(scene, pre + "Telescope")
    step(a, luff, 3.0, 3.0, joints.get_value(luff) + math.radians(6.0))
    step(a, tele, 4.0, 2.0, joints.get_value(tele) + 0.8)
    got = {}
    for way in (False, True):
        swing.FORCE_PASS[0] = way
        animation.bake(scene, a)
        got[way] = swing.LAST[0]
    keys, frames = got[False], got[True]
    assert not keys["read"] and frames["read"]
    assert keys["touch"] == frames["touch"]
    off = np.degrees(np.linalg.norm(keys["dir"] - frames["dir"], axis=1)).max()
    apart = np.linalg.norm(keys["pivot"] - frames["pivot"], axis=1).max()
    print(f"directions within {off:.5f} deg, where the rope hangs within {apart * 1000:.4f} mm")
    assert math.degrees(keys["angle"].max()) > 2.0
    assert off < 0.01 and apart < 2e-5


def test_a_model_update_keeps_the_choice(scene, tmp_path):
    scene.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE_A, quality="draft") == {"FINISHED"}
    part = next(o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == "COVER")
    bpy.context.view_layer.update()
    joints.create(scene, "SLIDE", [part], part.matrix_world.translation.copy(), (0.0, 0.0, -1.0), name="Lower")
    j = joints.find(scene, "Lower")
    j.swing, j.swing_top = "CALM", 1.25
    spec = next(s for s in joints.to_specs(scene) if s["name"] == "Lower")
    assert (spec["swing"], spec["swing_top"]) == ("CALM", 1.25)
    root = build.model_roots(scene)[0]
    assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", update_root=root.name) == {"FINISHED"}
    j = joints.find(scene, "Lower")
    assert (j.swing, j.swing_top) == ("CALM", 1.25)
    joints.rebuild_from_specs(scene, [{k: v for k, v in s.items() if not k.startswith("swing")}
                                      for s in joints.to_specs(scene)],
                              {o[build.PROP_UID]: o for o in build.iter_parts(scene)})     # (specs of before 0803a)
    assert all(x.swing == "NONE" for x in scene.fresing.joints if x.name != "Lower")


def test_the_render_queue_draws_the_swing(scene, tmp_path, monkeypatch):
    """The queue's Blender builds the film again: the load in its pictures is where this Blender's Build has it."""
    from PIL import Image

    import queue_wait
    from fresing_render.blender import queue
    from queue_small import small_frames
    from test_swing_app import step, workshop
    scene.fresing.out_folder = str(tmp_path)
    _root, a, js = workshop(scene, fps="24")
    while len(a.blocks):
        a.blocks.remove(0)
    J = scene.fresing.joints
    step(scene, a, J[js["bridge"]], 0.0, 1.0, 2.0)
    step(scene, a, J[js["bridge"]], 1.9, 0.1, 2.0)
    hoist = J[js["hoist"]]
    me = bpy.data.meshes.new("Ball")
    s = 0.4
    me.from_pydata([(x, y, z) for x in (-s, s) for y in (-s, s) for z in (-s, s)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    mat = bpy.data.materials.new("Red")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    em.inputs["Color"].default_value, em.inputs["Strength"].default_value = (1.0, 0.0, 0.0, 1.0), 1.0
    nt.links.new(em.outputs[0], out.inputs[0])
    me.materials.append(mat)
    ball = bpy.data.objects.new("Ball", me)
    scene.collection.objects.link(ball)
    bpy.context.view_layer.update()
    at = hoist.motion.matrix_world.translation.copy()
    at.z = 1.0
    ball.parent, ball.matrix_parent_inverse = hoist.motion, hoist.motion.matrix_world.inverted()
    ball.location = at
    cam = bpy.data.objects.new("Side", bpy.data.cameras.new("Side"))
    cam.data.type, cam.data.ortho_scale = "ORTHO", 6.0
    scene.collection.objects.link(cam)
    cam.matrix_world = Matrix(((1, 0, 0, at.x + 1.0), (0, 0, -1, at.y - 3.0), (0, 1, 0, 1.0), (0, 0, 0, 1)))
    scene.camera = cam
    a.tail = 0.0
    a.out_format, a.out_resolution, a.quality, a.video = "square", "preview", "draft", "PNG"
    scene.fresing.use_gpu = False
    frames = animation.bake(scene, a)["frames"]
    assert math.degrees(swing.LAST[0]["angle"].max()) > 1.5
    want = []
    for f in range(1, frames + 1):
        scene.frame_set(f)
        want.append(ball.matrix_world.translation.x - at.x)
    still = [0.0] * frames
    animation.clear_keys(scene, forget=True)
    J[js["hoist"]].swing = "NONE"
    animation.bake(scene, a)
    for f in range(1, frames + 1):
        scene.frame_set(f)
        still[f - 1] = ball.matrix_world.translation.x - at.x
    animation.clear_keys(scene, forget=True)
    J[js["hoist"]].swing = "LIVELY"
    small_frames(monkeypatch, 0.25)
    queue.add_job(scene, "ANIMATION", animation=a.name)
    scene.fresing.queue[0].quality = "draft"
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "swing.blend"))
    qdir = queue_wait.start(queue, bpy.context)
    queue_wait.until_done(queue, scene)
    queue.sync(scene)
    job = scene.fresing.queue[0]
    assert job.status == "DONE", (job.message, queue.log_tail(qdir, 40))
    names = sorted(f for f in os.listdir(job.output) if f.endswith(".png"))
    assert len(names) == frames
    seen = []
    for n in names:
        im = np.asarray(Image.open(os.path.join(job.output, n)).convert("RGB"), dtype=np.int16)
        red = (im[:, :, 0] > 120) & (im[:, :, 0] - im[:, :, 1] > 80)
        assert red.any(), n
        seen.append((np.nonzero(red)[1].mean() + 0.5) / im.shape[1] * 6.0 - 3.0 + 1.0)
    off = np.abs(np.array(seen) - want).max()
    apart = np.abs(np.array(want) - still).max()
    print(f"queue: the load within {off * 1000:.0f} mm of this Build; the swing moves it up to {apart * 1000:.0f} mm")
    assert apart > 0.15 and off < 0.35 * apart


def _export(sc, folder) -> dict:
    from fresing_render.blender import web3d
    job = web3d.Job(sc, os.path.join(str(folder), "page.glb"), size=256, light="LIVE", hide_names=False, animation=True)
    out = job.run()
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    return {"job": job, "doc": doc, "binary": binary, "st": env.page_settings(open(out["html"], encoding="utf-8").read())}


def test_the_page_swings_in_the_film_and_hangs_straight_on_its_sliders(scene, tmp_path):
    from fresing_render.blender import cameras
    from swing_scenes import mobile
    c, ld, a, hoist = mobile(scene, "LIVELY")
    pre = lifting.prefix(c)
    slew = joints.find(scene, pre + "Slew")
    lead_motions.add(scene, "Turn", [lm.Row(slew.name, joints.get_value(slew), joints.get_value(slew) + 1.0)])
    scene.camera = cameras.add_camera(scene, "ISO")
    animation.bake(scene, a)
    top = int(np.argmax(swing.LAST[0]["angle"]))
    scene.frame_set(top + 1)                                  # exported with the load at its widest
    m = _export(scene, tmp_path)
    assert scene.frame_current == top + 1
    j = joints.find(scene, hoist)
    assert any(j.frame.delta_rotation_euler)                  # the project swings on
    obs = [ob for ob, _n in m["job"]._nodes if ob == (ld.box or ld.parts[0].obj)
           or any(o.obj == ob for o in ld.rig_objects)]
    assert len(obs) >= 3
    nodes = [next(n for o, n in m["job"]._nodes if o == ob) for ob in obs]
    main = next(i for i, x in enumerate(m["doc"]["animations"])
                if i not in {k["clip"] for k in m["st"]["lead"]["joints"]})
    still = lead.file_places(m["doc"], nodes)
    fps = scene.render.fps / scene.render.fps_base
    for f in (0, top // 2, top, scene.frame_end - 1):         # the Film: as Blender plays it, swing and all
        scene.frame_set(f + 1)
        at = lead.clip_places(m["doc"], m["binary"], main, nodes, f / fps)
        at = np.where(np.isnan(at), still, at)
        for ob, M in zip(obs, at):
            assert np.abs(M[:3, 3] - np.array(ob.matrix_world)[:3, 3]).max() < 1e-3, (ob.name, f)
    # the sliders: at the joints' values of the frame shown, and moved, the load hangs straight
    shown = top + 1
    scene.frame_set(shown)
    values = {x.name: joints.get_value(x) for x in scene.fresing.joints}
    lean = np.array([np.array(ob.matrix_world) for ob in obs])
    names = [x["name"] for x in m["st"]["lead"]["motions"]]
    animation.clear_keys(scene, forget=True)
    for pct in (None, 50.0, 100.0):
        for n, v in values.items():
            joints.set_value(joints.find(scene, n), v, use_limits=False)
        moves = []
        if pct is not None:
            lead_motions.apply(scene, scene.fresing.lead_motions["Turn"], pct, refresh=True)
            moves = [(names.index("Turn"), pct)]
        bpy.context.view_layer.update()
        want = np.array([np.array(ob.matrix_world) for ob in obs])
        got = lead.page_places(m["doc"], m["binary"], m["st"]["lead"], nodes, moves)
        assert np.abs(got[:, :3, 3] - want[:, :3, 3]).max() < 1e-3, pct
        if pct is None:
            assert np.abs(lean[:, :3, 3] - want[:, :3, 3]).max() > 0.05
