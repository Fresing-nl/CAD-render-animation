"""Trucks put together from shared shapes in the scene (task 0883a): what is shared, that every lamp is the right one, picking, parts to drive,
the logo, older shapes, and that nothing is left behind."""
import json
import time

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import lamps, vehicle_pieces as P, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import truck_frame as F


@pytest.fixture(scope="module")
def shapes(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    B.FOLDER[0] = str(tmp_path_factory.mktemp("vehicles"))
    yield B.FOLDER[0]
    B.FOLDER[0] = None
    fresing_render.unregister()


@pytest.fixture
def scene(shapes):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def truck(cab="town", **choices):
    sp = V.new("truck", design="truck_" + cab)
    return V.change(sp, **choices) if choices else sp


def met(scene, ob):
    """[(shared shape, its place in the world)] drawn for an object now."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    return [(i.object.original, np.array(i.matrix_world)) for i in dg.object_instances if i.is_instance and i.parent.original == ob and P.PIECE in i.object.original]


def pieces():
    return {o for o in bpy.data.objects if P.PIECE in o}


def test_a_second_truck_uses_the_first_one_s_shapes(scene):
    a = B.add(scene, truck(axles="4x2", paint={"scheme": "one", "c1": "RAL 3020"}), (0, 0, 0))
    first = pieces()
    b = B.add(scene, truck(axles="6x2", paint={"scheme": "one", "c1": "RAL 5010"}), (0, 5, 0))
    cabs = [{o.name for o, _m in met(scene, v) if "Town" in o.name} for v in (a, b)]
    assert cabs[0] == cabs[1] and len(cabs[0]) == 1
    assert len(pieces() - first) < .6 * len(first)
    assert tuple(a["fr_v_a"]) != tuple(b["fr_v_a"]) and B.spec(b)["axles"] == "6x2"
    n = len(bpy.data.meshes)
    B.change(scene, a, paint={"scheme": "one", "c1": "RAL 9010"}, dirt=.4)
    assert len(bpy.data.meshes) == n                                       # another colour makes nothing
    t = time.thread_time()
    B.change(scene, a, axles="6x2")                                        # nor does a combination that is there
    assert len(bpy.data.meshes) <= n and a.data == b.data and time.thread_time() - t < 1.0


def test_each_level_shows_the_whole_truck(scene):
    v = B.add(scene, truck("site", axles="8x4", body="flat", crane="loader"))
    size = V.design_of(B.spec(v)).size(B.spec(v))
    for level in ("NEAR", "LIGHT"):
        B.set_level(v, level)
        got = met(scene, v)
        assert {o["fr_vehicle_part_level"] for o, _m in got} == {level.lower()} and sum(o.name.count("Wheel") for o, _m in got) == 8
        pts = np.concatenate([np.array([c.co for c in o.data.vertices]) @ m[:3, :3].T + m[:3, 3] for o, m in got])
        assert abs(pts[:, 0].min() - size.rear) < .08 and abs(pts[:, 0].max() - size.front) < .2 and pts[:, 2].min() > -.02
    B.set_level(v, "FAR")
    assert met(scene, v) == []
    assert len(v.data.polygons) <= 300


def test_every_lamp_is_the_right_one(scene):
    """The number a lamp's faces carry + the number its shape starts at = the lamp at that very place in the truck's list."""
    v = B.add(scene, truck("site", axles="6x4", body="flat", rear=["lamps", "drawbar"], roof=["beacons"]))
    every, seen = lamps.lamps_of(v), set()
    lib = {o["fr_vehicle_part_level"]: o for o in bpy.data.objects if P.ROWS in o}
    for level in ("near", "light"):
        rows = json.loads(lib[level][P.ROWS])
        shape = {o[P.PIECE]: o for o in pieces() if o["fr_vehicle_part_level"] == level}
        for key, at, turn, first in rows:
            me = shape[key].data
            if "fr_lamp_i" not in me.attributes:
                continue
            n = len(me.polygons)
            number, mid = np.zeros(3 * n, "f4"), np.zeros(3 * n, "f4")
            me.attributes["fr_lamp_i"].data.foreach_get("vector", number)
            me.attributes["fr_lamp_o"].data.foreach_get("vector", mid)
            for (i, r, _s), o in zip(number.reshape(-1, 3), mid.reshape(-1, 3)):
                if r > 0:
                    q = every[int(i) + first]
                    assert np.allclose(o * [*turn, 1] + at, q.at, atol=2e-3), (level, q.name)
                    seen.add(q.name)
    assert {"dipped.L", "dipped.R", "stop.L", "turn_rear.L", "tail.R"} <= {n.replace("turn_back", "turn_rear") for n in seen} or len(seen) > 20
    assert lamps.set_lamp(v, "dipped.L", True) == 1


def test_a_ray_knows_which_truck_it_met(scene):
    a, b = B.add(scene, truck(), (0, 0, 0)), B.add(scene, truck(), (0, 6, 0), .4)
    for v in (a, b):
        B.set_level(v, "NEAR")
        bpy.context.view_layer.update()
        for x in (.2, -4):
            spot = v.matrix_world @ __import__("mathutils").Vector((x, 0, 9))
            hit = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), spot, (0, 0, -1))
            assert hit[0] and B.of_hit(scene, hit[4], hit[5]) == v


def test_a_truck_in_parts_drives_and_is_as_large(scene):
    sp = truck("site", axles="8x4", body="tipper")
    whole, parts = B.add(scene, sp, (0, 0, 0)), B.add(scene, sp, (0, 8, 0), parts=True)
    names = {o[B.PART] for o in parts.children if B.PART in o}
    axles = F.FRAME.layout(sp).axle_list()
    assert names >= {"body", "steer", "door_fl", "door_fr", *(w for a in axles for w in a.wheels.values())}
    size = []
    for v in (whole, parts):
        B.set_level(v, "NEAR")
        got = [x for ob in (v, *v.children) for x in met(scene, ob)]
        pts = np.concatenate([np.array([c.co for c in o.data.vertices]) @ m[:3, :3].T + m[:3, 3] - np.array(v.matrix_world.translation) for o, m in got])
        size.append((pts.min(0), pts.max(0)))
    assert np.allclose(size[0], size[1], atol=5e-3)
    wheel = next(o for o in parts.children if o.get(B.PART) == "wheel_l3")
    assert np.allclose(wheel.location, (axles[2].x, wheel.location.y, axles[2].r * .978), atol=.01)
    text = json.loads(json.dumps(B.rig(parts)))
    assert len(text["axles"]) == 4
    carried = [q.name for ob in (parts, *parts.children) for q in lamps.lamps_of(ob) if lamps.GLOW not in ob]
    assert sorted(set(carried)) == sorted({q.name for q in lamps.lamps_of(whole)})


def test_the_logo_lies_on_the_body_and_on_a_tractor_s_cab(scene, tmp_path, monkeypatch):
    from fresing_render.blender import locations
    from fresing_render.core import brand
    img = bpy.data.images.new("logo src", 64, 16)
    img.filepath_raw, img.file_format = str(tmp_path / "in.png"), "PNG"
    img.save()
    brand.save_kit(str(tmp_path), brand.BrandKit("Made-up Haulage", color1="#104080", color2="#E06010"), str(tmp_path / "in.png"))
    monkeypatch.setattr(locations, "paths", lambda kind: [str(tmp_path)])
    for sp, (x0, x1) in ((truck(body="box"), (-7, -.5)), (truck("long_round"), (-1.2, 1.6))):
        v = B.add(scene, {**sp, "paint": {"scheme": "company", "c1": "#104080", "c2": "#E06010", "kit": "Made-up Haulage"}})
        logos = [o for o in v.children if B.LOGO in o]
        bpy.context.view_layer.update()
        assert len(logos) == 2
        for o in logos:
            p = np.array([o.matrix_world @ q.co for q in o.data.vertices])
            assert x0 < p[:, 0].min() and p[:, 0].max() < x1 and .8 < np.abs(p[:, 1]).min() and np.abs(p[:, 1]).max() < 1.35
            assert all(q.normal.y * p[0, 1] > 0 for q in o.data.polygons)
        B.remove(scene, v)
    v = B.add(scene, {**truck("long_round", doors="driver"), "paint": {"scheme": "company", "c1": "#104080", "c2": "#E06010", "kit": "Made-up Haulage"}})
    bpy.context.view_layer.update()                                    # its door stands open on the left: the logo is on the right only
    assert [(o.matrix_world @ o.data.vertices[0].co).y < -.8 for o in v.children if B.LOGO in o] == [True]
    B.remove(scene, v)


def test_a_truck_from_before_a_better_shape_keeps_its_own(scene):
    """A module's shape gets better: a truck that stands there keeps the old one, also in another colour; a new one gets the new."""
    from dataclasses import replace
    old = F.module("thing", "tank")
    a = B.add(scene, truck("site", body="flat", left=["tank"]))
    before = {o.name for o, _m in met(scene, a)}
    F.drop("thing", "tank"), F.add(replace(old, version=old.version + 1))
    try:
        B.change(scene, a, dirt=.7)
        assert {o.name for o, _m in met(scene, a)} == before
        b = B.add(scene, truck("site", body="flat", left=["tank"]), (0, 5, 0))
        assert len({o.name for o, _m in met(scene, b)} - before) == 1
    finally:
        F.drop("thing", "tank"), F.add(old)


def test_nothing_is_left_behind_and_a_project_opens_the_same(scene, tmp_path):
    a = B.add(scene, truck("site", axles="8x4", body="tipper"), (1, 2, 0))
    B.set_level(a, "NEAR")
    B.change(scene, a, body="flat")
    B.tidy()
    used = {k for o in bpy.data.objects if P.ROWS in o for k, *_ in json.loads(o[P.ROWS])}
    assert {o[P.PIECE] for o in pieces()} == used
    before, sp = sorted((o.name, m.round(4).tolist()) for o, m in met(scene, a)), B.spec(a)
    path, name = str(tmp_path / "p.blend"), a.name
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    a = bpy.data.objects[name]
    assert B.spec(a) == sp and sorted((o.name, m.round(4).tolist()) for o, m in met(sc, a)) == before
    B.remove(sc, a)
    B.tidy()
    assert not pieces() and not [c for c in bpy.data.collections if c.name.startswith("FR shapes ")] and not [o for o in bpy.data.objects if P.ROWS in o]


def test_a_new_truck_leaves_the_others_lights_alone(scene):
    """The real lights of the others are not made again: with 200 trucks in the scene that took 17 s for one more."""
    a = B.add(scene, truck(), (0, 0, 0))
    of = lambda v: {o.as_pointer() for o in lamps._family(v) if lamps.LIGHT in o}                  # noqa: E731
    before = of(a)
    b = B.add(scene, truck(), (0, 5, 0))
    B.change(scene, b, body="box", state="HAZARD")
    assert before and of(a) == before and len(of(b)) >= len(before) - 4
    n = lamps.refresh(scene)
    assert n == len(of(a)) + len(of(b))


@pytest.mark.parametrize("design", ["semi_reefer_town", "trailer_centre_box", "trailer_car_flat"])
def test_new_wheels_beside_old_ones(scene, design, monkeypatch):
    from fresing_render.blender.ops_vehicles import is_old
    from fresing_render.core.vehicles import modular, spec
    kind = spec.design(design).kind
    with monkeypatch.context() as old:
        old.setattr(modular, "WHEEL_VERSION", 1, raising=False)
        previous = V.new(kind, design=design)
        a = B.add(scene, previous)
        B.set_level(a, "LIGHT")
        before = {o for o, _ in met(scene, a) if o.get("fr_vehicle_of", "").startswith("wheel")}
    assert previous["made"] == 1 and is_old(B.spec(a))
    b = B.add(scene, V.new(kind, design=design))
    B.set_level(b, "LIGHT")
    after = {o for o, _ in met(scene, b) if o.get("fr_vehicle_of", "").startswith("wheel")}
    assert before and after and before.isdisjoint(after)
    assert B.spec(a) == previous and not is_old(B.spec(b))
    B.change(scene, a)
    assert not is_old(B.spec(a)) and a.data == b.data


def test_shared_mesh_and_far_material_follow_the_baker(monkeypatch):
    from fresing_render.core.vehicles import bake
    before = [P.letters("body/box.1", split, part) for split, part in ((False, ""), (True, "body"))]
    monkeypatch.setattr(bake, "CODE", bake.CODE + 1)
    assert all(P.letters("body/box.1", split, part) != old for old, (split, part) in zip(before, ((False, ""), (True, "body"))))
