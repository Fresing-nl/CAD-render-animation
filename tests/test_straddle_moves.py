"""The straddling machines in the project (task 0889e): their joints, the two ready moves, slings on a hull of the user's – measured on the objects."""
from __future__ import annotations

SECS = 106      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from mathutils import Matrix, Vector                                                                   # noqa: E402

import fresing_render                                                                          # noqa: E402
from fresing_render.blender import animation, joints, straddle, straddle_moves as M, vehicles as B     # noqa: E402
from fresing_render.core import vehicles as V                                                 # noqa: E402

PLACE = Matrix.Translation((30, -12, 1.5)) @ Matrix.Rotation(.6, 4, "Z")


@pytest.fixture(scope="module", autouse=True)
def app(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def machine(scene, kind, **kw):
    root = B.add(scene, V.new(kind, **kw), parts=True)
    root.matrix_world = PLACE
    bpy.context.view_layer.update()
    return root, M.set_up(scene, root)


def parts(root):
    return {o[B.PART]: o for o in B._own_objects(root)}


def at(root, ob):
    bpy.context.view_layer.update()
    return PLACE.inverted() @ ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).matrix_world


@pytest.mark.parametrize("kind", ("boat_lift", "straddle_container", "straddle_industry", "yard_gantry"))
def test_every_joint_moves_what_it_says(scene, kind):
    root, js = machine(scene, kind, **({"load": "none"} if kind != "straddle_industry" else {}))
    obs, lay = parts(root), M._layout(root)[1]
    rest = {n: at(root, o) for n, o in obs.items()}
    for n, o in rest.items():                                         # setting up moves nothing
        assert (o.translation - at(root, obs[n]).translation).length < 1e-4
    joints.set_value(M.joint(scene, root, "drive"), 3.0)
    r = lay.wheel_["r"]
    for n, o in obs.items():
        d = at(root, o).translation - rest[n].translation
        assert d.x == pytest.approx(3.0, abs=2e-3) and abs(d.y) < 2e-3 and abs(d.z) < 2e-3, n
        if ".wheel" in n:
            turned = (rest[n].inverted() @ at(root, o)).to_quaternion().angle
            want = (3.0 / r) % (2 * math.pi)
            assert min(abs(turned - want), abs(turned - (2 * math.pi - want))) < .01                       # it rolls, it does not slide
    joints.set_value(M.joint(scene, root, "drive"), 0.0)
    if lay.limit >= 90:                                               # (a container carrier's wheels stand in a row: they turn 55 degrees)
        joints.set_value(M.joint(scene, root, "steer"), math.pi / 2)
        joints.set_value(M.joint(scene, root, "across"), 2.0)
        for n in (n for n in obs if ".wheel" in n):                       # crosswise: the axle lies along the machine, it rolls to the left
            W = at(root, obs[n]).to_3x3()
            assert abs(abs((W @ (rest[n].to_3x3().inverted() @ Vector((0, 1, 0)))).x) - 1) < 1e-3
        joints.set_value(M.joint(scene, root, "steer"), 0.0)
        joints.set_value(M.joint(scene, root, "across"), 0.0)
    lo, hi = lay.ways()["hoist"][1:]
    for v in (lo, hi):
        joints.set_value(M.joint(scene, root, "hoist"), v)
        assert (at(root, obs["hoist"]).translation - rest["hoist"].translation).z == pytest.approx(v, abs=2e-3)
        if "rope" in obs:                                             # its lower end stays on the blocks
            m = at(root, obs["rope"])
            assert m.to_scale().z * lay.rope_long == pytest.approx(lay.rope_long - v, abs=5e-3) and m.to_scale().z * lay.rope_long > .30   # and never runs into the upper ones
    with pytest.raises(ValueError):
        M.set_up(scene, root)


def test_the_boat_comes_out_and_drives_off(scene):
    root, _js = machine(scene, "boat_lift", tonnes=35, load="motor")
    obs, lay = parts(root), M._layout(root)[1]
    z0 = at(root, obs["hoist"]).translation.z
    a = M.boat_out(scene, root, up=.3, ahead=12.0)
    got = animation.bake(scene, a)
    assert not got["warnings"]
    scene.frame_set(1)
    assert at(root, obs["hoist"]).translation.z - z0 == pytest.approx(lay.ways()["hoist"][1], abs=2e-3)      # in the water from the first picture
    xs, zs = [], []
    for f in range(1, scene.frame_end + 1, 5):
        scene.frame_set(f)
        t = at(root, obs["hoist"]).translation
        xs.append(t.x), zs.append(t.z)
    assert max(zs) - z0 == pytest.approx(.3, abs=2e-3)
    moving = next(i for i, x in enumerate(xs) if x > xs[0] + .01)
    assert zs[moving] - z0 > .29                                      # it is up before it drives
    assert xs[-1] - xs[0] == pytest.approx(12.0, abs=5e-3)
    assert M.boat_out(scene, root, name="fast", pace=4.0).blocks[-1].start < a.blocks[-1].start


def cube(scene, c, size, name="thing"):
    me = bpy.data.meshes.new(name)
    x, y, z = (s / 2 for s in size)
    me.from_pydata([(a * x, b * y, k * z) for k in (-1, 1) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))], [], [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    ob.matrix_world = PLACE @ Matrix.Translation(c)
    return ob


@pytest.mark.parametrize("kind", ("straddle_container", "yard_gantry"))
def test_a_container_is_picked_and_stacked(scene, kind):
    root, _js = machine(scene, kind, load="none", **({"trolley": 0.0, "lift": 9.0} if kind == "yard_gantry" else {}))
    x, y = (14.0, 0.0) if kind == "straddle_container" else (-3.6, -7.0)
    ahead, across = (18.0, 0.0) if kind == "straddle_container" else (0.0, 8.0)
    ob = cube(scene, (x, y, 1.2955), (12.19, 2.44, 2.591))
    load = M.loose(scene, [ob], "Box")
    assert (at(root, ob).translation - Vector((x, y, 1.2955))).length < 1e-4
    a = M.stack(scene, root, load, PLACE @ Vector((x, y, 2.591)), ahead, 2.591, across=across, over=5.2 if across else 0.0)
    assert not animation.bake(scene, a)["warnings"]
    hoist, start, low, apart = parts(root)["hoist"], at(root, ob).translation.copy(), 9.0, []
    picked = [b for b in a.blocks if b.name == "Picked up"][0].start
    freed = [b for b in a.blocks if b.name == "Free"][0].start
    for f in range(1, scene.frame_end + 1, 4):
        scene.frame_set(f)
        t, h = at(root, ob).translation.copy(), at(root, hoist).translation.copy()
        s = (f - 1) / 25
        if s < picked:
            assert (t - start).length < 1e-3
        if picked + .1 < s < freed - .1:
            apart.append(h - t)
            if across and .6 < t.y - y < across - .6:
                assert t.z - 1.2955 > 5.2                             # over what stands between
        low = min(low, h.z - t.z) if picked < s < freed else low
    assert max((q - apart[0]).length for q in apart) < 2e-3            # it hangs in the spreader all the way
    assert low == pytest.approx(1.2955, abs=2e-3)                      # the spreader stands on its top
    d = at(root, ob).translation - start
    assert d.x == pytest.approx(ahead, abs=2e-3) and d.y == pytest.approx(across, abs=2e-3) and d.z == pytest.approx(2.591, abs=2e-3)


def test_moves_that_cannot_be_say_why(scene):
    root, _ = machine(scene, "straddle_container", over="one", load="none")
    ob = cube(scene, (14, 0, 1.3), (12, 2.4, 2.6))
    load, top = M.loose(scene, [ob], "Box"), PLACE @ Vector((14, 0, 2.6))
    for kw, word in ((dict(ahead=5, height=9.0), "goes"), (dict(ahead=5, height=1.0, over=20.0), "too little"), (dict(ahead=5, height=1.0, across=3.0), "gantry")):
        with pytest.raises(ValueError, match=word):
            M.stack(scene, root, load, top, **kw)
    with pytest.raises(ValueError, match="beside"):
        M.stack(scene, root, load, PLACE @ Vector((14, 2, 2.6)), 5, 1.0)
    whole = B.add(scene, V.new("yard_gantry"))
    with pytest.raises(ValueError, match="parts"):
        M.set_up(scene, whole)
    carrier = B.add(scene, V.new("pot_carrier"), parts=True)
    with pytest.raises(ValueError, match="hoist"):
        M.set_up(scene, carrier)
    van = bpy.data.objects.new("Van", None)
    van[B.TEXT] = V.write(V.new("van"))
    with pytest.raises(ValueError, match="hoist"):
        M.set_up(scene, van)


def test_slings_on_a_hull_of_the_users(scene):
    from fresing_render.core.vehicles import slings
    from fresing_render.core.vehicles.heavy_kinds import _loads
    root = B.add(scene, V.new("boat_lift", tonnes=60, load="none"))
    root.matrix_world = PLACE
    W, T = _loads.hull_mesh(12.0, 3.6, 2.0, "motor")
    me = bpy.data.meshes.new("my boat")
    me.from_pydata((W + [-3.4, .25, .9]).tolist(), [], T.tolist())       # not quite in the middle
    boat = bpy.data.objects.new("my boat", me)
    scene.collection.objects.link(boat)
    boat.matrix_world = PLACE
    got = straddle.carry(scene, root, [boat])
    assert got["slings"] == 4 and all(6 < q < 16 for q in got["long"])
    lay = M._layout(root)[1]
    assert not lay.clashes
    P = W + [-3.4, .25, .9]
    for q in lay.lines:
        L, S = np.array(q["line"]), slings.section(P, T, q["x"] - .05, q["x"] + .05)
        cut = max(float(((S - a) @ (np.array([a[1] - c[1], c[0] - a[0]]) / np.linalg.norm(c - a))).max()) for a, c in zip(L, L[1:]))
        assert -.02 < cut < .02                                         # it lies on the hull, never in it
    assert B.spec(root)["hull"]["slings"]
    far = bpy.data.objects.new("far", me)
    scene.collection.objects.link(far)
    far.matrix_world = PLACE @ Matrix.Translation((60, 0, 0))
    with pytest.raises(ValueError, match="between the wheels"):
        straddle.carry(scene, root, [far])
    far.matrix_world = PLACE @ Matrix.Translation((0, 3.0, 0))
    with pytest.raises(ValueError, match="fits between"):
        straddle.carry(scene, root, [far])
    with pytest.raises(ValueError, match="boat lift"):
        straddle.carry(scene, B.add(scene, V.new("yard_gantry")), [boat])


def test_full_service_links_follow_the_hoist(scene):
    from fresing_render.core.vehicles.heavy_kinds import _pantograph as feed

    root, _ = machine(scene, "straddle_container", load="box20", over="two", lift=1.6, quality="full")
    obs, lay = parts(root), M._layout(root)[1]
    initial = feed.pins(lay.lifts, lay.zt-.42, lay.rope_long)
    lo, hi = lay.ways()["hoist"][1:]
    for dz in np.linspace(lo, hi, 25):
        joints.set_value(M.joint(scene, root, "hoist"), float(dz))
        expected = feed.pins(lay.lifts, lay.zt-.42, lay.rope_long-dz)
        for i in range(feed.COUNT):
            m = at(root, obs[f"fold{i}"])
            assert (m.translation-Vector(expected[i])).length < .002
            assert (m @ Vector(initial[i+1]-initial[i])-Vector(expected[i+1])).length < .002
