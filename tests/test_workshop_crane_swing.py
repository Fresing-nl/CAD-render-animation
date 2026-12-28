"""Task 0803c: the loads of the workshop's cranes and of a hoist joint of your own swing – the falls lean with the hook
block for every kind of crane, a crane of an older project gets such a rope at Build, a new crane starts Calm, the rows in
step 6 Cranes and in 4 Motion, the 3D page's rope in the Film."""

import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from mathutils import Matrix, Vector  # noqa: E402

import test_lifting_rigging as T  # noqa: E402
from fresing_render.blender import animation, joints, swing  # noqa: E402
from fresing_render.blender import workshop_crane as WC  # noqa: E402
from fresing_render.core import web3d_doors as wd  # noqa: E402
from fresing_render.core import web3d_lead as lead  # noqa: E402
from fresing_render.core import workshop_crane as core  # noqa: E402
from fresing_render.core import workshop_crane_kinds as kinds  # noqa: E402

registered = T.registered
KEYS = ("bridge", "trolley", "hoist")
START = {"BRIDGE": lambda: core.fitted(core.Crane(span=10, length=16, rail_z=6, girders=2, supports="COLUMNS")),
         "JIB_PILLAR": lambda: core.fitted(kinds.start("JIB_PILLAR")), "GANTRY": lambda: core.fitted(kinds.start("GANTRY"))}


CRANE_A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_crane_a.step")


def update():
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()


def crane(sc, kind="BRIDGE", at=None):
    root = WC.make(sc, START[kind](), at=at)
    update()
    return root


def film(sc, root, style=None):
    """The hoist, the bridge (or the jib) and the trolley start and stop."""
    j = {k: WC.joint(sc, root, k) for k in KEYS}
    lim = core.sizes(WC.crane_of(root)).limits
    if style:
        j["hoist"].swing = style
    a = sc.fresing.animations.add()
    a.name, a.fps = "A", "25"
    turn = j["bridge"].kind == "ROTATE"
    for k, t, d, to in (("hoist", 0, 1, 0.6 * lim["hoist"][1]), ("bridge", 1, 2.0, math.radians(60) if turn else 3.0),
                        ("trolley", 3.5, 1.2, 0.5 * lim["trolley"][1])):
        b = a.blocks.add()
        b.kind, b.joint, b.start, b.duration = "JOINT", j[k].name, t, d
        if j[k].kind == "ROTATE":
            b.to_angle = to
        else:
            b.to_dist = to
    a.tail = 2.0                                              # (the load swings on after the last stop)
    return a


def points(ob) -> np.ndarray:
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    v = np.empty(len(ev.data.vertices) * 3, np.float32)
    ev.data.vertices.foreach_get("co", v)
    m = np.array(ev.matrix_world, np.float64)
    return v.reshape(-1, 3) @ m[:3, :3].T + m[:3, 3]


def seen_from(ob, p) -> np.ndarray:
    m = np.linalg.inv(np.array(ob.matrix_world, np.float64))
    return p @ m[:3, :3].T + m[:3, 3]


def low_points(rope) -> np.ndarray:
    g = rope.vertex_groups[WC.ROPE_GROUP].index
    return np.array([any(e.group == g for e in v.groups) for v in rope.data.vertices])


def as_before_0803c(sc, root):
    """The rope as an older project has it: a shape key "Lower", driven by the hoist joint."""
    rope = WC.objects(root)[WC.ROPE]
    me, low, j = rope.data, low_points(rope), WC.joint(sc, root, "hoist")
    rope.modifiers.clear()
    rope.vertex_groups.clear()
    base = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", base)
    base = base.reshape(-1, 3)
    base[low, 2] += 0.2
    me.vertices.foreach_set("co", base.reshape(-1))
    rope.shape_key_add(name="Basis", from_mix=False)
    key = rope.shape_key_add(name="Lower", from_mix=False)
    key.slider_max = 10.0
    far = base.copy()
    far[low, 2] -= 10.0
    key.data.foreach_set("co", far.reshape(-1))
    joints._scripted(me.shape_keys.driver_add('key_blocks["Lower"].value'), j.motion, joints.expression(0.1, 0.02))
    j.swing, j.swing_top = "NONE", 0.0
    update()
    return rope


# ------------------------------------------------------------------------------------------------- the falls lean along

@pytest.mark.parametrize("kind", list(START))
@pytest.mark.parametrize("at", [None, Matrix.Translation((3, -2, 0.5)) @ Matrix.Rotation(2.0, 4, "Z")])
def test_the_falls_lean_with_the_hook_block(registered, kind, at):
    sc = T._new()
    root = crane(sc, kind, at)
    have = WC.objects(root)
    rope, hook, trolley = have[WC.ROPE], have["hook"], have["trolley"]
    low = low_points(rope)
    p = points(rope)
    on_hook, on_trolley = seen_from(hook, p[low]), seen_from(trolley, p[~low])
    a = film(sc, root, "LIVELY")
    out = animation.bake(sc, a)
    r = swing.LAST[0]
    assert math.degrees(r["angle"].max()) > 1.5, math.degrees(r["angle"].max())
    top = int(np.argmax(r["angle"]))
    for f in sorted({1, top + 1, *range(5, out["frames"], 23)}):
        sc.frame_set(f)
        p = points(rope)
        assert np.abs(seen_from(hook, p[low]) - on_hook).max() < 2e-4, f          # on the block's sheaves, always
        assert np.abs(seen_from(trolley, p[~low]) - on_trolley).max() < 2e-4, f   # and on the trolley's
        lo, axis = WC.rope_reach(root)
        assert abs(lo - axis) < 1e-3
    sc.frame_set(top + 1)
    lean = np.degrees(math.acos(min(1.0, abs(hook.matrix_world.to_3x3().col[2].normalized().z))))
    assert lean == pytest.approx(math.degrees(r["angle"][top]), abs=0.05)
    animation.clear_keys(sc, forget=True)
    update()
    assert hook.matrix_world.to_3x3().col[2].normalized().z > 1 - 1e-9


@pytest.mark.parametrize("kind", list(START))
def test_a_crane_of_an_older_project_gets_the_rope_at_build(registered, kind):
    sc = T._new()
    root = crane(sc, kind)
    want = points(WC.objects(root)[WC.ROPE])
    rope = as_before_0803c(sc, root)
    assert np.abs(points(rope) - want).max() < 1e-4                 # (the old rope hung the same)
    a = film(sc, root)
    animation.bake(sc, a)
    assert not swing.LAST and rope.data.shape_keys is not None      # None: nothing changes
    j = WC.joint(sc, root, "hoist")
    j.swing = "CALM"
    animation.bake(sc, a)
    assert swing.LAST and rope.data.shape_keys is None and WC.rope_hooked(rope)
    assert j.swing_top == pytest.approx(core.sizes(WC.crane_of(root)).block_gap, abs=1e-6)
    lo, axis = WC.rope_reach(root)
    assert abs(lo - axis) < 1e-3
    animation.clear_keys(sc, forget=True)
    for k in KEYS:
        joints.set_value(WC.joint(sc, root, k), 0.0, use_limits=False)
    update()
    assert np.abs(points(rope) - want).max() < 1e-4


def test_an_older_ropes_mesh_shared_by_a_copy_is_not_changed_for_the_copy(registered):
    sc = T._new()
    root = crane(sc)
    rope = as_before_0803c(sc, root)
    other = rope.copy()
    sc.collection.objects.link(other)
    WC.joint(sc, root, "hoist").swing = "CALM"
    WC.ropes_for_build(sc)
    assert rope.data is not other.data and other.data.shape_keys is not None and rope.data.shape_keys is None


# ------------------------------------------------------------------------------------------- Calm, None, kept, copied

def test_a_new_crane_is_calm_and_a_change_keeps_the_choice(registered):
    sc = T._new()
    root = crane(sc)
    j = WC.joint(sc, root, "hoist")
    assert j.swing == "CALM"
    for style in ("NONE", "LIVELY"):
        WC.joint(sc, root, "hoist").swing = style
        WC.remake(sc, root, core.fitted(core.Crane(span=12, length=16, rail_z=7, girders=1, supports="COLUMNS")))
        j = WC.joint(sc, root, "hoist")
        assert j.swing == style
        assert j.swing_top == pytest.approx(core.sizes(WC.crane_of(root)).block_gap, abs=1e-6)
    hook = WC.objects(root)["hook"]                         # a sub-assembly deleted: its joints are made again
    for ob in [*hook.children_recursive, hook]:
        bpy.data.objects.remove(ob, do_unlink=True)
    WC.remake(sc, root, WC.crane_of(root))
    assert WC.joint(sc, root, "hoist").swing == "LIVELY" and WC.rope_hooked(WC.objects(root)[WC.ROPE])


def test_a_copied_crane_has_its_rope_on_its_own_hook(registered):
    from fresing_render.blender import copy
    sc = T._new()
    root = crane(sc)
    WC.joint(sc, root, "hoist").swing = "LIVELY"
    copy.paste(sc, [root])
    two = [r for r in WC.cranes(sc) if r != root]
    assert len(two) == 1
    b = two[0]
    ja, jb = WC.joint(sc, root, "hoist"), WC.joint(sc, b, "hoist")
    assert jb.name != ja.name and jb.swing == "LIVELY" and jb.swing_top == pytest.approx(ja.swing_top)
    still = points(WC.objects(root)[WC.ROPE])
    joints.set_value(jb, 1.5)
    update()
    lo, axis = WC.rope_reach(b)
    assert abs(lo - axis) < 1e-3
    assert np.abs(points(WC.objects(root)[WC.ROPE]) - still).max() < 1e-6


def test_a_crane_the_film_does_not_move_costs_nothing(registered):
    """A new crane is Calm: a film of something else is built without a look at its load."""
    sc = T._new(CRANE_A)
    ob = next(o for o in sc.objects if o.type == "MESH" and o.get("fr_kind") == "part")
    root = crane(sc)
    update()
    j = joints.create(sc, "SLIDE", [ob], Vector((0, 0, 0)), Vector((1, 0, 0)), "Else")
    assert joints.get_value(WC.joint(sc, root, "hoist")) == 0.0
    a = sc.fresing.animations.add()
    a.name = "A"
    b = a.blocks.add()
    b.kind, b.joint, b.start, b.duration, b.to_dist = "JOINT", j.name, 0.0, 1.0, 1.0
    out = animation.bake(sc, a)
    assert not swing.LAST and not out["warnings"]


def test_another_swing_asks_for_build_again(registered):
    sc = T._new()
    root = crane(sc)
    animation.bake(sc, film(sc, root))
    assert not sc.get(animation.STALE)
    WC.joint(sc, root, "hoist").swing = "LIVELY"
    assert sc.get(animation.STALE)


# --------------------------------------------------------------------------------------------------------- the two rows

def test_the_row_in_cranes_is_the_picked_cranes(registered, tmp_path):
    from fresing_render.blender import maker_cranes as MC, ops_maker_cranes as K
    sc = T._new(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "test_mill.step"))
    mk = sc.fresing.maker
    assert mk.crane_swing == "NONE" and K.hoist(sc) is None                    # no crane picked
    MC.set_up_test(sc, str(tmp_path))
    if K.picked(sc) is None:
        pytest.fail("no crane is picked after the set-up")
    j = K.hoist(sc)
    assert j is not None and j.swing == "CALM" == mk.crane_swing
    mk.crane_swing = "LIVELY"
    assert K.hoist(sc).swing == "LIVELY" and mk.crane_swing == "LIVELY"


def test_only_a_slide_that_runs_up_and_down_has_the_row(registered):
    sc = T._new(CRANE_A)
    ob = next(o for o in sc.objects if o.type == "MESH" and o.get("fr_kind") == "part")
    update()
    for tilt, want in ((0, True), (8, True), (15, False), (90, False), (180, True)):
        d = Vector((math.sin(math.radians(tilt)), 0, math.cos(math.radians(tilt))))
        j = joints.create(sc, "SLIDE", [ob], Vector((0, 0, 3)), d, "Hoist")
        update()
        assert swing.offered(j) is want, tilt
        assert j.swing == "NONE"                                               # a joint of your own: as before
        joints.remove(sc, j)
    j = joints.create(sc, "ROTATE", [ob], Vector((0, 0, 3)), Vector((0, 0, 1)), "Turn")
    assert not swing.offered(j)


# ---------------------------------------------------------------------------------------------------------- the 3D page

@pytest.fixture(scope="module", params=("ROPE", "CHAIN"))       # (a small jib's chain hoist: task 0831a)
def page(request, tmp_path_factory):
    from test_web3d_workshop import export
    from fresing_render.blender import cameras, web3d_doors as WD
    sc = T._new()
    root = WC.make(sc, kinds.start("JIB_PILLAR", hoist=request.param), at=Matrix.Translation((1, 2, 0)) @ Matrix.Rotation(0.7, 4, "Z"))
    update()
    a = film(sc, root, "LIVELY")
    sc.camera = cameras.add_camera(sc, "ISO")
    animation.bake(sc, a)
    top = int(np.argmax(swing.LAST[0]["angle"]))
    sc.frame_set(top + 1)                                     # exported while it leans
    m = export(sc, tmp_path_factory.mktemp("rope"), animation=True)
    rope = WC.objects(root)[WC.ROPE]
    m["rope"], m["fps"] = rope.name, sc.render.fps / sc.render.fps_base
    m["lean"] = math.degrees(swing.LAST[0]["angle"][top])
    m["parts"] = 1 if request.param == "ROPE" else 3          # (with the trailing cable and its carriers)
    m["want"] = {}
    for f in (0, 30, top, sc.frame_end - 3):
        sc.frame_set(f + 1)
        m["want"][f] = WD.drawn_points(rope)
    return m


def _far(want, got) -> float:
    from mathutils.kdtree import KDTree
    kd = KDTree(len(want))
    for i, v in enumerate(want):
        kd.insert(v, i)
    kd.balance()
    return max(kd.find(v)[2] for v in got)


def test_the_pages_film_leans_the_rope(registered, page):
    bend = page["job"]._bends[page["rope"]]
    node = {ob.name: n for ob, n in page["job"]._nodes}
    ids = [node[page["rope"]], node[bend.motion.name]]
    main = next(i for i, x in enumerate(page["doc"]["animations"]) if "fr_lead_joint" not in (x.get("extras") or {}))
    still = lead.file_places(page["doc"], ids)
    assert page["lean"] > 1.5
    for f, want in page["want"].items():
        now = lead.clip_places(page["doc"], page["binary"], main, ids, f / page["fps"])
        at = dict(zip(ids, np.where(np.isnan(now), still, now)))
        got = wd.page_points(page["doc"], page["binary"], ids[0], at)
        assert _far(want, got) < 1e-3, f


def test_the_rope_leans_in_a_browser(registered, page):
    from test_web3d_rope import _browser
    from test_web3d_workshop import DOORS_JS
    from test_web_player import probe
    html = page["out"]["html"]
    _browser(html)
    steps = [{"eval": "frPage.paused = true, 0"}]
    for f in page["want"]:
        steps += [{"eval": f"frPage.setTime({f / page['fps']}), 0"}, {"wait": 300}, {"eval": DOORS_JS}]
    o = probe(html, steps, query="soft=0")
    assert o["ok"], o
    for i, (f, want) in enumerate(page["want"].items()):
        got = list(o["out"][3 * i + 3].values())
        assert len(got) == page["parts"] and min(_far(want, g) for g in got) < 1.5e-3, f
