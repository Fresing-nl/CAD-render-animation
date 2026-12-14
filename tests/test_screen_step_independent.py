"""Task 0579d: independent tests of the Screen step (P0), written by a tester who did not write it.

The expectations are worked out by hand from the rules in ``tasks/0579d_prep/DESIGN.md`` and the brief:

- a screen's plan = its start state (its row: At the start, Start at, Speed, Loop) + the Screen steps of the BUILT
  animation only that name it; nothing built (or after Stop) = the start state alone at every frame;
- a step's event lands on the frame of Build's marker for that step (``▸ <label>``);
- a step lasts until that screen's next step; Pause holds the frame, Go on plays on at the speed it had, Play from
  jumps to its From at its Speed, Picture without a still picture shows standby;
- a change of a step while built (Does, From, Speed, its start, on / off) rewrites the keys at once.

What the screen shows is read from the curves Blender plays (``shown_by_curves``, as the author's test does), and in
two places from a Cycles render of the test video's frame code. The test video: 300 frames, 25 fps (12 s)."""

import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from make_test_video import read_code  # noqa: E402

import fresing_render  # noqa: E402
from fresing_render.blender import animation, build, ops_import, screens  # noqa: E402
from fresing_render.core import screens as core  # noqa: E402

DECALS_A = os.path.join(HERE, "data", "test_decals_a.step")
VIDEO = os.path.join(ROOT, "tests", "data", "hmi_720p25.mp4")     # 300 frames, 25 fps, a frame code
TOP = 5
N_VIDEO, VIDEO_FPS = 300, 25


@pytest.fixture(scope="module", autouse=True)
def addon(tmp_path_factory):
    ops_import._ROOT_OVERRIDE[:] = [str(tmp_path_factory.mktemp("cache"))]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    yield
    fresing_render.unregister()
    ops_import._ROOT_OVERRIDE[:] = []


# ------------------------------------------------------------------------------------------------------- set-up
def panel(sc):
    return sorted((o for o in build.iter_parts(sc) if o[build.PROP_NAME] == "PANEL"),
                  key=lambda o: o[build.PROP_UID])[0]


def fresh(start="STANDBY"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    assert bpy.ops.fresing.import_step(filepath=DECALS_A, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    it = screens.add(panel(sc), TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO)
    it.start = start
    return sc, it


def second_screen(sc, start="OFF"):
    """A second screen on the same part (same face: the app allows it)."""
    it = screens.add(panel(sc), TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO)
    it.start = start
    return it


def anim_with(sc, fps="25", steps=(), name="Demo"):
    a = sc.fresing.animations.add()
    a.name, a.fps, a.tail = name, fps, 1.0
    sc.fresing.animations_index = len(sc.fresing.animations) - 1
    for st in steps:
        start, do, at, speed, key = st[:5]
        b = a.blocks.add()
        b.kind, b.start_rule, b.start, b.duration = "SCREEN", "AT", start, 0.0
        b.scr_key, b.scr_do, b.scr_at, b.scr_speed = key, do, at, speed
        if len(st) > 5:
            b.enabled = st[5]
    return a


def item(key):
    return screens.find(key)[1]


def curve(id_block, path):
    return next(fc for fc in screens._fcurves(id_block) if fc.data_path == path)


def shown_by_curves(it, sc, f):
    """(state, video frame) at film frame f, read from the curves Blender plays (not from the plan)."""
    ob = screens.objects_of(it)[0]
    st = int(round(curve(ob, f'["{screens.STATE_PROP}"]').evaluate(f)))
    off = int(np.floor(curve(it.material.node_tree, screens.OFFSET_PATH).evaluate(f) + 0.5))
    iu = it.material.node_tree.nodes["Video"].image_user
    v = f - iu.frame_start + off
    n = screens.movie_info(it)[1]
    v = v % n if iu.use_cyclic else max(0, min(n - 1, v))
    return st, v


def keys_of(it):
    """Every key of the screen's two curves: (path, frame, value, interpolation)."""
    out = []
    for idb, path in ((it.material.node_tree, screens.OFFSET_PATH),
                      (screens.objects_of(it)[0], f'["{screens.STATE_PROP}"]')):
        for fc in screens._fcurves(idb):
            if fc.data_path == path:
                out += [(path, round(k.co[0], 4), round(k.co[1], 4), k.interpolation) for k in fc.keyframe_points]
    return out


def marker_frame(sc, a, b, named=True):
    """The frame of Build's marker for step b (checked: a marker of that name stands there)."""
    f = animation.frame_of(a, b.start)
    names = [m.name for m in sc.timeline_markers if m.frame == f]
    if named:          # (False: after a live edit – a new label or time – Build's marker is the old one)
        assert "▸ " + animation.block_label(b, sc) in names, (f, names)
    return f


def hand(sc, a, it, f, built=True, named=True):
    """What screen ``it`` should show at film frame f – by hand from its row and its steps' marker frames.
    Returns (state, video frame or None)."""
    fps = float(a.fps) if built else sc.render.fps / sc.render.fps_base
    loop = bool(it.loop)
    if it.start == "VIDEO":
        state, playing, pos, speed = core.VIDEO, True, float(it.start_at), float(it.speed)
    else:
        state, playing, pos, speed = {"OFF": core.OFF, "STANDBY": core.STANDBY,
                                      "PICTURE": core.STANDBY}[it.start], False, 0.0, float(it.speed)
    t0 = 1
    rows = []
    if built:
        rows = sorted((marker_frame(sc, a, b, named), i, b) for i, b in enumerate(a.blocks)
                      if b.kind == "SCREEN" and b.enabled and b.scr_key == it.key)
    for mf, _i, b in rows:
        if mf > f:
            break
        if playing:
            pos += (mf - t0) / fps * speed
        t0 = mf
        if b.scr_do == "PLAY":
            state, playing, speed, pos = core.VIDEO, True, float(b.scr_speed), float(b.scr_at)
        elif b.scr_do == "PAUSE":
            playing = False
        elif b.scr_do == "GO_ON":
            state, playing = core.VIDEO, True
        else:
            playing = False
            state = {"PICTURE": core.STANDBY, "STANDBY": core.STANDBY, "OFF": core.OFF}[b.scr_do]  # no still
    if state != core.VIDEO:
        return state, None
    if playing:
        pos += (f - t0) / fps * speed
    v = int(np.floor(pos * VIDEO_FPS + 1e-6))
    v = v % N_VIDEO if loop else max(0, min(N_VIDEO - 1, v))
    return state, v


def check_every_frame(sc, a, it, built=True, tol=0, named=True):
    """Every film frame 1 … end against the hand-worked expectation; on a step's own frame exactly."""
    steps = {animation.frame_of(a, b.start) for b in a.blocks
             if b.kind == "SCREEN" and b.enabled and b.scr_key == it.key} if built else set()
    bad = []
    for f in range(1, sc.frame_end + 1):
        got = shown_by_curves(it, sc, f)
        want = hand(sc, a, it, f, built, named)
        if got[0] != want[0]:
            bad.append((f, got, want))
        elif want[1] is not None:
            t = 0 if f in steps else tol
            if abs(got[1] - want[1]) > t and abs(abs(got[1] - want[1]) - N_VIDEO) > t:
                bad.append((f, got, want))
    assert not bad, f"{len(bad)} frames wrong, first ones (frame, got, wanted): {bad[:6]}"


# ------------------------------------------------------------------------------------------------------ 1. Build / Stop
def test_build_stop_build_gives_the_same_keys_and_stop_is_the_start_at_every_frame():
    sc, it = fresh(start="VIDEO")
    it.start_at, it.speed = 1.0, 1.0
    k = it.key
    a = anim_with(sc, steps=[(0.5, "PAUSE", 0, 1, k), (1.3, "GO_ON", 0, 1, k), (2.0, "OFF", 0, 1, k),
                             (2.6, "PLAY", 5.0, 1.0, k), (3.4, "STANDBY", 0, 1, k)])
    info = animation.bake(sc, a)
    assert sc.fresing.anim_baked == "Demo"
    assert not any("gone" in w or "Pick a screen" in w for w in info["warnings"]), info["warnings"]
    keys1 = keys_of(it)
    check_every_frame(sc, a, it)
    end = sc.frame_end
    animation.clear_keys(sc, forget=True)                       # Stop
    assert sc.fresing.anim_baked == ""
    for f in range(1, end + 1):                                 # the start alone: plays from 1 s, never stops
        assert shown_by_curves(it, sc, f) == (core.VIDEO, 25 + f - 1), f
    animation.bake(sc, a)                                       # Build again
    assert keys_of(it) == keys1
    check_every_frame(sc, a, it)


def test_stop_with_a_standby_start_shows_standby_everywhere():
    sc, it = fresh(start="STANDBY")
    a = anim_with(sc, steps=[(0.0, "PLAY", 0.0, 1.0, it.key), (1.0, "OFF", 0, 1, it.key)])
    animation.bake(sc, a)
    assert shown_by_curves(it, sc, 1) == (core.VIDEO, 0)
    animation.clear_keys(sc, forget=True)
    assert {shown_by_curves(it, sc, f)[0] for f in range(1, 60)} == {core.STANDBY}
    assert screens.shows(sc, it, 10).state == core.STANDBY       # the window's picture agrees


# ------------------------------------------------------------------------------------------------------------ 2. undo
UNDO_CASES = {
    # name: (build first?, edits in order). Each edit is pushed as its own undo step, as a click in the panel would.
    "one_edit": (True, ["does"]),
    "step_edits": (True, ["does", "from", "start", "row"]),
    "rows_own_edits_unbuilt": (False, ["row", "row_at"]),           # 0579b0's screen row alone, nothing built
}


def _edit(name, sc, key):
    a = sc.fresing.animations["Demo"]
    if name == "does":
        a.blocks[1].scr_do = "OFF"
    elif name == "from":
        a.blocks[0].scr_at = 6.0
    elif name == "start":
        a.blocks[1].start = 1.4
    elif name == "row":
        item(key).start = "VIDEO"
    elif name == "row_at":
        item(key).start_at = 3.0


def _state(sc, key):
    a = sc.fresing.animations["Demo"]
    it = item(key)
    b0, b1 = a.blocks[0], a.blocks[1]
    return it.start, round(it.start_at, 3), round(b0.scr_at, 3), b1.scr_do, round(b1.start, 3)


def _undo_child(case):
    """Runs in a process of its own (a crash of Blender must not end the other tests): Build, edits each pushed as an
    undo step, then undo them one by one – after each undo the screen shows what that state says, by hand."""
    import faulthandler
    import tempfile
    faulthandler.enable()
    ops_import._ROOT_OVERRIDE[:] = [tempfile.mkdtemp()]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    built, edits = UNDO_CASES[case]
    sc, it = fresh(start="STANDBY")
    key = it.key
    a = anim_with(sc, steps=[(1.0, "PLAY", 2.0, 1.0, key), (2.0, "PAUSE", 0, 1, key)])
    if built:
        animation.bake(sc, a)
    bpy.ops.ed.undo_push(message="ready")
    bpy.ops.ed.undo_push(message="ready 2")          # (a fresh file needs two steps before undo can run)
    assert bpy.ops.ed.undo.poll()
    seen = [_state(sc, key)]
    for e in edits:
        _edit(e, bpy.context.scene, key)
        bpy.ops.ed.undo_push(message=e)
        seen.append(_state(bpy.context.scene, key))
    sc = bpy.context.scene
    check_every_frame(sc, sc.fresing.animations["Demo"], item(key), built=built, tol=0 if built else 1, named=False)
    for want in reversed(seen[:-1]):
        print("undo to", want, flush=True)
        assert bpy.ops.ed.undo() == {"FINISHED"}
        sc = bpy.context.scene                        # (item references are gone after an undo: look them up again)
        a = sc.fresing.animations["Demo"]
        it = item(key)
        assert _state(sc, key) == want, (_state(sc, key), want)
        assert sc.fresing.anim_baked == ("Demo" if built else "")
        nt = it.material.node_tree
        assert nt.animation_data is not None and screens._fcurves(nt), \
            f"after the undo to {want}: the screen's offset curve is gone (action: {nt.animation_data.action!r})"
        check_every_frame(sc, a, it, built=built, tol=0 if built else 1, named=False)
        for f in (5, 26, 40, 51, 60):                 # the window's picture agrees with the keys
            sh = screens.shows(sc, it, f)
            got = shown_by_curves(it, sc, f)
            assert sh.state == got[0] and (sh.state != core.VIDEO or sh.video_frame == got[1]), (want, f, sh, got)
    print("UNDO OK", flush=True)


def _run_undo(case):
    import subprocess
    env = dict(os.environ, PYTHONPATH=ROOT + os.pathsep + os.environ.get("PYTHONPATH", ""))
    res = subprocess.run([sys.executable, os.path.abspath(__file__), "undo", case], capture_output=True, text=True,
                         timeout=600, cwd=ROOT, env=env)
    out = res.stdout[-2500:] + res.stderr[-2500:]
    assert res.returncode == 0 and "UNDO OK" in res.stdout, f"exit {res.returncode}:\n{out}"


def test_undo_after_one_edit_of_a_step_while_built():
    _run_undo("one_edit")


def test_undo_after_editing_a_step_while_built_puts_the_screen_back():
    """Build; Does → Off, From → 6 s, the step's start → 1.4 s, the screen's own start → Video, each its own undo
    step;
    then Ctrl+Z four times."""
    _run_undo("step_edits")


def test_undo_after_two_edits_of_the_screens_own_row_nothing_built():
    """The same undo with nothing built: two edits of the screen's row (At the start, Start at) – 0579b0's own path,
    to tell whether a fault is the step's or older."""
    _run_undo("rows_own_edits_unbuilt")


# ------------------------------------------------------------------------------------------- 3. removed, added again
def test_a_removed_screen_and_a_new_one_on_the_same_face():
    sc, it = fresh(start="STANDBY")
    it.name = "HMI old"
    old = it.key
    a = anim_with(sc, steps=[(1.0, "PLAY", 0.0, 1.0, old), (2.0, "OFF", 0, 1, old)])
    assert animation.block_label(a.blocks[0], sc) == "HMI old: play from 0:00"
    screens.remove(it)
    new = screens.add(panel(sc), TOP, (0.2, 0.15, 0.01), (0, 0, 1), video=VIDEO)
    new.start = "VIDEO"
    new_key = new.key
    assert new_key != old
    labels = [animation.block_label(a.blocks[0], sc), animation.block_label(a.blocks[1], sc)]
    info = animation.bake(sc, a)
    gone = [w for w in info["warnings"] if "Its screen is gone" in w]
    assert len(gone) == 2, info["warnings"]
    new = item(new_key)
    for f in range(1, sc.frame_end + 1):                        # the old steps move nothing
        assert shown_by_curves(new, sc, f) == (core.VIDEO, f - 1), f
    assert a.blocks[0].scr_key == old                           # the step is not changed by itself
    animation.clear_keys(sc, forget=True)
    assert shown_by_curves(item(new_key), sc, 70) == (core.VIDEO, 69)
    assert labels == ["Screen ?: play from 0:00", "Screen ?: off"]       # (the old screen's name is gone with it)


def test_a_removed_screen_while_built_then_stop_and_build():
    sc, it = fresh(start="STANDBY")
    key = it.key
    a = anim_with(sc, steps=[(1.0, "PLAY", 0.0, 1.0, key)])
    animation.bake(sc, a)
    screens.remove(item(key))
    a.blocks[0].scr_do = "PAUSE"                                # a live edit of a step whose screen is gone
    animation.clear_keys(sc, forget=True)
    info = animation.bake(sc, a)
    assert any("Its screen is gone" in w for w in info["warnings"])


# ------------------------------------------------------------------------------- 4. two screens on one part, twice
def test_two_screens_on_one_part_each_follow_only_their_own_steps():
    sc, A = fresh(start="VIDEO")
    B = second_screen(sc, start="OFF")
    ka, kb = A.key, B.key
    a = anim_with(sc, steps=[
        (2.0, "GO_ON", 0, 1, ka),
        (1.0, "PLAY", 4.0, 1.0, kb),          # the same frame as A's pause
        (1.0, "PAUSE", 0, 1, ka),
        (0.0, "PLAY", 2.0, 1.0, kb),          # at 0.0 s: over B's start (Off)
        (0.5, "OFF", 0, 1, ka, False),        # off (disabled): nothing
        (2.5, "STANDBY", 0, 1, kb),
        (3.0, "PLAY", 6.0, 1.0, ka),
        (3.0, "GO_ON", 0, 1, kb),
    ])
    info = animation.bake(sc, a)
    assert not any("gone" in w for w in info["warnings"]), info["warnings"]
    A, B = item(ka), item(kb)
    check_every_frame(sc, a, A)
    check_every_frame(sc, a, B)
    # the same, worked out by hand to the frame (markers: 1.0 s → 26, 2.0 → 51, 2.5 → 63, 3.0 → 76)
    assert shown_by_curves(A, sc, 13) == (core.VIDEO, 12)        # the disabled Off at 0.5 s does nothing
    assert shown_by_curves(A, sc, 25) == (core.VIDEO, 24)
    assert shown_by_curves(A, sc, 26) == (core.VIDEO, 25)        # paused
    assert shown_by_curves(A, sc, 50) == (core.VIDEO, 25)
    assert shown_by_curves(A, sc, 60) == (core.VIDEO, 34)        # went on at 51
    assert shown_by_curves(A, sc, 80) == (core.VIDEO, 154)       # play from 6 s at 76
    assert shown_by_curves(B, sc, 1) == (core.VIDEO, 50)         # the step at 0.0 s wins over the Off start
    assert shown_by_curves(B, sc, 25) == (core.VIDEO, 74)
    assert shown_by_curves(B, sc, 26) == (core.VIDEO, 100)
    assert shown_by_curves(B, sc, 62) == (core.VIDEO, 136)
    assert shown_by_curves(B, sc, 63)[0] == core.STANDBY
    assert shown_by_curves(B, sc, 76) == (core.VIDEO, 137)       # go on from where it stood at 63
    assert shown_by_curves(B, sc, 90) == (core.VIDEO, 151)


def test_switching_a_step_on_and_off_while_built_moves_its_screen_only():
    sc, A = fresh(start="VIDEO")
    B = second_screen(sc, start="VIDEO")
    ka, kb = A.key, B.key
    a = anim_with(sc, steps=[(1.0, "OFF", 0, 1, ka, False), (1.0, "PAUSE", 0, 1, kb)])
    animation.bake(sc, a)
    keys_b = keys_of(item(kb))
    assert shown_by_curves(item(ka), sc, 40) == (core.VIDEO, 39)
    a.blocks[0].enabled = True                                  # on: A goes off at once, B stays as it was
    assert shown_by_curves(item(ka), sc, 40)[0] == core.OFF
    assert keys_of(item(kb)) == keys_b
    a.blocks[0].enabled = False
    assert shown_by_curves(item(ka), sc, 40) == (core.VIDEO, 39)


def test_removing_a_step_while_built_leaves_the_keys_and_the_window_agreeing():
    """The window's picture (``screens.shows``) and the keys must agree (DESIGN: "the window's picture, a still render
    and the keys always agree"): remove a step with the 6 Animation list's minus while built."""
    sc, it = fresh(start="VIDEO")
    key = it.key
    a = anim_with(sc, steps=[(1.0, "PAUSE", 0, 1, key), (2.0, "OFF", 0, 1, key)])
    animation.bake(sc, a)
    a.blocks_index = 1
    assert bpy.ops.fresing.block_remove() == {"FINISHED"}
    it = item(key)
    disagree = []
    for f in (10, 30, 55, 70):
        sh = screens.shows(sc, it, f)
        got = shown_by_curves(it, sc, f)
        if sh.state != got[0] or (sh.state == core.VIDEO and sh.video_frame != got[1]):
            disagree.append((f, (sh.state, sh.video_frame), got))
    assert not disagree, f"window (state, frame) vs keys: {disagree}"
    assert shown_by_curves(it, sc, 70) == (core.VIDEO, 25)       # the Off step is gone: still paused


def test_a_step_of_an_animation_that_is_not_built_changes_nothing():
    sc, it = fresh(start="VIDEO")
    a = anim_with(sc, steps=[(1.0, "PAUSE", 0, 1, it.key)])
    b = anim_with(sc, steps=[(0.5, "OFF", 0, 1, it.key)], name="Other")
    animation.bake(sc, a)
    keys = keys_of(it)
    b.blocks[0].scr_do = "STANDBY"
    b.blocks[0].start = 0.2
    b.blocks[0].enabled = False
    assert keys_of(item(it.key)) == keys


# ------------------------------------------------------------------------------------------------------ 5. and more
def test_renaming_a_screen_while_built_keeps_its_keys():
    sc, it = fresh(start="STANDBY")
    key = it.key
    a = anim_with(sc, steps=[(1.0, "PLAY", 2.0, 1.0, key), (2.0, "PAUSE", 0, 1, key)])
    animation.bake(sc, a)
    keys = keys_of(it)
    it.name = "HMI right"
    assert animation.block_label(a.blocks[1], sc) == "HMI right: pause"
    assert keys_of(item(key)) == keys
    animation.bake(sc, a)
    assert keys_of(item(key)) == keys
    assert any(m.name == "▸ HMI right: pause" and m.frame == 51 for m in sc.timeline_markers)
    check_every_frame(sc, a, item(key))


def test_a_step_without_a_screen_is_said_and_moves_nothing():
    sc, it = fresh(start="VIDEO")
    a = anim_with(sc, steps=[(1.0, "OFF", 0, 1, ""), (1.5, "PLAY", 3.0, 1.0, "")])
    assert animation.block_label(a.blocks[0], sc) == "Screen ?: off"
    info = animation.bake(sc, a)
    assert sum("Pick a screen" in w for w in info["warnings"]) == 2, info["warnings"]
    for f in range(1, sc.frame_end + 1):
        assert shown_by_curves(it, sc, f) == (core.VIDEO, f - 1), f


@pytest.mark.parametrize("fps", ["24", "30", "50", "60"])
def test_other_frame_rates_change_on_the_markers_frames(fps):
    """Times whose frames fall on a half (Python's round goes to even) at every frame rate."""
    sc, it = fresh(start="STANDBY")
    k = it.key
    a = anim_with(sc, fps=fps, steps=[(0.1875, "PLAY", 1.0, 1.0, k), (0.625, "PAUSE", 0, 1, k),
                                      (1.0625, "GO_ON", 0, 1, k), (1.25, "OFF", 0, 1, k),
                                      (1.75, "PLAY", 0.0, 2.0, k), (2.15, "STANDBY", 0, 1, k)])
    animation.bake(sc, a)
    assert sc.render.fps == int(fps)
    check_every_frame(sc, a, it, tol=1)          # (film and video rates differ: within one video frame between steps)


def test_a_first_frame_other_than_1_keeps_the_steps_on_their_markers():
    """Build puts the film on frame 1; the owner moves the first frame to 5 afterwards (0579b's KEYS_STAMP handler
    writes the screens' keys again). The markers and every other key stay where Build put them, so the screen's step
    must still change on its marker's frame."""
    sc, it = fresh(start="VIDEO")
    a = anim_with(sc, steps=[(1.0, "OFF", 0, 1, it.key), (2.0, "PLAY", 0.0, 1.0, it.key)])
    animation.bake(sc, a)
    assert shown_by_curves(it, sc, 25)[0] == core.VIDEO and shown_by_curves(it, sc, 26)[0] == core.OFF
    sc.frame_start = 5
    screens._keep_up(sc)
    it = item(it.key)
    assert [m.frame for m in sc.timeline_markers if m.name.startswith("▸ ")] == [26, 51]
    got = [shown_by_curves(it, sc, f)[0] for f in (25, 26, 50, 51)]
    assert got == [core.VIDEO, core.OFF, core.OFF, core.VIDEO], got


@pytest.mark.parametrize("loop", [True, False])
def test_play_from_past_the_videos_end(loop):
    sc, it = fresh(start="STANDBY")
    it.loop = loop
    a = anim_with(sc, steps=[(1.0, "PLAY", 13.0, 1.0, it.key)])     # the video is 12 s long
    info = animation.bake(sc, a)
    words = "starts again" if loop else "stays on its last frame"
    assert any("only 0:12 long" in w and words in w for w in info["warnings"]), info["warnings"]
    check_every_frame(sc, a, it)
    want = 25 + 10 if loop else 299
    assert shown_by_curves(it, sc, 36) == (core.VIDEO, want)


@pytest.mark.parametrize("speed", [0.25, 4.0])
def test_slow_and_fast_speeds(speed):
    sc, it = fresh(start="STANDBY")
    it.loop = False
    k = it.key
    a = anim_with(sc, steps=[(0.4, "PLAY", 2.0, speed, k), (1.0, "PAUSE", 0, 1, k), (1.6, "GO_ON", 0, 1, k),
                             (2.2, "PLAY", 1.0, 1.0, k)])
    animation.bake(sc, a)
    check_every_frame(sc, a, it, tol=1)
    # by hand: played 0.6 s at the speed, held, goes on from the same frame at 1.6 s
    assert shown_by_curves(it, sc, 30) == (core.VIDEO, int(np.floor((2.0 + 0.6 * speed) * 25 + 1e-6)))
    assert shown_by_curves(it, sc, 41) == (core.VIDEO, int(np.floor((2.0 + 0.6 * speed) * 25 + 1e-6)))
    assert shown_by_curves(it, sc, 56 + 10) == (core.VIDEO, 25 + 10)


def test_a_live_change_of_speed_and_of_the_rows_start_keeps_the_steps():
    sc, it = fresh(start="STANDBY")
    key = it.key
    a = anim_with(sc, steps=[(1.0, "PLAY", 0.0, 1.0, key), (3.0, "OFF", 0, 1, key)])
    animation.bake(sc, a)
    a.blocks[0].scr_speed = 2.0
    assert shown_by_curves(item(key), sc, 36) == (core.VIDEO, 20)
    item(key).start = "VIDEO"                                   # the row's start: its keys again – with the steps
    it = item(key)
    assert shown_by_curves(it, sc, 10) == (core.VIDEO, 9)
    assert shown_by_curves(it, sc, 36) == (core.VIDEO, 20)
    assert shown_by_curves(it, sc, 80)[0] == core.OFF
    check_every_frame(sc, a, it, tol=1, named=False)          # (Build's marker keeps the label it had at Build)


# ------------------------------------------------------------------------------------- a render past the video's end
def look(sc, it):
    (ob,) = screens.objects_of(it)
    co = np.array([ob.matrix_world @ v.co for v in ob.data.vertices])[:4]
    mid = co.mean(axis=0)
    cam = bpy.data.objects.new("look", bpy.data.cameras.new("look"))
    sc.collection.objects.link(cam)
    cam.data.type, cam.data.ortho_scale = "ORTHO", float(np.ptp(co[:, 0]))
    cam.location = (mid[0], mid[1], mid[2] + 1.0)
    sc.camera = cam
    r = sc.render
    r.engine = "CYCLES"
    sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.device = 1, False, "CPU"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 320, 180, 100
    sc.view_settings.view_transform = "Standard"
    sc.world = sc.world or bpy.data.worlds.new("w")
    sc.world.color = (0, 0, 0)


def rendered_code(sc, f, path):
    sc.frame_set(f)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(path, check_existing=False)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    bpy.data.images.remove(img)
    return read_code(px.reshape(h, w, 4)[::-1, :, :3])


@pytest.mark.parametrize("loop, at, frm, frame, want", [
    (True, 1.0, 13.0, 36, 35),      # Play from 13 s of a 12 s video: it starts again – 13 s + 10 frames = frame 35
    (False, 1.0, 13.0, 36, 299),    # no loop: its last frame
    (True, 0.0, 10.0, 76, 25),      # Play from 10 s at the start; 3 s later it has run over the end: frame 25
])
def test_a_render_past_the_videos_end_shows_the_frame_by_hand(loop, at, frm, frame, want, tmp_path):
    """Cycles read-back of the frame code: what Blender really shows past the video's end."""
    sc, it = fresh(start="STANDBY")
    it.loop = loop
    it.brightness = 0.4
    a = anim_with(sc, steps=[(at, "PLAY", frm, 1.0, it.key)])
    a.tail = 3.0               # (worker: frame 76 inside the film – past the film's end a loop holds its last frame)
    look(sc, it)
    animation.bake(sc, a)
    assert shown_by_curves(it, sc, frame) == (core.VIDEO, want)      # (the curves, read as the author's test does)
    assert rendered_code(sc, frame, str(tmp_path / f"f{frame}.png")) == want

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "undo":
        _undo_child(sys.argv[2])
