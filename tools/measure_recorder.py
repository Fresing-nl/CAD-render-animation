"""1054a. Run measure() inside an override for the 3D view's WINDOW region.
A repeatable callback budget, separate from the software renderer's frame time.
"""
import statistics
import sys
import time
from types import FunctionType


def measure(n=2000):
    sr = next(m for name, m in sys.modules.items() if name.endswith(".blender.speed_recorder"))
    hooks = sr._hooks
    assert hooks and hooks.tool is not None

    def empty():
        pass

    callbacks = [FunctionType(empty.__code__.replace(co_name=f"draw_{i}"), {}) for i in range(87)]

    def loop(active):
        t = time.perf_counter()
        cpu = time.thread_time()
        for i in range(n):
            if active:
                sr._before()
            for f in callbacks:
                f()
            if active:
                sr._after()
                sr._log.beat(time.perf_counter())
                if i % 60 == 0:
                    sr._stats.read(time.perf_counter())
        return (time.perf_counter()-t) * 1e6 / n, (time.thread_time()-cpu) * 1e6 / n

    def medians(active):
        return [statistics.median(values) for values in zip(*(loop(active) for _ in range(5)))]

    base = medians(False)
    for f in callbacks:
        hooks.time(f, "drawing " + f.__name__)
    elapsed = medians(True)
    print(f"87 callbacks, one view and heartbeat, counters once per 60 pictures, 5 x {n}")
    for label, off, on in zip(("Wall", "Thread CPU"), base, elapsed):
        cost = on - off
        print(f"{label} without timing {off:.2f} us, with {on:.2f} us, added {cost:.2f} us "
              f"({cost*60/10000:.3f}% of a 60 Hz frame)")
