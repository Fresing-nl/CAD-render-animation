"""PYTHONPATH=.:tools ~/venv/bin/python tasks/1018_page/w1/check.py ../checker-directory [style ...]
Put cf568e1eb:fresing_render/core/build_check.py there first. Reuse 1018l's grouping.
"""

import runpy
import sys
import time
from collections import Counter
from pathlib import Path

import numpy as np
from count import STREETS, size

from fresing_render.core import building_draw as D
from fresing_render.core import building_gen as G
from fresing_render.core.building_pieces.windows import for_number

adapter = runpy.run_path(str(Path(__file__).parents[1] / "l/check.py"))


def check(b, level):
    start = time.process_time()
    d = D.draw(b, level)
    drawing = time.process_time() - start
    assert d.level == D.LEVELS[level] and not d.said, d.said
    largest = max(p.pack.triangles() for p in d.puts)
    assert largest <= 40000 and d.mesh.triangles() <= D.MOST[d.level]
    rows = adapter["inspect"](list(adapter["parts"](d)))
    packs = [p for p in d.puts if p.key[0] in ("window", "door") or p.key[0].startswith("shutters/")]
    places = [p.tag // D.STEP for p in packs]
    mask = np.isin(d.mesh.tag // D.STEP, places)
    own = int((d.mesh.N[mask].astype(int) - 2).sum())
    shared = max((p.pack.triangles() for p in packs), default=0)
    largest_bytes = max((size(p.pack) for p in packs), default=0)
    if level == "close":
        assert own <= 65000 and shared <= 24000 and largest_bytes <= 4.4 * 1048576
    return d.mesh.triangles(), largest, [(r.kind, r.names) for r in rows], (own, shared, largest_bytes, drawing)


if __name__ == "__main__":
    for style, kind in STREETS[:4]:
        if sys.argv[2:] and style not in sys.argv[2:]:
            continue
        for n in range(10):
            b = G.make(kind, n, style)
            for level in ("full", "close"):
                own, peak, after, data = check(for_number(b), level)
                before = check(b, level)[2] if after else []
                extra = Counter(after) - Counter(before)
                print(style, n, level, own, peak, *data, len(after), dict(extra), flush=True)
                assert not extra
