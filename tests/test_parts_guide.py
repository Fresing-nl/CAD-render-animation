"""Task 0859j: every kind of the parts library has a row in the guide, is found by Find and has a tour stop for its group –
a kind added later fails here until it has them. And "a bolt in every hole", the click the lesson teaches."""
import os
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
