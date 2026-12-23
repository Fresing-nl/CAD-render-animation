"""Task 0785: looks from words, without AI. The word table (``core/look_words``) in English, Dutch and German, and the
two places that use it: the "Describe the looks" line of 3 Looks and the line in the import settings window."""

import json
import os

import pytest

from fresing_render.core import look_words as L

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")
SENTENCE = {
    "en": "frame RAL 5010, cylinders chrome, guards RAL 1023, gratings galvanised",
    "nl": "frame RAL 5010, cilinders verchroomd, beschermkappen RAL 1023, roosters verzinkt",
    "de": "Rahmen RAL 5010, Zylinder verchromt, Schutzhauben RAL 1023, Gitterroste verzinkt",
}
MACHINE = [("MAIN FRAME", ""), ("HYDRAULIC CYLINDER.ROD", ""), ("HYDRAULIC CYLINDER.BARREL", ""),
           ("MOTOR GUARD", ""), ("GRATING 30x3", ""), ("Rooster 1000x800", ""), ("ISO 4017 M16 x 50", ""),
           ("BOOM", "BOOM.ASM"), ("BOOM.PIN", "BOOM.ASM"), ("Part47", "FRAME.ASM")]


def parts(rows=MACHINE, colour=""):
    return [L.Part(n, n, a, "", colour) for n, a in rows]


def said(text, rows=MACHINE):
    got = L.plan(text, parts(rows))
    return {k: (ln.material, ln.colour) for ln in got.lines for k in ln.keys}, got.problems


@pytest.mark.parametrize("lang", SENTENCE)
def test_the_example_sentence_in_three_languages(lang):
    got, problems = said(SENTENCE[lang])
    assert got == {"MAIN FRAME": ("", "RAL 5010"), "Part47": ("", "RAL 5010"),
                   "BOOM": ("", "RAL 5010"),          # the app knows a boom as a welded frame
                   "HYDRAULIC CYLINDER.ROD": ("chrome", ""), "HYDRAULIC CYLINDER.BARREL": ("chrome", ""),
                   "MOTOR GUARD": ("", "RAL 1023"), "GRATING 30x3": ("galvanized", ""),
                   "Rooster 1000x800": ("galvanized", "")}
    assert problems == []


def test_a_part_word_nothing_answers_to_is_said():
    got, problems = said("guards RAL 1023, sails white", [("BASE", "")])
    assert got == {}
    assert len(problems) == 2 and all("no part is called that" in p for p in problems)


@pytest.mark.parametrize("text, words", [
    ("everything shiny grey", "nothing of this piece"),
    ("boom", "no colour or material"),
    ("yellow", "which parts"),
    ("RAL 9999 boom", "not a RAL"),
    ("stainless boom black", "its own colour"),
    ("shiny boom red", "not understood: shiny"),
])
def test_what_is_not_certain_is_said(text, words):
    _got, problems = said(text)
    assert any(words in p for p in problems), problems


def test_two_looks_joined_by_and_are_two_pieces():
    got, problems = said("yellow boom and black guards")
    assert got["BOOM"] == ("", "RAL 1023") and got["MOTOR GUARD"] == ("", "RAL 9005") and problems == []


def test_one_look_for_two_part_words():
    got, _ = said("RAL 1003 boom and guards")
    assert got["BOOM"] == got["MOTOR GUARD"] == ("", "RAL 1003")
    assert "BOOM.PIN" not in got                       # a pin is not the boom


def test_bolts_only_when_named_and_rods_stay_chrome_under_a_colour():
    got, problems = said("everything black")
    assert "ISO 4017 M16 x 50" not in got and "HYDRAULIC CYLINDER.ROD" not in got
    assert any("piston rods are left" in p for p in problems)
    got, _ = said("bolts galvanised")
    assert got == {"ISO 4017 M16 x 50": ("galvanized", "")}
    got, problems = said("cylinder rods chrome, cylinders black")
    assert got["HYDRAULIC CYLINDER.ROD"] == ("chrome", "")
    assert got["HYDRAULIC CYLINDER.BARREL"] == ("", "RAL 9005") and problems == []


def test_a_cylinders_pins_bushings_and_mounts_are_not_the_cylinder():
    rows = [("PIN OF MAIN CYLINDER", ""), ("BUSHING 3 OF MAIN CYLINDER", ""), ("MAIN CYLINDER MOUNT", ""),
            ("BARREL OF MAIN CYLINDER", ""), ("ROD OF MAIN CYLINDER", "")]
    got, _ = said("cylinders chrome", rows)
    assert set(got) == {"BARREL OF MAIN CYLINDER", "ROD OF MAIN CYLINDER"}


def test_the_cad_paint_picks_the_parts():
    rows = [L.Part("a", "Part1", colour="#2874B2"), L.Part("b", "Part2", colour="#C1121C")]
    got = L.plan("blue parts stainless", rows)
    assert [ln.keys for ln in got.lines] == [["a"]] and got.problems == []


def test_parts_matched_by_their_sub_assembly_are_counted():
    got = L.plan("frame RAL 5010", parts([("Part47", "FRAME.ASM"), ("MAIN FRAME", "")]))
    assert got.lines[0].by_assembly == 1


def test_a_colour_keeps_a_plastic_plastic_and_a_material_keeps_the_colour():
    line = L.Line("x", [], "", "RAL 5010")
    assert L.merge(line, "plastic_matte", "#000000") == ("plastic_matte", "RAL 5010")
    assert L.merge(line, "steel_plate", "") == ("paint_satin", "RAL 5010")
    assert L.merge(L.Line("x", [], "powder_coat"), "paint_satin", "RAL 1023") == ("powder_coat", "RAL 1023")
    assert L.merge(L.Line("x", [], "chrome"), "paint_satin", "RAL 1023") == ("chrome", "")


# ---- task 0835g: whole names, words that leave out, the last word --------------------------------------------------------

BIG = ["MAIN FRAME", "WINDOW FRAME", "BOOM", "BOOM COVER", "MOTOR", "MOTOR GUARD", "GEARBOX COVER", "WHEEL", "WHEEL NUT",
       "ADJUSTABLE FOOT", "COVER LEFT", "LADDER LEFT", "HYDRAULIC CYLINDER.BARREL", "HYDRAULIC CYLINDER.ROD",
       "PIN OF CYLINDER", "BASE", "HOSE", "HOSE REEL", "TABLE", "ISO 4017 M16 x 50", "LINEAR RAIL", "HANDRAIL"]
COVERS = {"BOOM COVER", "GEARBOX COVER", "COVER LEFT"}
with open(os.path.join(HERE, "data", "look_sentences.json"), encoding="utf-8") as _fh:
    WRITTEN = json.load(_fh)                            # by an agent that did not see the code


def painted(text, rows=BIG):
    got = L.plan(text, [L.Part(n, n) for n in rows])
    return {k: ln.material or ln.colour for ln in got.lines for k in ln.keys}, got


def test_there_are_sixty_sentences_in_three_languages():
    assert [sum(r["lang"] == lang for r in WRITTEN) for lang in ("en", "nl", "de")] == [20, 20, 20]


@pytest.mark.parametrize("row", WRITTEN, ids=lambda r: r["text"])
def test_the_sixty_sentences(row):
    got, plan = painted(row["text"])
    assert {k: got.get(k) for k in row["paint"]} == row["paint"], plan.problems
    assert not set(row["never"]) & set(got)
    if "asks" in row:
        assert bool([p for p in plan.problems if "piston rods" not in p]) == row["asks"], plan.problems


@pytest.mark.parametrize("text, takes", [
    ("window frames black", {"WINDOW FRAME"}), ("boom cover red", {"BOOM COVER"}),
    ("cover of the boom red", {"BOOM COVER"}), ("motor guard RAL 1023", {"MOTOR GUARD"}),
    ("wheel nuts black", {"WHEEL NUT"}), ("cylinder pins black", {"PIN OF CYLINDER"}),
    ("cover left yellow", {"COVER LEFT"}), ("hose reel grey", {"HOSE REEL"}), ("tables yellow", {"TABLE"}),
    ("don't paint the covers red", set()), ("don\u2019t paint the covers red", set()),
    ("never paint the covers red", set()), ("leave the boom black", set()), ("covers unpainted", set()),
    ("don't paint everything red", set()), ("everything shiny grey", set()), ("everything grey, not the flurb", set()),
    ("covers red and not the boom cover", COVERS - {"BOOM COVER"}), ("covers red, not blue", COVERS),
    ("don't paint the covers, boom cover red", {"BOOM COVER"}), ("all parts of the boom blue", {"BOOM"}),
    ("covers blue, don't paint the covers red", COVERS),
])
def test_exactly_these_parts(text, takes):
    assert set(painted(text)[0]) == takes


@pytest.mark.parametrize("text, left", [
    ("everything grey excluding the boom", {"BOOM"}), ("alles grijs op de giek na", {"BOOM"}),
    ("alles grau bis auf boom", {"BOOM"}), ("all but the boom grey", {"BOOM"}),
    ("everything grey, except the boom, the covers and the motor", {"BOOM", "MOTOR"} | COVERS),
    ("everything except the boom, the covers and the motor grey", {"BOOM", "MOTOR"} | COVERS),
    ("apart from the boom and the covers everything is grey", {"BOOM"} | COVERS),
    ("leave the boom as it is, everything else grey", {"BOOM"}), ("all parts grey", set()),
    ("die Abdeckungen bleiben wie sie sind, alles grau", COVERS),
])
def test_everything_but_these(text, left):
    whole = set(painted("everything grey")[0])
    got, plan = painted(text)
    assert set(got) == whole - left
    assert bool(plan.notes) == bool(left)               # what is left out is listed


def test_the_order_of_the_pieces_does_not_matter():
    a, b = painted("guards yellow, motors blue")[0], painted("motors blue, guards yellow")[0]
    assert a == b == {"MOTOR GUARD": "RAL 1023", "MOTOR": "RAL 5010"}


def test_a_name_no_part_has_is_taken_apart_and_said():
    got, plan = painted("wheel nuts black", [n for n in BIG if n != "WHEEL NUT"])
    assert "WHEEL" in got and plan.problems == ['no part is called "wheel nuts" – taken as wheel and nuts']
    got, plan = painted("motors blue", ["MOTOR GUARD"])
    assert got == {} and "MOTOR GUARD is something else" in plan.problems[0]


def test_a_later_look_beats_an_exception_of_another_piece():
    got, plan = painted("boom yellow, everything grey, except the boom")
    assert got["BOOM"] == "RAL 1023" and got["BASE"] == "RAL 7037" and plan.notes == []


# ---- task 0852k: rails, bare steel, the cabinet, the spindle (report 0830a, row 10) --------------------------------------

MILL = ["ENCLOSURE", "DOOR RAIL", "SLIDING DOOR", "SLIDING DOOR RIGHT", "CONTROL PANEL", "BED", "COLUMN", "SADDLE",
        "TABLE", "LINEAR RAIL X", "LINEAR RAIL Y", "LINEAR RAIL Z", "SPINDLE", "SPINDLE HOUSING", "SPINDLE MOTOR",
        "SERVO MOTOR X", "CHIP TRAY"]
with open(os.path.join(HERE, "data", "look_sentences_0852k.json"), encoding="utf-8") as _fh:
    CUSTOMER = json.load(_fh)


@pytest.mark.parametrize("row", CUSTOMER, ids=lambda r: r["text"])
def test_the_twenty_sentences(row):
    got, plan = painted(row["text"], MILL)
    assert len(CUSTOMER) == 20
    assert {k: got.get(k) for k in row["paint"]} == row["paint"], plan.problems
    assert not set(row["never"]) & set(got)
    assert bool(plan.problems) == row["asks"], plan.problems


def test_what_stands_in_or_stays_behind_is_said():
    said_ = {ln.subject: ln.says for ln in painted("cabinet grey, spindle chrome", MILL)[1].lines}
    assert said_["cabinet"] == "no part is called cabinet: taken as ENCLOSURE"
    assert said_["spindle"] == ("not taken along: SPINDLE HOUSING, SPINDLE MOTOR – write their names to paint them "
                                "too")
    plan = painted("everything grey except the cabinet", MILL)[1]
    assert plan.notes == ["cabinet (no part is called cabinet: taken as ENCLOSURE): 1 part left as it is"]


def test_a_cabinet_of_its_own_beats_the_enclosure():
    assert set(painted("cabinet grey", ["ENCLOSURE", "ELECTRICAL CABINET"])[0]) == {"ELECTRICAL CABINET"}


def test_without_a_part_called_spindle_the_others_are_taken_as_before():
    assert set(painted("spindle chrome", ["SPINDLE HOUSING", "SPINDLE MOTOR"])[0]) == {"SPINDLE HOUSING",
                                                                                      "SPINDLE MOTOR"}


@pytest.mark.parametrize("text, look", [
    ("frame galvanised steel", "galvanized"), ("frame stainless steel", "stainless_brushed"),
    ("frame steel blue", "RAL 5011"), ("frame bare stainless steel", "stainless_brushed"),
    ("frame steel", "steel_machined"), ("stalen frame rood", "RAL 3020"),
])
def test_steel_beside_another_look_is_not_a_look(text, look):
    got, plan = painted(text, ["MAIN FRAME"])
    assert got == {"MAIN FRAME": look} and plan.problems == []


def test_steel_at_the_end_is_its_own_piece_beside_another_look():
    got, _plan = painted("frame red and rails steel", ["MAIN FRAME", "LINEAR RAIL"])
    assert got == {"MAIN FRAME": "RAL 3020", "LINEAR RAIL": "steel_machined"}
    got, _plan = painted("steel frame and boom red", ["MAIN FRAME", "BOOM"])
    assert got == {"MAIN FRAME": "RAL 3020", "BOOM": "RAL 3020"}


# ---- in the app ---------------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    import addon_utils

    import fresing_render
    os.environ["FRESING_LOOK_WORDS_STORE"] = str(tmp_path_factory.mktemp("words") / "words.json")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    del os.environ["FRESING_LOOK_WORDS_STORE"]


def crane(words=None):
    import addon_utils

    from fresing_render.blender import import_settings as IS
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    IS.PENDING.clear()
    if words:
        IS.PENDING[IS.path_key(CRANE)] = dict(IS.defaults(), words=words)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    return bpy.context.scene


def look_of(scene, name):
    from fresing_render.blender import build
    ob = next(o for o in build.iter_parts(scene) if o.get(build.PROP_NAME) == name)
    g = scene.fresing.groups[ob[build.PROP_GROUP]]
    return g.material, g.color


def test_apply_in_3_looks_gives_the_parts_their_looks_and_keeps_them(app):
    from fresing_render.blender import logic, ops_looks_words as W
    scene = crane()
    before = look_of(scene, "BASE")
    wm = bpy.context.window_manager
    wm.fresing_look_words = "frame RAL 5010, cylinders chrome, gratings galvanised"
    assert W.STATE["text"] == wm.fresing_look_words and len(W.STATE["lines"]) == 2
    assert W.STATE["problems"] == ["gratings galvanised: no part is called that"]
    assert bpy.ops.fresing.looks_words_apply() == {"FINISHED"}
    assert look_of(scene, "BOOM") == ("paint_satin", "RAL 5010")
    assert look_of(scene, "PEDESTAL") == ("paint_satin", "RAL 5010")
    assert look_of(scene, "HYDRAULIC CYLINDER.ROD")[0] == "chrome"
    assert look_of(scene, "BASE") == before
    logic.apply_rules(scene)                            # a re-sort keeps them
    assert look_of(scene, "BOOM") == ("paint_satin", "RAL 5010")
    assert W.last_words().startswith("frame RAL 5010")
    wm.fresing_look_words = ""
    assert bpy.ops.fresing.looks_words_last() == {"FINISHED"}
    assert wm.fresing_look_words.startswith("frame RAL 5010")


def test_words_typed_at_the_import_reach_the_model(app):
    from fresing_render.blender import ops_looks_words as W
    scene = crane("boom and pedestal yellow, hoses black")
    assert look_of(scene, "BOOM") == ("paint_satin", "RAL 1023")
    assert "Looks from your words" in scene.fresing.last_message
    assert "hoses black: no part is called that" in scene.fresing.last_message
    assert W.take_notice() == ""


def test_what_is_left_out_is_listed_and_said_at_the_import(app):
    from fresing_render.blender import ops_looks_words as W
    scene = crane("everything yellow except the boom")
    assert look_of(scene, "PEDESTAL") == ("paint_satin", "RAL 1023")
    assert look_of(scene, "BOOM") != ("paint_satin", "RAL 1023")
    assert "Left out: boom: 1 part left as it is" in scene.fresing.last_message
    W.preview(scene, "don't paint the boom red")
    assert W.STATE["lines"] == [] and W.STATE["notes"] == ["boom: 1 part left as it is"]


def test_an_import_without_words_changes_nothing(app):
    scene = crane()
    assert "from your words" not in scene.fresing.last_message
