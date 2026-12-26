"""Task 0835h, the independent tester's file: tries to break "review notes stay with their project". A FAILING test
is a finding; the passing ones held."""
import json
import math
import os
import shutil
import time

import pytest

bpy = pytest.importorskip("bpy")
from test_review_notes_0835h import (JOINT, WHO, addon, base, built, content, lines, mark, marks, me, new,  # noqa: E402,F401
                                     open_, picture, save_as, session)

from fresing_render.blender import animation, clip_file, compat, helper, joints  # noqa: E402
from fresing_render.blender import review_marks as M  # noqa: E402
from fresing_render.blender import review_proposals as P  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.blender import review_try as RT  # noqa: E402
from fresing_render.core import review_store as S  # noqa: E402

rad = math.radians


def pid_of(folder):
    with open(os.path.join(str(folder), "project.json"), encoding="utf-8") as fh:
        return json.load(fh)["project"]


# ------------------------------------------------------------------ A: Save As, chains, incremental, failures

def test_never_saved_then_saved_twice(base, tmp_path):
    bpy.ops.wm.read_homefile(use_empty=True)
    assert R.state()["kind"] == "unsaved"
    sc = save_as(tmp_path / "one.blend")
    assert R.state(sc)["kind"] == "none" and R._SAVES == []
    sc = save_as(tmp_path / "two.blend")
    assert R.state(sc)["kind"] == "none" and os.listdir(tmp_path).count("two_review") == 0


def test_chain_a_b_a(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile()
    a_was = content(tmp_path / "a_review")
    sc = save_as(tmp_path / "b.blend")
    mark(sc, "Trolley")
    b_was = content(tmp_path / "b_review")
    sc = save_as(tmp_path / "a.blend")
    assert content(tmp_path / "a_review") == a_was and content(tmp_path / "b_review") == b_was
    d = R.state(sc)
    assert d["kind"] == "other"
    with pytest.raises(M.No):
        mark(sc)
    sc = open_(tmp_path / "a.blend")
    assert R.state(sc)["kind"] == "other"
    assert bpy.ops.fresing.review_notes(action="ASIDE") == {"FINISHED"}
    assert marks(sc) == {"Boom", "Trolley"}
    assert content(tmp_path / "a (old)_review") == a_was and content(tmp_path / "b_review") == b_was
    assert len({pid_of(tmp_path / n) for n in ("a_review", "b_review", "a (old)_review")}) == 3
    assert marks(open_(tmp_path / "a.blend")) == {"Boom", "Trolley"}


def test_chain_a_b_c_without_saving_between(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    for n in "bcd":
        sc = save_as(tmp_path / f"{n}.blend")
        assert marks(sc) == {"Boom"}, n
    assert len({pid_of(tmp_path / f"{n}_review") for n in "abcd"}) == 4
    for n in "abcd":
        assert marks(open_(tmp_path / f"{n}.blend")) == {"Boom"}, n


def test_incremental_save(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile(incremental=True)
    M._clean()
    sc = bpy.context.scene
    print(bpy.data.filepath, os.listdir(tmp_path))
    assert marks(sc) == {"Boom"}
    assert os.path.isdir(R.folder()) and pid_of(R.folder()) != pid_of(tmp_path / "a_review")


def test_failed_save_as_leaves_all(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    was = content(R.folder())
    with pytest.raises(RuntimeError):
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "no" / "such" / "x.blend"))
    print("SAVES", R._SAVES)
    assert R.state(sc)["kind"] == "own" and content(R.folder()) == was
    sc = save_as(tmp_path / "b.blend")
    assert marks(sc) == {"Boom"} and content(tmp_path / "a_review") == was
    assert R._SAVES == []


def test_save_as_with_a_try_open(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    mark(sc, "Trolley")
    j = sc.fresing.joints["Boom"]
    old = j.rot_max
    RT.open_try(sc, "joint", j, "rot_max", rad(80))
    sc = save_as(tmp_path / "b.blend")
    assert RT.blocked(sc) and sc.fresing.joints["Boom"].rot_max == pytest.approx(rad(80))
    assert R.state(sc)["kind"] == "own"
    was = content(tmp_path / "a_review")
    assert not RT.apply_try(sc).get("not_written")
    assert content(tmp_path / "a_review") == was
    assert open_(tmp_path / "b.blend").fresing.joints["Boom"].rot_max == pytest.approx(old)


def test_relative_and_odd_paths(base, tmp_path, monkeypatch):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    sub = tmp_path / "Zeichnung é ü [1].v2 %s"
    sub.mkdir()
    sc = save_as(sub / "krän 1.2.blend")
    assert marks(sc) == {"Boom"} and os.path.isdir(sub / "krän 1.2_review")
    monkeypatch.chdir(tmp_path)
    bpy.ops.wm.save_as_mainfile(filepath="rel.blend")
    print("filepath", bpy.data.filepath)
    M._clean()
    sc = bpy.context.scene
    assert marks(sc) == {"Boom"} and R.state(sc)["kind"] == "own"


def test_link_to_folder_path(base, tmp_path):
    """The project's own directory reached through a link: a mark goes to one place."""
    (tmp_path / "real").mkdir()
    os.symlink(tmp_path / "real", tmp_path / "way")
    sc = new(base, tmp_path / "real" / "a.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile()
    sc = save_as(tmp_path / "way" / "a.blend")            # the same file on the disk, another way to it
    print(R.state(sc), os.listdir(tmp_path / "real"))
    assert marks(sc) == {"Boom"}


# ------------------------------------------------------------------ B: copies made outside the app

def test_a_file_copied_in_the_file_manager_after_save_as(base, tmp_path):
    """Save As, close; the new project's file and folder are copied to another place by a tool that gives the file a
    new time (a zip, a cloud disk): its own notes must still be its own."""
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile()
    save_as(tmp_path / "b.blend")
    bpy.ops.wm.read_homefile(use_empty=True)
    os.utime(tmp_path / "b.blend", (time.time() + 3600, time.time() + 3600))
    sc = open_(tmp_path / "b.blend")
    print(R.state(sc))
    assert R.state(sc)["kind"] == "own" and marks(sc) == {"Boom"}


def test_first_mark_then_file_time_changes(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    bpy.ops.wm.read_homefile(use_empty=True)
    os.utime(tmp_path / "a.blend", (time.time() + 3600, time.time() + 3600))
    sc = open_(tmp_path / "a.blend")
    print(R.state(sc))
    assert R.state(sc)["kind"] in ("own", "unknown") and R.state(sc)["choices"]


def test_whole_project_copied_then_save_as_over(base, tmp_path):
    """a + a_review copied by hand as b + b_review (one id). Then a gets a mark and is saved as b."""
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile()
    shutil.copy2(tmp_path / "a.blend", tmp_path / "b.blend")
    shutil.copytree(tmp_path / "a_review", tmp_path / "b_review")
    sc = open_(tmp_path / "a.blend")
    mark(sc, "Trolley")
    sc = save_as(tmp_path / "b.blend")
    print(R.state(sc), marks(sc))
    assert marks(sc) == {"Boom", "Trolley"} or R.state(sc)["says"], "the Trolley mark is silently not there"


def test_file_copied_alone_opens_and_asks(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile()
    was = content(tmp_path / "a_review")
    shutil.copy2(tmp_path / "a.blend", tmp_path / "copy.blend")
    sc = open_(tmp_path / "copy.blend")
    assert R.state(sc)["kind"] == "missing"
    assert bpy.ops.fresing.review_notes(action="NEW") == {"FINISHED"}
    mark(sc, "Trolley")
    assert marks(sc) == {"Trolley"} and content(tmp_path / "a_review") == was
    bpy.ops.wm.save_mainfile()
    assert marks(open_(tmp_path / "copy.blend")) == {"Trolley"}


# ------------------------------------------------------------------ C: odd folders in the way

def _odd(folder, kind, src):
    if kind == "empty":
        os.makedirs(folder)
    elif kind == "only sub-folders":
        os.makedirs(os.path.join(folder, "in"))
        os.makedirs(os.path.join(folder, "pictures"))
    elif kind == "user file":
        os.makedirs(folder)
        open(os.path.join(folder, "notes.txt"), "w").write("mine")
    elif kind == "colleague notes":
        os.makedirs(os.path.join(folder, "in"))
        open(os.path.join(folder, "in", "x.frnotes"), "w").write(json.dumps(
            {"e": "note", "id": "n1", "n": 1, "w": "x-0123456789", "t": "", "text": "old project's"}) + "\n")
    elif kind == "no project.json":
        shutil.copytree(src, folder)
        os.remove(os.path.join(folder, "project.json"))
    elif kind == "a file":
        open(folder, "w").write("x")
    elif kind == "link":
        os.symlink(src, folder)
    elif kind == "dangling link":
        os.symlink(folder + "_nowhere", folder)
    elif kind == "json empty id":
        shutil.copytree(src, folder)
        json.dump({"review": 1, "project": ""}, open(os.path.join(folder, "project.json"), "w"))
    elif kind == "json surrogate id":
        shutil.copytree(src, folder)
        open(os.path.join(folder, "project.json"), "w").write('{"review": 1, "project": "\\ud800"}')
    elif kind == "json list":
        shutil.copytree(src, folder)
        open(os.path.join(folder, "project.json"), "w").write("[1]")
    elif kind == "json is a folder":
        shutil.copytree(src, folder)
        os.remove(os.path.join(folder, "project.json"))
        os.makedirs(os.path.join(folder, "project.json"))


ODD = ["empty", "only sub-folders", "user file", "colleague notes", "no project.json", "a file", "link",
       "dangling link", "json empty id", "json surrogate id", "json list", "json is a folder"]


@pytest.mark.parametrize("kind", ODD)
def test_save_as_onto_an_odd_folder(base, tmp_path, kind):
    """Notes come along or one line with a way out that works; never an exception, never a write elsewhere."""
    sc = new(base, tmp_path / "z.blend")
    mark(sc, "Trolley")
    z = content(tmp_path / "z_review")
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    a = content(tmp_path / "a_review")
    _odd(str(tmp_path / "b_review"), kind, str(tmp_path / "z_review"))
    sc = save_as(tmp_path / "b.blend")
    d = R.state(sc)
    print(kind, d["kind"], d["says"], d["choices"])
    if marks(sc) != {"Boom"}:
        assert d["says"] and d["choices"]
        with pytest.raises(M.No):
            mark(sc)
        done = {}
        for act, _w in d["choices"]:
            try:
                done[act] = bpy.ops.fresing.review_notes(action=act)
            except RuntimeError as exc:
                done[act] = str(exc)
            print(act, done[act], R.state(sc)["kind"], R.state(sc)["says"])
            if R.state(sc)["kind"] == "own":
                break
        assert R.state(sc)["kind"] == "own", done
        mark(sc)
        assert "Boom" in marks(sc)
    assert content(tmp_path / "a_review") == a and content(tmp_path / "z_review") == z


@pytest.mark.parametrize("kind", ODD)
def test_first_mark_with_an_odd_folder(base, tmp_path, kind):
    """A project without notes: a folder with somebody's notes is asked about, anything else in words."""
    sc = new(base, tmp_path / "z.blend")
    mark(sc, "Trolley")
    z = content(tmp_path / "z_review")
    _odd(str(tmp_path / "b_review"), kind, str(tmp_path / "z_review"))
    sc = new(base, tmp_path / "b.blend")
    d = R.state(sc)
    print(kind, d["kind"], d["says"], d["choices"])
    try:
        mark(sc)
        assert marks(sc) == {"Boom"}
        assert kind not in ("colleague notes",), "an earlier project's folder (a colleague's notes) taken unasked"
    except M.No as exc:
        print("No:", exc)
        assert str(exc)
        assert R.state(sc)["choices"] or kind in ("a file", "dangling link")
    if R.state(sc)["choices"]:
        for act in ("TAKE", "ASIDE"):
            if act in [a for a, _ in R.state(sc)["choices"]]:
                print(act, bpy.ops.fresing.review_notes(action=act), R.state(sc))
                if act == "TAKE" and kind != "link":
                    assert R.state(sc)["kind"] == "own", "said 'yes', still asked"
                    mark(sc)
    assert content(tmp_path / "z_review") == z


def test_damaged_project_json_then_save_as(base, tmp_path):
    """The folder's own file is unreadable while the project is open (lists still open, says so): Save As must not
    lose the marks without a way to them."""
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile()
    open(tmp_path / "a_review" / "project.json", "w").write("{")
    assert marks(sc) == {"Boom"}
    sc = save_as(tmp_path / "b.blend")
    d = R.state(sc)
    print(d, marks(sc))
    assert marks(sc) == {"Boom"} or "BRING" in [a for a, _ in d["choices"]], d


# ------------------------------------------------------------------ D: several scenes, templates, undo, look-only

def test_two_scenes_one_identity_after_save_as(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    bpy.ops.scene.new(type="LINK_COPY")
    b = next(s for s in bpy.data.scenes if s != sc)
    bpy.ops.scene.new(type="EMPTY")
    sc2 = save_as(tmp_path / "b.blend")
    ids = {R.project_id(s) for s in bpy.data.scenes}
    assert len(ids) == 1 and all(R.state(s)["kind"] == "own" for s in bpy.data.scenes), ids
    bpy.ops.wm.save_mainfile()
    open_(tmp_path / "b.blend")
    assert len({s.get(R.STAMP) for s in bpy.data.scenes if R.STAMP in s}) == 1
    assert all(R.state(s)["kind"] == "own" for s in bpy.data.scenes)


# (a real undo needs the real Blender: tried by hand there – mark, Save As, 3 x Ctrl+Z, mark, redo, a try, Save As,
# Ctrl+Z, save, open all three: held)

def test_look_only_project_saved_as(base, tmp_path, monkeypatch):
    """A project of a newer app: Blender's Save As must neither fail nor write into the first project's folder."""
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile()
    a = content(tmp_path / "a_review")
    sc = open_(tmp_path / "a.blend")
    monkeypatch.setattr(R, "may_write", lambda: False)
    stamp = sc.get(R.STAMP)
    sc = save_as(tmp_path / "b.blend")
    print(R.state(sc), os.listdir(tmp_path))
    assert content(tmp_path / "a_review") == a and sc.get(R.STAMP) == stamp
    assert R.state(sc)["kind"] == "own" and marks(sc) == {"Boom"}
    sc = open_(tmp_path / "b.blend")
    assert R.state(sc)["kind"] == "own" and marks(sc) == {"Boom"}


def test_no_motions_the_line_still_stands(base, tmp_path, monkeypatch):
    """A project whose review folder holds only change-list lines and that has no motion: what went wrong with the
    copy is said in the list too, not only once in Save As' message."""
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    s = sc.fresing
    for a in s.animations:
        a.blocks.clear()
    for lst in (s.lead_motions, s.mechanisms, s.cylinders, s.joints):
        lst.clear()
    M.refresh(sc)
    assert M.S["rows"] == []
    monkeypatch.setattr(S, "copy_to", lambda *_a, **_k: (_ for _ in ()).throw(S.Refused("no room")))
    sc = save_as(tmp_path / "b.blend")
    assert R.after_save_as()
    assert "no room" in M.S["no_store"], repr(M.S["no_store"])


def test_folder_removed_or_swapped_while_open(base, tmp_path):
    sc = new(base, tmp_path / "z.blend")
    mark(sc, "Trolley")
    z = content(tmp_path / "z_review")
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    shutil.move(tmp_path / "a_review", tmp_path / "elsewhere")
    shutil.copytree(tmp_path / "z_review", tmp_path / "a_review")
    with pytest.raises(M.No):
        mark(sc)
    assert content(tmp_path / "a_review") == z
    with pytest.raises(S.Refused):
        R.store(sc)


def test_two_windows_one_project(base, tmp_path):
    """Another Blender on the same project marks first and saves; this one (opened before) is asked or fits – never a
    second folder, never a write as another project."""
    sc = new(base, tmp_path / "a.blend")
    st = S.Store(str(tmp_path / "a_review"), {"id": "w-ffffffff", "name": "Other"})
    st.make(S.fingerprint(str(tmp_path / "a.blend")))
    os.utime(tmp_path / "a.blend", (time.time() + 60, time.time() + 60))    # the other window saved
    d = R.state(sc)
    print(d)
    assert d["kind"] == "unknown" and d["choices"]


# ------------------------------------------------------------------ E: tries

def test_shared_answer_follows_the_scene(base, tmp_path):
    """The parts are linked into a second scene AFTER the try was opened and looked at once."""
    a = new(base, tmp_path / "a.blend")
    b = bpy.data.scenes.new("Later")
    RT.open_try(a, "joint", a.fresing.joints["Boom"], "rot_max", rad(80))
    assert RT.blocked(b) == ""
    for o in list(a.objects):
        b.collection.objects.link(o)
    assert RT.blocked(b), "the second scene shows the tried parts now and says nothing"


def test_copy_from_a_second_scene_while_the_first_has_a_try(base, tmp_path):
    a = new(base, tmp_path / "a.blend")
    bpy.ops.scene.new(type="LINK_COPY")
    b = next(s for s in bpy.data.scenes if s != a)
    old = a.fresing.joints["Trolley"].slide_max
    RT.open_try(a, "joint", a.fresing.joints["Boom"], "value", rad(20))
    root = next(o for o in b.objects if o.parent is None and o.type == "EMPTY")
    where = tmp_path / "clip"
    where.mkdir()
    before = {o.name: o.matrix_world.copy() for o in a.objects}
    why = clip_file.write(b, [root], "x", str(where), lazy=False)
    print("why", why, os.listdir(where))
    assert RT.STAMP in a and joints.get_value(a.fresing.joints["Boom"]) == pytest.approx(rad(20))
    bpy.context.view_layer.update()
    f = next(p for p in os.listdir(where) if p.endswith(".blend"))
    with bpy.data.libraries.load(str(where / f), link=False) as (src, dst):
        dst.scenes = list(src.scenes)
    got = [s for s in dst.scenes if len(s.fresing.joints)][0]
    j = next(x for x in got.fresing.joints if x.name.startswith("Boom"))
    assert joints.get_value(j) == pytest.approx(0.0, abs=1e-6)
    assert all(RT.STAMP not in s and RT.SAVING not in s for s in dst.scenes)


# ------------------------------------------------------------------ F: damaged lines, every field, every kind

JUNK = [None, True, 5, -1, 1e999, "x", "", [], [1, [2]], {}, {"a": {"b": 1}}, [None], "é" * 1500]


def _write(folder, rows):
    with open(os.path.join(folder, WHO + ".frreview"), "wb") as fh:
        fh.write(b"\n".join(json.dumps(r).encode() for r in rows) + b"\n")


@pytest.mark.parametrize("what", ["mark", "check"])
def test_every_field_damaged_hides_one_mark(base, tmp_path, what):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    mark(sc, "Trolley")
    f = R.folder()
    rows = [json.loads(r) for r in open(os.path.join(f, WHO + ".frreview"), "rb").read().splitlines()]
    bad = []
    if what == "check":
        base_ln = dict(rows[0], e="check", checks=[{"id": "limit", "level": "look", "says": "x"}])
    else:
        base_ln = rows[0]
    keys = set(base_ln) | {"scene", "checks", "print", "says"}
    cases = [(k, v) for k in sorted(keys) for v in JUNK]
    if what == "check":
        cases += [("checks", [{"id": i, "level": lv, "says": s}]) for i in ([], {}, None, 5) for lv in ("fine", "look")
                  for s in ("x",)] + [("checks", [{"id": "a", "level": lv, "says": "x"}]) for lv in ([], {}, None)]
    if isinstance(base_ln.get("thing"), dict):
        cases += [("thing", dict(base_ln["thing"], **{k: v})) for k in base_ln["thing"] for v in JUNK]
    if isinstance(base_ln.get("parts"), dict):
        cases += [("parts", dict(base_ln["parts"], **{k: v})) for k in base_ln["parts"] for v in JUNK[:9]]
    for k, v in cases:
        rows2 = [dict(base_ln, **{k: v}), rows[1]] if what == "mark" else rows + [dict(base_ln, **{k: v})]
        _write(f, rows2)
        M.S["deep"] = {}
        try:
            ok = "Trolley" in marks(sc) and not M.S["no_store"]
        except Exception as exc:  # noqa: BLE001
            ok, exc_s = False, repr(exc)
            bad.append((k, v, exc_s))
            continue
        if not ok:
            bad.append((k, v, M.S["no_store"]))
    print(len(cases), "cases", len(bad), "bad")
    assert not bad, bad[:12]


def test_damaged_lines_of_the_other_kinds(base, tmp_path):
    """run / record / record.set / note / state lines with wrong types: the change list and the notes a helper reads."""
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    ses = session(sc)
    assert "card" in helper.call(ses, "hide_parts", {"parts": ["COVER"]})
    f = R.folder()
    rows = [json.loads(r) for r in open(os.path.join(f, WHO + ".frreview"), "rb").read().splitlines()]
    note = {"e": "note", "id": "note-1", "n": 1, "t": "", "w": WHO, "by": "", "v": 1, "text": "hello"}
    state = dict(note, e="state", n=2, state="done")
    rec = next(r for r in rows if r["e"] == "record")
    rset = dict(rec, e="record.set", n=5, state="skipped")
    pr = ses.project if hasattr(ses, "project") else helper.Project(sc)
    bad = []
    n = 0
    for base_ln in (rec, rset, note, state, next((r for r in rows if r["e"] == "run"), note)):
        for k in base_ln:
            for v in JUNK:
                n += 1
                _write(f, rows + [note, dict(base_ln, **{k: v, "id": base_ln["id"] if k != "id" else v})])
                for name, call in (("changes", lambda: pr.changes("proposed")), ("notes", lambda: pr.notes("open")),
                                   ("marks", lambda: marks(sc))):
                    try:
                        got = call()
                        json.dumps(got if name != "marks" else 0)
                        if name == "marks" and got != {"Boom"}:
                            bad.append((base_ln["e"], k, v, name, got))
                    except Exception as exc:  # noqa: BLE001
                        bad.append((base_ln["e"], k, v, name, repr(exc)))
    print(n, len(bad))
    assert not bad, bad[:14]


def test_a_failing_file_beside_the_others(base, tmp_path):
    """Two writers; one file damaged as a whole (binary, a folder, not readable): the other's marks stay."""
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    f = R.folder()
    open(os.path.join(f, "w-aaaaaaaa.frreview"), "wb").write(os.urandom(5000) + b"\n" * 50)
    os.makedirs(os.path.join(f, "w-bbbbbbbb.frreview"))
    open(os.path.join(f, "w-cccccccc.frreview"), "wb").write(b"\xef\xbb\xbf{}\n\x00\x00\n")
    assert marks(sc) == {"Boom"} and M.S["no_store"] == ""
    save_as(tmp_path / "b.blend")
    assert marks(bpy.context.scene) == {"Boom"}


# ------------------------------------------------------------------ G: how long it takes

def test_time_with_many_files(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    ln = open(os.path.join(R.folder(), WHO + ".frreview"), "rb").read()
    for i in range(300):
        w = f"w-{i:08x}"
        open(os.path.join(R.folder(), w + ".frreview"), "wb").write(ln.replace(WHO.encode(), w.encode()))
    for i in range(300):
        d = tmp_path / f"p{i}_review"
        d.mkdir()
        (d / "project.json").write_text('{"project": "x%d"}' % i)
    t = time.thread_time()
    for _ in range(20):
        R.state(sc)
    own = (time.thread_time() - t) / 20 * 1000
    t0 = time.perf_counter()
    M.refresh(sc)
    ref = (time.perf_counter() - t0) * 1000
    shutil.move(R.folder(), tmp_path / "gone")
    t = time.thread_time()
    for _ in range(20):
        R.state(sc)
    miss = (time.thread_time() - t) / 20 * 1000
    print(f"TIMES state own {own:.2f} ms, refresh {ref:.1f} ms, state missing {miss:.2f} ms")
    assert own < 20 and miss < 100


# ------------------------------------------------------------------ H: cards that fail, before / after in full

SKIP = {"rna_type", "live_update"}


def rna(item, depth=0):
    out = {}
    for p in item.bl_rna.properties:
        k = p.identifier
        if k in SKIP or p.type == "FUNCTION":
            continue
        try:
            v = getattr(item, k)
        except Exception:  # noqa: BLE001
            continue
        if p.type == "COLLECTION":
            if depth < 4:
                out[k] = [rna(x, depth + 1) for x in v]
        elif p.type == "POINTER":
            out[k] = getattr(v, "name", None) if v is not None else None
        elif p.type == "FLOAT":
            out[k] = [round(float(x), 5) for x in v] if getattr(p, "is_array", False) else round(float(v), 5)
        else:
            out[k] = tuple(v) if getattr(p, "is_array", False) else (sorted(v) if isinstance(v, set) else v)
    return out


def curves(idb):
    ad = getattr(idb, "animation_data", None)
    if ad is None or ad.action is None:
        return None
    out = []
    for lay in ad.action.layers:
        for st in lay.strips:
            for bag in st.channelbags:
                for fc in bag.fcurves:
                    out.append((fc.data_path, fc.array_index, [(round(k.co[0], 3), round(k.co[1], 4), k.interpolation)
                                                               for k in fc.keyframe_points]))
    return sorted(out)


def full(sc):
    bpy.context.view_layer.update()
    obs = {}
    for o in sc.objects:
        props = {}
        for k in o.keys():
            v = o[k]
            props[k] = [round(float(x), 4) if isinstance(x, (int, float)) else str(x) for x in v] \
                if hasattr(v, "__len__") and not isinstance(v, (str, bytes)) and not hasattr(v, "keys") else \
                (round(v, 5) if isinstance(v, float) else str(v))
        obs[o.name] = (o.parent.name if o.parent else "", [round(x, 4) for r in o.matrix_world for x in r],
                       o.hide_render, o.hide_viewport, o.hide_get(), [m.name if m else None for m in
                                                                     (sl.material for sl in o.material_slots)],
                       len(o.constraints), props, curves(o), sorted(c.name for c in o.users_collection))
    return {"fresing": rna(sc.fresing), "objects": obs, "frame": sc.frame_current,
            "range": (sc.frame_start, sc.frame_end), "camera": sc.camera.name if sc.camera else "",
            "world": sc.world.name if sc.world else "", "scene": {k: str(sc[k])[:300] for k in sc.keys()
                                                                  if k != "fresing"},
            "curves": curves(sc), "actions": len(bpy.data.actions),
            "engine": sc.render.engine, "view": (sc.view_settings.look, sc.view_settings.exposure)}


HARMLESS = ("/fresing/joints_index", "/fresing/bounds_", "/objects/FR Floor[1]", "/fresing/last_message",
            "/scene/fr_anim_kept", "/scene/fr_clamps")


def diff(a, b, at=""):
    return [d for d in _diff(a, b, at) if not d.startswith(HARMLESS) and "fr_hidden: <none> -> False" not in d]


def _diff(a, b, at=""):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in sorted(set(a) | set(b), key=str):
            out += _diff(a.get(k, "<none>"), b.get(k, "<none>"), f"{at}/{k}")
        return out
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)) and len(a) == len(b):
        out = []
        for i, (x, y) in enumerate(zip(a, b)):
            out += _diff(x, y, f"{at}[{i}]")
        return out
    if isinstance(a, float) and isinstance(b, float) and abs(a - b) < 2e-4:
        return []
    return [] if a == b else [f"{at}: {str(a)[:120]} -> {str(b)[:120]}"]


CARDS = {
    "hide": ("hide_parts", {"parts": ["COVER"]}),
    "hide two": ("hide_parts", {"parts": ["COVER", "BOOM"]}),
    "material": ("set_look", {"parts": ["COVER"], "material": "aluminium_anodized_color", "colour": "RAL 5010", "wear": 0.4}),
    "material two": ("set_look", {"parts": ["COVER", "BOOM"], "material": "aluminium_anodized_color", "colour": "RAL 3020"}),
    "light": ("light_look", {"look": "SUN"}),
    "light studio": ("light_look", {"look": "OVERCAST"}),
    "surroundings": ("surroundings", {"where": "SEA", "sun_height": 20.0}),
    "joint": ("add_joint", JOINT),
    "joint limits": ("add_joint", dict(JOINT, low=-20.0, high=30.0)),
    "camera": ("add_camera", {"view": "FRONT"}),
    "scene": ("save_scene", {"name": "Fresh scene"}),
    "animation": ("new_animation", {"name": "Fresh film"}),
    "step": ("add_joint_step", {"animation": "Boom up", "joint": "Boom", "to": 10.0, "seconds": 2.0}),
    "label": ("add_label", {"part": "COVER", "text": "Hello"}),
    "captions": ("captions", {"animation": "Boom up", "on": True}),
    "build": ("build_animation", {"animation": "Boom up"}),
    "queue": ("queue_render", {"kind": "ANIMATION", "name": "Boom up"}),
}


def _fix(sc, ses, records):
    """A card of several set records, as propose_fix makes them (without a note)."""
    from fresing_render.core import helper_tools as H
    return P.Sink(sc).propose(ses.run, [H.proposal(f"{t} {f}", t, f, v, "test") for t, f, v in records])


FIXES = {
    "limits": [("Boom", "rot_max", rad(20)), ("Boom", "rot_min", rad(-3))],
    "limit one": [("Boom", "rot_max", rad(3))],
    "parts": [("Boom", "parts", "COVER")],
}


# one record, nothing can be refused after it was made; build + queue: test_build_and_queue_card_whose_queue_refuses
ONE_RECORD = ("camera", "scene", "animation", "step", "label", "build", "queue")


def _card(sc, name):
    ses = session(sc)
    if name in FIXES:
        return _fix(sc, ses, FIXES[name])
    tool, args = CARDS[name]
    out = helper.call(ses, tool, args)
    assert "card" in out, out
    return out["card"]


@pytest.mark.parametrize("film", [False, True], ids=["plain", "film"])
@pytest.mark.parametrize("name", [n for n in (*CARDS, *FIXES) if n not in ONE_RECORD])
def test_a_refused_card_changes_nothing_in_full(base, tmp_path, monkeypatch, name, film):
    """The card's last value is refused after everything was written (the app kept another value)."""
    sc = new(base, tmp_path / "a.blend")
    if film:
        built(sc)
        sc.frame_set(9)
    else:
        joints.set_value(sc.fresing.joints["Boom"], rad(5))
    card = _card(sc, name)
    was = full(sc)
    n = {"calls": 0}
    recs = P.S["cards"][card]["records"]
    last = recs[-1]
    real_make, real_match = P._make, P._matches

    def bad_make(scene, rec, notes, undo):
        got = real_make(scene, rec, notes, undo)
        if rec is last:
            raise P.No("refused at the end")
        return got
    monkeypatch.setattr(P, "_make", bad_make)
    monkeypatch.setattr(P, "_matches", lambda rec, now: rec is not last and real_match(rec, now))
    with pytest.raises(P.No) as e:
        P.accept(sc, card)
    d = diff(was, full(sc))
    print(name, film, "|", e.value, "|", len(d), n)
    assert not d, "\n".join(d[:25])
    assert P.S["cards"][card]["state"] == P.WAITING


@pytest.mark.parametrize("where", ["apply_rules", "driver", "limits of a new joint"])
def test_the_apps_function_fails_inside(base, tmp_path, monkeypatch, where):
    """The app's own function fails half way through its work (not before it)."""
    from fresing_render.blender import logic
    sc = new(base, tmp_path / "a.blend")
    name = {"apply_rules": "material", "driver": "joint", "limits of a new joint": "joint"}[where]
    card = _card(sc, name)
    was = full(sc)
    left = {"n": 1}

    def once(mod, fn):
        real = getattr(mod, fn)

        def f(*a, **k):
            if left["n"]:
                left["n"] -= 1
                raise ZeroDivisionError("a fault inside")
            return real(*a, **k)
        monkeypatch.setattr(mod, fn, f)
    if where == "apply_rules":
        once(logic, "apply_rules")
    elif where == "driver":
        once(joints, "_add_driver")
    else:
        once(joints, "apply_limits")
    with pytest.raises(P.No) as e:
        P.accept(sc, card)
    d = diff(was, full(sc))
    print(where, "|", e.value, "|", len(d))
    assert not d or "not all of it" in str(e.value), "\n".join(d[:25])


def test_the_film_with_a_hand_key_comes_back(base, tmp_path, monkeypatch):
    sc = new(base, tmp_path / "a.blend")
    built(sc)
    j = sc.fresing.joints["Boom"]
    act = j.motion.animation_data.action
    fc = next(fc for lay in act.layers for st in lay.strips for b in st.channelbags for fc in b.fcurves
              if len(fc.keyframe_points) > 1)
    fc.keyframe_points[-1].co[1] += 0.05
    fc.update()
    sc.frame_set(5)
    card = _card(sc, "joint")
    was = full(sc)
    monkeypatch.setattr(joints, "create", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("no")))
    monkeypatch.setattr(P, "_can_be_done", lambda *_a: None)
    with pytest.raises(P.No) as e:
        P.accept(sc, card)
    d = diff(was, full(sc))
    assert not d, str(e.value) + "\n" + "\n".join(d[:20])


def test_the_film_cannot_be_built_again(base, tmp_path, monkeypatch):
    sc = new(base, tmp_path / "a.blend")
    card = _card(sc, "joint")
    built(sc)
    monkeypatch.setattr(joints, "create", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("no")))
    monkeypatch.setattr(P, "_can_be_done", lambda *_a: None)
    monkeypatch.setattr(animation, "bake", lambda *_a, **_k: (_ for _ in ()).throw(RuntimeError("cannot")))
    with pytest.raises(P.No, match="could not be built again"):
        P.accept(sc, card)
    assert P.S["cards"][card]["state"] == P.WAITING


def test_accept_with_the_folder_not_writable(base, tmp_path, monkeypatch):
    """The change list cannot be written (another project's folder, a full disk): the card still goes through whole."""
    sc = new(base, tmp_path / "a.blend")
    card = _card(sc, "hide")
    monkeypatch.setattr(S.os, "open", lambda *_a, **_k: (_ for _ in ()).throw(OSError(28, "No space left")))
    P.accept(sc, card)
    assert P.S["folder"] and P.S["held"]


def test_conversation_reopen_same_project(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    ses = session(sc)
    sc.name = "Renamed by the user"
    out = helper.call(ses, "hide_parts", {"parts": ["COVER"]})
    print(out)
    assert "Another project was opened" not in str(out), "only the scene was renamed; no project was opened"


@pytest.mark.parametrize("film", ["", "Boom up", "other"])
def test_build_and_queue_card_whose_queue_refuses(base, tmp_path, monkeypatch, film):
    """The one real card of two different things: [build the film, put it in the queue]; the queue refuses."""
    sc = new(base, tmp_path / "a.blend")
    s = sc.fresing
    if film:
        name = "Boom up" if film == "Boom up" else next(a.name for a in s.animations if a.name != "Boom up" and
                                                        any(b.kind == "JOINT" for b in a.blocks))
        animation.bake(sc, s.animations[name])
        sc.frame_set(9)
        if film == "Boom up":
            s.animations["Boom up"].blocks[0].duration += 0.5       # changed since: the card builds it again
    else:
        animation.clear_keys(sc)
    card = _card(sc, "queue")
    assert len(P.S["cards"][card]["records"]) == 2
    was = full(sc)
    real = P._op

    def op(o, /, **kw):
        if o == "queue_add":
            raise P.No("The queue is full")
        return real(o, **kw)
    monkeypatch.setattr(P, "_op", op)
    with pytest.raises(P.No) as e:
        P.accept(sc, card)
    d = [x for x in diff(was, full(sc)) if "last_message" not in x]
    print(film, "|", e.value, "|", len(d))
    if film == "Boom up":                               # its old keys are gone: it is said, not hidden
        assert "out of date and is built new" in str(e.value) and sc.frame_current == 9
        return
    assert not d, str(e.value) + "\n" + "\n".join(d[:25])


def test_control_world_apply_alone(base, tmp_path):
    """Control for the light / surroundings rows: what the app's own refresh of the surroundings changes by itself."""
    from fresing_render.blender import world
    sc = new(base, tmp_path / "a.blend")
    joints.set_value(sc.fresing.joints["Boom"], rad(5))
    was = full(sc)
    world.apply(sc, sc.fresing)
    d = diff(was, full(sc))
    print("CONTROL", len(d), "\n".join(d[:20]))


def test_limit_fault_after_the_value_is_in(base, tmp_path, monkeypatch):
    """Fault in the app's second apply_limits: the limit is written already, its way back is noted only after it."""
    sc = new(base, tmp_path / "a.blend")
    card = _card(sc, "limit one")
    was = full(sc)
    real = joints._model_size
    monkeypatch.setattr(joints, "_model_size", lambda *_a: (_ for _ in ()).throw(ZeroDivisionError("a fault inside")))
    with pytest.raises(P.No) as e:
        P.accept(sc, card)
    monkeypatch.setattr(joints, "_model_size", real)
    d = diff(was, full(sc))
    assert not d or "not all of it" in str(e.value), str(e.value) + "\n" + "\n".join(d[:20])


def test_cylinder_card_refused_after_it_was_made(base, tmp_path, monkeypatch):
    from fresing_render.blender import cylinders
    sc = new(base, tmp_path / "a.blend")
    c = sc.fresing.cylinders[0]
    cylinders.remove(sc, c)
    ses = session(sc)
    out = helper.call(ses, "add_cylinder", {"name": "Luff", "barrel": "HYDRAULIC CYLINDER.BARREL",
                                            "rod": "HYDRAULIC CYLINDER.ROD", "barrel_pin": "PEDESTAL.LUFF.PIN",
                                            "rod_pin": "BOOM.LUFF.PIN"})
    assert "card" in out, out
    was = full(sc)
    monkeypatch.setattr(P, "_matches", lambda *_a: False)
    recs = P.S["cards"][out["card"]]["records"]
    if len(recs) == 1:
        real = P._make
        monkeypatch.setattr(P, "_make", lambda *a: (real(*a), (_ for _ in ()).throw(P.No("late"))))
    with pytest.raises(P.No) as e:
        P.accept(sc, out["card"])
    d = diff(was, full(sc))
    assert not d, str(e.value) + "\n" + "\n".join(d[:25])


def test_the_list_tool_with_one_damaged_record(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    ses = session(sc)
    assert "card" in helper.call(ses, "hide_parts", {"parts": ["COVER"]})
    from fresing_render.core import helper_tools as H
    tool = next(t.name for t in H.TOOLS if "change" in t.name and t.name.startswith("list"))
    good = helper.call(ses, tool, {"state": "all"})
    p = os.path.join(R.folder(), WHO + ".frreview")
    rows = [json.loads(r) for r in open(p, "rb").read().splitlines()]
    rec = next(r for r in rows if r["e"] == "record")
    _write(R.folder(), rows + [dict(rec, id="c-000000000000", thing=[1])])
    out = helper.call(ses, tool, {"state": "all"})
    print(tool, str(good)[:200], "|", str(out)[:300])
    assert "COVER" in str(out), out


def test_after_an_ordinary_save_only_the_id_counts(base, tmp_path):
    """What stands in for the id until the first save ("file", "from") goes with it: the first project copied over the
    second one later is asked about, never taken for it."""
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile()
    save_as(tmp_path / "b.blend")
    with open(tmp_path / "b_review" / "project.json", encoding="utf-8") as fh:
        assert json.load(fh)["from"] == pid_of(tmp_path / "a_review")
    bpy.ops.wm.save_mainfile()
    with open(tmp_path / "b_review" / "project.json", encoding="utf-8") as fh:
        assert not {"from", "file"} & set(json.load(fh))
    assert marks(open_(tmp_path / "b.blend")) == {"Boom"}
    shutil.copyfile(tmp_path / "a.blend", tmp_path / "b.blend")
    assert R.state(open_(tmp_path / "b.blend"))["kind"] == "other"
