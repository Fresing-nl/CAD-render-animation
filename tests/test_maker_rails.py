"""Task 0904c: the Outdoor tab's Railway tracks in Blender (``blender/maker_rails.py``, ``ops_maker_rails.py``, ``ui_maker_rails.py``) – drawn
with and without a terrain, on a floor, yards, the page's fields, what gives way, the ground changed under them. Blender as a Python
module (no undo stack, no window: the clicks are ``tools/ui_test_maker_rails.py``).

    ~/venv/bin/python -m pytest -q tests/test_maker_rails.py
"""

from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import maker_rails as W  # noqa: E402
from fresing_render.blender import maker_roads as MR  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import ops_maker_rails as OR  # noqa: E402
from fresing_render.blender import rails  # noqa: E402
from fresing_render.blender import ui_maker_rails as UI  # noqa: E402
from fresing_render.core import rail_draw as D  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import rail_offer as O  # noqa: E402
from fresing_render.core import rail_types as T  # noqa: E402
from fresing_render.core.rail_line import RailError  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


FORM = dict(OR.FORM)


@pytest.fixture()
def scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    MT.forget()
    MR.forget()
    OR.FORM.update(FORM)
    OR.say("")
    return bpy.context.scene


def track(scene, i="t1"):
    return W.worked(scene).tracks[i]


class Layout:
    """Draws a page as far as Blender asks for it: every field is read, every operator must exist."""

    def __init__(self, seen):
        object.__setattr__(self, "seen", seen)

    def __setattr__(self, *_a):
        pass

    def __getattr__(self, name):
        if name in ("row", "column", "box", "split", "grid_flow"):
            return lambda *a, **k: Layout(self.seen)
        if name == "operator":
            def operator(i, **k):
                mod, op = i.split(".")
                assert op in dir(getattr(bpy.ops, mod)), i
                self.seen.append(i)
                return type("Op", (), {})()
            return operator
        if name in ("prop", "template_icon_view"):
            def prop(owner, key, **k):
                getattr(owner, key)
                self.seen.append(key)
            return prop
        return lambda *a, **k: self.seen.append(k.get("text", ""))


def page(scene, more=True) -> list:
    seen = []
    UI.draw(Layout(seen), bpy.context, 10, more)
    return seen


# ---- drawn

def test_without_a_terrain_and_a_terrain_made_after(scene):
    a, = W.draw(scene, [(-200, 0), (0, 0), (200, 80)], D.Want("main"))
    assert rails.net(scene).track(a).follow and track(scene).height(100.0)[0] == pytest.approx(0.644, abs=0.01)
    assert rails.collection(scene).name in scene.collection.children
    assert bpy.ops.fresing.terrain_make() == {"FINISHED"}
    t = MT.current(scene)
    assert t.stamp("rails") is not None and t.stamp("rails").net == N.to_text(rails.net(scene))
    c = rails.collection(scene)
    assert c.name in MT.collection(scene).children and c.name not in scene.collection.children
    q = track(scene).line.at(150.0)[0]
    assert float(t.height(q[:1], q[1:])[0]) > 0.2                # its bed in the ground
    w = W.worked(scene)
    W.remove(scene, a)
    assert rails.net(scene) is None and t.stamp("rails") is None and w is not None


def test_on_a_floor_the_ground_stays(scene):
    MT.make(scene, 400, 400, 1.0)
    W.draw(scene, [(-60, 0, 3.0), (60, 0, 3.0)], D.Want("industry", "factory", floor=True))
    assert track(scene).height(60.0)[0] >= 3.0 and not rails.net(scene).track("t1").follow
    X, Y = np.linspace(-60, 60, 50), np.zeros(50)
    assert np.abs(MT.current(scene).height(X, Y)).max() < 1e-6


def test_what_a_click_lands_on(scene):
    from fresing_render.blender import build
    me = bpy.data.meshes.new("deck")
    me.from_pydata([(-5, -5, 2), (5, -5, 2), (5, 5, 2), (-5, 5, 2)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("deck", me)
    ob[build.PROP_KIND] = "part"
    scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()

    def at(x, y):
        return W.surface(scene, deps, ((x, y, 50.0), (0.0, 0.0, -1.0)))
    p, floor = at(1, 1)
    assert floor and p[2] == pytest.approx(2.0)
    p, floor = at(20, 1)
    assert not floor and p == pytest.approx((20, 1, 0))
    assert W.surface(scene, deps, ((0, 0, 50), (0, 0, 1))) is None
    # a track lying on it is looked through
    W.draw(scene, [(-5, 0, 2.0), (5, 0, 2.0)], D.Want("industry", "factory", floor=True))
    deps = bpy.context.evaluated_depsgraph_get()
    p, floor = at(0.0, track(scene).gauge / 2)
    assert floor and p[2] == pytest.approx(2.0, abs=1e-4)


def test_a_yard_as_far_as_the_mouse(scene):
    MT.make(scene, 1000, 400, 2.0)
    a, = W.draw(scene, [(-450, 0), (450, 0)], D.Want("side"))
    ids = W.yard(scene, a, 100.0, 5, 500.0, "left", 1, False, D.Want("yard"))
    assert len(ids) == 5 and not W.worked(scene).problems
    assert max(track(scene, i).line.end[0] for i in ids) == pytest.approx(-450 + 600, abs=3.0)


# ---- the page

@pytest.mark.parametrize("terrain", (False, True))
def test_the_page_draws_everything(scene, terrain):
    if terrain:
        MT.make(scene, 600, 600, 2.0)
    assert "fresing.rail_draw" in page(scene, False)
    a, = W.draw(scene, [(-250, 0), (250, 0)], D.Want("side"))
    b, c = W.draw(scene, [(-100, 0), (150, 60), (250, 60)], D.Want("side", count=2), start=D.Hit(a, 150.0))
    d, = W.draw(scene, [(100, -200), (120, 200)], D.Want("side"))
    for x in (*rails.net(scene).tracks, *rails.net(scene).points):
        OR.pick(scene, x.id, 0)
        simple, more = page(scene, False), page(scene, True)
        assert set(simple) <= set(more) or x.id in (a, b, c, d)
        assert ("rail_row" in more) == (x.id not in (a, b, c, d))
        assert ("rail_apart_u" in more or "rail_apart_i" in more) == (x.id == c)
    from fresing_render.blender import ui_maker_outdoor
    steps = {title: n for n, (title, _) in enumerate(ui_maker_outdoor.LATER, start=5)}
    assert steps[UI.TITLE] == 10 and UI.TITLE in ui_maker_outdoor.NO_TERRAIN
    assert steps["Bumps and ruts"] == 11 and "Bumps and ruts" not in ui_maker_outdoor.NO_TERRAIN
    assert steps["Surfaces, quays, fences"] == 12 and "Surfaces, quays, fences" not in ui_maker_outdoor.NO_TERRAIN


def test_the_fields_change_the_track(scene):
    W.draw(scene, [(-300, 0), (0, 0), (300, 120)], D.Want("side"))
    mk = scene.fresing.maker
    OR.pick(scene, "t1", 1)
    mk.rail_radius = 400.0
    assert rails.net(scene).track("t1").radii == (400.0,) and mk.rail_radius == 400.0
    mk.rail_height = 3.0
    assert mk.rail_height == pytest.approx(3.0, abs=2e-3) and not mk.rail_follow
    mk.rail_follow = True
    assert mk.rail_height < 1.0
    mk.rail_group = "tram"
    t = track(scene)
    assert t.use.id == "tram" and t.type.id in O.GROUPS["tram"].types
    mk.rail_kind = "tram_street"
    mk.rail_age, mk.rail_use, mk.rail_surface = "WORN", 20.0, "asphalt"
    look = rails.look(scene, "t1")
    assert (look.age, look.use, look.surface) == ("WORN", 0.2, "asphalt")
    before = rails.text(scene)
    mk.rail_radius = 1.0                                     # refused in words or made tighter: never a crash
    assert OR.SAID["bad"] or rails.text(scene) != before
    mk.rail_country = "DE"
    assert rails.net(scene).country == "DE" and track(scene).type.id == "tram_street"


def test_the_buttons(scene):
    W.draw(scene, [(-300, 0), (0, 0), (300, 120)], D.Want("side"))
    OR.pick(scene, "t1", 0)
    W.set_look(scene, "t1", age="WORN")
    assert bpy.ops.fresing.rail_split() == {"FINISHED"}
    net = rails.net(scene)
    assert len(net.tracks) == 2 and all(rails.look(scene, t.id).age == "WORN" for t in net.tracks)
    OR.pick(scene, net.tracks[1].id, 0)
    assert bpy.ops.fresing.rail_remove() == {"FINISHED"} and len(rails.net(scene).tracks) == 1 and not OR.picked(scene)
    assert "t2" not in str(rails.collection(scene)[rails.LOOKS]) or rails.net(scene).tracks[0].id == "t2"
    W.draw(scene, [(-300, 40), (0, 40), (300, 40)], D.Want("side"))
    OR.pick(scene, rails.net(scene).tracks[1].id, 1)
    n = len(OR.track(scene).points)
    assert bpy.ops.fresing.rail_point_remove() == {"FINISHED"} and len(OR.track(scene).points) == n - 1
    with pytest.raises(RuntimeError):                        # its last two points
        bpy.ops.fresing.rail_point_remove()
    assert OR.SAID["bad"]
    for i in (*rails.net(scene).tracks,):
        W.remove(scene, i.id)
    assert not bpy.ops.fresing.rail_yard.poll() and "rail_draw" in dir(bpy.ops.fresing)


def test_every_kind_has_words_and_a_picture():
    for k in T.TYPES:
        assert O.KINDS[k].words and all(len(p) == 2 and p[1] for p in UI.parts(k))
        assert os.path.getsize(UI.picture_file(k)) > 1000, k
    assert len(os.listdir(UI.FOLDER)) == len(T.TYPES)


# ---- put back, refused

def test_put_back_brings_text_and_looks(scene):
    MT.make(scene, 300, 300, 1.0)
    empty = W.snapshot(scene)
    W.draw(scene, [(-100, 0), (100, 0)], D.Want("side"))
    W.set_look(scene, "t1", dirt=0.9)
    one = W.snapshot(scene)
    W.draw(scene, [(-100, 20), (100, 20)], D.Want("side"))
    W.remove(scene, "t1")
    W.put_back(scene, one)
    assert W.snapshot(scene) == one and rails.look(scene, "t1").dirt == 0.9
    W.put_back(scene, empty)
    assert rails.net(scene) is None and MT.current(scene).stamp("rails") is None
    W.put_back(scene, one)
    assert W.snapshot(scene) == one and rails.look(scene, "t1").dirt == 0.9


def test_a_refusal_changes_nothing(scene):
    W.draw(scene, [(-100, 0), (100, 0)], D.Want("side"))
    was = W.snapshot(scene)
    with pytest.raises(RailError):
        W.draw(scene, [(0, 0)], D.Want("side"))
    with pytest.raises(RailError):
        W.yard(scene, "t9", 100.0, 5, 40.0, "left", 1, False, D.Want("yard"))
    with pytest.raises(RailError):
        W.set_look(scene, "t1", use=3.0)
    assert W.snapshot(scene) == was


# ---- the ground, roads, buildings, plants

def test_new_hills_and_a_stroke(scene):
    MT.make(scene, 600, 600, 2.0)
    W.draw(scene, [(-250, 0), (250, 0)], D.Want("side"))
    assert not W.refit(scene)
    assert bpy.ops.fresing.terrain_hills(height=12.0, spacing=200.0, seed=3) == {"FINISHED"}
    z = track(scene).height(np.linspace(0, 500, 60))[0]
    assert np.ptp(z) > 0.3 and not [p for p in W.worked(scene).problems if p.kind == "slope"]
    assert not W.refit(scene)                                # nothing changed since
    t = MT.current(scene)
    was = rails.text(scene)
    far = t.base[:20, :20].copy()
    t.base[:20, :20] += 5.0                                  # a stroke far from the track
    assert not W.refit(scene) and rails.text(scene) == was
    t.base[:20, :20] = far
    t.base[:] += 2.0
    assert W.refit(scene) and rails.text(scene) != was
    assert not W.refit(scene)


def _area(ob):
    return sum(p.area for p in ob.data.polygons)


def test_a_road_gives_way_and_comes_back(scene):
    MT.make(scene, 300, 300, 1.0)
    r = MR.add(scene, "street", [(-120, -20), (0, 0), (120, 30)])
    ob = next(o for o in bpy.data.objects if o.get(MR.TAG) == r.id)
    tiles = list(MT._tile_map(MT.collection(scene)))
    whole, holes = _area(ob), MR.holes(scene, tiles)
    before = W.snapshot(scene)
    W.draw(scene, [(0, -120), (10, 120)], D.Want("side"))
    assert whole - 90 < _area(ob) < whole - 40 and MR.holes(scene, tiles) < holes - 20
    w = track(scene)
    co = np.array([v.co for v in ob.data.vertices]) + np.array(ob.location)
    _m, o, _p = w.line.locate(co[:, 0], co[:, 1], far=10.0)
    from fresing_render.core import rail_bed
    assert np.abs(o).min() > rail_bed.section(w).half - 0.02
    W.put_back(scene, before)
    assert _area(ob) == pytest.approx(whole) and MR.holes(scene, tiles) == holes
    # a tram in the street: the ground under the road stays hidden, the rails lie in it
    W.draw(scene, [(-120, -20), (0, 0), (120, 30)], D.Want("tram", "tram_street"))
    assert MR.holes(scene, tiles) == holes and whole - 1000 < _area(ob) < whole - 600
    # a road's bridge high over a track, and one deep under it, are left whole
    from fresing_render.core import rail_ways
    st = MT.current(scene).stamp("rails")
    for z, cut in ((0.0, True), (6.5, False), (-7.0, False)):
        m = {"co": np.array([(-3.0, -4, z), (3, -4, z), (3, 4, z), (-3, 4, z)]), "faces": np.array([[0, 1, 2, 3]]), "mat": np.array([0]),
             "uv": np.zeros((4, 2)), "mark": np.ones(4)}
        assert (len(rail_ways.clip(st, m)["faces"]) != 1) == cut


def test_a_track_far_away_leaves_a_road_alone(scene):
    MT.make(scene, 600, 300, 2.0)
    r = MR.add(scene, "street", [(-250, -100), (-100, -100)])
    ob = next(o for o in bpy.data.objects if o.get(MR.TAG) == r.id)
    key = ob[MR.KEY]
    W.draw(scene, [(50, 0), (250, 0)], D.Want("side"))
    assert ob[MR.KEY] == key


def test_a_building_says_it_stands_on_a_track(scene):
    from fresing_render.core import rail_ways
    MT.make(scene, 300, 300, 1.0)
    W.draw(scene, [(-100, 0), (100, 0)], D.Want("side"))
    st = MT.current(scene).stamp("rails")
    assert [t.id for t in rail_ways.at(st, [0.0, 5.0], [0.0, 20.0])] == ["t1"] and not rail_ways.at(st, [0.0], [20.0])
    assert float(np.min(st.keep(np.zeros(3), np.linspace(-1, 1, 3)))) == 0.0       # no plants on it


def test_saved_and_opened(scene, tmp_path):
    W.draw(scene, [(-100, 0), (0, 0), (100, 30)], D.Want("side"))
    OR.pick(scene, "t1", 1)
    text = rails.text(scene)
    path = str(tmp_path / "a.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    s = bpy.context.scene
    assert rails.text(s) == text and OR.picked(s) == "t1" and OR.point_of(s) == 1
    assert not [k for k in s.fresing.maker.keys() if k.startswith("rail_") and k not in ("rail_pick", "rail_point")]


def test_plants_make_room_and_come_back(scene):
    from fresing_render.blender import maker_scatter as MS, ops_maker_scatter as P
    MT.make(scene, 160, 160, 0.5)
    lid = MS.add_layer(scene, "bush").id
    P.plants_stroke(scene, lid, [(0.0, y) for y in range(-20, 21, 4)], radius=12.0, strength=1.0)
    first = MS.count(scene, lid)
    ids = W.draw(scene, [(-70, 0), (70, 0)], D.Want("side"))
    MS._write_pending()
    w = track(scene)
    from fresing_render.core import rail_bed
    p = MS.layer_points(scene, lid)
    _m, o, _p = w.line.locate(np.asarray(p["x"]), np.asarray(p["y"]), far=60.0)
    assert 0 < len(o) < first and np.abs(o).min() > rail_bed.section(w).half
    W.remove(scene, ids[0])
    MS._write_pending()
    assert MS.count(scene, lid) == first
