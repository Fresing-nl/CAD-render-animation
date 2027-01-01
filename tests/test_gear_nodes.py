"""Task 0545 – the lifting-gear canvas in Blender (as a Python module): the canvas made from the set's text and back
without loss, a snap / in between / refusal, a move with its branch, the remove rules, paste, the Client view,
register / unregister / register, save + reopen, a file without the tree types, a Shader editor untouched, the undo
marks, the strip and the speed of a drop. What needs a window (the drawing, the drag mark, Ctrl+Z in the app, the
strip's clicks) is checked by ``tools/ui_test_gear_nodes.py``."""
from __future__ import annotations

import json
import os
import sys
import time

import pytest

bpy = pytest.importorskip("bpy")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gear_sets  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.core import gear_layout as GL  # noqa: E402
from fresing_render.core import lifting_set as LS  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def GN():
    from fresing_render.blender import gear_nodes
    return gear_nodes


def _fresh(set_name="c", fold=False):
    """A new file with the set on the scene. ``fold``: alike branches fold "× n" (task 0548) – off for the checks of
    0545, which reach every node of a 4-leg set."""
    bpy.ops.wm.read_homefile(use_empty=True)
    gn = GN()
    gn.STATE.update({"g_text": None, "g": None, "last_sel": None, "msg": "", "fold_on": fold, "open": {}})
    sc = bpy.context.scene
    g = gear_sets.SETS[set_name]() if set_name else LS.Graph()
    t = gn.canvas(None, sc)
    gn.set_graph(sc, g)
    return sc, t, gn


def _shape(g):
    """A set as plain data, sorted: ids, kinds, settings and links."""
    d = g.data() if hasattr(g, "data") else g
    return (sorted(json.dumps(n, sort_keys=True) for n in d["nodes"]),
            sorted(json.dumps(k, sort_keys=True) for k in d["links"]))


def _node(t, gid):
    return next(n for n in t.nodes if n.get(GN().GID) == gid)


def _canvas_matches(t, g):
    gn = GN()
    want = gn.expected(g)
    have = {n.get(gn.GID): n for n in t.nodes}
    assert set(have) == set(want)
    for gid, (x, y) in want.items():
        n = have[gid]
        assert abs(n.location.x - x) < 1e-3 and abs(n.location.y - y) < 1e-3, gid
        assert gn.KIND_OF[n.bl_idname] == g.kind(gid)


# --------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name", sorted(gear_sets.SETS))
def test_canvas_and_text_without_loss(name):
    sc, t, gn = _fresh(name)
    g0 = gear_sets.SETS[name]()
    g = gn.graph(sc)
    assert _shape(g) == _shape(g0)                         # the text holds the set as it was given
    _canvas_matches(t, g)
    assert gn.reconcile() in (None,)                      # nothing changed: nothing done
    assert _shape(gn.graph(sc)) == _shape(g0)
    assert not any("pos" in n for n in json.loads(sc[gn.KEY])["nodes"])


def test_the_tree_is_one_derived_canvas():
    sc, t, gn = _fresh("a")
    assert t.bl_idname == gn.TREE and t.name == gn.CANVAS
    assert gn.load_of(t) == sc
    # the canvas thrown away and made again from the text: the same
    bpy.data.node_groups.remove(t)
    t2 = gn.canvas(None, sc)
    _canvas_matches(t2, gn.graph(sc))


def test_add_snaps_below_in_between_and_refuses_in_words():
    sc, t, gn = _fresh("b")
    g = gn.graph(sc)
    hook = g.starts()[0]["id"]
    # below: a lift point's shackle takes one, the shackle under the hook is full -> in between
    r = gn.add("swivel", under=hook)
    assert r.ok, r
    g2 = gn.graph(sc)
    assert g2.kind(GL.kids(g2, hook)[0]) == "swivel"
    _canvas_matches(t, g2)
    assert gn.selected() == r.id
    # refused: nothing hangs below a lift point; the text stays as it was
    lp = next(n["id"] for n in g2.nodes if n["kind"] == "lift_point")
    before = sc[gn.KEY]
    r2 = gn.add("shackle", under=lp)
    assert not r2.ok and "lift point is an end" in r2.message
    assert sc[gn.KEY] == before and gn.STATE["msg_bad"]
    # nothing selected: plain words
    gn.select_node(None)
    r3 = gn.add("shackle")
    assert not r3.ok and r3.message == gn.NOTHING_SELECTED
    # a start with nothing selected: a second hook beside the first (tandem)
    r4 = gn.add("crane_hook")
    assert r4.ok and len(gn.graph(sc).starts()) == 2


def test_an_empty_canvas_starts_with_a_hook():
    sc, t, gn = _fresh(None)
    assert len(t.nodes) == 0
    r = gn.add("crane_hook")
    assert r.ok and len(t.nodes) == 1
    r = gn.add("master_link", under=r.id)
    assert r.ok and len(t.nodes) == 2


def test_shift_a_a_new_node_snaps_under_the_nearest():
    sc, t, gn = _fresh("b")
    g = gn.graph(sc)
    hook = g.starts()[0]["id"]
    target = _node(t, hook)
    n = t.nodes.new(gn.IDNAME["swivel"])
    n.location = (target.location.x + 10, target.location.y - 5)
    what = gn.reconcile()
    assert what[0] == "new" and what[3] is True
    g2 = gn.graph(sc)
    assert len(g2.nodes) == len(g.nodes) + 1
    assert g2.kind(GL.kids(g2, hook)[0]) == "swivel"        # the hook was full: in between
    assert gn.selected() == GL.kids(g2, hook)[0]
    # a new node on a full quad set: refused in words, taken away
    qs_set = gn.graph(sc)
    ml = next(x["id"] for x in qs_set.nodes if x["kind"] == "master_link")
    m = _node(t, ml)
    n = t.nodes.new(gn.IDNAME["chain"])
    n.location = (m.location.x, m.location.y)
    gn.reconcile()
    assert gn.STATE["msg_bad"] and "full" in gn.STATE["msg"] and "quad set" in gn.STATE["msg"]
    assert _shape(gn.graph(sc)) == _shape(g2)
    _canvas_matches(t, g2)
    # a new node far from every node: taken away, said so
    n = t.nodes.new(gn.IDNAME["shackle"])
    n.location = (5000, 5000)
    gn.reconcile()
    assert len(gn.graph(sc).nodes) == len(g2.nodes) and gn.STATE["msg_bad"]
    _canvas_matches(t, gn.graph(sc))


def test_a_move_takes_its_branch_and_a_refused_move_is_put_back():
    sc, t, gn = _fresh("c")
    g = gn.graph(sc)
    legs = [n["id"] for n in g.nodes if n["kind"] == "chain"]
    hoist = next(n["id"] for n in g.nodes if n["kind"] == "hoist")
    # a leg onto the hoist: the hoist is full -> in between is refused for a node with a branch -> put back
    n = _node(t, legs[0])
    h = _node(t, hoist)
    n.location = (h.location.x + 5, h.location.y - 2)
    gn.reconcile()
    assert _shape(gn.graph(sc)) == _shape(g)
    _canvas_matches(t, g)
    # a lift point's shackle onto another leg's lift point: refused (an end)
    lps = [n["id"] for n in g.nodes if n["kind"] == "lift_point"]
    sh = GL.parents(g, lps[0])[0]
    a, b = _node(t, sh), _node(t, lps[1])
    a.location = (b.location.x, b.location.y)
    gn.reconcile()
    assert _shape(gn.graph(sc)) == _shape(g) and "end" in gn.STATE["msg"]
    # dropped nowhere: put back
    _node(t, legs[0]).location = (9000, 9000)
    gn.reconcile()
    assert _shape(gn.graph(sc)) == _shape(g)


def test_moving_a_branch_onto_a_free_place():
    sc, t, gn = _fresh("a")
    g = gn.graph(sc)
    qs = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    legs = GL.kids(g, qs)
    # take one leg's lift point (and nothing else) off, then move a whole leg under another leg's shackle? refused
    # (a leg cannot hang from a leg's lift point). Move a shackle + lift point under another shackle: full -> refused
    sh = [n["id"] for n in g.nodes if n["kind"] == "shackle"]
    a = _node(t, sh[0])
    other = _node(t, legs[1])
    a.location = (other.location.x, other.location.y)
    what = gn.reconcile()
    assert what[0] == "move"
    g2 = gn.graph(sc)
    # the chain leg holds one: full, the shackle (with a lift point below) cannot go in between -> put back
    assert _shape(g2) == _shape(g)
    # remove a leg's shackle + point, then move the other's shackle there: it moves with its lift point
    free_leg = GL.parents(g2, sh[1])[0]
    for x in (GL.kids(g2, sh[1])[0], sh[1]):              # the lift point, then its shackle: the leg is free
        assert GL.remove(g2, x)[0]
    gn.set_graph(sc, g2)
    g3 = gn.graph(sc)
    assert not GL.kids(g3, free_leg)
    lp_under = GL.kids(g3, sh[0])
    a, b = _node(t, sh[0]), _node(t, free_leg)
    a.location = (b.location.x, b.location.y)
    what = gn.reconcile()
    g4 = gn.graph(sc)
    assert what[0] == "move" and what[3] is True
    assert GL.parents(g4, sh[0]) == [free_leg] and GL.kids(g4, sh[0]) == lp_under
    _canvas_matches(t, g4)


def test_x_follows_the_remove_rules():
    sc, t, gn = _fresh("b")
    g = gn.graph(sc)
    hoist = next(n["id"] for n in g.nodes if n["kind"] == "hoist")
    # in a chain: the rest moves up
    t.nodes.remove(_node(t, hoist))
    gn.reconcile()
    g2 = gn.graph(sc)
    assert g2.node(hoist) is None and len(g2.nodes) == len(g.nodes) - 1
    assert "moved up" in gn.STATE["msg"]
    _canvas_matches(t, g2)
    # with several below: it and everything only below it
    ml = next(n["id"] for n in g2.nodes if n["kind"] == "master_link")
    t.nodes.remove(_node(t, ml))
    gn.reconcile()
    g3 = gn.graph(sc)
    assert len(g3.nodes) == 2 and "Removed with the" in gn.STATE["msg"]
    # the last start stays
    t.nodes.remove(_node(t, g3.starts()[0]["id"]))
    gn.reconcile()
    g4 = gn.graph(sc)
    assert len(g4.starts()) == 1 and gn.STATE["msg_bad"]
    _canvas_matches(t, g4)


def test_x_on_a_leg_of_a_frame_hung_by_two():
    sc, t, gn = _fresh("s")
    g = gn.graph(sc)
    sp = next(n["id"] for n in g.nodes if n["kind"] == "spreader")
    legs = GL.parents(g, sp)
    assert len(legs) == 2
    t.nodes.remove(_node(t, legs[0]))
    gn.reconcile()
    g2 = gn.graph(sc)
    assert g2.node(sp) is not None and GL.parents(g2, sp) == [legs[1]]
    assert "other leg" in gn.STATE["msg"]
    assert LS.problems(g2) == []
    _canvas_matches(t, g2)


def test_paste_snaps_like_a_new_piece():
    sc, t, gn = _fresh("b")
    g = gn.graph(sc)
    hook = g.starts()[0]["id"]
    sh = GL.kids(g, hook)[0]
    # a pasted copy of the shackle under the hook, dropped on the hook: in between
    n = t.nodes.new(gn.IDNAME["shackle"])
    n[gn.FROM] = sh
    h = _node(t, hook)
    n.location = (h.location.x, h.location.y)
    what = gn.reconcile()
    assert what[0] == "paste" and what[3] is True
    g2 = gn.graph(sc)
    assert len(g2.nodes) == len(g.nodes) + 1
    _canvas_matches(t, g2)
    # pasted away from the set: under the piece selected before
    lp = next(x["id"] for x in g2.nodes if x["kind"] == "lift_point")
    leg = next(x["id"] for x in g2.nodes if x["kind"] == "chain")
    gn.STATE["last_sel"] = leg
    del lp
    n = t.nodes.new(gn.IDNAME["shackle"])
    n[gn.FROM] = sh
    n.location = (8000, 8000)
    what = gn.reconcile()
    assert what[0] == "paste" and what[2] == leg            # under the leg, in between it and its shackle
    g3 = gn.graph(sc)
    assert len(g3.nodes) == len(g2.nodes) + 1 and g3.kind(GL.kids(g3, leg)[0]) == "shackle"
    assert GL.kids(g3, GL.kids(g3, leg)[0]) == GL.kids(g2, leg)
    _canvas_matches(t, g3)


def test_the_client_view_puts_everything_back():
    from fresing_render.blender import lock
    sc, t, gn = _fresh("c")
    g = gn.graph(sc)
    was = lock.ON[0]
    lock.ON[0] = True
    try:
        lp = next(n["id"] for n in g.nodes if n["kind"] == "lift_point")
        t.nodes.remove(_node(t, lp))
        assert gn.reconcile() == ("client",)
        _node(t, g.starts()[0]["id"]).location = (3000, 3000)
        assert gn.reconcile() == ("client",)
        r = gn.add("shackle", under=g.starts()[0]["id"])
        assert not r.ok and r.message == gn.CLIENT
        assert _shape(gn.graph(sc)) == _shape(g)
        _canvas_matches(t, g)
    finally:
        lock.ON[0] = was


def test_hooks_hear_of_changes_and_clicks():
    sc, t, gn = _fresh("a")
    heard = []
    gn.ON_CHANGE.append(lambda load, g, what: heard.append((load.name, what, len(g.nodes))))
    try:
        g = gn.graph(sc)
        r = gn.add("crane_hook")
        assert r.ok and heard[-1][1] == "tandem" and heard[-1][2] == len(g.nodes) + 1
        assert gn.select_node(r.id) and gn.selected() == r.id
        assert not gn.select_node("nope") and gn.selected() is None
    finally:
        gn.ON_CHANGE.clear()


def test_dots_and_use_from_the_load():
    sc, t, gn = _fresh("a")
    gn.LOAD_INPUT.append(lambda load: (3000.0, 30.0))
    try:
        gn.solve(gn.graph(sc), sc)
        res = gn.STATE["res"]
        assert res and all(v[0] in ("ok", "warn", "bad") for v in res.values())
        assert any(v[1] is not None and v[1] > 0 for v in res.values())
        assert gn.STATE["summary"].startswith("Rating")
        g = gn.graph(sc)
        hook = g.starts()[0]                         # a hook without a WLL of its own: the set's dot, no %
        assert "wll" not in hook and res[hook["id"]][1] is None
        sc.pop(gn.KEY, None)
        gn.set_graph(sc, gear_sets.c_0478_b())
        gn.solve(gn.graph(sc), sc)
        hook = gn.graph(sc).starts()[0]              # with one: its own use of its own WLL, not the set's
        own = sum(LS.numbers(n).mass for n in gn.graph(sc).nodes if n["kind"] in LS.HEAVY)
        assert own > 100.0                           # task 0833a: the hoist's own mass hangs on the hook too
        assert gn.STATE["res"][hook["id"]][1] == pytest.approx((3000.0 + own) / (hook["wll"] * 1000.0))
    finally:
        gn.LOAD_INPUT.clear()
    gn.solve(gn.graph(sc), sc)
    assert all(v[1] is None for v in gn.STATE["res"].values())


def test_the_summary_has_no_tick_when_the_load_nears_or_passes_the_rating():
    """Owner, task 0546: "Rating 5.00 t · load 6 t" got a green tick. The tick only below 80 % of the rating, the
    warning sign from 80 %, red when the rating is below the load – in the canvas header and in the window's words."""
    sc, t, gn = _fresh("a")
    sc.pop(gn.KEY, None)
    gn.set_graph(sc, gear_sets.c_0478_b())
    gn.LOAD_INPUT.append(lambda load: (1000.0, 30.0))
    try:
        gn.solve(gn.graph(sc), sc)
        rating = float(gn.STATE["summary"].split()[1]) * 1000.0
        assert rating > 0
        looks = {}
        for share in (0.5, 0.9, 1.2):
            gn.LOAD_INPUT[-1] = lambda load, kg=share * rating: (kg, 30.0)
            gn.solve(gn.graph(sc), sc)
            assert gn.STATE["summary"].startswith("Rating"), gn.STATE["summary"]
            looks[share] = (gn.STATE["summary_state"], gn.summary_look())
    finally:
        gn.LOAD_INPUT.clear()
    assert looks[0.5] == ("ok", ("CHECKMARK", False))
    assert looks[0.9] == ("warn", ("ERROR", False))
    assert looks[1.2] == ("bad", ("ERROR", True))
    gn.solve(gn.graph(sc), sc)                       # no load: rated, nothing to say against it
    assert gn.summary_look() == ("INFO", False)


def test_node_words_on_two_lines_at_the_panel_size():
    """Owner, task 0546: the node words at least as large as the panel's text – the name on one line, the use % (amber
    from 80 %, red from 100 %) under it, a long name split over both lines, cut with '…' only when there is no room."""
    import blf
    gn = GN()
    blf.size(0, gn.TEXT)
    room = (gn.WIDTH - (6 + gn.PIC + 18) - 4) * 1.0
    lines, cut = gn.node_lines("Bow 4.75 t", 0.93, room)
    assert lines == [("Bow 4.75 t", ""), ("93 %", "warn")] and cut == 0
    assert gn.node_lines("Chain hoist", 1.2, room)[0][1] == ("120 %", "bad")
    assert gn.node_lines("Quad set", 0.5, room)[0][1] == ("50 %", "")
    for name in ("Crane hook 10 t", "Spreader 2 eyes", "Master link 8.5 t"):
        lines, cut = gn.node_lines(name, 0.4, room)
        assert cut == 0 and lines[0][0] == name, (name, lines)
    lines, cut = gn.node_lines("Point 1 · pick its hole", None, room)
    assert [t for t, _c in lines] == ["Point 1", "pick its hole"] and cut == 0
    lines, cut = gn.node_lines("Crane hook 10 t", 0.4, 30.0)       # no room: the number goes first, then '…'
    assert cut == 1 and lines[0][0].endswith("…")


def test_a_collapsed_node_opens_again_and_a_new_node_shows_its_kind():
    """Blender's arrow in a title strip collapsed a node (the 200 % picture); a node being dropped had no picture."""
    sc, t, gn = _fresh("b")
    g = gn.graph(sc)
    hoist = next(n for n in t.nodes if n.get(gn.GID) == next(x["id"] for x in g.nodes if x["kind"] == "hoist"))
    hoist.hide = True
    gn.reconcile(t)
    assert not any(n.hide for n in t.nodes)
    _canvas_matches(t, gn.graph(sc))
    new = t.nodes.new(gn.IDNAME["swivel"])
    assert gn._data_of(new) == {"kind": "swivel"}
    copy = t.nodes.new(gn.IDNAME["hoist"])
    copy[gn.FROM] = hoist.get(gn.GID)
    assert gn._data_of(copy).get("ref") == "builtin:CH-5"
    t.nodes.remove(new)
    t.nodes.remove(copy)


def test_node_line_names():
    gn = GN()
    assert gn.short_name("shackle", {"wll": 4.75, "style": "bow"}) == "Bow 4.75 t"
    assert gn.short_name("shackle", {"wll": 3.25, "style": "d"}) == "D 3.25 t"
    assert gn.short_name("chain", {"diameter": 10}) == "Chain 10 mm"
    assert gn.short_name("lift_point", {"name": "A"}) == "Point A"
    assert gn.short_name("hoist", {"ref": "builtin:LH-3"}) == "Lever hoist"
    assert gn.short_name("spreader", {"bottom": [[0, 0, 0]] * 4}) == "Spreader 4 eyes"
    for k in LS.KINDS:
        assert gn.short_name(k, {})


def test_undo_passes_over_half_done_steps_and_takes_back_a_refused_drop():
    sc, t, gn = _fresh("a")
    s0 = gn.STATE["skipped"]
    gn.STATE.update({"auto": 0, "taking_back": 0, "text_wins": False})
    gn._after_undo(False)                     # Ctrl+Z onto a step that matches the text: it stays, the text wins
    assert gn.STATE["skipped"] == s0 and gn.STATE["text_wins"]
    gn.reconcile()
    # a half-done canvas (one of Blender's own steps inside a drop) is passed over
    _node(t, gn.graph(sc).starts()[0]["id"]).location = (777, 777)
    gn._after_undo(False)
    assert gn.STATE["skipped"] == s0 + 1
    gn.STATE["auto"] = 0
    gn.STATE["text_wins"] = True
    assert gn.reconcile() == ("text",)
    _canvas_matches(t, gn.graph(sc))
    # a refused drop made by one of Blender's operators: its own step is taken back (never one of the user's)
    k0 = gn.STATE["took_back"]
    lp = next(n["id"] for n in gn.graph(sc).nodes if n["kind"] == "lift_point")
    n = t.nodes.new(gn.IDNAME["shackle"])              # update() marks a Blender step
    assert gn.STATE["blender_step"]
    p = _node(t, lp)
    n.location = (p.location.x, p.location.y)
    gn.reconcile()
    assert gn.STATE["msg_bad"] and gn.STATE["took_back"] == k0 + 1 and gn.STATE["taking_back"] == 1
    gn._after_undo(False)                     # the take-back's undo lands on the step before the drop
    assert gn.STATE["taking_back"] == 0 and gn.STATE["text_wins"]
    gn.reconcile()
    # a refusal with no Blender step behind it (an add from the window) takes nothing back
    gn.add("shackle", under=lp)
    assert gn.STATE["took_back"] == k0 + 1


def test_the_text_wins_after_an_undo():
    sc, t, gn = _fresh("a")
    g = gn.graph(sc)
    n = t.nodes.new(gn.IDNAME["shackle"])              # what a half-done step leaves on the canvas
    n.location = (0, 0)
    gn.STATE["text_wins"] = True
    assert gn.reconcile() == ("text",)
    assert _shape(gn.graph(sc)) == _shape(g)
    _canvas_matches(t, g)


def test_save_and_reopen(tmp_path):
    sc, t, gn = _fresh("s")
    g = gn.graph(sc)
    p = str(tmp_path / "gear.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.wm.open_mainfile(filepath=p)
    sc2 = bpy.context.scene
    t2 = gn.canvas_tree(make=False)
    assert t2 is not None and gn.load_of(t2) == sc2
    assert _shape(gn.graph(sc2)) == _shape(g)
    _canvas_matches(t2, g)
    # the canvas is derived: a stale canvas in a file is made again from the text at load
    g3 = gn.graph(sc2)
    GL.remove(g3, next(n["id"] for n in g3.nodes if n["kind"] == "lift_point"))
    sc2[gn.KEY] = g3.to_json()
    bpy.ops.wm.save_as_mainfile(filepath=p)
    bpy.ops.wm.open_mainfile(filepath=p)
    t3 = gn.canvas_tree(make=False)
    _canvas_matches(t3, gn.graph(bpy.context.scene))
    assert len(t3.nodes) == len(g.nodes) - 1


def test_a_file_without_the_tree_types_and_register_again(tmp_path):
    sc, t, gn = _fresh("a")
    p = str(tmp_path / "gear.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    text = sc[gn.KEY]
    bpy.ops.wm.read_homefile(use_empty=True)
    fresing_render.unregister()
    try:
        assert not gn.FRGearTree.is_registered
        bpy.ops.wm.open_mainfile(filepath=p)               # Blender without the app: the tree is unknown, no crash
        assert bpy.context.scene[gn.KEY] == text
        assert gn.CANVAS in bpy.data.node_groups
    finally:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.register()
    bpy.ops.wm.open_mainfile(filepath=p)                   # with the app again: the canvas is back
    t2 = gn.canvas_tree(make=False)
    _canvas_matches(t2, gn.graph(bpy.context.scene))
    # unregister + register twice in a row: the classes, handlers and keys go and come back
    bpy.ops.wm.read_homefile(use_empty=True)
    fresing_render.unregister()
    fresing_render.register()
    assert gn.FRGearTree.is_registered and gn._on_load in bpy.app.handlers.load_post
    assert bpy.app.handlers.load_post.count(gn._on_load) == 1


def test_a_shader_editor_is_untouched():
    gn = GN()
    bpy.ops.wm.read_homefile(use_empty=True)
    m = bpy.data.materials.new("plain")
    if m.node_tree is None:
        m.use_nodes = True
    names = sorted(n.bl_idname for n in m.node_tree.nodes)
    for c in gn.NODE_CLASSES:
        assert not c.poll(m.node_tree)
    _nu, cats = gn._categories()

    class Ctx:
        class space_data:
            tree_type = "ShaderNodeTree"
    assert not any(c.poll(Ctx) for c in cats)
    assert sorted(n.bl_idname for n in m.node_tree.nodes) == names
    assert not gn.FRGEAR_PT_strip.poll(Ctx)
    th = bpy.context.preferences.themes[0].node_editor
    before = tuple(th.node_backdrop)
    gn._theme()
    assert tuple(th.node_backdrop) == before               # the user's theme is read, never changed


def test_the_strip(tmp_path, monkeypatch):
    gn = GN()
    groups = GL.strip_items()
    titles = [t for t, _ in groups]
    assert titles[:7] == ["Hooks and fixed points", "Links and shackles", "Legs and slings", "Hoists and swivels", "Heave units",
                          "Spreaders", "Ends"]
    cells, h = gn.strip_cells(216, 1.0)
    pics = [c for c in cells if c[0] == "cell"]
    assert len(pics) == sum(len(i) for _t, i in groups) and h > 0
    for k, x0, y0, x1, y1, _p in pics:
        assert 0 <= x0 < x1 <= 216 and y1 > y0
        assert min(x1 - x0 - 8, 96) >= 72                 # the pictures at ~72–96 px at 100 % (note a)
    # 2 columns
    xs = sorted({round(c[1]) for c in pics})
    assert len(xs) == 2
    # the width the user left it at, kept in a small file
    monkeypatch.setenv(gn.STRIP_ENV, str(tmp_path / "strip.json"))
    assert gn.strip_width() == gn.STRIP_WIDTH
    gn._store_width(300)
    assert gn.strip_width() == 300
    (tmp_path / "strip.json").write_text("not json")
    assert gn.strip_width() == gn.STRIP_WIDTH


def _time_drop(n):
    sc, t, gn = _fresh(None)
    g = gear_sets.big(n)
    gn.set_graph(sc, g)
    assert len(t.nodes) == n
    g = gn.graph(sc)
    target = next(x["id"] for x in g.nodes if x["kind"] == "lift_point")
    parent = GL.parents(g, target)[0]
    best = 1e9
    for _ in range(3):
        nn = t.nodes.new(gn.IDNAME["lift_point"])
        p = _node(t, parent)
        nn.location = (p.location.x, p.location.y)
        t0 = time.perf_counter()
        gn.reconcile()
        best = min(best, (time.perf_counter() - t0) * 1000)
    return best


@pytest.mark.parametrize("n,limit", [(41, 50.0), (190, 150.0)])
def test_a_drop_is_quick(n, limit):
    ms = _time_drop(n)
    print(f"drop at {n} nodes: {ms:.1f} ms")
    assert ms <= limit


# --------------------------------------------------------------------------------------------------------------------
# task 0548: the fold "× n"

def _four(gn=None):
    sc, t, gn = _fresh("a", fold=True)
    g = gn.graph(sc)
    qs = next(n["id"] for n in g.nodes if n["kind"] == "quad_set")
    return sc, t, gn, g, qs, GL.kids(g, qs)


def test_a_four_leg_set_shows_one_leg_with_x4_and_nothing_is_saved():
    sc, t, gn, g, qs, legs = _four()
    text = sc[gn.KEY]
    assert len(t.nodes) == 5                                  # hook, quad set, one leg, its shackle, its point
    _canvas_matches(t, g)
    assert gn.folding(g).badge == {legs[0]: 4}
    assert gn.reconcile() is None                             # the folded canvas is no change of the set
    # unfold: four legs; fold again: one. The set's text never changes, nothing of the fold is in the file
    assert gn.unfold(legs[0]) and len(t.nodes) == 14
    _canvas_matches(t, gn.graph(sc))
    assert gn.can_fold() and gn.reconcile() is None
    assert gn.fold_all() and len(t.nodes) == 5 and not gn.can_fold()
    assert sc[gn.KEY] == text
    for idb in (sc, t, bpy.context.scene.world) + tuple(t.nodes):
        if idb is not None:
            assert not any("fold" in k or "open" in k for k in idb.keys()), idb


def test_an_edit_of_a_folded_leg_goes_to_all_four_in_one_write():
    sc, t, gn, g, qs, legs = _four()
    writes = []
    gn.ON_CHANGE.append(lambda load, g, what: writes.append(what))
    try:
        gn.select_node(legs[0])
        assert GL.repeats_words(g, legs[0], gn.folding(g)) == "Changes go to all 4 chain legs – unfold to change one."
        sh = GL.kids(g, legs[0])[0]
        r = gn.add("swivel", under=sh)                        # in between shackle and lift point, on all 4 legs
        assert r.ok and "On all 4 shackles." in r.message, r
        g2 = gn.graph(sc)
        assert sum(1 for n in g2.nodes if n["kind"] == "swivel") == 4
        assert writes == ["snap"]                             # one write: one undo step in the app
        assert len(t.nodes) == 6 and gn.folding(g2).badge == {legs[0]: 4}
        _canvas_matches(t, g2)
        # X on the drawn swivel: the four go (the rest moves up on each leg)
        sw = GL.kids(g2, sh)[0]
        t.nodes.remove(_node(t, sw))
        gn.reconcile()
        g3 = gn.graph(sc)
        assert sum(1 for n in g3.nodes if n["kind"] == "swivel") == 0 and "on all 4 swivels" in gn.STATE["msg"]
        assert len(g3.nodes) == 14 and LS.problems(g3) == []
        # Shift+A dropped on the drawn leg's shackle: a hook between it and the point, on all four
        n = t.nodes.new(gn.IDNAME["hook"])
        sb = _node(t, sh)
        n.location = (sb.location.x, sb.location.y - 40)
        gn.reconcile()
        g4 = gn.graph(sc)
        assert sum(1 for x in g4.nodes if x["kind"] == "hook") == 4, gn.STATE["msg"]
        _canvas_matches(t, g4)
    finally:
        gn.ON_CHANGE.pop()


def test_after_unfold_an_edit_changes_one_leg_and_breaks_it_from_the_group():
    sc, t, gn, g, qs, legs = _four()
    gn.unfold(legs[0])
    sh = GL.kids(g, legs[1])[0]
    r = gn.add("swivel", under=sh)
    assert r.ok and "On all" not in r.message
    g2 = gn.graph(sc)
    assert sum(1 for n in g2.nodes if n["kind"] == "swivel") == 1
    gn.fold_all()                                          # fold again: the other three fold, the changed leg is alone
    fo = gn.folding(g2)
    assert fo.badge == {legs[0]: 3} and legs[1] not in fo.hidden
    assert len(t.nodes) == 5 + 4


def test_selecting_a_folded_away_point_unfolds_its_group():
    sc, t, gn, g, qs, legs = _four()
    pt = GL.kids(g, GL.kids(g, legs[3])[0])[0]
    assert g.kind(pt) == "lift_point" and pt in gn.folding(g).hidden
    assert gn.select_node(pt) and gn.selected() == pt and len(t.nodes) == 14
    # a hovered / selected folded node lights all four legs' points
    gn.fold_all()
    pts = {x["id"] for x in g.nodes if x["kind"] == "lift_point"}
    assert gn.lit_points(legs[0]) == pts and gn.lit_points(qs) == set()
    assert gn.mirrors(legs[0]) == legs


def test_undo_after_a_folded_edit_brings_all_four_back():
    sc, t, gn, g, qs, legs = _four()
    before = sc[gn.KEY]
    sh = GL.kids(g, legs[0])[0]
    assert gn.add("swivel", under=sh).ok
    # what Ctrl+Z does in the app: the text of the step before comes back, the text wins on the canvas
    sc[gn.KEY] = before
    gn.STATE["g_text"] = None
    gn.STATE["text_wins"] = True
    assert gn.reconcile() == ("text",)
    g2 = gn.graph(sc)
    assert sum(1 for n in g2.nodes if n["kind"] == "swivel") == 0 and len(t.nodes) == 5
    _canvas_matches(t, g2)


# --------------------------------------------------------------------------------------------------------------------
# task 0604b: "Round a part" and "Web sling" are nodes like every other piece

def test_web_slings_and_round_parts_are_nodes_and_survive_the_canvas():
    """Before 0604b the canvas had no node class for them and dropped both kinds silently (``GN.build`` →
    ``GN.graph`` lost the slings and their ends)."""
    for name in ("w", "r"):
        sc, t, gn = _fresh(name)
        g0 = gear_sets.SETS[name]()
        kinds = {gn.KIND_OF[n.bl_idname] for n in t.nodes}
        assert {"round_part"} <= kinds and ({"web_sling"} <= kinds or name == "r")
        bpy.data.node_groups.remove(t)
        t2 = gn.canvas(None, sc)                       # made again from the text
        _canvas_matches(t2, gn.graph(sc))
        assert gn.reconcile() is None
        assert _shape(gn.graph(sc)) == _shape(g0)
    assert "FRGear_round_part" in gn.IDNAME.values() and "FRGear_web_sling" in gn.IDNAME.values()
    _nu, cats = gn._categories()
    items = {c.name: [i.nodetype for i in c.items(None)] for c in cats}
    assert "FRGear_web_sling" in items["Legs and slings"]
    assert items["Spreaders and ends"] == ["FRGear_spreader", "FRGear_lift_point", "FRGear_round_part"]


def test_a_round_part_snaps_under_a_web_sling_and_refusals_are_said():
    sc, t, gn = _fresh("w")
    g = gn.graph(sc)
    ends = [n["id"] for n in g.nodes if n["kind"] == "round_part"]
    legs = [n["id"] for n in g.nodes if n["kind"] == "web_sling"]
    got = gn.add("shackle", under=legs[0])             # nothing goes between a sling and its round part
    assert not got.ok and "nothing goes between a sling and its round part" in got.message
    got = gn.add("chain", under=ends[0])               # nothing below a round part
    assert not got.ok and got.message == LS.ROUND_PART_IS_END
    hook = gn.graph(sc).starts()[0]["id"]
    assert LS.wrap_refusals(gn.graph(sc)) == []
    assert _shape(gn.graph(sc)) == _shape(gear_sets.SETS["w"]())
    # a new web sling and its round part from the strip: the next letter
    got = gn.add("web_sling", under=hook)
    assert got.ok
    got2 = gn.add("round_part", under=got.id)
    assert got2.ok
    n = gn.graph(sc).node(got2.id)
    assert n["name"] == "C" and n["hitch"] == "choke" and n["wraps"] == 1
    # task 0656a: a chain and its lift point beside them
    c = gn.add("chain", under=hook)
    assert c.ok and gn.add("lift_point", under=c.id).ok


def test_round_part_node_line_and_dot_follow_its_spot():
    sc, t, gn = _fresh(None)
    ld = sc.fresing.lifting.loads.add()
    ld.name = "Pipe"
    gn.canvas(None, ld)
    gn.set_graph(ld, LS.round_part_set(2, "round_sling"))
    g = gn.graph(ld)
    a, b = [n for n in g.nodes if n["kind"] == "round_part"]
    assert gn.short_name("round_part", a) == "A · pick the spot"
    assert gn.short_name("web_sling", {"wll": 2.0}) == "Web 2 t"
    gn.solve(g, ld)
    assert not gn.STATE["problems"]                    # an unpicked spot is its end's own dot, not the set's problem
    assert gn.STATE["res"][a["id"]][0] == "warn" and gn.STATE["summary"].startswith("Rating")
    # a spot on a part
    me = bpy.data.meshes.new("pipe")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0), (0, 0, 1)], [], [(0, 1, 2), (0, 1, 3), (0, 2, 3), (1, 2, 3)])
    ob = bpy.data.objects.new("PIPE", me)
    sc.collection.objects.link(ob)
    w = ld.wraps.add()
    w.node, w.obj, w.co, w.name = a["id"], ob, (0.2, 0.2, 0.0), "A"
    assert gn.short_name("round_part", a) == "A · choke · picked"
    assert gn.short_name("round_part", {**a, "hitch": "basket", "wraps": 2}) == "A · basket twice · picked"
    gn.solve(gn.graph(ld), ld)
    assert gn.STATE["res"][a["id"]][0] == "ok" and gn.STATE["res"][b["id"]][0] == "warn"
    # the last Put on the load says amber for its sling until the set changes

    class Rating:
        checks = [("amber", "Edge protection needed")]

    class Path:
        end, rating = a["id"], Rating()

    class Result:
        paths, problems = [Path()], []
    from fresing_render.core import lifting_wrap as LW
    Rating.checks = [(LW.AMBER, "Edge protection needed")]
    gn.rated(ld, Result())
    assert gn.wrap_states(ld, gn.graph(ld))[a["id"]] == ("warn", "Edge protection needed")
    assert gn.STATE["res"][a["id"]][0] == "warn"
    g2 = gn.graph(ld)
    g2.node(a["id"])["pads"] = True
    gn.set_graph(ld, g2)                               # the set changed: the old rating no longer counts
    assert gn.wrap_states(ld, gn.graph(ld))[a["id"]][0] == "ok"
    # the part left the model (``lifting_wrap.after_model_update`` sets obj None): red
    w.obj = None
    st, words = gn.wrap_states(ld, gn.graph(ld))[a["id"]]
    assert st == "bad" and "no longer in the model" in words


def test_the_strip_text_follows_the_toolbar_ground_not_the_node_canvas(monkeypatch):
    """Task 0709 (0668 BC 1): in Fresing Light the strip's #EBEBEB labels sat on #C4C4C4 (1.46:1)."""
    from fresing_render.blender import ui_colours
    from fresing_render.core import colours as C
    from fresing_render.core import modes as M
    from fresing_render.core import ui_colours as U
    gn = GN()
    for mode in ("DARK", "FRESING_LIGHT"):
        g = M.ground(mode)
        monkeypatch.setattr(ui_colours, "ground", lambda g=g: g)
        text = C.hexc([round(x * 255) for x in gn.strip_text()[:3]])
        assert C.contrast(text, g.panel) >= 7.0, (mode, text, g.panel)
    monkeypatch.setattr(ui_colours, "ground", lambda: U.DARK)
    assert gn.strip_text()[0] > 0.8
