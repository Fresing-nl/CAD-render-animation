"""1054f – time Cycles on public scenes. Only for a throwaway PC-check project."""
from __future__ import annotations


class Picture:
    """Intervals between Blender's own callbacks. Never store the status text (it can name a part)."""

    def __init__(self):
        self.times = dict.fromkeys(("prepare", "update", "scene", "sample", "denoise", "write", "finish"), 0.0)
        self.stage = "prepare"
        self.synced = self.copies = 0

    def mark(self, stage):
        from time import perf_counter
        now = perf_counter()
        self.times[self.stage] += now - self.last
        self.last = now
        self.stage = stage

    def frame(self, *_):
        if self.stage != "finish":
            self.mark("update")

    def ready(self, *_):
        if self.stage != "finish":
            self.mark("scene")

    def finish(self, *_):
        self.mark("finish")

    def stats(self, line, *_):
        if not isinstance(line, str):
            return
        if "| Synchronizing object |" in line:
            self.synced += 1
        elif "| Copying Mesh to device" in line:
            self.copies += 1
        elif "Sample " in line and self.stage == "scene":
            self.mark("sample")
        elif line.endswith("| Denoising"):
            self.mark("denoise")
        elif line.endswith(("| Finished", "| Reading full buffer from disk")):
            self.mark("write")

    def __enter__(self):
        from time import perf_counter
        from bpy.app import handlers as h
        self.hooks = [(h.frame_change_pre, self.frame), (h.render_pre, self.frame),
                      (h.frame_change_post, self.ready), (h.render_stats, self.stats),
                      (h.render_post, self.finish)]
        for lst, fn in self.hooks:
            lst.append(fn)
        self.last = perf_counter()
        return self

    def __exit__(self, *_):
        self.mark("finish")
        for lst, fn in self.hooks:
            lst.remove(fn)
