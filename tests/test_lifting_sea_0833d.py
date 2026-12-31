"""Task 0833d (review 0829a, findings 7 and 8): a lift on a moving ship. The check along the path takes the clearance over the
ship's motion to what stays where it is; its result is not out of date because another frame is shown; and the plan, the sheet
and the gear list say in one line that the ship's motion is not in the loads."""

from __future__ import annotations

import os
import sys

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_lifting_at_sea as A  # noqa: E402
import test_lifting_rigging as T  # noqa: E402

registered = T.registered
SEEN = 0.02                                  # m: between two frames looked at


def LP():
    from fresing_render.blender import lifting_path
    return lifting_path


def SEA():
    from fresing_render.blender import lifting_sea
    return lifting_sea


def clr(sc, c, ld):
    r = next(r for r in LP().live_rows(sc, c, ld, force=True) if r.id == "CLR")
    return -r.measure, r.status


def at(sc, f):
    sc.frame_set(int(f), subframe=f - int(f))
    A.update()


def checked(sc, seconds=12.0, up=1.0):
    from fresing_render.blender import lifting as BL
    c = BL.plan(sc).cranes[0]
    a = sc.fresing.animations.get("Up")
    if a is None:
        a = sc.fresing.animations.add()
        a.name = "Up"
        b = a.blocks.add()
        b.kind, b.joint, b.start = "JOINT", BL.prefix(c) + "Hoist", 0
    a.blocks[0].duration = seconds
    LP().use_animation(sc, "Up")
    at(sc, 1)
    res = LP().check(sc)
    return res, next(r for r in LP().rows(sc) if r.id == "CLR")


@pytest.fixture(scope="module")
def lift(registered, tmp_path_factory):
    """The review's scene: a skid on the AT-40 on a deck in a rough sea, a platform that does not ride beside it – so far
    off that a still sea says amber."""
    from fresing_render.blender import lifting as BL, lifting_rig as RG
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    T.OUT = str(tmp_path_factory.mktemp("sea"))
    sc = T._new()
    c, ld = T._crane(sc), T._skid(sc)
    T._above(sc, c, ld)
    RG.hang(sc, c, ld)
    A.sea_on(sc, "SEA")
    sc.fresing.sea_state = "ROUGH"
    A.update()
    at(sc, 1)
    # nothing else near: the container and the tank of the test model stand further off
    for ob in list(sc.objects):
        if ob.type == "MESH" and ob.name.startswith(("CONTAINER", "CORNER", "DOOR", "IBC", "PALLET")):
            ob.hide_viewport = True
    P = A.corners(ld)
    lo, hi = P.min(axis=0), P.max(axis=0)
    x0 = hi[0] + 3.07
    me = bpy.data.meshes.new("Platform")
    me.from_pydata([(x, y, z) for z in (0, 12) for y in (lo[1] - 1, hi[1] + 1) for x in (x0, x0 + 1)], [],
                   [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)])
    ob = bpy.data.objects.new("Platform", me)
    sc.collection.objects.link(ob)
    A.update()
    assert ob.name not in A.mods()[2].modes(sc)
    return sc, BL.plan(sc).cranes[0], BL.plan(sc).loads[0], ob


def test_the_check_takes_the_worst_of_the_waves(lift):
    """Red before: 'amber' at the distance of the frame shown, while the pose shown turned red later in the film."""
    sc, c, ld, _p = lift
    res, row = checked(sc)
    f0, f1 = (int(x) for x in res["frames"])
    live = {}
    for f in range(f0, f1 + 1, 3):
        at(sc, f)
        live[f] = clr(sc, c, ld)
    worst = min(live, key=lambda f: live[f][0])
    print("check", row.value, row.status, row.t, "live", live[worst], worst, "first", live[f0], "spread",
          max(v[0] for v in live.values()), row.words, res["seconds"], res["evaluations"])
    assert live[f0][1] == "amber" and live[worst][1] == "red"
    assert row.status == "red"
    assert -SEEN <= live[worst][0] + row.measure <= SEEN
    at(sc, 1)
    LP().go_to(sc, "CLR")                                   # Go there shows that very moment
    got = clr(sc, c, ld)
    assert abs(got[0] + row.measure) < 2e-3 and got[1] == "red"


def test_another_frame_is_no_change(lift):
    sc, c, ld, platform = lift
    checked(sc)
    for f in (1, 2, 37, 90, 151, 300):
        at(sc, f)
        assert not LP().stale(sc), f
    # a real change is one: the platform, the sea, the motion off
    platform.location.x = 0.5
    A.update()
    assert LP().stale(sc)
    platform.location.x = 0.0
    A.update()
    assert not LP().stale(sc)
    sc.fresing.vessel.strength = 50.0
    A.update()
    assert LP().stale(sc)
    sc.fresing.vessel.strength = 100.0
    A.update()
    assert not LP().stale(sc)
    sc.fresing.vessel.enabled = False
    A.update()
    assert LP().stale(sc)
    A.sea_on(sc, "SEA")
    A.update()


def test_an_older_check_at_sea_is_asked_for_again(lift):
    import json
    from fresing_render.blender import lifting as BL
    sc, *_ = lift
    checked(sc)
    r = LP().result(sc)
    r["sees"] = 1
    BL.plan(sc).path_result = json.dumps(r)
    assert LP().stale(sc) and LP().older_words(sc) == LP().OLDER_SEA_WORDS
    sc.fresing.vessel.enabled = False                       # on a still sea it was right
    A.update()
    assert not LP().older(sc)
    A.sea_on(sc, "SEA")


def test_a_short_film_is_not_greener_than_its_waves(lift):
    """A 2 s lift in a calm moment: the waves go on. The colour is that of two minutes of them, by the live row too."""
    sc, c, ld, platform = lift
    _res, long = checked(sc)
    platform.location.x = 0.06                              # amber in the first 2 s
    A.update()
    try:
        res, row = checked(sc, seconds=1.0)
        f1 = int(res["frames"][1])
        film = []
        for f in range(1, f1 + 1):
            at(sc, f)
            film.append(clr(sc, c, ld))
        worst = (9.0, "")
        for f in range(1, 24 * 120, 24):                    # the pose stays where the film ends
            at(sc, f)
            worst = min(worst, clr(sc, c, ld))
        print("short", row.value, row.status, row.t, row.words, "film", min(film), "2 min", worst)
        assert min(film)[1] == "amber" and worst[1] == "red"
        assert row.status == "red" and "2 minutes of these waves" in row.words
        assert -row.measure <= worst[0] + 5e-3
    finally:
        platform.location.x = 0.0
        A.update()


def test_what_is_left_out_is_said(lift):
    from fresing_render.blender import lifting_plan as PL
    from fresing_render.core import lifting as core, lifting_sheet as LS
    sc, c, ld, _p = lift
    checked(sc)
    at(sc, 37)
    st, words = PL.steps(sc, c, ld)
    inf = PL.info(sc, c, ld, words, st)
    assert dict(inf.lines)["Checked"].startswith("along 'Up'")            # not "the pose shown"
    from fresing_render.blender import lifting_ship_rows as SHIP
    assert "own calculation" in dict(inf.lines)["At sea"] and inf.at_sea == SHIP.AT_SEA   # (0858e: a crane on the ship)
    assert any("counts the ship's motion along the path" in n for n in inf.notes)
    assert LS.sheet_pdf(inf, st, "A4")[:4] == b"%PDF"
    for s in st:                                                          # level on the sheet, whatever frame is shown
        assert abs(np.linalg.norm(np.subtract(s.hook, s.path[0])) if s is st[0] else 0.0) < 1e-3
    for w in core.FORBIDDEN_WORDS:
        assert w not in core.AT_SEA
    sc.fresing.vessel.enabled = False
    A.update()
    st, words = PL.steps(sc, c, ld)
    inf = PL.info(sc, c, ld, words, st)
    assert "At sea" not in dict(inf.lines) and not inf.at_sea and not any("At sea" in n for n in inf.notes)
    A.sea_on(sc, "SEA")
    A.update()


def test_everything_riding_along_keeps_the_still_answer(lift):
    """No platform: only things on her deck. The answer is the one of a still sea, at whatever frame it is asked."""
    sc, _c, _ld, platform = lift
    platform.hide_viewport = True
    try:
        _r, sea = checked(sc)
        at(sc, 37)
        _r, again = checked(sc)
        sc.fresing.vessel.enabled = False
        A.update()
        _r, still = checked(sc)
        assert (sea.value, sea.status) == (again.value, again.status) == (still.value, still.status)
        assert abs(sea.measure - still.measure) < 1e-3
    finally:
        platform.hide_viewport = False
        A.sea_on(sc, "SEA")
        A.update()


def test_a_way_is_the_place_blender_draws(lift):
    """What ``Way`` reads from the rig's waves against the places of the drawn scene, frame by frame."""
    from fresing_render.blender import vessel_motion as VM
    sc, c, _ld, platform = lift
    w, p = SEA().Way(c.root), SEA().Way(platform)
    assert w.key and not p.key and not w.keyed
    most = 0.0
    for f in (1, 37, 90.5, 151, 299):
        at(sc, f)
        want = np.array(VM.moved(c.root))
        most = max(most, float(np.abs(want - np.eye(4)).max()))
        assert np.abs(np.array(w.at(*SEA().now(sc))) - want).max() < 1e-5
        assert np.allclose(np.array(p.at(*SEA().now(sc))), np.eye(4))
    assert most > 0.05
