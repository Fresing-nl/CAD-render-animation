"""Task 0691 (0664 rows 8, 9, 10, 21 and the owner's choice 4): the lifting words on the plan sheet.

* Row 8: a sling leg that is red because it hangs more than 60° from vertical says so ("the leg is 66° from vertical,
  above 60° it is not rated"), not "29 % of its WLL – red, your limit is 90 %".
* Choice 4: the sheet prints each sling leg's force and angle as hung, in the sheet's units – checked with 0664's two
  hand-checked cases (L: the pipe, legs 1.59 t at 32° and 0.92 t at 66°; E: the pump skid, 7.635 t on two legs).
* Row 10: a gear row over 100 % says "over its WLL" in words, and a sheet whose load is not hung says that the use %
  is the gear window's own figure and the checks come with Hang on the hook.
* Row 21: the sheet's Chart line names the Crane use row's worst frame, not the nearest step's.
* Row 9: the parts a load only rests on (saddles under a pipe in the same CAD assembly) are found; a skid's frame is not.
"""

from __future__ import annotations

import math
import os

import pytest

from fresing_render.core import lifting, lifting_load as LL, lifting_path as P
from fresing_render.core import lifting_gear_list as GL
from fresing_render.core import lifting_set as LSET
from fresing_render.core import lifting_sheet as SH

from test_lifting_gear_list import _words
from test_lifting_path import _crane, _rows

G = lifting.G


# ---------------------------------------------------------------------------------------------------------------------
# 0664's case L: the pipe on two legs, A 32° and B 66° from vertical (hand check: 1.59 t and 0.92 t)

H = 2.0                                           # m: the hook over the lift points
PIPE_T = 1.722                                    # t: pipe 1.12 t + two saddles 0.30 t (0664's hand check)


def _case_l(leg_wll=3200.0):
    a = (-H * math.tan(math.radians(32.0)), 0.0, 0.0)
    b = (H * math.tan(math.radians(66.0)), 0.0, 0.0)
    hook = (0.0, 0.0, H)
    res = lifting.two_leg(PIPE_T * 1000.0, a, b, hook, leg_wll=leg_wll)
    forces, angles = res.details["force"], res.details["angle"]
    legs = [{"name": n, "force": f, "angle": ang, "length": ln, "planned": f, "taut": True}
            for n, f, ang, ln in zip("AB", forces, angles, res.details["length"])]
    # as blender/lifting_rig.results stores a hang's checks
    chk = [{"check": res.check, "title": res.title, "status": res.status, "use": res.use, "message": res.message,
            "words": res.words, "parts": [{"title": p.title, "status": p.status, "use": p.use, "message": p.message}
                                          for p in res.parts]}]
    return res, chk, legs


def test_case_l_by_hand():
    res, _chk, legs = _case_l()
    fa, fb = (lg["force"] / G / 1000.0 for lg in legs)
    assert fa == pytest.approx(1.59, abs=0.005) and fb == pytest.approx(0.92, abs=0.005)
    # 0664's hand check: the legs' vertical parts add up to the load, the horizontal ones cancel
    assert fa * math.cos(math.radians(32)) + fb * math.cos(math.radians(66)) == pytest.approx(PIPE_T, abs=1e-6)
    assert fa * math.sin(math.radians(32)) == pytest.approx(fb * math.sin(math.radians(66)), abs=1e-6)
    assert res.status == lifting.RED


def test_a_red_leg_says_its_angle():
    """0664 row 8: before, the sentence was 'Sling leg B WLL: 29 % of its WLL – red, your limit is 90 %'."""
    it, charts, poses = _crane("AT-40")
    _res, chk, legs = _case_l()
    plan = P.Plan(load_kg=PIPE_T * 1000.0, hung=True, rig_checks=chk, rig_legs=legs)
    row = _rows(P.Checks(it.data, charts, plan), poses["Working"])["C2"]
    assert row.status == lifting.RED
    assert row.words == "Sling leg B WLL: 29 % of its WLL – red: the leg is 66° from vertical, above 60° it is not rated."
    assert "your limit is 90 %" not in row.words


def test_leg_reason_only_for_a_steep_leg():
    legs = [{"name": "A", "angle": 32.0}, {"name": "B", "angle": 66.0}]
    red = {"title": "Sling leg A WLL", "status": lifting.RED, "use": 0.5}
    assert P.leg_reason(red, legs) == ""                    # leg A is not steep: red for another reason
    assert "66°" in P.leg_reason(dict(red, title="Sling leg B WLL"), legs)
    assert P.leg_reason(dict(red, use=1.3), legs) == ""     # red by its use: the % says it
    assert P.leg_reason(dict(red, status=lifting.AMBER), legs) == ""
    assert P.leg_reason({"title": "Shackle B WLL", "status": lifting.RED, "use": 0.5}, legs) == ""
    assert P.leg_reason(red, [{"name": "A", "angle": 59.0}]) == ""
    assert P.leg_reason({"title": "Sling legs, 3-leg", "status": lifting.RED, "use": None},
                        [{"name": "1", "angle": 61.0}]).startswith("the leg is 61° from vertical")


def test_the_sheet_prints_leg_forces_and_angles_case_l():
    _res, _chk, legs = _case_l()
    info = SH.Info(title="Lift plan – PIPE.ASM", hung=True, legs=legs)
    text = _words(SH.sheet_pdf(info, [], "A4"))
    assert "Sling legs as hung" in text and "Angle from vertical" in text
    assert "1.59 t (15.6 kN)" in text and "32.0°" in text
    assert "0.92 t (9.0 kN)" in text and "66.0°" in text and "not rated" in text


def test_the_sheet_prints_leg_forces_case_e_in_the_users_units():
    """0664's case E: the pump skid, 7.635 t on two legs (rated 2.24 t: 2 t × 0.80 choke × 1.4, use 341 %).
    By hand at 30° from vertical: each leg 7.635 / 2 / cos 30° = 4.408 t."""
    a, b, hook = (-1.0, 0.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0 / math.tan(math.radians(30.0)))
    res = lifting.two_leg(7635.0, a, b, hook)
    f = res.details["force"][0]
    assert f / G / 1000.0 == pytest.approx(7.635 / 2 / math.cos(math.radians(30)), abs=1e-6)
    legs = [{"name": n, "force": f, "angle": 30.0, "length": 2.0, "planned": f} for n in "AB"]
    text = _words(SH.sheet_pdf(SH.Info(legs=legs), [], "A4"))
    assert "4.41 t (43.2 kN)" in text and "30.0°" in text
    from fresing_render.core import units as U
    imperial = _words(SH.sheet_pdf(SH.Info(legs=legs, units=U.IMPERIAL_CHOICE), [], "A4"))
    assert "4.41 t" not in imperial and " lb" in imperial and "kip" in imperial


def test_the_gear_table_says_over_and_not_hung():
    """0664 row 10: 'Round sling … use 341 %' on a sheet whose Sling legs check is grey 'not hung'."""
    gr = GL.gear(LSET.template("4 legs"), 30.0, 20000.0)       # far over the rating
    assert "bad" in GL.marks(gr)
    text = _words(SH.sheet_pdf(SH.Info(gear=gr, hung=False), [], "A4"))
    assert "302 %" in text and "over" in text.split("302 %")[1][:10] and "3 items over their WLL (red)" in text
    flat = " ".join(text.split())
    assert "Hang on the hook" in flat and "gear window's own figure" in flat
    hung = _words(SH.sheet_pdf(SH.Info(gear=gr, hung=True), [], "A4"))
    assert "over their WLL" in hung and "gear window's own figure" not in " ".join(hung.split())


# ---------------------------------------------------------------------------------------------------------------------
# row 21: one worst-moment frame

def test_the_chart_line_names_the_crane_use_rows_frame():
    pytest.importorskip("bpy")
    from fresing_render.blender import lifting_plan as LPL

    class St:
        def __init__(self, frame):
            self.frame, self.readout = frame, {"chart": "SAMPLE", "boom": 12.8, "row": 8.0}

    c1 = P.Row("C1", "Crane use", lifting.OK, 0.14, t=187.0)
    read = lambda f: {"chart": "SAMPLE", "boom": 12.8, "row": 8.0}           # noqa: E731
    line = LPL.chart_line([c1], [St(None), St(168.0)], None, "m", read=read)
    assert "frame 187" in line and "168" not in line and "the worst moment" in line
    # without a reader (no checked path): the nearest step, named by its own frame
    assert "frame 168" in LPL.chart_line([c1], [St(None), St(168.0)], None, "m")


# ---------------------------------------------------------------------------------------------------------------------
# row 9: parts the load rests on

PIPE = ("PIPE", (0.0, -0.305, 0.5), (6.0, 0.305, 1.11))
SADDLES = [("SADDLE:1", (1.0, -0.4, 0.0), (1.3, 0.4, 0.7)), ("SADDLE:2", (4.7, -0.4, 0.0), (5.0, 0.4, 0.7))]


def test_saddles_under_a_pipe_are_found():
    got = LL.resting_on([PIPE] + SADDLES)
    assert got == ["SADDLE:1", "SADDLE:2"] and LL.counted(got) == "SADDLE ×2"


def test_a_skid_frame_or_a_load_on_the_floor_is_not_a_support():
    assert LL.resting_on([("PUMP", (0.2, 0.2, 0.3), (1.5, 1.0, 1.5)), ("FRAME", (0, 0, 0), (2.0, 1.2, 0.3))]) == []
    assert LL.resting_on([("BOX", (0, 0, 0), (2, 1, 1)), ("LUG", (0.5, 0.4, 0.9), (0.6, 0.6, 1.2))]) == []
    assert LL.resting_on([PIPE]) == []
    beside = ("BLOCK", (7.0, -0.4, 0.0), (7.3, 0.4, 0.4))               # on the floor, but not under the pipe
    assert LL.resting_on([PIPE, beside]) == []
    assert LL.counted(["SADDLE v3", "Block 2", "Block 3", "LUG"]) == "SADDLE, Block ×2, LUG"


def test_leave_them_out_in_blender():
    bpy = pytest.importorskip("bpy")
    import fresing_render
    os.environ["FRESING_LIFTING_UNDERSTOOD"] = "1"
    mine = not hasattr(bpy.types.Scene, "fresing")
    if mine:
        fresing_render.register()
    try:
        bpy.ops.wm.read_homefile(use_empty=True)
        from fresing_render.blender import build, lifting as BL, ops_lifting, ui_lifting
        sc = bpy.context.scene

        def box(name, lo, hi):
            me = bpy.data.meshes.new(name)
            (x0, y0, z0), (x1, y1, z1) = lo, hi
            vs = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1),
                  (x0, y1, z1)]
            me.from_pydata(vs, [], [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)])
            ob = bpy.data.objects.new(name, me)
            ob[build.PROP_KIND] = "part"
            ob[build.PROP_NAME] = name
            sc.collection.objects.link(ob)
            return ob
        objs = [box(n, lo, hi) for n, lo, hi in [PIPE] + SADDLES]
        bpy.context.view_layer.update()
        ld = BL.new_load(sc, objs, "PIPE.ASM")
        under = ui_lifting.resting_parts(ld)
        assert [o.name for o in under] == ["SADDLE:1", "SADDLE:2"]
        assert ui_lifting.rest_names(under) == "SADDLE ×2"
        before = ld.volume
        assert ops_lifting.leave_out(sc, ld, [o.name for o in under]) == ""
        assert [o.name for o in BL.load_parts(ld)] == ["PIPE"]
        assert ld.volume < before and ui_lifting.resting_parts(ld) == []
        assert "Nothing to leave out" in ops_lifting.leave_out(sc, ld, ["SADDLE:1"])
    finally:
        bpy.ops.wm.read_homefile(use_empty=True)
        if mine:
            fresing_render.unregister()
