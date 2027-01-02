"""Task 0904g: bridges, tunnels, walls … on the scene's railway tracks in Blender (``blender/maker_rail_works.py``, ``rail_works.py``, ``ops_rail_works.py``): put there as a
click does, changed on the page, over a road, in a hill, in a hall's floor. Blender as a Python module (the clicks are ``tools/ui_test_maker_rails.py``).

    ~/venv/bin/python -m pytest -q tests/test_maker_rail_works.py
"""

from __future__ import annotations

import numpy as np
import pytest

from tests.test_maker_rails import Layout, registered, scene  # noqa: F401 – the set-up

bpy = pytest.importorskip("bpy")

from fresing_render.blender import maker_rail_works as K  # noqa: E402
from fresing_render.blender import maker_rails as W  # noqa: E402
from fresing_render.blender import maker_roads as MR  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import maker_workshop as MW  # noqa: E402
from fresing_render.blender import ops_maker_rails as OR  # noqa: E402
from fresing_render.blender import ops_maker_roads as RO  # noqa: E402
from fresing_render.blender import ops_rail_works as OP  # noqa: E402
from fresing_render.blender import rail_works as RWB  # noqa: E402
from fresing_render.blender import rails  # noqa: E402
from fresing_render.blender import ui_maker_rails as UI  # noqa: E402
from fresing_render.core import rail_draw as D  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import rail_work_kinds as WK  # noqa: E402
from fresing_render.core.rail_line import RailError  # noqa: E402

SPLIT_FROM = "test_maker_rails"


def ground(scene, f, w=240.0, d=120.0, step=1.0):
    t = MT.make(scene, w, d, step)
    X, Y = t.grid(t.whole())
    t.base[...] = f(X, Y)
    for s in list(t.stamps):
        t.remove_stamp(s.id)
    t.refresh_all()
    MT.update(scene)
    return t


def level(scene, up, x=115.0, count=2):
    ids = W.draw(scene, [(-x, 0.0), (x, 0.0)], D.Want("main", count=count))
    n = W.kept(scene)
    W.apply(scene, n.put(D.replace(n.track(ids[0]), heights=((0.0, up), (2 * x, up)), follow=False)), ids)
    return ids


def obj(scene, wid):
    return RWB.objects(rails.collection(scene)).get(wid)


def hidden(scene):
    """How many of the ground's faces are taken out of the picture."""
    n = 0
    for ob in bpy.data.objects:
        a = ob.data.attributes.get(MR.HIDE) if ob.type == "MESH" else None
        if a is not None and len(a.data):
            v = np.zeros(len(a.data), bool)
            a.data.foreach_get("value", v)
            n += int(v.sum())
    return n


def test_a_bridge_over_a_road_lifts_the_track(scene):  # noqa: F811
    t = ground(scene, lambda X, Y: 0.0 * X, 600.0, 120.0)
    RO.draw(scene, "street", [(0.0, -55.0), (0.0, 0.0), (0.0, 55.0)])
    ids = W.draw(scene, [(-290.0, 0.0), (290.0, 0.0)], D.Want("yard"))
    was = float(W.worked(scene).tracks[ids[0]].height(290.0)[0])
    wid, said = K.add(scene, "concrete", ids[0], 288.0)
    now = float(W.worked(scene).tracks[ids[0]].height(290.0)[0])
    assert "lifted" in said and "over the road" in said and now - was > 4.0
    k = K.get(scene, wid)
    assert k.a < 285.0 and k.b > 295.0 and k.b - k.a < 45.0
    assert K.problems(scene, wid) == []
    assert float(t.height(np.array([0.0]), np.array([0.0]))[0]) < 0.6                       # no dam on the road
    assert len(obj(scene, wid).data.polygons) > 500


def test_over_a_river_it_reaches_past_the_banks(scene):  # noqa: F811
    """The river's banks cut into the dam: the bridge must go on to where the dam is whole again (the track hung in the air there)."""
    from fresing_render.blender import ops_maker_water as WA
    t = ground(scene, lambda X, Y: 3.0 + 0.0 * X, 240.0, 160.0)
    WA.draw_river(scene, [(0.0, -78.0), (0.0, 0.0), (0.0, 78.0)], 26.0, 2.0)
    level(scene, 5.2)
    wid, _s = K.add(scene, "truss", "t1", 115.0)
    k = K.get(scene, wid)
    s = np.concatenate([np.arange(k.a - 30.0, k.a - 1.0), np.arange(k.b + 2.0, k.b + 30.0)])
    assert k.a < 100.0 and k.b > 130.0 and k.b - k.a < 80.0
    assert t.height(s - 115.0, np.zeros(len(s))).min() > 5.2 - 0.75


def test_kept_at_its_height_it_says_it_is_too_low(scene):  # noqa: F811
    ground(scene, lambda X, Y: 0.0 * X)
    RO.draw(scene, "street", [(0.0, -55.0), (0.0, 0.0), (0.0, 55.0)])
    level(scene, 3.0)
    wid, said = K.add(scene, "concrete", "t1", 115.0, lift=False)
    ps = K.problems(scene, wid)
    assert not said and len(ps) == 1 and "too low over the road" in ps[0].words and "Bridge 1" in ps[0].words


def test_a_tunnel_opens_the_ground_at_its_mouths_only(scene):  # noqa: F811
    ground(scene, lambda X, Y: 16.0 * np.exp(-(X / 45.0) ** 4))
    level(scene, 0.7)
    was = hidden(scene)
    wid, _s = K.add(scene, "tunnel", "t1", 115.0)
    n = hidden(scene) - was
    assert 8 <= n < 400, n
    W.remove(scene, wid)
    assert hidden(scene) == was and obj(scene, wid) is None and W.kept(scene).works == ()


def test_without_ground_a_tunnel_is_refused_in_words_and_a_bridge_stands(scene):  # noqa: F811
    W.draw(scene, [(-60.0, 0.0), (60.0, 0.0)], D.Want("yard"))
    snap = W.snapshot(scene)
    for kind in WK.NEED_GROUND:
        with pytest.raises(RailError, match="Make a terrain first"):
            K.add(scene, kind, "t1", 60.0)
    assert W.snapshot(scene) == snap
    wid, _s = K.add(scene, "girder", "t1", 60.0)
    assert len(obj(scene, wid).data.polygons) > 500


def test_changed_on_the_page(scene):  # noqa: F811
    ground(scene, lambda X, Y: -8.0 * np.exp(-(X / 40.0) ** 4))
    level(scene, 1.5)
    wid, _s = K.add(scene, "concrete", "t1", 115.0)
    OR.pick(scene, wid, 0)
    mk = scene.fresing.maker
    k = K.get(scene, wid)
    assert mk.rail_work_from == pytest.approx(k.a) and mk.rail_work_to == pytest.approx(k.b) and mk.rail_work_span == pytest.approx(28.0)
    mk.rail_work_to = k.b + 5.0
    assert K.get(scene, wid).b == pytest.approx(k.b + 5.0, abs=0.01)
    mk.rail_work_kind = "girder"
    assert K.get(scene, wid).kind == "girder"
    mk.rail_work_look, mk.rail_work_deck = "red", "ballast"
    assert (K.get(scene, wid).look, K.get(scene, wid).deck) == ("red", "ballast")
    faces = len(obj(scene, wid).data.polygons)
    mk.rail_work_span = 10.0
    assert len(obj(scene, wid).data.polygons) > faces
    mk.rail_work_span = 300.0                                                               # refused in words, nothing changed
    assert OR.SAID["bad"] and "6" in OR.SAID["text"] and K.get(scene, wid).span == 10.0
    mk.rail_work_from = K.get(scene, wid).b
    assert OR.SAID["bad"] and "least" in OR.SAID["text"]
    # the next one of its kind looks like it
    other, _s = K.add(scene, "girder", "t1", 10.0)
    assert K.get(scene, other).look == "red"


def test_the_page_is_drawn_for_every_kind(scene):  # noqa: F811
    ground(scene, lambda X, Y: 16.0 * np.exp(-(X / 45.0) ** 4))
    level(scene, 0.7)
    for kind in WK.KINDS:
        snap = W.snapshot(scene)
        OP.FORM["kind"] = kind
        wid, _s = K.add(scene, kind, "t1", 115.0)
        OR.pick(scene, wid, 0)
        for more in (False, True):
            UI.draw(Layout([]), bpy.context, 10, more)
        assert OP.label(rails.net(scene), K.get(scene, wid)).endswith("Track 1")
        W.put_back(scene, snap)


def test_the_one_that_fits_is_found_by_the_app(scene):  # noqa: F811
    """A hill gets a tunnel, a street a bridge that carries what is asked, a brook under a dam a culvert as wide as the brook."""
    from fresing_render.blender import ops_maker_water as WA
    from fresing_render.core import rail_work_fits as FT
    ground(scene, lambda X, Y: 17.0 * np.exp(-((X + 120.0) / 40.0) ** 4), 420.0, 130.0)
    RO.draw(scene, "street", [(20.0, -60.0), (20.0, 0.0), (20.0, 60.0)])
    WA.draw_river(scene, [(120.0, -60.0), (120.0, 0.0), (120.0, 60.0)], 2.4, 0.6)
    level(scene, 3.8, 205.0)
    made = {}
    for m in (85.0, 225.0, 325.0):
        wid, said = K.add(scene, FT.FITS, "t1", m)
        made[m] = K.get(scene, wid)
        assert said.startswith("it fits "), said
    assert made[85.0].kind == "tunnel" and made[85.0].mouth in WK.MOUTHS
    assert made[225.0].kind in WK.BRIDGES and made[225.0].kind != "culvert" and made[225.0].a < 221.0 and made[225.0].b > 229.0
    assert made[325.0].kind == "culvert" and abs(0.5 * (made[325.0].a + made[325.0].b) - 325.0) < 2.5
    assert not [p.words for p in K.problems(scene, made[225.0].id)]


def test_the_new_fields_on_the_page(scene):  # noqa: F811
    ground(scene, lambda X, Y: 16.0 * np.exp(-(X / 45.0) ** 4))
    level(scene, 0.7)
    wid, _s = K.add(scene, "tunnel", "t1", 115.0)
    OR.pick(scene, wid, 0)
    mk = scene.fresing.maker
    assert (mk.rail_work_mouth, mk.rail_work_mouth2, mk.rail_work_stuff, mk.rail_work_care, mk.rail_work_paint) == ("walls", "same", "usual", "track", True)
    before = len(obj(scene, wid).data.polygons)
    mk.rail_work_mouth, mk.rail_work_mouth2, mk.rail_work_stuff, mk.rail_work_care, mk.rail_work_paint = "hood", "rock", "many", "old", False
    k = K.get(scene, wid)
    assert (k.mouth, k.mouth2, k.stuff, k.care, k.clean) == ("hood", "rock", "many", "old", True)
    assert len(obj(scene, wid).data.polygons) != before
    assert (mk.rail_work_mouth, mk.rail_work_mouth2, mk.rail_work_stuff, mk.rail_work_care, mk.rail_work_paint) == ("hood", "rock", "many", "old", False)
    mk.rail_work_stuff, mk.rail_work_mouth = "usual", "walls"
    assert (K.get(scene, wid).stuff, K.get(scene, wid).mouth) == ("", "")


def test_a_bridge_that_cannot_carry_it_is_refused(scene):  # noqa: F811
    ground(scene, lambda X, Y: -8.0 * np.exp(-(X / 50.0) ** 4), 300.0)
    level(scene, 1.5, 145.0)
    snap = W.snapshot(scene)
    with pytest.raises(RailError, match="90 m is the most"):
        K.add(scene, "swing", "t1", 145.0, stretch=(85.0, 205.0))
    assert W.snapshot(scene) == snap
    wid, _s = K.add(scene, "swing", "t1", 145.0, stretch=(110.0, 180.0))
    OR.pick(scene, wid, 0)
    scene.fresing.maker.rail_work_to = 240.0
    assert OR.SAID["bad"] and "90 m is the most" in OR.SAID["text"] and K.get(scene, wid).b == 180.0


def test_nothing_of_the_dam_stays_beside_a_bridge(scene):  # noqa: F811
    """A ridge of earth stood on the street on both sides of every bridge (task 0904g's slope of the dam, cut off at the deck's edge)."""
    t = ground(scene, lambda X, Y: 0.0 * X, 240.0, 120.0)
    level(scene, 7.5)
    for kind, long in (("half_through", 26.0), ("brick_arch", 34.0), ("concrete", 60.0)):
        snap = W.snapshot(scene)
        wid, _s = K.add(scene, kind, "t1", 115.0, stretch=(115.0 - 0.5 * long, 115.0 + 0.5 * long))
        y = np.linspace(-30.0, 30.0, 121)
        assert float(t.height(np.zeros(121), y).max()) < 0.4, kind
        W.put_back(scene, snap)


def test_a_track_moved_keeps_its_bridge_in_its_place(scene):  # noqa: F811
    ground(scene, lambda X, Y: -8.0 * np.exp(-(X / 40.0) ** 4))
    level(scene, 1.5, count=1)
    wid, _s = K.add(scene, "concrete", "t1", 115.0)
    p = K.middle(scene, wid)
    h = [h for h in D.handles(W.worked(scene), "t1") if h.what == "point"][0]
    base = W.worked(scene)
    for x in (-105.0, -95.0, -85.0):                                                        # a drag: every step from the net before it
        W.move(scene, "t1", h, (x, 0.0), base=base)
    q = K.middle(scene, wid)
    assert np.hypot(q[0] - p[0], q[1] - p[1]) < 0.1 and K.get(scene, wid).a < base.net.work(wid).a - 20.0


def test_a_pit_cuts_the_floor_and_gives_it_back(scene):  # noqa: F811
    from fresing_render.blender import world
    me = bpy.data.meshes.new("floor")
    me.from_pydata([(-40, -40, 0), (40, -40, 0), (40, 40, 0), (-40, 40, 0)], [], [(0, 1, 2, 3)])
    fl = bpy.data.objects.new(world.FLOOR_NAME, me)
    scene.collection.objects.link(fl)
    W.draw(scene, [(-30.0, 0.0, 0.0), (30.0, 5.0, 0.0)], D.Want("yard", "cast_in", floor=True))
    wid, _s = K.add(scene, "pit", "t1", 30.0)
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    x, y, _z = K.middle(scene, wid)
    ok = fl.evaluated_get(dg).ray_cast((x, y, 2.0), (0.0, 0.0, -1.0))[0]
    beside = fl.evaluated_get(dg).ray_cast((x, y + 2.0, 2.0), (0.0, 0.0, -1.0))[0]
    assert not ok and beside
    W.remove(scene, wid)
    assert not [m for m in fl.modifiers if m.name.startswith(RWB.HOLE)]


def test_doors_where_the_track_enters_the_hall(scene):  # noqa: F811
    from fresing_render.core import workshop
    ws = workshop.Workshop()
    for a, b in (((-20.0, -8.0), (20.0, -8.0)), ((20.0, -8.0), (20.0, 8.0)), ((20.0, 8.0), (-20.0, 8.0)), ((-20.0, 8.0), (-20.0, -8.0))):
        ws.add_wall(ws.node_at(*a), ws.node_at(*b))
    ws.sync_rooms()
    MW.put(scene, ws)
    MW.build(scene)
    W.draw(scene, [(-60.0, 0.0, 0.0), (60.0, 0.0, 0.0)], D.Want("yard", "cast_in", floor=True))
    OR.pick(scene, "t1", 0)
    seen = []
    UI.draw(Layout(seen), bpy.context, 10, False)
    assert "fresing.rail_doors" in seen
    n = len(K.through(scene, "t1"))
    assert n == 2 and K.doors(scene, "t1") == n
    new = [o for o in MW.get(scene).openings if o.width == K.DOOR_WIDE]
    assert len(new) == n and all(o.kind == "roller" and o.open == 1.0 for o in new)
    with pytest.raises(RailError, match="no straight wall"):
        K.doors(scene, "t1")


def test_saved_small_and_whole_again(scene, tmp_path):  # noqa: F811
    ground(scene, lambda X, Y: -8.0 * np.exp(-(X / 40.0) ** 4))
    level(scene, 1.5)
    wid, _s = K.add(scene, "truss", "t1", 115.0)
    faces = len(obj(scene, wid).data.polygons)
    path = str(tmp_path / "a.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert len(obj(scene, wid).data.polygons) == faces                                      # whole again after saving
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    rails.sync_for_render(sc)
    assert K.get(sc, wid).kind == "truss" and len(obj(sc, wid).data.polygons) == faces
