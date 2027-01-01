"""Sprays water (task 0898c), tests by an agent that did not write it: made from the brief, each tries to break one promise –
the same film whichever way it is read (jumps, a saved project opened by another program, Build again, one more nozzle),
water stays in the world while the truck drives and turns, parts stop it, the steps, odd values, the marks of
tasks/0898/JET-API.md, and that the numbers can be true at all. Blender as a module.

    ~/venv/bin/python -m pytest -q tests/test_jets_independent.py
"""

SECS = 169      # until a run has recorded it (task 1022)

import hashlib
import json
import math
import os
import subprocess
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, jets as F, jets_example as X, joints, workspaces  # noqa: E402
from fresing_render.core import jets as J  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STEP = os.path.join(ROOT, "tests", "data", "test_jets.step")


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


# ---- reading what is drawn ----------------------------------------------------------------------------------------

def _new():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    scene = bpy.context.scene
    workspaces.switch(scene, "All functions")
    return scene


def _model():
    scene = _new()
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    workspaces.switch(scene, "All functions")
    return scene


def _box(name, lo, hi, parent=None):
    """A plain box of its own (a prop); with a parent the corners are in the parent's coordinates."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    half = (hi - lo) / 2
    corners = [tuple(half * np.array(s)) for s in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1),
                                                   (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))]
    me = bpy.data.meshes.new(name)
    me.from_pydata(corners, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
    ob = bpy.data.objects.new(name, me)
    ob.location, ob.parent = (lo + hi) / 2, parent
    ob["fr_prop"] = True
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    return ob


def _data(ob):
    out = {}
    for a in ob.data.attributes:
        if a.domain == "POINT" and a.data_type in ("FLOAT_VECTOR", "FLOAT", "INT") and not a.name.startswith("."):
            wide = 3 if a.data_type == "FLOAT_VECTOR" else 1
            v = np.zeros(wide * len(ob.data.vertices), np.int32 if a.data_type == "INT" else np.float32)
            a.data.foreach_get("vector" if wide == 3 else "value", v)
            out[a.name] = v.reshape(-1, 3) if wide == 3 else v
    return out


def _seen(ob, d):
    """The points that show (what is switched off keeps a place in the list)."""
    for name in ("fr_tone", "fr_puff"):
        if name in d:
            return d[name][:, 1] > 0
    return np.ones(len(ob.data.vertices), bool)


def _picture(scene):
    """Everything drawn now -> {object: a fingerprint of its numbers, bit for bit}; what shows nothing is left out."""
    out = {}
    for ob in F._drawn(scene):
        if not len(ob.data.vertices):
            continue
        d = _data(ob)
        ok = _seen(ob, d)
        if ok.any():
            h = hashlib.md5(np.round(np.array(ob.matrix_world), 4).tobytes())
            for name in sorted(d):
                h.update(name.encode() + d[name][ok].tobytes())
            out[ob.name] = h.hexdigest()
    return out


def _water(scene, key, tone=None):
    """Places of the drops of a nozzle: tone 0 = the jet, 1 = the fine veil, 2 = splashes, None = all."""
    ob = bpy.data.objects.get(f"FR jet drops {key}")
    if ob is None or not len(ob.data.vertices):
        return np.zeros((0, 3))
    d = _data(ob)
    ok = _seen(ob, d)
    if tone is not None:
        ok &= np.abs(d["fr_tone"][:, 0] - tone) < 0.5
    return d["position"][ok].astype(float)


def _wet(scene, key):
    """Wet ground that lies still in the world -> (places, how wet)."""
    P, w = [np.zeros((0, 3))], [np.zeros(0)]
    for ob in F._drawn(scene):
        if ob[F.OF] == key and "wet" in ob[F.DRAW] and ob.parent is None and len(ob.data.vertices):
            d = _data(ob)
            M = np.array(ob.matrix_world)
            P.append(d["position"] @ M[:3, :3].T + M[:3, 3])
            w.append(d["fr_wet"].reshape(len(P[-1]), -1)[:, 0])
    return np.concatenate(P), np.concatenate(w)


def _film(scene, seconds, *steps, fps="25"):
    a = scene.fresing.animations.add()
    a.name, a.tail, a.fps = "Film", seconds, fps
    scene.fresing.animations_index = len(scene.fresing.animations) - 1
    for kind, start, dur, values in steps:
        X._block(a, kind, start, dur, **values)
    return a


def _yard(kind="HOSE", way=(1.0, 0.0, 0.4), at=(0.0, 0.0, 2.0), floor=True, on=True, **box):
    """A nozzle 2 m over a floor, nothing else."""
    scene = _new()
    if floor:
        _box("FLOOR", (-90, -90, -0.2), (90, 90, 0))
    x, y, z = at
    noz = _box("NOZ", (x - 0.3, y - 0.05, z - 0.05), (x - 0.01, y + 0.05, z + 0.05))
    return scene, F.add(scene, noz, kind, at=at, way=way, on=on), noz


def _again(scene, it):
    F._RUN.clear()
    F.refresh(scene)
    return _water(scene, it.key, 0)


# ---- 1. the same film, whichever way it is read --------------------------------------------------------------------

FRAMES = (300, 31, 180, 90, 181, 30, 240, 120, 1, 299)


@pytest.fixture(scope="module")
def played(tmp_path_factory):
    """The example's film, each picture kept as it was when played from the start; saved to be opened elsewhere."""
    scene = _model()
    r = X.set_up(scene)
    info = animation.bake(scene, r["animation"])
    assert not info["warnings"], info["warnings"]
    film = {}
    for f in range(1, max(FRAMES) + 1):
        scene.frame_set(f)
        if f in FRAMES:
            film[f] = _picture(scene)
    path = str(tmp_path_factory.mktemp("jets") / "film.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    return film, path


def test_a_jump_is_what_playing_gives(played):
    film, path = played
    scene = bpy.context.scene
    assert len(film[180]) >= 4 and film[180] != film[181]
    for f in FRAMES:                                   # in no order
        scene.frame_set(f)
        assert _picture(scene) == film[f], f
    F._RUN.clear()                                     # the tables read again from the project
    scene.frame_set(240)
    assert _picture(scene) == film[240]


def test_another_program_opens_the_same_film(played):
    film, path = played
    code = ("import sys, json; sys.path[:0] = [%r, %r]\n"
            "import bpy, addon_utils, fresing_render, test_jets_independent as T\n"
            "bpy.ops.wm.read_factory_settings(use_empty=True); addon_utils.enable('cycles', default_set=True)\n"
            "fresing_render.register(); bpy.ops.wm.open_mainfile(filepath=%r)\n"
            "s, out = bpy.context.scene, {}\n"
            "for f in (240, 90, 181):\n    s.frame_set(f); out[f] = T._picture(s)\n"
            "print('FILM ' + json.dumps(out))\n" % (ROOT, os.path.join(ROOT, "tests"), path))
    run = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=120)
    line = [x for x in run.stdout.splitlines() if x.startswith("FILM ")]
    assert line, run.stderr[-2000:]
    for f, there in json.loads(line[0][5:]).items():
        assert there == film[int(f)], f


def test_build_again_and_one_more_nozzle_change_nothing(played):
    film, path = played
    scene = bpy.context.scene
    a = scene.fresing.animations[0]
    old = {it.key for it in F.items(scene)}
    animation.bake(scene, a)
    scene.frame_set(181)
    assert _picture(scene) == film[181]
    more = F.add(scene, X.named(scene, "CONTAINER"), "CURTAIN", at=(44, 0, 3), way=(0, 0, 1), on=True)
    key = more.key
    assert key not in old
    animation.bake(scene, a)
    for f in (240, 90):
        scene.frame_set(f)
        now = _picture(scene)
        mine = {o.name for o in F._drawn(scene) if o[F.OF] == key}
        assert mine & set(now) and {n: v for n, v in now.items() if n not in mine} == film[f], f
    F.remove(scene, [F.get(scene, key)])
    animation.bake(scene, a)
    scene.frame_set(240)
    assert _picture(scene) == film[240]


# ---- 2. a truck that drives, turns and backs up --------------------------------------------------------------------

def test_the_truck_turns_and_the_water_stays_where_it_was_sent():
    """The truck goes a quarter round a point 15 m beside it and back: the wet ground never moves and never dries, and
    lies where the bar has been; the jet in the air is not swung round with the truck."""
    scene = _model()
    truck = X.named(scene, "WATER TRUCK.ASM")
    c = truck.matrix_world.translation.copy()
    joints.create(scene, "ROTATE", [truck], c + Vector((0, 15, 0)), Vector((0, 0, 1)), name="Round")
    keys = X.nozzles(scene)
    bar, gun = keys["bar"], keys["monitor"]
    q = math.radians(90) if scene.fresing.joints[0].kind == "ROTATE" else 90
    a = _film(scene, 1, ("JET", 0, 0.04, dict(jet=bar, jet_do="ON")), ("JET", 0, 0.04, dict(jet=gun, jet_do="ON")),
              ("JOINT", 0.5, 3, dict(joint="Round", use_from=True, to_angle=q)),
              ("JOINT", 3.5, 3, dict(joint="Round", use_from=True, from_angle=q, to_angle=0)))
    assert not animation.bake(scene, a)["warnings"]
    noz = F.get(scene, bar).nozzle
    way, was, turned = [], None, 0.0
    for f in range(1, scene.frame_end + 1, 6):
        scene.frame_set(f)
        way.append(noz.matrix_world.translation.copy())
        P, w = _wet(scene, bar)
        if was is not None and len(was[0]) == len(P):
            assert np.array_equal(was[0], P), f
            assert (w - was[1]).min() > -0.02, f
        was = P, w
    way = np.array(way)[:, :2]
    assert np.linalg.norm(way - way[0], axis=1).max() > 5                     # it really went round
    P, w = was
    wet = P[w > 0.3][:, :2]
    assert len(wet) > 200
    # backed up to the start, the far end of the way is still wet
    far = way[np.linalg.norm(way - way[0], axis=1).argmax()]
    assert np.linalg.norm(wet - far, axis=1).min() < 1.0
    line = np.concatenate([np.linspace(p, q_, 12) for p, q_ in zip(way[:-1], way[1:])])
    assert np.linalg.norm(wet[:, None] - line[None], axis=2).min(1).max() < 3.0


def test_the_nozzle_gives_its_own_speed_to_the_water():
    """Sideways out of a truck at 10 m/s: the water goes along with it, a little behind where the air holds it."""
    scene = _model()
    truck = X.named(scene, "WATER TRUCK.ASM")
    joints.create(scene, "SLIDE", [truck], truck.matrix_world.translation.copy(), Vector((1, 0, 0)), name="Drive")
    key = F.add(scene, X.named(scene, "MONITOR BARREL"), "HOSE", at=(-1, 0, 4.5), way=(0, 1, 0.1), on=True).key
    a = _film(scene, 1, ("JOINT", 0, 2, dict(joint="Drive", use_from=True, to_dist=20.0, easing="LINEAR")))
    animation.bake(scene, a)
    scene.frame_set(30)
    x = F.get(scene, key).nozzle.matrix_world.translation.x
    assert x > 9
    P = _water(scene, key, 0)
    near = P[:, 1] < 4
    assert near.sum() > 20 and (~near).sum() > 20
    assert abs((P[near, 0] - x).mean()) < 0.2                  # water that stood still in the world would lie 0.5 m back
    assert -6 < (P[~near, 0] - x).mean() < -0.3


def test_a_swing_leaves_the_water_it_has_sent():
    scene, it, _n = _yard("MONITOR", (0.85, 0, 0.5))
    key = it.key
    a = _film(scene, 1, ("JET", 0, 0.04, dict(jet=key, jet_do="ON")),
              ("JET", 3, 0.5, dict(jet=key, jet_do="SWING", jet_turn=90.0, jet_rise=30.0)))
    animation.bake(scene, a)
    scene.frame_set(90)
    P = _water(scene, key, 0)
    side, out = np.degrees(np.arctan2(P[:, 1], P[:, 0])), np.hypot(P[:, 0], P[:, 1])
    assert abs(side[out < 4] - 90).mean() < 6                    # the nozzle points left already
    assert (out > 40).sum() > 100 and np.abs(side[out > 40]).max() < 6      # far away it still falls straight ahead


# ---- 3. what stands in the way -------------------------------------------------------------------------------------

@pytest.mark.parametrize("kind", ["HOSE", "MONITOR", "FOAM"])
def test_a_thin_wall_stops_the_jet(kind):
    scene, it, _n = _yard(kind, (1, 0, 0.1))
    free = _water(scene, it.key, 0)[:, 0].max()
    _box("WALL", (5, -15, 0), (5.01, 15, 15))
    P = _again(scene, it)
    assert free > 12 and len(P) > 30
    assert 4 < P[:, 0].max() < 5.03


def test_a_turned_and_a_mirrored_wall_and_one_close_by_stop_it():
    scene, it, _n = _yard("HOSE", (1, 0, 0))
    wall = _box("WALL", (-0.5, -0.5, -0.5), (0.5, 0.5, 0.5))
    wall.location, wall.scale, wall.rotation_euler = (6, 0, 2), (0.02, 30, 30), (0, 0, math.radians(35))
    n = np.array([math.cos(math.radians(35)), math.sin(math.radians(35)), 0])
    bpy.context.view_layer.update()
    for mirrored in (1, -1):
        wall.scale.x = 0.02 * mirrored
        bpy.context.view_layer.update()
        P = _again(scene, it)
        assert len(P) and ((P - (6, 0, 2)) @ n).max() < 0.05
        assert len(_water(scene, it.key, 2)) > 20                             # and it splashes there
    wall.rotation_euler, wall.location = (0, 0, 0), (0.11, 0, 2)
    bpy.context.view_layer.update()
    P = _again(scene, it)
    assert not len(P) or P[:, 0].max() < 0.2


def test_a_container_through_the_jet_stops_it_and_takes_its_wet_side_along():
    scene = _model()
    box = X.named(scene, "CONTAINER")
    joints.create(scene, "SLIDE", [box], box.matrix_world.translation.copy(), Vector((0, -1, 0)), name="Slide")
    gun = _box("GUN", (24, 5.95, 1.4), (24.4, 6.05, 1.5))
    key = F.add(scene, gun, "MONITOR", at=(24.45, 6, 1.45), way=(1, 0, 0.12), on=True).key
    a = _film(scene, 1, ("JET", 0, 7, dict(jet=key, jet_do="ON")),
              ("JOINT", 2, 3, dict(joint="Slide", use_from=True, to_dist=12.0)))
    animation.bake(scene, a)

    def skins():
        return [o for o in F._drawn(scene) if "wet" in o[F.DRAW] and o.parent and len(o.data.vertices)]
    scene.frame_set(45)
    assert _water(scene, key, 0)[:, 0].max() < 43.6                         # it stands in the jet
    was, there = {o.name: np.array(o.matrix_world) for o in skins()}, np.array(box.matrix_world)
    assert was
    scene.frame_set(scene.frame_end)
    assert _water(scene, key, 0)[:, 0].max() > 50                           # gone: the jet goes on
    move = np.array(box.matrix_world)[:3, 3] - there[:3, 3]
    assert move[1] < -11
    for o in skins():
        if o.name in was:
            assert np.allclose(np.array(o.matrix_world)[:3, 3] - was[o.name][:3, 3], move, atol=0.01)


def test_straight_up_and_straight_down():
    scene, it, _n = _yard("HOSE", (0, 0, 1))
    P = _water(scene, it.key, 0)
    assert 10 < P[:, 2].max() < 45 and np.hypot(P[:, 0], P[:, 1]).max() < 6
    F.remove(scene, [it])
    it = F.add(scene, bpy.data.objects["NOZ"], "HOSE", at=(0, 0, 2), way=(0, 0, -1), on=True)
    scene.frame_set(8)
    assert 0 < _water(scene, it.key, 0)[:, 2].max() < 2.3
    assert _water(scene, it.key)[:, 2].min() > -0.1 and len(_water(scene, it.key, 2)) > 50


# ---- 5. the steps --------------------------------------------------------------------------------------------------

def _level(times, on=False, seconds=6.0, fps=25):
    lv = J.levels("HOSE", on, times, int(seconds * fps) + 1, fps)
    return lambda t: float(lv[int(round(t * fps))])


def test_on_and_off_in_any_order():
    assert _level([(1, True), (1, False)])(3) == 0
    assert _level([(1, False), (1, True)])(3) == 1
    off_first = _level([(1, False), (3, True)], on=True)
    assert off_first(0.8) == 1 and off_first(2.8) == 0 and off_first(5) == 1
    fast = J.levels("MONITOR", False, [(0.1 * i, i % 2 == 0) for i in range(40)], 200, 25)
    assert np.isfinite(fast).all() and fast.min() >= 0 and fast.max() <= 1


def test_a_swing_goes_the_way_it_is_told_and_never_jumps():
    for turn in (90, 300, -540, 720):
        at = J.swings(0.0, 10.0, [(1.0, 4.0, float(turn), 40.0, False)], 151, 25)
        assert at[10, 0] == 0 and at[-1, 0] == pytest.approx(turn) and at[-1, 1] == pytest.approx(40)
        assert np.abs(np.diff(at[:, 0])).max() < abs(turn) / 100 * 2.5
    two = J.swings(0.0, 10.0, [(1.0, 3.0, 90.0, 10.0, False), (2.0, 3.0, -90.0, 10.0, False)], 151, 25)   # overlapping
    assert np.abs(np.diff(two[:, 0])).max() < 8 and two[-1, 0] == pytest.approx(-90)
    cut = J.swings(0.0, 10.0, [(1.0, 100.0, 90.0, 10.0, True)], 51, 25)                                   # longer than the film
    assert 0 < cut[-1, 0] < 2


def test_dry_before_it_opens_and_stop_puts_everything_back():
    scene, it, noz = _yard("HOSE", on=False)
    key = it.key
    rest, turn = np.array(it.nozzle.matrix_world), it.turn
    a = _film(scene, 1, ("JET", 1, 0.04, dict(jet=key, jet_do="ON")), ("JET", 2, 1, dict(jet=key, jet_do="SWING", jet_turn=70.0)),
              ("JET", 0, 1, dict(jet="", jet_do="ON")), ("JET", 0, 1, dict(jet="99", jet_do="SWING")))
    said = animation.bake(scene, a)["warnings"]
    assert sum("pick a nozzle" in w for w in said) == 2
    for f in (1, 14, 25):
        scene.frame_set(f)
        assert not len(_water(scene, key)), f
        assert not _wet(scene, key)[1].any(), f
    scene.frame_set(60)
    assert len(_water(scene, key, 0)) > 100
    assert not np.allclose(np.array(F.get(scene, key).nozzle.matrix_world), rest, atol=1e-2)
    animation.clear_keys(scene)
    scene.frame_set(60)
    assert not len(_water(scene, key)) and not F.built(scene)
    it = F.get(scene, key)
    assert np.allclose(np.array(it.nozzle.matrix_world), rest, atol=1e-5) and it.turn == pytest.approx(turn)


def test_the_same_second_at_any_film_speed():
    far, many = [], []
    for fps in ("24", "60"):
        scene, it, _n = _yard("HOSE", on=False)
        a = _film(scene, 1, ("JET", 0.5, 2, dict(jet=it.key, jet_do="ON")), fps=fps)
        animation.bake(scene, a)
        scene.frame_set(1 + 2 * int(fps))
        P = _water(scene, it.key, 0)
        far.append(P[:, 0].max())
        many.append(len(P))
    assert far[0] == pytest.approx(far[1], abs=0.5) and many[0] == pytest.approx(many[1], rel=0.05)


# ---- 6. odd values -------------------------------------------------------------------------------------------------

def test_every_kind_at_the_ends_of_its_numbers():
    scene, it, _n = _yard("HOSE")
    p = it.bl_rna.properties
    for kind in J.KINDS:
        it.kind = kind
        for flow, bar in ((p["flow"].hard_min, p["bar"].hard_min), (p["flow"].hard_max, p["bar"].hard_max)):
            it.flow, it.bar = flow, bar
            for o in F._drawn(scene):
                if len(o.data.vertices):
                    d = _data(o)
                    ok = _seen(o, d)
                    for name, v in d.items():
                        assert np.isfinite(v[ok]).all(), (kind, flow, bar, o.name, name)
                    if "drops" in o[F.DRAW] and ok.any():
                        assert np.abs(d["position"][ok]).max() < 400 and d["position"][ok][:, 2].min() > -0.5, (kind, bar)


def test_deleted_copied_and_lost_things():
    scene, it, noz = _yard("HOSE")
    key, was = it.key, _picture(scene)
    for o in list(F._drawn(scene)):                                     # as undo or a tidy user may leave it
        bpy.data.objects.remove(o)
    F.refresh(scene)
    assert _picture(scene) == was
    twin = noz.copy()                                                   # a copy of the part sprays nothing of its own
    twin.location.y += 5
    scene.collection.objects.link(twin)
    F.sync(scene)
    assert len(F.items(scene)) == 1 and F.get(scene, key).part == noz
    noz.name = "SOMETHING ELSE"
    scene.frame_set(scene.frame_current)
    assert _picture(scene) == was
    a = _film(scene, 1, ("JET", 0, 1, dict(jet=key, jet_do="ON")))
    bpy.data.objects.remove(noz)
    said = animation.bake(scene, a)["warnings"]
    assert any("lost its part" in w for w in said)
    scene.frame_set(20)
    assert not len(_water(scene, key))


def test_the_weathers_wind_bends_the_jet():
    scene, it, _n = _yard("MONITOR", (0.85, 0, 0.5))
    scene.fresing.background = "SKY"                            # outdoors: indoors there is no wind
    w = scene.fresing.weather
    far = []
    for force in (0, 8):
        w.enabled, w.wind, w.wind_from = True, force, 0.0
        scene.frame_set(scene.frame_current + 1)
        F.refresh(scene)
        far.append((F.wind_of(scene), _water(scene, it.key, 0).mean(0)))
    push = np.array(far[1][0]) - np.array(far[0][0])
    assert np.linalg.norm(push) > 10
    assert (far[1][1] - far[0][1]) @ (push / np.linalg.norm(push)) > 3


# ---- 7. the marks, as tasks/0898/JET-API.md tells it ----------------------------------------------------------------

def test_marks_as_the_note_says():
    scene = _model()
    truck, barrel, bar = (X.named(scene, n) for n in ("WATER TRUCK.ASM", "MONITOR BARREL", "SPRAY BAR"))
    inv = barrel.matrix_world.inverted()                        # the barrel's own coordinates
    at, way = inv @ Vector((-0.6, 0, 3.8)), inv.to_3x3() @ Vector((1, 0, 0.4))
    barrel[J.MARK] = J.mark("MONITOR", at=tuple(at), way=tuple(way), name="Roof monitor", flow=5000)
    bar[J.MARK] = J.marks([J.mark("BAR", at=(0, 0, -0.05), way=(-0.2, 0, -1), across=(0, 1, 0), width=3),
                           J.mark("WASH", at=(0.1, 0, 0), way=(0, 1, 0)), '{"kind":"NO SUCH","at":[0,0,0],"way":[1,0,0]}'])
    names = F.from_marks(scene, truck)
    assert len(names) == 3 and "Roof monitor" in names
    assert F.from_marks(scene, truck) == [] and len(F.items(scene)) == 3
    rows = F.of(scene, truck)
    assert len(rows) == 3 and not any(r.on for r in rows) and len(F.of(scene, barrel)) == 1
    assert not _picture(scene)                                                    # shut: nothing sprays
    gun = next(r for r in rows if r.name == "Roof monitor")
    M = np.array(gun.nozzle.matrix_world)
    assert np.allclose(M[:3, 3], (-0.6, 0, 3.8), atol=1e-4)
    assert np.allclose(M[:3, 2], Vector((1, 0, 0.4)).normalized(), atol=1e-4)
    assert gun.flow == pytest.approx(5000) and gun.part == barrel
    wide = next(r for r in rows if r.kind == "BAR")
    assert wide.width == pytest.approx(3) and abs(np.array(wide.nozzle.matrix_world)[1, 0]) == pytest.approx(1, abs=1e-4)
    gun.on = True
    assert len(_water(scene, gun.key, 0)) > 20
    F.remove(scene, F.of(scene, truck))
    assert not F.items(scene) and not _picture(scene)
    for text in ("rubbish", "null", "5", "[[1]]", None, ""):
        assert J.read_marks(text) == []
    for bad in (dict(kind="NOPE", at=(0, 0, 0), way=(1, 0, 0)), dict(kind="HOSE", at=(0, 0, 0), way=(0, 0, 0)),
                dict(kind="HOSE", at=(0, 0), way=(1, 0, 0)), dict(kind="HOSE", at=(0, 0, math.nan), way=(1, 0, 0))):
        with pytest.raises(ValueError):
            J.mark(**bad)


# ---- 8. can the numbers be true ------------------------------------------------------------------------------------

def _at(kind, rise, height=2.0, **spec):
    a, M = math.radians(rise), np.eye(4)
    M[:3, 2], M[:3, 0] = (math.cos(a), 0, math.sin(a)), (0, -1, 0)
    M[:3, 1], M[2, 3] = np.cross(M[:3, 2], M[:3, 0]), height
    s = J.preset(kind)
    return J.Paths(s._replace(**spec) if spec else s, J.Way(M[None])), s


def test_reach_follows_pressure_wind_and_angle():
    gun = J.preset("MONITOR")
    by = [J.reach(J.Spec("MONITOR", 3000, b, 2.4), 32) for b in (1, 2, 4, 8, 12)]
    assert all(b > a * 1.05 for a, b in zip(by, by[1:]))
    wind = [J.reach(gun, 32, wind=w) for w in (-20, -10, 0, 10, 20)]
    assert all(b > a + 5 for a, b in zip(wind, wind[1:]))
    angle = [J.reach(gun, a) for a in (10, 20, 30, 40, 50, 60, 70, 80)]
    assert int(np.argmax(angle)) in (2, 3) and all(b < a for a, b in zip(angle[3:], angle[4:]))
    v = gun.speed
    assert by[3] < v * v / 9.81                                                  # never farther than without air
    assert v == pytest.approx(math.sqrt(2 * 8e5 / 1000), rel=0.06)               # 8 bar: about 40 m/s


@pytest.mark.parametrize("kind", list(J.KINDS))
def test_no_water_faster_than_it_left_and_none_under_the_ground(kind):
    paths, spec = _at(kind, -70 if J.KINDS[kind].shape == "BAR" else 35)
    q = J.picture(paths, J.on_plane(paths, 0.0), J.Ground(0, 0, 1, np.zeros((1, 1)), 0.0), 20.0)
    assert len(q.P) > 100 and all(np.isfinite(v).all() for v in (q.P, q.V, q.size, q.tone))
    assert q.P[:, 2].min() > -0.06
    assert np.linalg.norm(q.V, axis=1).max() < spec.speed * 1.2
    assert len(set(np.asarray(q.key).tolist())) == len(q.key)                    # no drop twice


def test_the_flight_is_the_same_worked_out_in_any_order():
    spec = J.preset("MIST")
    M = np.tile(np.eye(4), (200, 1, 1))
    M[:, 0, 3] = np.linspace(0, 20, 200)
    one, bits = J.Paths(spec, J.Way(M, fps=25)), J.Paths(spec, J.Way(M, fps=25))
    one.need(0, 199)
    for i in np.random.default_rng(3).permutation(200):
        bits.need(int(i), int(i))
    assert np.array_equal(one.P, bits.P)
