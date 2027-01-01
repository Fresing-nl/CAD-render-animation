"""Real-app test, task 0878b: render on a server of your own, from the panels.

A render server (server/receiver.py) runs on this machine; its "graphics card" is a second real Blender with the installed
app. Without a server set up 7 Render queue has no "Render on". Fresing Settings > General > Render server: a wrong key and a
server that is off are said in words, the key typed never shows; then the right key: what the server is. A two-frame film of
the crane is sent there; Stop now in the middle; Render again; every frame is back. The server is ended while a film renders:
the job says since when it does not answer, and goes on by itself. Remove: the row is gone.

Install the extension and the app template first (see ui_test_app.py), then run:
    xvfb-run -a -s "-screen 0 1800x1400x24" blender --app-template fresing_render --enable-event-simulate \\
        -p 0 0 1800 1200 --python tools/ui_test_server.py
ui_test_server.log and the pictures go to $UITEST_OUT (default ~/fresing_ui_test_server).
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "renderserver",
    "checks": 27,
    "run": "app",
    "about": ("Real app: render on a server of your own – set up in Fresing Settings, a wrong key and a server that is off in "
              "words, a two-frame film sent to a receiver on the same machine, Stop now, Render again, all frames back, the "
              "server away and back, Remove (ui_test_server.py)"),
}

import importlib
import json
import os
import subprocess
import sys
import tempfile
import time
import traceback
from pathlib import Path

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "tests")]
import ui_wait  # noqa: E402
OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_server"))
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_server.log"), "w")
MODEL = os.path.join(HERE, "..", "tests", "data", "test_crane_a.step")
TMP = tempfile.mkdtemp(prefix="fr_server é ")
os.environ.setdefault("FRESING_QUEUE_STORE", os.path.join(TMP, "pc", "queue.json"))
os.environ["FRESING_SERVER_FILE"] = os.path.join(TMP, "settings", "fresing_server.json")      # never the user's own
RESULTS, STEPS, S = [], [], {}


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
    return next((m for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    return importlib.import_module(pkg().__name__ + ("." + name if name else ""))


def view():
    sm = mod("blender.ops_setup")
    win = next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


def job():
    s = bpy.context.scene.fresing
    return s.queue[0] if len(s.queue) else None


def frames():
    return sorted(p.name for p in Path(TMP, "Renders").glob("*_" + S["job"] + "/frame_*.png"))


def fields():
    return bpy.context.window_manager.fresing_server


def said():
    return mod("blender.ops_server").test_result()


class Layout:
    """What a panel draws, as text."""

    def __init__(self, rows=None):
        self.__dict__["rows"] = [] if rows is None else rows

    def __setattr__(self, name, value):
        pass

    def _sub(self, *_a, **_k):
        return Layout(self.rows)
    row = column = box = split = _sub

    def label(self, text="", **_k):
        self.rows.append(text)

    def prop(self, _data, name, **_k):
        self.rows.append("prop:" + name)

    def progress(self, factor=0.0, text="", **_k):
        self.rows.append(text)

    def operator(self, idname, **_k):
        self.rows.append("op:" + idname)
        return type("Op", (), {})()


def drawn(name, *args):
    out = Layout()
    getattr(mod("blender.ui_server"), name)(out, bpy.context, *args)
    return " ".join(out.rows)


def step(fn):
    STEPS.append(fn)
    return fn


def wait_until(name, cond, seconds=60.0, then=None):
    def fn():
        S.setdefault("t_wait", time.time())
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok or time.time() - S["t_wait"] > seconds:
            detail = f"{time.time() - S.pop('t_wait'):.1f} s"
            check(name, ok, detail if ok else f"{detail}; job: {job().message if job() else ''}; test: {said()}")
            if then:
                then()
            return 0.3
        return "again"
    fn.__name__ = "wait_" + name[:30].replace(" ", "_")
    STEPS.append(fn)


def small_frames():
    """Half the size each way (the queue's own test hook, as tests/queue_small.py)."""
    queue = mod("blender.queue")
    plain = queue._spawn

    def spawn(qdir, exe=None):
        path = os.path.join(qdir, "queue.json")
        with open(path, encoding="utf-8") as fh:
            q = json.load(fh)
        for j in q["jobs"]:
            j["scale"] = 0.5
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(q, fh)
        return plain(qdir, exe)
    queue._spawn = spawn


def press_test():
    with override():
        return bpy.ops.fresing.server_test()


@step
def s_start():
    check("the extension is on", pkg() is not None)
    pref = bpy.context.preferences.system
    S["online"], pref.use_online_access = pref.use_online_access, True
    import render_farm as RF
    RF.SERVER = os.path.join(os.path.dirname(pkg().__file__), "server")       # the installed files, not the repository's
    sys.executable = mod("importer.runner").python_executable()
    S["farm"] = RF.Farm(Path(TMP), cards=1, apps={mod("").__version__: {
        "package": pkg().__name__, "blender": bpy.app.version_string,
        "command": [bpy.app.binary_path, "--background", "--disable-autoexec", "--python",
                    os.path.join(RF.SERVER, "card.py"), "--"]}})
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)     # the splash swallows keys
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality="draft")
    return 1.0


wait_until("the crane is imported", lambda: bpy.context.scene.fresing.model_count > 0, 120)


@step
def s_project():
    small_frames()
    sc = bpy.context.scene
    s = sc.fresing
    s.use_gpu = False
    s.out_folder = os.path.join(TMP, "Renders")
    a = s.animations.add()
    a.name, a.fps, a.tail, a.quality, a.out_resolution, a.video = "Two", "25", 0.0, "draft", "preview", "MP4"
    tour = mod("blender.tour")
    tour._boom_joint(sc)
    tour._joint_step(a, "Boom", 0.0, 0.041, 0.2)
    with override():
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(TMP, "Crane.blend"))
    S["job"] = mod("blender.queue").add_job(sc, "ANIMATION", animation="Two", quality="draft").job_id
    mod("blender.areas").set_regions(view()[1], show_region_ui=True)
    mod("blender.panels").show_only(("FRESING_PT_queue",))
    check("no server: 7 Render queue has no Render on", drawn("draw_render_on", sc, False) == "")
    return 1.0


@step
def s_settings():
    shot("1_queue_without_server")
    with override():
        bpy.ops.fresing.settings("INVOKE_DEFAULT", tab="general")
    return 1.5


@step
def s_wrong_key():
    fields().address, fields().key = f"127.0.0.1:{S['farm'].port}", "wrong"
    check("a typed key gives back dots only", fields().key == mod("blender.ops_server").DOTS)
    t0 = time.time()
    r = press_test()
    check("Test the connection does not hold the window", r == {"FINISHED"} and time.time() - t0 < 1.0,
          f"{time.time() - t0:.2f} s")
    return 0.3


wait_until("a wrong key is said in words", lambda: said()[0] is False and "does not know this PC's key" in said()[1][0], 20)


@step
def s_off():
    S["farm"].off()
    fields().key = S["farm"].keys["anna"]
    press_test()
    return 0.3


wait_until("a server that is off is said in words", lambda: said()[0] is False and "does not answer" in said()[1][0], 30)


@step
def s_on():
    S["farm"].on()
    press_test()
    return 0.3


wait_until("set up: cards, free space, the same version", lambda: said()[0] is True and "1 graphics card" in said()[1][0]
           and "GB free" in said()[1][0] and "your version" in said()[1][1], 30)


@step
def s_key_unseen():
    key = S["farm"].keys["anna"]
    text = drawn("draw_settings", None) + repr(fields().key) + bpy.context.scene.fresing.last_message
    check("the key is nowhere to be read", key not in text and not fields().key)
    win = next(w for w in bpy.context.window_manager.windows if w != view()[0])
    x, y = win.width // 2, win.height // 2
    win.event_simulate(type="MOUSEMOVE", value="NOTHING", x=x, y=y)
    for _ in range(60):
        win.event_simulate(type="WHEELDOWNMOUSE", value="PRESS", x=x, y=y)
    return 1.5


@step
def s_choose():
    shot("2_settings")
    with override():
        bpy.ops.fresing.settings_close("EXEC_DEFAULT")
    sc = bpy.context.scene
    text = drawn("draw_render_on", sc, False)
    check("the row Render on is there, on This PC", "prop:render_on" in text and fields().render_on == "PC", text)
    fields().render_on = "SERVER"
    drawn("draw_render_on", sc, False)
    return 0.5


wait_until("before the start: how much goes there", lambda: " MB go to the server" in drawn("draw_render_on",
                                                                                             bpy.context.scene, False), 20)


def review_files():
    return bool(mod("blender.server_link")._REVIEWS)


def send_files():
    shot("3_files_before_sending")
    win = bpy.context.window_manager.windows[0]
    for value in ("PRESS", "RELEASE"):
        win.event_simulate(type="RET", value=value, x=win.width // 2, y=win.height // 2)


def start(again=False):
    with override():
        return bpy.ops.fresing.queue_again(job_id=S["job"]) if again else bpy.ops.fresing.queue_start("EXEC_DEFAULT")


@step
def s_start_film():
    shot("3_queue_with_server")
    check("Start queue", start() == {"FINISHED"}, bpy.context.scene.fresing.last_message)
    return 0.3


wait_until("check files before the first send", review_files, 30, then=send_files)
wait_until("the server renders it", lambda: job().status == "RUNNING"
           and mod("blender.ops_server").server_runs(bpy.context.scene), 120)
wait_until("one frame is back while it renders", lambda: len(frames()) == 1 and job().status == "RUNNING", 120)


@step
def s_stop():
    shot("4_queue_rendering")
    with override():
        bpy.ops.fresing.queue_stop(now=True)
    check("Stop now says that the server stops", "The server stops" in bpy.context.scene.fresing.last_message)
    return 0.5


wait_until("stopped, the first frame stays", lambda: job().status == "STOPPED" and len(frames()) == 1
           and not mod("blender.queue").is_running(bpy.context.scene), 60)


@step
def s_again():
    check("Render again goes on there", start(again=True) == {"FINISHED"}, bpy.context.scene.fresing.last_message)
    return 0.3


wait_until("check files before sending again", review_files, 30, then=send_files)
wait_until("the server renders again", lambda: job().status == "RUNNING", 120, then=lambda: S["farm"].off())
wait_until("the server is away: said, with the time", lambda: "does not answer since" in job().message, 60)


@step
def s_back():
    shot("5_queue_server_away")
    S["farm"].on()
    return 0.3


wait_until("it goes on by itself and is done", lambda: job().status == "DONE", 240)


@step
def s_done():
    # the row says Done as soon as everything is here; the server's copy goes a moment later, then the queue ends (task 1022)
    if ui_wait.more("the server's copy is deleted and the queue has ended", lambda: S["farm"].runs() == []
                    and not mod("blender.ops_server").server_runs(bpy.context.scene)):
        return "again"
    out = job().output
    check("all frames are back, and the video", frames() == ["frame_0001.png", "frame_0002.png"] and os.path.isfile(out),
          f"{frames()} {out}")
    check("nothing of the run is left on the server", S["farm"].runs() == [], str(S["farm"].runs()))
    with open(os.path.join(bpy.context.scene.fresing.queue_dir, "log.txt"), encoding="utf-8") as fh:
        check("the key is not in the queue's log", S["farm"].keys["anna"] not in fh.read())
    with override():
        r = bpy.ops.fresing.server_remove()
    check("Remove", r == {"FINISHED"} and not os.path.exists(os.environ["FRESING_SERVER_FILE"]))
    check("the row is gone", drawn("draw_render_on", bpy.context.scene, False) == "")
    return 1.0


@step
def s_finish():
    shot("6_queue_removed")
    S["farm"].off()
    bpy.context.preferences.system.use_online_access = S["online"]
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
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        return 0.2
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
sys.stdout.flush()
