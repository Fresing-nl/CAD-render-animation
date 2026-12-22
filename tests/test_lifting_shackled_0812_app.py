"""Task 0812, the app's side (Blender as a Python module): a frame with four shackled drops – the Lifting gear window's
use per item, the sheet's gear list and the plan's C4 rows give one number: two of the four drops carry."""

from __future__ import annotations

import json

import pytest

bpy = pytest.importorskip("bpy")

import test_lifting_rigging as T  # noqa: E402

registered = T.registered


def test_window_gear_list_and_plan_agree_on_four_shackled_drops(registered):
    import numpy as np
    from mathutils import Vector
    from fresing_render.blender import gear_nodes as GN, gear_window as GW, lifting as BL, lifting_plan as PL
    from fresing_render.blender import lifting_rig as RG
    from fresing_render.core import gear_points as GP, lifting_gear_list as GL, lifting_set as LS
    sc = T._new()
    c = T._crane(sc, "AT-100", (1.0, 12.0, 0.0))
    ld = BL.new_box(sc, (2.4, 1.6, 1.0), 4.0, location=(6.0, 0.0, 0.0), name="Box")
    bpy.context.view_layer.update()
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    GW.set_load(ld)
    g = LS.Graph()
    hook = g.add("crane_hook")
    at = [(-1.0, -0.6), (1.0, -0.6), (1.0, 0.6), (-1.0, 0.6)]
    sp = g.add("spreader", wll=10.0, mass=350.0, top=[[-0.6, 0.0, 0.25], [0.6, 0.0, 0.25]], height=0.3,
               bottom=[[x, y, -0.15] for x, y in at], cog=[0.0, 0.0, 0.0], top_length=2.0)
    g.link(hook, sp)
    for i in range(4):
        s, x, b, e = (g.add("shackle", ref="builtin:SH-4.75"), g.add("round_sling", wll=3.0, length=2.0),
                      g.add("shackle", ref="builtin:SH-4.75"), g.add("lift_point"))
        g.link(sp, s, i)
        g.link(s, x)
        g.link(x, b)
        g.link(b, e)
    assert LS.problems(g, 4) == []
    GN.set_graph(GW.the_load(), g)
    ld = GW.the_load()
    for nid, (x, y) in zip(GP.numbered(GN.graph(ld)), at):
        RG.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, y, 1.0))))
        p = ld.points[len(ld.points) - 1]
        p.node, p.hole, p.plate, p.axis = nid, 0.040, 0.020, (0.0, 1.0, 0.0)
    kg, _angles = GN._load_input(ld)
    want_sling, want_shackle = 0.5 * kg / 3000.0, 0.5 * kg / 4750.0        # by hand: two drops carry
    GN.solve(GN.graph(ld), ld)
    got = {GN.graph(ld).kind(n): [] for n in GN.STATE["res"]}
    for n, (_dot, u) in GN.STATE["res"].items():
        got[GN.graph(ld).kind(n)].append(u)
    assert got["round_sling"] == pytest.approx([want_sling] * 4)
    assert got["shackle"] == pytest.approx([want_shackle] * 8)
    use = {r[0].replace(" (weakest)", ""): r[2] for r in GL.rows(PL.gear_of(ld))}
    assert [v for k, v in use.items() if "sling" in k.lower()] == [f"{want_sling * 100:.0f} %"]
    assert {v for k, v in use.items() if "shackle" in k.lower()} == {f"{want_shackle * 100:.0f} %"}
    T._above(sc, c, ld, 6.0)
    RG.hang(sc, c, ld)
    r = RG.result(ld)
    kg = r["mass"]
    rows = [x for x in r["checks"] if x["check"] == "C4"]
    slings = [x["use"] for x in rows if "sling leg" in x["message"].lower()]
    shackles = [x["use"] for x in rows if "shackle" in x["message"].lower()]
    assert slings == pytest.approx([0.5 * kg / 3000.0] * 4, rel=0.01)
    assert shackles == pytest.approx([0.5 * kg / 4750.0] * 4, rel=0.01)
    assert not RG.stale(sc, ld)
    old = json.loads(ld.rig_result)                  # a hang from before 0812 has no such mark: it says out of date
    old["key"].remove("two carry")
    ld.rig_result = json.dumps(old)
    assert RG.stale(sc, ld)
