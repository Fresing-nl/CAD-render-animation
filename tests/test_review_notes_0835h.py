"""Task 0835h: the review notes stay with their project. The scripts of report 0829c (tasks/0829/c/review: F1–F4, C1, C4,
G1, G2) as tests, and what lies beside them: Save As takes the notes along, never writes into another project's folder,
a tried value does not leave, a refused card changes nothing, one damaged line hides one mark."""
import json
import math
import os
import shutil

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, helper, joints, ops_panels, tour, workspaces  # noqa: E402
from fresing_render.blender import review_marks as M  # noqa: E402
from fresing_render.blender import review_proposals as P  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.blender import review_try as RT  # noqa: E402
from fresing_render.core import helper_tools as H  # noqa: E402
from fresing_render.core import review_store as S  # noqa: E402

rad = math.radians
WHO = "w-0835abcd"


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture(scope="module")
def base(addon, tmp_path_factory):
    """The tour's crane, made once and saved with no notes: every test opens a copy of it."""
    d = tmp_path_factory.mktemp("base")
    ts = tour.SETS["crane"]
    sc = tour._fresh(ts.models, str(d), ts.quality)
    ts.build(tour.Build(sc, str(d), "0835h"))
    animation.clear_keys(sc)
    p = str(d / "crane.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    return p


@pytest.fixture(autouse=True)
def me(monkeypatch):
    monkeypatch.setattr(ops_panels, "undo_step", lambda *_a: None)
    R._WHO.clear()
    R._WHO.update(id=WHO, name="Reviewer")
    yield


def open_(path):
    bpy.ops.wm.open_mainfile(filepath=str(path))
    M._clean()
    M.refresh(bpy.context.scene)
    return bpy.context.scene


def new(base, path):
    os.makedirs(os.path.dirname(str(path)), exist_ok=True)
    shutil.copyfile(base, str(path))
    return open_(path)


def save_as(path, **kw):
    bpy.ops.wm.save_as_mainfile(filepath=str(path), **kw)
    M._clean()
    M.refresh(bpy.context.scene)
    return bpy.context.scene


def mark(sc, name="Boom"):
    M.refresh(sc)
    k = next(r["key"] for r in M.S["rows"] if r["name"] == name and r["kind"] == "joint")
    M.go(bpy.context, k)
    try:
        M.mark(sc)
    finally:
        M.close()
    M.refresh(sc)


def marks(sc):
    M.refresh(sc)
    return {r["name"] for r in M.S["rows"] if r["mark"] == "stands"}


def lines(folder):
    return S.Store(str(folder), R.who()).read().lines


def content(folder):
    out = {}
    for up, _d, names in os.walk(str(folder)):
        for n in names:
            with open(os.path.join(up, n), "rb") as fh:
                out[os.path.relpath(os.path.join(up, n), str(folder))] = fh.read()
    return out


# ---------------------------------------------------------------- 1: Save As takes the notes along (F1)

def test_save_as_takes_the_notes_along(base, tmp_path):
    sc = new(base, tmp_path / "crane.blend")
    mark(sc)
    first, pid = R.folder(), R.project_id(sc)
    was = content(first)
    sc = save_as(tmp_path / "crane v2.blend")
    assert marks(sc) == {"Boom"} and M.S["no_store"] == "" and R.state(sc)["kind"] == "own"
    assert R.folder() == str(tmp_path / "crane v2_review") and R.project_id(sc) != pid
    assert content(first) == was, "the first project's folder was touched"
    mark(sc, "Trolley")
    assert marks(sc) == {"Boom", "Trolley"} and content(first) == was
    # closed without another save: its own folder is known again by the file; the first project still has its own
    sc = open_(tmp_path / "crane v2.blend")
    assert marks(sc) == {"Boom", "Trolley"} and R.state(sc)["kind"] == "own"
    sc = open_(tmp_path / "crane.blend")
    assert marks(sc) == {"Boom"} and R.project_id(sc) == pid
    mark(sc, "Trolley")
    bpy.ops.wm.save_mainfile()
    assert marks(open_(tmp_path / "crane.blend")) == {"Boom", "Trolley"}


def test_a_copy_saved_beside_takes_nothing_and_changes_nothing(base, tmp_path):
    sc = new(base, tmp_path / "crane.blend")
    mark(sc)
    pid, was = R.project_id(sc), content(R.folder())
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "backup.blend"), copy=True)
    assert not os.path.exists(tmp_path / "backup_review")
    assert R.project_id(sc) == pid and marks(sc) == {"Boom"} and content(R.folder()) == was


def test_undo_after_save_as_keeps_the_new_identity(base, tmp_path):
    sc = new(base, tmp_path / "crane.blend")
    mark(sc)
    old = R.project_id(sc)
    sc = save_as(tmp_path / "b.blend")
    mine = R.project_id(sc)
    sc[R.STAMP] = old                                   # what Ctrl+Z brings back
    R._before_undo()
    R._after_undo()
    assert R.project_id(sc) == mine and sc[R.STAMP] == mine
    was = content(tmp_path / "crane_review")
    mark(sc, "Trolley")
    assert content(tmp_path / "crane_review") == was


@pytest.mark.parametrize("why", ["no room", "read-only"])
def test_not_possible_is_one_line_that_stays_until_solved(base, tmp_path, monkeypatch, why):
    sc = new(base, tmp_path / "crane.blend")
    mark(sc)

    def no(*_a, **_k):
        raise OSError(28 if why == "no room" else 13, "No space left on device" if why == "no room" else
                      "Permission denied")
    with monkeypatch.context() as m:
        m.setattr(S.shutil, "copyfile", no)
        sc = save_as(tmp_path / "b.blend")
        for _ in range(2):
            d = R.state(sc)
            assert d["kind"] == "missing" and "could not be copied" in d["says"] and M.S["no_store"] == d["says"]
            assert R.after_save_as() == d["says"]
        with pytest.raises(M.No):
            mark(sc, "Trolley")
        assert bpy.ops.fresing.review_notes(action="BRING") == {"CANCELLED"} and R.state(sc)["kind"] == "missing"
        assert [n for n in os.listdir(tmp_path) if n.endswith(".part")] == [], "half a folder left behind"
    sc = open_(tmp_path / "b.blend")                    # also after the project was closed
    assert R.state(sc)["kind"] == "missing"
    assert bpy.ops.fresing.review_notes(action="BRING") == {"FINISHED"}
    assert marks(sc) == {"Boom"} and M.S["no_store"] == ""
    assert R.project_id(sc) != S.Store(str(tmp_path / "crane_review"), R.who()).head()["project"]


def test_the_save_button_says_it(base, tmp_path, monkeypatch):
    sc = new(base, tmp_path / "crane.blend")
    mark(sc)
    monkeypatch.setattr(S, "copy_to", lambda *_a, **_k: (_ for _ in ()).throw(S.Refused("no room")))
    save_as(tmp_path / "b.blend")
    assert "no room" in R.after_save_as()


# ---------------------------------------------------------------- 2: never another project's folder (F2, F3)

def test_never_into_another_projects_folder(base, tmp_path):
    sc = new(base, tmp_path / "other.blend")
    mark(sc, "Trolley")
    bpy.ops.wm.save_mainfile()
    was = content(R.folder())
    sc = new(base, tmp_path / "mine.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile()
    sc = save_as(tmp_path / "other.blend")
    d = R.state(sc)
    assert d["kind"] == "other" and marks(sc) == set() and "another project's" in M.S["no_store"]
    with pytest.raises(M.No, match="another project"):
        mark(sc)
    RT.open_try(sc, "joint", sc.fresing.joints["Boom"], "rot_max", rad(30))
    assert "another project" in RT.apply_try(sc).get("not_written", "")
    for make in (True, False):
        with pytest.raises(S.Refused):
            R.store(sc, make=make)
    out = helper.call(session(sc), "hide_parts", {"parts": ["COVER"]})
    assert "card" in out
    assert content(tmp_path / "other_review") == was, "written into another project's folder"
    assert bpy.ops.fresing.review_notes(action="ASIDE") == {"FINISHED"}
    assert content(tmp_path / "other (old)_review") == was and R.state(sc)["kind"] == "own"
    got = lines(R.folder())
    assert len(got) == 1 and "Boom" in json.dumps(got[0]), "this project's own notes were not brought here"


def test_a_new_project_under_a_deleted_ones_name_is_asked(base, tmp_path):
    sc = new(base, tmp_path / "job.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile()
    old, was = R.project_id(sc), content(R.folder())
    os.remove(tmp_path / "job.blend")
    sc = new(base, tmp_path / "tmp.blend")
    sc = save_as(tmp_path / "job.blend")
    assert R.state(sc)["kind"] == "unknown" and marks(sc) == set() and "Are they this project's?" in M.S["no_store"]
    assert [a for a, _w in M.S["choices"]] == ["TAKE", "ASIDE"]
    assert R.project_id(sc) == "", "it took the deleted project's identity by being looked at"
    with pytest.raises(M.No):
        mark(sc, "Trolley")
    assert content(R.folder()) == was
    assert bpy.ops.fresing.review_notes(action="ASIDE") == {"FINISHED"}
    assert marks(sc) == set() and R.project_id(sc) not in ("", old)
    assert content(tmp_path / "job (old)_review") == was
    mark(sc, "Trolley")
    assert marks(sc) == {"Trolley"}


def test_the_old_folder_taken_over_with_a_yes(base, tmp_path):
    sc = new(base, tmp_path / "job.blend")
    mark(sc)
    old = R.project_id(sc)
    sc = new(base, tmp_path / "tmp.blend")
    sc = save_as(tmp_path / "job.blend")
    assert bpy.ops.fresing.review_notes(action="TAKE") == {"FINISHED"}
    assert marks(sc) == {"Boom"} and R.project_id(sc) == old
    assert marks(open_(tmp_path / "job.blend")) == {"Boom"}, "the yes was forgotten when it closed unsaved"


def test_a_renamed_project_brings_its_notes(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    bpy.ops.wm.save_mainfile()
    os.rename(tmp_path / "a.blend", tmp_path / "b.blend")
    sc = open_(tmp_path / "b.blend")
    assert R.state(sc)["kind"] == "missing" and [a for a, _w in M.S["choices"]] == ["BRING", "NEW"]
    with pytest.raises(M.No):
        mark(sc, "Trolley")
    assert bpy.ops.fresing.review_notes(action="BRING") == {"FINISHED"}
    assert marks(sc) == {"Boom"} and os.path.isdir(tmp_path / "a_review")


# ---------------------------------------------------------------- 3: a tried value does not leave (G1, G2)

def test_copy_made_before_a_try_carries_the_old_value(base, tmp_path, monkeypatch):
    from fresing_render.core import clip_file as CC
    clip = tmp_path / "clip"
    clip.mkdir()
    monkeypatch.setattr(CC, "folder", lambda: str(clip))
    sc = new(base, tmp_path / "a.blend")
    root = next(o for o in sc.objects if o.parent is None and o.type == "EMPTY")
    assert bpy.ops.fresing.copy(names=root.name) == {"FINISHED"}
    while len(sc.fresing.schemes):                      # (schemes stop a Paste into another project)
        sc.fresing.schemes.remove(0)
    j = sc.fresing.joints["Boom"]
    old = math.degrees(j.rot_max)
    RT.open_try(sc, "joint", j, "rot_max", rad(80))
    bpy.ops.wm.read_homefile(use_empty=True, load_ui=False)
    workspaces.use_all(bpy.context.scene)
    assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}
    got = next(x for x in bpy.context.scene.fresing.joints if x.name.startswith("Boom"))
    assert math.degrees(got.rot_max) == pytest.approx(old, abs=0.01)


def test_the_try_stands_again_after_the_copy_was_written(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    j = sc.fresing.joints["Boom"]
    old = j.rot_max
    RT.open_try(sc, "joint", j, "rot_max", rad(80))
    with RT.taken_out():
        assert sc.fresing.joints["Boom"].rot_max == pytest.approx(old) and RT.STAMP not in sc
    assert sc.fresing.joints["Boom"].rot_max == pytest.approx(rad(80)) and RT.blocked(sc)


def test_a_try_is_seen_from_a_scene_that_shares_the_parts(base, tmp_path):
    a = new(base, tmp_path / "a.blend")
    bpy.ops.scene.new(type="LINK_COPY")
    b = next(s for s in bpy.data.scenes if s != a)
    bpy.ops.scene.new(type="EMPTY")
    c = next(s for s in bpy.data.scenes if s not in (a, b))
    RT.open_try(a, "joint", a.fresing.joints["Trolley"], "flip", True)
    assert a.name in RT.blocked(b) and "Trolley" in RT.blocked(b)
    assert RT.blocked(a) and a.name not in RT.blocked(a).split("Trolley")[0]
    assert RT.blocked(c) == "", "a scene with nothing of it is not held up"
    M.refresh(b)
    M.S.update(on="")
    with pytest.raises(M.No, match="in the scene"):
        M.job_start(b)
    M.stop_move()
    RT.reset_try(a)
    assert RT.blocked(b) == ""


# ---------------------------------------------------------------- 4: a refused card, a conversation's end (C1, C4)

def session(sc, ask="test"):
    return helper.session(sc, H.Run(ask, helper="mcp:claude-desktop", level=H.EVERY_STEP))


def built(sc):
    i = sc.fresing.animations.find("Boom up")
    animation.bake(sc, sc.fresing.animations[i])
    assert animation.has_keys(sc)


JOINT = {"name": "Swing", "kind": "ROTATE", "parts": ["TROLLEY.ASM"], "axis": "pin:BOOM.PIN", "plus": "up"}


def picture(sc):
    """What a card can change, as plain values."""
    s = sc.fresing
    return ([(j.name, round(joints.get_value(j), 6), round(j.rot_min, 6), round(j.rot_max, 6), j.use_limits)
             for j in s.joints], s.background, s.lighting, s.floor, s.anim_baked,
            sorted((o.name, o.hide_render, o.get("fr_group", "")) for o in sc.objects if o.type == "MESH"),
            [(g.name, g.material) for g in s.groups])


def test_a_refused_card_leaves_the_film(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    card = helper.call(session(sc), "add_joint", JOINT)["card"]
    sc.fresing.joints["Trolley"].name = "Swing"
    built(sc)
    was = picture(sc)
    with pytest.raises(P.No, match="Swing"):
        P.accept(sc, card)
    assert animation.has_keys(sc) and picture(sc) == was and P.S["cards"][card]["state"] == P.WAITING


def test_a_card_that_fails_half_way_puts_all_back(base, tmp_path, monkeypatch):
    """The app's own function fails with a plain fault after the film came off: the film stands again."""
    sc = new(base, tmp_path / "a.blend")
    card = helper.call(session(sc), "add_joint", JOINT)["card"]
    built(sc)
    sc.frame_set(7)
    was = picture(sc)
    monkeypatch.setattr(P, "_can_be_done", lambda *_a: None)

    def bad(*_a, **_k):
        raise ZeroDivisionError("a fault")
    monkeypatch.setattr(joints, "create", bad)
    with pytest.raises(P.No):
        P.accept(sc, card)
    assert animation.has_keys(sc) and picture(sc) == was and sc.frame_current == 7
    assert P.S["cards"][card]["state"] == P.WAITING


def test_a_conversation_ends_with_its_project(base, tmp_path):
    sc = new(base, tmp_path / "a.blend")
    ses = session(sc)
    assert "card" in helper.call(ses, "hide_parts", {"parts": ["COVER"]})
    save_as(tmp_path / "a2.blend")
    assert "card" in helper.call(ses, "hide_parts", {"parts": ["COVER"]}), "Save As goes on with the same project"
    sc2 = new(base, tmp_path / "b.blend")
    n = len(P.S["cards"])
    for tool, args in (("hide_parts", {"parts": ["COVER"]}), ("list_motions", {})):
        if tool in {t.name for t in H.TOOLS}:
            out = helper.call(ses, tool, args)
            assert "card" not in out and "Another project was opened" in str(out), out
    assert len(P.S["cards"]) == n
    assert "card" in helper.call(session(sc2), "hide_parts", {"parts": ["COVER"]})


# ---------------------------------------------------------------- 5: one damaged line hides one mark (F4)

def _check_line(folder):
    p = os.path.join(folder, WHO + ".frreview")
    with open(p, encoding="utf-8") as fh:
        return p, json.loads(fh.read().splitlines()[0])


@pytest.mark.parametrize("bad", ["deep", "half", "surrogate", "thing", "parts", "print", "checks", "when"])
def test_one_damaged_line_hides_one_mark(base, tmp_path, bad):
    sc = new(base, tmp_path / "a.blend")
    mark(sc)
    p, ln = _check_line(R.folder())
    mark(sc, "Trolley")
    rows = open(p, "rb").read().splitlines()
    assert len(rows) == 2
    if bad == "deep":
        rows[0] = b'{"e":"check","id":"x","n":1,"a":' + b"[" * 100000 + b"]" * 100000 + b"}"
    elif bad == "half":
        rows[0] = rows[0][:40]
    elif bad == "surrogate":
        ln["by"] = "\ud800"
        rows[0] = json.dumps(ln).encode()
    else:
        key = {"when": "t"}.get(bad, bad)
        ln[key] = {"thing": {"k": ["a"], "id": {}, "n": 3}, "parts": [1, 2], "print": {"a": 1}, "checks": [5, None],
                   "when": {"x": 1}}[bad]
        rows[0] = json.dumps(ln).encode()
    with open(p, "wb") as fh:
        fh.write(b"\n".join(rows) + b"\n")
    assert "Trolley" in marks(sc), M.S["no_store"]
    assert M.S["no_store"] == "" and M.S["refused"] == ""
    mark(sc)
    assert marks(sc) == {"Boom", "Trolley"}
