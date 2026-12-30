"""A ship's cranes can leave the place where they lie at sea (task 0890b; owner, 28 Dec 2026: one lay under the bridge's wing, between its stays, and could never have been lifted): the boom
goes up, then turns through its whole range, and touches nothing on board."""
import numpy as np
import pytest

pytest.importorskip("bpy")
from mathutils.bvhtree import BVHTree  # noqa: E402

from fresing_render.core import boats as B  # noqa: E402
from fresing_render.core.boats import pose, ship_frame as F  # noqa: E402
from fresing_render.core.vehicles import kit  # noqa: E402

SHIPS = (("heavy_transport", {}), ("heavy_transport", {"length": 190}), ("heavy_transport", {"length": 288}), ("heavy_transport_open", {}), ("crane_platform", {}), ("crane_platform", {"length": 137}), ("crane_platform", {"length": 220}),
         ("drill_platform", {}), ("drill_platform", {"length": 92}), ("drill_platform", {"length": 135}), ("living_platform", {}), ("living_platform", {"length": 92}), ("living_platform", {"length": 125}),
         ("hopper_dredger", {}), ("hopper_dredger", {"length": 92.1}), ("hopper_dredger", {"length": 128}), ("hopper_dredger", {"length": 225, "load": "none"}))


def chain_of(moves, root):
    """Everything that rides on it, however far on."""
    out = [root]
    for n in out:
        out += [k for k, q in moves.items() if q.on == n]
    return out


def touched(m, root, lift, turns) -> dict:
    """{(what moves, what it meets): at which turns}"""
    chain = chain_of(m.moves, root)
    still = [p for p in m.parts if p.node not in chain]
    o = np.cumsum([0] + [len(p.V) for p in still])
    names = np.repeat([p.name for p in still], [len(p.T) for p in still])
    tree = BVHTree.FromPolygons(np.concatenate([p.V for p in still]).tolist(), np.concatenate([p.T + k for p, k in zip(still, o)]).tolist())
    got = {}
    for a in turns:
        P = pose.places(m.moves, {root: a, chain[1]: lift})
        for p in m.parts:
            if p.node not in chain:
                continue
            v = p.V @ P[p.node][0].T + P[p.node][1]
            for _i, j in BVHTree.FromPolygons(v.tolist(), p.T.tolist()).overlap(tree):
                if not str(names[j]).startswith(("CRANE RING", "CRANE FLANGE", "CRANE PEDESTAL", "CRANE POST")):          # (its own ring it turns on)
                    got.setdefault((p.name, str(names[j])), set()).add(round(float(a)))
    return got


@pytest.mark.parametrize("design, choices", SHIPS)
def test_the_crane_goes_up_and_turns_out_without_touching_the_ship(design, choices):
    lay = F.FRAME.layout(B.new(B.design(design).kind, design=design, **choices))
    with kit.at_level("near"):
        m = F.joined(lay, "near")
    roots = [n for n, q in m.moves.items() if n.startswith("crane_slew")]
    if design in ("heavy_transport", "hopper_dredger"):
        assert roots, "this ship has a crane"
    for root in roots:
        q = m.moves[root]
        assert q.hi - q.lo >= 90
        for lift in (4, 12):
            assert not touched(m, root, lift, (0,)), f"lifting it by {lift} degrees"
        for lift in (20, 50):
            assert not touched(m, root, lift, np.linspace(q.lo, q.hi, 13)), f"turning it at {lift} degrees"
