"""The four deck failures in 1007k, including the evaluated sea after jumping back and forth."""

SECS = 221      # until a run has recorded it (task 1022)
import json

import bpy
import numpy as np
import pytest
from test_ship_flood import deck, sea_at
from test_ship_scene import app, scene  # noqa: F401

from fresing_render.blender import animation, queue, render, ship_example as X, ship_flood as SF, ship_moves as S, ship_water as SW, ship_ways as W
from fresing_render.core import ship_flood as F, ship_moves as M

SPLIT_FROM = "test_ship_flood"


def ship(scene):
    X.open_sea(scene, 2.)
    it = W.put(bpy.context, "heavy_transport")
    it.waves = it.dip = 0.
    return it


def test_fourth_entry_has_water(scene):
    it = ship(scene)
    for t in (0, 18, 36, 54):
        W.add_step(scene, it, "SINK", 6, start=t, down=6.293)
        W.add_step(scene, it, "SINK", 6, start=t + 10, down=0.)
    animation.active(scene).tail = 1
    got = X.built(bpy.context)
    assert got["frames"] == 1776 and not got["warnings"]
    for f in (1576, 226, 676, 1126, 1576):
        p, _ = sea_at(scene, it.top, f)
        middle = p[(abs(p[:, 0]) < 20) & (abs(p[:, 1]) < 10)]
        assert len(middle) and np.median(middle[:, 2]) > S.limits(it.top).deck + 1


@pytest.mark.parametrize("down", [0., .03])
def test_stern_only_through_last_frame(scene, down):
    it = ship(scene)
    W.add_step(scene, it, "SINK", 6, start=0, down=down, trim=3.)
    animation.active(scene).tail = 6
    got = X.built(bpy.context)
    assert not got["warnings"] and got["frames"] == 301
    assert SF.carriers(scene)
    p, _ = sea_at(scene, it.top, 301)
    assert not ((abs(p[:, 0] + 30) < 1) & (abs(p[:, 1]) < 10)).any()
    assert ((abs(p[:, 0] + 90) < 3) & (abs(p[:, 1]) < 8) & (p[:, 2] > 3.3)).any()
    steel = [o for o in scene.objects if SW.WET in o]
    assert steel and all(o[SW.SHINE] > 0 and o[SW.FLAT] == 0 for o in steel)
    body = S.parts(it.top)["body"]
    mat, = [s.material for s in body.material_slots if s.link == "OBJECT" and s.material and "fr_ship_arrivals" in s.material]
    image = mat["fr_ship_arrivals"]
    pixels = np.empty(4 * image.size[0] * image.size[1], np.float32)
    image.pixels.foreach_get(pixels)
    times = pixels.reshape(image.size[1], image.size[0], 4)[:, :, 0]
    nums = json.loads(SF.carriers(scene)[0][0][SF.NUMBERS])
    i = lambda x: round((x - nums[3]) / nums[5])  # noqa: E731
    middle = len(times) // 2
    assert times[middle, i(-90)] < 301 < times[middle, i(-30)]
    names = mat.name, image.name
    animation.clear_keys(scene)
    assert not SF.carriers(scene)
    assert names[0] not in bpy.data.materials and names[1] not in bpy.data.images
    assert any(s.link == "DATA" and s.name == "FR boat laydeck" for s in body.material_slots)


def test_corner_between_grid_points_and_no_water_uphill():
    g = deck(())
    # Just the aft starboard corner. The first inside grid point is still above the threshold.
    t, h = np.radians([2., 2.])
    rot = M.leans(t, h)[0, 2]
    d = rot @ [-60, -15, 3] + F.LEAST + .001
    poses = M.poses([d - .01, d, d + .7] + [d + .7] * 100, t, h)
    w = M.water(3., poses, (-60, 40, -15, 15), 25)
    q, = F.floods(g, poses, w.high, 25)
    assert q.begin == 2
    assert q.came[np.searchsorted(g.y, 0), np.searchsorted(g.x, 0)] == F.NEVER
    j, i = np.unravel_index(q.came.argmin(), q.came.shape)
    assert g.x[i] < -50 and g.y[j] < -8


def test_fit_stops_old_water(scene, monkeypatch):
    it, _ = X.float_on(bpy.context, sea=True)
    assert not X.built(bpy.context)["warnings"]
    scene.frame_set(180)
    assert not S.water_warning(scene)
    assert bpy.ops.fresing.env_place() == {"FINISHED"}
    assert "sea" in S.water_warning(scene)
    cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    with pytest.raises(RuntimeError, match="sea"):
        render.prepare_still(scene, scene.fresing, "draft")
    # A queue Build is fresh until the surroundings are fitted again at the end of setup.
    from fresing_render.blender import world
    apply = world.apply

    def change_level(sc, settings):
        apply(sc, settings)
        from fresing_render.blender import wading
        wading.sea_object(sc).location.z += 2
        bpy.context.view_layer.update()

    monkeypatch.setattr(world, "apply", change_level)
    with pytest.raises(RuntimeError, match="sea"):
        queue._setup_animation(scene, {"animation": animation.active(scene).name}, lambda *_: None)
    animation.clear_keys(scene)
    assert not S.water_warning(scene)


def test_one_step_can_cross_the_edge_many_times(monkeypatch):
    """One continuous heaving pose track, with no step boundaries for Build to count."""
    from types import SimpleNamespace
    g = deck(())
    n = 9 * 40
    poses = M.poses(np.full(n, 3.), heave=np.tile(np.r_[np.ones(8), -np.ones(32)], 9))
    water = M.water(3., poses, (-60, 40, -15, 15), 25)
    lay = SimpleNamespace(form=SimpleNamespace(side=lambda x, z: 15., edge=lambda x: 15., bow=70., stern=-60.),
                          areas={"main": SimpleNamespace(x0=-60., x1=40.)}, beam=30., puts=[])
    stored = {}

    def carrier(scene, root, what, name, points):
        stored[what] = {"points": points}
        return stored[what]

    monkeypatch.setattr(SF, "_carrier", carrier)
    monkeypatch.setattr(SF, "sync", lambda scene: None)
    _, floods, _ = SF.bake(None, None, lay, SimpleNamespace(deck=3.), water, poses, 25)
    assert [q.begin for q in floods] == list(range(9, n, 40))
    assert floods[-1].end == n
    data = stored["FLOOD"]["points"]
    timeline = data[-n:]
    for i, q in enumerate(floods):
        frame = q.begin + 10
        row = int(timeline[frame - 1, 1])
        assert row == 2 * i + 1 and timeline[frame - 1, 2] == q.rise
        came = data[row * g.inside.size:(row + 1) * g.inside.size, 0].reshape(q.came.shape)
        reached = q.came < F.NEVER
        np.testing.assert_array_equal(came[reached], q.came[reached])
        assert (came[~reached] > q.end).all()
