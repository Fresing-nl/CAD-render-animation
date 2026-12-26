"""Import settings (task 0340): the paint rule, the colour rows, the colour words and the STEP pre-scan – no Blender.

The STEP texts below copy what Autodesk Inventor 2027 writes (the owner's three test files, 30 Nov 2026: one part,
one solid, material S355J2, every style name empty; the paint on single faces, the solid keeps the material's colour)
with made-up shapes reduced to the entities the readers look at."""

import doctest
import os

import pytest

from fresing_render.core import colour_words as W
from fresing_render.core import import_options as IO
from fresing_render.importer import step_meta

HERE = os.path.dirname(__file__)
STEEL = "#DFE0DB"           # Inventor 2027, S355J2's own colour
ORANGE = "#DD7100"          # the owner's RAL 2000


def test_doctests():
    assert doctest.testmod(IO).failed == 0
    assert doctest.testmod(W).failed == 0


# ---- the rule ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("kw, want", [
    (dict(look="S355J2", colour=STEEL), IO.MATERIAL),                              # file 1: bare
    (dict(look="S355J2", colour=ORANGE), IO.PAINT),                                # a part painted as a whole
    (dict(look="S355J2", colour="#DEE0DA"), IO.MATERIAL),                          # one level off: still its own
    (dict(look="S355J2", colour="#DCE0DB"), IO.PAINT),                             # three levels off: not
    (dict(look="Steel", colour="#CBD0CC"), IO.PAINT),                              # RAL 7035 light grey paint
    (dict(look="Stainless Steel", colour="#CBCBCB"), IO.MATERIAL),                 # Autodesk stainless
    (dict(look="Aluminum 6061", colour="#F5F5F6"), IO.MATERIAL),
    (dict(look="Gray Iron", colour="#BFBDBB"), IO.MATERIAL),
    (dict(look="Brass, Soft Yellow", colour="#F3CB7C"), IO.MATERIAL),
    (dict(look="Copper", colour="#EDCEC3"), IO.MATERIAL),
    (dict(look="Copper", colour="#2E5B8A"), IO.PAINT),
    (dict(look="Steel - Satin", appearance="Steel - Satin", material="Steel", colour="#A0A0A0"), IO.MATERIAL),
    (dict(look="Steel - Satin", appearance="Steel - Satin", material="Steel", colour="#C00000"), IO.MATERIAL),
    (dict(look="Paint - Enamel Glossy (Red)", appearance="Paint - Enamel Glossy (Red)", material="Steel",
          colour="#C00000"), IO.PAINT),
    (dict(look="Steel", appearance="Orange", material="Steel", colour=ORANGE), IO.PAINT),   # a colour appearance
    (dict(look="ABS Plastic", colour="#1A1A1A"), IO.MATERIAL),                    # dyed: its own look in colour
    (dict(look="EPDM", colour="#272727"), IO.MATERIAL),                           # rubber
    (dict(look="Generic", colour="#1933B3"), IO.PAINT),                           # no material: colour only
    (dict(colour=ORANGE), IO.PAINT),                                               # AP203: colour only
    (dict(look="S355J2 RAL 7035", colour="#CBD0CC"), IO.PAINT),                   # a material named as a paint
    (dict(look="S355J2"), None),                                                   # no colour: nothing to decide
])
def test_part_default(kw, want):
    assert IO.part_default(**kw) == want


def test_face_default():
    assert IO.face_default(ORANGE, STEEL) == IO.PAINT                  # files 2 and 3
    assert IO.face_default(STEEL, ORANGE) == IO.MATERIAL               # a bare face on a painted part
    assert IO.face_default(ORANGE, ORANGE) is None                     # looks like its part
    assert IO.face_default("#DE7101", ORANGE) is None                  # within 1.5 levels: its part's colour
    assert IO.face_default(ORANGE, "") == IO.PAINT
    assert IO.face_default("#C0C0C0", STEEL, "Steel - Polished") == IO.MATERIAL
    assert IO.face_default("#C00000", STEEL, "Paint - Enamel Glossy (Red)") == IO.PAINT
    assert IO.face_default("", STEEL) is None


def test_decide():
    assert IO.decide("", IO.MATERIAL) == IO.MATERIAL
    assert IO.decide(IO.PAINT, IO.MATERIAL) == IO.PAINT                # the user's choice wins
    assert IO.decide(IO.PAINT, IO.PAINT, IO.FINISH_MATERIAL) == IO.MATERIAL    # CAD material only: every row
    assert IO.decide("junk", "") == IO.PAINT


def test_own_colour_table():
    """Every own colour is an exact hex, names its source, and no two are within twice the tolerance (each match is
    unambiguous); none is a RAL paint within the tolerance (a paint would be read as bare)."""
    from fresing_render.core import ral
    seen = []
    for hexv, metal, source in IO.OWN_COLOURS:
        assert hexv == IO.norm_hex(hexv) and metal and source
        assert all(not IO.same(hexv, o, 2 * IO.TOLERANCE) for o in seen), hexv
        seen.append(hexv)
        for code, name, rh in ral.RAL_CLASSIC:
            assert not IO.same(hexv, rh), (hexv, code)
    assert IO.own_colour("#DFE0DB")[0] == "steel"
    assert IO.own_colour("#CBD0CC") is None


def test_generic_rules():
    from fresing_render.core import rules as R
    targets = {r.target: IO.is_generic_rule(r.target, r.field) for r in R.default_rules()}
    assert targets["{cad_material}"] and targets["Colour {color}"]
    assert not targets["{part_type}"] and not targets["Fasteners stainless"]
    assert not IO.is_generic_rule("Demo: orange", "name")


def test_paint_group_is_todays_colour_group():
    from fresing_render.core import rules as R
    facts = R.facts_for("PLATE 1", color=ORANGE)
    colour_rule = next(r for r in R.default_rules() if r.target == "Colour {color}")
    assert IO.paint_group(ORANGE) == R.target_for(colour_rule, facts) == "Colour #DD7100"
    assert R.default_material_for_group(IO.paint_group(ORANGE)) == ("paint_satin", ORANGE)


def test_norm_hex():
    assert IO.norm_hex((0.8667, 0.4431, 0.0)) == ORANGE
    assert IO.norm_hex("#dd7100") == ORANGE
    assert IO.norm_hex("DD7100") == "" and IO.norm_hex(None) == ""


# ---- rows -------------------------------------------------------------------------------------------------------------

def _tree(parts, palettes=()):
    """A tree.json: ``parts`` = [(colour, material, appearance, mesh)], ``palettes`` = [[hex, ...] per mesh]."""
    nodes = [{"kind": "assembly", "name": "ASM", "mesh": -1}]
    for colour, material, appearance, mid in parts:
        nodes.append({"kind": "part", "name": "P", "mesh": mid, "color": colour, "material": appearance or material,
                      "material_name": material, "appearance": appearance})
    meshes = [{"palette": list(p)} for p in palettes] or [{"palette": []}]
    return {"nodes": nodes, "meshes": meshes}


def test_rows_from_tree_owner_files():
    """The owner's three files as the reader leaves them: the part's colour is the solid's (#DFE0DB)."""
    one = IO.rows_from_tree(_tree([(STEEL, "S355J2", "", 0)]))
    assert [(r.hex, r.parts, r.faces, r.default) for r in one] == [(STEEL, 1, 0, IO.MATERIAL)]
    assert "S355J2" in one[0].own or "Inventor" in one[0].own
    three = IO.rows_from_tree(_tree([(STEEL, "S355J2", "", 0)], [[ORANGE]]), face_counts={0: {ORANGE: 11}})
    assert {r.hex: (r.parts, r.faces, r.default) for r in three} == {STEEL: (1, 0, IO.MATERIAL),
                                                                     ORANGE: (0, 11, IO.PAINT)}


def test_rows_majority_and_tie():
    rows = IO.rows_from_tree(_tree([(ORANGE, "S355J2", "", 0)] * 3 + [(ORANGE, "ABS Plastic", "", 0)]))
    assert rows[0].default == IO.PAINT and rows[0].parts == 4
    rows = IO.rows_from_tree(_tree([(ORANGE, "S355J2", "", 0), (ORANGE, "ABS Plastic", "", 0)]))
    assert rows[0].default == IO.PAINT                              # a tie shows the colour
    rows = IO.rows_from_tree(_tree([(ORANGE, "ABS Plastic", "", 0)] * 2 + [(ORANGE, "S355J2", "", 0)]))
    assert rows[0].default == IO.MATERIAL


def test_rows_sorted_by_use():
    rows = IO.rows_from_tree(_tree([("#111111", "", "", 0)] + [("#222222", "", "", 0)] * 3))
    assert [r.hex for r in rows] == ["#222222", "#111111"]


def test_merge_keeps_choices_and_names_new_colours():
    rows = IO.rows_from_tree(_tree([(STEEL, "S355J2", "", 0), (ORANGE, "S355J2", "", 0), ("#13447C", "", "", 0)]))
    stored = {STEEL: (IO.PAINT, ""), "#DC7101": (IO.MATERIAL, "steel_ground")}      # ORANGE stored one level off
    rows, new = IO.merge(rows, stored)
    by = {r.hex: r for r in rows}
    assert by[STEEL].choice == IO.PAINT
    assert by[ORANGE].choice == IO.MATERIAL and by[ORANGE].look == "steel_ground"
    assert new == ["#13447C"] and by["#13447C"].choice == ""


# ---- colour words -----------------------------------------------------------------------------------------------------

def test_colour_words():
    assert W.words(ORANGE) == "RAL 2000 Yellow orange"         # ΔE 4.4 from the table's RAL 2000
    assert W.words("#13447C") == "RAL 5010 Gentian blue"
    assert W.words("#3A6EA5") == "Blue"                         # no RAL close: plain words
    assert W.plain("#FF0000") == W.plain("#C00000") == "Red"
    assert W.plain("#800000") == "Dark red"
    assert W.plain("#1A1A1A") == "Black" and W.plain("#FFFFFF") == "White"
    assert W.plain(STEEL) == "Light grey" and W.plain("#A0A0A0") == "Grey"
    assert W.plain("#673831") == "Brown"
    assert "#" not in W.words("#123456")                         # never a hex code in words


def test_colour_words_name_most_ral_colours_by_their_family():
    from fresing_render.core import ral
    family = {"1": "yellow", "2": "orange", "3": "red", "5": "blue", "6": "green", "7": "grey", "8": "brown"}
    hits = total = 0
    for code, _name, hexv in ral.RAL_CLASSIC:
        f = family.get(code[0])
        if f:
            total += 1
            hits += f in W.plain(hexv).lower() or (f == "red" and W.plain(hexv) == "Pink")
    assert hits / total > 0.75, (hits, total)


# ---- the pre-scan -----------------------------------------------------------------------------------------------------

def _inventor_like(face_colours: dict, body=STEEL, material="S355J2") -> str:
    """One part of one solid with three faces, as Inventor 2027 writes it; ``face_colours``: {face number: hex}."""
    def rgb(h):
        return ",".join(f"{int(h[i:i + 2], 16) / 255:.15g}" for i in (1, 3, 5))
    colours = sorted({body, *face_colours.values()})
    lines = ["ISO-10303-21;", "HEADER;", "FILE_NAME('x.stp','2026-11-25T12:50:59+01:00',('a'),(''),"
             "'ST-DEVELOPER v20.2','Autodesk Inventor 2027','');",
             "FILE_SCHEMA (('AUTOMOTIVE_DESIGN { 1 0 10303 214 3 1 1 }'));", "ENDSEC;", "DATA;"]
    styled = []
    for i, c in enumerate(colours):
        b = 500 + 10 * i
        lines += [f"#{b}=PRESENTATION_STYLE_ASSIGNMENT((#{b + 1}));", f"#{b + 1}=SURFACE_STYLE_USAGE(.BOTH.,#{b + 2});",
                  f"#{b + 2}=SURFACE_SIDE_STYLE('',(#{b + 3}));", f"#{b + 3}=SURFACE_STYLE_FILL_AREA(#{b + 4});",
                  f"#{b + 4}=FILL_AREA_STYLE('',(#{b + 5}));", f"#{b + 5}=FILL_AREA_STYLE_COLOUR('',#{b + 6});",
                  f"#{b + 6}=COLOUR_RGB('',{rgb(c)});"]
    style = {c: 500 + 10 * i for i, c in enumerate(colours)}
    for k, (face, c) in enumerate(sorted(face_colours.items())):
        styled.append(f"#{300 + k}=STYLED_ITEM('',(#{style[c]}),#{200 + face});")
    styled.append(f"#399=STYLED_ITEM('',(#{style[body]}),#13);")
    lines += [f"#10=MECHANICAL_DESIGN_GEOMETRIC_PRESENTATION_REPRESENTATION('',({','.join(s.split('=')[0] for s in styled)}),#99);",
              "#11=SHAPE_REPRESENTATION_RELATIONSHIP('SRR','None',#387,#12);",
              "#12=ADVANCED_BREP_SHAPE_REPRESENTATION('',(#13),#99);",
              "#13=MANIFOLD_SOLID_BREP('Solid1',#14);",
              "#14=CLOSED_SHELL('',(#200,#201,#202));",
              "#200=ADVANCED_FACE('',(#1),#2,.T.);", "#201=ADVANCED_FACE('',(#1),#2,.T.);",
              "#202=ADVANCED_FACE('',(#1),#2,.F.);",
              f"#223=DESCRIPTIVE_REPRESENTATION_ITEM('{material}','{material}');",
              "#221=REPRESENTATION('material name',(#223),#99);",
              "#219=PROPERTY_DEFINITION_REPRESENTATION(#224,#221);",
              "#224=PROPERTY_DEFINITION('material property','material name',#378);",
              "#374=SHAPE_DEFINITION_REPRESENTATION(#375,#387);",
              "#375=PRODUCT_DEFINITION_SHAPE('',$,#378);",
              "#387=SHAPE_REPRESENTATION('',(#232),#99);",
              "#378=PRODUCT_DEFINITION('Part1','Part1',#379,#377);",
              "#379=PRODUCT_DEFINITION_FORMATION('',$,#384);",
              "#384=PRODUCT('Part1','Part1',$,(#383));"] + styled + ["ENDSEC;", "END-ISO-10303-21;"]
    return "\n".join(lines)


def test_scan_inventor_files():
    bare = step_meta.scan_text(_inventor_like({}))
    assert bare["system"] == "Autodesk Inventor 2027"
    (p,) = bare["parts"]
    assert (p["name"], p["count"], p["colour"], p["material"], p["faces"]) == ("Part1", 1, STEEL, "S355J2", {})
    painted = step_meta.scan_text(_inventor_like({0: ORANGE, 1: ORANGE, 2: ORANGE}))
    assert painted["parts"][0]["colour"] == STEEL and painted["parts"][0]["faces"] == {ORANGE: 3}
    partly = step_meta.scan_text(_inventor_like({0: ORANGE, 1: ORANGE}))
    assert partly["parts"][0]["faces"] == {ORANGE: 2}
    rows = {r.hex: r for r in IO.rows_from_scan(partly)}
    assert rows[STEEL].default == IO.MATERIAL and rows[ORANGE].default == IO.PAINT and rows[ORANGE].faces == 2


def test_scan_reads_files_without_names_that_read_skips(tmp_path):
    """A file with colours but no material and no style names (a supplier's export): the name reader skips it after a
    quick look, the scan still sees its colours."""
    text = "\n".join(line for line in _inventor_like({0: ORANGE}).splitlines()
                     if "material" not in line and "PROPERTY_DEFINITION_REPRESENTATION" not in line)
    assert step_meta._worth_reading(text.encode()) is False
    path = tmp_path / "nameless.step"
    path.write_text(text, encoding="latin-1")
    assert step_meta.read(str(path)) == {}
    (part,) = step_meta.scan(str(path))["parts"]
    assert part["colour"] == STEEL and part["faces"] == {ORANGE: 1} and part["material"] == ""


def test_scan_fusion_and_test_models():
    fusion = step_meta.scan(os.path.join(HERE, "data", "test_waycover_a.step"))
    assert fusion["system"].startswith("Autodesk Translation Framework")
    assert len(fusion["parts"]) == 6 and all(p["appearance"] == "Steel - Satin" for p in fusion["parts"])
    rows = IO.rows_from_scan(fusion)
    assert [(r.hex, r.parts, r.default) for r in rows] == [("#A0A0A0", 6, IO.MATERIAL)]
    crane = step_meta.scan(os.path.join(HERE, "data", "test_crane_a.step"))
    bolts = [p for p in crane["parts"] if p["name"].startswith("ISO 4762")]
    assert bolts and bolts[0]["count"] == 4                         # placed copies, not products


def test_scan_counts_placements_through_the_tree():
    """Two levels: a sub-assembly placed twice holds the part twice -> 4 copies."""
    text = """ISO-10303-21;
HEADER;
FILE_NAME('t','',(''),(''),'p','Some CAD','');
FILE_SCHEMA (('AUTOMOTIVE_DESIGN'));
ENDSEC;
DATA;
#1=PRODUCT('TOP','TOP',$,());
#2=PRODUCT_DEFINITION_FORMATION('',$,#1);
#3=PRODUCT_DEFINITION('d','d',#2,#99);
#11=PRODUCT('SUB','SUB',$,());
#12=PRODUCT_DEFINITION_FORMATION('',$,#11);
#13=PRODUCT_DEFINITION('d','d',#12,#99);
#21=PRODUCT('BOLT','BOLT',$,());
#22=PRODUCT_DEFINITION_FORMATION('',$,#21);
#23=PRODUCT_DEFINITION('d','d',#22,#99);
#31=NEXT_ASSEMBLY_USAGE_OCCURRENCE('1','','',#3,#13,$);
#32=NEXT_ASSEMBLY_USAGE_OCCURRENCE('2','','',#3,#13,$);
#33=NEXT_ASSEMBLY_USAGE_OCCURRENCE('3','','',#13,#23,$);
#34=NEXT_ASSEMBLY_USAGE_OCCURRENCE('4','','',#13,#23,$);
#40=PRODUCT_DEFINITION_SHAPE('',$,#23);
#41=SHAPE_DEFINITION_REPRESENTATION(#40,#42);
#42=SHAPE_REPRESENTATION('',(#43),#99);
#43=MANIFOLD_SOLID_BREP('',#44);
#50=STYLED_ITEM('',(#51),#43);
#51=PRESENTATION_STYLE_ASSIGNMENT((#52));
#52=SURFACE_STYLE_USAGE(.BOTH.,#53);
#53=SURFACE_SIDE_STYLE('',(#54));
#54=SURFACE_STYLE_FILL_AREA(#55);
#55=FILL_AREA_STYLE('',(#56));
#56=FILL_AREA_STYLE_COLOUR('',#57);
#57=DRAUGHTING_PRE_DEFINED_COLOUR('yellow');
ENDSEC;
END-ISO-10303-21;
"""
    out = step_meta.scan_text(text)
    assert out["system"] == "Some CAD"
    (bolt,) = [p for p in out["parts"] if p["name"] == "BOLT"]
    assert bolt["count"] == 4 and bolt["colour"] == "#FFFF00"
    assert not any(p["name"] in ("TOP", "SUB") for p in out["parts"])     # assemblies are not parts


def test_scan_occurrence_colour():
    """A colour set on an occurrence (OpenCascade writes an OVER_RIDING_STYLED_ITEM by context) moves that copy out
    of the body colour's count into its own row."""
    text = """ISO-10303-21;
HEADER;
FILE_NAME('t','',(''),(''),'p','Open CASCADE 8.0','Unknown');
FILE_SCHEMA (('AUTOMOTIVE_DESIGN'));
ENDSEC;
DATA;
#1=PRODUCT('ASM','ASM',$,());
#2=PRODUCT_DEFINITION_FORMATION('',$,#1);
#5=PRODUCT_DEFINITION('d','d',#2,#99);
#33=PRODUCT('Part1','Part1',$,());
#34=PRODUCT_DEFINITION_FORMATION('',$,#33);
#31=PRODUCT_DEFINITION('d','d',#34,#99);
#30=PRODUCT_DEFINITION_SHAPE('',$,#31);
#29=SHAPE_DEFINITION_REPRESENTATION(#30,#36);
#36=SHAPE_REPRESENTATION('',(#37),#99);
#37=MANIFOLD_SOLID_BREP('',#38);
#767=NEXT_ASSEMBLY_USAGE_OCCURRENCE('1','','',#5,#31,$);
#773=NEXT_ASSEMBLY_USAGE_OCCURRENCE('2','','',#5,#31,$);
#772=PRODUCT_DEFINITION_SHAPE('Placement','',#773);
#774=SHAPE_DEFINITION_REPRESENTATION(#772,#775);
#775=SHAPE_REPRESENTATION('',(#19),#99);
#792=STYLED_ITEM('color',(#793),#37);
#793=PRESENTATION_STYLE_ASSIGNMENT((#794));
#794=SURFACE_STYLE_USAGE(.BOTH.,#795);
#795=SURFACE_SIDE_STYLE('',(#796));
#796=SURFACE_STYLE_FILL_AREA(#797);
#797=FILL_AREA_STYLE('',(#798));
#798=FILL_AREA_STYLE_COLOUR('',#799);
#799=COLOUR_RGB('',0.874509794016,0.878431359152,0.858823514405);
#800=OVER_RIDING_STYLED_ITEM('overriding color',(#801),#37,#792);
#808=OVER_RIDING_STYLED_ITEM('overriding color',(#801),#37,#792);
#801=PRESENTATION_STYLE_BY_CONTEXT((#802),#775);
#802=SURFACE_STYLE_USAGE(.BOTH.,#803);
#803=SURFACE_SIDE_STYLE('',(#804));
#804=SURFACE_STYLE_FILL_AREA(#805);
#805=FILL_AREA_STYLE('',(#806));
#806=FILL_AREA_STYLE_COLOUR('',#807);
#807=COLOUR_RGB('',0.866666664203,0.443137255223,0.);
ENDSEC;
END-ISO-10303-21;
"""
    out = step_meta.scan_text(text)
    (part,) = out["parts"]
    assert part["copies"] == 2 and part["count"] == 1 and part["colour"] == STEEL
    assert out["occurrences"] == {ORANGE: 1}                         # the repeated override counts once
    rows = {r.hex: r for r in IO.rows_from_scan(out)}
    assert rows[ORANGE].default == IO.PAINT and rows[STEEL].default == IO.PAINT   # no material named: colour only


def test_scan_survives_a_damaged_file():
    out = step_meta.scan_text("ISO-10303-21;\nDATA;\n#1=STYLED_ITEM('',(#2),#3;\n#4=COLOUR_RGB('',1.,0.,0.);\n")
    assert out["parts"] == [] and out["occurrences"] == {}


def test_painted_cast_iron():
    """The rule the owner agreed (step 1): a colour whose parts are all cast iron looks like painted cast iron while
    the Paint look is left at its default; a Paint look picked in the window wins."""
    assert IO.is_cast_iron("EN-GJL-250") and IO.is_cast_iron("Cast Iron") and IO.is_cast_iron("GG25")
    assert not IO.is_cast_iron("S355J2") and not IO.is_cast_iron("") and not IO.is_cast_iron("Stainless Steel")
    assert IO.paint_look_for(True, "paint_satin") == "cast_iron_painted"
    assert IO.paint_look_for(True, "paint_gloss") == "paint_gloss"
    assert IO.paint_look_for(False, "paint_satin") == "paint_satin"
    scan = {"parts": [{"name": "A", "count": 2, "copies": 2, "colour": "#4E5754", "material": "EN-GJL-250"},
                      {"name": "B", "count": 1, "copies": 1, "colour": "#6B7073", "material": "EN-GJL-250"},
                      {"name": "C", "count": 1, "copies": 1, "colour": "#6B7073", "material": "S355J2"}]}
    rows = {r.hex: (r.cast, r.not_cast) for r in IO.rows_from_scan(scan)}
    assert rows == {"#4E5754": (1, 0), "#6B7073": (1, 1)}
