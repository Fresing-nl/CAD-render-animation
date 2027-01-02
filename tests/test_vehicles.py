"""Task 0836b: vehicles in the scene – sharing, paint on the vehicle, levels, lamps, an older one keeps its shape, parts that drive."""
import json
import math
import os

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import build, joints, lamps, vehicle_rig, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, spec as S


def new(kind, **kw):
    """The drafts, whatever designs are offered later."""
    return V.new(kind, **{"design": kind + "_draft", **kw})


@pytest.fixture(scope="module")
def shapes(tmp_path_factory):
    """The app switched on, and off again for the next file; each shape is made once for all tests here."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield B.FOLDER[0]
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene(shapes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    sc.collection.objects.link(cam)
    cam.data.lens = 35
    sc.camera = cam
    return sc


def shown(scene, ob):
    """The names of the shared shapes drawn for a vehicle now."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    return {i.object.name for i in dg.object_instances if i.is_instance and i.parent.original == ob and S and B.SHAPE in i.object.original}


def test_equal_vehicles_share_and_each_keeps_its_own_colour(scene):
    a = B.add(scene, new("van", paint={"scheme": "one", "c1": "RAL 3020"}, seed=1), (0, 0, 0))
    n = len(bpy.data.meshes)
    b = B.add(scene, new("van", paint={"scheme": "one", "c1": "RAL 5010"}, dirt=.8, seed=2), (0, 4, 0), math.pi / 2)
    assert a.data == b.data and len(bpy.data.meshes) == n and len(B.shapes()) == 1
    assert tuple(a["fr_v_a"]) != tuple(b["fr_v_a"]) and b["fr_v_r"][0] == pytest.approx(.8)
    assert tuple(a["fr_v_t1"]) + tuple(a["fr_v_t2"]) != tuple(b["fr_v_t1"]) + tuple(b["fr_v_t2"])
    assert B.vehicles(scene) == [a, b] and B.spec(a)["paint"]["c1"] == "RAL 3020" and b.matrix_world.to_euler().z == pytest.approx(math.pi / 2)
    assert B.web_left_out(scene) == ["2 vehicles"]


def test_the_shape_follows_the_size_in_the_picture(scene):
    v = B.add(scene, new("van"))
    for d, level in ((10, "near"), (60, "light"), (100, "distant"), (200, "distant"), (300, "far")):
        scene.camera.location = (d, 0, 1.5)
        assert shown(scene, v) == {f"FR Large van {level}"}
    scene.camera.data.lens = 350                                            # ten times nearer
    assert shown(scene, v) == {"FR Large van light"}
    for level in ("NEAR", "LIGHT", "DISTANT", "FAR"):
        B.set_level(v, level)
        assert shown(scene, v) == {f"FR Large van {level.lower()}"}
    B.set_level(v, "AUTO")
    scene.camera = None
    assert len(shown(scene, v)) == 1                                       # a scene without a camera


def test_its_lamps_work_and_light_the_road(scene):
    v = B.add(scene, new("truck", state="TURN_LEFT"))
    assert v["fr_lamp_left"] == 1 and v["fr_lamp_right"] == 0
    B.set_state(v, "BRAKING")
    assert v["fr_lamp_stop"] == 1 and B.spec(v)["state"] == "BRAKING"
    near = bpy.data.objects["FR Truck near"].data
    mats = {m.name for m in near.materials}
    assert {"FR lamp dipped low lens", "FR lamp dipped low source", "FR lamp tail pos face"} <= mats
    # two headlamps shine as one light between them: it stands before the nose, not in the cab
    lob = next(o for o in v.children if o.name.startswith("FR lamp light Dipped"))
    x = lob.matrix_basis.translation.x
    V_ = np.empty(3 * len(near.vertices), "f")
    near.vertices.foreach_get("co", V_)
    V_ = V_.reshape(-1, 3)
    here = V_[(abs(V_[:, 1]) < .3) & (abs(V_[:, 2] - lob.matrix_basis.translation.z) < .1)]
    assert here[:, 0].max() < x < here[:, 0].max() + .15


def test_change_keeps_place_and_makes_way(scene):
    v = B.add(scene, new("truck", cab="high"), (5, 1, 0), .4)
    m = v.matrix_world.copy()
    sp = B.change(scene, v, body="box")
    assert sp["cab"] != "high" and B.spec(v) == sp and np.allclose(v.matrix_world, m)
    assert len(B.shapes()) == 1 and "body=box" in B.shapes()[0]                     # the old shape is gone from the project
    glow = [o for o in v.children if lamps.GLOW in o]
    assert len(glow) == 1 and glow[0].data[lamps.LAMPS] == v.data[lamps.LAMPS]
    key = B.shapes()
    B.change(scene, v, paint={"scheme": "contractor", "c1": "RAL 1007"})
    assert B.shapes() == key and v["fr_v_p"][2] == 1
    with pytest.raises(ValueError):
        B.change(scene, v, cab="glider")
    B.remove(scene, v)
    assert not B.shapes() and not B.vehicles(scene) and not [o for o in bpy.data.objects if o.name.startswith("FR lamp") and lamps.EYE not in o]
    assert not [i for i in bpy.data.images if " far " in i.name] and not [x for x in bpy.data.materials if " far" in x.name]


def test_an_older_vehicle_keeps_its_shape(scene, tmp_path, monkeypatch):
    """The kind gets better (version 2): what stands in a saved project stays as it was until the user changes it."""
    from dataclasses import replace
    v = B.add(scene, new("van"))
    path = str(tmp_path / "old.blend")
    count = len(v.data.polygons)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    k = V.design("van_draft")

    def better(sp, level="near", split=False):
        m = k.make(sp, level, split)
        m.parts = [p for p in m.parts if p.name != "MIRROR"]
        return m
    monkeypatch.setitem(S._DESIGNS, "van_draft", replace(k, version=2, make=better))
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    v = B.vehicles(sc)[0]
    assert B.spec(v)["made"] == 1 and len(v.data.polygons) == count and bpy.data.objects.get("FR Large van near") is not None
    B.change(sc, v, dirt=.5)                                               # paint and dirt are no new shape
    assert B.spec(v)["made"] == 1 and len(v.data.polygons) == count
    twin = B.add(sc, B.spec(v), (0, 5, 0))                                  # a copy of the old one looks like the old one
    assert twin.data == v.data
    newest = B.add(sc, new("van"), (0, 9, 0))
    assert newest.data != v.data and len(B.shapes()) == 2
    B.change(sc, v)                                                        # the user asks for the newest
    assert B.spec(v)["made"] == 2 and v.data == newest.data
    assert os.path.getsize(path) < 6e6


def test_a_ray_knows_which_vehicle_it_met(scene):
    a, b = B.add(scene, new("van"), (0, 0, 0)), B.add(scene, new("van"), (0, 6, 0), 1.0)
    scene.camera.location = (9, 3, 1)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for v, (x, y) in ((a, (-2, 0)), (b, (0, 6))):
        hit = scene.ray_cast(dg, (x, y, 9), (0, 0, -1))
        assert hit[0] and B.of_hit(scene, hit[4], hit[5]) == v
    assert B.of(a.children[0]) == a and B.of(scene.camera) is None


def test_ready_to_drive(scene):
    for kw, coupling in (({"kind": "van"}, None), ({"kind": "truck"}, "FIFTH_WHEEL"), ({"kind": "truck", "body": "box"}, "EYE")):
        kw = dict(kw)
        v = B.add(scene, new(kw.pop("kind"), **kw), (3, 2, 0), .3, parts=True)
        sp = B.rig(v)
        assert sp.get("coupling", {}).get("kind") == coupling
        rig = vehicle_rig.set_up(scene, v, sp, name=v.name)
        wheel = next(o for o in B._own_objects(v) if o[B.PART] == "wheel_fl")
        bpy.context.view_layer.update()
        at, yaw = wheel.matrix_world.translation.copy(), wheel.matrix_world.to_euler().z
        joints.set_value(vehicle_rig.joint(scene, rig, "steer"), .3)
        bpy.context.view_layer.update()
        assert (wheel.matrix_world.translation - at).length < 1e-4 and wheel.matrix_world.to_euler().z - yaw > .3
        with pytest.raises(ValueError):
            B.change(scene, v, doors="driver") if kw else B.change(scene, v, extra="beacons")
    with pytest.raises(ValueError):
        B.rig(B.add(scene, new("van")))


def test_parts_meet_where_the_whole_has_them(scene):
    v = B.add(scene, new("van"), (1, 2, 0), .7, parts=True)
    bpy.context.view_layer.update()
    whole = bake.cached(new("van"), B.FOLDER[0])["light"]["V"]
    inv = v.matrix_world.inverted()
    P = []
    for o in B._own_objects(v):
        a = np.empty(3 * len(o.data.vertices), "f")
        o.data.vertices.foreach_get("co", a)
        M = np.array(inv @ o.matrix_world)
        P.append(a.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
    P = np.concatenate(P)
    assert np.allclose(P.min(0), whole.min(0), atol=.03) and np.allclose(P.max(0), whole.max(0), atol=.03)
    B.change(scene, v, extra="beacons")
    assert B.spec(v)["extra"] == "beacons" and all(o[build.PROP_UID].startswith(f"vehicle {v.name} ") for o in B._own_objects(v))
    B.remove(scene, v)
    assert not B.shapes() and not [o for o in bpy.data.objects if B.PART in o]


def drawn(ob):
    """The points an object of shared shapes draws, in the world."""
    got = [(i.object.original.data, np.array(i.matrix_world)) for i in bpy.context.evaluated_depsgraph_get().object_instances if i.is_instance and i.parent.original == ob and i.object.type == "MESH"]
    return np.concatenate([np.array([v.co for v in me.vertices]) @ M[:3, :3].T + M[:3, 3] for me, M in got])


def test_a_trailer_in_parts_stands_as_its_choices_say(scene):
    """Task 0836d1: legs up, body tipped with its tailgate, rear doors on hinges; the same place for every point as in one piece."""
    sp = V.new("semi_tipper", design="semi_tipper_round", tip="up", legs="up")
    v = B.add(scene, sp, (1, 2, 0), .7, parts=True)
    B.set_level(v, "NEAR")
    bpy.context.view_layer.update()
    obs = {o[B.PART]: o for o in B._own_objects(v)}
    assert obs["tailgate"].parent == obs["tip"] and obs["tip"].parent == v
    m, inv = bake.model(sp, "near"), v.matrix_world.inverted()
    for node in ("tip", "tailgate", "legs", "wheel_1l", "wheel_3r"):
        P = np.concatenate([p.V[np.unique(p.T)] for p in m.parts if p.node == node])
        W = drawn(obs[node]) @ np.array(inv)[:3, :3].T + np.array(inv)[:3, 3]
        assert np.allclose(W.min(0), P.min(0), atol=8e-3) and np.allclose(W.max(0), P.max(0), atol=8e-3), node
    B.change(scene, v, tip="down")
    obs = {o[B.PART]: o for o in B._own_objects(v)}
    assert obs["tip"].rotation_euler.y == 0 and obs["tailgate"].parent == obs["tip"]
    assert all(o[build.PROP_UID] == f"vehicle {v.name} {n}" for n, o in obs.items())
    rig = vehicle_rig.set_up(scene, v, B.rig(v), name=v.name)
    assert rig and B.rig(v)["hitch"]["at"][2] == pytest.approx(1.15)
    B.remove(scene, B.add(scene, V.new("semi_heavy"), parts=True))


def test_the_companys_logo_lies_on_its_sides(scene, tmp_path, monkeypatch):
    from fresing_render.blender import locations
    from fresing_render.core import brand
    img = bpy.data.images.new("logo src", 64, 16)
    img.filepath_raw, img.file_format = str(tmp_path / "in.png"), "PNG"
    img.save()
    brand.save_kit(str(tmp_path), brand.BrandKit("Made-up Haulage", color1="#104080", color2="#E06010"), str(tmp_path / "in.png"))
    monkeypatch.setattr(locations, "paths", lambda kind: [str(tmp_path)])
    co = {"scheme": "company", "c1": "#104080", "c2": "#E06010", "kit": "Made-up Haulage"}
    for kw, wide in (({"kind": "van"}, 1.1), ({"kind": "truck", "body": "box"}, 1.35), ({"kind": "truck"}, 1.3)):
        kw = dict(kw)
        v = B.add(scene, new(kw.pop("kind"), paint=co, **kw))
        logos = [o for o in v.children if B.LOGO in o]
        assert len(logos) == 2
        for o in logos:
            P = np.array([q.co for q in o.data.vertices])
            assert .8 < np.abs(P[:, 1]).min() and np.abs(P[:, 1]).max() < wide and np.ptp(P[:, 0]) == pytest.approx(4 * np.ptp(P[:, 2]), rel=.01)
            uv = np.array([q.uv for q in o.data.uv_layers[0].data])
            assert all(p.normal.y * P[0, 1] > 0 for p in o.data.polygons)
            ix = np.array([i for p in o.data.polygons for i in p.vertices])
            # read from outside: along the picture goes to the reader's right
            assert np.corrcoef(uv[:, 0], P[ix, 0] * -np.sign(P[0, 1]))[0, 1] > .99
        B.change(scene, v, paint={"scheme": "white"})
        assert not [o for o in v.children if B.LOGO in o]


def test_another_design_takes_the_vehicles_place(scene, monkeypatch):
    from dataclasses import replace
    d = V.design("van_draft")
    monkeypatch.setitem(S._DESIGNS, "van_two", replace(d, id="van_two", title="Second van", version=4, only={"extra": ("none",)}))
    v = B.add(scene, new("van", extra="beacons", state="HAZARD", paint={"scheme": "one", "c1": "RAL 3020"}), (4, 1, 0), .5)
    m = v.matrix_world.copy()
    sp = B.change(scene, v, design="van_two")
    assert (sp["design"], sp["made"], sp["extra"], sp["state"], sp["paint"]["c1"]) == ("van_two", 4, "none", "HAZARD", "RAL 3020")
    assert np.allclose(v.matrix_world, m) and len(B.shapes()) == 1 and B.shapes()[0].startswith("van_two.4 ")
    # opened in an app that does not have this design: it stays as it is, and can become one that is there
    monkeypatch.delitem(S._DESIGNS, "van_two")
    with pytest.raises(ValueError, match="van_two"):
        B.change(scene, v, dirt=.1)
    assert len(v.data.polygons) > 1000 and B.change(scene, v, design="van_draft")["made"] == 1


def test_a_vehicle_that_does_not_go_together_is_refused(scene):
    sp = {**new("truck", body="box", cab="day"), "cab": "high"}
    with pytest.raises(ValueError, match="higher"):
        B.add(scene, sp)
    with pytest.raises(ValueError):
        B.add(scene, {"kind": "submarine"})
    assert not B.vehicles(scene)


def test_the_text_on_the_vehicle_is_short(scene):
    v = B.add(scene, V.random_spec(11, {"design": ("van_draft", "truck_draft")}))
    assert len(v[B.TEXT]) < 300 and json.loads(v[B.TEXT])["kind"] in ("van", "truck")
