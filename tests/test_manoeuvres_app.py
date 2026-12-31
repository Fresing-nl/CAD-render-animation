"""Task 0843c in the app (Blender as a module): the ready manoeuvres found in the scene, built into the film, and changed afterwards."""

from __future__ import annotations

SECS = 386      # until a run has recorded it (task 1022)

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import sail_scenes as S  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, ops_import  # noqa: E402
from fresing_render.blender import drive as DR  # noqa: E402
from fresing_render.blender import drive_dots as DD  # noqa: E402
from fresing_render.blender import drive_sea as SEA  # noqa: E402
from fresing_render.blender import manoeuvres as MV  # noqa: E402
from fresing_render.blender import vessel_sail as VS  # noqa: E402
from fresing_render.blender import vessel_tow as TOW  # noqa: E402
from fresing_render.core import drive_edit as E  # noqa: E402
from fresing_render.core import manoeuvres as M  # noqa: E402

WATER = 5.15


@pytest.fixture(scope="module", autouse=True)
def app(tmp_path_factory):
    fresing_render.register()
    keep = list(ops_import._ROOT_OVERRIDE)
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("ready") / "cache")]
    yield
    ops_import._ROOT_OVERRIDE[:] = keep
    fresing_render.unregister()


def block(name, lo, hi, round_=False):
    """A quay (a box) or a pile, as something the user added to the scene."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    if round_:
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=(hi[0] - lo[0]) / 2, depth=hi[2] - lo[2], location=tuple((lo + hi) / 2))
    else:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=tuple((lo + hi) / 2), scale=tuple(hi - lo))
    ob = bpy.context.object
    ob.name = name
    ob["fr_prop"] = "test"
    S.update()
    return ob


def scene(ocean="CUSTOM", **kw):
    sc = S.empty()
    a = S.model(**kw)
    S.sea(sc, level=WATER, ocean=ocean)
    return sc, a


def film(sc, it):
    an, b = DR.add_step(sc, it)
    an.fps, an.tail = "25", 1.0
    DR.changed(sc, it)
    info = animation.bake(sc, an)
    S.update()
    return an, b, info


def gap(ob, other):
    """m between two things as Blender shows them now (their points against the other's faces), and whether one is inside the other."""
    from mathutils.bvhtree import BVHTree
    from fresing_render.blender import ground_drag as GD
    dg = bpy.context.evaluated_depsgraph_get()

    def tree(obs):
        P, F = [], []
        for o in obs:
            if o.type != "MESH" or not len(o.data.polygons) or not o.visible_get():
                continue
            me = o.evaluated_get(dg).to_mesh()
            n = len(P)
            P += [o.matrix_world @ v.co for v in me.vertices]
            F += [tuple(n + v for v in p.vertices) for p in me.polygons]
            o.evaluated_get(dg).to_mesh_clear()
        return P, BVHTree.FromPolygons(P, F)
    P, A = tree(GD.members(bpy.context.scene, [ob]).values())
    Q, B = tree([other])
    if A.overlap(B):
        return -1.0
    return min(min(B.find_nearest(p)[3] for p in P), min(A.find_nearest(p)[3] for p in Q))


@pytest.mark.parametrize("deg", [0.0, 35.0])
def test_she_comes_alongside_and_touches_nothing(deg):
    sc, a = scene(x=-120.0, y=50.0, deg=-10.0)
    quay = block("Quay", (-60.0, -30.0, -2.0), (90.0, 0.0, 9.0))
    if deg:
        quay.matrix_world = S.Matrix.Rotation(math.radians(deg), 4, "Z") @ quay.matrix_world
        S.update()
    face = quay.matrix_world.to_3x3().normalized() @ S.Vector((0.0, 1.0, 0.0))
    p = S.Matrix.Rotation(math.radians(deg), 4, "Z") @ S.Vector((10.0, 0.0, 8.0))
    it = MV.alongside(sc, a, np.array(p), np.array(face), 6.0)
    d = DR.read(it)
    assert d.kind == "vessel" and any(q.kind == "drive" for q in d.pieces) and M.touches(d.pieces[-1])["how"] == "side"
    assert not MV.in_the_way(sc, it)
    _a, b, info = film(sc, it)
    S.at(sc, animation.frame_of(_a, b.start) + len(DR.track_of(sc, it, 25.0)) - 1)
    assert 0.0 < gap(a, quay) < 0.12
    t = DR.track_of(sc, it, 25.0)
    assert abs(math.sin(t.heading[-1] - math.radians(deg))) < 1e-3
    assert abs(float(S.Vector((t.x[-1], t.y[-1], 0)).dot(face.cross(S.Vector((0, 0, 1)))) - S.Vector(p).dot(face.cross(S.Vector((0, 0, 1)))))) < 8.0


def test_a_click_on_top_of_the_quay_means_its_side():
    sc, a = scene(x=-120.0, y=50.0)
    block("Quay", (-60.0, -30.0, -2.0), (90.0, 0.0, 9.0))
    it = MV.alongside(sc, a, np.array((0.0, -5.0, 9.0)), np.array((0.0, 0.0, 1.0)), 6.0)
    assert abs(math.remainder(M.touches(DR.read(it).pieces[-1])["heading"], math.pi)) < 1e-3


def test_she_pushes_on_a_pile_and_her_bow_stays_there_in_the_waves():
    sc, a = scene(x=-150.0, y=30.0, ocean="BALTIC")
    pile = block("Pile", (-3.0, -3.0, -5.0), (3.0, 3.0, 20.0), round_=True)
    it = MV.push_on(sc, a, np.array((-3.0, 0.0, 8.0)), np.array((-1.0, 0.0, 0.0)), 20.0)
    assert M.touches(DR.read(it).pieces[-1])["how"] == "bow"
    _a, b, info = film(sc, it)
    tr = DR.track_of(sc, it, 25.0)
    sh = SEA.vessel_of(sc, a)
    push = M.pushing(DR.read(it), tr)
    f = np.nonzero(push >= 1.0)[0] + animation.frame_of(_a, b.start)
    top, L = VS._top(sh), VS.hull(sc, sh).length
    z = {i: next(fc for fc in animation.fcurves(top) if fc.data_path == p and fc.array_index == k) for i, (p, k) in
         {"z": ("location", 2), "p": ("rotation_euler", 1)}.items()} if hasattr(animation, "fcurves") else None
    if z is None:
        from fresing_render.blender import machining
        cs = list(machining._fcurves(top))
        z = {"z": next(c for c in cs if c.data_path == "location" and c.array_index == 2),
             "p": next(c for c in cs if c.data_path == "rotation_euler" and c.array_index == 1)}
    bow = np.array([z["z"].evaluate(q) + z["p"].evaluate(q) * L / 2 for q in f])
    free = np.array([z["z"].evaluate(q) + z["p"].evaluate(q) * L / 2 for q in range(1, int(f[0]) - 200)])
    assert np.ptp(free) > 0.1 and np.ptp(bow) < 0.05, (np.ptp(free), np.ptp(bow))
    S.at(sc, int(f[-1]))
    assert -0.0001 < gap(a, pile) < 0.6 or np.ptp(free) > 0.5


def test_turn_and_hold_have_dots_that_change_them():
    sc, a = scene()
    it = MV.turn(sc, a, math.radians(90.0))
    MV.hold(sc, a, 12.0)
    d = DR.read(it)
    assert [p.kind for p in d.pieces] == ["spin", "wait"] and len(DR.items(sc)) == 1
    ln = DD.line_of(sc, it, True)
    assert {q.id[0] for q in ln.dots} == {"turn", "stand"}
    dot = {q.id[0]: q for q in ln.dots}
    t = DR.track_of(sc, it, 25.0)
    assert math.degrees(t.heading[-1] - t.heading[0]) == pytest.approx(90.0, abs=1.0)
    w = DD.DriveWork(sc, it, ln)
    w.turn(dot["turn"], 2, False)
    w.turn(next(q for q in w.line.dots if q.id[0] == "stand"), 3, False)
    x, y, h = M.places(w.drive)[0][0]
    w.move(next(q for q in w.line.dots if q.id[0] == "turn"), (x + 30 * math.cos(h - 1.0), y + 30 * math.sin(h - 1.0), WATER))
    w.keep(bpy.context)
    d = DR.read(it)
    assert math.degrees(E.turned_by(d.pieces[0])) == pytest.approx(-57.0, abs=1.0) and d.pieces[1].seconds == 15.0
    DR.pick(it, ("turn", 0, 0))
    DR.set_value(sc, it, "angle", 180.0)
    assert DR.value_of(it, "angle") == pytest.approx(180.0)
    DR.pick(it, ("stand", 1, 0))
    DR.set_value(sc, it, "wait", 4.0)
    assert DR.value_of(it, "wait") == 4.0
    more = M.go_on(DR.read(it), [(-100.0, 0.0), (-200.0, 50.0)], DR.model_of(it))
    DR.write(sc, it, more)
    assert [p.kind for p in DR.read(it).pieces] == ["spin", "wait", "drive"]
    film(sc, it)
    w = DD.DriveWork(sc, it, DD.line_of(sc, it, True))
    w.delete(next(q for q in w.line.dots if q.id[0] == "turn"))
    assert [p.kind for p in w.drive.pieces] == ["wait", "drive"]


def test_one_after_the_other_and_away_again():
    sc, a = scene(x=-120.0, y=50.0)
    quay = block("Quay", (-60.0, -30.0, -2.0), (90.0, 0.0, 9.0))
    it = MV.alongside(sc, a, np.array((10.0, 0.0, 8.0)), np.array((0.0, 1.0, 0.0)), 6.0)
    n = len(DR.read(it).pieces)
    MV.hold(sc, a, 5.0)
    assert len(DR.read(it).pieces) == n and DR.read(it).pieces[-1].seconds == pytest.approx(11.0)
    MV.turn(sc, a, math.radians(180.0))                                   # she goes clear of the quay first
    assert not MV.in_the_way(sc, it)
    assert [p.kind for p in DR.read(it).pieces[-2:]] == ["drive", "spin"]
    assert quay.name


def test_the_barge_follows_the_tug_in_the_film():
    sc, a = scene(x=60.0)
    b = S.model()
    b.matrix_world = S.Matrix.Translation((-40.0, 5.0, 0.0))              # (a second model is put beside the first when it comes in)
    S.update()
    it = MV.tow(sc, a, b)
    uid, line = TOW.of(it)
    barge = VS.ship(sc, uid)
    assert barge.kind == "BARGE" and 30.0 < line < 100.0 and it.speed <= TOW.SPEED + 1e-6
    ropes = TOW.lines(sc)
    assert len(ropes) == 1
    an, st, info = film(sc, it)
    assert VS.is_keyed(barge)
    tr = DR.track_of(sc, it, 25.0)
    end = info["frames"]
    S.at(sc, 1)
    was = b.matrix_world.translation.copy()
    far = []
    for f in np.linspace(1, end, 6).astype(int).tolist():
        S.at(sc, f)
        ob = ropes[0].evaluated_get(bpy.context.evaluated_depsgraph_get())
        P = np.array([tuple(ob.matrix_world @ v.co) for v in ob.to_mesh().vertices])
        ob.to_mesh_clear()
        assert np.ptp(P[:, 0]) <= line + 1.0
        far.append((a.matrix_world.translation - b.matrix_world.translation).length)
    assert (b.matrix_world.translation - was).length > 0.5 * float(np.hypot(tr.x[-1] - tr.x[0], tr.y[-1] - tr.y[0]))
    assert max(far) < min(far) + 25.0
    assert not [w for w in SEA.said(sc) if "wake" in w]
    from fresing_render.blender import surroundings
    foam = next(o for o in surroundings.root_object().children if o.get(surroundings.TAG) == "hull_foam")
    S.at(sc, end)
    ob = foam.evaluated_get(bpy.context.evaluated_depsgraph_get())
    P = np.array([tuple(ob.matrix_world @ v.co) for v in ob.to_mesh().vertices])[:, :2]      # the rings of foam went along
    ob.to_mesh_clear()
    for r in (a, b):
        mid = r.matrix_world @ S.Vector((20.0, 0.0, 0.0))
        assert np.hypot(*(P - np.array(mid[:2])).T).min() < 12.0
    assert np.hypot(*(P - np.array((-20.0, 5.0))).T).min() > 60.0
    TOW.let_go(sc, it)
    assert not TOW.lines(sc) and TOW.of(it) is None


def test_the_barge_is_taken_by_the_end_near_the_tug():
    sc, a = scene(x=60.0)
    b = S.model()
    b.matrix_world = S.Matrix.Translation((-20.0, 5.0, 0.0)) @ S.Matrix.Rotation(math.pi, 4, "Z")
    S.update()
    it = MV.tow(sc, a, b)
    uid, line = TOW.of(it)
    assert math.cos(VS.hull(sc, VS.ship(sc, uid)).psi) > 0.9 and line < 90.0          # (120 m from her far end)
    w, why = TOW.way(sc, VS.ship(sc, uid))
    assert w is None or why == ""                                        # (no step yet: nothing is towed in a film)


def test_what_the_mouse_is_on():
    sc, a = scene()
    quay = block("Quay", (-60.0, -60.0, -9.0), (90.0, -30.0, 3.0))
    p, n, ob = MV.hit(sc, a, (0.0, -45.0, 50.0), (0.0, 0.0, -1.0))
    assert ob == quay and p[2] == pytest.approx(3.0) and n[2] == pytest.approx(1.0)
    assert MV.hit(sc, a, (0.0, 80.0, 50.0), (0.0, 0.0, -1.0)) is None                       # (the water, not the seabed under it)
    x, y, _z = VS.hull(sc, SEA.vessel_of(sc, a)).mid if SEA.vessel_of(sc, a) else a.matrix_world.translation
    got = MV.hit(sc, a, (x + 10.0, y, 50.0), (0.0, 0.0, -1.0))
    assert got is None                                                                      # (she herself is looked through)


def test_words_when_it_cannot_be():
    sc, a = scene()
    with pytest.raises(ValueError, match="stands"):
        MV.push_on(sc, a, np.array((200.0, 0.0, 6.0)), np.array((-1.0, 0.0, 0.0)))
    with pytest.raises(ValueError, match="barge"):
        MV.tow(sc, a, a)
