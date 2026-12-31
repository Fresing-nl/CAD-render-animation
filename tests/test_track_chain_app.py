"""Tracks that give with the ground, in Blender (task 0922a): the hidden table a Build gives a track, the nodes that read it, a
machine without pivots, tracks on the live ground. Blender as a module (no window). The rule: tests/test_track_chain.py."""

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "tools"))

bpy = pytest.importorskip("bpy")

from fresing_render.blender import (animation, build, chain_make, drive as DR, ops_soil, soil, track_chain as TC,  # noqa: E402
                                    track_ride as TR, track_soil, tracks)
from fresing_render.blender import ground_drag as GD  # noqa: E402
from fresing_render.core import track_sets as S  # noqa: E402
from tests.test_track_sets_app import addon, at, fresh, opened, saved, uid  # noqa: E402,F401  (its set-up)

SPLIT_FROM = "test_track_sets_app"
CHAINS = os.path.join(os.path.dirname(__file__), "data", "test_chains.step")


def box(x, y, z, sx, sy, sz, top=0.8):
    v = [(a * sx / 2 * (top if c else 1), b * sy / 2 * (top if c else 1), c * sz) for c in (0, 1)
         for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    f = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me = bpy.data.meshes.new("Stone")
    me.from_pydata(v, [], f)
    ob = bpy.data.objects.new("Stone", me)
    ob.location = (x, y, z)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def low(scene, items):
    """The lowest point of these tracks as they are drawn now."""
    return min(float(P[:, 2].min()) for P in points(scene, items).values())


def points(scene, items):
    """{track: (n, 3) world points as the nodes draw them}."""
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    out = {}
    for it in items:
        obs = [it.run] if chain_make.is_made(it) else tracks.parts_of(scene, it)
        P = []
        for o in obs:
            e = o.evaluated_get(dg)
            if chain_make.is_made(it):
                for q in dg.object_instances:
                    if q.is_instance and q.parent is not None and q.parent.original == o and q.object.type == "MESH":
                        c = np.empty(len(q.object.data.vertices) * 3, np.float32)
                        q.object.data.vertices.foreach_get("co", c)
                        M = np.array(q.matrix_world, float)
                        P.append(c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
                if P:
                    continue
            c = np.empty(len(e.data.vertices) * 3, np.float32)
            e.data.vertices.foreach_get("co", c)
            M = np.array(e.matrix_world, float)
            P.append(c.reshape(-1, 3) @ M[:3, :3].T + M[:3, 3])
        out[it.name] = np.concatenate(P)
    return out


def matrices(scene, item):
    """The matrix of every link as the nodes have it now."""
    run = item.run.evaluated_get(bpy.context.evaluated_depsgraph_get())
    a = np.empty(len(run.data.vertices) * 16, np.float32)
    run.data.attributes["fr_m"].data.foreach_get("value", a)
    return a.reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)


def hinges(scene, item):
    """(the most two links' pins stand apart, m): every link's far end against the next one's near end."""
    rows = tracks._rows_of_data(item)
    M = matrices(scene, item)
    F = {r["c0"]: M[i] @ np.linalg.inv(np.array(r["local"], float).reshape(4, 4)) for i, r in enumerate(rows)
         if r["kind"] == "link"}
    F = np.array([F[c] for c in sorted(F)])
    p = float(item.length) / int(item.links)
    return float(np.linalg.norm(F[:, :3, 3] + F[:, :3, 0] * p - np.roll(F[:, :3, 3], -1, 0), axis=1).max())


def drive(scene, top, way, speed=1.0):
    item = DR.add(scene, top, way)
    item.speed = speed
    a, _ = DR.add_step(scene, item)
    return a, item, animation.bake(scene, a)


def test_a_track_over_a_stone_and_a_plank(saved):  # noqa: F811
    scene, rig = opened(saved)
    items = list(tracks.items(scene))
    before = points(scene, items)
    level = low(scene, items)
    y = max(t["y"] for s in TR.spec(rig)["sets"] for t in s["tracks"])            # the outermost track, on the left
    mine = [TR.track_item(scene, t["key"]) for s in TR.spec(rig)["sets"] for t in s["tracks"] if t["y"] == y]
    assert len(mine) == 2                                                         # the front set's and the rear one's
    box(5.0, y, level, 0.35, 0.35, 0.10)
    box(6.5, y, level, 0.20, 1.2, 0.05, top=1.0)
    a, item, got = drive(scene, rig.top, [(0, 0), (4, 0)])
    assert not [w for w in got["warnings"] if "rack" in w and "end of its" not in w], got["warnings"]
    assert {it.name for it in items if TC.table(scene, it) is not None} >= {mine[0].name}
    even = [it for it in items if TC.table(scene, it) is None]
    assert even and all(not TC.on_ground(it) for it in even)                      # a track on even ground stores nothing
    ground = GD.Ground(scene, DR.moving(scene) | set(GD.members(scene, [rig.top])))
    gave = 0.0
    for f in range(2, scene.frame_end, 9):
        scene.frame_set(f)
        for it in mine:
            if TC.table(scene, it) is None:
                continue
            assert hinges(scene, it) < 1e-3                                       # pins together within 1 mm
            gave = max(gave, float(np.abs(TC.offsets_now(scene, it)).max()))
            ob = tracks.parts_of(scene, it)[3]
            k = [r["name"] for r in tracks._rows_of_data(it)].index(ob.name)
            assert np.abs(tracks.matrix_now(scene, it, ob) - matrices(scene, it)[k]).max() < 1e-4        # Python says the same
            P = points(scene, [it])[it.name]
            P = P[P[:, 2] < level + 0.25]
            h = np.max([ground.under(P[:, :2] + [i, j], P[:, 2] + 0.5)[0] for i in (0.0,) for j in (0.0,)], 0)
            assert np.percentile(P[:, 2] - h, 1) > -0.03 and (P[:, 2] - h).min() > -0.06, f
    assert gave > 0.01
    animation.clear_keys(scene)                                                   # Stop
    after = points(scene, items)
    assert max(float(np.abs(after[n] - before[n]).max()) for n in before) < 1e-5
    assert not [o for o in bpy.data.objects if TC.GIVES in o] and not any(TC.on_ground(it) for it in items)
    assert not [g for g in bpy.data.node_groups if "on ground" in g.name]


def test_built_saved_and_opened_it_is_the_same(saved, tmp_path):  # noqa: F811
    scene, rig = opened(saved)
    items = list(tracks.items(scene))
    level = low(scene, items)
    y = max(t["y"] for s in TR.spec(rig)["sets"] for t in s["tracks"])
    box(5.0, y, level, 0.35, 0.35, 0.10)
    drive(scene, rig.top, [(0, 0), (2, 0)])
    names = [it.name for it in items if TC.table(scene, it) is not None]
    f = scene.frame_end - 10
    scene.frame_set(f)
    was = points(scene, [it for it in items if it.name in names])
    assert was
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "built.blend"))
    scene, rig = opened(str(tmp_path / "built.blend"))
    scene.frame_set(f)
    now = points(scene, [it for it in tracks.items(scene) if it.name in names])
    assert max(float(np.abs(now[n] - was[n]).max()) for n in was) < 1e-5
    # its name changed, then built again: one table, not two
    it = next(it for it in tracks.items(scene) if it.name in names)
    it.name = "Another name"
    animation.bake(scene, scene.fresing.animations[scene.fresing.animations_index])
    assert len([o for o in bpy.data.objects if TC.GIVES in o]) == len(names)
    # taken off while built: its table goes with it
    it = next(it for it in tracks.items(scene) if it.name == "Another name")
    key = tracks.key_of(it)
    tracks.remove(scene, [t.name for t in tracks.items(scene)].index(it.name))
    assert not [o for o in bpy.data.objects if o.get(TC.GIVES) == key]


# ------------------------------------------------------------------------------------------------- without pivots

@pytest.fixture(scope="module")
def two(tmp_path_factory):
    """The invented machine whose two tracks stand fast on its frame, with tracks the app made; saved once."""
    fresh()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=CHAINS, quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    chain_make.set_up_test_model(scene)
    deck = next(o for o in scene.objects if o.get(build.PROP_NAME) == "DECK")
    rig = TR.pick_frame(scene, [deck])
    path = str(tmp_path_factory.mktemp("two") / "two.blend")
    assert TR.draft(rig)["mode"] == S.FIXED, TR.draft(rig)
    TR.set_up(scene, rig)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


def test_two_tracks_fast_on_a_frame_need_no_pivots(two):
    scene, rig = opened(two)
    assert TR.why_not(scene, rig) == "" and not [n for n in TR.notes(scene, rig)]
    assert sorted(TR.joints_of(scene, rig)) == ["s0.t0.run", "s1.t0.run"]         # nothing that lifts, tilts or leans


def test_it_climbs_a_stone_and_comes_down_again(two):
    scene, rig = opened(two)
    sp = TR.spec(rig)
    items = [TR.track_item(scene, t["key"]) for s in sp["sets"] for t in s["tracks"]]
    level = low(scene, items)
    y = sp["sets"][0]["tracks"][0]["y"]
    x0 = float(at(rig.top)[0, 3])
    box(x0 + 3.5, y, level, 0.4, 0.4, 0.3)
    top = rig.top.parent if rig.top.parent is not None else rig.top
    a, item, got = drive(scene, top, [(0, 0), (8, 0)], 0.8)
    assert not got["warnings"], got["warnings"]                                  # that a track hangs is what such a machine does
    Z = TR.RIDES[item.name][1].place
    roll, pitch = np.degrees(np.arcsin(Z[:, 2, 1])), np.degrees(np.arcsin(-Z[:, 2, 0]))
    assert 4.0 < np.abs(roll).max() < 12.0 and max(np.abs(np.diff(roll)).max(), np.abs(np.diff(pitch)).max()) < 0.5
    assert abs(roll[-1]) < 0.05 and abs(Z[-1, 2, 3]) < 0.005
    assert all(TC.table(scene, it) is not None for it in items)
    for f in range(2, scene.frame_end, 25):
        scene.frame_set(f)
        assert low(scene, items) > level - 0.04, f
    items[0].make.width = items[0].make.width * 1.1                              # drawn anew: what Build worked out for it goes
    assert TC.table(scene, items[0]) is None and TC.table(scene, items[1]) is not None
    animation.bake(scene, a)
    assert TC.table(scene, items[0]) is not None and TC.on_ground(items[0])


def test_a_scaled_machine_drives_over_a_stone_too(two, saved):  # noqa: F811
    """Made larger or smaller and set up again: the links stay together (this Build stopped with an error)."""
    from mathutils import Matrix
    for path, k in ((two, 0.5), (saved, 2.0)):
        scene, rig = opened(path)
        top = rig.top.parent if rig.top.parent is not None else rig.top
        top.matrix_world = Matrix.Scale(k, 4) @ top.matrix_world
        bpy.context.view_layer.update()
        TR.set_up(scene, rig)
        assert TR.why_not(scene, rig) == ""
        items = [TR.track_item(scene, t["key"]) for s in TR.spec(rig)["sets"] for t in s["tracks"]]
        level, P = low(scene, items), points(scene, items)
        one = max(P.values(), key=lambda q: q[:, 0].max())                       # a stone before the foremost track
        box(one[:, 0].max() + 0.5 * k, 0.5 * (one[:, 1].min() + one[:, 1].max()), level, 0.35 * k, 0.35 * k, 0.15 * k)
        drive(scene, top, [(0, 0), (3 * k, 0)], k)
        assert any(TC.table(scene, it) is not None for it in items)
        for f in (scene.frame_end // 3, scene.frame_end // 2):
            scene.frame_set(f)
            assert low(scene, items) > level - 0.04 * k
            for it in items:
                if not chain_make.is_made(it):
                    assert hinges(scene, it) < 1e-3 * k


# ------------------------------------------------------------------------------------------------- the live ground

def live(saved, kind, press=True):  # noqa: F811
    scene, rig = opened(saved)
    items = list(tracks.items(scene))
    ops_soil.tick(scene, [tracks.parts_of(scene, it)[0] for it in items], press=press)
    scene.fresing.soil.kind = kind
    a, item, got = drive(scene, rig.top, [(0, 0), (1.5, 0)], 1.5)
    return scene, rig, items, item


@pytest.mark.parametrize("kind", ["DRY", "GRAVEL"])
def test_tracks_press_into_the_live_ground_and_leave_their_print(saved, kind):  # noqa: F811
    scene, rig, items, item = live(saved, kind)
    deep = track_soil.PRESSES[kind]
    scene.frame_set(scene.frame_end)
    assert low(scene, items) == pytest.approx(scene.fresing.soil.level - deep, abs=0.006)
    soil.prepare(scene)
    scene.frame_set(scene.frame_end)
    y = TR.spec(rig)["sets"][0]["tracks"][0]["y"]
    h = soil.height_at(scene, np.linspace(-4.0, 5.0, 60), np.full(60, y)) - scene.fresing.soil.level
    assert h.min() < -0.6 * deep and h.min() > -deep - 0.02


def test_what_digs_does_not_lift_its_own_machine(saved):  # noqa: F811
    """The ride reads the ground nobody has dug yet: worked out twice, with the ground dug in between, it is the same."""
    scene, rig, items, item = live(saved, "WET")
    first = TR.RIDES[item.name][1].place.copy()
    soil.prepare(scene)
    animation.bake(scene, scene.fresing.animations[scene.fresing.animations_index])
    assert np.abs(TR.RIDES[item.name][1].place - first).max() < 1e-9


def test_tracks_that_are_not_ticked_stand_on_the_soil(saved):  # noqa: F811
    scene, rig = opened(saved)
    assert track_soil.sinks(scene, rig, TR.spec(rig)) is None                    # no live ground
    ops_soil.tick(scene, [uid(scene, "TEST.TRACKSETS#1/TRACK SET.ASM#1/SET BEAM#1")], press=False)
    assert track_soil.sinks(scene, rig, TR.spec(rig)) == 0.0


def test_only_the_tracks_that_press_go_in(saved):  # noqa: F811
    """0933a's review: one set of the machine ticked as pressing sank all eight tracks, six of them 60 mm without a print."""
    scene, rig = opened(saved)
    ops_soil.tick(scene, [uid(scene, "TEST.TRACKSETS#1/TRACK SET.ASM#1")], press=True)
    scene.fresing.soil.kind = "MUD"
    drive(scene, rig.top, [(0, 0), (1.5, 0)], 1.5)
    deep, level = track_soil.PRESSES["MUD"], scene.fresing.soil.level
    press = track_soil.presses(scene, TR.spec(rig))
    assert sum(map(sum, press)) == 2 and sum(map(len, press)) == 8
    scene.frame_set(scene.frame_end)
    got = {}
    for s, on in zip(TR.spec(rig)["sets"], press):
        for t, p in zip(s["tracks"], on):
            got.setdefault(p, []).append(low(scene, [TR.track_item(scene, t["key"])]) - level)
    assert np.abs(np.array(got[True]) + deep).max() < 0.006, got
    assert np.abs(np.array(got[False])).max() < 0.006, got
