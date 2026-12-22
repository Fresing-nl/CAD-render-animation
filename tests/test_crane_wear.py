"""Task 0807c: a crane's condition – New, Slightly worn, Worn out. Only that crane's look changes; the user's own machine in
the same material group stays clean, and back to New is exactly the crane as it was."""

from __future__ import annotations

import glob
import os
import re

import pytest

from fresing_render.core import crane_wear as CW

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIFT = os.path.join(ROOT, "fresing_render", "data", "lifting")


# ---- which part gets what (no Blender) -----------------------------------------------------------------------------

def _names() -> set:
    out = set()
    for f in glob.glob(os.path.join(LIFT, "*", "*.step")):
        out |= set(re.findall(r"PRODUCT\('([^']*)'", open(f, encoding="latin-1").read()))
    return {n for n in out if not n.endswith(".ASM") and not re.fullmatch(r"(AT|CC|KB)-\d+", n)}


def test_every_place_has_all_amounts_and_every_rule_a_place():
    for p, a in CW.PLACES.items():
        assert set(a) == set(CW.KEYS) and all(0.0 <= v <= 1.0 for v in a.values()), p
    for word, place in CW.RULES:
        assert place in CW.PLACES, word
        assert word == word.upper()
    assert [c[3] for c in CW.CONDITIONS] == [0, 1, 2]                 # saved numbers


def test_the_parts_of_the_built_in_cranes_are_known():
    names = _names()
    assert len(names) > 100
    other = sorted(n for n in names if CW.place_of(n) == "other")
    assert len(other) <= 0.15 * len(names), other


@pytest.mark.parametrize("name, place", [
    ("TRACK SHOE L", "tread"), ("TRACK SHOE R v2", "tread"), ("BOOM FOOT LUG", "joint"), ("BOOM SECTION LUG", "joint"),
    ("COUNTERWEIGHT SLAB", "counterweight"), ("CARBODY BALLAST", "counterweight"), ("BOOM PENDANT ROD L", "pendant"),
    ("HOIST ROPE", "rope"), ("HOIST WINCH DRUM", "winch"), ("CAB GLASS", "clean"), ("EXHAUST PIPE", "exhaust"),
    ("ASSEMBLY JACK CYLINDER ROD", "rod"), ("SOFT LOOP", "textile"), ("WIRE ROPE SLING", "rope end"), ("SLING RACK", "box"),
    ("LOCKER LATCH", "box"), ("HEAD SHEAVE", "sheave")])
def test_places(name, place):
    assert CW.place_of(name) == place


def test_rust_sits_where_it_should():
    a = {n: CW.amounts(n, CW.WORN) for n in ("BOOM FOOT LUG", "COUNTERWEIGHT SLAB", "EXHAUST PIPE", "HOIST ROPE", "CAB", "CAB GLASS",
                                             "ASSEMBLY JACK CYLINDER ROD", "TRACK SHOE L")}
    for n in ("BOOM FOOT LUG", "COUNTERWEIGHT SLAB", "EXHAUST PIPE", "HOIST ROPE"):
        assert a[n]["rust"] > 2 * a["CAB"]["rust"], n
    assert a["CAB GLASS"]["rust"] == a["ASSEMBLY JACK CYLINDER ROD"]["rust"] == 0.0
    assert a["TRACK SHOE L"]["polish"] > 0.8 and a["HOIST ROPE"]["grease"] > 0.4
    for n in a:
        u = CW.amounts(n, CW.USED)
        assert all(u[k] <= a[n][k] for k in CW.KEYS) and sum(CW.amounts(n, CW.NEW).values()) == 0.0
    r = CW.amounts("HOIST ROPE", CW.USED)
    assert 0.0 < r["rust"] < 0.75 * a["HOIST ROPE"]["rust"]            # slightly worn: a dirty rope, a little rust


# ---- in the app ----------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def placed():
    """A project with the user's own part in the crane's yellow group, a reeved KB-20 / AT-40 and a second crane."""
    import fresing_render
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    from fresing_render.blender import lifting as BL, lifting_rope, workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    BL.forget()
    a = BL.place(bpy.context, os.path.join(LIFT, "CC-100"), (0.0, 0.0, 0.0), 0.0)
    if not lifting_rope.is_reeved(a):
        lifting_rope.reeve(sc, a)
    an = a.name
    b = BL.place(bpy.context, os.path.join(LIFT, "AT-40"), (40.0, 0.0, 0.0), 0.0)
    a = next(c for c in sc.fresing.lifting.cranes if c.name == an)
    yield sc, a, b
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _looks(crane) -> dict:
    from fresing_render.blender import crane_wear as W
    return {ob.name: tuple(s.material.name if s.material else "" for s in ob.material_slots) for ob, _n in W._parts(crane)}


def test_worn_and_back(placed):
    from fresing_render.blender import crane_wear as W
    sc, a, b = placed
    clean, other = _looks(a), _looks(b)
    parts = W._parts(a)
    assert any(n == "HOIST ROPE" for _o, n in parts) and len(parts) > 300
    a.condition = "WORN"
    worn = _looks(a)
    assert _looks(b) == other                                          # the other crane shares its groups and stays new
    twins = {m for v in worn.values() for m in v if m.endswith(W.SUFFIX)}
    assert len(twins) >= 5 and not any("lass" in m for m in twins)
    changed = [n for n in worn if worn[n] != clean[n]]
    assert len(changed) > 0.9 * len(worn)
    for m in twins:
        mat = bpy.data.materials[m]
        nodes = [n for n in mat.node_tree.nodes if n.name.startswith(W.GROUP)]
        assert nodes and all(n.outputs["Colour"].is_linked for n in nodes)
    rope = next(o for o, n in parts if n == "HOIST ROPE" and o.modifiers)
    assert tuple(rope[W.PROP_A])[0] == pytest.approx(CW.PLACES["rope"]["rust"], abs=1e-4)
    count = len(bpy.data.materials)
    a.condition = "USED"
    assert len(bpy.data.materials) == count                            # one twin per material for every condition
    assert tuple(rope[W.PROP_A])[0] < 0.75 * CW.PLACES["rope"]["rust"]
    a.condition = "NEW"
    assert _looks(a) == clean
    assert not any(W.PROP_A in o or W.PROP_B in o for o, _n in parts)


def test_the_rope_carries_its_metres(placed):
    """The rust travels with the rope: its tube holds the metres from its fixed end."""
    import numpy as np
    from fresing_render.blender import crane_wear as W
    sc, a, _b = placed
    rope = next(o for o, n in W._parts(a) if n == "HOIST ROPE" and o.modifiers)
    bpy.context.view_layer.update()
    ev = rope.evaluated_get(bpy.context.evaluated_depsgraph_get())
    me = ev.to_mesh()
    try:
        at = me.attributes[W.ROPE_ATTR]
        v = np.empty(len(at.data) * 3, np.float32)
        at.data.foreach_get("vector", v)
        s = v.reshape(-1, 3)[:, 0]
        assert s.min() >= 1.0 - 1e-3 and s.max() - s.min() > 5.0
    finally:
        ev.to_mesh_clear()


def test_a_changed_colour_and_name_follow(placed):
    from fresing_render.blender import crane_wear as W
    sc, a, _b = placed
    a.condition = "WORN"
    ob = next(o for o, n in W._parts(a) if n == "BOOM SECTION")
    g = sc.fresing.groups[ob["fr_group"]]
    old = g.color
    g.color = "RAL 5010"
    tw = ob.material_slots[0].material
    assert tw.name.endswith(W.SUFFIX) and tw[W.STAMP] == W._stamp(bpy.data.materials[tw[W.OF]])
    name = g.name
    g.name = "Crane yellow"
    tw = ob.material_slots[0].material
    assert "Crane yellow" in tw.name and tw.name.endswith(W.SUFFIX) and tw[W.OF] in bpy.data.materials
    g.name = name
    g.color = old
    a.condition = "NEW"
    assert not ob.material_slots[0].material.name.endswith(W.SUFFIX)


def test_weather_goes_on_and_off_a_worn_crane(placed):
    from fresing_render.blender import crane_wear as W, weather_look
    sc, a, _b = placed
    a.condition = "WORN"
    ob = next(o for o, n in W._parts(a) if n == "BOOM SECTION")
    tw = ob.material_slots[0].material
    weather_look.wrap(tw)
    W.follow(bpy.data.materials[tw[W.OF]])                             # nothing changed: the twin stays
    assert ob.material_slots[0].material == tw and tw.get("fr_weather_wrap")
    a.condition = "NEW"


def test_saved_and_opened(placed, tmp_path):
    from fresing_render.blender import crane_wear as W
    sc, a, _b = placed
    a.condition = "WORN"
    before, name = _looks(a), a.name
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "worn.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "worn.blend"))
    sc = bpy.context.scene
    a = next(c for c in sc.fresing.lifting.cranes if c.name == name)
    assert a.condition == "WORN" and _looks(a) == before
    a.condition = "NEW"
    assert not any(m.endswith(W.SUFFIX) for v in _looks(a).values() for m in v)
