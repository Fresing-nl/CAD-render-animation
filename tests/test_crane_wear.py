"""How used a crane looks (task 0807d): the rules (no Blender) and the looks in a project – New, Slightly worn, Worn out."""

from __future__ import annotations

import os
import re

import pytest

from fresing_render.core import crane_wear as W

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "fresing_render", "data")


# ---- the rules ------------------------------------------------------------------------------------------------------

def names_of_every_crane() -> set:
    out = set()
    for dp, _d, fs in os.walk(os.path.join(DATA, "lifting")):
        for f in fs:
            if f.endswith(".step"):
                with open(os.path.join(dp, f), encoding="latin-1") as fh:
                    out |= {n for n in re.findall(r"PRODUCT\('([^']+)'", fh.read()) if not n.endswith(".ASM")}
    return out


def test_every_part_name_has_a_role_that_fits():
    want = {"HOIST ROPE": "ROPE", "MAIN CYLINDER ROD": "ROD", "BOOM PENDANT ROD L": "STEEL", "BOOM SECTION 3": "SLIDE", "EXTENSION 2": "SLIDE",
            "EXTENSION ROD": "ROD", "JACK PAD FL": "FOOT", "TRUCK CHASSIS": "FRAME", "TRUCK CAB WINDOW": "CLEAR", "TRUCK CAB": "BODY",
            "LAMP BRACKET": "FRAME", "STORAGE CHEST": "BED", "LOAD BED": "BED", "LOAD BED FLOOR": "WOOD", "TYRE": "RUBBER", "HYDRAULIC HOSE": "RUBBER",
            "LOAD NAMEPLATE TEXT": "SIGN", "FUEL TANK": "ALU", "BOOM PIN": "BARE", "HOOK BLOCK HOOK": "BARE", "TRACK SHOE L": "FOOT",
            "BOOM CHORD": "STEEL", "MAIN BOOM": "STEEL", "TIMBER": "WOOD", "ROUND SLING 2 T": "RUBBER", "WEB SLING 1 T": "RUBBER", "SLING LABEL": "SIGN", "LIFTING CHAIN LINK": "BARE", "FORGED LEG END": "BARE"}
    assert {n: W.role_of(n) for n in want} == want
    names = names_of_every_crane()
    assert len(names) > 150 and {W.role_of(n) for n in names} == set(W.ROLES)
    for n in names:                                        # chrome never rusts; nor do wood, rubber, glass and aluminium
        if re.search(r"CYLINDER ROD|WINDOW|TYRE|TIMBER|TOOLBOX", n):
            a = W.amounts(W.role_of(n), W.WORN)
            assert a["patch"] == a["streak"] == 0.0, n


def test_a_part_with_another_name_goes_by_its_look():
    assert W.role_of("X-100", "chrome_rod", 1.0) == "ROD" and W.role_of("X-100", "rubber_black") == "RUBBER"
    assert W.role_of("X-100", "steel_ground", 1.0) == "BARE" and W.role_of("X-100", "paint_satin") == "STEEL"


def test_worn_out_is_never_less_than_slightly_worn():
    for r in W.ROLES:
        n, u, w = (W.amounts(r, c) for c in (W.NEW, W.USED, W.WORN))
        assert not any(n.values()) and any(u.values())
        for k in W.KEYS:
            assert 0.0 <= u[k] <= w[k] <= 1.0, (r, k)
    assert max(W.ROLES, key=lambda r: W.amounts(r, W.WORN)["patch"]) in ("FRAME", "FOOT")
    assert W.amounts("ROPE", W.WORN)["patch"] > W.amounts("ROPE", W.USED)["patch"] > 0.0


def test_keys_and_the_height_of_road_dirt():
    assert W.parse(W.key("FRAME", W.WORN)) == (W.WORN, "FRAME")
    assert W.key("FRAME", W.NEW) == "" and W.parse("") == W.parse("WORN|GONE") == W.parse("x") == (W.NEW, "")
    assert W.road(0.0) == 1.0 and W.road(3.0) == 0.0 and 0.0 < W.road(1.1) < 1.0
    assert [c[4] for c in W.CONDITIONS] == [0, 1, 2]        # Blender stores the number: never change one


# ---- in a project ---------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def cranes(tmp_path_factory):
    """Two KB-20: the first worn out with its rope reeved, the second new."""
    bpy = pytest.importorskip("bpy")
    pytest.importorskip("OCP")
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    from fresing_render.blender import lifting, lifting_rope, workspaces
    sc = bpy.context.scene
    workspaces.use_all(sc)
    path = os.path.join(DATA, "lifting", "KB-20")
    a = lifting.place(bpy.context, path, (0.0, 0.0, 0.0), 0.0).name
    b = lifting.place(bpy.context, path, (0.0, 12.0, 0.0), 0.0).name
    lifting_rope.reeve(sc, lifting.plan(sc).cranes[a])
    lifting.plan(sc).cranes[a].condition = "WORN"
    yield bpy, sc, a, b
    fresing_render.unregister()                              # the next file in this process registers it again


def looks(sc, name):
    from fresing_render.blender import crane_wear, lifting
    return {o.name: o.material_slots[0].material.name for o in crane_wear.parts_of(lifting.plan(sc).cranes[name]) if o.material_slots}


def test_only_the_worn_crane_is_worn(cranes):
    bpy, sc, a, b = cranes
    from fresing_render.blender import crane_wear as CW
    la, lb = looks(sc, a), looks(sc, b)
    mats = bpy.data.materials
    assert len(la) > 200 and all(mats[m].get(CW.PROP) for m in la.values())
    assert not any(mats[m].get(CW.PROP) for m in lb.values())
    rope = bpy.data.objects[f"FR rope {a}"]
    m = rope.material_slots[0].material
    assert rope.material_slots[0].link == "OBJECT" and m[CW.PROP] == "WORN|ROPE"
    assert m.node_tree.nodes[CW.GROUP].inputs["Along the rope"].is_linked
    n = next(mats[x] for x in la.values() if mats[x][CW.PROP] == "WORN|FRAME").node_tree.nodes[CW.GROUP]
    assert n.inputs["Rust patches"].default_value == pytest.approx(0.75)


def test_the_height_of_a_part_is_the_drawn_one(cranes):
    """Dirt lies where the crane was drawn, whatever pose it stands in: a tyre's lowest spot is the ground."""
    bpy, sc, a, _b = cranes
    from fresing_render.blender import build, crane_wear as CW, lifting
    low = {}
    for o in CW.parts_of(lifting.plan(sc).cranes[a]):
        low.setdefault(str(o.get(build.PROP_NAME)), []).append(o[CW.PROP_LOW])
    assert max(abs(z) for z in low["TYRE"]) < 0.01
    assert 0.8 < min(low["LOAD BED FLOOR"]) < 1.8
    o = next(o for o in CW.parts_of(lifting.plan(sc).cranes[a]) if o.get(build.PROP_NAME) == "EXTENSION 1")
    along = [abs(v) for v in o[CW.PROP_ALONG]]
    size = list(o.dimensions)
    assert max(along) > 0.9 and max(size) > 1.0


def test_sorting_and_a_new_colour_keep_the_condition(cranes):
    bpy, sc, a, b = cranes
    from fresing_render.blender import build, crane_wear as CW, lifting
    before = looks(sc, a)
    o = next(o for o in CW.parts_of(lifting.plan(sc).cranes[a]) if o.get(build.PROP_NAME) == "MAIN BOOM")
    g = sc.fresing.groups[o[build.PROP_GROUP]]
    old = g.color
    g.color = "#2255AA"
    m = o.material_slots[0].material
    assert m.get(CW.PROP) == "WORN|STEEL" and m["fr_color"] == "#2255AA"
    g.color = old
    assert bpy.ops.fresing.apply_rules() == {"FINISHED"}
    assert looks(sc, a) == before
    assert not any(bpy.data.materials[m].get(CW.PROP) for m in looks(sc, b).values())
    # an Adjust slider of 3 Looks reaches the worn parts too
    g = sc.fresing.groups[o[build.PROP_GROUP]]
    g.adj_shine = 0.4
    m = o.material_slots[0].material
    assert m.get(CW.PROP) == "WORN|STEEL" and m["fr_adjust"] == bpy.data.materials[m[CW.PROP_SRC]]["fr_adjust"] != ""
    g.adj_shine = 0.0


def test_a_saved_project_keeps_it(cranes, tmp_path):
    bpy, sc, a, b = cranes
    before = looks(sc, a)
    path = str(tmp_path / "worn.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    with bpy.data.libraries.load(path, link=True) as (src, dst):
        dst.objects = [n for n in src.objects if n in before][:40]
    try:
        got = {o.name: o.material_slots[0].material.name for o in dst.objects}
        assert got == {n: before[n] for n in got}
    finally:
        bpy.data.libraries.remove(bpy.data.libraries[-1])


def test_new_again_and_remove_leave_nothing(cranes):
    bpy, sc, a, b = cranes
    from fresing_render.blender import crane_wear as CW, lifting
    L = lifting.plan(sc)
    L.cranes[a].condition = "USED"
    assert {bpy.data.materials[m][CW.PROP].split("|")[0] for m in looks(sc, a).values()} == {"USED"}
    L.cranes[a].condition = "NEW"
    assert not [m for m in bpy.data.materials if m.get(CW.PROP)]
    assert not [o for o in sc.objects if any(k.startswith(("fr_cw_", "fr_crane_wear")) for k in o.keys())]
    L.cranes[b].condition = "WORN"
    lifting.remove(sc, L.cranes[b])
    assert not [m for m in bpy.data.materials if m.get(CW.PROP)]
    assert not any(bpy.data.materials[m].get(CW.PROP) for m in looks(sc, a).values())


def test_the_web_page_reads_the_wear_group_once_per_look(cranes, monkeypatch):
    """A worn crane has some 80 looks that share one big node group: read for every output of every look, the export of a
    KB-20 took over two minutes (6 s when new)."""
    bpy, sc, a, b = cranes
    from fresing_render.blender import crane_wear as CW, lifting, web3d
    crane = lifting.plan(sc).cranes[a]
    crane.condition = "WORN"
    mats = [m for m in bpy.data.materials if m.get(CW.PROP)]
    group = next(n.node_tree for n in mats[0].node_tree.nodes if n.type == "GROUP" and n.node_tree.name.startswith(CW.GROUP))
    read, real = [], web3d._node_text
    monkeypatch.setattr(web3d, "_node_text", lambda n, memo=None: (read.append(n.id_data.name), real(n, memo))[1])
    look = web3d.Look(mats[0])
    assert len(look.src) >= 3
    assert 0 < read.count(group.name) <= len(group.nodes)
    before = web3d.signature_tree(group)
    link = group.links[0]
    pair = link.from_socket, link.to_socket
    group.links.remove(link)
    assert web3d.signature_tree(group) != before             # another wiring is another picture
    group.links.new(*pair)
    assert web3d.signature_tree(group) == before
    crane.condition = "NEW"
