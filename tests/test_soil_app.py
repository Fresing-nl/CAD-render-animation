"""Task 0861b: the live ground in the app (``blender/soil.py``, ``soil_draw.py``) on the invented trencher and excavator."""

import os
import subprocess
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import fresing_render  # noqa: E402
from fresing_render.blender import (animation, build, copy, joints, live_made, maker_terrain, ops_soil,  # noqa: E402
                                    place, reimport, remove, soil, soil_draw, soil_example)

MODEL = os.path.join(HERE, "data", "test_soil.step")
named = soil_example.named


@pytest.fixture(scope="module", autouse=True)
def registered():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def load(folder, model=MODEL):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=model, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return sc


@pytest.fixture
def sc(tmp_path):
    return load(tmp_path)


def film(sc, seconds=2.0, fps="25"):
    a = soil_example.add_animation(sc, seconds)
    a.fps = fps
    animation.bake(sc, a)
    soil.prepare(sc)
    return a


def ready(sc, seconds=2.0):
    soil_example.add_joints(sc)
    soil_example.add_parts(sc)
    film(sc, seconds)
    return soil.run_of(sc)


def state(sc) -> dict:
    return {q: np.stack(t[:2]).copy() for q, t in soil.run_of(sc).sim.f.tiles.items()}


def same(a, b) -> bool:
    return a.keys() == b.keys() and all(np.array_equal(a[q], b[q]) for q in a)


def at(sc, frame) -> dict:
    sc.frame_set(frame)
    return state(sc)


def pixels(im):
    p = np.empty(len(im.pixels), np.float32)
    im.pixels.foreach_get(p)
    return p


def looks_right(sc) -> None:
    """Every tile stands in its picture, the ground under it has a hole exactly there, and all of it is evaluated."""
    r = soil.run_of(sc)
    dg = bpy.context.evaluated_depsgraph_get()
    for q, t in r.sim.f.tiles.items():
        i = r.pool.of[q]
        assert r.drawn[q] is t
        want = soil_draw.numbers(r.sim.f, q, r.slope(q) if r.look is not None else None, r.marked)
        assert np.array_equal(pixels(r.pool.pics[i]), want.ravel())
        me = r.pool.obs[i].evaluated_get(dg).data
        z = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", z)
        assert abs(z.reshape(-1, 3)[:41 * 41, 2].max() - want[:soil_draw.N, :, 0].max()) < 1e-6
    empty = [ob for i, ob in enumerate(r.pool.obs) if i not in r.pool.of.values()]
    assert all(len(ob.evaluated_get(dg).data.polygons) == 0 for ob in empty)
    if r.bed is not None:
        fine = r.bed.rect[5]                                             # (on the detailed ocean floor a tile's place is fine x fine faces)
        assert len(r.bed.ob.data.polygons) - len(r.bed.ob.evaluated_get(dg).data.polygons) == len(r.pool.of) * fine * fine


def drawn(sc) -> dict:
    r = soil.run_of(sc)
    return {q: pixels(r.pool.pics[i]).tobytes() for q, i in r.pool.of.items()}


def joint(sc, name, value):
    joints.set_value(sc.fresing.joints[name], value)
    bpy.context.view_layer.update()


def live(sc, budget=0.02):
    with live_made.updating():
        return soil.sync(sc, budget)


# ---- the ground makes itself ------------------------------------------------------------------------------------------

def test_a_tick_makes_the_ground_under_the_machine(sc):
    assert soil.run_of(sc, new=False) is None and soil_draw.home(sc, new=False) is None         # nothing before the first tick
    ops_soil.tick(sc, [named(sc, "SHARE")])
    # the share alone: the ground lies where the machine stands (its skids and tracks), not at its lowest point
    assert abs(sc.fresing.soil.level) < 1e-4
    ops_soil.tick(sc, [named(sc, "SKID L"), named(sc, "SKID R")], press=True)
    assert abs(sc.fresing.soil.level - soil.SINK) < 1e-4                      # what presses leaves a mark
    soil.refresh(sc)
    r = soil.run_of(sc)
    assert r.kind == "BED" and not r.said and [s.name for s in r.shapes] == ["SHARE", "SKID L", "SKID R"]
    looks_right(sc)


def test_dragging_digs_and_no_soil_is_lost(sc):
    soil_example.add_joints(sc)
    soil_example.add_parts(sc)
    soil.refresh(sc)
    for k in range(10):
        joint(sc, "Share", -0.1 * k)
        live(sc)
        looks_right(sc)
    for k in range(16):
        joint(sc, "Trencher", 0.15 * k)
        live(sc)
    soil.refresh(sc)
    looks_right(sc)
    r = soil.run_of(sc)
    deep = min(float((t[0] - r.sim.f.undug(*q)[0]).min()) for q, t in r.sim.f.tiles.items())
    assert deep < -0.5 and abs(r.sim.amount()) < 1e-6
    h = soil.height_at(sc, [0.6, 9.0], [0.0, 9.0])
    assert h[0] < -0.1 and h[1] == pytest.approx(0.02, abs=1e-6)              # in the trench; far off the ground as it was


def test_another_part_ticked_while_digging_keeps_what_was_dug(sc):
    soil_example.add_joints(sc)
    ops_soil.tick(sc, [named(sc, "SHARE")])
    soil.refresh(sc)
    joint(sc, "Share", -0.9)
    live(sc)
    was = state(sc)
    ops_soil.tick(sc, [named(sc, "BUCKET")])
    soil.run_of(sc).stale = True
    live(sc)
    assert set(was) <= set(state(sc)) and len(soil.run_of(sc).shapes) == 2
    looks_right(sc)


# ---- the film ----------------------------------------------------------------------------------------------------------

def test_a_jump_shows_what_playing_shows(sc):
    r = ready(sc)
    assert r.pictures() == 51 and r.done == 51
    b = at(sc, 40)
    looks_right(sc)
    at(sc, 5)
    looks_right(sc)
    for f in range(6, 41):
        sc.frame_set(f)
    assert same(state(sc), b)
    looks_right(sc)
    at(sc, 51)
    looks_right(sc)


def test_a_changed_movement_starts_from_its_first_changed_picture(sc):
    r = ready(sc)
    a = sc.fresing.animations[0]
    before = {f: at(sc, f) for f in (10, 40)}
    last = max(a.blocks, key=lambda b: b.start)                               # the bucket opens at the end
    last.to_angle += 0.2
    k = round(last.start * 25)
    animation.bake(sc, a)
    r.stale = r.check_path = True
    r.setup(sc)
    r.sync_path(sc)
    assert k - 1 <= r.done <= k + 2, (r.done, k)
    soil.prepare(sc)
    assert all(same(at(sc, f), before[f]) for f in (10, 40))


def test_the_path_from_the_keys_is_the_path_read(sc, monkeypatch):
    r = ready(sc)
    tops = [sh.top for sh in r.shapes]
    n = r.pictures()
    keys = soil._from_keys(sc, tops, 1, n)
    from fresing_render.blender import flex
    read = flex.read_places(sc, tops, 1, n)
    assert keys is not None and max(np.abs(keys[k] - read[k]).max() for k in read) < 1e-5
    a = at(sc, 40)
    monkeypatch.setattr(soil, "_from_keys", lambda *_a: None)                 # (something else moves the machine)
    r.key = None
    soil.prepare(sc)
    b = at(sc, 40)
    assert a.keys() == b.keys() and max(float(np.abs(a[q][0] - b[q][0]).max()) for q in a) < 0.01


def test_nothing_of_the_ground_is_saved_and_another_program_makes_the_same(sc, tmp_path):
    ready(sc)
    want = at(sc, 40)
    path = str(tmp_path / "ground.blend")
    before = bpy.ops.wm.save_as_mainfile(filepath=path)
    assert before == {"FINISHED"} and os.path.getsize(path) < 1.0e6
    looks_right(sc)                                                           # (the open project goes on showing it)
    code = f"""
import sys; sys.path.insert(0, {os.path.dirname(HERE)!r})
import bpy
import addon_utils, numpy as np, zlib
import fresing_render
addon_utils.enable("cycles", default_set=True)
fresing_render.register()
bpy.ops.wm.open_mainfile(filepath={path!r})
from fresing_render.blender import soil, soil_draw
pics = [i for i in bpy.data.images if i.get(soil_draw.TAG)]
assert pics and not any(len(i.packed_files) or i.is_dirty for i in pics)
sc = bpy.context.scene
soil.prepare(sc)
sc.frame_set(40)
t = soil.run_of(sc).sim.f.tiles
print("CRC", sorted((q, zlib.crc32(np.stack(v[:2]).tobytes())) for q, v in t.items()))
"""
    got = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
    line = next((ln for ln in got.stdout.splitlines() if ln.startswith("CRC")), got.stdout[-2000:] + got.stderr[-2000:])
    import zlib
    assert line == "CRC " + str(sorted((q, zlib.crc32(v.tobytes())) for q, v in want.items()))


def test_stop_puts_the_smooth_ground_back(sc):
    ready(sc)
    at(sc, 40)
    animation.clear_keys(sc)
    soil.refresh(sc)
    r = soil.run_of(sc)
    assert r.film is None and len(r.sim.f.tiles) < 60
    assert min(float((t[0] - r.sim.f.undug(*q)[0]).min()) for q, t in r.sim.f.tiles.items()) > -0.05
    looks_right(sc)


# ---- parts that are hidden, renamed, scaled, gone, copied, updated -----------------------------------------------------

def test_hidden_and_renamed_parts(sc):
    ready(sc)
    a = at(sc, 40)
    named(sc, "SHARE").hide_render = True
    soil.run_of(sc).stale = True
    soil.prepare(sc)
    assert "SHARE" not in [s.name for s in soil.run_of(sc).shapes]
    b = at(sc, 40)
    assert not same(a, b)
    ob = named(sc, "SHARE")
    ob.hide_render = False
    ob.name = "Another name"
    soil.prepare(sc)
    assert same(at(sc, 40), a)


def test_a_part_that_fades_out_digs_until_it_is_gone(sc):
    ready(sc)
    ob = named(sc, "SHARE")
    ob.hide_render = False
    ob.keyframe_insert("hide_render", frame=1)
    ob.hide_render = True
    ob.keyframe_insert("hide_render", frame=20)
    soil.prepare(sc)
    k = [s.name for s in soil.run_of(sc).shapes].index("SHARE")
    path = soil.run_of(sc).film.path
    assert path[18][k] is not None and path[19][k] is None and path[50][k] is None


def test_a_scaled_and_a_mirrored_machine_dig(sc):
    root = build.model_roots(sc)[0]
    root.matrix_world = Matrix.Diagonal((-1.5, 1.5, 1.5, 1.0))
    bpy.context.view_layer.update()
    r = ready(sc)
    assert not r.said
    share = next(s for s in r.shapes if s.name == "SHARE")
    assert np.prod(share.size) == pytest.approx(-1.5 ** 3, rel=1e-4)
    at(sc, 51)
    looks_right(sc)
    v = r.sim.f.volume()
    assert abs(r.sim.amount()) < 1e-6, v
    x = [q[0] * 40 * r.sim.f.cell for q, t in r.sim.f.tiles.items() if (t[0] - r.sim.f.undug(*q)[0]).min() < -0.6]
    assert min(x) < -4.0                                                      # it went the other way (mirrored), 1.5 x as far


def test_a_removed_part_and_a_copy(sc):
    soil_example.add_joints(sc)
    soil_example.add_parts(sc)
    n = len(sc.fresing.soil.parts)
    got = copy.paste(sc, [named(sc, "TRENCHER.ASM")])
    assert got is not None and len(sc.fresing.soil.parts) == n + 3            # its share and skids dig too
    new = [it.part for it in list(sc.fresing.soil.parts)[n:]]
    assert len({ob.name for ob in new} - {it.part.name for it in list(sc.fresing.soil.parts)[:n]}) == 3
    remove.remove(sc, [named(sc, "EXCAVATOR.ASM")])
    left = [soil.shown_name(it.part) for it in sc.fresing.soil.parts]
    assert "BUCKET" not in left and not any(n.startswith("TRACK") for n in left) and "SHARE" in left
    soil.refresh(sc)
    looks_right(sc)


def test_a_model_update_keeps_what_moves_the_ground(sc):
    ready(sc)
    a = at(sc, 40)
    names = [soil.shown_name(it.part) for it in sc.fresing.soil.parts]
    root = build.model_roots(sc)[0]
    reimport.update_model(bpy.context, root, root["fr_cache"])
    assert [soil.shown_name(it.part) for it in sc.fresing.soil.parts] == names
    animation.bake(sc, sc.fresing.animations[0])
    soil.prepare(sc)
    b = at(sc, 40)                                                            # (its places come back to a rounding error)
    assert a.keys() == b.keys() and max(float(np.abs(a[q][0] - b[q][0]).max()) for q in a) < 0.01


def test_two_scenes_each_have_their_own_ground(sc):
    ready(sc)
    a = at(sc, 40)
    other = bpy.data.scenes.new("Other")
    assert soil_draw.home(other, new=False) is None and not soil.wanted(other)
    soil.refresh(other)
    assert same(state(sc), a) and len(soil_draw.collections()) == 1


def test_the_last_part_off_takes_the_ground_away(sc):
    soil_example.add_parts(sc)
    soil.refresh(sc)
    assert any(not ob.hide_render for ob in soil_draw.home(sc, new=False).objects)
    ops_soil.tick(sc, [it.part for it in sc.fresing.soil.parts], on=False)
    soil.refresh(sc)
    c = soil_draw.home(sc, new=False)
    dg = bpy.context.evaluated_depsgraph_get()
    assert c is None or all(ob.hide_render or ob.type != "MESH" or not len(ob.evaluated_get(dg).data.polygons)
                            for ob in c.objects)


def test_takes_away_and_hard_ground(sc):
    soil_example.add_joints(sc)
    soil_example.add_parts(sc)
    s = sc.fresing.soil
    s.hard_on, s.hard = True, 0.3
    for it in s.parts:
        it.takes_on = it.name == "SHARE"
    film(sc)
    r = soil.run_of(sc)
    at(sc, 51)
    low = min(float(t[0].min()) for t in r.sim.f.tiles.values()) + r.sim.f.z0
    assert low == pytest.approx(s.level - 0.3, abs=2e-3) and r.sim.taken > 0.05 and abs(r.sim.amount()) < 1e-6


def test_words_when_nothing_is_dug(sc):
    soil_example.add_joints(sc)
    ops_soil.tick(sc, [named(sc, "SHARE")])
    soil.refresh(sc)
    assert "SHARE" in soil.run_of(sc).far() and "above the ground" in soil.run_of(sc).far()
    joint(sc, "Share", -0.9)
    soil.refresh(sc)
    assert soil.run_of(sc).far() == ""


# ---- on the terrain, on the seabed, on a floor ---------------------------------------------------------------------------

def test_reading_the_terrain_leaves_its_normals_alone(sc):
    """Black patches on the grass, other ones in every render (task 0879b): asking for a mesh's ``custom_normal`` numbers makes Blender 5.2.3 keep
    normals that lie in memory it has given back. Nothing but the soil's look reads them from a terrain."""
    t = maker_terrain.set_up_test(sc)
    look = soil_draw.Look(sc, t, 0.1)
    kept = {tid: ob for tid, ob in maker_terrain._tile_map(maker_terrain.collection(sc)).items() if maker_terrain._full(ob)}
    g = bpy.data.node_groups.new("through", "GeometryNodeTree")
    for way in ("INPUT", "OUTPUT"):
        g.interface.new_socket("Geometry", in_out=way, socket_type="NodeSocketGeometry")
    g.links.new(g.nodes.new("NodeGroupInput").outputs[0], g.nodes.new("NodeGroupOutput").inputs[0])
    for ob in kept.values():
        ob.modifiers.clear()
        ob.modifiers.new("through", "NODES").node_group = g

    def normals(me):
        v = np.empty(3 * len(me.vertices), np.float32)
        me.vertex_normals.foreach_get("vector", v)
        return v

    def drawn():
        deps = bpy.context.evaluated_depsgraph_get()
        return {tid: normals(ob.evaluated_get(deps).data) for tid, ob in kept.items()}

    want, junk = drawn(), []
    assert len(want) > 3
    for tid in kept:
        got = look.tile(tid)["custom_normal"]
        assert np.allclose(got.ravel(), want[tid], atol=1e-6)
    for _again in range(4):
        for ob in kept.values():
            ob.update_tag()
        now = drawn()
        junk = [np.full(65 * 65 * 3, 7.0, np.float32) for _ in range(60)]
        for tid, ob in kept.items():
            assert np.array_equal(now[tid], want[tid]) and np.array_equal(normals(ob.data), want[tid]), tid
    assert junk


def test_on_the_terrain(sc):
    soil_example.add_joints(sc)
    t = maker_terrain.set_up_test(sc)
    soil_example.add_parts(sc)
    film(sc)
    r = soil.run_of(sc)
    assert r.kind == "TERRAIN"
    at(sc, 51)
    looks_right(sc)
    dg = bpy.context.evaluated_depsgraph_get()
    # the terrain's own mesh is as it was; what is drawn of it has a hole where the live tiles lie
    cut = [ob for ob in maker_terrain.tiles(sc) if ob.modifiers.get(soil_draw.HOLE) is not None]
    drawn = [len(ob.evaluated_get(dg).data.polygons) for ob in cut]
    for ob in cut:
        ob.modifiers[soil_draw.HOLE].show_viewport = False
    dg = bpy.context.evaluated_depsgraph_get()
    whole = [len(ob.evaluated_get(dg).data.polygons) for ob in cut]
    assert cut and all(a <= b for a, b in zip(drawn, whole)) and sum(whole) - sum(drawn) >= len(r.sim.f.tiles)
    # an undug point stands exactly on the terrain
    q = next(q for q, v in r.sim.f.tiles.items())
    pic = pixels(r.pool.pics[r.pool.of[q]]).reshape(soil_draw.ROWS, 41, 4)[:41]
    j, i = np.nonzero(pic[..., 3] == 1.0)
    c = r.sim.f.cell
    x, y = (q[0] * 40 + i) * c, (q[1] * 40 + j) * c
    assert np.abs(pic[j, i, 0] + r.sim.f.z0 - t.height(x, y)).max() < 6e-4


def test_a_terrain_changed_afterwards(sc):
    soil_example.add_joints(sc)
    t = maker_terrain.set_up_test(sc)
    soil_example.add_parts(sc)
    film(sc)
    a = at(sc, 40)
    r = soil.run_of(sc)
    sim = r.sim
    t.paint_dab(2, 2.0, 0.0, 3.0, amount=1.0)                                 # painted only: what was dug stays
    maker_terrain.update(sc)
    soil.refresh(sc)
    assert soil.run_of(sc).sim is sim and same(state(sc), a)
    t.dab("raise", 2.0, 0.0, 6.0, 0.4)                                        # raised under the trench: worked out again
    maker_terrain.update(sc)
    soil.prepare(sc)
    b = at(sc, 40)
    assert soil.run_of(sc).sim is not sim and not same(a, b)
    looks_right(sc)


@pytest.mark.parametrize("detailed", [False, True])
def test_on_the_seabed(sc, detailed):
    from fresing_render.blender import surroundings, world
    s = sc.fresing
    s.background, s.sea_depth, s.sea_cutaway, s.sea_floor = "SEA", 6.0, True, detailed
    world.apply(sc, s)
    root = build.model_roots(sc)[0]
    place.move(sc, [root], Matrix.Translation((0.0, 0.0, surroundings.seabed_z(sc))))
    bpy.context.view_layer.update()
    soil_example.add_joints(sc)
    soil_example.add_parts(sc)
    film(sc)
    world.apply(sc, s)
    soil.run_of(sc).stale = True
    soil.refresh(sc)
    r = soil.run_of(sc)
    assert r.kind == "SEABED" and r.level == pytest.approx(surroundings.seabed_z(sc), abs=1e-4)
    at(sc, 51)
    assert len(r.sim.f.tiles) > 10
    looks_right(sc)
    # the seabed has made room: nothing of it lies over the trench
    bed = next(ob for ob in surroundings.seabed_objects() if ob.name.startswith("FR Sea: seabed"))
    assert bed.modifiers.get(soil_draw.CUT) is not None
    dg = bpy.context.evaluated_depsgraph_get()
    x0, y0, x1, y1 = soil_draw.bed_rect(sc)
    M = bed.matrix_world.inverted()

    def under(x, y):
        return bed.evaluated_get(dg).ray_cast(M @ Vector((x, y, 5.0)), M.to_3x3() @ Vector((0, 0, -1)))[0]
    assert not any(under(x, y) for x in np.linspace(x0 + 1, x1 - 1, 9) for y in np.linspace(y0 + 1, y1 - 1, 9))
    assert under(x0 - 3, y0 - 3) and under(x1 + 3, y1 + 3)                      # (and nowhere else)
    # not dug, it looks as the seabed does (task 0861c)
    m = r.pool.mesh.materials[0]
    up = [tuple(round(v, 3) for v in n.vector) for n in r.bed.ob.data.corner_normals]
    assert set(up) == {(0.0, 0.0, 1.0)}                                         # (its foot shades like the seabed: no line round the bed)
    assert "in the seabed" in m.name and any(n.bl_idname == "ShaderNodeTexCoord" and n.object == bed for n in m.node_tree.nodes)
    if detailed:                                                              # and no stone or plant stands on the bed
        from fresing_render.blender import ocean_floor
        ways = next(ob for ob in ocean_floor._objects() if ob.name == ocean_floor.WAYS)
        P = np.array([v.co[:2] for v in ways.data.vertices]) + np.array(ways["fr_floor_centre"], float)[:2]
        for corner in ((x0 - 0.5, y0 - 0.5), (x1 + 0.5, y1 + 0.5)):
            assert np.abs(P - corner).max(1).min() < 0.01


def test_a_floor_makes_room(sc):
    from fresing_render.blender import world
    soil_example.add_joints(sc)
    world.apply(sc, sc.fresing)
    soil_example.add_parts(sc)
    film(sc)
    dg = bpy.context.evaluated_depsgraph_get()
    r = soil.run_of(sc)
    cut = [ob for ob in soil_draw._floors(sc) if ob.modifiers.get(soil_draw.CUT) is not None]
    if soil_draw._floors(sc):
        assert cut
    for ob in cut:                                                            # nothing of it lies inside the bed
        me = ob.evaluated_get(dg).data
        a, b, c, d = r.bed.rect[:4]
        k = r.bed.size
        mid = [ob.matrix_world @ p.center for p in me.polygons]
        assert me.polygons and not any(a * k + .1 < m.x < b * k - .1 and c * k + .1 < m.y < d * k - .1 for m in mid)
    sc.fresing.background = "SKY"                                             # another ground made after it (as a render does)
    world.apply(sc, sc.fresing)
    dg = bpy.context.evaluated_depsgraph_get()
    new = [ob for ob in soil_draw._floors(sc) if ob.modifiers.get(soil_draw.CUT) is not None]
    assert new
    x, y = (a + b) / 2 * k, (c + d) / 2 * k
    for ob in (o for o in new if not o.hide_viewport):                       # nothing of it lies over the bed's middle
        def under(px, py):
            got = ob.evaluated_get(dg).ray_cast(ob.matrix_world.inverted() @ Vector((px, py, 50.0)), Vector((0.0, 0.0, -1.0)))
            return got[0] and (ob.matrix_world @ got[1]).z > r.level - 1.0
        assert not any(under(a * k + u, c * k + v) for u in (0.1, 3.0, (b - a) * k - 0.1) for v in (0.1, 3.0, (d - c) * k - 0.1))
        if ob.name.endswith("floor"):                                         # and all of it is there round the bed
            assert all(under(a * k + u, c * k + v) for u in (-0.1, (b - a) * k + 0.1) for v in (-0.1, 3.0, (d - c) * k + 0.1))
    sc.fresing.soil.show = False
    soil.refresh(sc)
    assert not any(ob.modifiers.get(soil_draw.CUT) for ob in soil_draw._floors(sc))


def test_the_ground_is_no_part_of_the_clash_check(sc):
    ready(sc)
    from fresing_render.blender import clash
    parts = {ob.name for ob in build.iter_parts(sc)}
    assert not any(ob.name in parts for ob in soil_draw.home(sc, new=False).objects)
    assert clash is not None


def test_a_track_is_one_solid_thing(tmp_path):
    from fresing_render.blender import tracks
    sc = load(tmp_path, os.path.join(HERE, "data", "test_tracks.step"))
    tracks.set_up_test_model(sc)
    bpy.context.view_layer.update()
    links = [ob for ob in sc.objects if ob.get(tracks.TAG) and ob.get(tracks.ROLE) in ("link", "rider")]
    key = links[0][tracks.TAG]
    ops_soil.tick(sc, links[:2], press=True)
    r = soil.run_of(sc)
    r.setup(sc)
    mine = [ob for ob in links if ob[tracks.TAG] == key]
    assert not r.said and len(r.shapes) == 1 and len(r.shapes[0].obs) == len(mine) > 10      # one link: the whole track, once
    v = np.concatenate([np.array([ob.matrix_world @ Vector(c) for c in ob.bound_box]) for ob in mine])
    M = np.array(r.shapes[0].top.matrix_world)
    w = (r.shapes[0].verts / r.shapes[0].size) @ M[:3, :3].T + M[:3, 3]
    assert np.abs(np.ptp(w, axis=0) - np.ptp(v, axis=0)).max() < 0.1


def test_what_a_click_means(sc):
    """A click selects the whole sub-assembly with the clicked part active: that part is meant."""
    sub = named(sc, "TRENCHER.ASM")
    for ob in [sub, *sub.children_recursive]:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = named(sc, "SHARE")
    assert [soil.shown_name(o) for o in ops_soil.picked(bpy.context)] == ["SHARE"]
    named(sc, "BUCKET").select_set(True)
    assert sorted(soil.shown_name(o) for o in ops_soil.picked(bpy.context)) == ["BUCKET", "TRENCHER.ASM"]
    assert Vector is not None


def test_the_example_knows_the_models_pins():
    import make_test_soil
    assert {k: tuple(1000.0 * v for v in p) for k, p in soil_example.PINS.items()} == make_test_soil.PINS


def test_a_machine_that_drives_along_a_path_digs(sc):
    """Its place is keyed on the machine itself, not on a joint: the movement is read from the frames."""
    from fresing_render.blender import drive
    joints.create(sc, "SLIDE", [named(sc, "SHARE")], Vector((0, 0, 0)), Vector((0, 0, 1)), name="Share")
    joint(sc, "Share", -0.9)
    ops_soil.tick(sc, [named(sc, "SHARE")])
    ops_soil.tick(sc, [named(sc, "SKID L"), named(sc, "SKID R")], press=True)
    item = drive.add(sc, build.model_roots(sc)[0], [(0.0, 0.0), (4.0, 0.0)])
    a, _b = drive.add_step(sc, item)
    animation.bake(sc, a)
    soil.prepare(sc)
    r = soil.run_of(sc)
    assert soil._from_keys(sc, [sh.top for sh in r.shapes], 1, 3) is None
    sc.frame_set(sc.frame_end)
    got = soil_example.result(sc)
    way = r.film.path[-1][0][0, 3] - r.film.path[0][0][0, 3]
    assert way > 3.5 and got["deep"] > 0.6 and got["lost"] < 1e-5


# ---- what the independent tester found ---------------------------------------------------------------------------------

def _heights(sc):
    r = soil.run_of(sc)
    return {q: t[0].copy() for q, t in r.sim.f.tiles.items()}


def _alike(a, b):
    return max((float(np.abs(a.get(q, 0.0) - b.get(q, 0.0)).max()) for q in set(a) | set(b)), default=0.0)


def _undone(sc, mark, **values):
    """As Ctrl+Z leaves the scene: the joints and the scene's own number are the older ones."""
    for name, v in values.items():
        joints.set_value(sc.fresing.joints[name], v)
    bpy.context.view_layer.update()
    if mark is None:
        sc.pop(soil.STAMP, None)
    else:
        sc[soil.STAMP] = mark
    soil._after_undo(sc)
    soil.refresh(sc)


def _slide(sc):
    joints.create(sc, "SLIDE", [named(sc, "SHARE")], Vector((0, 0, 0)), Vector((0, 0, 1)), name="Share")
    joints.create(sc, "SLIDE", [named(sc, "TRENCHER.ASM")], Vector((0, 0, 0)), Vector((1, 0, 0)), name="Trencher")
    ops_soil.tick(sc, [named(sc, "SHARE")])
    soil.refresh(sc)


def test_undo_gives_the_ground_of_that_moment(sc):
    """The same places twice, over different ground: every step back and forth gives exactly what was there."""
    _slide(sc)
    seen = [(sc.get(soil.STAMP), {"Share": 0.0, "Trencher": 0.0}, _heights(sc))]
    at = dict(seen[0][1])
    for name, v in (("Share", -0.9), ("Trencher", 0.8), ("Trencher", 1.6), ("Trencher", 0.8), ("Trencher", 0.0), ("Share", 0.0)):
        at[name] = v
        before = sc.get(soil.STAMP)                             # (an undo step holds the number from before the move)
        joint(sc, name, v)
        soil.refresh(sc)
        seen.append((before, dict(at), _heights(sc)))
    for mark, values, h in [*reversed(seen[1:-1]), *seen[2:]]:
        _undone(sc, mark, **values)
        assert _alike(_heights(sc), h) == 0.0, values


def test_a_moment_that_was_not_at_rest_is_worked_out_again(sc):
    _slide(sc)
    joint(sc, "Share", -0.9)
    soil.refresh(sc)
    mark = sc[soil.STAMP]
    joint(sc, "Trencher", 0.8)
    soil.run_of(sc).live(sc, 0.0)                               # two quick moves: the first never came to rest
    joint(sc, "Trencher", 1.6)
    soil.refresh(sc)
    _undone(sc, mark, Trencher=0.8)
    f = soil.run_of(sc).sim.f
    assert float(f.at(np.array([0.6]), np.array([0.0]))[0]) < -0.3 and float(f.at(np.array([1.6]), np.array([0.0]))[0]) > -0.05


def test_smooth_again_and_ctrl_z(sc):
    _slide(sc)
    joint(sc, "Share", -0.9)
    joint(sc, "Trencher", 1.5)
    soil.refresh(sc)
    was, mark = _heights(sc), sc[soil.STAMP]
    bpy.ops.fresing.soil_smooth()
    soil.refresh(sc)
    smooth, mark2 = _heights(sc), sc[soil.STAMP]
    assert _alike(smooth, was) > 0.3
    _undone(sc, mark)
    assert _alike(_heights(sc), was) == 0.0
    _undone(sc, mark2)
    assert _alike(_heights(sc), smooth) == 0.0


def test_what_is_dug_by_hand_stays_when_a_choice_changes(sc):
    _slide(sc)
    s = sc.fresing.soil
    joint(sc, "Share", -0.9)
    joint(sc, "Trencher", 1.5)
    soil.refresh(sc)
    was, mark, level = _heights(sc), sc[soil.STAMP], s.level
    behind = soil.run_of(sc).sim.f.at(np.arange(-0.5, 1.1, 0.1), np.zeros(16))
    s.show = False
    soil.refresh(sc)
    s.show = True
    soil.refresh(sc)
    assert _alike(_heights(sc), was) == 0.0
    s.level = level + 0.01
    soil.refresh(sc)
    x = np.arange(-0.5, 1.1, 0.1)                               # (it moved along with the bed; the share cuts 1 cm deeper)
    assert np.abs(soil.run_of(sc).sim.f.at(x, np.zeros(len(x))) - behind).max() < 0.05 and behind.min() < -0.15
    s.kind = "CLAY"
    soil.refresh(sc)
    s.kind = "DRY"
    soil.refresh(sc)
    f = soil.run_of(sc).sim.f
    assert float(f.at(np.array([0.4]), np.array([0.0]))[0]) < -0.15
    s.level = level
    _undone(sc, mark)
    assert _alike(_heights(sc), was) == 0.0


def test_another_soil_undone_at_once(sc):
    _slide(sc)
    joint(sc, "Share", -0.9)
    joint(sc, "Trencher", 1.5)
    soil.refresh(sc)
    mark = sc[soil.STAMP]
    s, f = sc.fresing.soil, lambda: float(soil.run_of(sc).sim.f.at(np.array([0.4]), np.array([0.0]))[0])
    soil.run_of(sc).history[-1].after = None                    # (nothing at rest is known of the clay)
    s.kind = "CLAY"
    soil.changed(sc)
    _undone(sc, mark)
    assert f() < -0.15


def test_a_save_that_failed_leaves_the_ground_drawn(sc, tmp_path):
    ready(sc)
    want = drawn(sc)
    with pytest.raises(RuntimeError):
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "no such folder" / "x.blend"))
    assert drawn(sc) == want


def test_all_parts_hidden_leaves_the_floor_whole_and_comes_to_rest(sc):
    from fresing_render.blender import logic, world
    sc.fresing.background = "SKY"
    world.apply(sc, sc.fresing)
    ready(sc)
    floor = bpy.data.objects["FR Open ground: floor"]
    assert floor.modifiers.get(soil_draw.CUT) is not None
    obs = [it.part for it in sc.fresing.soil.parts]
    for ob in obs:
        logic.set_visible_flags(ob, True)
    soil.run_of(sc).stale = True
    soil.refresh(sc)
    r = soil.run_of(sc)
    assert floor.modifiers.get(soil_draw.CUT) is None and r.said and not r.stale
    writes = []
    old = soil._show
    try:
        soil._show = lambda ob, on: writes.append(ob) if (ob.hide_viewport == on or ob.hide_render == on) else None
        r.stale = True
        soil.refresh(sc)
    finally:
        soil._show = old
    assert not writes                                          # nothing is told to Blender again


def test_saving_before_the_first_picture(sc, tmp_path):
    ready(sc)
    sc.frame_set(40)
    sc.fresing.soil.kind = "CLAY"
    r = soil.run_of(sc)
    r.stale = True
    soil.sync(sc, 0.0)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "x.blend"))
    assert not r.fault
    soil.refresh(sc)
    assert not r.said and not r.fault


def test_a_full_copy_of_the_scene_has_pictures_of_its_own(sc):
    ready(sc)
    want = drawn(sc)
    with bpy.context.temp_override(scene=sc):
        bpy.ops.scene.new(type="FULL_COPY")
    two = next(x for x in bpy.data.scenes if x != sc)
    for x in (two, sc):
        soil.changed(x)
        soil.refresh(x)
    a, b = soil.run_of(sc), soil.run_of(two)
    assert a is not b and not {p.name for p in a.pool.pics} & {p.name for p in b.pool.pics}
    assert a.bed.im != b.bed.im and drawn(sc) == want


def test_a_renamed_scene_keeps_its_ground(sc):
    r = ready(sc)
    sc.name = "Another name"
    assert soil.run_of(sc, new=False) is r


def test_a_long_move_in_one_go_leaves_one_trench(sc):
    _slide(sc)
    joint(sc, "Share", -0.9)
    soil.refresh(sc)
    joint(sc, "Trencher", 25.0)
    soil.refresh(sc)
    f = soil.run_of(sc).sim.f
    x = np.arange(1.0, 24.0, 0.25)
    assert (f.at(x, np.zeros(len(x))) < -0.2).mean() > 0.95


def test_other_frames_or_speed_after_build(sc):
    r = ready(sc)
    n = r.pictures()

    def ground(frame):
        sc.frame_set(frame)
        return {q: t[0].copy() for q, t in soil.run_of(sc).sim.f.tiles.items()}
    want = ground(sc.frame_end)
    sc.frame_start += 5                                        # (task 0898b: a render from there on shows what the whole film shows,
    soil.refresh(sc)                                           # also what was dug before; until then the film began there, undug)
    got = ground(sc.frame_end)
    assert r.pictures() == n and r.first == 1
    assert got.keys() == want.keys() and all(np.array_equal(got[q], want[q]) for q in got)
    sc.frame_end -= 5
    soil.refresh(sc)
    assert r.pictures() == n - 5
    sc.render.fps = 50
    soil.refresh(sc)
    assert r.film.fps == 50


def test_hard_ground_at_the_surface_is_said(sc):
    _slide(sc)
    s = sc.fresing.soil
    s.hard_on, s.hard = True, 0.0
    soil.refresh(sc)
    assert "hard ground lies at the surface" in soil.run_of(sc).far()


def test_a_bed_of_its_own_opens_the_terrain_under_it(sc):
    from fresing_render.blender import maker_terrain
    maker_terrain.set_up_test(sc)
    sc.fresing.soil.place = "BED"
    r = ready(sc)
    sc.frame_set(sc.frame_end)
    dg = bpy.context.evaluated_depsgraph_get()
    f = r.sim.f
    deep = min(((float(t[0].min()), q) for q, t in f.tiles.items()))[1]
    j, i = np.unravel_index(int(f.tiles[deep][0].argmin()), f.tiles[deep][0].shape)
    x, y = (deep[0] * soil_draw.C.TILE + i) * f.cell, (deep[1] * soil_draw.C.TILE + j) * f.cell

    def terrain_there(px, py):
        got = False
        for ob in maker_terrain.tiles(sc):
            M = ob.matrix_world.inverted()
            got |= ob.evaluated_get(dg).ray_cast(M @ Vector((px, py, 500.0)), Vector((0.0, 0.0, -1.0)))[0]
        return got
    a, b, c, d = r.bed.rect[:4]
    k = r.bed.size
    assert r.kind == "BED" and not terrain_there(x, y)
    assert terrain_there(a * k - 3.0, c * k - 3.0) and terrain_there(b * k + 3.0, d * k + 3.0)
    sc.fresing.soil.show = False
    soil.refresh(sc)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    assert terrain_there(x, y)
