"""Cut from test_floaters.py by task 0877a (pieces of at most 5 minutes): the long films of a heavy container,
sinking, aground and a severe storm. Set-up and the other checks: test_floaters.py."""

import math
from dataclasses import replace
import numpy as np
import pytest
import steady
from fresing_render.core import floaters as F
from fresing_render.core import sea as S
from fresing_render.core import sea_types as T

from test_floaters import (BLOCK, BUOY, EMPTY, LOADED, MIX, PALLET, SPAR, line, north_sea, sim_of)  # noqa: E402,F401
SPLIT_FROM = "test_floaters"  # task 0877a: a lane run that picks that file picks this one too


def test_a_still_sea_ends_still():
    """No energy from nothing: thrown in from 3 m any way up and spinning, it only gets calmer."""
    sim = sim_of([LOADED, EMPTY, PALLET, BUOY, BLOCK], F.Sea(floor=-8.0))
    r = np.random.default_rng(2)
    s = sim.start(line(5), R=F.rotation(*r.uniform(-3, 3, (3, 5))), z=np.full(5, 3.0))
    s.turn[:] = r.uniform(-1, 1, (5, 3))
    b = sim.b
    top = 0.0
    for k, s in enumerate(sim.frames(s, 90 * 30, 30)):
        move = 0.5 * b.mass * (s.vel ** 2).sum(-1) + 0.5 * (b.inertia * s.turn ** 2).sum(-1)
        if k == 0:
            start = move + b.mass * F.G * 6.0
        top = np.maximum(top, move / start)
    assert (top < 1.0).all()
    assert np.abs(s.vel).max() < 0.05 and np.abs(s.turn).max() < 0.02 and sim.clamped == 0


@pytest.mark.parametrize("seed", [107, 7])
def test_the_container_at_beaufort_4(seed):
    """The owner's pick: within +-11 degrees 95 % of the time (+-1). And without wind or current it drifts under
    0.15 m/s (the study: 0.28). 24 containers of 10 t cargo spread over the sea, beam on at the start."""
    sea = F.Sea(S.drawn(replace(S.from_wind(4.0, chop=0.5), seed=seed)))
    sim = sim_of([LOADED] * 24, sea)
    s = sim.start(np.random.default_rng(3).uniform(-4000, 4000, (24, 2)), yaw=math.pi / 2)
    P, R, _ = sim.run(s, 100 * 30, 30)
    roll = np.degrees(np.abs(F.euler(R[900:])[0]))
    assert 10.0 < np.percentile(roll, 95) < 12.0
    drift = np.hypot(*((P[-1] - P[900]) / 70.0)[:, :2].T)
    assert 0.03 < drift.mean() < 0.15
    assert sim.clamped == 0


def test_the_container_on_the_north_sea_type():
    sim = sim_of([LOADED] * 12, F.Sea(north_sea(current=(0.0, 0.0))))
    s = sim.start(np.random.default_rng(5).uniform(-3000, 3000, (12, 2)))
    P, _, _ = sim.run(s, 80 * 30, 30)
    assert np.hypot(*((P[-1] - P[600]) / 60.0)[:, :2].T).mean() < 0.15


def test_too_heavy_sinks_and_lies_there():
    sea = F.Sea(S.drawn(T.type_spec("SHALLOW")))
    assert sea.depth == 8.0
    sim = sim_of([BLOCK], sea)
    s = sim.start([[0.0, 0.0]])
    P, R, s = sim.run(s, 60 * 30, 30)
    bottom = P[:, 0, 2] - 0.5
    assert np.abs(bottom[-900:] + 8.0).max() < 0.01 and bottom.min() > -8.01
    assert np.abs(P[-1] - P[-900]).max() < 0.02
    assert np.abs(P[1:, 0, 2] - P[:-1, 0, 2]).max() * 30 < 4.0           # it falls, it does not shoot down


def test_aground_in_water_shallower_than_the_draught():
    sim = sim_of([LOADED, SPAR], F.Sea(S.drawn(replace(T.type_spec("SHALLOW"), depth=1.2, hs=0.5)), wind=(8.0, 0.0)))
    P, R, _ = sim.run(sim.start(line(2)), 60 * 30, 30)
    assert np.isfinite(P).all() and np.abs(P[..., 2]).max() < 6.0


def test_no_blow_up_in_the_severe_storm():
    spec = T.type_spec("SEVERE_STORM")
    sim = sim_of(MIX, F.Sea(S.drawn(spec), wind=(S.bft_to_ms(spec.wind_bft), 0.0)))
    fastest = 0.0
    for s in sim.frames(sim.start(line(6)), 60 * 30, 30):
        fastest = max(fastest, float(np.abs(s.vel).max()))
    assert fastest < 14.0 and sim.clamped == 0
    assert np.abs(np.einsum("nij,nkj->nik", s.R, s.R) - np.eye(3)).max() < 1e-9
