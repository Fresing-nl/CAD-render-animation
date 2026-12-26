"""Cut from test_slots_random.py by task 0903b (pieces of at most 5 minutes): what is seen from outside, slices in any order, a camera on its door."""
from __future__ import annotations

import pytest

pytest.importorskip("bpy")

import numpy as np  # noqa: E402
import random  # noqa: E402

from fresing_render.core import vehicles as V  # noqa: E402
from fresing_render.core.vehicles import modular, slots as SL, truck_frame as TF  # noqa: E402
from plain_cab_parts import plain_parts  # noqa: E402, F401
from test_slots_random import TYPES, frame, lay, met, new, tree  # noqa: E402, F401

SPLIT_FROM = "test_slots_random"  # task 0903b: a lane run that picks that file picks this one too


@pytest.mark.parametrize("design", TYPES)
def test_nothing_of_the_type_shows_through_a_part(design):
    """Seen from outside, a part that covers an opening is what is there: not the lining of the bodywork behind it."""
    out = {}
    for f in V.fields(new(design)):
        for i in f.ids() if f.id in SL.SLOTS else ():
            try:
                sp = new(design, **{f.id: i})
            except ValueError:
                continue
            a = lay(sp)
            fit = a.parts.fits[f.id]
            if i in ("standard", "none") or not fit.slot.open:
                continue
            s, up = fit.slot, next(p for p in a.pieces() if p.kind == "cab").at[2]
            (a0, a1), (b0, b1) = SL.box(s)
            A, B_ = (q.ravel() for q in np.meshgrid(np.linspace(a0, a1, 25)[1:-1], np.linspace(b0, b1, 13)[1:-1]))
            ok = SL._beyond(s.outline, np.stack([A, B_], 1)) < -.01
            way = {"front": (-1, 0, 0), "rear": (1, 0, 0), "side": (0, -1, 0)}[s.look]
            t, who = tree(sp)
            hits = [met(t, who, p - np.multiply(way, 1.0), way, 2.0, ()) for p in SL.on_surface(s, s.look, A[ok], B_[ok]) + s.at + [0, 0, up]]
            through = sum(h is not None and h[0][2] == "INNER SHELL" for h in hits) / len(hits)
            if through > .02:
                out[f.id, i] = f"{through:.0%}"
    assert out == {}


def test_core_and_slices_in_any_order():
    """Whatever was drawn before, and at which level: core, slices and what went are the type."""
    rnd, jobs = random.Random(5), []
    for d in ("truck_site", "van_city"):
        jobs += [(new(d, bumper="plain_steel", mirrors="plain_camera"), level, split) for level, split in (("light", False), ("light", True))]
    rnd.shuffle(jobs)

    def sig(m):
        return [(q.name, q.mat, q.node, q.lamp, np.round(q.V, 4).tobytes(), q.T.tobytes()) for q in m.parts]
    got = [sorted(s for p in lay(sp).pieces() if p.kind == "cab" for s in sig(modular.model_of(p, level, split, frame(sp).BUDGET))) for sp, level, split in jobs]
    for (sp, level, split), have in zip(jobs, got):
        SL._WHOLE.clear()
        a = lay(sp)
        t, p = a.cab, next(p for p in a.pieces() if p.kind == "cab")
        m = SL._whole(t, modular.Values(t, p.v._got, level, split), level)
        m.parts = [q for q in m.parts if SL.owner(t.slots, q) not in ("bumper", "mirrors")]
        assert sorted(sig(m)) == have
    SL._WHOLE.clear()


@pytest.mark.parametrize("design", TYPES[:2])
def test_a_camera_opens_with_its_door(design):
    def at(split, doors):
        return {p.module.id: np.mean([(q.V * [*p.turn, 1] + p.at).mean(0) for q in modular.model_of(p, "near", split, TF.BUDGET).parts], 0)
                for p in lay(new(design, mirrors="plain_camera", doors=doors)).pieces() if p.kind == "part"}
    shut, open_ = at(False, "closed"), at(False, "driver")
    left, right = "plain_camera-door_fl", "plain_camera-door_fr"
    assert np.linalg.norm(open_[left] - shut[left]) > .1 and np.allclose(open_[right], shut[right])
    for doors in ("closed", "driver"):                                # in parts the door's own hinge turns it
        assert all(np.allclose(q, shut[i]) for i, q in at(True, doors).items())
