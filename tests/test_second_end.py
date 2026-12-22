"""PROTOTYPE tests (prep 0532g): the second end of the one cable, from the picks of study 0532 (n3, 3) – written as what
the user must see. Blender as a module; the scene is tasks/0532g_prep/scene.py (test_lay.step, Draft)."""
import math
import os
import sys

import numpy as np
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tasks", "0532g_prep"))
from fresing_render.core import second_end as E                      # noqa: E402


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


@pytest.fixture(scope="module")
def built():
    import bpy
    import scene as S
    from fresing_render.blender import paths, spool
    sc = S.start()
    made = S.animate(sc, S.set_up(sc))
    got = {}
    was = paths._draw

    def draw(scene, item, rel, first, ref=None):
        out = was(scene, item, rel, first, ref)
        if first is not None:
            got["res"] = paths._STATE["drawn"][item.name][2]
        return out
    paths._draw = draw
    try:
        assert bpy.ops.fresing.anim_build() == {"FINISHED"}
    finally:
        paths._draw = was
    r = got["res"]
    m = r["scale"]
    return {"sc": sc, "made": made, "r": r, "P": r["points"] * m, "s": r["s"] * m, "S": S, "paths": paths, "spool": spool}


def frame(sc, f):
    import bpy
    sc.frame_set(f)
    bpy.context.view_layer.update()


def test_one_cable_from_the_carousel_to_the_seabed(built):
    r, P, s = built["r"], built["P"], built["s"]
    assert len(built["sc"].fresing.cables) == 1 and r["ok"].all()
    length = s[:, -1] - s[:, 0]
    drawn = np.linalg.norm(np.diff(P, axis=1), axis=2).sum(axis=1)
    assert np.abs(drawn - length).max() < 0.002
    off = np.flatnonzero(r["tail"] > 0.0)[0]
    assert (np.diff(length[:off]) > 0.0).all()                        # paid out …
    assert np.ptp(length[off:]) < 0.005                               # … then a cable of one length, to the end
    names = [c.name for c in built["paths"]._wheels(built["paths"].find(built["sc"], built["made"]["cable"]))]
    hang = [names[h] for h in r["sea"]["hang"]]
    assert hang[0] == "STERN CHUTE" and hang[-1] == "QUADRANT" and sum(a != b for a, b in zip(hang, hang[1:])) == 1


def test_no_jumps(built):
    P = built["P"]

    def far(a, b):
        A, d = a[:-1], a[1:] - a[:-1]
        w = np.clip(((b[:, None] - A) * d).sum(2) / np.maximum((d * d).sum(1), 1e-18), 0, 1)
        return np.linalg.norm(b[:, None] - A - w[..., None] * d, axis=2).min(1).max()
    step = [far(P[f], P[f + 1]) for f in range(280, len(P) - 1)]      # the hold, the lowering, the let go, the settle
    assert max(step) < 0.20
    q = built["r"]["tail"] > 0.0
    assert np.linalg.norm(np.diff(P[q][:, 0], axis=0), axis=1).max() < 0.20   # the end itself (2.5 m/s, 25 fps)


def test_the_end_rides_on_the_quadrant_then_lies_on_the_seabed(built):
    sc, S, P = built["sc"], built["S"], built["P"]
    q = S.part(sc, "QUADRANT")
    it = built["paths"].find(sc, built["made"]["cable"])
    lie = P[-1, 0, 2]
    assert abs(lie - (built["paths"]._sea_bottom(sc, it))) < 0.02
    f0 = int(built["made"]["lower"] * 25) + 5
    local = []
    for f in (f0, f0 + 60, int(S.LET_GO * 25) - 2):
        frame(sc, f)
        world = np.array(it.part.matrix_world) @ np.append(built["r"]["points"][f - 1, 0], 1.0)
        local.append((np.linalg.inv(np.array(q.matrix_world)) @ world)[:3])
    assert np.ptp(np.array(local), axis=0).max() < 0.001 * 1.0 / min(q.matrix_world.to_scale())
    frame(sc, len(P))
    assert np.array(q.matrix_world.translation)[2] > lie + 5.0          # the empty quadrant is on its way up


def test_the_carousel_and_the_rollers_stand_still_once_the_end_is_past(built):
    from fresing_render.blender import joints
    sc, sp = built["sc"], next(iter(built["sc"].fresing.spools))
    off = int(np.flatnonzero(built["r"]["tail"] > 0.0)[0]) + 1
    watch = {"carousel": built["S"].part(sc, "GUIDE SHEAVE")}
    j = joints.find(sc, sp.joint)
    turn = []
    for f in (off - 20, off + 1, off + 100, 500):
        frame(sc, f)
        turn.append(j.motion.matrix_world.to_euler().z)
        rope = sp.owner
    assert abs(turn[1] - turn[0]) > 0.01 and np.ptp(turn[1:]) < 2e-3
    sheave = []
    for f in (off - 20, off + 40, off + 100, 500):
        frame(sc, f)
        sheave.append(np.array(watch["carousel"].matrix_world)[:3, :3])
    assert np.abs(sheave[0] - sheave[1]).max() > 0.01 and np.abs(sheave[2] - sheave[3]).max() < 1e-4


def test_refusals_in_plain_words(built):
    from fresing_render.blender import paths, second_end
    sc = built["sc"]
    it = paths.find(sc, built["made"]["cable"])
    with pytest.raises(paths.PathError, match="wound"):
        second_end.comes_off(sc, it, 1.0e4)
    assert it.a_off_at == pytest.approx(5.0) and math.isinf(second_end.off_at(type("I", (), {"a_off_at": 5.0, "a_kind": "FIXED"})))
