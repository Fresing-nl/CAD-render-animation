"""Task 0825c, round 2: the Close-up forms of spreaders, clamps, hoists and the hook block are the same things as from far –
the same size, holes and named points – closed, not heavier than a close shot may be, and worn where the shape says so."""
import numpy as np
import pytest

from fresing_render.core import gear_beams as GB
from fresing_render.core import gear_close_beams as GC
from fresing_render.core import lifting_hoist as LH
from test_gear_beams import BEAMS, ODD, args
from test_gear_hardware import closed, volume

SPREADERS = {**{k: args(d) for k, d in BEAMS.items()}, **{k: (a + (None,))[:3] for k, a in ODD.items()}}
HOISTS = {k: (v[3], v[1], v[0]) for k, v in LH.HOISTS.items()}
CLAMPS = {"small": (0.10, 0.010, 1.0), "middle": (0.20, 0.015, 3.0), "large": (0.30, 0.030, 10.0), "no rating": (0.30, 0.030, 0.0)}
BLOCKS = {"1 t": (1.0, 1), "20 t": (20.0, 2), "200 t": (200.0, 4)}


def whole(m, far, most, off):
    """Closed, sound, light enough, and in the same place as the form for further away."""
    assert closed(m) and volume(m) > 0 and np.isfinite(m.verts).all()
    assert np.allclose(np.linalg.norm(m.attrs["corner"], axis=1), 1.0, atol=1e-6)
    assert m.triangles <= most, m.triangles
    assert set(m.points) == set(far.points)
    for k, p in far.points.items():
        assert np.allclose(m.points[k], p, atol=1e-9), k
    d = np.r_[m.verts.min(0) - far.verts.min(0), m.verts.max(0) - far.verts.max(0)]
    assert np.abs(d).max() < off, d
    w, c = m.attrs["wear"], m.attrs["cut"]
    assert w.shape == c.shape == m.verts.shape and w.min() >= 0 and w.max() <= 1 + 1e-9
    assert (np.linalg.norm(c, axis=1) <= 1 + 1e-6).all()
    assert (w[:, 0] > 0.9).any() and (w[:, 1] > 0.5).any()           # it has edges to chip and places that rub
    assert len(m.look) == m.triangles and m.look.max() < GC.LOOKS


@pytest.mark.parametrize("name", SPREADERS)
def test_a_spreader_close_by_is_the_same_spreader(name):
    bottom, wll, top = SPREADERS[name]
    m, far = GC.spreader(bottom, wll, top), GB.spreader(bottom, wll, top)
    whole(m, far, 400_000, 0.005 + 0.001 * np.ptp(far.verts, axis=0).max())
    q = GB.layout(bottom, wll, top)
    for x, y, face, eye, way, _half in q.eyes:                       # every hole free, and worn by the pin in it
        at = np.array([x, y, face + way * eye])
        d = np.hypot(*(m.verts - at)[:, (0, 2)].T)
        in_it = (np.abs(m.verts[:, 1] - y) < 0.6 * q.scale)
        assert d[in_it].min() > 0.66 * q.scale
        assert m.attrs["wear"][in_it & (d < 0.70 * q.scale), 1].min() > 0.9


@pytest.mark.parametrize("name", HOISTS)
def test_a_hoist_close_by_is_the_same_hoist(name):
    a = HOISTS[name]
    whole(GC.hoist(*a), GB.hoist(*a), 170_000, 0.02)


@pytest.mark.parametrize("name", CLAMPS)
def test_a_clamp_close_by_is_the_same_clamp(name):
    a = CLAMPS[name]
    m = GC.beam_clamp(*a)
    whole(m, GB.beam_clamp(*a), 70_000, 0.002)
    assert (GC.PLATE in m.look) == (a[2] > 0)                        # no rating nobody gave


@pytest.mark.parametrize("name", BLOCKS)
def test_a_hook_block_close_by_is_the_same_block(name):
    a = BLOCKS[name]
    whole(GC.crane_hook_block(*a), GB.crane_hook_block(*a), 170_000, 0.03)


def test_an_unknown_rating_is_not_written_close_by_either():
    for m in (GC.spreader([[-1, 0], [1, 0]], 5.0, rated=False), GC.hoist(0.4, 2.0, rated=False), GC.crane_hook_block(10.0, rated=False)):
        assert GC.PLATE not in m.look
    a, b = GC.spreader([[-1, 0], [1, 0]], 5.0, rated=False), GC.spreader([[-1, 0], [1, 0]], 5.0)
    assert (a.look == GC.INK).sum() < (b.look == GC.INK).sum()


def test_a_chain_link_is_the_apps_link_with_its_weld():
    from fresing_render.core import lifting_shapes as SH
    near, link = SH.chain_link(0.008), GC.chain_link(0.008)
    assert np.allclose(np.ptp(near.verts, axis=0), np.ptp(link.V, axis=0), atol=0.2 * 0.008)
    assert link.wear[np.abs(link.V[:, 2]) > 0.012, 1].max() > 0.9 and link.wear[np.abs(link.V[:, 2]) < 0.002, 1].max() < 0.1
    m = GC.chain([(0, 0, 0), (0, 0, -0.5)], 0.008)
    assert closed(m) and m.triangles == 20 * len(link.T)


def test_without_the_cutting_library_it_is_still_whole(monkeypatch):
    monkeypatch.setattr(GC, "_manifold", lambda: None)
    GC._load_plate.cache_clear()
    GC._painted.cache_clear()
    try:
        assert closed(GC.spreader([[-1, 0], [1, 0]], 5.0)) and closed(GC.hoist(0.4, 2.0))
    finally:
        GC._load_plate.cache_clear()
        GC._painted.cache_clear()


def test_the_same_twice_and_no_shared_state():
    a, b = (GC.crane_hook_block(10.0) for _ in range(2))
    assert np.array_equal(a.verts, b.verts) and np.array_equal(a.attrs["wear"], b.attrs["wear"])


def test_in_blender_its_looks_and_its_wear_arrive():
    import bpy

    from fresing_render.blender import gear_close_looks as BC
    m = GC.hoist(0.4, 2.0)
    before = len(bpy.data.materials)
    me = BC.mesh("close hoist", m)
    try:
        used = np.unique(m.look)
        assert len(me.materials) == len(used) and len(me.polygons) == m.triangles
        mi = np.empty(len(me.polygons), np.int32)
        me.polygons.foreach_get("material_index", mi)
        assert np.array_equal(used[mi], m.look)
        w = np.empty(3 * len(me.vertices), np.float32)
        me.attributes[BC.WEAR].data.foreach_get("vector", w)
        assert np.allclose(w.reshape(-1, 3), m.attrs["wear"], atol=1e-6) and BC.CUT in me.attributes
        made = len(bpy.data.materials)
        again = BC.mesh("close hoist 2", m)
        assert len(bpy.data.materials) == made > before and list(again.materials) == list(me.materials)
        for mat in me.materials:
            kinds = {n.bl_idname for n in mat.node_tree.nodes}
            assert not kinds & {"ShaderNodeTexImage", "ShaderNodeBevel", "ShaderNodeScript"}      # also in EEVEE, no files
            assert mat.node_tree.animation_data is None
    finally:
        for q in [q for q in bpy.data.meshes if q.name.startswith("close hoist")]:
            bpy.data.meshes.remove(q)


def test_the_amounts_have_the_names_everybody_uses():
    from fresing_render.core import condition
    assert GC.WEAR == condition.KEYS and all(len(v) == len(GC.WEAR) for v in GC.READY.values())
    assert GC.READY["New"] == (0.0,) * 10


def spread(look, how, tmp_path, kind="itself"):
    """How uneven the plain colour of a plate is whose every spot is an edge, a rubbed place and a corner that holds dirt: the
    standard deviation over the picture. ``kind``: the amounts stand on the thing itself, on the copy that shows it, or nowhere."""
    import bpy

    from fresing_render.blender import gear_close_looks as BC
    sc = bpy.data.scenes.new("worn")
    made = []
    try:
        me = bpy.data.meshes.new("worn plate")
        me.from_pydata([(-.1, -.1, 0), (.1, -.1, 0), (.1, .1, 0), (-.1, .1, 0)], [], [(0, 1, 2, 3)])
        me.attributes.new(BC.WEAR, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", [0.5] * 12)
        me.attributes.new(BC.CUT, "FLOAT_VECTOR", "POINT")
        me.materials.append(look())
        ob = shown = bpy.data.objects.new("worn plate", me)
        made += [ob]
        if kind == "copy":
            col = bpy.data.collections.new("worn shape")
            col.objects.link(ob)
            shown = bpy.data.objects.new("worn copy", None)
            shown.instance_type, shown.instance_collection = "COLLECTION", col
            made += [shown, col]
        sc.collection.objects.link(shown)
        if kind != "nowhere":
            BC.set_wear(shown, how)
        cam = bpy.data.cameras.new("worn")
        cam.type, cam.ortho_scale = "ORTHO", 0.18
        eye = bpy.data.objects.new("worn eye", cam)
        eye.location = (0, 0, 1)
        sc.collection.objects.link(eye)
        made += [eye, cam, me]
        world = bpy.data.worlds.new("worn")
        world.use_nodes = True
        world.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
        made += [world]
        sc.camera, sc.world, sc.render.engine = eye, world, "CYCLES"
        sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.use_adaptive_sampling = 128, False, False      # (fewer: the grain hides it)
        sc.render.resolution_x = sc.render.resolution_y = 64
        sc.view_settings.view_transform = "Raw"
        sc.render.image_settings.file_format = "OPEN_EXR"
        sc.render.filepath = str(tmp_path / "worn.exr")
        bpy.ops.render.render(write_still=True, scene=sc.name)
        im = bpy.data.images.load(sc.render.filepath)
        px = np.array(im.pixels[:]).reshape(-1, 4)[:, :3]
        bpy.data.images.remove(im)
        return float(px.std(0).max()), px.mean(0)
    finally:
        bpy.data.scenes.remove(sc)
        bpy.data.batch_remove([q for q in made if q is not None])


@pytest.mark.parametrize("k", range(GC.LOOKS))
def test_nothing_worn_is_left_when_new(k, tmp_path):
    from fresing_render.blender import gear_close_looks as BC
    look = BC.mats()[k]
    new, colour = spread(look, "New", tmp_path)
    bare, same = spread(look, "New", tmp_path, "nowhere")
    worn, _ = spread(look, "Worn", tmp_path)
    print(k, "new", round(new, 4), "worn", round(worn, 4), colour.round(3))
    assert np.allclose(colour, same, atol=1e-3) and abs(new - bare) < 1e-3                 # nobody wrote anything = brand new
    assert worn > 3 * new and new < 0.012, (new, worn)


def test_a_shared_shape_is_as_worn_as_the_thing_that_shows_it(tmp_path):
    from fresing_render.blender import gear_close_looks as BC
    look = BC.mats()[0]
    new, a = spread(look, "New", tmp_path, "copy")
    worn, b = spread(look, "Worn", tmp_path, "copy")
    assert worn > 5 * new and np.abs(a - b).max() > 0.05
