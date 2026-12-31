"""Task 0657e in the app (Blender as a Python module): a chain's and a wire rope's Size picked from the company's table in
the Lifting gear window – stamped, undone nowhere but in its own step, on every leg a folded node stands for –, new ones
from the strip and the cards, a newer table, the table window's chain and rope pages, and what is drawn: the links and
the rope in the row's size, the set's tag in its colour. The library, the table's folder and the load as in
``test_sling_tables``; the clicks in the real app: ``tools/ui_test_sling_table.py``."""

from __future__ import annotations

import copy

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import test_gear_rating_0833a_app as B  # noqa: E402
import test_sling_tables as T  # noqa: E402

from fresing_render.core import lifting_gear_list as GLL  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402
from fresing_render.core import sling_standard as SS  # noqa: E402

registered = T.registered
STEEL = {
    "chain": {"rows": [{"grade": 8, "diameter": 7, "wll": 1.5}, {"grade": 8, "diameter": 10, "wll": 3.15, "wll2": 4.25,
                                                                "wll4": 6.7, "colour": "red", "default": True},
                       {"grade": 8, "diameter": 20, "wll": 12.5, "colour": "#1E88E5"},
                       {"grade": 10, "diameter": 10, "wll": 4, "colour": "blue"}], "lengths": [1, 2, 3]},
    "wire_rope": {"rows": [{"diameter": 14, "wll": 2.12}, {"diameter": 32, "wll": 11, "colour": "green"}],
                  "lengths": [2, 3]},
}
NAME = T.TABLE["name"]


def _table(version=3, **kinds):
    d = copy.deepcopy(T.TABLE) | {"version": version}
    d["slings"] = {**d["slings"], **copy.deepcopy(STEEL), **kinds}
    return d


@pytest.fixture()
def library(tmp_path, monkeypatch):
    """``test_sling_tables``' library, its table with chains and wire ropes too."""
    _GN, BL, _o, ST = T._m()
    lib = tmp_path / "Lifting equipment"
    lib.mkdir()
    T._write(lib, _table())
    monkeypatch.setattr(BL, "user_folders", lambda: [str(lib)])
    monkeypatch.setattr(ST, "chosen", lambda: "")
    BL.library(force=True)
    yield lib
    monkeypatch.undo()
    BL.library(force=True)


def _pick(nid, **kw):
    return bpy.ops.fresing.gear_leg_set(node=nid, **kw)


@pytest.mark.parametrize("kind,units", [("chain", "kg lb m"), ("wire", "lb kg m"),
                                        ("chain", "kg m ft"), ("wire", "kg ft m")])
def test_conflicting_units_leave_the_leg_in_place_but_unrated(library, kind, units):
    from fresing_render.blender import gear_rating as RT, lifting_path as LP
    from fresing_render.core import lifting
    from test_sling_steel import _steel_file

    GN, BL, _o, ST = T._m()
    table = {**_steel_file("kg m"), "name": NAME}
    T._write(library, table)
    std = ST.in_use(force=True)
    g = LS.Graph()
    hook = g.add("crane_hook")
    leg = g.add(kind, length=3.0)
    node = g.node(leg)
    node.update(SS.stamp_row(node, kind, std.rows[SS.table_kind(kind)][0], std))
    g.link(hook, leg)
    g.link(leg, g.add("lift_point"))
    sc, crane, ld = B._box(1.0, g, ((0.0, 0.0),))
    B._hang(sc, crane, ld)
    saved = ld[GN.KEY], ld.rig_result
    valid_key = LP._plan_key(sc, crane, ld)
    assert B._window(ld)[0] > 0 and RT.fresh()
    assert any(r.id == "C4" and r.use for r in LP.live_rows(sc, crane, ld, force=True))

    T._write(library, {**table, "units": units})
    assert not ST.tables(force=True) and ST.table_for(kind).builtin
    assert LP._plan_key(sc, crane, ld) != valid_key
    why, = next(it for it in BL.library() if it.name == NAME).problems
    assert not RT.fresh()
    RT.again()
    assert why in GN.STATE["summary"] and not GN.STATE["res"]
    use, gear = B._list(ld)
    assert not use and why in gear.problem
    rows = [r for r in LP.live_rows(sc, crane, ld, force=True) if r.id in ("C2", "C3", "C4")]
    assert rows and all(r.status == lifting.NOT_CHECKED and r.use is None and why in r.words for r in rows)
    assert (ld[GN.KEY], ld.rig_result) == saved and ld.rig_state == "HUNG"

    # An unrelated revision cannot invalidate a leg that carries its own size and WLL.
    T._write(library, {**table, "units": units, "version": 2})
    BL.library(force=True)
    assert LP._plan_key(sc, crane, ld) == valid_key
    assert B._window(ld)[0] > 0


def test_a_chain_size_is_picked_and_stamped(library):
    _sc, ld = T._load()
    nid = T._set_with_sling(ld, "chain", grade=8, diameter=10, length=2.5)
    _GN, _BL, _o, ST = T._m()
    n = T._node(ld, nid)
    n.pop("wll", None)
    assert ST.size_words("chain", n, ST.in_use()) == "10 mm · grade 8 · 3.15 t"
    assert ST.from_line("chain", n, ST.in_use()) == f"Not from a table – pick a size from {NAME} · 2.5 m is not in your list"
    assert _pick(nid, diameter="20.0", grade="8") == {"FINISHED"}
    n = T._node(ld, nid)
    assert (n["diameter"], n["grade"], n["wll"], n["colour"], n["length"]) == (20, 8, 12.5, "#1E88E5", 2.5)
    assert ST.size_words("chain", n) == "20 mm · grade 8 · 12.5 t · blue tag"
    assert ST.from_line("chain", n, ST.in_use()).startswith(f"From: {NAME} v3")
    assert GLL.label("chain", n) == f"Chain leg 20 mm grade 8 – {NAME}"
    assert _pick(nid, length="3") == {"FINISHED"} and T._node(ld, nid) == {**n, "length": 3.0}
    with pytest.raises(ValueError, match="has no chain sling of 13 mm grade 8"):
        ST.stamp_node(ld, nid, diameter=13, grade=8)


def test_only_a_length_leaves_an_unstamped_chain_or_rope_as_it_is(library):
    _sc, ld = T._load()
    for kind, num in (("chain", {"grade": 8, "diameter": 13}), ("wire", {"diameter": 16})):
        nid = T._set_with_sling(ld, kind, **num)
        was = dict(T._node(ld, nid))
        assert _pick(nid, length="2") == {"FINISHED"}
        assert T._node(ld, nid) == {**was, "length": 2.0}


def test_the_built_in_sizes_are_offered_when_the_table_has_none(library, monkeypatch):
    _GN, BL, _o, ST = T._m()
    T._write(library, T.TABLE)                                      # slings only
    BL.library(force=True)
    assert ST.in_use().name == NAME and ST.table_for("chain").builtin and ST.table_for("wire").builtin
    _sc, ld = T._load()
    nid = T._set_with_sling(ld, "wire", diameter=16)
    assert _pick(nid, diameter="26.0") == {"FINISHED"}
    n = T._node(ld, nid)
    assert n["diameter"] == 26 and "std" not in n
    assert ST.from_line("wire", {**n, "length": 3.0}, ST.in_use()) == "From: planning sizes (built-in)"
    assert ST.from_line("chain", {"length": 3.0}, ST.in_use()) == "From: EN 818-4 sizes (built-in)"
    assert ST.new_numbers("chain", None) is None                    # a new chain from the strip: as before


def test_a_folded_node_changes_every_leg_it_stands_for(library):
    """The canvas says 'Changes go to all 4 chain legs'. Before 0657e the size went to the first one only – for slings too."""
    _sc, ld = T._load()
    GN = T._m()[0]
    for kind, num, pick, key in (("chain", {"grade": 8, "diameter": 10}, {"diameter": "20", "grade": "8"}, "diameter"),
                                 ("round_sling", {"wll": 2.0}, {"wll": "3.2"}, "wll")):
        g = LS.Graph()
        hook = g.add("crane_hook")
        ids = [g.add(kind, length=3.0, **num) for _ in range(4)]
        for i, x in enumerate(ids):
            g.link(hook, x, i)
            g.link(x, g.add("lift_point", name="ABCD"[i]))
        GN.STATE["open"].clear()
        GN.canvas(None, ld)
        GN.set_graph(ld, g, "card")
        assert len(GN.mirrors(ids[0], GN.graph(ld))) == 4
        assert _pick(ids[0], **pick) == {"FINISHED"}
        assert len({T._node(ld, x)[key] for x in ids}) == 1 and T._node(ld, ids[3])["std"]["name"] == NAME
        assert _pick(ids[0], length="2") == {"FINISHED"}
        assert {T._node(ld, x)["length"] for x in ids} == {2.0}
        GN.unfold(ids[0])
        assert _pick(ids[0], length="1") == {"FINISHED"}
        assert [T._node(ld, x)["length"] for x in ids] == [1.0, 2.0, 2.0, 2.0]


def test_new_chains_from_the_strip_and_the_cards(library):
    _GN, _BL, ops, ST = T._m()
    n = ST.new_numbers("chain", None)
    assert (n["diameter"], n["wll2"], n["colour"], n["std"]["id"]) == (10, 4.25, "red", "example-0657b")
    assert ST.new_numbers("wire", None)["diameter"] == 14           # no Default row: the one nearest 2 t
    g = ops.card_graph("4 legs")                                    # 10 mm grade 8: the table has it
    chains = [x for x in LS.flatten(g).nodes if x["kind"] == "chain"]
    assert len(chains) == 4 and all(x["std"]["id"] == "example-0657b" and x["diameter"] == 10 for x in chains)
    assert not LS.rate(g, 30).problems
    g = LS.template("2 legs", diameter=13, grade=8)                 # it keeps no 13 mm: the next that carries as much
    ST.stamp_new(g)
    assert {x["diameter"] for x in g.nodes if x["kind"] == "chain"} == {20}
    g = LS.template("2 legs", diameter=32, grade=8)                 # nothing it keeps carries as much: as it was
    assert ST.stamp_new(g) == 0 and all("std" not in x for x in g.nodes)


def test_a_newer_table_of_chains_is_offered_and_taken(library):
    _sc, ld = T._load()
    _GN, BL, _o, ST = T._m()
    nid = T._set_with_sling(ld, "chain", grade=8, diameter=10)
    _pick(nid, diameter="10", grade="8")
    assert ST.newer_line(ld, nid) == ("", "")
    v4 = _table(4)
    v4["slings"]["chain"]["rows"][1].update(wll=3.0, wll2=4.0, colour="green")
    T._write(library, v4)
    BL.library(force=True)
    words, table = ST.newer_line(ld, nid)
    assert words == f"{NAME} v4 is newer – 10 mm grade 8 is now 3 t, 4 t on 2 legs, green tag"
    assert T._node(ld, nid)["wll"] == 3.15
    assert bpy.ops.fresing.gear_slings_use_newer(table=table) == {"FINISHED"}
    n = T._node(ld, nid)
    assert (n["wll"], n["wll2"], n["colour"], n["std"]["version"]) == (3.0, 4.0, "green", 4)
    v5 = _table(5)
    del v5["slings"]["chain"]["rows"][1]
    T._write(library, v5)
    BL.library(force=True)
    assert ST.newer_line(ld, nid)[0] == f"{NAME} v5 is newer – it has no 10 mm grade 8 any more"


def test_the_gear_windows_rows_and_lists(library, monkeypatch):
    _sc, ld = T._load()
    GN, _BL, ops, ST = T._m()
    from fresing_render.blender import ui, ui_gear
    monkeypatch.setattr(ui, "wrap", lambda layout, context, text, **k: (layout.label(text=text), layout)[1])
    monkeypatch.setattr(ops, "_ld", lambda context: ld)
    for kind, num, size, first in (("chain", {"grade": 10, "diameter": 10, "wll": 4}, "10 mm · grade 10 · 4 t", "7 mm · grade 8 · 1.5 t"),
                                   ("wire", {"diameter": 14, "wll": 2.12}, "14 mm · 2.12 t", "14 mm · 2.12 t")):
        nid = T._set_with_sling(ld, kind, **num)
        log = []
        ui_gear.draw_sling(T._Lay(log), bpy.context, ld, GN.graph(ld), nid)
        assert ("menu", "FRESING_MT_gear_sling_size", size) in log
        for menu, want in ((ops.FRESING_MT_gear_sling_size, first), (ops.FRESING_MT_gear_sling_length, "2 m")):
            log = []
            menu.draw(type("M", (), {"layout": type("L", (T._Lay,), {"separator": lambda s: None})(log)})(), bpy.context)
            assert any(x[0] == "op" and x[2] == want for x in log), log


# --- the table window ---------------------------------------------------------------------------------------------------------

def test_the_table_windows_chain_and_rope_pages(library, monkeypatch):
    from fresing_render.blender import form_window as fw
    from fresing_render.blender import ops_sling_tables as O
    from fresing_render.blender import ui_sling_tables as U
    import test_sling_tables_window as W
    O._S.update(draft=None, ask=None)
    O.new_table()
    fw.make_group(bpy.types.FRESING_OT_sling_tables)
    g = fw.data("fresing.sling_tables")
    try:
        g.kind = "chain"
        texts, buttons = W._texts(O)
        assert "No row of this kind yet: Add row." in texts and "fresing.sling_table_fill" in buttons
        assert bpy.ops.fresing.sling_table_fill() == {"FINISHED"} and "certificates" in O._S["message"]
        d = O.draft()
        assert len(d.rows()) == 10 and {r.grade for r in d.rows()} == {8}
        bpy.ops.fresing.sling_table_fill()
        assert O._S["bad"] and len(d.rows()) == 10
        bpy.ops.fresing.sling_table_pick(index=2)
        assert (g.row_diameter, g.row_grade, round(g.row_wll, 2), g.row_wll2, round(g.row_wll4, 2)) == (10, "8", 3.15, 4.25, 6.7)
        g.row_grade = "10"
        g.row_wll, g.row_wll2, g.row_wll4 = 4.0, 5.6, 8.4
        g.row_colour = "blue"
        r = d.row()
        assert (r.grade, r.diameter, r.wll, r.wll2, r.wll4, r.colour) == (10, 10, 4.0, 5.6, 8.4, "blue")
        assert U.row_text(r) == "10 mm  ·  grade 10  ·  4 t  ·  2 legs 5.6 t  ·  3–4 legs 8.4 t  ·  blue tag"
        g.kind = "wire_rope"
        assert bpy.ops.fresing.sling_table_add() == {"FINISHED"}
        assert (g.row_diameter, round(g.row_wll, 2)) == (16, 2.7) and U.row_text(d.row()) == "16 mm  ·  2.7 t"
        assert d.problems() == []
        W._texts(O)
    finally:
        O._S.update(draft=None, ask=None, message="", bad=False)


# --- drawn ----------------------------------------------------------------------------------------------------------------------

def _drawn(kind, legs=1, **row):
    """Legs of that size on the AT-100's hook with a box: (across the leg halfway, the tag's materials, its words)."""
    from fresing_render.blender import lifting_inhook as HK, lifting_rig as RG, logic
    import test_lifting_in_hook_app as H
    _GN, _BL, _o, ST = T._m()
    g = LS.Graph()
    hook, link = g.add("crane_hook"), g.add("master_link", wll=12.0, mass=5.0)
    g.link(hook, link)
    for _ in range(legs):
        leg = g.add(kind, length=3.0, **({"grade": 8, "diameter": 10} if kind == "chain" else {"diameter": 16}))
        if row:
            n = g.node(leg)
            n.update(ST.stamped(n, kind, std=ST.in_use(), length=3.0, **row))
        sh, end = g.add("shackle", wll=12.0), g.add("lift_point")
        for a, b in ((link, leg), (leg, sh), (sh, end)):
            g.link(a, b)
    sc, c, ld = B._box(1.0, g, ((0.0, 0.0),) if legs == 1 else ((0.0, -0.5), (0.0, 0.5)))
    B._hang(sc, c, ld)
    ob = next(o for o in bpy.data.objects if o.name.startswith(RG.SLING + ld.name))
    P = H.near_mesh(ob).verts
    z0, z1 = P[:, 2].min(), P[:, 2].max()
    mid = P[np.abs(P[:, 2] - (z0 + 0.45 * (z1 - z0))) < 0.25]     # two legs lean along y: x is across them
    top = next(o for o in bpy.data.objects if o.name == f"{RG.LINK}{ld.name}")
    logic.world(top)
    return (np.ptp(mid[:, 0]) if legs == 2 else max(np.ptp(mid[:, 0]), np.ptp(mid[:, 1]))), [m.name.removeprefix("FR ") for m in top.data.materials if m], HK.legs_of(ld)[1]["tag"]


def test_a_stamped_chain_leg_draws_its_link_size_and_its_tag(library):
    w10, plain, tag = _drawn("chain")
    assert 3.0 * 0.010 < w10 < 4.0 * 0.010 and tag == "3.15 t"      # a link is about 3.4 to 3.7 d wide
    assert "Gear rated-load plate" in plain and not any(m.startswith("Gear tag") for m in plain)
    w20, mats, tag = _drawn("chain", diameter=20, grade=8)
    assert abs(w20 / w10 - 2.0) < 0.05 and tag == "12.5 t"
    assert "Gear tag #1E88E5" in mats and "Gear rated-load plate" not in mats


def test_a_stamped_wire_rope_draws_its_size(library):
    w16 = _drawn("wire", 2)[0]                      # (one rope alone has its eye in the hook: no link, no tag)
    w32, mats, tag = _drawn("wire", 2, diameter=32)
    assert 0.015 < w16 < 0.019 and abs(w32 / w16 - 2.0) < 0.1 and tag == "2 x 11 t"
    assert f"Gear tag {SS.NAMES['green']}" in mats
