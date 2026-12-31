"""Real-app test, task 0781: the link for the user's own AI app, with the app's own timer, mouse and keys.

The test crane; the setting is off (no port, no file), is switched on, and a second program (Blender's own Python with
``core/helper_link.py``'s Client, as the bridge of task 0782 will) asks: a reading tool, a change that waits on its card
(Enter accepts it, Ctrl+Z takes it back), a test move, a customer's model at No AI, Text only and a picture, Ctrl+Z on the
level; the add-on guard stays quiet about the app's own port; off again = no port.

    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tools/ui_test_ai_link.py
The log and pictures go to $UITEST_OUT (default ~/fresing_ui_test_ai_link). Linux only (a window)."""

META = {
    "key": "ailink",
    "checks": 25,
    "run": "app",
    "about": ("Real app: the user's AI app – off from the start and no port, on: a second program reads, proposes a change "
              "that Enter accepts and Ctrl+Z takes back, a test move, a customer's model at No AI and Text only "
              "(ui_test_ai_link.py)"),
}

import glob
import importlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import traceback

import bpy

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_ai_link"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_ai_link.log"), "w", encoding="utf-8")
RESULTS, STEPS, SNAP = [], [], {}
WORK = tempfile.mkdtemp()

# The other program: reads one call per line, writes one answer per line.
OTHER = '''
import importlib, json, sys
sys.path.insert(0, sys.argv[1])
L = importlib.import_module(sys.argv[2] + ".core.helper_link")
c = L.Client(sys.argv[3], "claude-desktop")
def out(d):
    print(json.dumps(d), flush=True)
for line in sys.stdin:
    q = json.loads(line)
    try:
        m = c.tools() if q["call"] == "tools" else c.call(q["call"], q["args"], on_wait=lambda card: out({"waiting": card}))
        out({"answer": m})
    except Exception as exc:
        out({"answer": {"error": True, "content": [{"type": "text", "text": json.dumps({"refused": repr(exc)})}]}})
'''


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg() + "." + name)


def ui():
    win = bpy.context.window_manager.windows[0]
    area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def tap(k, ctrl=False):
    win, _area, region = ui()
    x, y = region.x + region.width // 2, region.y + int(region.height * 0.6)
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    if ctrl:
        win.event_simulate(type="LEFT_CTRL", value="PRESS", x=x, y=y)
    win.event_simulate(type=k, value="PRESS", x=x, y=y, ctrl=ctrl)
    win.event_simulate(type=k, value="RELEASE", x=x, y=y, ctrl=ctrl)
    if ctrl:
        win.event_simulate(type="LEFT_CTRL", value="RELEASE", x=x, y=y)


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False, timeout=30)


class Other:
    """The other program and what it said so far, read from a file so nothing here ever waits for it."""

    def __init__(self):
        path = os.path.join(WORK, "other.py")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(OTHER)
        root = os.path.dirname(os.path.dirname(mod("core.helper_link").__file__))
        self.out = open(os.path.join(WORK, "said.txt"), "w", encoding="utf-8")
        py = next(p for p in (os.path.join(sys.prefix, "bin", f"python3.{sys.version_info[1]}"), sys.executable)
                  if os.path.isfile(p))
        self.p = subprocess.Popen([py, path, os.path.dirname(root), os.path.basename(root), mod("blender.helper_link").folder()],
                                  stdin=subprocess.PIPE, stdout=self.out, text=True, encoding="utf-8")
        self.asked = 0

    def ask(self, call, **args):
        self.asked += 1
        self.p.stdin.write(json.dumps({"call": call, "args": args}) + "\n")
        self.p.stdin.flush()

    def said(self):
        with open(self.out.name, encoding="utf-8") as fh:
            return [json.loads(x) for x in fh.read().split("\n")[:-1]]

    def answer(self):
        """The answer to the last question, or None."""
        got = [x["answer"] for x in self.said() if "answer" in x]
        return got[-1] if len(got) == self.asked else None

    def waiting(self):
        got = self.said()
        return got[-1].get("waiting") if got else None


def words(m):
    return json.loads(m["content"][0]["text"]) if "content" in m else m


def files():
    return glob.glob(os.path.join(mod("blender.helper_link").folder(), "*.json"))


def H():
    return mod("blender.helper_link")


def P():
    return mod("blender.review_proposals")


def step(fn):
    STEPS.append(fn)
    return fn


def again(fn, after=1.0):
    """The same step once more, a moment later (what it opened is drawn by then)."""
    STEPS.insert(_i[0] + 1, fn)
    return after


class Wait(Exception):
    """What the step needs is not there yet: it runs again a moment later."""


def until(name, ok, most=30.0):
    if not ok and time.time() - SNAP.setdefault("u:" + name, time.time()) < most:
        raise Wait(name)


def soon(name, ok, said=""):
    until(name, ok)
    check(name, ok, said)


@step
def s_start():
    tap("ESC")                                          # closes the splash screen
    return 1.0


@step
def s_off():
    check("off from the start", not getattr(mod("blender.prefs").get(), H().SETTING))
    check("off: no port and no file", H().S["door"] is None and not files()
          and not mod("core.addon_guard").listening_ports(), str(files()))
    tour = mod("blender.tour")
    path = next(m for m in tour.SETS["crane"].models if m.lower().endswith((".step", ".stp")))
    with override():
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=path, quality="draft")
    return 1.0


@step
def s_on():
    until("the crane is in", not mod("blender.ops_import").running() and len(bpy.context.scene.objects) > 5)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(WORK, "crane_ai.blend"))
    setattr(mod("blender.prefs").get(), H().SETTING, True)
    check("on: a port on this PC only, and its file", H().S["door"] is not None and len(files()) == 1, str(files()))
    check("at rest nothing is said to be in the way", H().busy(bpy.context.scene) == "", H().busy(bpy.context.scene))
    guard = mod("blender.addon_guard")
    check("the add-on guard says nothing about the app's own port", guard.check() == "", guard.FOUND["text"])
    SNAP["o"] = Other()
    SNAP["o"].ask("find_parts", words="cover")
    return 0.3


@step
def s_read():
    m = SNAP["o"].answer()
    until("the answer", m is not None)
    soon("the other program reads the model", "COVER" in json.dumps(m) and not m["error"], json.dumps(m)[:200])
    check("Settings names who is connected", "Claude" in H().state_line()[0], H().state_line()[0])
    with override():
        bpy.ops.ed.undo_push(message="Ready")
    SNAP["o"].ask("hide_parts", parts=["COVER"])
    return 0.3


@step
def s_card():
    o = SNAP["o"]
    until("the change waits", bool(o.waiting()) and P().S["open"] == o.waiting())
    card = o.waiting()
    check("a change is a card, open over the model", bool(card) and P().S["open"] == card)
    check("nothing is changed yet, and no answer", o.answer() is None and not cover().hide_render)
    return 1.0


@step
def s_accept():
    shot("1_card")
    tap("RET")
    return 0.5


def cover():
    return next(o for o in bpy.context.scene.objects if o.name.startswith("COVER") and o.type == "MESH")


@step
def s_accepted():
    m = SNAP["o"].answer()
    until("Enter accepts", m is not None)
    soon("Enter accepts it and the other program hears so", cover().hide_render and words(m).get("state") == "accepted",
         json.dumps(m)[:200])
    SNAP["card"] = m.get("card")
    tap("ESC")
    return 0.8


@step
def s_undo():
    tap("Z", ctrl=True)
    return 0.8


@step
def s_undone():
    soon("Ctrl+Z takes it back", not cover().hide_render)
    SNAP["o"].ask("card_state", card=SNAP["card"])
    return 0.3


@step
def s_state():
    m = SNAP["o"].answer()
    until("card_state", m is not None)
    check("… and the other program can see that it waits again", words(m)["state"] == P().WAITING, words(m)["state"])
    P().skip(bpy.context.scene, SNAP["card"])
    joints = mod("blender.joints")
    with override():
        mod("blender.lessons.crane")._trolley(bpy.context.scene)
        bpy.ops.ed.undo_push(message="A joint")
    j = joints.find(bpy.context.scene, "Trolley")
    SNAP["v"] = joints.get_value(j)
    SNAP["o"].ask("set_joint", joint="Trolley", value=300)
    return 0.3


@step
def s_moved():
    m = SNAP["o"].answer()
    until("the test move", m is not None)
    joints = mod("blender.joints")
    check("a test move goes and comes back", not m["error"]
          and abs(joints.get_value(joints.find(bpy.context.scene, "Trolley")) - SNAP["v"]) < 1e-6, json.dumps(m)[:200])
    tap("Z", ctrl=True)
    return 0.8


@step
def s_after_move():
    soon("Ctrl+Z after it takes back the user's own work", mod("blender.joints").find(bpy.context.scene, "Trolley") is None)
    check("the AI level of a project nobody set is Text only", mod("blender.ai_level").of_project() == "text")
    SNAP["o"].ask("view_picture")
    return 0.3


@step
def s_text_only():
    m = SNAP["o"].answer()
    until("no picture", m is not None)
    check("Text only: no picture", m["error"] and "Text only" in words(m)["refused"] and len(m["content"]) == 1)
    with override():
        bpy.ops.fresing.ai_level("EXEC_DEFAULT", True, customer=False, level="pictures")
    SNAP["o"].ask("view_picture")
    return 0.3


@step
def s_picture():
    m = SNAP["o"].answer()
    until("a picture", m is not None)
    kinds = [b["type"] for b in m["content"]]
    check("Text and pictures: the 3D view as a picture", not m["error"] and kinds == ["text", "image"]
          and len(m["content"][1]["data"]) > 2000, f"{kinds} {json.dumps(m)[:160]}")
    with override():
        bpy.ops.fresing.ai_level("INVOKE_DEFAULT")
    return 1.2


def cut(w, name):
    """A picture of one window alone (the guide's pictures: docs/img/window_ai_level.png, settings_ai_apps.png)."""
    shot(name)
    path = os.path.join(OUT, name + ".png")
    high = int(subprocess.run(["identify", "-format", "%h", path], capture_output=True, text=True).stdout or 0)
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{high - w.y - w.height}", "+repage", path],
                   check=False)


@step
def s_window():
    wins = list(bpy.context.window_manager.windows)
    until("the window has its size", len(wins) == 2 and wins[1].width > 400, 5.0)
    if not SNAP.setdefault("drawn", False):
        SNAP["drawn"] = True
        return again(s_window)
    cut(wins[-1], "2_level")
    form = mod("blender.form_window")
    check("the level's window is open", len(bpy.context.window_manager.windows) == 2, str(getattr(form, "S", ""))[:80])
    for w in list(bpy.context.window_manager.windows)[1:]:
        w.event_simulate(type="ESC", value="PRESS", x=20, y=20)
        w.event_simulate(type="ESC", value="RELEASE", x=20, y=20)
    return 0.8


@step
def s_customer():
    soon("Esc closes it and changes nothing", len(bpy.context.window_manager.windows) == 1
         and mod("blender.ai_level").of_project() == "pictures")
    with override():
        bpy.ops.fresing.ai_level("EXEC_DEFAULT", True, customer=True, level="pictures")
    return 0.8


@step
def s_no_ai():
    check("a customer's model starts at No AI", mod("blender.ai_level").of_project() == "no_ai")
    shot("3_topbar")
    SNAP["o"].ask("find_parts", words="cover")
    return 0.3


@step
def s_refused():
    m = SNAP["o"].answer()
    until("refused", m is not None)
    check("No AI: refused, and no part's name in it", m["error"] and "No AI" in words(m)["refused"]
          and "COVER" not in json.dumps(m), json.dumps(m)[:160])
    tap("Z", ctrl=True)
    return 0.8


@step
def s_level_stays():
    tap("Z", ctrl=True)
    return 0.8


@step
def s_level_stayed():
    check("Ctrl+Z twice does not open a customer's model", mod("blender.ai_level").of_project() == "no_ai",
          str(mod("blender.ai_level").choices()))
    tap("Z", ctrl=True)
    return 0.6


@step
def s_settings():
    with override():
        bpy.ops.fresing.settings("INVOKE_DEFAULT", tab="general")
    return 1.5


@step
def s_settings_shot():
    wins = list(bpy.context.window_manager.windows)
    until("the Settings window has its size", len(wins) == 2 and wins[1].width > 400, 5.0)
    if not SNAP.setdefault("down", False):
        SNAP["down"] = True
        area = wins[1].screen.areas[0]
        for region in area.regions:                      # AI apps is the last section of the page
            if region.type in {"WINDOW", "UI", "TOOLS"} and region.height > 100:
                with bpy.context.temp_override(window=wins[1], screen=wins[1].screen, area=area, region=region):
                    try:
                        for _n in range(80):
                            bpy.ops.view2d.scroll_down(deltay=60)
                    except RuntimeError:
                        pass
        return again(s_settings_shot)
    check("the Settings page draws the AI apps", len(wins) == 2)
    cut(wins[-1], "4_settings")
    bpy.ops.fresing.settings_close()
    return 0.8


@step
def s_off_again():
    door = H().S["door"]
    SNAP["port"] = door.port
    setattr(mod("blender.prefs").get(), H().SETTING, False)
    try:
        socket.create_connection(("127.0.0.1", door.port), timeout=1).close()
        shut = False
    except OSError:
        shut = True
    check("off again: the port is closed and the file is gone", shut and not files() and H().S["door"] is None)
    SNAP["o"].ask("find_parts", words="cover")
    return 0.5


@step
def s_hears():
    m = SNAP["o"].answer()
    until("the other program hears", m is not None)
    check("the other program is told in words", m["error"] and "Fresing Render" in words(m)["refused"], words(m)["refused"][:200])
    SNAP["o"].p.stdin.close()
    SNAP["o"].p.wait(10)
    return 0.3


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]


def driver():
    if _i[0] >= len(STEPS):
        return None
    fn = STEPS[_i[0]]
    try:
        r = fn()
    except Wait:
        return 0.2
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
