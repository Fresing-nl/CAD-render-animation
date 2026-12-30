"""Task 0859j: every kind of the parts library has a row in the guide, is found by Find and has a tour stop for its group –
a kind added later fails here until it has them. And "a bolt in every hole", the click the lesson teaches."""
import os
import re
import sys

import bpy  # noqa: I001 - addon_utils comes with it
import addon_utils
import pytest
from mathutils import Vector

ROOT = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
import parts_guide as PG  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import tour  # noqa: E402, F401 - before a set file
from fresing_render.blender import asset_sources, build, logic, ops_parts as O, parts as P, parts_put as PP, workspaces  # noqa: E402
from fresing_render.blender.lessons import parts as L  # noqa: E402
from fresing_render.blender.tour_sets import parts as tour_parts  # noqa: E402
from fresing_render.core import asset_picker as AP, parts as core  # noqa: E402

CRANE = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
KINDS = sorted(core.kinds())


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def test_the_table_in_the_guide_is_up_to_date():
    with open(PG.PAGE, encoding="utf-8") as fh:
        page = fh.read()
    assert PG.with_table(page) == page, "run: ~/venv/bin/python tools/parts_guide.py"


@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_has_a_guide_row_and_a_tour_stop(kind):
    k = core.get(kind)
    groups = [g for g in PG.GROUPS if k.set in g[2]]
    assert len(groups) == 1, f"the set {k.set!r} of {kind} is in no group of tools/parts_guide.py"
    assert f"| {k.label} |" in PG.table()
    _name, pic, sets = groups[0]
    stop = f"parts_{pic}"
    assert stop in tour_parts.GROUPS, f"no tour stop {stop}"
    assert any(core.get(n).set in sets for n in tour_parts.GROUPS[stop])
    assert os.path.isfile(os.path.join(ROOT, "docs", "img", f"{stop}.png"))


def test_find_in_the_window_finds_every_kind():
    items = {it.code: it for it in asset_sources.fresing_entries("part")}
    for kind in KINDS:
        k = core.get(kind)
        for word in (k.label, *k.words, *k.tries):
            assert AP.matches(items[kind], word), (kind, word)


@pytest.fixture()
def crane():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    workspaces.use_all(scene)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    screws = [o for o in scene.objects if str(o.get(build.PROP_NAME, "")).startswith("ISO 4762 M24")]
    assert len(screws) == 4
    logic.set_hidden_many(screws, True)
    bpy.context.view_layer.update()
    return scene


def test_a_click_in_one_hole_puts_a_bolt_in_every_hole(crane):
    scene = crane
    k = core.get("bolt_set")
    eye, at = L.HOLE_RAY
    sp = PP.under(scene, bpy.context.evaluated_depsgraph_get(), Vector(eye), Vector(at) - Vector(eye), "bolt_set", k.settle({}).s, 0.0)
    assert sp.how == "hole" and sp.words == "in the 4 holes of PEDESTAL", (sp.how, sp.words, sp.note)
    root = L.put(scene, "bolt_set", "", L.HOLE_RAY)
    s = P.settings(root)
    assert s["n"] == 4 and s["d"] == 24, s


@pytest.mark.parametrize("text, thread, nuts", [("M16", 16, "tapped"), ("washers", 24, "washers"), ("socket", 24, "tapped"),
                                                ("M30", 30, "tapped")])
def test_typed_bolts_at_the_foot(crane, text, thread, nuts):
    h = O.Hold(crane, "bolt_set")
    for c in text:
        h.type(c)
    h.take()
    eye, at = map(Vector, L.HOLE_RAY)
    h.aim(crane, bpy.context.evaluated_depsgraph_get(), eye, (at - eye).normalized())
    assert h.spot.s["d"] == thread and h.spot.s["nuts"] == nuts
    assert h.click()
    root, msg = O.put_down(bpy.context, h)
    assert P.settings(root)["d"] == thread
    fits = thread <= 24
    assert L._bolted(crane) == fits
    if not fits:
        for words in (" ".join(h.rows()), msg, L._why_hole(crane)):
            assert "30 mm" in words and "26 mm" in words
    else:
        assert not h.spot.note


def test_pipe_step_teaches_enter_before_line_and_both_lengths():
    words = next(step.say for step in L.PARTS.steps if step.done is L._piped)
    assert words.index("DN 100") < words.index("Enter") < words.index("L")
    assert words.index("2000") < words.index("1000")


@pytest.mark.parametrize("a,b", [(800, 800), (2000, 800), (800, 1000)])
def test_wrong_pipe_lengths_fail_lesson_and_tour(crane, a, b):
    # Without Enter, L joins the text and one click gives the stock 800 x 800 bend.
    root = L.put(crane, "pipe", "DN 100L", L.PIPE_RAYS[0])
    assert (P.settings(root)["a"], P.settings(root)["b"]) == (800, 800)
    if (a, b) != (800, 800):
        L._change(crane, root, dict(P.settings(root), a=a, b=b))
    assert not L._piped(crane)
    with pytest.raises(RuntimeError, match="2000.*1000"):
        tour_parts._pipes(crane, {"pipe": [root]})


def test_three_clicks_make_the_lesson_pipe(crane):
    h = O.Hold(crane, "pipe")
    for c in "DN 100":
        h.type(c)
    assert h.take() and h.type("L") and h.line
    for (eye, at), length in zip(L.PIPE_RAYS, ("", "2000", "1000")):
        for c in length:
            h.type(c)
        h.take()
        h.aim(crane, bpy.context.evaluated_depsgraph_get(), Vector(eye), (Vector(at) - Vector(eye)).normalized())
        assert h.click() == (length == "1000")
    root, _ = O.put_down(bpy.context, h)
    s = P.settings(root)
    assert (s["dn"], s["run"], s["a"], s["b"]) == (100, "bend", 2000, 1000)
    assert L._piped(crane)
    assert tour_parts._pipes(crane, {"pipe": [root]})


def guide_examples():
    with open(PG.PAGE, encoding="utf-8") as fh:
        table = fh.read().split(PG.START)[1].split(PG.END)[0]
    by_label = {core.get(kind).label: kind for kind in KINDS}
    for line in table.splitlines():
        if line.startswith("| ") and "`" in line:
            _, label, examples, _, _ = line.split("|")
            for text in re.findall(r"`([^`]+)`", examples):
                yield by_label[label.strip()], text


@pytest.mark.parametrize("kind,text", list(guide_examples()))
def test_type_guide_example_key_by_key(kind, text):
    h = O.Hold(bpy.context.scene, kind)
    expected = h.kind.read(text, h.base)
    line = h.line
    for char in text:
        assert h.type(char)
        assert h.turn == 0 and h.line == line
    assert h.typing == text and h.take()
    assert (h.base, h.note, h.anyway) == expected
    assert h.turn == 0 and h.line == line


def test_special_placements_are_in_the_table():
    assert "hole pattern" in PG.goes_on(core.get("bolt_set"))
    assert "shaft" in PG.goes_on(core.get("gearbox_line"))


@pytest.mark.parametrize("kind,char", [("angle", "L"), ("tube", "r"), ("twist_lock", "R")])
@pytest.mark.parametrize("pause", [True, False])
def test_one_letter_alone_still_works(kind, char, pause):
    h = O.Hold(bpy.context.scene, kind)
    assert h.type(char)
    h.typed_at -= O.TYPED + 0.1
    assert not h.rest() and h.typing == char
    if pause:
        h.typed_at -= O.DONE
        assert h.rest()
    else:
        assert h.take()
    assert not h.typing
    assert h.line == (kind == "angle")
    assert h.turn == {"L": 0, "r": 15, "R": 345}[char]


def test_angle_can_still_be_drawn_by_the_example_hand(crane):
    root = L.put(crane, "angle", "L 100 x 10 x 1200", *L.PIPE_RAYS[:2])
    s = P.settings(root)
    assert (s["a"], s["t"], s["length"]) == (100, 10, 2000)


@pytest.mark.parametrize("scale", [(1, 1, 2.2), (1, 2, 1)])
def test_1000i_bolts_fit_the_narrowest_width(crane, scale):
    plate = next(o for o in crane.objects if o.get(build.PROP_NAME) == "PEDESTAL" and o.type == "MESH")
    before = plate.matrix_world.inverted()
    plate.scale = [a * b for a, b in zip(plate.scale, scale)]
    bpy.context.view_layer.update()
    eye, at = [plate.matrix_world @ before @ Vector(p) for p in L.HOLE_RAY]
    bolt = PP.under(crane, bpy.context.evaluated_depsgraph_get(), eye, at - eye, "bolt", core.get("bolt").settle({}).s)
    assert bolt.how == "hole" and bolt.s["d"] == 24
    hand = O.Hold(crane, "bolt_set")
    for c in "M30":
        hand.type(c)
    hand.take()
    hand.aim(crane, bpy.context.evaluated_depsgraph_get(), eye, (at - eye).normalized())
    assert hand.spot.how == "hole" and hand.spot.s["n"] == 4
    preview = " ".join(hand.rows())
    assert hand.click()
    _, message = O.put_down(bpy.context, hand)
    for words in (preview, message):
        assert "30 mm" in words and "26 mm" in words
