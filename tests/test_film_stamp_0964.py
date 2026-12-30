"""Task 0964, review 0959a 6 and 9. Stop after three frames and compare a restart with a fresh film."""

import os
import random
from types import SimpleNamespace

import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

from test_film_stamp_0937 import addon, board, cameras, finish, new_project, queue, write_png  # noqa: E402, F401
from fresing_render.blender import film_stamp, lead_motions, ops_import, tour  # noqa: E402
from fresing_render.core import file_marks  # noqa: E402

SPLIT_FROM = "test_film_stamp_0937"


def crane(tmp):
    sc = new_project(tmp, "test_crane_a.step")
    tour._boom_joint(sc)
    sc.camera = cameras.add_camera(sc, "ISO", 35.0, "View")
    a = tour._animation(SimpleNamespace(scene=sc, s=sc.fresing, root=None, out=str(tmp), models=[]), "Boom up")
    tour._joint_step(a, "Boom", 0.0, 0.2, 0.6)
    return sc, a


def job(tmp, name):
    return {"animation": "Boom up", "quality": "draft", "id": name, "out_dir": str(tmp), "scale": 0.12}


def windows_times(monkeypatch, path):
    """As on Windows, the creation time stays when the same file is written again."""
    original = os.stat(path)

    def frozen(st):
        if st.st_ino == original.st_ino and st.st_dev == original.st_dev:
            assert st.st_mtime_ns == original.st_mtime_ns and st.st_size == original.st_size
            return original
        return st

    fake = SimpleNamespace(**vars(os))
    fake.stat = lambda p: frozen(os.stat(p))
    fake.fstat = lambda fd: frozen(os.fstat(fd))
    monkeypatch.setattr(file_marks, "os", fake)


@pytest.mark.parametrize("change", ["collection", "shape", "picture", "uv", "overlap"])
def test_resume(tmp_path, monkeypatch, change):
    sc, a = crane(tmp_path)
    bpy.context.view_layer.update()
    at = sc.camera.matrix_world @ Vector((0, 0, -4))
    off = bpy.data.collections.new("Off")
    sc.collection.children.link(off)
    off.hide_render = True
    path = tmp_path / "board.png"
    monkeypatch.setattr(ops_import, "cache_root", lambda: str(tmp_path))
    if change in ("picture", "uv"):
        write_png(path, (255, 0, 0))
        os.utime(path, (1e9, 1e9))
        windows_times(monkeypatch, path)
        ob = board(sc, "Sign", bpy.data.images.load(str(path)), at)
        ob.rotation_euler = sc.camera.rotation_euler
        if change == "uv":
            layers = ob.data.uv_layers
            for point in layers.new(name="Flat").uv:
                point.vector = (0.18, 0.05)
            layers[0].active_render = True
    else:
        bpy.ops.mesh.primitive_cube_add(size=1.2, location=at)
        ob = bpy.context.object
        ob.name = "Box"
        ob.shape_key_add(name="Basis")
        ob.shape_key_add(name="Shift").value = 1
    project = finish(sc, a, tmp_path)
    rendered = []
    real = queue._render_frame

    def record(scene, setup, f, *args):
        result = real(scene, setup, f, *args)
        rendered.append(f)
        return result

    monkeypatch.setattr(queue, "_render_frame", record)

    def run(name, stop=False):
        sc = project.open()
        if not stop:
            if change == "collection":
                box = sc.objects["Box"]
                old = list(box.users_collection)
                bpy.data.collections["Off"].objects.link(box)
                for col in old:
                    col.objects.unlink(box)
            elif change == "shape":
                for pt in sc.objects["Box"].data.shape_keys.key_blocks["Shift"].data:
                    pt.co.x += 4
            elif change == "uv":
                sc.objects["Sign"].data.uv_layers["Flat"].active_render = True
            elif change == "overlap":
                sc.fresing.lead_overlap = 20
        rendered.clear()
        queue.render_animation(sc, job(tmp_path, name), lambda *_: None, lambda: stop and len(rendered) == 3)

    def pictures(name):
        return [p.read_bytes() for p in sorted(tmp_path.glob(f"*32x32_draft_{name}/frame_*.png"))]

    with pytest.raises(queue.Stopped):
        run("resume", stop=True)
    before = pictures("resume")
    assert len(before) == 3
    if change == "picture":
        write_png(path, (0, 0, 255))
        os.utime(path, (1e9, 1e9))
    run("resume")
    made = rendered.copy()
    run("fresh")
    fresh = pictures("fresh")
    assert len(fresh) == 6
    assert (before == fresh[:3]) == (change == "overlap")
    resumed = pictures("resume")
    assert len(resumed) == 6
    assert [i for i, (x, y) in enumerate(zip(resumed, fresh), 1) if x != y] == []
    assert made == list(range(4 if change == "overlap" else 1, 7))


def test_stage_windows_only_after_ordering(tmp_path):
    sc, a = crane(tmp_path)
    lm = sc.fresing.lead_motions.add()
    lm.rows.add()
    row = lm.rows.add()
    setup = queue._setup_animation(sc, job(tmp_path, "order"), lambda *_: None)
    first = queue.fingerprint(sc, setup)
    row.stage = 2
    assert film_stamp.same(first, queue.fingerprint(sc, setup))
    lead_motions.apply_stages(lm, sc.fresing.lead_overlap)
    assert not film_stamp.same(first, queue.fingerprint(sc, setup))


def test_nested_and_multiple_collections(tmp_path):
    sc, a = crane(tmp_path)
    bpy.ops.mesh.primitive_cube_add()
    box = bpy.context.object
    visible = box.users_collection[0]
    off, child = (bpy.data.collections.new(n) for n in ("Off", "Child"))
    sc.collection.children.link(off)
    off.children.link(child)
    off.hide_render = True
    child.objects.link(box)
    setup = queue._setup_animation(sc, job(tmp_path, "nested"), lambda *_: None)
    both = queue.fingerprint(sc, setup)
    visible.objects.unlink(box)
    hidden = queue.fingerprint(sc, setup)
    assert not film_stamp.same(both, hidden)
    sc.collection.children.link(child)
    assert not film_stamp.same(hidden, queue.fingerprint(sc, setup))


def test_100_changes(tmp_path):
    """One edit per freshly opened project. For every equal stamp check every PNG, without a tolerance."""
    sc, a = crane(tmp_path)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_cube_add(size=1, location=sc.camera.matrix_world @ Vector((0, 0, -4)))
    box = bpy.context.object
    box.name = "Box"
    box.shape_key_add(name="Basis")
    box.shape_key_add(name="Shift").value = 1
    box.modifiers.new("Round", "BEVEL").width = 0.02
    bpy.ops.object.light_add(type="AREA", location=(0, 0, 5))
    bpy.context.object.name = "Lamp"
    project = finish(sc, a, tmp_path)

    def look(sc):
        setup = queue._setup_animation(sc, job(tmp_path, "random"), lambda *_: None)
        return queue.fingerprint(sc, setup), setup

    def frames(sc, setup):
        path = tmp_path / "look.png"
        for f in range(1, setup["frames"] + 1):
            queue._render_frame(sc, setup, f, str(path))
            yield path.read_bytes()

    sc = project.open()
    first, setup = look(sc)
    before = list(frames(sc, setup))
    assert len(before) == 6
    rng = random.Random(964)
    changes = ["shape", "weight", "lamp", "box", "bevel", "lens", "camera", "exposure", "boom", "overlap"] * 10
    rng.shuffle(changes)
    for change in changes:
        sc = project.open()
        box = sc.objects["Box"]
        key = box.data.shape_keys.key_blocks["Shift"]
        v = rng.uniform(0.1, 0.9)
        axis = rng.randrange(3)
        if change == "shape":
            key.data[rng.randrange(8)].co[axis] += v
        elif change == "weight":
            key.value = v
        elif change == "lamp":
            sc.objects["Lamp"].data.energy = v * 500
        elif change == "box":
            box.location[axis] += v
        elif change == "bevel":
            box.modifiers["Round"].width = v / 2
        elif change == "lens":
            sc.camera.data.lens += v * 20
        elif change == "camera":
            sc.camera.location[axis] += v
        elif change == "exposure":
            sc.fresing.exposure += v
        elif change == "boom":
            sc.fresing.animations["Boom up"].blocks[0].to_angle += v
        elif change == "overlap":
            sc.fresing.lead_overlap += v * 30
        stamp, setup = look(sc)
        same = film_stamp.same(first, stamp)
        if same:
            assert list(frames(sc, setup)) == before, (change, v)
        assert same == (change == "overlap"), (change, v)


def test_defaults_for_the_next_step_and_cable(tmp_path):
    sc, _ = crane(tmp_path)
    lm = sc.fresing.lead_motions.add()
    setup = queue._setup_animation(sc, job(tmp_path, "defaults"), lambda *_: None)
    first = queue.fingerprint(sc, setup)
    lm.seconds = 8
    lm.description = "For the next step"
    lm.in_menu = False
    sc.fresing.ground_kind = "DATA"
    sc.fresing.ground_thickness = 0.3
    sc.fresing.cable_speed = "Slide"
    assert film_stamp.same(first, queue.fingerprint(sc, setup))


def test_curve_key_handle(tmp_path):
    sc, _ = crane(tmp_path)
    bpy.ops.curve.primitive_bezier_curve_add()
    curve = bpy.context.object
    curve.data.bevel_depth = 0.1
    curve.shape_key_add(name="Basis")
    key = curve.shape_key_add(name="Bend")
    key.value = 1
    setup = queue._setup_animation(sc, job(tmp_path, "bend"), lambda *_: None)
    first = queue.fingerprint(sc, setup)
    key.data[0].handle_right.z += 1
    assert not film_stamp.same(first, queue.fingerprint(sc, setup))
