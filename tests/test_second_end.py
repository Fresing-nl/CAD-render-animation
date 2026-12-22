"""Task 0532g: the cable's second end comes off the carousel, runs through the line, is held on the quadrant, goes down
with it and is let go on the seabed – on one cable. The numbers without Blender, then the lesson's film (Blender as a
module, test_lay.step in Draft). The tests that try to break it are in ``test_second_end_checks.py``."""
import math

import numpy as np
import pytest

from fresing_render.core import catenary as C
from fresing_render.core import second_end as E


def test_trim_keeps_length_and_place():
    x = np.linspace(0.0, 10.0, 41)
    p = np.stack([x, np.sin(x), 0.0 * x], axis=1)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    tails = np.array([0.0, 0.01, 3.3, s[-1] - 0.02])
    P, S = E.trim(np.tile(p, (4, 1, 1)), np.tile(s, (4, 1)), tails)
    assert (P[0] == p).all() and (S[0] == s).all()                    # still on the spool: bit for bit
    for f in range(1, 4):
        assert abs(S[f, 0] - tails[f]) < 1e-12 and (np.diff(S[f]) > 0).all()
        drawn = np.linalg.norm(np.diff(P[f], axis=0), axis=1).sum()
        assert abs(drawn - (s[-1] - tails[f])) < 1e-9
        assert np.allclose(P[f, -1], p[-1])


def test_passed_and_pad():
    s = np.arange(11.0)[None]
    assert E.passed([2, 6], [3, 2], s, [4.0]).tolist() == [[True, False]]
    p, q = E.pad(np.stack([s, 0 * s, 0 * s], axis=2), s, 20, 5)
    assert p.shape == (1, 20, 3) and q[0, 0] == 0.0 and q[0, -1] == 10.0 and (np.diff(q[0]) > 0).all()
    assert (q[0, 5 + 2:5 + 9] == s[0, 2:9]).all()                     # the wheels' points moved by the lead alone


def test_the_hanging_piece_between_two_wheels_leaves_both_in_line():
    k = np.array([[0.0, 1.0, 0.0]])
    sp = E.span(np.array([[0.0, 0.0, 5.0]]), k, 1.0, np.array([[8.0, 0.0, 2.0]]), k, 1.0, np.array([-6.0]))
    assert sp["ok"].all()
    p = E.span_points(sp, np.linspace(0.0, 1.0, 201))[0]
    assert np.allclose(p[0], sp["P1"][0], atol=1e-6) and np.allclose(p[-1], sp["P2"][0], atol=1e-6)
    assert abs(np.linalg.norm(np.diff(p, axis=0), axis=1).sum() - sp["length"][0]) < 1e-3
    for c, at, d in (((0.0, 0.0, 5.0), p[0], p[1] - p[0]), ((8.0, 0.0, 2.0), p[-1], p[-1] - p[-2])):
        out = at - np.array(c)
        assert abs(np.linalg.norm(out) - 1.0) < 1e-6                  # on the wheel …
        assert abs(out @ d) / np.linalg.norm(d) < 0.02                # … and square to its radius: no kink


def test_the_slack_of_a_hanging_cable_grows_with_its_pull():
    a = np.array([1e-6, 0.5, 5.0, 50.0, 5000.0])
    g = E.slack(a, 4.0)
    assert (np.diff(g) > 0.0).all() and abs(g[0] + 4.0) < 1e-3 and -0.1 < g[-1] <= 0.0
    # the ground covered less the length hanging, of today's own catenary
    assert np.allclose(E.slack(a[1:], 4.0), C.span(a[1:], 4.0) - C.suspended(a[1:], 4.0), atol=1e-9)


# ---------------------------------------------------------------------------
# the lesson's film
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def film(tmp_path_factory):
    bpy = pytest.importorskip("bpy")
    import addon_utils

    import fresing_render
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles", default_set=True)
    fresing_render.register()
    from fresing_render.blender import lesson, paths
    from fresing_render.blender.lessons import second_end as L
    real = lesson.lessons_folder
    folder = str(tmp_path_factory.mktemp("lessons"))
    lesson.lessons_folder = lambda: folder
    sc = lesson.new_project("second_end")
    for st in lesson.LESSONS["second_end"].steps[:-1]:
        if not lesson.is_done(sc, st):
            lesson.do(sc, st)
        if st.title.startswith("A quadrant"):
            groove = tuple(L.part(sc, "QUADRANT").matrix_world.inverted() @ L.click(sc)[1])
    got, was = {}, paths._draw

    def draw(scene, item, rel, first, ref=None):
        out = was(scene, item, rel, first, ref)
        if first is not None:
            got["r"] = paths._STATE["drawn"][item.name][2]
        return out
    paths._draw = draw
    try:
        assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    finally:
        paths._draw = was
    r = got["r"]
    yield {"sc": sc, "L": L, "r": r, "P": np.array(r["points"]) * r["scale"], "s": np.array(r["s"]) * r["scale"],
           "folder": folder, "bpy": bpy, "groove": groove}
    lesson.lessons_folder = real
    fresing_render.unregister()


def frame(film, f):
    film["sc"].frame_set(f)
    film["bpy"].context.view_layer.update()


def far(a, b):
    """The farthest a point of the line b lies from the line a."""
    A, d = a[:-1], a[1:] - a[:-1]
    w = np.clip(((b[:, None] - A) * d).sum(2) / np.maximum((d * d).sum(1), 1e-18), 0, 1)
    return float(np.linalg.norm(b[:, None] - A - w[..., None] * d, axis=2).min(1).max())


def test_one_cable_with_a_path_at_every_frame_and_one_length(film):
    from fresing_render.blender import paths
    r, P, s = film["r"], film["P"], film["s"]
    assert len(film["sc"].fresing.cables) == 1 and r["ok"].all()
    length = s[:, -1] - s[:, 0]
    drawn = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(axis=1)
    off = int(np.flatnonzero(r["tail"] > 0.0)[0])
    assert (np.diff(length[:off]) > 0.0).all()                        # paid out …
    assert np.ptp(length[off:]) < 1e-3                                # … then a cable of one length, to the end
    assert np.abs(drawn - length).max() < 1e-3
    names = [c.name for c in paths._wheels(film["L"].cable(film["sc"]))]
    hang = [names[h] for h in r["sea"]["hang"]]
    assert hang[0] == "STERN CHUTE" and hang[-1] == "QUADRANT" and sum(a != b for a, b in zip(hang, hang[1:])) == 1


def test_no_jump_at_the_pick_up_the_hold_the_let_go_and_the_settling(film):
    P, L, r = film["P"], film["L"], film["r"]
    names = np.asarray(r["sea"]["hang"])
    pick = int(np.flatnonzero(np.diff(names))[0])
    held = int(round(L.PAY / L.SPEED * L.FPS))
    for name, k in (("pick-up", pick), ("hold", held), ("let go", L.LET_GO_FRAME - 1)):
        for f in range(max(k - 8, 0), k + 9):
            assert far(P[f], P[f + 1]) < 0.15, f"{name}: frame {f + 1}"
    for f in range(L.LET_GO_FRAME - 1, len(P) - 1, 2):
        assert far(P[f], P[f + 1]) < 0.15, f"settling: frame {f + 1}"
    end = np.linalg.norm(np.diff(P[L.LET_GO_FRAME - 1:, 0], axis=0), axis=1)
    assert end.max() < 0.15


def test_the_vessel_goes_on_so_the_pull_at_the_seabed_stays(film):
    from fresing_render.blender import second_end
    sc, L, sea = film["sc"], film["L"], film["r"]["sea"]
    f0, f1 = int(L.LOWER_AT * L.FPS), L.LET_GO_FRAME - 1
    kind, a = np.asarray(sea["kind"])[f0:f1], np.asarray(sea["a"])[f0:f1]
    assert (kind == C.NORMAL).all()                                   # nothing piles up, nothing is too short
    assert np.ptp(a) < 0.02 * a[0]
    y = second_end.shift_read(sc, L.cable(sc), 1, len(film["P"]))
    assert abs(y[: f0 - 5]).max() < 0.02 and 5.0 < y[f1] < 20.0
    assert np.ptp(y[f1:]) < 1e-5                                      # let go: the vessel's own steps again
    assert "short" not in L.cable(sc).problem and "piles" not in L.cable(sc).problem


def test_the_tour_check_passes_and_the_states_follow_the_metres(film):
    from fresing_render.blender.tour_sets import second_end as T
    assert "one cable" in T._check_second_end(film["sc"])


def test_the_carousel_stands_still_once_the_end_is_off(film):
    from fresing_render.blender import joints, second_end
    sc, L = film["sc"], film["L"]
    sp = sc.fresing.spools[0]
    turn = []
    off = int(L.OFF_AT / L.SPEED * L.FPS) + 1
    for f in (off - 20, off + 2, off + 100, 500):
        frame(film, f)
        turn.append(joints.get_value(joints.find(sc, sp.joint)))
    assert abs(turn[1] - turn[0]) > 0.05 and np.ptp(turn[1:]) < 1e-5
    assert second_end.metres_wound(sc, L.cable(sc)) > L.OFF_AT


def test_no_pull_is_shown_once_it_lies_on_the_seabed(film):
    from fresing_render.blender import paths_sea
    sc, L = film["sc"], film["L"]
    frame(film, L.LET_GO_FRAME - 2)
    top = paths_sea.numbers(sc, L.cable(sc)).get("top")
    assert top is not None and 0.5 < top < 20.0
    for f in range(L.LET_GO_FRAME, len(film["P"]) + 1, 7):
        frame(film, f)
        n = paths_sea.numbers(sc, L.cable(sc)).get("top")
        assert n is None or n < 3.0 * top, f"frame {f}: {n:.1f} kN"
    assert paths_sea.numbers(sc, L.cable(sc)).get("top") is None


def test_saved_and_opened_again_and_posed_by_hand_it_is_the_same(film):
    import os

    from fresing_render.blender import joints, paths
    sc, L, bpy = film["sc"], film["L"], film["bpy"]
    frames = (60, 160, 260, 350, 470)
    was, values = {}, {}
    for f in frames:
        frame(film, f)
        was[f] = np.array(paths.shape_now(sc, L.cable(sc)), dtype=float)
        values[f] = {j.name: joints.get_value(j) for j in sc.fresing.joints if not j.follows}
    path = os.path.join(film["folder"], "second end.blend")
    bpy.ops.wm.save_as_mainfile(filepath=path)
    bpy.ops.wm.open_mainfile(filepath=path)
    film["sc"] = sc = bpy.context.scene
    for f in frames:
        frame(film, f)
        assert np.abs(np.array(paths.shape_now(sc, L.cable(sc)), dtype=float) - was[f]).max() < 1e-4
    assert bpy.ops.fresing.anim_clear() == {"FINISHED"}
    sc.frame_set(1)
    for f in frames:
        for name, v in values[f].items():
            joints.set_value(joints.find(sc, name), v)
        for _ in range(3):
            bpy.context.view_layer.update()
            paths.refresh(sc)
        now = np.array(paths.shape_now(sc, L.cable(sc)), dtype=float)
        assert max(far(was[f], now), far(now, was[f])) < 1.5e-3, f


def test_the_refusals_say_what_to_do(film):
    """After the film (its animation is cleared by the test before)."""
    from mathutils import Vector

    from fresing_render.blender import paths, second_end, states
    sc, L, bpy = film["sc"], film["L"], film["bpy"]

    def said(fn, *args):
        with pytest.raises(paths.PathError) as e:
            fn(*args)
        return str(e.value)
    it = L.cable(sc)
    q = L.quadrant_index(sc)
    paths.hold(sc, it, "a")
    groove = (L.part(sc, "QUADRANT"), L.part(sc, "QUADRANT").matrix_world @ Vector(film["groove"]))
    assert "are wound on" in said(second_end.comes_off, sc, L.cable(sc), 1e6)
    assert "holds the end from" in said(second_end.comes_off, sc, L.cable(sc), L.PAY + 2.0)
    assert "in the cable's list already" in said(second_end.add_later, sc, L.cable(sc), *groove)
    second_end.unhold(sc, L.cable(sc))
    states.apply_pose(sc, L.POSE)
    bpy.context.view_layer.update()
    speed = L.cable(sc).joint
    L.pose(sc, {speed: 3.0})
    assert "still on the drum or carousel" in said(second_end.hold, sc, L.cable(sc), q)
    L.pose(sc, {speed: L.PAY - 2.0})
    assert "pay out that much more" in said(second_end.hold, sc, L.cable(sc), q)
    L.pose(sc, {speed: L.PAY + 6.0})
    assert "pay that much back in" in said(second_end.hold, sc, L.cable(sc), q)
    assert "nothing holds the end here" in second_end.loose_note(sc, L.cable(sc))
    chute = next(k for k, c in enumerate(L.cable(sc).contacts) if c.name == "STERN CHUTE")
    assert "only the last wheel before the sea" in said(second_end.hold, sc, L.cable(sc), chute)
    L.pose(sc, {speed: L.PAY, "Quadrant up": -12.0})
    assert "bring it up under the cable" in said(second_end.hold, sc, L.cable(sc), q)
    # higher than the chute: the cable lies over the quadrant and comes clear of the chute (said, still drawn)
    L.pose(sc, {speed: 3.0, "Quadrant up": 2.0})
    paths.refresh(sc)
    assert "no longer touches 'STERN CHUTE'" in L.cable(sc).problem
    top = L.part(sc, "QUADRANT").matrix_world.translation.z
    assert max(p[2] for p in paths.shape_now(sc, L.cable(sc))) > top
    second_end.comes_off(sc, L.cable(sc), None)
    assert second_end.state(sc, L.cable(sc)) == "NONE"
    assert math.isinf(second_end.off_at(L.cable(sc)))
