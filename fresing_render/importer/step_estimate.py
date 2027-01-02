"""Local STEP estimates. Remember sizes and timings only, never paths or part names."""
from __future__ import annotations

import json
import math
import os
from pathlib import Path
import statistics
import time

from . import step_reader

HISTORY = "import-times.json"
DETAIL = {"draft": .8, "normal": 1., "fine": 1.6}


def samples(folder):
    try:
        path = Path(folder) / HISTORY
        if path.stat().st_size <= 8192:
            rows = json.loads(path.read_bytes())
            return [r for r in rows if isinstance(r, list) and len(r) == 5 and
                    all(isinstance(x, (int, float)) and 0 <= x < 1e12 for x in r) and min(r[:3]) > 0]
    except (OSError, ValueError, TypeError):
        pass
    return []


def estimate(size, parts, quality, update, free, rows):
    """Scale recent comparable jobs by file size and occurrence count."""
    mb = size / 1e6
    factor = DETAIL.get(quality, 1.)
    cores = getattr(os, "process_cpu_count", os.cpu_count)() or 1
    helpers = step_reader.automatic_workers(size, free, cores) if size >= step_reader.PARALLEL_MIN_BYTES else 0
    seconds = 1 + mb * (.16 + .6 / (helpers or 1)) * factor + parts * .0006
    memory = 300 + 20 * mb * factor + 400 * helpers + .04 * parts
    matches = []
    for old_mb, old_time, old_mem, count, was_update in rows:
        if bool(was_update) != bool(update) or not .25 <= mb / old_mb <= 4:
            continue
        scale = (mb + parts * .01) / (old_mb + count * .01) if parts and count else mb / old_mb
        matches.append((old_time * scale * factor, old_mem * max(.5, scale) * factor))
    if matches:
        seconds, memory = map(statistics.median, zip(*matches))
    advice = free is not None and memory * 2**20 > free * .8
    return max(1, round(seconds)), max(.1, memory / 1024), advice


def line(path, parts, quality, update, folder):
    try:
        size = os.path.getsize(path)
    except (OSError, TypeError):
        return ""
    if size < 1_000_000:
        return ""
    seconds, gb, warn = estimate(size, parts, quality, update, step_reader._free_memory(), samples(folder))
    duration = f"{seconds} s" if seconds < 90 else f"{math.ceil(seconds / 60)} min"
    advice = " · Low memory, try Draft and leave out small parts" if warn else ""
    return f"About {duration} and {gb:.1f} GB extra on this PC{advice}"


class Measure:
    """Sample Blender and its children over a real interactive import."""
    def __init__(self, path, quality, update):
        from ..pccheck.stress import MemoryWatch
        self.mb = os.path.getsize(path) / 1e6
        self.factor = DETAIL.get(quality, 1.)
        self.update = int(update)
        self.start = time.monotonic()
        self.watch = MemoryWatch(every=.75)
        self.base = self.watch.peak_total
        self.watch.__enter__()

    def stop(self, job, success):
        self.watch.__exit__(None, None, None)
        seconds = time.monotonic() - self.start
        extra = self.watch.peak_total - self.base
        if success and extra > 0:
            folder = Path(job.cache_dir).parent
            parts = job.stats.get("placed_parts", 0)
            row = [self.mb, seconds / self.factor, extra / self.factor, parts, self.update]
            try:
                (folder / HISTORY).write_text(json.dumps(samples(folder)[-11:] + [row]), encoding="utf-8")
            except OSError:
                pass
