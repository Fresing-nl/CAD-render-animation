"""Use this set-up on… (task 0835c) by someone who did not write it: small invented machines, twins at random places, and
what each joint must do worked out from surface speeds – never from ``core/same_way.py``. What was found wrong:
``breaker/wrong_cases.py`` of the independent test."""

import contextlib
import io
import math

import numpy as np
import pytest

from fresing_render.core import same_way as SW

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, joints, logic, paths, same_setup, workspaces  # noqa: E402
from fresing_render.demo_model import geom as G  # noqa: E402

GREY, STEEL, BLUE = (0.4, 0.4, 0.4), (0.6, 0.6, 0.65), (0.1, 0.3, 0.6)
X, Y, Z = np.eye(3)
R, ROPE = 0.1, 0.02


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


# ---------------------------------------------------------------------------------------------------------------------
# plain mechanics
# ---------------------------------------------------------------------------------------------------------------------

def rot(axis, t):
    a = np.asarray(axis, dtype=float)
    a = a / np.linalg.norm(a)
    K = np.cross(np.eye(3), a)
    return np.eye(3) + math.sin(t) * K + (1.0 - math.cos(t)) * K @ K


def mat(M=None, move=(0.0, 0.0, 0.0)):
    T = np.eye(4)
    if M is not None:
        T[:3, :3] = M
    T[:3, 3] = move
    return T


def frame(a, n):
    return np.stack([a, n, np.cross(a, n)], axis=1)


def place(c0, F0, c1, F1):
    """The placement that carries the point c0 with the frame F0 onto c1 with F1."""
    M = F1 @ F0.T
    return mat(M, np.asarray(c1) - M @ np.asarray(c0))


def rolls(v, a, n, r=R):
    """rad per unit of the leader: a roller about ``a``, touched on its side ``n`` by a surface that moves with ``v``."""
    return float(np.dot(v, np.cross(a, n))) / r


def round_line(rng, reach=2.0):
    """(centre, axis, side) of a roller that touches a rope along X anywhere round it, either way round."""
    th = rng.uniform(0.0, 2.0 * math.pi)
    n = -np.array([0.0, math.cos(th), math.sin(th)])
    a = np.cross(X, n) * rng.choice([-1.0, 1.0])
    return -n * (R + ROPE) + X * rng.uniform(-reach, reach), a, n


def test_hundreds_of_rollers_round_a_line():
    """The twin over, under, beside the line, reversed, its stand turned about its own axis: always the rolling way."""
    rng = np.random.default_rng(835)
    c0 = -Z * (R + ROPE)
    k = rolls(X, Y, Z)
    for rope in (None, ROPE):
        for _ in range(300):
            c, a, n = round_line(rng)
            T = place(c0, frame(Y, Z), c, frame(a, rot(a, rng.uniform(0.0, 6.28)) @ n))
            sign, scale = SW.way(T, "SLIDE", (0 * X, X), (0 * X, X), "ROTATE", (c0, Y), (c0, R, 0.2), k, rope)
            assert sign * scale * k == pytest.approx(rolls(X, a, n), abs=1e-6)


def test_hundreds_of_supports_under_a_disc_and_racks_round_a_pinion():
    rng = np.random.default_rng(836)
    c0 = 2.0 * X - R * Z
    k = rolls(np.cross(Z, c0), X, Z)
    for _ in range(300):
        az, d = rng.uniform(0.0, 6.28), rng.uniform(0.6, 5.0)
        e = np.array([math.cos(az), math.sin(az), 0.0])
        a = e * rng.choice([-1.0, 1.0])
        T = place(c0, frame(X, Z), e * d - R * Z, frame(a, Z))
        sign, scale = SW.way(T, "ROTATE", (0 * X, Z), (0 * X, Z), "ROTATE", (c0, X), (c0, R, 0.15), k)
        assert sign * scale * k == pytest.approx(rolls(np.cross(Z, e * d), a, Z), rel=1e-6)
        # a rack anywhere round a pinion of 0.1 m, either way up
        b = np.cross(Z, e) * rng.choice([-1.0, 1.0])
        T = place(X * 0.1, frame(Y, -X), e * 0.1 + Z * rng.uniform(-0.1, 0.1), frame(b, -e))
        sign, scale = SW.way(T, "ROTATE", (0 * X, Z), (0 * X, Z), "SLIDE", (X * 0.1, Y), None, 0.1)
        assert sign * scale * 0.1 == pytest.approx(float(np.cross(Z, e * 0.1) @ b), abs=1e-9)


# ---------------------------------------------------------------------------------------------------------------------
# in Blender: move the leader, measure the parts
# ---------------------------------------------------------------------------------------------------------------------

def _open(root, folder):
    path = folder / "model.step"
    G.write_step(root, str(path))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    with contextlib.redirect_stdout(io.StringIO()):
        assert bpy.ops.fresing.import_step(filepath=str(path), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


def _update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def _asm(scene, instance):
    return next(o for o in scene.objects if o.get(build.PROP_INSTANCE) == instance)


def _named(scene, name):
    return next(o for o in scene.objects if o.get(build.PROP_NAME) == name)


def _part(scene, instance, name):
    return next(o for o in logic.cached_tree(scene).descendants(_asm(scene, instance)) if o.get(build.PROP_NAME) == name)


def _joint(scene, kind, objs, at, axis, name, follows="", **kw):
    joints.create(scene, kind, objs, Vector(at), Vector(axis), name=name)
    if follows:
        joints.set_follows(scene, joints.find(scene, name), follows, **kw)
    return joints.find(scene, name)


def _apply(scene, instance="SRC"):
    src = _asm(scene, instance)
    found = same_setup.find(scene, src)
    return found, same_setup.apply(scene, src, [d["name"] for d in found["same"]])


def _speeds(scene, leader, obs, points, step=1e-3):
    """{key: velocity of the material at points[key]} per unit of the leader."""
    j = joints.find(scene, leader)
    v0 = joints.get_value(j)
    _update()
    before = {k: o.matrix_world.copy() for k, o in obs.items()}
    joints.set_value(j, v0 + step, use_limits=False)
    _update()
    out = {}
    for k, o in obs.items():
        D = np.array(o.matrix_world @ before[k].inverted())
        p = np.asarray(points[k], dtype=float)
        out[k] = (D[:3, :3] @ p + D[:3, 3] - p) / step
    joints.set_value(j, v0, use_limits=False)
    _update()
    return out


def test_rollers_round_a_line_in_a_turned_parent_with_the_leader_away_from_zero(tmp_path):
    rng = np.random.default_rng(11)
    twins = {"SRC": (-Z * (R + ROPE), Y, Z)}
    for k in range(20):
        twins[f"TWIN {k}"] = round_line(rng)
    root, sec, a = G.Asm("TOP"), G.Asm("SECTION"), G.Asm("GUIDE.ASM")
    sec.add(G.Part("LINE", G.cyl(20, 6000, (-3000, 0, 0), (1, 0, 0)), GREY))
    a.add(G.Part("STAND", G.box(-150, -250, -400, 300, 500, 30), BLUE))
    a.add(G.Part("ROLLER", G.cyl(100, 400, (0, -200, 0), (0, 1, 0)), STEEL))
    for n, (c, ax, side) in twins.items():
        ph = 0.0 if n == "SRC" else rng.uniform(0.0, 6.28)
        sec.add(a, place(0 * X, frame(Y, Z), c * 1000.0, frame(ax, rot(ax, ph) @ side)), instance=n)
    P, at = rot((1, 2, 0.5), 0.9), np.array([0.3, -0.2, 0.9])
    root.add(sec, mat(P, at * 1000.0), instance="SECTION 1")
    scene = _open(root, tmp_path)
    c, ax, side = twins["SRC"]
    _joint(scene, "SLIDE", [_named(scene, "LINE")], at, P @ X, "Line")
    _joint(scene, "ROTATE", [_part(scene, "SRC", "ROLLER")], P @ c + at, P @ ax, "Roll", "Line",
           ratio=math.degrees(rolls(X, ax, side)) / 1000.0)
    joints.set_value(joints.find(scene, "Line"), 0.7, use_limits=False)
    _found, r = _apply(scene)
    assert r["joints"] == 20 and not r["asked"] and not r["unsure"]
    assert joints.get_value(joints.find(scene, "Line")) == pytest.approx(0.7)
    touch = {n: P @ (c + side * R) + at for n, (c, _a, side) in twins.items()}
    v = _speeds(scene, "Line", {n: _part(scene, n, "ROLLER") for n in twins}, touch)
    for n, (_c, ax, side) in twins.items():
        e = np.cross(ax, side)
        assert float(P.T @ v[n] @ e) == pytest.approx(float(X @ e), abs=0.01), n


def test_nuts_on_a_screw_go_along_it_and_their_limits_with_them(tmp_path):
    """A negative ratio, an offset, limits: however the nut stands on its screw it goes the way the thread drives it."""
    at = {"ALONG": mat(None, (1000, 0, 0)), "REVERSED": mat(rot(Z, math.pi), (2500, 0, 0)),
          "UNDER": mat(rot(X, math.pi), (1300, 0, 0)), "BOTH": mat(rot(Y, math.pi), (800, 0, 0)),
          "SKEW": mat(rot(X, 0.65), (1900, 0, 0))}
    root, a = G.Asm("TOP"), G.Asm("NUT.ASM")
    root.add(G.Part("SCREW", G.cyl(20, 3000, (0, 0, 0), (1, 0, 0)), GREY))
    a.add(G.Part("NUT", G.box(100, -50, -50, 100, 100, 120), STEEL))
    a.add(G.Part("PAD", G.box(100, -50, 70, 30, 60, 30), BLUE))
    root.add(a, instance="SRC")
    for n, m in at.items():
        root.add(a, m, instance=n)
    scene = _open(root, tmp_path)
    _joint(scene, "ROTATE", [_named(scene, "SCREW")], (0, 0, 0), X, "Screw")
    j = _joint(scene, "SLIDE", [_asm(scene, "SRC")], (0.1, 0, 0), -X, "Nut", "Screw", ratio=-10.0, offset_value=0.02)
    j.use_limits, j.slide_min, j.slide_max = True, -0.1, 0.3
    _found, r = _apply(scene)
    assert r["joints"] == 5 and not r["asked"] and not r["unsure"]
    v = _speeds(scene, "Screw", {n: _asm(scene, n) for n in at}, {n: 0 * X for n in at}, step=1.0)
    for n in at:
        assert v[n] == pytest.approx(X * 0.010 / (2.0 * math.pi), abs=2e-6), n
        c = joints.find(scene, f"Nut ({n})")
        turned = n in ("REVERSED", "BOTH")
        assert (c.slide_min, c.slide_max) == pytest.approx((-0.26, 0.14) if turned else (-0.1, 0.3), abs=1e-6), n


def test_a_lever_on_a_sliding_rod_and_one_it_cannot_know(tmp_path):
    at = {"ALONG": mat(None, (1000, 0, 0)), "TURNED OVER": mat(rot(X, math.pi), (500, 0, 0)),
          "REVERSED": mat(rot(Z, math.pi), (-600, 0, 0)), "BESIDE": mat(rot(X, math.pi / 2), (-1500, 0, 0))}
    root, a = G.Asm("TOP"), G.Asm("LEVER.ASM")
    root.add(G.Part("ROD", G.cyl(15, 6000, (-3000, 0, 0), (1, 0, 0)), GREY))
    a.add(G.Part("LEVER", G.box(-15, -30, -340, 30, 15, 360), STEEL))
    a.add(G.Part("FOOT", G.box(-60, -80, -400, 120, 50, 60), BLUE))
    root.add(a, instance="SRC")
    for n, m in dict(at, LIFTED=mat(None, (2000, 0, 600))).items():
        root.add(a, m, instance=n)
    scene = _open(root, tmp_path)
    _joint(scene, "SLIDE", [_named(scene, "ROD")], (0, 0, 0), X, "Rod")
    _joint(scene, "ROTATE", [_part(scene, "SRC", "LEVER")], (0, 0, -0.3), Y, "Lever", "Rod",
           ratio=math.degrees(1.0 / 300.0))
    _found, r = _apply(scene)
    assert r["asked"] == ["Lever (LIFTED)"]             # it stands over the rod the same way up: said
    v = _speeds(scene, "Rod", {n: _part(scene, n, "LEVER") for n in at}, {n: m[:3, 3] / 1000.0 for n, m in at.items()})
    for n in at:                                        # the end on the rod goes with the rod
        assert v[n][0] == pytest.approx(1.0, abs=0.01), n


def test_rollers_on_a_cable_that_comes_back(tmp_path):
    """A real cable of the app: out along +X, half a turn, back 1 m lower. A roller only moved down turns the other way."""
    d0 = R + ROPE + 0.012                               # (a little off the cable, so that it stays the user's own roller)
    A, B = np.array([-2.0, 0.0, 0.0]), np.array([-2.0, 0.0, -1.0])
    # a point of the cable, its direction there, the roller's axis, its side to the cable, its stand's turn
    twins = {"SRC": (A, X, Y, Z, 0.0), "LIFTED OVER": (A - 0.6 * X, X, Y, -Z, math.pi),
             "TURNED OVER": (A + 0.6 * X, X, -Y, -Z, 0.0), "REVERSED": (A + 1.2 * X, X, -Y, Z, 0.0),
             "MOVED DOWN": (B, -X, Y, Z, 0.0), "DOWN, REVERSED": (B + 0.6 * X, -X, -Y, Z, 0.0),
             "DOWN, LIFTED OVER": (B + 1.2 * X, -X, Y, -Z, math.pi),
             "ROUND THE BEND": (np.array([0.5, 0.0, -0.5]), -Z, Y, -X, 0.4)}
    root, a = G.Asm("TOP"), G.Asm("GUIDE.ASM")
    root.add(G.Part("CABLE", G.fuse(G.cyl(20, 4000, (-4000, 0, 0), (1, 0, 0)),
                                    G.torus_piece((0, 0, -500), (0, 1, 0), (0, 0, 0), math.pi, 20),
                                    G.cyl(20, 4000, (-4000, 0, -1000), (1, 0, 0))), GREY))
    a.add(G.Part("ROLLER", G.cyl(100, 300, (0, -150, 0), (0, 1, 0)), STEEL))
    a.add(G.Part("AXLE", G.cyl(12, 900, (0, -450, 0), (0, 1, 0)), GREY))
    a.add(G.Part("FOOT", G.box(-60, -450, -60, 120, 20, 160), BLUE))
    for n, (q, _d, ax, side, ph) in twins.items():
        root.add(a, place(0 * X, frame(Y, Z), (q - side * d0) * 1000.0, frame(ax, rot(ax, ph) @ side)), instance=n)
    scene = _open(root, tmp_path)
    item = paths.add_cable(scene, "Rope")
    paths.read_cad(scene, item, _named(scene, "CABLE"))
    item = paths.find(scene, "Rope")
    lead = item.joint
    _update()
    out = 1.0 if paths.shape_now(scene, item)[0][2] > -0.5 else -1.0      # which end it pays out from
    q, d, ax, side, _ph = twins["SRC"]
    _joint(scene, "ROTATE", [_part(scene, "SRC", "ROLLER")], q - side * d0, ax, "Roll", lead,
           ratio=math.degrees(rolls(d * out, ax, side)) / 1000.0)
    _found, r = _apply(scene)
    assert r["joints"] == len(twins) - 1 and not r["asked"]
    v = _speeds(scene, lead, {n: _part(scene, n, "ROLLER") for n in twins},
                {n: q - side * (d0 - R) for n, (q, _d, _a, side, _p) in twins.items()})
    for n, (_q, d, ax, side, _ph) in twins.items():
        e = np.cross(ax, side)
        assert float(v[n] @ e) == pytest.approx(out * float(d @ e), abs=0.02), n


# ---------------------------------------------------------------------------------------------------------------------
# the state the project is in when it is pressed; there and back
# ---------------------------------------------------------------------------------------------------------------------

def _cage(folder):
    root, car, a = G.Asm("TOP"), G.Asm("CARRIAGE"), G.Asm("GUIDE.ASM")
    root.add(G.Part("CABLE", G.cyl(20, 5000, (-1500, 0, 0), (1, 0, 0)), GREY))
    car.add(G.Part("PLATE", G.box(-300, -300, -500, 3000, 600, 30), GREY))
    a.add(G.Part("STAND", G.box(-200, -250, -400, 400, 500, 30), BLUE))
    a.add(G.Part("ROLLER", G.cyl(100, 400, (0, -200, -120), (0, 1, 0)), STEEL))
    a.add(G.Part("FLAG", G.box(-10, 230, -300, 20, 10, 300), STEEL))
    car.add(a, instance="SRC")
    car.add(a, mat(rot(X, math.pi), (700, 0, 0)), instance="OVER")
    car.add(a, mat(rot(Z, math.pi), (1400, 0, 0)), instance="BACK")
    root.add(car, instance="CARRIAGE 1")
    root.add(a, mat(rot(X, 1.1), (2100, 0, 0)), instance="SIDE")
    scene = _open(root, folder)
    _joint(scene, "SLIDE", [_named(scene, "CABLE")], (0, 0, 0), X, "Cable")
    _joint(scene, "SLIDE", [_asm(scene, "CARRIAGE 1")], (0, 0, -0.5), Y, "Carriage")
    j = _joint(scene, "ROTATE", [_part(scene, "SRC", "ROLLER")], (0, 0, -0.12), Y, "Roller", "Cable",
               ratio=math.degrees(0.01), offset_value=0.35)
    j.use_limits, j.rot_min, j.rot_max = True, -0.2, 1.5
    j = _joint(scene, "SLIDE", [_part(scene, "SRC", "FLAG")], (0, 0.24, 0), Z, "Flag", "Roller", ratio=5.0)
    j.use_limits, j.slide_min, j.slide_max = True, -0.0005, 0.003
    return scene


def _all_of(scene):
    for n in ("Cable", "Carriage"):
        joints.set_value(joints.find(scene, n), 0.0, use_limits=False)
    _update()
    out = {}
    for j in scene.fresing.joints:
        nums = [j.couple_ratio, j.rot_min, j.rot_max, j.slide_min, j.slide_max, joints.offset(j), joints.get_value(j)]
        out[j.name] = np.concatenate([np.array(j.frame.matrix_world).ravel(), nums])
    for o in scene.objects:
        if o.get(build.PROP_KIND) in build.MODEL_KINDS:
            out["part " + o.name] = np.array(o.matrix_world).ravel()
    return out


def _alike(a, b):
    assert set(a) == set(b)
    for n in a:
        assert np.abs(a[n] - b[n]).max() < 2e-5, n


def test_moved_joints_and_a_twin_moved_by_hand_change_nothing(tmp_path):
    scene = _cage(tmp_path)
    _apply(scene)
    plain = _all_of(scene)
    scene = _cage(tmp_path)
    joints.set_value(joints.find(scene, "Cable"), 0.8, use_limits=False)
    joints.set_value(joints.find(scene, "Carriage"), 0.4, use_limits=False)
    back = _asm(scene, "BACK")
    was = back.matrix_basis.copy()
    back.matrix_basis = Matrix.Translation((0.1, 0.2, 0.3)) @ Matrix.Rotation(0.4, 4, "Y") @ was
    _update()
    _apply(scene)
    assert joints.get_value(joints.find(scene, "Carriage")) == pytest.approx(0.4)
    back.matrix_basis = was
    _alike(plain, _all_of(scene))
    # there and back: the source's own set-up taken off, the turned-round twin's put on it
    scene = _cage(tmp_path)
    same_setup.apply(scene, _asm(scene, "SRC"), [_asm(scene, "BACK").name])
    for n in ("Flag", "Roller"):
        joints.remove(scene, joints.find(scene, n))
    same_setup.apply(scene, _asm(scene, "BACK"), [_asm(scene, n).name for n in ("SRC", "OVER", "SIDE")])
    got = {n.replace(" (SRC)", ""): v for n, v in _all_of(scene).items()}
    _alike(plain, got)


# ---------------------------------------------------------------------------------------------------------------------
# nearly the same
# ---------------------------------------------------------------------------------------------------------------------

def _unit(hole=(60.0, 20.0), size=0.0, chamfer=0.0, pin=0.0, at=(0.0, 0.0, 0.0)):
    x, y, z = at
    b = G.cut(G.box(x - 100, y - 50, z, 200 + size, 100, 40), G.cyl(10, 60, (x + hole[0], y + hole[1], z - 10)))
    if chamfer:
        b = G.cut(b, G.box(x + 100 - chamfer, y - 60, z + 40 - chamfer, 50, 120, 50))
    a = G.Asm("UNIT.ASM")
    a.add(G.Part("BLOCK", b, BLUE), G.T(-x, -y, -z))
    a.add(G.Part("PIN", G.cyl(8, 60, (0, 0, 40)), STEEL), G.T(pin - 40, 0, 0))
    return a


def test_nearly_the_same_and_mirrored_by_the_matrix(tmp_path):
    units = {"SRC": _unit(), "TWIN": _unit(), "HOLE 0.05": _unit((60.05, 20)), "HOLE 0.5": _unit((60.5, 20)),
             "HOLE ELSEWHERE": _unit((30, 20)), "SIZE 0.05": _unit(size=0.05), "SIZE 0.5": _unit(size=0.5),
             "CHAMFER": _unit(chamfer=3.0), "PIN 2": _unit(pin=2.0), "MIRRORED": _unit((60, -20)),
             "OTHER ORIGIN": _unit(at=(37, 11, 5)), "FLIPPED": _unit(), "FLIPPED BLOCK": _unit()}
    root = G.Asm("TOP")
    root.add(G.Part("PLATE", G.box(-500, -500, -60, 9000, 1000, 20), GREY))
    for k, (n, a) in enumerate(units.items()):
        root.add(a, mat(rot(Z, 0.5 * k), (500 * k, 0, 0)), instance=n)
    scene = _open(root, tmp_path)
    build.ensure_bases(scene)
    flip = Matrix.Diagonal((1.0, -1.0, 1.0, 1.0))        # (a STEP file cannot hold this one: set as the CAD place)

    def mirror(ob):
        m = ob.matrix_basis @ flip
        build.set_mat(ob, build.PROP_CAD_BASIS, m)
        build.set_mat(ob, build.PROP_REST_BASIS, m)
        ob.matrix_basis = m
    mirror(_asm(scene, "FLIPPED"))
    mirror(_part(scene, "FLIPPED BLOCK", "BLOCK"))
    _update()
    f = same_setup.find(scene, _asm(scene, "SRC"))
    assert {d["label"] for d in f["same"]} == {"TWIN", "HOLE 0.05", "SIZE 0.05"}
    why = dict(f["not_same"])
    assert set(why) == set(units) - {"SRC", "TWIN", "HOLE 0.05", "SIZE 0.05"}
    assert why["MIRRORED"] == "'BLOCK' is mirrored there" and why["FLIPPED"] == "it is mirrored"
    # both mirrored = the same again
    mirror(_asm(scene, "SRC"))
    _update()
    assert [d["label"] for d in same_setup.find(scene, _asm(scene, "SRC"))["same"]] == ["FLIPPED"]
