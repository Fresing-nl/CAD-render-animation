import os, pytest
bpy = pytest.importorskip("bpy")
import addon_utils
import fresing_render
from fresing_render.blender import queue
from fresing_render.core import queue_store as qs

@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()

def test_undo_brings_back_a_job_another_window_removed(tmp_path):
    path = str(tmp_path / "cfg" / "queue.json")
    queue.use_store(path)
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Alpha.blend"))
        sc = bpy.context.scene
        job = queue.add_job(sc, "STILL", quality="draft")
        jid = job.job_id
        saved = {k: getattr(job, k) for k in ("job_id", "kind", "label", "quality", "status", "project")}
        # the undo step after Add holds this row.  Another app window (process) removes the job:
        qs.edit(path, lambda d: qs.remove(d, [jid]))
        queue.refresh(sc)                      # the 2 s timer
        assert [r.job_id for r in sc.fresing.queue] == []
        # Ctrl+Z of anything the user did since the Add restores the row (memfile undo), then _after_undo runs push:
        r = sc.fresing.queue.add()
        for k, v in saved.items():
            setattr(r, k, v)
        queue.push(sc)
        ids = [j["id"] for j in qs.read(path)["jobs"]]
        print("store after undo:", ids)
        assert jid not in ids, "a job removed in another window came back after an undo"
    finally:
        queue.use_store("", pc=None)
