"""Scenes of a crane with a load on a ship, shared by the ``test_lifting_ship_rows*`` files (task 0858e)."""

from __future__ import annotations

import contextlib

import numpy as np
import pytest

import sea_winch_scenes as W


@pytest.fixture
def SR():
    from fresing_render.blender import lifting_ship_rows
    lifting_ship_rows.forget()
    return lifting_ship_rows


def by(rows) -> dict:
    assert isinstance(rows, list), rows
    return {r.id: r for r in rows}


def box_on(sc, name=W.P, hoist=3000.0, mass=0.5):
    """A box on four slings hangs on the crane; the load."""
    from fresing_render.blender import deck_example as DE, lifting, lifting_rig as RG, vessel_motion as VM
    c = W.crane(sc, name)
    DE.set_to(sc, c, Hoist=hoist)
    lifting.plan(sc).crane_index = list(lifting.plan(sc).cranes).index(c)
    with VM.at_rest(sc):
        h = np.array(W.hoist(sc, name).motion.matrix_world.translation)
        ld = lifting.new_box(sc, (1.0, 1.0, 1.0), mass, location=(h[0], h[1], h[2] - 6.0))
        W.update()
        pts = RG.load_points(ld)
        lo, hi = pts.min(0), pts.max(0)
        for x in (lo[0] + 0.1, hi[0] - 0.1):
            for y in (lo[1] + 0.1, hi[1] - 0.1):
                RG.add_point(sc, ld, ld.box, (x, y, hi[2]))
    ld.sling_length = 2.0
    lifting.hang(sc, c, ld)
    return lifting.plan(sc).loads[len(lifting.plan(sc).loads) - 1]


@contextlib.contextmanager
def study():
    """Study 0616's ship (95 m x 22 m, Rough, waves on the bow quarter), its boom head and its winch in the app; gives (scene,
    crane, how far the crane is moved, look: () -> (rows, how))."""
    from fresing_render.blender import lifting_path as LP, lifting_ship_rows as SR, vessel_motion as VM, winch_sea as WS
    from fresing_render.core import lifting_ship as K, lifting_ship_path as SP, sea, vessel_motion as MV
    from test_lifting_sea import TIP
    from test_lifting_ship import FOOT
    sc = W.on_deck()
    v = VM.settings(sc)
    v.auto_size, v.length, v.beam, v.heading, v.strength = False, 95.0, 22.0, "BOW", 100.0
    c, j = W.crane(sc), W.hoist(sc)
    c.winch.modes = {"passive", "active", "tension"}
    c.winch.unit_stroke, c.winch.unit_period = 5.0, 30.0
    c.sea_allowed = 0.4
    st = MV.Settings(state="ROUGH", heading="BOW", strength=1.0, length=95.0, beam=22.0)
    mo = MV.motion(st, MV.waves_from_tuples(sea.of_state("ROUGH")))
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(VM, "motion", lambda scene: mo)
        SR.forget()
        tip, hook, _a = WS._pose(sc, j)
        move = np.array(VM.pivot(sc)) + TIP - tip

        def look_at():
            stand = SR.stand(sc, c)
            look = SR.Look(sc, c, None, stand)
            look._foot = lambda vals, tip_: np.array(VM.pivot(sc)) + np.array(FOOT)
            x = look.lift(LP.lifting.values(sc, c), tip + move, hook + move)
            n = K.work_out(look.deck, x)
            got = K.rows(look.deck, x, n, look.limits)
            return [look.row(r) for r in got], {r.check: SP.how(r, n, x) for r in got}
        yield sc, c, move, look_at
        SR.forget()
