"""0667 cranes: a multi-crane lift's hook load per crane – contingency and rigging, hand numbers vs the app.

Two AT-100s (0610's tandem beam): 12 t box beam, lift points at +-4 m (CoG in the middle -> 50 / 50 by hand).
Contingency 1.10, a 2-leg chain sling + shackles. By hand each crane carries
   share = 12 t x 1.10 / 2 = 6.60 t of the load, plus HALF the rigging, plus its own hook block.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import test_lifting_rigging as T  # noqa: E402
import test_lifting_multi_app as A  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402

registered = T.registered


def test_hook_load_per_crane():
    from fresing_render.blender import lifting as BL, lifting_multi as ML, lifting_rig as RG
    sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
    ld.contingency = 1.10
    ld.sling = "builtin:CH8-2L-16"
    T._update()
    rig = RG.rigging_mass(ld)
    lift = ML.core_lift(sc, it, with_motions=False)
    pr = ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    assert not pr.problems
    lift = ML.core_lift(sc, it)
    m = lift.moment(50.0)
    print(f"\nload mass in the core: {lift.load.mass:.1f} kg (12000 x 1.10 = 13200 by hand); rigging {rig:.1f} kg")
    bad = []
    for c in lift.cranes:
        share = m.share[c.key]
        ro = c.readout(m.values[c.key], share)
        hand = 13200.0 / 2 + rig / 2 + c.plan.hook_block_kg
        app = ro.gross
        print(f"{c.key}: share {share:.1f} kg; readout load {ro.load:.1f} rigging {ro.rigging:.1f} hook block "
              f"{c.plan.hook_block_kg:.1f} -> gross {app:.1f} kg; by hand {hand:.1f} kg; "
              f"contingency in plan {c.plan.contingency}")
        if abs(app - hand) > 50:
            bad.append((c.key, app, hand))
    assert not bad, f"hook load per crane differs from the hand number: {bad}"
