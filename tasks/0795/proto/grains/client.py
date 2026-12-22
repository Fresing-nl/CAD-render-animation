"""The app's side of HELPER-API.md (task 0795, trial): starts the helper, owns the shared memory, never waits in ``poll``."""

import json
import os
import queue
import struct
import subprocess
import threading
from multiprocessing import shared_memory

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))


class Gone(RuntimeError):
    pass


class Client:
    def __init__(self, python, device="", log=None):
        self.log = open(log or os.devnull, "ab")
        self.p = subprocess.Popen([python, os.path.join(HERE, "helper_main.py"), "--parent", str(os.getpid()), "--api", "1",
                                   *(["--device", device] if device else [])], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=self.log)
        self.n, self.q, self.blocks = 0, queue.Queue(), []
        threading.Thread(target=self._read, daemon=True).start()

    def _read(self):
        f = self.p.stdout
        while True:
            h = f.read(8)
            if len(h) < 8 or h[:4] != b"FRH1":
                break
            self.q.put(json.loads(f.read(struct.unpack(">I", h[4:])[0])))
        self.q.put(None)

    def post(self, do, **kw):
        self.n += 1
        b = json.dumps({"do": do, "n": self.n, **kw}).encode()
        try:
            self.p.stdin.write(b"FRH1" + struct.pack(">I", len(b)) + b)
            self.p.stdin.flush()
        except OSError:
            raise Gone("the helper has ended") from None
        return self.n

    def poll(self, wait=0.0):
        """The next answer, or None when there is none yet."""
        try:
            r = self.q.get(timeout=wait) if wait else self.q.get_nowait()
        except queue.Empty:
            return None
        if r is None:
            raise Gone("the helper has ended")
        return r

    def ask(self, do, wait=300, **kw):
        n = self.post(do, **kw)
        r = self.poll(wait)
        if r is None:
            raise TimeoutError(do)
        assert r["re"] == n
        return r

    def arrays(self, **shapes):
        """New arrays in one new block: ({name: numpy view}, {name: how a message names it})."""
        off, at = 0, {}
        for k, (shape, t) in shapes.items():
            at[k] = off
            off += (int(np.prod(shape)) * int(t[1]) + 63) // 64 * 64
        s = shared_memory.SharedMemory(create=True, size=off, name=f"frh_{os.getpid()}_{len(self.blocks)}")
        self.blocks.append(s)
        r = self.ask("block", name=s.name, bytes=off)
        if not r["ok"]:
            raise RuntimeError(r["text"])
        return ({k: np.ndarray(sh, t, s.buf, at[k]) for k, (sh, t) in shapes.items()},
                {k: {"block": s.name, "offset": at[k], "dtype": t, "shape": list(sh)} for k, (sh, t) in shapes.items()})

    def close(self):
        try:
            self.post("bye")
            self.p.wait(2)
        except Exception:
            self.p.kill()
        for s in self.blocks:
            try:
                s.close()
            except BufferError:
                pass
            s.unlink()
        self.log.close()
