"""Fresh first picture and gap medians, 0997f sea view with the trial's grid."""
import json
from pathlib import Path
import resource
from statistics import median
import subprocess
import sys
import time

from report import delta


def sample(folder, n, rep, mode):
    import bpy
    import fresing_render
    from fresing_render.blender import queue
    from one_piece import combine
    from trial import grid
    from wide import setup

    sc = setup("SEA")
    col, parts = grid(sc, n)
    t = time.perf_counter()
    if mode == "blocks":
        removed = combine(col, parts, swap=True)
        assert removed == n
        bpy.context.view_layer.update()
    prep = time.perf_counter()-t
    times = []
    for frame in (14, 15):
        fn = folder / f"{n}-{rep}-{mode}-{frame}.png"
        queue._render_frame(sc, {"composite": False}, frame, str(fn))
        end = time.perf_counter()
        times.append(end-t)
        t = end
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    (folder / f"{n}-{rep}-{mode}.json").write_text(json.dumps([*times, prep, rss]))
    fresing_render.unregister()


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    root.mkdir(exist_ok=True)
    if len(sys.argv) > 2:
        sample(root, int(sys.argv[2]), int(sys.argv[3]), sys.argv[4])
    else:
        raw = {}
        for n in (2000, 10000, 25000):
            rows = {"plain": [], "blocks": []}
            diffs = []
            for rep in range(5):
                for mode in list(rows)[::1 if rep % 2 == 0 else -1]:
                    path = root / f"{n}-{rep}-{mode}.json"
                    if not path.exists():
                        subprocess.run([sys.executable, __file__, str(root), str(n), str(rep), mode], check=True)
                    rows[mode].append(json.loads(path.read_text()))
                for f in (14, 15):
                    diffs.append(delta(*(root / f"{n}-{rep}-{mode}-{f}.png" for mode in rows)))
            raw[n] = dict(rows=rows, points=diffs)
            print("five", n, [list(map(median, zip(*r))) for r in rows.values()], max(diffs), flush=True)
        (root / "sea.json").write_text(json.dumps(raw, indent=2) + "\n")
