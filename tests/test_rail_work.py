"""0905f. Check actual vehicles on both sides of each transfer."""
import pytest
import numpy as np

bpy = pytest.importorskip("bpy")
from fresing_render.core import rail_net as N, rail_work as W
from fresing_render.core.vehicles import consist as C


def yard():
    w = N.work(N.Net("NL", (N.Track("t1", ((0, 0), (600, 0)), use="side"),)))
    return W.Yard(w, [W.Group(("engine",), C.new("shunter_new"), N.Place("t1", 190)),
                      W.Group(("first", "last"), C.new(("container_60", 2)), N.Place("t1", 175))])


def test_fetch_split_and_drive_the_other_half():
    y = yard()
    a = y.couple("engine", "first")
    assert a.ride.seconds > 3
    assert np.abs(a.ride.motion(np.linspace(0, a.ride.seconds, 70))[1]).max() <= 5 / 3.6 + .001
    assert y.of("last").ids == ("engine", "first", "last")
    y.move("engine", "t1", 250)
    y.split("last")
    left = y.of("last").at
    y.move("engine", "t1", 300)
    assert y.of("last").at == left
    y.move("last", "t1", 80)
    assert y.of("engine").at.m == pytest.approx(300)
    y.couple("first", "last")
    assert len(y.groups) == 1
