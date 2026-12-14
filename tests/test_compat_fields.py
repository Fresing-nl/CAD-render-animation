"""Task 0416a: the checked format list (tests/data/compat/fields.json, core/compat_fields.py). Every setting a project
stores and every ``fr_`` key the code writes has a line marked choice / derived / stamp / name; enum numbers and
defaults are frozen; NOT_CHOICES agrees with the list; the summary reads painted faces on meshes, G-code copies and
pack records on node groups / pictures / worlds; the stamp is ``fr_app_version`` (``fr_saved_by`` still read)."""

import copy
import json
import os

import pytest

from fresing_render.core import compat as core
from fresing_render.core import compat_fields as cf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LISTED = cf.load(os.path.join(ROOT, cf.LIST))


# ---------------------------------------------------------------------------
# no Blender: the keys, the rules of the list
# ---------------------------------------------------------------------------

def test_every_fr_key_in_the_code_has_a_marked_line_and_no_line_is_stale():
    keys = cf.scan_keys(ROOT)
    out = [p for p in cf.problems({"fields": {}, "keys": LISTED["keys"]}, {}, keys) ]
    assert out == [], "\n".join(out)


def test_every_line_is_marked_with_a_known_kind():
    bad = [n for part in ("fields", "keys") for n, r in LISTED[part].items() if r.get("kind") not in cf.KINDS]
    assert bad == [], f"mark these in {cf.LIST}: {bad[:20]}"


def test_the_list_agrees_with_not_choices():
    assert cf.kind_problems(LISTED, core.NOT_CHOICES) == []
    for name in ("FRClash.in_model", "FRLifting.path_result"):          # 0416 (d) 2 (iii)
        assert name in core.NOT_CHOICES
        assert LISTED["fields"][name]["kind"] == "derived"


def test_the_stamps_and_the_users_own_keys_are_marked():
    k = LISTED["keys"]
    assert k["fr_format"]["kind"] == k["fr_app_version"]["kind"] == "stamp"
    for key in ("fr_face_sets", "fr_face_groups", "fr_face_copy", "fr_anim_edits", "fr_asset", "fr_look_src",
                "fr_gcode_path", "fr_lift_data_box", "fr_no_clash", "fr_excluded"):
        assert k[key]["kind"] == "choice", key
    assert k["fr_how_motion"]["kind"] == "name"                        # a fold's id, not a stored key


def _field(**kw):
    row = {"type": "ENUM", "default": "A", "items": {"A": 0, "B": 1}, "file": "blender/props.py"}
    row.update(kw)
    return row


def _listed(**fields):
    return {"fields": {n: dict(r, kind="choice") for n, r in fields.items()}, "keys": {}}


def test_a_new_setting_without_a_line_says_how_to_add_it():
    out = cf.problems(_listed(), {"FRX.size": _field()}, {})
    assert len(out) == 1 and "add FRX.size" in out[0] and "--record" in out[0] and "choice / derived / stamp" in out[0]


def test_a_new_key_without_a_line_and_a_guess_still_to_mark():
    out = cf.problems({"fields": {}, "keys": {"fr_b": {"kind": "guess:derived"}}}, {}, {"fr_a": {}, "fr_b": {}})
    assert any("add fr_a" in p for p in out) and any("fr_b" in p and "mark it" in p for p in out)


def test_a_line_whose_setting_or_key_is_gone():
    out = cf.problems(_listed(**{"FRX.old": _field()}), {}, {})
    assert out and "no longer in the code" in out[0]
    out = cf.problems({"fields": {}, "keys": {"fr_gone": {"kind": "derived"}}}, {}, {})
    assert out and "fr_gone" in out[0] and "no longer" in out[0]


def test_enum_numbers_are_frozen():
    listed = _listed(**{"FRX.size": _field()})
    moved = cf.problems(listed, {"FRX.size": _field(items={"N": 0, "A": 1, "B": 2})}, {})   # an item put in front
    assert any("'A' changed its number 0 -> 1" in p for p in moved), moved
    assert any("new item 'N'" in p for p in moved)
    gone = cf.problems(listed, {"FRX.size": _field(items={"A": 0})}, {})
    assert any("'B'" in p and "gone" in p for p in gone)
    assert cf.problems(listed, {"FRX.size": _field()}, {}) == []


def test_defaults_are_frozen_and_the_message_follows_the_baseline():
    listed = _listed(**{"FRX.w": _field(type="FLOAT", default=0.5, items=None)})
    now = {"FRX.w": _field(type="FLOAT", default=0.25, items=None)}
    before = cf.problems(listed, now, {}, baseline=None)
    after = cf.problems(listed, now, {}, baseline=2)
    assert len(before) == 1 and "default changed 0.5 -> 0.25" in before[0] and "before the baseline" in before[0]
    assert "chain step" in after[0]
    assert cf.problems(listed, {"FRX.w": _field(type="FLOAT", default=0.5000001, items=None)}, {}) == []  # float32


def test_record_keeps_kinds_adds_guesses_and_drops_gone_lines():
    listed = {"fields": {"FRX.a": dict(_field(), kind="derived", why="worked out")}, "keys": {"fr_old": {"kind": "name"}},
              "note": "kept"}
    new, said = cf.record(listed, {"FRX.a": _field(default="B"), "FRX.b": _field()},
                          {"fr_new": {"files": ["blender/x.py"], "seen": {"key"}}})
    assert new["note"] == "kept"
    assert new["fields"]["FRX.a"]["kind"] == "derived" and new["fields"]["FRX.a"]["default"] == "B"
    assert new["fields"]["FRX.a"]["why"] == "worked out"
    assert new["fields"]["FRX.b"]["kind"] == "guess:choice"
    assert new["keys"] == {"fr_new": {"files": ["blender/x.py"], "kind": "guess:derived"}}
    assert any("dropped key fr_old" in s for s in said)
    assert cf.problems(new, {"FRX.a": _field(default="B"), "FRX.b": _field()}, {"fr_new": {}})  # guess: not marked


def test_scan_sees_keys_and_tells_folds_from_keys(tmp_path):
    pkg = tmp_path / "fresing_render"
    pkg.mkdir()
    (pkg / "m.py").write_text(
        'A = "fr_kept"\n'
        'def draw(layout):\n'
        '    fold(layout, "fr_more" if x else "fr_less", "More")\n'
        '    steps(layout, None, [], key="fr_how_x")\n'
        '    bpy.data.images.new("fr_pic", 1, 1)\n'
        '    ob["fr_kept"] = 1\n'
        '    """``fr_in_docs`` is no key"""\n', encoding="utf-8")
    keys = cf.scan_keys(str(tmp_path))
    assert set(keys) == {"fr_kept", "fr_more", "fr_less", "fr_how_x", "fr_pic"}
    assert cf.suggest_key("fr_more", keys["fr_more"]["seen"]) == "name"
    assert cf.suggest_key("fr_pic", keys["fr_pic"]["seen"]) == "name"
    assert cf.suggest_key("fr_kept", keys["fr_kept"]["seen"]) == "derived"
    assert cf.suggest_key("fr_look_version", {"key"}) == "stamp"


def test_the_list_is_written_as_record_writes_it():
    """The file in the repository is exactly what ``dump`` writes (sorted, one style): a --record gives no noise."""
    path = os.path.join(ROOT, cf.LIST)
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    out = os.path.join(ROOT, "tests", "data", "compat", ".fields_check.json")
    try:
        cf.dump(json.loads(text), out)
        with open(out, encoding="utf-8") as fh:
            assert fh.read() == text
    finally:
        if os.path.exists(out):
            os.remove(out)


def test_the_stamp_names():
    assert core.STAMP_APP == "fr_app_version" and core.STAMP_APP_OLD == "fr_saved_by"


# ---------------------------------------------------------------------------
# in Blender: every saved setting listed with its numbers and defaults; the summary; the stamp's new name
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def app():
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import prefs
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    yield bpy
    fresing_render.unregister()


def test_every_saved_setting_has_a_line_with_its_enum_numbers_and_default(app):
    from fresing_render.blender import compat
    fields = compat.saved_fields()
    assert len(fields) > 1000
    assert "FRSceneSettings.assets_source" in fields                     # 0355's, missing from 0352's table
    assert not any(n.startswith(("FRFirstSetup.", "FRCraneMake.", "FRMatPickState.")) for n in fields), \
        "window-manager settings are never saved in a project"
    out = cf.problems({"fields": LISTED["fields"], "keys": {}}, fields, {}, core.BASELINE_FORMAT)
    assert out == [], "\n".join(out[:30])


def test_a_changed_enum_order_in_the_code_is_caught(app):
    from fresing_render.blender import compat
    fields = compat.saved_fields()
    name = next(n for n, r in sorted(fields.items()) if r["type"] == "ENUM" and r.get("items") and len(r["items"]) > 2)
    turned = copy.deepcopy(fields)
    items = list(turned[name]["items"])
    turned[name]["items"] = {it: i for i, it in enumerate(reversed(items))}
    out = cf.problems({"fields": LISTED["fields"], "keys": {}}, turned, {})
    assert any(name in p and "changed its number" in p for p in out)


@pytest.fixture()
def fresh(app):
    from fresing_render.blender import compat
    app.ops.wm.read_homefile(use_empty=True)
    compat.check_open()
    yield app, compat
    app.ops.wm.read_homefile(use_empty=True)
    compat.check_open()


def test_the_stamp_is_fr_app_version_and_the_old_name_is_still_read(fresh, tmp_path):
    bpy, compat = fresh
    from fresing_render import __version__
    path = str(tmp_path / "old stamp.blend")
    sc = bpy.context.scene
    bpy.ops.wm.save_as_mainfile(filepath=path)
    sc[core.STAMP] = core.FORMAT
    sc[core.STAMP_APP_OLD] = "0.2.290"                       # as a project saved before task 0416a
    if core.STAMP_APP in sc:
        del sc[core.STAMP_APP]
    bpy.app.handlers.save_pre.remove(compat._before_save)
    try:
        bpy.ops.wm.save_as_mainfile(filepath=path, copy=True)
    finally:
        bpy.app.handlers.save_pre.insert(0, compat._before_save)
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert compat.stamp_of(sc) == (core.FORMAT, "0.2.290")
    assert compat.project_format() == (core.FORMAT, "0.2.290")
    bpy.ops.wm.save_mainfile()
    sc = bpy.context.scene
    assert sc[core.STAMP_APP] == __version__ and core.STAMP_APP_OLD not in sc
    assert "fr_app_version" not in compat.summary()["scenes"][sc.name]["props"]


def test_the_summary_reads_painted_faces_gcode_copies_and_pack_records(fresh):
    bpy, compat = fresh
    from fresing_render.blender import faces
    me = bpy.data.meshes.new("part")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    ob = bpy.data.objects.new("Part", me)
    bpy.context.scene.collection.objects.link(ob)
    long_sets = json.dumps([{"faces": list(range(80)), "group": "Red paint"}])
    me[faces.PROP_SETS] = long_sets
    me[faces.PROP_STARTS] = [0, 1]
    ob[faces.PROP_COPY] = json.dumps({"a": "x" * 300})
    ng = bpy.data.node_groups.new("FR finish knurl", "ShaderNodeTree")
    ng["fr_asset"] = json.dumps({"id": "finish.knurl", "pack": "1.0.0"})
    bpy.data.node_groups.new("FR not from the pack", "ShaderNodeTree")
    img = bpy.data.images.new("FR light", 4, 4)
    img["fr_asset"] = "light.studio"
    world = bpy.data.worlds.new("FR world")
    world["fr_asset"] = "world.x"
    txt = bpy.data.texts.new("FR program part.nc")
    txt.write("G0 X0\nG1 X10 F100\n")
    txt["fr_gcode_path"] = "C:/programs/part.nc"
    s = compat.summary()
    row = s["scenes"][bpy.context.scene.name]["objects"]["Part"]
    assert row["mesh"]["props"] == {faces.PROP_SETS: long_sets}            # whole, not its length; starts left out
    assert row["props"][faces.PROP_COPY].startswith("text:")
    assert row["props"][faces.PROP_COPY].count(":") == 2                  # length and hash: a change is seen
    assert list(s["node_groups"]) == ["FR finish knurl"]
    assert s["images"]["FR light"] == {"fr_asset": "light.studio"}
    assert s["worlds"]["FR world"] == {"fr_asset": "world.x"}
    t = s["texts"]["FR program part.nc"]
    assert t["props"] == {"fr_gcode_path": "C:/programs/part.nc"} and len(t["sha"]) == 16
    before = compat.summary()
    txt.write("M30\n")
    me[faces.PROP_SETS] = json.dumps([{"faces": list(range(80)), "group": "Blue paint"}])
    lines = core.compare(before, compat.summary())
    assert any("texts.FR program part.nc.sha" in x for x in lines)
    assert any(faces.PROP_SETS in x for x in lines)


def test_record_keeps_the_json_mark_and_the_mark_is_only_on_choices():
    """Task 0671a: ``"json": true`` marks a choice stored as JSON text; ``--record`` keeps it, and a mark on derived
    data is refused (derived data is never upgraded: no kept example is needed)."""
    from fresing_render.core import compat_fields as cf
    listed = {"fields": {"G.a": {"type": "STRING", "default": "", "kind": "choice", "json": True}},
              "keys": {"fr_x": {"files": ["a.py"], "kind": "choice", "json": True},
                       "fr_y": {"files": ["a.py"], "kind": "derived", "json": True}}}
    new, _said = cf.record(listed, {"G.a": {"type": "STRING", "default": ""}},
                           {"fr_x": {"files": ["a.py"], "seen": {"key"}}, "fr_y": {"files": ["a.py"], "seen": {"key"}}})
    assert new["fields"]["G.a"]["json"] is True and new["keys"]["fr_x"]["json"] is True
    assert cf.json_marked(new) == (["G.a"], ["fr_x", "fr_y"])
    assert cf.json_problems(new) == [f"fr_y in {cf.LIST} is marked json but is no choice: take the mark off"]
    real = cf.load(os.path.join(ROOT, cf.LIST))
    assert cf.json_problems(real) == []
    assert len(cf.json_marked(real)[0]) + len(cf.json_marked(real)[1]) >= 27
