"""Task 0530 (C1, C3, C5): the program while it plays – marks at every M6, the running line, travel past an axis'
limits, the lesson's real cut – in plain Python (core/cnc_run.py)."""

from fresing_render.core import cnc_run as run
from fresing_render.core import gcode as core

PROG = """G21 G90
T1 M6
G0 X0 Y0 Z5
G1 Z-2 F600
G1 X100 F1200
T2 M6
G0 X-30 Y10
G2 X-10 Y30 I20 J0
M30
"""


def schedule(text=PROG, **kw):
    prog = core.read(text)
    return prog, core.Schedule(prog, core.Timing(tool_change=2.0, **kw))


def test_a_mark_at_every_tool_change():
    _p, sch = schedule()
    marks = run.tool_marks(sch.pieces, 1.0, 25.0)
    assert [(t, line) for _f, t, line in marks] == [(1, 2), (2, 6)]
    assert marks[0][0] == 1.0                               # the program's start
    assert marks[1][0] > marks[0][0]
    assert run.mark_name(2) == "T2 (M6)" and run.is_mark("T2 (M6)")
    assert not run.is_mark("T2") and not run.is_mark("▸ Run G-code program") and not run.is_mark("")


def test_the_running_line_follows_the_moves():
    _p, sch = schedule()
    rows = run.line_rows(sch.pieces, 1.0, 25.0, sch.duration)
    lines = [ln for _f, ln in rows]
    assert lines[:5] == [2, 3, 4, 5, 6] and lines[-1] == 0  # 0: the step is over
    frames = [f for f, _l in rows]
    assert frames == sorted(frames)
    k = run.row_at(frames, frames[2] + 0.1)
    assert lines[k] == 4
    assert run.row_at(frames, 0.0) == -1
    assert lines[run.row_at(frames, frames[-1] + 10)] == 0


def test_next_mark_goes_round():
    assert run.next_mark([], 5) is None
    assert run.next_mark([10.0, 40.0], 1) == 10.0
    assert run.next_mark([10.0, 40.0], 10) == 40.0          # standing on a mark: the next one
    assert run.next_mark([10.0, 40.0], 40) == 10.0          # after the last: the first again


def test_travel_breaches_say_axis_line_and_distance():
    prog, sch = schedule()
    travel = {0: (-20.0, 60.0), 2: (-1.0, 50.0)}
    b = run.travel_breaches([p.move for p in sch.pieces], travel)
    got = {(x.axis, x.line): round(x.past, 3) for x in b}
    assert got[("Z", 4)] == 1.0                             # G1 Z-2 below -1
    assert got[("X", 5)] == 40.0                            # X100 past 60
    assert got[("X", 7)] == 10.0                            # to X-30: its end, 10 below -20 (not its start)
    assert ("X", 8) in got and got[("X", 8)] >= 9.0         # the arc leaves X-30 towards X-10
    assert ("X", 6) not in got                              # (the M6 does not move)
    assert run.breach_text(b[0]).endswith(f"past its travel at line {b[0].line}")
    assert run.breach_text(run.Breach("X", 40.0, 112, 1)) == "X goes 40 mm past its travel at line 112"
    assert run.breach_text(run.Breach("Y", 0.26, 9, -1)) == "Y goes 0.3 mm past its travel at line 9"
    assert run.travel_breaches([p.move for p in sch.pieces], {0: (-100.0, 200.0)}) == []


def test_the_first_five_then_how_many_more():
    many = [run.Breach("X", 40.0, n, 1) for n in range(1, 18)]
    t = run.travel_texts(many)
    assert len(t) == 6 and t[-1] == "and 12 more"
    assert run.travel_texts(many[:5])[-1].startswith("X goes")


def test_an_arc_past_the_travel_between_its_ends():
    # a half circle from (0,0) to (0,20) about (0,10) bulges to x = -10 – its ends stay inside
    prog, sch = schedule("G21 G90\nG0 X0 Y0 Z0\nG3 X0 Y20 I0 J10 F600\nM30\n")
    b = run.travel_breaches([p.move for p in sch.pieces], {0: (-5.0, 5.0)})
    assert [(x.axis, x.line) for x in b] == [("X", 3)] and 4.9 < b[0].past < 5.01


def test_the_lessons_real_cut():
    r = run.lesson_cut(diameter=10.0, flutes=4, vc=120.0, fz=0.05, depth=25.0, pass_depth=5.0, length=60.0)
    assert r["rpm"] == 3820 and r["feed"] == 760 and r["passes"] == 5
    assert 30 <= r["seconds"] <= 45
    from fresing_render.core import toolpath
    assert toolpath.MATERIALS["STEEL"][1] == r["vc"]       # the same steel as Make toolpath's


def test_ini_travel():
    text = """[TRAJ]
LINEAR_UNITS = mm
[AXIS_X]
MAX_VELOCITY = 50
MIN_LIMIT = -400
MAX_LIMIT = 0.001
[AXIS_Z]
MIN_LIMIT = -200
MAX_LIMIT = 0
[AXIS_A]
MIN_LIMIT = -90
MAX_LIMIT = 90
"""
    res = core.read_ini(text)
    assert res["x"]["travel"] == (-400.0, 0.001) and res["z"]["travel"] == (-200.0, 0.0)
    assert "a" not in res                                   # a rotary axis' limits are not a travel here


def test_exact_arc_travel():
    # LinuxCNC 2.9.4 §§4.4.2.12 and 11.5.5 G2/G3, centre format and P turns. Peaks follow from
    # Pythagoras and the four cardinal directions of a circle.
    import math
    import pytest
    for code, axis, bounds, excess in [
        ("G0 X98 Y20\nG3 X98 Y20 I-98 J-20 F600", 0, (-110, 99), math.hypot(98, 20) - 99),
        ("G0 X10\nG3 I-10 J0 P16 F600", 1, (-5, 5), 5),
        ("G18 G0 Z10\nG2 K-10 I0 P16 F600", 0, (-5, 5), 5),
        ("G19 G0 Y10\nG3 J-10 K0 P16 F600", 2, (-5, 5), 5),
    ]:
        breaches = run.travel_breaches(core.read(code + "\nM30").moves, {axis: bounds})
        assert breaches and breaches[0].past == pytest.approx(excess)


def test_change_position_counts():
    # LinuxCNC 2.9.4 §11.6.6.2 M6, the machine can move during the change. Compare
    # against the scheduled changer's position, independent of tip travel.
    from fresing_render.core.toolchange import Changer
    _, sch = schedule("T2 M6\nG0 X10\nM30", changer=Changer(position=(150, 0, 20)))
    assert max(pt[0] for t, pt in sch.samples(24)) == 150
    assert run.travel_breaches(sch.pieces, {0: (0, 100)}) == [run.Breach("X", 50, 1, 1)]


def test_small_overrun_has_nonzero_text():
    breach, = run.travel_breaches(core.read("G0 X0.02\nM30").moves, {0: (-1, 0)})
    assert "0.02 mm" in run.breach_text(breach)
