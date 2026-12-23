"""Task 0735: the lifts the web 3D page is checked with (``test_web3d_lifting.py``, the task's measurements).

Each maker returns ``(scene, load, the slider's name)``: the load hung as the app hangs it, a lead motion "Lift" that
turns, luffs, telescopes and hoists the crane (the multi-crane lift: its own slider)."""

from __future__ import annotations

import math
import os
import sys

import numpy as np

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_rigging as T  # noqa: E402
import test_lifting_wrap_rigging as W  # noqa: E402

from fresing_render.core import lead_motions as lm  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fresing_render", "data")
SLIDER = "Lift"


def add_slider(sc, crane, name: str = SLIDER) -> str:
    """A lead motion of the crane's own joints, from where they stand: slew 50°, luff 8° up, 1 m out, 1.5 m hoist."""
    from fresing_render.blender import joints, lead_motions, lifting as BL
    pre = BL.prefix(crane)
    rows = []
    for j, by, a, b in (("Slew", math.radians(50.0), 0, 100), ("Luff", math.radians(8.0), 0, 60),
                        ("Telescope", 1.0, 40, 100), ("Hoist", 1.5, 20, 90)):
        it = joints.find(sc, pre + j)
        v = joints.get_value(it)
        lo, hi = joints.limits(it)
        to = v + by if hi is None or v + by <= hi else v - by
        rows.append(lm.Row(it.name, v, to, a, b))
    lead_motions.add(sc, name, rows)
    return name


def points(tmp=None):
    """A pump skid on four chain legs with shackles, on a crane mat: Rigging's own lift points."""
    _BL, RG, _RP = T._mods()
    sc = T._new()
    c = T._crane(sc)
    ld = T._skid(sc)
    T._above(sc, c, ld)
    RG.hang(sc, c, ld)
    return sc, ld, add_slider(sc, c)


def wraps(step):
    """The pipe in two round slings (choked) on the hook."""
    sc, c, ld, _pipe = W._pipe_on_at40(step, LS.round_part_set(2, "round_sling", wll=2.0, length=4.0))
    return sc, ld, add_slider(sc, c)


def wraps_spreader(step):
    """The box beam in two web slings under the built-in SB-10."""
    sc, c, ld, _beam = W._beam_on_at40(step, W._beam_set())
    return sc, ld, add_slider(sc, c)


def wraps_across(step):
    """The box beam in one web sling whose two ends hang on the two padeyes of an SB-10 (task 0655e)."""
    from fresing_render.blender.tour_sets import lifting_wrap_across as TA
    sc = T._new(step)
    c = T._crane(sc, at=(-5.0, 7.6, 0.0))
    ld, _put = TA.set_up_example(sc, c)
    return sc, ld, add_slider(sc, c)


def own(tmp=None):
    """A box under the invented yoke kept from Make lifting gear (its own model)."""
    _BL, RG, _RP = T._mods()
    sc = T._new(step=None)
    ld, c, _h = RG.own_gear_example(sc, DATA)
    return sc, ld, add_slider(sc, c)


def two_cranes(tmp=None):
    """A beam under one spreader held by two AT-100s."""
    import test_lifting_multi_sets as M
    from fresing_render.core import lifting_multi as MM
    _BL, _RG, ML, S = M._mods()
    g, (s1, s2), ends, _sp = M.spreader_set()
    sc, ld, it = M._scene(g, ends)
    S.give_start(it, "West", s1)
    S.give_start(it, "East", s2)
    lift = ML.core_lift(sc, it, with_motions=False)
    pr = ML.propose(sc, it, MM.tandem_poses(lift, lift_by=1.0, travel=(0.0, 1.0), set_down=0.5))
    assert not pr.problems, pr.problems
    return sc, ld, it.master


def make_step(folder) -> str:
    """The invented pipe and box beam (``tools/make_test_wrap.py``)."""
    import subprocess
    out = os.path.join(str(folder), "test_wrap.step")
    subprocess.run([sys.executable, os.path.join(W.ROOT, "tools", "make_test_wrap.py"), out], check=True,
                   capture_output=True)
    return out


MAKERS = {"points": points, "wraps": wraps, "wraps_spreader": wraps_spreader,
          "wraps_across": wraps_across, "own": own, "two_cranes": two_cranes}


def set_slider(sc, name, pct: float) -> None:
    from fresing_render.blender import lead_motions
    lead_motions.find(sc, name).position = pct
    bpy.context.view_layer.update()


def gear(sc) -> list:
    """Every drawn piece of lifting gear and every load box of the scene."""
    keys = ("fr_rigging", "fr_multi_spreader", "fr_load_box")
    return [o for o in sc.objects if o.type == "MESH" and len(o.data.polygons)
            and (any(k in o for k in keys) or o.get("fr_multi_gear") == "link")]     # (its legs: lines on the page)


def shown_points(ob) -> np.ndarray:
    """The world points of ``ob`` as Blender draws it now."""
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    v = np.empty(len(ev.data.vertices) * 3, np.float32)
    ev.data.vertices.foreach_get("co", v)
    M = np.array(ev.matrix_world)
    return v.reshape(-1, 3).astype(np.float64) @ M[:3, :3].T + M[:3, 3]


def own_points(ob, W) -> np.ndarray:
    """Every point of ``ob``'s own mesh (a sling round a part: both levels of detail) with the object at ``W``."""
    v = np.empty(len(ob.data.vertices) * 3, np.float32)
    ob.data.vertices.foreach_get("co", v)
    return v.reshape(-1, 3).astype(np.float64) @ W[:3, :3].T + W[:3, 3]
