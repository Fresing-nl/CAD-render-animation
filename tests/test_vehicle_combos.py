"""Trailers in the app (task 0884c), in Blender without a window: coupled by one call, the king pin stays on its plate, wheels on the ground and
rolling, hoses clear of the cab, legs up and down, two behind each other, fetched, backed in, steered by hand, driven live, the room it needs –
measured on the parts Blender moves, not on the app's own sums."""

import json
import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import tour  # noqa: E402,F401  (before a file of tour_sets)
from fresing_render.blender import (animation, combo_hoses as CH, combo_room as CR, drive as DR, drive_live as L, joints,  # noqa: E402
                                    logic, ops_vehicle_combos as OPS, vehicle_combos as VC, vehicle_rig as VR, vehicles as V, workspaces)
from fresing_render.blender.tour_sets import trailers as T  # noqa: E402
from fresing_render.core import vehicle_combos as C  # noqa: E402

BEND = [(0, 0), (20, 0), (34, 8), (40, 24), (40, 40)]


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    workspaces.switch(sc, "All functions")
    T.mesh(sc, "floor", [(x, y, 0.0) for x in (-200, 200) for y in (-200, 200)], [(0, 2, 3, 1)], (0.2, 0.2, 0.2))
    return sc


def put(sc, kind, at=(0.0, 0.0), heading=0.0, **choices):
    return V.add(sc, V.SP.new(kind, **choices), (*at, 0.0), heading, parts=True, lights=False)


def tractor(sc, at=(0.0, 0.0), heading=0.0):
    return put(sc, "truck", at, heading, body="tractor")


def pair(sc, kind="semi_curtain", at=(0.0, 0.0), **choices):
    a = tractor(sc, at) if kind.startswith("semi") else put(sc, "van", at, design="van_city") if kind == "trailer_car" else \
        put(sc, "truck", at, body="box", rear=["lamps", "underrun", "drawbar"])
    return a, put(sc, kind, (at[0] - 25.0, at[1]), **choices)


def drives(sc, ob, points=BEND, speed=4.0):
    item = DR.add(sc, ob, points, 0.0)
    item.speed = speed
    return (item, *DR.add_step(sc, item))


def place(ob):
    bpy.context.view_layer.update()
    return np.array(ob.matrix_world, float)


def eye(sc, ob, what):
    """Where the king pin (or eye) or the plate is in the world, on the part that carries it."""
    rig = VC.rig_of(sc, ob)
    at = (VC.hitch if what == "hitch" else VC.coupling)(rig)["at"]
    P = np.array(rig.top.matrix_world @ VR.frame(rig), float) @ [*at, 1.0]
    dolly = VR.spec(rig).get("dolly") if what == "hitch" else None
    if dolly:                                                       # it turns with the drawbar
        part = next(o for o in VR.parts_below(rig.top) if VR._uid(o) in dolly["parts"])
        return np.array(part.matrix_world, float) @ part["test_eye"]
    return P


def mark_eye(sc, ob):
    rig = VC.rig_of(sc, ob)
    dolly = VR.spec(rig).get("dolly")
    if dolly:
        bpy.context.view_layer.update()
        part = next(o for o in VR.parts_below(rig.top) if VR._uid(o) in dolly["parts"])
        P = np.array(rig.top.matrix_world @ VR.frame(rig), float) @ [*VC.hitch(rig)["at"], 1.0]
        part["test_eye"] = list(np.linalg.inv(np.array(part.matrix_world, float)) @ P)


def wheels(sc, ob):
    """{key: (the wheel's part, its middle in that part's coordinates, its radius)}, read as it stands now."""
    from fresing_render.core import vehicle_rig as RIG
    bpy.context.view_layer.update()
    rig = VC.rig_of(sc, ob)
    F = np.array(rig.top.matrix_world @ VR.frame(rig), float)
    parts = {VR._uid(o): o for o in VR.parts_below(rig.top)}
    out = {}
    for i, s, d in RIG.stations(VR.spec(rig)):
        part = parts[d["wheel"]["parts"][0]]
        out[RIG.key(i, s)] = (part, np.linalg.inv(np.array(part.matrix_world, float)) @ F @ [*RIG.centre(d), 1.0], RIG.radius(d))
    return out


KINDS = [("semi_curtain", {}), ("semi_long", {"design": "semi_long_pole"}), ("semi_heavy", {"design": "semi_heavy_flat"}),
         ("trailer_drawbar", {"design": "trailer_turning_flat"}), ("trailer_drawbar", {"design": "trailer_centre_box"}), ("trailer_car", {})]


@pytest.mark.parametrize("kind,choices", KINDS, ids=lambda v: v if isinstance(v, str) else v.get("design", ""))
def test_it_comes_along_on_its_wheels(scene, kind, choices):
    a, b = pair(scene, kind, **choices)
    if kind == "trailer_car":                                       # a van says nothing of a ball: its place is clicked
        VC.set_hang(scene, VC.ready(scene, a), "coupling", C.BALL, (-4.96, 0.0, 0.42))
    VC.ready(scene, b)
    rest = wheels(scene, b)                                         # it stands level, its springs at rest
    c = VC.couple(scene, a, b)
    mark_eye(scene, b)
    home = {o.name: place(o) for o in (a, b)}
    assert np.hypot(*(eye(scene, b, "hitch") - eye(scene, a, "coupling"))[:2]) < 1e-3
    _item, anim, _b = drives(scene, a)
    said = animation.bake(scene, anim)["warnings"]
    assert not [w for w in said if "bends slow" not in w and "turn" not in w], said
    apart, low, spun = 0.0, [], {k: [] for k in rest}
    for f in range(1, scene.frame_end + 1, 6):
        scene.frame_set(f)
        apart = max(apart, float(np.hypot(*(eye(scene, b, "hitch") - eye(scene, a, "coupling"))[:2])))
        for k, (part, mid, r) in rest.items():
            M = np.array(part.matrix_world, float)
            low.append((M @ mid)[2] - r)
            spun[k].append(M[:3, :3])
    assert apart < (8e-3 if VR.spec(VC.rig_of(scene, b)).get("dolly") else 2e-3)       # (the truck leans over the bar's eye)
    assert min(low) > -0.012 and max(low) < 0.05
    assert all(max(np.abs(R - q[0]).max() for R in q) > 0.5 for q in spun.values())       # every wheel rolls
    animation.clear_keys(scene)
    assert max(float(np.abs(place(o) - home[o.name]).max()) for o in (a, b)) < 1e-6
    assert c.on and CH.of(scene, c) is not None


def test_it_steers_by_itself_and_stiff_it_cuts_the_corner(scene):
    a = T.corner(scene)
    animation.bake(scene, a)
    assert "meets a post" in T.check_corner(scene)


def test_the_truck_moved_by_hand_takes_it_along(scene):
    a, b = pair(scene)
    VC.couple(scene, a, b)
    near = np.linalg.inv(place(a)) @ place(b)
    a.matrix_world = Matrix.Translation((7.0, -3.0, 0.0)) @ Matrix.Rotation(0.8, 4, "Z") @ a.matrix_world
    bpy.context.view_layer.update()
    VC.follow(scene)
    assert np.abs(np.linalg.inv(place(a)) @ place(b) - near).max() < 1e-5


def test_legs_and_uncouple(scene):
    a, b = pair(scene)
    c = VC.couple(scene, a, b)
    legs = VR.joint(scene, VC.rig_of(scene, b), "legs")
    up = joints.get_value(legs)
    at = place(b)
    VC.uncouple(scene, c)
    assert joints.get_value(legs) < up - 0.2 and np.abs(place(b) - at).max() < 1e-6
    a.location.x += 20.0
    bpy.context.view_layer.update()
    VC.follow(scene)
    assert np.abs(place(b) - at).max() < 1e-6                       # it stays
    assert not [o for o in scene.objects if o.get(CH.TAG) and o.visible_get()]


def test_what_does_not_fit_is_said_in_words_and_changes_nothing(scene):
    a = put(scene, "van", design="van_city")
    b = put(scene, "semi_curtain", (-20.0, 0.0))
    was = place(b)
    with pytest.raises(RuntimeError) as why:
        VC.couple(scene, a, b)
    assert "'" in str(why.value) and len(str(why.value)) > 20
    assert np.abs(place(b) - was).max() < 1e-9 and not VC.living(scene)
    t, d = tractor(scene, (0.0, 20.0)), put(scene, "semi_flat", (-20.0, 20.0))
    VC.couple(scene, t, b)
    with pytest.raises(RuntimeError, match="already"):
        VC.couple(scene, t, d)


def test_a_road_train(scene):
    a, dolly = pair(scene, "trailer_link")
    semi = put(scene, "semi_curtain", (-60.0, 0.0))
    VC.couple(scene, a, dolly)
    VC.couple(scene, dolly, semi)
    _i, anim, _b = drives(scene, a)
    animation.bake(scene, anim)
    for f in range(1, scene.frame_end + 1, 25):
        scene.frame_set(f)
        for p, t in ((a, dolly), (dolly, semi)):
            assert np.hypot(*(eye(scene, t, "hitch") - eye(scene, p, "coupling"))[:2]) < 2e-3
    with pytest.raises(RuntimeError, match="Two trailers|uncouple"):
        VC.back_in(scene, a, dock=(-80.0, 0.0, 0.0))


def test_hoses_stay_out_of_the_cab(scene):
    """At every fold the hoses keep out of the truck and the trailer (their own thickness apart)."""
    a, b = pair(scene)
    c = VC.couple(scene, a, b)
    for bend in (0.0, 30.0, -60.0, 85.0):
        VC.put(scene, c, [math.radians(bend)])
        VC.follow(scene)
        bpy.context.view_layer.update()
        ob = CH.of(scene, c)
        me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
        P = np.empty(3 * len(me.vertices), np.float32)
        me.vertices.foreach_get("co", P)
        P = np.c_[P.reshape(-1, 3), np.ones(len(P) // 3)] @ np.array(ob.matrix_world, float).T
        assert len(P) > 100
        from mathutils import Vector
        from mathutils.bvhtree import BVHTree
        deep = 0
        for top in (a, b):
            for m, W in VC.meshes(top):
                Q = np.empty(3 * len(m.vertices), np.float32)
                m.vertices.foreach_get("co", Q)
                Q = np.c_[Q.reshape(-1, 3), np.ones(len(Q) // 3)] @ W.T
                if len(m.polygons) < 100 or not ((Q[:, :3].min(0) < P[:, :3].max(0)) & (Q[:, :3].max(0) > P[:, :3].min(0))).all():
                    continue
                tree = BVHTree.FromPolygons(Q[:, :3].tolist(), [tuple(p.vertices) for p in m.polygons])
                for p in P[::29, :3]:
                    hit, n, _i, d = tree.find_nearest(Vector(p), 0.25)
                    if hit is not None and d > 0.03 and all((tree.ray_cast(Vector(p), Vector(v))[0] is not None) for v in
                                                            ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))) \
                            and (Vector(p) - hit).dot(n) < -0.03:
                        deep += 1
        assert deep <= 2, bend


def test_fetch_and_drop(scene):
    a = tractor(scene)
    b = put(scene, "semi_flat", (14.0, -9.0), heading=-0.2)
    stood = place(b)
    item, c = VC.fetch(scene, a, b)
    assert not c.on
    x, y = VC.stands_at(scene, a)[:2]
    then, anim, _b = drives(scene, a, [(x, y), (x + 14 * math.cos(-0.2), y + 14 * math.sin(-0.2)), (x + 34, y - 2)])
    VC.at_end(scene, then, C.PUT, None)
    animation.bake(scene, anim)
    legs = VR.joint(scene, VC.rig_of(scene, b), "legs")
    first = animation.frame_of(anim, anim.blocks[0].duration)
    scene.frame_set(first - 10)
    assert np.abs(np.array(b.matrix_world) - stood).max() < 1e-5
    down = joints.get_value(legs)
    scene.frame_set((first + scene.frame_end) // 2)
    assert np.hypot(*(eye(scene, b, "hitch") - eye(scene, a, "coupling"))[:2]) < 2e-3
    assert joints.get_value(legs) > down + 0.2
    scene.frame_set(scene.frame_end)
    assert joints.get_value(legs) == pytest.approx(down, abs=1e-3)       # put down again
    assert np.linalg.norm(np.array(b.matrix_world)[:3, 3] - stood[:3, 3]) > 15.0


@pytest.mark.parametrize("turn", [0.0, 25.0])
def test_back_in(scene, turn):
    a, b = pair(scene, at=(30.0, 6.0))
    VC.couple(scene, a, b)
    h = math.radians(turn)
    item, why = VC.back_in(scene, a, dock=(-30.0, -6.0, h))
    assert "dock" in why
    animation.bake(scene, animation.active(scene))
    scene.frame_set(scene.frame_end)
    rig = VC.rig_of(scene, b)
    F = np.array(rig.top.matrix_world @ VR.frame(rig), float)
    rear = F @ [VC._ends(scene, rig)[1], 0.0, 0.0, 1.0]
    assert np.hypot(rear[0] + 30.0, rear[1] + 6.0) < 0.35
    assert abs(math.degrees(math.atan2(F[1, 0], F[0, 0])) - turn) < 1.5


def test_a_dock_it_cannot_reach_is_said(scene):
    a, b = pair(scene)
    VC.couple(scene, a, b)
    n = len(DR.items(scene))
    with pytest.raises(RuntimeError) as why:
        VC.back_in(scene, a, dock=(-14.0, 9.0, math.pi / 2))
    assert len(str(why.value)) > 20 and len(DR.items(scene)) == n


def test_steered_by_hand(scene):
    a, b = pair(scene, "semi_heavy", design="semi_heavy_flat")
    VC.ready(scene, b)
    rest = wheels(scene, b)
    c = VC.couple(scene, a, b)
    item, anim, _b = drives(scene, a, [(0, 0), (60, 0)])
    VC.set_hand(scene, item, c, [[2, 0, 0], [4, 12, 0], [8, 12, 0], [10, 0, 0]])
    animation.bake(scene, anim)
    ys = []
    part, mid, _r = rest[max(rest)]
    for f in range(1, scene.frame_end + 1, 10):
        scene.frame_set(f)
        ys.append((np.array(part.matrix_world, float) @ mid)[1])
        assert np.hypot(*(eye(scene, b, "hitch") - eye(scene, a, "coupling"))[:2]) < 2e-3
    assert max(ys) - min(ys) > 0.8


def test_its_points_in_the_panel(scene):
    a, b = pair(scene, "semi_heavy", design="semi_heavy_flat")
    c = VC.couple(scene, a, b)
    item, anim, _b = drives(scene, a, [(0, 0), (60, 0)])
    scene.frame_set(animation.frame_of(anim, 5.0))
    assert bpy.ops.fresing.combo_point(pair=c.name, do="ADD") == {"FINISHED"}
    c.hand_angle = 11.0
    rows = VC.hand_rows(item, c)
    assert len(rows) == 2 and rows[1][0] == pytest.approx(5.0, abs=0.05) and rows[1][1] == pytest.approx(11.0)
    c.hand_time = 7.5
    assert VC.hand_rows(item, c)[1][0] == pytest.approx(7.5) and c.hand_angle == pytest.approx(11.0)
    assert bpy.ops.fresing.combo_point(pair=c.name, do="REMOVE") == {"FINISHED"}
    assert len(VC.hand_rows(item, c)) == 1


def test_driven_live_it_goes_where_the_film_goes(scene):
    a, b = pair(scene, "semi_heavy", design="semi_heavy_flat")
    VC.couple(scene, a, b)
    home = place(a), place(b)
    live = L.Live(scene, a, kind="truck")
    L.drive_with(live, ((3, {"UP"}), (2, {"UP", "LEFT", "E"}), (2, {"UP", "LEFT"}), (1.0, {"UP", "Q", "E"}), (2.5, {"SPACE"})))
    end = place(a), place(b)
    item, _words = live.keep()
    assert max(np.abs(place(a) - home[0]).max(), np.abs(place(b) - home[1]).max()) < 1e-6
    anim, _b = DR.add_step(scene, item)
    animation.bake(scene, anim)
    scene.frame_set(scene.frame_end)
    assert np.abs(np.array(a.matrix_world) - end[0]).max() < 0.03 and np.abs(np.array(b.matrix_world) - end[1]).max() < 0.06


def values(scene, ob) -> dict:
    return {k: float(joints.get_value(j)) for k, j in VR.joints_of(scene, VC.rig_of(scene, ob)).items()}


@pytest.mark.parametrize("real", (True, False))
def test_driven_live_the_trailers_wheels_turn_as_in_the_film(scene, real):
    """Every wheel of the trailer rolls and steers while it is driven, as Build has it; the king pin stays on the truck's springs; Esc and
    keeping leave every joint as it was."""
    a, b = pair(scene, "semi_heavy", design="semi_heavy_flat")
    name = VC.couple(scene, a, b).name
    was = values(scene, b)
    live = L.Live(scene, a, kind="truck", real=real)
    L.drive_with(live, ((3, {"UP"}), (2, {"UP", "LEFT", "E"}), (2, {"UP", "LEFT"}), (1.0, {"DOWN"})))
    sh = live.towed.shown[name]
    A = live.towed._puller()
    pin = (A @ np.r_[VC.coupling(VC.rig_of(scene, a))["at"], 1.0])[:3]
    world = sh.world @ np.array(VR.frame(sh.rig), float)
    assert np.linalg.norm((world @ np.r_[VC.hitch(sh.rig)["at"], 1.0])[:3] - pin) < 1e-3
    got = sh.rolls.now()
    rolls = [k for k in got if k.endswith(".roll")]
    assert rolls and all(abs(got[k] - was[k]) > 5.0 for k in rolls) and abs(got["steer"]) > math.radians(3.0)
    if real:
        assert values(scene, b)[rolls[0]] == pytest.approx(got[rolls[0]], abs=1e-4)
    else:
        assert sh.move.rolled and max(np.abs(M - np.eye(4)).max() for M in sh.move.rolled.values()) > 0.05
    item, _words = live.keep()
    assert values(scene, b) == pytest.approx(was, abs=1e-6)
    anim, _b = DR.add_step(scene, item)
    animation.bake(scene, anim)
    scene.frame_set(scene.frame_end)
    film = values(scene, b)
    off = {k: abs(got[k] - film[k]) for k in got}
    assert max(off[k] / abs(film[k] - was[k]) for k in rolls) < 0.005, off      # (0.5 % of how far each rolled)
    assert math.degrees(off["steer"]) < 0.5 and max(v for k, v in off.items() if k.endswith(".travel")) < 0.01, off


def test_driven_live_no_picture_works_the_steering_limit_out_again(scene, monkeypatch):
    """0.17 s a picture for eight axles that steer when it did: counted, not timed."""
    from fresing_render.core import vehicle_rig as RIG
    a, b = pair(scene, "semi_heavy", design="semi_heavy_flat")
    VC.couple(scene, a, b)
    live = L.Live(scene, a, kind="truck")
    asked, real = [], RIG.largest_steer
    monkeypatch.setattr(RIG, "largest_steer", lambda *q: asked.append(1) or real(*q))
    L.drive_with(live, ((0.5, {"UP", "LEFT", "E"}),))
    live.close()
    assert not asked


def test_driven_live_it_couples_one_that_was_not_on_its_wheels(scene):
    """Backed under a trailer the app puts on its wheels only then: the lists of vehicles and joints grow while the truck's own wheels turn out of
    them. They go on turning, and Esc puts every joint back."""
    a = VC.ready(scene, tractor(scene)).top
    b = put(scene, "semi_curtain", (18.0, 0.0))
    others = [put(scene, "semi_curtain", (0.0, 30.0 + 8.0 * i)) for i in range(2)]
    assert VC.rig_of(scene, b) is None
    F, h = next((F, h) for ob, F, h in VC.hitches(scene) if ob == b)
    a.location.x += float((F @ np.r_[h["at"], 1.0])[0]) - eye(scene, a, "coupling")[0] + 4.0
    place(a)
    was, n = values(scene, a), len(scene.fresing.joints)
    live = L.Live(scene, a, kind="truck", real=True)
    L.drive_with(live, ((7, {"DOWN"}), (2, {"SPACE"})), 1 / 30)
    assert live.towed.events and len(scene.fresing.joints) > n
    for ob in others:                                              # (the lists grow once more: nothing of them may be held)
        VC.ready(scene, ob)
    live.towed._found()
    L.drive_with(live, ((3, {"UP"}),), 1 / 30)
    now, roll = values(scene, a), [k for k in was if k.endswith(".roll")]
    assert all(now[k] == pytest.approx(live.wheels.now()[k], abs=1e-4) for k in roll)
    assert all(abs(v) > 0.5 for k, v in values(scene, live.towed.shown[live.towed.names[0]].ob).items() if k.endswith(".roll"))
    live.close()
    assert values(scene, a) == pytest.approx(was, abs=1e-6)


def test_driven_live_esc_puts_all_back(scene):
    a, b = pair(scene)
    VC.couple(scene, a, b)
    home, n = (place(a), place(b)), len(DR.items(scene))
    live = L.Live(scene, a, kind="truck")
    L.drive_with(live, ((2, {"UP", "LEFT"}),))
    assert np.abs(place(b) - home[1]).max() > 0.5
    live.close()
    assert max(np.abs(place(a) - home[0]).max(), np.abs(place(b) - home[1]).max()) < 1e-6 and len(DR.items(scene)) == n


def test_the_room_it_needs(scene):
    a, b = pair(scene)
    VC.couple(scene, a, b)
    item = drives(scene, a)[0]
    ob, words = CR.make(scene, item)
    assert "m of room" in words[0] and not CR.old(scene, item)
    T.boxes(scene, "wall", [(33.0, 7.0, 0.0, 0.5, 0.5, 2.5)], (0.5, 0.5, 0.5))
    ob, words = CR.make(scene, item)
    assert "'wall'" in words[-1] and any(p.material_index == 2 for p in ob.data.polygons)
    assert all(p.normal.z > 0.5 for p in ob.data.polygons if p.area > 1e-3)
    item.speed = 2.0
    assert CR.old(scene, item)
    item.name = "Another way"
    assert CR.of(scene, item) is not None                           # it goes by its path's new name
    DR.remove(scene, item)
    assert not [o for o in scene.objects if o.get(CR.TAG)]


def test_the_buttons(scene):
    a, b = pair(scene)
    ops = bpy.ops.fresing
    assert ops.combo_couple(puller=a.name, trailer=b.name) == {"FINISHED"}
    c = VC.living(scene)[0]
    item = drives(scene, a)[0]
    assert ops.combo_room() == {"FINISHED"} and CR.of(scene, item) is not None
    assert ops.combo_room(off=True) == {"FINISHED"} and CR.of(scene, item) is None
    assert ops.combo_at_end(what="PUT") == {"FINISHED"} and VC.events(item)
    assert ops.combo_at_end(what="NONE") == {"FINISHED"} and not VC.events(item)
    assert ops.combo_uncouple(pair=c.name) == {"FINISHED"} and not VC.living(scene)
    assert ops.combo_back_in(puller=a.name, dock=(0, 0, 0)) == {"CANCELLED"}     # nothing hangs behind it: said


def test_a_wall_is_a_dock(scene):
    T.boxes(scene, "hall", [(-5.0, 0.0, 0.0, 10.0, 34.0, 6.5)], (0.5, 0.5, 0.5))
    bpy.context.view_layer.update()
    x, y, h = OPS.wall_at(scene, (30.0, 4.0, 9.0), np.array((-1.0, 0.0, -0.22)), 0.0)
    assert x == pytest.approx(0.05, abs=1e-3) and y == pytest.approx(4.0, abs=1e-3) and h == pytest.approx(0.0, abs=1e-6)
    assert OPS.wall_at(scene, (30.0, 4.0, 9.0), np.array((-0.3, 0.0, -1.0)), 0.0) is None        # the ground is none


def test_it_is_kept_in_the_file(scene, tmp_path):
    a, b = pair(scene)
    VC.couple(scene, a, b)
    names = a.name, b.name
    path = str(tmp_path / "t.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    c = VC.living(sc)[0]
    assert (c.puller.name, c.trailer.name, c.on) == (*names, True)
    drives(sc, c.puller)
    animation.bake(sc, animation.active(sc))
    scene_end = sc.frame_end
    sc.frame_set(scene_end)
    assert np.hypot(*(eye(sc, c.trailer, "hitch") - eye(sc, c.puller, "coupling"))[:2]) < 2e-3


def test_nothing_is_made_while_it_plays(scene):
    a, b = pair(scene)
    VC.couple(scene, a, b)
    animation.bake(scene, drives(scene, a)[1])
    n = [len(getattr(bpy.data, k)) for k in ("objects", "meshes", "materials", "actions", "node_groups")]
    for f in range(1, 200, 9):
        scene.frame_set(f)
    assert n == [len(getattr(bpy.data, k)) for k in ("objects", "meshes", "materials", "actions", "node_groups")]
    assert json.loads(json.dumps(C.read(VC.living(scene)[0].data))) == C.read(VC.living(scene)[0].data)


def test_texts_along_a_path_never_lie_over_each_other():
    from fresing_render.blender import drive_view as V
    assert V.with_room([(0, 0, 50, 13), (30, 5, 50, 13), (60, 0, 50, 13), (0, 13, 50, 13)]) == [0, 2, 3]
    assert V.with_room([]) == []


def test_a_click_meets_the_app_s_own_vehicle_not_its_library_shape(scene):
    """Blender's ray answers with the shape the vehicle is drawn from, wherever that is: the click must find the vehicle that stands there."""
    from mathutils import Vector

    from fresing_render.blender import hover, ops_vehicle_combos as O
    scene = bpy.context.scene
    one = T._vehicle(scene, "semi_heavy", (30.0, -8.0), design="semi_heavy_flat")
    two = T._vehicle(scene, "semi_heavy", (30.0, 8.0), design="semi_heavy_flat")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for y, top in ((-8.0, one), (8.0, two)):
        ob, index, _loc, _n = hover.cast(scene, dg, Vector((26.0, y, 20.0)), Vector((0.0, 0.0, -1.0)), O._own)
        assert index >= 0 and O.top_of(scene, ob) == top
        assert hover.cast(scene, dg, Vector((26.0, y, 20.0)), Vector((0.0, 0.0, -1.0)))[1] < 0          # an axis picker still takes parts only


def test_the_fifth_wheel_rocks_with_the_trailer_over_a_crest(scene):
    """Task 0896b: on a hump the trailer leans another way than the truck; the plate goes with it, and lies flat again on the level."""
    xs = np.arange(-60, 90.1, 1.0)
    z = .9 * np.exp(-((xs - 14.0) / 6.0) ** 2)
    T.mesh(scene, "hump", [(float(x), y, float(h) + .001) for x, h in zip(xs, z) for y in (-6.0, 6.0)], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(len(xs) - 1)], (0.3, 0.3, 0.3))
    a, b = pair(scene)
    VC.couple(scene, a, b)
    _item, anim, _b = drives(scene, a, [(0, 0), (45, 0)])
    animation.bake(scene, anim)
    rig = VC.rig_of(scene, a)
    j, most, seen, off = VR.joint(scene, rig, "plate"), VR.spec(rig)["plate"]["most"], [], 0.0
    for f in range(1, scene.frame_end + 1, 8):
        scene.frame_set(f)
        A, B_ = (place(o)[:3, :3] for o in (a, b))
        up = A.T @ B_[:, 2]
        lean, v = float(np.arctan2(up[0], up[2])), joints.get_value(j)
        seen.append(v)
        off = max(off, abs(np.clip(lean, -most, most) - v))
    assert off < .02 and max(seen) > .04 and min(seen) < -.04, (off, min(seen), max(seen))
    assert abs(seen[-1]) < .02
