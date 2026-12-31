"""The ground beside upright walls before a tunnel's face."""

import numpy as np

from .. import rail_works as RW


def walled(s, d, y, left, right, z, H, out, cut, top, fade=1.0, room=0.0):
    """The formation between the walls; behind them the natural ground, ``top`` m over the rails at most, rising from there on with a cutting's slope.
    ``room``: m the walls stand further out."""
    off = np.maximum(y - left, right - y)
    b = s.beside + 0.5 * RW.thick(s.step) + room
    new = np.minimum(H, z + top - 0.10 + np.maximum(off - b - 0.6, 0.0) / cut)
    new = H + (new - H) * fade
    low = H < z - s.sec.down
    return np.where(off > b, np.where(low, out, new), np.where(off > s.half, np.minimum(out, z - s.sec.down), out))
