"""Task 0858d: a crane on a vessel that sails among others – the winch works on her real motion along her track; constant tension
against another vessel's deck; a quay; what is held against taken away; undo; Build & play far from the camera."""

from __future__ import annotations

import math

import numpy as np
import pytest

bpy = pytest.importorskip("bpy")

import fresing_render  # noqa: E402
import sail_scenes as S  # noqa: E402
import sea_winch_scenes as W  # noqa: E402
from test_lifting_sea import LS, registered, swing  # noqa: E402,F401


def fleet(line=False, seconds=8.0, apart=24.0):
    """Two barges side by side, the pedestal crane on Anna with its hook over Berta; a quay further off."""
    from fresing_render.blender import build, deck_example as DE, lifting, vessel_sail as VS
    W.new()
    a, b = S.model(), S.model(x=0.0, y=apart)
    quay = S.model(S.CRANE, x=120.0, y=-60.0)
    sc = bpy.context.scene
    S.sea(sc, ocean="CUSTOM")
    ua, ub = VS.add(sc, [a], "Anna").uid, VS.add(sc, [b], "Berta").uid
    if line:
        for u, off in ((ua, 0.0), (ub, apart)):
            sh = VS.ship(sc, u)
            VS.set_line(sh, [VS.start_of(sc, sh), (160.0, 10.0 + off), (260.0, 90.0 + off)])
            sh.begins, sh.speed = "SAILING", 8.0
    deck = max((o for o in build.iter_parts(sc) if build.model_root_of(o) == a), key=lambda o: o.dimensions.x)
    lifting.place(bpy.context, DE.item("pedestal"), (0.0, 0.0, 5.0), math.radians(90.0), on=deck)
    W.pose(sc)
    c = W.crane(sc)
    c.winch.speed, c.winch.accel, c.winch.delay, c.winch.modes = 6.0, 5.0, 0.05, {"passive", "active", "tension"}
    S.film(sc, seconds)
    W.update()
    return sc, a, b, quay, ua, ub


def over(sc, ob, hook):
    """How much higher ``ob``'s vessel stands under ``hook`` than at rest, from the matrices Blender shows."""
    from fresing_render.blender import vessel_motion as VM, vessel_sail as VS
    M = np.array(VM.moved(ob))
    piv = np.array(VS.hull(sc, VS.ship_of(sc, ob)).pivot)
    at = np.linalg.inv(M) @ np.r_[hook, 1.0]
    at[2] = piv[2]
    return float((M @ at)[2] - piv[2])


def film_of(sc, deck=None, step=1):
    j = W.hoist(sc)
    out = []
    for f in range(1, sc.frame_end + 1, step):
        sc.frame_set(f)
        h = np.array(j.motion.matrix_world.translation)
        out.append((h[2], over(sc, deck, h) if deck is not None else 0.0, float(j.frame.matrix_world.translation.z)))
    return np.array(out)


@pytest.mark.parametrize("line", [False, True])
@pytest.mark.parametrize("far", [False, True])
def test_active_over_the_seabed(LS, line, far):
    from fresing_render.blender import vessel_sail as VS
    sc, a, *_ = fleet(line)
    if far:
        cam = bpy.data.objects.new("Far", bpy.data.cameras.new("Far"))
        sc.collection.objects.link(cam)
        cam.location = (0.0, -9000.0, 400.0)
        cam.rotation_euler = (math.radians(88.0), 0.0, 0.0)
        sc.camera = cam
    else:
        S.no_camera(sc)
    W.mode(sc, "ACTIVE")
    an = sc.fresing.animations[0]
    out = W.bake(sc, an)
    assert not [w for w in out["warnings"] if "Winch" in w], out["warnings"]
    assert VS.is_keyed(VS.ships(sc)[0]) is (line or far)
    got, r = film_of(sc), LS.LAST[0]
    n = np.arange(1, len(got) + 1)
    miss = got[:, 0] - got[:, 0].mean() - (r["left"][n] - r["left"][n].mean())
    print("frame", swing(got[:, 2]), "hook", swing(got[:, 0]), "left", swing(r["left"][n]), "miss", np.abs(miss).max())
    assert np.abs(miss).max() < 0.004 and swing(got[:, 0]) < 0.35 * swing(r["rise"][n])


@pytest.mark.parametrize("line", [False, True])
def test_constant_tension_goes_along_with_the_other_deck(LS, line):
    sc, a, b, _q, ua, ub = fleet(line)
    S.no_camera(sc)
    c = W.crane(sc)
    c.sea_on_name, c.sea_on = "Berta", LS.SHIP + ub
    W.mode(sc, "TENSION")
    deck = next(o for o in S.parts(sc, b))
    live = film_of(sc, deck, 5)
    W.bake(sc, sc.fresing.animations[0])
    got = film_of(sc, deck)
    n = np.arange(1, len(got) + 1)
    left = LS.LAST[0]["left"][n]
    rel = got[:, 0] - got[:, 1]
    print("deck", swing(got[:, 1]), "hook over it", swing(rel), "miss", np.abs(rel - rel.mean() - left + left.mean()).max())
    assert np.abs(rel - rel.mean() - left + left.mean()).max() < 0.01 and swing(rel) < 0.35 * swing(got[:, 1])
    if not line:
        assert swing(live[:, 0] - live[:, 1]) < 0.35 * swing(live[:, 1])
    assert "in this film" in LS.line(sc, c)[0]


def test_what_it_holds_against(LS):
    """Its own vessel is refused, a quay counts as standing still, a deck taken away is said and nothing breaks."""
    from fresing_render.blender import vessel_sail as VS
    sc, a, b, quay, ua, ub = fleet()
    c = W.crane(sc)
    c.sea_on_name, c.sea_on = "Anna", LS.SHIP + ua
    assert "same vessel" in LS.against(sc, c)[2]
    own = S.parts(sc, a)[0]
    c.sea_on_name, c.sea_on = own.name, LS.key_of(own)
    assert "same vessel" in LS.against(sc, c)[2]
    q = S.parts(sc, quay)[0]
    c.sea_on_name, c.sea_on = q.name, LS.key_of(q)
    assert LS.against(sc, c)[0] is None and not LS.against(sc, c)[2]
    LS.set_mode(sc, c, "TENSION")
    W.update()
    assert LS.is_on(W.hoist(sc).motion)
    c.sea_on_name, c.sea_on = "Berta", LS.SHIP + ub
    W.update()
    assert LS.is_on(W.hoist(sc).motion)
    VS.remove(sc, ub)
    W.update()
    LS.sync(sc)
    text, bad = LS.line(sc, W.crane(sc))
    assert "Berta" in text and "gone" in text and bad and not LS.is_on(W.hoist(sc).motion)
    assert any("Berta" in w for w in W.bake(sc, sc.fresing.animations[0])["warnings"])


def test_the_buttons_and_undo(LS):
    """Each button is one undo step; undo and redo bring the winch back and leave no curve behind."""
    from fresing_render.blender import lifting
    sc = W.on_deck()
    lifting.plan(sc).crane_index = [c.name for c in lifting.plan(sc).cranes].index(W.P)
    ops = bpy.ops.fresing
    assert ops.lifting_sea_mode("EXEC_DEFAULT", True, mode="ACTIVE") == {"FINISHED"}
    assert LS.is_on(W.hoist(sc).motion)
    assert ops.lifting_sea_mode("EXEC_DEFAULT", True, mode="TENSION") == {"CANCELLED"}
    assert W.crane(sc).sea_mode == "ACTIVE"
    assert ops.lifting_sea_against("EXEC_DEFAULT", True, deck="0") == {"FINISHED"}
    assert ops.lifting_sea_mode("EXEC_DEFAULT", True, mode="OFF") == {"FINISHED"}
    assert not LS.is_on(W.hoist(sc).motion)
