"""Task 0762: Draw cable route's free end (Enter) goes on the way the cable runs there – on the invented stations of
tests/data/test_free_end.step (tools/make_test_free_end.py: one lane per case, the cable starts on a START POST's aft
face at z 4.5 m and runs aft).

Before: the end always hung 0.5 m straight down beside the last wheel, as if the cable went a quarter turn round it –
over a chute whose curve stops earlier it ran on in the air round a surface that is not there (the read-back then refused
it as "'CHUTE' and 'CHUTE' overlap", saying the chute had been clicked twice), off a roller it bent down 90°, and after
a tensioner's grip without rollers after it the free end was refused ("Click where the cable ends")."""
import math
import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
from mathutils import Vector  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "tools"))
import fresing_render  # noqa: E402
import make_test_free_end as M  # noqa: E402
from fresing_render.blender import build, drawn, flex, hover, joints, paths, tracks  # noqa: E402

STEP = os.path.join(HERE, "data", "test_free_end.step")
MM = 0.001
R = 0.06                                    # the cable's radius in these tests (Ø 120, as the lay line's)


@pytest.fixture(scope="module", autouse=True)
def addon():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()


def _load(folder):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    flex.forget()
    paths.forget()
    sc = bpy.context.scene
    sc.fresing.out_folder = folder
    assert bpy.ops.fresing.import_step(filepath=STEP, quality="draft") == {"FINISHED"}
    bpy.context.view_layer.update()
    return sc


def _uids(sc):
    return {o.get(build.PROP_UID): o for o in sc.objects if o.get(build.PROP_UID)}


def _top(sc):
    return next(o for o in sc.objects if o.get(build.PROP_NAME) == M.ROOT).get(build.PROP_UID)


def add_tracks(sc):
    """The two tensioners' tracks, as a user adds them (4 Motion > Tracks and belts)."""
    uids, top = _uids(sc), _top(sc)
    for asm in ("TENSIONER.ASM#1", "BARE TENSIONER.ASM#1"):
        for which in ("bottom", "top"):
            p = f"{top}/{asm}/" + ("BOTTOM TRACK.ASM#1/" if which == "bottom" else
                                   "TOP CARRIAGE.ASM#1/TOP TRACK.ASM#1/")
            ws = [uids[p + n] for n in ("DRIVE SPROCKET#1", "SUPPORT ROLLER#1", "SUPPORT ROLLER#2", "IDLER SPROCKET#1")]
            tracks.add(sc, ws, uids[p + "TRACK CHAIN LINK#2"], [uids[p + "TRACK PAD#2"]], name=f"{asm} {which}")
    bpy.context.view_layer.update()


@pytest.fixture(scope="module")
def sc(tmp_path_factory):
    scene = _load(str(tmp_path_factory.mktemp("free_end")))
    add_tracks(scene)
    return scene


def _cast(sc, o, d):
    hidden = [ob for ob in sc.objects if drawn.is_drawn(ob) and not ob.hide_viewport]
    for ob in hidden:                       # (the cables drawn by earlier tests lie over the parts)
        ob.hide_viewport = True
    try:
        dg = bpy.context.evaluated_depsgraph_get()
        return hover.cast(sc, dg, Vector(np.asarray(o, float) * MM), Vector(d).normalized())
    finally:
        for ob in hidden:
            ob.hide_viewport = False


def start(sc, lane):
    ob, i, loc, n = _cast(sc, (10500.0, M.LANES[lane], M.LINE_Z), (1.0, 0.0, 0.0))
    assert ob.get(build.PROP_NAME) == "START POST"
    return drawn.spot(ob, i, loc, n)


def click(sc, lane, x, want, flip=False):
    """A click from above on the part named ``want`` at (x, lane) (the ray against that part alone: a part a drawn
    cable turns rides on a new joint, and the view's ray boxes may not know it yet)."""
    o = Vector(np.array((x, M.LANES[lane], 9000.0)) * MM)
    best = None
    for ob in sc.objects:
        if ob.get(build.PROP_NAME) != want or ob.type != "MESH":
            continue
        inv = ob.matrix_world.inverted()
        ok, loc, _n, _i = ob.ray_cast(inv @ o, (inv.to_3x3() @ Vector((0.0, 0.0, -1.0))).normalized())
        if ok:
            w = ob.matrix_world @ loc
            if best is None or w.z > best[1].z:
                best = (ob, w)
    assert best is not None, want
    return (best[0], np.array(best[1]), flip)


def grip(sc, lane):
    """A click on the tensioner's bottom track (a pad): a grip station (task 0532c)."""
    asm = "TENSIONER.ASM#1" if lane == "tensioner" else "BARE TENSIONER.ASM#1"
    pad = _uids(sc)[f"{_top(sc)}/{asm}/BOTTOM TRACK.ASM#1/TRACK PAD#5"]
    return (pad, np.array(pad.matrix_world.translation), False)


# ---------------------------------------------------------------------------------------------------------------------
# 1, 2 – the cases, each as it should run on
# ---------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("lane", ["chute30", "chute60", "chute85"])
def test_off_a_chute_that_stops_early_the_cable_runs_straight_on_from_where_its_surface_ends(sc, lane):
    deg = M.CHUTES[lane]
    path, rows, _on = paths._lay(sc, start(sc, lane), [click(sc, lane, M.CHUTE_X, f"CHUTE {int(deg)}")], None, R)
    assert path.ok and paths.leave_kind(rows[-1]) == "chute"
    assert abs(math.degrees(path.wrap[-1]) - deg) < 0.5, math.degrees(path.wrap[-1])   # (before: 90° round it)
    r = rows[-1]["radius"]
    c = np.asarray(rows[-1]["centre"])
    a = math.radians(deg)
    leave = c + np.array([-math.sin(a), 0.0, math.cos(a)]) * r          # the end of the chute's curve
    on = np.array([-math.cos(a), 0.0, -math.sin(a)])                     # the way on there
    k = int(path.first[-1]) + int(path.counts[-1]) - 1
    assert np.linalg.norm(path.points[k] - leave) < 2e-3
    end = path.points[-1]
    assert np.linalg.norm(end - (leave + on * paths.FREE_DROP)) < 2e-3
    # nothing of the cable lies outside the chute's curve: every point round the axis is within the surface
    rel = path.points[int(path.first[-1]):k + 1] - c
    ang = np.degrees(np.arctan2(-rel[:, 0], rel[:, 2]))
    assert ang.max() <= deg + 0.1


@pytest.mark.parametrize("lane", ["chute30", "chute60", "chute85"])
def test_a_chute_that_stops_early_is_drawn_and_read_back_as_one_chute(sc, lane):
    deg = int(M.CHUTES[lane])
    item, notes = paths.draw_cable(sc, start(sc, lane), [click(sc, lane, M.CHUTE_X, f"CHUTE {deg}")], None,
                                   name=f"C {lane}", diameter=0.12)
    assert [c.kind for c in item.contacts] == ["CHUTE"], notes
    assert "1 chute;" in notes[0]
    assert abs(math.degrees(item.contacts[0].wrap) - deg) < 1.0, item.contacts[0].wrap
    assert paths.status(sc, item)[1] == "OK", paths.status(sc, item)[0]


@pytest.mark.parametrize("r", [R, 0.5 * paths.DRAWN_DIAMETER])
def test_off_a_sheave_it_hangs_down_as_before(sc, r):
    """Also with the app's own thin cable (Ø 20 mm, a drawn cable's diameter until one is given) in a groove made for
    a thicker one: still a sheave."""
    path, rows, _on = paths._lay(sc, start(sc, "sheave"), [click(sc, "sheave", M.CHUTE_X, "SHEAVE")], None, r)
    assert paths.leave_kind(rows[-1]) == "hang"
    assert 89.5 < math.degrees(path.wrap[-1]) < 90.5
    c = np.asarray(rows[-1]["centre"])
    assert path.points[-1][2] < c[2] - rows[-1]["radius"]           # below the sheave
    assert np.allclose(path.points[-1][0], c[0] - rows[-1]["radius"], atol=1e-6)   # straight down off its aft side


@pytest.mark.parametrize("r", [R, 0.5 * paths.DRAWN_DIAMETER])
def test_off_a_flat_roller_it_runs_straight_on(sc, r):
    path, rows, _on = paths._lay(sc, start(sc, "roller"), [click(sc, "roller", M.CHUTE_X, "FLAT ROLLER")], None, r)
    assert paths.leave_kind(rows[-1]) == "straight"
    assert math.degrees(path.wrap[-1]) < 0.05                       # (before: 90° round a deck roller)
    assert abs(path.points[-1][2] - (M.LINE_Z * MM - R + r)) < 5e-3   # on the roller's top line, as it came in
    assert path.points[-1][0] < M.CHUTE_X * MM                      # on, aft of the roller
    item, notes = paths.draw_cable(sc, start(sc, "roller"), [click(sc, "roller", M.CHUTE_X, "FLAT ROLLER")], None,
                                   name="C roller", diameter=0.12)
    assert [c.kind for c in item.contacts] == ["ROLLER"], notes


def test_a_roller_the_cable_comes_down_to_runs_on_in_that_line(sc):
    """A start higher than the roller: the cable comes down onto it and goes on down in the same line (no bend)."""
    s = start(sc, "roller")
    s = dict(s, point=np.asarray(s["point"]) + np.array([0.0, 0.0, 0.3]))
    path, _rows, _on = paths._lay(sc, s, [click(sc, "roller", M.CHUTE_X, "FLAT ROLLER")], None, R)
    assert math.degrees(path.wrap[-1]) < 0.05
    k = int(path.first[-1])
    come = path.points[k] - path.points[k - 1]
    go = path.points[-1] - path.points[k]
    cosang = float(come @ go) / (np.linalg.norm(come) * np.linalg.norm(go))
    assert cosang > math.cos(math.radians(0.05))


def test_after_a_tensioner_with_cable_rollers_straight_on_out_of_its_last_roller(sc):
    s = start(sc, "tensioner")
    for label, ws in (("the grip", [grip(sc, "tensioner")]),
                      ("its rollers", [(r, np.array(h), False) for r, h in
                                       drawn.tensioner_rollers(sc, grip(sc, "tensioner")[0], s["point"], R)])):
        path, rows, _on = paths._lay(sc, s, ws, None, R)
        assert path.ok, label
        assert [r["part"].get(build.PROP_NAME) for r in rows] == ["CABLE ROLLER", "CABLE ROLLER"], label
        assert np.degrees(path.wrap).max() < 0.05, label           # (before: 90° down round the outlet roller)
        out_x = M.NUMBERS["cable_rollers_x"][1] * MM
        assert path.points[-1][0] < out_x - 0.4 and abs(path.points[-1][2] - M.LINE_Z * MM) < 1e-3, label
        assert np.all(np.diff(path.points[:, 0]) <= 1e-9), label   # never back the way it came


def test_after_a_tensioner_without_rollers_straight_on_out_of_its_grip(sc):
    """Before: refused ("Click where the cable ends, or a wheel it runs over first"), and with a roller in front of
    it the end hung below that roller – the cable went through the grip and back."""
    s = start(sc, "bare")
    for ws in ([grip(sc, "bare")], [click(sc, "bare", M.BARE_ROLLER_X, "FLAT ROLLER"), grip(sc, "bare")]):
        path, _rows, _on = paths._lay(sc, s, ws, None, R)
        assert path.ok
        assert np.all(np.diff(path.points[:, 0]) <= 1e-9)          # always aft: out of the grip and on
        assert path.points[-1][0] < (M.TENS_X - 1000.0) * MM
        assert abs(path.points[-1][2] - M.LINE_Z * MM) < 1e-3
        assert paths.check_route(sc, s, ws, None, 0.12) == ""


# ---------------------------------------------------------------------------------------------------------------------
# 3 – flipped, and on a frame that moves
# ---------------------------------------------------------------------------------------------------------------------

def test_a_flipped_roller_still_runs_straight_on_and_a_flipped_sheave_hangs_on_its_other_side(sc):
    path, rows, _on = paths._lay(sc, start(sc, "roller"), [click(sc, "roller", M.CHUTE_X, "FLAT ROLLER", True)],
                                 None, R)
    assert path.ok and math.degrees(path.wrap[-1]) < 0.05
    path, rows, _on = paths._lay(sc, start(sc, "sheave"), [click(sc, "sheave", M.CHUTE_X, "SHEAVE", True)], None, R)
    assert path.ok and path.points[-1][0] > rows[-1]["centre"][0]   # hangs off its bow side


def test_on_a_frame_that_swings_the_end_rides_with_the_chute_and_leaves_where_it_ends(sc):
    asm = _uids(sc)[f"{_top(sc)}/SWING FRAME.ASM#1"]
    piv = Vector(np.array(M.NUMBERS["swing_pivot"]) * MM)
    j = joints.create(sc, "ROTATE", [asm], piv, Vector((0.0, 1.0, 0.0)), name="Swing")
    item, _notes = paths.draw_cable(sc, start(sc, "swing"), [click(sc, "swing", M.CHUTE_X, "SWING CHUTE")], None,
                                    name="C swing", diameter=0.12)
    assert item.moving
    for deg in (0.0, 6.0, -6.0):
        joints.set_value(joints.find(sc, j.name), math.radians(deg))
        bpy.context.view_layer.update()
        paths.refresh(sc)
        bpy.context.view_layer.update()
        it = paths.find(sc, "C swing")
        pts = np.asarray(paths.shape_now(sc, it), dtype=float)
        w = paths.wheels_now(sc, it)[0]
        c, ax, r = np.asarray(w.centre, float), np.asarray(w.axis, float), float(w.radius)
        # the chute's end turned with the frame: its 60° from the frame's "up", turned by the swing about Y
        a = math.radians(60.0)
        rot = np.array(asm.matrix_world.to_3x3())                     # (drawn without a turn: its turn now)
        leave = c + rot @ np.array([-math.sin(a), 0.0, math.cos(a)]) * r
        d = np.linalg.norm(pts - leave, axis=1)
        k = int(np.argmin(d))
        assert d[k] < 3e-3, (deg, d[k])                              # the cable passes where the chute ends …
        rel = pts[k:] - c
        flat = rel - np.outer(rel @ ax, ax)
        assert np.linalg.norm(flat[-1]) > r + 0.05, deg              # … and from there runs off it, not round it


# ---------------------------------------------------------------------------------------------------------------------
# 4 – the refusal's words
# ---------------------------------------------------------------------------------------------------------------------

def test_the_old_free_end_ran_round_a_chute_past_its_surface(sc, monkeypatch):
    """The fault (the free end of before, kept here as it was): off CHUTE 30 the cable went 90° round."""
    def old(rows, a_point, on_drum, before=None, heading=None, cable_r=0.0):
        last = rows[-1]
        up = np.array((0.0, 0.0, 1.0))
        e0, _sigma = paths._plane(last, last.get("side") or 1)
        before = rows[-2]["centre"] if len(rows) > 1 else np.asarray(a_point, dtype=float)
        side = paths.P._side(last["hit"], last["centre"], last["axis"], paths._unit(last["centre"] - before)) or 1
        last["side"] = side
        e0, _sigma = paths._plane(last, side)
        return last["centre"] - up * (last["radius"] + paths.FREE_DROP) + e0 * last["radius"]
    monkeypatch.setattr(paths, "_free_end", old)
    path, _rows, _on = paths._lay(sc, start(sc, "chute30"), [click(sc, "chute30", M.CHUTE_X, "CHUTE 30")], None, R)
    assert math.degrees(path.wrap[-1]) > 89.0
