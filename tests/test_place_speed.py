"""1054i. Same neighbours in input order without visiting every pair."""
import random
from collections import Counter

from fresing_render.core.place_neighbours import Boxes
from fresing_render.pccheck import town_check


def test_town_counts_and_bounded_search():
    assert Counter(k for k, _, _ in town_check.blocks()) == dict(building=4400, road=280, water=36)
    rand = random.Random(1054)
    boxes = []
    for _ in range(1000):
        x, y = rand.randrange(-1000, 1000), rand.randrange(-1000, 1000)
        boxes.append((x, y, x + 12, y + 8))
    boxes += [(-100000, -100000, 100000, 100000), (0, 0, 32, 32), (32, 32, 48, 48)]
    index = Boxes(boxes)
    count = 0
    for x, y, u, v in boxes:
        def touches(i):
            a, b, c, d = boxes[i]
            return x <= c and u >= a and y <= d and v >= b
        near = index.near((x, y, u, v))
        count += len(near)
        assert list(filter(touches, near)) == list(filter(touches, range(len(boxes))))
    assert count < len(boxes) * 10
