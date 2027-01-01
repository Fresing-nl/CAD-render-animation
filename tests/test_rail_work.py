"""0905f. Check actual vehicles on both sides of each transfer."""

SECS = 134      # until a run has recorded it (task 1022)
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


@pytest.mark.parametrize("kind", ["hopper", "tipping"])
def test_empty_wagon(scene, kind):
    from fresing_render.blender import animation as A, rail_work as jobs, rail_work_parts as parts
    root = put(scene, kind, 120)
    film, step = jobs.add(scene, "EMPTY", root, time=6.)
    assert A.bake(scene, film)["warnings"] == []
    piles = [o for o in scene.objects if o.get(parts.MADE)]
    assert len(piles) > 10
    for t in (0, 3, 6):
        scene.frame_set(A.frame_of(film, t))
        visible = [o for o in piles if not o.hide_render]
        assert len(visible) == int(t > 0 or kind == "tipping")
        if visible:
            assert max(v.co.z for v in visible[0].data.vertices) > .05
    A.clear_keys(scene)
    assert not [o for o in scene.objects if o.get(parts.MADE)]


def test_discharge_balances_every_sample():
    for name in ("hopper", "tipping"):
        p = C.Row(C.new(name)).cars[0].lay.pieces()[0]
        air = 0.
        for u, left, w in W.discharge(p.v, name=="tipping"):
            assert abs(w.error()) < .00001*w.given
            air = max(air, w.parts()["air"])
        assert air > 1 and w.parts()["heaps"] > .96*w.given


def test_handover_changes_support_only_at_contact_and_stop_restores(scene):
    from fresing_render.blender import animation as A, rail_drive as T, rail_work as jobs
    root = T.cars(scene, T.put(scene, T.ready_cars("COILS", 1), N.Place("t1", 140)))[0]
    body = T._nodes(scene, [root])[root.name]["body"]
    def thing(name, z):
        ob = bpy.data.objects.new(name, None)
        scene.collection.objects.link(ob)
        ob.location = (135, 0, z)
        return ob
    coil, crane, fork = thing("Coil", 2), thing("Hook", 5), thing("Fork", 1)
    film, _ = jobs.add(scene, "LOAD", root, tool=crane, cargo=coil, time=3)
    jobs.add(scene, "UNLOAD", root, tool=fork, cargo=coil, time=3)
    for tool, y0, y1 in [(crane, 4., -12.), (fork, 10., -6.)]:
        for t, y in ((0, y0), (6., y1)):
            tool.location.y = y
            tool.keyframe_insert("location", frame=A.frame_of(film, t))
    assert A.bake(scene, film)["warnings"] == []
    def check(t, owner):
        scene.frame_set(A.frame_of(film, t))
        supports = [c.target.parent for c in coil.constraints if c.influence > .5]
        assert supports == [owner]
        return coil.matrix_world.translation.copy()
    assert check(.2, crane).y > 1
    x = check(1.5, body)
    assert abs(x.y) < .001
    assert check(3., body).z < x.z - .01 and body.delta_location.z == pytest.approx(-.032, abs=.001)
    assert abs(check(4.5, fork).y) < .001
    assert check(5.8, fork).y < -1
    A.clear_keys(scene)
    assert not coil.constraints and body.delta_location.z == pytest.approx(0)


def test_one_sided_doors_from_the_button(scene):
    from fresing_render.blender import animation as A, rail_drive as T, rail_work_parts as parts
    s = scene.fresing
    cars = T.ready_cars("TRAM", 1)
    root = T.cars(scene, T.put(scene, cars, N.Place("t1", 175)))[0]
    s.rw_car, s.rw_side = root, "RIGHT"
    for job in ("OPEN", "CLOSE"):
        s.rw_job = job
        assert bpy.ops.fresing.train_work() == {"FINISHED"}
    a = A.active(scene)
    assert len(a.blocks) == 2 and not A.bake(scene, a)["warnings"]
    body = T._nodes(scene, [root])[root.name]["body"]
    _, col = parts._private(body)
    car, = [o for o in col.objects if o.get(parts.MADE)]
    blocks = car.data.shape_keys.key_blocks
    for name in ("Slide-1", "Threshold-1"):
        assert name in blocks
        moved = np.array([q.co[:] for q in blocks[name].data]) - np.array([q.co[:] for q in blocks[0].data])
        mask = np.linalg.norm(moved, axis=1) > .05
        assert mask.any() and all(q.co.y < 0 for i,q in enumerate(blocks[0].data) if mask[i])
        scene.frame_set(A.frame_of(a, s.rw_time))
        assert blocks[name].value > .99
        scene.frame_set(A.frame_of(a, 2*s.rw_time))
        assert blocks[name].value < .01


def test_a_step_survives_updating_its_tool_model(scene, tmp_path):
    from test_model_update import MACHINE, ob, update_model
    from fresing_render.blender import animation as A, rail_work as jobs
    scene.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=MACHINE, quality="draft") == {"FINISHED"}
    root = put(scene, "container_60", 140)
    load = bpy.data.objects.new("Loose load", None)
    scene.collection.objects.link(load)
    tool = ob(scene, "FRAME", "TEST.MACHINE")
    film, b = jobs.add(scene, "UNLOAD", root, tool=tool, cargo=load, time=4., share=.625)
    assert update_model(scene, MACHINE, "TEST.MACHINE") == {"FINISHED"}
    b, = A.active(scene).blocks
    assert (b.kind, b.rw_job, b.rw_time, b.rw_share) == ("RAIL_WORK", "UNLOAD", 4., .625)
    assert jobs.find(scene, b.rw_car) == root and jobs.find(scene, b.rw_cargo) == load
    assert jobs.find(scene, b.rw_tool) == ob(scene, "FRAME", "TEST.MACHINE")


def test_shunt_bakes_separate_editable_steps(scene):
    from fresing_render.blender import animation as A, rail_drive as T, rail_work as jobs, rails
    from fresing_render.core import rail_make as M
    net = N.Net("NL", (N.Track("t1", ((0, 0), (600, 0)), use="side"),))
    net, tracks, _ = M.yard(net, "t1", 300, 2, 170)
    rails.put(scene, net)
    loco = put(scene, "shunter_new", 150, -1)
    wagon = T.cars(scene, T.put(scene, T.ready_cars("FLAT", 1), N.Place("t1", 174, -1)))[0]
    assert jobs.shunt(scene, wagon, tracks[-1], 114.) == 4
    film = A.active(scene)
    assert [b.rw_job for b in film.blocks] == ["COUPLE", "MOVE", "SPLIT", "MOVE"]
    assert not A.bake(scene, film)["warnings"]
    scene.frame_set(A.frame_of(film, film.blocks[-1].start))
    a, b = [x.matrix_world.translation.copy() for x in (loco, wagon)]
    scene.frame_set(scene.frame_end)
    assert (wagon.matrix_world.translation-b).length < .003
    assert (loco.matrix_world.translation-a).length == pytest.approx(4., abs=.02)
    A.clear_keys(scene)
    assert not [o for o in bpy.data.objects if o.name.startswith("ZYard")]


def test_the_button_can_supply_a_loose_box_or_coil(scene):
    from fresing_render.blender import animation as A, rail_drive as T, rail_work as jobs
    s = scene.fresing
    tool = bpy.data.objects.new("Spreader", None)
    scene.collection.objects.link(tool)
    for k, kind in enumerate(("FLAT", "COILS")):
        root = T.cars(scene, T.put(scene, T.ready_cars(kind, 1), N.Place("t1", 125+50*k)))[0]
        s.rw_car, s.rw_job, s.rw_tool, s.rw_cargo = root, "LOAD", tool, None
        assert bpy.ops.fresing.train_work() == {"FINISHED"}
        b = A.active(scene).blocks[-1]
        cargo = jobs.find(scene, b.rw_cargo)
        assert s.rw_cargo == cargo and cargo.type == "MESH"
        assert abs(root.matrix_world.translation.x-cargo.matrix_world.translation.x) < .02
        assert 1.0 < cargo.matrix_world.translation.z < 2.4


def test_parked_wagons_already_in_each_others_way(scene):
    from fresing_render.blender import animation as A, rail_work as jobs
    doors = put(scene, "sliding_four", 120)
    put(scene, "container_60", 124)
    film, _ = jobs.add(scene, "OPEN", doors, side="LEFT")
    warning, = [w for w in A.bake(scene, film)["warnings"] if "each other's way" in w]
    assert "t1" in warning and "0.0 s" in warning


@pytest.mark.parametrize("kind,side", [("metro_mid", 1), ("tram_mid", -1)])
def test_full_car_door_from_inside(scene, kind, side, monkeypatch):
    """The actual keyed body keeps its Full interior and moves both skins of each leaf together."""
    from fresing_render.blender import animation as A, rail_drive as T, rail_work as jobs, rail_work_parts as parts
    from fresing_render.core.vehicles import spec, train_frame
    sp = spec.change(C.vehicle(kind), quality=spec.FULL, body_people="none")
    root, = T.cars(scene, T.put(scene, C.new(sp)["cars"], N.Place("t1", 175)))
    film, _ = jobs.add(scene, "OPEN", root, side="LEFT" if side == 1 else "RIGHT")
    made = []
    original = parts.Part

    def capture(*args):
        part = original(*args)
        made.append(part)
        return part

    monkeypatch.setattr(parts, "Part", capture)
    assert not A.bake(scene, film)["warnings"]
    lay = train_frame.FRAME.layout(sp)
    part, = made
    keys = part.ob.data.shape_keys.key_blocks

    def shift(key):
        co = np.empty_like(part.base, dtype="f4")
        keys[key + str(side)].data.foreach_get("co", co.ravel())
        return co - part.base

    slide, plug = shift("Slide"), shift("Plug")
    inside, outside = set(), set()
    for name, sl, (x, y, _) in part.rows:
        if name.startswith(("ROOM DOOR", "DOOR SIGNAL", "DOOR FLAP")) or side * y < 0:
            assert np.max(np.abs(slide[sl])) < .0001 and np.max(np.abs(plug[sl])) < .0001, name
        elif name.startswith(("ROOM LEAF", "CAR DOOR")):
            centre, width, _ = min(lay.doors(), key=lambda d: abs(d[0] - x - lay.body_x))
            dx = width if width < 1.1 else np.sign(x + lay.body_x - centre) * width / 2
            assert np.allclose(slide[sl], (dx, 0, 0), atol=.0001), name
            assert np.allclose(plug[sl], (0, side * .09, 0), atol=.0001), name
            (inside if name.startswith("ROOM") else outside).add((centre, dx))
    assert inside == outside and len(inside) == sum(1 if w < 1.1 else 2 for _, w, _ in lay.doors())
