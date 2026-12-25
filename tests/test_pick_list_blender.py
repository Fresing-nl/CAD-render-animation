"""Task 0553c: Alt+click "Pick from list" on the test crane (Blender as a Python module) – the parts behind in the
click's order, the rows, a row picked (a level / a part behind alone / the Client view), the ray index kept over the
list's own pick, a merged object's member, the right-click menu's way in."""

import math
import os
import random

import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import (build, context_menu, hover, import_settings as IS, lock, logic, merged,  # noqa: E402
                                    ops_import, pick, pick_list, workspaces)
from fresing_render.core import pick as core_pick, pick_list as core  # noqa: E402

HERE = os.path.dirname(__file__)
CRANE = os.path.join(HERE, "data", "test_crane_a.step")


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    ops_import.use_cache_root(str(tmp_path_factory.mktemp("cache")))
    yield
    pick_list.close()
    ops_import.use_cache_root(None)
    fresing_render.unregister()


def imported(tmp_path, **kw):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.fresing.out_folder = str(tmp_path)
    IS.PENDING.clear()
    if kw:
        data = IS.defaults()
        data.update({"picked": [], "paint_look_changed": False})
        data.update(kw)
        data["leave"] = IS.leave_of(data)
        IS.PENDING[IS.path_key(CRANE)] = data
    assert bpy.ops.fresing.import_step(filepath=CRANE, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    pick.set_row("L1", create=True)
    return sc


@pytest.fixture
def crane(tmp_path):
    return imported(tmp_path)


def dg():
    return bpy.context.evaluated_depsgraph_get()


def parts(sc):
    return list(build.iter_parts(sc))


def rays(sc, n=50, seed=11):
    """Rays through a random part's middle from round the model, 2–20 m out."""
    rnd = random.Random(seed)
    ps = sorted(parts(sc), key=lambda o: o.name)
    out = []
    for _k in range(n):
        target = rnd.choice(ps).matrix_world.translation
        a = rnd.uniform(0, 2 * math.pi)
        eye = target + Vector((math.cos(a), math.sin(a), rnd.uniform(-0.3, 1.2))).normalized() * rnd.uniform(2.0, 20.0)
        out.append((eye, (target - eye).normalized()))
    return out


def by_name(name):
    return bpy.data.objects[name]


def test_the_parts_behind_come_in_the_order_the_stepped_ray_meets_them(crane):
    """``along_ray`` (one pass over the box index) = Blender's whole-scene ray stepped past each part; parts that lie
    within a tie of each other may swap (the click's tie rule decides); the first one is what a click picks."""
    depsgraph = dg()
    several = 0
    for o, d in rays(crane):
        got = pick_list.along_ray(crane, depsgraph, o, d)
        want = pick_list._along_ray_slow(crane, depsgraph, Vector(o), Vector(d), core.MAX_BEHIND + 1)
        n = min(len(got), len(want))
        assert n >= min(len(want), core.MAX_BEHIND), (o, d)
        for (tg, og), (tw, ow) in zip(got[:n], want[:n]):
            if og != ow:
                assert abs(tg - tw) < 1e-3, (o, d, og.name, ow.name)
        front = hover.cast(crane, depsgraph, o, d)[0]
        if got and front is not None and front.get(build.PROP_KIND) == "part":
            assert got[0][1] == front, (o, d, got[0][1].name, front.name)
        several += len(got) >= 3
    assert several >= 10, "the rays should cross several parts"


def test_ties_go_in_the_click_s_order():
    a, b, c = object(), object(), object()
    hits = [(1.00005, 0.5, "B", b), (1.0, 2.0, "A", a), (3.0, 0.1, "C", c)]
    assert [h[3] for h in pick_list._order(hits, hover.TIE)] == [b, a, c], "a tie: the smaller box first"


def open_on(sc, part_name, eye=None):
    """Open the list on a ray straight at a part's middle (as an Alt+click there)."""
    ob = by_name(part_name)
    c = ob.matrix_world.translation
    eye = eye or c + Vector((8.0, -6.0, 3.0))
    ok = pick_list.open_at(bpy.context, None, (300, 300), eye, (c - eye).normalized())
    return ok


def a_deep_part_with_parts_behind(sc):
    depsgraph = dg()
    for o, d in rays(sc, 80, seed=3):
        hits = pick_list.along_ray(sc, depsgraph, o, d)
        front = hover.cast(sc, depsgraph, o, d)[0]
        if len(hits) >= 3 and front is not None and len(logic.chain_of(front)) >= 3:
            return o, d
    raise AssertionError("no ray with a deep part and parts behind")


def test_the_rows_levels_then_the_parts_behind(crane):
    o, d = a_deep_part_with_parts_behind(crane)
    front, chain, behind, rows = pick_list.gather(bpy.context, o, d)
    assert front == hover.cast(crane, dg(), o, d)[0]
    assert chain == logic.chain_of(front) and chain[-1] == front
    levels = [r for r in rows if r.kind == "level"]
    assert [r.depth for r in levels] == list(range(len(chain)))
    assert levels[0].note == core.TOP_TEXT
    assert [r.text for r in levels] == [core.short(n.get(build.PROP_NAME, n.name)) for n in chain]
    assert front not in behind and len(behind) <= core.MAX_BEHIND
    want_depth = core_pick.depth_of(logic.pick_level(crane), len(chain))
    assert [r.picked for r in levels].index(True) == want_depth, "the dot: the level a click would pick"
    beh = [r for r in rows if r.kind == "behind"]
    assert len(beh) == len(behind)
    for r, ob in zip(beh, behind):
        owner = logic.chain_of(ob)
        assert r.text == core.short(ob.get(build.PROP_NAME, ob.name))
        assert r.note == (f"in {core.short(owner[-2].get(build.PROP_NAME, owner[-2].name), 24)}" if len(owner) >= 2 else "")


def test_empty_space_opens_nothing(crane):
    assert not pick_list.open_at(bpy.context, None, (10, 10), Vector((0, 0, 200)), Vector((0, 0, 1)))
    assert not pick_list._S["on"]


def test_a_level_row_selects_the_level_and_the_header_row_follows(crane):
    o, d = a_deep_part_with_parts_behind(crane)
    assert pick_list.open_at(bpy.context, None, (300, 300), o, d)
    rows, chain = pick_list._S["rows"], pick_list._S["chain"]
    part = by_name(pick_list._S["part"])
    depth = len(chain) - 2                                       # the part's own sub-assembly
    i = next(k for k, r in enumerate(rows) if r.kind == "level" and r.depth == depth)
    n = pick_list.pick_row(bpy.context, i)
    node = by_name(chain[depth])
    tree = logic.cached_tree(crane)
    want = {ob for ob in pick.members(node, tree) if ob.visible_get() and not ob.hide_select}
    assert n == len(want) and set(bpy.context.selected_objects) == want
    assert bpy.context.view_layer.objects.active == part
    assert pick.row_id() == core_pick.id_of_depth(depth, len(chain))
    assert logic.picked_node(part) == node
    pick_list.close()


def test_a_part_behind_is_picked_alone(crane):
    o, d = a_deep_part_with_parts_behind(crane)
    assert pick_list.open_at(bpy.context, None, (300, 300), o, d)
    row_before = pick.row_id()
    rows = pick_list._S["rows"]
    i = next(k for k, r in enumerate(rows) if r.kind == "behind")
    ob = by_name(pick_list._S["behind"][rows[i].index])
    assert pick_list.pick_row(bpy.context, i) == 1
    assert bpy.context.selected_objects == [ob] and bpy.context.view_layer.objects.active == ob
    assert pick.row_id() == row_before, "a part behind does not move the header row"
    assert not pick_list.pick_row(bpy.context, 0), "a heading picks nothing"
    pick_list.close()


def test_the_client_view_selects_nothing_and_tells_measure(crane):
    workspaces.switch(crane, "Client view")
    try:
        o, d = a_deep_part_with_parts_behind(crane)
        for ob in list(bpy.context.selected_objects):
            ob.select_set(False)
        assert pick_list.open_at(bpy.context, None, (300, 300), o, d)
        rows = pick_list._S["rows"]
        i = next(k for k, r in enumerate(rows) if r.kind == "behind")
        name = pick_list._S["behind"][rows[i].index]
        assert pick_list.pick_row(bpy.context, i) == 0
        assert not bpy.context.selected_objects and lock.LAST_PICK[0] == name
    finally:
        pick_list.close()
        workspaces.switch(crane, "All functions")


def test_the_ray_index_is_kept_over_a_pick_from_the_list(crane):
    """0553d's ``hover.own_selection``: the list's own pick leaves the boxes as they are; a move drops them."""
    o, d = a_deep_part_with_parts_behind(crane)
    hover.box_index(crane, dg(), build_now=True)
    b0, m0 = hover.stats()["builds"], hover._B["moved"]
    for _k in range(6):
        assert pick_list.open_at(bpy.context, None, (300, 300), o, d)
        rows = pick_list._S["rows"]
        i = next(k for k, r in enumerate(rows) if r.kind == ("behind" if _k % 2 else "level") and
                 (r.kind == "behind" or r.depth == 1))
        assert pick_list.pick_row(bpy.context, i) >= 1
        pick_list.close()
        bpy.context.view_layer.update()                           # Blender's update after the selection change
    assert pick_list.open_at(bpy.context, None, (300, 300), o, d)
    pick_list.close()
    assert (hover.stats()["builds"], hover._B["moved"]) == (b0, m0), "no new boxes after the list's own picks"
    assert pick_list.TIMES[-1]["index_built"] == 0
    part = by_name(pick_list._S["part"])
    part.location.x += 0.01
    bpy.context.view_layer.update()
    pick_list.open_at(bpy.context, None, (300, 300), o, d)
    pick_list.close()
    assert (hover.stats()["builds"], hover._B["moved"]) == (b0, m0 + 1), "a move places the moved part's box again (0875b)"


def test_hovering_a_row_shows_its_parts_and_the_top_row_nothing(crane):
    from fresing_render.blender import part_show
    o, d = a_deep_part_with_parts_behind(crane)
    assert pick_list.open_at(bpy.context, None, (300, 300), o, d)
    rows = pick_list._S["rows"]
    top = next(k for k, r in enumerate(rows) if r.kind == "level" and r.depth == 0)
    assert pick_list.show_row(top)["parts"] == 0
    l1 = next(k for k, r in enumerate(rows) if r.kind == "level" and r.depth == 1)
    got = pick_list.show_row(l1)
    node = by_name(pick_list._S["chain"][1])
    tree = logic.cached_tree(crane)
    assert got["parts"] == sum(1 for ob in pick.members(node, tree) if ob.type == "MESH")
    assert part_show._S["kind"] == pick_list.KIND
    pick_list.close()
    assert part_show._S["kind"] == "", "closing the list clears what it showed"


def test_the_right_click_menu_offers_it(crane):
    context_menu.pick(bpy.context, (parts(crane)[0], 0, (0, 0, 0), (0, 0, 1)))
    lay_items = []

    class Op:
        def __setattr__(self, k, v):
            lay_items.append((k, v))

    class Layout:
        operator_context = ""

        def operator(self, idname, text="", icon=""):
            lay_items.append((idname, text))
            return Op()

        def label(self, **kw):
            pass

        def separator(self):
            pass

        def menu(self, *a, **kw):
            pass

    workspaces.switch(crane, "All functions")
    context_menu._draw(type("Menu", (), {"layout": Layout()})(), bpy.context)
    k = lay_items.index(("fresing.pick_from_list", "Pick from list…"))
    assert lay_items[k + 1] == ("here", True)
    assert "Pick from list…" in context_menu.ON_PART and "Pick from list…" not in context_menu.CLIENT_DROPS
    assert pick_list.FRESING_OT_pick_from_list.fr_client_view
    assert "UNDO" in pick_list.FRESING_OT_pick_from_list.bl_options


def test_a_merged_object_names_its_member_and_lists_nothing_behind_inside_it(tmp_path):
    sc = imported(tmp_path, merge=True, merge_level=1)
    big = [o for o in parts(sc) if merged.is_merged(o)]
    assert big
    checked = 0
    for ob in big:
        recs = merged.members_of(ob)
        mw = ob.matrix_world
        for poly in list(ob.data.polygons)[:: max(1, len(ob.data.polygons) // 20)]:
            n = (mw.to_3x3().inverted().transposed() @ poly.normal).normalized()
            origin, direction = mw @ poly.center + n * 0.5, -n
            front, index, _l, _n = hover.cast(sc, dg(), origin, direction)
            if front is not ob:
                continue
            got = pick_list.gather(bpy.context, origin, direction)
            assert got is not None
            _f, chain, behind, rows = got
            k, rec = hover.member_at(ob, index)
            levels = [r for r in rows if r.kind == "level"]
            assert levels[-1].text == core.short(rec["name"])
            assert ob not in behind, "a merged object is one object: no members of it behind"
            checked += 1
            assert len(recs) >= 2
    assert checked >= 3
