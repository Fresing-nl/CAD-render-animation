"""Task 0436: a puppet driver for AI user tests (persona sessions) – the Blender side.

The real app runs under xvfb with simulated events. This script only waits for commands in a folder and does what a
person at the PC would do: move the mouse, click, type, press keys, scroll – and takes screenshots. It never calls an
operator, never reads the scene and never tells the session anything a user could not see on the screen.

Start (see tasks/0436/drive.py, which wraps this):

    BLENDER_USER_RESOURCES=<fresh settings folder> FR_DRIVE=<folder> \\
    FRESING_WELCOME_TEST=1 FRESING_USAGE_TEST=1 FRESING_BACKUP_TEST=1 FRESING_GPU_TEST=1 \\
    xvfb-run -a -s "-screen 0 1920x1080x24" blender -p 0 0 1920 1080 \\
        --app-template fresing_render --enable-event-simulate --python tasks/0436/fr_drive.py

The four FRESING_*_TEST variables give back what simulated events otherwise switch off (welcome + What's new + first
start set-up, the usage counting behind favourites / declutter, the automatic backups, the graphics-card notice).

A command is one JSON file ``<folder>/cmd.json`` = {"id": n, "do": [[verb, args…], …]}; the answer is
``<folder>/done.json`` = {"id": n, "ok": bool, "said": […]}. Verbs (screen pixels, top-left = 0, 0, as in the shot):

    move x y · click x y [left|right|middle] [double] · drag x1 y1 x2 y2 [middle [shift]] (middle = turn the view)
    wheel x y up|down [n]
    key NAME [ctrl] [shift] [alt] (NAME = Blender's event type: A, RET, ESC, F12, SPACE, NUMPAD_1 …)
    type "text" · wait seconds · shot NAME [x y w h] · quit
"""

import json
import os
import subprocess
import time
import traceback

import bpy

FOLDER = os.environ.get("FR_DRIVE", "/tmp/fr_drive")
os.makedirs(FOLDER, exist_ok=True)
STATE = {"last": None, "queue": [], "until": 0.0, "id": None, "said": [], "ok": True, "x": 400, "y": 400, "mods": ()}
MODS = {"ctrl": "LEFT_CTRL", "shift": "LEFT_SHIFT", "alt": "LEFT_ALT"}


def windows():
    return list(bpy.context.window_manager.windows)


def screen_h():
    return max(w.y + w.height for w in windows())


def window_at(x, y):
    """The window under a screen point: the newest one that holds it (newer windows lie on top)."""
    hy = screen_h() - y
    for w in reversed(windows()):
        if w.x <= x < w.x + w.width and w.y <= hy < w.y + w.height:
            return w, x - w.x, hy - w.y
    w = windows()[0]
    return w, x - w.x, hy - w.y


def ev(x, y, type, value, **kw):
    w, lx, ly = window_at(x, y)
    w.event_simulate(type=type, value=value, x=int(lx), y=int(ly), **kw)


def move(x, y):
    """Two small moves, as a real hand gives: Blender opens a tooltip only after the mouse moved inside a button."""
    STATE["x"], STATE["y"] = x, y
    ev(x - 2, y, "MOUSEMOVE", "NOTHING")
    ev(x, y, "MOUSEMOVE", "NOTHING")


def shot(name, box=None):
    path = os.path.join(FOLDER, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    if box:
        x, y, w, h = box
        subprocess.run(["convert", path, "-crop", f"{w}x{h}+{x}+{y}", "+repage", path], check=False)
    return path


def run(cmd):
    verb, *a = cmd
    if verb == "move":
        move(int(a[0]), int(a[1]))
    elif verb == "click":
        x, y = int(a[0]), int(a[1])
        btn = {"right": "RIGHTMOUSE", "middle": "MIDDLEMOUSE"}.get(a[2] if len(a) > 2 else "", "LEFTMOUSE")
        move(x, y)
        for _ in range(2 if "double" in a else 1):
            ev(x, y, btn, "PRESS")
            ev(x, y, btn, "RELEASE")
        return 0.3
    elif verb == "drag":
        x1, y1, x2, y2 = map(int, a[:4])
        btn = {"right": "RIGHTMOUSE", "middle": "MIDDLEMOUSE"}.get(a[4] if len(a) > 4 else "", "LEFTMOUSE")
        kw = {m: True for m in a[4:] if m in MODS}       # drag … middle shift = pan the view
        move(x1, y1)
        ev(x1, y1, btn, "PRESS", **kw)
        for i in range(1, 11):
            STATE["x"], STATE["y"] = x1 + (x2 - x1) * i // 10, y1 + (y2 - y1) * i // 10
            ev(STATE["x"], STATE["y"], "MOUSEMOVE", "NOTHING", **kw)
        ev(x2, y2, btn, "RELEASE", **kw)
        return 0.3
    elif verb == "wheel":
        x, y = int(a[0]), int(a[1])
        move(x, y)
        for _ in range(int(a[3]) if len(a) > 3 else 1):
            ev(x, y, "WHEELUPMOUSE" if a[2] == "up" else "WHEELDOWNMOUSE", "PRESS")
        return 0.2
    elif verb == "key":
        name, mods = a[0], [m for m in a[1:] if m in MODS]
        x, y = STATE["x"], STATE["y"]
        kw = {m: True for m in mods}
        for m in mods:
            ev(x, y, MODS[m], "PRESS")
        ev(x, y, name, "PRESS", **kw)
        ev(x, y, name, "RELEASE", **kw)
        for m in mods:
            ev(x, y, MODS[m], "RELEASE")
        return 0.3
    elif verb == "type":
        x, y = STATE["x"], STATE["y"]
        for ch in a[0]:
            t = {" ": "SPACE", ".": "PERIOD", "-": "MINUS", "_": "MINUS", ",": "COMMA", "/": "SLASH", ":": "SEMI_COLON", ";": "SEMI_COLON",
                 "(": "NINE", ")": "ZERO", "%": "FIVE", "&": "SEVEN", "#": "THREE", "+": "EQUAL", "=": "EQUAL",
                 "'": "QUOTE", '"': "QUOTE", "!": "ONE", "?": "SLASH", "@": "TWO", "*": "EIGHT"}.get(ch, ch.upper())
            if t.isdigit():
                t = ["ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE"][int(t)]
            ev(x, y, t, "PRESS", unicode=ch)
            ev(x, y, t, "RELEASE")
        return 0.2
    elif verb == "wait":
        return float(a[0])
    elif verb == "shot":
        STATE["said"].append(shot(a[0], [int(v) for v in a[1:5]] if len(a) >= 5 else None))
    elif verb == "titleclick":      # a real X click, for the window manager's title bar only (task 0830a)
        subprocess.Popen(["xdotool", "mousemove", a[0], a[1], "sleep", "0.2", "click", "1"])
        return 1.5
    elif verb == "titledrag":       # move a window by its title bar
        subprocess.Popen(["xdotool", "mousemove", a[0], a[1], "sleep", "0.2", "mousedown", "1", "sleep", "0.2",
                          "mousemove", a[2], a[3], "sleep", "0.3", "mouseup", "1"])
        return 2.0
    elif verb == "quit":
        bpy.ops.wm.quit_blender()
    else:
        raise ValueError(f"unknown verb {verb}")
    return 0.05


def tick():
    try:
        now = time.time()
        if STATE["queue"]:
            if now < STATE["until"]:
                return 0.05
            try:
                STATE["until"] = now + run(STATE["queue"].pop(0))
            except Exception as exc:   # noqa: BLE001 – the driver keeps going, the session reads the error
                STATE["ok"] = False
                STATE["said"].append(f"error: {exc}")
                STATE["queue"] = []
            return 0.05
        if STATE["id"] is not None:
            if now < STATE["until"]:
                return 0.05
            with open(os.path.join(FOLDER, "done.tmp"), "w") as f:
                json.dump({"id": STATE["id"], "ok": STATE["ok"], "said": STATE["said"]}, f)
            os.replace(os.path.join(FOLDER, "done.tmp"), os.path.join(FOLDER, "done.json"))
            STATE["id"] = None
        p = os.path.join(FOLDER, "cmd.json")
        if os.path.exists(p):
            with open(p) as f:
                cmd = json.load(f)
            os.remove(p)
            STATE.update(id=cmd["id"], queue=list(cmd["do"]), said=[], ok=True, until=0.0)
    except Exception:              # noqa: BLE001
        traceback.print_exc()
    return 0.1


bpy.app.timers.register(tick, first_interval=1.0, persistent=True)
print("[FR_DRIVE] ready in", FOLDER, flush=True)
