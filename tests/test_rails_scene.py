"""Task 0904b: railway tracks in the scene (``blender/rails.py``, ``rail_looks.py``) – put, changed, taken away; what the view
and a picture show; a save that keeps the choices alone; load, undo. Blender as a Python module (no undo stack here: undo is
done by hand as Blender does it).

    ~/venv/bin/python -m pytest -q tests/test_rails_scene.py
"""

from __future__ import annotations

import json
import os
import shutil

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import rail_looks as RL  # noqa: E402
from fresing_render.blender import rails  # noqa: E402
from fresing_render.blender import web3d  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core import rail_shapes as S  # noqa: E402
from fresing_render.core import rail_track as T  # noqa: E402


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


def net(long=40.0, y=0.0, *more, type_="nl_main"):
    return N.Net("NL", (N.Track("a", ((-long / 2, y), (long / 2, y)), use="main", type=type_), *more))


SIDE = N.Track("b", ((-20, 8), (20, 8)), use="yard", type="nl_yard_timber")


def objects(scene, what=""):
    return {k: o for k, o in rails._objects(rails.collection(scene)).items() if k.startswith(what)}


def camera(scene, at=(-6, -3, 1.6), to=(4, 0, 0)):
    from mathutils import Vector
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
    scene.collection.objects.link(c)
    c.location = at
    c.rotation_euler = (Vector(to) - Vector(at)).to_track_quat("-Z", "Y").to_euler()
    scene.camera = c
    return c


def shown(scene) -> dict:
    """What the view's instances are: shape's tag -> how many."""
    bpy.context.view_layer.update()
    out = {}
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.is_instance and i.object.get(rails.SHAPES):
            k = "|".join(i.object[rails.SHAPES].split("|")[2:])
            out[k] = out.get(k, 0) + 1
    return out


def picture(scene, tmp_path, name) -> np.ndarray:
    r = scene.render
    r.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", 4, False
    r.resolution_x, r.resolution_y, r.resolution_percentage = 160, 100, 100
    r.filepath = str(tmp_path / f"{name}.png")
    if scene.world is None:
        scene.world = bpy.data.worlds.new("w")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(r.filepath)
    px = np.array(im.pixels[:]).reshape(100, 160, 4)[..., :3]
    bpy.data.images.remove(im)
    return px


def test_put_change_and_take_away(scene):
    assert rails.net(scene) is None and rails.text(scene) == ""
    w = rails.put(scene, net())
    assert len(objects(scene)) == 2 and rails.net(scene) == w.net
    for o in objects(scene).values():
        assert o.hide_select and not o.get("fr_kind") and not o.animation_data
    tie = sum(len(w.own_sleepers(i)) for i in w.tracks)
    assert shown(scene) == {"tie|mid": tie}                  # the view: light sleepers, no stones
    assert [t for fn in web3d.hooks("WEB_LEFT") for t in fn(scene)] == ["the railway tracks"]
    # a second track of another kind: the first one's objects are left alone
    was = {k: (o.name, o.data.name) for k, o in objects(scene).items()}
    rails.put(scene, net(40.0, 0.0, SIDE))
    now = {k: (o.name, o.data.name) for k, o in objects(scene).items()}
    assert len(now) == 4 and all(now[k] == v for k, v in was.items())
    assert rails.update(scene) == 0                          # nothing changed: nothing written
    rails.put(scene, None)
    assert rails.collection(scene) is None and rails.net(scene) is None
    assert not [c for c in bpy.data.collections if c.get(rails.SHAPES)] and not [o for o in bpy.data.objects if o.get(rails.SHAPES)]


def test_a_new_look_keeps_the_objects(scene):
    rails.put(scene, net())
    was = {o.name: o.data.name for o in objects(scene).values()}
    k = rails.set_look(scene, "a", use=0.2, stones="basalt")
    assert (k.use, k.stones) == (0.2, "basalt") and rails.look(scene, "a") == k
    assert {o.name: o.data.name for o in objects(scene).values()} == was
    for o in objects(scene).values():
        assert o[RL.USE] == pytest.approx(0.2) and tuple(o[RL.STONE_B]) == pytest.approx(RL.STONES["basalt"][1])
    rails.set_look(scene, "a", age="WORN")                   # other sleepers, other stones
    assert {str(c[rails.SHAPES]).split("|")[1] for c in rails._used_shapes([scene])} == {"WORN", ""}
    with pytest.raises(ValueError):
        rails.set_look(scene, "a", age="ANCIENT")
    rails.set_look(scene, "a", use=None, stones=None, age=None)
    assert rails.look(scene, "a") == T.usual_look(rails.worked(scene).tracks["a"])
    assert json.loads(rails.collection(scene)[rails.LOOKS]) == {}


def test_a_picture_has_stones_near_by_and_none_without_ready(scene, tmp_path):
    rails.put(scene, net(60.0))
    camera(scene)
    lamp = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    lamp.data.energy, lamp.rotation_euler = 3.0, (0.7, 0.3, 0)
    scene.collection.objects.link(lamp)
    plain = picture(scene, tmp_path, "plain")                # started by Blender itself: the bed's own surface
    assert rails.ready(scene)
    bays = [c for c in rails._used_shapes([scene]) if "|bay|" in c[rails.SHAPES]]
    assert len(bays) == 3 and all(len(o.data.vertices) > 1000 for c in bays for o in c.objects)
    real = picture(scene, tmp_path, "real")
    grain = [np.abs(np.diff(p.mean(2)[2:35], axis=1)).mean() for p in (plain, real)]
    assert grain[1] > 1.25 * grain[0]                        # broken rock in the foreground, not a smooth bank
    assert abs(plain[2:35].mean() - real[2:35].mean()) < 0.12
    assert shown(scene).keys() == {"tie|mid"}                # the view still has none


def test_a_save_keeps_the_choices_alone(scene, tmp_path):
    rails.put(scene, net(40.0, 0.0, SIDE))
    rails.set_look(scene, "a", dirt=0.5)
    rails.ready(scene)
    before = {k: len(o.data.vertices) for k, o in objects(scene).items()}
    path = str(tmp_path / "t.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert os.path.getsize(path) < 1_500_000                 # (the stones alone are over 100 MB)
    assert {k: len(o.data.vertices) for k, o in objects(scene).items()} == before     # drawn again after the save
    assert not any(rails.MS.get_input(o.modifiers[0], "Stones") for o in objects(scene).values())
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert {k: len(o.data.vertices) for k, o in objects(sc).items()} == before
    assert rails.look(sc, "a").dirt == 0.5 and [t.id for t in rails.net(sc).tracks] == ["a", "b"]
    n = shown(sc)
    assert n["tie|mid"] == sum(len(rails.worked(sc).own_sleepers(i)) for i in ("a", "b")) and n["plate|mid"] == 6
    # in the file itself every made mesh is empty
    other = shutil.copy(path, str(tmp_path / "other.blend"))
    with bpy.data.libraries.load(other, link=True) as (src, dst):
        dst.objects = [n for n in src.objects if n.startswith("FR ")]
    linked = [o for o in dst.objects if o is not None]
    assert linked and all(len(o.data.vertices) == 0 for o in linked)


def test_undo_brings_the_tracks_back(scene):
    """As Blender does it: the collection's texts and the meshes come back, some empty."""
    rails.put(scene, net())
    c = rails.collection(scene)
    old_text, old_key = c[rails.NET], c[rails.KEY]
    had = {k: len(o.data.vertices) for k, o in objects(scene).items()}
    objs = set(bpy.data.objects.keys())
    c[rails.NET] = N.to_text(net(20.0))                      # another state in memory, its meshes empty
    for o in objects(scene).values():
        o.data.clear_geometry()
    rails.undo_post()
    assert objects(scene) and set(bpy.data.objects.keys()) == objs       # nothing made in a handler (task 0682)
    c[rails.NET] = old_text
    rails.undo_post()
    assert {k: len(o.data.vertices) for k, o in objects(scene).items()} == had and c[rails.KEY] == old_key


def test_in_a_terrain_the_net_is_the_stamps(scene):
    t = MT.make(scene, 80.0, 60.0, 0.5)
    ground = float(t.height_fine(0.0, 20.0))
    w = rails.put(scene, net(60.0, 0.0))
    c = rails.collection(scene)
    assert rails.NET not in c and c.name in [x.name for x in MT.collection(scene).children]
    t = MT.current(scene)
    assert t.stamp("rails").net == N.to_text(w.net) and t.stamp("rails").sink == pytest.approx(rails.SUNK)
    # the ground lies under the bed's own surface everywhere, and as before further off
    x = np.linspace(-25, 25, 41)
    bed = next(o for k, o in objects(scene, "mesh").items())
    co = np.empty(len(bed.data.vertices) * 3, np.float32)
    bed.data.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) + np.array(bed.location)
    lowest = co[np.abs(co[:, 1]) < 1.0][:, 2].min()
    assert max(float(t.height_fine(q, 0.0)) for q in x) < lowest + 0.02
    assert float(t.height_fine(0.0, 20.0)) == pytest.approx(ground, abs=1e-6)
    t.dab("raise", 0.0, 15.0, 5.0, 0.4)                      # a brush beside it: the tracks stand
    n = {k: o.data.name for k, o in objects(scene).items()}
    MT.update(scene)
    assert {k: o.data.name for k, o in objects(scene).items()} == n
    rails.remove(scene)
    assert MT.current(scene).stamp("rails") is None and rails.collection(scene) is None
    rails.put(scene, net(60.0, 0.0))
    MT.remove(scene)                                         # the terrain away: its tracks with it
    assert rails.net(scene) is None and not [o for o in bpy.data.objects if o.get(rails.TAG)]


def test_the_terrain_does_not_fill_a_groove(scene):
    MT.make(scene, 60.0, 40.0, 0.5)
    rails.put(scene, net(40.0, 0.0, type_="port_paved"))
    t = MT.current(scene)
    a = 0.5 * rails.worked(scene).tracks["a"].apart
    assert float(t.height_fine(0.0, a - 0.045)) < -0.10 and float(t.height_fine(0.0, 1.55)) < -T.PAVE_LOW


def test_every_kind_of_track_can_be_drawn(scene):
    n = N.Net("NL", tuple(N.Track(k, ((0, 6.0 * i), (6, 6.0 * i)), use="yard", type=k) for i, k in enumerate(S.RT.TYPES)))
    rails.put(scene, n)
    assert len(objects(scene, "mesh")) == len(S.RT.TYPES)
    got = shown(scene)
    assert got["tie|mid"] == sum(int((c.points["kind"] == T.TIE).sum()) for c in T.build(rails.worked(scene)).values())
    for m in S.MATS:                                         # every look is there and complete
        mat = RL.material(m)
        assert mat.node_tree.nodes and any(x.type == "OUTPUT_MATERIAL" and x.inputs[0].is_linked for x in mat.node_tree.nodes)
        assert not [x for x in mat.node_tree.nodes if x.type in ("TEX_IMAGE", "SCRIPT")]


def test_many_kilometres_show_boxes_in_the_view(scene):
    rails.put(scene, net(4000.0))
    assert set(shown(scene)) == {"tie|far"}


def test_the_weather_reaches_the_tracks(scene):
    from fresing_render.blender import weather_look as WL
    rails.put(scene, net())
    scene["fr_wx_wet"] = 0.0
    if not WL._active(scene):
        scene[WL.WET] = 0.8
    rails.ready(scene)
    assert WL.is_wrapped(RL.material("rail")) and not WL.is_wrapped(RL.material("weed"))
    for k in (WL.WET, WL.COVER, "fr_wx_wet"):
        if k in scene:
            del scene[k]
    rails.ready(scene)
    assert not WL.is_wrapped(RL.material("rail"))
