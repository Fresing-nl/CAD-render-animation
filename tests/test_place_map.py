SECS = 3      # until a run has recorded it (task 1022)
import math

import pytest

from fresing_render.core import geo
from fresing_render.core.place_map import Editor, degrees, size


def test_move_zoom_and_resize():
    e = Editor(58, 8, 15)
    e.origin = 500, 300
    xy = 100, 120
    before = degrees(*e.point(xy))
    e.closer(xy, 1)
    assert degrees(*e.point(xy)) == pytest.approx(before)
    e.closer(xy, 1, True)
    assert degrees(*e.centre) == pytest.approx(before)
    e.tool = "SQUARE"
    e.begin(xy)
    e.motion((350, 370), True)
    assert not e.area[1].fault()
    e.change("Width", 500)
    assert size(e.area[1])[0] == 500
    e.undo()
    p = e.area
    e.begin((200, 200))
    e.motion((201, 202))
    e.abort()
    assert e.area == p
    e.begin((200, 200))
    e.motion((220, 202), True)
    assert e.area[0] != p[0] and e.area[1] == p[1]
    e.tool = "CIRCLE"
    e.begin(e.origin)
    e.motion((700, 300), True)
    e.change("Radius", 500)
    assert e.area[1].radius == 500 and e.area[0] == pytest.approx(before)


def test_drawing_and_edits():
    e = Editor(44, -30, 15)
    e.tool = "LINES"
    for xy in [(0, 0), (100, 0), (100, 100), (0, 100), (0, 0)]:
        e.begin(xy)
    assert not e.pending and not e.area[1].fault()
    e.begin((50, 0))
    e.motion((50, 30), True)
    assert len(e.area[1].points) == 5
    e.begin((50, 30), "RIGHTMOUSE")
    assert len(e.area[1].points) == 4
    e.undo()
    assert len(e.area[1].points) == 5
    e.tool = "HAND"
    e.begin((100, 0))
    for k in range(1, 150):
        t = 2*math.pi*k/150
        e.motion((100*math.cos(t), 100*math.sin(t)), k == 149)
    assert len(e.area[1].points) == 60 and not e.area[1].fault()


def test_date_line():
    e = Editor(65, 179.9999, 15)
    e.origin = (300, 300)
    assert set(k[1] for k, _ in e.tiles(600, 600)) >= {0, 32767}
    e.tool = "SQUARE"
    e.begin((100, 100))
    e.motion((500, 500), True)
    assert size(e.area[1])[0] == pytest.approx(400 * geo.tile_metres_per_pixel(65, 15), rel=.004)


def test_square_starts_equal_then_can_be_a_rectangle():
    e = Editor(58, 8, 15)
    e.tool = "SQUARE"
    e.begin((50, 50))
    e.motion((200, 125), True)
    width, depth = size(e.area[1])
    assert width == depth
    assert e.outline()[0] == pytest.approx((50, 50), abs=.1)
    e.change("Depth", 550)
    assert size(e.area[1]) == (width, 550)
