"""What Find joints offers before the user changes a tick (1044b)."""

SECS = 2      # until a run has recorded it (task 1022)
import pytest

from fresing_render.core import auto_joints as AJ, find_joints as F
from test_auto_contacts import box, place, tube
from test_auto_joints import carriage, bolted


def _frame(count, gap, height):
    parts = [place(box((-400, -110, -20), (400, 110, 0)), "base plate"),
             place(box((-400, -110, 0), (400, -60, height)), "side L"),
             place(box((-400, 60, 0), (400, 110, height)), "side R")]
    for i in range(count):
        x = i * 700 / count - 350
        parts.append(place(box((x, -60 + gap, 0), (x + 20, 60 - gap, height)), f"cross tube {i}"))
    return parts


def _rows(parts):
    f = AJ.find(parts)
    return F.rows_of(f, lambda p: f.parts[p.moving[0]].name)


@pytest.mark.parametrize("count,gap,height", [(1, .2, 25), (2, .4, 40), (5, .5, 20), (8, .3, 35), (24, .6, 50)])
def test_cross_tubes_are_not_carriages(count, gap, height):
    rows = _rows(_frame(count, gap, height))
    assert len(rows) == count
    assert all(not r.ticked and "guide" in r.doubts for r in rows)


def test_tight_mount_and_real_movers():
    parts = [place(tube(60, 0, 100, r_in=20), "collar"), place(tube(20, 0, 110), "spindle")]
    assert not _rows(parts)[0].ticked
    assert _rows(carriage())[0].ticked
    assert not _rows(bolted("ISO 4017 M10"))
    assert not _rows(_frame(3, 0, 20))


def test_a_light_pedestal_carries_a_heavier_folding_arm():
    parts = [place(tube(18, 0, 50, r_in=10.2), "pedestal"),
             place(tube(10, 0, 70), "elbow pin"),
             place(box((-20, -40, 70), (200, 40, 90)), "inner arm"),
             place(tube(10, 90, 150, at=(170, 0)), "wrist pin"),
             place(tube(35, 95, 140, r_in=10.2, at=(170, 0)), "outer arm")]
    f = AJ.find(parts)
    parent, child = F.rows_of(f, lambda p: "")
    assert f.get(parent.id).against == (0,)
    assert child.rides_on == parent.id and f.get(child.id).moving == (4,)
