"""Things for gardens (task 1015c) in a Blender scene: one mesh used many times, changing, taking one out of many, what 2,000 of them cost."""
from __future__ import annotations

SECS = 80      # until a run has recorded it (task 1022)

import json
import math
import sys
import time
from pathlib import Path

import bpy
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import steady  # noqa: E402

from fresing_render.blender import garden_looks as L, garden_things as GT  # noqa: E402
from fresing_render.core import garden_things as G  # noqa: E402


@pytest.fixture
def scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def drawn(scene):
    """[(object name, place)] of what a picture would show, the instances too."""
    dg = bpy.context.evaluated_depsgraph_get()
    return [(q.object.name, tuple(round(x, 3) for x in q.matrix_world.translation), len(q.object.data.polygons)) for q in dg.object_instances
            if q.object.type == "MESH" and q.object.data and len(q.object.data.polygons)]


def test_two_of_the_same_share_one_mesh(scene):
    a = GT.add(scene, G.ask("bike", colour="red"), (1, 2, 0), 30)
    b = GT.add(scene, G.ask("bike", colour="blue", wear=.9), (3, 2, 0))
    assert a.data is b.data and GT.asked(a)["colour"] == "red"
    assert tuple(a["fr_g_c"]) != tuple(b["fr_g_c"])
    assert math.degrees(a.rotation_euler.z) == pytest.approx(30, abs=.01)
    assert len(GT.things(scene)) == 2


def test_near_and_far(scene):
    ob = GT.add(scene, G.ask("shed"))
    n = {}
    for lv in ("NEAR", "FAR"):
        GT.set_level(ob, lv)
        n[lv] = sum(q[2] for q in drawn(scene))
    assert n["NEAR"] == len(G.draw(G.ask("shed"))["T"]) and n["FAR"] == len(G.draw(G.ask("shed"), "far")["T"]) <= 400


def test_change_and_tidy(scene):
    ob = GT.add(scene, G.ask("shed"))
    before = len(GT.shapes())
    GT.change(ob, colour="green", wear=1.0)
    assert len(GT.shapes()) == before                                # paint is no new shape
    a = GT.change(ob, door="open", size=(3.0, 2.0))
    assert a["door"] == "open" and a["colour"] == "green" and GT.asked(ob) == a
    GT.tidy()
    assert len(GT.shapes()) == before
    GT.remove(ob)
    assert not GT.shapes() and not GT.things(scene)


def some(n, seed=1):
    r = np.random.default_rng(seed)
    ids = ["bike", "wheelie_bin", "trampoline", "shed", "table", "pot", "gnome", "covered_boat"]
    return [(G.ask(ids[i % len(ids)], number=int(i % 3), wear=round(float(r.random()), 2)), (float(r.uniform(-300, 300)), float(r.uniform(-300, 300)), 0.0), float(r.uniform(0, 360))) for i in range(n)]


def test_every_row_of_many_is_its_own_shape(scene):
    rows = some(24)
    ob = GT.add_many(scene, rows)
    GT.set_level(ob, "NEAR")
    got = {q[1]: q[2] for q in drawn(scene)}
    assert len(got) == 24
    for a, at, _h in rows:
        near = [n for p, n in got.items() if max(abs(p[0] - at[0]), abs(p[1] - at[1])) < .01]
        assert near == [len(G.draw(a)["T"])], a
    assert [(q[0], q[2]) for q in GT.rows(ob)] == [(a, pytest.approx(h, abs=1e-3)) for a, _at, h in rows]


def test_take_one_out_of_many(scene):
    rows = some(9)
    ob = GT.add_many(scene, rows)
    one = GT.take_out(scene, ob, 4)
    assert GT.asked(one) == rows[4][0] and len(GT.rows(ob)) == 8
    assert tuple(one.location) == pytest.approx(rows[4][1], abs=1e-3)
    assert len({q[1] for q in drawn(scene)}) == 9


def test_a_click_finds_its_row(scene):
    rows = [(G.ask("skip"), (10.0 * i, 0.0, 0.0), 0.0) for i in range(4)]
    ob = GT.add_many(scene, rows)
    hit, _p, _n, _i, _o, m = scene.ray_cast(bpy.context.evaluated_depsgraph_get(), (20.2, 0, 9), (0, 0, -1))
    assert hit and GT.row_at(ob, m) == 2


def test_a_saved_project_brings_them_back(scene, tmp_path):
    GT.add(scene, G.ask("mower")), GT.add_many(scene, some(16))
    want = sorted(drawn(scene))
    path = str(tmp_path / "garden.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    now = bpy.context.scene
    assert sorted(drawn(now)) == want
    n = len(GT.shapes())
    GT.add(now, G.ask("mower"))
    assert len(GT.shapes()) == n                                     # the shape that came with the file is used again


def test_many_are_cheap(scene):
    """2,000 things: two objects' work, no mesh of their own, set down in less than 1.5 s of processor time."""
    rows = some(2000)
    GT.add_many(scene, rows[:24])                                    # the shapes themselves
    objects, meshes = len(bpy.data.objects), len(bpy.data.meshes)
    mark = steady.start(time.thread_time)
    GT.add_many(scene, rows)
    took = steady.since(mark)
    print(f"2,000 things set down in {took:.2f} s of processor time")
    assert took < 1.5
    assert len(bpy.data.objects) == objects + 1 and len(bpy.data.meshes) == meshes + 1


def test_the_looks_have_their_numbers(scene):
    for kind in G.LOOKS:
        m = L.material(kind)
        assert m.node_tree.nodes and any(n.type == "OUTPUT_MATERIAL" and n.inputs["Surface"].is_linked for n in m.node_tree.nodes), kind
        assert L.material(kind) is m
    assert L.material("plastic#d02010") is not L.material("plastic")


def test_what_is_stored_is_plain(scene):
    ob = GT.add(scene, G.ask("gnome"))
    assert json.loads(ob[GT.TEXT]) == G.ask("gnome")
