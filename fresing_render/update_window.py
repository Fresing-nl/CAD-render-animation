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


def mark_up(path: str, version: str) -> str:
    """The app started again: ``up`` (the window closes) – or, after a failed update, the failure stays on the
    window with "It is open again". Returns the stage written, '' when there was no update to report."""
    p = read(path)
    if not p or p.get("stage") in FINISHED:
        return ""
    if p.get("stage") == "failed":
        update(path, open_again=True, running=version)
        return "open_again"
    if p.get("stage") not in ("closing", "waiting", "others", "installing", "starting"):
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
    if now - shown_at > MAX_SECONDS:
        return dict(out, line="The update window closes.", sub="", close_in=0.0)
    if stage == "download":
        total, done = p.get("total") or 0, p.get("done") or 0
        out["line"] = (f"Downloading Fresing Render {to} … {_mb(done)} of {_mb(total)} MB" if total else
                       f"Downloading Fresing Render {to} … {_mb(done)} MB")
        out["fraction"] = min(1.0, done / total) if total else 0.0
        out["sub"] = "Then Fresing Render closes, updates and opens again by itself. " + CLOSE_NOTE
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

    def tick(self) -> dict:
        now = self.clock()
        p = read(self.progress)
        if p is None:                                # refused for a moment, or caught half-written: keep the last
            p = self.last
        else:
            if self.last and self.last.get("stage") not in ("download", None) and p.get("stage") == "download":
                self.shown_at = now                  # a new update taken over by this window (after a failure)
            if self.pid and not p.get("window_pid"):
                update(self.progress, window_pid=self.pid)      # an app's write may have dropped it
            self.last = p
        if now - self.shown_at > MAX_SECONDS:
            v = view(None, now, self.shown_at)
        else:
            try:
                v = view(p, now, self.shown_at)
            except Exception as exc:  # noqa: BLE001 - a strange file never keeps the window for ever
                self.log(f"error: {type(exc).__name__}: {exc}")
                v = view(None, now, self.shown_at)
        self.log(v["line"] + (" | " + v["sub"] if v["failed"] and v["sub"] else ""))
        if v["close_in"] is not None:
            self.close_at = now + v["close_in"] if self.close_at is None else min(self.close_at, now + v["close_in"])
        else:
            self.close_at = None
        v["close"] = self.close_at is not None and now >= self.close_at
        return v


# ---------------------------------------------------------------------------------------------- Windows

def _run_windows(follow: Follow) -> str:
    """The window, made with the Windows API: a title bar, two lines of text, a bar and Close. Returns how it
    ended. Runs its own message loop; a timer reads the progress file."""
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

    class INITCOMMONCONTROLSEX(ctypes.Structure):
        _fields_ = [("dwSize", W.DWORD), ("dwICC", W.DWORD)]

    kernel32.GetModuleHandleW.argtypes = [W.LPCWSTR]
    kernel32.GetModuleHandleW.restype = W.HMODULE
    user32.DefWindowProcW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
    user32.DefWindowProcW.restype = LRESULT
    user32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
    user32.RegisterClassW.restype = W.ATOM
    user32.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, ctypes.c_int, ctypes.c_int,
                                       ctypes.c_int, ctypes.c_int, W.HWND, W.HMENU, W.HINSTANCE, W.LPVOID]
    user32.CreateWindowExW.restype = W.HWND
    user32.ShowWindow.argtypes = [W.HWND, ctypes.c_int]
    user32.ShowWindow.restype = W.BOOL
    user32.UpdateWindow.argtypes = [W.HWND]
    user32.UpdateWindow.restype = W.BOOL
    user32.SetWindowTextW.argtypes = [W.HWND, W.LPCWSTR]
    user32.SetWindowTextW.restype = W.BOOL
    user32.SendMessageW.argtypes = [W.HWND, W.UINT, W.WPARAM, W.LPARAM]
    user32.SendMessageW.restype = LRESULT
    user32.SetTimer.argtypes = [W.HWND, W.WPARAM, W.UINT, W.LPVOID]
    user32.SetTimer.restype = W.WPARAM
    user32.KillTimer.argtypes = [W.HWND, W.WPARAM]
    user32.KillTimer.restype = W.BOOL
    user32.GetMessageW.argtypes = [ctypes.POINTER(W.MSG), W.HWND, W.UINT, W.UINT]
    user32.GetMessageW.restype = W.BOOL
    user32.TranslateMessage.argtypes = [ctypes.POINTER(W.MSG)]
    user32.TranslateMessage.restype = W.BOOL
    user32.DispatchMessageW.argtypes = [ctypes.POINTER(W.MSG)]
    user32.DispatchMessageW.restype = LRESULT
    user32.PostQuitMessage.argtypes = [ctypes.c_int]
    user32.PostQuitMessage.restype = None
    user32.DestroyWindow.argtypes = [W.HWND]
    user32.DestroyWindow.restype = W.BOOL
    user32.LoadCursorW.argtypes = [W.HINSTANCE, W.LPVOID]
    user32.LoadCursorW.restype = W.HANDLE
    user32.GetSystemMetrics.argtypes = [ctypes.c_int]
    user32.GetSystemMetrics.restype = ctypes.c_int
    user32.SetForegroundWindow.argtypes = [W.HWND]
    user32.SetForegroundWindow.restype = W.BOOL
    user32.EnableWindow.argtypes = [W.HWND, W.BOOL]
    user32.EnableWindow.restype = W.BOOL
    gdi32.CreateFontW.argtypes = [ctypes.c_int] * 5 + [W.DWORD] * 8 + [W.LPCWSTR]
    gdi32.CreateFontW.restype = W.HANDLE
    gdi32.DeleteObject.argtypes = [W.HANDLE]
    gdi32.DeleteObject.restype = W.BOOL

    WS_CHILD, WS_VISIBLE = 0x40000000, 0x10000000
    WS_MAIN = 0x00C00000 | 0x00080000 | 0x00020000          # WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX
    WM_DESTROY, WM_CLOSE, WM_COMMAND, WM_TIMER, WM_SETFONT = 0x0002, 0x0010, 0x0111, 0x0113, 0x0030
    PBM_SETRANGE32, PBM_SETPOS = 0x0406, 0x0402
    SS_LEFT, BS_PUSHBUTTON = 0x0, 0x0
    ID_CLOSE, TIMER = 1, 1
    W_, H_ = 540, 250

    hinst = kernel32.GetModuleHandleW(None)
    try:                                        # the bar's class (comctl32 is on every Windows)
        comctl = ctypes.WinDLL("comctl32")
        icc = INITCOMMONCONTROLSEX(ctypes.sizeof(INITCOMMONCONTROLSEX), 0x20)     # ICC_PROGRESS_CLASS
        comctl.InitCommonControlsEx(ctypes.byref(icc))
    except Exception:  # noqa: BLE001 - no bar, the text is enough
        pass

    state = {"hwnd": None, "line": None, "sub": None, "pos": None, "ended": "closed", "failed": None}
    ctrl: dict = {}

    def tick(hwnd):
        v = follow.tick()
        if v["line"] != state["line"]:
            user32.SetWindowTextW(ctrl["line"], v["line"])
            state["line"] = v["line"]
        if v["sub"] != state["sub"]:
            user32.SetWindowTextW(ctrl["sub"], v["sub"])
            state["sub"] = v["sub"]
        pos = None if v["fraction"] is None else int(round(1000 * v["fraction"]))
        if pos is not None and pos != state["pos"] and ctrl.get("bar"):
            user32.SendMessageW(ctrl["bar"], PBM_SETPOS, pos, 0)
            state["pos"] = pos
        state["failed"] = v["failed"]
        if v["close"]:
            state["ended"] = "by itself"
            user32.DestroyWindow(hwnd)

    @WNDPROC
    def wndproc(hwnd, msg, wparam, lparam):
        try:
            if msg == WM_TIMER:
                tick(hwnd)
                return 0
            if msg == WM_COMMAND and (wparam & 0xFFFF) == ID_CLOSE:
                state["ended"] = "closed by the user"
                user32.DestroyWindow(hwnd)
                return 0
            if msg == WM_CLOSE:
                state["ended"] = "closed by the user"
                user32.DestroyWindow(hwnd)
                return 0
            if msg == WM_DESTROY:
                user32.KillTimer(hwnd, TIMER)
                user32.PostQuitMessage(0)
                return 0
        except Exception as exc:  # noqa: BLE001 - an error in the window never reaches Windows' own code
            follow.log(f"error: {type(exc).__name__}: {exc}")
        return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

    cls = WNDCLASSW()
    cls.lpfnWndProc = wndproc
    cls.hInstance = hinst
    cls.hCursor = user32.LoadCursorW(None, ctypes.c_void_p(32512))       # IDC_ARROW
    cls.hbrBackground = ctypes.c_void_p(15 + 1)                          # COLOR_BTNFACE + 1
    cls.lpszClassName = "FresingRenderUpdateWindow"
    if not user32.RegisterClassW(ctypes.byref(cls)):
        raise OSError(f"RegisterClassW failed ({ctypes.get_last_error()})")
    x = max(0, (user32.GetSystemMetrics(0) - W_) // 2)
    y = max(0, (user32.GetSystemMetrics(1) - H_) // 3)
    hwnd = user32.CreateWindowExW(0, cls.lpszClassName, TITLE, WS_MAIN, x, y, W_, H_, None, None, hinst, None)
    if not hwnd:
        raise OSError(f"CreateWindowExW failed ({ctypes.get_last_error()})")
    state["hwnd"] = hwnd
    font = gdi32.CreateFontW(-15, 0, 0, 0, 400, 0, 0, 0, 1, 0, 0, 5, 0, "Segoe UI")

    def child(cls_name, text, style, x, y, w, h, ident=0):
        c = user32.CreateWindowExW(0, cls_name, text, WS_CHILD | WS_VISIBLE | style, x, y, w, h, hwnd,
                                   ctypes.c_void_p(ident) if ident else None, hinst, None)
        if c and font:
            user32.SendMessageW(c, WM_SETFONT, font, 1)
        return c

    ctrl["line"] = child("STATIC", "Getting the update ready …", SS_LEFT, 16, 14, W_ - 48, 60)
    ctrl["bar"] = child("msctls_progress32", "", 0, 16, 80, W_ - 48, 18)
    if ctrl["bar"]:
        user32.SendMessageW(ctrl["bar"], PBM_SETRANGE32, 0, 1000)
    ctrl["sub"] = child("STATIC", CLOSE_NOTE, SS_LEFT, 16, 106, W_ - 48, 60)
    ctrl["close"] = child("BUTTON", "Close", BS_PUSHBUTTON, W_ - 32 - 96, H_ - 76, 96, 28, ID_CLOSE)
    user32.ShowWindow(hwnd, 5)                  # SW_SHOW
    user32.UpdateWindow(hwnd)
    user32.SetForegroundWindow(hwnd)
    follow.log(f"shown ({'with' if ctrl['bar'] else 'without'} a bar)", once=False)
    tick(hwnd)
    user32.SetTimer(hwnd, TIMER, TICK_MS, None)
    msg = W.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))
    if font:
        gdi32.DeleteObject(font)
    return state["ended"]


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
