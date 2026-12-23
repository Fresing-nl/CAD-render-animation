"""Task 0859f in the scene (``blender/parts_drives.py``): parts put on each other's shafts turn together, chains run by the app's
tracks, a hydraulic cylinder becomes the app's own, and nothing cuts over a full turn (the app's clash check)."""

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, clash, cylinders, joints, parts, parts_drives as D, tracks, workspaces  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture()
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    workspaces.use_all(bpy.context.scene)
    return bpy.context.scene


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def value(scene, root, name):
    return joints.get_value(D._joint_at(scene, root, name))


def turn_to(scene, root, name, v):
    joints.set_value(D._joint_at(scene, root, name), v, use_limits=False)
    update()


def ends_meet(root, a, host, b):
    """The two frames are one place, up to a shift along the shaft."""
    M, N = root.matrix_world, host.matrix_world
    M, N = M @ D.frame(D._port(root, a)), N @ D.frame(D._port(host, b))
    d = M.translation - N.translation
    z = N.col[2].xyz.normalized()
    assert M.col[2].xyz.normalized().dot(z) > 1 - 1e-6 and (d - z * d.dot(z)).length < 1e-5
    assert M.col[0].xyz.normalized().dot(N.col[0].xyz.normalized()) > 1 - 1e-6
    return d.dot(z)


def test_motor_gearbox_chain_couple_by_themselves(scene):
    motor = parts.make(scene, "motor", {"h": 112, "core": "M"}, at=(1, 2, 0))
    box = parts.make(scene, "gearbox_line", {"a": 100, "i": 10})
    D.put(scene, box, motor)
    assert parts.settings(box)["motor"] == 112 and parts.settings(motor)["mount"] == "both"
    assert ends_meet(box, "input", motor, "shaft") == pytest.approx(0, abs=1e-5)
    chain = parts.make(scene, "chain")
    D.put(scene, chain, box)
    out = D._port(box, "output")
    assert parts.settings(chain)["bore1"] == out.dia
    ends_meet(chain, "bore 1", box, "output")
    assert parts.host(chain) == box and parts.host(box) == motor
    turn_to(scene, motor, "shaft", 20.0)
    assert abs(value(scene, box, "output")) == pytest.approx(2.0, rel=1e-5)
    assert abs(value(scene, chain, "sprocket 1")) == pytest.approx(2.0, rel=1e-5)
    assert abs(value(scene, chain, "sprocket 2")) == pytest.approx(1.0, rel=1e-5)
    # the shaft and the wheel on it turn as one: in space, not only in numbers
    a, b = (parts.objects(box)["Output shaft"].matrix_world, parts.objects(chain)["Sprocket 1"].matrix_world)
    was = [m.copy() for m in (a, b)]
    turn_to(scene, motor, "shaft", 23.0)
    d = [(o.matrix_world @ m.inverted()) for o, m in zip((parts.objects(box)["Output shaft"], parts.objects(chain)["Sprocket 1"]), was)]
    assert np.abs(np.array(d[0]) - np.array(d[1])).max() < 1e-4


def test_turned_round_the_shaft_the_key_stays_in_its_slot(scene):
    """``angle``: the second shaft goes where the user wants it, the bore still sits on the key; level when nothing is said."""
    box = parts.make(scene, "gearbox_line", {"a": 100, "i": 10})
    for angle in (0, 35, -120):
        chain = parts.make(scene, "chain")
        D.put(scene, chain, box, angle=angle)
        ends = [chain.matrix_world @ D.frame(D._port(chain, n)) for n in ("bore 1", "bore 2")]
        line = (ends[1].translation - ends[0].translation).normalized()
        assert abs(line.z) == pytest.approx(abs(math.sin(math.radians(angle))), abs=1e-5)
        out = parts.objects(box)["Output shaft"].matrix_world @ D.frame(D._port(box, "output"))
        wheel = parts.objects(chain)["Sprocket 1"].matrix_world @ D.frame(D._port(chain, "bore 1"))
        update()
        assert out.col[0].xyz.normalized().dot(wheel.col[0].xyz.normalized()) > 1 - 1e-5
        D.remove(scene, chain)
    assert D.track_of(scene, box) is None


def test_a_whole_train_stays_together_when_its_first_part_grows(scene):
    motor = parts.make(scene, "motor", {"h": 90, "core": "L"}, at=(2, 0, 0))
    box, chain, axle = (parts.make(scene, k) for k in ("gearbox_line", "chain", "shaft"))
    D.put(scene, box, motor)
    D.put(scene, chain, box, angle=20)
    D.put(scene, axle, chain, "start", "bore 2")
    D.run(scene, chain)
    for s in ({"h": 132, "core": "M"}, {"h": 71, "core": "M"}):
        D.change(scene, motor, s)
        assert parts.settings(box)["motor"] == s["h"]
        for a, pa, b, pb in ((box, "input", motor, "shaft"), (chain, "bore 1", box, "output"), (axle, "start", chain, "bore 2")):
            M, N = a.matrix_world @ D.frame(D._port(a, pa)), b.matrix_world @ D.frame(D._port(b, pb))
            d = N.inverted() @ M.translation
            assert math.hypot(d.x, d.y) < 1e-5 and M.col[2].xyz.dot(N.col[2].xyz) > 1 - 1e-6, (s, pa)
        assert D.track_of(scene, chain) is not None and D._joint_at(scene, chain, "sprocket 1").follows
    was = value(scene, axle, "turn")
    turn_to(scene, motor, "shaft", 1.0)
    z = parts.settings(chain)
    assert abs(value(scene, axle, "turn") - was) == pytest.approx(z["z1"] / z["z2"] / parts.settings(box)["i"], rel=1e-3)
    D.change(scene, chain, {"apart": False})
    assert D.track_of(scene, chain) is None and not parts.settings(chain)["apart"]
    D.remove(scene, chain)
    assert parts.host(axle) is None and not [o for o in scene.objects if o.name.startswith("FR track")]


def test_in_a_hole_of_a_machine_it_stays_there_when_it_grows(scene):
    host = parts.make(scene, "pipe", {"dn": 100, "a": 500})
    ob = next(o for k, o in parts.objects(host).items() if k.startswith("/"))
    del host[parts.TAG]
    joints.create(scene, "ROTATE", [ob], Vector((0, 0, 0)), Vector((0, 0, 1)), name="Drum")
    r = parts.make(scene, "shaft", {"d": 30, "length": 400})
    D.put(scene, r, ob, "end", shaft=D.Shaft((0, 0, 0.4), (0, 0, -1), 0.030, 0.3, gives=False))
    was = r.matrix_world @ D.frame(D._port(r, "end"))
    D.change(scene, r, {"d": 60, "length": 700})
    now = r.matrix_world @ D.frame(D._port(r, "end"))
    assert (now.translation - was.translation).length < 1e-6


def test_two_shafts_get_a_coupling(scene):
    motor = parts.make(scene, "motor", {"h": 90, "core": "L"})
    box = parts.make(scene, "gearbox_worm")
    note = D.put(scene, box, motor)
    assert "coupling" in note
    c = next(r for r in parts.roots(scene) if parts.kind_of(r).id == "coupling")
    assert parts.settings(c)["bore1"] == D._port(motor, "shaft").dia and parts.settings(c)["bore2"] == D._port(box, "input").dia
    turn_to(scene, motor, "shaft", 1.0)
    assert abs(value(scene, box, "output")) == pytest.approx(1 / parts.settings(box)["i"], rel=1e-5)
    with pytest.raises(parts.PartError):
        D.put(scene, box, motor, between=False)


def test_put_on_by_its_slow_shaft_the_fast_one_turns_faster(scene):
    s = parts.make(scene, "shaft", {"d": 60, "length": 600})
    box = parts.make(scene, "gearbox_worm")
    parts.turn(scene, s)
    c = parts.make(scene, "coupling")
    D.put(scene, c, s, "bore 1", "end")
    D.put(scene, box, c, "output", "bore 2")
    turn_to(scene, s, "turn", 1.0)
    assert abs(value(scene, box, "output")) == pytest.approx(1.0, rel=1e-4)
    assert abs(value(scene, box, "input")) == pytest.approx(parts.settings(box)["i"], rel=1e-4)


def test_a_wheel_and_a_gear_go_on_a_shaft_too(scene):
    s = parts.make(scene, "shaft", {"d": 30, "length": 400}, turns=True)
    for kind in ("wheel", "gears", "rack", "bearing"):
        r = parts.make(scene, kind)
        D.put(scene, r, s)
        assert parts.host(r) == s and next(p for p in D.ports(r)).dia == 30
        turn_to(scene, s, "turn", 0.5)
        j = D._joint_at(scene, r, D.ports(r)[0].joint)
        assert abs(joints.get_value(j)) == pytest.approx(0.5, rel=1e-5)


def test_on_a_shaft_of_a_machine(scene):
    """A part of any model with a joint: clicked, not a library part."""
    host = parts.make(scene, "pipe", {"dn": 25, "a": 500})
    ob = next(o for k, o in parts.objects(host).items() if k.startswith("/"))
    del host[parts.TAG]                                                  # from here on it is just a machine's part
    j = joints.create(scene, "ROTATE", [ob], Vector((0, 0, 0)), Vector((0, 0, 1)), name="Drum")
    r = parts.make(scene, "chain")
    D.put(scene, r, ob, shaft=D.Shaft((0, 0, 0.1), (0, 0, 1), 0.030, 0.08))
    assert parts.settings(r)["bore1"] == 30
    assert D._joint_at(scene, r, "sprocket 1").follows == j.name if j.name else True
    assert parts.host(r) != ob


def test_what_does_not_go_together_is_said(scene):
    a, b = parts.make(scene, "chain"), parts.make(scene, "bearing")
    with pytest.raises(parts.PartError, match="bore"):
        D.put(scene, a, b)
    with pytest.raises(parts.PartError):
        D.put(scene, a, a)
    with pytest.raises(parts.PartError):
        D.run(scene, b)
    with pytest.raises(parts.PartError):
        D.put(scene, parts.make(scene, "beam"), parts.make(scene, "motor"))


@pytest.mark.parametrize("kind, wheels", [("chain", "sprocket"), ("toothbelt", "pulley")])
def test_it_runs_with_the_apps_own_tracks(scene, kind, wheels):
    r = parts.make(scene, kind, at=Matrix.Translation((1, 1, 1)) @ Matrix.Rotation(0.7, 4, "X"))
    D.run(scene, r)
    t = D.track_of(scene, r)
    k, s = parts.kind_of(r), parts.settings(r)
    assert tracks.status(scene, t)[1] == "OK" and t.links == k.links(s) and not t.notes
    assert t.pitch == pytest.approx(k.pitch(s) / 1000, rel=0.002)
    assert t.length == pytest.approx(k.links(s) * k.pitch(s) / 1000, rel=1e-3)
    # one tooth on: every link lies where the next one lay
    links = sorted((o for o in parts.objects(r).values() if o.get(build.PROP_NAME) in ("Link", "Belt tooth")), key=lambda o: int(o[parts.KEY].rsplit(" ", 1)[1]))

    def middles():
        dg = bpy.context.evaluated_depsgraph_get()
        out = []
        for o in links:
            e = o.evaluated_get(dg)
            v = np.empty(len(e.data.vertices) * 3, np.float32)
            e.data.vertices.foreach_get("co", v)
            out.append(np.array(e.matrix_world @ Vector(v.reshape(-1, 3).mean(0).tolist())))
        return np.array(out)

    was = middles()
    turn_to(scene, r, f"{wheels} 1", 2 * math.pi / s["z1"])
    now = middles()
    d = [np.linalg.norm(now - np.roll(was, -q, 0), axis=1).max() for q in (-1, 1)]
    assert min(d) < 0.02 * t.pitch, d
    # other settings while it runs, and still again
    D.change(scene, r, {"z2": s["z2"] + 4})
    t = D.track_of(scene, r)
    assert t.links == k.links(parts.settings(r)) and tracks.status(scene, t)[1] == "OK"
    D.stop(scene, r)
    assert D.track_of(scene, r) is None and len(parts.turns(scene, r)) == 2


def test_a_wheel_the_tracks_cannot_read_is_said_first(scene):
    r = parts.make(scene, "toothbelt", {"size": "3M", "z1": 20, "z2": 72, "w": 9})
    with pytest.raises(parts.PartError, match="too smooth"):
        D.run(scene, r)
    assert not parts.settings(r)["apart"] and D.track_of(scene, r) is None
    D.change(scene, r, {"z2": 22})
    D.run(scene, r)
    assert tracks.status(scene, D.track_of(scene, r))[1] == "OK"
    assert "too smooth" in D.change(scene, r, {"z2": 72}) and D.track_of(scene, r) is None and not parts.settings(r)["apart"]


def test_v_belts_turn_their_pulleys(scene):
    r = parts.make(scene, "vbelt")
    assert "still" in D.run(scene, r) and len(parts.turns(scene, r)) == 2 and not len(scene.fresing.tracks)


@pytest.mark.parametrize("ends", ["pins", "balls"])
def test_a_hydraulic_cylinder_becomes_the_apps_own(scene, ends):
    base, arm = parts.make(scene, "beam", {"length": 1500}), parts.make(scene, "beam", {"length": 1200})
    r = parts.make(scene, "hydraulic_cylinder", {"stroke": 300, "out": 100, "ends": ends}, turns=True)
    kind, s = parts.kind_of(r), parts.settings(r)
    tip = Vector((0, 0, kind.reach(s) / 1000))
    a, b = (next(o for k, o in parts.objects(x).items() if k.startswith("/")) for x in (base, arm))
    j = joints.create(scene, "ROTATE", [b], tip + Vector((0, 0.8, -0.3)), Vector((1, 0, 0)), name="Arm")
    name = j.name
    D.cylinder(scene, r, a, b)
    c = D.cylinder_of(scene, r)
    assert c is not None and c.ends == ("BALLS" if ends == "balls" else "PINS")
    assert c.full_stroke == pytest.approx(0.3) and c.closed_length == pytest.approx(kind.reach(dict(s, out=0)) / 1000, rel=1e-6)
    eye = parts.objects(r)["Rod"]
    was = b.matrix_world.inverted() @ (eye.matrix_world @ tip)
    joints.set_value(joints.find(scene, name), math.radians(8), use_limits=False)
    update()
    assert ((b.matrix_world.inverted() @ (eye.matrix_world @ tip)) - was).length < 1e-4      # the rod's pin stays in the arm
    joints.set_value(joints.find(scene, name), 0.0, use_limits=False)
    update()
    D.change(scene, r, {"stroke": 400})
    c = D.cylinder_of(scene, r)
    assert c is not None and c.full_stroke == pytest.approx(0.4)
    assert cylinders.length_cad(c) == pytest.approx(tip.z, abs=1e-5)
    with pytest.raises(parts.PartError):
        D.change(scene, r, {"stroke": 2000})
    assert D.cylinder_of(scene, r) is not None


def film(scene, joint, angle, seconds=1.0):
    s = scene.fresing
    assert bpy.ops.fresing.anim_add() == {"FINISHED"}
    s.joints_index = next(i for i, j in enumerate(s.joints) if j.name == joint)
    assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
    a = s.animations[s.animations_index]
    b = a.blocks[0]
    b.joint, b.duration, b.to_angle = joint, seconds, angle
    animation.bake(scene, a)


@pytest.mark.parametrize("kind, s", [("gears", {"m": 4, "z1": 24, "z2": 48}), ("chain", {}), ("bearing", {}), ("toothbelt", {}), ("rack", {})])
def test_nothing_cuts_over_a_full_turn(scene, kind, s):
    """The app's own clash check, the first shaft one whole turn (the rack: a tenth, then its teeth end)."""
    r = parts.make(scene, kind, s, turns=True)
    if D.can_run(r):
        D.run(scene, r)
    film(scene, parts.turns(scene, r)[0], 2 * math.pi * (0.1 if kind == "rack" else 1.0), 2.0)
    out = clash.check(scene)
    assert not [q for q in out.rows if q.kind == "CLASH"], [(q.a, q.b, q.depth) for q in out.rows]
    animation.clear_keys(scene)
