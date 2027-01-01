"""Task 0858d: the 3D page of a film with a winch at sea shows the hook where the app has it – the ship at the same moment."""

from __future__ import annotations

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
import ride_page as R  # noqa: E402
import sail_scenes as S  # noqa: E402
import sea_winch_scenes as W  # noqa: E402
from test_lifting_sea import LS, registered  # noqa: E402,F401
from test_lifting_sea_sail import fleet  # noqa: E402


def off(sc, page, parts, frames, sail=False):
    out = 0.0
    for f in frames:
        R.frame(sc, f)
        t = (f - sc.frame_start) / (sc.render.fps / sc.render.fps_base)
        for ob in parts:
            box = np.array(ob.bound_box)
            M = page.ship(ob, page.start + t, True) @ page.place(ob, t)
            out = max(out, float(np.abs(R.put(M, box) - R.put(np.array(ob.matrix_world), box)).max()))
    return out


def hung(sc, page):
    from fresing_render.blender import lifting
    return [o for o in lifting.crane_objects(sc, W.crane(sc)) if o.type == "MESH" and o.name in page.nodes
            and o.get("fr_tube") is None and any(w in o.name for w in ("HOOK", "DRUM", "BOOM"))
            and "fr_tube" not in page.extras(o)]


@pytest.mark.parametrize("swings", [False, True])
def test_the_hook_and_the_drum_on_the_page(LS, tmp_path, swings):
    from fresing_render.blender import web3d_env
    sc = W.on_deck(strong=False)
    W.hoist(sc).swing = "LIVELY" if swings else "NONE"
    a = W.film(sc, 5.0, [(W.P, "Hoist", 1.0, 2.0, 5000.0), (W.P, "Slew", 1.0, 3.0, 30.0)])
    W.mode(sc, "ACTIVE")
    W.bake(sc, a)
    sc.fresing.web3d.env_mode = "PROJECT"
    web3d_env.fill_from_project(sc)
    sc.fresing.web3d.animation_shown = True
    was = W.keys(sc)
    page = R.Page(sc, tmp_path, True, True, "on")
    obs = hung(sc, page)
    assert len(obs) >= 4, sorted(page.nodes)
    e = off(sc, page, obs, (1, 20, 47, 80, sc.frame_end))
    print("page", swings, e)
    assert e < 0.01
    assert W.keys(sc) == was                                     # the export changed nothing
    if swings:                                                   # (on a still page the swing's own way is there, as before)
        return
    # a page whose ship lies still: the hook keeps its height over the deck, no rope goes in or out for waves that are not there
    calm = R.Page(sc, tmp_path, False, True, "off")
    hook = next(o for o in obs if "HOOK" in o.name)
    z = [calm.place(hook, t)[2, 3] for t in (3.4, 3.8, 4.2, 4.6)]
    assert np.ptp(z) < 0.002


def test_on_a_ship_that_sails(LS, tmp_path):
    from fresing_render.blender import web3d_env
    sc, *_ = fleet(line=True, seconds=6.0)
    S.no_camera(sc)
    W.mode(sc, "ACTIVE")
    W.bake(sc, sc.fresing.animations[0])
    w = sc.fresing.web3d
    w.env_mode = "PROJECT"
    web3d_env.fill_from_project(sc)
    w.animation_shown = w.env_sail = True
    page = R.Page(sc, tmp_path, True, True, "sail")
    e = off(sc, page, hung(sc, page), (1, 40, 90, sc.frame_end))
    print("page, sailing", e)
    assert e < 0.01
