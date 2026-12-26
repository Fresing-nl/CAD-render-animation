"""0667 anim – 0480j: the "measured thread diameter" of a fastener whose name has no size.

``xviews._measure`` takes the diameter from ``fr_axes`` rows on the fastener's axis line – but the importer keeps ONE
row per line with the line's LARGEST radius (CLAUDE.md, task 0608: a face's own radius is ``fr_axis_radii``). So for a
cap screw the "thread diameter" is its head's, and a screw named without a size ("SOCKET HEAD CAP SCREW") gets the
pitch of a bigger size. Also prints the turn's direction against the way it travels (right-hand: unscrewing = a
positive turn about the travel direction) at 25 % of the screw's own window.
Run: ~/venv/bin/python -m pytest -q -s tasks/0667/anim/proofs/test_unscrew_diameter.py
"""
import math
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import ops_import, xviews  # noqa: E402
from fresing_render.core import axis_radii, unscrew as U  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", ".."))
SEQ = os.path.join(ROOT, "tests", "data", "test_sequence.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def test_measured_diameter_is_the_largest_on_the_line():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    xviews._on_load()
    s = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=SEQ, quality="draft") == {"FINISHED"}
    seen = set()
    for o in s.objects:
        n = o.get("fr_name") or ""
        if o.type != "MESH" or n in seen or U.fasteners.parse(n) is None:
            continue
        seen.add(n)
        a = xviews.axis_of(o)
        if a is None:
            continue
        extent, dia = xviews._measure(o, a)
        own = axis_radii.of_mesh(o.data)
        print(f"\n{n}: extent {extent * 1000:.1f} mm, 'thread' diameter read {dia * 1000 if dia else None} mm, "
              f"own radii of its round faces (mm) {sorted({round(r * 2000, 1) for r in own}) if own else None}")
        bare = "SOCKET HEAD CAP SCREW" if "4762" in n else ("LOCK NUT" if "nut" in n.lower() else "SCREW")
        th = U.thread_of(bare, extent, dia)
        print(f"   named '{bare}' (no size): pitch {th.pitch * 1000 if th else None} mm, turns "
              f"{th.turns if th else None}; with its sized name: pitch {U.pitch_mm(n)} mm")
    # direction of the turn on the sized screw, at 25 % of its own way
    unit = next(o for o in s.objects if o.get("fr_name") == "SPINDLE.UNIT")
    v = s.fresing.exploded_views.add()
    v.name, v.target, v.kind = "Take apart", unit["fr_uid"], "REALISTIC"
    xviews._S["quiet"] = True
    s.fresing.exploded_views_index = 0
    xviews._S["quiet"] = False
    xviews.show(s, 0.0)
    bpy.context.view_layer.update()
    scr = next(o for o in s.objects if o.get("fr_name") == "ISO 4762 M8x30")
    uid = scr["fr_uid"]
    w0 = np.array(scr.matrix_world)
    lo, hi = xviews._S["windows"].get(uid) or (0.0, 1.0)
    sh = lo + 0.25 * (hi - lo) / 8.0          # 1/32 of its way: a small turn (turns 8 → 0.25 turn = 90°)
    xviews.show(s, sh)
    bpy.context.view_layer.update()
    w1 = np.array(scr.matrix_world)
    R = w1[:3, :3] @ w0[:3, :3].T
    ang = math.acos(max(-1.0, min(1.0, (np.trace(R) - 1) / 2)))
    ax = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    ax = ax / (np.linalg.norm(ax) or 1)
    move = w1[:3, 3] - w0[:3, 3]
    print(f"screw at share {sh:.4f}: turned {math.degrees(ang):.1f}° about {np.round(ax, 3)}, moved "
          f"{np.round(move * 1000, 2)} mm; turn axis · travel = {float(ax @ move / (np.linalg.norm(move) or 1)):+.3f} "
          f"(+1 = right-hand unscrew)")
