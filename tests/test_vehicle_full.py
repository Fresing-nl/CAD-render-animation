"""Task 1017a: full detail in a project – chosen for one truck, made once, shared, and gone when nobody shows it."""

SECS = 120      # until a run has recorded it (task 1022)
import functools
import json

import bpy
import numpy as np
import pytest

import fresing_render
from fresing_render.blender import ops_truck_page as T, ops_vehicles as O, vehicle_pieces as VP, vehicles as B
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import ahead, cab_room as R, combination, own as OW, page as PG, spec as SP


@pytest.fixture(scope="module", autouse=True)
def app(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    was, B.FOLDER[0] = B.FOLDER[0], str(tmp_path_factory.mktemp("shapes"))
    yield
    B.FOLDER[0] = was
    fresing_render.unregister()


@pytest.fixture
def scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    B.KNOWN.clear()
    return bpy.context.scene


@functools.lru_cache(None)
def _town():
    return SP.write(V.new("truck", design="truck_town", seed=2))


def town(**kw):
    return V.change(SP.read(_town()), **kw)


def shown(scene) -> int:
    """Triangles on the screen, everything at its nearest."""
    for r in B.vehicles(scene):
        B.set_level(r, "NEAR")
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    return sum(len(i.object.data.polygons) for i in dg.object_instances if i.object.type == "MESH" and i.is_instance)


def levels() -> set:
    return {o[B.PART + "_level"].partition(":")[0] for o in bpy.data.objects if B.SHAPE in o}


def made() -> int:
    return len([o for o in bpy.data.objects if B.SHAPE in o or VP.PIECE in o])


def rich_pieces() -> int:
    used = {row[0] for o in bpy.data.objects if VP.ROWS in o for row in json.loads(o[VP.ROWS])}
    return len([o for o in bpy.data.objects if VP.PIECE in o and o[VP.PIECE] not in used])


def test_full_and_back(scene):
    a, b = B.add(scene, town(), name="A"), B.add(scene, town(), (12, 0, 0), name="B")
    text, usual = a[B.TEXT], shown(scene)
    assert levels() == {"near", "light", "distant", "far"}
    B.change(scene, a, quality="full")
    assert json.loads(a[B.TEXT]) == {**json.loads(text), "quality": "full"} and b[B.TEXT] == text
    assert "full" in levels()
    assert shown(scene) > usual + 100_000                                        # only the one of them
    assert a.data[B.SHAPE] == b.data[B.SHAPE]                                    # from far away they are the same
    n = made()
    c = B.add(scene, B.spec(a), (24, 0, 0), name="C")
    assert made() == n                                                           # the same shapes once more, none made again
    B.change(scene, c, quality=None)
    assert "full" in levels()                                                    # A still shows it
    B.change(scene, a, quality=None)
    assert a[B.TEXT] == text and "full" not in levels() and rich_pieces() == 0
    B.remove(scene, c)
    assert shown(scene) == usual


def test_what_a_ray_meets_is_the_truck(scene):
    root = B.add(scene, town(quality="full"), name="A")
    B.set_level(root, "NEAR")
    dg = bpy.context.evaluated_depsgraph_get()
    dg.update()
    hit, _loc, _n, _i, ob, M = scene.ray_cast(dg, (20, .3, 1.6), (-1, 0, 0))
    assert hit and B.of_hit(scene, ob, M) == root and B.met(scene, ob, M) == root


def test_in_parts_the_same_objects_stay(scene):
    root = B.add(scene, town(), name="A", parts=True)
    was = {o[B.PART]: o.name for o in B._own_objects(root)}
    at = {o[B.PART]: np.array(o.matrix_basis) for o in B._own_objects(root)}
    door = next(o for o in B._own_objects(root) if o[B.PART] == "door_fl")
    door.rotation_euler.z = .7
    door.keyframe_insert("rotation_euler", frame=1)
    B.change(scene, root, quality="full")
    now = {o[B.PART]: o.name for o in B._own_objects(root)}
    assert was.items() <= now.items()
    parts = {o[B.PART]: o for o in B._own_objects(root)}
    for node in ("door_fl", "door_fr", "in_driver_seat.runner", "behind_roof.vent", "steer"):
        assert parts[node].parent == parts["cab"], node
    assert parts["behind_door.lift"].parent == door
    assert parts["in_driver_seat.lift"].parent == parts["in_driver_seat.runner"]
    assert abs(door.rotation_euler.z - .7) < 1e-6 and door.animation_data.action is not None
    for o in B._own_objects(root):
        if o[B.PART] in at and o != door and o[B.PART] != "steer":               # (the wheel stands where the driver holds it, its hinge with it)
            assert np.allclose(at[o[B.PART]], np.array(o.matrix_basis), atol=1e-5), o[B.PART]
    B.rig(root)
    B.change(scene, root, quality=None)
    assert {o[B.PART]: o.name for o in B._own_objects(root)} == was
    assert door.parent == parts["door_fr"].parent == parts["cab"]
    wheel = next(o for o in B._own_objects(root) if o[B.PART] == "steer")
    assert np.allclose(at["steer"], np.array(wheel.matrix_basis), atol=1e-5)


def test_saved_and_opened(scene, tmp_path):
    B.add(scene, town(quality="full"), name="A")
    before = shown(scene)
    path = str(tmp_path / "a.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    root = scene.objects["A"]
    assert SP.is_full(B.spec(root)) and shown(scene) == before
    n = len(bpy.data.objects)
    B._library(B.spec(root))
    assert len(bpy.data.objects) == n                                            # found again, not made again


@pytest.mark.parametrize("how", ("back", "beside", "parts"))
def test_opened_with_only_a_full_one(scene, tmp_path, how):
    """Blender saves what is in use: of the usual shapes only the light and the far one are there then."""
    usual = B.add(scene, town(), name="U", parts=how == "parts")
    want = shown(scene)
    B.remove(scene, usual)
    B.add(scene, town(quality="full"), name="A", parts=how == "parts")
    path = str(tmp_path / "a.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    scene = bpy.context.scene
    assert "near" not in levels()
    if how == "beside":
        full = shown(scene)
        B.add(scene, town(), (12, 0, 0), name="B")
        assert shown(scene) == full + want
    B.change(scene, scene.objects["A"], quality=None)
    assert shown(scene) == want * (2 if how == "beside" else 1) and levels() <= {"near", "light", "distant", "far"}


def test_only_known_qualities():
    for wrong in ("FULL", 7, ["full"]):
        with pytest.raises(ValueError, match="Quality: there is no"):
            town(quality=wrong)


def test_shapes_ahead(tmp_path):
    usual, full = (len(ahead.missing([sp], str(tmp_path / "none"))) for sp in (town(), town(quality="full")))
    assert full > usual
    assert ahead.missing([town(), town(quality="full")], str(tmp_path / "none"))


def test_a_lamp_only_full_has(scene, tmp_path):
    """A lamp in the cab (1017b's): the truck carries it at Full, the others do not."""
    from fresing_render.core.lamps import Lamp
    from fresing_render.core.vehicles.kit import Model, rbox

    def make(v):
        p = rbox("CAB LAMP", "white_lamp", (.1, .2, .02), (.1, 0, -.02), .005, 1)
        p.lamp = "cab_lamp:lens"
        return Model([p], lamps=[Lamp("cab_lamp", "side_marker", (.1, 0, -.03), (0, 0, -1), .2, .1)])
    m = R.Inner("test_lamp", "Test lamp", make, slot="in_lamps", weight=99)
    R.SHELF.add(m)
    try:
        a, b = B.add(scene, town(quality="full"), name="A"), B.add(scene, town(), name="B")
        from fresing_render.blender import lamps as L
        names = [{q.name for q in L.lamps_of(o)} for o in (a, b)]
        assert "cab_lamp" in names[0] and "cab_lamp" not in names[1]
        B.remove(scene, b)
        path = str(tmp_path / "lamp.blend")
        bpy.ops.wm.save_as_mainfile(filepath=path)
        bpy.ops.wm.open_mainfile(filepath=path)
        scene = bpy.context.scene
        c = B.add(scene, town(quality="full"), (12, 0, 0), name="C")
        assert "cab_lamp" in {q.name for q in L.lamps_of(c)}                      # the second one after opening has it too
    finally:
        R.SHELF.drop(m.role, m.id)


def test_on_the_page():
    p = PG.Page(PG.sample(SP.design("truck_town")))
    assert p.quality("full") and SP.is_full(p.sp) and p.touched == {"quality": "full"}
    p.random(4)
    assert SP.is_full(p.sp)                                                      # how it is shown is not what it is
    p.pick_design("truck_site")
    assert SP.is_full(p.sp) and p.quality("") and not SP.is_full(p.sp) and "quality" not in p.sp
    assert "quality" not in json.loads(SP.write(p.sp))


def test_an_own_vehicle_is_kept_as_usual(tmp_path):
    path = OW.save(town(quality="full"), str(tmp_path), "Mine")
    assert not SP.is_full(OW.load(path)) and "quality" not in json.loads(SP.write(OW.load(path)))


def test_with_a_trailer():
    whole = next(sp for _i, _n, sp in OW.ready("truck") if len(combination.row(sp)) > 1)
    full = V.change(whole, quality="full")
    assert SP.is_full(full) and not SP.is_full(full["trailer"]) and not SP.problems(full)


def test_the_button():
    assert "inside the cab" in T.FRESING_OT_veh_quality.description(None, type("P", (), {"value": "full"}))
    assert T.FRESING_OT_veh_quality in T.CLASSES and O.page is not None
