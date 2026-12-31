"""Task 0928: "Load above the ground" and every other number of the lifting plan say the same with Load swings on None, Calm and
Lively – with a winch that works at sea (the rope of the still load) and over the load of another crane (where that hangs still).
The two cases of ``tasks/0803b/REVIEW-2nd.md``, and plans made at random (``still_scenes``; the hundred: run that file)."""

from __future__ import annotations

import os

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

from mathutils import Vector  # noqa: E402

import sea_winch_scenes as W  # noqa: E402
import still_scenes as P  # noqa: E402
import swing_scenes as S  # noqa: E402
import test_lifting_rigging as R  # noqa: E402

from fresing_render.blender import animation, lifting, lifting_landing, lifting_path as LP, lifting_rig as RG, logic  # noqa: E402
from fresing_render.blender import swing, winch_sea  # noqa: E402

registered = R.registered


def ground(sc, ld):
    """(how far above what is under it, its red row) of the live row, looked at afresh."""
    LP.forget()
    row = LP.ground_row(sc, ld, force=True)
    return RG.ground_gap(sc, ld)["gap"], row


def built(sc, a, crane, style, frame):
    crane().load_swing = style
    animation.bake(sc, a)
    sc.frame_set(frame)


# ---------------------------------------------------------------------------------------------------------------------
# the review's two cases

@pytest.fixture(scope="module")
def at_sea(registered):
    """The pedestal crane's box on an active winch in the waves, a plate under it at frame 24."""
    from fresing_render.blender import deck_example as DE
    sc = W.on_deck()
    DE.set_to(sc, W.crane(sc), Hoist=1400.0)
    P.on_hook(sc, W.crane(sc))
    W.mode(sc, "ACTIVE")
    return sc, W.film(sc, 6.0, [(W.P, "Slew", 0.8, 2.0, 25.0)])


def test_an_active_winch_at_sea_does_not_hide_the_red_row(at_sea):
    sc, a = at_sea
    built(sc, a, lambda: W.crane(sc), "NONE", 24)
    ld = lifting.plan(sc).loads[0]
    top = LP.load_bottom(ld) + 0.0106                       # (the row is red from 10 mm on)
    P.plate(sc, "Plate", top)
    got, kept = {}, {}
    for style in ("NONE", "LIVELY", "CALM", "NONE"):
        built(sc, a, lambda: W.crane(sc), style, 24)
        ld = lifting.plan(sc).loads[0]
        gap, row = ground(sc, ld)
        assert row is not None and row.status == "red", (style, gap)
        got.setdefault(style, []).append(gap)
        kept[style] = "fr_sea_still" in W.hoist(sc).motion
    print(got)
    assert got["NONE"][0] == pytest.approx(-0.0106, abs=1e-4)
    assert all(abs(g - got["NONE"][0]) < 1e-4 for v in got.values() for g in v)
    assert kept == {"NONE": False, "LIVELY": True, "CALM": True}


def test_the_still_places_at_sea_are_those_of_the_film_without_a_swing(at_sea):
    """Every part on the hook, at whole frames and between two: ``still`` and ``Still`` against the film built with None. Stop
    leaves nothing behind."""
    sc, a = at_sea
    frames = [(1, 0.0), (17, 0.5), (24, 0.0), (60, 0.0), (101, 0.25), (sc.frame_end, 0.0)]

    def obs():
        ld = lifting.plan(sc).loads[0]
        return lifting.load_parts(ld) + [ld.hang] + [r.obj for r in ld.rig_objects if r.obj is not None]
    true, most = {}, 0.0
    for style in ("NONE", "LIVELY"):
        built(sc, a, lambda: W.crane(sc), style, 1)
        for f, sub in frames:
            sc.frame_set(f, subframe=sub)
            many = swing.Still(sc)
            for o in obs():
                if style == "NONE":
                    true[f, o.name] = np.array(logic.world(o))
                else:
                    t = true[f, o.name]
                    assert np.abs(many(o) - t).max() < 1e-4 and np.abs(swing.still(o) - t).max() < 1e-4, (f, o.name)
                    most = max(most, np.abs(np.array(logic.world(o)) - t).max())
    assert most > 0.05
    motion = W.hoist(sc).motion.name
    # inside ``straight`` the winch stands still too: nothing is taken off twice
    with swing.straight(sc):
        assert winch_sea.still_off(sc, bpy.data.objects[motion]) is None
        o = obs()[0]
        assert np.abs(swing.still(o) - np.array(logic.world(o))).max() < 1e-5
    animation.clear_keys(sc, forget=True)
    assert winch_sea.STILL not in bpy.data.objects[motion] and swing.shown_off(sc) == ()


@pytest.fixture(scope="module")
def two(registered):
    """The first AT-40 lifts its crate past a box that hangs on a second one."""
    sc = W.new()
    c, ld, a, _h = S.mobile(sc, "NONE")
    c2 = lifting.place(bpy.context, os.path.join(lifting.LL.BUILTIN_DIR, "AT-40"), (-14.0, 17.0, 0.0), 0.0)
    lifting.apply_pose(sc, c2, "Set up")
    lifting._update()
    got = lifting.hook_to(sc, c2, (-5.6, 8.6, 8.0))
    assert got.ok, got.reason
    lifting._update()
    box = P.on_hook(sc, c2, (0.6, 0.6, 1.0), 1.0, name="Other").name
    return sc, a, box


def test_another_cranes_load_counts_where_it_hangs_still(two):
    """The box's lowest corner over the crate's top: 10 cm clear with the crate hanging still, inside it where the film shows
    the crate swung out."""
    sc, a, box = two
    plan = lifting.plan(sc)
    built(sc, a, lambda: plan.cranes[0], "LIVELY", 1)
    n, shown = sc.frame_end, {}
    for f in range(130, n + 1, 4):
        sc.frame_set(f)
        shown[f] = np.linalg.norm(RG.to_still(plan.loads[0])[:2, 3])
    frame = max(shown, key=shown.get)
    assert shown[frame] > 0.2
    # the box goes over the corner of the still crate that the swing lifts the most, its bottom 10 cm over it
    sc.frame_set(frame)
    crate, other = plan.loads[0], next(x for x in plan.loads if x.name == box)
    K = RG.to_still(crate)
    V = RG.load_points(crate)
    still = V @ K[:3, :3].T + K[:3, 3]
    tops = {"still": still[:, 2].max(), "shown": V[:, 2].max()}
    me = lifting.load_parts(other)[0].data
    Q = RG.load_points(other)
    # (no crane is moved: the box's own mesh is, so its hang and its crane's film stay as they are)
    top = np.flatnonzero(still[:, 2] > tops["still"] - 0.05)
    at = still[top[np.argmax(V[top, 2])]]
    at = at + (still[top].mean(axis=0) - at) * 0.45
    middle = Q.mean(axis=0)
    Wi = np.linalg.inv(np.array(logic.world(lifting.load_parts(other)[0]))[:3, :3])
    go = np.array([at[0] - middle[0], at[1] - middle[1], tops["still"] + 0.1 - Q[:, 2].min()])
    for v in me.vertices:
        v.co += Vector(Wi @ go)
    me.update()
    W.update()
    got = {}
    for style in ("NONE", "LIVELY", "CALM"):
        built(sc, a, lambda: plan.cranes[0], style, frame)
        other = next(x for x in plan.loads if x.name == box)
        got[style], row = ground(sc, other)
        assert row is None, (style, row and row.words)
        words = RG.ground_gap(sc, other)["what"]
        assert "Crate" in words, (style, words)
    print(got, tops)
    assert abs(got["NONE"] - 0.1) < 0.02
    assert all(abs(g - got["NONE"]) < P.SAME for g in got.values()), got
    # as the picture shows it the crate is somewhere else (what the row said before)
    built(sc, a, lambda: plan.cranes[0], "LIVELY", frame)
    other = next(x for x in plan.loads if x.name == box)
    ign = RG.ignored(sc, other)
    was = RG.ground_gap(sc, other, base=(RG.load_points(other, rest=True), ign, []))["gap"]
    assert abs(was - got["NONE"]) > 0.01, was
    # a hidden one is not looked at, and the live row follows the crate although its own load stands still
    assert LP.live_rows(sc, plan.cranes[1], other, force=True)
    key = LP._ground_key(sc, other)
    sc.frame_set(1)
    assert LP._ground_key(sc, other) != key
    sc.frame_set(frame)
    lifting.load_parts(plan.loads[0])[0].hide_viewport = True
    W.update()
    assert "Crate" not in RG.ground_gap(sc, other)["what"]
    lifting.load_parts(plan.loads[0])[0].hide_viewport = False
    W.update()


def test_nothing_is_read_in_a_film_without_a_swing(two, monkeypatch):
    """What the live row costs where nothing swings: no pass over the scene for the other hooks, none again while it looks."""
    sc, a, box = two
    plan = lifting.plan(sc)
    calls = []
    real = swing._hangs_on
    for style, passes in (("NONE", 0), ("LIVELY", 1)):
        built(sc, a, lambda: plan.cranes[0], style, 1)
        other = next(x for x in plan.loads if x.name == box)
        plan.cranes[1].load_swing = "NONE"
        LP.forget()
        monkeypatch.setattr(swing, "_hangs_on", lambda s: calls.append(1) or real(s))
        calls.clear()
        for f in range(100, 200, 10):
            sc.frame_set(f)
            LP.ground_row(sc, other)
        assert len(calls) == passes, style
        monkeypatch.setattr(swing, "_hangs_on", real)
    assert not lifting_landing.standing(plan.loads[0])


def test_a_load_that_only_swings_is_no_machine_that_moves(registered):
    """The clearance row's "not looked at" at sea: the other crane stands still on the ship, only its load swings."""
    r = {}
    from fresing_render.blender import deck_example as DE
    sc = W.on_deck()
    DE.set_to(sc, W.crane(sc), Hoist=1400.0)
    for n in (W.P, W.A):
        P.on_hook(sc, W.crane(sc, n), name="Load " + n[5:9])
    a = W.film(sc, 3.0, [(W.P, "Slew", 0.5, 1.5, 20.0)])
    for style in ("NONE", "LIVELY"):
        for n in (W.P, W.A):
            W.crane(sc, n).load_swing = style
        animation.bake(sc, a)
        sc.frame_set(30)
        lifting.forget()
        LP.forget()
        c = W.crane(sc)
        ld = next(x for x in lifting.plan(sc).loads if x.hung_on == c.name)
        r[style] = next(x for x in LP.live_rows(sc, c, ld, force=True) if x.id == "CLR").words
    assert swing.WAS in W.hoist(sc, W.A).frame and "in the film" not in r["LIVELY"]
    assert not P.differ(r["NONE"], r["LIVELY"]), r


# ---------------------------------------------------------------------------------------------------------------------
# plans made at random

@pytest.mark.parametrize("seed", [1, 4, 11])
def test_a_random_plan_says_the_same_with_every_swing(registered, seed):
    sc, a = P.plan(seed)
    got, most = P.compare(sc, a, looks=9)
    assert most > 0.05                                      # (something did swing)
    assert not got, got[:3]
