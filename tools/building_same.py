"""Are the drawn buildings still what they were (task 1018c, for 1018j - m)? Every kind in every style at block, light and full.

    ~/venv/bin/python tools/building_same.py --write      before the first change: keeps what the drawing gives now
    ~/venv/bin/python tools/building_same.py              after a change: names every building that came out different (exit 1)

What it keeps lies in the temporary folder (``--file``): it belongs to one machine and is not committed.
"""

import argparse
import hashlib
import json
import os
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
STYLES = ("nl_thirties", "it_old_town", "gb_thirties", "plain")


def one(job) -> list:
    from fresing_render.core import building_draw as D
    from fresing_render.core import building_gen as G
    kind, number, style = job
    out = []
    for level in ("block", "light", "full"):
        d, h = D.draw(G.make(kind, number, style=style), level), hashlib.md5()
        for p in (d.mesh, *(q.placed() for q in d.puts)):
            h.update(repr(p.looks).encode())
            for k in p.KEYS:
                h.update(np.asarray(getattr(p, k)).tobytes() if getattr(p, k) is not None else b"-")
        out.append((f"{kind} {number} {style} {level}", [d.triangles(), h.hexdigest()]))
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--file", default=os.path.join(tempfile.gettempdir(), "building_same.json"))
    ap.add_argument("--each", type=int, default=3, help="how many of every kind in every style")
    a = ap.parse_args()
    from fresing_render.core import building_kinds as K
    jobs = [(k, n * 7 + i, s) for i, k in enumerate(K.KINDS) for s in STYLES for n in range(a.each)]
    with ProcessPoolExecutor() as pool:
        now = {k: v for r in pool.map(one, jobs, chunksize=4) for k, v in r}
    if a.write:
        with open(a.file, "w", encoding="utf-8") as f:
            json.dump(now, f)
        print(f"{len(now)} drawings kept in {a.file}")
        return 0
    if not os.path.exists(a.file):
        print("Nothing to compare with: run it with --write before your change.")
        return 2
    with open(a.file, encoding="utf-8") as f:
        old = json.load(f)
    other = [f"{k}: {old[k][0] if k in old else 'no'} triangles, now {v[0]}" for k, v in now.items() if old.get(k) != v]
    print("\n".join(other[:20]))
    print(f"{len(other)} of {len(now)} drawings are different" if other else f"all {len(now)} drawings are the same")
    return 1 if other else 0


if __name__ == "__main__":
    sys.exit(main())
