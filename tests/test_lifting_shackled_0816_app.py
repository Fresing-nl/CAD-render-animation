"""Task 0816, the app's side (Blender as a Python module): a box on two slings from the hook, each with a shackle on top –
the Lifting gear window, the sheet's gear list and the plan's C2 row agree, as for the same set without shackles."""

from __future__ import annotations

import json

import pytest

bpy = pytest.importorskip("bpy")

import test_lifting_rigging as T  # noqa: E402

registered = T.registered


def _hung(length, shackles):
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
        at, port = hook, i
        if i in shackles:
            at, port = g.add("shackle", ref="builtin:SH-4.75"), None
            g.link(hook, at, i)
        x, b, e = (g.add("round_sling", wll=5.0, length=length), g.add("shackle", ref="builtin:SH-4.75"),
                   g.add("lift_point"))
        g.link(at, x, port)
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
    use = {k[0].replace(" (weakest)", ""): k[2] for k in GL.rows(PL.gear_of(ld))}
    sheet = [v for k, v in use.items() if "sling" in k.lower()]
    c2 = next(x for x in r["checks"] if x["check"] == "C2")
    return sc, ld, beta, window, sheet, c2


@pytest.mark.parametrize("length", (2.2, 1.35))          # about 27° and about 48° at the hook
def test_window_gear_list_and_c2_agree_on_two_shackled_legs(registered, length):
    from fresing_render.blender import gear_nodes as GN, lifting_rig as RG
    for shackles in ((), (0, 1), (0,)):
        sc, ld, beta, window, sheet, c2 = _hung(length, shackles)
        kg, _a = GN._load_input(ld)
        f = 1.4 if beta <= 45.0 else 1.0
        want = kg / (f * 5000.0)                          # by hand: the set lifts f × one sling's 5 t
        assert window == pytest.approx([want] * 2, rel=1e-6)
        assert sheet == [f"{want * 100:.0f} %"]
        assert (beta > 45.0) == (length < 2.0)
        assert c2["use"] <= want + 1e-6                   # the window is never greener than the plan's row
        assert not RG.stale(sc, ld)
        old = json.loads(ld.rig_result)
        assert ("two shackled legs" in old["key"]) == bool(shackles)
        if shackles:                                      # hung before 0816: "Hang on the hook again"
            old["key"].remove("two shackled legs")
            ld.rig_result = json.dumps(old)
            assert RG.stale(sc, ld)
