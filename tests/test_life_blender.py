"""1047b. Run the operator and inspect what Blender actually plays after reopening."""
import pytest

bpy = pytest.importorskip("bpy")
import fresing_render
from fresing_render.blender import build, clash, last_picture, life, lifting_plan, web3d
from fresing_render.core.life import plan


@pytest.fixture(scope="module")
def registered():
    owned = not hasattr(bpy.types.Scene, "fresing")
    if owned:
        fresing_render.register()
    yield
    if owned:
        fresing_render.unregister()


def test_replay(tmp_path, registered):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 12, 72
    sc.frame_set(21)
    s = sc.fresing
    assert not s.life_on and not life.after_build(sc)
    bpy.ops.mesh.primitive_cube_add(scale=(5, 1, .2))
    part = bpy.context.object
    part[build.PROP_KIND] = "part"
    assert life.read(sc).perches
    op = bpy.ops.fresing.life
    assert op(kind="pigeon") == {"FINISHED"}
    assert op() == {"FINISHED"}
    assert s.life_kinds == "crow" and sc.frame_current == 21
    assert list(build.iter_parts(sc)) == [part]
    assert web3d.objects(sc) == ([part], [])
    display, = [o for o in sc.objects if o.get("fr_life") == "display"]
    assert display.get(clash.NO_CLASH)
    life.client(sc, True)
    assert display.hide_viewport and display.hide_render
    life.client(sc, False)
    assert not display.hide_render and not display.hide_viewport
    last_picture.ended(sc, "saved", "ok", path="test.png")
    assert lifting_plan.picture(sc)[0] is None
    def counts():
        return tuple(len(getattr(bpy.data, name)) for name in ("objects", "meshes", "node_groups", "collections", "materials"))
    def frame(scene, n):
        scene.frame_set(n)
        return [(i.object.name, tuple(i.matrix_world.translation)) for i in
                bpy.context.evaluated_depsgraph_get().object_instances if i.is_instance]
    before = counts()
    a, b = frame(sc, 12), frame(sc, 32)
    assert a and a != b
    assert not life.after_build(sc)
    assert counts() == before and frame(sc, 12) == a
    path = str(tmp_path / "Gulls.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert sc.fresing.life_omit == "pigeon"
    assert frame(sc, 32) == b and frame(sc, 12) == a
    assert op(remove=True) == {"FINISHED"}
    assert not sc.fresing.life_on and not any(o.get("fr_life") for o in sc.objects)
    assert "Life" in lifting_plan.picture(sc)[1]
    last_picture.ended(sc, "saved", "copy", path="copy.png", resave=True)
    assert sc.fresing.life_picture
    last_picture.ended(sc, "saved", "fresh", path="clean.png")
    assert not sc.fresing.life_picture


def test_merged_quay_and_rail(registered):
    from fresing_render.blender import surroundings
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.frame_end = 48
    for z, size in ((-.1, (10, 4, .1)), (1., (4, .025, .04))):
        bpy.ops.mesh.primitive_cube_add(location=(0, 0, z), scale=size)
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.join()
    quay = bpy.context.object
    quay[surroundings.TAG] = "structure"
    w = life.read(sc)
    assert w.extra["clearance"]
    assert any(p[2] == pytest.approx(0.) for p, *_ in w.perches)
    assert any(p[2] == pytest.approx(1.04) and room == 0 for p, _, room, _ in w.perches)
    assert plan(w, 60, 2)

def test_open_sky_and_weather(registered):
    from fresing_render.core import weather
    import numpy as np
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.background = "SKY"
    sc.fresing.weather.enabled = True
    sc.fresing.weather.wind = 4
    w = life.read(sc)
    assert w.extra["outdoors"]
    assert np.linalg.norm(w.wind) == pytest.approx(weather.bft_to_ms(4))
    assert "geese" in {b.kind.id for b in plan(w, 35, 7)}
