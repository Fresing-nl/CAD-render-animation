"""Task 0904f2: signals, platforms, fences … in the scene (``blender/rail_side.py``): put, moved and taken away with a click, a signal that
changes in a film, a platform in a terrain, a save that keeps the choices alone, undo. Blender as a Python module.

    ~/venv/bin/python -m pytest -q tests/test_rail_side_scene.py
"""

from __future__ import annotations

SECS = 51      # until a run has recorded it (task 1022)

import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import test_rail_beside_scene as Q  # noqa: E402
from test_rail_beside_scene import registered, scene  # noqa: E402,F401

from fresing_render.blender import maker_terrain as MT  # noqa: E402
from fresing_render.blender import rail_beside as B  # noqa: E402
from fresing_render.blender import rail_side as SB  # noqa: E402
from fresing_render.blender import rail_side_looks as SL  # noqa: E402
from fresing_render.blender import rails  # noqa: E402
from fresing_render.core import rail_side as SD  # noqa: E402
from fresing_render.core import rail_wire as W  # noqa: E402

PLATFORM = SD.Side(longs=(SD.Long("p1", "platform", "b", 200, 320, 1),))


def first(scene, kind):
    b = B.beside(scene)
    return next(i for i, q in enumerate(b.things) if q.kind == kind)


def co(ob):
    a = np.empty(3 * len(ob.data.vertices), np.float32)
    ob.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3) + np.array(ob.location)


def lamps(scene, frame, q) -> int:
    """How many lamps shine at a signal at a frame."""
    scene.frame_set(frame)
    n = 0
    for i in bpy.context.evaluated_depsgraph_get().object_instances:
        if i.is_instance and i.object.get(B.SHAPES) and Q.NAMES[int(i.object.name.split(".")[0].split()[-1])] == "lamp_disc":
            p = i.matrix_world.translation
            n += abs(p.x - q.at[0]) < 1.0 and abs(p.y - q.at[1]) < 1.0
    return n


def test_put_with_and_without_a_line(scene):  # noqa: F811
    rails.put(scene, Q.net(600.0))
    b = SB.put(scene, PLATFORM)
    assert B.overhead(scene) is None and {q.kind for q in b.things} >= {"signal", "km", "cabinet", "speed", "balise"}
    n = Q.shown(scene)
    assert n["head_rim"] == sum(q.kind == "signal" for q in b.things) and n["trough"] > 200 and "post_h" not in n
    assert "platform|p1" in Q.objects(scene) and n["shelter"] >= 1 and n["plat_lamp"] >= 4
    B.put(scene)
    n = Q.shown(scene)
    assert n["post_h"] > 10 and n["head_rim"] and json.loads(B.collection(scene)[B.CHOICES]).keys() == {"wire", "side"}
    s = B.beside(scene).strips[0]
    P = np.array([B.overhead(scene).post_at(f, j)[:2] for f in B.overhead(scene).frames for j in range(len(f.posts))])
    assert not s.covers(P[:, 0], P[:, 1], 0.1).any()
    SB.take_out(scene)
    n = Q.shown(scene)
    assert n["post_h"] > 10 and "head_rim" not in n and "platform|p1" not in Q.objects(scene)


def test_a_click_moves_adds_and_takes_away(scene):  # noqa: F811
    rails.put(scene, Q.net(600.0))
    b = SB.put(scene)
    i = first(scene, "signal")
    q = b.things[i]
    assert SB.thing_near(scene, q.at[0] + 0.3, q.at[1]) == i and SB.thing_near(scene, 0.0, 300.0) is None
    b = SB.move_thing(scene, i, q.m + 25.0)
    r = next(x for x in b.things if x.key == q.key)
    assert r.at[0] == pytest.approx(q.at[0] + 25.0, abs=0.01)
    b = SB.remove_thing(scene, SB.thing_near(scene, *r.at[:2]))
    assert q.key not in {x.key for x in b.things}
    n = len(b.things)
    b = SB.add_thing(scene, "cabinet", "a", 111.0, -1)
    assert len(b.things) == n + 1
    f = SB.add_along(scene, "fence_wood", "a", 100, 200, -1)
    w = SB.add_along(scene, "wall_glass", "a", 300, 400, -1, high=3.0)
    assert f != w and Q.shown(scene)["fence_wood"] == 40
    s = next(s for s in B.beside(scene).strips if s.long.id == f)
    p = s.at(np.array([150.0]), np.array([8.0]))[0][0]
    assert SB.along_near(scene, p[0], p[1]) == f
    SB.change_along(scene, f, kind="fence_rail", b=180)
    assert Q.shown(scene)["fence_rail"] == 40 and "fence_wood" not in Q.shown(scene)
    SB.remove_along(scene, f)
    assert "fence_rail" not in Q.shown(scene) and Q.shown(scene)["wall_glass"] == 25


def test_a_signal_changes_in_the_film_without_python(scene):  # noqa: F811
    rails.put(scene, Q.net(600.0))
    SB.put(scene, SD.Side(without=("boards", "cabinets", "trough", "beacons")))
    before = {n: list(getattr(bpy.app.handlers, n)) for n in ("frame_change_pre", "frame_change_post", "depsgraph_update_post")}
    i = first(scene, "signal")
    q = B.beside(scene).things[i]
    assert lamps(scene, 1, q) == 1 and not Q.objects(scene, "lamps")
    SB.set_signal(scene, i, ((1, "go"), (40, "stop"), (80, "off"), (120, "caution")))
    assert list(Q.objects(scene, "lamps"))
    ob = next(iter(Q.objects(scene, "lamps").values()))
    assert len(ob.data.vertices) == 3
    got = {f: lamps(scene, f, q) for f in (1, 39, 40, 79, 80, 119, 120, 300)}
    assert got == {1: 1, 39: 1, 40: 1, 79: 1, 80: 0, 119: 0, 120: 1, 300: 1}
    assert before == {n: list(getattr(bpy.app.handlers, n)) for n in before} and not ob.animation_data
    SB.set_signal(scene, i, ())
    assert not Q.objects(scene, "lamps")


def test_a_picture_shows_the_right_light(scene, tmp_path):  # noqa: F811
    rails.put(scene, Q.net(600.0))
    SB.put(scene, SD.Side(without=("boards", "cabinets", "trough", "beacons")))
    i = first(scene, "signal")
    SB.set_signal(scene, i, ((1, "go"), (40, "stop")))
    q = B.beside(scene).things[i]
    at, to = q.at - q.ahead * 4.0 + (0, 0, 4.3), q.at + (0, 0, 4.3)
    seen = []
    for f in (1, 50):
        scene.frame_set(f)
        p = Q.picture(scene, tmp_path, f"f{f}", at, to, 50.0)
        seen.append(((p[..., 0] > p[..., 1] + 0.3).sum(), (p[..., 1] > p[..., 0] + 0.3).sum()))
    assert seen[0][1] > 20 > seen[0][0] and seen[1][0] > 20 > seen[1][1]


def test_a_platform_lies_on_level_ground_in_a_terrain(scene):  # noqa: F811
    t = MT.make(scene, 700.0, 120.0, 1.0)
    x, y = np.array([-20.0]), np.array([14.0])
    t.dab("raise", -40.0, 16.0, 30.0, 3.0)
    MT.update(scene)
    rails.put(scene, Q.net(600.0))
    t = MT.current(scene)
    high = float(np.asarray(t.height(x, y))[0])
    SB.put(scene, PLATFORM)
    t = MT.current(scene)
    s = B.beside(scene).strips[0]
    assert t.stamp("rails").wide and t.stamp("rails").wide[0][0] == "b"
    m = np.linspace(s.m[0] + 1, s.m[-1] - 1, 40)
    for f in (0.1, 0.5, 0.95):
        P = s.at(m, np.interp(m, s.m, s.lo) * (1 - f) + np.interp(m, s.m, s.hi) * f)[0]
        g = np.asarray(t.height(P[:, 0], P[:, 1]))
        assert (g < P[:, 2] - 0.3).all() and (g > P[:, 2] - 1.2).all()                      # never through its floor
    keep = np.asarray(t.stamp("rails").keep(P[:, 0], P[:, 1]))
    assert (keep == 0.0).all()                             # and nothing grows there
    SB.take_out(scene)
    t = MT.current(scene)
    assert t.stamp("rails").wide == () and float(np.asarray(t.height(x, y))[0]) == pytest.approx(high, abs=1e-3)


def test_a_save_keeps_the_choices_alone(scene, tmp_path):  # noqa: F811
    rails.put(scene, Q.net(600.0))
    B.put(scene)
    SB.put(scene, PLATFORM)
    SB.set_signal(scene, first(scene, "signal"), ((1, "go"), (40, "stop")))
    before, v = Q.sizes(scene), SB.choices(scene)
    path = str(tmp_path / "t.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    assert os.path.getsize(path) < 1_800_000 and Q.sizes(scene) == before
    bpy.ops.wm.open_mainfile(filepath=path)
    sc = bpy.context.scene
    assert Q.sizes(sc) == before and SB.choices(sc) == v and Q.shown(sc)["shelter"] >= 1


def test_undo_brings_it_back(scene):  # noqa: F811
    rails.put(scene, Q.net(600.0))
    SB.put(scene, PLATFORM)
    c = B.collection(scene)
    old, had, objs = c[B.CHOICES], Q.sizes(scene), set(bpy.data.objects.keys())
    c[B.CHOICES] = json.dumps({"side": {"by_itself": False}})
    B.undo_post()
    assert set(bpy.data.objects.keys()) == objs            # nothing made or taken away in a handler
    for ob in Q.objects(scene).values():
        ob.data.clear_geometry()
    c[B.CHOICES] = old
    B.undo_post()
    assert Q.sizes(scene) == had


def test_a_damaged_text_does_no_harm(scene):  # noqa: F811
    rails.put(scene, Q.net(600.0))
    SB.put(scene)
    c = B.collection(scene)
    for text in ('{"side": 3}', '{"side": {"own": [["rocket", "a", 1]]}}', '{"side": {"longs": [{"kind": "platform"}]}}', '{"side": {"lit": [["x", [[1, "blue"]]]]}}',
                 '{"side": {"longs": [{"id": "p", "kind": "platform", "on": "gone", "a": 1, "b": 90}]}}'):
        c[B.CHOICES] = text
        B.load_post()
        B.update(scene)
    B.put(scene, W.Wire())
    assert "side" in json.loads(c[B.CHOICES])


def test_it_follows_the_tracks(scene):  # noqa: F811
    rails.put(scene, Q.net(300.0))
    SB.put(scene, PLATFORM)
    n = Q.shown(scene)["board_km"]
    rails.put(scene, Q.net(900.0))
    assert Q.shown(scene)["board_km"] > n
    rails.put(scene, None)
    assert not Q.objects(scene)


def test_every_material_is_complete(scene):  # noqa: F811
    for m in SL.slots():
        assert any(x.type == "OUTPUT_MATERIAL" and x.inputs[0].is_linked for x in m.node_tree.nodes)
        assert not [x for x in m.node_tree.nodes if x.type in ("TEX_IMAGE", "SCRIPT")]
