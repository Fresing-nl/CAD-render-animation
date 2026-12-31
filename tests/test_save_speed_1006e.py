"""1006e: count serializations and model listings. Check the stored results against fresh ones."""
import json
import random
from contextlib import contextmanager
from pathlib import Path

import pytest

bpy = pytest.importorskip("bpy")
from fresing_render.blender import backups, logic, models_listing as ml  # noqa: E402
from test_work_kept_0983 import addon, mark_in, place, save  # noqa: E402,F401


@contextmanager
def _serializations():
    calls = []

    def recording(*args):
        calls.append(args)

    handlers = bpy.app.handlers.save_pre
    handlers.append(recording)
    try:
        yield calls
    finally:
        handlers.remove(recording)


def test_the_backup_beside_a_save_writes_blender_only_once(place):  # noqa: F811
    path = place / "Job.blend"
    save(path, "first")
    with _serializations() as calls:
        save(path, "second")
        backup = backups.write_copy(str(place / "copy.blend"))
        assert Path(backup).read_bytes() == path.read_bytes()
        assert len(calls) == 1
        assert mark_in(backup) == "second"


def test_an_object_property_changed_without_an_update_is_backed_up(place):  # noqa: F811
    bpy.ops.mesh.primitive_cube_add()
    ob = bpy.context.object
    ob["note"] = "old"
    save(place / "Job.blend", "first")
    ob["note"] = "edited by script"
    with _serializations() as calls:
        backup = backups.write_copy(str(place / "copy.blend"))
        assert len(calls) == 1
    bpy.ops.wm.open_mainfile(filepath=backup)
    assert bpy.data.objects["Cube"]["note"] == "edited by script"


def _model(sc, name, parent=None, mesh=None):
    ob = bpy.data.objects.new(name, mesh)
    sc.collection.objects.link(ob)
    ob.parent = parent
    ob["fr_kind"] = "part" if mesh else "assembly"
    ob["fr_uid"] = "id-" + name
    if not parent:
        ob["fr_root"] = 1
    return ob


def test_no_tree_kept_and_no_update_for_custom_properties(place):  # noqa: F811
    sc = bpy.context.scene
    a, b = _model(sc, "A"), _model(sc, "B")
    sub = _model(sc, "Sub", a)
    part = _model(sc, "Part", sub, bpy.data.meshes.new("Mesh"))
    path = str(place / "Models.blend")

    def check():
        bpy.context.view_layer.update()
        bpy.ops.wm.save_as_mainfile(filepath=path)
        assert json.loads(bpy.data.texts[ml.NAME].as_string()) == ml.listing()

    check()
    assert not logic.tree_kept()
    part.parent = b
    check()
    sub["fr_name"] = "Renamed"
    check()
    a["fr_stats"] = '{"placed_parts":37}'
    check()
    part["fr_cad_parent"] = sub
    check()
    bpy.data.objects.remove(part, do_unlink=True)
    _model(sc, "Replacement", a, bpy.data.meshes.new("Mesh"))
    check()
    sub.name = "Another"
    del sub["fr_name"]
    check()
    _model(sc, "Import")
    check()
    bpy.ops.ed.undo_push(message="before")
    sub.parent = b
    bpy.ops.ed.undo_push(message="after")
    check()
    bpy.ops.ed.undo()
    check()
    bpy.ops.wm.open_mainfile(filepath=path)
    check()


def test_moves_and_the_panel_dropping_its_tree_never_recount_the_models(place):  # noqa: F811
    sc = bpy.context.scene
    a = _model(sc, "A")
    mesh = bpy.data.meshes.new("Shared")
    for i in range(200):
        p = _model(sc, str(i), a, mesh)
    path = str(place / "Job.blend")
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=path)
    made = ml.STATS["made"]
    for i in range(3):
        logic.drop_tree_cache()
        p.location.x += 1
        bpy.context.view_layer.update()
        bpy.ops.wm.save_mainfile()
        assert json.loads(bpy.data.texts[ml.NAME].as_string()) == ml.listing()
    assert ml.STATS["made"] == made


@pytest.mark.parametrize("change", ["edit", "quiet", "script", "sync", "broken copy", "undo", "open"])
def test_a_doubtful_save_always_writes_the_live_work(place, change, monkeypatch):  # noqa: F811
    path = place / "Job.blend"
    save(path, "first")
    save(path, "second")
    if change == "edit":
        bpy.context.scene["mark"] = "edited"
        bpy.ops.ed.undo_push(message="changed")
    elif change == "quiet":
        backups._S["quiet_until"] = float("inf")
        backups._on_change()
        backups._S["quiet_until"] = 0.0
    elif change == "script":
        bpy.context.scene["mark"] = "no graph update"
    elif change == "sync":
        path.write_bytes(Path(str(path) + "1").read_bytes())
    elif change == "broken copy":
        real = backups.shutil.copyfile

        def copy(src, dst):
            real(src, dst)
            if str(src) == str(path):
                data = Path(dst).read_bytes()
                Path(dst).write_bytes(data[:-1] + bytes([data[-1] ^ 1]))
        monkeypatch.setattr(backups.shutil, "copyfile", copy)
    elif change == "undo":
        bpy.ops.ed.undo_push(message="before")
        bpy.context.scene["mark"] = "new"
        bpy.ops.ed.undo_push(message="after")
        bpy.ops.ed.undo()
    elif change == "open":
        bpy.ops.wm.open_mainfile(filepath=str(path))
    expected = bpy.context.scene["mark"]
    with _serializations() as calls:
        backup = backups.write_copy(str(place / "out.blend"))
        assert len(calls) == 1
        assert mark_in(backup) == expected


def _reference(scene):
    """The old per-part walk without memoization. Independent of the cached inputs and aggregation."""
    roots = sorted((o for o in scene.objects if o.get("fr_root") and not o.get("fr_lifting")),
                   key=lambda o: (o.get("fr_name") or o.name).lower())
    answer = []
    for root in roots:
        parts, subs = 0, []
        for ob in scene.objects:
            if ob.get("fr_kind") == "assembly" and ob != root and ml._parent(ob) == root:
                subs.append({"name": ob.get("fr_name") or ob.name, "uid": ob.get("fr_uid", "")})
            if ob.get("fr_kind") == "part" and ob.type == "MESH":
                p = ob
                while p is not None and not p.get("fr_root"):
                    p = ml._parent(p)
                parts += p == root
        saved = json.loads(root.get("fr_stats", "{}")).get("placed_parts")
        answer.append({"name": root.get("fr_name") or root.name, "uid": root.get("fr_uid", ""),
                       "parts": saved or parts, "subs": sorted(subs, key=lambda row: row["name"].lower())})
    return answer


def test_exact_rows_after_changes_to_two_scenes(place):  # noqa: F811
    rng = random.Random(1006)
    mesh = bpy.data.meshes.new("Shared")
    scenes = [bpy.context.scene, bpy.data.scenes.new("Second")]
    for sc in scenes:
        roots = [_model(sc, name) for name in ("b", "A", "B", "Lift")]
        roots[-1]["fr_lifting"] = True
        roots[2]["fr_stats"] = '{"placed_parts":42}'
        subs = [_model(sc, str(i), rng.choice(roots)) for i in range(12)]
        joint = _model(sc, "Joint", roots[0])
        joint["fr_kind"] = "joint_frame"
        for i in range(75):
            _model(sc, f"Part {i}", rng.choice(roots + subs + [joint]), mesh)
    from fresing_render.blender import copy
    for _ in range(45):
        sc = rng.choice(scenes)
        parts = [o for o in sc.objects if o.get("fr_kind") == "part"]
        choices = [o for o in sc.objects if o.get("fr_kind") == "assembly"]
        part = rng.choice(parts)
        part.parent = rng.choice(choices)
        if rng.randrange(2):
            part["fr_cad_parent"] = rng.choice(choices)
        rng.choice(choices)["fr_name"] = rng.choice(["Duplicate", "duplicate", "é", ""])
        ml.write(key=copy.listing_key())
        stored = json.loads(bpy.data.texts[ml.NAME].as_string())
        assert stored["scenes"] == [{"name": s.name, "models": _reference(s)} for s in bpy.data.scenes]
