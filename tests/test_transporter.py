"""Modular transporters in the project (task 0889c): blender/transporter.py, transporter_ways.py, steps/bed.py. The sums: test_heavy_drive.py."""
import json
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, drive as DR, transporter as T, transporter_example as X, transporter_ways as W,  # noqa: E402
                                    vehicle_pieces as P, vehicles as V)
from fresing_render.core import drive as D, heavy_drive as H  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def wheels_of(scene):
    """(n, 4, 4) of every tyre drawn now: the pairs' pieces whose middle is a wheel's."""
    dg = bpy.context.evaluated_depsgraph_get()
    return np.array([np.array(i.matrix_world) for i in dg.object_instances if i.is_instance and P.PIECE in i.object.original
                     and i.parent is not None and i.parent.original.get(V.PART) == T.WHEELS])


def place(ob):
    bpy.context.view_layer.update()
    return np.array(ob.matrix_world)


def warnings(got):
    return [w for w in got["warnings"]]


def small(scene, **k):
    return T.add(scene, lines=4, **k)


# ------------------------------------------------------------------------------------------- it stands

def test_put_down_it_is_one_object_for_all_wheels(scene):
    it = small(scene)
    kids = [o for o in it.top.children_recursive if o.get(V.PART)]
    assert sorted(o[V.PART] for o in kids) == ["body", "wheels"]
    M = wheels_of(scene)
    m = T.machine(it.top)[1]
    axle = np.abs(M[:, 2, 3] - m.t.r) < 1e-3
    assert axle.sum() == 3 * len(m.places)                              # an axle and two wheels a pair, all on the ground


def test_the_bed_goes_up_and_the_wheels_stay_on_the_ground(scene):
    it = small(scene)
    m = T.machine(it.top)[1]
    bed = T.part_of(it.top, "body")
    for h in (m.t.low, 1.7, m.t.high):
        it.height = h
        assert abs(place(bed)[2, 3] - (h - m.drawn)) < 1e-5
        assert (np.abs(wheels_of(scene)[:, 2, 3] - m.t.r) < 1e-3).sum() == 3 * len(m.places)
    it.height, it.lean_side = 1.5, 2.0
    assert abs(math.degrees(math.asin(place(bed)[2, 1])) - 2.0) < .01
    assert (np.abs(wheels_of(scene)[:, 2, 3] - m.t.r) < 3e-3).sum() == 3 * len(m.places)


def test_a_still_one_can_be_let_drive_and_keeps_its_place(scene):
    root = V.add(scene, V.core.new("spmt", lines=4), (3, 2, 0), .5, "Mine")
    before = place(root)
    text = root[V.TEXT]
    it = T.let_drive(scene, root)
    assert it.top.name == "Mine" and it.top[V.TEXT] == text and np.allclose(place(it.top), before, atol=1e-6)
    with pytest.raises(ValueError):
        T.let_drive(scene, bpy.data.objects.new("x", None))


def test_other_choices_keep_its_place_and_its_load(scene):
    it = small(scene)
    load = X.section(scene, 0, 0, 2.0)
    W.add_loads(scene, it, [load])
    V.change(scene, it.top, lines=6)
    assert len(T.machine(it.top)[1].places) == 12 and T.loads(scene, it) == [load]
    assert (np.abs(wheels_of(scene)[:, 2, 3] - .475) < 1e-3).sum() == 36
    assert len([o for o in bpy.data.objects if T.TABLE in o]) == 1


def test_removed_nothing_is_left(scene):
    n = len(bpy.data.objects), len(bpy.data.meshes)
    it = small(scene)
    T.remove(scene, it)
    left = [o.name for o in bpy.data.objects if T.TABLE in o or V.SHAPE in o or P.PIECE in o or V.TEXT in o]
    assert not left and len(bpy.data.objects) <= n[0] + 1               # (the lamps' eye may stay)
    assert not len(scene.fresing.transporters)


# ------------------------------------------------------------------------------------------- the film

def test_under_the_section_round_a_corner_and_set_down(scene):
    a, it, load = X.yard(scene)
    home = place(load)
    got = animation.bake(scene, a)
    assert not warnings(got)
    m, lay = T.machine(it.top)[1], T.machine(it.top)[0]
    assert T.STATS[it.name]["slide"] < .5 and T.STATS[it.name]["hangs"] < .001
    steps = sorted(a.blocks, key=lambda b: b.start)
    frame = lambda t: animation.frame_of(a, t)                          # noqa: E731
    take, leave = steps[2], steps[5]
    assert (take.bed_load, leave.bed_load) == ("TAKE", "LEAVE")
    scene.frame_set(frame(take.start) + 2)
    assert np.allclose(place(load), home, atol=1e-6)                    # it does not move before the bed touches it
    scene.frame_set(frame(take.start + take.duration))
    assert abs(place(load)[2, 3] - home[2, 3] - .15) < 1e-3
    bed = T.part_of(it.top, "body")
    rel = np.linalg.inv(place(bed)) @ place(load)
    for f in np.linspace(frame(take.start + take.duration), frame(leave.start), 7).astype(int).tolist():
        scene.frame_set(f)
        assert np.allclose(np.linalg.inv(place(bed)) @ place(load), rel, atol=2e-4), f
        assert place(load)[2, 2] > 1 - 1e-6
        M = wheels_of(scene)
        assert (np.abs(M[:, 2, 3] - m.t.r) < 2e-3).sum() == 3 * len(m.places)
    scene.frame_set(scene.frame_end)                                    # it stands on the far stands, the transporter is out from under it
    end = place(load)
    assert abs(end[2, 3] - home[2, 3]) < 1e-3
    assert np.hypot(*(end[:2, 3] - place(it.top)[:2, 3])) > 10
    # Stop: everything stands where it stood
    animation.clear_keys(scene)
    assert np.allclose(place(load), home, atol=1e-6)
    assert T.HOME not in load and T.HOME not in it.top
    assert (np.abs(wheels_of(scene)[:, 2, 3] - m.t.r) < 1e-3).sum() == 3 * len(m.places)
    assert lay.lines_long == 8


def test_the_wheels_roll_as_far_as_they_go(scene):
    it = small(scene)
    m = T.machine(it.top)[1]
    W.go(scene, it, [W.line((m.middle[0], 0), (m.middle[0] + 8, 0))], 0.0)
    a = animation.active(scene)
    animation.bake(scene, a)
    lib = [o for o in T._levels(T.part_of(it.top, T.WHEELS))][0]
    table = T._input(lib.modifiers[0], "Table").value.data
    b = np.zeros(len(table.vertices) * 3, "f4")
    table.attributes["b"].data.foreach_get("vector", b)
    b = b.reshape(scene.frame_end, -1, 3)
    assert np.allclose((b[-1] - b[0])[:, :2] * m.t.r, 8.0, atol=.01)


def test_built_again_it_is_the_same(scene):
    a, it, load = X.quay(scene)

    def film():
        animation.bake(scene, a)
        out = []
        for f in (1, 400, 1000, scene.frame_end):
            scene.frame_set(f)
            out += [place(load), place(it.ship), place(it.ramp), place(T.part_of(it.top, "body"))]
        return np.array(out)
    one = film()
    assert np.allclose(film(), one, atol=1e-6)
    animation.clear_keys(scene)
    assert np.allclose(film(), one, atol=1e-6)


def test_the_barge_goes_down_and_the_load_stays_level(scene):
    a, it, load = X.quay(scene, .12)
    home = place(it.ship)
    assert not warnings(animation.bake(scene, a))
    scene.frame_set(scene.frame_end)
    assert abs(place(it.ship)[2, 3] - home[2, 3] + .12) < .005
    assert X.measure(scene, it, load)["lean"] < .01
    ramp = [v.co.x for v in it.ramp.data.vertices]
    land = np.array([*np.array(it.ramp.data.vertices[int(np.argmin(ramp))].co), 1.0])
    R = place(it.ramp)
    assert np.abs((R @ land)[2] - land[2]) < 1e-3                       # the ramp hinges on the quay
    animation.clear_keys(scene)
    assert np.allclose(place(it.ship), home, atol=1e-6)


def test_two_under_one_tank_keep_their_distance(scene):
    a, it, load = X.long(scene)
    other = scene.fresing.transporters[1]
    assert not warnings(animation.bake(scene, a))
    far = []
    for f in np.linspace(1, scene.frame_end, 12).astype(int).tolist():
        scene.frame_set(f)
        p = [(place(q.top) @ np.array([*T.machine(q.top)[1].middle, 0, 1]))[:3] for q in (it, other)]
        far.append(np.linalg.norm(p[0] - p[1]))
        x = place(load)[:3, 0]
        if f > 500:
            assert (p[0] - p[1])[:2] @ x[:2] / far[-1] > .99999                # the tank lies along the line between them
    assert np.ptp(far) < .03
    assert max(T.STATS[q.name]["slide"] for q in (it, other)) < .5


def test_a_slope_that_is_too_much_is_said_with_the_line_and_the_place(scene):
    X.mesh_object(scene, "Step", [((8, -6, 0), (40, 6, .02))], X._look("c", (.4, .4, .4)))
    r = bpy.data.objects.new("Slope", bpy.data.meshes.new("Slope"))
    r.data.from_pydata([(8, -6, 0), (8, 6, 0), (40, -6, 3.2), (40, 6, 3.2)], [], [(0, 2, 3, 1)])
    scene.collection.objects.link(r)
    it = T.add(scene, lines=12)
    x = T.machine(it.top)[1].middle[0]
    W.go(scene, it, [W.line((x, 0), (28, 0))], 0.0)
    a = animation.active(scene)
    said = " ".join(warnings(animation.bake(scene, a)))
    assert "runs out of stroke at" in said and "line " in said and T.STATS[it.name]["lean"] == 0
    it.may_lean = 8.0
    assert "stroke" not in " ".join(warnings(animation.bake(scene, a)))
    assert 1 < T.STATS[it.name]["lean"] <= 8.0


# ------------------------------------------------------------------------------------------- said in words

def test_what_cannot_be_is_said(scene):
    it = T.add(scene, at=(-14, 0, 0), lines=4)
    with pytest.raises(ValueError, match="no load yet"):
        W.under(scene, it)
    with pytest.raises(ValueError, match="ship"):
        W.aboard(scene, it)
    low = X.section(scene, 10, 0, 1.0)
    W.add_loads(scene, it, [low])
    bpy.context.view_layer.update()
    with pytest.raises(ValueError, match="higher stands"):
        W.under(scene, it)
    assert not any(len(a.blocks) for a in scene.fresing.animations)


def test_a_bed_that_stops_too_low_or_a_load_with_nothing_under_it(scene):
    it = T.add(scene, lines=4, height=1.3)
    load = X.section(scene, T.machine(it.top)[1].middle[0], 0, 1.7)
    W.add_loads(scene, it, [load])
    bpy.context.view_layer.update()
    b = W.bed(scene, it, 1.6, "TAKE")
    a = animation.active(scene)
    assert "100 mm under the load: raise it to 1.70 m or more" in " ".join(warnings(animation.bake(scene, a)))
    b.bed_height = 1.8
    W.bed(scene, it, 1.2, "LEAVE")
    assert "still hangs" in " ".join(warnings(animation.bake(scene, a)))


# ------------------------------------------------------------------------------------------- joined to the drive tool

def test_a_drawn_path_leaves_the_way_it_looks_and_takes_a_program(scene):
    it = small(scene)
    d = DR.add(scene, it.top, [(-2, 0), (15, 6), (30, 6)], z=0.0)
    assert DR.read(d).kind == H.KIND and DR.read(d).pieces[0].start_dir == pytest.approx((1, 0))
    W.set_program(scene, d, 0, "crab")
    W.spot(scene, d, 90)
    t = DR.track_of(scene, d)
    n = int(np.argmax(np.hypot(t.x - 30, t.y - 6) < .01))
    assert np.ptp(t.heading[:n]) < 1e-6 and abs(math.degrees(t.heading[-1] - t.heading[0]) - 90) < .1
    back = D.from_data(json.loads(d.data))
    assert back.pieces[0].extra["program"] == "crab"


def test_buttons_and_panels(scene):
    assert bpy.ops.fresing.transporter_add(lines=4, trains="two") == {"FINISHED"}
    it = T.active(scene)
    load = X.section(scene, 20, 0, 1.62)
    for o in bpy.context.selected_objects:
        o.select_set(False)
    load.children[0].select_set(True)
    assert bpy.ops.fresing.transporter_load() == {"FINISHED"} and T.loads(scene, it) == [load]
    bpy.context.view_layer.update()
    assert bpy.ops.fresing.transporter_way(what="UNDER") == {"FINISHED"}
    assert bpy.ops.fresing.transporter_way(what="LEFT") == {"FINISHED"}
    assert bpy.ops.fresing.transporter_bed() == {"FINISHED"}
    assert bpy.ops.fresing.transporter_program(program="crab") == {"FINISHED"}
    assert bpy.ops.fresing.transporter_spot(angle=1.0) == {"FINISHED"}
    assert bpy.ops.fresing.transporter_unload(index=0) == {"FINISHED"} and not len(it.loads)
    assert bpy.ops.fresing.transporter_remove() == {"FINISHED"} and not len(scene.fresing.transporters)


def test_saved_and_opened_it_plays_the_same(scene, tmp_path):
    a, it, load = X.yard(scene)
    animation.bake(scene, a)
    scene.frame_set(2500)
    want, tyres = place(load), wheels_of(scene)
    path = str(tmp_path / "t.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    s2 = bpy.context.scene
    s2.frame_set(2500)
    it = s2.fresing.transporters[0]
    assert np.allclose(place(T.loads(s2, it)[0]), want, atol=1e-6)
    key = lambda M: M[np.lexsort(M[:, :3, 3].round(3).T)]               # noqa: E731
    assert np.allclose(key(wheels_of(s2)), key(tyres), atol=1e-4)


def test_a_machine_with_joints_and_hoses_rides_along_whole(scene):
    """What moves on the load goes on moving, and its hoses are the same as when the machine stands in the yard."""
    import os

    from fresing_render.blender import build, flex, joints
    model = os.path.join(os.path.dirname(__file__), "data", "test_flex_hoses_a.step")
    assert bpy.ops.fresing.import_step(filepath=model, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    root = build.model_roots(scene)[0]
    flex.set_up_test_hoses(scene)
    it = T.add(scene, at=(0, 0, 0), lines=6, height=1.5)
    m = T.machine(it.top)[1]
    pts = np.concatenate([(np.array(o.matrix_world) @ np.array([[*c, 1.0] for c in o.bound_box]).T).T[:, :3] for o in root.children_recursive if o.type == "MESH"])
    mid = (pts.min(0) + pts.max(0)) / 2
    from mathutils import Matrix
    root.matrix_world = Matrix.Translation((m.middle[0] - mid[0], -mid[1], 1.5 - pts[:, 2].min())) @ root.matrix_world
    bpy.context.view_layer.update()
    W.add_loads(scene, it, [root])
    a = scene.fresing.animations.add()
    a.name = "Rides"
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    W.corner(scene, it, 60.0, 14.0, 3.0, 3.0)                           # (no Bed step: it stands on the bed, so it rides along)
    b = a.blocks.add()
    b.kind, b.joint, b.duration, b.start_rule, b.start = "JOINT", "Luff", 6.0, "WITH", 0.0
    b.target_deg = 10.0
    animation.bake(scene, a)

    def hoses():
        """(n, 3) points of every hose in the machine's own frame, and the arm there."""
        dg = bpy.context.evaluated_depsgraph_get()
        inv, out = np.linalg.inv(np.array(root.matrix_world)), []
        for item in scene.fresing.flex:
            ev = item.part.evaluated_get(dg) if getattr(item, "part", None) else None
            if ev is None or ev.type != "MESH" or not len(ev.data.vertices):
                continue
            co = np.zeros(len(ev.data.vertices) * 3, "f4")
            ev.data.vertices.foreach_get("co", co)
            out.append((np.c_[co.reshape(-1, 3), np.ones(len(co) // 3)] @ (inv @ np.array(ev.matrix_world)).T)[:, :3])
        return out
    last = animation.frame_of(a, 6.0) + 5
    scene.frame_set(last)
    one, there = hoses(), place(root)
    assert one and joints.get_value(joints.find(scene, "Luff")) > .1
    scene.frame_set(scene.frame_end)
    two = hoses()
    assert np.hypot(*(place(root)[:2, 3] - there[:2, 3])) > 5
    for p, q in zip(one, two):
        assert np.abs(p - q).max() < .002                                 # the same shape on the machine, wherever it is


def test_a_load_on_stands_is_not_taken_along(scene):
    it = small(scene, height=1.5)
    load = X.section(scene, T.machine(it.top)[1].middle[0], 0, 1.51)
    X.stands(scene, X._spots(T.machine(it.top)[1].middle[0], 0), 1.51)
    W.add_loads(scene, it, [load])
    bpy.context.view_layer.update()
    home = place(load)
    W.corner(scene, it)
    animation.bake(scene, animation.active(scene))
    scene.frame_set(scene.frame_end)
    assert np.allclose(place(load), home, atol=1e-6)


def test_company_letters_and_logo_stay_when_it_drives(scene):
    """0883k's paint for a company: on the bed of one that drives as on one that only stands there (a transporter has no room for a logo so far: none on both)."""
    from fresing_render.core import vehicles as core
    sp = {**core.new("spmt", seed=1, lines=6), "paint": {"scheme": "company", "kit": "Test", "name": "TEST", "number": "42", "c1": "RAL 2004", "c2": "RAL 5010"}}
    root = V.add(scene, sp)
    logos = lambda r: [o for o in T.lamps._family(r) if V.LOGO in o]  # noqa: E731
    paint = lambda o: {k: tuple(o[k]) for k in o.keys() if k.startswith("fr_v_") and not isinstance(o[k], (int, float, str))}  # noqa: E731
    before, n = paint(V._own_objects(root)[0]), len(logos(root))
    it = T.let_drive(scene, root)
    for o in V._own_objects(it.top):
        got = paint(o)
        assert set(got) == set(before) and all(np.allclose(got[k], before[k]) for k in before)
    assert len(logos(it.top)) == n
    T.change(scene, it.top, lines=8)
    assert len(logos(it.top)) == n and V.spec(it.top)["paint"]["kit"] == "Test"


def drawn(ob):
    """[(library shape, 4 x 4)] of what Blender draws of ``ob`` now."""
    dg = bpy.context.evaluated_depsgraph_get()
    return [(i.object.original, np.array(i.matrix_world)) for i in dg.object_instances if i.is_instance and P.PIECE in i.object.original
            and i.parent is not None and i.parent.original == ob]


def test_a_standing_one_with_turned_wheels_is_solid_where_it_is_drawn(scene):
    """0884c's trucks and trailers ask ``vehicles.solid`` what is in the way: a turned pair is a row with its turn."""
    from fresing_render.core import vehicles as core
    root = V.add(scene, core.new("spmt", seed=1, lines=4, wheels="left"), at=(3, 2, 0))
    W = place(root)
    lib = {o[P.PIECE]: o for o in bpy.data.objects if P.PIECE in o}
    assert any(len(row) == 5 for o in bpy.data.objects if P.ROWS in o for row in json.loads(o[P.ROWS])), "no turned row: the test looks at nothing"
    want, got = drawn(root), V.solid(root, ("near",)) + V.solid(root, ("light",))
    assert want and lib
    for shape, M in want:
        assert any(s == shape and np.allclose(W @ m, M, atol=1e-3) for s, m in got), shape.name
        assert V.met(scene, shape, M) == root


def test_one_that_drives_is_in_the_way_and_can_be_picked(scene):
    from mathutils import Vector
    from fresing_render.blender import ground_drag as GD, vehicle_combos as VC
    it = small(scene)
    place(it.top)
    bed, wheels = T.part_of(it.top, "body"), T.part_of(it.top, T.WHEELS)
    high = T.machine(it.top)[0].height
    assert [o for o, _M in V.solid(bed) + V.solid(wheels)] == [bed, wheels]
    tops = np.vstack([(M @ np.c_[np.array([v.co for v in me.vertices]), np.ones(len(me.vertices))].T).T for me, M in VC.meshes(it.top)])
    assert abs(tops[:, 2].min()) < .001 and tops[:, 2].max() >= high - .01
    x, y = tops[:, :2].mean(axis=0)
    down = GD.Ground(scene, set()).ray(Vector((x, y + .6, 9.0)), Vector((0, 0, -1)))
    assert down is not None and abs(down - high) < .05             # a load stands on its bed, not on the floor under it
    for ob in (bed, wheels):
        for shape, M in drawn(ob):
            assert V.met(scene, shape, M) == bed, (ob.name, shape.name)
