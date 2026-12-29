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


# ---- task 0881b: refusals over a list, whole names, steel, "cover", "but also" (review 0865b) ----------------------------

YARD = ["BOOM", "MAIN FRAME", "PEDESTAL", "SIDE COVER", "BOOM COVER", "ENGINE HATCH", "SKID", "BASE", "CABINET", "WINDOW",
        "DRIVE MOTOR", "GRATING 1", "HAND RAIL", "LINEAR RAIL", "SLIDING DOOR", "DOOR RAIL", "SPINDLE", "FUEL TANK", "WHEEL 1",
        "WHEEL 2", "HOOK", "MOTOR GUARD", "HOSE 1", "CAB DOOR", "ISO 4017 M16 x 50"]
FRAMES = {"MAIN FRAME", "SKID", "BOOM", "PEDESTAL"}      # the app knows a boom and a pedestal as welded frames
YELLOW, RED, GREY, BLUE = "RAL 1023", "RAL 3020", "RAL 7037", "RAL 5010"
with open(os.path.join(HERE, "data", "look_sentences_0881b.json"), encoding="utf-8") as _fh:
    REVIEW = json.load(_fh)                             # the review's 97 sentences, with what each paints


def everything_said(plan):
    return plan.problems + plan.notes + [ln.says for ln in plan.lines if ln.says]


@pytest.mark.parametrize("row", REVIEW, ids=lambda r: r["text"])
def test_the_sentences_of_the_review(row):
    got, plan = painted(row["text"], YARD)
    assert got == row["paint"], everything_said(plan)
    if row.get("more_than_the_review_meant") and row["text"] != "grey-blue boom":   # (RAL 5008 is "Grey blue")
        assert everything_said(plan)                    # never silently


@pytest.mark.parametrize("text, left", [
    ("don't paint the boom, pedestal and hook red", 3), ("don't paint the boom, pedestal, and hook red", 3),
    ("never paint the boom, the pedestal or the hook blue", 3), ("paint neither the boom nor the pedestal red", 2),
    ("verf de giek, haak en sokkel niet groen", 3), ("verf nooit de giek, de sokkel of de haak rood", 3),
    ("Schilder de giek, sokkel en haak niet rood", 3), ("Den Ausleger, den Sockel und den Haken nicht rot streichen", 3),
    ("Streiche nicht den Ausleger, den Sockel und den Haken rot", 3), ("don't cover the boom in yellow", 1),
])
def test_a_refusal_goes_for_its_whole_list(text, left):
    got, plan = painted(text, YARD)
    assert got == {} and plan.problems == []
    assert plan.notes[0].endswith("left as they are" if left > 1 else "left as it is") and f": {left} part" in plan.notes[0]


@pytest.mark.parametrize("text, paints, words", [
    ("don't paint the boom, pedestal and hook red, base blue", {"BASE": BLUE}, ""),
    ("don't paint the boom, paint the pedestal and hook red", {"PEDESTAL": RED, "HOOK": RED}, ""),
    ("don't paint the boom and pedestal, hook red", {"HOOK": RED}, ""),
    ("verf de giek niet, sokkel en haak rood", {"PEDESTAL": RED, "HOOK": RED}, ""),
    ("leave the boom as it is, pedestal and hook red", {"PEDESTAL": RED, "HOOK": RED}, ""),
    ("don't paint the gratings, hook red", {"HOOK": RED}, "a wish of its own"),
    ("don't paint the boom, the covers, hook red", {}, "not clear whether"),
    ("leave the boom, pedestal and hook red", {}, "not clear whether"),
])
def test_where_a_refusal_ends(text, paints, words):
    got, plan = painted(text, YARD)
    assert got == paints
    assert words in " ".join(everything_said(plan))


@pytest.mark.parametrize("names, text, paints", [
    (["SKID", "MAIN FRAME", "BOOM"], "skid yellow", {"SKID": YELLOW}),
    (["SKID 1", "SKID 2", "MAIN FRAME"], "skids yellow", {"SKID 1": YELLOW, "SKID 2": YELLOW}),
    (["MAIN FRAME", "SKID"], "skid yellow, frame grey", {"SKID": YELLOW, "MAIN FRAME": GREY}),
    (["HATCH", "SIDE COVER"], "hatch yellow", {"HATCH": YELLOW}), (["HOOD", "SIDE COVER"], "hood yellow", {"HOOD": YELLOW}),
    (["HOOD", "SIDE COVER"], "Haube gelb", {"HOOD": YELLOW}), (["HATCH", "SIDE COVER"], "luik geel", {"HATCH": YELLOW}),
    (["FRAME", "MAIN FRAME"], "frame yellow", {"FRAME": YELLOW}),
    (["FRAME", "MAIN FRAME"], "frames yellow", {"FRAME": YELLOW, "MAIN FRAME": YELLOW}),
    (["PEDESTAL", "MAIN FRAME"], "pedestal yellow", {"PEDESTAL": YELLOW}),
])
def test_a_whole_name_is_taken_alone(names, text, paints):
    assert painted(text, names)[0] == paints


def test_a_sub_assembly_of_that_name_is_taken_alone_and_no_name_is_as_before():
    rows = [("Part47", "SKID.ASM"), ("MAIN FRAME", "")]
    assert said("skid yellow", rows)[0] == {"Part47": ("", YELLOW)}
    got, plan = painted("skid yellow", ["MAIN FRAME", "BASE"])
    assert got == {"MAIN FRAME": YELLOW} and plan.lines[0].says == "no part is called skid: taken as MAIN FRAME"
    got, plan = painted("frame yellow", ["FRAME", "MAIN FRAME"])
    assert plan.lines[0].says == "not taken along: MAIN FRAME – write its name to paint it too"
    got, _plan = painted("everything grey except the skid", ["SKID", "MAIN FRAME", "BASE"])
    assert set(got) == {"MAIN FRAME", "BASE"}


@pytest.mark.parametrize("text, look", [
    ("steel frame, red", RED), ("steel frame red", RED), ("paint the steel frame blue", BLUE), ("paint the steel frame", None),
    ("the frame is steel, paint it blue", BLUE), ("verf het stalen frame", None), ("stalen frame, rood", RED),
    ("Stahlrahmen, rot", RED), ("streiche den Stahlrahmen", None), ("frame in bare steel", "steel_machined"),
    ("bare steel frame", "steel_machined"), ("frame blank staal", "steel_machined"),
    ("Rahmen blanker Stahl", "steel_machined"), ("make the frame steel", "steel_machined"),
])
def test_steel_in_front_of_a_part_says_which_part(text, look):
    got, plan = painted(text, ["MAIN FRAME"])
    assert got == ({"MAIN FRAME": look} if look else {})
    assert bool(plan.problems) == (look is None)


@pytest.mark.parametrize("text, paints", [
    ("cover the boom in yellow", {"BOOM": YELLOW}), ("please cover the boom with yellow paint", {"BOOM": YELLOW}),
    ("base blue and cover the boom in yellow", {"BASE": BLUE, "BOOM": YELLOW}), ("boom cover yellow", {"BOOM COVER": YELLOW}),
    ("cover the boom cover in yellow", {"BOOM COVER": YELLOW}), ("cover of the boom yellow", {"BOOM COVER": YELLOW}),
    ("bedek de giek met geel", {"BOOM": YELLOW}), ("decke den Ausleger mit gelb ab", {"BOOM": YELLOW}),
    ("den Ausleger gelb abdecken", {"BOOM": YELLOW}),
    ("frame and window grey", dict.fromkeys(FRAMES | {"WINDOW"}, GREY)), ("the window grey", {"WINDOW": GREY}),
    ("RAL 7040 window grey", {}), ("hook RAL 7040 window grey", {"HOOK": "RAL 7040"}), ("hook window grey", {"HOOK": "RAL 7040"}),
    ("hook in window grey", {"HOOK": "RAL 7040"}), ("window grey hook", {"HOOK": "RAL 7040"}),
    ("grey base coat", {}), ("hook with a grey base coat", {"HOOK": GREY}), ("giek met grijze grondlaag", {"BOOM": GREY}),
    ("Haken gelb mit grauer Grundierung", {"HOOK": YELLOW}), ("base grey", {"BASE": GREY}),
])
def test_words_that_are_a_part_and_something_else(text, paints):
    assert painted(text, YARD)[0] == paints


def test_window_grey_stays_the_colour_without_a_window():
    assert painted("boom and window grey", ["BOOM"])[0] == {"BOOM": "RAL 7040"}


@pytest.mark.parametrize("text", [
    "boom but also hook yellow", "boom yellow but also the hook", "boom yellow, but also the hook",
    "not only the boom but also the hook yellow", "giek maar ook haak geel", "giek geel, maar ook de haak",
    "niet alleen de giek maar ook de haak geel", "zowel de giek als de haak geel", "Ausleger aber auch Haken gelb",
    "nicht nur der Ausleger, sondern auch der Haken gelb", "sowohl der Ausleger als auch der Haken gelb",
    "boom yellow and the hook too",
])
def test_but_also_adds(text):
    got, plan = painted(text, YARD)
    assert got == {"BOOM": YELLOW, "HOOK": YELLOW} and plan.problems == plan.notes == []


@pytest.mark.parametrize("text", [
    "covers yellow but not the boom cover", "covers yellow but also not the boom cover", "covers yellow except the boom cover",
    "afdekkappen geel maar niet de boom cover", "Abdeckungen gelb, aber auch nicht die boom cover",
    "Abdeckungen gelb ausser boom cover",
])
def test_but_not_leaves_out(text):
    got, plan = painted(text, YARD)
    assert got == {"SIDE COVER": YELLOW, "ENGINE HATCH": YELLOW} and plan.notes == ["boom cover: 1 part left as it is"]


@pytest.mark.parametrize("text, words", [
    ("frame red", "taken for their kind: BOOM, PEDESTAL"), ("hood red", "no part is called hood: taken as"),
    ("base 5010", "5010 read as RAL 5010"), ("cab white", "no part is called just cab: taken as CAB DOOR"),
    ("steel hook, base red", "read as one list with one look"),
])
def test_a_guess_is_never_silent(text, words):
    assert any(words in s for s in everything_said(painted(text, YARD)[1]))


def test_a_number_in_a_name_is_no_colour():
    got, plan = painted("frame 5010", ["FRAME 5010"])
    assert got == {} and "no colour" in plan.problems[0]


def test_each_piece_keeps_its_own_look_beside_a_ral_code():
    got, _plan = painted("covers RAL 5010 and hook black", YARD)
    assert got["HOOK"] == "RAL 9005" and got["SIDE COVER"] == BLUE


def test_a_long_sentence_of_unknown_words_is_not_searched_for(monkeypatch):
    seen = []
    find = L._Reader.find
    monkeypatch.setattr(L._Reader, "find", lambda self, s: seen.append(s) or find(self, s))
    got, plan = painted("qx zy " * 50 + "red", YARD)     # (1,225 names to look for before: over 25 s)
    assert got == {} and plan.problems and len(seen) < 5


@pytest.mark.parametrize("text, names", [("réservoir red", ["RÉSERVOIR", "RESERVOIR"]),
                                         ("Träger rot", ["Träger", "Traeger"]),
                                         ("Tra\u0308ger rot", ["Träger", "Traeger"]),
                                         ("reservoir red", ["RESERVOIR", "RÉSERVOIR"])])
def test_exact_spelling_wins(text, names):
    got, plan = painted(text, names)
    assert got == {names[0]: "RAL 3020"} and not plan.problems


def test_no_exact_spelling_asks_before_painting():
    names = ["RÉSERVOIR", "RÈSERVOIR"]
    got, plan = painted("reservoir red", names)
    assert not got and all(n in " ".join(plan.problems) for n in names)


def test_accents_in_an_exception():
    names = ["RÉSERVOIR", "RÈSERVOIR"]
    got, plan = painted("everything red except réservoir", names)
    assert got == {"RÈSERVOIR": "RAL 3020"} and not plan.problems
    got, plan = painted("everything red except reservoir", names)
    assert not got and all(n in " ".join(plan.problems) for n in names)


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
