"""Railway nets the tests of ``core/rail_*.py`` share (task 0904a). Made up, every one.

``python tests/rail_nets.py`` writes ``tests/data/rail_big.txt`` again (making the big net click by click takes 20 s)."""

import math
import sys
from pathlib import Path

import numpy as np

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fresing_render.core import rail_line as L
from fresing_render.core import rail_make as M
from fresing_render.core import rail_net as N
from fresing_render.core import rail_types as RT


def rule(use="side", speed=0.0):
    u = RT.USES[use]
    return N.rule_for(u, speed or u.speed)


def zigzag(r, n, seg=(200, 600), turn=0.7, use="side"):
    """A line of ``n`` straights and the bends between them."""
    p, h = [(0.0, 0.0)], 0.0
    for _ in range(n):
        d = r.uniform(*seg)
        p.append((p[-1][0] + d * math.cos(h), p[-1][1] + d * math.sin(h)))
        h += r.uniform(0.1, turn) * r.choice([-1, 1])
    return L.from_corners(p, [0] * (n - 1), None, rule(use))


def crossed(row, hand="left", ratio=9.0):
    """Two straight tracks "a" and "b" that cross at the origin at 1 : ``ratio``, with ``row`` where they do."""
    d = math.sqrt(ratio * ratio + 1.0)
    c, s = ratio / d, 1.0 / d
    return N.Net("NL", (N.Track("a", ((-100, 0), (100, 0))), N.Track("b", ((-100 * c, -100 * s), (100 * c, 100 * s)))),
                 (N.Points("x1", row, "a", 100.0, other="b", hand=hand),))


def table(row, k):
    out = []
    for i in range(k):
        h = 2.0 * math.pi * i / 8
        at = (60 * math.cos(h), 60 * math.sin(h)) if row == "turntable" else (60 if i % 2 else -60, 5 * (i // 2))
        out.append(N.Track(f"t{i}", (at,), start="d1"))
    return N.Net("NL", tuple(out), (N.Points("d1", row, at=(0.0, 0.0, 0.0)),))


def big():
    """Two tracks of 9 km beside each other in bends, 60 turnouts: a yard of 8, crossovers, loops, factory sidings."""
    p, h = [(0.0, 0.0)], 0.0
    for i in range(12):
        h = (0.35 if i % 2 else -0.35) * (1 + 0.1 * i % 3)
        p.append((p[-1][0] + 800 * math.cos(h), p[-1][1] + 800 * math.sin(h)))
    n = N.Net("NL", (N.Track("a", tuple(p), use="side", heights=tuple((i * 700.0, 3 * math.sin(i)) for i in range(14))),
                     N.Track("b", beside=("a", 4.0))))
    n, _ids, _ts = M.yard(n, "a", 30.0, 8, 150.0, "right")
    for k in range(10):
        n, *_ = M.crossover(n, "a", "b", 430 + 800.0 * k, 1)
    for k in range(9):
        n, *_ = M.passing(n, "b", 480 + 800 * k, 900 + 800 * k, "left")
    line, m = N.work(n).tracks["a"].line, 700
    while len([q for q in n.points if q.row != "buffer"]) < 60:
        q = line.side(m + 120, -30.0)
        n, _, _ = M.branch(n, "a", m, [tuple(map(float, q))], use="industry")
        m += 333
    return n


BIG = Path(__file__).parent / "data" / "rail_big.txt"


def kept_big():
    return N.from_text(BIG.read_text())


def smooth(route, step=0.25):
    """(largest share a step is too long or short, largest change of direction in a step (°)) of a drive along it."""
    p = route.at(np.arange(0, route.length, step))
    d = np.linalg.norm(np.diff(p.mid, axis=0), axis=1)
    c = np.clip((p.ahead[1:] * p.ahead[:-1]).sum(1), -1, 1)
    return float(abs(d / step - 1).max()), float(np.degrees(np.arccos(c)).max())


if __name__ == "__main__":
    BIG.write_text(N.to_text(big()))
