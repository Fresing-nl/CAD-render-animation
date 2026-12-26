"""Task 0857a, the independent tester's tries at breaking ball ends (cylinders and rods whose ends are balls).

Everything is measured from the parts' own points (``Pt``: a point drawn in the CAD pose, fixed on a part), never from
the app's marker empties. The last group are the faults found that way."""

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (animation, ball_pick, build, cylinders, joints, logic,  # noqa: E402
                                    ops_cylinders)
from fresing_render.demo_model import geom as G  # noqa: E402

HERE = os.path.dirname(__file__)
MODEL_A = os.path.join(HERE, "data", "test_ball_ends_a.step")
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
TOL = 0.002                         # mm, near the origin
GREY = (0.6, 0.6, 0.6)


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def up():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=str(path), quality="normal") == {"FINISHED"}
    up()
    return bpy.context.scene


def model(tmp_path, *nodes, name="try.step"):
    root = G.Asm("ROOT")
    for n in nodes:
        root.add(n)
    path = str(tmp_path / name)
    G.write_step(root, path)
    return path


def N(sc, name):
    return ball_pick._named(sc, name)


def v(*p):
    return np.array(p, float)


def socket(name, p, r=20.0):
    p, w = np.asarray(p, float), 2 * r
    return G.Part(name, G.cut(G.box(p[0] - w, p[1] - w, p[2] - w, 2 * w, 2 * w, w + r * 0.3), G.sphere(r, p)), GREY)


def rod_shape(a, b, r=20.0):
    a, b = np.asarray(a, float), np.asarray(b, float)
    return G.fuse(G.xform(G.sphere(r), G.on_axis(a, b - a)), G.xform(G.sphere(r), G.on_axis(b, a - b)),
                  G.rod(a, b, 0.45 * r))


def rod(name, a, b):
    return G.Part(name, rod_shape(a, b), GREY)


class Pt:
    """A point drawn at ``mm`` in the CAD pose, fixed on the part ``ob``."""

    def __init__(self, ob, mm):
        self.ob = ob.name
        self.local = np.linalg.inv(np.array(logic.world(ob), float)) @ np.r_[np.asarray(mm, float) / 1000, 1]

    def now(self):
        return (np.array(logic.world(bpy.data.objects[self.ob]), float) @ self.local)[:3]


def gap(a, b):
    return 1000 * float(np.linalg.norm(a.now() - b.now()))


def make_rod(sc, name):
    objs, ends = ball_pick.rod_ends(sc, N(sc, name))
    assert objs is not None, ends
    return cylinders.create_rod(sc, objs, *[(p, on) for p, _r, on in ends], name=name)


def turn(sc, name, degrees):
    joints.set_value(joints.find(sc, name), math.radians(degrees), use_limits=False)
    up()


def said(sc, name):
    c = cylinders.find(sc, name)
    return cylinders.reach_problem(c, cylinders.stroke_now(sc, c))


def places(sc):
    return {o.name: np.array(logic.world(o), float) for o in sc.objects if o.get(build.PROP_KIND) == "part"}


# ---------------------------------------------------------------------------------------------------------------------
# what held
# ---------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("d", [(1, 0, 0), (0, 0, 1), (0, 0, -1), (0, -1, 0)])
def test_every_direction_and_the_way_through_180(tmp_path, d):
    """The rod is drawn along an axis; its far socket goes right round, past exactly opposite, and back the same way."""
    a, b = v(0, 0, 0), 300 * v(*d)
    sc = load(model(tmp_path, socket("FOOT", a), socket("LEVER", b), rod("ROD", a, b)))
    axis = Vector((0, 1, 0)) if abs(d[1]) < 0.5 else Vector((1, 0, 0))
    joints.create(sc, "ROTATE", [N(sc, "LEVER")], Vector((0, 0, 0)), axis, name="J")
    ends = [(Pt(N(sc, "FOOT"), a), Pt(N(sc, "ROD"), a)), (Pt(N(sc, "LEVER"), b), Pt(N(sc, "ROD"), b))]
    make_rod(sc, "ROD")
    cad = places(sc)
    seen = {}
    way = [0, 45, 135, 179, 179.99, 180, 180.01, 181, 270]
    for deg in way + way[::-1]:
        turn(sc, "J", deg)
        M = np.array(logic.world(N(sc, "ROD")), float)
        assert np.isfinite(M).all() and max(gap(*e) for e in ends) < TOL, deg
        assert np.abs(M - seen.setdefault(deg, M)).max() < 1e-5, f"{deg}: another place on the way back"
    assert max(np.abs(cad[k] - m).max() for k, m in places(sc).items()) < 1e-6


def test_three_rods_on_each_other_made_last_first(tmp_path):
    """Rod 2 stands on rod 1, rod 3 on rod 2, made in the wrong order: the first ball of each stays in its socket and
    the second is off by just what the app says; a circle is refused."""
    p = [v(0, 0, 0), v(300, 0, 0), v(150, 0, 100), v(150, 300, 100), v(150, 150, 200), v(400, 150, 250)]

    def lug(k, at, foot):
        return G.fuse(rod_shape(p[2 * k], p[2 * k + 1]), G.rod(foot, at - v(0, 0, 14), 8),
                      G.cut(G.sphere(28, at), G.sphere(20, at), G.box(at[0] - 40, at[1] - 40, at[2] + 6, 80, 80, 40)))
    parts = [socket("FOOT", p[0]), socket("LEVER", p[1]), socket("ARM", p[3]), socket("ARM2", p[5]),
             G.Part("ROD1", lug(0, p[2], v(150, 0, 0)), GREY), G.Part("ROD2", lug(1, p[4], v(150, 150, 100)), GREY),
             G.Part("ROD3", rod_shape(p[4], p[5]), GREY)]
    sc = load(model(tmp_path, *parts))
    for n, c in (("LEVER", (0.3, 0.2, 0)), ("ARM", (0, 0.3, 0.1)), ("ARM2", (0.4, 0, 0.2))):
        joints.create(sc, "ROTATE", [N(sc, n)], Vector(c), Vector((0, 0, 1)), name=n)
    on = {"ROD1": ("FOOT", "LEVER"), "ROD2": ("ROD1", "ARM"), "ROD3": ("ROD2", "ARM2")}
    G_ = {}
    for k, r in enumerate(("ROD1", "ROD2", "ROD3")):
        G_[r] = [(Pt(N(sc, on[r][i]), p[2 * k + i]), Pt(N(sc, r), p[2 * k + i])) for i in (0, 1)]
    cad = places(sc)
    for k, r in reversed(list(enumerate(("ROD1", "ROD2", "ROD3")))):
        cylinders.create_rod(sc, [N(sc, r)], *[(p[2 * k + i] / 1000, N(sc, on[r][i])) for i in (0, 1)], name=r)
    rng = np.random.default_rng(1)
    for _ in range(8):
        for n in ("LEVER", "ARM", "ARM2"):
            joints.set_value(joints.find(sc, n), rng.uniform(-0.3, 0.3), use_limits=False)
        up()
        for r, (first, second) in G_.items():
            c = cylinders.find(sc, r)
            over = 1000 * abs(cylinders.length_now(c) - cylinders.length_cad(c))
            assert gap(*first) < TOL and abs(gap(*second) - over) < TOL, r
    for n in ("LEVER", "ARM", "ARM2"):
        turn(sc, n, 0)
    assert max(np.abs(cad[k] - m).max() for k, m in places(sc).items()) < 1e-6
    with pytest.raises(RuntimeError):
        cylinders.create_rod(sc, [N(sc, "ROD1")], (p[0] / 1000, N(sc, "ROD3")), (p[1] / 1000, N(sc, "LEVER")))


def test_which_balls_are_the_ends_of_an_odd_rod(tmp_path):
    a, b, m = v(0, 0, 0), v(300, 0, 0), v(150, 0, 0)
    feet = [socket("FOOT", a), socket("LEVER", b)]
    one = rod_shape(a, b)

    def ends(shape, *others):
        sc = load(model(tmp_path, *others, G.Part("ROD", shape, GREY)))
        ob, got = ball_pick.rod_ends(sc, N(sc, "ROD"))
        return got if ob is None else sorted(o.get(build.PROP_NAME) for _p, _r, o in got)
    assert ends(G.fuse(one, G.sphere(20, m)), *feet) == ["FOOT", "LEVER"]                    # a free ball in the middle
    handle = G.fuse(one, G.rod(m, m + v(0, 100, 0), 9), G.sphere(20, m + v(0, 100, 0)))
    assert ends(handle, *feet) == ["FOOT", "LEVER"]
    assert "3 balls" in ends(G.fuse(one, G.sphere(20, m)), *feet, socket("CLIP", m))
    assert "Only one ball" in ends(one, feet[0])
    assert "No ball" in ends(one, G.Part("FOOT", G.box(-60, -60, -90, 120, 120, 40), GREY))


def test_on_a_ship_for_twenty_seconds():
    sc = load(MODEL_A)
    ball_pick.set_up_test_model(sc)
    for n, d in (("Tilt sideways", 9), ("Tilt forward", -7), ("Steer", 15)):
        turn(sc, n, d)
    s = sc.fresing
    s.background = "SEA"
    up()
    s.vessel.enabled = True
    up()
    base = np.array(logic.world(N(sc, "BASE")), float)
    moved = 0.0
    for f in (1, 140, 251, 500):
        sc.frame_set(f)
        up()
        moved = max(moved, np.abs(np.array(logic.world(N(sc, "BASE")), float) - base).max())
        assert max(ball_pick.test_errors(sc).values()) < TOL and not any(said(sc, c.name) for c in s.cylinders)
    assert moved > 0.005


# ---------------------------------------------------------------------------------------------------------------------
# faults it found (each failed before its mend)
# ---------------------------------------------------------------------------------------------------------------------

def test_only_the_rod_moves_not_its_neighbours(tmp_path):
    a, b = v(0, 0, 0), v(300, 0, 0)
    asm = G.Asm("STEERING")
    asm.add(rod("TIE", a, b))
    asm.add(G.Part("STEERING CYLINDER", G.tube(30, 20, 200, v(0, 200, 0), (1, 0, 0)), GREY))
    asm.add(G.Part("BRACKET", G.box(0, 300, 0, 300, 40, 40), GREY))
    sc = load(model(tmp_path, asm, socket("KN L", a), socket("KN R", b)))
    joints.create(sc, "ROTATE", [N(sc, "KN L")], Vector((0, 0.2, 0)), Vector((0, 0, 1)), name="L")
    joints.create(sc, "ROTATE", [N(sc, "KN R")], Vector((0.3, 0.2, 0)), Vector((0, 0, 1)), name="R")
    joints.set_follows(sc, joints.find(sc, "R"), "L")
    cad = places(sc)
    make_rod(sc, "TIE")
    turn(sc, "L", 20)
    now = places(sc)
    assert np.abs(now["TIE"] - cad["TIE"]).max() > 0.01
    assert np.abs(now["BRACKET"] - cad["BRACKET"]).max() < 1e-6


def _pin(name, p, side):
    """A pin along Y with a half-round head."""
    head = G.cut(G.sphere(12, p + v(0, side * 40, 0)), G.box_c(p + v(0, side * 10, 0), (80, 60, 80)))
    return G.Part(name, G.fuse(G.cyl(8, 80, p - v(0, 40, 0), (0, 1, 0)), head), GREY)


def _click(ob, centre, r):
    """A click on the round face of radius ``r`` round ``centre`` (mm)."""
    M, c = ob.matrix_world, Vector(centre) / 1000
    q = min(ob.data.polygons, key=lambda q: abs((M @ q.center - c).length - r / 1000)
            + (0 if abs((M @ q.center).y) > 0.043 else 1))
    return ops_cylinders.click_end((ob, q.index, M @ q.center, M.to_3x3() @ q.normal))


def test_a_round_pin_head_is_not_a_ball_joint(tmp_path):
    a, b = v(0, 0, 0), v(600, 0, 100)
    sc = load(model(tmp_path, _pin("PIN A", a, -1), _pin("PIN B", b, 1)))
    first = _click(N(sc, "PIN A"), a + v(0, -40, 0), 12)
    second = _click(N(sc, "PIN B"), b + v(0, 40, 0), 12)
    assert ops_cylinders.ends_of(first, second) != "BALLS"


def test_ends_put_right_measure_the_stroke_again():
    sc = load(MODEL_A)
    ball_pick.set_up_test_model(sc)
    c = cylinders.find(sc, "Cylinder 1")
    right = c.closed_length
    at = [c.frame.matrix_world.translation.copy(), c.pin.matrix_world.translation.copy()]
    cylinders.remove(sc, c)
    refs = (N(sc, "BASE"), N(sc, "PLATFORM"))
    clicks = []
    for p, ob in zip(at, refs):
        M = ob.matrix_world
        q = min(ob.data.polygons, key=lambda q: abs((M @ q.center - p).length - 0.045))
        clicks.append(ops_cylinders.click_end((ob, q.index, M @ q.center, M.to_3x3() @ q.normal)))
    cylinders.create_local(sc, [N(sc, "CYL.1.BARREL")], [N(sc, "CYL.1.ROD")],                 # as before 0857a: on pins
                           *[(k["PINS"], ob) for k, ob in zip(clicks, refs)], name="Cylinder 1")

    class Op:
        def report(self, *_a):
            pass
    job = {"cylinder": "Cylinder 1", "first": clicks[0], "second": clicks[1]}
    assert ops_cylinders.make_ends(bpy.context, Op(), job, "BALLS") == {"FINISHED"}
    up()
    c = cylinders.find(sc, "Cylinder 1")
    assert abs(c.closed_length - right) < 1e-3 and not said(sc, "Cylinder 1")


def _update(sc, tmp_path, edit):
    import make_test_ball_ends as M
    asm = M.model("a")
    edit(asm, M)
    path = str(tmp_path / "changed.step")
    G.write_step(asm, path)
    root = build.model_roots(sc)[0].name
    assert bpy.ops.fresing.import_step(filepath=path, quality="normal", update_root=root) == {"FINISHED"}
    up()
    return bpy.context.scene


def _parts(asm):
    for c in asm.children:
        if isinstance(c.node, G.Asm):
            yield from _parts(c.node)
        else:
            yield c.node


def _part(asm, name):
    return next(p for p in _parts(asm) if p.name == name)


def _tie(asm, M, to):
    p, q = np.array(M.TIE_L, float), np.asarray(to, float)
    _part(asm, "TIE ROD").shape = G.fuse(G.rod(p, q, 12), M._ball(22, p, q - p), M._ball(22, q, p - q))


def _knuckle(asm, M, to):
    old = M.TIE_R
    M.TIE_R = tuple(to)
    try:
        _part(asm, "KNUCKLE.R").shape = _part(M.model("a"), "KNUCKLE.R").shape
    finally:
        M.TIE_R = old


def test_update_a_much_shorter_rod_is_found_or_said(tmp_path):
    sc = load(MODEL_A)
    ball_pick.set_up_test_model(sc)

    def edit(asm, M):
        to = np.array(M.TIE_R, float) + v(0, -300, 0)
        _knuckle(asm, M, to)
        _tie(asm, M, to)
    sc = _update(sc, tmp_path, edit)
    right = abs(cylinders.length_cad(cylinders.find(sc, "Tie rod")) - 0.6) < 1e-3
    assert right or any("Tie rod" in n.text for n in sc.fresing.report_notes)


def test_update_a_socket_that_moved_away_is_said(tmp_path):
    sc = load(MODEL_A)
    ball_pick.set_up_test_model(sc)
    sc = _update(sc, tmp_path, lambda asm, M: _knuckle(asm, M, np.array(M.TIE_R, float) + v(0, -30, 0)))
    assert any("Tie rod" in n.text for n in sc.fresing.report_notes) or said(sc, "Tie rod")


def test_a_short_moment_too_long_is_said_after_a_build():
    sc = load(MODEL_A)
    ball_pick.set_up_test_model(sc)
    j = joints.find(sc, "Tilt forward")
    j.rot_min, j.rot_max = -3, 3
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = "Film", "25", 0.0
    for start, seconds, to in ((0, 1, 0), (33, 0.4, 60), (33.4, 0.4, 0), (59, 1, 0.1)):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.use_from, b.to_angle = "JOINT", j.name, start, seconds, True, math.radians(to)
    warnings = animation.bake(sc, a)["warnings"]
    sc.frame_set(836)
    up()
    assert "too long" in said(sc, "Cylinder 1")
    assert any("Cylinder 1" in w for w in warnings)


def test_a_rod_takes_its_own_nut_out_of_a_shared_assembly(tmp_path):
    a, b = v(0, 0, 0), v(300, 0, 0)
    asm = G.Asm("STEERING")
    asm.add(rod("TIE", a, b))
    asm.add(G.Part("NUT", G.tube(16, 9.1, 12, v(60, 0, 0), (1, 0, 0)), GREY))
    asm.add(rod("OTHER", a + v(0, 90, 0), b + v(0, 90, 0)))                       # its twin beside it, held in nothing
    asm.add(G.Part("MOTOR", G.cyl(25, 100, v(520, 0, 0), (1, 0, 0)), GREY))      # on its line, past its end
    sc = load(model(tmp_path, asm, socket("KN L", a), socket("KN R", b)))
    objs, _ends = ball_pick.rod_ends(sc, N(sc, "TIE"))
    assert [o.get(build.PROP_NAME) for o in objs] == ["TIE", "NUT"]
    c, _notes = make_rod(sc, "TIE")
    assert sorted(o.get(build.PROP_NAME) for o in cylinders.barrel_objs(c)) == ["NUT", "TIE"]


def test_update_a_rod_that_lost_its_ball_is_said(tmp_path):
    sc = load(MODEL_A)
    ball_pick.set_up_test_model(sc)

    def edit(asm, M):
        p, q = np.array(M.TIE_L, float), np.array(M.TIE_R, float)
        _part(asm, "TIE ROD").shape = G.fuse(G.rod(p, q, 12), M._ball(22, p, q - p))
    sc = _update(sc, tmp_path, edit)
    said_ = [n.text for n in sc.fresing.report_notes if "Tie rod" in n.text]
    assert len(said_) == 1 and "no ball found at its end in 'KNUCKLE.R'" in said_[0], said_
