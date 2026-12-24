"""Task 0835d (review 0829c, findings 6 and 16): wheels turn by how the cable runs over them at each moment – dragged,
paid out, or both –, and a free end over plain rollers goes with the last of them when the model moves.

test_carried.step (tools/make_test_carried.py): a CARRIAGE with a CLAMP, two DECK ROLLERs, an END POST; test_moving.step
(tools/make_test_moving.py): a trolley carries a cable's end over a horn into the sea, a winch keeps its lift wire tight."""
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import fresing_render  # noqa: E402
import make_test_carried as M  # noqa: E402
from fresing_render.blender import (animation, build, drawn, flex, hover, joints, paths, paths_rollers, place,  # noqa: E402
                                    ui_paths)

MM = 0.001
R = M.ROLLER_R * MM
DRAG = 3.0                              # m the carriage moves away from the rollers, 0 … 2 s
FPS = 25


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def named(sc, name, k=0):
    return [o for o in sc.objects if o.get(build.PROP_NAME) == name][k]


def load(folder, model):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", model), quality="draft") == {"FINISHED"}
    update()
    return sc


def spot(sc, x, way):
    dg = bpy.context.evaluated_depsgraph_get()
    return drawn.spot(*hover.cast(sc, dg, Vector((x, 0.0, M.LINE_Z)) * MM, Vector((way, 0.0, 0.0)))[:4])


def carried(folder, start: str = "POST", end: bool = True):
    """The cable over both deck rollers: from the END POST to the carriage's clamp ("POST"), or from the clamp ("CLAMP")
    to the post or – without ``end`` – to a free end."""
    sc = load(folder, "test_carried.step")
    car = named(sc, "CARRIAGE.ASM")
    with joints._batch(sc, objs=[car]):
        j = joints.create(sc, "SLIDE", [car], Vector(M.CARRIAGE_O) * MM, Vector((1.0, 0.0, 0.0)), name="Travel")
        j.slide_min, j.slide_max, j.use_limits = 0.0, 5.0, True
    update()
    clamp, post = spot(sc, M.CLAMP_X - 500.0, 1), spot(sc, 500.0, -1)
    assert post["part"].get(build.PROP_NAME) == "END POST" and clamp["part"].get(build.PROP_NAME) == "CLAMP"
    wheels = [(named(sc, "DECK ROLLER", k), np.array((x, 0.0, M.ROLLER_Z + M.ROLLER_R)) * MM, False)
              for k, x in enumerate(M.ROLLERS_X)]
    a, b = (post, clamp) if start == "POST" else (clamp, post)
    paths.draw_cable(sc, a, wheels[::-1] if start == "POST" else wheels, b if end else None, name="Carried", look="POWER",
                     diameter=M.CABLE_D * MM)
    an = sc.fresing.animations.add()
    an.name, an.tail, an.fps = "Carry", 0.0, str(FPS)
    sc.fresing.animations_index = 0
    return sc


def rims(sc, steps, seconds) -> list:
    """Build ``steps`` = [(joint or None for the cable's speed, start, seconds, to)]; m of rim of both rollers at each of
    ``seconds``, positive the way paying out turns them."""
    animation.clear_keys(sc)
    an, it = sc.fresing.animations[0], paths.find(sc, "Carried")
    an.blocks.clear()
    for joint, start, dur, to in steps:
        b = an.blocks.add()
        b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", joint or it.joint, start, dur, "LINEAR"
        b.use_from, b.to_dist = True, to
    sign = {c.joint: math.copysign(1.0, joints.find(sc, c.joint).couple_ratio) for c in it.contacts}
    animation.bake(sc, an)
    out = []
    for t in seconds:
        sc.frame_set(sc.frame_start + int(round(t * FPS)))
        update()
        got = [joints.get_value(joints.find(sc, n)) * R * s for n, s in sign.items()]
        assert len(got) == 2 and got[0] == pytest.approx(got[1], abs=2e-3)
        out.append(got[0])
    return out


# ---------------------------------------------------------------------------------------------------------------------
# dragged, paid out, or both
# ---------------------------------------------------------------------------------------------------------------------

def test_three_metres_of_drag_are_three_metres_of_rim_whatever_is_paid_out(tmp_path):
    """The cable starts on the post, the carriage drags its far end 3 m: the rollers turn 3 m, also when a later step pays
    out (before 0835d they stood still as soon as any step paid out 1 mm)."""
    sc = carried(tmp_path)
    drag = ("Travel", 0.0, 2.0, DRAG)
    ok = dict(abs=0.006)
    assert rims(sc, [drag], [2]) == pytest.approx([3.0], **ok)
    assert rims(sc, [drag, (None, 2.0, 2.0, 0.001)], [1, 2, 4]) == pytest.approx([1.5, 3.0, 3.001], **ok)
    assert rims(sc, [drag, (None, 2.0, 2.0, 1.0)], [2, 3, 4]) == pytest.approx([3.0, 3.5, 4.0], **ok)
    # paid out first, dragged after it
    assert rims(sc, [(None, 0.0, 1.0, 1.0), ("Travel", 1.0, 2.0, DRAG)], [1, 3]) == pytest.approx([1.0, 4.0], **ok)
    # both at once: the longer of the two runs over the rollers
    assert rims(sc, [drag, (None, 0.0, 2.0, 1.0)], [1, 2]) == pytest.approx([1.5, 3.0], **ok)
    assert rims(sc, [drag, (None, 0.0, 2.0, 3.0)], [1, 2]) == pytest.approx([1.5, 3.0], **ok)
    assert rims(sc, [drag, (None, 0.0, 2.0, 4.0)], [1, 2]) == pytest.approx([2.0, 4.0], **ok)
    # half over each other
    assert rims(sc, [drag, (None, 1.0, 2.0, 1.0)], [1, 2, 3]) == pytest.approx([1.5, 3.0, 3.5], **ok)
    # there and back
    assert rims(sc, [drag, (None, 2.0, 1.0, 0.001), ("Travel", 3.0, 2.0, 0.0)], [2, 5]) == pytest.approx([3.0, 0.001],
                                                                                                      **ok)
    # only paid out: as the coupling says, and nothing is written
    assert rims(sc, [(None, 0.0, 2.0, 1.0)], [1, 2]) == pytest.approx([0.5, 1.0], abs=1e-4)
    assert not [j.name for j in sc.fresing.joints if j.motion is not None and paths_rollers.WAS in j.motion]
    animation.clear_keys(sc)
    it = paths.find(sc, "Carried")
    assert all(joints.find(sc, c.joint).follows == it.joint for c in it.contacts)


def test_a_cable_that_starts_on_the_carriage(tmp_path):
    """Clicked from the clamp: the carriage pulls the cable towards itself (−3 m); what it then pays out lies down behind
    it – the cable over the rollers runs back by that much; paid out while it drives off, the cable lies still."""
    sc = carried(tmp_path, "CLAMP")
    drag = ("Travel", 0.0, 2.0, DRAG)
    assert rims(sc, [drag, (None, 2.0, 2.0, 1.0)], [2, 4]) == pytest.approx([-3.0, -2.0], abs=0.006)
    assert rims(sc, [drag, (None, 0.0, 2.0, 3.0)], [1, 2]) == pytest.approx([0.0, 0.0], abs=0.006)


def test_which_end_holds():
    H = paths_rollers.held_far
    no, yes = np.zeros(6, bool), np.ones(6, bool)
    z = np.zeros(6)
    drag = np.array([0.1, 0.1, 0.1, 0.0, 0.0, 0.0])
    assert H(no, drag > 0, drag, z).all()                                   # (the steps that stand: it does not matter)
    assert H(no, drag > 0, drag, np.array([0, 0, 0, 0.1, 0.1, 0.1])).tolist() == [True] * 3 + [False] * 3
    assert not H(yes, no, drag, z).any() and not H(yes, yes, drag, z).any()
    assert not H(no, yes, drag, z, b_holds=False).any()                     # into the sea: nothing holds that end
    assert not H(no, yes, drag, z, b_free=True).any()                       # a free end holds nothing …
    assert H(yes, no, drag, z, a_free=True).all()                           # … then the other end does
    # easing apart: over one stretch the longer one counts, never the two peaks together
    t = np.linspace(0.0, 1.0, 51)
    d, p = np.diff(3.0 * t), np.diff(3.0 * (3 * t ** 2 - 2 * t ** 3))
    assert not H(np.zeros(50, bool), np.ones(50, bool), d, p).any()
    assert H(np.zeros(50, bool), np.ones(50, bool), d * 1.1, p).all()


# ---------------------------------------------------------------------------------------------------------------------
# a free end over plain rollers
# ---------------------------------------------------------------------------------------------------------------------

def in_model(sc, root) -> np.ndarray:
    update()
    it = paths.find(sc, "Carried")
    m = np.array(root.matrix_world.inverted() @ it.part.matrix_world)
    line = np.asarray(paths.shape_now(sc, it), dtype=float)
    return line @ m[:3, :3].T + m[:3, 3] if len(line) else line


def test_a_free_end_over_rollers_goes_with_the_model(tmp_path):
    """The model moved 5 m and turned: before 0835d the free end stayed behind in the world, 5 m off its rollers."""
    sc = carried(tmp_path, "CLAMP", end=False)
    root = build.model_roots(sc)[0]
    it = paths.find(sc, "Carried")
    rollers = [c for c in it.contacts if c.kind == "ROLLER"]
    assert it.b_free_end and [c.kind for c in it.contacts] == ["ROLLER", "ROLLER"]
    assert it.b_part == rollers[-1].carrier
    assert ui_paths.end_text(it, "b") == (f"End: free, stays with {rollers[-1].name}", False)
    was = in_model(sc, root)
    place.move(sc, [root], Matrix.Translation((0.0, 5.0, 0.0)) @ Matrix.Rotation(math.radians(30.0), 4, "Z"))
    now = in_model(sc, root)
    for k in (0, -1):
        assert np.linalg.norm(now[k] - was[k]) < 1e-4
    assert float(np.abs(now[:, 1]).max()) < 1e-4                        # on its rollers all the way
    # built there: the rollers turn by the drag as before
    assert rims(sc, [("Travel", 0.0, 2.0, DRAG)], [2]) == pytest.approx([-3.0], abs=0.006)
    # an end taken off its part, and the last roller off the list: the free end stays with what is last then
    animation.clear_keys(sc)
    paths.remove_contact(sc, paths.find(sc, "Carried"), 1)
    it = paths.find(sc, "Carried")
    assert it.b_part == it.contacts[0].carrier
    paths.set_end(sc, it, "A", None)
    it = paths.find(sc, "Carried")
    assert it.a_free_end and it.a_part == it.contacts[0].carrier


# ---------------------------------------------------------------------------------------------------------------------
# a cable on a moving quadrant (test_moving: the trolley with its sheave), rollers under it
# ---------------------------------------------------------------------------------------------------------------------

HORN_C, HORN_R = np.array((0.5, 1.2)), 2.0                              # (tools/make_test_moving.py, m, x and z)
SHEAVE_C, SHEAVE_R = np.array((8.0, 4.3)), 0.5
ROLL_R = 0.1


def horn_roller(sc, deg):
    """A roller Ø 200 under the cable on the horn, ``deg`` from the horn's top towards the sea."""
    a = math.radians(deg)
    c = HORN_C + (HORN_R - 0.06 - ROLL_R - 0.0002) * np.array((-math.sin(a), math.cos(a)))
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=ROLL_R, depth=0.4)
    ob = bpy.context.object
    ob.data.transform(Matrix.Rotation(math.radians(90.0), 4, "X"))
    ob.data["fr_axes"] = [0.0, 0.0, 0.0, 0.0, 1.0, 0.0, ROLL_R]            # (as the importer writes a round part's axis)
    ob.name = f"ROLLER {deg}"
    like = named(sc, "HORN")
    ob[build.PROP_KIND], ob[build.PROP_NAME], ob[build.PROP_UID] = like[build.PROP_KIND], ob.name, f"roller-{deg}"
    ob.parent = like.parent
    ob.matrix_world = Matrix.Translation((c[0], 0.0, c[1]))
    update()
    ob[build.PROP_CAD_BASIS] = ob[build.PROP_REST_BASIS] = [v for row in ob.matrix_basis for v in row]
    return ob


def on_the_way(travel: float, deg: float) -> float:
    """By hand: m of cable from over the sheave's top, round its front, to ``deg`` on the horn; the sheave ``travel`` aft.
    The straight between them is the crossing tangent: it leaves the sheave's underside and lands on the horn's top."""
    s = SHEAVE_C - (travel, 0.0)
    d = HORN_C - s
    far = float(np.hypot(*d))
    dip = math.atan2(-d[1], -d[0]) - math.asin((SHEAVE_R + HORN_R) / far)       # the straight's angle below the horizon
    straight = math.sqrt(far ** 2 - (SHEAVE_R + HORN_R) ** 2)
    return SHEAVE_R * (math.pi - dip) + straight + HORN_R * (math.radians(deg) - dip)


@pytest.fixture(scope="module")
def quadrant(tmp_path_factory):
    sc = load(tmp_path_factory.mktemp("moving"), "test_moving.step")
    paths.set_up_moving_model(sc)
    return sc


def test_a_kept_tight_wires_sheave_that_travels_along(quadrant):
    """The lift wire's head sheave rides on the trolley. While it travels 10.5 m the winch pays out 10.5 m and no wire runs
    over the sheave: it stands still (before 0835d it turned 21 m). Lowered, it turns by what the winch gives for that."""
    sc = quadrant
    animation.bake(sc, sc.fresing.animations[0])
    it = paths.find(sc, paths.MOVING_WIRE)
    c = next(c for c in it.contacts if c.kind == "SHEAVE")
    j, travel = joints.find(sc, c.joint), joints.find(sc, "Travel")
    sign = math.copysign(1.0, j.couple_ratio) if j.follows else 1.0
    worst, most = 0.0, 0.0
    for f in range(sc.frame_start, sc.frame_end + 1, 5):
        sc.frame_set(f)
        update()
        rim = abs(joints.get_value(j)) * 0.15015 * sign
        want = paths.tight_payout(sc, paths.find(sc, paths.MOVING_WIRE)) - joints.get_value(travel)
        worst, most = max(worst, abs(rim - abs(want))), max(most, rim)
    animation.clear_keys(sc)
    assert worst < 0.02 and most > 8.5, (worst, most)


def test_rollers_under_a_cable_a_trolley_carries_aft(quadrant):
    """The cable's end rides aft on the trolley, over the horn into the sea: rollers under it on the horn turn by the cable
    that runs over them (worked out by hand), also when a later step pays out, and stand still once it has left them."""
    sc = quadrant
    animation.clear_keys(sc)
    obs = {d: horn_roller(sc, d) for d in (20, 45)}
    it = paths.find(sc, paths.MOVING_CABLE)
    paths.read_cad(sc, it, it.part)
    an = sc.fresing.animations[0]
    b = an.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.easing = "JOINT", paths.find(sc, paths.MOVING_CABLE).joint, 11.5, 0.5, "LINEAR"
    b.use_from, b.to_dist = True, 0.001
    it = paths.find(sc, paths.MOVING_CABLE)
    rows = {d: next(c for c in it.contacts if c.part == ob) for d, ob in obs.items()}
    assert all(c.kind == "ROLLER" and c.joint for c in rows.values())
    names = {d: c.joint for d, c in rows.items()}
    r = {d: 180.0 / math.pi / abs(c.ratio) / 1000.0 for d, c in rows.items()}      # (its facets: 99.4 mm)
    assert all(v == pytest.approx(ROLL_R, rel=0.01) for v in r.values())
    travel = joints.find(sc, "Travel")
    animation.bake(sc, an)
    ran = {d: [] for d in obs}
    for f in range(sc.frame_start, sc.frame_start + 60, 2):              # (the trolley still well forward of the horn)
        sc.frame_set(f)
        update()
        t = joints.get_value(travel)
        for d, n in names.items():
            ran[d].append((abs(joints.get_value(joints.find(sc, n))) * r[d], on_the_way(0.0, d) - on_the_way(t, d), t))
    animation.clear_keys(sc)
    for d, rowsd in ran.items():
        g = np.array(rowsd)
        g = g[g[:, 2] < 4.0]
        assert g[-1, 1] > 3.0 and float(np.abs(g[:, 0] - g[:, 1]).max()) < 0.005, (d, g)
