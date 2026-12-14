"""0667 cranes (0610): the share bar's "use" with no tandem limit entered. ui_lifting_multi / the guide say: the use of
its tandem limit, "of its chart when no limit was entered". lifting_multi_table._use takes ``m.row(k, "TANDEM") or
m.row(k, "C1")`` – the TANDEM row is always there, so the C1 fallback never runs and the bar shows "use –"."""
from __future__ import annotations

import math
import os
import sys

import pytest

bpy = pytest.importorskip("bpy")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.abspath(os.path.join(HERE, "..", "..", "..", "..", "tests")))
import test_lifting_rigging as T  # noqa: E402
import test_lifting_multi_app as A  # noqa: E402
from fresing_render.core import lifting_multi as MM  # noqa: E402

registered = T.registered


def test_bar_use_falls_back_to_the_chart():
    from fresing_render.blender import lifting_multi as ML, ui_lifting_multi as UI
    sc, c1, c2, ld, it = A._two_cranes_and_a_beam()
    for r in it.cranes:
        r.limit, r.limit_by = 0.0, ""                 # none entered
    lift = ML.core_lift(sc, it, with_motions=False)
    ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.5, travel=(0.0, 3.0), set_down=0.5))
    lift = ML.core_lift(sc, it)
    m = lift.moment(50.0)
    bars = UI.rows(sc, it, 50.0)
    for k, _t, _s, use, _deg, _st in bars:
        c1 = m.row(k, "C1").use
        print(f"\n{k}: bar use {use}, its chart use (C1) {c1:.3f}")
        assert not math.isnan(use), f"{k}: the bar shows 'use –' although its chart use is {c1 * 100:.0f} %"
