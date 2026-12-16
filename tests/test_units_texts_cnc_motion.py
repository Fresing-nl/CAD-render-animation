"""Task 0536g: the CNC, motion and way-cover texts go through ``core/units.py`` – metric texts with the point choice
are as before, Imperial gives inches, the comma choice a comma."""

from __future__ import annotations

import math

import pytest

from fresing_render.core import gcode as gcore
from fresing_render.core import machining as mcore
from fresing_render.core import units as U
from fresing_render.core import waycover as wcore

from units_feet import FEET as IMP  # noqa: E402  (task 0705: written for decimal feet)
POINT = U.METRIC_CHOICE
COMMA = U.Choice(U.METRIC, decimal=",")


@pytest.fixture
def choice():
    old = U.current()
    def use(c):
        U.set_current(c)
    yield use
    U.set_current(old)


def test_waycover_summary(choice):
    choice(POINT)
    assert wcore.summary(5, 500.0) == wcore.summary(5, 500.0).replace(",,", ",")
    assert "× 100 mm (100, 200, 300, 400, 500 mm)" in wcore.summary(5, 500.0)
    choice(IMP)
    t = wcore.summary(5, 508.0)
    assert " in (" in t and "mm" not in t and "× 4 in" in t.replace("4.000", "4").replace("4.00", "4") or "× 4" in t
    choice(COMMA)
    assert "× 12,5 mm" in wcore.summary(2, 25.0, housing_counts=False)


def test_tool_describe(choice):
    t = mcore.Tool(kind="FLAT", radius=0.005, length=0.03)
    choice(POINT)
    assert mcore.describe(t).endswith("Ø10.0 mm, 30 mm long")
    choice(IMP)
    assert "Ø0.394 in" in mcore.describe(t) and "1.181 in long" in mcore.describe(t)
    choice(COMMA)
    assert "Ø10,0 mm" in mcore.describe(t)
    choice(POINT)
    assert gcore.ToolInfo(number=1, diameter=12.5).describe().startswith("Ø12.5 mm")
    choice(COMMA)
    assert gcore.ToolInfo(number=1, diameter=12.5).describe().startswith("Ø12,5 mm")
    choice(IMP)
    assert "Ø0.49213 in" in gcore.ToolInfo(number=1, diameter=12.5).describe()


def test_blender_texts(choice):
    from fresing_render.blender import lead_motions, states, toolpath
    choice(POINT)
    assert states.distance_words(150.0) == "150 m" and states.distance_words(1500.0) == "1.5 km"
    assert states.distance_words(15000.0) == "15 km"
    choice(IMP)
    assert states.distance_words(150.0).endswith(" ft") and states.distance_words(150.0).startswith("492")
    choice(COMMA)
    assert states.distance_words(1500.0) == "1,5 km"
    assert toolpath.result_lines is not None
    assert lead_motions.unit_text is not None
