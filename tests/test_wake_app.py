"""Task 0838b: the new wake in the sea of the app (Blender as a module, the thrusters test model): which of the three trees
the water shows, a film with a stop, opened again without its map, the Trail slider, an ocean type changed in place, and
the nodes rendered by Cycles against ``core/wake.py``."""
import glob
import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, ops_import, sea_settings, surroundings, wake  # noqa: E402
from fresing_render.blender import vessel_work as VW  # noqa: E402
from fresing_render.core import wake as W  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
MODEL = os.path.join(HERE, "data", "test_thrusters.step")


@pytest.fixture(scope="module")
def made(tmp_path_factory):
    """The test model at sea, sailing 8 knots, saved once: every test opens its own."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    folder = tmp_path_factory.mktemp("wake")
    keep = list(ops_import._ROOT_OVERRIDE)
    ops_import._ROOT_OVERRIDE[:] = [str(folder / "cache")]
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    VW.set_up_test_model(bpy.context.scene)
    path = str(folder / "at sea.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path
    ops_import._ROOT_OVERRIDE[:] = keep
    fresing_render.unregister()


@pytest.fixture
def scene(made):
    bpy.ops.wm.open_mainfile(filepath=made)
    return bpy.context.scene


def node():
    n = list(wake._sea_nodes())
    assert len(n) == 1
    return n[0]


def shows():
    return node().node_tree["fr_wake_tree"]


def film(sc, start=6.0, dur=4.0, tail=10.0, **step):
    a = sc.fresing.animations.add()
    a.name, a.tail = "Stop", tail
    b = a.blocks.add()
    b.kind, b.start, b.duration, b.easing = "VESSEL", start, dur, "LINEAR"
    b.vw_mode = "STILL"
    for k, v in step.items():
        setattr(b, "vw_" + k, v)
    r = animation.bake(sc, a)
    assert not [w for w in r["warnings"] if "wake" in w], r["warnings"]
    return a


def test_the_speed_slider_is_live_and_nothing_is_made_again(scene):
    mat = next(m for m in bpy.data.materials if m.get("fr_env") == "water" and m.users)
    n, count = node(), len(mat.node_tree.nodes)
    assert shows() == "straight" and wake.film(scene) is None
    assert n.inputs["Half length"].default_value == pytest.approx(20.0, abs=0.05)
    assert n.inputs["X"].is_linked and all(n.outputs[k].is_linked for k in wake.OUTPUTS)
    scene.fresing.weather.vessel_speed = 5.0
    assert scene["fr_vw_ahead"] == 5.0 and shows() == "straight" and len(mat.node_tree.nodes) == count
    assert not any(k.startswith(wake.PREFIX) for k in scene.keys() if k != wake.PREFIX + wake.LESS)   # nothing keyed
    scene.fresing.weather.vessel_speed = 0.0
    assert not list(wake._sea_nodes()) or shows() == "none"


def test_an_ocean_type_keeps_the_nodes_and_a_still_vessel_shows_nothing(scene):
    """0702: a type with a current and one without set the water's numbers in place; the wake's group stays."""
    sea_settings.apply_type(scene, "NORTH_SEA")
    n, tree = node(), node().node_tree
    was, name = surroundings.STATS["in place"], n.id_data.nodes[0].as_pointer()
    sea_settings.apply_type(scene, "TROPICAL" if "TROPICAL" in _types() else _types()[3])
    assert surroundings.STATS["in place"] == was + 1
    assert node().node_tree == tree and node().id_data.nodes[0].as_pointer() == name
    fade = scene.fresing.sea.foam_fade
    assert node().inputs["Foam fade"].default_value == pytest.approx(fade)
    scene.fresing.sea.foam_fade = fade + 2.0
    assert node().inputs["Foam fade"].default_value == pytest.approx(fade + 2.0)
    scene.fresing.vessel_work.mode = "STILL"                 # (an ocean type's sea keeps the node: it draws nothing)
    kind = shows()
    lay = VW.stored_layout(scene) or {}
    assert kind == ("straight" if lay.get("trail") else "none")
    scene.fresing.vessel_work.mode = "AHEAD"
    assert shows() == "straight"


def _types():
    from fresing_render.core import sea_types
    return list(sea_types.TYPES)


def test_a_stop_in_a_film_makes_the_map_and_clear_takes_it_off(scene):
    nodes = len(node().id_data.nodes)
    film(scene)
    f = wake.film(scene)
    assert shows() == "map" and f["end"] == scene.frame_end and len(node().id_data.nodes) == nodes
    images = [i for i in bpy.data.images if i.get("fr_wake_map")]
    assert [i["fr_wake_map"] for i in images] == ["last"] and os.path.isfile(images[0].filepath)
    assert images[0].is_float and images[0].colorspace_settings.name == "Non-Color"
    fps = scene.render.fps / scene.render.fps_base
    got = {}
    for fr in (1, int(6 * fps), int(8 * fps), scene.frame_end):
        scene.frame_set(fr)
        got[fr] = {k: scene[wake.PREFIX + k] for k in wake.KEYED}
        assert got[fr]["t"] == pytest.approx(fr / fps, abs=1e-4)
    a, b, c, d = got.values()
    assert b["way"] - a["way"] == pytest.approx(8 * W.KNOT * (b["t"] - a["t"]), abs=2e-3) and b["kn"] == pytest.approx(8.0)
    assert 3.0 < c["kn"] < 5.0 and d["kn"] == pytest.approx(0.0, abs=1e-6)
    assert d["way"] == pytest.approx(d["sx"], abs=1e-2) and abs(d["sy"]) < 1e-3
    assert d["way"] - a["way"] == pytest.approx(8 * W.KNOT * (8.0 + 1 / fps - a["t"]), abs=0.05)     # (0 s = frame 1)
    animation.clear_keys(scene)
    assert shows() == "straight" and wake.film(scene) is None
    assert not any(wake.PREFIX + k in scene for k in wake.KEYED)
    same = len(bpy.data.images)
    animation.bake(scene, scene.fresing.animations[-1])                                  # … and again: the same map
    assert shows() == "map" and len(bpy.data.images) == same


def test_one_speed_all_film_needs_no_map(scene):
    film(scene, mode="AHEAD", speed=8.0)
    assert shows() == "straight" and wake.film(scene) is None


def test_the_trail_slider_works_on_a_built_film(scene):
    v = scene.fresing.vessel_work
    assert v.trail == 100.0 and scene.get(wake.PREFIX + wake.LESS, 0.0) == 0.0
    film(scene)
    path = next(i for i in bpy.data.images if i.get("fr_wake_map")).filepath
    v.trail = 50.0
    assert scene[wake.PREFIX + wake.LESS] == pytest.approx(0.5) and scene.fresing.anim_baked and shows() == "map"
    assert next(i for i in bpy.data.images if i.get("fr_wake_map")).filepath == path     # a number only
    v.trail = 150.0                        # longer than the map was made for: it reaches back further
    longer = next(i for i in bpy.data.images if i.get("fr_wake_map")).filepath
    assert longer != path and os.path.isfile(longer) and scene.fresing.anim_baked
    v.trail = 200.0
    assert next(i for i in bpy.data.images if i.get("fr_wake_map")).filepath == longer


def test_opened_without_its_map_it_is_made_again(scene, tmp_path):
    """Another PC, a cleaned cache, the render queue's Blender: the project holds the film's keys, never the pictures."""
    film(scene)
    im = next(i for i in bpy.data.images if i.get("fr_wake_map"))
    path, size = im.filepath, tuple(im.size)
    project = str(tmp_path / "film.blend")
    bpy.ops.wm.save_as_mainfile(filepath=project, copy=True)
    assert os.path.getsize(project) < 60e6
    old = open(path, "rb").read()
    for f in glob.glob(os.path.join(wake.cache_dir(), "*")):
        os.remove(f)
    keep, ops_import._ROOT_OVERRIDE[:] = list(ops_import._ROOT_OVERRIDE), [str(tmp_path / "other cache")]
    try:
        bpy.ops.wm.open_mainfile(filepath=project)
        im = next(i for i in bpy.data.images if i.get("fr_wake_map"))
        assert os.path.isfile(im.filepath) and "other cache" in im.filepath and tuple(im.size) == size
        assert im.has_data and open(im.filepath, "rb").read() == old                      # the same film, the same map
        assert shows() == "map"
    finally:
        ops_import._ROOT_OVERRIDE[:] = keep


NX, NY, PX = 24, 24, 4


def _render(build, x, y, tmp, n_out):
    """``build(b, x, y)`` -> sockets, as Cycles works them out at the places (x, y)."""
    sc = bpy.context.scene
    for ob in list(sc.objects):
        ob.hide_render = True
    verts, faces = [], []
    for j in range(NY):
        for i in range(NX):
            k = len(verts)
            verts += [(i, j, 0), (i + 1, j, 0), (i + 1, j + 1, 0), (i, j + 1, 0)]
            faces.append((k, k + 1, k + 2, k + 3))
    me = bpy.data.meshes.new("grid")
    me.from_pydata(verts, [], faces)
    at = me.attributes.new("at", "FLOAT_VECTOR", "FACE")
    at.data.foreach_set("vector", np.stack([x, y, 0 * x], 1).astype(np.float32).ravel())
    grid = bpy.data.objects.new("grid", me)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    for ob in (grid, cam):
        sc.collection.objects.link(ob)
    cam.data.type, cam.data.ortho_scale, cam.location = "ORTHO", NX, (NX / 2, NY / 2, 10.0)
    sc.camera = cam
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", NX * PX, NY * PX, 100
    c = sc.cycles
    c.device, c.samples, c.use_denoising, c.pixel_filter_type, c.filter_width = "CPU", 1, False, "BOX", 1.0
    st = r.image_settings
    st.file_format, st.color_mode, st.color_depth = "OPEN_EXR", "RGB", "32"
    world, sc.world = sc.world, None
    mat = bpy.data.materials.new("eval")
    mat.use_nodes = True
    me.materials.append(mat)
    nt = mat.node_tree
    nt.nodes.clear()
    b = surroundings._NB(nt)
    p = b.sep(b.new("ShaderNodeAttribute", attribute_type="GEOMETRY", attribute_name="at").outputs["Vector"])
    socks = build(b, p["X"], p["Y"])
    em, out = nt.nodes.new("ShaderNodeEmission"), nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    got = np.zeros((NX * NY, n_out))
    for k in range(0, n_out, 3):
        trio = [b.math("ADD", s, 4.0) for s in socks[k:k + 3]]
        nt.links.new(b.comb(*trio, *([0.0] * (3 - len(trio)))), em.inputs["Color"])
        r.filepath = str(tmp / f"eval{k}.exr")
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(r.filepath, check_existing=False)
        px = np.array(im.pixels[:], np.float64).reshape(NY * PX, NX * PX, 4)
        got[:, k:k + len(trio)] = px[PX // 2::PX, PX // 2::PX, :len(trio)].reshape(NX * NY, -1) - 4.0
    sc.world = world
    return got


@pytest.mark.parametrize("built", [False, True])
def test_cycles_draws_the_cores_numbers(scene, tmp_path, built):
    """The slider's live wake and a film's map, in a real render (32-bit): ``core.fields`` at 576 places."""
    if built:
        film(scene)
        scene.frame_set(int(8 * scene.render.fps / scene.render.fps_base))        # half way down to the stop
    names = ("foam", "bubbles", "slick", "arms", "kelvin")
    lay = VW.stored_layout(scene)
    rng = np.random.default_rng(5)
    n = NX * NY
    x = lay["mid"][0] - np.abs(rng.normal(0, 250.0, n)) * lay["sign"]
    y = lay["mid"][1] + rng.normal(0, 25.0, n)
    fps = scene.render.fps / scene.render.fps_base
    t = scene.frame_current / fps
    hull = W.Hull(length=2 * lay["hl"], hb=lay["hb"], foam_fade=4.0)
    if built:
        p = wake._passages(scene, scene.frame_end, fps)
        m = p.map
        meta = {"images": {i["fr_wake_map"]: i for i in bpy.data.images if i.get("fr_wake_map")}, "x0": m.x0, "y0": m.y0,
                "texel": m.texel, "angle": m.angle, "w": m.shape[1], "h": m.shape[0], "reach": m.reach, "beam": m.beam,
                "lead": m.lead}
        meta.update(variable=p.variable, until=p.last_motion + W.release.OLD[1] if np.isfinite(p.last_motion) else None)
        assert 1.0 < p.knots_at(t) < 7.0
    else:
        p, meta = W.passages(W.ahead([0.0], [8.0], 0.0, *lay["mid"]), hull), None
        t = 0.0

    def build(b, xs, ys):
        ins = {"X": xs, "Y": ys, "Time": 0.0, "Distance": 0.0, "Foam fade": 4.0, "Middle X": lay["mid"][0],
               "Middle Y": lay["mid"][1], "Sign": lay["sign"], "Half length": lay["hl"], "Half beam": lay["hb"],
               "Current ahead": 0.0, "Current to port": 0.0, "Still trail": 0.0}
        b2 = {}
        for k, v in ins.items():             # (numbers as sockets, as the group's inputs are)
            if isinstance(v, bpy.types.NodeSocket):
                b2[k] = v
            else:
                val = b.new("ShaderNodeValue")
                val.outputs[0].default_value = v
                b2[k] = val.outputs[0]
        f = wake.wake_nodes(b, b2, meta, plain=True)
        return [f[k] for k in names]
    got = _render(build, x, y, tmp_path, len(names))
    want = W.fields(p, np.float32(x), np.float32(y), t, hull)
    for i, k in enumerate(names):
        err = np.abs(got[:, i] - want[k])
        assert np.sort(err)[-6] < 3e-3 and np.abs(want[k]).max() > 0.02, (k, float(err.max()))


def test_what_the_project_keeps_is_small(scene):
    film(scene)
    assert len(json.dumps(wake.film(scene))) < 300
