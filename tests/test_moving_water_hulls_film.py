"""0862e – the river film from the first frame to mooring, also after a jump and a second Build."""

SECS = 126      # until a run has recorded it (task 1022)

import numpy as np
import pytest

from test_moving_water_hulls_app import bpy, fresh, mods, registered  # noqa: F401 (registration fixture)

SPLIT_FROM = "test_moving_water_hulls_app"


@pytest.fixture(scope="module")
def film():
    """The barge that comes up the river and moors, built. (scene, what ``set_up`` gives)"""
    scene, MW, MB, _MH = fresh()
    d = MB.set_up(scene)
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    return scene, d


def picture(scene, f):
    from fresing_render.blender import moving_water as MW
    scene.frame_set(f)
    MW.sync(scene)
    a = MW.runtime(scene).areas[0]
    return {k: np.array(v) for k, v in a.pic.items() if isinstance(v, np.ndarray)}


# ---- the barge in the river ----------------------------------------------------------------------------------------------

def test_the_test_film_is_one_hull_in_one_window(film):
    MW, MB, _MH = mods()
    scene, d = film
    print(MB.check(scene))
    rt = MW.runtime(scene)
    assert [p.size is not None for p in rt.parts] == [True]           # (never the boxes on her deck)
    a = rt.areas[0]
    assert a.win.size and a.patch.nx * a.patch.ny < 0.8 * len(a.grid()[0]) and not rt.left
    assert MW.words_for(scene, d["barge"]) == ("The hull of 'Barge' moves River 1", "CHECKMARK", False)
    assert scene.fresing.moving_water.parts[0].body == "HULL"


def test_a_jump_gives_what_playing_gives_and_building_twice_too(film):
    MW, _MB, _MH = mods()
    scene, _d = film
    a, b = picture(scene, 100), picture(scene, 260)
    c = picture(scene, 100)
    for k in a:
        if a[k].size:
            assert np.array_equal(a[k], c[k]), k
    assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    d = picture(scene, 260)
    MW.forget()
    e = picture(scene, 260)
    for k in b:
        if b[k].size:
            assert np.array_equal(b[k], d[k]), k
    assert np.abs(b["z"] - e["z"]).max() < 1e-3                       # (read anew from the keys: 0.05 mm)


def test_playing_reads_her_way_once(film):
    """Every picture read the whole film again: her place in her own frame differed in the last bit from frame to frame."""
    MW, _MB, _MH = mods()
    scene, _d = film
    picture(scene, 20)
    reads, looks = MW.STATS["reads"], {MW._look(scene, MW.runtime(scene))[3]}
    for f in range(21, 60):
        scene.frame_set(f)
        looks.add(MW._look(scene, MW.runtime(scene))[3])
    picture(scene, 60)
    assert len(looks) == 1 and MW.STATS["reads"] == reads


def test_no_water_in_her_hold_and_her_wash_where_she_is(film):
    MW, MB, _MH = mods()
    scene, d = film
    pic = picture(scene, 260)
    a = MW.runtime(scene).areas[0]
    M = d["barge"].matrix_world
    x0, y0 = a.win.rect[0], a.win.rect[1]
    j, i = (int(round((v - o) / a.patch.dx)) for v, o in ((M.translation.y, y0), (M.translation.x, x0)))
    assert pic["z"][j, i] < MB.LEVEL - 0.9 * MB.DRAUGHT
    foam = np.argwhere(pic["foam"] > 0.2) * a.patch.dx + (y0, x0)
    assert len(foam) and np.hypot(foam[:, 1] - M.translation.x, foam[:, 0] - M.translation.y).max() < 2 * MB.LONG


def test_no_water_comes_through_a_thin_side(film):
    """Seen in the clip: the cells are 25 cm, her side is 35 cm thick, and the drawn water reached into the hold along it."""
    MW, MB, _MH = mods()
    scene, d = film
    for f in (260, 692, 1300):
        scene.frame_set(f)
        MW.sync(scene)
        ob = next(o for o in scene.objects if o.get(MW.TAG) == "river 1")
        co = np.empty(3 * len(ob.data.vertices), np.float32)
        ob.data.vertices.foreach_get("co", co)
        M = np.array(d["barge"].matrix_world)
        at = (co.reshape(-1, 3) + np.array(ob.matrix_world)[:3, 3] - M[:3, 3]) @ M[:3, :3]
        hold = (at[:, 0] > -0.26 * MB.LONG) & (at[:, 0] < 0.35 * MB.LONG) & (np.abs(at[:, 1]) < MB.BEAM / 2 - 0.35)
        assert hold.any() and at[hold, 2].max() < 0.25 - MB.DRAUGHT                    # (under the floor of her hold)
        top = (np.abs(at[:, 0]) < 0.25 * MB.LONG) & (at[:, 2] > -0.5)                     # (and it still meets her skin)
        y = np.abs(at[top, 1])
        assert y.min() > MB.BEAM / 2 - 0.2 and (y < MB.BEAM / 2 + 0.005).sum() > 20
