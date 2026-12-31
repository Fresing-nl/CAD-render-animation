"""Task 0952: a queued picture of the current view shows what the view shows, for everything Build made.

"Current view" stored the pose, and the renderer put that pose on the parts after it had taken the film off. What Build works
out from the whole film – a cable in the ground, tracks, the ground dug so far, a load that swings – then stood for that one
pose alone: the cable's buried end lay up to 29 m elsewhere. The copy the queue renders holds the built film, so its own
frame is shown now. Five frames each of four films (20): every object Render image would draw, point by point."""

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
import test_swing_app as W  # noqa: E402
import test_tour  # noqa: E402
from fresing_render.blender import animation, build, joints, logic, queue, render, sales, tour, world  # noqa: E402

SPLIT_FROM = "test_queue_fixes"
NEAR = 1e-3                        # m


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def drawn() -> dict:
    """{object: its points in the world} of all that the render draws, and the camera."""
    scene = bpy.context.scene
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    got = {}
    for q in dg.object_instances:
        ob = q.object
        if ob.type != "MESH" or not q.show_self or ob.original.hide_render or ob.original.name == world.FLOOR_NAME:
            continue                                     # (the floor: ``test_the_floor_is_the_films``)
        co = np.empty(3 * len(ob.data.vertices), np.float32)
        ob.data.vertices.foreach_get("co", co)
        m = np.array(q.matrix_world)
        key = (q.parent.original.name if q.is_instance and q.parent else "", ob.original.name,
               tuple(q.persistent_id[:3]) if q.is_instance else ())
        got[key] = co.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]
    got["the camera"] = np.array(scene.camera.evaluated_get(dg).matrix_world)[:3, :4].T
    return got


def off(a: dict, b: dict) -> list:
    """What differs: [(metres, name)], the worst first."""
    out = [(math.inf, str(k)) for k in a.keys() ^ b.keys()]
    for k in a.keys() & b.keys():
        d = math.inf if a[k].shape != b[k].shape else float(np.abs(a[k] - b[k]).max(initial=0.0))
        if d > NEAR:
            out.append((d, str(k)))
    return sorted(out, reverse=True)


@pytest.fixture()
def pictures(monkeypatch, tmp_path):
    """Render image without the light: what it would draw, taken where the render would start."""
    seen = []

    def still(scene, s, quality="final", filepath=None, watermark=None):
        render.prepare_still(scene, s, quality)
        seen.append(drawn())
        return {"path": str(tmp_path / "picture.png"), "seconds": 0.0, "device": "CPU", "size": (1, 1)}
    monkeypatch.setattr(render, "render_still", still)
    return seen


def add_view(scene) -> dict:
    """"Current view" clicked: the job the renderer gets."""
    before = {j.job_id for j in scene.fresing.queue}
    assert bpy.ops.fresing.queue_add(kind="STILL") == {"FINISHED"}
    job = next(j for j in scene.fresing.queue if j.job_id not in before)
    return {"id": job.job_id, "kind": "STILL", "shot": job.shot, "camera": "", "quality": "draft", "scheme": "",
            "out_dir": bpy.app.tempdir}


def queued(path, job, seen) -> tuple[dict, list]:
    """The renderer's side: the copy opened, the job run. (What it draws, what it said.)"""
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False)
    said = []
    queue.run_job(bpy.context.scene, dict(job), lambda _p, words: said.append(words), lambda: False)
    return seen.pop(), said


def swinging(_folder):
    """The workshop crane's hook swings while the crane drives and after it stops."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    _root, a, _js = W.workshop(sc)
    animation.bake(sc, a)
    bpy.ops.object.camera_add(location=(20, -20, 9), rotation=(1.3, 0, 0.8))
    sc.camera = bpy.context.object


def of_tour(set_id):
    def make(folder):
        test_tour.Built(bpy, folder).need(set_id)
        st = next(s for s in tour.STOPS if s.set == set_id and s.animation)
        tour.open_set(folder, "9.9.9", set_id)
        tour.apply(st, bpy.context.scene)
    return make


# what Build made, by the names of its objects: these have to move in the film, or the test shows nothing
FILMS = {"cable in the ground": (of_tour("groundcables"), "Cable "), "chain": (of_tour("made_chains"), ""),
         "waves": (of_tour("sea_cable"), ""), "load that hangs": (swinging, "")}


@pytest.mark.parametrize("kind", FILMS)
def test_current_view_is_render_image(kind, tmp_path, pictures):
    make, name = FILMS[kind]
    make(str(tmp_path / "tour"))
    sc = bpy.context.scene
    assert sc.fresing.anim_baked and sc.camera is not None
    frames = [int(f) for f in np.linspace(2, sc.frame_end, 5)]
    want, jobs = [], []
    for f in frames:
        sc.frame_set(f)
        jobs.append(add_view(sc))
        assert sc.frame_current == f and sc.fresing.anim_baked
        render.render_still(sc, sc.fresing, "draft")
        want.append(pictures.pop())
    moved = [n for _d, n in off(want[0], want[-1]) if name in n and "camera" not in n]
    assert moved, "nothing moves in this film"
    copy = tmp_path / "copy.blend"
    queue.save_copy(sc, str(copy))
    worst = {}
    for f, job, there in zip(frames, jobs, want):
        got, _said = queued(copy, job, pictures)
        assert queue.NAME_NOTE == []
        worst[f] = off(there, got)[:4]
    assert not any(worst.values()), worst


@pytest.fixture()
def lift(tmp_path):
    swinging(None)
    return bpy.context.scene


def test_the_floor_is_the_films(lift, tmp_path, pictures):
    """Task 0060's rule, now for its middle and size too: under the model as the film starts."""
    s = lift.fresing
    s.floor = "VISIBLE"
    lift.frame_set(1)
    s.bounds_valid = False
    world.update_floor(lift, s)
    floor = bpy.data.objects[world.FLOOR_NAME]
    film = (*floor.location, *floor.scale)
    lift.frame_set(120)
    job = add_view(lift)
    copy = tmp_path / "copy.blend"
    queue.save_copy(lift, str(copy))
    queued(copy, job, pictures)
    floor = bpy.data.objects[world.FLOOR_NAME]
    assert np.allclose((*floor.location, *floor.scale), film, atol=1e-4)


def test_a_film_taken_off_is_built_again_for_its_picture(lift, tmp_path, pictures):
    """The picture waits in the queue; another film is built meanwhile, or none is shown when the queue starts."""
    lift.frame_set(150)
    job = add_view(lift)
    want = drawn()
    animation.clear_keys(lift)
    assert not lift.fresing.anim_baked
    copy = tmp_path / "copy.blend"
    queue.save_copy(lift, str(copy))
    got, said = queued(copy, job, pictures)
    assert off(want, got) == [] and "Building 'A' again for this picture" in said and queue.NAME_NOTE == []


def test_a_changed_film_gives_the_pose_of_then_and_says_so(lift, tmp_path, pictures):
    s = lift.fresing
    lift.frame_set(110)
    job = add_view(lift)
    then = {j.name: joints.get_value(j) for j in s.joints}
    s.animations["A"].blocks[1].to_dist = 3.0                    # the crane stops earlier
    animation.bake(lift, s.animations["A"])
    copy = tmp_path / "copy.blend"
    queue.save_copy(lift, str(copy))
    _got, said = queued(copy, job, pictures)
    s = bpy.context.scene.fresing
    now = {j.name: joints.get_value(j) for j in s.joints}
    assert {k: round(v, 4) for k, v in now.items()} == {k: round(v, 4) for k, v in then.items()}
    assert len(queue.NAME_NOTE) == 1 and "'A' was changed since this picture was added" in queue.NAME_NOTE[0]
    assert queue.NAME_NOTE[0] in said


def test_what_was_changed_since_is_put_back_and_the_film_kept(tmp_path, pictures):
    of_tour("made_chains")(str(tmp_path / "tour"))
    lift = bpy.context.scene
    s = lift.fresing
    film = s.anim_baked
    lift.frame_set(40)
    part = next(o for o in build.iter_parts(lift) if not o.hide_render and o.get(build.PROP_UID))
    job = add_view(lift)
    colour = tuple(s.background_color)
    want = drawn()
    logic.set_hidden_many([part], True)                        # hidden, another background: after the click
    s.background_color = (0.9, 0.1, 0.1)
    copy = tmp_path / "copy.blend"
    queue.save_copy(lift, str(copy))
    name = part.name
    got, _said = queued(copy, job, pictures)
    s = bpy.context.scene.fresing
    assert off(want, got) == [] and s.anim_baked == film and not bpy.data.objects[name].hide_render
    assert np.allclose(s.background_color[:3], colour[:3], atol=1e-5)


def test_every_weather_shows_the_films_frame_too(lift, tmp_path, pictures):
    lift.frame_set(150)
    want = {k: v for k, v in drawn().items() if k[1] in bpy.data.objects and bpy.data.objects[k[1]].get(build.PROP_KIND)}
    (row,) = sales.queue_weathers(lift, ["STORM"])
    shot = lift.fresing.shots[row.shot]
    assert shot[queue.SHOT_FILM] == "A" and shot[queue.SHOT_FRAME] == 150 and shot[queue.QUEUE_ONLY]
    job = {"id": row.job_id, "kind": "STILL", "shot": row.shot, "quality": "draft", "out_dir": bpy.app.tempdir}
    copy = tmp_path / "copy.blend"
    queue.save_copy(lift, str(copy))
    got, _said = queued(copy, job, pictures)
    assert len(want) > 3 and off(want, {k: got[k] for k in want}) == [] and queue.NAME_NOTE == []
    assert bpy.context.scene.fresing.weather.rain > 0.8
