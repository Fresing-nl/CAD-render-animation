"""Task 0983, findings 6, 7 and 8: a model update says what it could not read and keeps what was there; the copies' and
the other scenes' notes are not lost.

A part the mesher stops on is made for real: ``FRESING_TEST_CRASH_PART`` ends the reader's helper on that part, as
OpenCascade does on a damaged shape."""
import json
import os
import shutil

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, copy, joints, ops_import  # noqa: E402
from fresing_render.importer import runner  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")
CRANE_A = os.path.join(DATA, "test_crane_a.step")
CRANE_B = os.path.join(DATA, "test_crane_b.step")
BOOM = 3                       # the number of the part BOOM in both crane files
LAMP = 5                       # the part crane B has and crane A has not
BOLTS = 13                     # ISO 4017, three of them in crane B (four in crane A)


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


@pytest.fixture
def stops_on(monkeypatch):
    """``stops_on(5)``: the mesher stops on part number 5 from now on; ``stops_on(None)``: on none."""
    monkeypatch.setenv("FRESING_IMPORT_WORKERS", "2")

    def set_(mid):
        if mid is None:
            monkeypatch.delenv("FRESING_TEST_CRASH_PART", raising=False)
        else:
            monkeypatch.setenv("FRESING_TEST_CRASH_PART", str(mid))
    return set_


def fresh(tmp_path, *paths):
    ops_import.use_cache_root(str(tmp_path / "cache"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    for p in paths:
        assert bpy.ops.fresing.import_step(filepath=p, quality="draft") == {"FINISHED"}
    return sc


def update_to(sc, path, root=None):
    root = root or build.model_roots(sc)[0]
    try:
        res = bpy.ops.fresing.import_step(filepath=path, quality="draft", update_root=root.name)
    except RuntimeError:
        res = {"CANCELLED"}
    bpy.context.view_layer.update()
    return res


def part(sc, name, root=None):
    obs = [o for o in sc.objects if o.get(build.PROP_NAME) == name and (root is None or joints._root(o) == root)]
    assert obs, name
    return obs[0]


def report(sc):
    s = sc.fresing
    return {"title": s.report_title, "new": [x.text for x in s.report_new],
            "missing": [x.text for x in s.report_missing], "notes": [x.text for x in s.report_notes]}


def cache_of(sc):
    return build.model_roots(sc)[0]["fr_cache"]


# ---------------------------------------------------------------------------
# 6: a part that could not be read
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("full", [False, True], ids=["as always", "every part again"])
def test_a_part_that_cannot_be_read_keeps_the_old_one_and_is_named(tmp_path, stops_on, monkeypatch, full):
    sc = fresh(tmp_path, CRANE_A)
    boom = part(sc, "BOOM")
    boom.data["mine"] = 7
    points, colour, group = len(boom.data.vertices), boom.get(build.PROP_COLOR), boom.get(build.PROP_GROUP)
    if full:
        monkeypatch.setenv(runner.FULL_ENV, "1")
    shutil.rmtree(tmp_path / "cache")                         # the old revision's stored parts are gone: all read again
    stops_on(BOOM)
    assert update_to(sc, CRANE_B) == {"FINISHED"}
    boom = part(sc, "BOOM")
    assert boom.type == "MESH" and len(boom.data.vertices) == points, "the old boom is gone"
    assert boom.data.get("mine") == 7
    assert (boom.get(build.PROP_COLOR), boom.get(build.PROP_GROUP)) == (colour, group)
    r = report(sc)
    assert any("could not be read" in n and "BOOM" in n for n in r["notes"]), r
    assert "1 could not be read" in r["title"] and "18 parts kept" in r["title"], r["title"]
    assert "BOOM" not in r["new"] + r["missing"] and r["new"] == ["BOOM.LAMP"]
    # and the same file again, now readable: a stored import with a hole is never the answer
    stops_on(None)
    assert update_to(sc, CRANE_B) == {"FINISHED"}
    r = report(sc)
    assert not any("could not be read" in n for n in r["notes"]) and "could not be read" not in r["title"], r
    assert part(sc, "BOOM").type == "MESH"


def test_every_copy_of_a_part_that_cannot_be_read_stays(tmp_path, stops_on):
    sc = fresh(tmp_path, CRANE_A)
    name = "ISO 4017 M30 x 120 - 8.8 HDG"
    shutil.rmtree(tmp_path / "cache")
    stops_on(BOLTS)
    assert update_to(sc, CRANE_B) == {"FINISHED"}
    bolts = [o for o in sc.objects if o.get(build.PROP_NAME) == name]
    assert len(bolts) == 3 and all(o.type == "MESH" and len(o.data.vertices) for o in bolts)
    assert "3 could not be read" in report(sc)["title"]
    assert sum(name in n for n in report(sc)["notes"]) == 1


def test_a_new_part_that_cannot_be_read_is_not_a_new_part(tmp_path, stops_on):
    sc = fresh(tmp_path, CRANE_A)
    shutil.rmtree(tmp_path / "cache")
    stops_on(LAMP)
    assert update_to(sc, CRANE_B) == {"FINISHED"}
    r = report(sc)
    assert "19 parts kept, 0 new" in r["title"], r["title"]
    assert "1 could not be read" in r["title"] and r["new"] == []
    assert any("could not be read" in n and "BOOM.LAMP" in n for n in r["notes"]), r
    stops_on(None)
    assert update_to(sc, CRANE_B) == {"FINISHED"}
    assert part(sc, "BOOM.LAMP").type == "MESH"


def test_a_stored_import_with_a_hole_is_not_whole(tmp_path, stops_on):
    root = str(tmp_path / "cache")
    stops_on(BOOM)
    job = runner.ImportJob(CRANE_B, "draft", root)
    job.start()
    while not job.poll():
        pass
    assert not job.error and runner.unread_parts(job.cache_dir) == ["BOOM"]
    again = runner.ImportJob(CRANE_B, "draft", root)
    assert not again.cached
    stops_on(None)
    again.start()
    while not again.poll():
        pass
    assert not again.error and again.cache_dir == job.cache_dir
    assert runner.unread_parts(again.cache_dir) == [] and runner.ImportJob(CRANE_B, "draft", root).cached
    with open(os.path.join(again.cache_dir, "tree.json"), encoding="utf-8") as fh:
        assert json.load(fh)["stats"]["parts_reused"] >= 12, "the parts that were read are not read again"
    assert not [n for n in os.listdir(root) if ".partial" in n or ".old" in n], os.listdir(root)


def test_a_first_import_says_what_it_could_not_read_and_import_again_reads_it(tmp_path, stops_on):
    stops_on(BOOM)
    sc = fresh(tmp_path, CRANE_B)
    assert "ould not be read" in sc.fresing.last_message and "BOOM" in sc.fresing.last_message
    stops_on(None)
    entry = os.path.basename(cache_of(sc))
    assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft", again=entry) == {"FINISHED"}
    booms = [o for o in sc.objects if o.get(build.PROP_NAME) == "BOOM"]
    assert sorted(o.type for o in booms) == ["EMPTY", "MESH"]
    assert "ould not be read from" not in sc.fresing.last_message


def test_a_part_inside_a_merged_sub_assembly_that_cannot_be_read_stops_the_update(tmp_path, stops_on, monkeypatch):
    """One object per sub-assembly: the old shape cannot stay on its own, so nothing is changed."""
    from fresing_render.blender import import_settings
    monkeypatch.setattr(import_settings, "merge_for", lambda *_a, **_k: 1)
    sc = fresh(tmp_path, CRANE_A)
    merged = [o for o in sc.objects if o.get("fr_merged")]
    assert merged
    before = {o.name: len(o.data.vertices) for o in merged}
    shutil.rmtree(tmp_path / "cache")
    stops_on(BOOM)
    assert update_to(sc, CRANE_B) == {"CANCELLED"}
    assert "BOOM" in sc.fresing.last_message and "othing was changed" in sc.fresing.last_message
    assert {o.name: len(o.data.vertices) for o in sc.objects if o.get("fr_merged")} == before


# ---------------------------------------------------------------------------
# 7: the copies of a model
# ---------------------------------------------------------------------------

def test_what_a_copy_loses_is_in_the_report(tmp_path):
    """A joint on a part of the copy only (the lamp of crane B), and crane A as the new revision: the part goes."""
    sc = fresh(tmp_path, CRANE_B)
    first = build.model_roots(sc)[0]
    p = copy.paste(sc, [first])
    second = bpy.data.objects[p["roots"][0]]
    lamp = part(sc, "BOOM.LAMP", second)
    joints.create(sc, "ROTATE", [lamp], lamp.matrix_world.translation, Vector((0, 0, 1)), name="Test")
    assert update_to(sc, CRANE_A, first) == {"FINISHED"}
    r = report(sc)
    assert joints.find(sc, "Test") is None
    label = second.get(build.PROP_NAME) if second.name in bpy.data.objects else "TEST.CRANE (2)"
    mine = [n for n in r["notes"] if "Test" in n]
    assert mine and label in mine[0], r
    assert any("updated too" in n for n in r["notes"])
    assert r["missing"] == ["BOOM.LAMP"] and len([n for n in r["notes"] if "Test" in n]) == 1


def test_a_note_both_models_have_is_said_once(tmp_path, stops_on):
    sc = fresh(tmp_path, CRANE_A)
    first = build.model_roots(sc)[0]
    copy.paste(sc, [first])
    shutil.rmtree(tmp_path / "cache")
    stops_on(LAMP)
    assert update_to(sc, CRANE_B, first) == {"FINISHED"}
    assert sum("could not be read" in n for n in report(sc)["notes"]) == 1, report(sc)


# ---------------------------------------------------------------------------
# 8: models of several scenes
# ---------------------------------------------------------------------------

@pytest.fixture
def two_scenes(tmp_path):
    """A project of two scenes, each with a crane."""
    fresh(tmp_path, CRANE_A)
    path = str(tmp_path / "Two.blend")
    bpy.ops.scene.new(type="NEW")
    bpy.context.scene.name = "Second"
    assert bpy.ops.fresing.import_step(filepath=CRANE_B, quality="draft") == {"FINISHED"}
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    return path


def _add(sc, path, monkeypatch, notes_of):
    from fresing_render.blender import ops_from_project as fp
    listing = copy.read_project(path)
    picks = []
    for scene in listing["scenes"]:
        for m in scene["models"]:
            picks.append((scene["name"], m["uid"]))
    assert len({s for s, _u in picks}) == 2, picks
    real = copy.bring

    def bring(scene, path_, uids=None, scene_name="", beside=False):
        p = real(scene, path_, uids=uids, scene_name=scene_name, beside=beside)
        extra = notes_of(scene_name)
        if isinstance(extra, Exception):
            raise extra
        p["left"] = list(p.get("left", ())) + [extra]
        return p
    monkeypatch.setattr(copy, "bring", bring)

    class Op:
        beside, how, said = True, "replace", []

        def report(self, kind, text):
            self.said.append((kind, text))
    op = Op()
    op.path = path
    monkeypatch.setattr(fp, "picked", lambda _t: picks)
    monkeypatch.setattr(fp, "picked_workshops", lambda _t: [])
    monkeypatch.setattr(fp, "picked_saved", lambda _t: [])
    op.picks = ""
    return fp, op, [s for s, _u in picks]


def test_the_notes_of_every_scene_are_shown(tmp_path, two_scenes, monkeypatch):
    sc = fresh(tmp_path)
    fp, op, names = _add(sc, two_scenes, monkeypatch, lambda name: f"joint of {name}")
    assert fp.add(op, bpy.context) == {"FINISHED"}
    note = "\n".join(fp.last_note())
    assert all(f"joint of {n}" in note for n in names), note
    assert note.count("It is a copy") == 1, note


def test_when_a_later_scene_fails_the_first_ones_notes_stay(tmp_path, two_scenes, monkeypatch):
    sc = fresh(tmp_path)
    seen = []

    def notes_of(name):
        seen.append(name)
        return f"joint of {name}" if len(seen) == 1 else RuntimeError("the second scene is broken")
    fp, op, names = _add(sc, two_scenes, monkeypatch, notes_of)
    try:
        fp.add(op, bpy.context)
    except RuntimeError:
        pass
    note = "\n".join(fp.last_note())
    assert f"joint of {names[0]}" in note and "the second scene is broken" in note, note
    assert "Brought" in sc.fresing.last_message and "broken" in sc.fresing.last_message
