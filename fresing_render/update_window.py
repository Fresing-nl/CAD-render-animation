"""The update's own small window (task 0520, owner's pick P9): from Update now until the new app is up.

Today the app closes for an update and nothing shows for about a minute. This program shows a small window of its own
– "Downloading … 34 of 120 MB", "Installing …", "Starting Fresing Render again …" – that follows the update through
a small progress file, ``progress.json`` in the update folder:

* the app writes it while it downloads and saves (``blender/updates.py``: ``download``, ``saving``, ``closing``),
* ``update_helper.py`` while the app is closed (``waiting``, ``others``, ``installing``, ``starting``, ``failed``),
* the app started again writes ``up`` (or, after a failed update, ``open_again``) – the window then closes by itself.

On a failure the window says what failed and that the old version still works, and stays until it is closed.
Closing the window never stops the update.

The app starts it with Blender's own Python, as it starts the helper (a copy outside the extension folder, which the
update replaces): ``python -I -X utf8 update_window.py <progress.json> [<log file>]``. Plain Python, no Blender:
it runs while Blender is closed. On Windows the window is made with the Windows API (ctypes); elsewhere with tkinter
when Blender's Python has it (it does not on Linux today): then the program only writes "no window" in the log and
ends. The texts (``view``) are plain functions, tested without a window.
"""

from __future__ import annotations

import datetime
import json
import os
import re
import sys
import time

PROGRESS_FILE = "progress.json"
TICK_MS = 250                       # the window reads the progress file 4 times a second
UP_CLOSE_SECONDS = 3.0              # "open again" shows this long, then the window closes itself
STALE_SECONDS = 180.0               # no news for this long in a stage that should move: the update stopped
MAX_SECONDS = 30 * 60               # the window never stays longer than this
INSTALL_EXPECT = 75.0               # seconds an install usually takes (the bar's estimate while installing)

STAGES = ("download", "saving", "closing", "waiting", "others", "installing", "starting", "up", "failed",
          "cancelled")
FINISHED = ("up", "cancelled")       # the window closes by itself
TITLE = "Fresing Render update"
CLOSE_NOTE = "Closing this window does not stop the update."
MESSAGE_MAX = 150                   # a failure's message on the window (task 0662's review: never cut off)
APP_UP_SECONDS = 30.0               # task 0662: the app started again has run this long without saying "up": it is up
UP_STAGES = ("closing", "waiting", "others", "installing", "starting")   # an app that starts now ends these

# Task 0662: the window's Fresing look – the brand's colours (site/style.css, site/brand/fresing-render/README.txt;
# this program runs without Blender, so the values are copied, never imported). The dark ground of the app icon.
COLOURS = {
    "ground": "#1A2027",            # Deep Charcoal: the app icon's ground
    "band": "#252E36",              # Charcoal: the title band
    "green": "#479B29",             # Fresing Green: the mark's swoosh, the bar, the button's edge
    "green_bright": "#5CBF37",      # the button under the mouse
    "text": "#F1F3F5",              # Mist: the main line
    "sub": "#AEB7BF",               # the second line (Slate lightened for a dark ground)
    "track": "#2B343D",             # the bar's empty part, the button
    "line": "#3A444E",              # thin lines
    "failed": "#F0B44C",            # a failure's line (amber: it needs a look, nothing is broken)
    "white": "#FFFFFF",             # the mark's letters (the reversed mark) and the title
}

# The Fr mark: Fresing's brand, in a file of its own (``brand/fr-mark.json``, task 0919) – beside this program in the
# copy the app starts (``updates.launch_window``), else in the package's ``brand`` folder. Without it: no mark.
MARK_NAME = "fr-mark.json"


def read_mark(path: str = "") -> tuple:
    """((width, height), ((colour, path), …)) with a path of (x, y) and ("arc", radius, sweep, x, y); ((0, 1), ())
    without the file."""
    here = os.path.dirname(os.path.abspath(__file__))
    for p in [path] if path else [os.path.join(here, MARK_NAME), os.path.join(here, "brand", MARK_NAME)]:
        try:
            with open(p, encoding="utf-8") as f:
                d = json.load(f)
            paths = []
            for colour, key in (("green", "swoosh"), ("white", "letters")):
                for loop in d[key].split("Z"):
                    items = []
                    for cmd, args in re.findall(r"([MLA])([^MLA]*)", loop):
                        v = [float(a) for a in args.split()]
                        items.append(("arc", v[0], int(v[4]), v[5], v[6]) if cmd == "A" else (v[0], v[1]))
                    if items:
                        paths.append((colour, tuple(items)))
            return (float(d["size"][0]), float(d["size"][1])), tuple(paths)
        except (OSError, ValueError, KeyError, TypeError, IndexError):
            continue
    return (0.0, 1.0), ()


MARK_SIZE, MARK_PATHS = read_mark()


def rgb(name: str) -> tuple[int, int, int]:
    h = COLOURS[name].lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _arc_points(x0, y0, r, sweep, x1, y1, steps=10):
    """Points along the shorter circle arc of radius ``r`` from (x0, y0) to (x1, y1), as an SVG arc with large-arc 0
    (``sweep`` 1 = clockwise on the screen, y down); the end point last, the start left out."""
    import math
    mx, my = (x0 + x1) / 2, (y0 + y1) / 2
    dx, dy = x1 - x0, y1 - y0
    d = math.hypot(dx, dy)
    h = math.sqrt(max(0.0, r * r - (d / 2) ** 2))
    nx, ny = -dy / d, dx / d
    sign = 1 if sweep else -1                  # large-arc 0: the centre lies to the sweep's side of the chord
    cx, cy = mx + sign * h * nx, my + sign * h * ny
    a0, a1 = math.atan2(y0 - cy, x0 - cx), math.atan2(y1 - cy, x1 - cx)
    da = a1 - a0
    if sweep and da < 0:
        da += 2 * math.pi
    if not sweep and da > 0:
        da -= 2 * math.pi
    return [(cx + r * math.cos(a0 + da * i / steps), cy + r * math.sin(a0 + da * i / steps))
            for i in range(1, steps + 1)]


def mark_shapes(x: float, y: float, height: float) -> list:
    """The Fr mark ``height`` tall with its top left at (x, y): [(colour name, [(x, y), …]), …] in whole pixels."""
    k = height / MARK_SIZE[1]
    out = []
    for colour, path in MARK_PATHS:
        pts = []
        for item in path:
            if item[0] == "arc":
                _a, r, sweep, ex, ey = item
                pts += _arc_points(pts[-1][0], pts[-1][1], r, sweep, ex, ey)
            else:
                pts.append((float(item[0]), float(item[1])))
        out.append((colour, [(round(x + px * k), round(y + py * k)) for px, py in pts]))
    return out


def layout(scale: float = 1.0) -> dict:
    """The window's parts in client pixels at ``scale`` (DPI / 96): {name: (left, top, right, bottom)}, "size"."""
    def s(v):
        return int(round(v * scale))
    w, h = s(560), s(292)
    return {
        "size": (w, h),
        "band": (0, 0, w, s(58)),
        "mark": (s(20), s(15), s(20 + 28 * MARK_SIZE[0] / MARK_SIZE[1]), s(43)),
        "title": (s(70), s(14), w - s(20), s(44)),
        "line": (s(24), s(72), w - s(24), s(138)),
        "bar": (s(24), s(144), w - s(24), s(152)),
        "sub": (s(24), s(162), w - s(24), s(228)),
        "close": (w - s(24) - s(104), h - s(24) - s(32), w - s(24), h - s(24)),
    }


def hit_close(x: int, y: int, scale: float = 1.0) -> bool:
    left, top, right, bottom = layout(scale)["close"]
    return left <= x < right and top <= y < bottom


def pid_alive(pid) -> bool:
    """Is process ``pid`` running? (this program runs on its own: no import of the helper)."""
    try:
        pid = int(pid or 0)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes as W
        k = ctypes.WinDLL("kernel32", use_last_error=True)
        k.OpenProcess.argtypes = [W.DWORD, W.BOOL, W.DWORD]
        k.OpenProcess.restype = W.HANDLE
        k.GetExitCodeProcess.argtypes = [W.HANDLE, ctypes.POINTER(W.DWORD)]
        k.GetExitCodeProcess.restype = W.BOOL
        k.CloseHandle.argtypes = [W.HANDLE]
        k.CloseHandle.restype = W.BOOL
        handle = k.OpenProcess(0x1000, False, pid)              # PROCESS_QUERY_LIMITED_INFORMATION
        if not handle:
            return ctypes.get_last_error() == 5                 # ERROR_ACCESS_DENIED: it exists
        try:
            code = W.DWORD()
            return bool(k.GetExitCodeProcess(handle, ctypes.byref(code))) and code.value == 259   # STILL_ACTIVE
        finally:
            k.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except OSError:
        return True
    return True


def download_amount(done, total) -> str:
    """"79 of 83 MB" – the same words and rounding in the side panel and in the window (task 0662)."""
    return f"{_mb(done)} of {_mb(total)} MB" if total else f"{_mb(done)} MB"


def after_download(save: str = "") -> str:
    """What happens once the download is done – one sentence in the side panel and in the window (task 0662)."""
    if save == "DONT_SAVE":
        return "Then Fresing Render closes without saving and opens again with the new version."
    return "Then Fresing Render saves your project, closes and opens again with the new version."


# ---------------------------------------------------------------------------------------------- the progress file

def write(path: str, **fields) -> bool:
    """Write the progress file (atomic: a new file swapped in). ``fields`` replace the whole content, plus the time
    ``t``. Never raises: the update must never stop for its window. Windows refuses a swap while another program
    holds the file for a moment (the window reads it 4 times a second): tried again a few times."""
    if not path:
        return False
    data = dict(fields, t=time.time())
    try:
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        tmp = f"{path}.{os.getpid()}.new"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
    except OSError:
        return False
    return _swap_in(tmp, path, data)


def _swap_in(tmp: str, path: str, data: dict) -> bool:
    """``os.replace`` for about 2 s; Windows refuses it while a reader has the file open (up to ~0.5 s measured). Still
    refused: the content written in place (that works with readers open; a reader that catches it half-written reads
    None and keeps what it had)."""
    for i in range(12):
        try:
            os.replace(tmp, path)
            return True
        except OSError:
            time.sleep(min(0.3, 0.03 * (i + 1)))
    try:
        os.remove(tmp)
    except OSError:
        pass
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
        return True
    except OSError:
        return False


def read(path: str) -> dict | None:
    """The progress file's content, or None (missing, half-written, unreadable)."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def update(path: str, **fields) -> bool:
    """Write the file with ``fields`` changed and the rest kept (the version, the old version, the window's pid)."""
    old = read(path) or {}
    old.pop("t", None)
    old.update(fields)
    return write(path, **old)


def set_stage(path: str, stage: str, **fields) -> bool:
    """A new stage (``since`` = when it began, kept while the stage stays) with ``fields`` changed, the rest kept."""
    if not path:
        return False
    old = read(path) or {}
    if old.get("stage") != stage:
        fields.setdefault("since", time.time())
    return update(path, stage=stage, **fields)


def mark_up(path: str, version: str, pid: int = 0) -> str:
    """The app started (again): ``up`` (the window closes) – or, after a failed update, the failure stays on the
    window with "It is open again". Returns the stage written, '' when there was no update to report.

    Task 0662: also an app the user started by hand: a download whose app (``app_pid``) is gone was stopped –
    ``cancelled`` (the window closes); a download the app ``pid`` itself still runs is left alone."""
    p = read(path)
    if not p or p.get("stage") in FINISHED:
        return ""
    stage = p.get("stage")
    if stage == "failed":
        if p.get("open_again"):
            return ""
        update(path, open_again=True, running=version)
        return "open_again"
    if stage in ("download", "saving"):
        app = int(p.get("app_pid") or 0)
        if not app or app == (pid or os.getpid()) or pid_alive(app):
            return ""
        set_stage(path, "cancelled")
        return "cancelled"
    if stage not in UP_STAGES:
        return ""
    if stage in ("closing", "waiting", "others"):        # the old app still closing: a second app is not "up"
        app = int(p.get("app_pid") or 0)
        if app and app != (pid or os.getpid()) and pid_alive(app):
            return ""
    set_stage(path, "up", running=version)
    return "up"


# ---------------------------------------------------------------------------------------------- what it says

def _mb(n) -> str:
    try:
        return f"{float(n) / 1e6:.0f}"
    except (TypeError, ValueError):
        return "?"


def view(p: dict | None, now: float, shown_at: float) -> dict:
    """What the window shows for the progress ``p`` at time ``now`` (it opened at ``shown_at``).

    Returns {"line": main line, "sub": second line, "fraction": 0…1 or None (no bar), "failed": bool,
    "close_in": seconds until it closes itself (None = it stays), "button": text of its button}."""
    p = p or {}
    stage = p.get("stage") or ""
    to = p.get("to") or "the new version"
    old = p.get("from") or "the old version"
    t = float(p.get("t") or now)
    age = max(0.0, now - t)
    since = max(0.0, now - float(p.get("since") or t))
    out = {"line": "", "sub": CLOSE_NOTE, "fraction": None, "failed": False, "close_in": None, "button": "Close"}
    if now - shown_at > MAX_SECONDS and stage != "failed":           # a failure stays until it is closed
        return dict(out, line="The update window closes.", sub="", close_in=0.0)
    if stage == "starting" and p.get("app_up"):           # task 0662: the app started again runs, unsaid "up"
        stage = "up"
        age = max(0.0, now - float(p.get("app_up")))
    if stage == "download":
        total, done = p.get("total") or 0, p.get("done") or 0
        out["line"] = f"Downloading Fresing Render {to} … {download_amount(done, total)}"
        try:
            out["fraction"] = min(1.0, float(done) / float(total)) if total else 0.0
        except (TypeError, ValueError):
            out["fraction"] = 0.0
        out["sub"] = after_download(p.get("save") or "") + " " + CLOSE_NOTE
    elif stage == "saving":
        out["line"], out["fraction"] = "Saving your project …", 1.0
    elif stage in ("closing", "waiting"):
        out["line"], out["fraction"] = f"Fresing Render closes to install {to} …", 1.0
    elif stage == "others":
        out["line"] = "Waiting for the other Fresing Render windows to close (a second window, a queued render, the PC check) …"
        out["fraction"] = 0.0
    elif stage == "installing":
        out["line"] = f"Installing {to} … ({since:.0f} s)"
        out["fraction"] = min(0.95, since / INSTALL_EXPECT)
        out["sub"] = "Fresing Render opens again by itself. Please do not start it meanwhile."
    elif stage == "starting":
        out["line"], out["fraction"] = f"Starting Fresing Render {to} again …", 1.0
        out["sub"] = "The window closes once the app is open."
    elif stage == "up":
        out["line"], out["fraction"] = f"Fresing Render {p.get('running') or to} is open again.", 1.0
        out["sub"], out["close_in"] = "", max(0.0, UP_CLOSE_SECONDS - age)
    elif stage == "cancelled":
        out.update(line="The update was stopped. Nothing was changed.", sub="", close_in=0.0)
    elif stage == "failed":
        msg = (p.get("message") or "the update stopped").strip()
        if len(msg) > MESSAGE_MAX:                       # three lines at most on the window (the log has it all)
            msg = msg[:MESSAGE_MAX - 1].rstrip() + "…"
        out["line"] = "The update did not work: " + msg
        if p.get("changed") is False:
            out["sub"] = f"Nothing was changed: {old} still works."
        elif "installed" in p and not p.get("installed"):            # the install failed and nothing was put back
            out["sub"] = ("Start Fresing Render from the Desktop: it says what happened. If it does not open, run "
                          "Install.bat of the new version.")
        else:
            out["sub"] = f"The old version {old} still works" + (
                " – it is open again." if p.get("open_again") else " – it opens again by itself.")
        out["failed"] = True
    else:
        out["line"] = "Getting the update ready …"
    if stage in ("download", "saving", "closing", "waiting", "installing", "starting") and age > STALE_SECONDS:
        if stage == "starting":
            out.update(line=f"{to} is installed, but Fresing Render did not open again by itself.",
                       sub="Start it from the Desktop or the Start menu.", failed=True, close_in=None)
        elif stage == "installing":
            out.update(line="The installer has not answered for a few minutes.",
                       sub="Wait a little longer; if nothing happens, start Fresing Render from the Desktop – it "
                           "says what happened.", failed=True, close_in=None)
        else:
            out.update(line="The update stopped before anything was changed.",
                       sub=f"{old} still works: start it from the Desktop if it is not open.", failed=True,
                       close_in=None)
    return out


# ---------------------------------------------------------------------------------------------- the log

class Log:
    """Lines "window: …" in the update's log (the helper's log file, UTF-8); each text once in a row."""

    def __init__(self, path: str):
        self.path, self.last = path, None

    def __call__(self, text: str, once: bool = True) -> None:
        if once and text == self.last:
            return
        self.last = text
        line = f"{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}  window: {text}"
        try:
            print(line, flush=True)
        except Exception:  # noqa: BLE001 - a hidden console's code page
            pass
        if self.path:
            try:
                with open(self.path, "a", encoding="utf-8") as fh:
                    fh.write(line + "\n")
            except OSError:
                pass


class Follow:
    """The window's state between ticks: reads the file, works out the view, decides when to close. The window
    front ends call ``tick()`` and draw what it returns."""

    def __init__(self, progress: str, log: Log, clock=time.time, pid: int = 0):
        self.progress, self.log, self.clock, self.pid = progress, log, clock, pid
        self.shown_at = clock()
        self.close_at: float | None = None
        self.last: dict | None = None
        self._alive: tuple | None = None
        self._pid_again = False

    def app_running(self, p: dict | None, now: float) -> dict | None:
        """Task 0662: "starting" and the app the helper started again (``app_pid``, written once it runs) has been
        running ``APP_UP_SECONDS`` without saying "up" (its note lost, a slow start, an app that never tells): it
        is up – ``app_up`` = since when. Asked once a second at most."""
        if not p or p.get("stage") != "starting" or not p.get("app_pid") or not p.get("restarted"):
            return p
        try:
            up_at = float(p["restarted"]) + APP_UP_SECONDS
        except (TypeError, ValueError):
            return p
        if now < up_at:
            return p
        if self._alive is None or now - self._alive[0] >= 1.0:
            self._alive = (now, pid_alive(p.get("app_pid")))
        return dict(p, app_up=up_at) if self._alive[1] else p

    def tick(self) -> dict:
        now = self.clock()
        p = read(self.progress)
        if p is None:                                # refused for a moment, or caught half-written: keep the last
            p = self.last
        else:
            if self.last and self.last.get("stage") not in ("download", None) and p.get("stage") == "download":
                self.shown_at = now                  # a new update taken over by this window (after a failure)
            if self.pid and not p.get("window_pid") and not self._pid_again:
                self._pid_again = True                  # once: every writer keeps it (a read-modify-write races)
                update(self.progress, window_pid=self.pid)      # an app's write may have dropped it
            self.last = p
        p = self.app_running(p, now)
        try:
            v = view(p, now, self.shown_at)
        except Exception as exc:  # noqa: BLE001 - a strange file never keeps the window for ever
            self.log(f"error: {type(exc).__name__}: {exc}")
            v = view(None, now, self.shown_at)
            if now - self.shown_at > MAX_SECONDS:
                v = dict(v, close_in=0.0)
        self.log(re.sub(r" \(\d+ s\)$", "", v["line"]) + (" | " + v["sub"] if v["failed"] and v["sub"] else ""))
        if v["close_in"] is not None:
            self.close_at = now + v["close_in"] if self.close_at is None else min(self.close_at, now + v["close_in"])
        else:
            self.close_at = None
        v["close"] = self.close_at is not None and now >= self.close_at
        return v


# ---------------------------------------------------------------------------------------------- Windows

def _run_windows(follow: Follow) -> str:
    """The window, made with the Windows API in Fresing's look (task 0662): a dark ground, the title band with the Fr
    mark, two lines, Fresing Green's bar and a Close button – all painted by this program (no grey system controls),
    sharp at any display scaling. Returns how it ended. Runs its own message loop; a timer reads the progress file."""
    import ctypes
    from ctypes import wintypes as W

    user32 = ctypes.WinDLL("user32", use_last_error=True)
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
    LRESULT = W.LPARAM
    WNDPROC = ctypes.WINFUNCTYPE(LRESULT, W.HWND, W.UINT, W.WPARAM, W.LPARAM)

    class WNDCLASSW(ctypes.Structure):
        _fields_ = [("style", W.UINT), ("lpfnWndProc", WNDPROC), ("cbClsExtra", ctypes.c_int),
                    ("cbWndExtra", ctypes.c_int), ("hInstance", W.HINSTANCE), ("hIcon", W.HICON),
                    ("hCursor", W.HANDLE), ("hbrBackground", W.HANDLE), ("lpszMenuName", W.LPCWSTR),
                    ("lpszClassName", W.LPCWSTR)]

    class PAINTSTRUCT(ctypes.Structure):
        _fields_ = [("hdc", W.HDC), ("fErase", W.BOOL), ("rcPaint", W.RECT), ("fRestore", W.BOOL),
                    ("fIncUpdate", W.BOOL), ("rgbReserved", ctypes.c_byte * 32)]

    class TRACKMOUSEEVENT(ctypes.Structure):
        _fields_ = [("cbSize", W.DWORD), ("dwFlags", W.DWORD), ("hwndTrack", W.HWND), ("dwHoverTime", W.DWORD)]

    def sig(lib, name, args, res):
        f = getattr(lib, name)
        f.argtypes, f.restype = args, res
        return f

    sig(kernel32, "GetModuleHandleW", [W.LPCWSTR], W.HMODULE)
    sig(user32, "DefWindowProcW", [W.HWND, W.UINT, W.WPARAM, W.LPARAM], LRESULT)
    sig(user32, "RegisterClassW", [ctypes.POINTER(WNDCLASSW)], W.ATOM)
    sig(user32, "CreateWindowExW", [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int, ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID], W.HWND)
    sig(user32, "ShowWindow", [W.HWND, ctypes.c_int], W.BOOL)
    sig(user32, "UpdateWindow", [W.HWND], W.BOOL)
    sig(user32, "InvalidateRect", [W.HWND, W.LPVOID, W.BOOL], W.BOOL)
    sig(user32, "BeginPaint", [W.HWND, ctypes.POINTER(PAINTSTRUCT)], W.HDC)
    sig(user32, "EndPaint", [W.HWND, ctypes.POINTER(PAINTSTRUCT)], W.BOOL)
    sig(user32, "GetClientRect", [W.HWND, ctypes.POINTER(W.RECT)], W.BOOL)
    sig(user32, "FillRect", [W.HDC, ctypes.POINTER(W.RECT), W.HANDLE], ctypes.c_int)
    sig(user32, "DrawTextW", [W.HDC, W.LPCWSTR, ctypes.c_int, ctypes.POINTER(W.RECT), W.UINT], ctypes.c_int)
    sig(user32, "SendMessageW", [W.HWND, W.UINT, W.WPARAM, W.LPARAM], LRESULT)
    sig(user32, "SetTimer", [W.HWND, W.WPARAM, W.UINT, W.LPVOID], W.WPARAM)
    sig(user32, "KillTimer", [W.HWND, W.WPARAM], W.BOOL)
    sig(user32, "GetMessageW", [ctypes.POINTER(W.MSG), W.HWND, W.UINT, W.UINT], W.BOOL)
    sig(user32, "TranslateMessage", [ctypes.POINTER(W.MSG)], W.BOOL)
    sig(user32, "DispatchMessageW", [ctypes.POINTER(W.MSG)], LRESULT)
    sig(user32, "PostQuitMessage", [ctypes.c_int], None)
    sig(user32, "DestroyWindow", [W.HWND], W.BOOL)
    sig(user32, "LoadCursorW", [W.HINSTANCE, W.LPVOID], W.HANDLE)
    sig(user32, "SetCursor", [W.HANDLE], W.HANDLE)
    sig(user32, "GetSystemMetrics", [ctypes.c_int], ctypes.c_int)
    sig(user32, "SetForegroundWindow", [W.HWND], W.BOOL)
    sig(user32, "AdjustWindowRectEx", [ctypes.POINTER(W.RECT), W.DWORD, W.BOOL, W.DWORD], W.BOOL)
    sig(user32, "LoadImageW", [W.HINSTANCE, W.LPCWSTR, W.UINT, ctypes.c_int, ctypes.c_int, W.UINT], W.HANDLE)
    sig(user32, "DestroyIcon", [W.HICON], W.BOOL)
    sig(user32, "TrackMouseEvent", [ctypes.POINTER(TRACKMOUSEEVENT)], W.BOOL)
    sig(gdi32, "CreateFontW", [ctypes.c_int] * 5 + [W.DWORD] * 8 + [W.LPCWSTR], W.HANDLE)
    sig(gdi32, "DeleteObject", [W.HANDLE], W.BOOL)
    sig(gdi32, "CreateSolidBrush", [W.DWORD], W.HANDLE)
    sig(gdi32, "CreatePen", [ctypes.c_int, ctypes.c_int, W.DWORD], W.HANDLE)
    sig(gdi32, "SelectObject", [W.HDC, W.HANDLE], W.HANDLE)
    sig(gdi32, "SetTextColor", [W.HDC, W.DWORD], W.DWORD)
    sig(gdi32, "SetBkMode", [W.HDC, ctypes.c_int], ctypes.c_int)
    sig(gdi32, "Polygon", [W.HDC, ctypes.POINTER(W.POINT), ctypes.c_int], W.BOOL)
    sig(gdi32, "CreateCompatibleDC", [W.HDC], W.HDC)
    sig(gdi32, "CreateCompatibleBitmap", [W.HDC, ctypes.c_int, ctypes.c_int], W.HANDLE)
    sig(gdi32, "DeleteDC", [W.HDC], W.BOOL)
    sig(gdi32, "BitBlt", [W.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, W.HDC, ctypes.c_int,
                          ctypes.c_int, W.DWORD], W.BOOL)

    WS_MAIN = 0x00C00000 | 0x00080000 | 0x00020000          # WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX
    WM_DESTROY, WM_PAINT, WM_CLOSE, WM_ERASEBKGND, WM_SETCURSOR = 0x0002, 0x000F, 0x0010, 0x0014, 0x0020
    WM_SETICON, WM_KEYDOWN, WM_TIMER, WM_MOUSEMOVE, WM_LBUTTONDOWN = 0x0080, 0x0100, 0x0113, 0x0200, 0x0201
    WM_LBUTTONUP, WM_MOUSELEAVE = 0x0202, 0x02A3
    DT_LEFT, DT_VCENTER, DT_CENTER, DT_WORDBREAK, DT_SINGLELINE, DT_NOPREFIX = 0, 4, 1, 0x10, 0x20, 0x800
    DT_CALCRECT = 0x400
    TIMER = 1

    try:                                        # sharp text at 125-200 % (Windows 10 1703+, else 8.1, else Vista);
        user32.SetProcessDpiAwarenessContext.argtypes = [W.HANDLE]     # system-aware: sized once from the system DPI
        if not user32.SetProcessDpiAwarenessContext(W.HANDLE(-2)):           # DPI_AWARENESS_CONTEXT_SYSTEM_AWARE
            raise OSError
    except Exception:  # noqa: BLE001
        try:
            ctypes.WinDLL("shcore").SetProcessDpiAwareness(1)                # PROCESS_SYSTEM_DPI_AWARE
        except Exception:  # noqa: BLE001
            try:
                user32.SetProcessDPIAware()
            except Exception:  # noqa: BLE001
                pass
    try:
        sig(user32, "GetDpiForSystem", [], W.UINT)
        dpi = int(user32.GetDpiForSystem()) or 96
    except Exception:  # noqa: BLE001
        dpi = 96
    scale = max(1.0, dpi / 96.0)
    lay = layout(scale)
    cw, ch = lay["size"]

    def ref(name):                              # COLORREF = 0x00BBGGRR
        r, g, b = rgb(name)
        return r | (g << 8) | (b << 16)

    brushes = {n: gdi32.CreateSolidBrush(ref(n)) for n in COLOURS}
    nopen = gdi32.CreatePen(5, 0, 0)            # PS_NULL: polygons without an outline

    def font(px, weight):
        return gdi32.CreateFontW(-int(round(px * scale)), 0, 0, 0, weight, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")

    fonts = {"title": font(19, 600), "line": font(16, 600), "sub": font(14, 400), "button": font(14, 600)}
    shapes = mark_shapes(lay["mark"][0], lay["mark"][1], lay["mark"][3] - lay["mark"][1])
    hinst = kernel32.GetModuleHandleW(None)
    state = {"ended": "closed", "v": None, "hover": False, "down": False, "tracking": False}

    def rect(t):
        return W.RECT(*t)

    def paint(hwnd):
        ps = PAINTSTRUCT()
        hdc = user32.BeginPaint(hwnd, ctypes.byref(ps))
        if not hdc:
            return
        try:
            mem = gdi32.CreateCompatibleDC(hdc)
            bmp = gdi32.CreateCompatibleBitmap(hdc, cw, ch)
            old_bmp = gdi32.SelectObject(mem, bmp)
            try:
                draw(mem)
                gdi32.BitBlt(hdc, 0, 0, cw, ch, mem, 0, 0, 0x00CC0020)          # SRCCOPY: no flicker
            finally:
                gdi32.SelectObject(mem, old_bmp)
                gdi32.DeleteObject(bmp)
                gdi32.DeleteDC(mem)
        finally:
            user32.EndPaint(hwnd, ctypes.byref(ps))

    def text(dc, s, box, fnt, colour, flags):
        gdi32.SelectObject(dc, fonts[fnt])
        gdi32.SetTextColor(dc, ref(colour))
        r = rect(box)
        user32.DrawTextW(dc, s, -1, ctypes.byref(r), flags | DT_NOPREFIX)

    def draw(dc):
        v = state["v"] or {"line": "Getting the update ready …", "sub": CLOSE_NOTE, "fraction": None,
                           "failed": False}
        user32.FillRect(dc, ctypes.byref(rect((0, 0, cw, ch))), brushes["ground"])
        user32.FillRect(dc, ctypes.byref(rect(lay["band"])), brushes["band"])
        b = lay["band"]
        user32.FillRect(dc, ctypes.byref(rect((b[0], b[3] - max(1, int(scale * 2)), b[2], b[3]))), brushes["green"])
        gdi32.SetBkMode(dc, 1)                                              # TRANSPARENT
        old_pen = gdi32.SelectObject(dc, nopen)
        for colour, pts in shapes:
            gdi32.SelectObject(dc, brushes[colour])
            arr = (W.POINT * len(pts))(*[W.POINT(x, y) for x, y in pts])
            gdi32.Polygon(dc, arr, len(pts))
        gdi32.SelectObject(dc, old_pen)
        t = lay["title"]
        text(dc, "Fresing Render", t, "title", "white", DT_LEFT | DT_VCENTER | DT_SINGLELINE)
        m = rect(t)                                                         # where "Fresing Render" ends
        user32.DrawTextW(dc, "Fresing Render", -1, ctypes.byref(m), DT_LEFT | DT_SINGLELINE | DT_CALCRECT)
        gap = int(round(7 * scale))
        text(dc, "update", (min(m.right + gap, t[2] - 1), t[1], t[2], t[3]), "title", "green_bright",
             DT_LEFT | DT_VCENTER | DT_SINGLELINE)
        text(dc, v["line"], lay["line"], "line", "failed" if v["failed"] else "text", DT_LEFT | DT_WORDBREAK)
        if v["fraction"] is not None and not v["failed"]:
            bl, bt, br, bb = lay["bar"]
            user32.FillRect(dc, ctypes.byref(rect(lay["bar"])), brushes["track"])
            fill = bl + int(round((br - bl) * max(0.0, min(1.0, float(v["fraction"])))))
            if fill > bl:
                user32.FillRect(dc, ctypes.byref(rect((bl, bt, fill, bb))), brushes["green"])
        text(dc, v["sub"], lay["sub"], "sub", "sub", DT_LEFT | DT_WORDBREAK)
        c = lay["close"]
        user32.FillRect(dc, ctypes.byref(rect(c)), brushes["green" if state["hover"] else "track"])
        edge = max(1, int(round(scale)))
        for e in ((c[0], c[1], c[2], c[1] + edge), (c[0], c[3] - edge, c[2], c[3]),
                  (c[0], c[1], c[0] + edge, c[3]), (c[2] - edge, c[1], c[2], c[3])):
            user32.FillRect(dc, ctypes.byref(rect(e)), brushes["green_bright" if state["hover"] else "green"])
        text(dc, "Close", c, "button", "white", DT_CENTER | DT_VCENTER | DT_SINGLELINE)

    def tick(hwnd):
        v = follow.tick()
        shown = state["v"]
        if shown is None or any(v.get(k) != shown.get(k) for k in ("line", "sub", "failed")) or \
                (v.get("fraction") is None) != (shown.get("fraction") is None) or \
                abs((v.get("fraction") or 0) - (shown.get("fraction") or 0)) > 0.001:
            state["v"] = v
            user32.InvalidateRect(hwnd, None, False)
        if v["close"]:
            state["ended"] = "by itself"
            user32.DestroyWindow(hwnd)

    def by_user(hwnd):
        state["ended"] = "closed by the user"
        user32.DestroyWindow(hwnd)

    def xy(lparam):
        x, y = lparam & 0xFFFF, (lparam >> 16) & 0xFFFF
        return (x - 0x10000 if x & 0x8000 else x), (y - 0x10000 if y & 0x8000 else y)

    @WNDPROC
    def wndproc(hwnd, msg, wparam, lparam):
        try:
            if msg == WM_TIMER:
                tick(hwnd)
                return 0
            if msg == WM_PAINT:
                paint(hwnd)
                return 0
            if msg == WM_ERASEBKGND:
                return 1                                    # the paint covers it all
            if msg == WM_MOUSEMOVE:
                over = hit_close(*xy(lparam), scale)
                if over and not state["tracking"]:
                    tme = TRACKMOUSEEVENT(ctypes.sizeof(TRACKMOUSEEVENT), 0x2, hwnd, 0)     # TME_LEAVE
                    state["tracking"] = bool(user32.TrackMouseEvent(ctypes.byref(tme)))
                if over != state["hover"]:
                    state["hover"] = over
                    user32.InvalidateRect(hwnd, None, False)
                return 0
            if msg == WM_MOUSELEAVE:
                state["tracking"] = False
                if state["hover"]:
                    state["hover"] = False
                    user32.InvalidateRect(hwnd, None, False)
                return 0
            if msg == WM_SETCURSOR and (lparam & 0xFFFF) == 1 and state["hover"]:      # HTCLIENT
                user32.SetCursor(user32.LoadCursorW(None, ctypes.c_void_p(32649)))        # IDC_HAND
                return 1
            if msg == WM_LBUTTONDOWN:
                state["down"] = hit_close(*xy(lparam), scale)
                return 0
            if msg == WM_LBUTTONUP:
                if state["down"] and hit_close(*xy(lparam), scale):
                    by_user(hwnd)
                state["down"] = False
                return 0
            if msg == WM_KEYDOWN and wparam in (0x1B, 0x0D):          # Esc, Enter: Close
                by_user(hwnd)
                return 0
            if msg == WM_CLOSE:
                by_user(hwnd)
                return 0
            if msg == WM_DESTROY:
                user32.KillTimer(hwnd, TIMER)
                user32.PostQuitMessage(0)
                return 0
        except Exception as exc:  # noqa: BLE001 - an error in the window never reaches Windows' own code
            follow.log(f"error: {type(exc).__name__}: {exc}")
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    icons = []
    ico = icon_path()
    if ico:
        for size in (user32.GetSystemMetrics(11), user32.GetSystemMetrics(49)):    # SM_CXICON, SM_CXSMICON
            h = user32.LoadImageW(None, ico, 1, size, size, 0x10)                  # IMAGE_ICON, LR_LOADFROMFILE
            icons.append(h)
    cls = WNDCLASSW()
    cls.lpfnWndProc = wndproc
    cls.hInstance = hinst
    cls.hCursor = user32.LoadCursorW(None, ctypes.c_void_p(32512))       # IDC_ARROW
    cls.hIcon = icons[0] if icons and icons[0] else None
    cls.hbrBackground = brushes["ground"]
    cls.lpszClassName = "FresingRenderUpdateWindow2"
    if not user32.RegisterClassW(ctypes.byref(cls)):
        raise OSError(f"RegisterClassW failed ({ctypes.get_last_error()})")
    frame = W.RECT(0, 0, cw, ch)
    user32.AdjustWindowRectEx(ctypes.byref(frame), WS_MAIN, False, 0)
    ww, wh = frame.right - frame.left, frame.bottom - frame.top
    x = max(0, (user32.GetSystemMetrics(0) - ww) // 2)
    y = max(0, (user32.GetSystemMetrics(1) - wh) // 3)
    hwnd = user32.CreateWindowExW(0, cls.lpszClassName, TITLE, WS_MAIN, x, y, ww, wh, None, None, hinst, None)
    if not hwnd:
        raise OSError(f"CreateWindowExW failed ({ctypes.get_last_error()})")
    try:                                        # a dark title bar to match (Windows 10 20H1+ / 11; else as it is)
        dwm = ctypes.WinDLL("dwmapi")
        dwm.DwmSetWindowAttribute.argtypes = [W.HWND, W.DWORD, W.LPVOID, W.DWORD]
        on = ctypes.c_int(1)
        dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(on), ctypes.sizeof(on))   # DWMWA_USE_IMMERSIVE_DARK_MODE
    except Exception:  # noqa: BLE001
        pass
    for kind, h in zip((1, 0), icons):          # ICON_BIG, ICON_SMALL
        if h:
            user32.SendMessageW(hwnd, WM_SETICON, kind, h)
    user32.ShowWindow(hwnd, 5)                  # SW_SHOW
    tick(hwnd)
    user32.UpdateWindow(hwnd)
    user32.SetForegroundWindow(hwnd)
    follow.log(f"shown (Fresing look, {dpi} dpi{', with icon' if any(icons) else ''})", once=False)
    user32.SetTimer(hwnd, TIMER, TICK_MS, None)
    msg = W.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))
    for h in list(brushes.values()) + list(fonts.values()) + [nopen]:
        if h:
            gdi32.DeleteObject(h)
    for h in icons:
        if h:
            user32.DestroyIcon(h)
    return state["ended"]


ICON_NAME = "update_window.ico"


def icon_path() -> str:
    """The app's icon next to this program (``updates.launch_window`` copies it there), '' when it is not."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ICON_NAME)
    return path if os.path.isfile(path) else ""


# ---------------------------------------------------------------------------------------------- elsewhere

def _run_tk(follow: Follow) -> str:
    import tkinter as tk                       # noqa: PLC0415 - Blender's Python on Linux has no tkinter today

    root = tk.Tk()
    root.title(TITLE)
    root.resizable(False, False)
    line = tk.Label(root, text="", wraplength=460, justify="left", anchor="w")
    line.pack(fill="x", padx=16, pady=(14, 4))
    sub = tk.Label(root, text="", wraplength=460, justify="left", anchor="w", fg="#555")
    sub.pack(fill="x", padx=16, pady=4)
    ended = {"how": "closed by the user"}
    tk.Button(root, text="Close", command=root.destroy).pack(anchor="e", padx=16, pady=(4, 12))
    follow.log("shown (tkinter)", once=False)

    def step():
        v = follow.tick()
        frac = "" if v["fraction"] is None or v["failed"] else f"  ({100 * v['fraction']:.0f} %)"
        line.config(text=v["line"] + frac)
        sub.config(text=v["sub"])
        if v["close"]:
            ended["how"] = "by itself"
            root.destroy()
            return
        root.after(TICK_MS, step)

    step()
    root.mainloop()
    return ended["how"]


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 2
    progress = argv[0]
    log = Log(argv[1] if len(argv) > 1 else "")
    update(progress, window_pid=os.getpid())
    follow = Follow(progress, log, pid=os.getpid())
    try:
        if sys.platform == "win32":
            how = _run_windows(follow)
        else:
            try:
                how = _run_tk(follow)
            except ImportError:
                log("no window on this system (no tkinter in this Python): the app's own panel shows the update",
                    once=False)
                return 0
    except Exception as exc:  # noqa: BLE001 - the window is a help; the update goes on without it
        log(f"could not show the window ({type(exc).__name__}: {exc})", once=False)
        return 1
    log(f"closed ({how})", once=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
