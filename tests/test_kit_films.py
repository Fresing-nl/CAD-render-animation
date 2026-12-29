"""A demo kit's films in this PC's render queue (task 0769, part B): the kit's last stage adds its film; Make hands it
to the PC's queue as a job the user added, once – opening the project again adds nothing, a kit without films adds
nothing, a project made again replaces its films still waiting."""

import json
import os

import pytest

from fresing_render.core import demo_kits
from fresing_render.core import queue_store as qs

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SHIPPED = os.path.join(ROOT, "fresing_render", "data", "demo_kit_test.zip")


def _row(jid, project="/p/kit.blend", kit="test-kit", status="WAITING"):
    return {"id": jid, "project": project, "name": "kit", "kind": "ANIMATION", "animation": "Test kit",
            "handed": kit, "status": status}


def test_hand_in_once_and_a_new_make_replaces_what_still_waits():
    data = qs.empty()
    assert qs.hand_in(data, [_row("a1")]) == 1
    assert qs.hand_in(data, [_row("a1")]) == 0                    # opened again: nothing new
    data["jobs"][0]["status"] = "DONE"
    qs.remove(data, ["a1"])
    assert qs.hand_in(data, [_row("a1")]) == 0                    # rendered and taken out: never back
    assert qs.hand_in(data, [_row("b1")]) == 1
    assert qs.hand_in(data, [_row("b2")]) == 1                    # made again: the old film still waiting gives way
    assert [j["id"] for j in data["jobs"]] == ["b2"]
    other = _row("c1", project="/p/other.blend")
    assert qs.hand_in(data, [other]) == 1 and len(data["jobs"]) == 2  # another project's films stay
    assert qs.hand_in(data, []) == 0
    assert "1 film of the demo is waiting" in qs.films_in_words(1)


def test_remake_replaces_only_unstarted_films_and_reopening_old_copy_keeps_new_film(tmp_path):
    data = qs.empty()
    old, new = [str(tmp_path / f"Build-{n}-abc" / "9" / "kit 9.blend") for n in (1, 2)]
    rows = [_row(jid, old) for jid in ("waiting", "rendering", "finished", "resuming")]
    assert qs.hand_in(data, rows) == 4
    qs.find(data, "rendering")["status"] = "RUNNING"
    qs.find(data, "finished")["status"] = "DONE"
    qs.find(data, "resuming")["dirs"] = ["frames"]
    assert qs.hand_in(data, [_row("new", new)]) == 1
    assert qs.hand_in(data, rows) == 0
    assert [j["id"] for j in data["jobs"]] == ["rendering", "finished", "resuming", "new"]
    assert qs.find(data, "new")["project"] == new


@pytest.fixture
def app(tmp_path, monkeypatch):
    import bpy  # noqa: I001
    import addon_utils

    import fresing_render
    from fresing_render.blender import queue
    monkeypatch.setenv(demo_kits.ENV, str(tmp_path / "kits"))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    queue.use_store("", None)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.unregister()


def test_the_kit_s_film_waits_in_the_pc_queue_once(app, tmp_path):
    import bpy

    from fresing_render.blender import demo, queue
    info = demo_kits.add(SHIPPED, demo.kits_dir(), "9.9.9")
    folder = demo.kit_folder(str(tmp_path / "Demo é"), info.id)
    out = demo.build_project(folder, "9.9.9", small=True, kit=info)
    films = out["films"]
    assert len(films) == 1 and films[0]["kind"] == "ANIMATION" and films[0]["animation"] == "Test kit"
    assert films[0]["project"] == out["path"] and films[0]["handed"] == "test-kit" and not films[0]["blend"]
    assert films[0]["out_dir"]
    store = str(tmp_path / "pc queue" / "queue.json")
    queue.use_store(store, pc=True)
    assert queue.hand_in(films) == 1                               # Make it: the film waits in the PC's queue
    assert queue.hand_in(films) == 0
    for _ in range(2):                                             # opened twice: still one
        bpy.ops.wm.open_mainfile(filepath=out["path"])
        sc = bpy.context.scene
        jobs = qs.read(store)["jobs"]
        assert [j["id"] for j in jobs] == [films[0]["id"]]
        assert qs.same_project(jobs[0]["project"], out["path"])
        assert [r.job_id for r in sc.fresing.queue] == [films[0]["id"]]   # the list shows it as any job
    # the job renders the kit's project file (no copy: the runner takes the saved file)
    assert jobs[0]["status"] == "WAITING" and jobs[0]["blend"] == ""


def test_a_project_with_films_opened_first_hands_them_in(app, tmp_path):
    import bpy

    from fresing_render.blender import demo, queue
    info = demo_kits.add(SHIPPED, demo.kits_dir(), "9.9.9")
    folder = demo.kit_folder(str(tmp_path / "k"), info.id)
    out = demo.build_project(folder, "9.9.9", small=True, kit=info)
    store = str(tmp_path / "q" / "queue.json")
    queue.use_store(store, pc=True)
    bpy.ops.wm.open_mainfile(filepath=out["path"])                 # (the app was closed before Make ended)
    assert [j["id"] for j in qs.read(store)["jobs"]] == [out["films"][0]["id"]]
    assert "waiting in the render queue" in bpy.context.scene.fresing.last_message


def test_a_kit_without_films_adds_nothing(app, tmp_path):
    from fresing_render.blender import demo, queue
    info = demo_kits.add(SHIPPED, demo.kits_dir(), "9.9.9")
    out = demo.build_project(demo.kit_folder(str(tmp_path / "n"), info.id), "9.9.9", small=True, kit=info,
                             only=("kit_model", "box", "finish"))
    assert out["films"] == []
    store = str(tmp_path / "q" / "queue.json")
    queue.use_store(store, pc=True)
    import bpy
    bpy.ops.wm.open_mainfile(filepath=out["path"])
    assert qs.read(store)["jobs"] == []
