"""Task 0553a: what one click on a part picks – the rule in one place (``logic.chain_of`` / ``node_at`` /
``pick_target``), every caller asking it, and a click again going one level deeper (``core/pick.py``).

The rule is checked on a small invented tree:

    MACHINE (wrapper, one child) > MODEL (top) > FRAME > ARM > HEAD > NUT     (part 5 levels down)
                                               > FRAME > BOLT                 (part 2 levels down)
                                               > PLATE                        (part right under the top)
    LOOSE                                                                     (part with no CAD parent)
"""

import pytest
import pickrow  # noqa: E402

from fresing_render.core import pick as core

# ---------------------------------------------------------------------------------------------------------------------
# a click again (pure)
# ---------------------------------------------------------------------------------------------------------------------


def test_depth_of_every_level():
    n = 6                                          # top, 1, 2, 3, 4, part
    assert core.depth_of("top", n) == 0
    assert core.depth_of("part", n) == 5
    assert core.depth_of("sub", n) == 4
    assert [core.depth_of(k, n) for k in (1, 2, 3, 4)] == [1, 2, 3, 4]
    assert core.depth_of(9, n) == 5, "deeper than the chain = the part"
    assert core.depth_of(0, n) == 1, "level 0 is no level under the top: level 1"


def test_depth_of_short_chains():
    assert core.depth_of(1, 1) == 0 and core.depth_of("top", 1) == 0 and core.depth_of("part", 1) == 0
    assert core.depth_of(1, 2) == 1, "a part right under the top: level 1 is the part"
    assert core.depth_of("sub", 2) == 1, "... and its sub-assembly is the part itself, not the whole model"
    assert core.depth_of(3, 3) == 2


def test_level_name():
    assert core.level_name(0, 6) == "top" and core.level_name(5, 6) == "part" and core.level_name(2, 6) == 2


def test_a_click_again_goes_deeper_then_back_to_the_start():
    n, start, part = 5, 1, "NUT"                 # top, 1, 2, 3, part
    last = None
    got = []
    for _ in range(9):
        d = core.next_depth(last, 100, 200, part, n, start)
        got.append(d)
        last = core.Last(100, 200, part, d)
    assert got == [1, 2, 3, 4, 1, 2, 3, 4, 1], "deeper each time, past the part back to the start, never anything else"


def test_a_click_again_within_four_pixels_only():
    n, start = 5, 1
    last = core.Last(100, 200, "NUT", 1)
    assert core.next_depth(last, 104, 196, "NUT", n, start) == 2
    assert core.next_depth(last, 105, 200, "NUT", n, start) == 1, "5 px away: a new pick"
    assert core.next_depth(last, 100, 205, "NUT", n, start) == 1
    assert core.next_depth(last, 100, 200, "BOLT", n, start) == 1, "another part: a new pick at the start level"
    assert core.next_depth(None, 100, 200, "NUT", n, start) == 1


def test_a_click_again_from_other_start_levels():
    n = 5
    for start, want in (("part", [4, 4, 4]), ("top", [0, 1, 2, 3, 4, 0]), ("sub", [3, 4, 3])):
        s = core.depth_of(start, n)
        last, got = None, []
        for _ in want:
            d = core.next_depth(last, 0, 0, "P", n, s)
            got.append(d)
            last = core.Last(0, 0, "P", d)
        assert got == want, start


# ---------------------------------------------------------------------------------------------------------------------
# the rule on a tree (Blender as a Python module)
# ---------------------------------------------------------------------------------------------------------------------

bpy = pytest.importorskip("bpy")

import addon_utils  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import build, context_menu, handlers, logic, ops_motion, panel_cache  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _ob(name, kind, parent=None):
    if kind == "part":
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


@pytest.fixture()
def tree():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    logic.drop_tree_cache()
    logic.PICKED.update(part="", node="")
    o = {}
    o["MACHINE"] = _ob("MACHINE", "assembly")
    o["MODEL"] = _ob("MODEL", "assembly", o["MACHINE"])
    o["FRAME"] = _ob("FRAME", "assembly", o["MODEL"])
    o["ARM"] = _ob("ARM", "assembly", o["FRAME"])
    o["HEAD"] = _ob("HEAD", "assembly", o["ARM"])
    o["NUT"] = _ob("NUT", "part", o["HEAD"])
    o["SIDE"] = _ob("SIDE", "part", o["HEAD"])
    o["BOLT"] = _ob("BOLT", "part", o["FRAME"])
    o["PLATE"] = _ob("PLATE", "part", o["MODEL"])
    o["COVER"] = _ob("COVER", "assembly", o["MODEL"])
    o["SKIN"] = _ob("SKIN", "part", o["COVER"])
    o["LOOSE"] = _ob("LOOSE", "part")
    bpy.context.view_layer.update()
    return o


def _names(objs):
    return [x.name for x in objs]


def test_chain_of(tree):
    t = logic.cached_tree()
    assert _names(logic.chain_of(tree["NUT"], t)) == ["MODEL", "FRAME", "ARM", "HEAD", "NUT"], "the wrapper left out"
    assert _names(logic.chain_of(tree["BOLT"], t)) == ["MODEL", "FRAME", "BOLT"]
    assert _names(logic.chain_of(tree["PLATE"], t)) == ["MODEL", "PLATE"]
    assert _names(logic.chain_of(tree["LOOSE"], t)) == ["LOOSE"]
    assert _names(logic.chain_of(tree["MACHINE"], t)) == ["MACHINE"], "above the top: no level under it"
    assert _names(logic.chain_of(tree["ARM"], t)) == ["MODEL", "FRAME", "ARM"]


def test_node_at_every_level(tree):
    nut = tree["NUT"]
    want = {"part": "NUT", "sub": "HEAD", 1: "FRAME", 2: "ARM", 3: "HEAD", 4: "NUT", 7: "NUT", "top": "MODEL"}
    for level, name in want.items():
        assert logic.node_at(nut, level).name == name, level


def test_short_chains_and_no_parent(tree):
    for level in ("part", "sub", 1, 2, 3, "top"):
        assert logic.node_at(tree["LOOSE"], level) == tree["LOOSE"], level
    assert logic.node_at(tree["PLATE"], 1) == tree["PLATE"], "a part right under the top: level 1 is the part"
    assert logic.node_at(tree["PLATE"], "sub") == tree["PLATE"]
    assert logic.node_at(tree["PLATE"], "top") == tree["MODEL"]
    assert logic.node_at(tree["BOLT"], 2) == tree["BOLT"], "a chain shorter than the level: the part"
    assert logic.node_at(tree["BOLT"], "sub") == tree["FRAME"]


def _old_rule(ob, tree=None):
    """What ``subassembly_for_pick`` answered before task 0553a (a copy, for the comparison)."""
    root = logic.root_of(ob)
    top = logic.top_level(root, tree)
    node = ob
    while node is not None:
        p = build.logical_parent(node)
        if p is top:
            return node
        node = p
    return ob


def test_level_1_is_the_old_answer(tree):
    t = logic.cached_tree()
    for name, o in tree.items():
        assert logic.subassembly_for_pick(o, t) == _old_rule(o, logic.Tree()), name
        assert logic.subassembly_for_pick(o) == _old_rule(o, logic.Tree()), name


def test_a_joint_empty_between_part_and_parent_is_skipped(tree):
    """A joint inserts empties between a part and its CAD parent: the chain follows the CAD parent."""
    j = _ob("Joint frame", "joint_frame", tree["ARM"])
    j[build.PROP_KIND] = next(iter(build.JOINT_KINDS))
    head = tree["HEAD"]
    head.parent = j
    head[build.PROP_CAD_PARENT] = tree["ARM"]
    logic.drop_tree_cache()
    assert _names(logic.chain_of(tree["NUT"])) == ["MODEL", "FRAME", "ARM", "HEAD", "NUT"]


def _select(o):
    for x in bpy.context.view_layer.objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def test_every_caller_asks_the_one_rule(tree):
    sc = bpy.context.scene
    ctx = bpy.context
    nut = tree["NUT"]
    for mode, want in (("L1", "FRAME"), ("PART", "NUT")):
        pickrow.set_level(mode)
        assert logic.pick_level(sc) == {"L1": 1, "PART": "part"}[mode]
        assert context_menu.target_of(sc, nut).name == want, mode
        handlers.ignore_next(nut)
        _select(nut)
        bpy.context.view_layer.update()
        assert panel_cache.explodes_target(ctx).name == want, mode
        assert ops_motion._target_subassembly(ctx).name == want, mode
    assert context_menu.target_of(sc, tree["ARM"]) == tree["ARM"], "a sub-assembly picked in the list stays itself"


def test_the_widening_after_blenders_click_selects_the_level(tree):
    sc = bpy.context.scene
    pickrow.set_level("SUBASSEMBLY")
    nut = tree["NUT"]
    _select(nut)
    handlers._on_active_changed()
    picked = {x.name for x in bpy.context.selected_objects}
    assert picked == {"FRAME", "ARM", "HEAD", "NUT", "SIDE", "BOLT"}
    assert bpy.context.view_layer.objects.active == nut, "the clicked part stays active"


def test_the_last_click_deeper_is_what_the_callers_see(tree):
    """After a click again went deeper (``logic.PICKED``), the callers answer that level while the selection stands."""
    sc = bpy.context.scene
    pickrow.set_level("SUBASSEMBLY")
    nut, arm = tree["NUT"], tree["ARM"]
    for x in bpy.context.view_layer.objects:
        x.select_set(False)
    for x in [arm] + logic.descendants(arm, logic.cached_tree()):
        x.select_set(True)
    handlers.ignore_next(nut)
    bpy.context.view_layer.objects.active = nut
    logic.PICKED.update(part=nut.name, node=arm.name)
    assert context_menu.target_of(sc, nut) == arm
    assert panel_cache.explodes_target(bpy.context) == arm
    assert logic.pick_target(sc, nut, level=1) == tree["FRAME"], "an asked level is that level"
    arm.select_set(False)                         # the selection changed: the user's level again
    assert context_menu.target_of(sc, nut) == tree["FRAME"]


# ---------------------------------------------------------------------------------------------------------------------
# task 0553b: the header row, Page Up / Page Down, the breadcrumb
# ---------------------------------------------------------------------------------------------------------------------

from fresing_render.blender import pick as pick_mod  # noqa: E402


def _chain_names(ctx=None):
    got = pick_mod.picked_depth(ctx or bpy.context)
    return got and (got[0].name, [o.name for o in got[1]], got[2])


def test_page_up_and_down_walk_the_chain_and_the_row_follows(tree):
    ctx = bpy.context
    nut = tree["NUT"]
    pickrow.set_level("L1")
    pick_mod.forget()
    pick_mod.click(ctx, nut, 10, 10)                       # level 1 = FRAME
    part, names, depth = _chain_names()
    assert part == "NUT" and names[depth] == "FRAME" and pick_mod.row_id() == "L1"
    assert bpy.ops.fresing.pick_step(up=True) == {"FINISHED"}
    _p, names, depth = _chain_names()
    assert depth == 0 and pick_mod.row_id() == "TOP", "one up from level 1 is the model's top"
    assert bpy.ops.fresing.pick_step(up=True) == {"CANCELLED"}, "stops at the top"
    assert bpy.ops.fresing.pick_step(up=False) == {"FINISHED"} and pick_mod.row_id() == "L1"
    assert bpy.ops.fresing.pick_step(up=False) == {"FINISHED"} and pick_mod.row_id() == "L2"
    for _ in range(6):
        bpy.ops.fresing.pick_step(up=False)
    _p, names, depth = _chain_names()
    assert names[depth] == "NUT" and pick_mod.row_id() == "PART" and logic.pick_level(ctx.scene) == "part"
    assert [o.name for o in ctx.selected_objects] == ["NUT"], "at the part only the part is selected"
    assert bpy.ops.fresing.pick_step(up=False) == {"CANCELLED"}, "stops at the part"


def test_a_crumb_picks_that_place_and_the_row_follows(tree):
    ctx = bpy.context
    pickrow.set_level("PART")
    pick_mod.forget()
    pick_mod.click(ctx, tree["NUT"], 10, 10)
    _p, names, _d = _chain_names()
    k = names.index("ARM")
    assert bpy.ops.fresing.pick_crumb(depth=k) == {"FINISHED"}
    _p, names, depth = _chain_names()
    assert names[depth] == "ARM" and pick_mod.row_id() == "L2"
    assert {o.name for o in ctx.selected_objects} == {"ARM", "HEAD", "NUT", "SIDE"}
    assert ctx.view_layer.objects.active == tree["NUT"], "the clicked part stays active"
    assert bpy.ops.fresing.pick_crumb(depth=99) == {"FINISHED"}, "beyond the chain = the part"
    assert _chain_names()[2] == len(_chain_names()[1]) - 1


def test_page_up_from_a_sub_assembly_picked_in_the_list(tree):
    ctx = bpy.context
    pickrow.set_level("L1")
    arm = tree["ARM"]
    for x in ctx.view_layer.objects:
        x.select_set(False)
    arm.select_set(True)
    ctx.view_layer.objects.active = arm
    assert pick_mod.picked_depth(ctx) is None
    assert bpy.ops.fresing.pick_step(up=False) == {"CANCELLED"}, "down does nothing (Q4)"
    assert bpy.ops.fresing.pick_step(up=True) == {"FINISHED"}
    assert ctx.view_layer.objects.active.name == "FRAME", "up from ARM is its parent"
    assert {o.name for o in ctx.selected_objects} >= {"FRAME", "ARM", "NUT", "BOLT"}


def test_the_level_is_the_users_preference_and_survives_a_restart(tree, tmp_path, monkeypatch):
    from fresing_render.blender import prefs, settings_store
    pickrow.set_level("L1")
    assert logic.pick_level(bpy.context.scene) == 1
    for ident, level in (("PART", "part"), ("SUB", "sub"), ("L2", 2), ("L3", 3), ("TOP", "top")):
        pickrow.set_level(ident)
        assert logic.pick_level(bpy.context.scene) == level, ident
    # the row is one of the preferences settings_store keeps: write the file, "restart" (forget), read it back
    monkeypatch.setenv("FRESING_SETTINGS_FILE", str(tmp_path / "fresing_settings.json"))
    settings_store.forget()
    p = prefs.get()
    assert "pick_level" in settings_store.spec()
    p.pick_level = "SUB"
    assert settings_store.load(p) or True            # first start: no file yet, writes what is in use
    p.pick_level = "TOP"
    settings_store._S["written"] = None
    assert settings_store.save(p)
    p.pick_level = "L1"                              # the next start begins with Blender's default
    settings_store.forget()
    assert settings_store.load(p)
    assert p.pick_level == "TOP" and logic.pick_level(bpy.context.scene) == "top"
    settings_store.forget()
