"""Model update on a made track: keep the loop or say which maker to use, and ask before removing orphan rotations."""

SECS = 21      # until a run has recorded it (task 1022)
import json
from pathlib import Path

import pytest

bpy = pytest.importorskip("bpy")
import fresing_render  # noqa: E402
from fresing_render.blender import build, joints, reimport, tracks, update_losses  # noqa: E402
from fresing_render.importer import step_reader  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def cache(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    path = tmp_path_factory.mktemp("loops")
    step_reader.read_step(str(Path(__file__).parent / "data/test_chains.step"), str(path), quality="draft", workers=0)
    yield path
    fresing_render.unregister()


@pytest.fixture
def machine(cache, tmp_path):
    import shutil
    bpy.ops.wm.read_factory_settings(use_empty=True)
    root = build.build(str(cache))
    bpy.context.scene.fresing.model_count = 1
    bpy.context.view_layer.update()
    names = wheels()
    assert bpy.ops.fresing.digging_chain_make(wheels=names) == {"FINISHED"}
    t = bpy.context.scene.fresing.tracks[0]
    t.name = "Feed"
    path = tmp_path / "new"
    shutil.copytree(cache, path)
    file = path / "tree.json"
    tree = json.loads(file.read_text())
    wheel = next(nd for nd in tree["nodes"] if nd["name"] == "SPARE IDLER")
    mesh = tree["meshes"][wheel["mesh"]]
    mesh.update(axes=[], axis_faces=[], axis_radii=[], key="no-round-face")
    file.write_text(json.dumps(tree))
    return bpy.context.scene, root, str(path)


def wheels():
    return ";".join(next(o.name for o in bpy.context.scene.objects if o.get(build.PROP_NAME) == name)
                    for name in ("SPARE DRIVE", "SPARE IDLER"))


def test_lost_loop_offers_the_right_maker(machine):
    sc, root, folder = machine
    before = update_losses.preview(sc, root, folder)
    assert any("Feed" in r and "look at this" in r for r in before.motion)
    reimport.update_model(bpy.context, root, folder)
    assert not sc.fresing.tracks
    from fresing_render.blender import update_motion
    row = next(r for r in update_motion.report(sc)["rows"] if r[1] == "Feed")
    assert row[2] == "lost" and update_motion.MAKERS[row[0]] == "digging_chain_make"
    assert any("Feed" in n.text and "again" in n.text for n in sc.fresing.report_notes)


def test_make_again_asks_and_only_removes_its_own(machine):
    sc, root, _ = machine
    item = sc.fresing.tracks[0]
    key = tracks.key_of(item)
    tracks._remove_loop(sc, item)
    sc.fresing.tracks.remove(0)                    # reproduce an old project with the maker's rotations left
    from mathutils import Vector
    user = joints.create(sc, "ROTATE", [next(o for o in sc.objects if o.get(build.PROP_NAME) == "DECK")],
                         Vector(), Vector((0, 0, 1)), name="My wheel")
    mine = user.motion
    old = [j.motion.name for j in sc.fresing.joints if j.motion.get(tracks.TAG) == key]
    assert len(old) == 3
    assert bpy.ops.fresing.digging_chain_make(wheels=wheels()) == {"CANCELLED"}
    assert all(bpy.data.objects.get(n) for n in old)
    assert bpy.ops.fresing.digging_chain_make(wheels=wheels(), clear_leftovers=True) == {"FINISHED"}
    assert joints.find(sc, "My wheel").motion == mine
    assert len(sc.fresing.tracks) == 1 and len(sc.fresing.joints) == 4


def test_confirmed_cleanup_is_undoable_even_if_the_new_loop_fails(machine, monkeypatch):
    from fresing_render.blender import chain_make
    sc, _, _ = machine
    tracks._remove_loop(sc, sc.fresing.tracks[0])
    sc.fresing.tracks.remove(0)

    def fail(*args):
        raise tracks.TrackError("The replacement wheels do not fit.")

    monkeypatch.setattr(chain_make, "make", fail)
    assert bpy.ops.fresing.digging_chain_make(wheels=wheels(), clear_leftovers=True) == {"FINISHED"}
    assert "Undo to restore" in sc.fresing.last_message
