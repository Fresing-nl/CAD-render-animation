"""Review 0667 (gear): the numbers the gear window, the plan sheet's gear list and its check rows print for two
invented loads with an off-centre balance point, against hand calculations. Blender as a Python module.

Case A: a 2-leg chain set (card "2 legs": chain 10 mm grade 8, 3.15 t a leg; bow shackles 4.75 t; master link 4.41 t)
on a box 3.0 x 0.6 x 1.0 m, 2.5 t, CoG 1.1 m from end A (0.4 m off the middle), points on top at both ends.
Case B: a 4-leg chain set (card "4 legs": quad set 6.62 t) on a box 3.0 x 2.0 x 1.0 m, 5 t, CoG 0.4 / 0.2 m off the
middle, points at the four top corners.

Run: ~/venv/bin/python -m pytest -q -s tasks/0667/gear/proofs/test_hand_cases.py
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Vector  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
sys.path.insert(0, os.path.join(ROOT, "tests"))
import test_lifting_rigging as T  # noqa: E402

from fresing_render.core import lifting as core  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402
from fresing_render.core import units  # noqa: E402

registered = T.registered
G = 9.80665
LB = 2.2046226218


def _setup(card, size, mass_t, cog_off, corners, leg_len=None):
    from fresing_render.blender import gear_nodes as GN, gear_window as GW, lifting as BL, lifting_rig as RG
    from fresing_render.core import gear_points as GP
    sc = T._new()
    c = T._crane(sc, "AT-100", (1.0, 12.0, 0.0))
    ld = BL.new_box(sc, size, mass_t, location=(6.0, 0.0, 0.0), name="Box")
    bpy.context.view_layer.update()
    mk = BL.ensure_marker(sc, ld)
    mk.location = Vector((cog_off[0], cog_off[1], size[2] - 0.5))
    bpy.context.view_layer.update()
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    GW.set_load(ld)
    assert bpy.ops.fresing.gear_card(card=card) == {"FINISHED"}
    ld = GW.the_load()
    if leg_len:
        g = GN.graph(ld)
        for n in g.nodes:
            if n["kind"] == "chain":
                n["length"] = leg_len
        GN.set_graph(ld, g)
        ld = GW.the_load()
    ids = GP.numbered(GN.graph(ld))
    box = ld.box
    for nid, (x, y) in zip(ids, corners):
        RG.add_point(sc, ld, box, np.array(box.matrix_world @ Vector((x, y, size[2]))))
        p = ld.points[len(ld.points) - 1]
        p.node, p.hole, p.plate, p.axis = nid, 0.040, 0.020, (0.0, 1.0, 0.0)
    assert bpy.ops.fresing.gear_put_on() == {"FINISHED"}, GW.W["msg"]
    ld = GW.the_load()
    return sc, c, ld


def _report(sc, c, ld, label, choice):
    from fresing_render.blender import gear_window as GW, gear_nodes as GN, lifting_plan as PL, lifting_rig as RG
    from fresing_render.core import lifting_gear_list as GL
    put = GW._put(ld)
    print(f"\n===== {label} =====")
    print("put angles", put.get("angles"), "rating", put.get("rating"), "tilt", put.get("tilt"))
    print("put words", put.get("words"))
    print("canvas summary", GN.STATE.get("summary"))
    old = units.current()
    try:
        units.set_current(choice)
        gr = PL.gear_of(ld)
        print("gear rows", GL.rows(gr), "summary", gr.summary, "words", GL.words(gr))
    finally:
        units.set_current(old)
    return put, gr


def _hang_report(sc, c, ld, up=3.5):
    from fresing_render.blender import lifting_rig as RG
    T._above(sc, c, ld, up)
    h = RG.hang(sc, c, ld)
    r = RG.result(ld)
    print("hang ok", getattr(h, "ok", None), "tilts", getattr(h, "tilts", None))
    for lg in r["legs"]:
        print("  leg", lg["name"], "force t", round(lg["force"] / G / 1000, 4), "angle", round(lg["angle"], 3),
              "taut", lg.get("taut"))
    for ck in r["checks"]:
        print("  check", ck.get("check"), ck.get("title"), [(p.get("item"), round(p.get("use") or 0, 4), p.get("value"),
                                                           p.get("limit")) for p in ck.get("parts", [])])
    return r


def test_case_a_two_legs():
    sc, c, ld = _setup("2 legs", (3.0, 0.6, 1.0), 2.5, (-0.4, 0.0), [(-1.5, 0.0), (1.5, 0.0)])
    put, gr = _report(sc, c, ld, "A metric", units.METRIC_CHOICE)
    _p, gri = _report(sc, c, ld, "A imperial", units.IMPERIAL_CHOICE)
    # hand: uniform method, 2 legs: factor 1.4 up to 45°, 1.0 up to 60° (EN 13414-1); legs 3150 kg
    ang = put["angles"]
    beta = max(ang.values())
    f = 1.4 if beta <= 45 else 1.0
    rating = f * 3150.0
    print("hand: beta", beta, "factor", f, "rating kg", rating, "leg use", 2500 / rating,
          "shackle use", 2500 / f / 4750, "master link use", 2500 / 4410)
    # hand: the real leg forces with the hook over the CoG: from the put's angles alone
    a = math.radians(ang[sorted(ang)[0]]); b = math.radians(ang[sorted(ang)[1]])
    # F1 sin a = F2 sin b ; F1 cos a + F2 cos b = W
    W = 2500.0
    F1 = W * math.sin(b) / math.sin(a + b)
    F2 = W * math.sin(a) / math.sin(a + b)
    print("hand real leg forces kg", round(F1, 1), round(F2, 1), "uses", round(F1 / 3150, 4), round(F2 / 3150, 4))
    r = _hang_report(sc, c, ld, 4.5)
    vert = sum(lg["force"] * math.cos(math.radians(lg["angle"])) for lg in r["legs"]) / G
    print("hand: vertical sum of the leg forces kg", round(vert, 1), "(load 5000 + gear below the hook)")
    taut = sorted((lg for lg in r["legs"] if lg["taut"]), key=lambda x: -x["force"])
    print("hand C3 rigid (2 legs carry, largest angle):", 5000 / (2 * math.cos(math.radians(max(lg["angle"] for lg in r["legs"])))) / 3150)
    from fresing_render.blender import lifting_plan as PL
    info = PL.info(sc, c, ld, "x")
    print("sheet rigging:", info.rigging)
    for row in info.rows:
        print("  sheet row", getattr(row, "id", None), getattr(row, "title", None), getattr(row, "value", None),
              getattr(row, "limit", None), getattr(row, "use", None))
    print("sheet gear rows", [(it.label, it.use) for it in (info.gear.items if info.gear else [])])
    print("sheet gear rows", [it.__dict__ for it in (info.gear.items if info.gear else [])])


def test_case_b_four_legs():
    sc, c, ld = _setup("4 legs", (3.0, 2.0, 1.0), 5.0, (0.4, 0.2),
                       [(1.5, 1.0), (-1.5, 1.0), (-1.5, -1.0), (1.5, -1.0)], leg_len=3.5)
    put, gr = _report(sc, c, ld, "B metric", units.METRIC_CHOICE)
    _report(sc, c, ld, "B imperial", units.IMPERIAL_CHOICE)
    ang = put["angles"]
    beta = max(ang.values())
    f = 2.1 if beta <= 45 else 1.5
    rating = f * 3150.0
    print("hand: beta", beta, "factor", f, "rating kg", rating, "leg use", 5000 / rating,
          "shackle use", 5000 / f / 4750, "quad set use", 5000 / 6620)
    r = _hang_report(sc, c, ld, 4.5)
    vert = sum(lg["force"] * math.cos(math.radians(lg["angle"])) for lg in r["legs"]) / G
    print("hand: vertical sum of the leg forces kg", round(vert, 1), "(load 5000 + gear below the hook)")
    taut = sorted((lg for lg in r["legs"] if lg["taut"]), key=lambda x: -x["force"])
    print("hand C3 rigid (2 legs carry, largest angle):", 5000 / (2 * math.cos(math.radians(max(lg["angle"] for lg in r["legs"])))) / 3150)
    from fresing_render.blender import lifting_plan as PL
    info = PL.info(sc, c, ld, "x")
    print("sheet rigging:", info.rigging)
    for row in info.rows:
        print("  sheet row", getattr(row, "id", None), getattr(row, "title", None), getattr(row, "value", None),
              getattr(row, "limit", None), getattr(row, "use", None))
    print("sheet gear rows", [(it.label, it.use) for it in (info.gear.items if info.gear else [])])
