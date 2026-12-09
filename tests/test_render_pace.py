"""Task 0567: the graphics-card limiter's rules (``core/render_pace.py``) – quiet hours across midnight, a film that
crosses 22:00 and 07:00, load 40 / 100, temperature waits with a fake nvidia-smi, no card, the words, the end of the
queue (sleep / shut down only on Windows, cancellable) – and the render kit using the same file."""

from __future__ import annotations

import importlib.util
import os
import sys
import time

import pytest

from fresing_render.core import render_pace as RP

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _at(h, m=0, day=15):
    return time.mktime((2026, 12, day, h, m, 0, 0, 0, -1))


class FakeTime:
    def __init__(self, t0):
        self.t = t0
        self.slept = 0.0

    def clock(self):
        return self.t

    def sleep(self, s):
        self.t += s
        self.slept += s

    def render(self, s):
        self.t += s


NIGHT = {"quiet_on": True, "quiet_start": "22:00", "quiet_end": "07:00", "quiet_load": 60, "quiet_max_temp": 75}


def test_standard_is_full_speed_and_cleaned():
    c = RP.clean({})
    assert c == RP.DEFAULT_STANDARD and RP.is_full(c) and RP.short(c) == "Full speed"
    assert RP.short(None) == "Full speed"
    c = RP.clean({"load": 10, "max_temp": 99, "quiet_load": 200, "quiet_start": "x", "when_done": "Shut down"})
    assert (c["load"], c["max_temp"], c["quiet_load"], c["quiet_start"], c["when_done"]) == (40, 85, 100, "22:00",
                                                                                             "shutdown")
    assert RP.clean({"load": "1e999"})["load"] == 100                     # never an error on a hand-written file
    assert set(RP.job_value({"when_done": "sleep"})) == set(RP.JOB_KEYS)  # the queue's choice is not a job's
    assert not RP.is_full({"quiet_on": True, "quiet_load": 60})
    assert RP.is_full({"quiet_on": True, "quiet_load": 100, "quiet_max_temp": 0})


def test_quiet_hours_across_midnight_and_inside_a_day():
    c = RP.clean(dict(NIGHT, load=90, max_temp=0))
    assert RP.limits_at(c, _at(21, 59)) == (90, 0)
    assert RP.limits_at(c, _at(22, 0)) == (60, 75)
    assert RP.limits_at(c, _at(0, 30)) == (60, 75)
    assert RP.limits_at(c, _at(6, 59)) == (60, 75)
    assert RP.limits_at(c, _at(7, 0)) == (90, 0)
    day = RP.clean(dict(c, quiet_start="12:00", quiet_end="13:00"))
    assert RP.in_quiet(day, _at(12, 30)) and not RP.in_quiet(day, _at(13, 0)) and not RP.in_quiet(day, _at(23))
    assert not RP.in_quiet(RP.clean(dict(c, quiet_end="22:00")), _at(22, 30))      # start = end: no quiet hours


def test_a_film_that_crosses_22_and_07_switches_by_itself():
    """Frames of 60 s from 21:30 to past 07:00 at full speed by day, 50 % in the quiet hours: no rest before 22:00,
    a rest as long as the frame from 22:00, none again from 07:00; the wall time is what wall_seconds says."""
    ft = FakeTime(_at(21, 30))
    p = RP.Pacer(dict(NIGHT, quiet_load=50, quiet_max_temp=0), clock=ft.clock, sleep=ft.sleep, gpu=lambda: None,
                 log=lambda s: None)
    rests, starts = [], []
    while ft.t < _at(7, 30, day=16):
        p.guard()
        starts.append(ft.t)
        ft.render(60.0)
        rests.append((starts[-1], p.after_frame(60.0)))
    before = [r for t, r in rests if t + 60 < _at(22)]
    night = [r for t, r in rests if _at(22) <= t + 60 and t + 60 < _at(7, day=16)]
    after = [r for t, r in rests if t + 60 >= _at(7, day=16)]
    assert before and all(r == 0 for r in before)
    assert night and all(r == pytest.approx(60.0) for r in night)
    assert after and all(r == 0 for r in after)
    busy = 60.0 * len(rests)
    assert ft.t - _at(21, 30) == pytest.approx(RP.wall_seconds(busy, 0, _at(21, 30), p.c), rel=0.01)
    words = []
    p2 = RP.Pacer(NIGHT, clock=ft.clock, sleep=ft.sleep, gpu=lambda: None, log=lambda s: None, say=words.append)
    ft.t = _at(23)
    p2.after_frame(10.0)
    assert words[0] == "resting – quiet hours, 60 %" and words[-1] == ""


@pytest.mark.parametrize("load", [40, 100])
def test_load_40_and_100(load):
    ft = FakeTime(_at(12))
    p = RP.Pacer({"load": load}, clock=ft.clock, sleep=ft.sleep, gpu=lambda: None, log=lambda s: None)
    for t in (5.0, 12.0, 3.0):
        p.guard()
        ft.render(t)
        p.after_frame(t)
    assert 20.0 / (ft.t - _at(12)) == pytest.approx(load / 100.0)
    assert p.rests == (3 if load < 100 else 0)


def test_temperature_waits_until_3_degrees_cooler_and_no_card():
    ft = FakeTime(_at(12))
    temps = iter([82, 82, 81, 80, 79, 78, 77, 76])
    said = []
    p = RP.Pacer({"max_temp": 80}, clock=ft.clock, sleep=ft.sleep, log=lambda s: None, say=said.append,
                 gpu=lambda: {"temp": float(next(temps, 70)), "util": 99.0, "power": 300.0})
    p.guard()
    assert ft.slept == pytest.approx(60.0) and p.cools == 1 and p.cooled == pytest.approx(60.0)
    assert said[0].startswith("waiting for the card to cool: 82 °C") and said[-1] == ""
    # in the quiet hours their own max applies
    ft.t = _at(23)
    p2 = RP.Pacer(NIGHT, clock=ft.clock, sleep=ft.sleep, log=lambda s: None,
                  gpu=lambda: {"temp": 74.0, "util": 1.0, "power": 1.0})
    p2.guard()
    assert p2.cools == 0
    p3 = RP.Pacer(NIGHT, clock=ft.clock, sleep=ft.sleep, log=lambda s: None,
                  gpu=iter([{"temp": 76.0}, {"temp": 72.0}]).__next__)
    p3.guard()
    assert p3.cools == 1
    # no NVIDIA card: one note, never an error, no wait
    notes = []
    p4 = RP.Pacer({"max_temp": 75}, clock=ft.clock, sleep=ft.sleep, gpu=lambda: None, log=notes.append)
    p4.guard()
    p4.guard()
    assert len(notes) == 1 and RP.NO_GPU_WORDS in notes[0]
    assert RP.parse_gpu("") is None and RP.parse_gpu("71, 90, 250.1")["temp"] == 71.0


def test_stop_during_a_rest_ends_it_at_once():
    ft = FakeTime(_at(12))
    ticks = []

    def stop():
        ticks.append(ft.t)
        return len(ticks) > 3

    p = RP.Pacer({"load": 40}, clock=ft.clock, sleep=ft.sleep, gpu=lambda: None, stop=stop, log=lambda s: None)
    with pytest.raises(RP.Stopped):
        p.after_frame(100.0)                    # a rest of 150 s
    assert ft.slept <= 3.0


def test_expected_time_counts_the_rests():
    assert RP.wall_seconds(3600, 0, _at(12), {"load": 50}) == pytest.approx(7200, rel=1e-3)
    # a night queue starting at 22:00: 2 h of card work at 60 % = 3 h 20 min, all inside the quiet hours
    assert RP.wall_seconds(7200, 0, _at(22), NIGHT) == pytest.approx(12000, abs=1)
    # set-up and encoding (cpu) get no rests
    assert RP.wall_seconds(3600, 600, _at(12), {"load": 50}) == pytest.approx(7800, rel=1e-3)


def test_words():
    assert RP.short({"load": 70, "max_temp": 80}) == "70 % · 80 °C"
    assert RP.short(dict(NIGHT, load=100)) == "Full · quiet 22:00–07:00"
    assert RP.short(dict(NIGHT, load=70, max_temp=80)) == "70 % · 80 °C · quiet 22:00–07:00"
    assert RP.long_words(dict(NIGHT)) == ("Full speed, no temperature limit; quiet hours 22:00–07:00: 60 % load, "
                                          "max 75 °C")
    q = RP.quiet_always(NIGHT)
    assert (q["load"], q["max_temp"], q["quiet_on"]) == (60, 75, False)


def test_end_of_the_queue_only_on_windows_with_a_cancellable_warning():
    log = []
    assert RP.end_queue("nothing", lambda: False, log=log.append) == "nothing"
    assert RP.end_queue("shutdown", lambda: False, log=log.append, windows=False) == "would shutdown"
    assert "nothing happens here" in log[-1]
    cmd = RP.shutdown_command()
    # /t 0: Windows takes any delay above 0 as /f (programs with unsaved work closed without asking)
    assert cmd[1:4] == ["/s", "/t", "0"] and "/f" not in cmd and os.path.basename(cmd[0]).startswith("shutdown")
    assert len(cmd[5]) < 512 and cmd[5].isascii()
    ran, slept = [], []
    ft = FakeTime(_at(6))
    # shut down: the 2-minute warning here, then Windows' shut-down
    got = RP.end_queue("shutdown", lambda: False, log=log.append, clock=ft.clock, sleep=ft.sleep, windows=True,
                       run=lambda c: ran.append((ft.t, c)) or True)
    assert got == "shutdown" and ran == [(pytest.approx(_at(6) + 120), RP.shutdown_command())]
    # cancelled after 30 s (the app's Cancel, or a new render started): Windows is never asked
    ran.clear()
    ft = FakeTime(_at(6))
    got = RP.end_queue("shutdown", lambda: ft.slept >= 30, log=log.append, clock=ft.clock, sleep=ft.sleep,
                       windows=True, run=lambda c: ran.append(c) or True)
    assert got == "cancelled" and ran == [] and ft.slept == pytest.approx(30)
    # Windows refuses: one log line, never an error
    ft = FakeTime(_at(6))
    assert RP.end_queue("shutdown", lambda: False, log=log.append, clock=ft.clock, sleep=ft.sleep, windows=True,
                        run=lambda c: False) == "failed"
    # a failing shutdown.exe whose message is not in the PC's code page: no error
    assert RP._run_windows([sys.executable, "-c", "import sys; sys.stdout.buffer.write(bytes([0x81, 0x8d])); "
                                                  "sys.exit(1190)"]) is False
    # sleep: after the same wait, then the PC sleeps; cancelled: it does not
    ft = FakeTime(_at(6))
    got = RP.end_queue("sleep", lambda: False, clock=ft.clock, sleep=ft.sleep, windows=True,
                       suspend=lambda: slept.append(ft.t) or True, log=log.append)
    assert got == "sleep" and slept == [pytest.approx(_at(6) + 120)]
    ft = FakeTime(_at(6))
    got = RP.end_queue("sleep", lambda: ft.slept > 100, clock=ft.clock, sleep=ft.sleep, windows=True,
                       suspend=lambda: slept.append(ft.t) or True, log=log.append)
    assert got == "cancelled" and len(slept) == 1


def test_the_render_kit_uses_this_file():
    """One set of rules: kit_run.py takes them from core/render_pace.py (the kit zip carries a copy of the file)."""
    spec = importlib.util.spec_from_file_location("kit_run_0567", os.path.join(ROOT, "site", "render_kit",
                                                                               "kit_run.py"))
    kr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(kr)
    assert os.path.samefile(kr.render_pace.__file__, RP.__file__)
    for name in ("clean", "in_quiet", "limits_at", "wall_seconds", "parse_gpu", "read_gpu"):
        assert getattr(kr, name).__code__ is getattr(kr.render_pace, name).__code__
    assert issubclass(kr.Pacer, kr.render_pace.Pacer) and kr.Stopped is kr.render_pace.Stopped
    import sys
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    try:
        import make_site_projects as msp
    except ImportError as exc:                     # its own imports are optional on a chat machine
        pytest.skip(str(exc))
    finally:
        sys.path.pop(0)
    assert os.path.samefile(msp.APP_FILES["render_pace.py"], RP.__file__)
