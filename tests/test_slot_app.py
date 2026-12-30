"""Task 0920: a deep, narrow slot in the app – the choice on a part, its walls as drawn, what falls shut, what is refused, Ctrl+Z, save and
open – on a plain blade. The chain, the cables and the sea: ``test_slot_film.py``."""

import math
import os
import subprocess
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

from test_soil_app import film, live, load, registered, same, state  # noqa: E402,F401
from fresing_render.blender import joints, ops_soil, soil, soil_draw, soil_example  # noqa: E402
from fresing_render.core import soil as C  # noqa: E402

N = soil_draw.N


def blade(yaw=0.0, wide=0.6, name="BLADE", **row):
    """A plain block 1.2 m long, ``wide`` m wide and 12 m high that digs a slot in a bed at height 0. Its row."""
    soil._RUNS.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 20.0))
    ob = bpy.context.object
    ob.scale, ob.rotation_euler[2], ob.name = (1.2, wide, 12.0), yaw, name
    bpy.context.view_layer.update()
    s = sc.fresing.soil
    s.place = "BED"
    ops_soil.tick(sc, [ob], slot=True)
    s["level"] = 0.0
    it = soil.row_of(sc, ob)
    for k, v in row.items():
        setattr(it, k, v)
    soil.changed(sc)
    soil.refresh(sc)
    return ob


def put(ob, x, deep, y=0.0):
    """The blade stands ``x`` m along its own way, ``deep`` m in the ground; the ground is worked out."""
    sc = bpy.context.scene
    a = ob.rotation_euler[2]
    ob.location = (x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a), 6.0 - deep)
    bpy.context.view_layer.update()
    for _ in range(500):
        if not live(sc, 0.5):
            break
    soil.refresh(sc)
    return soil.run_of(sc)


def dig(ob, to=4.0, deep=3.0, step=0.25, start=0.0):
    for x in np.arange(start, to + 1e-6, step):
        r = put(ob, float(x), deep)
    return r


def high(r, x, y):
    """The soil's height at world places."""
    h = r.shift()
    x, y = np.broadcast_arrays(np.asarray(x, float), np.asarray(y, float))
    return r.sim.f.at(np.atleast_1d(x) + h, np.atleast_1d(y) + h)


def tiles():
    """[(key, places (n, 3), the faces' corners, per corner fr_slot)] of the tiles as drawn."""
    sc = bpy.context.scene
    r = soil.run_of(sc)
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for q, i in r.pool.of.items():
        ob = r.pool.obs[i].evaluated_get(dg)
        me, M = ob.data, np.array(ob.matrix_world, float)
        v = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", v)
        mark = np.zeros(len(me.loops), np.float32)
        a = me.attributes.get("fr_slot")
        if a is not None:
            a.data.foreach_get("value", mark)
        out.append((q, v.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3], [tuple(p.vertices) for p in me.polygons], mark))
    return out


@pytest.mark.parametrize("deg", [0, 20, 45, 70])
def test_the_walls_are_straight_and_upright_in_any_direction(deg):
    a = math.radians(deg)
    dig(blade(a, slot_hold=30.0))
    walls, tops, bottoms = 0, [], []
    for _q, v, faces, mark in tiles():
        along, side = v[:, 0] * math.cos(a) + v[:, 1] * math.sin(a), v[:, 1] * math.cos(a) - v[:, 0] * math.sin(a)
        at = 0
        for f in faces:
            k = list(f)
            if max(k) < N * N and along[k].min() > 0.5 and along[k].max() < 3.5:
                if mark[at] > 0.5:
                    walls += 1
                    assert len(k) == 3 and np.abs(np.abs(side[k]) - 0.3).max() < 1e-3, (side[k], v[k])
                elif np.abs(side[k]).max() < 0.301:
                    bottoms += list(v[k, 2])
                    assert np.ptp(v[k, 2]) < 0.005                                          # (no step in its bottom)
            at += len(k)
    assert walls > 60 and len(bottoms) > 100
    bottoms = np.array(bottoms)
    assert np.abs(bottoms + 3.0).max() < 0.005                                              # 5 mm


def test_ten_metres_deep_to_five_millimetres():
    r = dig(blade(0.4, slot_hold=30.0), to=2.0, deep=10.0, step=0.5)
    f = r.sim.f
    seen = 0
    for (tx, ty), v, _faces, _mark in tiles():
        S = f.tile(tx, ty)[0]
        inside = f.held(tx, ty)
        if inside is None or not inside.any():
            continue
        z = v[:N * N, 2].reshape(N, N)[:C.TILE, :C.TILE]
        assert np.abs(z - S - f.z0)[inside].max() < 0.005
        firm = ~inside & (f.tile(tx, ty)[1] == 0.0)                               # (loose soil has its lumps: task 0861c)
        assert np.abs(z - S - f.z0)[firm].max() < 0.005
        seen += int(inside.sum())
    assert seen > 100
    assert abs(float(np.nanmin(f.profile(np.array([1.0 * math.cos(.4)]), np.array([1.0 * math.sin(.4)])).bottom)) + 10.0) < 0.005


def test_no_gap_where_two_tiles_meet():
    dig(blade(0.3, slot_hold=30.0), to=6.0, deep=4.0)
    ts = {q: v[:N * N].reshape(N, N, 3) for q, v, _f, _m in tiles()}
    n = 0
    for (x, y), v in ts.items():
        if (x + 1, y) in ts:
            assert np.abs(v[:, -1] - ts[x + 1, y][:, 0]).max() < 1e-4
            n += 1
        if (x, y + 1) in ts:
            assert np.abs(v[-1] - ts[x, y + 1][0]).max() < 1e-4
            n += 1
    assert n > 3


def test_a_tile_without_a_slot_is_drawn_as_before():
    dig(blade(0.0, slot_hold=30.0))
    r = soil.run_of(bpy.context.scene)
    plain = [q for q in r.pool.of if r.sim.f.held(*q) is None]
    for q, _v, faces, mark in tiles():
        if q in plain:
            assert mark.max() == 0.0 and all(len(f) == 4 for f in faces)


def test_it_falls_shut_behind_and_stays_open_as_long_as_said():
    sc_ob = blade(0.0, slot_hold=1.0, slot_within=1.5)
    r = dig(sc_ob, to=8.0, deep=3.0)
    f = r.sim.f

    def top(x):
        return float(f.profile(np.array([x]), np.array([0.0])).top[0])
    # the blade's back is at 7.4 m
    assert top(7.0) < -2.9 and top(6.5) < -2.8
    assert top(3.5) > -0.6
    assert float(f.profile(np.array([3.5]), np.array([0.0])).bottom[0]) < -2.9          # (what lies below knows how deep it went)


def test_the_choices_count():
    def heaps(**row):
        r = dig(blade(0.0, slot_hold=30.0, slot_up=60.0, **row), to=3.0)
        y = np.linspace(0.35, 3.0, 200)
        got = [float(high(r, 1.5, s * y).max()) for s in (1, -1)]
        soil._RUNS.clear()
        return got
    left, right = heaps(slot_heaps="LEFT")
    assert left > 0.1 > 0.02 > right
    left, right = heaps(slot_heaps="AWAY")
    assert max(left, right) < 0.02
    r = dig(blade(0.0, slot_width=1.5, slot_hold=30.0), to=3.0)
    assert high(r, 1.5, 0.6)[0] < -2.9 and high(r, 1.5, 0.9)[0] > -0.1 and high(r, 1.5, -0.6)[0] < -2.9 and high(r, 1.5, -0.9)[0] > -0.1
    it = bpy.context.scene.fresing.soil.parts[0]
    soil._RUNS.clear()
    it.slot_own, it.slot_shuts, it.slot_hold, it.slot_within = False, 0.0, 0.0, 1.0
    r = dig(it.part, to=6.0)
    assert high(r, 1.5, 0.0)[0] < -2.9                 # nothing falls shut


def test_the_panel_says_when_a_part_wants_the_tick():
    ob = blade(0.0)
    sc = bpy.context.scene
    it = sc.fresing.soil.parts[0]
    it.slot = False
    soil.changed(sc)
    r = put(ob, 0.0, 0.8)
    assert not r.deep
    r = put(ob, 0.0, 2.0)
    assert r.deep == "BLADE"
    assert not it.slot                                                                   # nothing is switched by itself
    it.slot = True
    soil.changed(sc)
    assert not put(ob, 0.0, 2.0).deep


def test_a_guide_in_the_slot_is_refused_with_the_reason():
    ob = blade(0.0, slot_hold=3.0)
    sc = bpy.context.scene
    dig(ob, to=3.0, deep=3.0)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(1.0, 0, 0.0))
    box = bpy.context.object
    box.scale, box.name = (1.5, 0.4, 5.0), "GUIDE"
    bpy.context.view_layer.update()
    with pytest.raises(RuntimeError, match="slot"):
        bpy.ops.fresing.soil_tick()
    assert [it.name for it in sc.fresing.soil.parts] == ["BLADE"]
    need = soil.hold_for(sc, soil.row_of(sc, ob), box)
    assert 2.1 <= need <= 2.6                                                             # (its back is 2.15 m behind the blade's)
    # ticked all the same by a script: it digs nothing and the panel says why
    ops_soil.tick(sc, [box])
    r = put(ob, 3.25, 3.0)
    assert r.refused and "GUIDE" in r.refused[0]
    # what only touches the ground behind it, or stands far off in the same line, is no guide
    bpy.context.view_layer.update()
    for loc, size in (((1.0, 0, 0.45), (1.0, 0.4, 1.0)), ((-20.0, 0, 3.0), (1.2, 0.6, 12.0)), ((30.0, 0, 3.0), (1.2, 0.6, 12.0))):
        box.location, box.scale = loc, size
        bpy.context.view_layer.update()
        assert soil.stands_in(sc, box) == "", loc
    box.scale = (1.5, 0.72, 5.0)                                                         # a little wider than the slot: it stands in it
    box.location = (1.4, 0.0, 0.0)
    bpy.context.view_layer.update()
    assert "GUIDE stands in the slot" in soil.stands_in(sc, box)
    box.scale = (1.5, 0.4, 5.0)
    # beside the slot it is an ordinary part
    box.location = (1.0, 6.0, 2.3)
    bpy.context.view_layer.update()
    ops_soil.tick(sc, [box], on=False)
    assert bpy.ops.fresing.soil_tick() == {"FINISHED"}


@pytest.mark.parametrize("mark", [3, 4])
def test_a_project_with_the_older_trees_gets_upright_walls(tmp_path, mark):
    """Task 0942a: the version before saved its trees without a slot's walls; a slot dug after opening it stood on them and leaned by a cell."""
    ob = blade(0.0)
    sc = bpy.context.scene
    soil.row_of(sc, ob).slot = False
    dig(ob, to=1.0, deep=0.2)
    old = [g for g in bpy.data.node_groups if g.get(soil_draw.TAG) and "tile" in g[soil_draw.TAG]]
    assert old
    for g in old:                                                                # as that version made them: no way for a slot in it, its mark
        for n in [n for n in g.nodes if n.bl_idname == "GeometryNodeAttributeStatistic"]:
            g.nodes.remove(n)
        g[soil_draw.TAG] = g[soil_draw.TAG].rsplit(" ", 1)[0] + f" {mark}"
    path = str(tmp_path / "older.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    soil._RUNS.clear()
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    ob = sc.objects["BLADE"]
    row = soil.row_of(sc, ob)
    row.slot, row.slot_hold = True, 30.0
    dig(ob, to=4.0, deep=3.0)
    walls = 0
    for _q, v, faces, at_wall in tiles():
        at = 0
        for f in faces:
            k = list(f)
            if at_wall[at] > 0.5 and v[k, 0].min() > 1.5 and v[k, 0].max() < 2.5:
                walls += 1
                assert np.abs(np.abs(v[k, 1]) - 0.3).max() < 1e-3
            at += len(k)
    assert walls > 20


def digger(folder):
    """The trencher of test_soil.step whose share digs a slot, with its film."""
    soil._RUNS.clear()
    sc = load(folder)
    soil_example.add_joints(sc)
    ops_soil.tick(sc, [soil_example.named(sc, "SKID L"), soil_example.named(sc, "SKID R")], press=True)
    ops_soil.tick(sc, [soil_example.named(sc, "SHARE")], slot=True)
    row = soil.row_of(sc, soil_example.named(sc, "SHARE"))
    row.slot_hold, row.slot_within = 0.5, 1.0
    film(sc, 3.0)
    return sc


def test_a_film_jumps_saves_and_opens_the_same(tmp_path):
    sc = digger(tmp_path)
    r = soil.run_of(sc)
    assert r.film is not None
    last = sc.frame_end
    sc.frame_set(last)
    want = state(sc)
    assert min(float(t[0].min()) for t in want.values()) < -0.6 and any((t[3] != 0).any() for t in r.sim.f.slots.values())
    walls = {q: tuple(np.copy(a) for a in t) for q, t in soil.run_of(sc).sim.f.slots.items()}
    for f in (20, last - 3, 5, last):
        sc.frame_set(f)
    assert same(state(sc), want)
    now = soil.run_of(sc).sim.f.slots
    assert walls.keys() == now.keys() and all(np.array_equal(a, b, equal_nan=True) for q in walls for a, b in zip(walls[q], now[q]))
    # the choice taken off and on again after Build: the same film
    it = soil.row_of(sc, soil_example.named(sc, "SHARE"))
    it.slot = False
    soil.prepare(sc)
    sc.frame_set(last)
    assert not same(state(sc), want)
    it.slot = True
    soil.prepare(sc)
    sc.frame_set(last)
    assert same(state(sc), want)
    path = str(tmp_path / "slot.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    np.save(tmp_path / "want.npy", np.array([want[q].astype(np.float64).sum() for q in sorted(want)]))
    code = (f"import sys; sys.path[:0] = {[os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]!r}\n"
            "import bpy, numpy as np, fresing_render\nfresing_render.register()\n"
            f"bpy.ops.wm.open_mainfile(filepath={path!r})\n"
            "from fresing_render.blender import soil\nsc = bpy.context.scene\nsoil.prepare(sc)\nsc.frame_set(sc.frame_end)\n"
            "t = soil.run_of(sc).sim.f.tiles\n"
            f"w = np.load({str(tmp_path / 'want.npy')!r})\n"
            "g = np.array([np.stack(t[q][:2]).astype(np.float64).sum() for q in sorted(t)])\n"
            "assert g.shape == w.shape and np.array_equal(g, w), (g, w)\nprint('SAME')\n")
    got = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
    assert "SAME" in got.stdout, got.stdout[-1500:] + got.stderr[-1500:]


def test_ctrl_z_gives_the_slot_of_that_moment():
    ob = blade(0.0, slot_hold=2.0, slot_within=2.0)
    sc = bpy.context.scene
    dig(ob, to=2.0, deep=2.0)
    mark, before = sc[soil.STAMP], state(sc)
    dig(ob, to=5.0, deep=2.0, start=2.25)
    assert not same(before, state(sc))
    sc[soil.STAMP] = mark
    ob.location = (2.0, 0.0, 4.0)
    bpy.context.view_layer.update()
    soil._after_undo(sc)
    soil.refresh(sc)
    assert same(before, state(sc))


def test_a_made_chain_with_one_tick_while_its_boom_tilts_and_slides_out(tmp_path):
    """The invented concept machine of test_chains.step (task 0868b): the chain is ticked by a click on one of its wheels."""
    from mathutils import Matrix

    from fresing_render.blender import build, chain_make, place
    soil._RUNS.clear()
    sc = load(tmp_path, os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_chains.step"))
    chain_make.set_up_test_model(sc)
    joints.set_value(sc.fresing.joints[chain_make.TEST_TILT], math.radians(-20.0))        # up, out of the ground
    bpy.context.view_layer.update()
    wheel = next(o for o in sc.objects if o.get(build.PROP_NAME) == "NOSE WHEEL")
    for o in bpy.context.selected_objects:
        o.select_set(False)
    ops_soil.tick(sc, [sc.fresing.tracks[n].run for n in chain_make.TEST_MADE[:2]], press=True)
    wheel.select_set(True)
    bpy.context.view_layer.objects.active = wheel
    assert bpy.ops.fresing.soil_chain() == {"FINISHED"}
    item = sc.fresing.tracks["Boom chain"]
    row = soil.row_of(sc, item.run)
    assert row.slot and row.slot_width == 0.0
    row.slot_hold = 20.0
    soil.refresh(sc)
    level = sc.fresing.soil.level

    def low():
        soil.refresh(sc)
        return min(float(t[0].min()) for t in soil.run_of(sc).sim.f.tiles.values())
    assert low() > -0.1
    deep = []
    for angle, out in ((60.0, 0.0), (80.0, 0.0), (80.0, 0.6), (80.0, 1.2)):
        joints.set_value(sc.fresing.joints[chain_make.TEST_TILT], math.radians(angle))
        joints.set_value(sc.fresing.joints[chain_make.TEST_LENGTH], out)
        bpy.context.view_layer.update()
        z = low()
        m = wheel.matrix_world @ (sum((Vector(c) for c in wheel.bound_box), Vector()) / 8.0)
        tip = m.z - level - 0.25                                                           # (the wheel's own lowest point; the teeth reach on)
        assert tip - 0.35 < z < tip, (angle, out, z, tip)
        deep.append(z)
    assert deep[2] < deep[1] - 0.5 and deep[3] < deep[2] - 0.5                            # (it slides out: the slot follows)
    root = build.model_roots(sc)[0]
    for k in range(8):
        place.move(sc, [root], Matrix.Translation((-0.25, 0.0, 0.0)))
        soil.refresh(sc)
    r = soil.run_of(sc)
    assert not r.refused and not r.fault
    held = sum(int((t[3] != 0).sum()) for t in r.sim.f.slots.values()) * r.sim.f.cell ** 2
    assert held > 0.7                                                                      # m2 of open slot


def test_1000i_set_down_over_a_slot():
    from test_lifting_rigging import _crane
    from fresing_render.blender import build, lifting, lifting_landing as landing

    tool = blade(slot_hold=30.)
    sc = bpy.context.scene
    bpy.ops.mesh.primitive_cube_add(size=.2, location=(1, 0, .1))
    part = bpy.context.object
    part[build.PROP_KIND] = "part"
    load = lifting.new_load(sc, [part], "Cube")
    crane = _crane(sc, at=(1, 8, 0))
    bpy.context.view_layer.update()

    def check():
        it = landing._Load(sc, crane, load, legs=False)
        return landing._look(it, landing._Under(sc, load), np.eye(4))

    before = check()
    assert abs(before["gap"]) < .01
    data = {"put": {"poses": [[1, 0, 0, 0, 0, 0, 0]], "look": dict(before, what=None)}}
    assert not landing._look_at(sc, crane, load, data, "put", 100)
    dig(tool, to=4., deep=4., step=.5)
    assert check()["gap"] == pytest.approx(4, abs=.05)
    assert "above" in landing._look_at(sc, crane, load, data, "put", 100)[0]["words"]


def test_1000i_dust_follows_camera_on_same_frame():
    from types import SimpleNamespace
    from fresing_render.blender import soil_air
    from fresing_render.core import soil_air as air

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.soil.dust = 50
    bpy.ops.object.camera_add(location=(0, 0, 3))
    sc.camera = bpy.context.object
    dust = soil_air.Dust(sc, "Dry sand")
    born = {0: np.array([[0, 0, .2, .05, 1], [32, 0, .2, .05, 2]], np.float32)}
    dust.air = air.Air("Dry sand", 25., born, water=None, dust=50., sight=2.)
    run = SimpleNamespace(shift=lambda: .05)
    for x in (0, 32, 0):
        sc.camera.location.x = x
        bpy.context.view_layer.update()
        dust.draw(sc, run, 0, True)
        left = dust.ob.location.x
        assert left <= x < left + air.MOST * dust.ob.scale.x
