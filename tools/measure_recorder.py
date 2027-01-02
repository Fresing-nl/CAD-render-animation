"""1054a. Run measure() inside an override for the 3D view's WINDOW region.
A repeatable callback budget, separate from the software renderer's frame time.
"""
import statistics
import sys
import time


def measure(n=2000):
    sr = next(m for name, m in sys.modules.items() if name.endswith(".blender.speed_recorder"))
    hooks = sr._hooks
    assert hooks and hooks.tool is not None

    def empty():
        pass

    def loop(active):
        t = time.perf_counter()
        for i in range(n):
            if active:
                sr._before()
            for j in range(87):
                empty()
            if active:
                sr._after()
                sr._log.beat(time.perf_counter())
                if i % 60 == 0:
                    sr._stats.read(time.perf_counter())
        return (time.perf_counter()-t) * 1e6 / n

    base = statistics.median(loop(False) for _ in range(5))
    hooks.time(empty, "drawing test")
    elapsed = statistics.median(loop(True) for _ in range(5))
    cost = elapsed - base
    print(f"87 callbacks, one view and heartbeat, counters once per 60 pictures, 5 x {n}")
    print(f"Without timing {base:.2f} us, with {elapsed:.2f} us, added {cost:.2f} us "
          f"({cost*60/10000:.3f}% of a 60 Hz frame)")
