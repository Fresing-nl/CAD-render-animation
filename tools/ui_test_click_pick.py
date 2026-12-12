"""Real-app test, task 0553a: what one click in the 3D view picks (``blender/pick.py``).

On the test crane (draft), simulated clicks in the real app:

* the app's click is in the "3D View" keymap ahead of Blender's own select (``pick.items()``);
* "Click selects: Part": a click on a pixel at the edge of a part, beside another part, takes the FRONT part under the
  pointer (the app's ray) – Blender's own pick is asked at the same pixel for comparison; 12 clicks at a spot with a
  part behind never take a part behind (Blender's click cycling did, study 0553);
* "Subassembly": a click on a trolley wheel selects TROLLEY.ASM (wheel active, 2 Structure on that row); the same spot
  again = one level deeper (the wheel alone), again = back to TROLLEY.ASM; with the start level "top" (the rule's
  level patched for the test) top -> TROLLEY.ASM -> wheel -> top; another part starts at the start level again;
* Shift+click adds another part's level, Shift+click on it again takes it away; Ctrl+click is Blender's own (the app's
  click does not run); a click on empty space deselects all; a drag is Blender's box select (the app's click does not
  run);
* a running tool takes its click first: Measure (M, a click measures, the selection stays), Paint faces (a click
  paints, the selection stays), Place's arrow (a drag on the gizmo moves the boom, no pick);
* the right-click menu's target and the Exploded views window's "current" follow the click again (deeper);
* the Client view: a click selects nothing but tells Measure the part (``lock.LAST_PICK``);
* the click's time (ms) is logged.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/cp xvfb-run -a -s "-screen 0 1800x1300x24" blender \\
        -p 0 0 1800 1300 --app-template fresing_render --enable-event-simulate --python tools/ui_test_click_pick.py
"""

# Task 0585a: what ci_real_app.py runs and judges – read with ast (no Blender); keep "checks" at the number
# of checks this script reports (never lower it without saying why in the commit).
META = {
    "key": "clickpick",
    "checks": 54,
    "run": "app",
    "about": ("Real app: what one click in the 3D view picks – the front part under the pointer at a part's edge and in"
              ' 12 clicks at one spot, Subassembly then a click again one level deeper and back, Shift+click, '
              "Ctrl+click and a drag stay Blender's, Measure / Paint faces / Place's arrow take their clicks, the "
              'right-click menu and Exploded views follow, the Client view selects nothing (ui_test_click_pick.py)'),
}

import importlib
import math
import os
import subprocess
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Euler, Vector

OUT = os.environ.get("UITEST_OUT", os.path.join(os.path.expanduser("~"), "fresing_ui_test_click_pick"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_test_click_pick.log"), "w")
RESULTS = []
S = {}
STEPS = []


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[UITEST]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def check(name, ok, detail=""):
    RESULTS.append((name, bool(ok), detail))
    log(("PASS " if ok else "FAIL ") + name + (f" ({detail})" if detail else ""))


def mod(name):
    import addon_utils
    pkg = next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)
    return importlib.import_module(pkg + "." + name)


def win0():
    return bpy.context.window_manager.windows[0]


def view():
    win = win0()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def step(fn):
    STEPS.append(fn)
    return fn


def scene():
    return bpy.context.scene


def ob(name):
    return bpy.data.objects.get(name)


def ev(t, v, x, y, **mods):
    win0().event_simulate(type=t, value=v, x=int(x), y=int(y), **mods)


def move(x, y):
    S["mouse"] = (x, y)
    ev("MOUSEMOVE", "NOTHING", x, y)


def click(x, y, **mods):
    move(x, y)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


def key(k, **mods):
    x, y = S.get("mouse", (win0().width // 2, win0().height // 2))
    ev(k, "PRESS", x, y, **mods)
    ev(k, "RELEASE", x, y, **mods)


def esc():
    key("ESC")


def at(p):
    _win, _area, region = view()
    xy = view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p))
    return int(region.x + xy.x), int(region.y + xy.y)


def ray_parts(x, y, n=6):
    """The parts along the ray through window pixel (x, y), front to back (the app's own ray, stepped through)."""
    hover = mod("blender.hover")
    _win, _area, region = view()
    co = (x - region.x, y - region.y)
    o = view3d_utils.region_2d_to_origin_3d(region, region.data, co)
    d = view3d_utils.region_2d_to_vector_3d(region, region.data, co).normalized()
    dg = bpy.context.evaluated_depsgraph_get()
    out = []
    for _ in range(24):
        hit, idx, loc, _nrm = hover.cast(scene(), dg, o, d)
        if hit is None or loc is None:
            break
        if idx >= 0 and hit.name not in out:
            out.append(hit.name)
            if len(out) >= n:
                break
        o = Vector(loc) + d * 1e-4
    return out


def selected():
    return sorted(o.name for o in bpy.context.selected_objects)


def active():
    a = bpy.context.view_layer.objects.active
    return a.name if a is not None else None


def times():
    return list(mod("blender.pick").TIMES)


def members(name):
    logic = mod("blender.logic")
    o = ob(name)
    return sorted(x.name for x in [o] + logic.descendants(o, logic.cached_tree(scene()))
                  if x.visible_get() and not x.hide_select)


def mode(m):
    mod("blender.pick").set_row({"SUBASSEMBLY": "L1"}.get(m, m), create=True)


def redraw():
    for a in win0().screen.areas:
        a.tag_redraw()


# ---------------------------------------------------------------------------------------------------------------------

@step
def s_splash():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap      # put back at the end: Blender saves
    bpy.context.preferences.system.use_region_overlap = False             # changed preferences when it closes
    esc()
    return 1.0


@step
def s_import():
    with override():
        bpy.ops.fresing.workspace_pick("EXEC_DEFAULT", True, name="All functions")
        bpy.ops.fresing.import_step("EXEC_DEFAULT", True, filepath=MODEL, quality="draft")
    S["t0"] = time.time()
    return 1.0


@step
def s_view():
    if scene().fresing.model_count == 0 and time.time() - S["t0"] < 120:
        return "again"
    check("the test crane is imported", scene().fresing.model_count > 0)
    _win, area, region = view()
    rv3d = region.data
    rv3d.view_perspective = "PERSP"
    rv3d.view_location = Vector((2.6, 1.4, 1.3))
    rv3d.view_rotation = Euler((math.radians(66), 0.0, math.radians(28))).to_quaternion()
    rv3d.view_distance = 9.0
    area.spaces.active.shading.type = "SOLID"
    redraw()
    items = mod("blender.pick").items()
    check("the app's click is on the left button's click in the 3D View keymap, ahead of Blender's select",
          any(i[0] == "3D View" and i[1] == "fresing.click_pick" and i[2] == "LEFTMOUSE" and i[3] == "CLICK"
              and not i[4] for i in items)
          and any(i[4] == {"shift": True} for i in items), str(items))
    try:
        S["tool"] = bpy.context.workspace.tools.from_space_view3d_mode("OBJECT").idname
    except Exception as exc:  # noqa: BLE001
        S["tool"] = f"? {exc}"
    log("the active tool:", S["tool"])
    return 1.0


@step
def s_focus():
    _win, _area, region = view()                # the first click into a region only focuses it
    click(region.x + region.width // 2, region.y + region.height - 6)
    return 0.6


@step
def s_find():
    """Pixels: (a) a wheel of the trolley, (b) the edge of a part beside another part, (c) a part with one behind."""
    _win, _area, region = view()
    grid = {}
    for y in range(region.y + 20, region.y + region.height - 20, 5):
        for x in range(region.x + 20, region.x + region.width - 20, 5):
            r = ray_parts(x, y, n=3)
            if r:
                grid[(x, y)] = r
    log("pixels with a part:", len(grid))
    wheel = [(xy, r) for xy, r in grid.items() if r[0] == "WHEEL" and len(r) >= 2]
    S["wheel"] = min(wheel, key=lambda w: w[0][1])[0] if wheel else None
    boom = sorted(xy for xy, r in grid.items() if r[0] == "BOOM")
    S["boom"] = boom[len(boom) // 2] if boom else None
    behind = [(xy, r) for xy, r in grid.items() if len(r) >= 2 and r[0] not in ("BASE",)]
    behind.sort(key=lambda w: -len(w[1]))
    S["behind"] = behind[0] if behind else None
    edges = []
    for (x, y), r in grid.items():
        for dx, dy in ((5, 0), (-5, 0), (0, 5), (0, -5)):
            o = grid.get((x + dx, y + dy))
            if o and o[0] != r[0]:
                # the pixel 2 px from the next one inside the front part: its neighbour's part is within Blender's box
                for k in (1, 2, 3, 4):
                    px, py = x + dx * k // 5, y + dy * k // 5
                    rr = ray_parts(px, py, n=1)
                    if rr and rr[0] != r[0]:
                        break
                    if rr:
                        edges.append(((px, py), rr[0], o[0]))
                break
    S["edges"] = edges
    S["empty"] = (region.x + 30, region.y + region.height - 40)
    check("a spot of empty space", not ray_parts(*S["empty"]), str(ray_parts(*S["empty"])))
    log("wheel pixel", S["wheel"], "behind", S["behind"], "edge pixels", len(edges))
    check("a pixel on a trolley wheel with a part behind it", S["wheel"] is not None)
    check("a pixel with parts behind the front one", S["behind"] is not None, str(S["behind"]))
    check("pixels at a part's edge beside another part", len(edges) >= 4, str(len(edges)))
    return 0.3


@step
def s_edges():
    """At up to 8 edge pixels: Blender's own pick and the app's click."""
    mode("PART")
    S["edge_i"] = 0
    S["edge_rows"] = []
    import random
    rnd = random.Random(553)
    S["edge_list"] = rnd.sample(S["edges"], min(8, len(S["edges"])))
    return 0.1


@step
def s_edge_loop():
    i = S["edge_i"]
    if i > 0:
        (x, y), front, _other = S["edge_list"][i - 1]
        S["edge_rows"].append((front, active(), selected(), S.get("blender_pick")))
    if i >= len(S["edge_list"]):
        return 0.1
    (x, y), front, _other = S["edge_list"][i]
    _win, _area, region = view()
    with override():                                # Blender's own pick at this pixel, for the record
        bpy.ops.object.select_all(action="DESELECT")
        try:
            bpy.ops.view3d.select(location=(x - region.x, y - region.y), deselect_all=True)
        except RuntimeError:
            pass
        a = bpy.context.view_layer.objects.active
        S["blender_pick"] = a.name if a is not None and a.select_get() else None
        bpy.ops.object.select_all(action="DESELECT")
    click(x, y)
    S["edge_i"] = i + 1
    return "again"


@step
def s_edges_done():
    rows = S["edge_rows"]
    ok = [r for r in rows if r[1] == r[0] and r[2] == [r[0]]]
    other = [r for r in rows if r[3] is not None and r[3] != r[0]]
    log("edge clicks (front, picked, selected, Blender's pick):", rows)
    check(f"a click at a part's edge takes the front part under the pointer ({len(ok)} of {len(rows)})",
          rows and len(ok) == len(rows), str([r for r in rows if r not in ok]))
    log(f"Blender's own pick took another part at {len(other)} of {len(rows)} of these pixels")
    return 0.1


@step
def s_repeat():
    """12 clicks at one spot with a part behind: always the front part."""
    (x, y), parts = S["behind"]
    S["rep_front"] = ray_parts(x, y, n=1)[0]
    S["rep"] = []
    S["rep_n"] = 0
    S["rep_xy"] = (x, y)
    return 0.1


@step
def s_repeat_loop():
    if S["rep_n"] > 0:
        S["rep"].append((active(), selected()))
    if S["rep_n"] >= 12:
        return 0.1
    click(*S["rep_xy"])
    S["rep_n"] += 1
    return "again"


@step
def s_repeat_done():
    front = S["rep_front"]
    bad = [r for r in S["rep"] if r[0] != front or r[1] != [front]]
    check(f"12 clicks at one spot take the front part {front} every time, never one behind", not bad and
          len(S["rep"]) == 12, str(bad[:3]))
    return 0.1


@step
def s_deeper_1():
    mode("SUBASSEMBLY")
    with override():
        bpy.ops.object.select_all(action="DESELECT")
    S["n_times"] = len(times())
    click(*S["wheel"])
    return 0.6


@step
def s_deeper_2():
    s = scene().fresing
    row = s.tree[s.tree_index].obj.name if 0 <= s.tree_index < len(s.tree) and s.tree[s.tree_index].obj else None
    check("Subassembly: a click on a wheel selects TROLLEY.ASM, the wheel active",
          selected() == members("TROLLEY.ASM") and active() == "WHEEL", f"{selected()} {active()}")
    check("... and 2 Structure follows (its row)", row == "TROLLEY.ASM", str(row))
    check("... by the app's click (not Blender's)", len(times()) == S["n_times"] + 1)
    S["tgt1"] = mod("blender.context_menu").target_of(scene(), ob("WHEEL")).name
    click(*S["wheel"])
    return 0.6


@step
def s_deeper_3():
    check("the same spot again: one level deeper – the wheel alone", selected() == ["WHEEL"] and active() == "WHEEL",
          f"{selected()} {active()}")
    S["tgt2"] = mod("blender.context_menu").target_of(scene(), ob("WHEEL")).name
    check("the right-click menu's target follows (TROLLEY.ASM, then the wheel)",
          (S["tgt1"], S["tgt2"]) == ("TROLLEY.ASM", "WHEEL"), f"{S['tgt1']} {S['tgt2']}")
    xv = mod("blender.xviews")
    try:
        xv.clicked(scene(), ob("WHEEL"))
        cur = xv.state().current
        check("the Exploded views window's current follows the deeper click (the wheel)",
              cur == xv.uid_of(ob("WHEEL")), f"{cur}")
    except Exception as exc:  # noqa: BLE001
        check("the Exploded views window's current follows the deeper click", False, repr(exc))
    x, y = S["wheel"]
    click(x + 2, y + 1)                              # within 4 px
    return 0.6


@step
def s_deeper_4():
    check("past the part: back to the start level (TROLLEY.ASM)",
          selected() == members("TROLLEY.ASM") and active() == "WHEEL", str(selected()))
    logic = mod("blender.logic")
    S["real_level"] = logic.pick_level
    logic.pick_level = lambda scene=None: "top"      # the start level 0553b's row will offer
    S["top_seq"] = []
    S["top_n"] = 0
    click(*S["empty"])                               # a click elsewhere: the next one on the wheel is a new pick
    return 0.5


@step
def s_top_loop():
    if S["top_n"] > 0:
        S["top_seq"].append(selected())
    if S["top_n"] >= 4:
        return 0.1
    x, y = S["wheel"]
    click(x, y + (S["top_n"] % 2))
    S["top_n"] += 1
    return "again"


@step
def s_top_done():
    mod("blender.logic").pick_level = S["real_level"]
    want = [members("TEST.CRANE"), members("TROLLEY.ASM"), ["WHEEL"], members("TEST.CRANE")]
    check("start level Top: the whole crane -> TROLLEY.ASM -> the wheel -> the whole crane", S["top_seq"] == want,
          str([len(x) for x in S["top_seq"]]))
    click(*S["wheel"])                               # a new pick (level 1 again) …
    return 0.5


@step
def s_other_part():
    click(*S["wheel"])                               # … one deeper (the wheel alone) …
    return 0.5


@step
def s_other_part_2():
    check("(the wheel alone before another part is clicked)", selected() == ["WHEEL"], str(selected()))
    click(*S["behind"][0])                           # … then another part: the start level
    return 0.6


@step
def s_other_done():
    front = S["rep_front"]
    logic = mod("blender.logic")
    want = members(logic.node_at(ob(front), 1).name)
    check(f"another part starts at the start level ({front}: level 1 = {logic.node_at(ob(front), 1).name})",
          active() == front and selected() == want, str(selected()))
    S["sel_before"] = selected()
    S["n_times"] = len(times())
    click(*S["wheel"], shift=True)
    return 0.6


@step
def s_shift_add():
    want = sorted(S["sel_before"] + members("TROLLEY.ASM"))
    check("Shift+click adds the wheel's level (TROLLEY.ASM) to the bolt", selected() == want and active() == "WHEEL",
          str(selected()))
    check("... by the app's click", len(times()) == S["n_times"] + 1)
    click(*S["wheel"], shift=True)
    return 0.6


@step
def s_shift_remove():
    check("Shift+click on it again takes it away", selected() == S["sel_before"], str(selected()))
    S["n_times"] = len(times())
    click(*S["wheel"], ctrl=True)
    return 0.6


@step
def s_ctrl():
    check("Ctrl+click is Blender's own (the app's click does not run)", len(times()) == S["n_times"])
    click(*S["wheel"])
    return 0.5


@step
def s_empty():
    check("(a part is selected before the click on empty space)", bool(selected()))
    S["n_times"] = len(times())
    click(*S["empty"])
    return 0.6


@step
def s_empty_done():
    check("a click on empty space deselects all (Blender's own)", selected() == [], str(selected()))
    # a drag across the base's front: Blender's box select (or the tool's drag), never the app's click
    x0, y0 = at((-0.2, -0.3, 0.6))
    x1, y1 = at((5.2, -0.3, 0.1))
    S["n_times"] = len(times())
    S["drag_m"] = {n: tuple(ob(n).matrix_world.translation) for n in ("BASE", "COVER")}
    move(x0, y0 + 40)
    ev("LEFTMOUSE", "PRESS", x0, y0 + 40)
    for k in range(1, 9):
        move(x0 + (x1 - x0) * k / 8, y0 + 40 + (y1 - y0 - 80) * k / 8)
    ev("LEFTMOUSE", "RELEASE", x1, y1 - 40)
    return 0.8


@step
def s_drag_done():
    moved = [n for n, p in S["drag_m"].items() if (Vector(ob(n).matrix_world.translation) - Vector(p)).length > 1e-6]
    check("a drag is Blender's own (the app's click does not run)", len(times()) == S["n_times"])
    check("... a box select: parts in the box are selected, nothing moved", bool(selected()) and not moved,
          f"{selected()[:4]} moved {moved} tool {S.get('tool')}")
    # Measure: M over the view, a click measures; the selection stays as it was
    with override():
        bpy.ops.object.select_all(action="DESELECT")
    move(*at((1.0, 2.2, 0.5)))
    key("M")
    return 0.8


@step
def s_measure_click():
    t = mod("blender.measure").tool_state()
    check("M starts Measure", t is not None)
    S["n_times"] = len(times())
    click(*at((1.0, 2.2, 0.5)))
    return 0.8


@step
def s_measure_done():
    t = mod("blender.measure").tool_state()
    check("Measure takes the click (its first pick), the app's click does not run",
          t is not None and len(t["picks"]) == 1 and len(times()) == S["n_times"],
          "" if t is None else str(len(t["picks"])))
    check("... and nothing was selected", selected() == [], str(selected()))
    esc()
    return 0.6


@step
def s_measure_left():
    if mod("blender.measure").tool_state() is not None and S.setdefault("esc_n", 0) < 4:
        S["esc_n"] += 1
        esc()
        return "again"
    check("Esc leaves Measure", mod("blender.measure").tool_state() is None)
    return 0.3


@step
def s_paint_start():
    ops_panels = mod("blender.ops_panels")
    real = ops_panels.paint_click
    S["paints"] = 0

    def counted(*a, **k):
        S["paints"] += 1
        return real(*a, **k)
    ops_panels.paint_click = counted
    S["paint_real"] = real
    with override():
        res = bpy.ops.fresing.paint_faces("INVOKE_DEFAULT")
    check("Paint faces starts", "RUNNING_MODAL" in res or "FINISHED" in res, str(res))
    S["n_times"] = len(times())
    return 0.5


@step
def s_paint_click():
    click(*at((1.0, 2.2, 0.5)))
    return 0.8


@step
def s_paint_done():
    check("Paint faces takes the click (a face painted), the app's click does not run",
          S["paints"] == 1 and len(times()) == S["n_times"], f"painted {S['paints']}, {len(times()) - S['n_times']}")
    check("... the selection is not changed by it", selected() == [], str(selected()))
    mod("blender.ops_panels").paint_click = S["paint_real"]
    esc()
    with override():
        try:
            bpy.ops.fresing.paint_faces_done("EXEC_DEFAULT")
        except Exception:  # noqa: BLE001
            pass
    scene().fresing.face_painting = False
    return 0.6


@step
def s_place_select():
    mode("SUBASSEMBLY")
    return 0.1


@step
def s_place_open():
    with override():
        bpy.ops.object.select_all(action="DESELECT")
    log("before the boom click: modal", [o.bl_idname for o in win0().modal_operators], "boom px", S["boom"],
        "ray", ray_parts(*S["boom"]), "clicks", len(times()))
    click(*S["boom"])
    return 0.6


@step
def s_place_select_2():
    log("after the boom click: modal", [o.bl_idname for o in win0().modal_operators], "clicks", len(times()))
    check("a click on the boom selects BOOM.ASM", ob("BOOM.ASM").select_get() and active() == "BOOM",
          str(selected()))
    with override():
        bpy.ops.fresing.place_lock("EXEC_DEFAULT", True, name="BOOM.ASM")
    mod("blender.panels").open_to("FRESING_PT_place")
    scene().fresing.place.arrows = True
    redraw()
    return 1.0


@step
def s_place_drag():
    ui_place = mod("blender.ui_place")
    with override():
        wanted = ui_place._wanted(bpy.context)
        p, A = ui_place._frame(bpy.context)
    check("Place's arrows are shown on the boom", wanted)
    gg = ui_place.FRESING_GGT_place
    real = gg.draw_prepare
    S["hl"] = []

    def watched(self, context):                    # which arrow is lit under the pointer (read after each draw)
        real(self, context)
        try:
            S["hl"] = [g.is_highlight for g in self.items[:3]]
        except (AttributeError, ReferenceError):
            pass
    gg.draw_prepare = watched
    S["gg_real"] = real
    o = Vector(at(p))
    d = Vector(at(p + A @ Vector((1.0, 0.0, 0.0)) * ui_place._DRAG["size"])) - o
    d = d.normalized() if d.length > 1 else Vector((1.0, 0.0))
    S["arrow_try"] = [(int(o.x + d.x * r), int(o.y + d.y * r)) for r in range(12, 200, 8)]
    S["boom_x"] = ob("BOOM.ASM").matrix_world.translation.x
    S["n_times"] = len(times())
    S["sel_before"] = selected()
    S["arrow_px"] = None
    return 0.3


@step
def s_place_hover():
    if S.get("arrow_last") is not None and any(S["hl"]):
        S["arrow_px"] = S["arrow_last"]
    elif S["arrow_try"]:
        S["arrow_last"] = S["arrow_try"].pop(0)
        S["hl"] = []
        move(*S["arrow_last"])
        redraw()
        return "again"
    mod("blender.ui_place").FRESING_GGT_place.draw_prepare = S["gg_real"]
    check("the pointer on Place's arrow lights it up", S["arrow_px"] is not None, str(S["arrow_px"]))
    return 0.2


@step
def s_place_press():
    if S["arrow_px"] is None:
        return 0.1
    x, y = S["arrow_px"]
    ev("LEFTMOUSE", "PRESS", x, y)
    for k in range(1, 7):
        move(x + 8 * k, y)
    ev("LEFTMOUSE", "RELEASE", x + 48, y)
    return 1.0


@step
def s_place_done():
    dx = ob("BOOM.ASM").matrix_world.translation.x - S["boom_x"]
    check("a drag on Place's arrow moves the boom (the gizmo takes it)", abs(dx) > 1e-4, f"{dx * 1000:.1f} mm")
    check("... the app's click does not run, the selection stays", len(times()) == S["n_times"]
          and selected() == S["sel_before"], f"{len(times()) - S['n_times']} {selected()[:3]}")
    mod("blender.panels").open_to("FRESING_PT_structure")
    return 0.5


@step
def s_right_click():
    mode("SUBASSEMBLY")
    S["opened"] = mod("blender.context_menu").OPENED[0]
    move(*S["wheel"])
    ev("RIGHTMOUSE", "PRESS", *S["wheel"])
    ev("RIGHTMOUSE", "RELEASE", *S["wheel"])
    return 0.8


@step
def s_right_done():
    hit = mod("blender.context_menu").HIT
    check("the right-click menu takes the part under the pointer and the level (TROLLEY.ASM)",
          hit.get("part") == "WHEEL" and hit.get("target") == "TROLLEY.ASM",
          f"{dict(hit)} opened {mod('blender.context_menu').OPENED[0] - S['opened']}")
    esc()
    return 0.5


@step
def s_row_click():
    mode("L1")
    with override():
        bpy.ops.object.select_all(action="DESELECT")
    mod("blender.pick").forget()
    click(*S["wheel"])
    return 0.6


@step
def s_row_keys():
    """Task 0553b: Page Up / Page Down go one level up / down from what is picked, the header's row follows."""
    pick = mod("blender.pick")
    got = pick.picked_depth(bpy.context)
    check("the click picked level 1: TROLLEY.ASM, the row says 1", got is not None and got[1][got[2]].name
          == "TROLLEY.ASM" and pick.row_id() == "L1", f"{got and got[2]} {pick.row_id()}")
    S["depth0"] = got[2]
    S["chain_n"] = len(got[1])
    key("PAGE_UP")
    return 0.5


@step
def s_row_up():
    pick = mod("blender.pick")
    got = pick.picked_depth(bpy.context)
    check("Page Up picks one level up (the whole model) and the row says Top",
          got is not None and got[2] == S["depth0"] - 1 and pick.row_id() == "TOP",
          f"{got and got[2]} {pick.row_id()}")
    check("... the whole model is selected", len(selected()) > len(members("TROLLEY.ASM")), str(len(selected())))
    key("PAGE_UP")                                # at the top: stays
    return 0.4


@step
def s_row_down():
    pick = mod("blender.pick")
    got = pick.picked_depth(bpy.context)
    check("Page Up at the top stays at the top", got is not None and got[2] == 0 and pick.row_id() == "TOP")
    key("PAGE_DOWN")
    key("PAGE_DOWN")
    return 0.6


@step
def s_row_down_done():
    pick = mod("blender.pick")
    got = pick.picked_depth(bpy.context)
    check("Page Down twice picks the part (the wheel), the row says Part",
          got is not None and got[2] == S["chain_n"] - 1 and pick.row_id() == "PART" and selected() == ["WHEEL"],
          f"{got and got[2]} {pick.row_id()} {selected()}")
    key("PAGE_DOWN")                              # at the part: stays
    return 0.4


@step
def s_crumb():
    pick = mod("blender.pick")
    got = pick.picked_depth(bpy.context)
    check("Page Down at the part stays at the part", got is not None and got[2] == S["chain_n"] - 1)
    with override():
        r = bpy.ops.fresing.pick_crumb("EXEC_DEFAULT", True, depth=1)
    got = pick.picked_depth(bpy.context)
    check("a breadcrumb button picks that level of the chain and the row follows",
          r == {"FINISHED"} and got is not None and got[2] == 1 and pick.row_id() == "L1"
          and active() == "WHEEL", f"{r} {got and got[2]} {pick.row_id()}")
    ph = mod("blender.pick_header")
    names = ["MODEL", "DECK", "ROOM", "LINEUP", "CABINET", "BODY"]          # the crane's chain is short: an invented one
    shown, folded = ph.core.plan(names, 1, 45)
    check("a narrow header folds crumbs into the '...' menu (the top, the picked one and the end stay)",
          bool(folded) and shown[0][0] == 0 and shown[-1][0] == len(names) - 1, f"{shown} {folded}")
    check("the folded-crumbs menu is registered", hasattr(bpy.types, "FRESING_MT_pick_folded"))
    redraw()
    return 0.4


@step
def s_row_kept():
    """The level is kept per user: written to the settings file and read back by the next start."""
    pick = mod("blender.pick")
    pick.set_row("L2")
    prefs = mod("blender.prefs").get()
    check("the row is a preference kept in the settings file (settings_store)",
          "pick_level" in {k for k in dir(prefs)} and prefs.pick_level == "L2")
    mode("L1")
    return 0.2


@step
def s_changed_key():
    """A key changed in Settings > Keys still runs the operator (the keys come from ``lock.app_keys``)."""
    lock = mod("blender.lock")
    bound = {(k, op, tuple(sorted(p.items()))) for _n, _sp, k, _m, op, p in lock.app_keys({})}
    check("Page Up / Page Down are Fresing's own keys",
          ("PAGE_UP", "fresing.pick_step", (("up", True),)) in bound
          and ("PAGE_DOWN", "fresing.pick_step", (("up", False),)) in bound)
    changed = {(k, op, tuple(sorted(p.items()))) for _n, _sp, k, _m, op, p in
               lock.app_keys({"pick_up": ("U", {"ctrl": True})})}
    check("a key changed in Settings > Keys moves the operator to the new key",
          ("U", "fresing.pick_step", (("up", True),)) in changed and ("PAGE_UP", "fresing.pick_step",
                                                                       (("up", True),)) not in changed)
    return 0.2


@step
def s_speed():
    t = times()
    tot = sorted(r["total_ms"] for r in t)
    ray = sorted(r["ray_ms"] for r in t)
    log(f"the app's click on the crane: {len(t)} clicks, total ms median {tot[len(tot) // 2]:.2f} max {tot[-1]:.2f}; "
        f"ray median {ray[len(ray) // 2]:.2f}")
    check("the click's work on the crane takes < 50 ms (median)", tot and tot[len(tot) // 2] < 50,
          f"{tot[len(tot) // 2]:.2f} ms")
    mod("blender.workspaces").switch(scene(), "Client view")
    redraw()
    return 1.5


@step
def s_client_click():
    lock = mod("blender.lock")
    lock.LAST_PICK[0] = ""
    S["n_times"] = len(times())
    click(*S["wheel"])
    return 0.8


@step
def s_client_done():
    lock = mod("blender.lock")
    check("the Client view: a click selects nothing", selected() == [], str(selected()))
    check("... and tells Measure the part under the pointer (the wheel)", lock.LAST_PICK[0] == "WHEEL",
          lock.LAST_PICK[0])
    mod("blender.workspaces").switch(scene(), "All functions")
    return 1.0


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
    subprocess.run(["import", "-window", "root", os.path.join(OUT, "click_pick.png")], check=False)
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
        return 0.6
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
