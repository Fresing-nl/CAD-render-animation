"""Real-app test, task 0863c: **Real place…** on the Surroundings maker's Outdoor tab, from the pasted link to the machine on
its new ground – with a small server of its own on this machine (nothing reaches the internet; the village is invented).

The page opened, a link typed, the list of what goes where, "Yes, fetch it", the check picture; its square dragged by a side
with the mouse (no button first), Esc and Ctrl+Z; the place made – cancelled in the middle first, with nothing changed –,
Ctrl+Z / Ctrl+Shift+Z of the whole place, the machine put down with a click, a changed building asked about before a new Make. Task 1015a: a garden picked with a click, removed, brought back.

Pictures (the whole 1920 x 1080 screen) go to $UITEST_OUT/img.
"""

META = {
    "key": "real_place",
    "checks": 34,
    "run": "app",
    "about": ("Real app: Real place (task 0863c) on a 1920 x 1080 screen – a link typed, the list of servers and the yes, the "
              "check picture with its square dragged by hand, Cancel in the middle, the place made and undone, the machine "
              "put on it with a click, a change asked about before it is replaced (ui_test_real_place.py)"),
}

import importlib
import json
import math
import os
import subprocess
import sys
import tempfile
import time
import traceback

os.environ.setdefault("FRESING_NO_WELCOME", "1")

import bpy  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ui_wait  # noqa: E402

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_real_place"))
IMG = os.path.join(OUT, "img")
os.makedirs(IMG, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_real_place.log"), "w")
RESULTS = []
S = {}
R = {"times": {}}
STEPS = []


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


def MW():
    return mod("blender.maker_window")


def MP():
    return mod("blender.maker_plan")


def win0():
    return bpy.context.window_manager.windows[0]


def mwin():
    return MW().window()


def region(a, kind="WINDOW"):
    return next(r for r in a.regions if r.type == kind)


def ov(kind="TOOLS", w=None):
    """A context in the maker window's area (its page: TOOLS, its view: WINDOW) – or the main 3D view."""
    w = w or mwin()
    if w is None:
        w = win0()
        a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
        kind = "WINDOW"
    else:
        a = MW().area_of(w)
    return bpy.context.temp_override(window=w, screen=w.screen, area=a, region=region(a, kind))


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


def ev(t, v="PRESS", x=None, y=None, w=None, **mods):
    (w or mwin()).event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y, w=None):
    ev("MOUSEMOVE", "NOTHING", x, y, w)


def click(x, y, w=None, **mods):
    move(x, y, w)
    ev("LEFTMOUSE", "PRESS", x, y, w, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, w, **mods)


def screen_xy(p):
    """A floor point (x, y) in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], 0.002)))
    return r.x + q.x, r.y + q.y


def shot(name):
    redraw()
    for w in bpy.context.window_manager.windows:
        with bpy.context.temp_override(window=w, screen=w.screen):
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
    path = os.path.join(IMG, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    log("picture", name)
    return path


def step(fn):
    STEPS.append(fn)
    return fn


def MT():
    return mod("blender.maker_terrain")


def MM():
    return mod("blender.maker_map")


def crop_window(path, name):
    """The maker window cut out of the whole screen, for the guide (docs/img/<name>.png, 256 colours)."""
    w = mwin()
    if w is None:
        return
    out = os.path.join(IMG, name + "_window.png")
    subprocess.run(["convert", path, "-crop", f"{w.width}x{w.height}+{w.x}+{max(0, 1080 - w.y - w.height)}",
                    "+repage", "-colors", "256", out], check=False)
    log("window picture", out)


def view_xy(p, z=None):
    """A ground point (x, y) – on the terrain – in the maker window's coordinates."""
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from mathutils import Vector
    a = MW().area_of(mwin())
    r = region(a)
    t = MT().current(bpy.context.scene)
    zz = float(t.height(p[0], p[1])) if z is None else z
    q = location_3d_to_region_2d(r, a.spaces.active.region_3d, Vector((p[0], p[1], zz)))
    return r.x + q.x, r.y + q.y


def drag(points):
    """Press at the first point, move through the others, release at the last (each its own event)."""
    xy = [view_xy(p) for p in points]
    move(*xy[0])
    ev("LEFTMOUSE", "PRESS", *xy[0])
    for q in xy[1:]:
        move(*q)
    ev("LEFTMOUSE", "RELEASE", *xy[-1])


def esc(at):
    ev("ESC", "PRESS", *at)
    ev("ESC", "RELEASE", *at)


def main_undo():
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=w, screen=w.screen, area=a):
        bpy.ops.ed.undo()




def key(k, at, **mods):
    move(*at)
    ev(k, "PRESS", *at, **mods)
    ev(k, "RELEASE", *at, **mods)


def OP():
    return mod("blender.ops_real_place")


def PM():
    return mod("blender.make_place")


def F():
    return mod("blender.place_fetch")


def fres(name, **kw):
    """A button of the page, with its undo step."""
    with ov("TOOLS"):
        try:
            return getattr(bpy.ops.fresing, name)("EXEC_DEFAULT", True, **kw)
        except RuntimeError as ex:                         # a button that reports an error
            return str(ex)


def undo(redo=False):
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    with bpy.context.temp_override(window=w, screen=w.screen, area=a):
        (bpy.ops.ed.redo if redo else bpy.ops.ed.undo)()


class Server:
    """The map (the invented village) and two file stores without a file there (open sea)."""

    def __init__(self):
        import http.server
        import threading
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "place", "village.json"), "rb") as f:
            answer = f.read()
        seen = self.seen = []

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def send(self, code, data, kind):
                self.send_response(code)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_POST(self):
                self.rfile.read(int(self.headers.get("Content-Length") or 0))
                seen.append(self.path)
                time.sleep(0.4)
                self.send(200, answer, "application/json")

            def do_GET(self):
                seen.append(self.path)
                self.send(404, b"<?xml version=\"1.0\"?><Error><Code>NoSuchKey</Code></Error>", "application/xml")

        self.http = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
        threading.Thread(target=self.http.serve_forever, daemon=True).start()
        self.url = f"http://127.0.0.1:{self.http.server_address[1]}"


# --------------------------------------------------------------------------------------------------------------------

@step
def s_start():
    check("the extension is on", pkg() is not None)
    p = bpy.context.preferences
    p.use_preferences_save = False
    S["overlap"] = p.system.use_region_overlap
    p.system.use_region_overlap = False
    p.system.use_online_access = True
    w = win0()
    a = max((x for x in w.screen.areas if x.type == "VIEW_3D"), key=lambda x: x.width * x.height)
    ev("ESC", "PRESS", a.x + 30, a.y + 30, w)
    ev("ESC", "RELEASE", a.x + 30, a.y + 30, w)
    mod("blender.workspaces").use_all(bpy.context.scene)
    mod("blender.ops_make")._kept()["sizes"].pop("maker", None)
    S["yes"] = tempfile.mkdtemp()
    F()._yes_path = lambda: os.path.join(S["yes"], "yes.json")           # (this user's own yes is not touched)
    F()._temp_root = lambda: os.path.join(S["yes"], "places")            # nor what an earlier run left
    S["srv"] = srv = Server()
    P = mod("core.place_store")
    from dataclasses import replace
    for k, at in (("map", "/api/"), ("heights", "/heights/"), ("cover", "/cover/"), ("photo", "/photo/")):       # the public servers, played here
        P.BY_KEY[k] = replace(P.BY_KEY[k], base=srv.url + at)
    F().policy = lambda: P.Policy("ask")
    page, S["faults"] = mod("blender.ui_real_place"), []
    old = page.draw

    def draw(*a, **k):
        try:
            return old(*a, **k)
        except Exception as ex:
            S["faults"].append(repr(ex))
            raise
    page.draw = draw
    return 1.0


@step
def s_import():
    data = os.path.abspath(os.path.join(os.path.dirname(mod("blender").__file__), "..", "data", "test_crane_a.step"))
    with ov():
        bpy.ops.fresing.import_step(filepath=data, quality="draft")
    return 1.0


@step
def s_model():
    if bpy.context.scene.fresing.model_count == 0:
        return "again"
    return 0.8


@step
def s_open():
    with ov():
        r = bpy.ops.fresing.maker("EXEC_DEFAULT", True, tab="OUTDOOR")
    check("the maker opens on the Outdoor tab", r == {"FINISHED"}, str(r))
    return 0.3


@step
def s_page():
    if mwin() is None or not MW().W.get("laid"):
        return "again"
    fres("place_page")
    mk = bpy.context.scene.fresing.maker
    mk.place_width = mk.place_depth = 400.0
    mk.place_text = "https://www.openstreetmap.org/#map=16/44.0000/-30.0000"
    check("a map link is read", OP().at(bpy.context.scene) == (44.0, -30.0), mk.place_at)
    with ov("WINDOW"):
        bpy.ops.ed.undo_push(message="Typed")
    return 0.6


@step
def s_ask():
    shot("rp_1_ask")
    q = F().question(OP().square(bpy.context.scene))
    check("the page asks before anything is sent", q["ask"] and not S["srv"].seen, str(S["srv"].seen))
    r = fres("place_get")
    check("without the yes nothing goes out", r != {"FINISHED"} and not S["srv"].seen, str(r))
    r = fres("place_get", agree=True)
    check("Yes, fetch it starts the fetch", r == {"FINISHED"} and F().busy(), str(r))
    return 0.2


@step
def s_fetched():
    if ui_wait.more("the map is there", lambda: OP().shown(bpy.context.scene)):
        return "again"
    shot("rp_2_check")
    st = OP().state(bpy.context.scene)
    check("the check picture is shown from above", st["pic"] is not None and
          MW().area_of(mwin()).spaces.active.region_3d.view_perspective == "ORTHO", st["pic"].words())
    S["asked"] = len(S["srv"].seen)
    return 0.3


@step
def s_drag():
    f = OP().state(bpy.context.scene)["frame"]
    x, y = view_xy((f.width / 2, 0.0), 0.0)
    x2, y2 = view_xy((f.width / 2 + 60.0, 0.0), 0.0)
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    for k in (0.3, 0.7, 1.0):
        move(x + (x2 - x) * k, y + (y2 - y) * k)
    ev("LEFTMOUSE", "RELEASE", x2, y2)
    return 0.6


@step
def s_dragged():
    mk = bpy.context.scene.fresing.maker
    check("the square's side dragged: wider, the other side stays", abs(mk.place_width - 460.0) < 12.0 and mk.place_depth == 400.0
          and mk.place_at != "44.000000,-30.000000", f"{mk.place_width} x {mk.place_depth} at {mk.place_at}")
    check("what was fetched is another square now", not OP().fits(bpy.context.scene))
    shot("rp_3_moved")
    undo()
    return 0.5


@step
def s_drag_undone():
    mk = bpy.context.scene.fresing.maker
    check("Ctrl+Z puts the square back", mk.place_width == 400.0 and mk.place_at == "44.000000,-30.000000",
          f"{mk.place_width} at {mk.place_at}")
    OP().show_picture(bpy.context.scene)
    f = OP().state(bpy.context.scene)["frame"]
    x, y = view_xy((0.0, 0.0), 0.0)
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y)
    move(x + 60, y + 30)
    ev("ESC", "PRESS", x + 60, y + 30)
    ev("ESC", "RELEASE", x + 60, y + 30)
    ev("LEFTMOUSE", "RELEASE", x + 60, y + 30)
    S["frame"] = f
    return 0.5


def standing():
    sc = bpy.context.scene
    return len(sc.objects), MT().collection(sc) is not None


@step
def s_make_cancel():
    sc = bpy.context.scene
    check("Esc in a drag leaves the square", OP().fits(sc) and OP().state(sc)["frame"] == S["frame"])
    check("nothing more was asked of the server", len(S["srv"].seen) == S["asked"], str(len(S["srv"].seen)))
    S["before"] = standing()
    S["data"] = (len(bpy.data.objects), len(bpy.data.scenes))
    r = fres("place_make")
    check("Make starts", r == {"FINISHED"} and PM().busy(), str(r))
    return 0.2


@step
def s_cancel():
    j = PM().job()
    if ui_wait.more("the pieces are put down", lambda: j.putting and j.share > 0.62 or not j.running, end=60.0):
        return "again"
    shot("rp_4_bar")
    x, y = view_xy((0.0, 0.0), 0.0)
    key("Z", (x, y), ctrl=True)
    return 0.3


@step
def s_cancel2():
    j = PM().job()
    check("Ctrl+Z waits while the pieces are put down", PM().busy() and mod("blender.queue").busy_job(bpy.context.scene) != "")
    r = fres("place_cancel")
    check("Cancel in the middle: the project is as it was", r == {"FINISHED"} and standing() == S["before"] and
          (len(bpy.data.objects), len(bpy.data.scenes)) == S["data"], f"{standing()} {j.state}")
    return 0.5


@step
def s_make():
    S["last"] = [time.perf_counter(), 0.0]

    def beat():
        now = time.perf_counter()
        S["last"][1] = max(S["last"][1], now - S["last"][0])
        S["last"][0] = now
        return 0.0 if PM().busy() else None

    fres("place_make")
    bpy.app.timers.register(beat, first_interval=0.0)
    return 0.3


@step
def s_made():
    if ui_wait.more("the place is made", lambda: not PM().busy(), end=120.0):
        return "again"
    sc, j = bpy.context.scene, PM().job()
    d = PM().made(sc)
    R["times"].update({k: v for k, v in PM().TIMES.items()}, window_still=S["last"][1])
    check("the place stands", j.state == "done" and MT().collection(sc) is not None and PM().stands(sc), d.get("words", "") + j.error)
    check("the machine stands on its ground", mod("blender.ground_drag").stands_there(PM_roots()[0]))
    return 1.0


def PM_roots():
    return OP().machines(bpy.context.scene)


@step
def s_look():
    shot("rp_5_made")
    S["made"] = standing()
    undo()
    return 1.0


@step
def s_undone():
    check("Ctrl+Z takes the whole place away", standing() == S["before"], f"{standing()} {S['before']}")
    undo(redo=True)
    return 1.0


@step
def s_redone():
    check("Ctrl+Shift+Z brings it back", standing() == S["made"] and PM().stands(bpy.context.scene), str(standing()))
    fres("place_page")
    with ov("TOOLS"):
        bpy.ops.fresing.place_put("INVOKE_DEFAULT")
    return 0.5


@step
def s_put():
    S["was"] = PM_roots()[0].matrix_world.translation.copy()
    S["to"] = (30.0, -35.0)
    click(*view_xy(S["to"]))
    return 0.8


@step
def s_putted():
    sc = bpy.context.scene
    x, y = PM()._middle(sc, PM_roots())
    check("the machine stands where the click was", abs(x - S["to"][0]) < 1.5 and abs(y - S["to"][1]) < 1.5, f"{x:.2f} {y:.2f}")
    esc(view_xy(S["to"]))
    return 0.4


@step
def s_pick():
    """Task 1015a: a garden's hedge clicked in the view, made a wall, taken away, brought back."""
    sc = bpy.context.scene
    check("Esc ends the click tool", OP().FRESING_OT_place_put.RUNNING["op"] is None)
    mod("blender.ui").fold_set("fr_place_pieces", True)
    X, MX = mod("core.extra_pieces"), mod("blender.maker_extras")
    g = [st for st in MX.pieces(sc) if isinstance(st, X.Garden) and st.shed and st.style == "hedge"]
    S["garden"] = min(g, key=lambda st: abs(st.shed[0]) + abs(st.shed[1]))
    with ov("TOOLS"):
        bpy.ops.fresing.extra_pick("INVOKE_DEFAULT")
    return 0.6


@step
def s_pick2():
    g = S["garden"]
    click(*view_xy(tuple(g.shed[:2])))
    return 0.8


@step
def s_picked():
    sc = bpy.context.scene
    st = mod("blender.ops_extras").picked(sc)
    check("a click on a garden picks it", st is not None and st.id == S["garden"].id, str(st and st.id))
    shot("rp_6_pieces")
    esc(view_xy(tuple(S["garden"].shed[:2])))
    return 0.5


@step
def s_piece_gone():
    OX = mod("blender.ops_extras")
    check("Esc ends the picking", OX.FRESING_OT_extra_pick.RUNNING["op"] is None)
    r = fres("extra_remove")
    gone = S["garden"].id not in {st.id for st in mod("blender.maker_extras").pieces(bpy.context.scene)}
    check("Remove takes the garden away", r == {"FINISHED"} and gone, str(r))
    undo()
    return 0.8


@step
def s_change():
    sc = bpy.context.scene
    MX = mod("blender.maker_extras")
    check("Ctrl+Z brings the garden back", S["garden"].id in {ob[MX.TAG] for ob in MX.objects(sc)})
    MS = mod("blender.maker_site")
    MS.remove(sc, MS.buildings(sc)[0].id)
    r = fres("place_make")
    check("a changed building is named before it is replaced", not PM().busy() and any("building" in x for x in
          OP().state(sc)["sure"]), f"{r} {OP().state(sc)['sure']}")
    return 0.5


@step
def s_sure():
    shot("rp_6_sure")
    fres("place_keep")
    check("the page was drawn whole every time", not S["faults"], str(S["faults"][:2]))
    check("Keep it: nothing is made", not PM().busy() and not OP().state(bpy.context.scene)["sure"])
    PL = mod("blender.place_far")
    sc = bpy.context.scene
    check("the far land came with the place (task 0863d)", PL.stands(sc) and PL.gap(sc) < 0.01, str(PL.about(sc).get("notes")))
    for o in sc.objects:
        o.select_set(False)
    with ov("WINDOW"):
        r3 = MW().area_of(mwin()).spaces.active.region_3d
        r3.view_perspective, r3.view_distance = "PERSP", 900.0
    return 0.6


@step
def s_far_click():
    a = MW().area_of(mwin())
    r = region(a)
    click(r.x + r.width // 2, r.y + int(r.height * 0.9))                 # (behind the square)
    return 0.6


@step
def s_far_clicked():
    sc, PL = bpy.context.scene, mod("blender.place_far")
    far = set(PL.objects(sc).values())
    check("a click on the far land picks nothing of it", far and not any(o.select_get() for o in far)
          and bpy.context.view_layer.objects.active not in far)
    with ov("TOOLS"):
        r = region(MW().area_of(mwin()), "TOOLS")
        for _ in range(12):
            bpy.ops.view2d.scroll_down(deltay=200)
    return 0.6


@step
def s_far_off():
    S["far"] = shot("rp_7_far")
    sc = bpy.context.scene
    sc.fresing.maker.place_far = False
    with ov("WINDOW"):
        bpy.ops.ed.undo_push(message="Land to the horizon")
    check("the tick off: the far land is gone, the place stays", not mod("blender.place_far").stands(sc) and PM().stands(sc))
    return 0.5


@step
def s_far_undo():
    undo()
    return 1.0


@step
def s_far_back():
    sc = bpy.context.scene
    check("Ctrl+Z brings it back", mod("blender.place_far").stands(sc) and sc.fresing.maker.place_far)
    n = len(S["srv"].seen)
    sc.fresing.maker.place_photo = True
    r = fres("place_far")
    check("the satellite photo is asked about first", r != {"FINISHED"} and len(S["srv"].seen) == n
          and [x["key"] for x in F().question(OP().square(sc), OP().far_wants(sc, OP().square(sc)))["rows"]][-1] == "photo", str(r))
    return 0.6


@step
def s_far_asked():
    shot("rp_8_photo")
    bpy.context.scene.fresing.maker.place_photo = False
    check("box 6 was drawn whole every time", not S["faults"], str(S["faults"][:2]))
    bpy.context.preferences.system.use_region_overlap = S["overlap"]
    return 0.2


@step
def s_finish():
    if mwin() is not None:
        MW().close()
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    json.dump({"results": RESULTS, **R}, open(os.path.join(OUT, "ui_test_real_place.json"), "w"), indent=1,
              default=str)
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
    except Exception:
        log("ERROR in", fn.__name__, traceback.format_exc())
        check(fn.__name__, False, "exception")
        r = 0.5
    if r == "again":
        S["again"] = S.get("again", 0) + 1
        if S["again"] < 480:
            return 0.25
        log("gave up waiting in", fn.__name__)
    S["again"] = 0
    _i[0] += 1
    return r if r != "again" else 0.5


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
