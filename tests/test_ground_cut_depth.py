"""Task 0941: the look into the ground reads the right depth, wherever the cable lies across the slot, and is worked out again
when it must be (findings of the large reviews of 28 Dec: 0869b 1 – 3, 0933a 5 and 8 and its smaller points)."""

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import test_ground_cut_app as T  # noqa: E402
from test_ground_cut_app import registered, sc  # noqa: E402,F401 – the fixtures

from fresing_render.blender import (animation, build, ground_cable_example as E, ground_cut as C, ground_cut_draw as D,  # noqa: E402
                                    ground_cut_example as X, maker_terrain, ops_ground_cut, units_choice)
from fresing_render.core import units as U  # noqa: E402

SPLIT_FROM = "test_ground_cut_app"


def world_points(ob):
    me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    M = np.array(ob.matrix_world)
    return me, co.reshape(-1, 3).astype(float) @ M[:3, :3].T + M[:3, 3]


def depth_line(sc):  # noqa: F811
    """(its place seen from above, the height it starts at, the height it ends at), or None: it is not there."""
    me, w = world_points(C.part(sc, C.MARKS))
    if "gm_k" not in me.attributes:
        return None
    k, g = np.empty(len(w), np.float32), np.empty(len(w) * 3, np.float32)
    me.attributes["gm_k"].data.foreach_get("value", k)
    me.attributes["gm_p"].data.foreach_get("vector", g)
    g, on = g.reshape(-1, 3), np.abs(k - 1.0) < 0.1
    if not on.any():
        return None
    a, b = on & (g[:, 1] < 0.01), on & (g[:, 1] > 0.99)
    middle = np.linalg.lstsq(np.c_[g[a][:, 0], np.ones(int(a.sum()))], w[a][:, :2], rcond=None)[0][1]
    return middle, float(np.median((w[:, 2] - g[:, 2])[a])), float(np.median((w[:, 2] - g[:, 2])[b]))


def lies(sc, ob, place):  # noqa: F811
    """How deep the part's top lies there, from its own shape cut by the plane across the line (no node tree)."""
    p = C._PLANS[sc.session_uid]
    s, o = p.line.to_su(place[None])[0, 0], p.line.dir[int(p.line.piece(place[None])[0])]
    me, w = world_points(ob)
    e = np.empty(len(me.edges) * 2, np.int32)
    me.edges.foreach_get("vertices", e)
    a, b = w[e[::2]], w[e[1::2]]
    h, k = (a[:, :2] - p.line.at([s])[0]) @ o, (b[:, :2] - p.line.at([s])[0]) @ o
    x = (h < 0) != (k < 0)
    q = a[x] + (h[x] / (h[x] - k[x]))[:, None] * (b[x] - a[x])
    ground = p.height(q[:, 0], q[:, 1])
    su = p.line.to_su(q[:, :2])
    m = (np.abs(su[:, 0] - s) < 0.3) & (np.abs(su[:, 1]) < 8.0) & (q[:, 2] < ground)
    return float((ground - q[:, 2])[m].min())


def test_every_cable_in_a_bend_is_read_at_its_top(tmp_path):
    """Five cables through a guide, a wide bend, a beach that falls: of 20 depth lines four were there (review 0933a 5)."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    assert bpy.ops.fresing.import_step(filepath=os.path.join(T.HERE, "data", E.MODEL), quality="draft") == {"FINISHED"}
    root = build.model_roots(scene)[0]
    got = E.set_up_test(scene, root)
    s = scene.fresing.ground_cut
    s.digger, s.part = E.named(scene, "SHARE"), root
    s["length"], s["mark_at"] = 11.0, 62.0
    s.on = True
    animation.bake(scene, got["animation"])
    # the cut stands behind the cables too: they belong to no model, and were not looked at
    p = C._PLANS[scene.session_uid]
    assert {f"Cable {i}" for i in range(1, 6)} <= {q[3] for q in p.found}
    seen = []
    for side in ("LEFT", "RIGHT"):
        s.side = side
        for f in (260, 320, 400, 480):
            scene.frame_set(f)
            for it in scene.fresing.cables:
                ops_ground_cut.give(scene, "MARK", it.part)
                bpy.context.view_layer.update()
                line = depth_line(scene)
                assert line is not None, (side, f, it.name)
                assert line[1] - line[2] == pytest.approx(lies(scene, it.part, line[0]), abs=0.01), (side, f, it.name)
                seen.append(line[1] - line[2])
    assert len(seen) == 40 and min(seen) > 0.3
    # another unit: the marks are written in it at once
    m = C.part(scene, C.MARKS).modifiers[D.MOD]

    def written():
        ids = C.soil_draw._ids(m.node_group)
        return tuple(getattr(m.properties.inputs, ids[k]).value for k in ("Unit", "Word"))
    assert written() == (1.0, " m")
    keep = U.current()
    try:
        units_choice.S.set_unit(units_choice.store(), "distance", "ft")
        units_choice.chosen(write=False)
        assert written() == (pytest.approx(0.3048), " ft")
    finally:
        units_choice.S.set_unit(units_choice.store(), "distance", "m")
        units_choice.chosen(write=False)
        U.set_current(keep)
    assert written() == (1.0, " m")


@pytest.fixture
def still(sc):  # noqa: F811
    """A flat terrain, a straight line across it, a typed slot; ``put``: one part of the model is this box, the rest hidden."""
    from fresing_render.blender import logic
    X.make_ground(sc, lambda: maker_terrain.make(sc, 80.0, 60.0, 0.5))
    ob = X.named(sc, "CABLE 1")
    logic.set_visible_flags_many([o for o in sc.objects if o.type == "MESH" and build.model_root_of(o) is not None and o != ob], True)
    s = sc.fresing.ground_cut
    s.where, s.start, s.end, s.side = "LINE", (-10.0, 0.0), (10.0, 0.0), "RIGHT"
    s.slot, s.slot_wide, s.slot_deep, s.shift, s.length = "TYPED", 0.4, 1.5, 0.0, 4.0
    s.staff = s.names = False
    s.mark_at, s["mark_size"] = 50.0, 20.0
    s.mark_part = ob

    def put(lo, hi, part=ob):
        z = float(maker_terrain.current(sc).height(np.zeros(1), np.zeros(1))[0])
        c = np.array([(x, y, q) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for q in (lo[2] + z, hi[2] + z)])
        inv = np.linalg.inv(np.array(part.matrix_world))
        me = bpy.data.meshes.new("box")
        me.from_pydata([tuple(v) for v in c @ inv[:3, :3].T + inv[:3, 3]], [],
                       [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
        part.data = me
        bpy.context.view_layer.update()
        s.on = False
        s.on = True
        bpy.context.view_layer.update()
    return put, s, sc


def deep(sc):  # noqa: F811
    bpy.context.view_layer.update()
    line = depth_line(sc)
    return None if line is None else line[1] - line[2]


def test_a_shallow_cable_reads_its_top(still):
    """The look down started 5 cm under the ground, inside a part whose top lay 2 cm deep: 42 cm, its underside (review 0869b 1)."""
    put, _s, sc = still  # noqa: F811
    for top in (0.04, 0.06, 0.30):
        put((-1.0, -0.1, -top - 0.40), (1.0, 0.1, -top))
        assert deep(sc) == pytest.approx(top, abs=0.002), top
    put((-1.0, -0.1, -0.42), (1.0, 0.1, -0.005))
    assert deep(sc) is None                                            # (no room for a line on half a centimetre)
    put((-1.0, 0.9, -0.80), (1.0, 1.0, -0.70))                          # beside the slot, seen from the front of the face
    assert deep(sc) == pytest.approx(0.70, abs=0.002)
    put((-1.0, -0.1, -0.60), (1.0, 0.1, 0.80))                          # a tool that comes up out of the ground: its foot
    assert deep(sc) == pytest.approx(0.60, abs=0.002)
    put((-9.0, -0.1, -0.60), (-8.0, 0.1, -0.30))                        # it lies elsewhere
    assert deep(sc) is None


def test_a_long_part_between_its_corners_and_another_opening(still):
    """A beam whose ends lie far off crossed the opening behind the face: nothing was found (review 0869b 2); found, it was
    not looked for again when the opening became another one (3)."""
    put, s, sc = still  # noqa: F811
    put((-8.0, 0.7, -1.2), (8.0, 0.9, -1.0))
    assert C.cut_at(sc, C._PLANS[sc.session_uid]) == pytest.approx(-0.98, abs=0.005)
    assert deep(sc) == pytest.approx(1.0, abs=0.002)
    put((5.0, 0.7, -1.2), (8.0, 0.9, -1.0))                             # outside the opening in the middle …
    assert C.cut_at(sc, C._PLANS[sc.session_uid]) == pytest.approx(-0.28, abs=0.005)
    s.window = "WHOLE"                                                 # … in the whole one
    assert C.cut_at(sc, C._PLANS[sc.session_uid]) == pytest.approx(-0.98, abs=0.005)
    s.window = "TRAVELS"
    assert C.cut_at(sc, C._PLANS[sc.session_uid]) == pytest.approx(-0.28, abs=0.005)
    s.shift = 5.0                                                      # it is looked for where the opening is, not at the line's middle
    assert C.cut_at(sc, C._PLANS[sc.session_uid]) == pytest.approx(-0.98, abs=0.005)


def test_a_tool_over_the_ground_keeps_the_opening(still):
    """A flat underside over the ground: the front of the opening was a division by zero, both ends at -3.4e38 m (review 0933a 8)."""
    put, s, sc = still  # noqa: F811
    s.where, s.slot, s.digger = "WAY", "DUG", X.named(sc, "CABLE 1")
    ends = {}
    for name, z in (("under", -0.8), ("over", 0.7)):
        put((-0.5, -0.1, z), (0.5, 0.1, z + 0.6))
        n = T.numbers(sc)
        ends[name] = n["s0"], n["s1"]
        assert np.isfinite(ends[name]).all() and n["s1"] - n["s0"] == pytest.approx(4.0, abs=0.01), (name, ends)
    assert ends["over"] == pytest.approx(ends["under"], abs=0.01)
    assert len(world_points(C.part(sc, C.BODY))[1]) > 0
    assert any("not under the ground" in w for w in C.said(sc))


def test_no_hand_edit_where_nobody_made_one(sc):  # noqa: F811
    """The cut's own keys were written after Build had noted its keys: the next Build took them for the user's (review 0933a)."""
    a = X.set_up_test(sc, 6.0)
    animation.bake(sc, a)
    C.settings(sc).mark = False
    for b in a.blocks:
        b.start, b.duration = 0.5 * b.start, 0.5 * b.duration
    said = animation.bake(sc, a)["warnings"]
    assert not [w for w in said if "own change" in w or "by hand" in w], said
    animation.clear_keys(sc)
    assert not [w for w in animation.bake(sc, a)["warnings"] if "own change" in w]
    sc.frame_set(sc.frame_end)
    assert T.numbers(sc)["s1"] - T.numbers(sc)["s0"] == pytest.approx(11.0, abs=0.01)


def test_one_section_old_ground_to_cable_top(still):
    from mathutils import Vector
    put, s, scene = still
    terrain = maker_terrain.current(scene)
    terrain.remove_stamp(maker_terrain.PAD)
    win = terrain.window(-6, -2, 6, 2)
    _, y = terrain.grid(win)
    terrain.base[win] += 0.12 * np.maximum(1 - abs(y) / 0.5, 0)
    terrain._changed(win)
    maker_terrain.update(scene)
    bpy.context.view_layer.update()
    # Read the uncut surface from the actual mesh at this station before opening it.
    hits = []
    for tile in maker_terrain.tiles(scene):
        M = tile.matrix_world
        ok, point, _, _ = tile.ray_cast(M.inverted() @ Vector((0, 0.01, 20)), Vector((0, 0, -1)))
        if ok:
            hits.append((M @ point).z)
    s.start, s.end = (-10, 0.25), (10, 0.25)
    put((-2, 0.0, -1.0), (2, 0.01, -0.8))
    ops_ground_cut.give(scene, "MARK", s.mark_part)
    bpy.context.view_layer.update()
    at, top, bottom = depth_line(scene)
    model = float(terrain.height(np.array([0.0]), np.array([0.01]))[0])
    _, points = world_points(s.mark_part)
    cable = points[:, 2].max()
    print("same section", scene.frame_current, at, top, bottom, max(hits), model, cable)
    assert abs(at[0]) < 0.01
    assert max(abs(top - max(hits)), abs(top - model), abs(bottom - cable), abs((top - bottom) - (model - cable))) < 0.01
    assert "below old ground" in C.part(scene, C.MARKS).data["fr_cut_key"]


def test_moving_a_mark_never_rewrites_the_ground(still, monkeypatch):
    put, s, scene = still
    put((-2, 0, -1), (2, 0.1, -0.8))
    old = depth_line(scene)
    writes = []
    original = D.line_mesh
    def write(*args):
        writes.append(1)
        return original(*args)
    monkeypatch.setattr(D, "line_mesh", write)
    s.mark_at = 65
    bpy.context.view_layer.update()
    assert abs(depth_line(scene)[0][0] - old[0][0]) > 0.4
    assert not writes
    s.length = 5
    assert writes
