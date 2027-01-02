"""1054a. Bounded numeric event history. Only static app labels enter from the hooks.
Times are monotonic seconds in memory and milliseconds from the cut in the file.
"""
from collections import Counter, deque
import io
import json
import zipfile

MOVES = {"turn": "Turning", "move": "Moving", "zoom": "Zooming"}
LIMIT = 300
HISTORY = 30
MAX_BYTES = 2_000_000


class Recorder:
    def __init__(self, now):
        self.born = self.last = now
        self.started = None
        self.frames = deque(maxlen=96000)
        self.waits = deque(maxlen=6400)
        self.redraws = deque(maxlen=64000)
        self.resources = deque(maxlen=620)
        self.work_ms = {}
        self.picture_ms = 0
        self.changes = deque(maxlen=300)

    def start(self, now):
        self.started = now
        self.beat(now)

    def work(self, label, begin, end, children=0):
        if begin < self.last:
            begin = self.last
        spent = end - begin - children
        if spent > 0:
            self.work_ms[label] = self.work_ms.get(label, 0) + spent * 1000

    def frame(self, now, view, ms, width, height, motion, mode, device="", samples=None, restart=False, inside_ms=0):
        self.frames.append((now, view, round(ms, 2), width, height, motion, mode, device, samples, int(restart)))
        self.picture_ms += max(0, ms - inside_ms)

    def beat(self, now):
        """Between main-loop callbacks. Draws include some of the Python work."""
        ms = (now - self.last) * 1000
        if ms > 50:
            total = sum(self.work_ms.values())
            parts = {k: round(v, 2) for k, v in self.work_ms.items() if v >= .005}
            if self.picture_ms:
                parts["3D picture"] = round(self.picture_ms, 2)
            parts["Blender"] = round(max(0, ms - total - self.picture_ms), 2)
            self.waits.append((now, round(ms, 2), max(parts, key=parts.get), parts))
        self.work_ms.clear()
        self.picture_ms = 0
        self.last = now
        # Drop stale rows even if the PC stands still. While recording, retain the
        # requested interval too. Each queue also has a hard capacity.
        cut = now - HISTORY
        if self.started is not None:
            cut = min(cut, self.started)
        for q in (self.frames, self.waits, self.resources, self.redraws, self.changes):
            while q and q[0][0] < cut:
                q.popleft()

    def report(self, now, recent=False):
        start = self.started
        if recent or start is None:
            start = max(self.born, now - HISTORY)
        else:
            now = min(now, start + LIMIT)
            self.started = None

        def rows(q):
            return [[round((row[0] - start)*1000, 2), *row[1:]] for row in q if start <= row[0] <= now]

        waits = []
        for end, length, label, parts in self.waits:
            stop = min(end, now)
            span = round(1000*(stop-max(start, end-length/1000)), 2)
            if span > 50:
                if span < length:
                    # At a cut only the aggregate shares are known.
                    parts = {k: round(v*span/length, 2) for k, v in parts.items()}
                waits.append([round((stop-start)*1000, 2), span, label, parts])
        redraws = Counter((area, caller) for t, area, caller in self.redraws if start <= t <= now)
        return dict(format=1, seconds=round(now-start, 3),
                    frame_columns="ms view draw_ms width height movement mode device samples restart",
                    frames=rows(self.frames), wait_columns="end_ms duration_ms longest shares_ms",
                    waits=waits, resources=rows(self.resources),
                    redraws=[[area, caller, n] for (area, caller), n in redraws.most_common()],
                    changes=rows(self.changes),
                    at_capacity=[name for name in ("frames", "waits", "resources", "redraws", "changes")
                                 if len(getattr(self, name)) == getattr(self, name).maxlen])


def summary(d):
    """Use successive frames of the same view and gesture, never the gap before it."""
    count, elapsed, last = Counter(), Counter(), {}
    stalls = iter(d["waits"])
    stall = next(stalls, None)
    for t, v, ms, w, h, move, mode, *_ in d["frames"]:
        then, previous, busy_until = last.get(v, (t, "", t))
        while stall and stall[0] < t:
            stall = next(stalls, None)
        # Slow drawing and a blocked event loop count. Idle time between
        # two gestures does not, even if the view never redrew in between.
        active = t-then <= max(250, ms+100) or (stall and stall[0]-stall[1] <= busy_until+100)
        if active and move in MOVES and previous == move and t > then:
            count[move] += 1
            elapsed[move] += t - then
        last[v] = t, move, (stall[0] if stall and stall[0]-stall[1] <= t else t)
    fps = {move: round(1000*n/elapsed[move], 1) for move, n in count.items()}
    bins = [0] * 40
    for t, ms, *_ in d["waits"]:
        k = min(39, int(t / max(1, d["seconds"]*1000) * 40))
        bins[k] = max(bins[k], ms)
    peak = max(bins) or 1
    line = "".join("▁▂▃▄▅▆▇█"[round(7*x/peak)] for x in bins)
    return dict(fps=fps, worst=sorted(d["waits"], key=lambda w: -w[1])[:10], line=line)


def archive(data):
    """Keep the text inspectable. Only exceptionally noisy captures lose detail.
    Never silently truncate a trace or write more than the promised size.
    """
    d = dict(data, summary=summary(data))
    while True:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("speed.json", json.dumps(d, indent=1, ensure_ascii=False, allow_nan=False))
        if buf.tell() < MAX_BYTES:
            return buf.getvalue()
        if len(d["frames"]) > 10000:
            d["frames"] = d["frames"][::2]
            d["frame_stride"] = d.get("frame_stride", 1) * 2
        elif "shares_trimmed" not in d:
            d["waits"] = [w[:3] + [{w[2]: w[3][w[2]]}] for w in d["waits"]]
            d["shares_trimmed"] = True
        else:
            raise ValueError("Recording too large. Please record a shorter interval.")
