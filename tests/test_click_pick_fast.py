"""Task 0553d: a click on a big level fast – member lists kept per node (``logic.Tree.members``), the selection changed
by difference (``pick._SEL``), the click's own update keeps the boxes of the hover / click ray (``hover.own_selection``)
and the boxes made in idle time after a load (``hover.warm``).

The tree (as ``test_click_pick.py``):

    MODEL (top) > FRAME > ARM > HEAD > NUT, SIDE
                        > BOLT
                > PLATE
                > COVER > SKIN
"""

import time

import pytest

bpy = pytest.importorskip("bpy")

import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, hover, logic, pick  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _ob(name, kind, parent=None, mesh=True):
    if kind == "part" and mesh:
        me = bpy.data.meshes.new(name)
        me.from_pydata([(0, 0, 0), (0.1, 0, 0), (0, 0.1, 0)], [], [(0, 1, 2)])
        o = bpy.data.objects.new(name, me)
    else:
        o = bpy.data.objects.new(name, None)
    o[build.PROP_KIND] = kind
    o[build.PROP_NAME] = name
    bpy.context.scene.collection.objects.link(o)
    if parent is not None:
        o.parent = parent
    return o


def _fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    logic.drop_tree_cache()
    pick.forget()
    hover.stale()


@pytest.fixture()
def tree():
    _fresh()
    o = {}
    o["MODEL"] = _ob("MODEL", "assembly")
    o["FRAME"] = _ob("FRAME", "assembly", o["MODEL"])
    o["ARM"] = _ob("ARM", "assembly", o["FRAME"])
    o["HEAD"] = _ob("HEAD", "assembly", o["ARM"])
    o["NUT"] = _ob("NUT", "part", o["HEAD"])
    o["SIDE"] = _ob("SIDE", "part", o["HEAD"])
    o["BOLT"] = _ob("BOLT", "part", o["FRAME"])
    o["PLATE"] = _ob("PLATE", "part", o["MODEL"])
    o["COVER"] = _ob("COVER", "assembly", o["MODEL"])
    o["SKIN"] = _ob("SKIN", "part", o["COVER"])
    bpy.context.view_layer.update()
    return o


def _selected():
    return {x.name for x in bpy.context.selected_objects}


def _click(o, level, extend=False):
    """The click's work once the part is known (``pick.click`` without the pointer), at ``level``."""
    t = logic.cached_tree()
    chain = logic.chain_of(o, t)
    from fresing_render.core import pick as core
    node = chain[core.depth_of(level, len(chain))]
    times = {}
    n = pick.select_level(bpy.context, node, o, t, extend=extend, times=times)
    bpy.context.view_layer.update()                   # the update the next redraw makes
    return n, times


# ---------------------------------------------------------------------------------------------------------------------
# member lists
# ---------------------------------------------------------------------------------------------------------------------


def test_member_lists_are_the_node_and_everything_under_it(tree):
    t = logic.cached_tree()
    for name, o in tree.items():
        got = t.members(o)
        assert got[0] == o, name
        assert sorted(x.name for x in got) == sorted([name] + [x.name for x in t.descendants(o)]), name
        assert len(got) == len(set(got)), name
    assert t.members(tree["MODEL"]) is t.members(tree["MODEL"]), "kept: the second ask walks nothing"
    assert pick.members(tree["FRAME"], t) is t.members(tree["FRAME"])


def test_member_lists_of_a_big_node_keep_their_big_children(tree):
    t = logic.cached_tree()
    hub = _ob("HUB", "assembly", tree["MODEL"])
    for k in range(70):                                # more than 64 children: its own list is kept too
        _ob(f"PIN {k:02d}", "part", hub, mesh=False)
    bpy.context.view_layer.update()
    logic.drop_tree_cache()
    t = logic.cached_tree()
    top = t.members(tree["MODEL"])
    assert len(top) == 10 + 71 and len({x.name for x in top}) == len(top)
    assert "HUB" in t._members, "a big child's list is kept on the way"
    assert len(t.members(hub)) == 71


def test_member_lists_go_with_the_tree_at_a_re_parent(tree):
    t = logic.cached_tree()
    assert tree["BOLT"] in t.members(tree["FRAME"])
    tree["BOLT"].parent = tree["COVER"]               # a re-parent: the app's handler drops the kept tree
    bpy.context.view_layer.update()
    t2 = logic.cached_tree()
    assert t2 is not t, "the tree (and its member lists) dropped at a re-parent"
    assert tree["BOLT"] not in t2.members(tree["FRAME"]) and tree["BOLT"] in t2.members(tree["COVER"])


# ---------------------------------------------------------------------------------------------------------------------
# select by difference
# ---------------------------------------------------------------------------------------------------------------------

FRAME_SET = {"FRAME", "ARM", "HEAD", "NUT", "SIDE", "BOLT"}


def test_a_click_selects_the_level_and_the_next_changes_only_the_difference(tree):
    n, times = _click(tree["NUT"], 1)
    assert _selected() == FRAME_SET and n == 6 and times.get("read_selection")
    assert bpy.context.view_layer.objects.active == tree["NUT"]
    assert pick._SEL["objs"] is not None, "the click's own update keeps what it selected"
    n, times = _click(tree["BOLT"], "part")
    assert _selected() == {"BOLT"} and n == 1
    assert not times.get("read_selection"), "the last click's selection was known: not read again"
    assert times["changed"] == 6, "5 off and the active object; BOLT stayed selected, untouched"
    _click(tree["SKIN"], 1)
    assert _selected() == {"COVER", "SKIN"}
    _click(tree["SKIN"], "top")
    assert _selected() == {x for x in tree}


def test_shift_click_adds_and_takes_away(tree):
    _click(tree["SKIN"], 1)
    _click(tree["NUT"], 1, extend=True)
    assert _selected() == FRAME_SET | {"COVER", "SKIN"}
    _click(tree["PLATE"], "part")                      # a plain click after Shift: only that
    assert _selected() == {"PLATE"}
    _click(tree["NUT"], 1, extend=True)
    _click(tree["NUT"], 1, extend=True)                # Shift+click on a selected part takes its level away
    assert _selected() == {"PLATE"}
    _click(tree["SKIN"], 1)
    assert _selected() == {"COVER", "SKIN"}


@pytest.mark.parametrize("how", ["box", "row", "eye"])
def test_a_selection_changed_another_way_is_read_again(tree, how):
    _click(tree["NUT"], 1)
    if how == "box":                                   # Blender's box select: objects selected without the app
        for name in ("PLATE", "SKIN"):
            tree[name].select_set(True)
    elif how == "row":                                 # a list row: another active object and its selection
        for x in bpy.context.selected_objects:
            x.select_set(False)
        tree["COVER"].select_set(True)
        tree["SKIN"].select_set(True)
        bpy.context.view_layer.objects.active = tree["SKIN"]
    else:                                              # the eye: hide one of the selected parts
        tree["SIDE"].hide_set(True)
    bpy.context.view_layer.update()
    assert pick._SEL["objs"] is None, "another change of the scene: the last click's selection is not known"
    assert pick._SEL["ok"] is None, "... nor which objects can be selected"
    _, times = _click(tree["BOLT"], "part")
    assert times.get("read_selection")
    assert _selected() == {"BOLT"}


def test_a_move_keeps_the_known_selection(tree):
    _click(tree["NUT"], 1)
    tree["MODEL"].location.x += 1.0                    # a joint dragged, vessel motion …
    bpy.context.view_layer.update()
    assert pick._SEL["objs"] is not None
    _, times = _click(tree["PLATE"], "part")
    assert not times.get("read_selection") and _selected() == {"PLATE"}


def test_undo_and_load_forget_the_known_selection(tree):
    _click(tree["NUT"], 1)
    pick._on_load()                                    # undo_post / redo_post / load_post
    assert pick._SEL["objs"] is None
    _, times = _click(tree["PLATE"], "part")
    assert times.get("read_selection") and _selected() == {"PLATE"}


@pytest.mark.parametrize("small", [True, False])
def test_hidden_and_not_selectable_parts_are_left_out(tree, monkeypatch, small):
    monkeypatch.setattr(pick, "SMALL", 1000 if small else 0)   # both ways: one by one, and the selectable set
    tree["SIDE"].hide_viewport = True                  # the app's Hide ("disabled in viewports")
    tree["BOLT"].hide_set(True)                        # the eye
    tree["ARM"].hide_select = True
    bpy.context.view_layer.update()
    n, _ = _click(tree["NUT"], 1)
    assert _selected() == {"FRAME", "HEAD", "NUT"} and n == 3
    tree["ARM"].hide_select = False                    # "not selectable" off again: the kept selectable set goes
    bpy.context.view_layer.update()
    n, _ = _click(tree["NUT"], 1)
    assert _selected() == {"FRAME", "ARM", "HEAD", "NUT"} and n == 4


def test_the_selectable_set_is_kept_through_the_clicks_own_update(tree, monkeypatch):
    monkeypatch.setattr(pick, "SMALL", 0)
    _click(tree["NUT"], 1)
    ok = pick._SEL["ok"]
    assert ok is not None
    _click(tree["SKIN"], 1)
    assert pick._SEL["ok"] is ok, "not read again after the click's own update"
    tree["PLATE"].hide_set(True)
    bpy.context.view_layer.update()
    _click(tree["SKIN"], "top")
    assert "PLATE" not in _selected() and pick._SEL["ok"] is not ok


# ---------------------------------------------------------------------------------------------------------------------
# the boxes of the hover / click ray
# ---------------------------------------------------------------------------------------------------------------------


def test_the_clicks_own_update_keeps_the_boxes(tree):
    sc, dg = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    idx = hover.box_index(sc, dg, build_now=True)
    assert idx is not None
    _click(tree["NUT"], 1)
    assert hover.box_index(sc, dg) is idx, "a click's selection moves nothing: the next ray uses the same boxes"
    _click(tree["PLATE"], "part")
    assert hover.box_index(sc, dg) is idx
    tree["SKIN"].select_set(True)                      # a selection the app did not make (it may come with the eye)
    bpy.context.view_layer.update()
    assert hover.box_index(sc, dg) is not idx, "anything else that updates the scene makes them stale, as before"
    idx = hover.box_index(sc, dg, build_now=True)
    tree["PLATE"].location.z += 1.0
    bpy.context.view_layer.update()
    new = hover.box_index(sc, dg)                      # task 0875b: at once, with only the moved part placed again
    assert new is not idx and new.placed == 1, "a move: stale"


def test_the_clicks_word_holds_for_one_update_only(tree):
    sc, dg = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    idx = hover.box_index(sc, dg, build_now=True)
    hover.own_selection()
    tree["SIDE"].hide_viewport = True                  # not a selection: stale although the click spoke
    bpy.context.view_layer.update()
    assert hover.box_index(sc, dg) is None
    idx = hover.box_index(sc, dg, build_now=True)
    hover.own_selection()
    hover._B["mine"] = (hover._B["gen"], time.monotonic() - hover.MINE_S - 1)   # too long ago
    tree["SKIN"].select_set(True)
    bpy.context.view_layer.update()
    assert hover.box_index(sc, dg) is not idx
    assert idx is not None


def test_the_boxes_are_made_in_pieces_in_idle_time(tree):
    for k in range(30):
        _ob(f"EXTRA {k}", "part", tree["COVER"])
    bpy.context.view_layer.update()
    hover.stale()
    sc, dg = bpy.context.scene, bpy.context.evaluated_depsgraph_get()
    whole = hover._Index(sc, dg, hover._key(sc, dg))
    hover.stale()
    key = hover._key(sc, dg)
    pieces = list(hover._Index.__new__(hover._Index).fill(sc, dg, key, every=8))
    assert len(pieces) >= 4, "it yields between pieces"
    step = hover.warm_step()
    calls = 0
    while step() is not None:
        calls += 1
        assert calls < 50
    got = hover._B["index"]
    assert got is not None and got.key == key and hover.box_index(sc, dg) is got
    assert [o.name for o in got.objs] == [o.name for o in whole.objs]
    assert (got.boxes.lo == whole.boxes.lo).all() and (got.boxes.hi == whole.boxes.hi).all()
    assert step() is None, "made: nothing more to do"


def test_boxes_made_meanwhile_start_again_on_a_change(tree):
    sc = bpy.context.scene
    hover.stale()
    step = hover.warm_step()
    hover.WARM_STEP_S, old = 0.0, hover.WARM_STEP_S    # one piece per call
    try:
        step()                                         # starts
        tree["PLATE"].location.z += 1.0               # the model changed meanwhile
        bpy.context.view_layer.update()
        while step() is not None:
            pass
    finally:
        hover.WARM_STEP_S = old
    dg = bpy.context.evaluated_depsgraph_get()
    got = hover.box_index(sc, dg)
    assert got is not None and got.key == hover._key(sc, dg), "made for the model as it is now"


def test_the_part_tree_is_made_in_idle_time_too(tree):
    """Task 0875b: the first click after a project was opened needs both."""
    for k in range(30):
        _ob(f"EXTRA {k}", "part", tree["COVER"])
    bpy.context.view_layer.update()
    sc = bpy.context.scene
    want = logic.Tree(sc)
    pieces = list(logic.Tree.__new__(logic.Tree).grow(sc, every=8))
    assert len(pieces) >= 4, "it yields between pieces"
    hover.stale()
    logic.drop_tree_cache()
    step = hover.warm_step()
    while step() is not None:
        pass
    assert logic.tree_kept() and logic._TREE["tree"].kids == want.kids
    kept = logic._TREE["tree"]
    assert logic.cached_tree(sc) is kept
    # something new while it is made: made again, never an old one kept
    logic.drop_tree_cache()
    step = hover.warm_step()
    hover.WARM_STEP_S, old = 0.0, hover.WARM_STEP_S
    try:
        step()
        _ob("LATE", "part", tree["COVER"])
        bpy.context.view_layer.update()
        while step() is not None:
            pass
    finally:
        hover.WARM_STEP_S = old
    assert logic.cached_tree(sc).kids == logic.Tree(sc).kids


def test_no_idle_boxes_in_a_background_blender(tree, monkeypatch):
    called = []
    monkeypatch.setattr(bpy.app.timers, "register", lambda *a, **k: called.append(a))
    hover.warm()
    assert bpy.app.background and not called


# ---------------------------------------------------------------------------------------------------------------------
# speed
# ---------------------------------------------------------------------------------------------------------------------


def test_a_top_level_click_on_10000_objects_is_fast():
    """An invented tree of ~10,000 empties (10 decks x 10 rooms x 100 parts): a click from one part to the top level and
    back. Budget 60 ms on the 4-core web machine for the click's own work (Blender's update after it is Blender's)."""
    _fresh()
    top = _ob("SHIP", "assembly", mesh=False)
    parts = []
    for d in range(10):
        deck = _ob(f"DECK {d}", "assembly", top)
        for r in range(10):
            room = _ob(f"ROOM {d}.{r}", "assembly", deck)
            for k in range(100):
                parts.append(_ob(f"P {d}.{r}.{k}", "part", room, mesh=False))
    bpy.context.view_layer.update()
    n_all = len(bpy.context.scene.objects)
    assert n_all >= 10000
    best_top, best_part = [], []
    for k in range(4):
        p = parts[k * 997]
        t = time.perf_counter()
        n, _ = _click_no_update(p, "top")
        best_top.append((time.perf_counter() - t) * 1000)
        assert n == n_all
        bpy.context.view_layer.update()
        t = time.perf_counter()
        n, _ = _click_no_update(p, "part")
        best_part.append((time.perf_counter() - t) * 1000)
        assert n == 1
        bpy.context.view_layer.update()
    print(f"top {min(best_top):.1f} ms, part {min(best_part):.1f} ms ({n_all} objects)")
    assert min(best_top) <= 60.0, best_top
    assert min(best_part) <= 60.0, best_part


def _click_no_update(o, level):
    t = logic.cached_tree()
    chain = logic.chain_of(o, t)
    from fresing_render.core import pick as core
    node = chain[core.depth_of(level, len(chain))]
    return pick.select_level(bpy.context, node, o, t), None


# ---------------------------------------------------------------------------------------------------------------------
# the PC check's Stress line stress.click_level
# ---------------------------------------------------------------------------------------------------------------------

BLENDER = __import__("os").path.expanduser("~/blender-5.2.3/blender-5.2.3-linux-x64/blender")


def test_the_click_line_is_a_stress_line():
    from fresing_render.pccheck import checks
    ids = [ln.id for ln in checks.LINES if "stress" in ln.modes]
    assert "stress.click_level" in ids and ids.index("stress.click_level") == ids.index("stress.hover") + 1
    ln = next(x for x in checks.LINES if x.id == "stress.click_level")
    assert ln.requires == ("stress.import_normal",) and ln.limit > ln.expected > 0


def test_the_click_child_is_started_with_a_window():
    import os

    from fresing_render.pccheck import stress
    cmd = stress.click_command("/x/blender", "/w/p é.blend", "/w/a.json", "/w/levels.json")
    assert cmd[:6] == ["/x/blender", "-p", "0", "0", "1920", "1080"] and "--background" not in cmd
    assert cmd[cmd.index("--app-template") + 1] == "fresing_render"
    assert cmd[cmd.index("--python") + 1].endswith(os.path.join("pccheck", "click_child.py"))
    assert os.path.isfile(cmd[cmd.index("--python") + 1]) and cmd[-3:] == ["--", "/w/a.json", "/w/levels.json"]
    src = open(cmd[cmd.index("--python") + 1], encoding="utf-8").read()
    assert "import fresing_render" not in src and "tag_redraw" in src and "undo_push" in src


def test_the_click_numbers():
    from fresing_render.pccheck import stress
    work = {"level 1": {"selected": 3699, "work": 5.3, "update": 81.0},
            "top": {"selected": 11540, "work": 15.4, "update": 74.0}}
    ans = {"level 1": {"redraw": 444.5, "undo": 43.4, "update": 71.5}, "top": {"redraw": 566.2, "undo": 43.8}}
    got = {n: (v, u) for n, v, u in stress.click_metrics(work, ans)}
    assert got["top: the app's work"] == (15.4, "ms") and got["top: Blender's undo step"] == (43.8, "ms")
    assert got["level 1: Blender's redraw of the selection"] == (444.5, "ms")
    assert got["top: Blender's update with a window"] == (0.0, "ms")
    assert got["level 1: objects selected"] == (3699, "")
    without = {n for n, _v, _u in stress.click_metrics(work, None)}
    assert not any("redraw" in n or "undo" in n for n in without) and "top: Blender's update" in without


def test_the_click_levels_on_a_tree(tree):
    from fresing_render.pccheck import stress
    part, nodes = stress.click_levels(bpy.context.scene)
    assert part.name in ("NUT", "SIDE")                # the deepest part
    assert {k: v.name for k, v in nodes.items()} == {"part": part.name, "level 1": "FRAME", "top": "MODEL"}


def test_the_click_child_measures_a_real_window(tmp_path):
    """The child in the real Blender with a window (xvfb, software drawing). GitHub's pytest jobs have no real
    Blender: there it checks the command instead of being skipped (one skip allowed per pytest group)."""
    import json
    import os
    import shutil
    import subprocess
    import sys

    from fresing_render.pccheck import stress
    if not (sys.platform.startswith("linux") and os.path.isfile(BLENDER) and shutil.which("xvfb-run")):
        cmd = stress.click_command("blender", "a.blend", "answer.json", "levels.json")
        assert cmd[0] == "blender" and any("click_child" in str(c) for c in cmd), cmd
        return
    blend = str(tmp_path / "click é.blend")
    subprocess.run([BLENDER, "--background", "--factory-startup", "--python-expr",
                    "import bpy\n[bpy.ops.mesh.primitive_cube_add(location=(i % 10, i // 10, 0), size=0.5) "
                    f"for i in range(60)]\nbpy.ops.wm.save_as_mainfile(filepath={blend!r})"],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=120)
    levels = str(tmp_path / "levels.json")
    names = ["Cube"] + [f"Cube.{k:03d}" for k in range(1, 60)]
    with open(levels, "w", encoding="utf-8") as fh:
        json.dump({"part": names[:1], "level 1": names[:20], "top": names}, fh)
    ans_path = str(tmp_path / "answer.json")
    cmd = ["xvfb-run", "-a", "-s", "-screen 0 1920x1080x24"] + \
        [c for c in stress.click_command(BLENDER, blend, ans_path, levels) if c not in ("--app-template", "fresing_render")]
    ans = stress.run_orbit_child(cmd, ans_path, str(tmp_path / "log.txt"), timeout=170,
                                 env=stress.orbit_env(dict(os.environ, BLENDER_USER_RESOURCES=str(tmp_path / "u"))))
    assert not ans.get("error"), ans
    assert ans["objects"] >= 60 and ans["top"]["selected"] == 60 and ans["level 1"]["selected"] == 20
    for key in ("part", "level 1", "top"):
        assert ans[key]["redraw"] > 0 and ans[key]["undo"] >= 0 and ans[key]["update"] >= 0, key


@pytest.mark.parametrize("kinds, expected", [
    (["part", "assembly", "part"], 1),
    (["other", "assembly", "assembly", "part"], 3),
    (["assembly", "other", "part", "part"], 3),
])
def test_top_level_stops_when_it_cannot_be_a_wrapper(kinds, expected):
    reads = []

    class Child:
        def __init__(self, kind):
            self.kind = kind

        def get(self, key):
            assert key == build.PROP_KIND
            reads.append(self.kind)
            return self.kind

    root = object()
    children = [Child(k) for k in kinds]
    from types import SimpleNamespace
    t = SimpleNamespace(children=lambda ob: children if ob is root else [])
    assert logic.top_level(root, t) is root
    assert reads == kinds[:expected]


def test_joint_centre_only_needs_a_tree_for_assemblies(tree, monkeypatch):
    from fresing_render.blender import ops_motion
    original = logic.Tree
    made = []

    def make():
        made.append(original())
        return made[-1]

    monkeypatch.setattr(logic, "Tree", make)
    tree["SKIN"].location.x = 2
    bpy.context.view_layer.update()
    assert tuple(ops_motion._centre_of([tree["SKIN"]])) == pytest.approx((2.05, 0.05, 0))
    assert tuple(ops_motion._centre_of([tree["SKIN"], tree["NUT"]])) == pytest.approx((1.05, 0.05, 0))
    assert not made
    objs = [tree["ARM"], tree["COVER"], tree["PLATE"]]
    assert tuple(ops_motion._centre_of(objs)) == pytest.approx((1.05, 0.05, 0))
    assert len(made) == 1
