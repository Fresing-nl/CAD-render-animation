"""1019c. Check the interfaces on a truck, including its actual moving shapes."""

SECS = 124      # until a run has recorded it (task 1022)
import json
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("bpy")
from mathutils.bvhtree import BVHTree  # noqa: E402

from fresing_render.core import vehicle_rig as R, vehicles as V  # noqa: E402
from fresing_render.core.vehicles import cab_kit, cab_room, kit, modular as M, truck_frame as F, truck_rig  # noqa: E402

CABS = ["truck_" + c.id for c in F.modules("cab")]
# Axle numbers from the front. Each route starts on the frame and passes
# through the preceding station. The 8x6 has no shaft to station one.
ROUTES = {"4x4": ((1,), (2,)), "6x6": ((1,), (2, 3)), "8x6": ((2,), (3, 4)),
          "8x8": ((2, 1), (3, 4)), "10x8": ((2, 1), (3, 4)), "6x4": ((), (2, 3)), "8x4": ((), (3, 4))}


def placed(p, level="full"):
    return M.placed(M.model_of(p, level, True, F.BUDGET), p)


def test_rooms_and_the_sixty_trucks():
    for name, cab in cab_kit.cabs().items():
        for size in cab.sizes:
            assert cab_room.room(name, size.id)
    for seed in range(60):
        sp = V.random_spec(seed, {"design": CABS})
        text = V.write(sp)
        lay = F.FRAME.layout(sp)
        for level in (*M.LEVELS, "full"):
            pieces = M.pieces_at(lay, level)
            kinds = {p.kind for p in pieces}
            under = level != "full" and sp.get("engine_seen") != "whole"
            assert ("engine_below" if under else "engine") in kinds, seed
            if lay.drive.engine.fan_r:
                assert ("cooling_below" if under else "cooling") in kinds, seed
        assert V.write(sp) == text


@pytest.mark.parametrize("engine", ["auto", "electric_axle"])
@pytest.mark.parametrize("final", ["auto", "electric"])
def test_one_electric_drive(engine, final):
    sp = V.new("truck", design="truck_electric")
    sp.update(axles="4x2", wheelbase=3.60, load=0, engine=engine, final_drive=final)
    assert not V.problems(sp)
    lay = F.FRAME.layout(sp)
    on_axle = engine == "electric_axle" or final == "electric"
    assert round(lay.empty, 2) == (10.16 if on_axle else 9.81)
    assert round(lay.on_front, 3) == 6.519
    pieces = lay.full_pieces()
    assert any(p.kind == "shafts" for p in pieces) != on_axle
    assert any(p.kind == "cooling" for p in pieces)
    motors = [q.node for p in pieces if p.kind in ("gearbox", "axle") for q in placed(p).parts if q.name in ("AXLE MOTOR", "E-MOTOR")]
    assert motors == (["axle2.beam"] * 2 if on_axle else ["body"] * 2)
    assert (V.read(V.write(sp))["engine"] == "electric_axle") == on_axle


def test_traffic_motor_ends_at_the_shaft_flange():
    lay = F.FRAME.layout(V.new("truck", design="truck_electric"))
    drive = {p.kind: placed(p, "light") for p in lay.pieces() if p.kind in ("gearbox", "shafts")}
    motor = next(p for p in drive["gearbox"].parts if p.name == "E-MOTOR")
    shaft = drive["shafts"].doors["shaft_1"]
    assert motor.V[:, 0].min() == pytest.approx(shaft.pivot[0], abs=.002)


def rig(sp, lay, nodes):
    beams = [p.prefix + "beam" for p in lay.pieces() if p.kind == "axle"]
    info = truck_rig.suspension(sp, {n: n for n in [*beams, *nodes]})
    spec = {"axles": []}
    for i, (x, steer, *_) in enumerate(lay.xs):
        sides = {s: {"wheel": {"at": [x, y, lay.wheel_z(i)], "r": lay.tyre[0], "w": .30, "parts": [s + str(i)]}} for s, y in (("L", 1.025), ("R", -1.025))}
        axle = {"sides": sides, "steered": steer}
        truck_rig.onto(axle, info[i])
        spec["axles"].append(axle)
    plan = R.plan(spec)
    links = {part: j.key for j in plan for part in j.parts}

    def pose(lift, steer=.25):
        values = {"steer": steer}
        for i, axle in enumerate(spec["axles"]):
            for side in "LR":
                values[R.key(i, side, "travel")] = lift(i, side, *axle["travel"])
        moved = R.place(plan, values)
        return {part: moved[key] for part, key in links.items()}

    return beams, pose


@pytest.mark.parametrize("axles", ROUTES)
@pytest.mark.parametrize("load", [0., 8.])
def test_shaft_ends(axles, load):
    front, rear = ROUTES[axles]
    sp = V.new("truck", design="truck_site", body="flat", axles=axles, load=load)
    assert sp["axles"] == axles and sp["load"] == load
    lay = F.FRAME.layout(sp)
    parts = lay.full_pieces()
    shafts = placed(next(p for p in parts if p.kind == "shafts"))
    faces = [p for p in shafts.parts if p.name == "PROPSHAFT FLANGE"]
    beams, pose = rig(sp, lay, {p.node for p in faces})
    ends = {}
    for route, sign, y in ((front, -1, -.20), (rear, 1, 0.)):
        through = None
        for j, station in enumerate(route):
            i = station - 1
            for side in ([1, -1] if j + 1 < len(route) else [1]):
                pin = np.array([lay.xs[i][0] + side * sign * .315, y, lay.wheel_z(i) + .015])
                face = min(faces, key=lambda p: np.linalg.norm(p.V - pin, axis=1).min())
                vertex = face.V[np.linalg.norm(face.V - pin, axis=1).argmin()]
                assert np.linalg.norm(vertex - pin) <= .002
                assert face.node not in ends
                if side == 1:
                    assert face.node.endswith(".end")
                    if through:
                        assert face.node == through + ".end"
                else:
                    through = face.node
                ends[face.node] = (beams[i], pin, vertex)
    assert len([n for n in ends if n.endswith(".end")]) == len(front + rear)
    for f in (0, .25, .5, .75, 1):
        for crossed in (False, True):
            moved = pose(lambda i, s, lo, hi: f * (lo if crossed and (i % 2 == 0) == (s == "L") else hi))
            for node, (beam, pin, vertex) in ends.items():
                assert np.linalg.norm(moved[node] @ np.r_[vertex, 1.] - moved[beam] @ np.r_[pin, 1.]) <= .002, node


def tree(parts, names, matrix=np.eye(4)):
    points, faces = [], []
    for p in parts:
        if p.name in names:
            faces.extend((p.T + len(points)).tolist())
            points.extend((p.V @ matrix[:3, :3].T + matrix[:3, 3]).tolist())
    assert faces
    return BVHTree.FromPolygons(points, faces, all_triangles=True)


@pytest.mark.parametrize("load", [0., 8.])
def test_sump_to_bump_stop(load):
    sp = V.new("truck", design="truck_site", axles="6x6", body="tipper", wheelbase=3.6, load=load)
    sp.update(engine="six_11", gearbox="auto_12_retarder")
    lay = F.FRAME.layout(sp)
    pieces = lay.full_pieces()
    pan = tree(placed(next(p for p in pieces if p.kind == "engine")).parts, {"OIL PAN", "PAN RIB", "PAN RAIL", "PAN BOLT"})
    front = placed(next(p for p in pieces if p.kind == "axle")).parts
    beams, pose = rig(sp, lay, [])
    down, up = lay.axle_facts()[0]["travel"]
    assert up > 0
    for z in np.linspace(-down, up, 41):
        for left, right in ((z, z), (up, z), (z, up)):
            def lift(i, side, lo, hi):
                return 0 if i else left if side == "L" else right

            matrix = pose(lift)[beams[0]]
            assert not pan.overlap(tree(front, {"DIFFERENTIAL", "AXLE HOUSING"}, matrix)), (left, right)


def test_suction_excavator_keeps_its_body_length():
    # Version 3, seed 174. The low equipment at the rear needs the short
    # wheelbase on new trucks. A saved drawing keeps its old axle centres.
    sp = V.random_spec(174, {"version": 5, "design": CABS})
    assert (sp["body"], sp["axles"], sp["body_length"]) == ("suction_dig", "8x4", 6.5)
    lay = F.FRAME.layout(sp)
    assert lay.wb == 4.25 and lay.ov == 1.58 and lay.body.hangs == .86
    old = V.random_spec(174, {"version": 3, "design": CABS})
    assert old["body_length"] == 6.5 and "engine" not in json.loads(V.write(old))
    saved = V.read(V.write(old))
    before = F.FRAME.layout(saved)
    assert before.wb == 5.1 and before.ov == .73 and not V.problems(saved)
    assert F.FRAME.layout(V.change(saved, engine="auto")).wb == lay.wb


@pytest.mark.parametrize("cab", CABS)
def test_saved_truck_at_normal(cab):
    # NumPy and its BLAS library dispatch independently. Different matrix
    # kernels change rounding enough to choose different triangles to keep.
    import cab_prints
    env = {**os.environ, **cab_prints.PLAIN, "OPENBLAS_NUM_THREADS": "1", "OPENBLAS_CORETYPE": "Nehalem",
           "PYTHONPATH": str(Path(__file__).resolve().parents[1])}
    result = subprocess.run([sys.executable, __file__, cab], env=env, capture_output=True, text=True, timeout=900)
    assert result.returncode == 0, (result.stderr or result.stdout)[-2000:]


def saved(cab):
    import cab_prints
    text, expected = json.loads((Path(__file__).parent / "data/truck_normal_1019c.json").read_text())[cab]
    sp = V.read(text)
    assert "engine" not in json.loads(V.write(sp))
    assert V.change(sp, engine="auto")["engine"] == "auto"
    assert V.change(sp, quality="full")["engine"] is None
    assert V.change(sp, dirt=.5)["engine"] is None
    parts = [q for p in F.FRAME.layout(sp).pieces() for q in M.placed(M.model_of(p, "near", False, F.BUDGET), p).parts]
    # Compare each named part with main. Keep exact piece and triangle
    # counts and use the same coordinate precision as the cab prints.
    actual = cab_prints.prints(kit.Model(parts))
    differences = cab_prints.differs(expected, actual)
    assert not differences, (cab, differences[:6])


def test_thinned_panel_keeps_its_placed_axis():
    from fresing_render.core.vehicles import van_kit
    from fresing_render.core.vehicles.cab_parts import _draw
    from fresing_render.core.vehicles.chassis import wheel
    from fresing_render.core.vehicles.trains import _look

    p = kit.revolve("CAP", "steel", [(0, 0), (.3, 0), (.2, .5), (0, .5)], axis="x")
    p.panel = True
    placed = p.moved([[0, -1, 0], [1, 0, 0], [0, 0, 1]], (1, 2, 3))
    assert placed.spin_axis == (0, 1, 0) and placed.panel
    (cab, _), = cab_kit.fewer([placed], 100, {id(placed): 0})
    for thin in (kit.thinned(placed, .5), cab, _draw.squeezed([placed], 100, .01)[0],
                 _look.thinned([placed], 90, "near")[0], van_kit.Stairs(placed, .01).to(want=80)):
        assert 0 < len(thin.T) < len(placed.T)
        assert thin.spin_axis == placed.spin_axis and thin.panel
        assert set(thin.end_rings(thin.V)) == {-1, 1}
    assert kit.join([placed]).spin_axis == placed.spin_axis
    # Concentric sleeves share an axis. Two shelves side by side or at
    # different heights cannot use one pair of end rings for thinning.
    sleeve = kit.revolve("SLEEVE", "steel", [(0, 0), (.1, 0), (.1, .5), (0, .5)], axis="x")
    assert kit.join([p, sleeve]).spin_axis == p.spin_axis
    for offset in ((1, 0, 0), (0, 1, 0)):
        shelves = kit.join([placed, placed.moved(t=offset)])
        assert shelves.panel and not shelves.spin_axis
    assert not kit.join([p, placed]).spin_axis
    ring = wheel.turns(placed, 4)
    assert ring.panel and ring.spin_axis == placed.spin_axis


def test_sloping_hinge_spinning_shaft_and_sliding_door():
    from fresing_render.core import build_check
    from fresing_render.core.vehicles.parts import opened

    pivot = (1, 2, 3)
    doors = {"hinge": kit.Door(pivot, (0, .6, .8), 180),
             "shaft": kit.Door(pivot, "spin", (2, 0, 0, 1)),
             "door": kit.Door(pivot, "slide", (-2, 0, .4))}
    mark = kit.rbox("MARK", "steel", (.1, .1, .1), at=(2, 2, 3))
    model = kit.Model([mark.moved(node=node) for node in doors], doors=doors)
    fractions = {"hinge": .5, "shaft": .125, "door": .25}
    moved = opened(model.parts, model.doors, fractions)
    joints = build_check.joints(model)
    checked = build_check.posed(model.parts, joints, {k: joints[k].hi * f for k, f in fractions.items()})
    for p, q in zip(moved, checked, strict=True):
        np.testing.assert_allclose(q.V, p.V, atol=1e-8)
    # Two quarter turns about different axes, and a quarter of the door travel.
    for p, centre in zip(moved, [(1, 2.8, 2.4), (1, 3, 3), (1.5, 2, 3.1)], strict=True):
        np.testing.assert_allclose((p.V.min(0) + p.V.max(0)) / 2, centre, atol=1e-8)


if __name__ == "__main__":
    saved(sys.argv[1])
