"""Task 0776 (review RV0): ids that last on a real project – given late, kept through a rename, a model update, a
cylinder built again and undo; new for a copy; and the review folder beside the project. Blender as a module; the
projects are the test tour's own crane, mechanisms and gantry (``tour.SETS``). The pure rules: test_review_core.py."""

import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, cylinders, joints, tour  # noqa: E402
from fresing_render.blender import review_things as R  # noqa: E402
from fresing_render.core import hand_keys  # noqa: E402
from fresing_render.core import review_store as S  # noqa: E402
from fresing_render.core import review_things as T  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _make(set_id, folder):
    ts = tour.SETS[set_id]
    scene = tour._fresh(ts.models, str(folder), ts.quality)
    ts.build(tour.Build(scene, str(folder), "0776"))
    bpy.context.view_layer.update()
    R.REMEMBER.clear()
    return bpy.context.scene


def _update_same(scene, step):
    root = build.model_roots(scene)[0]
    res = bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step), quality="draft", update_root=root.name)
    assert res == {"FINISHED"}, res
    bpy.context.view_layer.update()
    return bpy.context.scene


def _ids(scene, kind):
    return {t.name: t.id for t in R.things(scene, kind)}


def _joint(scene, name):
    return next(j for j in scene.fresing.joints if j.name == name)


def test_the_keys_are_the_apps_own():
    assert R.JOINT_ID == animation.JOINT_ID == joints.ID_KEY
    assert R.STEP_ID == hand_keys.STEP_ID
    assert R.PART_UID == build.PROP_UID and R.PART_NAME == build.PROP_NAME


@pytest.fixture()
def crane(tmp_path):
    return _make("crane", tmp_path)


def test_crane_ids_given_late_kept_by_rename_and_model_update(crane, tmp_path):
    sc = crane
    s = sc.fresing
    # an old project (no ids) opens unchanged: nothing is written before a save or a link
    # (joints may hold one already: hand keys go by it since task 0422)
    assert not any(R.id_of("lead", m) for m in s.lead_motions)
    assert not any(R.id_of("cylinder", c) for c in s.cylinders)
    # rule L1: a link gives the thing its id
    boom = _joint(sc, "Boom")
    lk = R.link_to(sc, "joint", boom, field="limit_max")
    assert T.is_link(lk) and lk["id"] == R.id_of("joint", boom) and lk["name"] == "Boom"
    row = s.lead_motions[0].rows[0]
    lk_row = R.link_to(sc, "lead_row", row)
    assert lk_row["in"]["kind"] == "lead" and T.is_id(lk_row["id"])
    part = next(o for o in sc.objects if o.type == "MESH" and o.get(build.PROP_UID))
    lk_part = R.link_to(sc, "part", part)
    assert lk_part["id"] == part[build.PROP_UID] and T.is_id(lk_part["pid"]) and len(lk_part["cad"]) == 3
    # a save gives the rest theirs
    path = str(tmp_path / "crane.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    sc = bpy.context.scene
    for kind in R.AT_SAVE:
        got = R.things(sc, kind)
        assert (got or kind == "mechanism") and all(T.is_id(t.id) for t in got), kind
        assert len({t.id for t in got}) == len(got), kind
    before = {k: _ids(sc, k) for k in ("joint", "cylinder", "lead", "camera")}
    # renames: the joints into each other's names (Boom <-> Trolley), a lead motion, a camera
    b, t = _joint(sc, "Boom"), _joint(sc, "Trolley")
    b.name = "Tmp 0776"
    t.name = "Boom"
    b.name = "Trolley"
    s.lead_motions[0].name = "Renamed lead"
    cam = next(o for o in sc.objects if o.type == "CAMERA")
    cam_id = R.id_of("camera", cam)
    cam.name = "Renamed camera"
    r = R.resolve(sc, lk)
    assert r["state"] == T.RENAMED and r["thing"].ref.name == "Trolley" and r["how"] == "id"
    assert R.id_of("camera", cam) == cam_id
    # a model update to the same revision: ids carried, never by the swapped names
    sc = _update_same(sc, "test_crane_a.step")
    r = R.resolve(sc, lk)
    assert r["state"] == T.RENAMED and r["thing"].ref.name == "Trolley", r
    assert r["thing"].ref.kind == "ROTATE"
    after_c = _ids(sc, "cylinder")
    assert sorted(after_c.values()) == sorted(before["cylinder"].values())
    assert sorted(_ids(sc, "lead").values()) == sorted(before["lead"].values())
    assert sorted(_ids(sc, "camera").values()) == sorted(before["camera"].values())
    assert sorted(_ids(sc, "joint").values()) == sorted(before["joint"].values())
    # the part link finds its part again (by its late id, or by the CAD path and place)
    rp = R.resolve(sc, lk_part)
    assert rp["thing"] is not None and rp["thing"].ref.get(build.PROP_UID) == lk_part["id"]
    assert R.id_of("part", rp["thing"].ref) == lk_part["pid"]
    rr = R.resolve(sc, lk_row)
    assert rr["thing"] is not None and rr["how"] == "id"
    # a cylinder the app builds again keeps its own
    c = sc.fresing.cylinders[0]
    cid = R.id_of("cylinder", c)
    c2 = cylinders.rebuild(sc, c)
    assert R.id_of("cylinder", c2 if c2 is not None else sc.fresing.cylinders[0]) == cid


def test_crane_a_new_revision_keeps_the_ids(crane, tmp_path):
    sc = crane
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "crane.blend"))
    sc = bpy.context.scene
    before = _ids(sc, "joint"), _ids(sc, "cylinder")
    sc = _update_same(sc, "test_crane_b.step")
    after = _ids(sc, "joint"), _ids(sc, "cylinder")
    for b, a in zip(before, after):
        for name, i in b.items():
            if name in a:
                assert a[name] == i, name


def test_copies_get_their_own(crane):
    sc = crane
    R.give_all(sc)
    cam = next(o for o in sc.objects if o.type == "CAMERA")
    dup = cam.copy()
    sc.collection.objects.link(dup)
    assert R.id_of("camera", dup) == R.id_of("camera", cam)          # Blender's duplicate carries the property …
    ids = _ids(sc, "camera")
    assert ids[cam.name] and not ids[dup.name]                       # … but only the original keeps it
    assert R.give_all(sc, ("camera",)) == 1
    assert R.id_of("camera", dup) != R.id_of("camera", cam)
    # a part duplicated by hand: the copy is given its own at save
    part = next(o for o in sc.objects if o.type == "MESH" and o.get(build.PROP_UID))
    R.give_id(sc, "part", part)
    p2 = part.copy()
    sc.collection.objects.link(p2)
    assert R.part_copies(sc) == 1 and R.id_of("part", p2) != R.id_of("part", part)
    # a lead motion row copied whole into another row: the earlier keeps it
    lm = sc.fresing.lead_motions[0]
    if len(lm.rows) > 1:
        lm.rows[1][R.FR_ID] = lm.rows[0][R.FR_ID]
        got = R.things(sc, "lead_row", lm)
        assert got[0].id and not got[1].id


def _undo_case(sc):
    bpy.ops.ed.undo_push(message="one")
    bpy.ops.ed.undo_push(message="two")
    R.give_all(sc)                                                   # as a save does: no undo step of its own
    sc = bpy.context.scene
    want = {k: _ids(sc, k) for k in R.AT_SAVE}
    assert all(all(v.values()) for v in want.values())
    bpy.ops.ed.undo_push(message="three")
    sc.fresing.lead_motions[0].name = "Changed"                     # an ordinary change in its step …
    bpy.ops.ed.undo_push(message="four")
    bpy.ops.ed.undo()                                                # … undone
    bpy.ops.ed.undo()
    bpy.ops.ed.undo()
    return bpy.context.scene, want


def test_undo_puts_back_ids_given_outside_a_step(crane):
    sc, want = _undo_case(crane)
    for kind in R.AT_SAVE:
        got = _ids(sc, kind)
        assert got == {n: i for n, i in want[kind].items() if n in got}, kind


def test_without_the_handler_undo_loses_them(crane, monkeypatch):
    """The case the handler is for (memfile undo keeps the project of the last step)."""
    monkeypatch.setattr(R, "may_write", lambda: False)               # the handler does nothing
    sc, want = _undo_case(crane)
    assert not any(_ids(sc, "lead").values())
    monkeypatch.undo()
    assert R.restore() > 0
    assert _ids(bpy.context.scene, "lead") == {n: i for n, i in want["lead"].items() if n in _ids(sc, "lead")}


def test_paste_and_use_setup_on_carry_no_id(tmp_path):
    sc = _make("linkage", tmp_path)
    from fresing_render.blender import copy
    R.give_all(sc)
    root = build.model_roots(sc)[0]
    R.give_id(sc, "assembly", root)
    before = {k: set(_ids(sc, k).values()) for k in ("joint", "cylinder", "mechanism")}
    copy.paste(sc, [root])
    bpy.context.view_layer.update()
    for kind in ("joint", "cylinder", "mechanism"):
        got = R.things(sc, kind)
        held = [t.id for t in got if t.id]
        assert set(held) == before[kind], kind                      # the copies hold none of the originals' ids
        assert len(got) >= 2 * len(before[kind]), kind
    assert R.part_copies(sc) == 0                                     # the pasted root carried no part id
    R.give_all(sc)
    for kind in ("joint", "cylinder", "mechanism"):
        ids = [t.id for t in R.things(sc, kind)]
        assert all(ids) and len(set(ids)) == len(ids), kind


def test_mechanisms_and_gantry_keep_ids_through_a_model_update(tmp_path):
    sc = _make("linkage", tmp_path / "l")
    R.give_all(sc)
    before = {k: _ids(sc, k) for k in ("joint", "cylinder", "mechanism")}
    sc.fresing.mechanisms[0].name = "Renamed mechanism"
    sc = _update_same(sc, tour.SETS["linkage"].models[0])
    for kind, b in before.items():
        assert sorted(_ids(sc, kind).values()) == sorted(b.values()), kind
    sc = _make("gantry", tmp_path / "g")
    R.give_all(sc)
    b = _ids(sc, "joint")
    sc = _update_same(sc, tour.SETS["gantry"].models[0])
    assert _ids(sc, "joint") == b


def test_a_name_only_link_is_shown_never_written(crane):
    sc = crane
    lm = sc.fresing.lead_motions[0]
    lk = T.link("lead", "", lm.name)
    r = R.resolve(sc, lk)
    assert r["state"] == T.FOUND and r["how"] == "name" and not T.writable(r)
    assert not R.id_of("lead", lm)                                   # nothing written by finding it
    assert R.confirm(sc, lk, lm)                                     # the user said "yes, this one"
    assert R.id_of("lead", lm)
    gone = R.resolve(sc, T.link("joint", T.new_id(), "Nothing"))
    assert gone["state"] == T.GONE and gone["thing"] is None and "Nothing" in gone["says"]


def test_a_project_that_may_not_be_written_gets_no_ids(crane, monkeypatch):
    sc = crane
    monkeypatch.setattr(R, "may_write", lambda: False)
    lm = sc.fresing.lead_motions[0]
    lk = R.link_to(sc, "lead", lm)
    assert lk["id"] == "" and lk["name"] == lm.name
    R._before_save()
    assert not any(R.id_of("lead", m) for m in sc.fresing.lead_motions)
    assert not any(R.id_of("cylinder", c) for c in sc.fresing.cylinders)


def test_the_review_folder_beside_the_project(crane, tmp_path, monkeypatch):
    sc = crane
    monkeypatch.setattr(R, "_WHO", {"id": "w-0123456789abcdef", "name": "tester"})
    assert R.state(sc)["says"].startswith("Save the project first")
    path = str(tmp_path / "proj.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    sc = bpy.context.scene
    assert R.folder() == str(tmp_path / "proj_review")
    st = R.store(sc)
    assert os.path.isdir(st.folder) and R.project_id(sc) == st.head()["project"]
    st.append("check", S.new_id("c"), {"says": "x"})
    st2 = S.Store(st.folder, {"id": "w-fedcba9876543210", "name": "other"})
    st2.append("check", S.new_id("c"), {"says": "y"})
    r = st.read()
    assert len(r.lines) == 2 and len({d["w"] for d in r.lines}) == 2
    assert R.state(sc)["says"] == ""
    # the travel check: the folder stays here, said for a project copy
    from fresing_render.blender import travel_check
    from fresing_render.core import travel_check as core
    item = R.travel_item(sc)
    assert item is not None and item.kind == "review" and "2" in item.note
    assert core.verdict(item, "project")[0] == "info"
    assert any(i.kind == "review" for i in travel_check.items(sc, "project"))
    # moved away: the project says its notes are not beside it
    os.rename(st.folder, str(tmp_path / "elsewhere"))
    assert "not beside it" in R.state(sc)["says"]
