"""Task 0904a: the tracks' bed as one terrain stamp (``core/rail_bed.py``)."""

import numpy as np
import pytest
import steady

from fresing_render.core import rail_bed as B
from fresing_render.core import rail_make as M
from fresing_render.core import rail_net as N
from fresing_render.core import terrain as T


@pytest.fixture(scope="module")
def laid():
    """A yard on a hill with another line high over it, and the ground as it was."""
    t = T.Terrain.new(512, 512)
    t.hills(8.0, 80.0, 3, 0.0)
    t.take_dirty()
    was = (t.h.copy(), t.shares.copy())
    net = N.Net("NL", (N.Track("a", ((-240, -60), (0, -40), (240, 60)), use="side"),
                       N.Track("c", ((-60, -240), (60, 240)), use="side")))
    net, ids, _p = M.yard(net, "a", 60.0, 6, 120.0, "right")
    net = M.fit_heights(net, t.height, near=1.0)
    net = net.put(N.replace(net.track("c"), heights=((0, 14.0), (500, 14.0))))
    B.put(t, net)
    return t, net, ids, was


def same(a, b):
    return (a.h == b.h).all() and (a.shares == b.shares).all()


def test_the_ground_lies_under_the_ballast(laid):
    t, net, _ids, _was = laid
    a = N.work(net).tracks["a"]
    w = a.at(np.arange(20.0, a.length - 20.0, 5.0))
    under = w.mid[:, 2] - t.height(w.mid[:, 0], w.mid[:, 1])
    assert under.min() > 0.1 and under.max() < 0.5
    # gravel painted along it
    assert t.shares[:, :, :].max() > 0


def test_in_small_boxes_along_the_line(laid):
    t, net, _ids, _was = laid
    (stamp,) = [s for s in t.stamps if s.KIND == "rails"]
    boxes = stamp.areas()
    assert len(boxes) > 20 and max(max(b[2] - b[0], b[3] - b[1]) for b in boxes) < 110   # (c lies on a dam 14 m high)
    assert T.STAMP_MODULES["rails"] == "rail_bed"


def test_saved_opened_changed_and_taken_out(laid):
    t, net, ids, (h, shares) = laid
    assert same(t, T.Terrain.from_data(*t.to_data()))
    first = (t.h.copy(), t.shares.copy())
    B.put(t, net.put(N.replace(net.track(ids[-1]), heights=((0, 3.0), (100, 3.0)))))
    assert (t.h != first[0]).any()
    B.put(t, net)                                          # back again: the same ground to the bit
    assert (t.h == first[0]).all() and (t.shares == first[1]).all()
    assert len([s for s in t.stamps if s.KIND == "rails"]) == 1
    u = T.Terrain.from_data(*t.to_data())
    u.dab("raise", -150, -50, 20, 1.0)
    assert same(u, T.Terrain.from_data(*u.to_data()))      # a brush beside it: what opens is what one sees
    B.take_out(u)
    v = T.Terrain.from_data(*t.to_data())
    B.take_out(v)
    assert (v.h == h).all() and (v.shares == shares).all()


def test_quick_enough_to_draw_with(laid):
    t, net, _ids, _was = laid
    u = T.Terrain.from_data(*t.to_data())
    moved = net.put(N.replace(net.track("a"), name="again"))
    assert steady.scaled(*steady.best(lambda: B.put(u, moved), 2)) < 2.0


def test_a_ring_lies_in_the_ground_all_round():
    """Also where it begins; an open stretch over that place has no dam; saved, opened and taken out the same."""
    t = T.Terrain.new(256, 256)
    t.hills(3.0, 60.0, 1, 0.0)
    was = t.h.copy()
    n = N.Net("NL", (N.Track("r", ((-90, -70), (90, -70), (90, 70), (-90, 70)), (50,) * 4, (0,) * 4, closed=True, use="tram"),))
    n = M.fit_heights(n, t.height)
    r = N.work(n).tracks["r"]
    B.put(t, n)
    q = r.at(np.arange(-20.0, 20.0, 0.5)).mid
    under = q[:, 2] - t.height(q[:, 0], q[:, 1])
    assert abs(np.diff(q[:, 2])).max() < 0.05 and np.ptp(under) < 0.1
    assert same(t, T.Terrain.from_data(*t.to_data()))
    B.put(t, n, open=(("r", r.length - 12.0, r.length + 12.0),))
    x = r.at([-4.0, 0.0, 4.0]).mid
    assert same(t, T.Terrain.from_data(*t.to_data()))
    low = t.height(x[:, 0], x[:, 1])
    B.take_out(t)
    assert (t.h == was).all() and np.all(low <= np.maximum(t.height(x[:, 0], x[:, 1]), x[:, 2]) + 1e-6)
