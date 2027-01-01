"""1019a. A turn at the crank, wheel travel and the joint plan."""

SECS = 89      # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import kit, lines, modular as M, truck_frame as F, truck_rig as T
from fresing_render.core.vehicles.drivelines.shafts import spans


def truck(cab="long_round", **kw):
    return F.FRAME.layout(V.new("truck", design="truck_"+cab, **kw))


def test_gear_ratio_and_reverse():
    lay = truck()
    for gear in (-3., 0., 1., 5.):
        motion = T.drive(lay, 1, gear=gear)
        expected = 1/(gear*2.6) if gear else 0
        for wheel in ("wheel_rl", "wheel_rr"):
            assert motion[wheel] == pytest.approx(expected)
        assert motion["crank"] == 1.
    with pytest.raises(ValueError):
        T.drive(lay, math.inf)


@pytest.mark.parametrize("axles,driven", [("6x6", [1,2,3]), ("8x6", [2,3,4]),
                                         ("8x8", [1,2,3,4]), ("10x8", [1,2,3,4])])
def test_one_turn_and_all_shaft_slides(axles, driven):
    lay = truck("site", axles=axles, body="flat", locks="all", final_drive="hub")
    stations = lay.axle_list()
    shaft = next(p for p in lay.pieces(True) if p.kind == "shafts")
    faces = list(spans(shaft.v))
    assert sorted(e for *_, e in faces if e is not None) == sorted(stations[i-1].x for i in driven)
    model = M.placed(shaft.module.make(shaft.v.at("close", True)), shaft)
    nodes = {p.node for p in model.parts}
    nodes.update(f"axle{i+1}.beam" for i in range(len(stations)))
    spec, plan = T.running_gear(lay, nodes, model.doors)
    for gear in (-4., 4.):
        turns = T.drive(lay, 1., gear, steer=.24, locked=True)
        for i in driven:
            for s in "LR":
                assert turns[stations[i-1].wheels[s]] == pytest.approx(1/(gear*4.5))
                assert turns[f"axle{i}.sun.{s}"] == pytest.approx(3.33/(gear*4.5))
        for t in (0., .5, 1.):
            for cross in (0, 1, 2):
                travel = [[a["travel"][(i+j)%2 if cross == 2 else cross]*t for j in (0,1)]
                          for i,a in enumerate(spec["axles"])]
                moved = T.pose(spec, plan, turns, travel, .24)
                for name, a, b, _, _, _, end in faces:
                    assert name in moved and turns[name] == pytest.approx(1/gear)
                    if end is None:
                        continue
                    assert name+".end" in moved and turns[name+".end"] == turns[name]
                    start = moved[name] @ np.r_[a+shaft.at, 1]
                    finish = moved[name+".end"] @ np.r_[b+shaft.at, 1]
                    # Two 70 mm reaches beyond mid-span. Retain at least 10 mm of spline.
                    assert np.linalg.norm(finish-start) < np.linalg.norm(b-a)+.130
                    assert np.linalg.norm(moved[name][:3,:3]-np.eye(3)) > 1


def test_accessories_and_differential():
    lay = truck("site", axles="6x4", body="tipper", gearbox="auto_12_retarder")
    t = T.drive(lay, -2, 2., steer=.32, pto=True, brake=.5)
    assert t["pto"] == -2 and t["retarder"] == -1 and t["retarder_torque"] == .5
    assert T.drive(lay, 1)["pto"] == 0
    wheels = [t[a.wheels[s]] for a in lay.axle_list() if a.driven for s in "LR"]
    assert len(set(wheels)) > 1
    assert np.mean(wheels) == pytest.approx(-1/(4.5 if lay.final()=="hub" else 3.6))


@pytest.mark.parametrize("cab,options", [
    ("long_round", {}), ("long_round", {"springs_front":"independent"}),
    ("site", {"body":"flat","axles":"8x8","locks":"all"}),
    ("electric", {"engine":"electric_axle","axles":"4x2"})])
def test_moving_ports(cab, options):
    lay = truck(cab, **options)
    net = lines.truck(lay)
    nodes = set()
    with kit.at_level("close"):
        for p in lay.pieces(True):
            if p.kind == "axle":
                nodes.update(q.node for q in M.placed(p.module.make(p.v.at("close", True)),p).parts)
    spec, plan = T.running_gear(lay, nodes, {})
    for steer in (0., -.45, .45):
        turns = T.drive(lay, 1., steer=steer)
        for t in (.5, 1.):
            for cross in range(4):
                travel = [[a["travel"][(cross+(i+j)*(cross//2))%2]*t for j in (0,1)]
                          for i,a in enumerate(spec["axles"])]
                matrices = T.pose(spec, plan, turns, travel, steer)
                assert {p.node for p in net.ports.values()}-{"body"} <= matrices.keys()
                current = net.posed(matrices)
                assert not current.check()
                for key, line in current.lines.items():
                    assert lines.length(line.points) == pytest.approx(net.lines[key].length, abs=1e-5)
    with pytest.raises(ValueError, match="stops"):
        T.pose(spec, plan, turns, [[-2., 2.]]*len(spec["axles"]))


def test_cab_hinge_at_both_stops():
    from fresing_render.core.vehicles import cab_kit
    cab = cab_kit.cab("long_round", "high", "near", split=True)
    for t in np.linspace(0, 1, 21):
        net = lines.cab_looms(cab, t)
        assert len(net.lines) == 5 and not net.check()
        assert all(p.node == "cab" for _, p in net.required.values())


def test_spring_stroke_and_wheel_clearance():
    from mathutils.bvhtree import BVHTree
    from fresing_render.core.vehicles.chassis import springs

    def triangles(parts, names, up=0.):
        vertices, faces = [], []
        for p in parts:
            if p.name in names:
                faces.extend((p.T+len(vertices)).tolist())
                vertices.extend((p.V+[0, 0, up]).tolist())
        assert len(faces)
        return BVHTree.FromPolygons(vertices, faces, all_triangles=True)

    for cab in ("long_round", "site", "electric"):
        lay = truck(cab)
        pieces = lay.pieces(True)
        with kit.at_level("close"):
            for axle in (a for a in pieces if a.kind=="axle" and a.v.twin):
                v = axle.v.at("close", True)
                rebound, bump = springs.travel(v)
                parts = M.placed(axle.module.make(v), axle).parts
                wheel = next(p for p in pieces if p.kind=="wheel" and p.at[0]==axle.at[0] and p.at[1]>0)
                tyre = M.placed(wheel.module.make(wheel.v.at("close", True)), wheel).parts
                guard = triangles(parts, {"MUDGUARD"})
                for h in (0., .04, bump):
                    assert not guard.overlap(triangles(tyre, {"TYRE","TREAD"}, h)), (cab,h)
                if v.springs not in ("air", "air_two"):
                    continue
                foot = next(p for p in parts if p.name=="AIR SPRING FOOT")
                bag = next(p for p in parts if p.name=="AIR SPRING")
                piston = foot.V[:,2].max()
                assert piston+bump < bag.V[:,2].max()
                assert piston-rebound > bag.V[:,2].min()
                rod = next(p for p in parts if p.name=="DAMPER ROD")
                body = next(p for p in parts if p.name=="DAMPER")
                assert rod.V[:,2].min()+rebound < body.V[:,2].max()


def test_tall_six_belt_clears_its_own_return_and_all_six_rims():
    from mathutils.bvhtree import BVHTree
    from fresing_render.core.vehicles.drivelines import inline, _draw

    def mesh(part):
        return BVHTree.FromPolygons(part.V.tolist(), part.T.tolist(), all_triangles=True)

    module = F.module("engine", "six_16")
    with kit.at_level("close"):
        front = _draw.Drive(M.values(module, {}, {}).at("close", True))
        inline.front(front, inline.KINDS["six_16"])
    belt = mesh(next(p for p in front.out if p.name == "BELT"))
    assert not belt.overlap(belt)
    pulleys = [p for p in front.out if p.name == "PULLEY"]
    assert len(pulleys) == 6
    for p in pulleys:
        assert not belt.overlap(mesh(p)), p.node
