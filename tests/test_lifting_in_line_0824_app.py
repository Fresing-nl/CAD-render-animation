"""Task 0824, the app's side (Blender as a Python module): a box on two legs from the hook, each a 20 t sling, a shackle and
a 5 t sling (or the other way round) – the Lifting gear window, the sheet's gear list and the plan's C2 row agree."""

from __future__ import annotations

import json

import pytest

bpy = pytest.importorskip("bpy")

import test_lifting_rigging as T  # noqa: E402

registered = T.registered


def _hung(length, wlls):
    import numpy as np
    from mathutils import Vector
    from fresing_render.blender import gear_nodes as GN, gear_window as GW, lifting as BL, lifting_plan as PL
    from fresing_render.blender import lifting_rig as RG
    from fresing_render.core import gear_points as GP, lifting_gear_list as GL, lifting_set as LS
    sc = T._new()
    c = T._crane(sc, "AT-100", (1.0, 12.0, 0.0))
    BL.new_box(sc, (2.4, 1.6, 1.0), 4.0, location=(6.0, 0.0, 0.0), name="Box")
    bpy.context.view_layer.update()
    sc.fresing.lifting.load_index = len(sc.fresing.lifting.loads) - 1
    GW.set_load(sc.fresing.lifting.loads[sc.fresing.lifting.load_index])
    g = LS.Graph()
    hook = g.add("crane_hook")
    for i in range(2):
        u, s, x, b, e = (g.add("round_sling", wll=wlls[0], length=length), g.add("shackle", ref="builtin:SH-4.75"),
                         g.add("round_sling", wll=wlls[1], length=length), g.add("shackle", ref="builtin:SH-4.75"),
                         g.add("lift_point"))
        g.link(hook, u, i)
        g.link(u, s)
        g.link(s, x)
        g.link(x, b)
        g.link(b, e)
    assert LS.problems(g, 2) == []
    GN.set_graph(GW.the_load(), g)
    ld = GW.the_load()
    for nid, x in zip(GP.numbered(GN.graph(ld)), (-1.0, 1.0)):
        RG.add_point(sc, ld, ld.box, np.array(ld.box.matrix_world @ Vector((x, 0.0, 1.0))))
        p = ld.points[len(ld.points) - 1]
        p.node, p.hole, p.plate, p.axis = nid, 0.040, 0.020, (0.0, 1.0, 0.0)
    GW.put_on(bpy.context, ld)                         # the window's angles come from here
    beta = max(GW._put(ld)["angles"].values())
    T._above(sc, c, ld, 6.0)
    RG.hang(sc, c, ld)
    r = RG.result(ld)
    g = GN.graph(ld)
    GN.solve(g, ld)
    window = [GN.STATE["res"][n["id"]][1] for n in g.nodes if n["kind"] == "round_sling"]
    sheet = [k[2] for k in GL.rows(PL.gear_of(ld)) if "sling" in k[0].lower()]
    c2 = next(x for x in r["checks"] if x["check"] == "C2")
    return sc, ld, beta, window, sheet, c2


@pytest.mark.parametrize("length", (2.2, 1.35))          # about 27° and about 48° at the hook
@pytest.mark.parametrize("wlls", ((20.0, 5.0), (5.0, 20.0)))
def test_window_gear_list_and_c2_agree_on_legs_of_two_slings(registered, wlls, length):
    from fresing_render.blender import gear_nodes as GN, lifting_rig as RG
    sc, ld, beta, window, sheet, c2 = _hung(length, wlls)
    kg, _a = GN._load_input(ld)
    f = 1.4 if beta <= 45.0 else 1.0
    want = [kg / (f * 1000.0 * w) for w in wlls]          # by hand: every sling of a leg pulls the leg's share
    assert (beta > 45.0) == (length < 2.0)
    assert window == pytest.approx(want * 2, rel=1e-6)
    assert sorted(sheet) == sorted(f"{x * 100:.0f} %" for x in want)
    assert c2["use"] <= max(want) + 1e-6                  # the window is never greener than the plan's row
    assert not RG.stale(sc, ld)
    old = json.loads(ld.rig_result)                       # hung before 0824: "Hang on the hook again"
    old["key"].remove("two shackled legs")
    ld.rig_result = json.dumps(old)
    assert RG.stale(sc, ld)
