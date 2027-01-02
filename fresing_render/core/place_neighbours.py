"""Plan view queries for a batch of buildings. Keep input order even across cell boundaries."""
import math


class Boxes:
    """Conservative candidates. Keep very large items apart to bound the size of the index."""

    def __init__(self, boxes, step=32.):
        self.step = step
        self.cells, self.wide = {}, []
        self.count = len(boxes)
        if self.count > 32:
            for i, box in enumerate(boxes):
                cells = self._cells(box)
                if cells is None:
                    self.wide.append(i)
                else:
                    for cell in cells:
                        self.cells.setdefault(cell, []).append(i)

    def _cells(self, box):
        if not all(map(math.isfinite, box)):
            return None
        a, b, c, d = (math.floor(v / self.step) for v in box)
        if (c - a + 1) * (d - b + 1) > 256:
            return None
        return ((x, y) for x in range(a, c + 1) for y in range(b, d + 1))

    def near(self, box):
        if not self.cells or (cells := self._cells(box)) is None:
            return range(self.count)
        found = set(self.wide)
        for cell in cells:
            found.update(self.cells.get(cell, ()))
        return sorted(found)


def stamps(t, box):
    """Reuse the lookup only inside Terrain.still(). Rails have their own proximity test."""
    token = getattr(t, "_still", None)
    if token is None or len(t.stamps) <= 32:
        return t.stamps
    cached = getattr(t, "_nearby_stamps", None)
    if cached is None or cached[0] is not token:
        all_tiles = (-math.inf, -math.inf, math.inf, math.inf)
        index = Boxes([all_tiles if s.KIND == "rails" else s.bounds() for s in t.stamps])
        cached = t._nearby_stamps = (token, index)
    return (t.stamps[i] for i in cached[1].near(box))
