"""1041d · Check the assembled meshes, then exercise the moving lines at random."""
SECS = 211

import importlib.util
from pathlib import Path

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core import vehicles as V, vehicle_rig
from fresing_render.core.vehicles.chassis import springs
from fresing_render.core.vehicles import lines, truck_frame as F, truck_rig as T


def matrix():
    path = Path(__file__).parents[1] / "tasks/1041/d/matrix.py"
    source = importlib.util.spec_from_file_location("truck_matrix", path)
    checks = importlib.util.module_from_spec(source)
    source.loader.exec_module(checks)
    return checks


def test_installed_parts_at_both_steering_stops():
    checks = matrix()
    for axle, spring in (("4x2", "air"), ("8x8", "steel"), ("6x2_steered", "air_two")):
        options = dict(axles=axle, body="flat", springs=spring)
        if axle == "6x2_steered":
            options["lift_axle"] = "up"
        sp = V.change(V.new("truck", design="truck_site", seed=3), **options)
        assert not checks.sweep(F.FRAME.layout(sp)), axle


def check_stops(start):
    designs = ["truck_"+cab.id for cab in F.modules("cab")]
    for seed in range(start, start+126):
        lay = F.FRAME.layout(V.random_spec(seed, {"design": designs}))
        net = lines.truck(lay)
        nodes = {p.node for p in net.ports.values()} - {"body"}
        nodes.update(f"axle{i+1}.beam" for i in range(len(lay.xs)))
        arms = [p for p in lay.pieces() if p.kind == "axle" and not p.v.lead and p.v.springs == "air"]
        nodes.update(p.prefix+"arm."+side for p in arms for side in "LR")
        spec, plan = T.running_gear(lay, nodes, {})
        steer = (-1 if seed % 2 else 1)*vehicle_rig.largest_steer(spec)
        travel = [[a["travel"][(seed//2 + i + j*(seed//4 % 2)) % 2] for j in (0, 1)]
                  for i, a in enumerate(spec["axles"])]
        matrices = T.pose(spec, plan, T.drive(lay, 1., steer=steer), travel, steer)
        assert nodes <= matrices.keys(), seed
        faults = net.posed(matrices).check()
        assert not faults, (seed, faults)
        for p in arms:
            # At the two edges and the middle of the forward bag, the
            # 60 mm radius rod must pass below the bottom of its seat.
            for side, sign in (("L", 1), ("R", -1)):
                joint = springs.hung(p.v)["arm.L"]
                rod = matrices[p.prefix+"arm."+side]
                local = np.linalg.inv(matrices[p.prefix+"beam"]) @ rod
                ends = np.array([joint["at"], joint["to"]]) * [1, sign, 1] + p.at
                a, b = ends @ local[:3, :3].T + local[:3, 3]
                for dx in (-.095, 0., .095):
                    u = (p.at[0]+springs.BAG+dx-a[0])/(b[0]-a[0])
                    if 0 <= u <= 1:
                        assert a[2]+u*(b[2]-a[2])+.030 < p.v.axle_z-.064, (seed, side, dx)


def test_trucks_at_full_lock():
    check_stops(0)
