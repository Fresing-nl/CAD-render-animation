"""Task 0858d in Blender: the winch of a crane on the app's own work vessel – the numbers of study 0616, Off is the film of
before, what the view and a built film show against the sums, the drum, what a mode needs, and what stores a place."""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
import sea_winch_scenes as W  # noqa: E402
from fresing_render.core import lifting_sea as core, lifting_ship as K  # noqa: E402

TIP = np.array([18.0, 22.0, 18.96])                       # study 0616: its boom head on its invented vessel, 95 m x 22 m


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


@pytest.fixture
def LS():
    from fresing_render.blender import lifting_sea
    return lifting_sea


def swing(v):
    return float(np.ptp(v)) / 2.0


# ---- the study's numbers ---------------------------------------------------------------------------------------------

def test_the_studys_numbers_come_back(LS):
    """The study's ship, sea, boom head and winch in the app: within 2 %."""
    from fresing_render.blender import vessel_motion as VM
    sc = W.on_deck()
    v = VM.settings(sc)
    v.auto_size, v.length, v.beam, v.heading, v.strength = False, 95.0, 22.0, "BOW", 100.0
    c, j = W.crane(sc), W.hoist(sc)
    c.winch.modes = {"passive", "active", "tension"}
    c.winch.unit_stroke, c.winch.unit_period = 5.0, 30.0
    tip, hook, _axis = LS._pose(sc, j)
    st = VM.core_settings(sc)
    pivot = np.array(VM.pivot(sc))
    # her place in the waves is the study's (its ship lies in the middle of its sea), the crane is put where its head is
    from fresing_render.core import sea, vessel_motion as MV
    st = MV.Settings(state="ROUGH", heading="BOW", strength=1.0, length=95.0, beam=22.0)
    mo = MV.motion(st, MV.waves_from_tuples(sea.of_state("ROUGH")))
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(VM, "motion", lambda scene: mo)
        by = pivot + TIP - tip
        got = {m: LS._work(sc, c, j, tip + by, hook + by, 25, False, mode=m)["numbers"] for m in ("PASSIVE", "ACTIVE")}
        low = LS._work(sc, c, j, tip + by, hook + by, 25, False, mode="OFF")["numbers"]
    print(low, got)
    assert low.tip == pytest.approx(2.17, rel=0.02) and low.hook == pytest.approx(low.tip)
    assert got["ACTIVE"].taken == pytest.approx(0.933, rel=0.02) and got["ACTIVE"].at_limit == 0.0
    assert got["PASSIVE"].taken == pytest.approx(0.822, rel=0.02) and got["PASSIVE"].at_limit == 0.0
    assert "±2.1" in core.words(got["ACTIVE"], K.ACTIVE)


# ---- Off, and the view -----------------------------------------------------------------------------------------------

def test_off_is_the_film_of_before_and_leaves_nothing(LS):
    from fresing_render.blender import animation
    sc = W.on_deck()
    a = W.film(sc, 5.0, [(W.P, "Hoist", 1.0, 2.0, 5000.0), (W.P, "Slew", 1.0, 3.0, 40.0)])
    with pytest.MonkeyPatch.context() as mp:                      # a Build without this module
        mp.setattr(LS, "bake", lambda scene, frames: [])
        mp.setattr(LS, "again", lambda scene, frames: None)
        mp.setattr(LS, "after_clear", lambda scene: None)
        W.bake(sc, a)
        before = W.keys(sc), W.look(sc)
    animation.clear_keys(sc, forget=True)
    live = W.keys(sc)
    W.bake(sc, a)
    off = W.keys(sc), W.look(sc)
    assert before[0] == off[0] and all(np.array_equal(x, y) for x, y in zip(before[1], off[1]))
    W.mode(sc, "ACTIVE")
    W.bake(sc, a)
    assert W.keys(sc) != off[0]
    W.mode(sc, "OFF")
    W.bake(sc, a)
    back = W.keys(sc), W.look(sc)
    assert back[0] == off[0] and all(np.array_equal(x, y) for x, y in zip(back[1], off[1]))
    animation.clear_keys(sc, forget=True)
    W.update()
    assert W.keys(sc) == live
    assert not [k for k in W.hoist(sc).motion.keys() if k.startswith("fr_sea")]


@pytest.mark.parametrize("m", ["PASSIVE", "ACTIVE"])
def test_the_view_shows_the_sums(LS, m):
    """While posing: the drawn hook stands off its height by what the winch leaves, at every frame, also after a new pose."""
    sc = W.on_deck()
    off = W.look(sc)
    W.mode(sc, m)
    for _round in range(2):
        hook, tip, root = W.look(sc)
        c, j = W.crane(sc), W.hoist(sc)
        t, h, _a = LS._pose(sc, j)
        r = LS._work(sc, c, j, t, h, sc.frame_end, False)
        want = h[2] + r["left"][np.arange(1, sc.frame_end + 1, 5)]
        assert np.abs(hook[:, 2] - want).max() < 0.002
        assert swing(hook[:, 2]) < 0.45 * swing(tip[:, 2])
        assert np.allclose(root, off[2], atol=1e-6)                       # the crane itself moves as before
        from fresing_render.blender import deck_example as DE
        DE.set_to(sc, c, Slew=60.0, Hoist=5000.0)
    from fresing_render.blender import joints
    assert joints.get_value(W.hoist(sc)) == pytest.approx(5.0, abs=1e-6)  # the user's hoist stays his


def test_calm_or_still_there_is_nothing_to_hold(LS):
    from fresing_render.blender import vessel_motion as VM
    sc = W.on_deck()
    W.mode(sc, "ACTIVE")
    assert LS.is_on(W.hoist(sc).motion)
    VM.settings(sc).enabled = False
    VM.changed(sc)
    W.update()
    LS.sync(sc)
    assert not LS.is_on(W.hoist(sc).motion) and "Vessel motion" in LS.line(sc, W.crane(sc))[0]
    VM.settings(sc).enabled = True
    VM.changed(sc)
    W.update()
    LS.sync(sc)
    assert LS.is_on(W.hoist(sc).motion)


# ---- a built film ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("swings", [False, True])
def test_a_film_with_moves(LS, swings):
    """The crane hoists and slews: the hook follows the user's own move, the ship's motion taken off as the sums say; no jump at
    either end; with the load's swing on the two work together."""
    sc = W.on_deck()
    a = W.film(sc, 6.0, [(W.P, "Hoist", 1.0, 3.0, 4000.0), (W.P, "Slew", 1.0, 3.0, 30.0)])
    W.hoist(sc).swing = "LIVELY" if swings else "NONE"
    from fresing_render.blender import vessel_motion as VM
    VM.settings(sc).enabled = False
    VM.changed(sc)
    W.bake(sc, a)
    still, _t, _r = W.look(sc, step=1)
    VM.settings(sc).enabled = True
    VM.changed(sc)
    W.bake(sc, a)
    off, tip, _r = W.look(sc, step=1)
    W.mode(sc, "ACTIVE")
    out = W.bake(sc, a)
    assert not [w for w in out["warnings"] if "Winch at sea" in w], out["warnings"]
    hook, _t, _r = W.look(sc, step=1)
    r = LS.LAST[0]
    miss = hook[:, 2] - still[:, 2] - r["left"][1:len(hook) + 1]
    print("hook off", swing(off[:, 2] - still[:, 2]), "with", swing(hook[:, 2] - still[:, 2]), "against the sums", np.abs(miss).max())
    assert swing(hook[:, 2] - still[:, 2]) < 0.35 * swing(off[:, 2] - still[:, 2])
    assert np.abs(miss).max() < (0.03 if swings else 0.002)
    v = np.diff(hook[:, 2]) * sc.render.fps
    assert abs(v[0] - v[1]) < 0.15 and abs(v[-1] - v[-2]) < 0.15 and np.abs(np.diff(v)).max() < 0.4
    # frame 0 and one after the end are there too: no jump into or out of the film
    for f, near in ((0, 0), (sc.frame_end + 1, -1)):
        sc.frame_set(f)
        assert abs(W.hoist(sc).motion.matrix_world.translation.z - hook[near, 2]) < 0.1


def test_the_numbers_of_the_film_and_build_again(LS):
    from fresing_render.blender import animation
    sc = W.on_deck()
    a = W.film(sc, 4.0)
    W.mode(sc, "ACTIVE")
    W.bake(sc, a)
    text, bad = LS.line(sc, W.crane(sc))
    assert "in this film" in text and not bad
    assert sc.fresing.anim_baked and not sc.get(animation.STALE)
    n = LS.STATS["worked"]
    sc.frame_set(20)
    W.update()
    assert LS.STATS["worked"] == n                                        # nothing is worked out while it plays
    W.mode(sc, "PASSIVE")
    assert sc.get(animation.STALE)
    W.bake(sc, a)
    assert not sc.get(animation.STALE)
    animation.clear_keys(sc, forget=True)
    W.update()
    assert LS.is_on(W.hoist(sc).motion) and LS.BUILT not in W.hoist(sc).motion   # the view follows again


def test_a_slow_winch_is_seen(LS):
    sc = W.on_deck()
    W.mode(sc, "ACTIVE")
    c, j = W.crane(sc), W.hoist(sc)
    good = LS._work(sc, c, j, *LS._pose(sc, j)[:2], 50, False)["numbers"]
    c.winch.speed = 0.3
    n = LS._work(sc, c, j, *LS._pose(sc, j)[:2], 50, False)["numbers"]
    assert n.hook > 2.0 * good.hook and n.at_limit > 0.2 and "at its limit" in core.words(n, K.ACTIVE)


def test_a_winch_held_back_by_its_acceleration_says_so():
    """A winch fast enough but too slow in speeding up: it lags, the hook moves as much as with Off – in words (found in the
    real app: "±1.40 m, the winch is at its limit 14 % of the time" for one that is at it nearly always)."""
    import numpy as np
    t = np.arange(0.0, 700.0, 0.04)
    u = 1.07 * np.sin(2.0 * np.pi * t / 7.0)
    start = 2500
    left, at = core.hold(K.ACTIVE, u, 0.04, K.Winch(speed=4.0, accel=0.8, delay=0.15, falls=2), K.Unit(), start)
    n = core.numbers(u, left, at, start)
    assert at > 0.7 and "too slow for this sea" in core.words(n, K.ACTIVE)
    left, at = core.hold(K.ACTIVE, u, 0.04, K.Winch(speed=4.0, accel=3.0, delay=0.1, falls=2), K.Unit(), start)
    n = core.numbers(u, left, at, start)
    assert at == 0.0 and "too slow" not in core.words(n, K.ACTIVE) and "keeps below its limit" in core.words(n, K.ACTIVE)


# ---- what a mode needs -----------------------------------------------------------------------------------------------

def test_what_is_missing_is_said_by_name(LS):
    sc = W.on_deck(strong=False)
    a, p = W.crane(sc, W.A), W.crane(sc)
    assert "reaction time" in LS.refusal(sc, a, "ACTIVE") and "not ticked" in LS.refusal(sc, a, "PASSIVE")
    with pytest.raises(ValueError, match="reaction time"):
        LS.set_mode(sc, a, "ACTIVE")
    assert a.sea_mode == "OFF"
    p.winch.unit_period = 0.0
    assert "own period" in LS.refusal(sc, p, "PASSIVE")
    p.winch.modes = {"passive", "active", "tension"}
    assert "deck" in LS.refusal(sc, p, "TENSION")
    # a number taken out later: the mode stays picked, does nothing and says why
    LS.set_mode(sc, p, "ACTIVE")
    p.winch.delay_known = False
    W.update()
    assert not LS.is_on(W.hoist(sc).motion) and "reaction time" in LS.state(sc, p)
    film = W.film(sc, 2.0)
    out = W.bake(sc, film)
    assert any("reaction time" in w for w in out["warnings"])


def test_the_load_outside_the_passive_units_range(LS):
    u = K.Unit(5.0, 30.0, 500.0, 8000.0)
    assert core.outside(u, 4000.0) == "" and "made for" in core.outside(u, 9000.0) and "made for" in core.outside(u, 100.0)
    assert core.outside(K.Unit(5.0, 30.0, None, None), 9e9) == ""


# ---- the drum --------------------------------------------------------------------------------------------------------

def _drum(sc, name):
    from fresing_render.blender import joints, lifting, lifting_rope
    return joints.find(sc, lifting.prefix(W.crane(sc, name)) + lifting_rope.DRUM_JOINT)


@pytest.mark.parametrize("name", [W.A, W.P])
def test_the_cranes_own_drum_turns_with_all_the_rope(LS, name):
    """The part of the crane's model turns; by the rope paid out times the falls over its radius – the hoist's, the A-frame's
    payout and the winch's at sea."""
    from fresing_render.blender import deck_example as DE, joints, lifting, lifting_rope as LR
    sc = W.on_deck(strong=False)
    j = _drum(sc, name)
    part = joints.members(j)
    assert len(part) == 1 and "DRUM" in part[0].name
    c = W.crane(sc, name)
    if name == W.A:
        c.winch.delay_known, c.winch.delay = True, 0.1
        pay = joints.find(sc, lifting.prefix(c) + "Winch payout")
    table = np.array(j.motion[joints.TABLE], float).reshape(-1, 2)

    def angle():
        return float(j.motion.rotation_euler.z)

    def rope(h):
        s = joints.get_value(h) + float(h.motion.delta_location.z)
        return s + (float(pay.motion.location.z) if name == W.A else 0.0)
    h = W.hoist(sc, name)
    seen = []
    if name == W.A:
        for tilt in (-20.0, 40.0):
            DE.set_to(sc, c, Tilt=tilt)
            seen.append((rope(h), angle()))
        assert abs(seen[0][1] - seen[1][1]) > 0.5                          # the payout alone turns it
    W.mode(sc, "ACTIVE", name)
    for f in range(1, 100, 9):
        sc.frame_set(f)
        seen.append((rope(h), angle()))
    seen = np.array(seen)
    first = (table[1, 1] - table[0, 1]) / (table[1, 0] - table[0, 0])         # (taken in past the hoist's 0: it turns on)
    want = np.where(seen[:, 0] < table[0, 0], table[0, 1] + first * (seen[:, 0] - table[0, 0]),
                    np.interp(seen[:, 0], table[:, 0], table[:, 1]))
    assert np.ptp(seen[:, 1]) > 1.0 and np.abs(seen[:, 1] - want).max() < 0.002
    W.mode(sc, "OFF", name)
    sc.frame_set(40)
    k = angle()
    sc.frame_set(80)
    assert angle() == k
    root = c.root
    LR.unreeve(sc, W.crane(sc, name))
    W.update()
    assert part[0].name in sc.objects and root in {p for p in LS._chain(part[0])}


# ---- what stores a place ---------------------------------------------------------------------------------------------

def test_what_measures_the_crane_sees_it_without_the_waves(LS):
    from fresing_render.blender import joints, vessel_motion as VM
    sc = W.on_deck()
    j = W.hoist(sc)
    with VM.at_rest(sc):
        still = np.array(j.motion.matrix_world)
    W.mode(sc, "ACTIVE")
    sc.frame_set(31)
    moved = float(j.motion.delta_location.z)
    assert abs(moved) > 0.05
    with VM.at_rest(sc):
        with LS.slack(sc):
            assert np.allclose(np.array(j.motion.matrix_world), still, atol=1e-6)
    assert float(j.motion.delta_location.z) == pytest.approx(moved, abs=1e-6)
    with joints.cad_pose(sc):
        assert float(j.motion.delta_location.z) == 0.0
    W.update()
    assert float(W.hoist(sc).motion.delta_location.z) == pytest.approx(moved, abs=1e-6)


def test_it_plays_with_scripts_off_and_in_a_saved_file(LS, tmp_path):
    sc = W.on_deck()
    W.mode(sc, "ACTIVE")
    fc = LS._curve(W.hoist(sc).motion)
    assert fc.driver.is_simple_expression
    want, _t, _r = W.look(sc)
    p = str(tmp_path / "w.blend")
    bpy.ops.wm.save_as_mainfile(filepath=p)
    bpy.ops.wm.open_mainfile(filepath=p)
    sc = bpy.context.scene
    n = LS.STATS["worked"]
    got, _t, _r = W.look(sc)
    assert np.allclose(got, want, atol=1e-5) and W.crane(sc).sea_mode == "ACTIVE" and LS.STATS["worked"] == n
