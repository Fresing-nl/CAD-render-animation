"""How fast a web 3D page turns on this PC (task 0734), no Blender.

``web3d_env.read_page`` opens a page with software drawing and a virtual clock: right for checking what a page shows,
useless for its speed. Here the page is opened in Edge or Chrome without a window but WITH the graphics card and a
real clock, and asked through the browser's own debugging connection (the DevTools protocol over a local WebSocket,
written out below with the standard library only – Blender's Python has no WebSocket package):

- the time until the page says "ready",
- the view turned round the model, a step every picture, for some seconds: pictures a second,
- what one picture costs: draw calls, triangles, the processor's time for one picture, and how the parts were merged.

The browser gets its own empty profile (never the user's open browser) and only listens on 127.0.0.1.
"""

from __future__ import annotations

import base64
import json
import os
import pathlib
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import time
import urllib.request

TURN_JS = r"""(async function (S) {
  var c = frPage.cameraState(), p = c.pos, t = c.target;
  var dx = p[0] - t[0], dz = p[2] - t[2], r = Math.hypot(dx, dz), a0 = Math.atan2(dz, dx);
  var f0 = frPage.frames, t0 = performance.now(), k = 0;
  await new Promise(function (done) {
    function step() {
      k++;
      var a = a0 + k * 0.01;
      frPage.setCamera([t[0] + r * Math.cos(a), p[1], t[2] + r * Math.sin(a)], t);
      if (performance.now() - t0 < S * 1000) requestAnimationFrame(step); else done();
    }
    requestAnimationFrame(step);
  });
  var dt = (performance.now() - t0) / 1000;
  return JSON.stringify({ fps: (frPage.frames - f0) / dt, draw: frPage.drawInfo(), level: frPage.level,
                          gpu: frPage.gpu, warned: frPage.warned, errors: frPage.errors });
})(%s)"""


class _Socket:
    """The smallest WebSocket client the DevTools protocol needs: text frames, masked from us, unmasked to us."""

    def __init__(self, url: str, timeout: float):
        rest = url.split("://", 1)[1]
        host_port, path = rest.split("/", 1)
        host, port = host_port.rsplit(":", 1)
        self.s = socket.create_connection((host, int(port)), timeout=timeout)
        key = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f"GET /{path} HTTP/1.1\r\nHost: {host_port}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                        f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n").encode())
        head = b""
        while b"\r\n\r\n" not in head:
            got = self.s.recv(4096)
            if not got:
                raise RuntimeError("the browser closed its debugging connection")
            head += got
        if b" 101 " not in head.split(b"\r\n", 1)[0]:
            raise RuntimeError("the browser refused its debugging connection")
        self.buf = head.split(b"\r\n\r\n", 1)[1]

    def _exact(self, n: int) -> bytes:
        while len(self.buf) < n:
            got = self.s.recv(65536)
            if not got:
                raise RuntimeError("the browser closed its debugging connection")
            self.buf += got
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def send(self, text: str) -> None:
        data = text.encode("utf-8")
        n = len(data)
        head = bytes([0x81])
        if n < 126:
            head += bytes([0x80 | n])
        elif n < 65536:
            head += bytes([0x80 | 126]) + struct.pack(">H", n)
        else:
            head += bytes([0x80 | 127]) + struct.pack(">Q", n)
        mask = os.urandom(4)
        self.s.sendall(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def recv(self) -> str:
        parts = []
        while True:
            b0, b1 = self._exact(2)
            n = b1 & 0x7F
            if n == 126:
                n = struct.unpack(">H", self._exact(2))[0]
            elif n == 127:
                n = struct.unpack(">Q", self._exact(8))[0]
            mask = self._exact(4) if b1 & 0x80 else b""
            data = self._exact(n)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            op = b0 & 0x0F
            if op == 8:
                raise RuntimeError("the browser closed its debugging connection")
            if op in (9, 10):                      # ping / pong
                continue
            parts.append(data)
            if b0 & 0x80:
                return b"".join(parts).decode("utf-8", "replace")

    def close(self) -> None:
        try:
            self.s.close()
        except OSError:
            pass


class _Page:
    def __init__(self, ws: _Socket):
        self.ws, self.n = ws, 0

    def call(self, method: str, params: dict | None = None) -> dict:
        self.n += 1
        self.ws.send(json.dumps({"id": self.n, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(self.ws.recv())
            if msg.get("id") == self.n:
                if "error" in msg:
                    raise RuntimeError(f"{method}: {msg['error'].get('message', msg['error'])}")
                return msg.get("result", {})

    def value(self, expr: str, wait: bool = False):
        r = self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": wait})
        if r.get("exceptionDetails"):
            raise RuntimeError(f"the page failed: {r['exceptionDetails'].get('text', '')[:200]}")
        return r.get("result", {}).get("value")


START_S = 60.0            # s a browser may take to open its debugging connection, and again to answer there


def _port(profile: str, proc, seconds: float) -> int:
    end = time.time() + seconds
    path = os.path.join(profile, "DevToolsActivePort")
    while time.time() < end:
        if proc.poll() is not None:
            raise RuntimeError(f"the browser stopped at its start (exit code {proc.returncode})")
        try:
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            if "\n" in text:                       # written whole: "port\n/devtools/browser/…"
                return int(text.split("\n", 1)[0].strip())
        except (OSError, ValueError):
            pass
        time.sleep(0.1)
    raise RuntimeError("the browser opened no debugging connection")


def _targets(port: int, seconds: float = START_S, each: float = 10.0) -> list:
    """The browser's open pages. Its port is open before it answers there: on a busy PC the first question can go
    unanswered for more than 10 s (task 1022: 12 runs red for it in five days), so it is asked again until ``seconds``."""
    # never through a proxy: urllib takes Windows' system proxy, and 127.0.0.1 is not bypassed there
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    end = time.monotonic() + seconds
    while True:
        try:
            with opener.open(f"http://127.0.0.1:{port}/json/list", timeout=each) as r:
                return json.loads(r.read().decode("utf-8"))
        except (OSError, ValueError):
            if time.monotonic() >= end:
                raise
            time.sleep(0.2)


def turn(page_path: str, browser: str = "", query: str = "", seconds: float = 6.0, size=(1600, 900),
         timeout: float = 240.0) -> dict:
    """Open ``page_path`` (with ``query``), wait for "ready", turn the view for ``seconds``. Returns {open_s, fps,
    calls, triangles, render_ms, level, gpu, software, merge, heap_mb}. Raises RuntimeError with a plain reason."""
    from . import web3d_env as env
    browser = browser or env.find_browser()
    if not browser:
        raise RuntimeError("no Edge, Chrome or Chromium found")
    profile = tempfile.mkdtemp(prefix="fresing_turn_")
    head = [] if "headless-shell" in os.path.basename(browser) else ["--headless=new"]
    args = [browser, *head, f"--user-data-dir={profile}", "--remote-debugging-port=0", "--no-first-run",
            "--no-default-browser-check", "--disable-extensions", "--ignore-gpu-blocklist",
            "--enable-unsafe-swiftshader",            # only a PC without a graphics card falls back to it
            f"--window-size={int(size[0])},{int(size[1])}", "about:blank"]
    flags = 0
    if sys.platform == "win32":
        flags = 0x08000000                             # CREATE_NO_WINDOW
    else:
        args.insert(1, "--no-sandbox")                 # as web3d_env.read_page (task 0430)
    try:
        proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=flags)
    except OSError as exc:
        shutil.rmtree(profile, ignore_errors=True)
        raise RuntimeError(f"the browser could not be started ({exc})") from exc
    ws = None
    try:
        targets = _targets(_port(profile, proc, START_S))
        target = next((t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")), None)
        if target is None:
            raise RuntimeError("the browser showed no page")
        ws = _Socket(target["webSocketDebuggerUrl"], 60.0)   # a busy page answers late
        pg = _Page(ws)
        pg.call("Emulation.setDeviceMetricsOverride", {"width": int(size[0]), "height": int(size[1]),
                                                        "deviceScaleFactor": 1, "mobile": False})
        url = pathlib.Path(os.path.abspath(page_path)).as_uri() + ("?" + query if query else "")
        t0 = time.time()
        pg.call("Page.navigate", {"url": url})
        state = ""
        while time.time() - t0 < timeout:
            try:
                state = pg.value("(document.documentElement && document.documentElement.dataset.frState) || ''") or ""
            except RuntimeError:                   # asked while the new page replaced the blank one
                state = ""
            if state.startswith("ready") or state.startswith("error") or state == "no-webgl":
                break
            time.sleep(0.1)
        open_s = time.time() - t0
        if not state.startswith("ready"):
            raise RuntimeError(f"the page did not get ready in {timeout:.0f} s: {state[:120] or 'loading'}")
        ws.s.settimeout(float(seconds) + 60.0)
        got = json.loads(pg.value(TURN_JS % float(seconds), wait=True))
        ws.s.settimeout(60.0)
        heap = pg.call("Runtime.getHeapUsage").get("usedSize", 0)
        draw = got.get("draw") or {}
        gpu = str(got.get("gpu") or "")
        return {"open_s": open_s, "fps": float(got.get("fps") or 0.0), "calls": draw.get("calls"),
                "triangles": draw.get("triangles"), "render_ms": draw.get("renderMs"), "merge": draw.get("merge"),
                "level": got.get("level"), "gpu": gpu, "errors": got.get("errors") or [],
                "software": bool(got.get("warned")) or "swiftshader" in gpu.lower(),
                "heap_mb": heap / 1e6, "browser": os.path.basename(browser)}
    except (OSError, ValueError, TypeError, AttributeError, struct.error) as exc:   # a lost connection, a bad answer
        raise RuntimeError(f"the browser's debugging connection failed ({type(exc).__name__}: {exc})") from exc
    finally:
        if ws is not None:
            ws.close()
        if sys.platform == "win32":                    # the browser's helper processes too
            kill = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "taskkill.exe")
            try:
                subprocess.run([kill, "/F", "/T", "/PID", str(proc.pid)], capture_output=True, creationflags=flags,
                               timeout=30)
            except (OSError, subprocess.SubprocessError):
                pass
        try:
            proc.kill()
            proc.wait(timeout=10)
        except (OSError, subprocess.SubprocessError):
            pass
        for _ in range(10):                            # helpers may hold the profile for a moment
            shutil.rmtree(profile, ignore_errors=True)
            if not os.path.exists(profile):
                break
            time.sleep(0.5)
