"""Start once in each checkout with PYTHONPATH=. and a fresh shared temporary directory.
Pass the directory and 0 in the baseline checkout and the same directory and 1 here.
The two workers meet at a barrier before each truck so work on this host affects both.
"""
from pathlib import Path
import tempfile
import time
import sys
import bpy  # noqa: F401
from fresing_render.core import vehicles as V
from fresing_render.core.vehicles import truck_frame as F, modular as M, assembly


def run(folder, worker, levels=("full", "close", "near"), repeats=3):
    for level in levels:
        for name in ("long_round", "site", "electric"):
            sp = V.new("truck", design="truck_"+name)
            with tempfile.TemporaryDirectory() as cache:
                for i in range(repeats+1):
                    barrier = folder/f"{level}-{name}-{i}"
                    barrier.with_suffix(f".{worker}").touch()
                    until = time.monotonic()+600
                    while not barrier.with_suffix(f".{1-worker}").exists():
                        if time.monotonic() > until:
                            raise TimeoutError("The other checkout did not complete its build.")
                        time.sleep(.025)
                    wall, cpu = time.perf_counter(), time.process_time()
                    lay = F.FRAME.layout(sp)
                    model = assembly.put_together(M.pieces_at(lay,level), lay.axle_list(), lay.size(),
                                                  F.BUDGET, F.FAR, cache, top=level)
                    print(level, name, i, round(time.perf_counter()-wall,4), round(time.process_time()-cpu,4),
                          sum(len(model.shapes[r.shape].data["near"]["T"]) for r in model.rows["body"]), flush=True)


if __name__ == "__main__":
    options = {"levels": [sys.argv[3]], "repeats": int(sys.argv[4])} if len(sys.argv)>3 else {}
    run(Path(sys.argv[1]), int(sys.argv[2]), **options)
