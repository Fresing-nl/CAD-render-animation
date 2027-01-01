"""0905f. Check actual vehicles on both sides of each transfer."""
import pytest
import numpy as np

bpy = pytest.importorskip("bpy")
from fresing_render.core import rail_net as N, rail_work as W
from fresing_render.core.vehicles import consist as C


def yard():
    w = N.work(N.Net("NL", (N.Track("t1", ((0, 0), (600, 0)), use="side"),)))
    return W.Yard(w, [W.Group(("engine",), C.new("shunter_new"), N.Place("t1", 190)),
                      W.Group(("first", "last"), C.new(("container_60", 2)), N.Place("t1", 175))])


def test_fetch_split_and_drive_the_other_half():
    y = yard()
    a = y.couple("engine", "first")
    assert a.ride.seconds > 3
    assert np.abs(a.ride.motion(np.linspace(0, a.ride.seconds, 70))[1]).max() <= 5 / 3.6 + .001
    assert y.of("last").ids == ("engine", "first", "last")
    y.move("engine", "t1", 250)
    y.split("last")
    left = y.of("last").at
    y.move("engine", "t1", 300)
    assert y.of("last").at == left
    y.move("last", "t1", 80)
    assert y.of("engine").at.m == pytest.approx(300)
    y.couple("first", "last")
    assert len(y.groups) == 1


def test_shunt_plans_the_turnouts_and_checks_the_siding_first():
    from fresing_render.core import rail_make as M
    net = N.Net("NL", (N.Track("t1", ((0, 0), (600, 0)), use="side"),
                       N.Track("short", ((0, 50), (23, 50)), use="side")))
    net, tracks, _ = M.yard(net, "t1", 300, 2, 170)
    y = W.Yard(N.work(net), [W.Group(("l",), C.new("shunter_new"), N.Place("t1", 150, -1)),
                             W.Group(("w",), C.new("container_60"), N.Place("t1", 174, -1))])
    with pytest.raises(ValueError, match="too short"):
        y.shunt("l", "w", "short", 16)
    siding = tracks[-1]
    moves = y.shunt("l", "w", siding, 114)
    assert [op for op, _, _ in moves] == ["COUPLE", "MOVE", "SPLIT", "MOVE"]
    assert len(y.groups) == 2
    y.groups.append(W.Group(("in the way",), C.new("container_60"), N.Place(siding, 93)))
    with pytest.raises(ValueError, match="in the way"):
        y.shunt("l", "w", siding, 114)
    y.groups.pop()
    for op, car, opts in moves:
        change = getattr(y, op.lower())(car, **opts)
        if op == "MOVE" and len(change.before.ids) == 2:
            assert change.ride.blades
    assert y.of("w").at.track == siding
    assert abs(y.of("l").back(y.w).m - y.of("w").at.m) == pytest.approx(4., abs=.01)


@pytest.fixture
def scene():
    import fresing_render
    from fresing_render.blender import rails
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    s = bpy.context.scene
    rails.put(s, N.Net("NL", (N.Track("t1", ((0, 0), (560, 0)), use="main"),)))
    yield s
    bpy.ops.wm.read_homefile(use_empty=True)
    if mine:
        fresing_render.unregister()


def put(scene, kind, m, way=1):
    from fresing_render.blender import rail_drive as T
    return T.cars(scene, T.put(scene, C.new(kind)["cars"], N.Place("t1", m, way)))[0]


def test_warnings_name_the_place_and_time_of_both_trains(scene):
    from fresing_render.blender import animation as A, rail_work as jobs
    a, b = put(scene, "shunter_new", 120), put(scene, "shunter_new", 220, -1)
    film, _ = jobs.add(scene, "MOVE", a, track="t1", metre=240)
    _, second = jobs.add(scene, "MOVE", b, track="t1", metre=100)
    second.start_rule, second.start = "AT", 0
    warning, = [w for w in A.bake(scene, film)["warnings"] if "each other's way" in w]
    assert "t1" in warning and " s." in warning and " m." in warning


def test_bow_follows_a_real_wire_then_folds(scene):
    from fresing_render.blender import animation as A, rail_work as jobs, rail_beside, rail_work_parts as parts
    from fresing_render.blender import rail_drive as T
    wire = rail_beside.put(scene)
    root = put(scene, "electric_nose", 122)
    film, up = jobs.add(scene, "UP", root)
    _, move = jobs.add(scene, "MOVE", root, track="t1", metre=198, speed=40)
    _, down = jobs.add(scene, "DOWN", root)
    assert A.bake(scene, film)["warnings"] == []
    body = T._nodes(scene, [root])[root.name]["body"]
    _, col = parts._private(body)
    bow, = [o for o in col.objects if o.get(parts.MADE)]
    blocks = bow.data.shape_keys.key_blocks
    assert len(blocks) > 10
    p = [p for p in T.train_of(scene, T.active(scene)).row.cars[0].lay.pieces() if p.module.id == "pantograph"][-1]
    top = max(s.co.z for s in blocks[0].data)
    def height(t):
        scene.frame_set(A.frame_of(film, t))
        return top + sum(b.value*(max(s.co.z for s in b.data)-top) for b in list(blocks)[1:] if b.value)
    assert height(0) == pytest.approx(top, abs=.002)
    heights = []
    for fraction in np.linspace(.05, .95, 10):
        value = height(move.start + fraction*move.duration)
        x, _, z = root.matrix_world.translation
        h = wire.at("t1", x+p.at[0]+p.turn[0]*parts._arms(p, 1.5)[2][0])[1][0]
        heights.append(value)
        assert abs(z+p.at[2]+value-h) < .02
    assert np.ptp(heights) > .001
    assert height(down.start+down.duration) == pytest.approx(top, abs=.002)
    A.clear_keys(scene)
    assert parts.BASE not in body
