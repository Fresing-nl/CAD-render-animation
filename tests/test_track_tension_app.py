"""A hydraulic track tensioner in Blender (task 0922c): the example machine whose idler, fork and rod are parts of the CAD
model, a track the app made with a cylinder it draws, and what must not change with the tick off."""

SECS = 136      # until a run has recorded it (task 1022)
import json
import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
from mathutils import Matrix  # noqa: E402

from fresing_render.blender import (animation, build, chain_make, copy, reimport, track_chain as TC, track_ride as TR,  # noqa: E402
                                    track_tension as X, tracks)
from fresing_render.core import track_sets as S  # noqa: E402
from tests.test_track_chain_app import addon, box, drive, hinges, low, opened, points, saved, two  # noqa: E402,F401

SPLIT_FROM = "test_track_chain_app"


@pytest.fixture(scope="module")
def built(addon, tmp_path_factory):  # noqa: F811
    """The example set up and built, kept as a file."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    assert bpy.ops.fresing.import_step(filepath=os.path.join(os.path.dirname(__file__), "data", X.MODEL), quality="draft") == {"FINISHED"}
    scene = bpy.context.scene
    _rig, _item, an, _step = X.set_up(scene)
    info = animation.bake(scene, an)
    assert not info["warnings"], info["warnings"]
    path = str(tmp_path_factory.mktemp("tens") / "built.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return path


@pytest.fixture
def scene(built):
    bpy.ops.wm.open_mainfile(filepath=built)
    return bpy.context.scene


def texts(scene, rig):
    return [n.text for n in TR.notes(scene, rig)]


def test_wheel_fork_and_rod_go_in_together_and_come_back(scene):
    rig = TR.active(scene)
    got = X.check(scene, rig)
    assert 0.015 < got["in"] <= X.STROKE and got["end"] < 1e-4
    assert got["apart"] < 1e-5 and got["barrel"] < 1e-5                  # the rod with the fork and wheel, the barrel fast
    assert got["jump"] < 0.004
    for f in range(100, 330, 40):
        scene.frame_set(f)
        assert max(hinges(scene, it) for it in tracks.items(scene)) < 1e-3
    assert sum("slides in up to 150 mm" in t for t in texts(scene, rig)) == 2


def test_nothing_runs_while_playing_and_stop_leaves_nothing(scene):
    obs = [o for o in scene.objects if o.get(build.PROP_NAME) in ("IDLER", *X.SLIDES)]
    assert len(obs) == 6 and all(o.animation_data and o.animation_data.action for o in obs if o.get(build.PROP_NAME) != "IDLER")
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    assert not [o.name for o in scene.objects if o.delta_location.length > 0.0]
    assert not [o.name for o in bpy.data.objects if TC.SLID in o or TC.GIVES in o]


def test_the_tick_off_is_as_if_there_was_no_tensioner(scene):
    """Off, on with no stroke, and a machine that never had one (0922a's projects: no "tens" in the text) play alike."""
    rig, an = TR.active(scene), scene.fresing.animations[0]

    def play():
        assert not animation.bake(scene, an)["warnings"]
        out = []
        for f in range(110, 300, 38):
            scene.frame_set(f)
            P = points(scene, tracks.items(scene))
            out.append(np.concatenate([P[n] for n in sorted(P)] + [np.array(o.matrix_world)[:3, 3:].T for o in scene.objects
                                                                   if o.get(build.PROP_NAME) in ("BODY", "IDLER", *X.SLIDES)]))
        return np.array(out)
    slid = play()
    for row in rig.sets:
        row.tens = False
    assert TR.is_stale(rig)                                              # changed in the window: Set it up again
    TR.set_up(scene, rig)
    off = play()
    assert np.abs(slid - off).max() > 0.02
    sp = TR.spec(rig)
    for one in sp["sets"]:
        one.pop("tens")
    rig.made = rig.data = json.dumps(sp)
    assert np.abs(play() - off).max() < 1e-6
    for row in rig.sets:
        row.tens, row.tens_stroke = True, 0.0
    TR.set_up(scene, rig)
    assert np.abs(play() - off).max() < 1e-6


def test_saved_and_opened_it_plays_the_same(scene, tmp_path):
    f = 157
    scene.frame_set(f)
    was = {o.name: np.array(o.matrix_world) for o in scene.objects if o.get(build.PROP_NAME) in ("IDLER", *X.SLIDES)}
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "again.blend"))
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "again.blend"))
    scene = bpy.context.scene
    scene.frame_set(1)
    scene.frame_set(f)
    assert all(np.abs(np.array(scene.objects[n].matrix_world) - M).max() < 1e-5 for n, M in was.items())
    assert TR.active(scene).sets[0].tens and TR.active(scene).sets[0].tens_stroke == pytest.approx(X.STROKE)


def test_a_track_over_a_pit_holds_together(two):  # noqa: F811
    """A hole of a metre under one track the app made: its chain hangs, it does not tear."""
    scene, rig = opened(two)
    for row in rig.sets:
        row.tens, row.tens_stroke, row.tens_push = True, 0.1, 0.5
    rig = TR.set_up(scene, rig)
    ts = [t for s in TR.spec(rig)["sets"] for t in s["tracks"]]
    made = [TR.track_item(scene, t["key"]) for t in ts]
    level, y = low(scene, made), max(t["y"] for t in ts)
    M = TR.place_now(scene, rig)
    corners = lambda x0, x1, y0, y1, z: [tuple((M @ [x, v, 0.0, 1.0])[:2]) + (level + z,) for x, v in    # noqa: E731
                                         ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    V, F = [], []
    for q in ((-6, 14, -6, y - 0.6, 0.0), (-6, 2.5, y - 0.6, 6, 0.0), (6.5, 14, y - 0.6, 6, 0.0), (2.5, 6.5, y - 0.6, 6, -1.0)):
        F.append(tuple(range(len(V), len(V) + 4)))
        V += corners(*q)
    me = bpy.data.meshes.new("Ground")
    me.from_pydata(V, [], F)
    scene.collection.objects.link(bpy.data.objects.new("Ground", me))
    gaps, put = [], TC._put

    def look(scene, d, off, rows, *a):
        rows = np.asarray(rows)
        P = d.chain.drawn(RUN[d.item.name] * d.size + d.start) + np.concatenate([0.0 * off[:1], off])[rows] @ np.linalg.pinv(d.back).T
        gaps.append(float(np.abs(np.linalg.norm(np.roll(P, -1, 1) - P, axis=2) - d.chain.pitch).max()))
        return put(scene, d, off, rows, *a)
    RUN, one = {}, TC._bake_one

    def first(scene, d, run, *a):
        RUN[d.item.name] = np.array(run)
        return one(scene, d, run, *a)
    TC._put, TC._bake_one = look, first
    try:
        drive(scene, build.model_root_of(rig.top) or rig.top, [(0, 0), (7, 0)], 1.0)
    finally:
        TC._put, TC._bake_one = put, one
    assert gaps and max(gaps) < 1e-3, gaps


def test_stop_gives_a_rod_its_own_place_back(scene):
    animation.clear_keys(scene)
    rod = X.assemblies(scene)[0]["TENSIONER ROD"][0]
    rod.delta_location.z = 0.02
    bpy.context.view_layer.update()
    was = np.array(rod.matrix_world)
    animation.bake(scene, scene.fresing.animations[0])
    scene.frame_set(150)
    animation.clear_keys(scene)
    bpy.context.view_layer.update()
    assert rod.delta_location.z == pytest.approx(0.02) and np.abs(np.array(rod.matrix_world) - was).max() < 1e-6


def use(what, *obs):
    return bpy.ops.fresing.trackset_tens_parts(what=what, names=";".join(o.name for o in obs))


def test_the_buttons_and_what_is_refused(scene):
    animation.clear_keys(scene)
    rig = TR.active(scene)
    p = X.assemblies(scene)
    with pytest.raises(RuntimeError, match="Both ends of 'Track left' are clicked: click only the wheel that slides"):
        use("wheels", p[0]["IDLER"][0], p[0]["SPROCKET"][0])
    with pytest.raises(RuntimeError, match="is a roller"):
        use("wheels", p[1]["TRACK ROLLER"][0])
    with pytest.raises(RuntimeError, match="no wheel of a track"):
        use("wheels", p[1]["SIDE FRAME"][0])
    with pytest.raises(RuntimeError, match="'SIDE FRAME' is longer than half the track"):
        use("rods", p[0]["SIDE FRAME"][0])
    with pytest.raises(RuntimeError, match="'TRACK ROLLER' is a wheel of a track: click the fork"):
        use("rods", p[0]["TRACK ROLLER"][0])
    with pytest.raises(RuntimeError, match="'TRACK LINK' is a link of a track: click the barrel"):
        use("barrels", p[0]["TRACK LINK"][0])
    assert use("wheels", p[1]["IDLER"][0]) == {"FINISHED"}
    sp = TR.draft(rig)
    assert [len(S.tens_of(s)["wheels"]) for s in sp["sets"]] == [1, 1]
    assert [len(S.tens_of(s)["rods"]) for s in sp["sets"]] == [2, 2]
    assert bpy.ops.fresing.trackset_tens_parts(what="rods", clear=True) == {"FINISHED"}
    assert [len(S.tens_of(s)["rods"]) for s in TR.draft(rig)["sets"]] == [0, 0]
    rig.sets[0].tens_stroke = 0.05
    assert bpy.ops.fresing.trackset_tens_same() == {"FINISHED"}
    assert rig.sets[1].tens_stroke == pytest.approx(0.05)
    TR.set_up(scene, rig)
    assert sum("Click its fork and rod in step 5" in t for t in texts(scene, rig)) == 2
    for row in rig.sets:
        row.tens_stroke = 0.9
    TR.set_up(scene, rig)
    assert sum("more is too far for a wheel of this size" in t for t in texts(scene, rig)) == 2


def test_which_end_drives_is_read_and_never_guessed(scene):
    animation.clear_keys(scene)
    rig = TR.active(scene)
    p = X.assemblies(scene)
    TR.clear_tension_parts(rig, "wheels")                                # a track on a joint of its own: nothing says which one drives
    notes = [n for n in TR.notes(scene, rig) if "nothing says which of its wheels drives" in n.text]
    assert len(notes) == 2 and all(n.bad for n in notes)
    with pytest.raises(RuntimeError, match="nothing says which of its wheels drives: click the end wheel that slides"):
        TR.set_up(scene, rig)
    TR.take_off(scene, rig)
    for it, one in zip(tracks.items(scene), p):                          # the front wheel's joint drives the track: the rear one slides
        it.drive = next(w.joint for w in it.wheels if w.part == one["IDLER"][0])
    rig = TR.pick_frame(scene, [next(o for o in scene.objects if o.get(build.PROP_NAME) == "BODY")])
    for row in rig.sets:
        row.tens = True
    TR.set_up(scene, rig)
    assert sum("'SPROCKET' slides in" in t for t in texts(scene, rig)) == 2
    with pytest.raises(RuntimeError, match="'IDLER' drives 'Track left': the wheel at the other end is the one that slides"):
        use("wheels", p[0]["IDLER"][0])


def test_a_model_update_a_copy_and_a_larger_machine(scene):
    animation.clear_keys(scene)
    rig = TR.active(scene)
    root = build.model_root_of(rig.top) or rig.top
    got = reimport.update_model(bpy.context, root, root["fr_cache"])
    rig = TR.active(scene)
    assert not got["notes"] and not TR.is_stale(rig) and [len(S.tens_of(s)["rods"]) for s in TR.spec(rig)["sets"]] == [2, 2]
    an = scene.fresing.animations[0]
    assert not animation.bake(scene, an)["warnings"]
    first = X.check(scene, rig)
    assert first["in"] > 0.015 and first["apart"] < 1e-5
    animation.clear_keys(scene)
    copy.paste(scene, [rig.top])
    two = TR.rigs(scene)[1]
    mine = {k for s in TR.spec(TR.rigs(scene)[0])["sets"] for k in S.tens_of(s)["rods"]}
    its = {k for s in TR.spec(two)["sets"] for k in S.tens_of(s)["rods"]}
    assert len(its) == 4 and not its & mine                              # the copy slides its own fork and rod


def test_a_machine_made_larger(scene):
    animation.clear_keys(scene)
    scene.fresing.animations.clear()
    scene.fresing.drives.clear()
    rig = TR.active(scene)
    top = build.model_root_of(rig.top) or rig.top
    TR.take_off(scene, rig)
    top.matrix_world = Matrix.Scale(2.0, 4) @ top.matrix_world
    bpy.context.view_layer.update()
    for o in [o for o in scene.objects if o.name.startswith("Stone")]:
        o.matrix_world = Matrix.Scale(2.0, 4) @ o.matrix_world
    p = X.assemblies(scene)
    rig = TR.pick_frame(scene, [next(o for o in scene.objects if o.get(build.PROP_NAME) == "BODY")])
    for what, names in (("wheels", ("IDLER",)), ("rods", X.SLIDES)):
        TR.tension_parts(scene, rig, what, [o for q in p for n in names for o in q[n]])
    for row in rig.sets:
        row.tens_stroke, row.tens_push = 0.3, 0.2
    rig = TR.set_up(scene, rig)
    _a, _item, got = drive(scene, rig.top, [(0, 0), (12, 0)], 1.0)
    assert not got["warnings"], got["warnings"]
    row = []
    idler, fork, side = (p[0][n][0] for n in ("IDLER", "IDLER FORK", "SIDE FRAME"))
    for f in range(1, scene.frame_end, 4):
        scene.frame_set(f)
        base = side.matrix_world.inverted()
        row.append([np.array(base @ o.matrix_world.translation) * 2.0 for o in (idler, fork)])
    D = np.linalg.norm(np.array(row) - np.array(row[0]), axis=2)
    assert 0.03 < D[:, 0].max() <= 0.3 and np.abs(D[:, 0] - D[:, 1]).max() < 1e-4 and D[-1].max() < 0.02


def test_a_track_the_app_made_draws_its_cylinder(two):  # noqa: F811
    scene, rig = opened(two)
    made = [TR.track_item(scene, t["key"]) for s in TR.spec(rig)["sets"] for t in s["tracks"]]
    assert len(made) == 2 and all(chain_make.is_made(t) for t in made)
    rig = TR.active(scene)
    rest = points(scene, made)
    for row in rig.sets:
        row.tens, row.tens_stroke, row.tens_push = True, 0.12, 0.0
    rig = TR.set_up(scene, rig)
    assert [chain_make.solved(t)[0].tens for t in made] == pytest.approx([0.12] * len(made), abs=1e-6), [t.name for t in made]
    assert sum("slides in up to" in t for t in texts(scene, rig)) == len(made)
    shown = points(scene, made)
    y = max(t["y"] for s in TR.spec(rig)["sets"] for t in s["tracks"])
    level = low(scene, made)
    box(3.4, y, level, 0.15, 0.4, 0.14)
    a, _item, got = drive(scene, build.model_root_of(rig.top) or rig.top, [(0, 0), (4, 0)], 0.6)
    assert not got["warnings"], got["warnings"]
    most = max(v.get("slide", 0.0) for v in TC.STATS.values())
    assert most > 0.004
    for f in range(20, scene.frame_end, 60):
        scene.frame_set(f)
        assert low(scene, made) > level - 0.04, f
    animation.clear_keys(scene)
    back = points(scene, made)
    assert max(float(np.abs(back[n] - shown[n]).max()) for n in back) < 1e-5
    for row in rig.sets:
        row.tens = False
    TR.set_up(scene, rig)
    off = points(scene, made)
    assert all(off[n].shape == rest[n].shape and np.abs(off[n] - rest[n]).max() < 1e-5 for n in off)


def test_tension_is_only_solved_when_ground_changes(monkeypatch):
    """1036c: a rolling chain still needs new pin positions on an unchanged stretch, but no new wheel calculation."""
    from types import SimpleNamespace
    from tests.test_track_tension import tense
    ch = tense()
    d = SimpleNamespace(chain=ch, size=1.0, start=0.0, back=np.eye(3, 2), item=None)
    keys = np.array([0, 0, 1, 2, 3, 4, 0, 0])
    run = np.arange(len(keys)) * 0.1
    ground = np.zeros((len(keys), 4))
    ground[2:6, 1] = [0.1, 0.1, 0.1, 0.2]
    first = np.zeros(len(keys))
    first[4:6] = 0.01
    asked, pins, slides = [], [], []

    def tension(chain, travel, x0, step, g):
        asked.extend(zip(x0, g[:, 1]))
        return g[:, 1] * 0.1

    def solve(chain, travel, *args, slide):
        pins.extend(travel)
        return chain.drawn(travel)

    monkeypatch.setattr(TC.K, "tension", tension)
    monkeypatch.setattr(TC.K, "solve", solve)
    monkeypatch.setattr(TC, "_put", lambda *args: None)
    monkeypatch.setattr(TC, "build_key", lambda item: "example")
    monkeypatch.setattr(TC, "STATS", {})
    monkeypatch.setattr(TC, "_slide", lambda scene, drawn, u: slides.extend(u))
    TC._bake_one(None, d, run, keys, ground, first, 0.01)
    assert asked == [(0.0, 0.1), (0.01, 0.1), (0.01, 0.2)]
    assert np.allclose(pins, run)
    assert np.allclose(slides, TC.K.eased(run, ground[:, 1] * 0.1, ch.stroke))


def test_tensioner_only_keys_axes_that_move(scene):
    """The example slides along one local axis. No constant curves on the other two (1036c)."""
    sliding = [ob for ob in scene.objects if TC.SLID in ob]
    assert len(sliding) == 6
    for ob in sliding:
        curves = [fc for fc in animation._bag(ob).fcurves if fc.data_path == "delta_location"]
        assert len(curves) == 1, (ob.name, [(fc.array_index, len(fc.keyframe_points)) for fc in curves])
        assert len({key.co[1] for key in curves[0].keyframe_points}) > 1
