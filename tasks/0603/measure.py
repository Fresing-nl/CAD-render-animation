"""Task 0603: triangles and build time of the slings (plain Python, no Blender):

    ~/venv/bin/python tasks/0603/measure.py            # prints the table, writes tasks/0603/measure.json

Hand-made wrap paths (tests/sling_paths.py) on a Ø610 pipe, a 400 x 300 box and a Ø324 pipe; every kind in both
detail levels; then sets of 1 / 8 / 40 slings (a mix: 4 round chokes, 2 round baskets, 1 web choke, 1 web basket, and
so on round)."""

from __future__ import annotations

import json
import os
import statistics
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [ROOT, os.path.join(ROOT, "tests")]

import sling_paths as H                                              # noqa: E402
from fresing_render.core import lifting_shapes as S                  # noqa: E402

PIPE, BOX, SMALL = H.section_round(0.305), H.section_box(0.4, 0.3, 0.012), H.section_round(0.162)
CASES = [
    ("round sling 3 t, basket", PIPE, H.sling("round_sling", 3.0, 2.6), "basket", 1),
    ("round sling 2 t, choke", PIPE, H.sling("round_sling", 2.0, 2.6), "choke", 1),
    ("round sling 3 t, double wrap basket", PIPE, H.sling("round_sling", 3.0, 4.6), "basket", 2),
    ("round sling 2 t, double wrap choke", PIPE, H.sling("round_sling", 2.0, 4.6), "choke", 2),
    ("web sling 2 t, choke on a box", BOX, H.sling("web_sling", 2.0, 6.0), "choke", 1),
    ("web sling 2 t, basket", PIPE, H.sling("web_sling", 2.0, 4.0), "basket", 1),
    ("chain 10 mm, choke", SMALL, H.sling("chain", 3.15, 2.0), "choke", 1),
    ("chain 10 mm, basket", SMALL, H.sling("chain", 3.15, 2.0), "basket", 1),
]
MIX = [1, 1, 0, 4, 1, 5, 1, 0]                                       # the textile slings of a set, by CASES row


def build(path, detail):
    out = S.sling_round_part(path, detail=detail)
    return {k: m.triangles for k, m in out.items() if m is not None}


def timed(fn, n=5):
    ts = []
    for _ in range(n):
        t = time.perf_counter()
        got = fn()
        ts.append((time.perf_counter() - t) * 1000.0)
    return got, statistics.median(ts)


def main():
    rows, paths = [], []
    for name, sec, sl, hitch, wraps in CASES:
        p = H.wrap(sec, sl, hitch, (0.0, 2.2), wraps=wraps)
        paths.append(p)
        row = {"sling": name}
        for det in ("near", "far"):
            tris, ms = timed(lambda: build(p, det))
            row[det] = {"triangles": tris, "total": sum(tris.values()), "ms": round(ms, 1)}
        rows.append(row)
        print(f"{name:38s} near {row['near']['total']:6d} tris {row['near']['ms']:5.1f} ms   "
              f"far {row['far']['total']:5d} tris {row['far']['ms']:5.1f} ms")
    sets = []
    for n in (1, 8, 40):
        picks = [paths[MIX[i % len(MIX)]] for i in range(n)]
        row = {"slings": n}
        for det in ("near", "far"):
            tris, ms = timed(lambda: sum(sum(build(p, det).values()) for p in picks), 3)
            row[det] = {"triangles": tris, "ms": round(ms, 1)}
        sets.append(row)
        print(f"a set of {n:2d} textile slings: near {row['near']['triangles']:7d} tris {row['near']['ms']:6.1f} ms   "
              f"far {row['far']['triangles']:6d} tris {row['far']['ms']:6.1f} ms")
    with open(os.path.join(HERE, "measure.json"), "w") as f:
        json.dump({"machine": "web session, 4 cores, one process", "slings": rows, "sets": sets}, f, indent=1)


if __name__ == "__main__":
    main()
