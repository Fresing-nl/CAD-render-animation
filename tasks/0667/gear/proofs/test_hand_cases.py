"""Review 0667 (gear): the numbers the Lifting gear window, the plan sheet's gear list (0547) and its check rows print
for two invented loads with an off-centre balance point, against hand calculations, in Metric and Imperial. Blender as
a Python module, the AT-100 test crane.

Case A: card "2 legs" (chain 10 mm grade 8 = 3.15 t a leg, 2.5 m; bow shackles 4.75 t; master link 4.41 t) on a box
3.0 x 0.6 x 1.0 m, 2.5 t, CoG 0.4 m off the middle towards point A; points on top at both ends.
Case B: card "4 legs" (quad set 6.62 t; legs made 3.5 m) on a box 3.0 x 2.0 x 1.0 m, 5 t, CoG (+0.4, +0.2) m off the
middle; points at the four top corners.

Hand rules: EN 13414-1 / EN 818-4 uniform load method (2 legs: 1.4 x up to 45°, 1.0 up to 60°; 3–4 legs: 2.1 / 1.5);
real forces from statics with the hook over the CoG; study 0180 C3 'rigid' = two legs carry the load at the largest
leg angle.

Run: ~/venv/bin/python -m pytest -q -s tasks/0667/gear/proofs/test_hand_cases.py
"""

from __future__ import annotations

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

from fresing_render.core import units  # noqa: E402

registered = T.registered
G = 9.80665
LB = 2.2046226218


def _setup(card, size, mass_t, cog_off, corners, leg_len=None, put=True):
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
    if put:
        assert bpy.ops.fresing.gear_put_on() == {"FINISHED"}, GW.W["msg"]
    return sc, c, GW.the_load()


def _gear(ld, choice):
    from fresing_render.blender import gear_nodes as GN, lifting_plan as PL
    from fresing_render.core import lifting_gear_list as GL
    old = units.current()
    try:
        units.set_current(choice)
        gr = PL.gear_of(ld)
        GN.solve(GN.graph(ld), ld)
        return {r[0].replace(" (weakest)", ""): r for r in GL.rows(gr)}, gr.summary, GN.STATE["summary"]
    finally:
        units.set_current(old)


def _hang(sc, c, ld, up):
    from fresing_render.blender import lifting_plan as PL, lifting_rig as RG
    T._above(sc, c, ld, up)
    RG.hang(sc, c, ld)
    r = RG.result(ld)
    info = PL.info(sc, c, ld, "x")
    rows = {getattr(x, "id", None): x for x in info.rows}
    return r, info, rows


def test_case_a_two_legs_off_centre():
    from fresing_render.blender import gear_window as GW
    sc, c, ld = _setup("2 legs", (3.0, 0.6, 1.0), 2.5, (-0.4, 0.0), [(-1.5, 0.0), (1.5, 0.0)])
    ang = GW._put(ld)["angles"]
    beta = max(ang.values())
    f = 1.4 if beta <= 45.0 else 1.0
    rating = f * 3150.0                                     # kg
    hand = {"Chain leg 10 mm": 2500 / rating, "Bow shackle": 2500 / f / 4750, "Master link": 2500 / 4410}
    rows, summ, canvas = _gear(ld, units.METRIC_CHOICE)
    print(f"\nA: put angles {ang}, β max {beta:.2f}° → factor {f}, rating {rating:.0f} kg")
    for k, u in hand.items():
        print(f"  {k}: app {rows[k][2]} (WLL {rows[k][1]}), hand {u * 100:.1f} %")
        assert rows[k][2] == f"{u * 100:.0f} %"
    print("  summary", summ, "| canvas", canvas)
    rowsi, summi, canvasi = _gear(ld, units.IMPERIAL_CHOICE)
    print("  Imperial rows", list(rowsi.values()), "| summary", summi, "| canvas", canvasi)
    assert summi.startswith(f"Rating {round(rating * LB):d} lb · load {round(2500 * LB):d} lb")
    assert rowsi["Master link"][1].replace("\xa0", "") == f"{round(4410 * LB):d} lb"
    assert "t" in canvasi.split("·")[0]                       # finding: the canvas header stays in t in Imperial
    # real leg forces with the hook over the CoG (statics in the legs' plane) – at the plan's hang
    r, info, srows = _hang(sc, c, ld, 3.5)
    legs = sorted(r["legs"], key=lambda x: x["name"])
    a, b = (math.radians(x["angle"]) for x in legs)
    FA = 2500 * math.sin(b) / math.sin(a + b)
    FB = 2500 * math.sin(a) / math.sin(a + b)
    print(f"  hang: A {legs[0]['force'] / G:.1f} kg @ {legs[0]['angle']:.2f}°, B {legs[1]['force'] / G:.1f} kg @ "
          f"{legs[1]['angle']:.2f}°; hand A {FA:.1f} kg, B {FB:.1f} kg; sheet C2 {srows['C2'].value}, gear list leg "
          f"{rows['Chain leg 10 mm'][2]}")
    assert legs[0]["force"] / G == pytest.approx(FA, rel=0.01) and legs[1]["force"] / G == pytest.approx(FB, rel=0.01)
    assert srows["C2"].use == pytest.approx(max(FA, FB) / 3150, abs=0.01)


def test_case_b_four_legs_off_centre_contradicts_c3():
    """The finding: the gear window and the sheet's gear list rate 4 legs at 2.1 x one leg (uniform method) and give
    the legs 76 % – the window's summary is green; the same sheet's C3 (study 0180, rigid: two legs carry) says 104 %."""
    from fresing_render.blender import gear_nodes as GN, gear_window as GW
    sc, c, ld = _setup("4 legs", (3.0, 2.0, 1.0), 5.0, (0.4, 0.2),
                       [(1.5, 1.0), (-1.5, 1.0), (-1.5, -1.0), (1.5, -1.0)], leg_len=3.5)
    ang = GW._put(ld)["angles"]
    beta = max(ang.values())
    f = 2.1 if beta <= 45.0 else 1.5
    rating = f * 3150.0
    hand = {"Chain leg 10 mm": 5000 / rating, "Bow shackle": 5000 / f / 4750, "Quad set": 5000 / 6620}
    rows, summ, canvas = _gear(ld, units.METRIC_CHOICE)
    print(f"\nB: put angles {ang}, β max {beta:.2f}° → factor {f}, rating {rating:.0f} kg")
    for k, u in hand.items():
        print(f"  {k}: app {rows[k][2]} (WLL {rows[k][1]}), hand {u * 100:.1f} %")
        assert rows[k][2] == f"{u * 100:.0f} %"
    print("  summary", summ, "| canvas", canvas, "| state", GN.STATE.get("summary_state"))
    rowsi, summi, _c = _gear(ld, units.IMPERIAL_CHOICE)
    print("  Imperial rows", list(rowsi.values()), "| summary", summi)
    assert rowsi["Quad set"][1].replace("\xa0", "") == f"{round(6620 * LB):d} lb"
    r, info, srows = _hang(sc, c, ld, 4.5)
    vert = sum(lg["force"] * math.cos(math.radians(lg["angle"])) for lg in r["legs"]) / G
    big = max(lg["angle"] for lg in r["legs"])
    c3 = 5000 / (2 * math.cos(math.radians(big))) / 3150
    real = max(lg["force"] for lg in r["legs"]) / G / 3150
    print(f"  hang legs {[(lg['name'], round(lg['force'] / G), round(lg['angle'], 1), lg['taut']) for lg in r['legs']]}")
    print(f"  vertical sum {vert:.1f} kg (hand 5000); C3 hand {c3 * 100:.1f} % – sheet {srows['C3'].value}; real "
          f"largest leg {real * 100:.1f} %; gear list leg {rows['Chain leg 10 mm'][2]}")
    assert vert == pytest.approx(5000, rel=1e-3)
    assert srows["C3"].use == pytest.approx(c3, abs=0.005)
    # the contradiction on one sheet: the same chain leg green at 76 % in the list, red at 104 % in C3
    assert srows["C3"].use > 1.0 and float(rows["Chain leg 10 mm"][2].split()[0]) < 80
    assert GN.STATE.get("summary_state") in ("ok", "")       # the window's summary: no warning


def test_put_on_words_stay_in_t_in_imperial():
    """0536e named gear_window.py's texts: Put on's red line ('The set carries … t – less than the load's … t') and the
    canvas header keep tonnes when the user works in Imperial."""
    from fresing_render.blender import gear_nodes as GN, gear_window as GW
    old = units.current()
    try:
        units.set_current(units.IMPERIAL_CHOICE)
        sc, c, ld = _setup("2 legs", (3.0, 0.6, 1.0), 4.0, (-0.4, 0.0), [(-1.5, 0.0), (1.5, 0.0)])
        words = [w for w, s in GW.put_words(ld) if s == "bad"]
        print("\nImperial, Put on's red words:", words[:1], "| canvas:", GN.STATE["summary"])
        assert words and words[0].startswith("The set carries 3.15 t – less than the load's 4.00 t")
        assert GN.STATE["summary"].startswith("Rating 3.15 t · load 4 t")
    finally:
        units.set_current(old)

