"""Task 0657b: a company's sling table in the Lifting gear window – the tables read from the lifting equipment library,
the one in use (the setting ``sling_table``), the Size / Length rows' buttons stamping a round or web sling (one undo
step each), a new sling from the strip or a card taking the table's Default row, a newer table offered and changing
nothing by itself, a project reopened without the company folder keeping its look, the straight legs' material, the
library list's heading and the plan's gear list. Blender as a Python module, on a cube load (no STEP needed). The
clicks, Ctrl+Z and the pictures in the real app: 0657d's ``tools/ui_test_sling_table.py``."""

from __future__ import annotations

import copy
import json
import os

import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
from fresing_render.core import gear_layout as GL  # noqa: E402
from fresing_render.core import gear_points as GP  # noqa: E402
from fresing_render.core import lifting_gear_list as GLL  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402
from fresing_render.core import sling_standard as SS  # noqa: E402

TABLE = {
    "format": "fresing-lifting-equipment", "format_version": "1.1", "kind": "sling_standard", "class": "",
    "name": "Example Lifting Ltd slings", "id": "example-0657b", "version": 3, "units": {"mass": "t", "length": "m"},
    "source": "invented example (task 0657b)",
    "slings": {
        "round_sling": {"rows": [{"wll": 1, "colour": "violet", "width": 40, "thickness": 6},
                                 {"wll": 2, "colour": "green", "width": 55, "thickness": 8},
                                 {"wll": 3.2, "colour": "#1E88E5", "width": 62, "thickness": 9},
                                 {"wll": 5, "colour": "red", "width": 80, "thickness": 11}],
                        "lengths": [1, 2, 3, 4, 6]},
        "web_sling": {"rows": [{"wll": 2, "colour": "#2E7D32", "width": 50, "thickness": 7, "eye": 300, "stripes": 2},
                               {"wll": 4, "colour": "grey", "width": 100, "thickness": 7}],
                      "lengths": [1, 2, 3]}},
}


@pytest.fixture(scope="module", autouse=True)
def registered():
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def _m():
    from fresing_render.blender import gear_nodes, lifting, ops_gear, sling_tables
    return gear_nodes, lifting, ops_gear, sling_tables


def _write(folder, data) -> str:
    d = os.path.join(str(folder), data["name"])
    os.makedirs(d, exist_ok=True)
    p = os.path.join(d, data["name"] + ".json")
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    return p


@pytest.fixture()
def library(tmp_path, monkeypatch):
    """A lifting equipment folder holding the example table, the only user folder; the setting on Automatic."""
    GN, BL, _o, ST = _m()
    lib = tmp_path / "Lifting equipment"
    lib.mkdir()
    _write(lib, TABLE)
    folders = [str(lib)]
    monkeypatch.setattr(BL, "user_folders", lambda: list(folders))
    monkeypatch.setattr(ST, "chosen", lambda: "")
    BL.library(force=True)
    yield lib, folders
    folders.clear()
    BL.library(force=True)


def _load(name="Box"):
    GN, BL, _o, _ST = _m()
    from fresing_render.blender import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)
    sc = bpy.context.scene
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (0, 1)], [],
                   [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    ob = bpy.data.objects.new(name, me)
    sc.collection.objects.link(ob)
    from fresing_render.blender import build
    ob[build.PROP_KIND] = "part"
    ld = BL.new_load(sc, [ob], name)
    ld.mass_mode, ld.mass_t = "ENTERED", 1.0
    bpy.context.view_layer.update()
    return sc, ld


def _set_with_sling(ld, kind="round_sling", **numbers):
    """A crane hook with one sling under it, shown on the canvas; the sling selected. Returns its id."""
    GN = _m()[0]
    g = LS.Graph()
    hook = g.add("crane_hook", wll=10.0)
    s = g.add(kind, **({"wll": 2.0, "length": 3.0} | numbers))
    g.link(hook, s)
    GN.canvas(None, ld)
    GN.set_graph(ld, g, "card")
    GN.select_node(s)
    return s


def _node(ld, nid):
    return _m()[0].graph(ld).node(nid)


# ---------------------------------------------------------------------------------------------------------------------
# the tables and the one in use

def test_the_library_table_is_the_one_in_use_and_listed_under_its_own_heading(library):
    _GN, BL, _o, ST = _m()
    tabs = ST.tables()
    assert [t.id for t in tabs] == ["example-0657b"] and tabs[0].version == 3
    assert ST.in_use().id == "example-0657b"
    assert ST.from_words(ST.in_use()) == "From: Example Lifting Ltd slings v3"
    heads = dict(BL.by_kind(BL.library()))
    assert [i.data["name"] for i in heads["Sling colours and sizes"]] == ["Example Lifting Ltd slings"]
    assert all(i.kind != "sling_standard" for i in heads.get("Your own equipment", []))


def test_the_setting_picks_the_built_in_or_a_table_and_a_refused_table_is_left_out(library, monkeypatch):
    lib, _f = library
    _GN, BL, _o, ST = _m()
    monkeypatch.setattr(ST, "chosen", lambda: SS.BUILTIN_ID)
    assert ST.in_use().builtin
    monkeypatch.setattr(ST, "chosen", lambda: "example-0657b")
    assert ST.in_use().id == "example-0657b"
    bad = copy.deepcopy(TABLE) | {"name": "Broken slings", "id": "broken"}
    bad["slings"]["round_sling"]["rows"][0]["colour"] = "sky"
    _write(lib, bad)
    BL.library(force=True)
    assert [t.id for t in ST.tables()] == ["example-0657b"]
    assert "sling_table" in ST.PREFS


def test_no_table_in_the_library_means_the_en_code(library):
    _lib, folders = library
    _GN, BL, _o, ST = _m()
    folders.clear()
    BL.library(force=True)
    assert ST.tables() == [] and ST.in_use().builtin


# ---------------------------------------------------------------------------------------------------------------------
# the Size and Length rows

def test_a_size_picked_stamps_the_tables_row_into_the_sling(library):
    _sc, ld = _load()
    sid = _set_with_sling(ld)
    assert bpy.ops.fresing.gear_leg_set(node=sid, wll="3.2") == {"FINISHED"}
    n = _node(ld, sid)
    assert (n["wll"], n["colour"], n["width"], n["thickness"], n["length"]) == (3.2, "#1E88E5", 62.0, 9.0, 3.0)
    assert n["std"] == {"id": "example-0657b", "name": "Example Lifting Ltd slings", "version": 3}
    _GN, _BL, _o, ST = _m()
    std = ST.in_use()
    assert ST.size_words("round_sling", n, std) == "3.2 t · blue · 62 mm"
    assert ST.from_line("round_sling", n, std) == "From: Example Lifting Ltd slings v3"
    # the rating reads the WLL and the length only
    assert LS.numbers(n).wll == pytest.approx(3200.0)
    # the same pick again changes nothing and says nothing
    assert bpy.ops.fresing.gear_leg_set(node=sid, wll="3.2") == {"CANCELLED"}


def test_a_length_from_the_list_and_a_typed_one_not_in_it(library):
    _sc, ld = _load()
    sid = _set_with_sling(ld)
    _GN, _BL, _o, ST = _m()
    assert bpy.ops.fresing.gear_leg_set(node=sid, length="4") == {"FINISHED"}
    assert _node(ld, sid)["length"] == 4.0
    assert bpy.ops.fresing.gear_leg_length("EXEC_DEFAULT", node=sid, length=2.5) == {"FINISHED"}
    n = _node(ld, sid)
    assert n["length"] == 2.5 and n["std"]["id"] == "example-0657b"
    assert ST.from_line("round_sling", n, ST.in_use()).endswith("· 2.5 m is not in your list")
    with pytest.raises(ValueError, match="0.2 – 100 m"):
        ST.stamp_node(ld, sid, length=0.1)


def test_a_size_the_table_does_not_keep_is_refused_in_words(library):
    _sc, ld = _load()
    sid = _set_with_sling(ld, "web_sling")
    GN, _BL, _o, ST = _m()
    with pytest.raises(ValueError, match="has no web sling of 3 t"):
        ST.stamp_node(ld, sid, wll=3)
    assert bpy.ops.fresing.gear_leg_set(node=sid, wll="4") == {"FINISHED"}
    n = _node(ld, sid)
    assert (n["colour"], n["width"]) == ("grey", 100.0) and "stripes" not in n
    with pytest.raises(ValueError, match="Select a sling, a chain leg or a wire rope leg"):
        ST.stamp_node(ld, GN.graph(ld).nodes[0]["id"], wll=2)


def test_an_unstamped_sling_says_where_its_look_comes_from(library, monkeypatch):
    _sc, ld = _load()
    sid = _set_with_sling(ld, wll=2.5)
    _GN, _BL, _o, ST = _m()
    n = _node(ld, sid)
    assert ST.size_words("round_sling", n, ST.in_use()).startswith("2.5 t · green · ")   # F1: EN's step colour
    assert ST.from_line("round_sling", n, ST.in_use()) == \
        "EN 1492 colour code – pick a size from Example Lifting Ltd slings"
    monkeypatch.setattr(ST, "chosen", lambda: SS.BUILTIN_ID)
    assert ST.from_line("round_sling", n, ST.in_use()) == f"From: {SS.BUILTIN_NAME}"


def test_the_buttons_have_tooltips_an_undo_step_and_are_refused_in_the_client_view(library):
    _sc, ld = _load()
    sid = _set_with_sling(ld)
    GN, _BL, ops, _ST = _m()
    for cls in (ops.FRESING_OT_gear_leg_set, ops.FRESING_OT_gear_leg_length, ops.FRESING_OT_gear_slings_use_newer):
        assert "UNDO" in cls.bl_options, cls.bl_idname
        rna = getattr(bpy.ops.fresing, cls.bl_idname.split(".")[1]).get_rna_type()
        assert rna.description and len(rna.description) > 40, cls.bl_idname
    for p in ({"wll": "3.2"}, {"length": "4"}, {"diameter": "10", "grade": "8"}, {"diameter": "16"}, {}):
        d = ops.FRESING_OT_gear_leg_set.description(None, type("P", (), {"wll": "", "length": "", "diameter": "", "grade": ""} | p)())
        assert d and "{" not in d and not d.endswith("."), d
    was, text = GN.lock_on, ld[GN.KEY]
    GN.lock_on = lambda: True
    try:
        for name, kw in (("gear_leg_set", dict(node=sid, wll="3.2")), ("gear_leg_length", dict(node=sid, length=4.0)),
                         ("gear_slings_use_newer", dict(table="example-0657b"))):
            assert not getattr(bpy.ops.fresing, name).poll(), name
            with pytest.raises(RuntimeError):
                getattr(bpy.ops.fresing, name)(**kw)
        assert ld[GN.KEY] == text
    finally:
        GN.lock_on = was


# ---------------------------------------------------------------------------------------------------------------------
# new slings: the strip, Shift+A and the cards

def test_a_sling_from_the_strip_takes_the_tables_default_row(library):
    lib, _f = library
    _sc, ld = _load()
    GN, BL, _o, ST = _m()
    g = LS.Graph()
    hook = g.add("crane_hook", wll=10.0)
    GN.canvas(None, ld)
    GN.set_graph(ld, g, "card")
    got = GN.add("round_sling", under=hook, numbers=copy.deepcopy(GL.DEFAULTS["round_sling"]))
    assert got.ok, got.message
    n = _node(ld, got.id)
    assert (n["wll"], n["colour"], n["width"], n["length"]) == (2.0, "green", 55.0, 2.0)     # no Default row: 2 t
    assert n["std"]["id"] == "example-0657b"
    # the company marks 3.2 t as its Default row (owner's Q4)
    marked = copy.deepcopy(TABLE) | {"version": 4}
    marked["slings"]["round_sling"]["rows"][2]["default"] = True
    _write(lib, marked)
    BL.library(force=True)
    got = GN.add("round_sling", under=hook, numbers=copy.deepcopy(GL.DEFAULTS["round_sling"]))
    n = _node(ld, got.id)
    assert (n["wll"], n["colour"], n["std"]["version"]) == (3.2, "#1E88E5", 4)


def test_with_the_en_code_a_new_sling_is_as_before_and_other_pieces_never_change(library, monkeypatch):
    _GN, _BL, _o, ST = _m()
    d = copy.deepcopy(GL.DEFAULTS["web_sling"])
    assert ST.new_numbers("shackle", {"wll": 4.75}) == {"wll": 4.75}
    assert ST.new_numbers("round_sling", {"ref": "/lib/my sling"}) == {"ref": "/lib/my sling"}
    assert ST.new_numbers("web_sling", d)["colour"] == "#2E7D32"
    monkeypatch.setattr(ST, "chosen", lambda: SS.BUILTIN_ID)
    assert ST.new_numbers("web_sling", d) == d


def test_a_cards_slings_keep_their_wll_when_the_table_has_it_else_take_the_nearest(library):
    _GN, _BL, ops, _ST = _m()
    g = ops.card_graph(LS.BEAM_ROUND)                         # two web slings 1 t: the table keeps 2 and 4 t
    webs = [n for n in g.nodes if n.get("kind") == "web_sling"]
    assert webs and all((n["wll"], n["colour"], n["std"]["id"]) == (2.0, "#2E7D32", "example-0657b") for n in webs)
    g = ops.card_graph("round part")
    rs = [n for n in LS.flatten(g).nodes if n.get("kind") in SS.TEXTILE]
    assert rs and all(SS.is_colour(n.get("colour")) and n.get("std") for n in rs)


# ---------------------------------------------------------------------------------------------------------------------
# a newer table, a project reopened without the company folder

def test_a_newer_table_changes_nothing_by_itself_and_is_taken_with_one_button(library):
    lib, _f = library
    _sc, ld = _load()
    GN, BL, _o, ST = _m()
    sid = _set_with_sling(ld)
    other = _set_extra(ld, wll=5.0)
    bpy.ops.fresing.gear_leg_set(node=sid, wll="3.2")
    bpy.ops.fresing.gear_leg_set(node=other, wll="5")
    assert ST.newer_line(ld, sid) == ("", "")
    v4 = copy.deepcopy(TABLE) | {"version": 4}
    v4["slings"]["round_sling"]["rows"][2].update(colour="#00A000", width=64)
    del v4["slings"]["round_sling"]["rows"][3]                # 5 t left the table
    _write(lib, v4)
    BL.library(force=True)
    before = ld[GN.KEY]
    words, table = ST.newer_line(ld, sid)
    assert words == "Example Lifting Ltd slings v4 is newer – 3.2 t is now green, 64 mm" and table == "example-0657b"
    assert ST.newer_line(ld, other)[0] == "Example Lifting Ltd slings v4 is newer – it has no 5 t any more"
    assert ld[GN.KEY] == before                               # nothing changed by itself
    assert bpy.ops.fresing.gear_slings_use_newer(table=table) == {"FINISHED"}
    n, o = _node(ld, sid), _node(ld, other)
    assert (n["colour"], n["width"], n["std"]["version"], n["length"]) == ("#00A000", 64.0, 4, 3.0)
    assert (o["colour"], o["std"]["version"]) == ("red", 3)   # kept as it was
    assert ST.newer_line(ld, sid) == ("", "")


def _set_extra(ld, **numbers):
    """A second sling under the hook of ``_set_with_sling``'s set."""
    GN = _m()[0]
    g = GN.graph(ld)
    hook = next(n["id"] for n in g.nodes if n["kind"] == "crane_hook")
    s = g.add("round_sling", **({"wll": 2.0, "length": 3.0} | numbers))
    g.link(hook, s)
    GN.set_graph(ld, g, "card")
    return s


def test_a_project_reopened_without_the_company_folder_keeps_its_look(library, tmp_path):
    _lib, folders = library
    sc, ld = _load()
    GN, BL, _o, ST = _m()
    sid = _set_with_sling(ld)
    bpy.ops.fresing.gear_leg_set(node=sid, wll="3.2")
    looked = SS.look("round_sling", _node(ld, sid))
    sling = GP.as_gear(GN.graph(ld))[0]
    assert sling.colour == "#1E88E5"
    path = str(tmp_path / "slings.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    folders.clear()                                           # a client's PC: no company folder
    BL.library(force=True)
    bpy.ops.wm.open_mainfile(filepath=path)
    ld = bpy.context.scene.fresing.lifting.loads[0]
    n = GN.graph(ld).node(sid)
    assert SS.look("round_sling", n) == looked and n["std"]["name"] == "Example Lifting Ltd slings"
    assert GP.as_gear(GN.graph(ld))[0].colour == "#1E88E5"
    assert ST.in_use().builtin and ST.newer_line(ld, sid) == ("", "")
    assert ST.from_line("round_sling", n, ST.in_use()) == "From: Example Lifting Ltd slings v3"


# ---------------------------------------------------------------------------------------------------------------------
# the drawn legs and the plan's gear list

def test_a_straight_legs_material_has_one_shade_per_colour():
    from fresing_render.blender import lifting_rig as RG
    bpy.ops.wm.read_homefile(use_empty=True)
    blue = RG._mat("round", "blue")
    assert blue is not None and blue.name.endswith(SS.NAMES["blue"])
    assert RG._mat("round", "#1E88E5").name.endswith("#1E88E5")
    assert RG._mat("web", "#2E7D32").name.endswith("Web sling #2E7D32")
    assert RG._mat("round", "") == blue                     # no colour: blue, as before


def test_a_web_leg_in_a_set_has_its_colour_and_is_drawn_as_textile(library):
    _sc, ld = _load()
    GN, _BL, _o, _ST = _m()
    from fresing_render.blender import lifting_rig as RG
    sid = _set_with_sling(ld, "web_sling")
    bpy.ops.fresing.gear_leg_set(node=sid, wll="2")
    assert RG._legs_are_web(ld)
    assert GP.as_gear(GN.graph(ld))[0].colour == "#2E7D32"


def test_the_plans_gear_list_names_the_table_of_a_stamped_sling(library):
    _sc, ld = _load()
    GN = _m()[0]
    sid = _set_with_sling(ld)
    assert GLL.label("round_sling", _node(ld, sid)) == "Round sling"
    bpy.ops.fresing.gear_leg_set(node=sid, wll="3.2")
    assert GLL.label("round_sling", _node(ld, sid)) == "Round sling, blue – Example Lifting Ltd slings"
    bpy.ops.fresing.gear_leg_set(node=sid, wll="5")
    labels = [it.label for it in GLL.gear(GN.graph(ld)).items]
    assert "Round sling, red – Example Lifting Ltd slings" in labels


class _Lay:
    """A stand-in for Blender's layout: records the menus, operators and texts drawn."""

    def __init__(self, log):
        self.log, self.enabled, self.active, self.alignment, self.scale_y = log, True, True, "", 1.0

    def _sub(self, *a, **k):
        return _Lay(self.log)

    box = column = row = split = _sub

    def label(self, text="", icon="NONE"):
        self.log.append(("label", text))

    def menu(self, menu, text="", icon="NONE"):
        assert hasattr(bpy.types, menu), menu
        self.log.append(("menu", menu, text))

    def operator(self, op, text="", icon="NONE", **k):
        cat, name = op.split(".")
        assert getattr(getattr(bpy.ops, cat), name).get_rna_type() is not None, op
        self.log.append(("op", op, text))
        return type("Props", (), {})()


def test_the_words_page_draws_the_size_and_length_rows_and_the_newer_line(library, monkeypatch):
    lib, _f = library
    _sc, ld = _load()
    GN, BL, _o, _ST = _m()
    from fresing_render.blender import ui, ui_gear
    monkeypatch.setattr(ui, "wrap", lambda layout, context, text, **k: (layout.label(text=text), layout)[1])
    sid = _set_with_sling(ld)
    bpy.ops.fresing.gear_leg_set(node=sid, wll="3.2")
    v4 = copy.deepcopy(TABLE) | {"version": 4}
    v4["slings"]["round_sling"]["rows"][2]["colour"] = "#00A000"
    _write(lib, v4)
    BL.library(force=True)
    log = []
    ui_gear.draw_sling(_Lay(log), bpy.context, ld, GN.graph(ld), sid)
    assert ("menu", "FRESING_MT_gear_sling_size", "3.2 t · blue · 62 mm") in log
    assert ("menu", "FRESING_MT_gear_sling_length", "3 m") in log
    assert ("label", "From: Example Lifting Ltd slings v3") in log
    assert ("op", "fresing.gear_slings_use_newer", "Use the new one") in log
    assert any(x[0] == "label" and x[1].startswith("Example Lifting Ltd slings v4 is newer") for x in log)


def test_every_size_the_list_offers_the_button_takes(library):            # task 0833c, finding 20
    GN, BL, _o, ST = _m()
    lib, _f = library
    lbs = [2650, 5000, 5300, 6300, 8400, 9000, 10600, 13200, 16800, 21200]
    d = {**copy.deepcopy(TABLE), "name": "Example US", "id": "us", "units": {"mass": "lb", "length": "ft"}, "slings": {
        "round_sling": {"rows": [{"wll": x, "colour": "green", "width": 60, "thickness": 9} for x in lbs],
                        "lengths": [7, 10]}}}
    _write(lib, d)
    BL.library(force=True)
    table = next(t for t in ST.tables() if t.name == "Example US")
    keep, ST.in_use = ST.in_use, lambda force=False: table
    try:
        _sc, ld = _load()
        s = _set_with_sling(ld)
        seen = []

        class Op:
            node = wll = length = ""

        class Lay:
            def operator(self, _id, text="", icon=""):
                seen.append(Op())
                return seen[-1]

            def separator(self):
                pass

        class Menu:
            layout = Lay()
        for cls in (bpy.types.FRESING_MT_gear_sling_size, bpy.types.FRESING_MT_gear_sling_length):
            cls.draw(Menu(), bpy.context)
        sizes, lengths = [o.wll for o in seen if o.wll], [o.length for o in seen if o.length]
        assert len(sizes) == len(lbs) and len(lengths) == 2
        for x, w in zip(lbs, sizes):
            assert bpy.ops.fresing.gear_leg_set("EXEC_DEFAULT", node=s, wll=w) == {"FINISHED"}
            assert _node(ld, s)["wll"] == pytest.approx(x * 0.45359237 / 1000, abs=1e-6)
        for x in lengths:
            assert bpy.ops.fresing.gear_leg_set("EXEC_DEFAULT", node=s, length=x) == {"FINISHED"}
            assert ST.length_listed("round_sling", _node(ld, s), table)
    finally:
        ST.in_use = keep
