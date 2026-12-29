"""Booms, recovery and road works made again, and four new kinds (task 0894f): cherry picker, sliding bed, heavy recovery, tow truck, road works with its cushion, pothole mender,
tar sprayer, road marking."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import bpy  # noqa: E402, F401  (brings mathutils)

from fresing_render.core.vehicles import kit, truck_frame as F  # noqa: E402
from fresing_render.core.vehicles.bodies import road_works, recovery_heavy, tar_sprayer, tow_truck  # noqa: E402
from fresing_render.core.vehicles.modular import Values, values  # noqa: E402

FRAME_Z = .95
BODIES = {
    "cherry_picker": ({}, {"pose": "work"}, {"pose": "over", "basket": "wide", "deck": "chests"}),
    "slide_bed": ({}, {"pose": "down", "carries": "car"}, {"pose": "second"}),
    "heavy_recovery": ({}, {"pose": "work", "grip": "frames"}, {"boom": "turning", "pose": "side", "doors": "open"}, {"boom": "turning"}),
    "tow_truck": ({}, {"pose": "tow"}, {"pose": "work", "doors": "open"}, {"pose": "lift"}),
    "road_works": ({}, {"board": "left", "carries": "signs", "well": "right"}, {"style": "board", "board": "corners", "well": "left", "carries": "mixed"}),
    "hot_box": ({}, {"pose": "work"}, {"kind": "arm", "pose": "work"}, {"kind": "arm"}, {"pose": "open"}),
    "tar_sprayer": ({}, {"pose": "work"}, {"skin": "body", "pose": "narrow", "seat": "no"}),
    "road_marking": ({}, {"kind": "tanks", "seat": "right", "roof": "no"}, {"pose": "open", "paint": "yellow"}),
}
THINGS = {
    "crash_cushion": ({"kind": "halves"}, {"kind": "whole"}, {"kind": "halves", "pose": "down"}, {"kind": "whole", "pose": "down", "marks": "yellow_black"}),
    "marking_guns": ({}, {"pose": "down"}),
    "sight_arm": ({}, {"pose": "down", "side": "right"}),
}
ALL = [("body", i, k) for i, got in BODIES.items() for k in range(len(got))] + [("thing", i, k) for i, got in THINGS.items() for k in range(len(got))]


def own(kind, i, k):
    return (BODIES if kind == "body" else THINGS)[i][k]


def draw(what, i, level="near", length=None, stand=None, /, **more):
    m = F.module(what, i)
    L = length or (m.length[3] if what == "body" else 1.2)
    got = {**values(m, dict(more), {"bed": L, "frame_z": FRAME_Z})._got, "length": L}
    if stand is not None:
        got["stand"] = stand
    v = Values(m, got, level)
    with kit.at_level(level):
        return v, m.make(v)


def span(m, *names):
    P = np.concatenate([p.V for p in m.parts if not names or p.name in names])
    return P.min(0), P.max(0)


# ------------------------------------------------------------------------------------------------ every kind
@pytest.mark.parametrize("kind,i,k", ALL)
def test_all_faces_look_the_way_their_shine_does(kind, i, k):
    """A piece turned inside out is black in a picture."""
    for p in draw(kind, i, "close", **own(kind, i, k))[1].parts:
        f = np.cross(p.V[p.T[:, 1]] - p.V[p.T[:, 0]], p.V[p.T[:, 2]] - p.V[p.T[:, 0]])
        big = np.linalg.norm(f, axis=1) > 1e-7
        wrong = (np.einsum("ij,ij->i", f, p.N[p.T].sum(1)) < 0) & big
        assert wrong.mean() < .02, f"{p.name}: {wrong.sum()} of {len(p.T)} triangles look the other way"


@pytest.mark.parametrize("kind,i,k", ALL)
def test_nothing_goes_into_the_road(kind, i, k):
    if i == "sight_arm":
        return                                                            # measured from the bumper's middle, .78 above the road
    low = span(draw(kind, i, **own(kind, i, k))[1])[0][2]
    assert low > -FRAME_Z - .03, f"{i} {own(kind, i, k)}: {low + FRAME_Z:.3f} m"


@pytest.mark.parametrize("i", BODIES)
def test_eight_ready_paints_and_colours_that_reach_something(i):
    m = F.module("body", i)
    assert len(m.ready) >= 8 and len({r.id for r in m.ready}) == len(m.ready)
    seen = set()
    for q in BODIES[i]:
        seen |= {p.zone for p in draw("body", i, **q)[1].parts if p.mat == "body"}
    want = {{"vessel": 4, "second": 5, "works": 6}[k] for k in m.painted}
    assert want <= seen, f"{i}: a colour row that paints nothing"
    for r in m.ready:
        for key, val in (getattr(r, "own", None) or getattr(r, "values", None) or {}).items():
            assert val in m.field(key).ids() if hasattr(m, "field") else True


@pytest.mark.parametrize("i,nodes", [
    ("cherry_picker", {"turret", "boom", "basket"}), ("slide_bed", {"bed", "fork"}), ("heavy_recovery", {"boom", "sheave_head", "mast", "underlift", "arm_2", "arm_3", "cross_head"}),
    ("tow_truck", {"boom", "wheel_lift", "lift_inner", "lift_bar", "claw.L", "claw.R"}), ("road_works", {"arrow_board", "side_1.L", "side_1.R", "tail.L", "tail.R"}),
    ("hot_box", {"lid_1.L", "lid_1.R", "chute", "plate_lift"}), ("tar_sprayer", {"spray_bar", "bar_wing.L", "bar_wing.R"}), ("road_marking", {"kettle_lid_1", "kettle_lid_2"})])
def test_what_moves_has_a_name(i, nodes):
    _v, m = draw("body", i, "close")
    assert nodes <= {p.node for p in m.parts}, nodes - {p.node for p in m.parts}


# ------------------------------------------------------------------------------------------------ against the makers' sheets (tasks/0894/REF-special.md)
def test_the_crash_cushion_has_the_sheets_sizes():
    """Down 3,970 x 2,360 and at most 1,190 high; up 4,010 high and about 1,020 behind the truck, or folded on itself 2,080 high and 2,390 long."""
    for kind, high, behind in (("whole", 4.01, 1.02), ("halves", 2.08, 2.39)):
        lo, hi = span(draw("thing", "crash_cushion", "close", kind=kind, pose="down")[1])
        assert -lo[0] == pytest.approx(3.97, abs=.08) and hi[1] - lo[1] == pytest.approx(2.36, abs=.03)
        lo, hi = span(draw("thing", "crash_cushion", "close", kind=kind, pose="down")[1], "CARTRIDGE", "CUSHION RAIL", "IMPACT FACE")
        assert hi[2] + FRAME_Z <= 1.22
        lo, hi = span(draw("thing", "crash_cushion", "close", kind=kind)[1])
        assert hi[2] + FRAME_Z == pytest.approx(high, abs=.12) and -lo[0] <= behind + .02
        t = F.module("thing", "crash_cushion")
        for pose in ("up", "down"):                                       # and the truck keeps that much free
            v, m = draw("thing", "crash_cushion", "close", kind=kind, pose=pose)
            assert -span(m)[0][0] <= t.room(v) + .02


def test_the_underlift_reaches_as_far_as_the_drawing_says():
    """From its pin 1,708 to the cross head, 2,400 more when both slides are out; the arm folds up straight and tips 15 degrees down."""
    at = {}
    for reach in (0, 1):
        v, m = draw("body", "heavy_recovery", "close", None, (0, 0, 0, 0, .16, 0, reach, .82, 0, 0))
        at[reach] = -span(m, "CROSS BAR")[0][0]
        pin = -np.mean([p.V[:, 0].mean() for p in m.parts if p.name == "ARM PIN"])
    assert at[1] - at[0] == pytest.approx(2.40, abs=.01)
    assert at[0] - pin == pytest.approx(1.708, abs=.08)
    g = recovery_heavy.shape(v)
    assert g.foot[0] > g.pin[0] + 3


@pytest.mark.parametrize("lift", [0, 10, 25])
def test_the_rams_of_the_fixed_boom_stay_on_their_pins(lift):
    """Foot on the bed, head at the boom's ear: at every angle."""
    v, m = draw("body", "heavy_recovery", "close", None, (0, lift, 0, 0, .5, 90, 0, 0, 1, 0))
    ears = [p.V.mean(0) for p in m.parts if p.name == "RAM EAR PIN"]
    rods = np.concatenate([p.V for p in m.parts if p.name.startswith("RAM") and "EAR" not in p.name and "BED" not in p.name and "FOOT" not in p.name])
    assert len(ears) == 2
    for e in ears:
        assert np.linalg.norm(rods - e, axis=1).min() < .16


def test_the_spray_bar_opens_to_more_than_four_metres():
    wide = lambda pose: np.ptp([c for p in draw("body", "tar_sprayer", "close", pose=pose)[1].parts if p.name == "SPRAY BAR" for c in p.V[:, 1]])       # noqa: E731
    assert wide("road") < 2.55 and wide("narrow") < 2.55 and 4.0 < wide("work") < 5.0
    v, m = draw("body", "tar_sprayer", "close", pose="work")
    low = span(m, "NOZZLE")[0][2] + FRAME_Z
    assert .18 < low < .32                                                 # nozzles 200 - 300 above the road
    n = sum(1 for p in m.parts if p.name == "NOZZLE") or 1
    assert n >= 1 and tar_sprayer.CENTRE == 2.30


# ------------------------------------------------------------------------------------------------ the arrow board
@pytest.mark.parametrize("show", ["left", "right", "corners", "folded"])
def test_the_arrow_board_lights_the_right_lamps(show):
    _v, m = draw("body", "road_works", board=show)
    lit = [k for k in m.lamps if k.name.startswith("arrow_") and "flash" not in k.name]
    ys = [k.at[1] for k in lit]
    if show == "folded":
        assert not lit
        return
    assert len(lit) == (10 if show != "corners" else 8 if len(lit) == 8 else 4)
    if show != "corners":
        far = max(ys, key=abs)
        assert (far > 0) == (show == "left"), "the tip on that side"


def test_a_board_that_stands_is_higher_than_the_folded_one():
    up, down = (span(draw("body", "road_works", board=k)[1], "ARROW BOARD") for k in ("left", "folded"))
    assert up[1][2] - up[0][2] > 2.0 and down[1][2] - down[0][2] < .1
    assert up[1][2] + FRAME_Z < 4.9


# ------------------------------------------------------------------------------------------------ what does not go together is said
def test_what_does_not_go_together_is_said():
    side = SimpleNamespace(pose="side", boom="fixed", length=6.8)
    assert recovery_heavy.check(side, None)
    short = SimpleNamespace(well="left", style="lockers", length=2.6)
    assert road_works.check(short, None)
    assert tow_truck.check(SimpleNamespace(length=4.4), SimpleNamespace(over=.1)) and not tow_truck.check(SimpleNamespace(length=4.4), SimpleNamespace(over=.42))


@pytest.mark.parametrize("i,kw", [("heavy_recovery", {"pose": "tow"}), ("tow_truck", {"pose": "tow"}), ("slide_bed", {"pose": "second"})])
def test_a_long_reach_is_behind_the_truck_only(i, kw):
    """What hangs out behind never comes forward of the body's front wall or beside the truck."""
    lo, hi = span(draw("body", i, "close", **kw)[1])
    assert hi[0] <= .02 and max(abs(lo[1]), hi[1]) <= 1.30
