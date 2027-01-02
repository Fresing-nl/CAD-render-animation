"""Full assembly checks for 1042b. Use the actual tyres and the actual moving sheet metal."""

SECS = 74      # until a run has recorded it (task 1022)
from itertools import combinations
import math

import numpy as np
import pytest

pytest.importorskip("bpy")

from fresing_render.core.build_check import check
from fresing_render.core.vehicles import parts, van_frame
from test_vans_full import spec
from tools.van_pairs import contacts, surfaces


def limits(group):
    v = np.vstack([p.V for p in group])
    return v.min(0), v.max(0)


def panels(m):
    keys = ("swing_l", "swing_r", "cargo_front", "cargo_rear", "engine_lid", "hatch", "filler",
            "hood", "tip", "board_l", "board_r", "gate")
    groups = {k: [p for p in m.parts if p.node == k] for k in keys if k in m.doors}
    for share in np.linspace(0, 1, 25):
        moved = {k: parts.opened(group, m.doors, dict.fromkeys(groups, share)) for k, group in groups.items()}
        boxes = {k: limits(group) for k, group in moved.items()}
        for a, b in combinations(groups, 2):
            # A hinge and its carrier intentionally share an axis and bearing faces.
            if m.doors[a].on == b or m.doors[b].on == a:
                continue
            x, y = boxes[a]
            u, v = boxes[b]
            if (np.maximum(x, u) >= np.minimum(y, v)).any():
                continue
            assert not list(contacts(surfaces(moved[a]), list(surfaces(moved[b])))), (a, b, share)


def tyre_clearance(m, classic):
    fixed = {"WHEEL ARCH LINER", "STEP TREAD", "FLOOR", "WHEEL BOX", "FRONT DOOR", "REAR MUDGUARD",
             "MUD FLAP", "BODY", "STEP GRIP", "ARCH TRIM", "FRONT BUMPER", "BUMPER"}
    wall = list(surfaces(p for p in m.parts if p.name in fixed))
    tyres = [p for p in m.parts if p.name == "TYRE"]
    assert len(tyres) == 4
    for tyre in tyres:
        centre = np.mean(limits([tyre]), axis=0)
        # Sweep both tyres to the larger (inside) lock. Estimated bump and rebound, no road camber.
        lock = math.radians(30.2 if classic else 41.27) if abs(centre[0]) < .01 else 0
        for t in np.linspace(-1, 1, 25):
            c, s = math.cos(lock * t), math.sin(lock * t)
            turn = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])
            for dz in (-.045, 0., .045):
                q = tyre.moved(turn, centre - turn @ centre + [0, 0, dz])
                assert not list(contacts(surfaces([q]), wall)), (tyre.node, t, dz)


@pytest.mark.parametrize("classic", [True, False])
def test_review_assembly(classic):
    m = van_frame.make(spec(classic), "full", True)
    assert not check(m, "Full")
    assert {"BLOCK" if not classic else "CRANKCASE", "HINGE PIN"} <= {p.name for p in m.parts}
    assert {"swing_l", "swing_r"} <= m.doors.keys()
    if classic:
        assert {"cargo_rear", "cargo_front", "hatch", "filler", "engine_lid"} <= m.doors.keys()
        a, b = limits([p for p in m.parts if p.name == "SIDE DOOR"])
        assert b[0] - a[0] - .044 == pytest.approx(1.210, rel=.02)
    else:
        assert {"hood", "tip", "gate", "board_l", "board_r", "stay"} <= m.doors.keys()
        assert {p.node for p in m.parts if p.name == "BELT SEAL"} == {"swing_l", "swing_r"}
    tyre_clearance(m, classic)
    panels(m)
