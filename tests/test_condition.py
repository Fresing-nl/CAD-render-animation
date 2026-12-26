"""New, Slightly worn, Worn out – a whole machine's look, without touching its material groups (tasks 0807b, 0807c, 0807d, 0848)."""

import glob
import os
import re

import numpy as np
import pytest

from fresing_render.core import condition as CO
from fresing_render.importer import packed

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
LIFT = os.path.join(os.path.dirname(HERE), "fresing_render", "data", "lifting")
WANT = {"HOIST ROPE": "ROPE", "WIRE ROPE SLING": "ROPE", "WIRE SLING EYE": "ROPE", "FR rope AT-40": "ROPE", "ROPE DRUM": "RING", "HOIST WINCH DRUM": "RING",
        "MAIN CYLINDER ROD": "ROD", "ASSEMBLY JACK CYLINDER ROD": "ROD", "BOOM PENDANT ROD L": "PENDANT", "BOOM SECTION 3": "SLIDE",
        "EXTENSION 2": "SLIDE", "EXTENSION ROD": "ROD", "BOOM SECTION": "STEEL", "MAIN BOOM": "STEEL", "JACK PAD FL": "FOOT", "TRUCK CHASSIS": "FRAME",
        "TRUCK CAB WINDOW": "CLEAR", "CAB GLASS": "CLEAR", "TRUCK CAB": "BODY", "LAMP BRACKET": "SMALL", "STORAGE CHEST": "BED", "LOCKER LATCH": "BED",
        "SLING RACK": "BED", "LOAD BED": "BED", "LOAD BED FLOOR": "WOOD", "TIMBER": "WOOD", "WOODEN MAT": "WOOD", "OUTRIGGER MAT": "WOOD", "TYRE": "TYRE",
        "HYDRAULIC HOSE": "RUBBER", "LOAD NAMEPLATE TEXT": "SIGN", "BOOM PIN": "BARE", "BLOCK SHEAVE PIN": "BARE", "HEAD SHEAVE": "SHEAVE",
        "HOOK BLOCK HOOK": "HOOK", "HOOK BLOCK": "BLOCK", "TRACK SHOE L": "TREAD", "TRACK SHOE R v2": "TREAD", "BOOM FOOT LUG": "JOINT",
        "COUNTERWEIGHT SLAB": "WEIGHT", "CARBODY BALLAST": "WEIGHT", "EXHAUST PIPE": "HOT", "ROUND SLING 2 T": "CLOTH", "SOFT LOOP": "CLOTH",
        "LIFTING CHAIN LINK": "GEAR", "SHACKLE.001": "GEAR", "PINION COVER": "BODY", "WIRE SLING FERRULE": "BARE", "SOME PLATE": "STEEL"}


# ---- which part gets what (no Blender) -----------------------------------------------------------------------------

def _names() -> set:
    out = set()
    for f in glob.glob(os.path.join(LIFT, "*", "*.step.gz")):
        out |= set(re.findall(r"PRODUCT\('([^']*)'", packed.read_bytes(f[:-3]).decode("latin-1")))
    return {n for n in out if not n.endswith(".ASM") and not re.fullmatch(r"(AT|CC|KB)-\d+", n)}


def test_every_part_name_has_a_role_that_fits():
    assert {n: CO.role_of(n) for n in WANT} == WANT
    names = _names()
    assert len(names) > 300 and {CO.role_of(n) for n in names} >= set(CO.ROLES) - {"ALU", "THING"}
    for n in names:                                        # chrome never rusts; nor do wood, rubber, glass, cloth and signs
        if re.search(r"CYLINDER ROD|WINDOW|GLASS|TYRE|TIMBER|HOSE$|STRAP|NAMEPLATE|(WEB|ROUND) SLING \d", n):
            a = CO.amounts(CO.role_of(n), "WORN")
            assert a["rust"] == a["streak"] == 0.0, n


def test_a_part_with_another_name_goes_by_its_look():
    assert CO.role_of("X-100", "chrome_rod", 1.0) == "ROD" and CO.role_of("X-100", "rubber_black") == "RUBBER"
    assert CO.role_of("X-100", "steel_ground", 1.0) == "BARE" and CO.role_of("X-100", "paint_satin") == "STEEL"
    assert CO.role_of("COVER", "stainless_brushed", 1.0) == "ALU" and CO.role_of("BRACKET", "plastic_matte") == "RUBBER"
    assert CO.role_of("WINDOW", "aluminium_profile", 1.0) == "CLEAR", "a name that says more than steel wins"
    from fresing_render.core import materials_lib as M
    ids = set(CO._LOOKS)
    assert ids <= set(M.MATERIALS), ids - set(M.MATERIALS)


def test_worn_out_is_more_than_slightly_worn_and_new_is_nothing():
    for role, row in CO.ROLES.items():
        assert len(row) == len(CO.KEYS) and all(0.0 <= v <= 1.0 for v in row), role
        new, slight, worn = (CO.amounts(role, k) for k in ("NEW", "SLIGHT", "WORN"))
        assert not any(new.values()) and any(slight.values())
        assert all(slight[k] <= worn[k] and (slight[k] < worn[k] or not worn[k]) for k in CO.KEYS)
    assert set(CO.LABELS) == set(CO.TIPS) == set(CO.LEVELS) and CO.clean("gone") == "NEW"


def test_rust_sits_where_it_starts():
    a = {n: CO.amounts(CO.role_of(n), "WORN") for n in WANT}
    top = max(v["rust"] for v in a.values())
    assert a["EXHAUST PIPE"]["rust"] == top
    for n in ("BOOM FOOT LUG", "COUNTERWEIGHT SLAB", "TRUCK CHASSIS", "JACK PAD FL"):
        assert a[n]["rust"] > 1.4 * a["TRUCK CAB"]["rust"], n
    assert a["TRACK SHOE L"]["polish"] > 0.8 and a["HOIST ROPE"]["grease"] > 0.6 and a["EXTENSION 2"]["slide"] == 1.0
    assert CO.amounts("ROPE", "SLIGHT")["rust"] < 0.75 * a["HOIST ROPE"]["rust"]            # a dirty rope, a little rust


bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def app():
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def crane():
    from fresing_render.blender import build
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    return bpy.context.scene, build.model_roots(bpy.context.scene)[0]


def look(mat):
    """A material's nodes, links and values as text."""
    nt = mat.node_tree
    vals = sorted((n.bl_idname, i.identifier, str(list(i.default_value) if hasattr(i.default_value, "__len__") and not
                                                   isinstance(i.default_value, str) else i.default_value))
                  for n in nt.nodes for i in n.inputs if hasattr(i, "default_value") and not i.is_linked)
    links = sorted((k.from_node.bl_idname, k.from_socket.identifier, k.to_node.bl_idname, k.to_socket.identifier) for k in nt.links)
    return vals, links


def used():
    from fresing_render.blender import build
    return {s.material for o in build.iter_parts(bpy.context.scene) for s in o.material_slots if s.material is not None}


def worn(o):
    """What this part gets, by name ({key: 0 … 1})."""
    v = [*o[CO.USED], *o[CO.EDGE], *o[CO.RUST]]
    return dict(zip(("fade", "dirt", "dust", "edge", "scrape", "polish", "rust", "streak", "grease"), v))


def any_left():
    return [o.name for o in bpy.data.objects if any(k.startswith("fr_used") for k in o.keys())]


def test_worn_out_and_new_again_gives_every_look_back(app):
    from fresing_render.blender import build, condition
    sc, root = crane()
    before = {m.name: look(m) for m in used()}
    n = condition.set_machine(sc, root, "WORN")
    parts = [o for o in build.iter_parts(sc)]
    assert n == len(parts) and all(condition.is_worn(o) for o in parts)
    assert condition.level_of(root) == "WORN"
    assert all(m.node_tree.nodes.get(condition.NODE) for m in used())
    assert condition.set_machine(sc, root, "WORN") == 0, "pressed twice: nothing to do"
    condition.set_machine(sc, root, "SLIGHT")
    assert condition.level_of(root) == "SLIGHT"
    condition.set_machine(sc, root, "NEW")
    assert not any_left()
    assert {m.name: look(m) for m in used()} == before


def test_a_worn_machine_stays_worn_when_its_colour_changes_and_the_next_one_stays_new(app):
    from fresing_render.blender import build, condition
    sc, root = crane()
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    a, b = build.model_roots(sc)
    condition.set_machine(sc, a, "WORN")
    assert not any(condition.is_worn(o) for o in condition.parts_of(sc, b)), "the other machine of the same colours stays new"
    g = max(sc.fresing.groups, key=lambda g: g.count)
    g.color = "RAL 5010"
    g.wear = 0.4
    part = next(o for o in condition.parts_of(sc, a) if o.get(build.PROP_GROUP) == g.name)
    assert part.material_slots[0].material.node_tree.nodes.get(condition.NODE) is not None
    g.material = "galvanized" if g.material != "galvanized" else "paint_satin"
    assert part.material_slots[0].material.node_tree.nodes.get(condition.NODE) is not None


def test_a_model_update_keeps_it_worn(app):
    from fresing_render.blender import build, condition
    sc, root = crane()
    condition.set_machine(sc, root, "WORN")
    assert bpy.ops.fresing.import_step(filepath=os.path.join(HERE, "data", "test_crane_b.step"), quality="draft", update_root=root.name) == {"FINISHED"}
    new = build.model_roots(sc)[0]
    assert condition.level_of(new) == "WORN"
    assert all(condition.is_worn(o) for o in build.iter_parts(sc)), "new and changed parts too"


def test_the_button(app):
    from fresing_render.blender import condition, ops_condition
    sc, root = crane()
    bpy.context.view_layer.objects.active = None
    assert ops_condition.machine_of(bpy.context) == root, "one machine: no part to click first"
    assert bpy.ops.fresing.condition(level="WORN") == {"FINISHED"}
    assert condition.level_of(root) == "WORN"
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.objects.active = None
    assert ops_condition.machine_of(bpy.context) is None
    assert bpy.ops.fresing.condition(level="NEW") == {"CANCELLED"}
    assert condition.level_of(root) == "WORN"


def _picture(tmp_path, name, frame=None):
    """The scene drawn small by Cycles (4 x 1 spp is noise: the same seed gives the same noise)."""
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.seed = 4, False, 0
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 160, 120, 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.filepath = str(tmp_path / f"{name}.png")
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(sc.render.filepath)
    px = np.array(im.pixels[:]).reshape(-1, 4)[:, :3]
    bpy.data.images.remove(im)
    return px


def test_a_new_machine_beside_a_worn_one_is_drawn_exactly_as_before(app, tmp_path):
    """The two share their materials: the wear's nodes must give a part without the numbers its own look to the last bit
    (but for 1 step of 255 where a number was rounded on its way)."""
    from fresing_render.blender import cameras, condition
    sc, a = crane()
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    from fresing_render.blender import build
    a, b = build.model_roots(sc)
    b.location.x += 200.0
    cameras.add_camera(sc, "ISO")
    clean = _picture(tmp_path, "clean")
    condition.set_machine(sc, b, "WORN")
    beside = _picture(tmp_path, "beside")
    condition.set_machine(sc, a, "WORN")
    old = _picture(tmp_path, "old")
    condition.set_machine(sc, a, "NEW")
    condition.set_machine(sc, b, "NEW")
    again = _picture(tmp_path, "again")
    assert np.abs(again - clean).max() == 0.0
    assert np.abs(beside - clean).mean() < 1e-4 and np.abs(old - clean).mean() > 0.004


def test_dirt_sits_by_the_drawn_place_whatever_way_up_the_file_is(app):
    """Heights come from the machine as it was drawn: moving or turning it, or a pose, changes nothing."""
    from fresing_render.blender import build, condition
    sc, root = crane()
    root.location = (3.0, 4.0, 5.0)
    bpy.context.view_layer.update()
    condition.set_machine(sc, root, "WORN")
    parts = condition.parts_of(sc, root)
    lows = [o[CO.AT][1] for o in parts]
    assert min(lows) == pytest.approx(0.0, abs=1e-4) and max(lows) > 0.1
    assert all(o[CO.AT][2] >= 1.0 for o in parts)
    for o in parts:
        assert np.linalg.norm(o[CO.UP]) == pytest.approx(1.0, abs=1e-4)
    before = {o.name: [tuple(o[k]) for k in CO.PROPS] for o in parts}
    root.rotation_mode = "XYZ"
    root.rotation_euler = (0.0, 0.0, 1.0)
    bpy.context.view_layer.update()
    condition.follow(sc, root)
    assert {o.name: [tuple(o[k]) for k in CO.PROPS] for o in parts} == before


# ---- cranes of 8 Lifting --------------------------------------------------------------------------------------------

def place(name, at=(0.0, 0.0, 0.0)):
    from fresing_render.blender import lifting
    return lifting.place(bpy.context, os.path.join(LIFT, name), at, 0.0)


@pytest.fixture(scope="module")
def two(app):
    """A project with two KB-20: the first worn out, then reeved; the second new."""
    from fresing_render.blender import condition, lifting, lifting_rope, workspaces
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    workspaces.use_all(sc)
    lifting.forget()
    lifting.plan(sc).understood = True
    a = place("KB-20").name
    b = place("KB-20", (0.0, 12.0, 0.0)).name
    cranes = lifting.plan(sc).cranes
    if lifting_rope.is_reeved(cranes[a]):
        lifting_rope.unreeve(sc, cranes[a])
    condition.set_machine(sc, cranes[a].root, "WORN")
    lifting_rope.reeve(sc, cranes[a])
    return sc, a, b


def of(sc, name):
    from fresing_render.blender import build, condition, lifting
    c = lifting.plan(sc).cranes[name]
    return c, {o.name: o for o in condition.parts_of(sc, c.root)}, lambda n: next(
        o for o in condition.parts_of(sc, c.root) if o.get(build.PROP_NAME) == n)


def test_the_rope_reeved_later_is_worn_and_carries_its_metres(two):
    """The rust travels with the rope: its tube holds the metres from its fixed end, and they stay with the rope when the
    hook goes down (0807c's finding)."""
    from fresing_render.blender import condition, lifting
    sc, a, b = two
    c, parts, _named = of(sc, a)
    rope = next(o for n, o in parts.items() if n.startswith("FR rope"))
    assert condition.is_worn(rope) and worn(rope)["rust"] > 0.5
    assert rope.material_slots[0].link == "OBJECT", "the tube made by nodes hides a material on the mesh: a white rope"
    assert rope.material_slots[0].material.node_tree.nodes.get(condition.NODE) is not None

    def metres():
        bpy.context.view_layer.update()
        ev = rope.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        try:
            at = me.attributes[CO.ROPE_ATTR]
            v = np.empty(len(at.data) * 3, np.float32)
            at.data.foreach_get("vector", v)
            return v.reshape(-1, 3)[:, 0]
        finally:
            ev.to_mesh_clear()
    s = metres()
    assert s.min() >= 1.0 - 1e-3 and s.max() - s.min() > 3.0
    v = lifting.values(sc, c)
    v["Hoist"] = v["Hoist"] + 1000.0
    lifting.set_values(sc, c, v)
    t = metres()
    assert t.min() == pytest.approx(s.min(), abs=1e-3) and abs(t.max() - s.max()) > 0.5, "longer at the drum, not at the fixed end"


def test_only_the_worn_crane_is_worn_and_its_rods_do_not_rust(two):
    from fresing_render.blender import condition
    sc, a, b = two
    _c, pa, named = of(sc, a)
    _d, pb, _n = of(sc, b)
    assert len(pa) > 200 and all(condition.is_worn(o) for o in pa.values()) and condition.level_of(_d.root) == "NEARLY"
    assert not any(worn(o)[k] for o in pb.values() if condition.is_worn(o) for k in ("rust", "streak", "edge", "scrape")), "nearly new"
    assert {s.material for o in pa.values() for s in o.material_slots} & {s.material for o in pb.values() for s in o.material_slots}
    assert worn(named("MAIN CYLINDER ROD"))["rust"] == 0.0 < worn(named("MAIN CYLINDER ROD"))["grease"]
    assert worn(named("TRUCK CHASSIS"))["rust"] == pytest.approx(CO.amounts("FRAME", "WORN")["rust"], abs=1e-5)


def test_the_height_and_the_long_way_of_a_part_are_the_drawn_ones(two):
    """0807d: a tyre's lowest spot is the ground; an extension's slide marks run along it."""
    sc, a, _b = two
    from fresing_render.blender import build
    _c, pa, named = of(sc, a)
    assert max(abs(o[CO.AT][1]) for o in pa.values() if o.get(build.PROP_NAME) == "TYRE") < 0.01
    assert 0.8 < named("LOAD BED FLOOR")[CO.AT][1] < 1.8
    along = [abs(v) for v in named("EXTENSION 1")[CO.ALONG]]
    assert max(along) > 0.9 and tuple(named("TRUCK CHASSIS")[CO.ALONG]) == (0.0, 0.0, 0.0)


def test_sorting_a_new_colour_a_new_name_and_weather_keep_it(two):
    sc, a, b = two
    from fresing_render.blender import build, condition, weather_look
    _c, pa, named = of(sc, a)
    boom = named("MAIN BOOM")
    before = {n: {k: tuple(o[k]) for k in CO.PROPS} for n, o in pa.items()}
    node = lambda: boom.material_slots[0].material.node_tree.nodes.get(condition.NODE)          # noqa: E731
    g = sc.fresing.groups[boom[build.PROP_GROUP]]
    old, name = g.color, g.name
    for step in (lambda: setattr(g, "color", "RAL 5010"), lambda: setattr(g, "color", old), lambda: setattr(g, "adj_shine", 0.4),
                 lambda: setattr(g, "adj_shine", 0.0), lambda: setattr(g, "name", "Crane yellow"), lambda: setattr(g, "name", name)):
        step()
        g = sc.fresing.groups[boom[build.PROP_GROUP]]
        assert node() is not None
    weather_look.wrap(boom.material_slots[0].material)
    assert node() is not None
    weather_look.unwrap(boom.material_slots[0].material)
    assert node() is not None
    assert bpy.ops.fresing.apply_rules() == {"FINISHED"}
    assert node() is not None and {n: {k: tuple(o[k]) for k in CO.PROPS} for n, o in pa.items()} == before


def test_a_worn_crane_on_the_3d_page(two):
    """No shader there: the look under the wear is baked (the same tiles as new, no extra time), each part in its own tone."""
    from fresing_render.blender import condition, web3d
    sc, a, _b = two
    c, pa, named = of(sc, a)
    mat = named("MAIN BOOM").material_slots[0].material
    looked = web3d.Look(mat)
    clean = condition.unwire(mat) or web3d.Look(mat)
    condition.ensure(mat)
    assert (looked.src, looked.const) == (clean.src, clean.const)
    dirty, rod = condition.web_tone(named("TRUCK CHASSIS")), condition.web_tone(named("TRUCK CAB WINDOW"))
    assert dirty[0] > 0.3 > rod[0]
    one = {"name": "x", "pbrMetallicRoughness": {"baseColorFactor": [0.8, 0.5, 0.05, 1.0], "metallicFactor": 0.0, "roughnessFactor": 0.3}}
    two_ = condition.web_material(one, dirty)
    assert one["pbrMetallicRoughness"]["roughnessFactor"] == 0.3 < two_["pbrMetallicRoughness"]["roughnessFactor"]
    assert two_["pbrMetallicRoughness"]["baseColorFactor"][0] < 0.7


def test_saved_opened_and_new_again(two, tmp_path):
    from fresing_render.blender import condition, lifting
    sc, a, b = two
    c, pa, _n = of(sc, a)
    before = {n: {k: tuple(o[k]) for k in CO.PROPS} for n, o in pa.items()}
    path = str(tmp_path / "worn.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    c, pa, _n = of(sc, a)
    assert condition.level_of(c.root) == "WORN"
    assert {n: {k: tuple(o[k]) for k in CO.PROPS} for n, o in pa.items()} == before
    condition.set_machine(sc, c.root, "SLIGHT")
    assert worn(next(o for n, o in pa.items() if n.startswith("FR rope")))["rust"] < 0.3
    condition.set_machine(sc, c.root, "NEW")
    condition.set_machine(sc, lifting.plan(sc).cranes[b].root, "NEW")            # (a crane of the library begins nearly new)
    assert not any_left() and not any(m.get(condition.WIRED) for m in bpy.data.materials)
    d = lifting.plan(sc).cranes[b]
    condition.set_machine(sc, d.root, "WORN")
    lifting.remove(sc, d)
    assert not any_left() and not any(m.get(condition.WIRED) for m in bpy.data.materials)
