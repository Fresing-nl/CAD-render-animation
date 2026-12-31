"""Task 0904f: the overhead line and the third rail in the scene (``blender/rail_beside.py``) – put, changed, a post moved with a
click, taken away; what the view and a picture show; a save that keeps the choices alone; load, undo; in a terrain. Blender as a
Python module (no undo stack here: undo is done by hand as Blender does it).

    ~/venv/bin/python -m pytest -q tests/test_rail_beside_scene.py
"""

from __future__ import annotations

import json
import os
import shutil

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import maker_rails as MR  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import rail_beside as B  # noqa: E402
from fresing_render.blender import rail_beside_looks as BL  # noqa: E402
from fresing_render.blender import rails  # noqa: E402
from fresing_render.blender import web3d  # noqa: E402
from fresing_render.core import rail_beside_shapes as BS  # noqa: E402
from fresing_render.core import rail_draw as D  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import rail_wire as W  # noqa: E402

NAMES = list(BS.PARTS)


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture()
def scene():
    bpy.ops.wm.read_homefile(use_empty=True)
    return bpy.context.scene


def net(long=200.0, use="main", country="NL"):
    return N.Net(country, (N.Track("a", ((-long / 2, 0), (long / 2, 0)), use=use), N.Track("b", (), beside=("a", 4.0), use=use)))


def objects(scene, what=""):
    return {k: o for k, o in B._objects(B.collection(scene)).items() if k.startswith(what)}


def sizes(scene):
    return {k: len(o.data.vertices) for k, o in objects(scene).items()}


def shown(scene) -> dict:
    """Which parts the view shows, and how many of each."""
    bpy.context.view_layer.update()
    out = {}
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.is_instance and i.object.get(B.SHAPES):
            n = NAMES[int(i.object.name.split(".")[0].split()[-1])]
            out[n] = out.get(n, 0) + 1
    return out


def picture(scene, tmp_path, name, at, to, lens=35.0) -> np.ndarray:
    from mathutils import Vector
    c = scene.camera or bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    if scene.camera is None:
        scene.collection.objects.link(c)
        scene.camera = c
        scene.world = bpy.data.worlds.new("w")
        scene.world.node_tree.nodes["Background"].inputs[0].default_value = (0.6, 0.6, 0.6, 1.0)   # (a world's ``color`` is not drawn)
        scene.view_settings.view_transform = "Standard"    # whatever look a new project starts with
    c.location, c.data.lens = at, lens
    c.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", 4, False
    r.resolution_x, r.resolution_y, r.resolution_percentage = 160, 100, 100
    r.filepath = str(tmp_path / f"{name}.png")
    rails.ready(scene)
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(r.filepath)
    px = np.array(im.pixels[:]).reshape(100, 160, 4)[..., :3]
    bpy.data.images.remove(im)
    return px


def test_put_change_and_take_away(scene):
    rails.put(scene, net())
    assert B.choices(scene) is None and B.overhead(scene) is None and B.collection(scene) is None      # nothing by itself
    o = B.put(scene)
    assert o.has("a") and o.has("b") and set(objects(scene)) == {"parts|0|0", "wires|0|0"}
    for ob in objects(scene).values():
        assert ob.hide_select and not ob.get("fr_kind") and not ob.animation_data
    n = shown(scene)
    posts = sum(len(f.posts) for f in o.frames)
    assert n["post_h"] == posts == n["foot_h"] and "clamp_contact" not in n       # the view leaves the smallest out
    assert "the railway's overhead line" in [t for fn in web3d.hooks("WEB_LEFT") for t in fn(scene)]
    assert B.update(scene) == 0
    was = {k: (ob.name, ob.data.name) for k, ob in objects(scene).items()}
    B.change(scene, kind="de_main")
    assert {k: (ob.name, ob.data.name) for k, ob in objects(scene).items()} == was and shown(scene)["post_concrete"] > 5
    assert json.loads(B.collection(scene)[B.CHOICES]) == {"wire": {"kind": "de_main"}}
    B.set_kind(scene, "b", "none")
    assert not B.overhead(scene).has("b") and B.overhead(scene).has("a")
    B.set_kind(scene, "b", "")
    assert B.overhead(scene).has("b") and B.choices(scene) == W.Wire(kind="de_main")
    B.remove(scene)
    assert B.collection(scene) is None and not [c for c in bpy.data.collections if c.get(B.SHAPES)]
    assert not [ob for ob in bpy.data.objects if ob.get(B.TAG) or ob.get(B.SHAPES)] and rails.net(scene) is not None


def test_a_post_moved_taken_away_and_one_more_with_a_click(scene):
    rails.put(scene, net())
    o = B.put(scene)
    f = o.frames[1]
    x, y = (f.p + f.n * f.posts[0])[:2]
    i = B.frame_near(scene, x + 0.6, y - 0.5)
    assert i == 1 and B.frame_near(scene, 0.0, 500.0) is None
    n = len(o.frames)
    to = f.auto + 6.0
    o = B.move_post(scene, i, to)
    i = B.frame_near(scene, x + 6.0, y)
    assert len(o.frames) == n and i is not None and o.frames[i].auto == pytest.approx(f.auto, abs=0.1)
    o = B.move_post(scene, i, to + 3.0)                       # a second time: one row, not two
    assert len(B.choices(scene).moved) == 1 and B.frame_near(scene, x + 9.0, y) is not None
    o = B.remove_post(scene, B.frame_near(scene, x + 9.0, y))
    assert len(o.frames) == n - 1 and not B.choices(scene).moved and len(B.choices(scene).gone) == 1
    o = B.add_post(scene, "a", f.auto)
    assert len(o.frames) == n and B.frame_near(scene, x, y) is not None
    B.move_post(scene, B.frame_near(scene, x, y), f.auto - 5.0)
    assert B.choices(scene).own == (("a", f.auto - 5.0),)
    B.remove_post(scene, B.frame_near(scene, x - 5.0, y))
    assert not B.choices(scene).own


def test_it_follows_the_tracks(scene):
    rails.put(scene, net())
    B.put(scene)
    n = len(B.overhead(scene).frames)
    rails.put(scene, net(400.0))
    assert len(B.overhead(scene).frames) > n and shown(scene)["post_h"] == sum(len(f.posts) for f in B.overhead(scene).frames)
    rails.put(scene, None)                                    # the tracks away: nothing hangs in the air, the choice stays
    assert not objects(scene) and B.choices(scene) == W.Wire() and not [c for c in bpy.data.collections if c.get(B.SHAPES)]
    rails.put(scene, net())
    assert len(B.overhead(scene).frames) == n and objects(scene)


def test_it_goes_with_tracks_drawn_on_the_page(scene):
    """Task 0904c's own functions: drawn, dragged, a yard, a terrain made after them, taken away."""
    MR.draw(scene, [(-150.0, 0.0), (0.0, 0.0), (150.0, 0.0)], D.Want("main", count=2))
    B.put(scene)
    y = lambda: max(f.p[1] for f in B.overhead(scene).frames)  # noqa: E731
    was, frames = y(), len(B.overhead(scene).frames)
    assert frames >= 5 and objects(scene, "wires")
    h = next(h for h in D.handles(MR.worked(scene), "t1") if h.what == "point" and h.i == 1)
    MR.move(scene, "t1", h, (0.0, 12.0))
    assert y() > was + 6.0
    MR.yard(scene, "t1", 30.0, 3, 180.0, "left", 1, False, D.Want("yard"))
    assert len(rails.worked(scene).tracks) > 2 and len(B.overhead(scene).frames) >= frames
    MT.set_up_test(scene)
    MR.into_ground(scene)
    home = MT.collection(scene)
    assert rails.collection(scene).name in home.children
    c = B.collection(scene)
    assert c.name in home.children and c.name not in scene.collection.children
    assert objects(scene, "parts") and objects(scene, "wires")
    for t in [t.id for t in rails.net(scene).tracks]:
        if rails.net(scene) and any(k.id == t for k in rails.net(scene).tracks):
            MR.remove(scene, t)
    assert not objects(scene)


def test_a_picture_shows_wires_and_posts(scene, tmp_path):
    rails.put(scene, net())
    o = B.put(scene)
    f = next(f for f in o.frames if abs(f.p[0]) < 40)
    at, to = f.p + (-9.0, -1.0, 4.5), f.p + (0.0, 1.0, 6.4)
    with_ = picture(scene, tmp_path, "with", at, to)
    B.change(scene, kind="none")
    without = picture(scene, tmp_path, "without", at, to)
    dark = (without.mean(2) - with_.mean(2) > 0.15).mean()
    assert 0.02 < dark < 0.6
    B.change(scene, kind="tram_arm")                          # one wire 300 m of sky away is still there, thin, not gone
    p = picture(scene, tmp_path, "wire", (-90, -3, 1.0), (60, 0, 8), 28)
    assert (np.abs(p - p[60:].mean((0, 1))).max(2)[55:] > 0.05).any()


def test_a_save_keeps_the_choices_alone(scene, tmp_path):
    rails.put(scene, net(600.0))
    B.put(scene, W.Wire(kind="nl_old", colour="green", own=(("a", 33.0),)))
    rails.ready(scene)
    before = sizes(scene)
    path = str(tmp_path / "t.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert os.path.getsize(path) < 1_500_000 and sizes(scene) == before
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert sizes(sc) == before and B.choices(sc) == W.Wire(kind="nl_old", colour="green", own=(("a", 33.0),))
    assert shown(sc)["post_lattice"] > 10
    other = shutil.copy(path, str(tmp_path / "other.blend"))
    with bpy.data.libraries.load(other, link=True) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("FR line")]
    linked = [ob for ob in dst.objects if ob is not None]
    assert len(linked) >= 2 + 2 * len(NAMES) and all(len(ob.data.vertices) == 0 for ob in linked)


def test_undo_brings_it_back(scene):
    rails.put(scene, net())
    B.put(scene)
    c = B.collection(scene)
    old, had, objs = c[B.CHOICES], sizes(scene), set(bpy.data.objects.keys())
    c[B.CHOICES] = json.dumps({"wire": {"kind": "de_main"}})
    for ob in objects(scene).values():
        ob.data.clear_geometry()
    B.undo_post()
    assert set(bpy.data.objects.keys()) == objs and shown(scene)["post_concrete"]       # nothing made in a handler (task 0682)
    c[B.CHOICES] = old
    B.undo_post()
    assert sizes(scene) == had


def test_a_damaged_or_newer_text_does_no_harm(scene):
    rails.put(scene, net())
    B.put(scene)
    c = B.collection(scene)
    for text in ("{", "[]", '{"wire": 3}', '{"wire": {"kind": "maglev"}}', '{"wire": {"new": 1}, "signals": {}}'):
        c[B.CHOICES] = text
        B.load_post()
        B.update(scene)
    assert B.choices(scene) == W.Wire() and json.loads(c[B.CHOICES])["signals"] == {}
    B.change(scene, age="WORN")
    assert json.loads(B.collection(scene)[B.CHOICES]) == {"wire": {"age": "WORN"}, "signals": {}}


def test_posts_stand_on_the_terrain(scene):
    t = MT.make(scene, 260.0, 80.0, 1.0)
    rails.put(scene, net())
    o = B.put(scene)
    assert B.collection(scene).name in [c.name for c in MT.collection(scene).children]
    t = MT.current(scene)

    def feet():
        ob = objects(scene, "parts")["parts|0|0"]
        k, co = np.empty(len(ob.data.vertices), np.int32), np.empty(3 * len(ob.data.vertices), np.float32)
        ob.data.attributes["fr_rb_kind"].data.foreach_get("value", k)
        ob.data.vertices.foreach_get("co", co)
        return co.reshape(-1, 3)[k == NAMES.index("foot_h")]
    a = feet()
    ground = np.asarray(t.height(a[:, 0], a[:, 1]))
    assert len(a) == sum(len(f.posts) for f in o.frames) and (a[:, 2] - ground > 0).all() and (a[:, 2] - ground < 0.2).all()
    x, y = a[0, :2]
    t.dab("raise", float(x), float(y) * 1.3, 6.0, 0.5)        # the ground beside a post comes up: its foot goes with it
    MT.update(scene)
    B.update(scene)
    b = feet()
    assert b[0, 2] - a[0, 2] == pytest.approx(float(np.asarray(t.height(np.array([x]), np.array([y])))[0]) - ground[0], abs=0.02)
    MT.remove(scene)
    assert not [ob for ob in bpy.data.objects if ob.get(B.TAG)]


@pytest.mark.parametrize("kind", ("third_open", "third_covered"))
def test_a_third_rail(scene, kind):
    rails.put(scene, net(60.0, "metro"))
    o = B.put(scene, W.Wire(kind=kind))
    assert o.third and set(objects(scene)) == {"parts|0|0"} and not o.has("a")
    assert shown(scene)["third_rail" if kind == "third_open" else "third_hood"] > 20


def test_every_material_is_complete(scene):
    for m in [BL.material(n) for n in BS.MATS] + [BL.wire_material(n) for n in B.WIRE_MATS]:
        assert any(x.type == "OUTPUT_MATERIAL" and x.inputs[0].is_linked for x in m.node_tree.nodes)
        assert not [x for x in m.node_tree.nodes if x.type in ("TEX_IMAGE", "SCRIPT")]


def test_the_weather_reaches_it(scene):
    from fresing_render.blender import weather_look as WL
    rails.put(scene, net(60.0))
    B.put(scene)
    if not WL._active(scene):
        scene[WL.WET] = 0.8
    rails.ready(scene)
    assert WL.is_wrapped(BL.material("concrete"))
    for k in (WL.WET, WL.COVER, "fr_wx_wet"):
        if k in scene:
            del scene[k]
    rails.ready(scene)
    assert not WL.is_wrapped(BL.material("concrete"))


def test_nothing_runs_while_a_film_plays(scene):
    """No handler of a frame, no driver, no key: 0904f's own rule."""
    rails.put(scene, net())
    before = {n: list(getattr(bpy.app.handlers, n)) for n in ("frame_change_pre", "frame_change_post", "depsgraph_update_post")}
    B.put(scene)
    assert before == {n: list(getattr(bpy.app.handlers, n)) for n in before}
    assert not any("rail_beside" in getattr(f, "__module__", "") for fs in before.values() for f in fs)
    assert not [ob for ob in objects(scene).values() if ob.animation_data or ob.data.animation_data]
