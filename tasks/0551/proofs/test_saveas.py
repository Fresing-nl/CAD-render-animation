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

def test_save_as_leaves_the_jobs_behind(tmp_path):
    path = str(tmp_path / "cfg" / "queue.json")
    queue.use_store(path)
    try:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        sc = bpy.context.scene
        sc.fresing.out_folder = str(tmp_path / "out")
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Crane.blend"))
        queue.on_load(sc)
        job = queue.add_job(sc, "STILL", quality="draft")
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "Crane v2.blend"))    # File > Save As
        sc = bpy.context.scene
        print("job project:", qs.find(qs.read(path), job.job_id)["project"])
        print("is_own after Save As:", queue.is_own(sc, sc.fresing.queue[0]))
        assert queue.is_own(sc, sc.fresing.queue[0])
    finally:
        queue.use_store("", pc=None)
