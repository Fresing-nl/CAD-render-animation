"""Task 0614 (cut from test_lifting_at_sea.py by task 0877a: pieces of at most 5 minutes): a model update, the 3D
page and its film, and slings drawn by an older version, at sea. Helpers and set-up: test_lifting_at_sea.py."""

from __future__ import annotations

import os
import sys
import numpy as np
import pytest
bpy = pytest.importorskip("bpy")
import addon_utils  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lifting_page_scenes as L  # noqa: E402
import test_lifting_rigging as T  # noqa: E402

from test_lifting_at_sea import (
    FRAMES, L_film, MM, corners, drawn, mods, own_over_wraps, registered, same, sea_on, ship, step, two_loads, update,
    update_models,
)  # noqa: E402,F401
SPLIT_FROM = "test_lifting_at_sea"  # task 0877a: a lane run that picks that file picks this one too


@pytest.mark.parametrize("sea", [False, True], ids=["still", "sea"])
@pytest.mark.parametrize("what", ["wraps", "wraps_spreader", "wraps_across", "own_wraps", "own", "two_loads"])
def test_a_model_update_draws_the_gear_once(what, sea, step):
    """Red before 0817: the spreader, its top legs and the link stood there twice after the update. Twice in a row, and
    once more with the load set down (its gear hidden)."""
    BL, RG, VM = mods()
    if what == "own_wraps":
        sc, ld = own_over_wraps(step)
    elif what == "two_loads":
        sc, ld = two_loads(step)
    else:
        sc, ld, _s = L.MAKERS[what](step)
    if sea:
        sea_on(sc)
        sc.frame_set(37)
        update()
    first = drawn(sc)
    parts = corners(ld)
    for k in range(2):
        assert update_models(sc) or what == "own"
        ld = BL.plan(sc).loads[0]
        assert ld.rig_state == "HUNG"
        same(drawn(sc), first)
        assert np.linalg.norm(corners(ld) - parts, axis=1).max() <= MM, k
    BL.set_down(sc, ld)
    down = drawn(sc)
    update_models(sc)
    same(drawn(sc), down)
    # Remove takes all of it off
    for x in list(BL.plan(sc).loads):
        RG.remove(sc, x)
        from fresing_render.blender import lifting_wrap as LW
        LW.take_off(x)
    assert not [o for o in L.gear(sc) if "fr_load_box" not in o]


@pytest.mark.parametrize("what", list(L.MAKERS))
def test_the_page_and_its_film_show_the_same_places_at_sea(what, step, tmp_path):
    """The page keeps the places of a still sea and moves everything with one ship motion (``ST.vessel``): its places,
    moved by the ship, are the app's."""
    import test_web3d_lifting as P
    from fresing_render.blender import vessel_motion as VM, web3d_env
    from fresing_render.core import web3d_lead as lead
    BL = mods()[0]
    sc, _ld, slider = L.MAKERS[what](step)
    L.set_slider(sc, slider, 0.0)
    sea_on(sc)
    film = what != "two_cranes"
    if film:
        L_film(sc)
    sc.fresing.web3d.env_mode = "PROJECT"
    ch = dict(web3d_env.choice(sc), vessel=True)
    m = P.export(sc, tmp_path, surroundings=ch, animation=film)
    assert m["st"].get("vessel")
    gear = L.gear(sc)
    nodes = [P.node_of(m, o) for o in gear]
    assert None not in nodes
    assert not [n for n in nodes if m["doc"]["nodes"][n].get("extras", {}).get("fr_vm")]
    still = lead.file_places(m["doc"], nodes)

    def compare(got, at):
        V = ship(sc)
        for o, n, M in zip(gear, nodes, got):
            pts = P.mesh_of(m, n)[1]
            d = np.linalg.norm(P.put(V @ M, pts) - P.put(np.array(o.matrix_world), pts), axis=1).max()
            assert d <= MM, (o.name, at, d)

    if film:
        main = next(i for i, x in enumerate(m["doc"]["animations"])
                    if i not in {j["clip"] for j in m["st"]["lead"]["joints"]})
        for f in (0, 12, 40, 74):
            sc.frame_set(sc.frame_start + f)
            update()
            at = lead.clip_places(m["doc"], m["binary"], main, nodes, f / 25.0)
            compare(np.where(np.isnan(at), still, at), f)
    else:
        k = [x["name"] for x in m["st"]["lead"]["motions"]].index(slider)
        for pct in (30.0, 75.0):
            L.set_slider(sc, slider, pct)
            for f in FRAMES[1:]:
                sc.frame_set(f)
                update()
                compare(lead.page_places(m["doc"], m["binary"], m["st"]["lead"], nodes, [(k, pct)]), (pct, f))
    assert VM.rig("pivot") is not None and BL.plan(sc).loads


@pytest.mark.parametrize("scene", ["wraps_spreader", "wraps"])
def test_slings_drawn_by_an_older_version_are_worked_out_again(step, scene):
    """A project from before keeps no section with its slings: they are drawn anew, the spreader above them is not. Task
    0813: their tops lie again in the spreader's shackles, or straight in the crane's hook."""
    import json
    from fresing_render.blender import lifting_wrap as LW
    sc, ld, _s = getattr(L, scene)(step)
    first = drawn(sc)
    for o in LW.drawn(ld):
        info = json.loads(o[LW.KEY])
        del info["reach"]
        o[LW.KEY] = json.dumps(info)
    update_models(sc)
    now = drawn(sc)
    same(now, first, tol=0.02)                                # (the solver's own spread between two runs)
    assert not LW.drawn_spreader(mods()[0].plan(sc).loads[0])
