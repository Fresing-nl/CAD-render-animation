"""Task 0875b: after a move, a hide or a show only the parts that moved get a new box (``hover._Index.after``). Whatever was
done, the boxes must be the ones a fresh start gives – compared after every step of random runs – and the work is counted."""

import os
import random

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix, Vector  # noqa: E402

from test_hover_boxes import addon, crane, dg, imported, moved_check, parts, rays, same  # noqa: E402,F401

from fresing_render.blender import hide_later, hover, logic  # noqa: E402

HERE = os.path.dirname(__file__)


def fresh(sc):
    """The boxes made from nothing, beside the kept ones."""
    keep = dict(hover._MBOX)
    hover._MBOX.clear()
    got = hover._Index(sc, dg(), ("fresh",))
    hover._MBOX.clear()
    hover._MBOX.update(keep)
    got._loose(dg(), True)                                     # gone through whether something can bring instances or not
    return got


def check(sc):
    depsgraph = dg()
    idx = hover.box_index(sc, depsgraph) or hover.box_index(sc, depsgraph, build_now=True)
    want = fresh(sc)
    assert [o.name for o in idx.objs] == [o.name for o in want.objs]
    for a, b in ((idx.boxes, want.boxes), (idx.loose, want.loose)):
        assert a.lo.shape == b.lo.shape
        assert np.allclose(a.lo, b.lo, atol=1e-9) and np.allclose(a.hi, b.hi, atol=1e-9)
    assert np.allclose(idx.size, want.size)
    assert len(idx.copies) == len(want.copies)
    return idx


def plain(sc):
    """The crane without the plate that has a modifier."""
    bpy.data.objects.remove(bpy.data.objects["Test plate"])
    bpy.context.view_layer.update()
    return check(sc)


def test_a_move_places_only_what_moved(crane):  # noqa: F811
    plain(crane)
    builds, moved = hover._B["builds"], hover._B["moved"]
    p = parts(crane)[3]
    p.matrix_basis = Matrix.Translation((0.1, 0, 0)) @ p.matrix_basis
    bpy.context.view_layer.update()
    idx = check(crane)
    below = 1 + sum(o.type == "MESH" for o in p.children_recursive)
    assert idx.placed == below and hover._B["builds"] == builds and hover._B["moved"] == moved + 1


def test_a_hide_and_a_show_place_nothing(crane):  # noqa: F811
    plain(crane)
    ps = parts(crane)[:6]
    hide_later.ALWAYS[0] = True
    try:
        n = hover._B["builds"]
        logic.set_visible_flags_many(ps, True)
        bpy.context.view_layer.update()
        idx = check(crane)
        assert idx.placed == 0 and not {p.name for p in ps} & {o.name for o in idx.objs}
        logic.set_visible_flags_many(ps, False)
        bpy.context.view_layer.update()
        idx = check(crane)
        assert idx.placed == 0 and {p.name for p in ps} <= {o.name for o in idx.objs}
        assert hover._B["builds"] == n
    finally:
        hide_later.ALWAYS[0] = False
        hide_later._on_load()


def test_the_first_ray_after_a_move_has_its_boxes(crane):  # noqa: F811
    plain(crane)
    o, d = rays(crane, 1)[0]
    parts(crane)[3].location.x += 0.1
    bpy.context.view_layer.update()
    before = hover.stats()
    hover.ray(crane, dg(), o, d)
    after = hover.stats()
    assert after["fallback"] == before["fallback"] and after["boxes"] == before["boxes"] + 1


def test_with_instances_about_a_moving_scene_is_not_counted_through(crane):  # noqa: F811
    """The plate has a modifier: something may bring instances (plants on the ground: a hundred thousand). While the scene
    changes at every mouse move they are not gone through; once it stands still they are."""
    check(crane)
    p = parts(crane)[3]
    for _k in range(3):
        p.location.x += 0.1
        bpy.context.view_layer.update()
        assert hover.box_index(crane, dg()) is None
    assert hover.box_index(crane, dg()) is not None
    check(crane)


def _steps(sc, rnd):
    """What can happen to a model, one name -> what does it."""
    ps = parts(sc)
    p = rnd.choice(ps)
    n = rnd.randint(0, 10 ** 6)

    def move():
        p.matrix_basis = Matrix.Translation([rnd.uniform(-1, 1) for _ in "xyz"]) @ p.matrix_basis

    def turn():
        p.matrix_basis = p.matrix_basis @ Matrix.Rotation(rnd.uniform(-3, 3), 4, "XYZ"[rnd.randrange(3)])

    def scale():
        p.scale = [rnd.uniform(0.5, 1.5) for _ in "xyz"]

    def hide():
        logic.set_visible_flags_many(rnd.sample(ps, rnd.randint(1, 9)), rnd.random() < 0.5)

    def eye():
        p.hide_set(not p.hide_get())

    def quiet():
        hide_later.finish()

    def mesh():
        p.data.vertices[0].co = [rnd.uniform(-2, 2) for _ in "xyz"]
        p.data.update()

    def other_mesh():
        p.data = rnd.choice(ps).data

    def modifier():
        if p.modifiers:
            p.modifiers.clear() if rnd.random() < 0.5 else setattr(p.modifiers[0], "strength", rnd.uniform(-1, 1))
        else:
            p.modifiers.new("lift", "DISPLACE").strength = rnd.uniform(-1, 1)

    def add():
        o = bpy.data.objects.new(f"new {n}", p.data)
        o.location = [rnd.uniform(-3, 3) for _ in "xyz"]
        sc.collection.objects.link(o)

    def remove():
        got = [o for o in sc.objects if o.name.startswith("new ")]
        if got:
            bpy.data.objects.remove(rnd.choice(got))

    def parent():
        a, b = rnd.sample(ps, 2)
        if a not in b.children_recursive and b not in a.children_recursive and b.parent != a:
            b.parent = a

    def curve():
        got = bpy.data.objects.get("text")
        if got is None:
            got = bpy.data.objects.new("text", bpy.data.curves.new("text", "FONT"))
            sc.collection.objects.link(got)
        got.data.body = "abcdefgh"[: rnd.randint(1, 8)]

    def instances():
        got = bpy.data.objects.get("holder")
        if got is None:
            got = bpy.data.objects.new("holder", None)
            sc.collection.objects.link(got)
        if got.instance_type == "NONE":
            c = bpy.data.collections.get("inst") or bpy.data.collections.new("inst")
            if not len(c.objects):
                c.objects.link(bpy.data.objects.new("inst", p.data))
            got.instance_type, got.instance_collection = "COLLECTION", c
        elif rnd.random() < 0.5:
            got.instance_type = "NONE"
        got.location.x += 0.3

    def collection():
        c = bpy.data.collections.get("extra")
        if c is None:
            c = bpy.data.collections.new("extra")
            sc.collection.children.link(c)
            c.objects.link(bpy.data.objects.new(f"new c{n}", p.data))
        c.hide_viewport = not c.hide_viewport

    def frame():
        if rnd.random() < 0.5:
            p.keyframe_insert("location", frame=1)
            p.location.x += 1
            p.keyframe_insert("location", frame=9)
            p.hide_viewport = True
            p.keyframe_insert("hide_viewport", frame=5)
            p.hide_viewport = False
            p.keyframe_insert("hide_viewport", frame=8)
        sc.frame_set(rnd.randint(1, 10))

    return {f.__name__: f for f in (move, turn, scale, hide, hide, eye, quiet, mesh, other_mesh, modifier, add, remove, parent,
                                    curve, instances, collection, frame)}


@pytest.mark.parametrize("seed", range(6))
def test_whatever_happens_the_boxes_are_the_fresh_ones(crane, seed):  # noqa: F811
    rnd = random.Random(seed)
    if seed % 2:
        plain(crane)
    hide_later.ALWAYS[0] = True
    n = hover._B["moved"]
    done = []
    try:
        for _k in range(60):
            for _j in range(rnd.choice((1, 1, 2, 3))):
                steps = _steps(crane, rnd)
                often = ("move", "turn", "hide", "eye")
                name = rnd.choice(often) if rnd.random() < 0.5 else rnd.choice(sorted(steps))
                steps[name]()
                done.append(name)
                if rnd.random() < 0.3:
                    bpy.context.view_layer.update()
            try:
                check(crane)
            except AssertionError as exc:
                raise AssertionError(f"after {done[-6:]}") from exc
    finally:
        hide_later.ALWAYS[0] = False
        hide_later._on_load()
    assert hover._B["moved"] > n + 10


def test_the_ray_answers_as_blenders_after_moves_and_hides(crane):  # noqa: F811
    rnd = random.Random(4)
    plain(crane)
    ps = parts(crane)
    for k in range(6):
        p = rnd.choice(ps)
        p.matrix_basis = Matrix.Translation(Vector((rnd.uniform(-1, 1), 0, 0.2))) @ p.matrix_basis
        logic.set_visible_flags_many(rnd.sample(ps, 4), k % 2 == 0)
        bpy.context.view_layer.update()
        for o, d in rays(crane, 15, seed=k):
            same(crane, o, d)
