"""Study 0793, kit B: runs in Fresing Render with one test project open. Sends every change of a joint's value and of a part's
visibility to the engine's window on this PC (127.0.0.1, one small JSON text per change). Only
plain data travels: the app's code knows nothing of an engine, the engine nothing of the app.

  blender --app-template fresing_render project.blend --python live_sender.py -- <model.json> <result.json> [test]

With "test" it moves a joint 200 steps by itself, hides and shows a part, gives one another colour, and writes the delay:
from setting the value in Fresing Render to the engine's answer "that picture is drawn".
"""
import json
import socket
import statistics
import sys
import threading
import time

import bpy

ARGS = sys.argv[sys.argv.index("--") + 1:]
INFO = json.load(open(ARGS[0], encoding="utf-8"))
ENGINE = ("127.0.0.1", 47930)


class Link:
    """The connection: ``send`` gives a number; a thread notes when the engine's answer to it came."""

    def __init__(self):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.s.bind(("127.0.0.1", 0))
        self.sent, self.back, self.n = {}, {}, 0
        threading.Thread(target=self.listen, daemon=True).start()

    def listen(self):
        while True:
            try:
                k = int(json.loads(self.s.recv(65000))["id"])
            except ConnectionResetError:               # Windows: nobody listens there yet
                continue
            except OSError:
                return
            self.back[k] = time.perf_counter()

    def send(self, **what):
        self.n += 1
        self.sent[self.n] = time.perf_counter()
        self.s.sendto(json.dumps({"id": self.n, **what}).encode(), ENGINE)
        return self.n

    def wait(self, k, s=5.0):
        while k not in self.back and time.perf_counter() - self.sent[k] < s:
            time.sleep(0.0002)
        return (self.back[k] - self.sent[k]) * 1000 if k in self.back else None


def key(name, m):
    return (name, *(round(v, 4) + 0.0 for r in m[:3] for v in r[:4]))


class Watch:
    """What the project looks like now, against what was sent last."""

    def __init__(self, link):
        self.link, sc = link, bpy.context.scene
        self.joints = [j.name for j in sc.fresing.joints]
        want = {}
        for k, r in enumerate(INFO["rows"]):
            m = r["m"]
            want.setdefault(key(r["n"], (m[:4], m[4:8], m[8:])), []).append(k)
        self.rows = {}
        for ob in sc.objects:
            if ob.type == "MESH":
                got = want.get(key(ob.get("fr_name", ob.name), ob.matrix_world))
                if got:
                    self.rows[ob.name] = got.pop()
        self.values, self.hidden = self.read()

    def read(self):
        sc = bpy.context.scene
        v = {}
        for j in sc.fresing.joints:
            if j.motion is not None:
                v[j.name] = float(j.motion.get("fr_value", 0.0))
        return v, {self.rows[o.name] for o in sc.objects if o.name in self.rows and o.hide_viewport or
                   o.name in self.rows and o.hide_get()}

    def changes(self, parts=True):
        v, h = self.read() if parts else (self.read_joints(), self.hidden)
        out = {}
        moved = {n: x for n, x in v.items() if x != self.values.get(n)}
        if moved:
            out["joints"] = moved
        if h != self.hidden:
            out["hide"] = {str(k): k in h for k in h ^ self.hidden}
        self.values, self.hidden = v, h
        return out

    def read_joints(self):
        return {j.name: float(j.motion.get("fr_value", 0.0)) for j in bpy.context.scene.fresing.joints
                if j.motion is not None}


def test(link, watch):
    """The delay, step by step: each step waits for the engine's answer to the one before."""
    import math
    sc, R = bpy.context.scene, {"parts_known": len(watch.rows), "parts": len(INFO["rows"])}
    j = next((x for w in ("Slew", "Carousel") for x in sc.fresing.joints if x.name.endswith(w)), sc.fresing.joints[0])

    def numbers(ms):
        good = sorted(x for x in ms if x is not None)
        return {"n": len(ms), "lost": len(ms) - len(good), "median_ms": round(statistics.median(good), 1) if good else None,
                "slowest10_ms": round(good[int(len(good) * 0.9)], 1) if good else None}
    for _ in range(60):                                # the engine may still be starting
        if link.wait(link.send(joints={}), 1.0) is not None:
            break
    ms, app = [], []
    for k in range(200):
        t = time.perf_counter()
        j.motion["fr_value"] = math.radians(0.5) * (k + 1)
        j.motion.update_tag(refresh={"OBJECT", "DATA"})
        c = watch.changes(parts=False)
        app.append((time.perf_counter() - t) * 1000)
        ms.append(link.wait(link.send(**c)))
        if ms.count(None) > 3 or sum(x or 0 for x in ms) > 30000:
            break
    R["joint"] = dict(numbers(ms), reading_ms=round(statistics.median(app), 2), name=j.name)
    j.motion["fr_value"] = 0.0
    link.wait(link.send(**watch.changes(parts=False)))
    ob = bpy.data.objects[next(iter(watch.rows))]
    t = time.perf_counter()
    ob.hide_viewport = True
    c = watch.changes()
    R["hide_reading_ms"] = round((time.perf_counter() - t) * 1000, 1)
    R["hide_ms"] = link.wait(link.send(**c))
    ob.hide_viewport = False
    link.wait(link.send(**watch.changes()))
    R["look_ms"] = link.wait(link.send(look={str(watch.rows[ob.name]): [0.8, 0.05, 0.02]}))
    link.send(close=True)
    with open(ARGS[1], "w", encoding="utf-8") as fh:
        json.dump(R, fh, indent=1)


def main():
    link = Link()
    watch = Watch(link)
    if "test" in ARGS:
        try:
            test(link, watch)
        finally:
            bpy.ops.wm.quit_blender()
        return None
    state = {"n": 0}

    def tick():
        state["n"] += 1
        c = watch.changes(parts=state["n"] % 15 == 0)  # the parts are looked at 4 x a second, the joints every time
        if c:
            link.send(**c)
        return 1 / 60
    bpy.app.timers.register(tick, first_interval=0.1, persistent=True)
    return None


bpy.app.timers.register(main, first_interval=4.0)
