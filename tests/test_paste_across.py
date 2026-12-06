"""Ctrl+C / Ctrl+V across projects (task 0524): Copy also writes the copied set to the clipboard file every app on the
PC shares (``core/clip_file.py``, ``blender/clip_file.py``); Paste in another project brings it with task 0523's core
(``copy.bring``). The note and its rules in plain Python first, then Blender as a module (no window); the keys in a real
app: tools/ui_test_copy.py."""

import json
import os

import pytest

from fresing_render.core import clip_file as core


# ---------------------------------------------------------------------------------------------------------------------
# the note (no Blender)
# ---------------------------------------------------------------------------------------------------------------------

def _note(tmp_path, pid=111, made=10.0, blend=None):
    blend = blend or core.blend_name(pid, 1)
    (tmp_path / blend).write_bytes(b"BLENDER")
    n = core.make_note(str(tmp_path / blend), "Scene", ["a/b"], ["BOOM"], "module 1", "/x/module 1.blend", "BOOM",
                       pid=pid, made=made)
    core.write_note(n, str(tmp_path))
    return n


def test_the_note_is_read_back_and_checked(tmp_path):
    assert core.read_note(str(tmp_path)) is None                  # nothing copied yet
    n = _note(tmp_path)
    got = core.read_note(str(tmp_path))
    assert got == n and got["blend"] == "clip-111-1.blend" and got["project"] == "module 1"
    (tmp_path / "clip-111-1.blend").unlink()                      # its file gone (the app that copied it closed)
    assert core.read_note(str(tmp_path)) is None
    for broken in ("{", json.dumps({"version": 99}), json.dumps(dict(n, blend="../x.blend")),
                   json.dumps(dict(n, uids=[])), json.dumps(dict(n, uids=[""]))):
        (tmp_path / "clip-111-1.blend").write_bytes(b"B")
        (tmp_path / core.NOTE).write_text(broken)
        os.utime(tmp_path / core.NOTE, ns=(1, len(broken) * 1000 + 7))   # (a new stat: read again)
        assert core.read_note(str(tmp_path)) is None, broken


def test_the_newest_copy_on_the_pc_wins(tmp_path):
    n = _note(tmp_path, pid=111, made=10.0)
    assert not core.use_file(None, True, 5.0, pid=111)             # no note: this project's own copy
    assert core.use_file(n, False, 0.0, pid=111)                   # another project open: from the file
    assert not core.use_file(n, True, 10.0, pid=111)               # its own Copy in this project: as before
    assert core.use_file(n, True, 5.0, pid=222)                    # another app copied later: that one
    assert not core.use_file(n, True, 20.0, pid=222)               # this app copied later (its file failed): its own


def test_earlier_copies_and_quit(tmp_path):
    _note(tmp_path, pid=111, made=1.0)
    (tmp_path / core.blend_name(111, 0)).write_bytes(b"old")
    (tmp_path / core.blend_name(222, 4)).write_bytes(b"other app's old one")
    (tmp_path / "other.txt").write_text("not ours")
    stale = sorted(os.path.basename(p) for p in core.stale_files(str(tmp_path), "clip-111-1.blend"))
    assert stale == ["clip-111-0.blend", "clip-222-4.blend"]
    assert not core.remove_own(str(tmp_path), pid=222)             # another app quits: the newest Copy stays
    assert core.read_note(str(tmp_path)) is not None and (tmp_path / "clip-111-1.blend").exists()
    assert not (tmp_path / "clip-222-4.blend").exists()             # (its own old file goes)
    assert core.remove_own(str(tmp_path), pid=111)                  # the app that copied quits: it goes
    assert core.read_note(str(tmp_path)) is None
    assert not (tmp_path / "clip-111-1.blend").exists() and not (tmp_path / "clip-111-0.blend").exists()
    assert (tmp_path / "other.txt").exists()


# ---------------------------------------------------------------------------------------------------------------------
# in Blender
# ---------------------------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import numpy as np  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (build, clip_file, copy, joints, ops_copy, paths, place,  # noqa: E402
                                    workspaces)

DATA = os.path.join(os.path.dirname(__file__), "data")
CRANE = os.path.join(DATA, "test_crane_a.step")
PATHS = os.path.join(DATA, "test_paths_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _fresh(path=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)       # (as opening another project: Copy's own list is forgotten)
    addon_utils.enable("cycles", default_set=True)
    if path:
        assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def roots(scene):
    return {r.get(build.PROP_NAME): r for r in build.model_roots(scene)}


@pytest.fixture(scope="module")
def winch_project(tmp_path_factory):
    """A saved project with the cable paths model (its wire rope read from CAD, the winch drum on it), moved to where
    it stands on a 'ship' (x 4 m)."""
    scene = _fresh(PATHS)
    paths.set_up_test_model(scene, winch=True)
    r = build.model_roots(scene)[0]
    place.move(scene, [r], Matrix.Translation((4.0, 0.0, 0.0)))
    build.set_mat(r, build.PROP_REST_BASIS, r.matrix_basis)
    update()
    path = str(tmp_path_factory.mktemp("winch") / "winch project.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path, r.get(build.PROP_NAME), [list(v) for v in r.matrix_world]


def _copy_in(path, name=None):
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    r = roots(scene)[name] if name else build.model_roots(scene)[0]
    assert bpy.ops.fresing.copy(names=r.name) == {"FINISHED"}
    return scene, r


def test_copy_a_drum_open_another_project_and_paste(winch_project):
    """The brief's Done when: copy the drum's model in one project, open another, Ctrl+V – the drum comes with its
    cable and set-up, at its own coordinates; the note says where it came from."""
    path, name, W = winch_project
    scene, r = _copy_in(path, name)
    note = clip_file.core.read_note()
    assert note and note["uids"] == [r[build.PROP_UID]] and note["project"] == "winch project", note
    assert os.path.isfile(clip_file.core.blend_path(note)) and clip_file.OWN["error"] == ""
    assert "open another project and paste it there" in scene.fresing.last_message
    assert not clip_file.note_for(scene, bool(ops_copy.clipboard(scene)))     # same project: no file read
    scene = _fresh(CRANE)                                    # another project
    assert not ops_copy.clipboard(scene) and bpy.ops.fresing.paste.poll()
    assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}
    s = scene.fresing
    p = copy.LAST_BRING
    assert p["cables"] == 1 and p["drums"] == 1, p
    assert scene.fresing.last_message.startswith(f"Pasted '{name}' from project winch project:"), \
        scene.fresing.last_message
    assert len(bpy.data.scenes) == 1 and not [o for o in bpy.data.objects if o.name.startswith(copy.TMP)]
    got = roots(scene)
    assert sorted(got) == sorted(["TEST.CRANE", name])
    r2 = got[name]
    update()
    assert float(np.abs(np.asarray(r2.matrix_world) - np.asarray(W)).max()) < 1e-5      # its own coordinates
    assert bpy.context.view_layer.objects.active is r2 and r2.select_get() and not place.locked(r2)
    cable = s.cables[0]
    assert paths.broken(scene, cable) == "", paths.broken(scene, cable)
    a = np.array(paths.shape_now(scene, cable))
    joints.set_value(joints.find(scene, cable.joint), 0.5)
    update()
    b = np.array(paths.shape_now(scene, paths.find(scene, cable.name)))
    assert float(np.abs(b - a).max()) > 1e-4                 # the cable pays out
    # a second Paste: beside the first? no – at its own coordinates again, as 0523; the copy is still there
    assert bpy.ops.fresing.paste.poll()


def test_paste_in_the_project_it_came_from_lands_beside(winch_project):
    """Copied, the project closed and opened again: Paste puts the copy beside the original (never on top of it)."""
    path, name, _W = winch_project
    _copy_in(path, name)
    bpy.ops.wm.open_mainfile(filepath=path)                  # opened again: Copy's own list is forgotten
    scene = bpy.context.scene
    assert not ops_copy.clipboard(scene) and clip_file.note_for(scene, False)
    assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}
    got = roots(scene)
    assert len(got) == 2, sorted(got)
    a, b = (got[n] for n in sorted(got))
    (al, ah), (bl, bh) = place.bounds(scene, a), place.bounds(scene, b)
    assert ah.x <= bl.x + 1e-6 or bh.x <= al.x + 1e-6, (al, ah, bl, bh)


def test_paste_here_and_a_subassembly_from_an_unsaved_project():
    """A subassembly copied in a project never saved, pasted with Paste here in another one: it stands on the
    clicked point; the note says "from an unsaved project"."""
    scene = _fresh(CRANE)
    r = build.model_roots(scene)[0]
    sub = next(o for o in scene.objects if o.get(build.PROP_KIND) == "assembly" and build.logical_parent(o) is r)
    assert bpy.ops.fresing.copy(names=sub.name) == {"FINISHED"}
    subname = sub.get(build.PROP_NAME)
    scene = _fresh()
    assert bpy.ops.fresing.paste(here=True, point=(10.0, 2.0, 0.0), open_place=False) == {"FINISHED"}
    assert "' from an unsaved project:" in scene.fresing.last_message, scene.fresing.last_message
    top = bpy.data.objects[copy.LAST_BRING["roots"][0]]
    update()
    lo, hi = place.bounds(scene, top)
    assert abs((lo.x + hi.x) / 2 - 10.0) < 1e-3 and abs((lo.y + hi.y) / 2 - 2.0) < 1e-3 and abs(lo.z) < 1e-3
    assert subname in top.get(build.PROP_NAME, ""), (subname, top.get(build.PROP_NAME))


def test_the_same_project_pastes_as_before_and_a_newer_copy_of_another_app_wins(winch_project, monkeypatch):
    path, name, _W = winch_project
    scene, r = _copy_in(path, name)
    calls = []
    monkeypatch.setattr(copy, "bring", lambda *a, **k: calls.append(a) or (_ for _ in ()).throw(RuntimeError("x")))
    assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}    # in memory: a copy beside it, no file read
    assert not calls and f"{name} (2)" in roots(scene)
    note = clip_file.core.read_note()                       # another app (another pid) copies later
    clip_file.core.write_note(dict(note, pid=note["pid"] + 1, made=note["made"] + 5.0))
    assert clip_file.note_for(scene, True)
    with pytest.raises(RuntimeError, match="Paste: x"):       # (from the file: the stub; an error report raises here)
        bpy.ops.fresing.paste(open_place=False)
    assert calls


def test_nothing_or_a_lost_file_says_so(winch_project):
    scene = _fresh()
    assert not bpy.ops.fresing.paste.poll()                  # nothing copied on this PC (this test's own folder)
    _copy_in(winch_project[0], winch_project[1])
    note = clip_file.core.read_note()
    scene = _fresh()
    os.remove(clip_file.core.blend_path(note))
    assert not bpy.ops.fresing.paste.poll()
    assert bpy.ops.fresing.paste_key() == {"CANCELLED"}
    with pytest.raises(RuntimeError, match="the copy is gone"):
        clip_file.paste(scene, note)
    assert clip_file.core.remove_own() is True and clip_file.core.read_note() is None
