"""Task 0845a: with "Move with the sea" on, every wheel a cable turns turns exactly as on a still ship.

Before, Build held the wheels of a cable drawn in the app where CAD put them while the drawn cable stood in the world and
the ship moved under it: "touched" in 60 – 67 % of the frames, a lay line's rollers 445° short, a hoist's drum not back at
its start. And a hoist wire whose reading started at the load had wheels that turned the wrong way in the view and stood
still after a Build, also on a still ship.

Angles are measured, at every frame: the lay line test model (test_lay.step), a small invented hoist (made here), and
test_later.step, whose pulley the cable meets only part of the time."""

import json
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))

import fresing_render  # noqa: E402
import make_test_later as L  # noqa: E402
from fresing_render.blender import (animation, build, drawn, flex, hover, joints, paths, paths_rollers,  # noqa: E402
                                    vessel_motion)

SAME = math.radians(0.1)                # the brief: within 0.1° at every frame
R = 250.0                               # the hoist (mm): the wire's middle on its sheaves
DRUM, DECK_SHEAVE, HEAD = (6000.0, 700.0), (2000.0, 550.0), (-1000.0, 4300.0)          # x, z of their axles


@pytest.fixture(scope="module", autouse=True)
def registered():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def load(folder, step):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(folder)
    assert bpy.ops.fresing.import_step(filepath=str(step), quality="draft") == {"FINISHED"}
    sc.fresing.env_detail, sc.fresing.background = "SIMPLE", "SEA"
    bpy.context.view_layer.update()
    return sc


def named(sc, name):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def cast(sc, o, d):
    bpy.context.view_layer.update()
    return hover.cast(sc, bpy.context.evaluated_depsgraph_get(), Vector(o) * 0.001, Vector(d))


def sea(sc, strength):
    sc.fresing.vessel.enabled = strength > 0
    if strength:
        sc.fresing.vessel.strength = float(strength)
    vessel_motion.sync(sc)
    assert bool(vessel_motion.effective(sc)) == bool(strength)


def played(sc) -> tuple:
    """({joint: its value at every frame}, how far the ship moved) of the built animation."""
    out, ship = {j.name: [] for j in sc.fresing.joints}, []
    root = build.model_roots(sc)[0]
    for k in range(sc.frame_start, sc.frame_end + 1):
        sc.frame_set(k)
        for j in sc.fresing.joints:
            out[j.name].append(joints.get_value(j))
        ship.append(tuple(root.matrix_world.translation))
    return {n: np.array(v) for n, v in out.items()}, float(np.ptp(np.array(ship), axis=0).max())


def build_at(sc, strength) -> dict:
    animation.clear_keys(sc)
    sea(sc, strength)
    animation.bake(sc, sc.fresing.animations[0])
    got, moved = played(sc)
    assert (moved > 0.03) if strength else moved < 1e-6, moved       # the ship really moves
    return got


def same(got: dict, want: dict) -> None:
    worst = {n: float(np.abs(got[n] - want[n]).max()) for n in want}
    n = max(worst, key=worst.get)
    assert worst[n] < SAME, (n, math.degrees(worst[n]))


def step_of(sc, kind, joint, start, seconds, **values):
    if not len(sc.fresing.animations):
        a = sc.fresing.animations.add()
        a.name, a.tail, a.fps = "At sea", 0.0, "25"
    b = sc.fresing.animations[0].blocks.add()
    b.kind, b.joint, b.start, b.duration = kind, joint, start, seconds
    for k, v in values.items():
        setattr(b, k, v)


# ---------------------------------------------------------------------------------------------------------------------
# the lay line
# ---------------------------------------------------------------------------------------------------------------------

def test_a_lay_lines_wheels_turn_the_same_on_a_moving_ship(tmp_path):
    """2.0 m paid out: 1146° on a tensioner roller. Before 0845a 701 … 724° with the ship's full motion."""
    sc = load(tmp_path, os.path.join(HERE, "data", "test_lay.step"))
    paths.set_up_lay_line(sc)
    still = build_at(sc, 0)
    rollers = [n for n in still if n.startswith("CABLE ROLLER")]
    assert len(rollers) == 4 and max(abs(math.degrees(still[n][-1])) for n in rollers) == pytest.approx(1145.9, abs=1.0)
    for strength in (30, 100):
        same(build_at(sc, strength), still)
    assert not [j.name for j in sc.fresing.joints if j.motion is not None and paths_rollers.STILL in j.motion]


# ---------------------------------------------------------------------------------------------------------------------
# a hoist: drum, deck sheave, head sheave, load
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def hoist_step(tmp_path_factory):
    from fresing_render.demo_model import geom as G
    steel, blue = (0.6, 0.6, 0.62), (0.1, 0.2, 0.5)
    root = G.Asm("TEST.HOIST")
    root.add(G.Part("DECK", G.box(-3000.0, -1500.0, -300.0, 10500.0, 3000.0, 300.0), blue))

    def lies(x, z):                                             # a part made round z, its axis along Y here
        return G.Frame((x, 0.0, z), (1.0, 0.0, 0.0), (0.0, 1.0, 0.0))
    root.add(G.Part("WIRE ON DRUM", G.cyl(R, 600.0, (0.0, 0.0, -300.0)), steel), lies(*DRUM))
    wheel = G.Part("SHEAVE", G.sheave(R, 13.0, hub_r=70.0, bore_r=30.5), steel)
    root.add(wheel, lies(*DECK_SHEAVE))
    root.add(wheel, lies(*HEAD))
    root.add(G.Part("LOAD", G.box(HEAD[0] - R - 400.0, -400.0, 200.0, 800.0, 800.0, 900.0), blue))
    path = tmp_path_factory.mktemp("hoist") / "hoist.step"
    G.write_step(root, str(path))
    return str(path)


def hoist(folder, step):
    """The wire drawn as a user does: the drum's top, under the deck sheave, over the head sheave, the load's top; the
    winch keeps it tight; the load goes up 1.5 m and down again in 10 s."""
    sc = load(folder, step)
    g = [cast(sc, (DRUM[0], 0.0, 1500.0), (0, 0, -1)), cast(sc, (DECK_SHEAVE[0], 0.0, 100.0), (0, 0, 1)),
         cast(sc, (HEAD[0], 0.0, 5000.0), (0, 0, -1))]
    end = cast(sc, (HEAD[0] - R, 0.0, 2500.0), (0, 0, -1))
    assert [x[0].get(build.PROP_NAME) for x in g + [end]] == ["WIRE ON DRUM", "SHEAVE", "SHEAVE", "LOAD"]
    paths.draw_cable(sc, drawn.spot(*g[0]), [(x[0], np.array(x[2]), False) for x in g[1:]], drawn.spot(*end),
                     name="Hoist", look="ROPE", diameter=0.024)
    joints.create(sc, "SLIDE", [named(sc, "LOAD")], Vector((HEAD[0] - R, 0.0, 1100.0)) * 0.001, Vector((0, 0, 1)),
                  name="Load")
    paths.set_keep_tight(sc, paths.find(sc, "Hoist"), True)
    step_of(sc, "JOINT", "Load", 0.0, 5.0, to_dist=1.5)
    step_of(sc, "JOINT", "Load", 5.0, 5.0, to_dist=0.0)
    return sc


def wound_in(sc) -> list:
    """Metres of rim, per wheel, that run towards the drum while the load goes up 0.1 m (from the parts themselves)."""
    it = paths.find(sc, "Hoist")
    lift = joints.find(sc, "Load")
    line = np.asarray(paths.shape_now(sc, it), dtype=float)
    if np.linalg.norm(line[0][[0, 2]] - np.array(DRUM) * 0.001) > np.linalg.norm(line[-1][[0, 2]] - np.array(DRUM) * 0.001):
        line = line[::-1]                                       # (from the drum to the load)
    wheels = [(o, np.array(o.matrix_world)) for o in sc.objects if o.get(build.PROP_NAME) in ("WIRE ON DRUM", "SHEAVE")]
    joints.set_value(lift, 0.1)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    out = []
    for o, was in wheels:
        turn = np.array(o.matrix_world) @ np.linalg.inv(was)
        c = was[:3, 3]
        k = int(np.argmin(np.linalg.norm((line - c)[:, [0, 2]], axis=1)[1:-1])) + 1
        along = line[k + 1] - line[k - 1]
        moved = (turn @ np.r_[line[k], 1.0])[:3] - line[k]
        out.append(-float(moved @ along) / float(np.linalg.norm(along)))
    joints.set_value(lift, 0.0)
    bpy.context.view_layer.update()
    return out


def test_a_hoists_wheels_wind_in_as_the_load_goes_up_and_come_back(tmp_path, hoist_step):
    sc = hoist(tmp_path, hoist_step)
    it = paths.find(sc, "Hoist")
    assert it.b_part is not None and it.b_part.get(build.PROP_NAME) == "LOAD"      # read from the drum, as it was clicked
    rim = wound_in(sc)
    assert len(rim) == 3 and all(0.09 < r < 0.11 for r in rim), rim        # (before: -0.1, paid out)
    joints.set_value(joints.find(sc, "Load"), 1.5)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    turning = [c.joint for c in it.contacts if c.joint]
    live = {n: joints.get_value(joints.find(sc, n)) for n in turning}
    assert len(turning) == 3 and all(abs(math.degrees(v)) > 300.0 for v in live.values()), live
    joints.set_value(joints.find(sc, "Load"), 0.0)

    still = build_at(sc, 0)
    top = int(np.argmax(still["Load"]))
    for n in turning:                                           # built = the live pose, and back at the start
        assert still[n][top] == pytest.approx(live[n], abs=SAME), n        # (before: 0°)
        assert abs(still[n][-1] - still[n][0]) < SAME, n
    for strength in (30, 100):
        same(build_at(sc, strength), still)


def test_a_wire_read_from_the_load_keeps_its_live_angles_at_build(tmp_path, hoist_step):
    """A cable already in a project is still read from the load's end: its wheels turned in the view and stood still
    after a Build (the payout was taken off again as a slide)."""
    sc = hoist(tmp_path, hoist_step)
    real = paths.read_cad
    try:                                                        # (read as before 0845a)
        paths.read_cad = lambda *a, starts=None, **k: real(*a, starts=np.array((HEAD[0] - R, 0.0, 1100.0)) * 0.001, **k)
        paths.remove(sc, 0)
        g = [cast(sc, (DRUM[0], 0.0, 1500.0), (0, 0, -1)), cast(sc, (DECK_SHEAVE[0], 0.0, 100.0), (0, 0, 1)),
             cast(sc, (HEAD[0], 0.0, 5000.0), (0, 0, -1))]
        end = cast(sc, (HEAD[0] - R, 0.0, 2500.0), (0, 0, -1))
        paths.draw_cable(sc, drawn.spot(*g[0]), [(x[0], np.array(x[2]), False) for x in g[1:]], drawn.spot(*end),
                         name="Hoist", look="ROPE", diameter=0.024)
    finally:
        paths.read_cad = real
    paths.set_keep_tight(sc, paths.find(sc, "Hoist"), True)
    it = paths.find(sc, "Hoist")
    assert it.a_part.get(build.PROP_NAME) == "LOAD"
    joints.set_value(joints.find(sc, "Load"), 1.5)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    live = {c.joint: joints.get_value(joints.find(sc, c.joint)) for c in it.contacts if c.joint}
    joints.set_value(joints.find(sc, "Load"), 0.0)
    still = build_at(sc, 0)
    top = int(np.argmax(still["Load"]))
    for n, v in live.items():
        assert abs(math.degrees(v)) > 300.0 and still[n][top] == pytest.approx(v, abs=SAME), n
    same(build_at(sc, 100), still)


def test_the_sea_switched_on_after_build_reaches_a_drawn_wire(tmp_path, hoist_step):
    """The wire stands in the world, its sheaves on the ship: built on a still sea it stayed behind."""
    sc = hoist(tmp_path, hoist_step)
    still = build_at(sc, 0)
    sea(sc, 100)
    vessel_motion.changed(sc)                                   # what the tick does
    got, moved = played(sc)
    assert moved > 0.03
    same(got, still)
    it, root = paths.find(sc, "Hoist"), build.model_roots(sc)[0]
    head = max((o for o in sc.objects if o.get(build.PROP_NAME) == "SHEAVE"), key=lambda o: o.matrix_world.translation.z)
    gap = []
    for k in range(sc.frame_start, sc.frame_end + 1, 10):
        sc.frame_set(k)
        back = np.array(root.matrix_world.inverted())
        p = np.asarray(paths.shape_now(sc, it), dtype=float) @ back[:3, :3].T + back[:3, 3]
        c = (back @ np.array(head.matrix_world))[:3, 3]
        gap.append(float(np.linalg.norm((p - c)[:, [0, 2]], axis=1).min()))
    assert np.ptp(gap) < 1e-3, np.ptp(gap)                      # always on the head sheave


# ---------------------------------------------------------------------------------------------------------------------
# a wheel that really is not touched part of the time; a project built before
# ---------------------------------------------------------------------------------------------------------------------

@pytest.fixture()
def later(tmp_path):
    """test_later.step: the wire runs straight past the pulley until the arm lifts it into the wire (~3.8°); the arm goes
    up to 10° and down while the wire runs at 20 m/min."""
    sc = load(tmp_path, os.path.join(HERE, "data", "test_later.step"))
    a = drawn.spot(*cast(sc, (L.START_X + 600.0, 0.0, L.LINE_Z), (-1, 0, 0)))
    b = drawn.spot(*cast(sc, (L.END_X - 600.0, 0.0, L.LINE_Z), (1, 0, 0)))
    hit = (np.array(L.NUMBERS["pulley_centre"]) + (0.0, 0.0, L.PULLEY_R - 60.0)) * 0.001
    it, _notes = paths.draw_cable(sc, a, [(named(sc, "PULLEY"), hit, True)], b, name="Wire", diameter=0.12)
    arm = named(sc, "TILT ARM.ASM")
    joints.create(sc, "ROTATE", [arm], Vector(L.PIVOT) * 0.001, Vector((0.0, -1.0, 0.0)), name="Tilt")
    it = paths.find(sc, "Wire")
    paths.set_reaches_later(sc, it, next(k for k, c in enumerate(it.contacts) if c.name == "PULLEY"), True)
    step_of(sc, "MOTOR", paths.find(sc, "Wire").joint, 0.0, 10.0, speed_mmin=20.0, easing="LINEAR")
    step_of(sc, "JOINT", "Tilt", 0.0, 5.0, to_angle=math.radians(10.0))
    step_of(sc, "JOINT", "Tilt", 5.0, 5.0, to_angle=0.0)
    return sc


def pulley(sc) -> str:
    return next(c.joint for c in paths.find(sc, "Wire").contacts if c.name == "PULLEY")


def test_a_wheel_the_cable_does_not_reach_still_stands_still(later):
    sc = later
    still = build_at(sc, 0)
    got = build_at(sc, 100)
    for v in (still, got):
        step = np.abs(np.diff(v[pulley(sc)]))
        low = np.degrees(v["Tilt"]) < L.REACH_DEG - 1.0
        assert low.sum() > 40 and step[low[1:] & low[:-1]].max() < 1e-9            # not reached: it stands
        high = np.degrees(v["Tilt"]) > L.REACH_DEG + 1.0
        assert high.sum() > 80 and step[high[1:] & high[:-1]].min() > 1e-3         # reached: it turns
    same(got, still)


def test_an_animation_built_before_says_once_to_build_again(later):
    sc = later
    build_at(sc, 100)
    assert not paths_rollers.built_wrong(sc) and not paths_rollers.say_old_build(sc)
    mo = joints.find(sc, pulley(sc)).motion
    was = json.loads(mo[paths_rollers.WAS])
    assert was.pop("rule") == paths_rollers.RULE
    mo[paths_rollers.WAS] = json.dumps(was)                     # as an earlier version wrote it
    sc.fresing.last_message = ""
    paths._check_opened()                                       # what opening a project runs
    assert sc.fresing.last_message == paths_rollers.OLD_BUILD and animation.is_stale(sc)
    sc.fresing.last_message = ""
    paths._check_opened()
    assert sc.fresing.last_message == ""                        # once
    animation.bake(sc, sc.fresing.animations[0])
    assert not animation.is_stale(sc) and not paths_rollers.built_wrong(sc)
    # on a still ship an earlier Build had these wheels right: nothing is said
    build_at(sc, 0)
    mo = joints.find(sc, pulley(sc)).motion
    was = json.loads(mo[paths_rollers.WAS])
    was.pop("rule")
    mo[paths_rollers.WAS] = json.dumps(was)
    assert not paths_rollers.built_wrong(sc)


def test_the_ends_are_judged_in_the_ships_own_frame():
    """A cable's ends that only ride with the ship stand; one a part drags moves; the 32-bit noise is no movement."""
    F = 20
    ship = np.tile(np.eye(4), (F, 1, 1))
    ship[:, 2, 3] = 0.2 * np.sin(np.linspace(0.0, 6.0, F))
    line = np.array([[0.0, 0, 0], [1.0, 0, 0], [2.0, 0, 0]])
    pts = np.tile(line, (F, 1, 1)) + ship[:, None, :3, 3]
    pts += np.random.default_rng(1).uniform(-1e-5, 1e-5, pts.shape)
    wheel = [ship[:, :3, 3] + (1.0, 0.0, -0.1)]
    ok = np.ones(F, bool)
    near, far = paths_rollers.end_moves(pts, ok, wheel, ships=[ship], noise=paths_rollers.SHIP_NOISE)
    assert not near[0] and not far[0]
    pts[:, 0, 0] -= np.linspace(0.0, 0.5, F)                    # the near end dragged off half a metre
    near, far = paths_rollers.end_moves(pts, ok, wheel, ships=[ship], noise=paths_rollers.SHIP_NOISE)
    assert near[0] and not far[0]
