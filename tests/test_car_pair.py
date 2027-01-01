"""1042g · Exercise new vehicles through the catalogue, assembly and hinge APIs."""

SECS = 146  # until a run has recorded it (task 1022)
import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import build_check, vehicles as V
from fresing_render.core.vehicles import assembly, car_running, cars, kit, parts, spec


@pytest.fixture(params=["car", "pickup"])
def vehicle(request):
    return V.new(request.param)


def test_catalogue_and_hinges(vehicle):
    sp = V.change(vehicle, gate=38, door_fl=82, driving_side="right", quality="full")
    assert spec.is_full(sp)
    assert V.read(V.write(sp)) == sp
    assert spec.trait(sp, "pose") == {"gate": 0.38, "door_fl": 0.82}
    assert spec.shape_key(sp) != spec.shape_key(V.change(sp, gate=0))
    assert not V.problems(sp)
    assert not cars.pose(V.random_spec(73, {"kind": sp["kind"]}))
    frame = V.design_of(sp).frame
    assert frame.drawn(sp).pieces()[0].v.hand == -1
    assert not frame.drawn(sp, split=True).pieces()[0].v.pose
    assert not any(p.kind == "rails" for p in frame.drawn(sp).pieces())


def test_full(vehicle):
    d = V.design_of(vehicle)
    m = d.make(vehicle, "full", True)
    assert set(m.doors) == set(cars.OPENINGS)
    assert all(any(p.panel and p.node == node for p in m.parts) for node in m.doors)
    assert len(m.axles) == 2 and m.axles[0].steered
    assert len(m.lamps) >= 12 and len(m.lamps) == len({p.name for p in m.lamps})
    assert kit.triangles(m.parts) <= 1500000
    assert {"ENGINE", "FUEL TANK", "RADIATOR", "BRAKE DISC", "MEDIA GLASS"} <= {p.name for p in m.parts}
    assert all(np.isfinite(p.V).all() and np.isfinite(p.N).all() for p in m.parts)
    size = d.size(vehicle)
    # Published width excludes handles, steps and mirrors. Measure the actual outer skin.
    xyz = np.concatenate(
        [p.V for p in m.parts if not p.name.startswith("MIRROR") and p.name not in {"RUNNING BOARD", "DOOR HANDLE"}]
    )
    assert np.allclose(np.ptp(xyz, axis=0), [size.length, size.width, size.height], rtol=0.02)
    assert abs(xyz[:, 2].min()) < 0.005
    for shock, rod in zip(
        [p for p in m.parts if p.name == "DAMPER"], [p for p in m.parts if p.name == "PISTON ROD"], strict=True
    ):
        low, high = shock.V[:, 2].min(), shock.V[:, 2].max()
        for travel in np.linspace(-0.044, 0.045, 25):
            assert low + travel < rod.V[:, 2].min() < high + travel < rod.V[:, 2].max()
    for share in (0.0, 0.5, 1.0):
        opened = parts.opened(m.parts, m.doors, dict.fromkeys(m.doors, share))
        assert not build_check.check(opened, "full", opened=set(m.doors) if share else ())
        for node, hinge in m.doors.items():
            i = next(i for i, p in enumerate(m.parts) if p.node == node and p.panel)
            radii = [np.linalg.norm(ps[i].V - hinge.pivot, axis=1) for ps in (m.parts, opened)]
            assert np.allclose(*radii)
            assert bool(np.max(np.abs(m.parts[i].V - opened[i].V)) > 0.10) == bool(share)
    gate = next(p for p in opened if p.name == "TAILGATE")
    if vehicle["kind"] == "pickup":
        assert np.ptp(gate.V[:, 2]) < 0.12 and gate.V[:, 0].min() < -4.82
    else:
        assert gate.V[:, 2].max() > 2.0


def test_distance_models(vehicle):
    frame = V.design_of(vehicle).frame
    lay = frame.drawn(vehicle)
    w = assembly.put_together(lay.pieces(), lay.axle_list(), lay.size(), *frame.limits)
    for level, limit in (("near", 60000), ("light", 12000)):
        count = sum(assembly.counted(w.shapes[r.shape].data).get(level, 0) for r in w.rows["body"])
        assert 0 < count <= limit
    assert 0 < len(w.far["V"]) // 3 + len(w.far["lamp_T"]) <= 300
    assert kit.triangles(frame.make(vehicle, "close").parts) <= 200000
    posed = frame.make(V.change(vehicle, gate=100), "near")
    gate = next(p for p in posed.parts if p.name == "TAILGATE")
    if vehicle["kind"] == "pickup":
        assert gate.V[:, 0].min() < -4.8
    else:
        assert gate.V[:, 2].max() > 2.0


def test_loads_and_lock(vehicle):
    d = V.design_of(vehicle).frame.dimensions
    empty, payload, turn = (2124, 950, 12.8) if d.pickup else (1575, 549, 11.1)
    for load in (0, payload):
        front, rear, tip = car_running.loads(d, load)
        assert min(front, rear) > 0 and front + rear == pytest.approx(empty + load)
        assert tip > 0.75
    inside, outside = car_running.lock(d.wheelbase, d.tracks[0], turn, d.section)
    assert 0 < outside < inside < 50
    assert 2 * d.wheelbase / math.sin(math.radians(outside)) + d.section == pytest.approx(turn)
    # Opposite locks and both bump stops, in 25 positions.
    for angle in np.linspace(-inside, inside, 25):
        a = math.radians(angle)
        for up in np.linspace(-0.044, 0.045, 25):
            for x in np.linspace(-d.radius, d.radius, 33):
                z = math.sqrt(max(0, d.radius**2 - x**2))
                half = abs(x * math.cos(a)) + abs(d.section / 2 * math.sin(a))
                assert math.hypot(half, z + up) < d.arch
