"""Study 0827: the tool in the real app with simulated mouse and keys; a picture per step (for the clip) and the times.
FRUI_MODE=wheel|pipe|rail|gears|big  UITEST_OUT=<dir>  xvfb-run … blender -p 0 0 1600 900 --app-template fresing_render
--enable-event-simulate --python tasks/0827/proto/ui_try.py"""
import json, math, os, subprocess, sys, time, traceback
os.environ.setdefault("FRESING_NO_WELCOME", "1")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import bpy
from mathutils import Euler, Vector
import lib, tool, kinds
OUT, MODE = os.environ["UITEST_OUT"], os.environ.get("FRUI_MODE", "wheel")
BLEND = os.environ.get("FRUI_BLEND", ""); SHOTS = not os.environ.get("FRUI_NOSHOTS")
os.makedirs(OUT, exist_ok=True); R, STEPS, S = {"mode": MODE}, [], {"n": 0, "at": (0, 0)}
def win(): return bpy.context.window_manager.windows[0]
def area(): return max((a for a in win().screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
def region(k="WINDOW"): return next(r for r in area().regions if r.type == k)
def ov(): return bpy.context.temp_override(window=win(), screen=win().screen, area=area(), region=region())
def ev(t, v="PRESS", at=None, **k):
    x, y = at or S["at"]; S["at"] = (int(x), int(y)); win().event_simulate(type=t, value=v, x=int(x), y=int(y), **k)
def key(t): ev(t); ev(t, "RELEASE")
def xy(p):
    from bpy_extras.view3d_utils import location_3d_to_region_2d as f
    q = f(region(), area().spaces.active.region_3d, Vector(p)); return region().x + q.x, region().y + q.y
def shot(hold=1):
    if not SHOTS: return
    p = os.path.join(OUT, f"f{S['n']:03d}.png"); subprocess.run(["import", "-window", "root", p], check=False)
    m = subprocess.run(["convert", p, "-fill", "#19d3a2", "-stroke", "black", "-strokewidth", "1.5", "-draw",
        "translate %d,%d path 'M0,0 L0,20 L5,15.5 L8.5,23 L12,21.5 L8.6,14 L15,14 Z'" % (S["at"][0], bpy.context.window_manager.windows[0].height - S["at"][1]), p], check=False)
    S["n"] += 1; R.setdefault("hold", []).append(hold)
def draw_ms(n=8):
    t = time.perf_counter()
    for _ in range(n):
        region().tag_redraw()
        with ov(): bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
    return round((time.perf_counter() - t) / n * 1000, 1)
def step(f): STEPS.append(f); return f
def add(f, wait=.35, hold=1, pic=True):
    def g():
        f(); return ("pic", wait, hold) if pic else wait
    g.__name__ = getattr(f, "__name__", "step"); STEPS.append(g)
def words(t, wait=.25):
    M = {" ": "SPACE", "x": "X", "/": "SLASH", ":": "SEMI_COLON", "m": "M", "R": "R", ".": "PERIOD", "D": "D", "N": None}; D = "ZERO ONE TWO THREE FOUR FIVE SIX SEVEN EIGHT NINE".split()
    for c in t:
        k = D[int(c)] if c.isdigit() else M[c]
        if k: add(lambda k=k: key(k), wait)
def line(a, b, n, hold=1):
    """the mouse goes from a to b (functions giving screen points) in n steps"""
    for i in range(1, n + 1):
        def f(i=i):
            p, q = a(), b(); t = i / n; ev("MOUSEMOVE", "NOTHING", (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        add(f, .16, hold)
def look(at, dist, turn=(62, 0, 35)):
    def f():
        v = area().spaces.active.region_3d; v.view_perspective = "PERSP"; v.view_location = at() if callable(at) else at; v.view_distance = dist
        v.view_rotation = Euler([math.radians(x) for x in turn]).to_quaternion()
    add(f, .4, pic=False)
def handle(i):
    r = tool.chosen(bpy.context); d = lib.data(r); _k, p, v, _f = tool.KINDS[d["kind"]].handles(d["s"])[i]
    M = r.matrix_world; g = region().data; p, v = M @ Vector(p), (M.to_3x3() @ Vector(v)).normalized()
    px = (Vector(xy(p + v * .01)) - Vector(xy(p))).length / .01               # pixels per metre along the arrow
    return p, v, px
def drag(i, metres, n=10):
    def grab():
        p, v, px = handle(i); S["p"], S["v"] = p, v; S["tip"] = 22 / px; ev("MOUSEMOVE", "NOTHING", xy(p + v * S["tip"]))
    add(grab, .4); add(lambda: ev("LEFTMOUSE"), .2, pic=False)
    for j in range(1, n + 1): add(lambda j=j: ev("MOUSEMOVE", "NOTHING", xy(S["p"] + S["v"] * (S["tip"] + metres * j / n))), .2)
    add(lambda: ev("LEFTMOUSE", "RELEASE"), .4, 4)
def start_add(kind):
    def f():
        with ov(): bpy.ops.fresing.fr_part_add("INVOKE_DEFAULT", True, kind=kind)
    add(f, .3, pic=False)
def call(name):
    def f():
        with ov(): getattr(bpy.ops.fresing, name)("INVOKE_DEFAULT", True)
    return f
def note(k, f): add(lambda: R.__setitem__(k, f()), .05, pic=False)
def numbers(): r = tool.chosen(bpy.context); return tool.KINDS[lib.data(r)["kind"]].label_of(lib.data(r)["s"])
def click(at): add(lambda: ev("MOUSEMOVE", "NOTHING", at()), .3); add(lambda: (ev("LEFTMOUSE"), ev("LEFTMOUSE", "RELEASE")), .6, 3)

@step
def s_start():
    p = bpy.context.preferences; p.use_preferences_save = False; p.system.use_region_overlap = False
    ev("ESC", at=(area().x + 30, area().y + 30)); ev("ESC", "RELEASE")
    tool.register()
    if BLEND: bpy.ops.wm.open_mainfile(filepath=BLEND)
    lib.mod("blender.workspaces").use_all(bpy.context.scene)
    return 2.0
def ship(name=""): return
def box(name, size, at, holes=()):
    """a plain plate with round holes as a machine's part (made with the prototype's own kit, marked as an imported part)"""
    import shapes, numpy as np
    from bpy import data as D
    B = lib.mod("blender.build"); sc = bpy.context.scene; x, y, z = size
    me = D.meshes.new(name); lib._write(me, shapes.mesh_of([shapes.Plate(shapes.poly((-x/2,-y/2,.01),(x/2,-y/2,.01),(x/2,y/2,.01),(-x/2,y/2,.01)), 0, z, holes=list(holes))]))
    ob = D.objects.new(name, me); S["root"].users_collection[0].objects.link(ob); ob.parent = S["root"]
    lib._mark(ob, "part", f"plate/{name}", name, ""); ob.location = at; B.set_mat(ob, B.PROP_CAD_BASIS, ob.matrix_basis); B.set_mat(ob, B.PROP_REST_BASIS, ob.matrix_basis)
    lib._look(sc, ob, "pipe"); return ob
def stage():
    B = lib.mod("blender.build"); sc = bpy.context.scene; c = bpy.data.collections.new("Frame"); sc.collection.children.link(c)
    r = bpy.data.objects.new("FRAME", None); c.objects.link(r); lib._mark(r, "assembly", "frame/1", "FRAME", ""); r[B.PROP_ROOT] = True; r[B.PROP_UID_SCOPE] = ""; S["root"] = r
def solid():
    s = area().spaces.active; s.shading.type = "MATERIAL" if os.environ.get("FRUI_MAT") else "SOLID"; s.shading.color_type = "SINGLE" if MODE == "gears" else "MATERIAL"; s.shading.single_color = (.62, .65, .69)
    s.shading.show_shadows = False; s.shading.show_cavity = True; s.overlay.show_relationship_lines = False
    region("UI"); 
add(solid, .3, pic=False)
add(lambda: setattr(area().spaces.active.overlay, "show_cursor", False), .1, pic=False)
if MODE in ("wheel", "gears"):
    def st():
        stage(); from mathutils import Matrix
        o = box("Side plate", (1.4, .6, .03), (0, 0, 0), [(-.35, 0, .02), (.15, 0, .03)])
        S["root"].matrix_basis = Matrix.Translation((0, 0, .6)) @ Matrix.Rotation(math.radians(90), 4, "X"); bpy.context.view_layer.update()
    add(st, .6, pic=False); look((-.12, 0, .6), 1.3, (72, 0, 24)) if MODE == "wheel" else look((-.22, 0, .57), .85, (74, 0, 20))
    P = lambda x, y=0: S["root"].matrix_world @ Vector((x, y, .03))
    HX = -.35 if MODE == "wheel" else -.35
    rim = lambda x, r: (lambda: xy(P(x) + S["root"].matrix_world.to_3x3() @ Vector((r * -.75, r * .66, -.012))))
    add(lambda: None, .3, 4)
    start_add(MODE)
    add(lambda: ev("MOUSEMOVE", "NOTHING", xy(P(.55, .15))), .3, 3)
    line(lambda: xy(P(.55, .15)), rim(HX, .02), 8)
    add(lambda: None, .3, 5)
    if MODE == "wheel":
        words("300x90"); add(lambda: None, .3, 4)
    else:
        words("m5 20:50"); add(lambda: None, .3, 4)
    click(rim(HX, .02)); note("placed", numbers)
    if MODE == "wheel":
        drag(0, .09); note("dragged", numbers); drag(1, .05, 6); note("dragged width", numbers)
        add(call("fr_part_size"), .3, 2); words("400x120"); add(lambda: key("RET"), .6, 4); note("typed", numbers)
    else:
        drag(0, .06, 8); note("dragged", numbers); add(call("fr_part_size"), .3, 2); words("1:2"); add(lambda: key("RET"), .6, 4); note("typed", numbers)
    add(call("fr_part_joint"), .5, 3)
    for k in range(1, 13):
        def t(k=k):
            J = lib.mod("blender.joints"); sc = bpy.context.scene; J.set_value(sc.fresing.joints[0], math.radians(k * 6)); tool.redraw()
        add(t, .15)
    note("joints", lambda: len(bpy.context.scene.fresing.joints))
if MODE == "pipe":
    def st(): stage(); box("Base plate", (1.6, 1.2, .03), (0, 0, 0), [(-.3, 0, .1015)])
    add(st, .6, pic=False); look((.2, 0, .45), 3.3, (66, 0, 28)); add(lambda: None, .3, 4)
    start_add("pipe"); add(lambda: ev("MOUSEMOVE", "NOTHING", xy((.5, -.3, .03))), .3, 3)
    line(lambda: xy((.5, -.3, .03)), lambda: xy((-.3 - .06, .078, .015)), 8); add(lambda: None, .3, 4)
    words("DN 210"); add(lambda: None, .3, 7)
    click(lambda: xy((-.3 - .06, .078, .015))); note("placed", numbers)
    drag(1, .4, 8); note("dragged", numbers); drag(2, -.06, 6); note("dragged DN", numbers)
    add(call("fr_part_size"), .3, 2); words("DN 150"); add(lambda: key("RET"), .6, 6); note("typed", numbers)
if MODE == "rail":
    def st(): stage(); box("Platform", (4, 3, .1), (0, 0, 0))
    add(st, .6, pic=False); look((.1, .1, .5), 6.4, (58, 0, 30)); add(lambda: None, .3, 4)
    start_add("rail"); C = [(-1.8, 1.3, .1), (-1.8, -1.3, .1), (1.75, -1.3, .1), (1.75, .5, .1)]
    click(lambda: xy(C[0]))
    for a, b in zip(C, C[1:]): line(lambda a=a: xy(a), lambda b=b: xy(b), 7); click(lambda b=b: xy(b))
    add(lambda: key("RET"), .7, 5); note("placed", numbers)
    drag(1, .7, 8); note("dragged", numbers); add(call("fr_part_size"), .3, 2); words("900"); add(lambda: None, .2, 5); add(lambda: key("BACK_SPACE"), .2); add(lambda: key("BACK_SPACE"), .2); add(lambda: key("BACK_SPACE"), .2)
    words("1200"); add(lambda: key("RET"), .6, 6); note("typed", numbers)
if MODE == "big":
    def where():
        sc = bpy.context.scene; R["objects"] = len(sc.objects); dg = bpy.context.evaluated_depsgraph_get()
        for x, y in ((0, 0), (5, 0), (-5, 0), (10, 2), (-10, 2), (20, 0), (-20, 0), (40, 3)):
            hit = sc.ray_cast(dg, Vector((x, y, 200)), Vector((0, 0, -1)))
            if hit[0] and hit[2].z > .9: S["hit"] = hit[1]; R["on"] = hit[4].name; R["hit_at"] = [round(v, 2) for v in hit[1]]; break
    add(where, .5, pic=False); look(lambda: S["hit"], 2.5, (20, 0, 20)); add(lambda: None, 3, 2); note("picture_ms", draw_ms)
    for kd, txt in (("wheel", "300x90"), ("pipe", "DN 150"), ("gears", "m5 20:50")):
        def st(kd=kd): tool.LOG.clear()
        add(st, .1, pic=False); start_add(kd)
        for j in range(8): add(lambda j=j: ev("MOUSEMOVE", "NOTHING", tuple(a + 4 * j for a in xy(S["hit"]))), .5, pic=False)
        words(txt, .4); add(lambda: (ev("LEFTMOUSE"), ev("LEFTMOUSE", "RELEASE")), 4, 3); drag(0, .08, 8)
        def col(kd=kd):
            d = {}
            for k, ms in tool.LOG: d.setdefault(k, []).append(ms)
            R[kd] = {k: {"n": len(v), "median": round(sorted(v)[len(v) // 2], 1), "worst": round(max(v), 1)} for k, v in d.items()}; tool.LOG.clear()
            r = tool.chosen(bpy.context); s = lib.data(r)["s"]; K = tool.KINDS[kd]; h = K.handles(s)[0][0]; t = []
            for i in range(6):
                s2 = K.pull(s, h, tool.base(kd, s, h) + (.05 if i % 2 else .1)); a = time.perf_counter(); lib.change(bpy.context.scene, r, s2); b = time.perf_counter()
                region().tag_redraw()
                with ov(): bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
                t.append((b - a, time.perf_counter() - b))
            R[kd]["change_ms, picture_ms after it"] = [round(sorted(x[q] for x in t)[3] * 1000, 1) for q in (0, 1)]
        add(col, .5, pic=False)
        if kd != "pipe": add(call("fr_part_joint"), 4, pic=False); note(kd + "_joint", lambda: [round(m) for k, m in tool.LOG if k == "joint"])
    note("picture_ms_end", draw_ms)
if MODE == "floor":
    def fl():
        sc = bpy.context.scene; e = bpy.data.objects.new("lone", None); sc.collection.objects.link(e); r = lib.make(sc, "wheel", at=None); draw_ms(3)
        t = {k: [] for k in ("nothing", "a lone empty moved", "the wheel resized", "update only: empty", "update only: wheel")}
        def pic():
            a = time.perf_counter(); region().tag_redraw()
            with ov(): bpy.ops.wm.redraw_timer(type="DRAW", iterations=1)
            return (time.perf_counter() - a) * 1000
        def upd():
            a = time.perf_counter(); bpy.context.view_layer.update(); return (time.perf_counter() - a) * 1000
        for i in range(6):
            t["nothing"].append(pic())
            e.location.x = i; t["a lone empty moved"].append(pic())
            lib.change(sc, r, tool.KINDS["wheel"].read(f"{300 + 10 * i} x 90", lib.data(r)["s"])[0]); t["the wheel resized"].append(pic())
            e.location.y = i; t["update only: empty"].append(upd()); pic()
            lib.change(sc, r, tool.KINDS["wheel"].read(f"{305 + 10 * i} x 90", lib.data(r)["s"])[0]); t["update only: wheel"].append(upd()); pic()
        R["floor_ms"] = {k: round(sorted(v)[3], 1) for k, v in t.items()}
    add(fl, .5, pic=False)
@step
def s_end():
    d = {}
    for k, ms in tool.LOG: d.setdefault(k, []).append(ms)
    R["times_ms"] = {k: {"n": len(v), "median": round(sorted(v)[len(v) // 2], 1), "worst": round(max(v), 1)} for k, v in d.items()}
    R["picture_ms_small"] = draw_ms()
    json.dump(R, open(os.path.join(OUT, f"{MODE}.json"), "w"), indent=1, default=str); print("RESULT", json.dumps(R, default=str), flush=True)
    bpy.ops.wm.quit_blender()
I = [0]
def driver():
    if S.get("pic"): shot(S.pop("pic"))
    if I[0] >= len(STEPS): return None
    f = STEPS[I[0]]; I[0] += 1
    try: r = f()
    except Exception: print("ERROR", I[0], f.__name__, traceback.format_exc(), flush=True); r = .1
    if isinstance(r, tuple): S["pic"] = r[2]; return r[1]
    return r if r is not None else .1
bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
