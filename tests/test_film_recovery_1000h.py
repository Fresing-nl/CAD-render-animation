"""Film restart after a change of folder or an interruption (1000h)."""

import json
from pathlib import Path
import time

import pytest

bpy = pytest.importorskip("bpy")
import numpy as np  # noqa: E402

from test_film_stamp_0964 import addon, crane, film_stamp, job, queue, write_png  # noqa: E402, F401
from test_queue_words_0703 import _gone_renderer, _project, store  # noqa: E402, F401

SPLIT_FROM = "test_film_stamp_0964"


def folders(tmp):
    old, new = tmp / "first/old_job1", tmp / "second/new_job1"
    for folder in (old, new):
        folder.mkdir(parents=True)
        queue.keep_frames(folder, "A", 3)
    for i in (1, 2):
        write_png(old / f"frame_{i:04}.png", (i, 0, 0), 4)
    return old, new, dict(id="job1", dirs=[str(old.parent)], out_dir=str(new.parent))


@pytest.mark.parametrize("damage", ["change", "remove", "bad"])
def test_changed_during_copy(tmp_path, damage):
    old, new, row = folders(tmp_path)
    keep = write_png(new / "frame_0003.png", (3, 0, 0), 4)

    def change(*_):
        if damage == "change":
            queue.keep_frames(old, "B", 3)
            for i in (1, 2):
                write_png(old / f"frame_{i:04}.png", (i + 8, 0, 0), 4)
        elif damage == "remove":
            (old / queue.FINGERPRINT).unlink()
        else:
            (old / queue.FINGERPRINT).write_bytes(b"\xff")
    assert queue.bring_frames(row, new, "A", 1, 3, change) == 0
    assert list(new.glob("*.png")) == [Path(keep)]


@pytest.mark.parametrize("current", [False, True])
def test_bad_text(tmp_path, current):
    old, new, row = folders(tmp_path)
    (old / queue.FINGERPRINT).write_bytes(b"\xff")
    if current:
        queue.keep_frames(old, "B", 3)
        assert not list(old.glob("*.png"))
        assert (old / queue.FINGERPRINT).read_text().strip() == "B"
    else:
        assert queue.bring_frames(row, new, "A", 1, 3) == 0
        assert len(list(old.glob("*.png"))) == 2


def test_large_shapes(tmp_path):
    sc, a = crane(tmp_path)
    setup = queue._setup_animation(sc, job(tmp_path, "large"), lambda *_: None)
    # A machined surface with a circular pocket and a cable on a helix.
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=1999, y_subdivisions=999)
    wp = bpy.context.object
    sc.fresing.milling.workpiece = wp
    verts = wp.data.vertices
    assert len(verts) == 2_000_000
    xyz = np.empty((len(verts), 3), np.float32)
    verts.foreach_get("co", xyz.ravel())
    xyz[:, 2] = np.minimum(0, np.hypot(*xyz[:, :2].T) - .55)
    verts.foreach_set("co", xyz.ravel())
    wp.data.update()
    cu = bpy.data.curves.new("Cable", "CURVE")
    cu.dimensions, cu.bevel_depth = "3D", .01
    sc.collection.objects.link(bpy.data.objects.new("Cable", cu))
    pts = cu.splines.new("POLY").points
    pts.add(199_999)
    t = np.linspace(0, 100, len(pts), dtype=np.float32)
    pts.foreach_set("co", np.column_stack((np.sin(t), np.cos(t), t / 10, np.ones_like(t))).ravel())
    bpy.context.view_layer.update()
    start = time.perf_counter()
    first = queue.fingerprint(sc, setup)
    print("Stamp bytes and seconds", len(first.encode()) + 1, time.perf_counter() - start)
    assert len(first) < 5_000_000
    verts[1098321].co.z += .01
    wp.data.update()
    second = queue.fingerprint(sc, setup)
    assert not film_stamp.same(first, second)
    pts[165432].co.x += .01
    assert not film_stamp.same(second, queue.fingerprint(sc, setup))


def test_warning_is_not_the_reason(tmp_path):
    (tmp_path / "log.txt").write_text("Error: out of memory\n00:00 WARNING CUEW initialization failed: Error opening the library\n")
    assert queue.last_error(tmp_path) == "Error: out of memory"


def test_reopen_and_restart(tmp_path, store, monkeypatch):  # noqa: F811
    sc = _project(tmp_path)
    jid = queue.add_job(sc, "ANIMATION", animation="Film", quality="draft").job_id
    queue.add_job(sc, "STILL")
    queue.add_job(sc, "STILL")
    qdir = Path(_gone_renderer(tmp_path, store, jid))
    folder = tmp_path / ("film_" + jid)
    folder.mkdir()
    queue.keep_frames(folder, "A", 9)
    for i in (1, 3, 4):
        write_png(folder / f"frame_{i:04}.png", (i, 0, 0), 4)
    (folder / "frame_0005.tmp.png").touch()
    path = qdir / "status.json"
    status = json.loads(path.read_text())
    status["jobs"][jid]["film"] = [str(folder), 3, 7]
    path.write_text(json.dumps(status))
    for _ in range(2):
        queue.refresh(sc)
        row = next(j for j in sc.fresing.queue if j.job_id == jid)
        assert row.status == "FAILED"
        assert "2 pictures are there, 3 to go" in row.message
    started = []
    monkeypatch.setattr(queue, "start", lambda context, only=None: started.append(only))
    assert bpy.ops.fresing.queue_again(job_id=jid, with_waiting=True) == {"FINISHED"}
    assert started == [None] and [j.status for j in sc.fresing.queue] == ["WAITING"] * 3


def test_customer_copy(tmp_path, store):  # noqa: F811
    sc = _project(tmp_path)
    row = queue.add_job(sc, "ANIMATION", animation="Film", quality="draft")
    source = tmp_path / "Internal_Film.mp4"
    source.write_bytes(b"film")
    row.status, row.output = "DONE", str(source)
    (tmp_path / "Mail.mp4").write_bytes(b"previous")
    assert bpy.ops.fresing.queue_customer_copy(job_id=row.job_id, filepath=str(tmp_path / "Mail")) == {"FINISHED"}
    assert (tmp_path / "Mail.mp4").read_bytes() == b"previous"
    assert (tmp_path / "Mail_002.mp4").read_bytes() == source.read_bytes()


def test_stop_during_copy(tmp_path):
    old, new, row = folders(tmp_path)
    calls = iter((False, True))
    with pytest.raises(queue.Stopped):
        queue.bring_frames(row, new, "A", 1, 3, should_stop=lambda: next(calls))
    assert [p.name for p in new.iterdir()] == [queue.FINGERPRINT]
    assert len(list(old.glob("*.png"))) == 2


def test_queue_buttons(tmp_path, store, monkeypatch):  # noqa: F811
    from types import SimpleNamespace
    from test_blender import FakeLayout
    from fresing_render.blender.ui_motion import FRESING_PT_queue
    sc = _project(tmp_path)
    jid = queue.add_job(sc, "ANIMATION", animation="Film", quality="draft").job_id
    queue.add_job(sc, "STILL")
    sc.fresing.queue_index = 0
    row = sc.fresing.queue[0]
    buttons, errors = [], []
    real = FakeLayout.operator

    def record(layout, name, *args, **kw):
        op = real(layout, name, *args, **kw)
        buttons.append((name, op))
        return op

    monkeypatch.setattr(FakeLayout, "operator", record)
    panel = SimpleNamespace(layout=FakeLayout(errors))
    row.status = "STOPPED"
    FRESING_PT_queue.draw(panel, bpy.context)
    assert any(op.job_id == jid and getattr(op, "with_waiting", False)
               for name, op in buttons if name == "fresing.queue_again")
    buttons.clear()
    row.status, row.output = "DONE", "Video.mp4"
    FRESING_PT_queue.draw(panel, bpy.context)
    assert any(op.job_id == jid for name, op in buttons if name == "fresing.queue_customer_copy")
    assert not errors


def test_queue_icons_exist_in_blender():
    """A bad icon stops Blender drawing the rest of the panel. FakeLayout accepts any string."""
    import ast
    from fresing_render.blender import ui_motion as ui

    icons = bpy.types.UILayout.bl_rna.functions["operator"].parameters["icon"].enum_items
    valid = {item.identifier for item in icons}
    names = set(ui._JOB_ICON.values()) | set(ui._STATUS_ICON.values())

    def collect(value):
        if isinstance(value, ast.Constant):
            names.add(value.value)
        elif isinstance(value, ast.IfExp):
            collect(value.body)
            collect(value.orelse)
        elif isinstance(value, ast.Call) and getattr(value.func, "attr", "") == "get":
            if isinstance(value.func.value, ast.Dict):
                for icon in value.func.value.values:
                    collect(icon)
            for default in value.args[1:]:
                collect(default)

    root = Path(ui.__file__).parent
    for path in ("ui_motion.py", "ops_queue_pc.py", "queue.py", "film_stamp.py", "../queue_runner.py"):
        tree = ast.parse((root / path).read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.keyword) and node.arg in ("icon", "op_icon"):
                collect(node.value)
            elif isinstance(node, ast.FunctionDef) and node.name in ("joint_icon", "_mech_icon", "_queue_status"):
                for r in ast.walk(node):
                    if isinstance(r, ast.Return):
                        collect(r.value.elts[1] if isinstance(r.value, ast.Tuple) else r.value)
    assert names <= valid, sorted(names - valid)
