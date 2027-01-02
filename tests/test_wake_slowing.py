"""1037a. Positions here are fixed in the water. Going straight to any time must give the same water."""

SECS = 5      # until a run has recorded it (task 1022)
import numpy as np
import pytest

from fresing_render.core import wake as W

H = W.Hull(9., 1.4)


def stop(seconds=1.5, restart=False):
    a = 2. + seconds
    tr = W.ahead([0, 2, a, a+1, a+4, 25], [26, 26, 0, 0, 24 if restart else 0, 24 if restart else 0])
    return W.passages(tr, H)


def test_the_old_wave_passes_the_stopped_bow_and_the_trail_stays():
    p = stop()
    x = p.shift_at(4)[0]
    ahead = np.linspace(x + 4.6, x + 17., 100)
    z = [W.fields(p, ahead, 1., t, H, water=True)['kelvin'] for t in (5., 6., 7.)]
    assert np.max(z) > .025
    assert np.max(np.abs(z[1] - z[0])) > .02
    assert np.max(np.abs(W.fields(p, ahead, 1., 125., H, water=True)['kelvin'])) == 0
    assert W.fields(p, x-25, 0., 4., H, water=True)['foam'] > W.fields(p, x-25, 0., 10., H, water=True)['foam'] > 0


@pytest.mark.parametrize("t", [2.4, 5.25])
def test_packets_match_the_shader_during_a_stop_and_restart(tmp_path, t):
    import test_wake_nodes as N
    wk = N._wk()
    tr = W.ahead([0, 2, 3.5, 5, 10], [26, 26, 0, 0, 22])
    p, meta, b = N._map_case(tr, H, tmp_path, t)
    x, y = np.meshgrid(np.linspace(-28, 16, 77), np.linspace(-9, 9, 29))
    got = wk.wake_nodes(b, N._ins(x, y, 4.5, 1.4, t=t), meta, plain=True)
    N._close(got, W.fields(p, x, y, t, H), names=N.FIELDS+N.BESIDE)
    if t > 5.:
        assert np.abs(got['kelvin'][x>5]).max() > .02


def test_fixed_gauge_at_30_fps_through_birth_and_retirement():
    peaks = []
    for seconds in (1.5, 10.):
        p = stop(seconds)
        end = 2 + seconds
        x = p.shift_at(end)[0] + 5.
        t = end + np.arange(361)/30.
        z = W.fields(p, x, 1., t, H, water=True)['kelvin']
        peaks.append(np.ptp(z))
        assert np.max(np.abs(np.diff(z))) < .01  # less than a cm a frame
        assert np.max(np.abs(np.diff(z, 2))) < .001
        for j in (118, 360, 42, 0, 80, 119):
            assert W.fields(p, x, 1., t[j], H, water=True)['kelvin'] == pytest.approx(z[j], abs=1.e-10)
    assert peaks[0] > 4*peaks[1] > .04


def test_restarting_does_not_change_a_wave_already_under_way():
    stopped, restarted = stop(), stop(restart=True)
    # Position, direction, dispersion, amplitude up to the restart.
    assert np.array_equal(stopped.groups[1][:, :15], restarted.groups[1][:, :15])
    x = stopped.shift_at(4.)[0] + np.linspace(-12., 20., 200)
    def earlier(p):
        return list(W.release.packets(p.groups, x, 1., 6., H.hb, fixed_slots=True))[4:]
    for a, b in zip(earlier(stopped), earlier(restarted)):
        for one, two in zip(a, b):
            assert np.array_equal(one, two)


def test_floating_water_and_full_grid_agree_in_a_bend():
    from fresing_render.core import floater_waves
    t = np.arange(0., 14., .05)
    u = W.KNOT * np.interp(t, [2., 4., 5., 9.], [26., 0., 0., 25.])
    psi = .95 * W.smoothstep(.5, 4., t)
    tr = W.track(t, W._summed(u*np.cos(psi), t), W._summed(u*np.sin(psi), t), psi, u, 0.*u)
    ship = floater_waves.ShipWaves(tr, H)
    x, y = np.meshgrid(np.linspace(-80., 100., 130), np.linspace(-60., 80., 70))
    for at in (3.25, 6., 7.7, 11., 24.):
        z = W.fields(ship.p, x, y, at, H)['kelvin']
        np.testing.assert_allclose(z, ship.height(x, y, at), atol=1e-9)
    assert ship.height(x, y, 7.7).max() > .02


def test_a_long_stop_skips_the_map(monkeypatch):
    p = stop()
    def no_read(*args):
        pytest.fail("the water has long been clear")
    monkeypatch.setattr(p, "read", no_read)
    assert not any(W.fields(p, 0., 0., 5000., H).values())


def test_full_astern_still_throws_water_forward_as_lift_falls():
    from fresing_render.core import vessel_work as V, wash
    t = np.arange(0., 6., .05)
    stream = wash.Stream(0, -4.6, .55, .48, .27)
    for jet in (V.AFT, 0.):
        m = wash.moves(t, [V.Command(kn, [1.], [jet]) for kn in np.interp(t, [1., 3.5], [26., 3.])])
        m.seen = 0.*t
        pts = wash.points(m, stream, [4.])[0]
        if jet == V.AFT:
            assert not pts[:, 3].any()
        else:
            assert np.max(pts[pts[:, 0] > -4., 3]) > .1


def test_a_later_throttle_change_does_not_change_the_earlier_sea():
    def before(kn):
        p = W.passages(W.ahead([0, 7, 9, 18], [26, 26, kn, kn]), H)
        return W.fields(p, -23., 3.5, 3., H)['kelvin']
    assert before(25.9) == pytest.approx(before(26.), abs=1e-5)
    assert before(0.) == pytest.approx(before(26.), abs=1e-5)


def test_offsetting_the_whole_film_preserves_heights():
    def after(offset):
        t = offset + np.array([0., 2., 3.5, 25.])
        p = W.passages(W.ahead(t, [26., 26., 0., 0.]), H)
        x = p.shift_at(t[2])[0] + 5.
        return W.fields(p, x, 1., t[2] + np.arange(361)/30., H, water=True)['kelvin']
    np.testing.assert_allclose(after(.5), after(0.), atol=1e-7)


@pytest.mark.parametrize("moving", [False, True])
def test_fast_frame_stays_within_a_centimetre_of_all_points(moving, monkeypatch):
    y, x = np.mgrid[-100:100:100j, -180:60:160j]
    tr = W.ahead([0, 2, 3.5, 15], [26, 26, 0, 0] if moving else [26]*4)
    p = W.passages(tr, H, always_map=True)
    got = W.fields(p, x, y, 4., H)
    monkeypatch.setattr(p, "straight", None)
    monkeypatch.setattr(W, "_patch", W.of_reading)
    monkeypatch.setattr(W.release, "_mesh_window", lambda x, y: None)
    full = W.fields(p, x, y, 4., H)
    for k in ("kelvin", "bow", "trough", "foam", "bubbles"):
        np.testing.assert_allclose(got[k], full[k], atol=.01)


def test_no_wave_appears_in_front_before_she_slows():
    x, y = np.meshgrid(np.linspace(4.6, 25., 180), np.linspace(-5., 5., 35))
    p = stop(1.3)
    for t in (1., 1.5, 1.8):
        z = W.fields(p, x, y, t, H)['kelvin']
        assert np.max(np.abs(z)) < .0001
