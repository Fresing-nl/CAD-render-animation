"""0668 H: task 0524 paste across projects – duplicated looks, and Copy's cost on a big project.
Run: ~/venv/bin/python -m pytest -q -s -p no:cacheprovider tasks/0668/H_outputs/test_h_0524_paste.py"""
import os, re, time
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
import fresing_render  # noqa: E402
from fresing_render.blender import build, clip_file, copy, workspaces  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _fresh(path=None):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    if path:
        assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


def _dupes(coll):
    return sorted(i.name for i in coll if re.search(r"\.\d{3}$", i.name))


def test_paste_twice_into_a_project_with_the_same_model(tmp_path):
    scene = _fresh(CRANE)
    a = str(tmp_path / "Projekt Kräne A.blend")
    bpy.ops.wm.save_as_mainfile(filepath=a)
    r = build.model_roots(scene)[0]
    assert bpy.ops.fresing.copy(names=r.name) == {"FINISHED"}
    note = clip_file.core.read_note()
    print("clip file", os.path.getsize(clip_file.core.blend_path(note)) // 1024, "kB")
    scene = _fresh(CRANE)                         # B has the same crane, same looks
    m0, me0, i0 = len(bpy.data.materials), len(bpy.data.meshes), len(bpy.data.images)
    for k in range(2):
        assert bpy.ops.fresing.paste(open_place=False) == {"FINISHED"}
        print(f"paste {k+1}: materials {m0} -> {len(bpy.data.materials)}, meshes {me0} -> {len(bpy.data.meshes)}, "
              f"images {i0} -> {len(bpy.data.images)}; '.NNN' materials: {_dupes(bpy.data.materials)[:6]}")
    print("model roots:", sorted(o.name for o in build.model_roots(scene)))


def test_copy_cost_on_a_big_project(tmp_path):
    n = int(os.environ.get("H_BIG", "25000"))
    scene = _fresh(CRANE)
    me = bpy.data.meshes.new("filler")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    col = bpy.data.collections.new("other parts"); scene.collection.children.link(col)
    for i in range(n):
        col.objects.link(bpy.data.objects.new(f"F{i}", me))
    p = str(tmp_path / "big.blend"); bpy.ops.wm.save_as_mainfile(filepath=p)
    r = build.model_roots(scene)[0]
    sub = next(o for o in scene.objects if o.get(build.PROP_KIND) == "assembly" and build.logical_parent(o) is r)
    for k in range(2):
        t = time.perf_counter()
        assert bpy.ops.fresing.copy(names=sub.name) == {"FINISHED"}
        dt = time.perf_counter() - t
        note = clip_file.core.read_note()
        print(f"{n} extra objects: Copy of one subassembly {dt:.2f} s, clip file "
              f"{os.path.getsize(clip_file.core.blend_path(note)) / 1e6:.1f} MB (project file "
              f"{os.path.getsize(p) / 1e6:.1f} MB)")
