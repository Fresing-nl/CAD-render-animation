"""0979: the rendered meshes, their hinges and Blender's rotations."""
import json
import math

import bpy  # noqa: F401
import numpy as np
import pytest
from mathutils import Euler, Matrix, Vector

from fresing_render.blender import vehicles as scene
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import bake, parts


@pytest.fixture(scope="module")
def crew():
    return V.change(V.new("truck", design="truck_town", seed=3), cab="crew", body="swap")


@pytest.fixture(scope="module")
def truck(crew):
    return bake.model(crew, "near", True)


def test_forklift_doors_clear_the_sides():
    sp = V.change(V.new("forklift", design="machine_forklift", seed=3), place="cab")
    m = bake.model(sp, "near", True)
    for node, side in (("door_fl", 1), ("door_fr", -1)):
        panel = next(p for p in m.parts if p.node == node and p.name == "CAB DOOR")
        inside = min(side * panel.V[:, 1])
        for step in range(1, 11):
            swung = parts._swung(panel, m.doors[node], step / 10)
            assert min(side * swung.V[:, 1]) >= inside - .005
            assert side * swung.V[:, 1].mean() > side * panel.V[:, 1].mean()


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
