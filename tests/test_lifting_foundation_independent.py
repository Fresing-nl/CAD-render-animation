"""0858h · independent cases. All distances in m, loads in N. Use only the printed sheet for the hand sums."""

SECS = 12      # until a run has recorded it (task 1022)

import math
from pathlib import Path
import re
import subprocess
import sys

import pytest

from fresing_render.core import lifting_foundation as F

#        OD    wall    length   reduction   flange   grip       size   degrees above deck
CASES = (
    (1.80,    0.020,   18.0,     0.00,       0.08,   "flange",   "S",    0),
    (2.50,    0.026,   32.0,     0.30,       0.09,   "internal", "S",   15),
    (3.90,    0.032,   28.5,     0.60,       0.12,   "flange",   "S",   77),
    (4.80,    0.042,   40.0,     0.20,       0.13,   "internal", "M",   89.95),
    (5.00,    0.045,   52.0,     0.70,       0.15,   "flange",   "M",   30),
    (6.20,    0.055,   61.5,     0.90,       0.16,   "internal", "M",   45),
    (7.00,    0.052,   57.0,     0.00,       0.19,   "flange",   "M",   90),
    (9.50,    0.062,   81.0,     0.50,       0.21,   "internal", "L",   60),
    (10.25,   0.070,   92.4,     1.80,       0.23,   "flange",   "L",   82),
    (11.00,   0.074,   98.0,     1.00,       0.26,   "internal", "L",   90),
)


@pytest.mark.parametrize("case", CASES)
def test_a_vertical_rope_takes_over_only_at_upright(case):
    pile, tool = F.Pile(*case[:5]), F.tool(*case[5:7])
    resting = F.reaction(pile, tool, 0)
    assert resting.check == "C9"
    for angle in (case[7], 89.99, 90):
        row = F.reaction(pile, tool, angle)
        hook = row.value
        heel = row.details["hinge_vector"][1]
        assert row.details["hinge"] == pytest.approx(heel)
        assert hook > 0 and heel >= 0
        assert hook + heel == pytest.approx(resting.details["total"])
        if angle == 90:
            assert heel == 0
            assert hook > resting.value
        else:
            assert hook == pytest.approx(resting.value)
            assert heel > 0


@pytest.mark.parametrize("kind", ["flange", "internal"])
def test_a_large_pile_or_an_inverted_tool_is_refused(kind):
    pile = F.Pile(6, .05, 54, .25, .16)
    with pytest.raises(ValueError):
        F.reaction(pile, F.tool(kind, "S"), 33)
    with pytest.raises(ValueError):
        F.reaction(pile, F.tool(kind, "M"), 33, inverted=True)


@pytest.mark.parametrize("centre", [-0.01, 70, float("nan"), -math.inf, math.inf])
def test_an_outlying_or_unknown_centre_cannot_balance(centre):
    pile = F.Pile(6, .05, 54, .25, .16)
    for angle in (0, 60, 90):
        with pytest.raises(ValueError):
            F.reaction(pile, F.tool("flange", "M"), angle, cog=centre)


@pytest.mark.parametrize("kind", ["ring", "cradle", "guide", "yoke"])
def test_an_accessory_cannot_lift_the_pile(kind):
    with pytest.raises(ValueError):
        F.reaction(F.Pile(6, .05, 54, .25, .16), F.tool(kind, "M"), 45)


@pytest.mark.parametrize("angle", [-.01, 90.01, math.nan])
def test_outside_the_sweep(angle):
    with pytest.raises(ValueError):
        F.reaction(F.Pile(6, .05, 54, .25, .16), F.tool("flange", "M"), angle)


@pytest.mark.parametrize("args", [
    (6, .05, 54, 6, .16),          # closes to a point
    (6, .30, 54, 5.50, .16),       # wall thicker than the small end's radius
    (6, 0, 54, .25, .16),
    (6, .05, 0, .25, .16),
    (6, .05, math.nan, .25, .16),
    (6, .05, 54, .25, math.inf),
])
def test_invalid_shells(args):
    with pytest.raises(ValueError):
        F.reaction(F.Pile(*args), F.tool("flange", "M"), 45)


# Hand sums, taking moments about the *pin* for the heel rather than the heel for the hook.
# First sheet: 9.80665 × [16182.347 × (18.68 − 9.209990) + 9000 × (18.68 − 18.238)] / 18.68
# gives 82540.17 N on the heel. Subtract that from 25182.347 × 9.80665 for the hook.
# Only the kg and stations printed on the ten sheets went into these figures.
BY_HAND = (
    (164414.29, 82540.17), (335910.05, 245840.75), (478858.65, 415242.87),
    (1547022.13, 1003019.16), (1815366.30, 1379803.93), (2885378.68, 2455926.25),
    (5664399.00, 0), (6811923.91, 5819710.58), (8125467.88, 7677842.59), (19888221.13, 0),
)


def _numbers(pattern, sheet):
    match = re.search(pattern, sheet)
    assert match, sheet
    return tuple(map(float, match.groups()))


@pytest.mark.parametrize("case, hand", list(zip(CASES, BY_HAND, strict=True)))
def test_ten_upendings_from_printed_numbers_alone(case, hand):
    sheet = F.sheet(F.Pile(*case[:5]), F.tool(*case[5:7]), case[7])
    m, x, t, y = _numbers(r"Pile ([\d.]+) kg at ([\d.]+) m · tool ([\d.]+) kg at ([\d.]+) m", sheet)
    angle, pin = _numbers(r"C9 · ([\d.]+)° above deck · vertical rope at ([\d.]+) m", sheet)
    shown = _numbers(r"Hook ([\d.]+) N · hinge ([\d.]+) N", sheet)
    assert angle == case[7]
    heel = 0 if angle == 90 else 9.80665 * (m * (pin - x) + t * (pin - y)) / pin
    hook = 9.80665 * (m + t) - heel
    assert shown == pytest.approx((hook, heel), rel=.01)
    assert shown == pytest.approx(hand, rel=.01)


def test_c9_transfer_cannot_be_lost_to_print_rounding():
    pile, head = F.Pile(5, .045, 52, .7, .15), F.tool("flange", "M")
    sheet = F.sheet(pile, head, 89.9999996)
    angle, = _numbers(r"C9 · ([\d.]+)°", sheet)
    hinge, = _numbers(r"hinge ([\d.]+) N", sheet)
    assert hinge > 0 and (angle < 90 or "still on hinge" in sheet.lower())


@pytest.mark.parametrize("at_sea, tandem", [(False, False), (True, False), (True, True)])
def test_unchecked_rows_are_visible_even_when_over_sample_payload(at_sea, tandem):
    sheet = F.sheet(F.Pile(10, .19, 130, 1, .32), F.tool("flange", "L"), 52,
                    afloat=at_sea, tandem=tandem).lower()
    assert "over sample payload" in sheet
    assert "safe" not in sheet
    for item in ("hinge structure", "gripper", "water on pile", "ovalisation"):
        assert f"{item} not checked" in sheet
    if tandem:
        assert "share and skew not checked" in sheet
    if at_sea:
        assert "sea and winch" in sheet


def test_undo_and_redo_each_foundation_move():
    """The bpy module supports undo_push. Isolate the app and its undo stack from the suite."""
    child = Path(__file__).with_name("foundation_undo_child.py")
    repo = Path(F.__file__).resolve().parents[2]
    p = subprocess.run([sys.executable, "-u", str(child), str(repo)], timeout=180,
                       capture_output=True, text=True, errors="replace")
    assert p.returncode == 0 and "Three foundation moves restored" in p.stdout, (p.stdout + p.stderr)[-3000:]
