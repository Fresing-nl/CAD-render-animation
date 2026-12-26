"""Task 0231: the Lifting tour sets – the load, its CoG and the hook are in every picture, and the new check
('the CoG is not hidden') really fails when something stands between the camera and the CoG (it failed on the old set:
the crane's own carrier deck was in the way at all three stops)."""
import os

import pytest

from fresing_render.blender import tour

LIFTING_STOPS = ("lifting_place", "lifting_cog", "lifting_hook", "lifting_rig", "lifting_path", "lifting_zones",
                 "lifting_plan")                                    # task 0412
RIG_STOPS = ("lifting_spreader",)       # task 0232 (lifting_rig is in LIFTING_STOPS: its CoG is the skid's)


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    folder = str(tmp_path_factory.mktemp("tourlift") / "Tour é")
    out = tour.build_all(folder, "9.9.9", only=("lifting", "lifting_make", "crane_setup"))
    yield bpy, folder, out
    fresing_render.unregister()


def test_the_sets_build_on_the_yard(built):
    bpy, folder, out = built
    assert out["errors"] == {}
    for set_id in ("lifting", "lifting_make", "crane_setup"):
        tour.open_set(folder, "9.9.9", set_id)
        sc = bpy.context.scene
        assert sc.fresing.background == "QUAY", set_id
    tour.open_set(folder, "9.9.9", "lifting")
    mats = [o for o in bpy.context.scene.objects if o.name.startswith("Tour crane mat")]
    assert len(mats) == 4


@pytest.mark.parametrize("stop_id", LIFTING_STOPS + RIG_STOPS + ("lifting_make", "crane_setup"))
def test_each_lifting_stop_passes_its_check(built, stop_id):
    bpy, folder, _out = built
    st = tour.find(stop_id)
    tour.open_set(folder, "9.9.9", st.set)
    assert tour.apply(st, bpy.context.scene) == []
    assert st.check(bpy.context.scene)


def test_the_load_is_real_size_and_the_cog_is_off_the_middle(built):
    bpy, folder, _out = built
    from fresing_render.blender import lifting
    tour.open_set(folder, "9.9.9", "lifting")
    sc = bpy.context.scene
    ld = lifting.plan(sc).loads[0]
    assert lifting.load_mass(sc, ld)[0] == pytest.approx(6000.0)
    xs = [lifting.cog_world(ld)[1]]
    assert xs[0] > 0.1                          # the pump and the motor are on the +y side of the frame


@pytest.mark.parametrize("stop_id", LIFTING_STOPS)
def test_a_part_between_camera_and_cog_is_found(built, stop_id):
    bpy, folder, _out = built
    from mathutils import Vector

    from fresing_render.blender import lifting
    st = tour.find(stop_id)
    tour.open_set(folder, "9.9.9", "lifting")
    sc = bpy.context.scene
    tour.apply(st, sc)
    cog = Vector(tuple(lifting.cog_world(lifting.plan(sc).loads[0])))
    eye = sc.camera.matrix_world.translation
    mid = eye.lerp(cog, 0.6)
    bpy.ops.mesh.primitive_cube_add(size=2.0, location=mid)
    wall = bpy.context.object
    wall.scale = (1.5, 1.5, 1.5)
    bpy.context.view_layer.update()
    with pytest.raises(ValueError, match="between the camera and the CoG"):
        st.check(sc)
    bpy.data.objects.remove(wall)


def test_the_clearance_leaves_out_the_mats_and_sees_the_ship(built):
    """Task 0424 (hunt 10 row 5): along the set's lift the clearance never comes from the crane's own mats or the
    ground it stands on; the ship beside the quay counts since task 0852l (the counterweight swings by her rail).
    Every moving part is counted once (the shackles hang under the hook block: rigging, not crane parts),
    and its words say no "%"."""
    bpy, folder, _out = built
    from fresing_render.blender import lifting, lifting_path
    from fresing_render.blender import lifting_zones as LZ
    st = tour.find("lifting_zones")
    tour.open_set(folder, "9.9.9", st.set)
    sc = bpy.context.scene
    assert tour.apply(st, sc) == []
    r = lifting_path.result(sc)
    clr = next(x for x in r["rows"] if x["id"] == "CLR")
    words = " ".join(str(x.get("words", "")) for x in r["rows"])
    assert "crane mat" not in words and "Ground" not in words and "to Quay (" not in words, words
    assert "%" not in str(clr.get("words", "")), clr
    c = lifting.active_crane(sc)
    ld = lifting.plan(sc).loads[0]
    kinds: dict = {}
    for b in LZ.clearance_for(sc, c, ld).bodies:
        kinds.setdefault(b.name, set()).add(b.kind)
    assert all(len(k) == 1 for k in kinds.values()), {n: k for n, k in kinds.items() if len(k) > 1}
    assert {next(iter(k)) for n, k in kinds.items() if n.startswith("FR shackle")} == {"rigging"}
    if clr["status"] == "red":
        assert any(w in clr["words"] for w in ("IBC", "PALLET", "Ship's rail")), clr["words"]
    assert "Not looked at: the water." in clr["words"], clr["words"]


def test_lifting_stops_pass_in_any_order(built):
    """Task 0583b: each stop's Go sets everything it shows – 'plan and drawings' right after 'clearance and zones'
    (the whole tour runs them one after the other) and the whole set in reverse order."""
    bpy, folder, _out = built
    ids = [s for s in LIFTING_STOPS + RIG_STOPS]
    for order in (["lifting_zones", "lifting_plan"], ids, ids[::-1]):
        tour.open_set(folder, "9.9.9", "lifting")
        sc = bpy.context.scene
        for stop_id in order:
            st = tour.find(stop_id)
            assert tour.apply(st, sc) == [], (order, stop_id)
            assert st.check(sc), (order, stop_id)
            _tiny_render(bpy, sc)       # the automatic run renders each stop before the next one's Go


def _tiny_render(bpy, sc):
    """What the automatic run does after a stop: the picture made small (this moves the camera), then rendered."""
    import tempfile
    import types

    from fresing_render.pccheck import tour as pc_tour
    ctx = types.SimpleNamespace(has_gpu=False, work=tempfile.mkdtemp())
    pc_tour.small_size(ctx, sc)
    pc_tour.render_to(ctx, sc, "x")
