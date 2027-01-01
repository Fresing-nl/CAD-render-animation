"""Task 0905e2: the user's own model, and vehicles that stand there already, on the tracks (``blender/rail_drive.take``)."""

from __future__ import annotations

SECS = 138      # until a run has recorded it (task 1022)

import json
import os
from dataclasses import replace

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, ops_vehicle_rig, rail_drive as T, rails, vehicle_rig as VR, vehicles, workspaces  # noqa: E402
from fresing_render.core import rail_drive as R  # noqa: E402
from fresing_render.core import rail_net as N  # noqa: E402
from fresing_render.core.rail_net import Place  # noqa: E402

DATA = os.path.join(os.path.dirname(__file__), "data")


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        addon_utils.enable("cycles", default_set=True)
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def fresh(step=""):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    if step:
        assert bpy.ops.fresing.import_step(filepath=os.path.join(DATA, step + ".step"), quality="draft") == {"FINISHED"}
        workspaces.switch(sc, "All functions")
    rails.put(sc, N.Net("NL", (N.Track("t1", ((-100, 20), (150, 20), (400, 60)), use="side"),)))
    return sc, build.model_roots(sc)[0] if step else None


def everything(sc) -> dict:
    bpy.context.view_layer.update()
    return {o.name: np.array(o.matrix_world, float) for o in sc.objects}


def off(a, b):
    return max(float(np.abs(a[n] - b[n]).max()) for n in a)


@pytest.mark.parametrize("made", [True, False])
def test_own_model_rolls_on_the_rails(made):
    sc, root = fresh("test_car")
    rig = ops_vehicle_rig.example(sc, root) if made else None
    it = T.take(sc, root, Place("t1", 100.0, 1))
    assert it.own and T.of_object(sc, next(o for o in sc.objects if o.get(build.PROP_KIND) == "part")) == it and not T.NOTE[0]
    d = json.loads(it.own)
    assert len(d["axles"]) == 2
    T.write(sc, it, replace(T.read(it), goals=(R.Goal("t1", 380.0),)))
    before = everything(sc)
    a, _b = T.add_step(sc, it)
    assert animation.bake(sc, a)["warnings"] == []
    ride, fps, w = T.ride_of(sc, it), animation.fps_of(a), rails.worked(sc)
    sp, F, _m = T.wheels_of(sc, root)
    spots = [(q["wheel"], i, s) for i, ax in enumerate(sp["axles"]) for s, q in ax["sides"].items()]
    end = int(ride.seconds * fps)
    for f in np.linspace(1, end, 9).astype(int):
        sc.frame_set(int(f))
        W = np.array(root.matrix_world, float) @ F
        for q, _i, _s in spots:                            # every wheel stands on the rails' height, over the track
            hub = (W @ (*q["at"], 1.0))[:3]
            m = float(w.tracks["t1"].line.locate(hub[:1], hub[1:2])[0][0])
            where = w.tracks["t1"].at(np.array([m]))
            foot = hub - where.up[0] * (q["r"] - R.FLANGE)
            assert abs(float((foot - where.mid[0]) @ where.up[0])) < 0.06, f
            assert abs(abs(float((foot - where.mid[0]) @ where.left[0])) - 0.75) < 0.2, f
    if made:
        js = VR.joints_of(sc, rig)
        rolls = [j for k, j in js.items() if k.endswith(".roll")]
        assert rolls
        from fresing_render.blender import joints
        way = sum(abs(s.b - s.a) for s in ride.stretches)
        sc.frame_set(end + 1)
        for k, j in js.items():
            if k.endswith("L.roll"):
                r = next(q["r"] for q, i, s in spots if s == "L" and k.startswith(str(i + 1)))
                assert abs(abs(joints.get_value(j)) - way / (r - R.FLANGE)) < 0.05 * way / r
    animation.clear_keys(sc)
    assert off(before, everything(sc)) < 1e-3


def test_own_model_where_it_stands():
    sc, root = fresh("test_car")
    with pytest.raises(ValueError, match="no track"):
        bpy.context.view_layer.update()
        root.location.y += 60.0
        bpy.context.view_layer.update()
        T.take(sc, root)
    assert not len(sc.fresing.trains)
    root.location.y -= 40.2
    bpy.context.view_layer.update()
    it = T.take(sc, root)
    assert T.read(it).at.track == "t1"
    T.remove(sc, it, vehicles_too=True)
    assert root.name in sc.objects and not len(sc.fresing.trains)


def test_a_plain_box_stands_on_its_length():
    sc, root = fresh("test_deck")
    it = T.take(sc, root, Place("t1", 120.0, 1))
    assert "No wheels" in T.NOTE[0] and T.ride_of(sc, it).seconds == 0.0


def test_one_mesh_vehicles_become_a_train():
    """What 0905g puts down: vehicles in one mesh with the mark of their train."""
    from fresing_render.core.vehicles import consist
    sc, _root = fresh()
    cs = consist.new("electric", ("container_60", 2))["cars"]
    ride = R.drive(rails.worked(sc), R.Trip(at=Place("t1", 200.0, 1)), R.train_of(consist.write({"fmt": consist.FORMAT, "cars": cs})))
    f, obs = ride.on([0.0]), []
    for i, c in enumerate(cs):
        ob = vehicles.add(sc, c["v"], parts=False, lights=False)
        ob.matrix_world = T._matrix(*f.body(i))
        ob[T.MARK] = json.dumps(["t9", i, 0, 0])
        obs.append(ob.name)
    bpy.context.view_layer.update()
    before = [np.array(sc.objects[n].matrix_world) for n in obs]
    it = T.take(sc, sc.objects[obs[1]])
    bpy.context.view_layer.update()
    tops = T.cars(sc, it)
    assert len(tops) == 3 and all(o.type == "EMPTY" for o in tops) and abs(T.read(it).at.m - 200.0) < 0.3
    assert all(np.abs(np.array(o.matrix_world) - m).max() < 0.3 for o, m in zip(tops, before))
    assert T.take(sc, tops[2]) == it
    T.write(sc, it, replace(T.read(it), goals=(R.Goal("t1", 400.0),)))
    T.add_step(sc, it)
    assert animation.bake(sc, animation.active(sc))["warnings"] == []
    animation.clear_keys(sc)


def test_one_wagon_alone_is_taken():
    sc, _root = fresh()
    ob = vehicles.add(sc, {**T.ready_cars("GOODS", 1)[1]["v"]}, at=(50.0, 20.3, 0.0), heading=np.pi, parts=True, lights=False)
    bpy.context.view_layer.update()
    it = T.take(sc, ob)
    assert T.read(it).at.way == -1 and 35 < T.cars(sc, it)[0].matrix_world.translation.x < 65


def test_a_wagon_left_on_the_next_track_stays_there():
    """Moving a wagon sideways uncouples it on the vehicle page and in Motion alike."""
    from fresing_render.blender import vehicle_rail

    sc, _root = fresh()
    it = T.put(sc, T.ready_cars("GOODS", 2), Place("t1", 200.0, 1))
    first, middle, last = T.cars(sc, it)
    T.remove(sc, it)
    last.location.y += 5.0
    bpy.context.view_layer.update()
    assert vehicle_rail.those(sc, first) == [first, middle]
    assert T.cars(sc, T.take(sc, first)) == [first, middle]
