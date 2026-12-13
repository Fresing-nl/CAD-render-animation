"""Tests of the batched floater solver (study 0597, piece F): ``~/venv/bin/python -m pytest tasks/0597/floaters -q``."""
import math
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", ".."))
import floaters2 as F  # noqa: E402
from fresing_render.core import sea as S, sea_types as T  # noqa: E402

CONTAINER = dict(size=(6.06, 2.44, 2.59), mass=2300.0)
LOADED = dict(size=(6.06, 2.44, 2.59), mass=12300.0, cg_z=-0.645)
PALLET = dict(size=(1.2, 0.8, 0.144), mass=25.0)
PERSON = dict(size=(1.75, 0.45, 0.25), mass=85.0, cg_z=-0.03)
BUOY = dict(size=(1.6, 1.6, 2.2), mass=900.0, cg_z=-0.7)


def _mix(n, spacing=15.0, seed=1):
    kinds = [CONTAINER, LOADED, PALLET, PERSON, BUOY]
    specs = [dict(kinds[i % 5], uid=100 + i) for i in range(n)]
    b = F.make_bodies(specs)
    r = np.random.default_rng(seed)
    xy = np.column_stack([np.arange(n) * spacing, r.uniform(-3, 3, n)])
    s = F.start_state(b, xy, yaw=r.uniform(-3, 3, n))
    return b, s


def _north_sea(mode="exact"):
    return F.Water(S.drawn(T.type_spec("NORTH_SEA")), mode, wind=(9.0, 0.0))


@pytest.mark.parametrize("spec", [CONTAINER, PALLET, PERSON], ids=["container", "pallet", "person"])
def test_draught_is_archimedes(spec):
    b = F.make_bodies([spec])
    s = F.start_state(b, np.zeros((1, 2)), roll=np.array([0.1]))
    s.pos[:, 2] += 0.05                                   # dropped in a little high and tilted
    P, R, s = F.run(b, s, F.FlatWater(), 40.0, with_hits=False)
    bottom = s.pos[0, 2] - b.cg[0, 2] - b.size[0, 2] / 2
    archimedes = b.mass[0] / (F.RHO * b.size[0, 0] * b.size[0, 1])
    assert -bottom == pytest.approx(archimedes, rel=0.01)


def test_at_rest_on_a_flat_sea_stays_at_rest():
    b, s = _mix(5)
    P, R, s2 = F.run(b, s.copy(), F.FlatWater(), 60.0)
    assert np.abs(P - s.pos[None]).max() < 1e-6
    assert np.abs(R - s.R[None]).max() < 1e-6


def _keys(b, s, water, seconds=4.0, vessels=()):
    P, R, _ = F.run(b, s.copy(), water, seconds, vessels=vessels)
    return P, R


def test_same_inputs_give_bit_identical_keys():
    b, s = _mix(7, spacing=5.0)                           # close enough to hit each other
    w = _north_sea()
    a = _keys(b, s, w)
    c = _keys(b, s, w)
    assert np.array_equal(a[0], c[0]) and np.array_equal(a[1], c[1])


def test_order_does_not_change_the_keys():
    b, s = _mix(7, spacing=5.0)
    w = _north_sea()
    t, x, y, psi = F.straight_track(-60.0, 1.0, 0.0, 6.0, 30.0)
    ves = [F.Vessel(F.hull_outline(32.0, 12.5), t, x, y, psi, 32.0)]
    log1, log2 = [], []
    P1, R1, _ = F.run(b, s.copy(), w, 6.0, vessels=ves, log=log1)
    perm = np.array([3, 0, 6, 2, 5, 1, 4])
    P2, R2, _ = F.run(b.take(perm), s.take(perm), w, 6.0, vessels=ves, log=log2)
    assert log1 and sorted(log1) == sorted(log2)          # there were hits
    assert np.array_equal(P1[:, perm], P2) and np.array_equal(R1[:, perm], R2)


def test_chunks_and_one_at_a_time_give_the_same_keys():
    b, s = _mix(9, spacing=40.0)                          # apart: no hits, so the bodies are independent
    w = _north_sea()
    P, R = _keys(b, s, w)
    for chunks in ([0, 1, 2, 3], [4, 5, 6, 7, 8]), ([0], [1], [2], [3], [4], [5], [6], [7], [8]):
        for idx in chunks:
            Pc, Rc = _keys(b.take(idx), s.take(idx), w)
            assert np.array_equal(P[:, idx], Pc) and np.array_equal(R[:, idx], Rc)


def test_floater_hit_keeps_momentum():
    b = F.make_bodies([dict(LOADED, uid=1), dict(PALLET, uid=2), dict(CONTAINER, uid=3)])
    s = F.start_state(b, np.array([[0.0, 0.0], [3.3, 0.6], [-5.0, 2.0]]), yaw=np.array([0.2, 0.7, -0.4]))
    s.vel[:, 0] = [1.0, -2.0, 1.5]
    s.vel[:, 1] = [0.1, 0.3, -0.5]
    m = b.mass + F.CA_SIDE * F.RHO * b.v_still
    before = (m[:, None] * s.vel[:, :2]).sum(0)
    log = []
    s2 = F.hits(b, s, 0.0, log=log)
    after = (m[:, None] * s2.vel[:, :2]).sum(0)
    assert len(log) >= 2
    assert np.abs(after - before).max() <= 1e-9 * np.abs(m[:, None] * s.vel[:, :2]).sum()
    # and they move apart now
    assert np.hypot(*(s2.pos[1, :2] - s2.pos[0, :2])) >= np.hypot(*(s.pos[1, :2] - s.pos[0, :2]))


def test_vessel_pushes_the_container_aside():
    b = F.make_bodies([LOADED])
    s = F.start_state(b, np.zeros((1, 2)), yaw=np.array([0.5]))
    t, x, y, psi = F.straight_track(-60.0, -5.5, 0.0, 7.0, 60.0)
    ves = [F.Vessel(F.hull_outline(32.0, 12.5), t, x, y, psi, 32.0)]
    log = []
    P, R, s = F.run(b, s, F.FlatWater(), 30.0, vessels=ves, log=log)
    assert log and log[0][0] == "vessel"
    assert s.pos[0, 1] > 1.0                               # pushed to the side away from the tug


def test_no_blow_up_in_the_severe_storm():
    b, s = _mix(5, spacing=30.0)
    spec = T.type_spec("SEVERE_STORM")
    w = F.Water(S.drawn(spec), "exact", wind=(S.bft_to_ms(spec.wind_bft), 0.0))
    P, R, s = F.run(b, s, w, 300.0)
    assert np.isfinite(P).all() and np.isfinite(R).all()
    assert np.abs(s.vel).max() < 30.0
    assert np.abs(P[..., 2]).max() < 20.0                  # none flung up or sunk
    assert np.abs(np.einsum("fnij,fnkj->fnik", R, R) - np.eye(3)).max() < 1e-9


def _regular(T_w, amp):
    om = 2 * math.pi / T_w
    return F.Water(S.as_drawn([(amp, 1.0, 0.0, om * om / F.G, 0.3, om)]), "plain")


def test_wave_drift_force_is_below_a_wall_that_reflects_the_whole_wave():
    """Round 2: the held container's mean push in a short regular wave (2.55 s, its heave period) stays under
    rho g a^2 L / 2 – the push on a wall that sends the whole wave back (the false drift pushed 164 N > 76 N)."""
    T_w, amp = 2.55, 0.05
    w = _regular(T_w, amp)
    b = F.make_bodies([LOADED])
    s = F.start_state(b, np.zeros((1, 2)), yaw=np.array([math.pi / 2]), water=w)
    m = b.mass[0] * 1.5
    ks = m * (2 * math.pi / 60.0) ** 2
    xs = []
    for i in range(240 * 60):
        s, _ = F.step(b, s, w, i / 60.0, 1 / 60.0)
        s.vel[:, :2] -= ks * s.pos[:, :2] / m / 60.0
        if i >= 90 * 60:
            xs.append(s.pos[0, 0])
    push = ks * float(np.mean(xs))
    wall = 0.5 * F.RHO * F.G * amp * amp * 6.06
    assert 0.0 < push < wall, (push, wall)


def test_a_pallet_drifts_about_as_the_water_does():
    """Round 2: in a 6 s regular wave a pallet (it follows the water) drifts within 2 x the Stokes surface drift."""
    T_w, amp = 6.0, 0.5
    om = 2 * math.pi / T_w
    stokes = amp * amp * om * om * om / F.G
    w = _regular(T_w, amp)
    b = F.make_bodies([PALLET])
    s = F.start_state(b, np.zeros((1, 2)), water=w)
    P, R, s = F.run(b, s, w, 180.0, with_hits=False)
    drift = (P[-1, 0, 0] - P[60 * 30, 0, 0]) / 120.0
    assert stokes / 2 < drift < 2 * stokes, (drift, stokes)


def test_a_slide_after_a_drop_dies_out():
    """Round 2: the slow surge / sway / yaw damping brakes a slide relative to the water (no current, flat sea)."""
    b = F.make_bodies([LOADED])
    s = F.start_state(b, np.zeros((1, 2)))
    s.vel[0, :2] = (0.03, 0.02)
    s.wb[0, 2] = 0.01
    w = F.FlatWater()
    P, R, s = F.run(b, s, w, 180.0, with_hits=False)
    assert np.hypot(*s.vel[0, :2]) < 0.004 and abs(s.wb[0, 2]) < 0.002, (s.vel, s.wb)


def test_a_current_is_not_braked():
    """...but a body drifting with a current keeps its speed: the slow damping works relative to the water."""
    b = F.make_bodies([PALLET])
    w = F.FlatWater(wind=(0.5, 0.0), current=(0.5, 0.0))    # the air moves along too: no wind drag
    s = F.start_state(b, np.zeros((1, 2)), water=w)
    P, R, s = F.run(b, s, w, 60.0, with_hits=False)
    assert abs(s.vel[0, 0] - 0.5) < 1e-3


def test_the_guard_keeps_a_body_without_damping_finite():
    """Round 2: no drag and no damping went to NaN after 87 s in the North Sea; the guard clamps (and says so)."""
    b = F.make_bodies([LOADED])
    b.cd[:] = 0.0
    w = F.Water(S.drawn(T.type_spec("NORTH_SEA")), "body")
    s = F.start_state(b, np.zeros((1, 2)), water=w)
    P, R, s = F.run(b, s, w, 150.0, damping="none", with_hits=False)
    assert np.isfinite(P).all() and np.isfinite(R).all()
    assert np.sqrt((s.wb ** 2).sum()) <= F.W_MAX + 1e-9


def test_the_guard_names_a_body_that_has_no_number():
    b = F.make_bodies([dict(PALLET, uid=7)])
    s = F.start_state(b, np.zeros((1, 2)))
    s.vel[0, 0] = np.nan
    with pytest.raises(FloatingPointError, match="7"):
        F.step(b, s, F.FlatWater(), 0.0)
