"""Screws and nuts unscrew along an exploded view's slider (task 0480j): the pure parts – pitch from the size or the
name, turns from the threaded length, the cap, a nut on its bolt, left-hand threads, the turn's direction and timing,
the keys a turn needs (an animation step, the web page's clip)."""

import math

import numpy as np
import pytest

from fresing_render.core import unscrew as U
from fresing_render.core import web3d_xview as W


def test_coarse_pitch_from_the_size_in_the_name():
    assert U.pitch_mm("ISO 4762 M8x30") == 1.25
    assert U.pitch_mm("DIN 933 M12 x 40") == 1.75
    assert U.pitch_mm("Hex nut M24") == 3.0
    assert U.pitch_mm("ISO 4017 M3x10") == 0.5


def test_a_fine_pitch_in_the_name_wins():
    assert U.pitch_mm("SKF KM 5 Locknut M25x1.5") == 1.5
    assert U.pitch_mm("DIN 961 M12 x 1,5 x 40") == 1.5
    assert U.pitch_mm("Set screw M3x0.5") == 0.5
    assert U.pitch_mm("ISO 4017 M8x4.5") == 1.25          # "4.5" is no pitch of an M8 (longer than coarse)


def test_no_size_in_the_name_uses_the_measured_diameter():
    assert U.pitch_mm("Hex nut", diameter_mm=10.1) == 1.5
    assert U.pitch_mm("Hex nut", diameter_mm=13.0) == 1.75           # the nearest size within 15 %
    assert U.pitch_mm("Hex nut", diameter_mm=0.6) is None            # no size near enough
    assert U.pitch_mm("Hex nut") is None


def test_turns_are_the_threaded_length_over_the_pitch():
    t = U.thread_of("Hex nut M12", extent=0.010)                   # a nut: its own height
    assert t.pitch == pytest.approx(0.00175) and t.length == pytest.approx(0.010)
    assert t.turns == pytest.approx(0.010 / 0.00175) and not t.capped
    s = U.thread_of("Set screw M6 x 6", extent=0.006)              # fully threaded: its whole length
    assert s.turns == pytest.approx(6.0)
    b = U.thread_of("ISO 4017 M3x5", extent=0.007)                 # its length from the name (the head is not)
    assert b.length == pytest.approx(0.005) and b.turns == pytest.approx(U.CAP)       # 10 turns, capped


def test_a_long_bolt_is_capped():
    t = U.thread_of("DIN 933 M8 x 120", extent=0.125)
    assert t.length / t.pitch == pytest.approx(96.0)
    assert t.turns == U.CAP == 8.0 and t.capped
    assert "at most 8 turns" in U.words(3, 1)


def test_a_nut_has_its_bolts_pitch():
    bolt = U.thread_of("ISO 4017 M16x60", extent=0.07)
    nut = U.thread_of("ISO 4032 M16", extent=0.013)
    assert bolt.pitch == nut.pitch == pytest.approx(0.002)


def test_washers_pins_and_welded_nuts_never_turn():
    for name in ("Washer M8", "ISO 7089 8", "Dowel pin 6x20", "DIN 929 weld nut M8", "Rivet 4x10", "Circlip 25",
                 "BEARING 6205", "COVER"):
        assert U.thread_of(name, extent=0.02, diameter=0.008) is None, name


def test_left_hand_only_when_the_name_says_so():
    assert U.is_left("Hex nut M20 LH") and U.is_left("Mutter M20 Linksgewinde") and U.is_left("Bolt M10 left-hand")
    assert not U.is_left("Abdeckung links M8") and not U.is_left("ISO 4017 M8x30 left side")
    r = U.thread_of("Hex nut M20", extent=0.016)
    lft = U.thread_of("Hex nut M20 LH", extent=0.016)
    assert U.angle(r, 0.5) == pytest.approx(-U.angle(lft, 0.5)) and U.angle(r, 0.5) > 0


def test_it_turns_evenly_over_its_way_out():
    t = U.thread_of("Hex nut M12", extent=0.010)
    assert U.angle(t, 0.0) == 0.0
    assert U.angle(t, 0.5) == pytest.approx(math.pi * t.turns % (2 * math.pi))       # (a whole turn is none)
    full = 2 * math.pi * (t.turns % 1.0)
    assert U.angle(t, 1.0) == pytest.approx(full) == U.angle(t, 1.7) == U.angle(t, 0.9999998)
    eight = U.thread_of("ISO 4762 M8x30", extent=0.038)
    assert U.angle(eight, 0.9999998) == 0.0 and U.angle(eight, 1.0) == 0.0                  # 8 whole turns
    assert U.angle(t, -0.2) == 0.0


def test_along_its_axis_only():
    assert U.along((0, 0, 0.1), (0, 0, 1)) == 1
    assert U.along((0, 0, -0.1), (0, 0, 1)) == -1
    assert U.along((0.01, 0, 0.1), (0, 0, 1)) == 1                 # 5.7° off
    assert U.along((0.05, 0, 0.1), (0, 0, 1)) == 0                 # 27° off: a radial move slides
    assert U.along((0, 0, 0), (0, 0, 1)) == 0


def test_spin_turns_about_the_line_and_keeps_it():
    p, d = np.array([0.1, 0.2, 0.0]), np.array([0.0, 0.0, 1.0])
    m = U.spin(p, d, math.pi / 2)
    on = np.array([0.1, 0.2, 0.7, 1.0])
    assert np.allclose(m @ on, on)                                   # a point on the axis stays
    off = np.array([0.2, 0.2, 0.0, 1.0])                             # +x of the axis -> +y (right-hand about +z)
    assert np.allclose(m @ off, [0.1, 0.3, 0.0, 1.0])
    assert np.allclose(U.spin(p, d, 2 * math.pi * 3), np.eye(4), atol=1e-9)


def test_key_shares_never_half_a_turn_apart():
    t = U.thread_of("ISO 4762 M8x30", extent=0.038)
    assert t.turns == 8.0
    ks = U.key_shares((0.0, 0.5), t)
    assert len(ks) == 8 * U.STEPS_PER_TURN + 1
    assert ks[0] == 0.0 and ks[-1] == pytest.approx(0.5)
    steps = [(U.angle(t, b / 0.5) - U.angle(t, a / 0.5)) % (2 * math.pi) for a, b in zip(ks, ks[1:])]
    assert max(steps) <= 2 * math.pi / U.STEPS_PER_TURN + 1e-9
    assert U.key_shares((0.0, 0.5), t, a=0.6, z=1.0) == []           # a step past its window: no extra keys


def test_the_web_clip_reads_a_turning_piece_often_enough():
    t = U.thread_of("Hex nut M12", extent=0.010)
    plain = W.moments([(0.0, 0.5)])
    assert list(plain) == [0.0, 0.5, 1.0]
    m = W.moments([(0.0, 0.5)], turning=[((0.0, 0.5), t)])
    assert len(m) >= int(t.turns * U.STEPS_PER_TURN) + 3
    assert np.all(np.diff(m) > 0) and m[0] == 0.0 and m[-1] == 1.0


def test_words_count_screws_and_nuts_apart():
    """Task 0696 (review 0667 anim #18): two nuts said "2 screws and nuts turn out"."""
    assert U.words(2, 0, nuts=2) == "2 nuts turn out"
    assert U.words(1, 0, nuts=1) == "1 nut turns out"
    assert U.words(1, 0, nuts=0) == "1 screw turns out"
    assert U.words(5, 1, nuts=1) == "4 screws and 1 nut turn out (at most 8 turns shown)"
    assert U.words(3, 0, nuts=0) == "3 screws turn out"
    assert U.words(0, 0, nuts=0).startswith("no screw")
    assert U.thread_of("ISO 4032 M16", extent=0.013).nut and not U.thread_of("ISO 4762 M8x30", extent=0.038).nut
