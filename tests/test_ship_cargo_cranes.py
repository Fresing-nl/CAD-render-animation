"""Cut from test_ship_cargo.py (no file over 5 minutes): the cranes of the cargo ships turn and lift through their whole range, and touch nothing when drawn at work."""
import dataclasses

import bpy  # noqa: F401  (mathutils)
import numpy as np
import pytest

from fresing_render.core import boats as B
from fresing_render.core.boats import ship_frame as F
from test_ship_cargo import has_cranes, ship, some
from test_ship_cranes import touched

SPLIT_FROM = "test_ship_cargo"  # a lane run that picks that file picks this one too


@some(lambda d, c: has_cranes(d, c) and c.get("deck_inside", "empty") == "empty")
def test_her_cranes_turn(design, choices, quay):
    _L, m = ship(design, choices)
    m = dataclasses.replace(m, parts=[p for p in m.parts if not (p.name == "CRANE WIRE" and p.node.startswith("crane_slew"))])     # (what holds the boom is drawn for the lift that was chosen: next test)
    for root in [n for n, q in m.moves.items() if n.startswith("crane_slew")]:
        turn, boom = m.moves[root], [q for q in m.moves.values() if q.on == root][0]
        got = {}
        for lift in (45, 30, 60, 15, 70, 0, -15, -30, -45, -60, 75):         # one of these lifts lets it turn the whole way round
            if boom.lo <= lift <= boom.hi:
                got[lift] = touched(m, root, lift, np.linspace(turn.lo, turn.hi, 19))
                if not got[lift]:
                    break
        assert got and min(len(q) for q in got.values()) == 0, {k: list(q)[:3] for k, q in got.items()}


@pytest.mark.parametrize("design, length, turned", [("bulk_carrier", 200, 90), ("bulk_carrier", 171, -90), ("general_cargo", 145, 60), ("general_cargo", 118, 60)])
def test_a_crane_at_work_is_drawn_lifted_and_turned(design, length, turned):
    """Its ropes from its head to the boom's end, whatever was chosen."""
    first = B.new(B.design(design).kind, design=design, length=length)
    n = len([p for p in F.FRAME.layout(first).puts if p.module.id == "cargo_crane"])
    stand = {"stand": "port", "lift": 80} if design == "general_cargo" else {}
    L, m = ship(design, {"length": length, "cranes": [["cargo_crane", {**stand, "lifted": 48, "turned": turned, "hang": 9}]] * n})
    assert n >= 2 and not L.clashes and len([p for p in L.puts if p.module.id == "cargo_crane"]) == n
    for root in [q for q in m.moves if q.startswith("crane_slew")]:
        got = touched(m, root, 0, (0,))
        assert not got, got
        tip = np.concatenate([p.V for p in m.parts if p.name == "CRANE BOOM" and p.node == root.replace("slew", "boom")])
        rope = np.concatenate([p.V for p in m.parts if p.name == "CRANE WIRE" and p.node == root])
        assert np.linalg.norm(tip[:, None, ::1][tip[:, 2] > tip[:, 2].max() - 1.5] - rope[None], axis=2).min() < .8
