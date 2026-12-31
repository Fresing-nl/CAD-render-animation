"""1006j: the bytes of the old exports and the amount of work on a model with many assemblies."""

from pathlib import Path
from unittest.mock import patch

import pytest

bpy = pytest.importorskip("bpy")
import bmesh
from mathutils import Matrix

from test_panel_cache import _fresh, _model, addon  # noqa: F401
from fresing_render.blender import build, cameras, ops_export_mesh as mesh, web3d


@pytest.fixture
def model():
    scene = _fresh()
    scene.fresing_measure.units = "INCH"
    _, assemblies, parts = _model(24, 3)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=0.0254)
    bm.to_mesh(parts[0].data)
    bm.free()
    for i, ob in enumerate(parts):
        ob.location = (i * 0.1, i % 3, 0)
    assemblies[0].name = "Z last alphabetically"
    parts[1].scale.x = -1
    parts[2].rotation_euler.z = 0.33
    parts[3].hide_set(True)
    parts[4].modifiers.new("Round", "BEVEL").width = 0.002
    bpy.context.view_layer.update()
    return scene, parts


def old_stl(path, shown, units, per_part=False):
    """Use Blender's original one-object-per-assembly scene, including the old traversal order."""
    job = mesh.Job(bpy.context, [], "STL", units, str(path))
    steps = job.steps()
    try:
        assert next(steps) == 0.5  # empty temporary scene, ready to write
        job.objs = shown
        vl = job._tmp.view_layers[0]
        dg = bpy.context.evaluated_depsgraph_get()
        scale = Matrix.Scale(mesh.core.scale(units), 4)
        if per_part:
            one = job._new_object("FR export part")
            one.select_set(True, view_layer=vl)
            names = mesh.core.unique_names(o.get(build.PROP_NAME, o.name) for o in shown)
            result = {}
            for ob, name in zip(shown, names):
                job._fill(one.data, [ob], dg, scale)
                job._write(str(path), vl)
                result[name + ".stl"] = path.read_bytes()
            return result
        for name, items in job._groups():
            ob = job._new_object(name)
            job._fill(ob.data, items, dg, scale)
            ob.select_set(True, view_layer=vl)
        job._write(str(path), vl)
        return path.read_bytes()
    finally:
        steps.close()
        job.cleanup()


@pytest.mark.parametrize("units", ["MM", "M", "INCH"])
def test_stl_bytes_and_one_temporary_mesh(model, tmp_path, monkeypatch, units):
    if units == "INCH":  # exercise a true inch scale too, without adding a file unit to the UI
        monkeypatch.setitem(mesh.core.PER_M, units, 1000 / 25.4)
    shown = mesh.objects(bpy.context, "MODEL")
    assert len(shown) == 23
    expected = old_stl(tmp_path / "old.stl", shown, units)
    monkeypatch.setattr(mesh, "PER_PART_MAX", 3)
    monkeypatch.setattr(mesh, "STL_BATCH", 50)
    path = tmp_path / "new.stl"
    job = mesh.Job(bpy.context, shown, "STL", units, str(path))
    with patch.object(job, "_new_object", wraps=job._new_object) as made:
        job.run()
    assert path.read_bytes() == expected
    assert made.call_count == 1


def test_separate_files(model, tmp_path, monkeypatch):
    shown = mesh.objects(bpy.context, "MODEL")
    expected = old_stl(tmp_path / "old.stl", shown, "MM", True)
    monkeypatch.setattr(mesh, "PER_PART_MAX", 3)
    job = mesh.Job(bpy.context, shown, "STL", "MM", str(tmp_path / "set.stl"), True)
    job.run()
    assert {Path(f).name: Path(f).read_bytes() for f in job.files} == expected


@pytest.mark.parametrize("case", ["same", "house", "modifier"])
def test_page_bytes_and_bounds(model, tmp_path, case):
    scene, parts = model
    if case != "modifier":
        parts[4].modifiers.clear()
    if case == "house":
        parts[-1][cameras.HOUSE_TAG] = "part"
        parts[-1].location.x = 100
    cameras.add_camera(scene, "ISO")
    behind = cameras.add_camera(scene, "TOP")
    behind.location.z = -20
    focused = cameras.add_camera(scene, "LOW")
    cameras.set_focus(focused, scene, parts[0], (0, 0, 0))
    bpy.context.view_layer.update()
    path = tmp_path / "page.glb"

    def export():
        web3d.export(scene, str(path), light="LIVE", size=1024, compress=True)
        return path.read_bytes(), path.with_suffix(".html").read_bytes()

    views = web3d.views
    with patch.object(web3d, "views", lambda scene, numbered, **kw: views(scene, numbered)):
        expected = export()
    with patch.object(build, "world_bounds", wraps=build.world_bounds) as bounds:
        assert export() == expected
    if case == "same":
        assert bounds.call_count == 1


def test_truncated_batch_keeps_previous_file(model, tmp_path, monkeypatch):
    monkeypatch.setattr(mesh, "PER_PART_MAX", 3)
    monkeypatch.setattr(mesh, "STL_BATCH", 50)
    path = tmp_path / "model.stl"
    path.write_bytes(b"previous")
    job = mesh.Job(bpy.context, mesh.objects(bpy.context, "MODEL"), "STL", "MM", str(path))
    write = job._write
    calls = []

    def truncate_second(batch, vl):
        write(batch, vl)
        calls.append(batch)
        if len(calls) == 2:
            Path(batch).write_bytes(Path(batch).read_bytes()[:-1])

    monkeypatch.setattr(job, "_write", truncate_second)
    counts = len(bpy.data.objects), len(bpy.data.meshes)
    with pytest.raises(RuntimeError, match="incomplete STL"):
        job.run()
    assert list(tmp_path.iterdir()) == [path]
    assert path.read_bytes() == b"previous"
    assert counts == (len(bpy.data.objects), len(bpy.data.meshes))


def test_cancel_after_writing_a_batch(model, tmp_path, monkeypatch):
    monkeypatch.setattr(mesh, "PER_PART_MAX", 3)
    monkeypatch.setattr(mesh, "STL_BATCH", 1000)
    path = tmp_path / "model.stl"
    path.write_bytes(b"previous")
    shown = mesh.objects(bpy.context, "MODEL")
    job = mesh.Job(bpy.context, shown * 10, "STL", "MM", str(path))
    steps = job.steps()
    try:
        assert 0 < next(steps) < 1
        assert path.read_bytes() == b"previous"
    finally:
        steps.close()
        job.cleanup()
    assert list(tmp_path.iterdir()) == [path]
    assert path.read_bytes() == b"previous"


def test_camera_uses_current_pose_after_steps(model, tmp_path):
    scene, parts = model
    parts[4].modifiers.clear()
    cameras.add_camera(scene, "ISO")
    bpy.context.view_layer.update()
    job = web3d.Job(scene, str(tmp_path / "changed.glb"), light="LIVE")
    list(job.steps())
    before = web3d.views(scene)
    parts[-1].location.x += 20
    bpy.context.view_layer.update()
    current = web3d.views(scene)
    assert current != before
    assert web3d.views(scene, box=job._view_box) == current
