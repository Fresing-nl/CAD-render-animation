"""Task 0287: plain steel comes in as bare rolled plate (no tool marks), milled marks only on parts the app can tell are
machined, one look for one weldment's steel (hunt 0328 row 20), a distinct group for a part without a CAD colour (hunt
10 row 24), group colours in words (hunt 0328 row 18).

The first half is pure Python; the second imports the test models (Blender as a Python module)."""

import json
import os

import pytest

from fresing_render.core import cad_materials as C
from fresing_render.core import colour_words as W
from fresing_render.core import materials_lib as ML
from fresing_render.core import part_types as P
from fresing_render.core import part_types_data as D
from fresing_render.core import rules as R

HERE = os.path.dirname(__file__)


# ---- the look ----------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["Steel", "Steel, Mild", "Steel - Satin", "S235JR", "S355J2", "C45", "St37", "St 52",
                                  "42CrMo4", "Iron", "Stahl", "Staal"])
def test_plain_steel_names_come_in_as_bare_plate(name):
    assert C.lookup(name) == ("steel_plate", "")
    assert C.is_plain_steel(name)


@pytest.mark.parametrize("name,look", [("S355J2 machined", "steel_machined"), ("Milled steel", "steel_machined"),
                                       ("Stahl gefräst", "steel_machined"), ("Steel, turned", "steel_turned"),
                                       ("Steel ground", "steel_ground"), ("Steel polished", "steel_ground"),
                                       ("Cast iron", "cast_iron"), ("Stainless steel", "stainless_brushed"),
                                       ("Galvanized steel", "galvanized"), ("Aluminium 6061", "aluminium_machined")])
def test_finishes_and_other_metals_keep_their_looks(name, look):
    assert C.lookup(name)[0] == look
    assert not C.is_plain_steel(name)


def test_the_plate_look_has_no_tool_marks_and_a_number_at_the_end():
    spec = ML.MATERIALS["steel_plate"]
    assert "marks" not in spec and "finish" not in spec and not spec.get("needs_color")
    assert spec["metallic"] == 1.0 and 0.3 <= spec["roughness"] <= 0.45
    assert spec["variation"] and spec["bump"]                 # the soft, even grain: 3-D noise, no UVs, no seam
    assert ML.UIDS["steel_plate"] == 88                       # old projects keep their numbers (newer looks follow it)
    assert len(set(ML.UIDS.values())) == len(ML.UIDS)
    assert "steel_plate" in ML.RUST_BARE and ML.tags("steel_plate")[0] == "Steel"


def test_the_plate_look_renders_no_slower_than_machined_steel():
    from fresing_render.core import look_adjust as LA
    with open(LA.COSTS, encoding="utf-8") as fh:
        looks = json.load(fh)["looks"]
    assert looks["steel_plate"] <= 1.3 * looks["steel_machined"]


def test_the_plate_look_has_a_picker_picture():
    from fresing_render.core import material_files as F
    assert F.builtin("builtin:steel_plate").picture


def test_a_cut_plate_shows_machined_steel_and_steel_chips():
    from fresing_render.core import chips, machining
    assert machining.cut_look("steel_plate")[0] == "steel_machined"
    assert chips._MATERIAL_KEYS["steel_plate"] == "STEEL"


# ---- which parts keep the milled marks ------------------------------------------------------------------------------------

@pytest.mark.parametrize("name,cad,group", [
    ("BOOM SIDE PLATE", "S355J2", ""),                        # sorted by its CAD material: bare plate
    ("BRACKET", "Steel, Mild", ""),
    ("SHAFT", "C45", D.MACHINED_STEEL),                       # shafts, pins, spacers, blocks: machined
    ("PIVOT PIN", "Steel", D.MACHINED_STEEL),
    ("CLAMPING BLOCK", "S355J2", D.MACHINED_STEEL),
    ("KLEMBLOK", "S235JR", D.MACHINED_STEEL),
    ("BRACKET MACHINED", "S355J2", D.MACHINED_STEEL),
    ("SHAFT", "Steel, turned", ""),                           # a named finish keeps its own look
    ("SHAFT", "Aluminium 6061", ""),
])
def test_machined_only_where_the_app_can_tell(name, cad, group):
    assert P.classify(name, "", "", cad, "") == group


def test_steel_in_the_name():
    assert P.classify("SHAFT C45") == D.MACHINED_STEEL
    assert P.classify("PLATE S355") == "Steel parts" and P.look_for_group("Steel parts") == ("steel_plate", "")
    assert P.classify("SHAFT C45", color="#DD7100") == "Steel parts #DD7100"       # painted: as before
    assert R.default_material_for_group(D.MACHINED_STEEL) == ("steel_machined", "")
    assert R.default_material_for_group("Steel, Mild") == ("steel_plate", "")


# ---- row 20: one weldment, one look -------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", ["POST", "MAIN TUBE", "GUSSET", "FIN", "BASE PLATE", "BOX POST", "ROUND BAR"])
def test_the_pieces_of_a_weldment_are_sorted_alike(name):
    assert P.classify(name, "", "TEST.WELDMENT", "S355J2", "") == ""                 # its material decides
    assert P.classify(name, "", "Frame weldment", "", "#6B6E73") == ""               # its colour decides
    assert P.classify(name, "", "Lasconstructie 12", "", "") in ("Welded frames & structures", "")


def test_outside_a_weldment_the_part_types_stay():
    assert P.classify("POST") == "Shafts, pins & spacers"
    assert P.classify("BOOM.PIN", "", "BOOM.ASM") == "Shafts, pins & spacers"       # a boom is no weldment by name
    assert P.classify("BEARING", "", "TEST.WELDMENT") == "Bearings"                 # bought parts keep their type
    assert not P.in_weldment("", "MAIN ASSEMBLY") and P.in_weldment("", "Schweißbaugruppe Rahmen")


# ---- row 24: a part without a CAD colour --------------------------------------------------------------------------------

def test_a_part_without_a_cad_colour_gets_a_distinct_group():
    groups = ["Welded frames & structures #F9A800", "Welded frames & structures", "Covers & panels", "Colour #333333",
              "Shafts, pins & spacers"]
    out = R.no_colour_apart(groups)
    assert out[1] == "No CAD colour – Welded frames & structures" and not out[1].startswith("Welded frames")
    assert out[0] == groups[0] and out[2:] == groups[2:]       # no coloured twin: unchanged
    assert R.no_colour_apart(["Covers & panels"]) == ["Covers & panels"]
    assert R.default_material_for_group(out[1]) == ("paint_satin", "RAL 7035")


# ---- row 18: colours in words ------------------------------------------------------------------------------------------

def test_a_colour_group_reads_in_words():
    assert W.group_label("Colour #333333") == "Colour #333333 (RAL 9004 Signal black)"
    assert W.group_label("Welded frames & structures #F9A800").endswith("(RAL 1003 Signal yellow)")
    assert W.group_label("Steel, Mild") == "Steel, Mild"


# ---- the real import -----------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def addon():
    import addon_utils
    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _import(path, tmp):
    import addon_utils
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp)
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    return sc


def _groups(sc):
    from fresing_render.blender import build
    return {ob.get(build.PROP_NAME, ""): ob.get(build.PROP_GROUP, "") for ob in build.iter_parts(sc)}


def _maker():
    pytest.importorskip("OCP")
    import importlib.util
    spec = importlib.util.spec_from_file_location("mtp", os.path.join(HERE, "..", "tools", "make_test_painted.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_a_bare_steel_weldment_comes_in_as_one_plate_look(addon, tmp_path):
    """Hunt 0328 row 20 for bare steel (0340 fixed painted weldments): the post tube, the plate and the gusset of a
    weldment in Inventor's bare S355J2 colour – one group, the plate look; a shaft next to it keeps its marks."""
    from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox, BRepPrimAPI_MakeCylinder
    from OCP.gp import gp_Ax2, gp_Dir, gp_Pnt
    m = _maker()
    tube = BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(0.0, 0.0, 0.0), gp_Dir(0, 0, 1)), 21.0, 80.0).Shape()
    plate = BRepPrimAPI_MakeBox(gp_Pnt(-60.0, -40.0, 0.0), 120.0, 80.0, 10.0).Shape()
    path = str(tmp_path / "bare_weldment.step")
    m.write(path, [(tube, "POST", m.STEEL, "S355J2", None), (plate, "BASE PLATE", m.STEEL, "S355J2", None),
                   (m.bracket(), "GUSSET", m.STEEL, "S355J2", None)], name="FRAME WELDMENT")
    sc = _import(path, tmp_path)
    by = _groups(sc)
    assert {by[n] for n in ("POST", "BASE PLATE", "GUSSET")} == {"S355J2"}
    assert sc.fresing.groups["S355J2"].material == "steel_plate"


def test_the_painted_test_file(addon, tmp_path):
    sc = _import(os.path.join(HERE, "data", "test_painted.step"), tmp_path)
    s = sc.fresing
    assert s.groups["S355J2"].material == "steel_plate"                 # bare S355J2: plate, no tool marks
    assert s.groups[D.MACHINED_STEEL].material == "steel_machined"      # BRACKET MACHINED's bare bore: milled marks
    # an older project keeps its look: a group that has another look already is never changed by sorting again
    s.groups["S355J2"].material = "steel_machined"
    from fresing_render.blender import logic
    logic.apply_rules(sc)
    assert s.groups["S355J2"].material == "steel_machined"


def test_the_invented_weldment_has_one_group_for_its_steel(addon, tmp_path):
    sc = _import(os.path.join(HERE, "data", "test_weldment.step"), tmp_path)
    by = _groups(sc)
    assert len({by[n] for n in ("FIN", "GUSSET", "POST", "MAIN TUBE", "BRANCH")}) == 1


def test_the_crane_lamp_without_a_colour_and_the_tours_names(addon, tmp_path):
    from fresing_render.blender import tour
    sc = _import(os.path.join(HERE, "data", "test_crane_b.step"), tmp_path)
    by = _groups(sc)
    assert by["BOOM.LAMP"] == "No CAD colour – Welded frames & structures"
    assert by["BOOM"] == tour.YELLOW == "Welded frames & structures #F9A800"      # the tour's name is kept
    names = [g.name for g in sc.fresing.groups]
    assert next(n for n in names if n.startswith("Welded frames")) == tour.YELLOW
