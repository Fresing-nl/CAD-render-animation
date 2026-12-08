"""Task 0532b: the cable-lay test line (tools/make_test_lay.py -> tests/data/test_lay.step, copy in the extension): a
carousel with a loading arm, two tensioners in a row, two deck rollers, a stern chute and a quadrant on the workboat's
deck. The line drawn on it with plain clicks: tests/test_paths_lay.py."""
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "tools"))

import make_test_lay as maker  # noqa: E402
from fresing_render.importer import step_reader  # noqa: E402

STEP = os.path.join(HERE, "data", "test_lay.step")
ONE_EACH = ("HULL", "CAROUSEL BASE", "TURNTABLE", "INNER CORE", "RIM FENCE", "CABLE COIL", "SLEW POST", "LOADING ARM",
            "GUIDE PIN", "GUIDE SHEAVE", "STERN CHUTE", "CHUTE STAND", "QUADRANT", "QUADRANT PIN", "QUADRANT PEDESTAL")


def test_the_shipped_copy_is_the_test_data():
    with open(os.path.join(ROOT, "fresing_render", "data", "test_lay.step"), "rb") as a, open(STEP, "rb") as b:
        assert a.read() == b.read(), "copy tests/data/test_lay.step to fresing_render/data/"
    assert os.path.getsize(STEP) < 1024 * 1024


@pytest.fixture(scope="module")
def info(tmp_path_factory):
    return step_reader.read_step(STEP, str(tmp_path_factory.mktemp("lay")), "draft")


def names(info, kind):
    return [n["name"] for n in info["nodes"] if n["kind"] == kind]


def test_every_station_is_there_once_or_as_often_as_drawn(info):
    parts = names(info, "part")
    for name in ONE_EACH:
        assert parts.count(name) == 1, name
    assert parts.count("CABLE ROLLER") == 4                    # two per tensioner
    assert parts.count("DECK ROLLER") == 2 and parts.count("DECK ROLLER STAND") == 2
    assert "CABLE" not in parts                                # the cable is drawn by the user, not in the file
    asms = names(info, "assembly")
    for name in ("TEST.LAY", "CAROUSEL.ASM", "ARM.ASM", "QUADRANT.ASM"):
        assert asms.count(name) == 1, name
    assert asms.count("TENSIONER.ASM") == 2
    assert len(parts) == 253
    for n in info["nodes"]:
        if n["kind"] == "part":
            assert n["color"] is not None, n["name"]          # one solid each: the colour reads back


def test_the_numbers_say_where_the_cable_runs():
    n = maker.NUMBERS
    assert n["line_z"] == 4500.0 and n["cable_diameter"] == 120.0
    # the tensioners' cable rollers and the chute's top lie exactly on the line's underside / middle (F2 on purpose)
    assert n["tensioner_rollers_x"] == [14200.0, 11400.0, 10400.0, 7600.0]
    assert n["chute_centre"][2] + n["chute_r"] == n["line_z"]
    # the cable comes off the carousel's top layer at y = 0, heading aft
    c = np.array(n["carousel_centre"])
    assert np.isclose(np.hypot(n["leave_point"][0] - c[0], n["leave_point"][1] - c[1]), n["leave_r"])
    assert n["coil_r"][0] < n["leave_r"] < n["coil_r"][1]
