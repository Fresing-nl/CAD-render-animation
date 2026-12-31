"""Task 0857c in Blender: the six ready joints on their test model (tools/make_test_ready_joints.py), each against the
machine's own sums at 200 positions – never against the app's –, and all that works on a joint: rename, limits, poses,
copy, model update, taking apart."""

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, copy, joint_sets as S, joints  # noqa: E402
from fresing_render.core import joint_sets as J  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
MODEL = os.path.join(HERE, "data", "test_ready_joints.step")
N = {"ball": (0, 0, 400), "joint": (600, 0, 300), "bend": math.radians(25), "spindle": (1100, 0, 150), "quill": (1500, 0, 300),
     "table": (1900, 0, 120), "slope": math.radians(20), "slot": (-20, 80)}
SECOND = np.array((math.cos(N["bend"]), math.sin(N["bend"]), 0.0))
ALONG = np.array((math.cos(N["slope"]), 0.0, math.sin(N["slope"])))
PIN = np.array((2360.0, 0.0, 180.0)) + 20 * ALONG
CASES = 200


def part(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def at(sc, name, point):
    """A click on the spot of a part nearest to ``point`` (mm)."""
    ob = part(sc, name)
    ok, loc, normal, i = ob.closest_point_on_mesh(ob.matrix_world.inverted() @ (Vector(point) / 1000))
    assert ok
    return S.click(ob, i, ob.matrix_world @ loc, ob.matrix_world.to_3x3() @ normal)


def clicks_b():
    return np.array(N["joint"]) + SECOND * 80 + (0, 0, 10)


def clicks(sc, kind):
    b = clicks_b()
    return {"BALL": lambda: [at(sc, "BENCH", (0, 20, 400))],
            "UNIVERSAL": lambda: [at(sc, "SHAFT A", (500, 0, 310)), at(sc, "SHAFT B", b), at(sc, "CROSS", (600, 0, 329))],
            "SCREW": lambda: [at(sc, "SPINDLE", (1200, 0, 160)), at(sc, "NUT", (1120, -25, 150))],
            "CYLINDRICAL": lambda: [at(sc, "QUILL", (1500, -15, 380))],
            "FLAT": lambda: [at(sc, "BENCH", (1800, -100, 120))],
            "SLOT": lambda: [at(sc, "LEVER", tuple(PIN + (0, 20, 8))), at(sc, "BENCH", (2410, 6, 190))]}[kind]()


MOVES = {"BALL": "HOOK.ASM", "CYLINDRICAL": "QUILL.ASM", "FLAT": "PLATE.ASM", "SLOT": "LEVER.ASM"}


def make(sc, kind, name="Thing", **more):
    got = S.make(sc, kind, clicks(sc, kind), [part(sc, MOVES[kind])] if kind in MOVES else (), name=name, **more)
    bpy.context.view_layer.update()
    return S.find(sc, got["name"])


@pytest.fixture(scope="module")
def saved(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft") == {"FINISHED"}
    path = str(tmp_path_factory.mktemp("ready") / "plain.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    yield path
    fresing_render.unregister()


@pytest.fixture()
def sc(saved):
    bpy.ops.wm.open_mainfile(filepath=saved)
    bpy.context.view_layer.update()
    return bpy.context.scene


def put(sc, st, **v):
    """Slider values: degrees / mm."""
    for k, x in v.items():
        j = st.by[k]
        joints.set_value(j, joints.from_display(j.kind, x))
    bpy.context.view_layer.update()


def move(sc, name, rest):
    """4 x 4 how the part has moved from ``rest``, translation in mm."""
    D = np.array(part(sc, name).matrix_world @ rest[name].inverted())
    D[:3, 3] *= 1000
    return D


def rests(sc):
    return {o.get(build.PROP_NAME): o.matrix_world.copy() for o in sc.objects if o.get(build.PROP_KIND) == "part"}


def spin(axis, deg, about=(0, 0, 0)):
    a = np.array(axis, float) / np.linalg.norm(axis)
    M = np.eye(4)
    M[:3, :3] = np.array(Matrix.Rotation(math.radians(deg), 3, Vector(a)))
    M[:3, 3] = np.array(about) - M[:3, :3] @ np.array(about, float)
    return M


def shift(v):
    M = np.eye(4)
    M[:3, 3] = v
    return M


def far(A, B, near):
    """The largest distance (mm) between where A and B put the corners of a 200 mm cube round ``near``."""
    c = np.array([[*(np.array(near) + d), 1.0] for d in np.array(np.meshgrid(*[(-100, 100)] * 3)).reshape(3, -1).T])
    return float(np.linalg.norm((c @ A.T - c @ B.T)[:, :3], axis=1).max())


def lines(st):
    """{role: direction of its arrow}."""
    return {k: np.array(j.frame.matrix_world.to_3x3().col[2]) for k, j in st.by.items()}


def test_ball_200(sc):
    rest, rng, worst = rests(sc), np.random.default_rng(1), 0.0
    st = make(sc, "BALL")
    d = lines(st)
    assert abs(d["turn"][2]) > 0.9999                         # it hangs: its own line is upright
    c = N["ball"]
    for _ in range(CASES):
        a, b, t = rng.uniform(-180, 180, 3)
        put(sc, st, tilt1=a, tilt2=b, turn=t)
        want = spin(d["tilt1"], a, c) @ spin(d["tilt2"], b, c) @ spin(d["turn"], t, c)
        worst = max(worst, far(move(sc, "HOOK", rest), want, c))
        put(sc, st, tilt1=0, tilt2=0, turn=0)
    print(f"ball: {worst:.6f} mm")
    assert worst < 0.001


def test_universal_200(sc):
    """What a real one does: the cross's two pins stay in both forks. Nothing of the app's sums here."""
    rest = rests(sc)
    st = make(sc, "UNIVERSAL")
    c, p1, p2 = N["joint"], np.array((0.0, 0.0, 1.0)), np.array((SECOND[1], -SECOND[0], 0.0))
    worst = {"fork 1": 0.0, "fork 2": 0.0, "exact": 0.0, "place": 0.0}
    way = lines(st)
    assert np.allclose(way["in"], (1, 0, 0), atol=1e-6) and np.allclose(way["out"], SECOND, atol=1e-6)
    for i in range(CASES):
        t = -720 + 1440 * i / (CASES - 1)
        put(sc, st, **{"in": t})
        A, B, X = (move(sc, n, rest) for n in ("SHAFT A", "SHAFT B", "CROSS"))
        deg = lambda u, v: math.degrees(math.asin(min(1.0, np.linalg.norm(np.cross(u, v)))))      # noqa: E731
        worst["fork 1"] = max(worst["fork 1"], deg(A[:3, :3] @ p1, X[:3, :3] @ p1))
        worst["fork 2"] = max(worst["fork 2"], deg(B[:3, :3] @ p2, X[:3, :3] @ p2))
        # tan(out) = tan(in) / cos(bend), measured from where the first fork's pin is square to both shafts
        th = math.radians(t)
        want = math.degrees(math.atan2(math.sin(th) * math.cos(N["bend"]), math.cos(th)))
        alt = math.degrees(math.atan2(math.sin(th), math.cos(th) * math.cos(N["bend"])))
        got = math.degrees(math.atan2(np.cross(p2, B[:3, :3] @ p2) @ SECOND, p2 @ (B[:3, :3] @ p2)))
        worst["exact"] = max(worst["exact"], min(abs((got - w + 180) % 360 - 180) for w in (want, alt)))
        worst["place"] = max(worst["place"], *(np.linalg.norm((M @ (*c, 1.0))[:3] - c) for M in (A, B, X)))
    print({k: round(v, 5) for k, v in worst.items()})
    assert worst["fork 1"] < 0.002 and worst["fork 2"] < 0.01 and worst["exact"] < 0.01 and worst["place"] < 0.001


@pytest.mark.parametrize("moves", ["NUT_SLIDES", "SPINDLE_MOVES", "NUT_MOVES"])
@pytest.mark.parametrize("hand", ["RIGHT", "LEFT"])
def test_screw_200(sc, moves, hand):
    rest, rng, worst = rests(sc), np.random.default_rng(2), 0.0
    st = make(sc, "SCREW", moves=moves, hand=hand)
    assert st.by["along"].set_pitch == pytest.approx(4.0)     # Ø20
    c, x = N["spindle"], np.array((1.0, 0.0, 0.0))
    assert np.allclose(lines(st)["turn"], x, atol=1e-6)
    for _ in range(CASES // 2):
        t = rng.uniform(-3600, 3600)
        put(sc, st, turn=t)
        go = 4.0 * t / 360 * (1 if hand == "RIGHT" else -1)   # a right-hand thread: turned about its line it goes along it
        T, S_ = spin(x, t, c), move(sc, "SPINDLE", rest)
        n = move(sc, "NUT", rest)
        want = {"NUT_SLIDES": (T, shift(-go * x)), "SPINDLE_MOVES": (shift(go * x) @ T, np.eye(4)),
                "NUT_MOVES": (np.eye(4), shift(go * x) @ T)}[moves]
        worst = max(worst, far(S_, want[0], c), far(n, want[1], c))
        # the thread itself: how far the nut is along the spindle for how far it is turned on it
        rel = np.linalg.inv(S_) @ n
        turned = math.atan2(rel[2, 1], rel[1, 1])
        assert math.cos(turned - 2 * math.pi * (rel @ (*c, 1.0) - (*c, 1.0))[0] / 4.0 * (1 if hand == "RIGHT" else -1)) > 1 - 1e-6
    print(f"screw {moves} {hand}: {worst:.6f} mm")
    assert worst < 0.01


def test_cylindrical_200(sc):
    rest, rng, worst = rests(sc), np.random.default_rng(3), 0.0
    st = make(sc, "CYLINDRICAL")
    for _ in range(CASES):
        a, t = rng.uniform(-200, 200), rng.uniform(-720, 720)
        put(sc, st, along=a, turn=t)
        worst = max(worst, far(move(sc, "QUILL", rest), shift((0, 0, a)) @ spin((0, 0, 1), t, N["quill"]), N["quill"]))
    print(f"cylindrical: {worst:.6f} mm")
    assert worst < 0.001


def test_flat_200(sc):
    rest, rng, worst = rests(sc), np.random.default_rng(4), 0.0
    st = make(sc, "FLAT")
    d = lines(st)
    assert np.allclose(d["x"], (1, 0, 0), atol=1e-5) and np.allclose(d["y"], (0, 1, 0), atol=1e-5)
    for _ in range(CASES):
        x, y, t = rng.uniform(-200, 200), rng.uniform(-200, 200), rng.uniform(-360, 360)
        put(sc, st, x=x, y=y, turn=t)
        D = move(sc, "PLATE", rest)
        want = shift((x, y, 0)) @ spin((0, 0, 1), t, N["table"])
        worst = max(worst, far(D, want, N["table"]))
        assert abs(D[2, 3]) < 1e-3 and D[2, 2] > 1 - 1e-6     # it stays flat on the table
    print(f"flat: {worst:.6f} mm")
    assert worst < 0.001


def test_slot_200(sc):
    rest, rng, worst = rests(sc), np.random.default_rng(5), 0.0
    st = make(sc, "SLOT")
    j = st.by["along"]
    assert (j.slide_min * 1000, j.slide_max * 1000) == (pytest.approx(-20, abs=2e-3), pytest.approx(80, abs=2e-3))
    assert j.use_limits and np.allclose(lines(st)["along"], ALONG, atol=1e-6)
    for _ in range(CASES):
        a, t = rng.uniform(-40, 100), rng.uniform(-180, 180)
        put(sc, st, along=a, turn=t)
        a = min(max(a, -20), 80)                              # the slot's ends stop it
        worst = max(worst, far(move(sc, "LEVER", rest), shift(ALONG * a) @ spin((0, 1, 0), t, PIN), PIN))
    print(f"slot: {worst:.6f} mm")
    assert worst < 0.005


def test_a_ball_goes_through_90_by_hand(sc):
    """A tilt right over the pole and on, and 200 random orientations: where it is put, it stands."""
    st, rng = make(sc, "BALL"), np.random.default_rng(6)
    A, _sign = S.ball_lines(st)
    put(sc, st, turn=30, tilt1=20)
    R, biggest = S.ball_way(st), 0.0
    step = J.rotation(A[1] * 0.96 + A[0] * 0.28, math.radians(2))
    for _ in range(180):
        R = step @ R
        assert S.ball_to(st, R)
        bpy.context.view_layer.update()
        biggest = max(biggest, float(np.abs(S.ball_way(st) - R).max()))
    for _ in range(CASES):
        R = J.rotation(rng.normal(size=3), rng.uniform(-3, 3)) @ R
        assert S.ball_to(st, R)
        biggest = max(biggest, float(np.abs(S.ball_way(st) - R).max()))
    assert biggest < 2e-5                                     # (places are kept in single precision)


def test_limits_hold_a_ball_turned_by_hand(sc):
    st = make(sc, "BALL")
    joints.set_limits(st.by["tilt1"], -0.3, 0.3)
    A, _s = S.ball_lines(st)
    assert not S.ball_to(st, J.rotation(A[0], 1.0))
    assert joints.get_value(st.by["tilt1"]) == pytest.approx(0.3)


def test_one_row_and_its_name(sc):
    make(sc, "BALL", "Hook")
    make(sc, "UNIVERSAL", "Drive")
    js = sc.fresing.joints
    order, hidden = S.rows(sc, 0)
    assert sorted(order) == list(range(6)) and len(hidden) == 4 and S.count(sc) == 2
    assert js[0].name == "Hook: tilt 1" and 0 not in hidden
    _o, hidden = S.rows(sc, js.find("Hook: turn"))
    assert js.find("Hook: turn") not in hidden and 0 in hidden
    pose = sc.fresing.poses.add()
    v = pose.joints.add()
    v.joint = "Drive: shaft"
    js[js.find("Drive: cross")].set_name = "Prop shaft"        # typed in the row, whichever joint stands for it
    st = S.find(sc, "Prop shaft")
    assert st.names == ["Prop shaft: shaft", "Prop shaft: cross", "Prop shaft: second shaft"]
    assert v.joint == "Prop shaft: shaft" and st.by["out"].follows == "Prop shaft: shaft"
    js[0].set_name = "Prop shaft"                              # taken: the old one stays
    assert S.find(sc, "Hook") is not None and js[0].name == "Hook: tilt 1" and js[0].set_name == "Hook"
    js[0].set_name = "  "
    assert js[0].set_name == "Hook"
    make(sc, "CYLINDRICAL", "Hook")
    assert S.find(sc, "Hook 2").kind.key == "CYLINDRICAL"


def test_remove_apart_and_what_is_left(sc):
    rest = rests(sc)
    st = make(sc, "SCREW", "Jack")
    put(sc, st, turn=500)
    S.remove(sc, S.find(sc, "Jack"))
    bpy.context.view_layer.update()
    assert not len(sc.fresing.joints) and far(move(sc, "NUT", rest), np.eye(4), N["spindle"]) < 1e-3
    st = make(sc, "BALL", "Hook")
    put(sc, st, tilt1=20, turn=40)
    was = part(sc, "HOOK").matrix_world.copy()
    names = S.take_apart(sc, S.find(sc, "Hook"))
    bpy.context.view_layer.update()
    assert not S.every(sc) and len(names) == 3 and S.count(sc) == 3
    assert (part(sc, "HOOK").matrix_world.translation - was.translation).length < 1e-9
    assert not S.why_not(sc, joints.find(sc, names[0]))


def test_a_joint_taken_out_leaves_ordinary_joints(sc):
    st = make(sc, "FLAT", "Skid")
    joints.remove(sc, st.by["y"])
    assert not S.every(sc) and S.count(sc) == 2
    order, hidden = S.rows(sc, 0)
    assert len(order) == 2 and not hidden


def test_two_universal_joints_on_one_shaft(sc):
    """The first shaft had a joint already: it stays its own, turns the universal joint, and says so."""
    j = joints.create(sc, "ROTATE", [part(sc, "SHAFT A.ASM")], Vector((0.5, 0, 0.3)), Vector((-1, 0, 0)), name="Motor")
    joints.set_value(j, 0.4)
    bpy.context.view_layer.update()
    st = make(sc, "UNIVERSAL", "Drive")
    assert st.names == ["Drive: cross", "Drive: second shaft"] and st.lead.name == "Motor" and not st.sliders
    assert S.why_not(sc, joints.find(sc, "Motor")) and S.led_by(sc, joints.find(sc, "Motor"))[0].name == "Drive"
    joints.set_value(joints.find(sc, "Motor"), 0.0)
    bpy.context.view_layer.update()
    rest = rests(sc)
    p1, p2 = np.array((0.0, 0.0, 1.0)), np.array((SECOND[1], -SECOND[0], 0.0))
    for t in np.linspace(-7, 7, 60):
        joints.set_value(joints.find(sc, "Motor"), t)
        bpy.context.view_layer.update()
        A, B, X = (move(sc, n, rest)[:3, :3] for n in ("SHAFT A", "SHAFT B", "CROSS"))
        assert np.linalg.norm(np.cross(A @ p1, X @ p1)) < 1e-4 and np.linalg.norm(np.cross(B @ p2, X @ p2)) < 2e-4


def test_refusals_in_words(sc):
    def why(kind, cl, movers=()):
        n = len(sc.fresing.joints)
        with pytest.raises(RuntimeError) as e:
            S.make(sc, kind, cl, [part(sc, m) for m in movers])
        assert len(sc.fresing.joints) == n
        return str(e.value)
    assert "no ball" in why("BALL", [at(sc, "QUILL", (1500, -15, 380))], ["HOOK.ASM"])
    assert "should move" in why("BALL", clicks(sc, "BALL"))
    assert "round face" in why("CYLINDRICAL", [at(sc, "BENCH", (1800, -100, 120))], ["QUILL.ASM"])
    assert "flat face" in why("FLAT", [at(sc, "QUILL", (1500, -15, 380))], ["PLATE.ASM"])
    assert "no hole" in why("SCREW", [at(sc, "SPINDLE", (1200, 0, 160)), at(sc, "PLATE", (1900, 0, 140))])
    assert "pass each other" in why("UNIVERSAL", [at(sc, "SPINDLE", (1200, 0, 160)), at(sc, "SHAFT B", clicks_b()),
                                                  at(sc, "CROSS", (600, 0, 329))])
    assert "Neither" in why("SLOT", clicks(sc, "SLOT"), ["PLATE.ASM"])
    assert "clicked twice" in why("SCREW", [at(sc, "SPINDLE", (1200, 0, 160)), at(sc, "SPINDLE", (1100, 0, 160))])
    make(sc, "SCREW")
    assert "already moves" in why("SCREW", clicks(sc, "SCREW"))


def test_a_click_on_the_pin_s_head(sc):
    """Only its head (Ø28) can be seen, wider than the slot (Ø16): the pin under it is taken."""
    c = [at(sc, "LEVER", tuple(PIN + (-13.9, -15, 0))), clicks(sc, "SLOT")[1]]
    st = S.find(sc, S.make(sc, "SLOT", c, [part(sc, "LEVER.ASM")], name="Head")["name"])
    assert st.by["along"].slide_max * 1000 == pytest.approx(80, abs=2e-3)


def test_the_slotted_part_moves(sc):
    """The other way round: the pin stands still, the slotted part turns about it and runs over it."""
    pin, slot = clicks(sc, "SLOT")
    with pytest.raises(RuntimeError, match="both on what should move"):
        S.make(sc, "SLOT", [pin, slot], [part(sc, "LEVER.ASM"), part(sc, "BENCH.ASM")])
    st = S.find(sc, S.make(sc, "SLOT", [pin, slot], [part(sc, "BENCH.ASM")], name="Link")["name"])
    assert S.order(st) == ("turn", "along")
    j = st.by["along"]
    assert (j.slide_min * 1000, j.slide_max * 1000) == (pytest.approx(-80, abs=2e-3), pytest.approx(20, abs=2e-3))
    rest = rests(sc)
    for a, t in ((-80, 30), (20, -50)):
        put(sc, st, along=a, turn=t)
        D = move(sc, "BENCH", rest)
        end = PIN - ALONG * a                                 # the spot of the slot that is over the pin now
        assert np.linalg.norm((D @ (*end, 1.0))[:3] - PIN) < 0.005


def test_what_a_screw_moves_can_be_changed(sc):
    rest = rests(sc)
    st = make(sc, "SCREW", "Jack")
    joints.set_limits(st.by["turn"], -20.0, 20.0)
    st.by["along"].set_pitch = 6.0
    st.by["along"].set_hand = "LEFT"
    assert st.by["along"].couple_ratio == pytest.approx(6.0)
    x = np.array((1.0, 0.0, 0.0))
    for moves in ("SPINDLE_MOVES", "NUT_MOVES", "SPINDLE_MOVES", "NUT_SLIDES"):
        S.set_moves(sc, S.find(sc, "Jack"), moves)
        st = S.find(sc, "Jack")
        assert st.by["along"].set_moves == moves and st.by["along"].set_hand == "LEFT" and len(st.names) == 2
        put(sc, st, turn=360)
        far_ = {"NUT_SLIDES": ("NUT", 6), "SPINDLE_MOVES": ("SPINDLE", -6), "NUT_MOVES": ("NUT", -6)}[moves]
        D = move(sc, far_[0], rest)
        assert np.linalg.norm(D[:3, 3] + D[:3, :3] @ N["spindle"] - np.array(N["spindle"]) - far_[1] * x) < 0.005, moves
        still = {"NUT_SLIDES": None, "SPINDLE_MOVES": "NUT", "NUT_MOVES": "SPINDLE"}[moves]
        assert still is None or far(move(sc, still, rest), np.eye(4), N["spindle"]) < 1e-3
        assert joints.get_value(st.by["turn"]) == pytest.approx(2 * math.pi) and st.by["turn"].rot_max == pytest.approx(20.0)


def test_a_copy_has_sets_of_its_own(sc):
    for kind, name in (("BALL", "Hook"), ("UNIVERSAL", "Drive"), ("SCREW", "Jack")):
        make(sc, kind, name)
    objs = [part(sc, n + ".ASM") for n in ("HOOK", "SHAFT A", "CROSS", "SHAFT B", "SPINDLE", "NUT")]
    copy.paste(sc, objs)
    bpy.context.view_layer.update()
    assert sorted(st.name for st in S.every(sc)) == ["Drive", "Drive (2)", "Hook", "Hook (2)", "Jack", "Jack (2)"]
    two = S.find(sc, "Drive (2)")
    assert two.names == ["Drive (2): shaft", "Drive (2): cross", "Drive (2): second shaft"] and two.lead.name == two.names[0]
    assert len({st.id for st in S.every(sc)}) == 6


def test_a_model_update_keeps_them(sc):
    for kind in J.KINDS:
        make(sc, kind, kind.title())
    put(sc, S.find(sc, "Ball"), tilt1=12)
    ids = {st.name: st.id for st in S.every(sc)}
    root = build.model_roots(sc)[0]
    assert bpy.ops.fresing.import_step(filepath=MODEL, quality="draft", update_root=root.name) == {"FINISHED"}
    bpy.context.view_layer.update()
    assert {st.name: st.id for st in S.every(sc)} == ids
    assert joints.get_value(S.find(sc, "Ball").by["tilt1"]) == pytest.approx(math.radians(12), abs=1e-6)


def test_a_shaft_that_moved_gets_new_numbers(sc):
    """Another bend than drawn at first (a new revision): the curves are worked out for the new one."""
    st = make(sc, "UNIVERSAL", "Drive")
    o, _d = joints.axis_world(st.by["out"])
    way = Vector((math.cos(math.radians(40)), math.sin(math.radians(40)), 0.0))
    joints.set_axis(sc, st.by["out"], o, way)
    assert S.refresh(sc) == []
    st = S.find(sc, "Drive")
    want = math.degrees(math.atan2(math.sin(math.radians(45)), math.cos(math.radians(45)) * math.cos(math.radians(40))))
    joints.set_value(st.by["in"], math.radians(45))
    got = math.degrees(joints.get_value(st.by["out"]))
    other = math.degrees(math.atan2(math.sin(math.radians(45)) * math.cos(math.radians(40)), math.cos(math.radians(45))))
    assert min(abs(got - want), abs(got - other)) < 0.02



def test_saved_and_opened_again(sc, tmp_path):
    for kind in J.KINDS:
        make(sc, kind, kind.title())
    was = {st.name: (st.id, st.names, st.kind.key) for st in S.every(sc)}
    path = str(tmp_path / "sets.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    assert {st.name: (st.id, st.names, st.kind.key) for st in S.every(bpy.context.scene)} == was and len(was) == 6


def test_the_3d_page_moves_them_the_same(sc, tmp_path):
    from fresing_render.blender import lead_motions, web3d
    from fresing_render.core import lead_motions as lm, web3d as core, web3d_env, web3d_lead
    for kind, name in (("BALL", "Hook"), ("UNIVERSAL", "Drive"), ("SCREW", "Jack")):
        make(sc, kind, name)
    lead_motions.add(sc, "Swing", [lm.Row(n, 0.0, math.radians(d)) for n, d in zip(S.find(sc, "Hook").names, (30, -50, 100))])
    lead_motions.add(sc, "Run", [lm.Row("Drive: shaft", 0.0, math.radians(300)), lm.Row("Jack: turn", 0.0, math.radians(2000))])
    job = web3d.Job(sc, str(tmp_path / "sets.glb"), size=256, hide_names=False, animation=False, light="LIVE")
    out = job.run()
    doc, binary = core.read_glb(open(out["path"], "rb").read())
    lead = web3d_env.page_settings(open(out["html"], encoding="utf-8").read())["lead"]
    names = [x["name"] for x in lead["motions"]]
    assert names == ["Swing", "Run"], (names, repr(out))
    for name in ("Swing", "Run"):
        for p in (13.0, 47.0, 100.0):
            lead_motions.apply(sc, sc.fresing.lead_motions[name], p, refresh=True)
            bpy.context.view_layer.update()
            want = np.array([np.array(ob.matrix_world) for ob, _n in job._nodes])
            got = web3d_lead.page_places(doc, binary, lead, [n for _o, n in job._nodes], [(names.index(name), p)])
            assert np.linalg.norm(got[:, :3, 3] - want[:, :3, 3], axis=1).max() < 5e-4, (name, p)
            assert np.abs(got[:, :3, :3] - want[:, :3, :3]).max() < 6e-3, (name, p)
        lead_motions.apply(sc, sc.fresing.lead_motions[name], 0.0, refresh=True)


def test_the_review_has_nothing_to_say(sc):
    from fresing_render.blender import review_motions
    from fresing_render.core import review_checks as C
    for kind in J.KINDS:
        make(sc, kind, kind.title())
    said = [(j.name, c) for j in sc.fresing.joints for c in review_motions._joint_checks(sc, j, False, None, {})]
    assert len(said) >= 15 and not [x for x in said if x[1]["level"] != C.FINE]


def test_the_same_set_up_on_a_copy_that_has_none(sc):
    """Use this set-up on…: the ready joint goes onto its twin as one, with a name of its own and its own numbers."""
    from fresing_render.blender import same_setup
    make(sc, "BALL", "Hook")
    copy.paste(sc, [part(sc, "HOOK.ASM")])
    S.remove(sc, S.find(sc, "Hook (2)"))                       # the twin without a set-up
    bpy.context.view_layer.update()
    src = next(o for o in joints.members(S.find(sc, "Hook").by["turn"]))
    f = same_setup.find(sc, src)
    assert len(f["same"]) == 1, f
    r = same_setup.apply(sc, src, [d["name"] for d in f["same"]])
    assert r["joints"] == 3 and len(S.every(sc)) == 2 and len({st.id for st in S.every(sc)}) == 2
    other = next(st for st in S.every(sc) if st.name != "Hook")
    assert other.name.startswith("Hook ") and other.names == [f"{other.name}: {w}" for w in ("tilt 1", "tilt 2", "turn")]


def test_find_joints_sees_the_ball(sc):
    """The hook's socket and the bench's ball prove a ball joint: one row, made as a ready joint, no limits."""
    from fresing_render.blender import auto_joints as A
    from fresing_render.core import find_joints as F
    rest = rests(sc)
    A.look(sc)
    rows = {r.name: r for r in A.rows()}
    assert [n for n, r in rows.items() if r.kind == F.BALL] == ["HOOK.ASM"]
    assert rows["HOOK.ASM"].ticked and not rows["HOOK.ASM"].doubts and A.way(rows["HOOK.ASM"].id) is None
    for r in A.rows():
        r.ticked = r.name == "HOOK.ASM"
    res = A.make(sc, record=False)
    assert not res["failed"] and [st.kind.key for st in S.every(sc)] == ["BALL"]
    st = S.every(sc)[0]
    assert res["made"][0][2] in st.names
    put(sc, st, tilt1=30, tilt2=-20)
    assert np.linalg.norm((move(sc, "HOOK", rest) @ (*N["ball"], 1.0))[:3] - N["ball"]) < 1e-3
    A.look(sc)
    make(sc, "UNIVERSAL")
    A.look(sc)                                                 # they are there now
    assert not [r.name for r in A.rows() if "HOOK" in r.name or "SHAFT" in r.name]


def test_a_rod_with_two_balls_is_no_ball_joint():
    from fresing_render.blender import auto_joints as A
    from fresing_render.core import find_joints as F
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_ball_ends_a.step"), quality="draft") == {"FINISHED"}
    A.look(bpy.context.scene)
    print([(r.kind, r.name) for r in A.rows()])
    assert not [r for r in A.rows() if r.kind == F.BALL and "ROD" in r.name]


def test_the_panel_draws_every_ready_joint(sc):
    """Every joint of every kind picked, all folds open: no missing setting, button or argument."""
    from types import SimpleNamespace
    from test_blender import FakeLayout
    from fresing_render.blender import ui, ui_joint_sets, ui_motion
    for kind in J.KINDS:
        make(sc, kind, kind.title())
    errors = []
    was, ui._OPEN_FOLDS = ui._OPEN_FOLDS, True
    try:
        for cls in (ui_motion.FRESING_PT_joints, ui_joint_sets.FRESING_PT_joint_kinds):
            for i in range(len(sc.fresing.joints)):
                sc.fresing.joints_index = i
                cls.draw(SimpleNamespace(layout=FakeLayout(errors)), bpy.context)
        ul = SimpleNamespace(bitflag_filter_item=1 << 30, filter_name="")
        flags, _order = ui_motion.FRESING_UL_joints.filter_items(ul, bpy.context, sc.fresing, "joints")
        assert sum(1 for f in flags if f) == 6
        for j in sc.fresing.joints:
            ui_motion.FRESING_UL_joints.draw_item(ul, bpy.context, FakeLayout(errors), sc.fresing, j, 0, sc.fresing, "joints_index")
    finally:
        ui._OPEN_FOLDS = was
    assert not [e for e in errors if '["' not in e], errors        # (a slider is a custom property)


def test_the_search_finds_a_ready_joint_by_any_of_its_joints(sc):
    from types import SimpleNamespace
    from fresing_render.blender import ui_motion
    make(sc, "BALL", "Hook")
    make(sc, "FLAT", "Block")
    for typed, want in (("tilt 2", "Hook"), ("hook", "Hook"), ("slide 1", "Block"), ("nothing", None)):
        ul = SimpleNamespace(bitflag_filter_item=1 << 30, filter_name=typed)
        flags, _o = ui_motion.FRESING_UL_joints.filter_items(ul, bpy.context, sc.fresing, "joints")
        assert [j.set_name for j, f in zip(sc.fresing.joints, flags) if f] == ([want] if want else []), typed


def test_what_a_screw_carried_is_said_when_it_stays_behind(sc):
    make(sc, "SCREW", "Spindle")
    for n in ("Spindle: turn", "Spindle: travel"):
        joints.set_base(sc, joints.find(sc, n), part(sc, "QUILL.ASM"))
    got = S.set_moves(sc, S.find(sc, "Spindle"), J.SPINDLE_MOVES)
    assert "no longer rides on" in got["notes"][0] and "NUT" in got["notes"][0]
    assert joints.find(sc, "Spindle: turn").base == part(sc, "QUILL.ASM")
    assert not S.set_moves(sc, S.find(sc, "Spindle"), J.NUT_SLIDES)["notes"]
    assert {joints.find(sc, n).base for n in ("Spindle: turn", "Spindle: travel")} == {part(sc, "QUILL.ASM")}


def test_esc_queued_after_turn(sc, tmp_path, monkeypatch):
    """Run the UI check before Blender delivers Esc, then deliver it to the real operator."""
    import importlib.util
    from types import SimpleNamespace
    from fresing_render.blender.ops_joint_sets import FRESING_OT_ball_turn as Turn

    st = make(sc, "BALL")
    put(sc, st, tilt1=12, turn=-20)
    before = S.ball_values(st)
    area = next(a for a in bpy.context.screen.areas if a.type == "VIEW_3D")
    queue = []
    win = SimpleNamespace(modal_operators=[], event_simulate=lambda **kw: queue.append(SimpleNamespace(**kw)),
                          cursor_modal_set=lambda _: None, cursor_modal_restore=lambda: None)
    ctx = SimpleNamespace(scene=sc, area=area, screen=bpy.context.screen, window=win, workspace=bpy.context.workspace,
                          window_manager=SimpleNamespace(modal_handler_add=win.modal_operators.append))

    class Hand:
        bl_idname = Turn.bl_idname
        _turn, _end = Turn._turn, Turn._end

    hand = Hand()
    with monkeypatch.context() as patch:
        patch.setenv("UITEST_OUT", str(tmp_path))
        patch.setattr(bpy.app.timers, "register", lambda *a, **kw: None)
        patch.setattr(sys, "path", sys.path.copy())
        path = os.path.join(HERE, "..", "tools", "ui_test_ready_joints.py")
        spec = importlib.util.spec_from_file_location("readyjoints", path)
        ui = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(ui)
    ui.named = lambda name: part(sc, name)
    ui.ui = lambda: (win, area, None, None)
    ui.shot = ui.start = ui.drag = lambda *a: None
    with ui.LOG:
        ui.STATE.update(rest=part(sc, "HOOK").matrix_world.to_quaternion(), at=(100, 60))
        assert Turn.invoke(hand, ctx, SimpleNamespace(mouse_x=0, mouse_y=0)) == {"RUNNING_MODAL"}
        assert ui.s_turn_moved() == "again" and not queue
        move = SimpleNamespace(type="MOUSEMOVE", value="NOTHING", mouse_x=100, mouse_y=60, ctrl=False, shift=False)
        assert Turn.modal(hand, ctx, move) == {"RUNNING_MODAL"}
        bpy.context.view_layer.update()
        ui.s_turn_moved()
        assert ui.RESULTS[-1][1] and queue[0].type == "ESC"
        assert ui.s_turn_back() == "again"
        assert Turn.modal(hand, ctx, queue[0]) == {"CANCELLED"}
        win.modal_operators.clear()
        assert S.ball_values(st) == pytest.approx(before)
        ui.s_turn_back()
        assert ui.RESULTS[-1][:2] == ("Esc puts it back", True)
