"""Task 0405 (Sea S5): the fine sea follows the camera; a curved horizon instead of the rising rim.

The sea's rings are made flat round (0, 0); its first modifier "Horizon" (Geometry Nodes, no Python) puts them round
the scene camera's place on the water, snapped to 0.5 m, and bends the far sea down by the earth's curve. The world's
sky goes on 0.5° below the horizontal (core.sea.SKY_BELOW), so it meets the sea at the true horizon (0396's grey band came from the old rim
rising 400 m above the camera's eye: seen from below, it reflected the world's grey ground).
"""
import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from test_sea_cutaway import _apply, _env, addon, scene  # noqa: E402,F401
from fresing_render.blender import surroundings  # noqa: E402
from fresing_render.core import sea as sea_core  # noqa: E402
from fresing_render.core import surroundings as S  # noqa: E402

R = sea_core.EARTH_RADIUS


def _sea_scene(scene, detailed=True, kind="SEA"):
    s = scene.fresing
    s.env_detail = "DETAILED" if detailed else "SIMPLE"
    s.sea_moving = True
    if kind != "SEA":
        s.background = kind
    _apply(scene)
    return s


def _camera(scene, at, look=(0.0, 0.0, 0.0)):
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    scene.collection.objects.link(cam)
    cam.location = at
    d = np.subtract(look, at)
    cam.rotation_euler = (math.atan2(math.hypot(d[0], d[1]), -d[2]), 0.0, math.atan2(d[1], d[0]) - math.pi / 2)
    scene.camera = cam
    bpy.context.view_layer.update()
    return cam


def _sea():
    return _env("sea")[0]


def _near():
    """The sea's ``near`` (``surroundings._make_sea``: 5 x the machine's size, at least 40 m)."""
    root = surroundings.root_object()
    size = np.maximum(np.subtract(root["fr_max"], root["fr_min"]), 0.05)
    return max(40.0, 5.0 * float(max(size[0], size[1])))


def _drawn(ob=None):
    """The sea's points as drawn (the sea's own frame) and as made (the flat rings round (0, 0))."""
    ob = ob or _sea()
    dg = bpy.context.evaluated_depsgraph_get()
    me = ob.evaluated_get(dg).to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    ob.evaluated_get(dg).to_mesh_clear()
    made = np.empty(len(ob.data.vertices) * 3)
    ob.data.vertices.foreach_get("co", made)
    return co.reshape(-1, 3), made.reshape(-1, 3)


def _horizon_only(ob):
    """Show only the Horizon modifier (no waves): the rings' places and the earth's curve alone."""
    for m in ob.modifiers:
        m.show_viewport = m.name == "Horizon"
    bpy.context.view_layer.update()


def test_the_mesh_is_flat_and_horizon_comes_first(scene):
    _sea_scene(scene)
    sea = _sea()
    assert [m.name for m in sea.modifiers][:2] == ["Horizon", "Waves"]
    _, made = _drawn()
    assert np.abs(made[:, 2]).max() == 0.0, "the rings are made flat: the Horizon group gives them their height"
    cams = [n for n in sea.modifiers["Horizon"].node_group.nodes if n.bl_idname == "GeometryNodeInputActiveCamera"]
    assert len(cams) == 1, "the scene camera is read by a node: nothing runs in Python while playing"


def test_without_a_camera_the_rings_stay_round_the_origin_with_the_old_rim(scene):
    _sea_scene(scene)
    assert scene.camera is None
    sea = _sea()
    _horizon_only(sea)
    co, made = _drawn()
    assert np.allclose(co[:, :2], made[:, :2], atol=1e-3)
    d = np.hypot(made[:, 0], made[:, 1])
    rim = np.clip((d - 0.75 * S.SEA_RADIUS) / (0.25 * S.SEA_RADIUS), 0, 1)
    assert np.allclose(co[:, 2], S.SEA_RIM * rim * rim, atol=1e-2)


@pytest.mark.parametrize("height", [2.0, 14.0, 28.0, 60.0])
def test_rings_round_the_camera_snapped_and_the_far_sea_below_its_eye(scene, height):
    _sea_scene(scene)
    sea = _sea()
    at = (123.3, -40.7, sea.matrix_world.translation.z + height)
    _camera(scene, at, (0.0, 0.0, sea.matrix_world.translation.z))
    _horizon_only(sea)
    co, made = _drawn()
    o = sea.matrix_world.translation                # (the sea's frame: its points are in it)
    c = np.array([math.floor((at[0] - o.x) / sea_core.FOLLOW_SNAP) * sea_core.FOLLOW_SNAP,
                  math.floor((at[1] - o.y) / sea_core.FOLLOW_SNAP) * sea_core.FOLLOW_SNAP])
    assert np.allclose(co[:, :2], made[:, :2] + c, atol=2e-3), "every ring moved to the camera's snapped place"
    # the earth's curve: nothing above the still water, 15–30 m down at 14–20 km
    z = co[:, 2]
    assert z.max() <= 1e-6 and z.min() < -10.0
    # seen from the camera the far sea lies under its eye – the old rim rose 400 m above it (the grey band) – and its
    # edge no lower than the world's ground starts (core.sea.SKY_BELOW): sky down to the sea, never the ground
    dist = np.hypot(co[:, 0] + o.x - at[0], co[:, 1] + o.y - at[1])
    far = dist > 1000.0
    dip = (height - z[far]) / dist[far]
    assert dip.min() > 0.0
    true = math.sqrt(2.0 * height / R)
    assert dip.min() >= true * 0.9, "the sea's far edge is not above the true horizon"
    assert dip.min() < math.asin(sea_core.SKY_BELOW), "the sea reaches down to the sky: no ground between them"


def test_the_curve_is_the_earths_beyond_the_flat_water(scene):
    _sea_scene(scene)
    sea = _sea()
    _camera(scene, (0.2, 0.2, sea.matrix_world.translation.z + 20.0))
    _horizon_only(sea)
    co, made = _drawn()
    dd = np.hypot(made[:, 0], made[:, 1])
    z = co[:, 2]
    assert (z <= 1e-9).all()
    far = dd > 2000.0
    flat = dd[far] - np.sqrt(-2.0 * R * z[far])      # each far point's flat radius, read back from the curve
    assert np.ptp(flat) < 1.0, "one parabola z = -(d - flat)^2 / 2R"
    flat = float(np.median(flat))
    assert 64.0 <= flat <= 5000.0, "flat water round machine and camera (1.6 x the waves' reach)"
    assert (z[dd < flat - 1.0] == 0.0).all()
    assert z.min() == pytest.approx(-((dd.max() - flat) ** 2) / (2 * R), rel=1e-3)   # ~28 m at 19 km


def test_the_camera_flies_and_the_rings_follow_without_python(scene):
    """A camera keyed 1 km along: at every frame the rings follow it (Geometry Nodes, no driver, no handler) and the
    waves are drawn round their centre. Task 0702: the centre is the camera's place kept within near / 2 of the
    machine, so a camera far away still sees the vessel among the waves."""
    _sea_scene(scene)
    sea = _sea()
    zw = sea.matrix_world.translation.z
    cam = _camera(scene, (0.0, 0.0, zw + 15.0))
    for f, x in ((1, 0.0), (101, 1000.0)):
        cam.location.x = x
        cam.keyframe_insert("location", frame=f)
    for ob in (sea, cam):
        ad = ob.animation_data
        assert ad is None or not any(fc.driver.type == "SCRIPTED" and not fc.driver.is_simple_expression
                                     for fc in ad.drivers)
    half = 0.5 * _near()
    for f in (1, 51, 101):
        scene.frame_set(f)
        co, made = _drawn()
        cx = co[0, 0]                              # (the centre point of the fan)
        at = cam.matrix_world.translation.x - sea.matrix_world.translation.x
        want = at * min(1.0, half / max(abs(at), 1e-6))
        assert abs(cx - want) <= sea_core.FOLLOW_SNAP, f
        near = np.hypot(co[:, 0] - cx, co[:, 1] - co[0, 1]) < 30.0
        assert np.ptp(co[near, 2]) > 0.05, f"frame {f}: waves drawn near the camera"


def test_the_waves_fade_from_the_camera_not_the_origin(scene):
    """1 km away from the machine the waves are drawn round the rings' centre (task 0702: the camera's place kept
    within near / 2 of the machine); 2.5–3.5 km from it they fade."""
    _sea_scene(scene)
    sea = _sea()
    _camera(scene, (1000.0, 0.0, sea.matrix_world.translation.z + 10.0))
    co, made = _drawn()
    d = np.hypot(made[:, 0], made[:, 1])
    assert np.ptp(co[d < 30.0, 2]) > 0.05
    ring = (d > 2500.0) & (d < 3500.0)
    assert np.abs(np.diff(co[ring, 2])).max() < 0.5, "2.5–3.5 km from the camera: no waves (only the earth's curve)"


def test_simple_sea_bends_too(scene):
    _sea_scene(scene, detailed=False)
    sea = _sea()
    assert [m.name for m in sea.modifiers] == ["Horizon"]
    _camera(scene, (50.0, 50.0, sea.matrix_world.translation.z + 30.0))
    co, made = _drawn()
    assert co[:, 2].max() <= 1e-6 and co[:, 2].min() < -20.0


def test_the_cut_water_and_hull_foam_keep_their_place(scene):
    """The cut-away water and the hull foam share the waves' fades from the camera but are not moved by it."""
    s = scene.fresing
    s.sea_cutaway = True
    s.sea_foam = True
    _sea_scene(scene)
    _camera(scene, (40.0, 30.0, _sea().matrix_world.translation.z + 12.0))
    for role in ("sea_cut", "hull_foam"):
        for ob in _env(role):
            assert "Horizon" not in ob.modifiers, role
            co, made = _drawn(ob)
            if role == "sea_cut":
                assert np.allclose(co[:, :2], made[:, :2], atol=0.05), role


def test_the_worlds_ground_starts_under_the_curved_horizon(scene):
    """The sky reaches SKY_BELOW under the horizontal in both world builders (plain sky, Weather & time)."""
    _sea_scene(scene)
    below = [n for n in scene.world.node_tree.nodes if n.bl_idname == "ShaderNodeMath" and n.operation == "LESS_THAN"]
    assert any(abs(n.inputs[1].default_value + sea_core.SKY_BELOW) < 1e-7 for n in below)
    scene.fresing.weather.enabled = True
    _apply(scene)
    below = [n for n in scene.world.node_tree.nodes if n.bl_idname == "ShaderNodeMath" and n.operation == "LESS_THAN"]
    assert any(abs(n.inputs[1].default_value + sea_core.SKY_BELOW) < 1e-7 for n in below)
