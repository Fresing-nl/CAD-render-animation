"""Task 0862e in the app: a vessel ticked in a river, in a harbour of the app's sea and on the open sea – one hull, her window that
goes along, what the panel says, no foam twice."""

from __future__ import annotations

import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

HERE = os.path.dirname(os.path.abspath(__file__))


@pytest.fixture(scope="module", autouse=True)
def registered():
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    from fresing_render.blender import moving_water as MW
    MW.forget()
    fresing_render.unregister()


def mods():
    from fresing_render.blender import moving_water as MW
    from fresing_render.blender import moving_water_harbour as MB
    from fresing_render.blender import moving_water_hulls as MH
    return MW, MB, MH


def fresh():
    MW, MB, MH = mods()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    MW.forget()
    return bpy.context.scene, MW, MB, MH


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


def test_moved_by_hand_the_water_follows():
    scene, MW, MB, _MH = fresh()
    MB.river(scene)
    hull = MB.barge(scene, (10.0, 0.0, MB.LEVEL), 0.0)
    bpy.context.view_layer.update()
    assert MW.add(scene, [hull])
    MW.prepare(scene)
    rt = MW.runtime(scene)
    assert len(rt.areas) == 1 and rt.hulls
    scene.frame_set(1)
    MW.sync(scene)
    for _ in range(12):
        hull.location.x += 0.08
        bpy.context.view_layer.update()
        rt.now, rt.mode = None, "live"
        assert MW._live(scene, rt) is not None
    a = rt.areas[0]
    assert a.patch.hulls[1] and float(np.abs(a.patch.surface() - a.patch.s0)[a.patch.Tw < 0.02].max()) > 0.02


def test_a_tick_on_her_cargo_ticks_her_hull():
    scene, MW, MB, _MH = fresh()
    MB.river(scene)
    hull = MB.barge(scene, (10.0, 0.0, MB.LEVEL), 0.0)
    bpy.context.view_layer.update()
    box = bpy.data.objects["Barge box 1"]
    pole = MB._box(scene, "Pole", (6.0, 3.1, MB.LEVEL - 2.5), (6.4, 3.5, 3.0), box.data.materials[0], None)
    pole.parent, pole.matrix_parent_inverse = hull, hull.matrix_world.inverted()
    bpy.context.view_layer.update()
    assert MW.add(scene, [box, hull]) == [hull]
    MW.prepare(scene)
    rt = MW.runtime(scene)
    assert len(rt.areas) == 1 and [p.name for p in rt.parts] == ["Barge"]
    assert MW.words_for(scene, box) == ("The hull of 'Barge' moves River 1", "CHECKMARK", False)
    MW.remove(scene, [hull])
    assert MW.add(scene, [pole]) == [pole]                              # (a pole beside her stands in the water by itself)


@pytest.mark.parametrize("body", ["PARTS", "HULL", "AUTO"])
def test_a_copy_counts_as_what_its_original_counts_as(body):
    """Found in reading 1011c: Paste ticked the copy anew and lost the user's own choice."""
    scene, MW, MB, _MH = fresh()
    from fresing_render.blender import copy
    MB.river(scene)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_thrusters.step"), quality="draft") == {"FINISHED"}
    top = next(o for o in scene.objects if o.get("fr_name") == "HULL")
    while top.parent is not None:
        top = top.parent
    bpy.context.view_layer.update()
    MW.add(scene, [top])
    ps = scene.fresing.moving_water.parts
    ps[0].body = body
    copy.paste(scene, [top])
    assert [p.body for p in ps] == [body, body] and ps[1].part != ps[0].part


def test_two_barges_that_pass_share_their_water():
    scene, MW, MB, _MH = fresh()
    MB.river(scene)
    a = MB.barge(scene, (10.0, -9.0, MB.LEVEL), 0.0, "Up")
    b = MB.barge(scene, (14.0, 6.0, MB.LEVEL), math.pi, "Down", long=18.0, beam=5.0)
    bpy.context.view_layer.update()
    MW.add(scene, [a, b])
    scene.frame_start, scene.frame_end = 1, 60
    for ob, way in ((a, 5.0), (b, -5.0)):
        ob.keyframe_insert("location", frame=1)
        ob.location.x += way
        ob.keyframe_insert("location", frame=60)
    MW.prepare(scene)
    scene.frame_set(60)
    MW.sync(scene)
    rt = MW.runtime(scene)
    assert len(rt.areas) == 1 and len(rt.areas[0].things) == 2, (rt.left, rt.why)
    assert float(rt.areas[0].pic["foam"].max()) > 0.05


# ---- the app's sea -------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def coast():
    """A beach with the app's sea and a barge that lies in 3 m of it."""
    from fresing_render.core import coast as C
    scene, MW, MB, _MH = fresh()
    from fresing_render.blender import maker_coast, wading_example as X
    s = scene.fresing
    s.env_detail = "DETAILED"
    maker_coast.make(scene, C.Coast(**X.SETTINGS))
    s.sea.type = "NORTH_SEA"
    s.sea.beaufort = 2.0
    s.sea.swell_hs = 0.0
    bpy.context.view_layer.update()
    from fresing_render.blender import maker_terrain, maker_water
    t, level = maker_terrain.current(scene), maker_water.sea_level(scene)
    x, y = maker_coast.current(scene).place("WATER_LINE")
    way = next(k for k in np.arange(0, 60, 0.5) if level - t.height(x, y + k) > 2.0)
    hull = MB.barge(scene, (x, y + way, level), 0.0)
    bpy.context.view_layer.update()
    MW.add(scene, [hull])
    return scene, hull, (x, y + way, level)


def test_a_barge_in_shallow_sea_near_the_shore_moves_it(coast):
    MW, _MB, _MH = mods()
    from fresing_render.blender import wading
    scene, hull, _at = coast
    scene.frame_start, scene.frame_end = 1, 40
    hull.keyframe_insert("location", frame=1)
    hull.location.x += 1.5
    hull.keyframe_insert("location", frame=40)
    MW.prepare(scene)
    scene.frame_set(40)
    MW.sync(scene)
    rt = MW.runtime(scene)
    print(MW.words_for(scene, hull), rt.quiet, rt.why, rt.left)
    assert [a.win.body for a in rt.areas] == [wading.SEA]
    assert MW.words_for(scene, hull)[0] == "The hull of 'Barge' moves the sea"
    assert hull.name in wading.names(scene) and not MW.ringed(scene)


def test_the_shore_is_put_on_once_with_a_ship_in_its_water(coast, capsys):
    """Found in reading 1011c: the shore asks for the ships' waterlines, those for the water a hull lies in, and that for the shore."""
    MW, _MB, _MH = mods()
    from fresing_render.blender import shore_maps
    scene, hull, _at = coast
    MW.prepare(scene)
    calls = []
    real = shore_maps._sync
    shore_maps._sync = lambda sc: calls.append(1) or real(sc)
    try:
        for detail in ("SIMPLE", "DETAILED"):
            scene.fresing.env_detail = detail
        capsys.readouterr()
        calls.clear()
        assert shore_maps.sync(scene)
    finally:
        shore_maps._sync = real
    assert "left out" not in capsys.readouterr().out and len(calls) == 1


def test_the_same_barge_at_speed_keeps_the_sea_s_own_wake(coast):
    MW, _MB, _MH = mods()
    from fresing_render.blender import wading
    scene, hull, at = coast
    scene.frame_start, scene.frame_end = 1, 40
    hull.animation_data_clear()
    hull.location = at
    hull.keyframe_insert("location", frame=1)
    hull.location.x += 8.0
    hull.keyframe_insert("location", frame=40)
    MW.prepare(scene)
    rt = MW.runtime(scene)
    text, icon, remark = MW.words_for(scene, hull)
    assert not rt.areas and remark and "wake" in text, (text, icon)
    assert MW.ringed(scene) == {hull.name} and hull.name not in wading.names(scene)


def test_the_ring_of_foam_goes_when_she_moves_the_sea_and_comes_back(coast):
    MW, _MB, _MH = mods()
    from fresing_render.blender import surroundings
    scene, hull, at = coast
    hull.animation_data_clear()
    hull.location = at
    MW.prepare(scene)
    assert not MW.ringed(scene)
    scene.fresing.moving_water.parts[0].body = "PARTS"
    MW.prepare(scene)
    assert not MW.ringed(scene) and not MW.runtime(scene).hulls
    scene.fresing.moving_water.parts[0].body = "HULL"
    MW.prepare(scene)
    assert MW.runtime(scene).hulls and surroundings.root_object() is not None


def test_a_vessel_on_the_open_sea_says_so():
    import sail_scenes as S
    from fresing_render.blender import moving_water as MW
    got = S.fleet("NORTH_SEA")
    scene, a = got[0], got[1]
    before = {o.name for o in bpy.data.objects if o.get("fr_env") == "hull_foam"}
    MW.add(scene, [a])
    MW.prepare(scene)
    text, _icon, remark = MW.words_for(scene, a)
    assert remark and text == "Open sea: her wake is drawn there already"
    assert not MW.runtime(scene).areas
    assert {o.name for o in bpy.data.objects if o.get("fr_env") == "hull_foam"} == before


def test_her_propellers_push_a_river_but_not_the_app_s_sea():
    """The sea draws their churn itself (0838)."""
    from fresing_render.blender import build, maker_terrain as MT, maker_water, vessel_work as VW, wading
    from fresing_render.core import water as W
    scene, MW, _MB, _MH = fresh()
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_thrusters.step"), quality="draft") == {"FINISHED"}
    VW.set_up_test_model(scene)
    v = scene.fresing.vessel_work
    v.side, v.thrust, v.mode = "PORT", 0.8, "DP"
    bpy.context.view_layer.update()
    level = next(o for o in bpy.data.objects if o.get("fr_env") == "sea").matrix_world.translation.z
    t = MT.make(scene, 160, 90, 1.0, centre=(20, 0))
    MT.take_the_floor(scene)
    W.add_body(t, W.River(id="river 1", points=((-55.0, 0.0), (95.0, 0.0)), levels=(level, level - 0.001), width=50.0, depth=9.0, bank=2.0))
    MT.update(scene)
    maker_water._changed(scene, t)
    hull = next(o for o in scene.objects if o.get(build.PROP_NAME) == "HULL")
    MW.add(scene, [hull])
    scene.frame_start, scene.frame_end = 1, 30
    MW.prepare(scene)
    rt = MW.runtime(scene)
    a = next(a for a in rt.areas if a.win.body == "river 1")
    assert sum(rt.parts[k].jet is not None for k in a.things) == 3
    assert all(rt.parts[k].jet is None for x in rt.areas if x.win.body == wading.SEA for k in x.things)
    scene.frame_set(30)
    MW.sync(scene)
    p = a.patch
    j = slice(int((6.5 - p.y0) / p.dx), int((9 - p.y0) / p.dx)), slice(int((0 - p.x0) / p.dx), int((36 - p.x0) / p.dx))
    k = slice(int((-9 - p.y0) / p.dx), int((-6.5 - p.y0) / p.dx)), j[1]
    push = max(float(np.abs(p.vc[q]).max()) for q in (j, k))
    assert push > 0.3
    v.mode = "STILL"
    MW.prepare(scene)
    a = next(a for a in MW.runtime(scene).areas if a.win.body == "river 1")
    scene.frame_set(30)
    MW.sync(scene)
    assert max(float(np.abs(a.patch.vc[q]).max()) for q in (j, k)) < 0.5 * push


@pytest.mark.parametrize("turned", [0.0, 1.1])
def test_her_propellers_push_where_they_are(turned, monkeypatch):
    """A vessel that is driven lies as she was put (0843b), not only along x."""
    from fresing_render.blender import build, drive_sea, joints, vessel_work as VW
    scene, MW, _MB, MH = fresh()
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_thrusters.step"), quality="draft") == {"FINISHED"}
    VW.set_up_test_model(scene)
    bpy.context.view_layer.update()
    hull = next(o for o in scene.objects if o.get(build.PROP_NAME) == "HULL")
    MW.add(scene, [hull])
    if turned:
        lay = VW.layout(scene)
        monkeypatch.setattr(drive_sea, "frame", lambda _s: (2.0, 1.0, turned, lay["hl"], lay["hb"]))
        monkeypatch.setattr(VW, "stored_layout", lambda _s: None)
    scene.fresing.moving_water.parts[0].body = "HULL"
    w = next(iter(MH.find(scene, None, MW.nodes(scene), None)[0].values()))
    home = MH._rel(w.parts[0], None) @ w.rel
    want = [joints.axis_world(VW._joint(scene, r.joint))[0] for r in VW.rows(scene)]
    got = MH._rows(scene, w)
    assert len(got) == 3
    for i, M in got:
        assert np.allclose((home @ M)[:2, 3], np.array(want[i])[:2], atol=0.01)
        assert np.allclose((home @ M)[:2, 0], (np.cos(turned), np.sin(turned)), atol=1e-6)
