"""Test drive (task 0916a): the ground's numbers, every vehicle on every ground, 50 m with made-up keys and a made-up controller, the
wheels against the ground picture by picture, back to the start. The window and the clicks: tools/ui_test_test_drive.py."""

import math
import os

import numpy as np
import pytest

from fresing_render.core import drive_ground as G

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, devices, drive as DR, drive_live as L, ops_test_drive as OPS, test_drive as TD  # noqa: E402

DT = 1.0 / 60.0
KEYS = ("car", "truck", "crane", "tracks", "trolley")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    L.stop()
    fresing_render.unregister()


# ------------------------------------------------------------------------------------------------- the numbers

def test_the_start_the_asphalt_and_the_deck_stand_level():
    x0, y0, x1, y1 = G.ASPHALT
    X, Y = np.meshgrid(np.linspace(x0, x1, 200), np.linspace(y0, y1, 120))
    assert np.abs(G.heights(X, Y)).max() < 1e-9
    asphalt = G.shares(X, Y)[list(G.KINDS).index("asphalt")]
    assert asphalt[2:-2, 2:-2].min() > 0.99
    pts, faces = G.deck()
    p = np.array(pts)
    assert x0 < p[:, 0].min() and p[:, 0].max() < x1 and y0 < p[:, 1].min() and p[:, 1].max() < y1
    assert max(i for f in faces for i in f) == len(pts) - 1


def test_the_ground_has_what_the_window_promises():
    x, y = np.meshgrid(np.arange(-100, 100.1, 0.5), np.arange(-100, 100.1, 0.5))
    z = G.heights(x, y)
    assert np.allclose(G.shares(x, y).sum(0), 1.0)
    way = np.array(G.smooth(G.ROAD))
    up = G.heights(way[:, 0], way[:, 1])
    far = np.hypot(*np.diff(way, axis=0).T)
    assert 4.0 < up.max() < 5.0 and np.abs(np.diff(up) / far).max() < 0.16            # a road a truck can climb
    gravel = G.shares(way[2:-2, 0], way[2:-2, 1])[list(G.KINDS).index("gravel")]
    assert gravel.min() > 0.9
    field = z[(x > 75) & (x < 88) & (y > -35) & (y < 30)]
    assert 0.08 < field.max() < 0.11 and -0.11 < field.min() < -0.08
    s = G.heights(np.array([0.0, 0.0]), np.array([-68.0, -72.0]))
    assert math.degrees(math.atan((s[1] - s[0]) / 4.0)) == pytest.approx(G.SLOPE_DEG, abs=0.01)
    edge = np.concatenate([z[0], z[-1], z[:, 0], z[:, -1]])
    assert np.abs(edge).max() < 0.6                                                   # nobody falls off a cliff at the edge
    steep = np.hypot(*np.gradient(z, 0.5))
    assert np.degrees(np.arctan(steep.max())) < 40.0


def test_cones_and_lines_leave_the_ways_free():
    bx, by, long, wide = G.BAY
    assert all(abs(cy - by) > wide / 2 or cx > bx + long / 2 for cx, cy in G.cones())
    sx, sy, _h = G.START
    assert all(abs(cy - sy) > 1.5 for _cx, cy in G.cones())
    pts, faces = G.lines()
    assert max(i for f in faces for i in f) == len(pts) - 1
    p, f, band = G.cone()
    assert band == 12 and max(i for q in f for i in q) == len(p) - 1


# ----------------------------------------------------------------------------------------- every vehicle, every ground

def lowest(scene, ob):
    """The lowest point of what is seen of the vehicle, over the ground's height right under it (m)."""
    from fresing_render.blender import ground_drag as GD
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    low = np.inf
    for o in GD.members(scene, [ob]).values():
        if o.type != "MESH" or not o.visible_get():
            continue
        e = o.evaluated_get(dg)
        n = len(e.data.vertices)
        if not n:
            continue
        c = np.empty(3 * n, np.float32)
        e.data.vertices.foreach_get("co", c)
        M = np.array(e.matrix_world, float)
        low = min(low, float((c.reshape(-1, 3) @ M[2, :3] + M[2, 3]).min()))
    return low


@pytest.mark.parametrize("ground", list(TD.GROUNDS))
@pytest.mark.parametrize("key", KEYS)
def test_it_stands_on_its_wheels_and_drives_50_m(key, ground):
    scene = TD.new(key, ground)
    ob = TD.driven(scene)
    assert TD.now(scene) == (key, ground) and not bpy.data.filepath
    assert abs(lowest(scene, ob)) < 0.01                                              # it neither sinks in nor floats
    was = np.array(ob.matrix_world, float)
    v = TD.vehicle(key)
    live = L.Live(scene, ob, kind=v.kind, preset=v.preset, real=True)
    s = live.rec.state
    assert abs(s.y - G.START[1]) < 0.01 and abs(s.heading) < 1e-3 and s.x < 0.0       # its front looks down the lane
    pad = devices.made_up(_parts(), "Controller 1")
    try:
        live.device = devices.for_drive()
        while live.metres < 25.0 and live.seconds < 90.0:                             # half of it with the keys …
            live.tick(("UP",), (), DT)
        assert live.metres >= 25.0
        live.tick((), (), DT)
        pad.raw = dict(_parts(), right_trigger=1.0)
        while live.metres < 50.0 and live.seconds < 180.0:                            # … half with the controller
            live.tick((), (), DT)
        assert live.metres >= 50.0 and live.device.name == "Controller 1"
        z = np.array([r[3] for r in live.trail])
        assert np.abs(z - z[0]).max() < 1e-6                                          # the lane is flat
        assert abs(lowest(scene, ob)) < 0.01
        assert ob.matrix_world.translation.x - was[0, 3] == pytest.approx(50.0, abs=1.0)
    finally:
        devices.pull_out(pad)
        live.close()
    assert np.allclose(np.array(ob.matrix_world), was, atol=1e-6)


def _parts():
    from fresing_render.core import gamepad
    return {p.name: 0.0 for p in gamepad.PARTS}


def steer_along(live, way, seconds):
    """Made-up keys that follow a line: gas, and left or right towards the place 6 m ahead on it, let go in time."""
    way = np.array(way, float)
    fine = np.concatenate([np.linspace(a, b, max(int(math.dist(a, b) / 0.5), 2), endpoint=False) for a, b in zip(way[:-1], way[1:])])
    i, was = 0, live.rec.state.heading
    while live.seconds < seconds:
        s = live.rec.state
        near = slice(i, i + 30)
        i += int(np.hypot(fine[near, 0] - s.x, fine[near, 1] - s.y).argmin())
        if i > len(fine) - 14:
            return True
        at = fine[min(i + 12, len(fine) - 1)]
        turning, was = math.remainder(s.heading - was, math.tau) / DT, s.heading
        off = math.remainder(math.atan2(at[1] - s.y, at[0] - s.x) - s.heading, math.tau) - 0.45 * turning
        held = ["UP"] if live.speed < 5.0 else []
        held += ["LEFT"] if off > 0.04 else ["RIGHT"] if off < -0.04 else []
        live.tick(held, (), DT)
    return False


def test_the_hill_the_deck_and_the_slope_are_felt_and_the_kept_drive_builds():
    scene = TD.new("car", "drive")
    ob = TD.driven(scene)
    live = L.Live(scene, ob)
    x0, y0 = G.DECK_AT
    way = [(-52.0, 5.0), (-36.0, 5.0), (-18.0, y0), (x0 + 26.0, y0), (56.0, 4.0), (75.0, -10.0), (80.0, -35.0), (62.0, -62.0),
           (36.0, -70.0), (-20.0, -70.0)]
    assert steer_along(live, way, 120.0)
    t = np.array([r[:4] for r in live.trail])
    on = (np.abs(t[:, 1] - (x0 + G.RAMP + G.FLAT / 2)) < 2.0) & (np.abs(t[:, 2] - y0) < 1.2)
    assert on.any() and abs(np.median(t[on, 3]) - G.HIGH) < 0.03
    slope = t[(np.abs(t[:, 2] + 70.0) < 1.5) & (t[:, 1] < 20.0)]
    assert len(slope) and np.abs(slope[:, 3] - G.heights(slope[:, 1], slope[:, 2])).max() < 0.05
    left = live.G[:3, 1]
    assert abs(math.degrees(math.asin(left[2]))) == pytest.approx(G.SLOPE_DEG, abs=1.0)
    item, _words = live.keep()
    a, _b = DR.add_step(scene, item)
    animation.bake(scene, a)
    assert animation.has_keys(scene)
    scene.frame_set((scene.frame_start + scene.frame_end) // 2)
    assert math.dist(ob.matrix_world.translation, (*G.START[:2], 0.0)) > 20.0
    assert bpy.ops.fresing.test_drive_start() == {"FINISHED"}                         # Back to the start takes the animation off
    assert not animation.has_keys(scene) and math.dist(ob.matrix_world.translation, (*G.START[:2], 0.0)) < 1e-4
    assert len(DR.items(scene)) == 1


# -------------------------------------------------------------------------------------------------- what is around it

def test_paint_and_cones_are_no_ground_the_deck_is():
    from fresing_render.blender import ground_drag as GD
    scene = TD.new("trolley", "drive")
    ground = GD.Ground(scene)
    names = {o.name for o, _i in ground.objs}
    assert TD.DECK in names and not names & {TD.PAINT, TD.CONES}
    z, _who = ground.under([G.cones()[0], (G.DECK_AT[0] + 9.0, G.DECK_AT[1])], 3.0)
    assert abs(z[0]) < 1e-6 and z[1] == pytest.approx(G.HIGH, abs=0.05)


def test_the_vehicle_put_somewhere_else_goes_back_and_a_removed_one_is_said():
    scene = TD.new("trolley", "yard")
    ob = TD.driven(scene)
    ob.location.x += 7.0
    assert TD.to_start(scene) and not TD.to_start(scene)
    assert ob.location.x == pytest.approx(G.START[0])
    bpy.data.objects.remove(ob)
    assert TD.driven(scene) is None and not bpy.ops.fresing.test_drive_start.poll()
    with pytest.raises(RuntimeError, match="no longer"):
        TD.to_start(scene)


def test_the_window_starts_another_project_and_another_vehicle_keeps_the_ground():
    assert bpy.ops.fresing.test_drive("EXEC_DEFAULT", vehicle="trolley", ground="yard") == {"FINISHED"}
    assert TD.now(bpy.context.scene) == ("trolley", "yard")
    assert bpy.ops.fresing.test_drive_change("EXEC_DEFAULT", vehicle="truck") == {"FINISHED"}
    assert TD.now(bpy.context.scene) == ("truck", "yard")
    with pytest.raises(RuntimeError, match="no test-drive vehicle"):
        TD.new("rocket")
    with pytest.raises(RuntimeError, match="no drive ground"):
        TD.new("car", "moon")
    bpy.ops.wm.read_homefile(use_empty=True)
    assert TD.now(bpy.context.scene) == ("", "") and not bpy.ops.fresing.test_drive_change.poll()


def test_every_vehicle_and_ground_has_a_picture_and_words():
    assert [v.key for v in TD.vehicles()][:5] == list(KEYS)
    for key in [v.key for v in TD.vehicles()] + list(TD.GROUNDS):
        assert os.path.getsize(os.path.join(TD.PICTURES, key + ".png")) > 5000, key
    assert all(v.about and v.title for v in TD.vehicles())


def test_the_two_keys_come_and_go():
    from fresing_render.blender import ops_drive_live as LIVE
    from fresing_render.core import drive_take
    was = list(LIVE.HELP)
    OPS._help(True)
    OPS._help(True)
    assert LIVE.HELP == was + [("V", "another vehicle"), ("H", "to the start")]
    OPS._help(False)
    assert LIVE.HELP == was and not set(OPS.KEYS) & set(drive_take.EVENTS)
