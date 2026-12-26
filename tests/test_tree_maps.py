"""Task 0431 (0414 G3, point 21): one parent → children map and one object → collections map per operation.

``ob.children`` / ``children_recursive`` / ``users_collection`` search the whole file at every call; asked per part an
operation grew with the square of the part count. ``blender/tree_maps.py`` gives the same answers from one pass."""

import ast
import os
import time

import pytest

import steady  # noqa: E402  (tests/steady.py, tasks 0745 / 0745b)

bpy = pytest.importorskip("bpy")

from fresing_render.blender import fade, tree_maps  # noqa: E402

HERE = os.path.dirname(__file__)
BLENDER = os.path.join(HERE, "..", "fresing_render", "blender")


def _empty():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def _model(n_parts: int, per_asm: int = 100, decals_every: int = 0):
    """``n_parts`` bare mesh parts in sub-assemblies of ``per_asm``, as an imported model; a decal on every
    ``decals_every``-th part."""
    sc = _empty()
    col = bpy.data.collections.new("Model")
    sc.collection.children.link(col)
    me = bpy.data.meshes.new("m")
    me.from_pydata([(0, 0, 0), (1, 0, 0), (0, 1, 0)], [], [(0, 1, 2)])
    roots = []
    for i in range(max(1, n_parts // per_asm)):
        r = bpy.data.objects.new(f"ASM {i:05d}", None)
        col.objects.link(r)
        roots.append(r)
    parts = []
    for i in range(n_parts):
        o = bpy.data.objects.new(f"P {i:06d}", me)
        o.parent = roots[i % len(roots)]
        col.objects.link(o)
        parts.append(o)
        if decals_every and i % decals_every == 0:
            d = bpy.data.objects.new(f"D {i:06d}", me)
            d["fr_kind"] = "decal"
            d.parent = o
            col.objects.link(d)
    return sc, roots, parts


def test_the_maps_give_what_blender_gives():
    sc = _empty()
    a = bpy.data.collections.new("A")
    b = bpy.data.collections.new("B")
    sc.collection.children.link(a)
    a.children.link(b)
    objs = []
    for i in range(12):
        o = bpy.data.objects.new(f"O{i:02d}", None)
        (a if i % 3 else b).objects.link(o)
        if i % 4 == 0:
            sc.collection.objects.link(o)
        objs.append(o)
    for i, o in enumerate(objs[1:], 1):
        o.parent = objs[(i - 1) // 2]                # a binary tree, three levels and more
    m = tree_maps.Maps()
    for o in objs:
        assert [c.name for c in m.children(o)] == [c.name for c in o.children]
        assert sorted(c.name for c in m.children_recursive(o)) == sorted(c.name for c in o.children_recursive)
        assert sorted(c.name for c in m.collections(o)) == sorted(c.name for c in o.users_collection)
    # outside an operation the module asks Blender; inside, the operation's maps (made once)
    assert tree_maps.active() is None
    assert tree_maps.children(objs[0]) == list(objs[0].children)
    n0 = tree_maps.SCANS[0]
    with tree_maps.operation() as op:
        assert tree_maps.active() is op
        for o in objs:
            tree_maps.children(o)
            tree_maps.children_recursive(o)
            tree_maps.collections(o)
    assert tree_maps.SCANS[0] - n0 == 2              # one pass for the children, one for the collections
    assert tree_maps.active() is None


def test_forget_sees_new_children():
    sc = _empty()
    p = bpy.data.objects.new("P", None)
    sc.collection.objects.link(p)
    m = tree_maps.Maps()
    assert m.children(p) == []
    c = bpy.data.objects.new("C", None)
    sc.collection.objects.link(c)
    c.parent = p
    m.forget()
    assert m.children(p) == [c]


def test_decals_found_once_per_operation():
    """X-ray on every part: one children map for the whole click, the decals found as with ``ob.children``."""
    sc, _roots, parts = _model(600, per_asm=60, decals_every=50)
    n0 = tree_maps.SCANS[0]
    found = []
    m = tree_maps.Maps()
    for p in parts:
        found += [d.name for d in fade.decals_of(p, m)]
    assert tree_maps.SCANS[0] - n0 == 1
    assert found == [c.name for p in parts for c in p.children if c.get("fr_kind") == "decal"]
    assert len(found) == 12


def _one_operation(parts) -> float:
    """What an operation over every part does: its decals, its subtree, its collections – best of 3."""
    def one():
        with tree_maps.operation():
            for p in parts:
                tree_maps.children(p)
                tree_maps.children_recursive(p)
                tree_maps.collections(p)
    took, y = steady.best(one, tries=3, clock=time.thread_time)    # task 0745b: this thread's processor time, on
    return steady.scaled(took, y)                                  # the yardstick


def test_one_operation_grows_with_the_parts_not_their_square():
    """~10,000 bare objects: the same operation on 4 x the parts may take ~4 x as long, never ~16 x (the old
    per-part calls: ~2.5 ms each at 11,000 objects, ~25 s for the operation)."""
    _sc, _r, small = _model(2500)
    t_small = _one_operation(small)
    _sc, _r, big = _model(10000)
    t_big = _one_operation(big)
    print(f"2,500 parts {t_small * 1000:.1f} ms, 10,000 parts {t_big * 1000:.1f} ms")
    assert t_big < 2.0                               # the old calls: tens of seconds
    assert t_big < 9.0 * max(t_small, 0.005), (t_small, t_big)


# where a per-object ``children`` / ``children_recursive`` / ``users_collection`` call may still stand in the task's
# files: once per operation, not per part (counted by the attribute's name)
ALLOWED = {
    "linkages.py": {"users_collection": 2},          # the mechanism's frame: once, in the base's collection
    "section.py": {"users_collection": 4},           # the cut's plane / cap: once each, in the root's collection
    "coolant.py": {"children": 4, "children_recursive": 1},   # collection children; the head, once per Build
    "remove.py": {"children": 1, "users_collection": 1},   # a collection's children; the root's, once per model
    "fade.py": {}, "sequence.py": {}, "joint_show.py": {}, "house_bake.py": {}, "doublearm.py": {},
}


@pytest.mark.parametrize("name", sorted(ALLOWED))
def test_no_per_part_walks_left(name):
    tree = ast.parse(open(os.path.join(BLENDER, name), encoding="utf-8").read())
    seen: dict = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in ("children", "children_recursive", "users_collection"):
            if isinstance(node.value, ast.Name) and node.value.id in ("maps", "tree_maps", "kids", "m", "tree"):
                continue
            seen[node.attr] = seen.get(node.attr, 0) + 1
    for attr, n in seen.items():
        assert n <= ALLOWED[name].get(attr, 0), f"{name}: {n} x .{attr} (task 0431: ask tree_maps)"
