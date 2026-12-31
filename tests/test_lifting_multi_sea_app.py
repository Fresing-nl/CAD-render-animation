"""Task 0858f in Blender: a beam on two cranes, both on the app's own vessel and one of them on a quay – the hooks over the load in
every picture of the film, one motion for two winches, the refusals, and that nothing is left when the sea is off."""

from __future__ import annotations

import json

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
import sea_winch_scenes as W  # noqa: E402

NEAR = 0.005                                               # m (the brief)


@pytest.fixture(scope="module", autouse=True)
def registered():
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    yield
    if mine:
        bpy.ops.wm.read_homefile(use_empty=True)
        fresing_render.unregister()


def scene(ashore, mode="ACTIVE"):
    from fresing_render.blender import multi_sea_example as X
    sc = W.new()
    return sc, X.set_up(sc, ashore, mode)


def built(sc, it, seconds=12.0):
    from fresing_render.blender import animation, multi_sea_example as X
    return animation.bake(sc, X.film(sc, it, "Film", seconds))["warnings"]


def off(sc, it, first, last, step=2):
    from fresing_render.blender import multi_sea_example as X
    r = X.ropes(sc, it, first, last, step)
    return max(float(np.abs(v).max()) for v in r["off"].values()), r


@pytest.mark.parametrize("mode", ["ACTIVE", "OFF"])
def test_two_cranes_of_one_ship(mode):
    sc, it = scene(False, mode)
    assert built(sc, it) == []
    far, r = off(sc, it, 1, sc.frame_end)
    ride = float(np.ptp(np.stack(list(r["hook"].values()))[:, :, 1])) / 2
    print(f"{mode}: hooks off by ≤ {far * 1000:.2f} mm")
    assert far < NEAR and ride > 0.05


@pytest.mark.parametrize("mode", ["ACTIVE", "OFF"])
def test_ship_and_quay(mode):
    from fresing_render.blender import lifting_multi_sea as MS
    sc, it = scene(True, mode)
    notes = built(sc, it)
    assert bool(notes) == (mode == "OFF")
    hangs = np.flatnonzero(MS.LAST[0]["w"] <= 0.0) + 1
    far, r = off(sc, it, int(hangs[0]), int(hangs[-1]), 1)
    print(f"{mode}: hangs in frames {hangs[0]} … {hangs[-1]}, hooks off by ≤ {far * 1000:.2f} mm")
    assert len(hangs) > 200 and far < NEAR
    text, red = MS.line(sc, it)
    assert "against each other" in text and red == (mode == "OFF")


def test_the_same_film_after_reopening(tmp_path):
    from fresing_render.blender import lifting, winch_sea as WS
    sc, it = scene(True)
    built(sc, it)
    _far, a = off(sc, it, 100, 200, 20)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp_path / "a.blend"))
    lifting.forget()
    bpy.ops.wm.open_mainfile(filepath=str(tmp_path / "a.blend"))
    sc = bpy.context.scene
    it = lifting.plan(sc).multi_lifts[0]
    far, b = off(sc, it, 100, 200, 20)
    assert far < NEAR and np.allclose(a["load"], b["load"], atol=1e-4)
    assert not WS._STATE["slack"]


def test_a_mode_goes_to_both_and_two_modes_are_refused():
    from fresing_render.blender import lifting, lifting_multi_sea as MS, winch_sea as WS
    sc, it = scene(False)
    one, two = (lifting.crane_named(sc, r.crane) for r in it.cranes)
    assert one.sea_mode == two.sea_mode == "ACTIVE" and MS.why(sc, one) == ""
    two.sea_mode = "OFF"
    assert two.name in MS.why(sc, one) and WS.state(sc, one, WS.hoist(sc, one))
    WS.set_mode(sc, one, "OFF")
    assert one.sea_mode == two.sea_mode == "OFF"


def test_check_and_sheet_say_how_the_sides_move():
    from fresing_render.blender import lifting_multi as ML
    sc, it = scene(True, "OFF")
    ck = ML.check(sc, it)
    red = [p for p in ck.problems if "against each other" in p]
    assert len(red) == 1 and "±" in red[0]
    for rows in ck.rows.values():
        sea = [r for r in rows if r.id == "SEA"]
        assert len(sea) == 1 and sea[0].status == "amber"


def test_a_sailing_vessel_is_refused(monkeypatch):
    from fresing_render.blender import lifting_multi as ML, lifting_multi_sea as MS
    from fresing_render.blender import vessel_motion as VM
    sc, it = scene(True)
    got = MS._cranes(sc, it)

    class Sh:
        name, uid = "Anna", "anna"
    for _c, _j, st in got:
        if st.key:
            st.sh = Sh
    monkeypatch.setattr(MS, "_cranes", lambda s, i: got)
    monkeypatch.setattr(MS, "_sails", lambda s, sh: sh is not None)
    assert "sails along her line" in MS.refused(sc, it)
    assert any("sails along her line" in p for p in ML.problems(sc, it))
    row = [r for r in ML.check(sc, it).problems if "sails" in r]
    assert row and VM.effective(sc)


def curves(sc, it):
    from fresing_render.blender import lifting_multi_sea as MS
    return [(e.name, len(MS._curves(e)), tuple(e.delta_location)) for e in MS._empties(sc, it) if MS._on(e) or MS._curves(e)]


def test_nothing_is_left_without_the_sea():
    from fresing_render.blender import animation, lifting_multi as ML, multi_sea_example as X, vessel_motion as VM, winch_sea as WS
    sc, it = scene(True)
    built(sc, it)
    assert curves(sc, it)
    animation.clear_keys(sc)
    VM.settings(sc).enabled = False
    VM.changed(sc)
    W.update()
    WS.sync(sc)
    assert curves(sc, it) == [] and ML.core_lift(sc, it) is not None
    far, _r = off(sc, it, 1, 40, 13)
    assert far < NEAR
    assert not [r for rows in ML.check(sc, it).rows.values() for r in rows if r.id in ("SEA", "BETWEEN")]
    assert X.QUAY == it.name


def test_what_stores_a_place_reads_the_still_sea():
    from fresing_render.blender import lifting_multi_sea as MS, winch_sea as WS
    sc, it = scene(True)
    from fresing_render.blender import joints, lifting_multi as ML
    joints.set_value(ML.slider_of(sc, it), 0.5)                          # (the beam hangs)
    W.update()
    WS.sync(sc)
    sc.frame_set(60)
    e = MS._empties(sc, it)[0]
    was = tuple(e.delta_location)
    assert max(map(abs, was)) > 1e-3
    with WS.slack(sc):
        assert tuple(e.delta_location) == (0.0, 0.0, 0.0)
    assert np.allclose(tuple(e.delta_location), was)


def test_the_pose_is_worked_out_once(monkeypatch):
    from fresing_render.blender import lifting_multi_sea as MS
    sc, it = scene(True)
    assert MS.same(sc) and not MS.sync(sc)
    key = MS._empties(sc, it)[0][MS.KEY]
    assert json.loads(key)
