"""Task 0857c, the independent tester: the ready joints against sums of the tester's own, on shapes the shipped test model does
not have (made here at test time), and taken apart in every way 4 Motion > Joints offers. Written from the brief and the
guide, not from the code. A failing test here is a fault that was found."""

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, copy, joint_sets as S, joints, lead_motions  # noqa: E402
from fresing_render.blender import ready_joints_example as X, review_try, same_setup, states, ui_motion  # noqa: E402
from fresing_render.core import joint_sets as J, lead_motions as lead_core  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
SHIPPED = os.path.join(HERE, "data", "test_ready_joints.step")
CASES = 200
WORST: dict = {}                                               # {what: the largest error seen}: printed at the end


# ---------------------------------------------------------------------------------------------------------------------
# the tester's own sums (4 x 4, mm)
# ---------------------------------------------------------------------------------------------------------------------

def U(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def turn(axis, deg, about=(0.0, 0.0, 0.0)):
    """Rodrigues, written out here."""
    x, y, z = U(axis)
    t = math.radians(deg)
    c, s, k = math.cos(t), math.sin(t), 1 - math.cos(t)
    R = np.array([[c + x * x * k, x * y * k - z * s, x * z * k + y * s],
                  [y * x * k + z * s, c + y * y * k, y * z * k - x * s],
                  [z * x * k - y * s, z * y * k + x * s, c + z * z * k]])
    M = np.eye(4)
    M[:3, :3] = R
    M[:3, 3] = np.asarray(about, float) - R @ np.asarray(about, float)
    return M


def go(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


def frame_of(p, q, at):
    """The place of something held by two directions, square to each other."""
    M = np.eye(4)
    M[:3, :3] = np.column_stack((p, q, np.cross(p, q)))
    M[:3, 3] = at
    return M


def cardan(a, b, p1, c, deg):
    """(first shaft, cross, second shaft) of a real universal joint: its pins stay in both forks, nothing else is used."""
    q0 = U(np.cross(b, p1))
    A = turn(a, deg, c)
    p = A[:3, :3] @ p1
    q = U(np.cross(b, p))
    X = frame_of(p, q, c) @ np.linalg.inv(frame_of(p1, q0, c))
    B = frame_of(b, q, c) @ np.linalg.inv(frame_of(b, q0, c))
    return A, X, B


def far(A, B, near, r=100.0):
    c = np.array([[near[0] + x, near[1] + y, near[2] + z, 1.0] for x in (-r, r) for y in (-r, r) for z in (-r, r)])
    return float(np.linalg.norm((c @ np.asarray(A).T - c @ np.asarray(B).T)[:, :3], axis=1).max())


def far_deg(A, B):
    R = np.asarray(A)[:3, :3].T @ np.asarray(B)[:3, :3]
    s = np.array((R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1])) / 2
    return math.degrees(math.atan2(float(np.linalg.norm(s)), (np.trace(R) - 1) / 2))


def note(what, value):
    WORST[what] = max(WORST.get(what, 0.0), value)


# ---------------------------------------------------------------------------------------------------------------------
# the tester's own model: other bends, axes the other way, tilted in space, stations inside a sub-assembly
# ---------------------------------------------------------------------------------------------------------------------

ODD = turn((0.3, -0.7, 0.5), 41.0) @ turn((1, 0, 0), 17.0)     # how the tilted stations stand
#  name: (middle, bend, drawn at this angle of the first shaft, both shafts' CAD axes pointing at the cross, tilted)
CROSSES = {"U5": ((0, 0, 0), 5.0, 0.0, False, False), "U45": ((500, 0, 0), 45.0, 0.0, False, False),
           "U58": ((1000, 0, 0), 58.0, 0.0, False, True), "UR": ((1500, 0, 0), 25.0, 33.0, True, True)}
SCREWS = {"S20": ((0, 800, 0), 10.0, (1, 0, 0)), "S8": ((500, 800, 0), 4.0, (0, 0, -1)),
          "SX": ((1000, 800, 0), 20.0, tuple(ODD[:3, 0]))}
SLOTS = {"P0": ((0, 1600, 0), False), "PX": ((500, 1600, 0), True)}      # low end, length 90, pin 30 up from it
BALLX, QUILLX, FLATX = (0.0, 2400.0, 0.0), (500.0, 2400.0, 0.0), (1000.0, 2400.0, 0.0)


def cross_lines(name):
    c, bend, at, _back, odd = CROSSES[name]
    R = ODD[:3, :3] if odd else np.eye(3)
    a = R @ np.array((1.0, 0, 0))
    b = R @ np.array((math.cos(math.radians(bend)), math.sin(math.radians(bend)), 0))
    p1 = turn(a, at)[:3, :3] @ (R @ np.array((0, 0, 1.0)))
    return np.array(c, float), a, b, p1


def slot_lines(name):
    low, odd = SLOTS[name]
    R = ODD[:3, :3] if odd else np.eye(3)
    d, k = R @ U((math.cos(math.radians(50)), 0, math.sin(math.radians(50)))), R @ np.array((0, 1.0, 0))
    return np.array(low, float), d, k                          # the lower end's middle, along the slot, the pin's line


def write_model(path):
    from fresing_render.demo_model import geom as G
    root = G.Asm("TEST.OTHER")

    def add(to, name, shape):
        asm = G.Asm(name + ".ASM")
        asm.add(G.Part(name, shape, (0.5, 0.5, 0.5)))
        to.add(asm)

    def rod(p0, p1, r, back=False):
        p0, p1 = (p1, p0) if back else (p0, p1)
        return G.rod(p0, p1, r)
    add(root, "BASE", G.box(-300, -300, -400, 2300, 3200, 20))
    for n in CROSSES:
        c, a, b, p1 = cross_lines(n)
        back = CROSSES[n][3]
        unit = G.Asm(n + ".UNIT")
        root.add(unit)
        add(unit, n + " A", rod(c - a * 40, c - a * 200, 10, back))
        add(unit, n + " B", rod(c + b * 40, c + b * 200, 10, back))
        p2 = U(np.cross(b, p1))
        add(unit, n + " X", G.fuse(rod(c - p1 * 30, c + p1 * 30, 5), rod(c - p2 * 30, c + p2 * 30, 5)))
    for n, (c, r, d) in SCREWS.items():
        c, d = np.array(c, float), U(d)
        unit = G.Asm(n + ".UNIT")
        root.add(unit)
        add(unit, n + " S", rod(c - d * 150, c + d * 150, r, n == "SX"))
        s = U(np.cross(d, (0.3, 0.8, 0.2)))
        add(unit, n + " N", G.cut(G.beam(c - d * 20, c + d * 20, 5 * r, 5 * r, up=s), rod(c - d * 40, c + d * 40, r + 0.1)))
    for n in SLOTS:
        low, d, k = slot_lines(n)
        high, pin = low + d * 90, low + d * 30
        unit = G.Asm(n + ".UNIT")
        root.add(unit)
        add(unit, n + " PIN", G.fuse(rod(pin - k * 30, pin + k * 30, 7), rod(pin + k * 25, pin + k * 35, 14)))
        plate = G.beam(low - d * 40, high + d * 40, 60, 12, up=k)
        add(unit, n + " LINK", G.cut(plate, rod(low - k * 20, low + k * 20, 7.1), rod(high - k * 20, high + k * 20, 7.1),
                                     G.beam(low, high, 14.2, 40, up=k)))
    R = ODD[:3, :3]
    c = np.array(BALLX)
    unit = G.Asm("BALL.UNIT")
    root.add(unit)
    add(unit, "STUD", G.fuse(G.sphere(20, c), rod(c, c + R[:, 2] * 80, 8)))
    add(unit, "ARM", G.cut(G.fuse(rod(c + R[:, 2] * 10, c - R[:, 2] * 40, 32), rod(c - R[:, 2] * 30, c - R[:, 2] * 200, 8)),
                           G.sphere(20.1, c)))
    c = np.array(QUILLX)
    add(root, "BUSH", G.cut(rod(c - R[:, 1] * 30, c + R[:, 1] * 30, 40), rod(c - R[:, 1] * 50, c + R[:, 1] * 50, 15.1)))
    add(root, "QUILL", G.fuse(rod(c - R[:, 1] * 100, c + R[:, 1] * 100, 15), rod(c + R[:, 1] * 90, c + R[:, 1] * 90 + R[:, 0] * 60, 5)))
    c = np.array(FLATX)
    add(root, "TABLE", G.beam(c - R[:, 0] * 150, c + R[:, 0] * 150, 200, 20, up=R[:, 2]))
    top = c + R[:, 2] * 10
    add(root, "SKID", G.beam(top + R[:, 2] * 15 - R[:, 0] * 40, top + R[:, 2] * 15 + R[:, 0] * 40, 60, 30, up=R[:, 2]))
    G.write_step(root, path)


def part(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def click(sc, name, point, G=None):
    """A click on the spot of a part nearest to ``point`` (mm, as drawn); ``G``: where the part stands now, from there."""
    ob = part(sc, name)
    p = (np.eye(4) if G is None else G) @ (*point, 1.0)
    ok, loc, normal, i = ob.closest_point_on_mesh(ob.matrix_world.inverted() @ (Vector(p[:3]) / 1000))
    assert ok
    return S.click(ob, i, ob.matrix_world @ loc, ob.matrix_world.to_3x3() @ normal)


def update():
    bpy.context.view_layer.update()


def set_to(j, shown):
    """A slider to this many degrees / mm."""
    return joints.set_value(j, math.radians(shown) if j.kind == "ROTATE" else shown / 1000.0)


def mm(M):
    M = np.array(M, float)
    M[:3, 3] *= 1000
    return M


def arrow(j):
    """(point mm, direction) of a joint's arrow as it stands."""
    M = mm(j.frame.matrix_world)
    return M[:3, 3], U(M[:3, 2])


def _saved(tmp, model, name):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=model, quality="draft") == {"FINISHED"}
    path = str(tmp / (name + ".blend"))
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


@pytest.fixture(scope="module")
def files(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("independent")
    fresing_render.register()
    step = str(tmp / "other.step")
    write_model(step)
    out = {"other": _saved(tmp, step, "other"), "ready": _saved(tmp, SHIPPED, "ready"), "step": step, "tmp": tmp}
    yield out
    print("\nlargest errors:", {k: round(v, 5) for k, v in sorted(WORST.items())})
    fresing_render.unregister()


def _open(path):
    bpy.ops.wm.open_mainfile(filepath=path)
    update()
    return bpy.context.scene


@pytest.fixture()
def other(files):
    return _open(files["other"])


# ---------------------------------------------------------------------------------------------------------------------
# 1. exact sums
# ---------------------------------------------------------------------------------------------------------------------

AWAY = go((60000.0, -80000.0, 5000.0)) @ turn((0.6, 0.35, -0.7), 73.0)      # 100 m off, about an odd line


class Place:
    """The model where it stands, and a joint under the station that is not at its CAD place when the clicks are made."""

    def __init__(self, sc, where, under=()):
        self.sc, self.G, self.under = sc, np.eye(4), None
        self.rest = {o.get(build.PROP_NAME): mm(o.matrix_world) for o in sc.objects if o.get(build.PROP_KIND) == "part"}
        if where == "away":
            self.move()
        if under and where in ("rides", "away"):
            self.kind, self.line, self.way = "ROTATE", np.array((100.0, 50.0, -30.0)), U((0.2, 0.9, 0.4))
            p = (self.G @ (*self.line, 1.0))[:3] / 1000
            self.under = joints.create(sc, self.kind, [part(sc, n) for n in under], Vector(p),
                                       Vector(self.G[:3, :3] @ self.way), name="Under").name
            self.tilt(37.0)

    def move(self):
        root = build.model_roots(self.sc)[0]
        M = AWAY.copy()
        M[:3, 3] /= 1000
        root.matrix_world = Matrix(M) @ root.matrix_world
        update()
        self.G = AWAY

    def tilt(self, deg):
        self.at = deg
        set_to(joints.find(self.sc, self.under), deg)
        update()

    @property
    def now(self):
        """What the station's surroundings have moved by, from the CAD place."""
        return self.G @ turn(self.way, self.at, self.line) if self.under else self.G

    def moved(self, name):
        """How the part has moved from its CAD place, seen in the station (mm)."""
        return np.linalg.inv(self.now) @ mm(part(self.sc, name).matrix_world) @ np.linalg.inv(self.rest[name])


WHERE = ("cad", "rides", "away")
# places are single precision: at 100 m from the origin a number is no finer than 0.008 mm, and three add up
FINE = {"cad": 0.01, "rides": 0.01, "away": 0.1}


@pytest.mark.parametrize("where", WHERE)
@pytest.mark.parametrize("name", CROSSES)
def test_universal(other, name, where):
    c, a, b, p1 = cross_lines(name)
    at = Place(other, where, [n + ".UNIT" for n in (name,)])
    st = S.make(other, "UNIVERSAL", [click(other, f"{name} A", c - a * 100, at.now), click(other, f"{name} B", c + b * 100, at.now),
                                     click(other, f"{name} X", c + p1 * 28, at.now)], name="U")
    update()
    st = S.find(other, "U")
    d = np.linalg.inv(at.now)[:3, :3] @ arrow(st.by["in"])[1]
    way = 1.0 if d @ a > 0 else -1.0
    assert abs(d @ a) > 1 - 1e-6
    rng = np.random.default_rng(1)
    for i in range(CASES):
        t = rng.uniform(-1100, 1100)
        if at.under and i % 20 == 0:
            at.tilt(rng.uniform(-90, 90))
        set_to(st.by["in"], t)
        update()
        want = cardan(a, b, p1, c, t * way)
        for n, W in zip(("A", "X", "B"), want):
            D = at.moved(f"{name} {n}")
            note(f"universal {name[1:]} {where} mm", far(D, W, c))
            note(f"universal {name[1:]} {where} deg", far_deg(D, W))
    assert WORST[f"universal {name[1:]} {where} deg"] < 0.01
    assert WORST[f"universal {name[1:]} {where} mm"] < 0.02 + FINE[where]


@pytest.mark.parametrize("where", WHERE)
@pytest.mark.parametrize("name", SCREWS)
def test_screw(other, name, where):
    c, r, d = np.array(SCREWS[name][0], float), SCREWS[name][1], U(SCREWS[name][2])
    at = Place(other, where, [name + ".UNIT"])
    rng = np.random.default_rng(2)
    for moves in ("NUT_SLIDES", "SPINDLE_MOVES", "NUT_MOVES"):
        for hand, pitch in (("RIGHT", 3.3), ("LEFT", 12.0)):
            got = S.make(other, "SCREW", [click(other, f"{name} S", c + d * 100 + (0, 0, r), at.now),
                                          click(other, f"{name} N", c + (0, 0, 3 * r), at.now)], name="S", moves=moves, hand=hand, pitch=pitch)
            update()
            st = S.find(other, got["name"])
            w = np.linalg.inv(at.now)[:3, :3] @ arrow(st.by["turn"])[1]
            assert abs(w @ d) > 1 - 1e-6
            for _ in range(CASES // 5):
                t = rng.uniform(-3500, 3500)
                set_to(st.by["turn"], t)
                update()
                on = go(w * (pitch * t / 360 * (1 if hand == "RIGHT" else -1)))      # turned with the thumb along w it goes along w
                T = turn(w, t, c)
                spindle, nut = {"NUT_SLIDES": (T, np.linalg.inv(on)), "SPINDLE_MOVES": (on @ T, np.eye(4)),
                                "NUT_MOVES": (np.eye(4), on @ T)}[moves]
                for n, W in (("S", spindle), ("N", nut)):
                    D = at.moved(f"{name} {n}")
                    note(f"screw {name} {where} mm", far(D, W, c))
                    note(f"screw {name} {where} deg", far_deg(D, W))
            S.remove(other, S.find(other, got["name"]))
            update()
            for n in "SN":
                assert far(at.moved(f"{name} {n}"), np.eye(4), c) < FINE[where]
    assert WORST[f"screw {name} {where} mm"] < FINE[where] and WORST[f"screw {name} {where} deg"] < 0.005


@pytest.mark.parametrize("where", WHERE)
@pytest.mark.parametrize("which", ("PIN", "LINK"))
@pytest.mark.parametrize("name", SLOTS)
def test_slot(other, name, which, where):
    low, d, k = slot_lines(name)
    pin = low + d * 30
    at = Place(other, where, [name + ".UNIT"])
    side = U(np.cross(d, k))
    S.make(other, "SLOT", [click(other, f"{name} PIN", pin - k * 25 + side * 7, at.now),
                           click(other, f"{name} LINK", low - d * 7.1, at.now)], [part(other, f"{name} {which}.ASM")], name="P")
    update()
    st = S.find(other, "P")
    back = np.linalg.inv(at.now)[:3, :3]
    e, w = back @ arrow(st.by["along"])[1], back @ arrow(st.by["turn"])[1]
    assert abs(e @ d) > 1 - 1e-6 and abs(w @ k) > 1 - 1e-6
    ends = (-30.0, 60.0) if which == "PIN" else (-60.0, 30.0)
    ends = ends if e @ d > 0 else (-ends[1], -ends[0])
    j = st.by["along"]
    assert j.use_limits and (j.slide_min * 1000, j.slide_max * 1000) == (pytest.approx(ends[0], abs=0.01), pytest.approx(ends[1], abs=0.01))
    rng = np.random.default_rng(3)
    for _ in range(CASES):
        x, t = rng.uniform(-90, 90), rng.uniform(-400, 400)
        set_to(st.by["along"], x)
        set_to(st.by["turn"], t)
        update()
        x = min(max(x, ends[0]), ends[1])
        # the pin runs in the slot and turns in it; or the slot turns about the pin and runs over it
        W = go(e * x) @ turn(w, t, pin) if which == "PIN" else turn(w, t, pin) @ go(e * x)
        D = at.moved(f"{name} {which}")
        note(f"slot {name} {which} {where} mm", far(D, W, pin))
        # and by the shapes alone: the pin's middle is on the slot's middle line, between its ends
        P, L = at.moved(f"{name} PIN"), at.moved(f"{name} LINK")
        q = (np.linalg.inv(L) @ P @ (*pin, 1.0))[:3] - low
        assert -0.02 - FINE[where] < q @ d < 90.02 + FINE[where] and np.linalg.norm(q - d * (q @ d)) < 0.01 + FINE[where]
    assert WORST[f"slot {name} {which} {where} mm"] < 0.01 + FINE[where]


@pytest.mark.parametrize("where", WHERE)
def test_ball(other, where):
    c, own = np.array(BALLX), ODD[:3, 2]
    at = Place(other, where, ["BALL.UNIT"])
    S.make(other, "BALL", [click(other, "ARM", c - own * 20.1, at.now)], [part(other, "ARM.ASM")], name="B")       # its socket
    update()
    st = S.find(other, "B")
    back = np.linalg.inv(at.now)[:3, :3]
    a, b, t_ = (back @ arrow(st.by[k])[1] for k in ("tilt1", "tilt2", "turn"))
    assert max(abs(a @ b), abs(b @ t_), abs(a @ t_)) < 1e-5     # square to each other
    rng = np.random.default_rng(4)
    for _ in range(CASES):
        v = rng.uniform(-360, 360, 3)
        for key, x in zip(("tilt1", "tilt2", "turn"), v):
            set_to(st.by[key], x)
        update()
        W = turn(a, v[0], c) @ turn(b, v[1], c) @ turn(t_, v[2], c)
        D = at.moved("ARM")
        note(f"ball {where} mm", far(D, W, c))
        note(f"ball {where} deg", far_deg(D, W))
        assert np.linalg.norm((D @ (*c, 1.0))[:3] - c) < FINE[where]
    assert WORST[f"ball {where} mm"] < FINE[where]


@pytest.mark.parametrize("where", WHERE)
def test_cylindrical_and_flat(other, where):
    c, own = np.array(QUILLX), ODD[:3, 1]
    at = Place(other, where, ["QUILL.ASM"])
    S.make(other, "CYLINDRICAL", [click(other, "BUSH", c + ODD[:3, 0] * 15.1, None if where == "rides" else at.G)],
           [part(other, "QUILL.ASM")], name="C") if where == "cad" else \
        S.make(other, "CYLINDRICAL", [click(other, "QUILL", c + ODD[:3, 0] * 15, at.now)], [part(other, "QUILL.ASM")], name="C")
    update()
    st = S.find(other, "C")
    w = np.linalg.inv(at.now)[:3, :3] @ arrow(st.by["along"])[1]
    assert abs(w @ own) > 1 - 1e-6
    rng = np.random.default_rng(5)
    for _ in range(CASES):
        x, t = rng.uniform(-300, 300), rng.uniform(-900, 900)
        set_to(st.by["along"], x)
        set_to(st.by["turn"], t)
        update()
        note(f"cylindrical {where} mm", far(at.moved("QUILL"), go(w * x) @ turn(w, t, c), c))
    assert WORST[f"cylindrical {where} mm"] < FINE[where]
    c, n = np.array(FLATX) + ODD[:3, 2] * 10, ODD[:3, 2]
    S.make(other, "FLAT", [click(other, "TABLE", c + ODD[:3, 0] * 120, at.G)], [part(other, "SKID.ASM")], name="F")
    update()
    st = S.find(other, "F")
    back = np.linalg.inv(at.G)[:3, :3]
    x_, y_, k = (back @ arrow(st.by[r])[1] for r in ("x", "y", "turn"))
    assert abs(k @ n) > 1 - 1e-6 and max(abs(x_ @ y_), abs(x_ @ n), abs(y_ @ n)) < 1e-5
    p = back @ (arrow(st.by["turn"])[0] - at.G[:3, 3])
    plain = at.under
    at.under = None
    for _ in range(CASES):
        x, y, t = rng.uniform(-300, 300), rng.uniform(-300, 300), rng.uniform(-900, 900)
        for r, v in (("x", x), ("y", y), ("turn", t)):
            set_to(st.by[r], v)
        update()
        note(f"flat {where} mm", far(at.moved("SKID"), go(x_ * x + y_ * y) @ turn(k, t, p), c))
    at.under = plain
    assert WORST[f"flat {where} mm"] < FINE[where]


# ---------------------------------------------------------------------------------------------------------------------
# 2. taken apart in every way the panel offers (the shipped test model: Hook, Drive shaft, Spindle, Quill, Block, Lever)
# ---------------------------------------------------------------------------------------------------------------------

O = bpy.ops.fresing
MOVED = {"BALL": "HOOK.ASM", "CYLINDRICAL": "QUILL.ASM", "FLAT": "PLATE.ASM", "SLOT": "LEVER.ASM"}


def _ready(files, *kinds):
    sc = _open(files["ready"])
    X.set_up_test_model(sc, kinds or tuple(J.KINDS))
    update()
    return sc


def names(sc):
    return [j.name for j in sc.fresing.joints]


def sets(sc):
    return [st.name for st in S.every(sc)]


def pick(sc, name):
    sc.fresing.joints_index = names(sc).index(name)


def press(op, **k):
    """A button: "" or the words it refused with."""
    try:
        done = getattr(O, op)(**k)
    except RuntimeError as exc:
        return str(exc)
    return "" if done == {"FINISHED"} else bpy.context.scene.fresing.last_message or "cancelled"


def places(sc):
    update()
    return {o.get(build.PROP_NAME): mm(o.matrix_world) for o in sc.objects if o.get(build.PROP_KIND) == "part"}


def jumps(a, b, fine=0.02):
    return {n: round(far(a[n], b[n], a[n][:3, 3]), 3) for n in a if n in b and far(a[n], b[n], a[n][:3, 3]) > fine}


def _draw(fn, *args):
    from test_blender import FakeLayout
    texts, errors = [], []

    class L(FakeLayout):
        def _child(self, *a, **k):
            return L(self.errors)
        row = column = box = split = grid_flow = _child

        def panel(self, *a, **k):
            return L(self.errors), L(self.errors)

        def label(self, *a, text="", **k):
            texts.append(text)

        def operator(self, idname, *a, text="", **k):
            texts.append(text)
            return super().operator(idname, *a, **k)

        def prop(self, data, name, *a, text=None, **k):
            texts.append(text or "")
            if not name.startswith('["'):
                super().prop(data, name, *a, **k)

        def popover(self, panel=None, **k):
            assert hasattr(bpy.types, panel), panel

    class P:
        layout = L(errors)
    fn(P(), *args)
    assert not errors, errors
    return " | ".join(texts)


def whole(sc):
    """Every joint picked in turn: the panel and the list draw, one row for a set, no name twice, nothing broken."""
    s, js, keep = sc.fresing, sc.fresing.joints, sc.fresing.joints_index
    for i in range(-1, len(js)):
        s.joints_index = i
        _draw(ui_motion.FRESING_PT_joints.draw, bpy.context)
        order, hidden = S.rows(sc, i)
        assert sorted(order) == list(range(len(js))) and len(js) - len(hidden) == S.count(sc)
        assert i < 0 or i not in hidden, f"{js[i].name} is picked and has no row"
        for k, it in enumerate(js):
            _draw(lambda p, c: ui_motion.FRESING_UL_joints.draw_item(p, c, p.layout, s, it, 0, s, "joints_index", k),
                  bpy.context)
    s.joints_index = keep
    ns = names(sc)
    assert len(set(ns)) == len(ns) and len(set(sets(sc))) == len(sets(sc))
    for j in js:
        assert joints.is_valid(j), j.name
        assert not (set(filter(None, (j.follows, j.follows2))) - set(ns)), f"{j.name} follows a joint that is gone"
        assert S.of(sc, j) is None or j.name.startswith(S.of(sc, j).name + ": ")


def test_what_the_panel_offers_for_one_joint_is_refused_in_words(files):
    sc = _ready(files)
    whole(sc)
    for n in names(sc):
        r = places(sc)
        for op, k in (("joint_flip", {}), ("joint_kind", {"kind": "SLIDE"}), ("joint_kind", {"kind": "ROTATE"})):
            pick(sc, n)
            j = joints.find(sc, n)
            if op == "joint_kind" and joints.find(sc, S.shown(sc, j).name).kind == k["kind"]:
                continue
            assert "Take apart" in press(op, **k), (n, op)
        assert not jumps(r, places(sc)) and len(sets(sc)) == 6


@pytest.mark.parametrize("kind", list(J.KINDS))
def test_remove_and_take_apart(files, kind):
    sc = _open(files["ready"])
    r0 = places(sc)
    X.set_up_test_model(sc, (kind,))
    for _r, j in S.every(sc)[0].sliders:
        set_to(j, 17)
    r = places(sc)
    assert jumps(r0, r)
    pick(sc, names(sc)[-1])
    assert press("joint_set_apart") == "" and not sets(sc) and not jumps(r, places(sc))
    whole(sc)
    while len(sc.fresing.joints):
        sc.fresing.joints_index = 0
        assert press("joint_remove") == ""
        whole(sc)
    assert not jumps(r0, places(sc))
    X.set_up_test_model(sc, (kind,))
    set_to(S.every(sc)[0].sliders[0][1], 30)
    pick(sc, names(sc)[-1])
    assert press("joint_remove") == "" and not names(sc) and not jumps(r0, places(sc))
    whole(sc)


@pytest.mark.parametrize("kind", list(MOVED))
def test_removed_under_another_joint(files, kind):
    """A slide of its own rides on the ready joint; the ready joint is removed: the slide sits on what that sat on."""
    sc = _ready(files, kind)
    r0 = places(sc)
    joints.create(sc, "SLIDE", [part(sc, MOVED[kind])], Vector((0, 0, 0)), Vector((0, 1, 0)), name="Top")
    whole(sc)
    pick(sc, names(sc)[0])
    assert press("joint_remove") == "" and names(sc) == ["Top"]
    update()
    assert not jumps(r0, places(sc)), "the part jumps when the ready joint under it is removed"
    set_to(joints.find(sc, "Top"), 40)
    moved = places(sc)[MOVED[kind][:-4]][:3, 3] - r0[MOVED[kind][:-4]][:3, 3]
    assert np.allclose(moved, (0, 40, 0), atol=0.01), moved


@pytest.mark.parametrize("kind", list(MOVED))
def test_removed_on_another_joint(files, kind):
    """The part had a slide before the ready joint was made on it: after Remove the slide moves it again."""
    sc = _open(files["ready"])
    who = MOVED[kind]
    joints.create(sc, "SLIDE", [part(sc, who)], Vector((0, 0, 0)), Vector((0, 1, 0)), name="Carriage")
    X.set_up_test_model(sc, (kind,))
    whole(sc)
    r0 = places(sc)
    set_to(joints.find(sc, "Carriage"), 50)
    assert set(jumps(r0, places(sc))) == {who[:-4]}
    set_to(joints.find(sc, "Carriage"), 0)
    pick(sc, names(sc)[-1])
    assert press("joint_remove") == "" and names(sc) == ["Carriage"]
    set_to(joints.find(sc, "Carriage"), 50)
    assert set(jumps(r0, places(sc))) == {who[:-4]}, "the slide does not move its part any more"


def _with_motor(files, kind, who, at):
    sc = _open(files["ready"])
    joints.create(sc, "ROTATE", [part(sc, who)], Vector(at), Vector((-1, 0, 0)), name="Motor")
    S.make(sc, kind, [X._click(sc, *c) for c in X.CLICKS[kind]], name="Driven")
    update()
    return sc


def test_a_screw_on_a_spindle_that_has_a_motor(files):
    sc = _with_motor(files, "SCREW", "SPINDLE.ASM", (1.1, 0, 0.15))
    r = places(sc)
    set_to(joints.find(sc, "Motor"), 360)
    gone = np.linalg.norm(places(sc)["NUT"][:3, 3] - r["NUT"][:3, 3])
    assert abs(gone - 4.0) < 0.001                             # a spindle of diameter 20: the usual pitch is 4 mm
    whole(sc)


def test_a_universal_joint_on_a_shaft_that_has_a_motor(files):
    sc = _with_motor(files, "UNIVERSAL", "SHAFT A.ASM", (0.5, 0, 0.3))
    whole(sc)
    joints.find(sc, "Motor").name = "Engine"
    assert S.find(sc, "Driven").lead.name == "Engine"
    r = places(sc)
    pick(sc, "Engine")
    assert press("joint_remove") == ""
    assert not jumps(r, places(sc)) and not sets(sc)
    whole(sc)


def test_use_this_setup_on_from_the_nut(files):
    """A copy of the nut without a joint gets the screw's nut from "Use this set-up on…"; the panel still draws."""
    sc = _ready(files, "SCREW")
    copy.paste(sc, [part(sc, "NUT.ASM")])
    copied = [n for n in names(sc) if not n.startswith("Spindle: ")]
    for n in copied:
        joints.remove(sc, joints.find(sc, n))
    src = part(sc, "NUT.ASM")
    found = same_setup.find(sc, src)["same"]
    assert found
    same_setup.apply(sc, src, [f["name"] for f in found])
    assert len(names(sc)) == 3
    whole(sc)


def _after_a_removal(files):
    """Ball and universal joint, the shaft turned by a motor; the ball is removed: the list stays on what comes next."""
    sc = _ready(files, "BALL", "UNIVERSAL")
    joints.create(sc, "ROTATE", [part(sc, "QUILL.ASM")], Vector((1.5, 0, 0.3)), Vector((0, 0, 1)), name="Motor")
    joints.set_follows(sc, joints.find(sc, "Drive shaft: shaft"), "Motor", 1.0)
    pick(sc, "Hook: turn")
    assert press("joint_remove") == ""
    assert "Shaft" in _draw(ui_motion.FRESING_PT_joints.draw, bpy.context)
    return sc


def test_by_a_ratio_works_on_the_slider_the_panel_shows(files):
    sc = _after_a_removal(files)
    was = joints.curve_points(joints.find(sc, "Drive shaft: second shaft"))
    press("joint_by", mode="RATIO")                            # (lit already: the shaft goes by a ratio)
    assert sets(sc) == ["Drive shaft"], "a button of the shaft's slider took the universal joint apart"
    assert joints.curve_points(joints.find(sc, "Drive shaft: second shaft")) == was


def test_usual_speed_goes_to_the_slider_the_panel_shows(files):
    from fresing_render.blender import ops_real_speed
    sc = _after_a_removal(files)
    assert ops_real_speed._joint(bpy.context).name == "Drive shaft: shaft"


def test_what_a_screw_sits_on_stays_when_something_else_moves(files):
    """Both seats of the screw on a slide ("Sits on"); then Moves: Spindle, Nut, Both – it goes on riding on the slide."""
    sc = _ready(files, "SCREW", "CYLINDRICAL")
    for n in ("Spindle: turn", "Spindle: travel"):
        joints.find(sc, n).base = part(sc, "QUILL.ASM")

    def carried():
        set_to(joints.find(sc, "Quill: slide"), 0)
        a = places(sc)
        set_to(joints.find(sc, "Quill: slide"), 50)
        return set(jumps(a, places(sc)))
    assert carried() == {"QUILL", "SPINDLE", "NUT"}
    set_to(joints.find(sc, "Quill: slide"), 0)
    pick(sc, "Spindle: turn")
    assert press("screw_moves", moves="SPINDLE_MOVES") == ""
    assert "SPINDLE" in carried(), "the screw left what it sat on, without a word"


def test_a_refused_change_leaves_the_screw_whole(files):
    """The part that stands still became a cylinder's rod: Moves cannot give it a joint – the screw must stay as it was."""
    from fresing_render.blender import cylinders
    sc = _ready(files, "SCREW")
    pick(sc, "Spindle: turn")
    assert press("screw_moves", moves="SPINDLE_MOVES") == ""
    up, bench = Vector((0, 1, 0)), part(sc, "BENCH")
    cylinders.create(sc, [part(sc, "PLATE.ASM")], [part(sc, "NUT.ASM")], (Vector((1.9, 0, 0.13)), up, bench),
                     (Vector((1.14, 0, 0.15)), up, bench), name="Cyl")
    pick(sc, "Spindle: turn")
    assert press("screw_moves", moves="NUT_SLIDES")            # refused, in words
    assert sets(sc) == ["Spindle"] and len(names(sc)) == 2, f"refused, and the screw is gone: {names(sc)}"


@pytest.mark.parametrize("name", ["Drive shaft: second shaft", "Drive shaft: cross", "Spindle: travel"])
def test_a_proposal_cannot_turn_round_a_worked_joint(files, name):
    """The helper's proposals (0777) offer what the panel refuses: "the other way round" of a joint the set works out."""
    sc = _ready(files, "UNIVERSAL", "SCREW")
    st = S.find(sc, name.split(":")[0])
    set_to(st.sliders[0][1], 60)
    r = places(sc)
    try:
        review_try.open_try(sc, "joint", joints.find(sc, name), "flip", True)
        review_try.apply_try(sc)
    except RuntimeError:
        pass                                                   # refused: right
    assert not jumps(r, places(sc)) or st.name not in sets(sc), "the set still shows as whole and moves wrongly"


def test_names_go_along(files):
    sc = _ready(files)
    set_to(joints.find(sc, "Hook: tilt 1"), 20)
    set_to(joints.find(sc, "Spindle: turn"), 700)
    r = places(sc)
    states.save_pose(sc, "P")
    lead_motions.add(sc, "L", [lead_core.Row(n, 0.0, 1.0) for n in ("Hook: tilt 1", "Spindle: turn")])
    a = sc.fresing.animations.add()
    for n in ("Hook: tilt 1", "Spindle: turn"):
        b = a.blocks.add()
        b.kind, b.joint, b.duration, b.use_from, b.to_angle = "JOINT", n, 1.0, False, 1.5
    joints.find(sc, "Hook: turn").set_name = "Crane: hook"
    joints.find(sc, "Spindle: travel").set_name = "Z"
    joints.find(sc, "Quill: turn").set_name = ""               # refused
    joints.find(sc, "Lever: turn").set_name = "Z"              # taken: refused
    assert sets(sc) == ["Crane: hook", "Drive shaft", "Z", "Quill", "Block", "Lever"]
    pick(sc, "Z: turn")
    for m in ("SPINDLE_MOVES", "NUT_MOVES", "NUT_SLIDES"):
        assert press("screw_moves", moves=m) == ""
        whole(sc)
    want = ["Crane: hook: tilt 1", "Z: turn"]
    assert [b.joint for b in a.blocks] == want
    assert [x.joint for x in sc.fresing.lead_motions[0].rows] == want
    states.reset_pose(sc)
    states.apply_pose(sc, "P")
    assert not jumps(r, places(sc))
    info = animation.bake(sc, sc.fresing.animations[0])
    assert not info["warnings"]
    sc.frame_set(info["frames"])
    assert abs(joints.get_value(joints.find(sc, "Z: turn")) - 1.5) < 1e-4
    whole(sc)
    pick(sc, "Crane: hook: tilt 1")
    assert press("joint_remove") == "" and not animation.has_keys(sc)
    whole(sc)


def test_copies(files):
    sc = _ready(files)
    r = places(sc)
    for k in range(2):
        copy.paste(sc, [part(sc, n) for n in ("HOOK.ASM", "SHAFT A.ASM", "CROSS.ASM", "SHAFT B.ASM", "SPINDLE.ASM", "NUT.ASM")])
        assert len(sets(sc)) == 6 + 3 * (k + 1)
        whole(sc)
    ids = [st.id for st in S.every(sc)]
    assert len(set(ids)) == len(ids)
    now = places(sc)
    assert all(far(r[n], now[n], r[n][:3, 3]) < 0.02 for n in ("BENCH", "PLATE", "LEVER"))
    for one in list(sets(sc)):
        pick(sc, S.find(sc, one).names[0])
        assert press("joint_remove") == ""
        whole(sc)
    assert not names(sc)


@pytest.mark.parametrize("what", ["frame", "motion"])
@pytest.mark.parametrize("kind", list(J.KINDS))
def test_an_arrow_deleted_in_the_view(files, kind, what):
    for which in range(len(J.KINDS[kind].roles)):
        sc = _open(files["ready"])
        r0 = places(sc)
        X.set_up_test_model(sc, (kind,))
        bpy.data.objects.remove(getattr(sc.fresing.joints[which], what), do_unlink=True)
        update()
        assert not sets(sc)                                    # ordinary joints, one of them broken
        while len(sc.fresing.joints):
            js = sc.fresing.joints
            _draw(ui_motion.FRESING_PT_joints.draw, bpy.context)
            sc.fresing.joints_index = next((i for i, j in enumerate(js) if not joints.is_valid(j)), 0)
            assert press("joint_remove") == ""
        assert not jumps(r0, places(sc))


def test_model_update_save_and_open(files, tmp_path):
    import make_test_ready_joints as M
    sc = _ready(files)
    for n, v in (("Hook: tilt 1", 20), ("Drive shaft: shaft", 50), ("Spindle: turn", 700)):
        set_to(joints.find(sc, n), v)
    along = joints.find(sc, "Spindle: travel")
    along.set_pitch, along.set_hand = 7, "LEFT"
    r = places(sc)

    def newer(path):
        assert O.import_step(filepath=path, quality="draft", update_root=build.model_roots(sc)[0].name) == {"FINISHED"}
    for _ in range(2):
        newer(SHIPPED)
        assert not jumps(r, places(sc)) and len(sets(sc)) == 6
    whole(sc)
    path = str(tmp_path / "again.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    sc = _open(path)
    assert not jumps(r, places(sc)) and len(sets(sc)) == 6
    whole(sc)
    root = M.model()
    root.children = [c for c in root.children if c.node.name not in ("HOOK.ASM", "CROSS.ASM", "NUT.ASM")]
    M.G.write_step(root, str(tmp_path / "less.step"))
    newer(str(tmp_path / "less.step"))
    assert sets(sc) == ["Quill", "Block", "Lever"]             # what lost a part is ordinary joints now
    whole(sc)


def test_undo_and_redo(files):
    sc = _ready(files)
    bpy.ops.ed.undo_push(message="start")

    def now():
        s = bpy.context.scene
        return names(s), sets(s), places(s)
    states_ = [now()]
    for do in (lambda s: setattr(s.fresing.joints[1], "set_name", "Hk"),
               lambda s: set_to(joints.find(s, "Hk: turn"), 33),
               lambda s: (pick(s, "Spindle: turn"), press("screw_moves", moves="NUT_MOVES")),
               lambda s: (pick(s, "Hk: tilt 1"), press("joint_remove")),
               lambda s: (pick(s, "Drive shaft: shaft"), press("joint_set_apart"))):
        do(bpy.context.scene)
        bpy.ops.ed.undo_push(message="step")
        states_.append(now())
    for step, order in ((bpy.ops.ed.undo, states_[-2::-1]), (bpy.ops.ed.redo, states_[1:])):
        for want in order:
            step()
            got = now()
            assert got[:2] == want[:2] and not jumps(want[2], got[2])
        whole(bpy.context.scene)


def test_the_ball_turned_to_any_orientation(files):
    """What Turn by hand writes: 200 orientations at random, read off the hook itself."""
    sc = _ready(files, "BALL")
    r, rng = places(sc)["HOOK"], np.random.default_rng(3)
    for _ in range(CASES):
        axis = rng.normal(size=3)
        R = turn(axis, rng.uniform(-180, 180))
        S.ball_to(S.find(sc, "Hook"), R[:3, :3])
        got = places(sc)["HOOK"] @ np.linalg.inv(r)
        note("ball by hand deg", far_deg(got, R))
    assert WORST["ball by hand deg"] < 0.01
