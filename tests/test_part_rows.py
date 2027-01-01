"""Task 0476b: every list shows its parts on a click – the one table (``blender/part_rows.py``), the group index (no
pass over every part per click), the Structure tree's setting, and one row of every list on the tour's models (Blender
as a module)."""

import ast
import os

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (logic, ops_import, part_rows, part_show, prefs, tour, tree,  # noqa: E402
                                    workspaces)
from fresing_render.core import part_show as P  # noqa: E402

HERE = os.path.dirname(__file__)
ROOT = os.path.dirname(HERE)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")

# the tour's sets that hold the lists (task 0476b: one row of every list in the table on the tour's models)
SETS = ("float", "soil", "carried", "welds", "cutaway", "cylinder", "mill", "ring_lift", "hoses", "cables", "spool", "tracks", "atc", "coolant",
        "people",
        "vessel_work", "lifting", "sequence", "vehicles", "tracksets", "platforms", "swashplate")
# lists none of those sets holds a row of: the test makes one (found, visibility) or the list is checked by the table
NOT_ON_THE_TOUR = {"found", "visibility", "riders", "still", "trails",
                   "nozzles",           # the coolant set's nozzles are the tool's own (no nozzle row)
                   "drives",            # the drive set drives a prop, no CAD part (tests/test_drive_app.py: a machine)
                   "actions"}           # the people set's actions work on no part (walk, greet, talk)


def ensure_prefs():
    if prefs.get() is None:
        entry = bpy.context.preferences.addons.new()
        entry.module = prefs.ADDON_ID
    return prefs.get()


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    d = tmp_path_factory.mktemp("part rows")
    os.environ["FRESING_SETTINGS_FILE"] = str(d / "fresing_settings.json")
    os.environ["FRESING_USAGE_FILE"] = str(d / "fresing_usage.json")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ensure_prefs()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    part_rows.ACTIVE[0] = True
    yield
    part_rows.ACTIVE[0] = False
    part_show.clear()
    ops_import.use_cache_root(None)
    fresing_render.unregister()
    for k in ("FRESING_SETTINGS_FILE", "FRESING_USAGE_FILE"):
        os.environ.pop(k, None)


@pytest.fixture
def crane(tmp_path):
    part_show.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    ensure_prefs()
    part_show.reset_looks()
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    part_rows.drop()
    yield sc
    part_show.clear()


# ---------------------------------------------------------------------------
# the table
# ---------------------------------------------------------------------------

def test_the_table_every_list_once_with_an_index_a_kind_and_a_helper():
    keys = [r.key for r in part_rows.ROWS]
    assert len(keys) == len(set(keys)) >= 30
    assert len({(r.owner, r.index) for r in part_rows.ROWS}) == len(part_rows.ROWS)    # no list twice
    kinds = {k.key for k in P.KINDS}
    for r in part_rows.ROWS:
        assert r.kind in kinds and r.kind != "structure", r.key
        from fresing_render.blender import carried_settings, props, welds
        cls = next(getattr(m, r.owner) for m in (props, welds, carried_settings) if hasattr(m, r.owner))
        props = cls.bl_rna.properties
        assert props[r.index].type == "INT", r.key
        assert props[r.coll].type == "COLLECTION", r.key
        assert callable(r.parts) and callable(r.label)
    # every kind but Structure (the tree) and joints' own (joint_show) has a list here
    assert {r.kind for r in part_rows.ROWS} == kinds - {"structure"}


def test_the_index_lines_call_the_table_and_have_no_update():
    """Every list's index is a get / set (``props._row_shows``) naming its own key and property – never ``update=``
    (task 0498: a whole-scene update per set)."""
    named = {}
    from fresing_render.blender import module_props        # task 0880b: … and the modules with settings of their own
    for fname in ("props.py", "welds.py", *(f"{m}.py" for m in module_props.modules())):
        path = os.path.join(ROOT, "fresing_render", "blender", fname)
        with open(path, encoding="utf-8") as fh:
            tree_ = ast.parse(fh.read())
        for node in ast.walk(tree_):
            if isinstance(node, ast.Call) and len(node.args) == 2 \
                    and getattr(node.func, "id", getattr(node.func, "attr", "")) == "_row_shows":
                named[node.args[0].value] = (fname, node.args[1].value)
    assert named == {r.key: (r.file, r.index) for r in part_rows.ROWS}


def test_a_click_reaches_the_table(crane, monkeypatch):
    got = []
    monkeypatch.setattr(part_rows, "show_row", lambda scene, key, owner, *a, **k: got.append(key))
    s = crane.fresing
    s.groups_index = 2
    s.groups_index = 2                     # the same row again: Blender ignores it, so does the table
    s.rules_index = 1
    assert got == ["groups", "rules"]
    part_rows.ACTIVE[0] = False
    try:
        s.groups_index = 3                 # a background Blender (a build, the queue): nothing runs
    finally:
        part_rows.ACTIVE[0] = True
    assert got == ["groups", "rules"]


# ---------------------------------------------------------------------------
# paint groups: Edges only, the group index
# ---------------------------------------------------------------------------

def test_a_paint_group_shows_its_parts_edges_only(crane):
    s = crane.fresing
    for i, g in enumerate(s.groups):
        s.groups_index = -1                                  # (a click on the row already chosen does nothing)
        s.groups_index = i
        a = part_show.active()
        want = sorted(o.name for o in logic.parts_in_group(crane, g.name))
        if not want:
            continue
        assert a["source"] == ("row:groups", g.name)
        assert sorted(a["main"]) == want, g.name
        assert a["look"] == P.EDGES                         # the owner's standard: the paint stays true
        assert a["text"].startswith(f"{g.name} · ")


def test_a_paint_group_click_costs_no_pass_over_every_part(crane, monkeypatch):
    s = crane.fresing
    s.groups_index = 1
    scans = part_rows.GROUP_SCANS[0]
    calls = []
    real = logic.sortable_parts
    monkeypatch.setattr(logic, "sortable_parts", lambda scene: calls.append(1) or real(scene))
    monkeypatch.setattr(logic, "parts_in_group", lambda *a: pytest.fail("a pass over every part per click"))
    for i in list(range(len(s.groups))) * 2:
        s.groups_index = i
    assert part_rows.GROUP_SCANS[0] == scans and not calls
    logic.apply_rules(crane)                                  # a sorting: the index is made again – once
    calls.clear()
    s.groups_index = 2
    s.groups_index = 3
    assert part_rows.GROUP_SCANS[0] == scans + 1 and len(calls) == 1


def test_the_group_index_follows_a_rename_and_a_new_project(crane):
    s = crane.fresing
    g = s.groups[1]
    parts = sorted(o.name for o in logic.parts_in_group(crane, g.name))
    s.groups_index = 1
    g.name = "Renamed for 0476b"
    s.groups_index = 0
    s.groups_index = 1
    assert sorted(part_show.active()["main"]) == parts
    assert part_show.active()["label"] == "Renamed for 0476b"
    part_rows._on_file()                                      # (load / undo: dropped)
    assert part_rows._GI["key"] is None


def test_an_empty_row_shows_nothing_and_ends_the_list_s_picture(crane):
    s = crane.fresing
    s.groups_index = 1
    assert part_show.active()["kind"] == "groups"
    g = s.groups.add()
    g.name = "Nobody in it"
    s.groups_index = len(s.groups) - 1
    assert part_show.active()["kind"] == ""
    st = part_rows.show_row(crane, "groups", s, len(s.groups) - 1)
    assert st == {"parts": 0, "shown": False}


def test_a_sorting_rule_and_a_search_result_show_their_parts(crane):
    s = crane.fresing
    rows = [i for i, r in enumerate(s.rules) if r.count]
    assert rows
    i = rows[0]
    st = part_rows.show_row(crane, "rules", s, i)
    assert st["shown"] and st["parts"] <= s.rules[i].count + 1  # (a merged object holds several members)
    assert part_show.active()["look"] == P.EDGES
    scans = part_rows.RULE_SCANS[0]
    part_rows.show_row(crane, "rules", s, i)
    assert part_rows.RULE_SCANS[0] == scans                    # kept per sorting
    s.find_text = "bolt"
    if len(s.found):
        st = part_rows.show_row(crane, "found", s, 0)
        assert st["shown"] and st["parts"] == s.found[0].count
    assert part_show.active()["kind"] == "groups"


def test_a_visibility_set_shows_the_parts_it_hides(crane):
    s = crane.fresing
    part = next(o for o in crane.objects if o.get("fr_kind") == "part")
    vs = s.visibility_sets.add()
    vs.name = "Without the part"
    vs.hidden.add().uid = part.get("fr_uid", part.name)
    st = part_rows.show_row(crane, "visibility", s, len(s.visibility_sets) - 1)
    a = part_show.active()
    assert st["shown"] and a["main"] == [part.name] and a["kind"] == "visibility"


def test_the_picture_keeps_no_reference_to_a_list_item(crane):
    """A Python reference to an item of a collection property is freed silently when the collection changes; the
    picture's "still wanted" check read one after a cable's contacts changed and Blender crashed (exit 139,
    ui_test_paths.py on GitHub). The check keeps names and finds the list again each time."""
    s = crane.fresing
    s.groups_index = 1
    still = part_show._S["still"]
    assert still is not None and still(bpy.context)
    held = [c.cell_contents for c in (still.__closure__ or ())]
    assert not [h for h in held if isinstance(h, bpy.types.bpy_struct)]
    for _ in range(3):
        s.visibility_sets.add().name = "set"
    item = s.visibility_sets[2]
    addr = part_rows._address(item)
    assert addr[0] == "scenes" and addr[2].endswith("visibility_sets[2]")
    assert part_rows._resolve(addr) == s.visibility_sets[2]
    s.visibility_sets.remove(0)
    s.visibility_sets.remove(0)
    assert part_rows._resolve(addr) is None
    s.groups_index = 0
    assert not still(bpy.context)


def test_changing_a_kind_s_setting_changes_the_next_click(crane):
    s = crane.fresing
    p = ensure_prefs()
    p.part_show_groups = P.TINT
    s.groups_index = 1
    assert part_show.active()["look"] == P.TINT
    p.part_show_groups = P.EDGES
    s.groups_index = 2
    assert part_show.active()["look"] == P.EDGES


# ---------------------------------------------------------------------------
# the Structure tree
# ---------------------------------------------------------------------------

def _part_row(s):
    return next(i for i, it in enumerate(s.tree) if it.is_part)


def test_structure_selects_by_standard(crane):
    s = crane.fresing
    part_show.clear()
    i = _part_row(s)
    s.tree_index = i
    assert [o.name for o in bpy.context.selected_objects] == [s.tree[i].obj.name]
    assert part_show.active()["kind"] == ""


def test_structure_shows_the_picture_with_a_look_chosen_and_leaves_the_selection(crane):
    s = crane.fresing
    p = ensure_prefs()
    for o in bpy.context.selected_objects:
        o.select_set(False)
    p.part_show_structure = P.SEE_THROUGH
    try:
        i = _part_row(s)
        s.tree_index = i
        a = part_show.active()
        assert a["kind"] == "structure" and a["look"] == P.SEE_THROUGH and a["main"] == [s.tree[i].obj.name]
        assert not bpy.context.selected_objects
    finally:
        p.part_show_structure = P.SELECTION


def test_structure_in_the_client_view_always_the_picture(crane, monkeypatch):
    s = crane.fresing
    for o in bpy.context.selected_objects:
        o.select_set(False)
    monkeypatch.setattr(workspaces, "locked", lambda scene: True)
    root = next(i for i, it in enumerate(s.tree) if not it.is_part)
    s.tree_index = root
    a = part_show.active()
    assert a["kind"] == "structure" and a["look"] == P.TINT_EDGES
    assert len(a["main"]) == len(part_show.meshes(tree.row_objects(crane, s.tree[root])))
    assert not bpy.context.selected_objects


# ---------------------------------------------------------------------------
# one row of every list on the tour's models
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def tour_sets(tmp_path_factory):
    folder = str(tmp_path_factory.mktemp("tour") / "Part rows")
    out = tour.build_all(folder, "9.9.9", only=SETS)
    assert out["errors"] == {}
    return folder


@pytest.mark.parametrize("sid", SETS)
def test_one_row_of_every_list_shows_its_parts(tour_sets, sid):
    bpy.ops.wm.open_mainfile(filepath=tour.set_path(tour_sets, "9.9.9", sid))
    ensure_prefs()
    part_show.reset_looks()
    sc = bpy.context.scene
    shown = {}
    for r, owner in part_rows.owners(sc):
        coll = getattr(owner, r.coll)
        for i in range(len(coll)):
            want = part_rows.parts_of(sc, r.key, coll[i], i)
            n = len(want["main"]) + len(want["riders"])
            st = part_rows.show_row(sc, r.key, owner, i)
            a = part_show.active()
            if not n:
                assert not st["shown"] and a["kind"] == "", (sid, r.key, i)
                continue
            assert st["shown"] and st["parts"] == n, (sid, r.key, i)
            assert a["kind"] == r.kind and a["look"] == part_show.look_for(r.kind), (sid, r.key)
            assert len(a["main"]) + len(a["riders"]) == n                    # the label's count = the helper's
            assert f" · {n} part" in a["text"], a["text"]
            shown[r.key] = shown.get(r.key, 0) + 1
    part_show.clear()
    _COVERED.update(shown)
    assert shown, sid


_COVERED: dict = {}


def test_every_list_was_shown_on_a_tour_model(tour_sets):
    if len(_COVERED) < 5:
        pytest.skip("runs after the sets' tests")
    missing = {r.key for r in part_rows.ROWS} - set(_COVERED) - NOT_ON_THE_TOUR
    assert not missing, missing
