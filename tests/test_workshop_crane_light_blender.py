"""Task 0831a: the small workshop cranes in Blender (``blender/workshop_crane.py``, ``blender/crane_chain.py``): their joints
stop at both limits with the hook where the shape module says, the chain plumb with its end at the hook, real links near the
camera and thin tubes far away; the trailing cable and its carriers go along; poses, lead motion, a built film, a load that
swings, a copy, save and open, another kind, and taking it out."""

import math
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, clash, copy as app_copy, crane_chain, joints, lead_motions, states  # noqa: E402
from fresing_render.blender import workshop_crane as wc  # noqa: E402
from fresing_render.core import workshop_crane as core  # noqa: E402
from fresing_render.core import workshop_crane_kinds as kinds  # noqa: E402
from fresing_render.core import workshop_crane_light as light  # noqa: E402

AT = Matrix.Translation((3.0, -2.0, 0.5)) @ Matrix.Rotation(math.radians(30.0), 4, "Z")
ALL = light.KINDS + kinds.JIBS


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene(tmp_path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    sc.fresing.props_detail = "LIGHT"                    # the chain as tubes, unless a test wants its links
    return sc


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def start(kind, **kw):
    return (light if kind in light.KINDS else kinds).start(kind, **kw)


def keys(c):
    return [s["key"] for s in core.rig(c)]


def put(scene, root, values):
    for key, v in values.items():
        joints.set_value(wc.joint(scene, root, key), v)
    update()


def values(scene, root):
    return {k: joints.get_value(wc.joint(scene, root, k)) for k in keys(wc.crane_of(root))}


def drawn(ob, local=False):
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    v = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", v)
    ev.to_mesh_clear()
    v = v.reshape(-1, 3).astype(float)
    if local:
        return v
    m = np.array(ob.matrix_world)
    return v @ m[:3, :3].T + m[:3, 3]


def hook_of(root, c, v):
    return root.matrix_world @ Vector(core.hook_point(c, v.get("bridge", 0.0), v["trolley"], v["hoist"], v.get("side", 0.0)))


def right(scene, root, places=((0,), (1,), (0.4,))):
    """The crane under ``root`` is right at both limits and between: hook, chain, cable, carriers."""
    c = wc.crane_of(root)
    s = core.sizes(c)
    have = wc.objects(root)
    for (p,) in places:
        at = {k: s.limits[k][0] + p * (s.limits[k][1] - s.limits[k][0]) for k in keys(c)}
        put(scene, root, at)
        assert values(scene, root) == pytest.approx(at, abs=1e-5)
        want = hook_of(root, c, at)
        assert (wc.hook_point(scene, root) - want).length < 1e-4, (c.kind, p)
        moved = have["hook"].matrix_world @ (Vector(core.hook_point(c)))
        assert (moved - want).length < 2e-4, (c.kind, p)
        low, axis = wc.rope_reach(root)
        assert low == pytest.approx(axis, abs=2e-3), (c.kind, p)
        rope = drawn(have[wc.ROPE])
        assert np.hypot(*(rope[:, :2].mean(axis=0) - np.array(want[:2]))) < 2e-4         # plumb over the hook
        for f in getattr(s, "feeds", None) or ():
            line = next(o for o in have.values() if crane_chain.told(o).get("what") == "feed"
                        and crane_chain.told(o)["key"] == f.key)
            got = drawn(line, local=True).reshape(-1, light.SIDES, 3).mean(axis=1)
            want = light.feed_points(f, at[f.key])
            step = crane_chain.FINE // light.PER
            assert np.abs(got[::step] - want).max() < 1e-4, (c.kind, p, f.key)
            hold = next(o for o in have.values() if crane_chain.told(o).get("what") == "carry"
                        and crane_chain.told(o)["key"] == f.key)
            piece = next(x for g in core.parts(c).values() for x in g if getattr(x, "carry", None) is not None
                         and x.carry["key"] == f.key)
            want = piece.mesh.v + np.asarray(f.way) * at[f.key] * np.asarray(piece.carry["share"])[:, None]
            assert np.abs(drawn(hold, local=True) - want).max() < 1e-4, (c.kind, p, f.key)
    return c


@pytest.mark.parametrize("kind", ALL)
def test_both_limits_the_hook_the_chain_and_the_cable(scene, kind):
    root = wc.make(scene, start(kind), at=AT)
    update()
    c = right(scene, root)
    names = {"LIGHT": ["bridge", "trolley", "hoist"], "MONORAIL": ["trolley", "hoist"],
             "GANTRY_CASTORS": ["side", "bridge", "trolley", "hoist"]}.get(kind, ["bridge", "trolley", "hoist"])
    assert keys(c) == names and [j.name for j in scene.fresing.joints] == [s["name"] for s in core.rig(c)]
    assert (wc.joint(scene, root, "bridge") is None) == (kind == "MONORAIL")
    for k in names:                                      # further than it goes: it stops there
        j = wc.joint(scene, root, k)
        joints.set_value(j, 99.0)
        assert joints.get_value(j) == pytest.approx(core.sizes(c).limits[k][1], abs=1e-5)
    chain = wc.objects(root)[wc.ROPE]
    assert chain.name == "Load chain" and wc.rope_hooked(chain) and not chain.animation_data


def test_random_sizes_change_in_place(scene):
    """Twelve cranes one after the other from the same crane: any kind, any size, any hoist – never a new model."""
    r = random.Random(5)
    root = wc.make(scene, start("LIGHT"), at=AT)
    for i in range(12):
        kind = ALL[i % len(ALL)] if i % 4 else r.choice(("BRIDGE", "GANTRY"))
        base = start(kind) if kind != "BRIDGE" else core.Crane()
        c = kinds.replace(base, kind=kind, capacity_t=r.uniform(0.08, 3.2), span=r.uniform(1.2, 8.0), length=r.uniform(2.0, 9.0),
                          height=r.uniform(1.9, 4.5), supports=r.choice(("HALL", "COLUMNS")), hoist=r.choice(light.HOISTS),
                          rail_z=6.0, reach=r.uniform(2.0, 5.0))
        assert wc.remake(scene, root, c) is root
        update()
        c = right(scene, root, ((0,), (1,)))
        assert len(scene.fresing.joints) == len(core.rig(c)), kind
        assert {k.split("/", 1)[1] for k in wc.objects(root) if "/" in k} == {p.name for ps in core.parts(c).values() for p in ps}
        chain = wc.objects(root)[wc.ROPE]
        assert chain.name.startswith("Hoist rope" if c.hoist == "ROPE" else "Load chain"), (kind, chain.name)
        assert (crane_chain.TAG in chain) == (c.hoist != "ROPE") == (chain.modifiers.get(crane_chain.LINKS) is not None)
    wc.remove(scene, root)
    assert not wc.cranes(scene) and not scene.fresing.joints and not [o for o in bpy.data.objects if wc.PART in o]


def test_the_links_near_the_camera_and_the_tube_far(scene):
    c = start("LIGHT")
    root = wc.make(scene, c)
    put(scene, root, {"hoist": 1.0})
    chain = wc.objects(root)[wc.ROPE]
    s = core.sizes(c)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    tube = len(drawn(chain))
    scene.fresing.props_detail = "AUTO"
    p = wc.hook_point(scene, root)
    n = {}
    for far in (1.0, 9.0, 11.0, 60.0):                   # (a third of "Light beyond", 30 m)
        cam.location = p + Vector((far, 0.0, 0.5))
        update()
        n[far] = len(drawn(chain))
    assert n[1.0] == n[9.0] > 10 * tube and n[11.0] == n[60.0] == tube
    scene.fresing.props_detail = "DETAILED"              # reaches the chain of a crane that is there
    update()
    v = drawn(chain)
    assert len(v) == n[1.0]
    links = v.reshape(-1, crane_chain.RING * crane_chain.WIRE, 3)
    d = s.hoist.d
    mid = links.mean(axis=1)
    pitch = np.diff(np.sort(mid[:, 2]))
    assert np.abs(pitch - 3.0 * d).max() < 1e-4 and np.abs(mid[:, :2] - np.array(p[:2])).max() < 1e-4
    size = links.max(axis=1) - links.min(axis=1)
    assert np.abs(size[:, 2] - 5.0 * d).max() < 0.35 * d, size[0]          # 3 d inside, and the wire at both ends
    ahead = np.diff(np.argmax([np.abs(links[..., 0] - p[0]).max(axis=1), np.abs(links[..., 1] - p[1]).max(axis=1)], axis=0))
    flat = [np.linalg.svd(x - x.mean(axis=0))[2][2] for x in links]
    assert max(abs(float(a @ b)) for a, b in zip(flat, flat[1:])) < 1e-3, ahead       # every other one turned by 90°
    low, axis = wc.rope_reach(root)
    assert -2.0 * d < low - axis < 0.5 * d
    # the links go down with the hook, they do not run through it: seen from the hook the lowest one stays
    first = mid[np.argmin(mid[:, 2])]
    put(scene, root, {"hoist": 1.3})
    v = drawn(chain).reshape(-1, crane_chain.RING * crane_chain.WIRE, 3).mean(axis=1)
    assert np.abs(v[np.argmin(v[:, 2])] - first - (0, 0, -0.3)).max() < 1e-4


@pytest.mark.parametrize("kind", light.KINDS)
def test_poses_lead_motion_film_and_swing(scene, kind):
    root = wc.make(scene, start(kind))
    update()
    c = wc.crane_of(root)
    s = core.sizes(c)
    states.save_pose(scene, "Parked")
    lim = s.limits
    a = {k: lim[k][0] + 0.2 * (lim[k][1] - lim[k][0]) for k in keys(c)}
    b = {k: lim[k][0] + 0.8 * (lim[k][1] - lim[k][0]) for k in keys(c)}
    a["side"] = b["side"] = 0.0
    pick, place = hook_of(root, c, a), hook_of(root, c, b)
    lm = wc.lift_and_move(scene, root, pick, place, seconds=2.0)
    assert len(lm.rows) == (3 if kind == "MONORAIL" else 4)
    for at, want in ((0.0, pick), (100.0, place)):
        lm.position = at
        update()
        assert (wc.hook_point(scene, root) - want).length < 1e-3, at
    assert wc.joint(scene, root, "hoist").swing == wc.NEW_SWING
    an = scene.fresing.animations.add()
    an.name, an.fps, an.tail = "Lift", "25", 0.0
    lead_motions.add_step(scene, an, lm, 0.0, 100.0, start=0.0, seconds=2.0)
    animation.bake(scene, an)
    leans = 0.0
    for f in range(1, scene.frame_end + 1, 7):
        scene.frame_set(f)
        low, axis = wc.rope_reach(root)
        assert low == pytest.approx(axis, abs=3e-3), f
        z = wc.objects(root)["hook"].matrix_world.to_3x3().col[2]
        leans = max(leans, math.degrees(z.angle(Vector((0, 0, 1)))))
    assert leans > 0.3
    rows = clash.check(scene, store=False).rows
    assert not rows, [(x.a, x.b, round(x.depth * 1000, 2)) for x in rows][:5]
    animation.clear_keys(scene)
    states.apply_pose(scene, "Parked")
    update()
    assert values(scene, root) == pytest.approx({k: 0.0 for k in keys(c)}, abs=1e-6)


def test_the_gantry_rolls_both_ways_and_keeps_its_reach(scene):
    root = wc.make(scene, start("GANTRY_CASTORS", aside=2.0), at=AT)
    put(scene, root, {"side": -1.5})
    c = wc.crane_of(root)
    s = core.sizes(c)
    want = AT @ Vector((s.park + 1.0, -1.5 + 0.3, 1.0))
    rows = wc.lift_rows(scene, root, want, want)
    v = {"bridge": rows[1].v1, "trolley": rows[2].v1, "hoist": rows[3].v1, "side": -1.5}
    assert v["trolley"] == pytest.approx(0.3, abs=1e-5)
    put(scene, root, v)
    assert (wc.hook_point(scene, root) - want).length < 1e-4
    foot = drawn(next(o for k, o in wc.objects(root).items() if k.startswith("bridge/") and "astor" in k))
    assert abs(foot[:, 2].min() - AT.translation.z) < 2e-3


def test_what_the_user_hung_on_a_crane_stays_when_its_kind_changes(scene):
    root = wc.make(scene, start("LIGHT"))
    me = bpy.data.meshes.new("Box")
    me.from_pydata([(0, 0, 0), (0.1, 0, 0), (0, 0.1, 0)], [], [(0, 1, 2)])
    ob = bpy.data.objects.new("Box", me)
    scene.collection.objects.link(ob)
    from fresing_render.blender import build
    ob[build.PROP_KIND], ob[build.PROP_UID], ob[build.PROP_NAME] = "part", "box", "Box"
    ob.parent = wc.objects(root)["trolley"]
    update()
    j = joints.create(scene, "ROTATE", [ob], Vector((2, 0, 2)), Vector((0, 0, 1)), "Mine")
    name = j.name
    old = {k: wc.joint(scene, root, k).motion for k in ("trolley", "hoist")}
    for kind, n in (("MONORAIL", 2), ("GANTRY_CASTORS", 4), ("LIGHT", 3), ("JIB_PILLAR", 3)):
        put(scene, root, {k: core.sizes(wc.crane_of(root)).limits[k][1] for k in keys(wc.crane_of(root))})
        wc.remake(scene, root, kinds.replace(start(kind), hoist="CHAIN"))
        update()
        right(scene, root)
        assert len(scene.fresing.joints) == n + 1 and joints.is_valid(joints.find(scene, name)), kind
        assert {k: wc.joint(scene, root, k).motion for k in old} == old, kind


def test_a_copy_has_its_own_chain_and_cable(scene):
    root = wc.make(scene, start("LIGHT"))
    put(scene, root, {"bridge": 1.0, "trolley": 0.5, "hoist": 0.6})
    app_copy.paste(scene, [root])
    update()
    other = next(r for r in wc.cranes(scene) if r != root)
    put(scene, root, {"bridge": 0.0, "trolley": 0.0, "hoist": 0.0})
    right(scene, other)
    right(scene, root)
    mine = {m.object for o in wc.objects(root).values() for m in getattr(o, "modifiers", ()) if m.type == "HOOK"}
    its = {m.object for o in wc.objects(other).values() for m in getattr(o, "modifiers", ()) if m.type == "HOOK"}
    assert len(mine) == len(its) == 3 and not mine & its


def test_a_project_keeps_them(scene, tmp_path):
    for i, kind in enumerate(ALL):
        wc.make(scene, start(kind), at=(0.0, 12.0 * i, 0.0))
    want = {r.name: wc.crane_of(r) for r in wc.cranes(scene)}
    n = len(scene.fresing.joints)
    path = str(tmp_path / "cranes.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert {r.name: wc.crane_of(r) for r in wc.cranes(sc)} == want and len(want) == len(ALL)
    assert len(sc.fresing.joints) == n
    for r in wc.cranes(sc):
        right(sc, r, ((1,),))


def test_scripts_are_not_needed(scene):
    """No driver and no Python in what follows a joint: Hook modifiers and nodes only."""
    root = wc.make(scene, start("LIGHT"))
    tagged = [o for o in wc.objects(root).values() if crane_chain.TAG in o]
    assert len(tagged) == 5
    for ob in tagged:
        assert ob.animation_data is None and clash.NO_CLASH in ob
        assert [m.type for m in ob.modifiers] in (["HOOK", "NODES"], ["HOOK"])
