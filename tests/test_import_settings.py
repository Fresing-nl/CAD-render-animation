"""Import settings (task 0340): painted, bare and partly painted parts come in the way the CAD program shows them, and
the settings window's choices reach the import, the model update and the Welds switch.

The model is ``tests/data/test_painted.step`` (``tools/make_test_painted.py``: what Inventor 2027 writes, made-up
shapes). Scripted imports never open the window and use the defaults (Keep CAD paint)."""

import os
import types

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, faces, import_settings as IS, logic, weld_cad  # noqa: E402
from fresing_render.core import import_options as IO  # noqa: E402

HERE = os.path.dirname(__file__)
PAINTED = os.path.join(HERE, "data", "test_painted.step")
WELDMENT = os.path.join(HERE, "data", "test_weldment_cad_inventor.step")
ORANGE, STEEL, BLUE, GREY_PAINT, GREEN = "#DD7100", "#DFE0DB", "#2E5B8A", "#CBD0CC", "#4C6B3F"


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    IS.PENDING.clear()
    return bpy.context.scene


def imported(path=PAINTED, choices=None):
    sc = fresh()
    if choices is not None:
        IS.PENDING[IS.path_key(path)] = choices
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def parts(sc, name):
    return sorted((o for o in build.iter_parts(sc) if o.get(build.PROP_NAME) == name),
                  key=lambda o: o.get(build.PROP_UID, ""))


def group(sc, name, n=0):
    return parts(sc, name)[n].get(build.PROP_GROUP)


def face_groups(sc, name, n=0):
    import json
    return json.loads(parts(sc, name)[n].get(faces.PROP_GROUPS, "[]") or "[]")


def material_of(sc, group_name):
    g = sc.fresing.groups[group_name]
    return g.material, g.color


def root_of(sc):
    (root,) = build.model_roots(sc)
    return root


# ---- the defaults (Keep CAD paint) -------------------------------------------------------------------------------------

def test_every_case_comes_in_as_the_cad_program_shows_it():
    sc = imported()
    assert group(sc, "BRACKET BARE") == "S355J2"                         # bare: the material
    assert material_of(sc, "S355J2")[0] == "steel_plate"                  # task 0287: bare plate, no tool marks
    assert group(sc, "BRACKET PAINTED") == "Colour #DD7100"              # every face painted: a painted part
    assert face_groups(sc, "BRACKET PAINTED") == ["Colour #DD7100"]
    assert group(sc, "BRACKET HALF") == "S355J2"                         # its flat faces painted, the rest bare
    assert face_groups(sc, "BRACKET HALF") == ["Colour #DD7100"]
    assert group(sc, "BRACKET WHOLE") == "Colour #DD7100"                # painted as a whole part (the old bug)
    assert group(sc, "BRACKET MACHINED") == "Colour #DD7100"
    assert face_groups(sc, "BRACKET MACHINED") == ["Machined steel parts"]   # its bore bare (machined: task 0287)
    assert group(sc, "BRACKET BARE", 1) == "Colour #2E5B8A"              # painted in the assembly
    assert group(sc, "COVER GREY") == "Colour #CBD0CC"                   # a grey paint stays paint
    assert material_of(sc, "Colour #DD7100") == ("paint_satin", ORANGE)
    assert material_of(sc, "Colour #CBD0CC") == ("paint_satin", GREY_PAINT)
    assert material_of(sc, group(sc, "PIN STAINLESS"))[0].startswith("stainless")   # its own colour: bare
    assert group(sc, "CAP").endswith("#1A1A1A")                          # colour only: as before


def test_the_settings_are_stored_explicitly():
    sc = imported()
    st = IS.settings(root_of(sc))
    assert st is not None and st.finish == "PAINT" and st.paint_look == "paint_satin" and st.welds
    rows = {r.name: r.choice for r in st.rows}
    assert rows == {ORANGE: "PAINT", STEEL: "MATERIAL", "#1A1A1A": "PAINT", BLUE: "PAINT", "#CBCBCB": "MATERIAL",
                    GREY_PAINT: "PAINT"}


def test_the_scan_names_the_material_under_a_colour_set_in_the_assembly():
    from fresing_render.importer import step_meta
    scan = step_meta.scan(PAINTED)
    assert scan["occurrences"] == {BLUE: 1} and scan["occurrence_materials"] == {BLUE: {"S355J2": 1}}
    (blue,) = [r for r in IO.rows_from_scan(scan) if r.hex == BLUE]
    assert blue.materials == ["S355J2"]


def test_scan_and_import_agree():
    """The window's rows (a scan of the file) give the same colours and defaults as the import works out."""
    from fresing_render.importer import step_meta
    scan = {r.hex: r.default for r in IO.rows_from_scan(step_meta.scan(PAINTED))}
    sc = imported()
    cache = {r.hex: r.default for r in IS.rows_for_cache(root_of(sc)["fr_cache"])}
    assert scan == cache


def test_a_part_types_group_keeps_its_own_look():
    """Found by comparing every test model before and after: a coloured part with no CAD material that a part-type
    rule sorts ("Casters & wheels #9EA3A8") keeps its part type's look (plastic), not the Paint look."""
    sc = imported(os.path.join(HERE, "data", "test_crane_a.step"))
    g = next(g for g in sc.fresing.groups if g.name.startswith("Casters & wheels"))
    assert g.material == "plastic_matte", g.material


def _cast_iron_file(path):
    """Two cast-iron housings painted in one colour, a cast-iron and a steel part sharing another (made up)."""
    pytest.importorskip("OCP")
    import importlib.util
    spec = importlib.util.spec_from_file_location("mtp", os.path.join(HERE, "..", "tools", "make_test_painted.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    housing = (m.bracket(), "HOUSING", (78, 87, 84), "EN-GJL-250", None)          # RAL 7012-ish on cast iron
    m.write(path, [housing, housing, (m.bracket(), "BASE", (107, 112, 115), "EN-GJL-250", None),
                   (m.bracket(), "PLATE", (107, 112, 115), "S355J2", None)])
    return path


def _maker():
    pytest.importorskip("OCP")
    import importlib.util
    spec = importlib.util.spec_from_file_location("mtp", os.path.join(HERE, "..", "tools", "make_test_painted.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_a_painted_weldment_comes_in_in_one_look(tmp_path):
    """The order the owner agreed: CAD paint before the part types for a part with a material – the short post tube of
    a painted weldment is paint like the rest, not a ground shaft (0328 row 20)."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    m = _maker()
    tube = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0, 0, 1)), 21.0, 80.0).Shape()
    plate = BRepPrimAPI_MakeBox(gp_Pnt(-60.0, -40.0, 0.0), 120.0, 80.0, 10.0).Shape()
    path = str(tmp_path / "weldment.step")
    m.write(path, [(tube, "POST", m.ORANGE, "S355J2", None), (plate, "BASE PLATE", m.ORANGE, "S355J2", None),
                   (m.bracket(), "BRACKET", m.ORANGE, "S355J2", None)])
    sc = imported(path)
    assert {group(sc, n) for n in ("POST", "BASE PLATE", "BRACKET")} == {"Colour #DD7100"}


def test_a_colour_whose_parts_are_all_cast_iron_gets_painted_cast_iron(tmp_path):
    path = _cast_iron_file(str(tmp_path / "cast.step"))
    sc = imported(path)
    assert material_of(sc, "Colour #4E5754")[0] == "cast_iron_painted"       # both housings cast iron
    assert material_of(sc, "Colour #6B7073")[0] == "paint_satin"             # cast iron and steel: the Paint look
    sc = imported(path, choices={"finish": "PAINT", "paint_look": "paint_gloss", "welds": True, "rows": {}})
    assert material_of(sc, "Colour #4E5754")[0] == "paint_gloss"             # a Paint look picked: it wins


def test_the_window_shows_the_cast_iron_look(tmp_path):
    path = _cast_iron_file(str(tmp_path / "cast.step"))
    fresh()
    op = types.SimpleNamespace(filepath=path, update_root="", again="", finish="PAINT", paint_look="paint_satin",
                               welds=True)
    IS.start(bpy.context, op)
    rows = {r.name: r.all_cast for r in bpy.context.window_manager.fresing_import_rows}
    IS.stop()
    assert rows == {"#4E5754": True, "#6B7073": False}


# ---- choices ------------------------------------------------------------------------------------------------------------

def test_cad_material_only():
    sc = imported(choices={"finish": "MATERIAL", "paint_look": "paint_satin", "welds": True, "rows": {}})
    for name in ("BRACKET BARE", "BRACKET PAINTED", "BRACKET HALF", "BRACKET WHOLE"):
        assert group(sc, name) == "S355J2", name
    assert group(sc, "BRACKET MACHINED") == "Machined steel parts"       # task 0287: "machined" in its name
    assert group(sc, "BRACKET BARE", 1) == "S355J2"
    assert face_groups(sc, "BRACKET HALF") == ["S355J2"]                 # faces look like the part's material
    assert group(sc, "COVER GREY") == "Steel"
    assert group(sc, "CAP").endswith("#1A1A1A")                          # no material: it keeps its colour
    assert "Colour #DD7100" not in sc.fresing.groups or sc.fresing.groups["Colour #DD7100"].count == 0


def test_a_row_switched_and_looks_picked():
    rows = {ORANGE: ("MATERIAL", ""), STEEL: ("PAINT", "paint_gloss"), GREY_PAINT: ("MATERIAL", "builtin:galvanized")}
    sc = imported(choices={"finish": "PAINT", "paint_look": "powder_coat", "welds": True, "rows": rows})
    assert group(sc, "BRACKET WHOLE") == "S355J2"                        # orange said Material
    assert group(sc, "BRACKET HALF") == "Colour #DFE0DB"                 # its body: bare steel's colour, now Paint
    assert face_groups(sc, "BRACKET HALF") == ["S355J2"]                 # its orange faces: Material = the steel
    assert group(sc, "BRACKET BARE") == "Colour #DFE0DB"                 # bare steel said Paint, in gloss
    assert material_of(sc, "Colour #DFE0DB") == ("paint_gloss", STEEL)
    cover = group(sc, "COVER GREY")                                      # a material picked for its colour
    assert sc.fresing.groups[cover].material == "galvanized"
    assert material_of(sc, "Colour #2E5B8A") == ("powder_coat", BLUE)   # the window's Paint look on the paint rows


def test_the_window_values_reach_the_import():
    """Continue without a window (background): the operator imports at once with its values – also right after a
    window for another file was open (found by a test order: its file and rows were taken)."""
    fresh()
    op = types.SimpleNamespace(filepath=os.path.abspath(WELDMENT), update_root="", again="", finish="PAINT",
                               paint_look="paint_satin", welds=True)
    IS.start(bpy.context, op)                                            # another file's window, left open
    IS.stop()
    sc = bpy.context.scene
    path = os.path.abspath(PAINTED)
    assert bpy.ops.fresing.import_settings(filepath=path, finish="MATERIAL", quality="draft") == {"FINISHED"}
    assert group(sc, "BRACKET WHOLE") == "S355J2"
    assert IS.settings(root_of(sc)).finish == "MATERIAL"


def test_the_window_rows_from_a_scan():
    sc = fresh()
    op = types.SimpleNamespace(filepath=PAINTED, update_root="", again="", finish="PAINT", paint_look="paint_satin",
                               welds=True)
    IS.start(bpy.context, op)
    rows = {r.name: (r.choice, r.parts, r.faces) for r in bpy.context.window_manager.fresing_import_rows}
    assert rows[ORANGE] == ("PAINT", 2, 16) and rows[STEEL][0] == "MATERIAL" and rows[BLUE][0] == "PAINT"
    assert IS.STATE["parts"] == 9 and IS.STATE["welds_named"] == 0
    only = {r.name: r.colour_only for r in bpy.context.window_manager.fresing_import_rows}
    assert only["#1A1A1A"] and not only[BLUE]      # the cap has no material; the blue copy is S355J2 (Material works)
    words = {r.name: r.words for r in bpy.context.window_manager.fresing_import_rows}
    assert words[ORANGE] == "RAL 2000 Yellow orange" and words[STEEL] == "Light grey (bare steel)"
    assert all("#" not in w for w in words.values())
    i, it = next((i, r) for i, r in enumerate(bpy.context.window_manager.fresing_import_rows) if r.name == ORANGE)
    tip = IS.FRESING_OT_import_row_pick.description(bpy.context, types.SimpleNamespace(index=i))
    assert "RAL 2000 Yellow orange" in tip and ORANGE in tip and "2 parts and 16 faces" in tip   # the code: tooltip
    it.choice = "MATERIAL"
    data = IS.choices(types.SimpleNamespace(finish="PAINT", paint_look="paint_satin", welds=True), bpy.context)
    assert data["rows"] == {ORANGE: ("MATERIAL", "")}                    # only what the user changed
    IS.stop()


def _window(rows=None, picked=(), paint_look="paint_satin", changed=False, finish="PAINT"):
    """What the window hands to the import at Continue."""
    return {"finish": finish, "paint_look": paint_look, "welds": True, "rows": dict(rows or {}),
            "picked": list(picked), "paint_look_changed": changed}


def _update(sc, path=PAINTED, data=None):
    """Update to new revision… of the model with ``path`` (the same file is fine); ``data``: through the window."""
    if data is not None:
        IS.PENDING[IS.path_key(path)] = data
    assert bpy.ops.fresing.import_step(filepath=path, update_root=root_of(sc).name, quality="draft") == {"FINISHED"}


def test_a_model_update_keeps_a_look_set_in_3_looks():
    """Review 0340 finding 1: Continue in the update's window without a change gave the paint group its Paint look
    again – a look set in 3 Looks was lost."""
    sc = imported(choices=_window())
    g = sc.fresing.groups["Colour #DD7100"]
    g.material, g.color = "paint_gloss", "#FF0000"
    _update(sc, data=_window())
    g = sc.fresing.groups["Colour #DD7100"]
    assert (g.material, g.color) == ("paint_gloss", "#FF0000")
    _update(sc)                                                          # a scripted update too
    assert (sc.fresing.groups["Colour #DD7100"].material, sc.fresing.groups["Colour #DD7100"].color) == \
        ("paint_gloss", "#FF0000")


def test_a_look_picked_in_the_window_reaches_a_group_that_is_there():
    sc = imported()
    assert material_of(sc, "Colour #DD7100")[0] == "paint_satin"
    _update(sc, data=_window(rows={ORANGE: ("PAINT", "paint_gloss")}, picked=[ORANGE]))
    assert material_of(sc, "Colour #DD7100") == ("paint_gloss", ORANGE)
    _update(sc, data=_window(paint_look="powder_coat", changed=True, rows={ORANGE: ("PAINT", "paint_gloss")}))
    assert material_of(sc, "Colour #2E5B8A") == ("powder_coat", BLUE)   # the Paint look changed: its paint groups
    assert material_of(sc, "Colour #DD7100") == ("paint_gloss", ORANGE)  # … not a colour with its own look


def test_a_rule_sets_look_for_a_colour_group_wins():
    """Review 0340 finding 2: a company rule set's look for "Colour #DD7100" was overwritten by the Paint look."""
    from fresing_render.blender import rule_sets
    from fresing_render.core import rule_sets as RS, rules as R
    sc = fresh()
    rule_sets.set_saved(sc.fresing, RS.RuleSet("Company", rules=R.default_rules(),
                                               looks={"Colour #DD7100": ("powder_coat", "#DD7100")}))
    IS.PENDING[IS.path_key(PAINTED)] = _window()
    assert bpy.ops.fresing.import_step(filepath=PAINTED, quality="draft") == {"FINISHED"}
    assert material_of(sc, "Colour #DD7100") == ("powder_coat", ORANGE)


def test_two_colours_picking_one_coloured_material_stay_two_groups():
    """Review 0340 finding 5: both rows on "Plastic, matte" made one group in the last row's colour."""
    sc = imported(choices=_window(rows={ORANGE: ("MATERIAL", "builtin:plastic_matte"),
                                        BLUE: ("MATERIAL", "builtin:plastic_matte")}, picked=[ORANGE, BLUE]))
    orange, blue = group(sc, "BRACKET WHOLE"), group(sc, "BRACKET BARE", 1)
    assert orange != blue
    assert material_of(sc, orange) == ("plastic_matte", ORANGE) and material_of(sc, blue) == ("plastic_matte", BLUE)


def test_bare_steel_in_a_part_type_that_paints_its_colour_comes_in_as_steel(tmp_path):
    """Review 0340 finding 7: a bare S355J2 pipe (its material's own colour, Material) came in as light-grey paint in
    "Pipes #DFE0DB"; a painted one is paint."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    m = _maker()
    tube = lambda: BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0, 0, 1)), 30.0, 400.0).Shape()
    path = str(tmp_path / "pipes.step")
    m.write(path, [(tube(), "PIPE 1", m.STEEL, "S355J2", None), (tube(), "PIPE 2", m.ORANGE, "S355J2", None)])
    sc = imported(path)
    assert group(sc, "PIPE 1") == "S355J2" and material_of(sc, "S355J2")[0] == "steel_plate"
    assert group(sc, "PIPE 2") == "Colour #DD7100"


# ---- old projects -------------------------------------------------------------------------------------------------------

def test_a_model_without_settings_is_sorted_as_before():
    sc = imported()
    root = root_of(sc)
    root.fresing_import.stored = False
    logic.apply_rules(sc)
    assert group(sc, "BRACKET WHOLE") == "S355J2"                        # as every version before 0340 did
    assert group(sc, "BRACKET BARE", 1) == "S355J2"
    assert face_groups(sc, "BRACKET MACHINED") == ["Colour #DFE0DB"]


# ---- model update -------------------------------------------------------------------------------------------------------

def _revision_b(tmp_path):
    import subprocess
    import sys
    out = str(tmp_path / "test_painted_b.step")
    tool = os.path.join(HERE, "..", "tools", "make_test_painted.py")
    subprocess.run([sys.executable, tool, out, "--revision", "B"], check=True, capture_output=True)
    return out


def test_model_update_keeps_the_choices_and_names_new_colours(tmp_path):
    pytest.importorskip("OCP")
    sc = imported(choices={"finish": "PAINT", "paint_look": "paint_satin", "welds": True,
                           "rows": {GREY_PAINT: ("MATERIAL", "")}})
    assert group(sc, "COVER GREY") == "Steel"
    b = _revision_b(tmp_path)
    root = root_of(sc)
    assert bpy.ops.fresing.import_step(filepath=b, update_root=root.name, quality="draft") == {"FINISHED"}
    root = root_of(sc)
    st = IS.settings(root)
    rows = {r.name: r.choice for r in st.rows}
    assert rows[GREY_PAINT] == "MATERIAL"                                # the model's own choice stays
    assert rows[GREEN] == "PAINT"                                        # the new colour: the default
    assert group(sc, "COVER GREY") == "Steel" and group(sc, "GUARD") == "Colour #4C6B3F"
    notes = [n.text for n in sc.fresing.report_notes]
    assert any(n.startswith("New colour") and "Paint" in n and "#" not in n for n in notes), notes


def test_updating_a_model_from_before_keeps_it_as_before(tmp_path):
    pytest.importorskip("OCP")
    sc = imported()
    root_of(sc).fresing_import.stored = False
    logic.apply_rules(sc)
    b = _revision_b(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=b, update_root=root_of(sc).name, quality="draft") == {"FINISHED"}
    assert IS.settings(root_of(sc)) is None
    assert group(sc, "BRACKET WHOLE") == "S355J2"


# ---- welds --------------------------------------------------------------------------------------------------------------

def test_welds_off_leaves_the_weld_bodies_out():
    sc = imported(WELDMENT, choices={"finish": "PAINT", "paint_look": "paint_satin", "welds": False, "rows": {}})
    assert not IS.welds_on(root_of(sc))
    assert not list(weld_cad._cad_welds_of(sc, root_of(sc)))             # no welds made
    off = [o for o in sc.objects if o.get(IS.WELD_OFF)]
    assert off and all(o.get(build.PROP_EXCLUDED) for o in off)
    logic.restore_excluded(sc)                                           # Show all keeps them out
    assert all(o.get(build.PROP_EXCLUDED) for o in off)


def test_welds_on_by_default():
    sc = imported(WELDMENT)
    assert IS.welds_on(root_of(sc))
    assert "welds from the CAD file" in sc.fresing.last_message


@pytest.mark.parametrize("welds", [True, False])
def test_an_old_welds_notice_never_reaches_the_next_import(welds):
    """'6 welds from the CAD file', left by a model update with Welds on again (``welds_back``), came in the message of
    the next import of a model without welds (found when test_import_again.py ran after this file)."""
    weld_cad._NOTICE[0] = "6 welds from the CAD file (3 Looks > Welds)"
    sc = imported(PAINTED, choices={"finish": "PAINT", "paint_look": "paint_satin", "welds": welds, "rows": {}})
    assert "weld" not in sc.fresing.last_message and weld_cad.take_notice() == ""


def _cad_welds(sc):
    from fresing_render.blender import welds
    return [it for it in welds.items(sc) if it.from_cad]


def test_welds_switched_off_in_a_model_update():
    """Review 0340 finding 4: Welds off in the update's window left the old model's CAD welds in the list."""
    sc = imported(WELDMENT)
    assert len(_cad_welds(sc)) == 6
    data = _window()
    data["welds"] = False
    _update(sc, WELDMENT, data)
    assert not _cad_welds(sc)
    off = [o for o in sc.objects if o.get(IS.WELD_OFF)]
    assert off and all(o.get(build.PROP_EXCLUDED) for o in off)


def test_welds_switched_on_again_in_a_model_update():
    data = _window()
    data["welds"] = False
    sc = imported(WELDMENT, choices=data)
    assert not _cad_welds(sc)
    data = _window()
    data["welds"] = True
    _update(sc, WELDMENT, data)
    assert len(_cad_welds(sc)) == 6
    assert not [o for o in build.iter_parts(sc) if o.get(IS.WELD_OFF)]
