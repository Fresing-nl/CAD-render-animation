"""0979: the rendered meshes, their hinges and Blender's rotations."""
import json
import math

import bpy  # noqa: F401
import numpy as np
import pytest
from mathutils import Euler, Matrix, Vector

from fresing_render.blender import vehicles as scene
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, kit, machine_frame, machine_kit, modular, parts


@pytest.fixture(scope="module")
def crew():
    return V.change(V.new("truck", design="truck_town", seed=3), cab="crew", body="swap")


@pytest.fixture(scope="module")
def truck(crew):
    return bake.model(crew, "near", True)


def _check_door(panel, hinge):
    side = np.sign(hinge.pivot[1])
    closed = side * panel.V[:, 1]
    for step in range(1, 11):
        swung = parts._swung(panel, hinge, step / 10)
        out = side * swung.V[:, 1]
        assert out.max() > closed.max()
        assert out.min() >= closed.min() - .005
        assert out.mean() > closed.mean()


def _cabs():
    for machine in machine_frame.modules("machine"):
        for place in machine.has.get("place", ()):
            if "door" in machine_frame.module("place", place).gives:
                for size in machine.sizes:
                    yield machine.id, place, size.id


def _cab(kind, place, size, doors):
    design = V.design("machine_" + kind)
    sp = V.new(design.kind, design=design.id, seed=3, place=place, size=size, doors=doors)
    assert sp["size"] == size
    lay = machine_frame.FRAME.layout(sp)
    piece = next(p for p in lay.pieces() if p.module.role == "place")
    assert piece.module.id == place
    return modular.spun(modular.model_of(piece, "near", doors == "closed", machine_frame.BUDGET), piece)


@pytest.mark.parametrize("kind,place,size", list(_cabs()))
def test_machine_doors_clear_the_sides(kind, place, size):
    m = _cab(kind, place, size, "closed")
    assert set(m.doors) == {p.node for p in m.parts if p.name == "CAB DOOR"}
    for node, hinge in m.doors.items():
        panel = next(p for p in m.parts if p.node == node and p.name == "CAB DOOR")
        _check_door(panel, hinge)
    opened = _cab(kind, place, size, "open")
    driver = next(p for p in opened.parts if p.node == "door_fl" and p.name == "CAB DOOR")
    shut = next(p for p in m.parts if p.node == "door_fl" and p.name == "CAB DOOR")
    assert driver.V[:, 1].max() > shut.V[:, 1].max()


def test_forklift_35_door_fittings():
    m = _cab("forklift", "cab", "3_5", "closed")
    assert set(m.doors) == {"door_fl", "door_fr"}
    for node, hinge in m.doors.items():
        leaf = [p for p in m.parts if p.node == node]
        handle = next(p for p in leaf if p.name == "DOOR HANDLE")
        assert handle.V[:, 0].min() > hinge.pivot[0] + .9
        hinges = [p for p in leaf if p.name == "DOOR HINGE"]
        assert hinges and all(abs(p.V[:, 0].mean() - hinge.pivot[0]) < .07 for p in hinges)
        assert any(p.name == "DOOR PANE SEAL" for p in leaf)
    # The perimeter rubber stays on the cab opening.
    assert [p.node for p in m.parts if p.name == "DOOR SEAL"] == ["body", "body"]


def test_site_telehandler_door():
    # The detailed 17 m drawing has its own leaning hinge outside the modular frame.
    m = machine_kit.machine("telehandler_site", "near", only="panes")
    panel = next(p for p in m.parts if p.name == "CAB DOOR")
    _check_door(panel, kit.Door(*m.doors[panel.node]))


def test_driver_faces_the_steering_wheel(truck):
    for m in (truck, bake.model(V.new("van", design="van_city"), "near", True)):
        centre, axis = m.steer
        assert axis[0] < 0 < axis[2]
        ring = max((p for p in m.parts if p.node == "steer"), key=lambda p: np.ptp(p.V[:, 1]))
        # The ring tube has a radius of 14 mm. Turning the wheel should leave its plane fixed.
        assert np.max(abs((ring.V - centre) @ axis)) <= .0141


def test_four_distinct_rear_hinges(truck, crew):
    assert crew["cab"] == "crew" and crew["body"] == "swap"
    for side in "lr":
        cab, box = "door_r" + side, "body_door_" + side
        assert truck.doors[cab].pivot[0] - truck.doors[box].pivot[0] > 6
        for name, node in (("CAB DOOR", cab), ("BOX DOOR", box)):
            p = next(p for p in truck.parts if p.name == name and p.node == node)
            assert abs(truck.doors[node].pivot[0] - p.V[:, 0].mean()) < 1
    assert {p.node for p in truck.parts if p.name == "DOOR SEAL"} == {"body_door_l"}
    saved = V.read(V.write(V.change(crew, body_doors="open")))
    assert saved["body_doors"] == "open"
    opened = bake.model(saved, "light", False)
    for p in opened.parts:
        if p.name == "BOX DOOR":
            assert abs(p.V[:, 1].mean()) > 1.275


def test_light_rims_face_the_viewer(crew):
    m = bake.model(crew, "light", True)
    for node, s in (("wheel_fl", 1), ("wheel_fr", -1), ("wheel_rl", 1), ("wheel_rr", -1)):
        p = next(p for p in m.parts if p.name == "RIM" and p.node == node)
        a, b, c = p.V[p.T].transpose(1, 0, 2)
        assert np.all(s * np.cross(b - a, c - a)[:, 1] > 0)


def test_mixer_turns_in_place():
    sp = V.change(V.new("truck", design="truck_site", seed=3), body="mixer")
    m = bake.model(sp, "near", True)
    for node in ("drum", "roller.L", "roller.R", "chute_tilt", "chute_end"):
        d = m.doors[node]
        p = max((p for p in m.parts if p.node == node), key=lambda p: len(p.T))
        origin = np.array(d.pivot)
        assert np.min(np.linalg.norm(p.V - origin, axis=1)) < 2
        for step in range(1, 11):
            f = step / 10
            R = np.array(Matrix.Rotation(math.radians(d.far * f), 3, Vector(d.how)))
            expected = (p.V - origin) @ R.T + origin
            np.testing.assert_allclose(parts._swung(p, d, f).V, expected, atol=3e-6)
            # Blender gets the axis through JSON, as a list.
            angles = scene.turned(json.loads(json.dumps(d.how)), d.far, f)
            np.testing.assert_allclose(Euler(angles).to_matrix(), R, atol=2e-6)


@pytest.mark.parametrize("level,n", [("near", 14), ("light", 8)])
@pytest.mark.parametrize("axis", ("x", "y", "-y", "z"))
def test_thinning_keeps_both_ends_of_a_turned_part(level, n, axis):
    from fresing_render.core.vehicles.trains import _look

    # The locomotive aerial has a rounded top and a flat base. Check a moved,
    # mirrored copy so the test cannot pass by protecting world Z alone.
    profile = [(0, .105), (.030, .100), (.058, .078), (.078, .040), (.088, 0), (.088, -.05), (0, -.05)]
    rotation = np.array(Euler((.3, .7, .5)).to_matrix())
    direction = rotation[:, "xyz".index(axis[-1])] * [1, -1, 1]
    with kit.at_level(level):
        p = kit.revolve("DOME", "blackpaint", profile, n, axis).moved(rotation, (1, 2, 3)).mirrored()
        rail, = _look.thinned([p], 20, level)
        for q in (rail, kit.thinned(p, .2), kit.thinned(rail, .6)):
            assert 0 < len(q.T) < len(p.T)
            before, after = p.V @ direction, q.V @ direction
            np.testing.assert_allclose([after.min(), after.max()], [before.min(), before.max()], atol=1e-7, rtol=0)
