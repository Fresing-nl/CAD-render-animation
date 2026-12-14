"""Review 0667 (gear): a hole's Ø as the Lifting gear window reads it (0608) against a hand measure on the mesh – two
invented parts of `test_round_faces.step` (the lug: a Ø40.4 bore in an R40 end; the padeye: a Ø76 bore in an R120 end)
– and the window's words in Imperial (0536e). Blender as a Python module.

Run: ~/venv/bin/python -m pytest -q -s tasks/0667/gear/proofs/test_hole_sizes.py
"""

from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
STEP = os.path.join(ROOT, "tests", "data", "test_round_faces.step")


@pytest.fixture(scope="module")
def scene(tmp_path_factory):
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path_factory.mktemp("holes"))
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="normal") == {"FINISHED"}
    bpy.context.view_layer.update()
    yield sc
    fresing_render.unregister()


def _part(sc, name):
    from fresing_render.blender import build
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == name)


def _hand(ob):
    """Every hole face's Ø by hand: 2 x the mean distance of its triangles' corners from the face's axis (mm)."""
    me = ob.data
    me.calc_loop_triangles()
    from fresing_render.blender import hover
    n, starts, tris, co = hover._mesh(me)
    faces, axes = np.asarray(me["fr_axis_faces"], np.int64), np.asarray(me["fr_axes"], np.float64)
    out = []
    for k in range(0, len(faces), 3):
        start, count, idx = faces[k:k + 3]
        a = axes[idx * 7: idx * 7 + 7]
        o, d = a[0:3], a[3:6] / np.linalg.norm(a[3:6])
        P = co[tris[start:start + count].reshape(-1)].astype(np.float64)
        v = P - o
        r = np.linalg.norm(v - np.outer(v @ d, d), axis=1)
        out.append(round(2000.0 * float(r.mean()), 2))
    return out


@pytest.mark.parametrize("name, want", [("LUG", 40.4), ("PADEYE", 76.0)])
def test_the_window_reads_the_hole_as_measured_by_hand(scene, name, want):
    from fresing_render.blender import gear_window as GW
    ob = _part(scene, name)
    GW._HOLES.clear()
    hand = _hand(ob)
    holes = GW._holes_of(ob)
    app = sorted({round(float(r) * 2000.0, 2) for r in holes[:, 7]})
    print(f"\n{name}: hand Ø of every round face {sorted(set(hand))} mm; the window's holes {app} mm")
    assert app == [want]
    assert any(abs(h - want) < 0.05 for h in hand)


def test_the_window_words_stay_in_mm_in_imperial(scene, monkeypatch):
    """0536e named gear_window.py's texts, but the hole words keep 'mm' (the main view's hover follows the units)."""
    from fresing_render.blender import gear_window as GW, hover
    from fresing_render.core import units
    from mathutils import Vector
    ob = _part(scene, "PADEYE")
    old = units.current()
    try:
        units.set_current(units.IMPERIAL_CHOICE)
        W = ob.matrix_world
        h = hover.look(scene, bpy.context.evaluated_depsgraph_get(), W @ Vector((0.480, 0.015, 0.200)),
                       Vector((1.0, 0.0, 0.0)))
        print("\nmain view hover (Imperial):", h.text)
        GW._HOLES.clear()
        rays = [r for r in GW.hole_rays(ob) if abs(r[2] - 76.0) < 0.1]
        hit, why, _nid = GW.look(bpy.context, rays[0][0], rays[0][1], None)
        monkeypatch.setattr(GW, "the_load", lambda *a: object())
        monkeypatch.setattr(GW, "number_of", lambda *a: 1)
        GW.W["hover"] = (hit, "", "n5")
        words, _bad = GW._mouse_words()
        print("gear window's words beside the mouse (Imperial):", words)
        assert "in" in h.text and "mm" not in h.text
        assert words.startswith("Hole Ø76 mm")                     # the finding: the window keeps mm
    finally:
        units.set_current(old)
