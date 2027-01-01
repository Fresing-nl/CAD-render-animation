"""Task 0842b: the sea of the app draws the surf of ``core/shore.py``'s maps on the terrain's own coast (Blender as a module):
nothing without a coast, the nodes against the formulas in NumPy, one closed surface, the maps' life (background, opened
again, another sea, no coast any more)."""
from __future__ import annotations

import collections
import glob
import json
import os
import time

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import ops_import, sea_settings, shore, shore_maps, surroundings, world  # noqa: E402
from fresing_render.core import surf as U  # noqa: E402

SIZE = 128.0


def ground(X, Y, level):
    return np.clip((X + 6.0 * np.sin(Y / 25.0)) / 16.0, -5.0, 3.0) + level


def lay(scene, fn=ground):
    level = surroundings.waterline(scene)
    t = MT.make(scene, SIZE, SIZE, 1.0, centre=(0, 0))
    ny, nx = t.shape
    X, Y = np.meshgrid(t.origin[0] + np.arange(nx) * t.step, t.origin[1] + np.arange(ny) * t.step)
    t.base[:] = fn(X, Y, level)
    t.refresh_all()
    MT.update(scene)
    return t


@pytest.fixture(scope="module")
def cache(tmp_path_factory):
    folder = tmp_path_factory.mktemp("shore")
    keep = list(ops_import._ROOT_OVERRIDE)
    ops_import._ROOT_OVERRIDE[:] = [str(folder / "cache")]
    yield folder
    ops_import._ROOT_OVERRIDE[:] = keep


def new_sea():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    s = sc.fresing
    s.env_detail, s.background, s.sea_cutaway = "DETAILED", "SEA", False
    sea_settings.apply_type(sc, "NORTH_SEA")
    world.apply(sc, s)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (20.0, -45.0, surroundings.waterline(sc) + 3.0)
    cam.rotation_euler = (1.45, 0.0, 0.35)
    bpy.context.view_layer.update()
    return sc


@pytest.fixture(scope="module")
def made(cache):
    sc = new_sea()
    sc.fresing.water_edge = False                            # (its foam puts extra nodes in too, task 0864a)
    bare = {"mats": [m.name for m in shore.sea_of(sc).data.materials], "mods": [m.name for m in shore.sea_of(sc).modifiers],
            "extra": shore.sea_of(sc).data.materials[0].get("fr_extra"), "nodes": len(
                shore.sea_of(sc).data.materials[0].node_tree.nodes), "net": shore.net_of(sc),
            "images": [i.name for i in bpy.data.images if i.get("fr_shore_map")], "about": shore.about(sc)}
    sc.fresing.water_edge = True
    lay(sc)
    t0 = time.perf_counter()
    assert shore_maps.sync(sc)
    bare["seconds"] = time.perf_counter() - t0
    path = str(cache / "beach.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path, bare
    fresing_render.unregister()


@pytest.fixture
def scene(made):
    bpy.ops.wm.open_mainfile(filepath=made[0])
    sc = bpy.context.scene
    shore_maps.sync(sc)
    return sc


def drawn(sc, frame=37):
    """The sea's mesh at ``frame`` as arrays: points, faces and what the points carry."""
    sc.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    me = shore.sea_of(sc).evaluated_get(dg).to_mesh(preserve_all_data_layers=True, depsgraph=dg)
    n = len(me.vertices)

    def read(name, k=3):
        a = np.zeros(n * k, np.float32)
        at = me.attributes.get(name)
        if at is not None:
            at.data.foreach_get("vector" if k == 3 else "value", a)
        return a.reshape(-1, 3) if k == 3 else a
    return {"P": read("position"), "rest": read("fr_rest"), "here": read("fr_shore", 1) > 0.5, "bed": read("fr_bed", 1),
            "a": read("fr_sh_a"), "f": read("fr_sh_f"), "odd": read("fr_odd", 1) > 0.5,
            "faces": [tuple(p.vertices) for p in me.polygons], "t": sc.frame_current / (sc.render.fps / sc.render.fps_base)}


def test_no_coast_no_extra(made):
    bare = made[1]
    assert bare["net"] is None and not bare["images"] and bare["about"] == "" and bare["extra"] is None
    assert shore.MOD not in bare["mods"] and not any("shore" in m for m in bare["mats"])


def test_the_nodes_are_the_formulas(scene):
    d = drawn(scene)
    k = d["here"] & ~d["odd"]
    assert k.sum() > 5000
    at = shore.INFO[scene.name]["atlas"]
    want = U.drawn(U.Arrays(at), at, d["rest"][k, 0].astype(float), d["rest"][k, 1].astype(float), d["t"],
                   d["bed"][k].astype(float))
    assert np.abs(d["a"][k, 0] - want["fade"]).max() < 1e-4
    calm = want["on"] < 1e-6                              # (on the beach the edge wanders by a noise the reference has not)
    calm &= want["roller"] < 1e-6                         # (… and the roller is lumpy)
    assert calm.sum() > 1000
    assert np.abs(d["a"][k, 2] - want["deep"])[calm].max() < 5e-3
    assert np.abs(d["f"][k, 1] - want["trail"])[calm].max() < 5e-3
    assert want["roller"].max() > 0.5, "waves break here"


def test_one_closed_surface(scene):
    """No crack where fine meets coarse: every edge with one face lies on the net's rim, on dry ground, or point for point
    on the edges of a net twice as coarse – never more than one step."""
    d = drawn(scene)
    edges = collections.Counter()
    for f in d["faces"]:
        if d["here"][f[0]]:
            for i in range(len(f)):
                a, b = f[i], f[(i + 1) % len(f)]
                edges[(min(a, b), max(a, b))] += 1
    P, R = d["P"].astype(float), d["rest"].astype(float)
    at = shore.INFO[scene.name]
    x0, y0, x1, y1 = shore.rect(at)
    top = at["ground"]["top"]
    pt = {tuple(np.round(R[i, :2], 2)): i for i in np.nonzero(d["here"])[0]}
    single = [e for e, n in edges.items() if n == 1]
    have = {frozenset((tuple(np.round(R[a, :2], 2)), tuple(np.round(R[b, :2], 2)))) for a, b in single}
    open_, halves = 0, 0
    for a, b in single:
        qa, qb = R[a, :2], R[b, :2]
        if any(abs(v - w) < 0.01 for q in (qa, qb) for v, w in zip((*q, *q), (x0, y0, x1, y1))):
            continue
        if min(d["bed"][a], d["bed"][b]) > top - 0.5:
            continue
        mid = tuple(np.round((qa + qb) / 2, 2))
        if mid in pt:                                      # the coarse side: its middle is a point of the fine side, on it
            m = pt[mid]
            off = np.abs(P[m] - (P[a] + P[b]) / 2).max()
            assert d["odd"][m] and off < 2e-4, (mid, qa, qb, off, d["odd"][m], d["bed"][[a, b, m]], len(single))
            halves += 1
            continue
        for s, e in ((qa, qb), (qb, qa)):                  # the fine side: twice as long it is the coarse one
            if frozenset((tuple(np.round(s, 2)), tuple(np.round(2 * e - s, 2)))) in have:
                break
        else:
            open_ += 1
    assert halves > 100 and open_ == 0, (halves, open_)


def test_the_rim_is_the_open_sea(scene):
    """At the net's rim the water stands where the sea without a shore stands."""
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    d = drawn(scene)
    x0, y0, x1, _y1 = shore.rect(shore.INFO[scene.name])
    rim = np.nonzero(d["here"] & (d["a"][:, 0] == 0.0) & (np.abs(d["rest"][:, 1] - y0) < 0.01)
                     & (np.abs(d["rest"][:, 0]) < 40.0))[0]
    assert len(rim) > 10
    ob = shore.sea_of(scene)
    ob.modifiers[shore.MOD].show_viewport = False
    o = drawn(scene)
    assert not o["here"].any()
    tree = BVHTree.FromPolygons(o["P"].tolist(), o["faces"])
    off = []
    for i in rim:
        hit = tree.ray_cast(Vector((*d["P"][i, :2], 50.0)), Vector((0, 0, -1)))[0]
        off.append(hit.z - d["P"][i, 2])
    assert np.abs(off).max() < 0.12, "(the rings' faces are flat over 1–2 m of the short waves)"


def test_nothing_runs_while_playing(scene):
    ng = shore.sea_of(scene).modifiers[shore.MOD].node_group
    drivers = [d for g in bpy.data.node_groups if g.get("fr_shore_tree") and g.animation_data for d in g.animation_data.drivers]
    assert not [d for d in drivers if d.driver.type == "SCRIPTED" and not d.driver.is_simple_expression]
    a, b = drawn(scene, 10), drawn(scene, 20)
    assert ng is not None and np.abs(a["P"][:2000] - b["P"][:2000]).max() > 0.02


def test_opened_again_the_maps_are_taken_from_the_cache(made, monkeypatch):
    bpy.ops.wm.open_mainfile(filepath=made[0])
    sc = bpy.context.scene
    assert not shore.INFO
    monkeypatch.setattr(shore_maps.Q, "steps", lambda *a, **k: pytest.fail("worked out again"))
    mat = shore.sea_of(sc).data.materials[0]
    assert shore_maps.sync(sc) and shore.sea_of(sc).data.materials[0] == mat
    assert drawn(sc)["here"].sum() > 5000


def test_without_the_cache_they_are_made_again(made):
    for f in glob.glob(os.path.join(shore.cache_dir(), "*")):
        os.remove(f)
    bpy.ops.wm.open_mainfile(filepath=made[0])
    sc = bpy.context.scene
    assert shore_maps.sync(sc)
    assert drawn(sc)["f"][:, 1].max() > 0.2 and glob.glob(os.path.join(shore.cache_dir(), "*_waves.exr"))


def test_new_maps_make_no_new_datablock(scene):
    """Task 0810's rule: they come after the last undo step."""
    kinds = ("objects", "meshes", "materials", "node_groups", "images")
    before = {k: {x.session_uid for x in getattr(bpy.data, k)} for k in kinds}
    t = MT.current(scene)
    t.base[:, :60] -= 0.4
    t.refresh_all()
    MT.update(scene)
    assert not shore_maps._shown(scene, shore_maps._signature(scene)[0])
    old = shore.INFO[scene.name]["stamp"]
    assert shore_maps.sync(scene) and shore.INFO[scene.name]["stamp"] != old
    assert {k: {x.session_uid for x in getattr(bpy.data, k)} for k in kinds} == before


def test_the_job_runs_beside_the_app_and_can_be_stopped(scene):
    sig, t, sh, level, spec = shore_maps._signature(scene)
    folder = os.path.join(shore.cache_dir(), "own")
    job = shore_maps.Job(sig, t, sh, level, spec, folder)
    job.stop()
    job.start().thread.join(20)
    assert job.ended and job.result is None and not job.error and not os.path.isdir(folder)
    shore_maps._JOBS[scene.name] = job
    assert shore_maps.words(scene) == "", "not said before the waves are known to be other ones"
    job.working = True
    try:
        assert "worked out" in shore_maps.words(scene) and "old ones" in shore_maps.words(scene)
    finally:
        shore_maps._JOBS.clear()
    assert shore_maps.words(scene) == ""
    ground = t.h.copy()
    t.h[:] += 1.0
    assert np.array_equal(job.t.h, ground), "its own copy: the user goes on brushing"
    t.h[:] = ground


def test_another_sea_and_back_to_none(scene):
    s = scene.fresing
    ob = shore.sea_of(scene)
    s.sea.type = "ATLANTIC"
    assert shore.sea_of(scene).modifiers[shore.MOD].show_render, "the old waves stay until the new ones are there"
    assert shore_maps.sync(scene)
    assert drawn(scene)["here"].any()
    s.env_detail = "SIMPLE"
    world.apply(scene, s)
    ob = shore.sea_of(scene)
    assert ob.modifiers.get(shore.MOD) is None and "fr_extra" not in ob.data.materials[0]
    s.env_detail = "DETAILED"
    world.apply(scene, s)
    assert shore_maps.sync(scene)
    lay(scene, lambda X, Y, level: 0.0 * X + level + 5.0)            # all dry: no coast
    assert not shore_maps.sync(scene) and not shore.sea_of(scene).modifiers[shore.MOD].show_render


def test_the_water_with_extra_nodes_is_the_water_made_new(scene):
    """The surf's nodes put into the sea's water (and taken out again) give what a new tree has."""
    from fresing_render.blender import underwater
    ob = shore.sea_of(scene)
    mat = ob.data.materials[0]

    def links(nt, order):
        at = {n: i for i, n in enumerate(order)}
        return sorted((at[k.from_node.name], k.from_socket.identifier, at[k.to_node.name], k.to_socket.identifier)
                      for k in nt.links)

    def state(m):
        underwater.detach(m)                                         # (0841's look from inside: nodes of its own)
        order = list(m["fr_order"])
        nt = m.node_tree
        assert sorted(order) == sorted(n.name for n in nt.nodes)
        kinds = [(nt.nodes[n].bl_idname, getattr(nt.nodes[n], "operation", "")) for n in order]
        return kinds, links(nt, order)
    grown = state(mat)
    text = mat["fr_shore"]
    both = len(mat["fr_extra"])
    build = lambda nt: surroundings._make("water", mat, nt)  # noqa: E731
    assert surroundings._build_tree(mat, mat.node_tree, build), "replayed"
    del mat["fr_shore"]
    assert surroundings._build_tree(mat, mat.node_tree, build)
    assert 0 < len(mat["fr_extra"]) < both, "the foam at the edge stays (task 0864a)"
    edge = mat["fr_edge"]
    del mat["fr_edge"]
    assert surroundings._build_tree(mat, mat.node_tree, build) and "fr_extra" not in mat
    mat["fr_edge"] = edge
    assert surroundings._build_tree(mat, mat.node_tree, build)
    plain = state(mat)
    mat.node_tree.nodes.clear()
    assert not surroundings._build_tree(mat, mat.node_tree, build) and state(mat) == plain
    mat["fr_shore"] = text
    mat.node_tree.nodes.clear()
    surroundings._build_tree(mat, mat.node_tree, build)
    assert state(mat) == grown


def test_the_look_from_under_water_goes_with_the_shore(scene):
    """Task 0841 puts nodes of its own into the same water: they come and go beside the surf's, also over new maps."""
    from fresing_render.blender import underwater
    ob = shore.sea_of(scene)
    mat = ob.data.materials[0]
    cam, up = scene.camera, scene.camera.location.z

    def own():
        return sorted(n.name for n in mat.node_tree.nodes)
    underwater.detach(mat)
    plain = own()
    cam.location.x, cam.location.z = -40.0, surroundings.waterline(scene) - 1.5
    bpy.context.view_layer.update()
    assert underwater.sync(scene)
    node = mat.node_tree.nodes[underwater.NODE]
    assert node.inputs["Above"].is_linked and node.inputs["Normal"].is_linked and node.inputs["Foam"].is_linked
    t = MT.current(scene)
    t.base[:, 60:] += 0.3
    t.refresh_all()
    MT.update(scene)
    assert shore_maps.sync(scene) and underwater.sync(scene)
    assert mat.node_tree.nodes.get(underwater.NODE) is not None and drawn(scene)["here"].sum() > 5000
    cam.location.z = up
    bpy.context.view_layer.update()
    assert not underwater.sync(scene)
    underwater.detach(mat)
    assert own() == plain


def _foam_picture(roller, folder, deep=0.15):
    """The foam of ``Shade`` on a flat sheet whose waves' phase (``ahead``) jumps along its middle, as in a trough."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    n = 41
    x = np.linspace(-5.0, 5.0, n)
    P = np.array([(a, c, 0.0) for c in x for a in x])
    me = bpy.data.meshes.new("Sheet")
    me.from_pydata(P.tolist(), [], [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i)
                                    for j in range(n - 1) for i in range(n - 1)])
    one = np.ones(n * n)
    ahead = np.where(P[:, 0] < 0, P[:, 0] + 5.0, P[:, 0] - 5.0)
    values = {"fr_sh_a": (one, 0 * one, deep * one), "fr_sh_f": (roller * one, 0 * one, one),
              "fr_sh_p": (ahead, P[:, 1], one), "fr_sh_n": (0 * one, 0 * one, one)}
    for name, v in values.items():
        me.attributes.new(name, "FLOAT_VECTOR", "POINT").data.foreach_set("vector", np.stack(v, -1).astype(np.float32).ravel())
    me.attributes.new("fr_shore", "FLOAT", "POINT").data.foreach_set("value", one.astype(np.float32))
    mat = bpy.data.materials.new("Foam")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    b = surroundings._NB(nt)
    sh = shore.Shade(b, {"v": 1, "short": [], "n": 0}, [])
    co = b.new("ShaderNodeTexCoord").outputs["Object"]
    em, out = b.new("ShaderNodeEmission"), b.new("ShaderNodeOutputMaterial")
    b.put(em.inputs["Color"], sh.foam(co, 3.0))
    nt.links.new(em.outputs[0], out.inputs[0])
    me.materials.append(mat)
    sc.collection.objects.link(bpy.data.objects.new("Sheet", me))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type, cam.data.ortho_scale, cam.location = "ORTHO", 9.5, (0, 0, 5)
    sc.collection.objects.link(cam)
    sc.camera = cam
    r = sc.render
    r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage = "CYCLES", 160, 160, 100
    sc.cycles.samples, sc.cycles.use_denoising = 4, False
    sc.view_settings.view_transform = "Raw"
    r.image_settings.file_format, r.filepath = "PNG", str(folder / "foam.png")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(r.filepath)
    px = np.empty(160 * 160 * 4, np.float32)
    im.pixels.foreach_get(px)
    return px.reshape(-1, 4)[:, 0]


def test_no_foam_where_no_wave_rolls(tmp_path):
    """The seam between two waves drew thin white lines on the wet sand: the foam's grain without a roller."""
    assert _foam_picture(0.0, tmp_path).max() < 0.01
    assert _foam_picture(1.0, tmp_path).mean() > 0.5


def test_no_foam_under_dry_ground(tmp_path):
    """The line of foam at the water's edge lay under all dry sand: the floor of a slot dug below the sea's level was white."""
    assert _foam_picture(0.0, tmp_path, 0.004).mean() > 0.1
    assert _foam_picture(0.0, tmp_path, -0.4).max() < 0.01


def test_the_cache_folder_stays_small(tmp_path):
    for i in range(12):
        for end in (".npz", "_1_waves.exr", "_1_abcd_ground.exr"):
            p = tmp_path / f"{i:016x}{end}"
            p.write_bytes(b"x")
            os.utime(p, (1000 + i, 1000 + i))
    (tmp_path / "other.txt").write_text("not mine")
    assert shore_maps.tidy(str(tmp_path), f"{0:016x}", 4) == 24
    left = {f.name.split(".")[0].split("_")[0] for f in tmp_path.iterdir()}
    assert left == {f"{i:016x}" for i in (0, 9, 10, 11)} | {"other"}


def test_the_project_holds_choices_only(made):
    bpy.ops.wm.open_mainfile(filepath=made[0])
    sc = bpy.context.scene
    about = json.loads(shore.sea_of(sc).data.materials[0].get("fr_shore", "{}") or "{}")
    assert os.path.getsize(made[0]) < 4_000_000 and set(about) <= {"v", "rect", "short", "n"}
