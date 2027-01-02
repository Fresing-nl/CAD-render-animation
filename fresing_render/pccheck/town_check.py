"""Invented flat town for Stress. No downloads or real addresses."""
import numpy as np

from ..core import geo, mapdata, place_far, real_place

LAT, LON = 44., -30.


def blocks(km=2):
    """A square of 1 km districts. Coordinates in metres."""
    def box(x, y, w, h):
        return [(x, y), (x+w, y), (x+w, y+h), (x, y+h), (x, y)]

    for i in range(km):
        for j in range(km):
            left, bottom = i*1000 - km*500, j*1000 - km*500
            for row in range(10):
                y = bottom + 45 + row * 100
                for col in range(5):
                    x = left + 10 + col * 196
                    yield 'road', 'residential', [(x, y), (x+80, y), (x+160, y)]
                    for side in (-1, 1):
                        for h in range(11):
                            detached = h >= 6
                            a = x + (62 + (h-6)*19 if detached else 5+h*8)
                            yield 'building', 'detached' if detached else 'house', box(
                                a, y + side*17 - 5, 11 if detached else 8, 10)
                for col in (0, 4):
                    x = left + 90 + col*196
                    end = y if row % 3 == 0 and col == 0 or row == 1 and col == 4 else y+31
                    yield 'road', 'service', [(x, end), (x, y+48)]
                if row < 9:
                    yield 'water', 'water', box(left+430, y+37, 76, 19)


def sample():
    """Two rows and a pond for the small Stress run."""
    for kind, what, xy in blocks(1):
        if -105 <= xy[0][0] <= 80 and -100 <= xy[0][1] <= 99:
            yield kind, what, xy


def town(km=2):
    local = geo.Local(LAT, LON)
    points, things = {}, []
    for n, (kind, what, xy) in enumerate(blocks(km) if km else sample()):
        ids = tuple(points.setdefault(p, len(points)+1) for p in xy)
        line = np.column_stack(local.ll(*np.array(xy).T))
        key = dict(road="highway", water="natural", building="building")[kind]
        data = dict(points=line, nodes=ids) if kind == "road" else dict(rings=[line])
        things.append(mapdata.Thing(f"w{n+1}", kind, what, {key: what}, **data))
    side = km * 1000 or 220
    return real_place.make(mapdata.MapData(things), LAT, LON, side, step=1.)


class Flat(place_far.Invented):
    """Grass to the horizon. No files outside the check."""

    def height(self, x, y):
        return np.zeros(np.broadcast(x, y).shape, np.float32)

    def kind(self, x, y):
        return np.full(np.broadcast(x, y).shape, place_far.GRASS, np.uint8)
