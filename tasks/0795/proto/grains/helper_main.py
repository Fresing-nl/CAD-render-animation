"""The helper program of HELPER-API.md (task 0795, trial): messages on stdin / stdout, arrays in shared memory."""

import json
import os
import struct
import sys
import threading
import time

OUT = os.fdopen(os.dup(1), "wb")
os.dup2(2, 1)                                   # whatever a library prints goes to stderr
sys.stdout = sys.stderr
IN = sys.stdin.buffer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
from multiprocessing import resource_tracker, shared_memory  # noqa: E402

API = 1


class HelperError(Exception):
    def __init__(self, error, text):
        super().__init__(text)
        self.error, self.text = error, text


def send(d):
    b = json.dumps(d).encode()
    OUT.write(b"FRH1" + struct.pack(">I", len(b)) + b)
    OUT.flush()


def read():
    h = IN.read(8)
    if len(h) < 8 or h[:4] != b"FRH1":
        return None
    n = struct.unpack(">I", h[4:])[0]
    if n > 16 << 20:
        return None
    b = IN.read(n)
    return json.loads(b) if len(b) == n else None


def watch(pid):
    while True:
        time.sleep(1.0)
        if os.getppid() != pid:
            os._exit(3)


class Main:
    def __init__(self, device):
        self.blocks, self.worlds, self.device = {}, {}, device

    def array(self, a):
        if a["dtype"] not in ("f4", "i4", "u1") or a["offset"] % 64:
            raise HelperError("bad_data", "An array has a type or a place the helper does not take")
        shm = self.blocks.get(a["block"])
        n = int(np.prod(a["shape"])) * int(a["dtype"][1])
        if shm is None or a["offset"] + n > shm.size:
            raise HelperError("bad_data", "An array lies outside its block")
        return np.ndarray(a["shape"], "<" + a["dtype"] if a["dtype"] != "u1" else "u1", shm.buf, a["offset"])

    def world(self, d):
        w = self.worlds.get(d.get("world"))
        if w is None:
            raise HelperError("gone", "That world is not open")
        return w

    def do_hello(self, d):
        if d.get("api") != API:
            raise HelperError("api", f"The app speaks version {d.get('api')}, the helper {API}")
        import warp as wp
        wp.config.quiet = True
        wp.init()
        dev = self.device or ("cuda:0" if wp.is_cuda_available() else "cpu")
        self.device = dev
        v = wp.get_device(dev)
        r = {"api": API, "helper": "0.1", "solvers": {"sand": {"levels": ["grains"], "version": "1"}}, "device": dev,
             "card": v.name}
        if v.is_cuda:
            r.update(memory_mb=v.total_memory >> 20, free_mb=v.free_memory >> 20)
        return r

    def do_block(self, d):
        s = shared_memory.SharedMemory(name=d["name"])
        try:
            resource_tracker.unregister(s._name, "shared_memory")       # the app owns it: never removed here
        except Exception:
            pass
        self.blocks[d["name"]] = s
        return {}

    def do_open(self, d):
        if d["solver"] != "sand":
            raise HelperError("unknown", "No such solver")
        import sand
        a = {k: self.array(v) for k, v in d["arrays"].items()}
        w = sand.Sand(d["settings"], a, self.device)
        w.slots = [{k: self.array(v) for k, v in s.items()} for s in d["slots"]]
        self.worlds[d["world"]] = w
        return {"count": w.max, "lump": w.lump}

    def do_body(self, d):
        self.world(d).body(d["body"], np.array(d["mesh"]["points"], np.float32), np.array(d["mesh"]["faces"], np.int32),
                           d.get("friction", 0.35))
        return {}

    def do_run(self, d):
        w, t = self.world(d), time.perf_counter()
        w.run(d["dt"], d.get("steps", 1), {k: v for k, v in d["places"].items()}, d.get("jump", False), d.get("corner"))
        n = w.write(w.slots[d["slot"]])
        if not np.isfinite(w.slots[d["slot"]]["top"]).all():
            raise HelperError("unstable", "The sand flew apart")
        return {"frame": d["frame"], "slot": d["slot"], "count": n, "ms": (time.perf_counter() - t) * 1000,
                "exact": d["mode"] == "bake", "short": getattr(w, "short", 0)}

    def do_keep(self, d):
        self.world(d).keep(d["mark"])
        return {}

    def do_back(self, d):
        if not self.world(d).back(d["mark"]):
            raise HelperError("gone", "That mark is no longer kept")
        return {}

    def do_close(self, d):
        self.world(d).close()
        del self.worlds[d["world"]]
        return {}

    def do_ping(self, d):
        return {"worlds": list(self.worlds)}


def main():
    a = sys.argv
    threading.Thread(target=watch, args=(int(a[a.index("--parent") + 1]),), daemon=True).start()
    m = Main(a[a.index("--device") + 1] if "--device" in a else "")
    while True:
        d = read()
        if d is None:
            break
        r = {"re": d.get("n")}
        if d.get("do") == "bye":
            send({**r, "ok": True})
            break
        f = getattr(m, "do_" + str(d.get("do")), None)
        try:
            if f is None:
                raise HelperError("unknown", f"The helper does not know '{d.get('do')}'")
            r.update(ok=True, **f(d))
        except HelperError as e:
            r.update(ok=False, error=e.error, text=e.text)
        except MemoryError:
            r.update(ok=False, error="memory", text="Not enough memory")
        except Exception as e:
            import traceback
            traceback.print_exc()
            low = "memory" in str(e).lower() and "alloc" in str(e).lower()
            r.update(ok=False, error="memory" if low else "internal", text=" ".join(str(e).split())[:300])
        send(r)
    os._exit(0)


main()
