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

def new_project(tmp_path, name):
    bpy.ops.wm.read_factory_settings(use_empty=True)          # File > New, nothing saved
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path / name)
    bpy.data.objects.new(name, bpy.data.meshes.new(name))     # something to tell the projects apart
    return sc

def test_two_unsaved_projects_share_one_key(tmp_path):
    path = str(tmp_path / "cfg" / "queue.json")
    queue.use_store(path)
    try:
        a = new_project(tmp_path, "ModelA")
        ja = queue.add_job(a, "STILL", quality="draft").job_id
        copy_a = queue.snapshot(a)
        b = new_project(tmp_path, "ModelB")                    # another unsaved project, same app session
        jb = queue.add_job(b, "STILL", quality="draft").job_id
        print("A's job is own in B:", queue.is_own(b, b.fresing.queue[0]))
        copy_b = queue.snapshot(b)
        d = qs.read(path)
        print("copy A:", copy_a, os.path.exists(copy_a)); print("copy B:", copy_b)
        print("A's job renders:", qs.find(d, ja)["blend"])
        assert qs.find(d, ja)["blend"] == copy_a, "project A's job now renders project B's copy"
    finally:
        queue.use_store("", pc=None)
