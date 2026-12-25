"""Task 0858g in Blender: the heave unit added in the Lifting gear window's set, put on the load (drawn, weighed,
"not checked"), in the gear list, and hung on a placed crane's hook. Blender as a Python module."""

from __future__ import annotations

import pytest

bpy = pytest.importorskip("bpy")

from test_gear_window import _load, _m, _named, _pick, _scene, registered  # noqa: E402,F401
from fresing_render.core import gear_swell as SW  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402


def _with_unit(sc):
    _b, GN, GW, BL, _RG, _l = _m()
    _load(sc, "IBC ON PALLET.ASM", "IBC", 1.1)
    assert bpy.ops.fresing.gear_card(card="hoist") == {"FINISHED"}
    ld = GW.the_load()
    g = GN.graph(ld)
    for n in g.nodes:
        if n["kind"] == "shackle":
            n["wll"] = 3.25
            n.pop("ref", None)
    GN.set_graph(ld, g)
    assert GN.select_node(next(n["id"] for n in g.nodes if n["kind"] == "hoist"))
    got = GN.add("heave_unit")
    assert got.ok, got.message
    eyes = _named(sc, "LIFTING EYE")
    assert _pick(eyes[0])[0] == 1 and _pick(eyes[3])[0] == 2
    assert bpy.ops.fresing.gear_put_on() == {"FINISHED"}, GW.W["msg"]
    ld = GW.the_load()
    nid = next(n["id"] for n in GN.graph(ld).nodes if n["kind"] == "heave_unit")
    return ld, nid


def test_put_on_draws_weighs_and_says_not_checked(tmp_path):
    sc = _scene(tmp_path)
    _b, GN, GW, BL, RG, _l = _m()
    from fresing_render.blender import gear_rating, lifting_plan
    ld, nid = _with_unit(sc)
    drawn = [r.obj for r in ld.rig_objects]
    unit = SW.unit_of(GN.graph(ld).node(nid), RG.lookup(sc))
    assert unit.mass == pytest.approx(2600.0)                 # (the palette's HU-30)
    assert any("Heave" in o.name for o in drawn), [o.name for o in drawn]
    assert RG.rigging_mass(ld) == pytest.approx(LS.mass(GN.graph(ld), RG.lookup(sc)), rel=1e-6)
    assert RG.rigging_mass(ld) >= unit.mass
    r = gear_rating.of(ld)
    assert gear_rating.UNIT_SOFT in r.not_checked
    assert any("at least 10 t" in w for w, _s in SW.words(unit, 1100.0))
    listed = str(lifting_plan.gear_of(ld))
    assert "Passive heave unit" in listed


def test_on_a_placed_cranes_hook(tmp_path):
    """A box with the set "Hoist + 2 legs" on an AT-100: the hook hang is the same, the unit longer by its own length,
    the plan's row "Heave unit" says not checked."""
    from mathutils import Vector

    import numpy as np
    import test_lifting_rigging as T
    from fresing_render.blender import gear_nodes as GN, gear_window as GW, lifting as BL, lifting_rig as RG
    from fresing_render.core import gear_points as GP

    out = {}
    for unit in (False, True):
        sc = T._new()
        c = T._crane(sc, "AT-100", (1.0, 12.0, 0.0))
        size = (3.0, 2.0, 1.0)
        ld = BL.new_box(sc, size, 5.0, location=(6.0, 0.0, 0.0), name="Box")
        bpy.context.view_layer.update()
        sc.fresing.lifting.load_index = 0
        GW.set_load(ld)
        assert bpy.ops.fresing.gear_card(card="2 legs") == {"FINISHED"}
        ld = GW.the_load()
        if unit:
            g = GN.graph(ld)
            assert GN.select_node(next(n["id"] for n in g.nodes if n["kind"] == "crane_hook"))
            got = GN.add("heave_unit")
            assert got.ok, got.message
        box = ld.box
        for nid, (x, y) in zip(GP.numbered(GN.graph(ld)), [(1.5, 0.0), (-1.5, 0.0)]):
            RG.add_point(sc, ld, box, np.array(box.matrix_world @ Vector((x, y, size[2]))))
            p = ld.points[len(ld.points) - 1]
            p.node, p.hole, p.plate, p.axis = nid, 0.040, 0.020, (0.0, 1.0, 0.0)
        assert bpy.ops.fresing.gear_put_on() == {"FINISHED"}, GW.W["msg"]
        ld = GW.the_load()
        T._above(sc, c, ld, 7.0)
        RG.hang(sc, c, ld)
        bpy.context.view_layer.update()
        r = RG.result(ld)
        assert r is not None
        hook = RG.solve(sc, c, ld)
        out[unit] = (r, RG.rigging_mass(ld), box.matrix_world.translation.z)
        rows = {x.get("check"): x for x in r["checks"]}
        assert ("Heave unit" in rows) == unit
        if unit:
            assert rows["Heave unit"]["status"] == "not_checked"
    assert out[True][1] > out[False][1] + 2500.0           # its own mass is on the crane
