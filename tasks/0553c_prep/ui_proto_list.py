"""Prep 0553c: the Alt+click "Pick from list" PROTOTYPE in the real app (branch ``prep/0553c-pick-from-list``).

On the test crane (draft), simulated events: Alt+click a spot with parts behind -> the list opens (levels + parts
behind); the pointer resting on a level row shows its parts (0476a's ``part_show``, kind "pick"), on a part behind
shows that part; a click on the part behind selects it alone (active); Alt+click + Esc closes and keeps the selection;
Alt+click + a click outside closes; Alt+click + a click on level 1 selects that level; a plain click right after keeps
the app's ray index (no rebuild). Pictures of the list in <out>/.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/pl FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \\
    xvfb-run -a -s "-screen 0 1800x1300x24" blender -p 0 0 1800 1300 --app-template fresing_render \\
        --enable-event-simulate --python tasks/0553c_prep/ui_proto_list.py
"""

import importlib
import math
import os
import subprocess
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Euler, Vector

OUT = os.environ.get("UITEST_OUT", os.path.expanduser("~/proto0553c"))
MODEL = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "ui_proto_list.log"), "w")
RESULTS, S, STEPS = [], {}, []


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


def selected():
    return sorted(o.name for o in bpy.context.selected_objects)


def active():
    a = bpy.context.view_layer.objects.active
    return a.name if a is not None else None


def redraw():
    for a in win0().screen.areas:
        a.tag_redraw()


def ray_parts(x, y):
    pl = mod("blender.pick_list")
    _win, _area, region = view()
    co = (x - region.x, y - region.y)
    o = view3d_utils.region_2d_to_origin_3d(region, region.data, co)
    d = view3d_utils.region_2d_to_vector_3d(region, region.data, co).normalized()
    return [ob.name for _t, ob in pl.along_ray(scene(), bpy.context.evaluated_depsgraph_get(), o, d)]


def row_xy(kind, depth=None):
    """Window pixels of the middle of the first row of ``kind`` (and ``depth``)."""
    pl = mod("blender.pick_list")
    _win, _area, region = view()
    b = pl.box_for(region)
    for i, r in enumerate(pl._S["rows"]):
        if r.kind == kind and (depth is None or r.depth == depth):
            return int(region.x + b.x + b.w * 0.4), int(region.y + b.tops[i] - b.heights[i] / 2), i
    return None


def shot(name):
    subprocess.run(["import", "-window", "root", os.path.join(OUT, name + ".png")], check=False)


@step
def s_splash():
    S["overlap"] = bpy.context.preferences.system.use_region_overlap
    bpy.context.preferences.system.use_region_overlap = False
    key("ESC")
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
    return 1.0


@step
def s_focus():
    _win, _area, region = view()
    click(region.x + region.width // 2, region.y + region.height - 6)
    return 0.6


@step
def s_find():
    _win, _area, region = view()
    best = None
    for y in range(region.y + 40, region.y + region.height - 40, 8):
        for x in range(region.x + 40, region.x + region.width - 300, 8):
            r = ray_parts(x, y)
            if len(r) < 3:
                continue
            logic = mod("blender.logic")
            deep = len(logic.chain_of(bpy.data.objects[r[0]], logic.cached_tree(scene())))
            score = (deep >= 3, len(r))
            if best is None or score > best[2]:
                best = ((x, y), r, score)
    check("a pixel with two or more parts behind the front one", best is not None, str(best))
    S["spot"], S["ray"] = best[0], best[1]
    log("spot", best)
    return 0.3


@step
def s_alt_click():
    S["sel0"] = selected()
    click(*S["spot"], alt=True)
    return 0.8


@step
def s_open():
    pl = mod("blender.pick_list")
    rows = pl._S["rows"]
    check("Alt+click opens the list", pl._S["on"], str(len(rows)))
    lv = [r.text for r in rows if r.kind == "level"]
    bh = [r.text for r in rows if r.kind == "behind"]
    log("levels", lv, "behind", bh)
    check("the levels run from the whole model down to the part under the pointer", len(lv) >= 2 and rows[1].note
          == "the whole model" and pl._S["part"] == S["ray"][0], f"{lv} part {pl._S['part']}")
    check("the parts behind are listed front to back", pl._S["behind"][:2] == S["ray"][1:3],
          f"{pl._S['behind']} vs {S['ray']}")
    check("the selection did not change on opening", selected() == S["sel0"])
    shot("list_open")
    lv1 = row_xy("level", 1)
    S["lv1"] = lv1
    move(*lv1[:2])
    return 1.0


@step
def s_hover_level():
    ps = mod("blender.part_show")
    act = ps.active()
    log("shown", act, ps.label_text())
    check("resting on level 1 shows its parts (0476a's piece, kind pick)", act.get("kind") == "pick"
          and len(act["main"]) >= 1, act.get("text"))
    check("... and selects nothing", selected() == S["sel0"])
    shot("list_hover_level1")
    bh = row_xy("behind")
    S["bh"] = bh
    move(*bh[:2])
    return 1.0


@step
def s_hover_behind():
    ps = mod("blender.part_show")
    pl = mod("blender.pick_list")
    act = ps.active()
    check("resting on a part behind shows that part", act.get("kind") == "pick" and len(act["main"]) == 1, act.get("text"))
    shot("list_hover_behind")
    S["behind_name"] = pl._S["behind"][0]
    click(*S["bh"][:2])
    return 0.6


@step
def s_picked_behind():
    pl = mod("blender.pick_list")
    check("a click on the part behind selects it alone, active", selected() == [S["behind_name"]]
          and active() == S["behind_name"], f"{selected()} {active()}")
    check("the list is closed and its picture gone", not pl._S["on"] and not mod("blender.part_show").active()["kind"])
    S["sel1"] = selected()
    click(*S["spot"], alt=True)
    return 0.6


@step
def s_esc():
    check("Alt+click again opens it", mod("blender.pick_list")._S["on"])
    key("ESC")
    return 0.5


@step
def s_esc_done():
    check("Esc closes it, the selection stays", not mod("blender.pick_list")._S["on"] and selected() == S["sel1"],
          str(selected()))
    click(*S["spot"], alt=True)
    return 0.6


@step
def s_outside():
    _win, _area, region = view()
    click(region.x + 30, region.y + 30)
    return 0.5


@step
def s_outside_done():
    check("a click outside closes it and changes nothing", not mod("blender.pick_list")._S["on"]
          and selected() == S["sel1"], str(selected()))
    click(*S["spot"], alt=True)
    return 0.6


@step
def s_pick_level():
    lv1 = row_xy("level", 1)
    pl = mod("blender.pick_list")
    S["node1"] = pl._S["chain"][1]
    S["front"] = pl._S["part"]
    click(*lv1[:2])
    return 0.6


@step
def s_level_done():
    logic = mod("blender.logic")
    node = bpy.data.objects.get(S["node1"])
    want = sorted(o.name for o in [node] + logic.cached_tree(scene()).descendants(node)
                  if o.visible_get() and not o.hide_select)
    check("a click on level 1 selects that level, the part under the pointer active",
          selected() == want and active() == S["front"], f"{S['node1']}: {len(selected())} of {len(want)}, {active()}")
    S["builds"] = mod("blender.hover")._B["builds"]
    click(*S["spot"])
    return 0.6


@step
def s_plain_after():
    hov = mod("blender.hover")
    check("a plain click right after does not make the ray index again", hov._B["builds"] == S["builds"],
          f"builds {S['builds']} -> {hov._B['builds']}, kept {hov._B.get('kept')}")
    t = [x for x in mod("blender.pick_list").TIMES if x.get("what") == "open"]
    log("opens (ms):", [(round(x["ray_ms"], 2), round(x["rows_ms"], 2), round(x["depsgraph_ms"], 2)) for x in t])
    return 0.3


@step
def s_finish():
    bpy.context.preferences.system.use_region_overlap = S.get("overlap", True)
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
