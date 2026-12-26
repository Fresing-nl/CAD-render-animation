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
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, clip_file, copy, joints, lesson, logic, ops_copy,  # noqa: E402
                                    paths, place, workspaces)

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
    assert note["pending"] and clip_file.OWN["error"] == ""           # task 0708: written when it is needed
    assert not os.path.isfile(clip_file.core.blend_path(note))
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
    clip_file.flush()                                       # (task 0708: as when another app asks for it)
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


def test_copy_writes_the_file_only_when_it_is_needed(tmp_path, monkeypatch):
    """Task 0708 (review 0668 H 6): every Ctrl+C wrote the whole project to the clipboard file – 1.2 s and 72 MB on a
    project of 25,000 objects (34 MB for the 24-part crane: the world's studio picture), also for a Paste in the same
    project. Now Copy writes the note only; the file is written when another project is opened in this app, or when
    another app asks for it (and waits); copied objects removed before that: nothing to paste, in plain words."""
    writes = []
    monkeypatch.setattr(clip_file, "_write_blend", lambda *a, **k: writes.append(1) or _REAL_WRITE(*a, **k))
    scene = _fresh(CRANE)
    r = build.model_roots(scene)[0]
    assert bpy.ops.fresing.copy(names=r.name) == {"FINISHED"}
    note = clip_file.core.read_note()
    assert note["pending"] and not writes and not os.path.isfile(clip_file.core.blend_path(note))
    assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}     # the same project: from memory, nothing written
    assert not writes and bpy.ops.fresing.paste.poll()
    _fresh()                                                           # another project opened: written on the way
    assert writes == [1] and os.path.isfile(clip_file.core.blend_path(note))
    assert not clip_file.core.read_note().get("pending")
    assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}
    assert list(roots(bpy.context.scene)) == ["TEST.CRANE"]
    # another app asks: its request file is answered by the waiting Copy's timer (here: called as the timer would)
    scene = _fresh(CRANE)
    assert bpy.ops.fresing.copy(names=build.model_roots(scene)[0].name) == {"FINISHED"}
    note = clip_file.core.read_note()
    assert clip_file._poll() == clip_file.POLL                         # nothing asked: still waiting
    open(clip_file._want(clip_file.core.folder(), note), "w").close()
    assert clip_file._poll() is None and os.path.isfile(clip_file.core.blend_path(note))
    assert not os.path.exists(clip_file._want(clip_file.core.folder(), note))
    # another app's Copy not answered in time: plain words
    other = dict(note, pid=note["pid"] + 1, blend=clip_file.core.blend_name(note["pid"] + 1, 1), pending=True)
    clip_file.core.write_note(other)
    monkeypatch.setattr(clip_file, "WAIT", 0.3)
    with pytest.raises(RuntimeError, match="did not answer"):
        clip_file.paste(bpy.context.scene, clip_file.core.read_note())
    # the copied model removed before another project opened: the note goes, nothing to paste
    scene = _fresh(CRANE)
    r = build.model_roots(scene)[0]
    assert bpy.ops.fresing.copy(names=r.name) == {"FINISHED"}
    bpy.data.objects.remove(r)
    _fresh()
    assert clip_file.core.read_note() is None and not bpy.ops.fresing.paste.poll()


_REAL_WRITE = clip_file._write_blend


def test_paste_twice_shares_the_looks_and_meshes_this_project_has(tmp_path):
    """Task 0708 (review 0668 H 7): the crane pasted twice into a project with the crane made its own copies of the
    app's looks and part meshes each time – materials 10 -> 19 -> 28 ("FR Colour #333333.001", ".002" …), meshes 14 ->
    27 -> 40. The same look and the same mesh are now this project's own; a look that differs still comes along."""
    import re
    scene = _fresh(CRANE)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Projekt Kräne A.blend"))
    assert bpy.ops.fresing.copy(names=build.model_roots(scene)[0].name) == {"FINISHED"}
    scene = _fresh(CRANE)
    m0, me0 = len(bpy.data.materials), len(bpy.data.meshes)
    for _k in range(2):
        assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}
        assert len(bpy.data.materials) == m0 and len(bpy.data.meshes) == me0
        assert not [m.name for m in bpy.data.materials if re.search(r"\.\d{3}$", m.name)]
    assert sorted(roots(scene)) == ["TEST.CRANE", "TEST.CRANE (2)", "TEST.CRANE (3)"]
    for r in build.model_roots(scene):                                 # every copy painted with this project's looks
        parts = [o for o in r.children_recursive if o.type == "MESH"]
        assert parts and all(sl.material is None or sl.material.library is None
                             for o in parts for sl in o.material_slots)
    # a look that differs here: its own material comes along
    scene = _fresh(CRANE)
    g = next(g for g in scene.fresing.groups if any(o.get(build.PROP_GROUP) == g.name for o in scene.objects))
    from fresing_render.blender import materials
    mat = materials.group_material(g)
    mat["fr_wear"] = 0.75                                              # (as another wear setting leaves it)
    m0 = len(bpy.data.materials)
    assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}
    assert len(bpy.data.materials) > m0


def _rows(scene):
    return [(it.obj.name if it.obj else None, it.depth, it.parent_index, it.label, it.same, it.parts)
            for it in scene.fresing.tree]


def test_a_paste_adds_its_rows_and_reads_the_boxes_once(tmp_path, monkeypatch):
    """Task 0708 (review 0669 G5): a paste or a bring made 2 Structure's list again from the whole project and read
    every part's box one by one, three times – the last passes over the whole model. Now the new model's rows are
    added at the end (the same rows a full rebuild gives) and every model's box is read in one pass."""
    from fresing_render.blender import logic, tree
    scene = _fresh(CRANE)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "crane.blend"))
    assert bpy.ops.fresing.copy(names=build.model_roots(scene)[0].name) == {"FINISHED"}
    tree.rebuild(scene)
    scene.fresing.tree[0].label = "kept"                                # a full rebuild would write the name again
    calls = []
    real = place.bounds_many
    monkeypatch.setattr(place, "bounds_many", lambda sc, obs: calls.append(len(obs)) or real(sc, obs))
    for _k in range(2):
        assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}
    assert calls == [2, 3]                                              # one pass per paste, every model in it
    assert scene.fresing.tree[0].label == "kept"
    got = _rows(scene)
    scene.fresing.tree[0].label = scene.fresing.tree[0].obj.get(build.PROP_NAME)
    logic.drop_tree_cache()
    tree.rebuild(scene)
    assert _rows(scene)[1:] == got[1:] and scene.fresing.model_count == 3
    # the boxes: the same as each part's eight corners, and the three cranes stand apart
    boxes = []
    for r in build.model_roots(scene):
        lo, hi = place.bounds(scene, r)
        c = np.array([list(m.matrix_world @ Vector(b)) for m in place._meshes(scene, r) for b in m.bound_box])
        assert np.allclose(lo, c.min(axis=0), atol=1e-5) and np.allclose(hi, c.max(axis=0), atol=1e-5)
        boxes.append((lo, hi))
    for i in range(3):
        for j in range(i + 1, 3):
            (a, b), (c, d) = boxes[i], boxes[j]
            assert b.x <= c.x or d.x <= a.x


# ---------------------------------------------------------------------------------------------------------------------
# task 0835a: paint schemes come along; every type of saved field goes through once
# ---------------------------------------------------------------------------------------------------------------------

def _plain(v):
    if isinstance(v, bpy.types.ID):
        return str(v.get(build.PROP_NAME, v.name)).split(" (")[0]
    if isinstance(v, float):
        return round(v, 4)
    if hasattr(v, "__len__") and not isinstance(v, str):
        return tuple(_plain(x) for x in v)
    return v


def _fields(item, seen: set, skip=()) -> dict:
    """Every saved setting of a property group item as plain values; ``seen`` collects the types met."""
    out = {}
    for p in item.bl_rna.properties:
        k = p.identifier
        if k == "rna_type" or k in skip or p.is_readonly and p.type != "COLLECTION":
            continue
        seen.add(p.type)
        v = getattr(item, k)
        out[k] = [_fields(x, seen, skip) for x in v] if p.type == "COLLECTION" else _plain(v)
    return out


SCHEMES = ("Standard", "Night", "Kunde Müller")


def _scheme_project(path, names):
    """The crane with its joints, a label, a way cover and group looks of its own, saved with the paint schemes."""
    scene = _fresh(CRANE)
    lesson.run(scene, "crane")
    animation.clear_keys(scene)
    s = scene.fresing
    boom = next(o for o in scene.objects if o.get(build.PROP_NAME) == "BOOM")
    gname = boom[build.PROP_GROUP]
    entry = s.project_materials.add()
    entry.name, entry.title, entry.data, entry.listed = "own:test", "Test paint", "{}", True
    g = s.groups[gname]
    g.wear, g.rust, g.fin_size, g.fin_angle, g.fin_amount = 0.4, 0.3, 0.004, 0.5, 0.6
    g["mat_key"] = "own:test"
    c = s.callouts.add()
    c.text, c.part, c.local, c.enabled = "Boom", boom, (0.1, 0.2, 0.3), False
    w = s.waycovers.add()
    w.name, w.axis, w.total, w.drawn_at, w.flip, w.housing_counts = "Cover", "Trolley", 0.7, 0.1, True, True
    sec = w.sections.add()
    sec["joint"], sec["uids"] = "Trolley", boom[build.PROP_UID]
    for i, name in enumerate(names):
        g = s.groups[gname]
        g.color = ("#112233", "RAL 5010", "#AA5500")[i]
        logic.save_scheme(s, name).queue_on = i != 1
    s.groups[gname].color = "#112233"
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return scene, gname


def _state(scene, gname, group_here=None):
    s = scene.fresing
    seen: set = set()
    boom = [o for o in scene.objects if o.get(build.PROP_NAME) == "BOOM"][-1]
    schemes = {sch.name: (sch.queue_on, _fields(next(lk for lk in sch.looks if lk.group == (group_here or gname)),
                                                seen, skip=("group",))) for sch in s.schemes}
    out = {"group": _fields(s.groups[group_here or gname], seen, skip=("name", "count", "faces", "by_rules")),
           "material": _fields(s.project_materials["own:test"], seen),
           "schemes": schemes,
           "label": _fields(next(c for c in s.callouts if c.part == boom), seen, skip=("part",)),
           "joint": _fields(joints.find(scene, "Boom"), seen, skip=("name", "frame", "motion", "members")),
           "cover": _fields(s.waycovers[0], seen, skip=("uids",))}
    return out, seen


@pytest.mark.parametrize("names", [SCHEMES[:1], SCHEMES])
@pytest.mark.parametrize("how", ["paste", "bring"])
def test_paint_schemes_come_along(tmp_path, names, how):
    """Task 0835a (review 0829c C1): a project with a saved paint scheme could not be pasted into another project or
    added to it ("FRSchemeLook.color expected a string type, not tuple")."""
    path = str(tmp_path / "Farben.blend")
    scene, gname = _scheme_project(path, names)
    want, _seen = _state(scene, gname)
    root = build.model_roots(scene)[0]
    assert bpy.ops.fresing.copy(names=root.name) == {"FINISHED"}
    scene = _fresh()
    if how == "paste":
        assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}
    else:
        copy.bring(scene, path)
    got, seen = _state(scene, gname)
    assert got == want
    types = {r["type"] for r in json.load(open(os.path.join(DATA, "compat", "fields.json")))["fields"].values()}
    assert types <= seen, types - seen


def test_a_scheme_of_the_same_name_gets_the_looks_it_lacks(tmp_path):
    """The other project has a scheme "Standard" of its own and its group looks different: both looks stand in it."""
    path = str(tmp_path / "Farben.blend")
    scene, gname = _scheme_project(path, SCHEMES[:1])
    scene = _fresh(CRANE)
    s = scene.fresing
    s.groups[gname].color = "#00FF00"
    logic.save_scheme(s, "Standard")
    copy.bring(scene, path)
    looks = {lk.group: lk.color for lk in s.schemes["Standard"].looks}
    assert [sch.name for sch in s.schemes] == ["Standard"]
    assert looks[gname] == "#00FF00" and looks[gname + " (2)"] == "#112233"
