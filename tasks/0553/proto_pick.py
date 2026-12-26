"""Study 0553, point 4: prototypes A–D of "what one click picks", in the real app, measured.

Never part of the app: this script registers its own operators, keys and header row at run time (names
``FRPROTO_*``, ``fresing_proto.*``) and changes nothing in ``fresing_render/``.

    PROTO_MODEL=<model.step> PROTO_OUT=<folder> [PROTO_QUALITY=draft] [PROTO_ONLY=A,B,C,D] \
    BLENDER_USER_RESOURCES=~/fr_user FRESING_NO_WELCOME=1 FRESING_WORKSPACE_START="All functions" \
    xvfb-run -a -s "-screen 0 2560x1440x24" blender -p 0 0 2560 1440 --app-template fresing_render \
        --enable-event-simulate --python tasks/0553/proto_pick.py

The prototypes (one click operator ``fresing_proto.click`` on the left mouse button, ahead of Blender's own select;
what it does depends on the prototype switched on):

A  **Level choice beside the select** – a row in the 3D view's header "Pick: Part · Sub · 1 · 2 · 3 · Top"; a click
   picks that level of the part under the mouse (the front-most part, never one behind). Page Up / Page Down: one
   level up / down from what is selected now (and the choice follows).
B  **Drill down at the same spot** – the first click picks level 1 (today's sub-assembly); each click again within
   4 px on the same part goes one level deeper (… → the part), then back to level 1. A click elsewhere starts again.
C  **Select other** – Alt+click opens a small list at the mouse: the levels of the part under the mouse (top … part)
   and, below, the parts behind it on the ray (front to back). A row picks it.
D  **Part first, a key for the parent** – a click picks the part; Ctrl+click (or Page Up) picks the parent of what
   is selected, one level each time; a breadcrumb of the chain in the header shows where you are, each crumb a button.

For every click the script writes a row (prototype, action, picked level, objects selected, the time of the
prototype's own work in ms, split into ray / chain / select) to <out>/proto.json, with screenshots in <out>/shots/.
"""

import json
import os
import subprocess
import sys
import time
import traceback

import bpy
from bpy_extras import view3d_utils
from mathutils import Vector

MODEL = os.environ["PROTO_MODEL"]
OUT = os.environ.get("PROTO_OUT", os.path.expanduser("~/proto0553"))
QUALITY = os.environ.get("PROTO_QUALITY", "normal")
ONLY = [p.strip() for p in os.environ.get("PROTO_ONLY", "A,B,C,D,S").split(",") if p.strip()]
MIN_LEVEL = int(os.environ.get("PROTO_MINLEVEL", "3"))
os.makedirs(os.path.join(OUT, "shots"), exist_ok=True)
LOG = open(os.path.join(OUT, "proto.log"), "w")
ROWS = []
STATE = {}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[PROTO]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    import importlib
    return importlib.import_module(pkg() + "." + name)


def ui():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name, crop=None):
    path = os.path.join(OUT, "shots", name + ".png")
    try:
        with override():
            bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
    except Exception as e:                         # noqa: BLE001
        log("redraw failed", e)
    subprocess.run(["import", "-window", "root", path], check=False)
    if crop:                                     # (w, h, x, y) in screen pixels, top-left origin: a 100 % crop
        w, h, x, y = crop
        subprocess.run(["convert", path, "-crop", f"{w}x{h}+{x}+{y}", "+repage",
                        os.path.join(OUT, "shots", name + "_crop.png")], check=False)


def ev(t, v, x, y, **kw):
    bpy.context.window_manager.windows[0].event_simulate(type=t, value=v, x=x, y=y, **kw)


def click(x, y, **mods):
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev("LEFTMOUSE", "PRESS", x, y, **mods)
    ev("LEFTMOUSE", "RELEASE", x, y, **mods)


def key(k, x, y, **mods):
    ev("MOUSEMOVE", "NOTHING", x, y)
    ev(k, "PRESS", x, y, **mods)
    ev(k, "RELEASE", x, y, **mods)


# =================================================================================================================
# The pick rule in one place (what a build task would put in logic.py)
# =================================================================================================================

LEVELS = [("PART", "Part", "The part under the mouse"),
          ("SUB", "Sub", "The sub-assembly the part is in (its nearest parent)"),
          ("L1", "1", "Level 1: the sub-assembly right under the model (what a click picks today)"),
          ("L2", "2", "Level 2: one level deeper"),
          ("L3", "3", "Level 3: two levels deeper"),
          ("TOP", "Top", "The whole model")]


def chain(ob):
    """The CAD chain of ``ob`` as the pick sees it: [level 1, level 2, …, ob] – the top (and the single-child wrapper
    assemblies above it, ``logic.top_level``) left out, as today's rule does. Also returns the top."""
    build, logic = mod("blender.build"), mod("blender.logic")
    tree = logic.cached_tree(bpy.context.scene)
    up = []
    node = ob
    while node is not None:
        up.append(node)
        node = build.logical_parent(node)
    root = up[-1]
    top = logic.top_level(root, tree)
    out = []
    for node in up:
        if node == top:
            break
        out.append(node)
    out.reverse()
    return out, top


def node_for(ob, level):
    """The object a click on part ``ob`` picks at ``level`` (an item of LEVELS)."""
    ch, top = chain(ob)
    if not ch:
        return ob
    if level == "PART":
        return ob
    if level == "SUB":
        return ch[-2] if len(ch) >= 2 else ch[-1]
    if level == "TOP":
        return top
    n = int(level[1:])
    return ch[min(n, len(ch)) - 1]


def level_of(ob, node):
    """The LEVELS key that names ``node`` on ``ob``'s chain ("L2" …, "PART", "TOP")."""
    ch, top = chain(ob)
    if node == ob:
        return "PART"
    if node == top:
        return "TOP"
    for i, n in enumerate(ch):
        if n == node:
            return f"L{i + 1}"
    return "?"


def members(node):
    logic = mod("blender.logic")
    tree = logic.cached_tree(bpy.context.scene)
    return [node] + tree.descendants(node)


def select_node(context, node, active, times):
    """Select ``node`` and everything below it, ``active`` (the clicked part) stays active. The app's own click
    handler is told to leave it (``handlers.ignore_next``)."""
    t = time.perf_counter()
    objs = members(node)
    times["chain_ms"] = times.get("chain_ms", 0) + (time.perf_counter() - t) * 1000
    t = time.perf_counter()
    h = mod("blender.handlers")
    for o in context.selected_objects:
        o.select_set(False)
    n = 0
    for o in objs:
        if not o.hide_select and o.visible_get():
            o.select_set(True)
            n += 1
    if (active.name, True) != h._LAST["key"]:
        h.ignore_next(active)
    context.view_layer.objects.active = active
    times["select_ms"] = (time.perf_counter() - t) * 1000
    STATE["picked"] = (active.name, node.name)
    return n


def front_part(context, event, times):
    """The front-most part under the mouse – the app's own ray (``hover.cast``: box index, welds and stickers looked
    through) – never one behind it."""
    t = time.perf_counter()
    hover = mod("blender.hover")
    hit = hover.pick(context, event)
    times["ray_ms"] = (time.perf_counter() - t) * 1000
    return hit[0] if hit else None


def parts_behind(context, event, n=8):
    """The parts along the ray, front to back (for C)."""
    hover = mod("blender.hover")
    ray = hover._region_ray(context, event)
    if ray is None:
        return []
    dg = context.evaluated_depsgraph_get()
    o, d = Vector(ray[1]), Vector(ray[2]).normalized()
    out, seen = [], set()
    for _ in range(64):
        ob, idx, loc, _nrm = hover.cast(context.scene, dg, o, d)
        if ob is None or loc is None:
            break
        if idx >= 0 and ob.name not in seen:
            seen.add(ob.name)
            out.append(ob)
            if len(out) >= n:
                break
        o = Vector(loc) + d * 1e-4
    return out


def label(ob):
    return ob.get("fr_name", ob.name)


# =================================================================================================================
# The prototypes
# =================================================================================================================

def wm():
    return bpy.context.window_manager


class FRPROTO_OT_click(bpy.types.Operator):
    bl_idname = "fresing_proto.click"
    bl_label = "Pick (prototype)"
    bl_options = {"REGISTER"}

    parent: bpy.props.BoolProperty(default=False)        # D: Ctrl+click = the parent of what is selected

    def invoke(self, context, event):
        proto = wm().fr_proto
        if proto not in ("A", "B", "D"):
            return {"PASS_THROUGH"}
        t0 = time.perf_counter()
        times = {}
        ob = front_part(context, event, times)
        if ob is None:
            return {"PASS_THROUGH"}                      # empty space: Blender's own (deselect, box select)
        if proto == "A":
            node = node_for(ob, wm().fr_pick_level)
        elif proto == "B":
            last = STATE.get("b_last")
            near = last and abs(last[0] - event.mouse_x) <= 4 and abs(last[1] - event.mouse_y) <= 4
            ch, _top = chain(ob)
            if near and last[2] == ob.name:
                depth = last[3] + 1
                if depth > len(ch):
                    depth = 1                            # past the part: back to level 1 (Navisworks-like)
            else:
                depth = 1
            STATE["b_last"] = (event.mouse_x, event.mouse_y, ob.name, depth)
            node = ch[depth - 1] if ch else ob
        else:  # D
            if self.parent and context.view_layer.objects.active is not None and STATE.get("picked"):
                act = context.view_layer.objects.active
                cur = bpy.data.objects.get(STATE["picked"][1]) or act
                ch, top = chain(act)
                node = cur
                if cur in ch:
                    i = ch.index(cur)
                    node = ch[i - 1] if i > 0 else top
                ob = act
            else:
                node = ob
        n = select_node(context, node, ob, times)
        times["total_ms"] = (time.perf_counter() - t0) * 1000
        STATE["last_click"] = dict(times, proto=proto, level=level_of(ob, node), node=label(node), part=label(ob),
                                   selected=n)
        for a in context.screen.areas:
            if a.type == "VIEW_3D":
                a.tag_redraw()
        return {"FINISHED"}


class FRPROTO_OT_level_step(bpy.types.Operator):
    """A / D: one level up or down from what is selected now"""
    bl_idname = "fresing_proto.level_step"
    bl_label = "Level up / down (prototype)"
    up: bpy.props.BoolProperty(default=True)

    def execute(self, context):
        t0 = time.perf_counter()
        act = context.view_layer.objects.active
        if act is None or act.get("fr_kind") != "part":
            return {"CANCELLED"}
        ch, top = chain(act)
        order = ch + [top]                                # level 1 … part, then top
        cur = bpy.data.objects.get(STATE.get("picked", ("", ""))[1]) or act
        # the line from the part up: part, …, level 1, top
        line = list(reversed(ch)) + [top]
        i = line.index(cur) if cur in line else 0
        i = min(i + 1, len(line) - 1) if self.up else max(i - 1, 0)
        node = line[i]
        times = {}
        n = select_node(context, node, act, times)
        lev = level_of(act, node)
        if wm().fr_proto == "A" and lev in {k for k, _n, _d in LEVELS}:
            wm()["fr_pick_level_quiet"] = 1
            wm().fr_pick_level = lev
        times["total_ms"] = (time.perf_counter() - t0) * 1000
        STATE["last_click"] = dict(times, proto=wm().fr_proto, level=lev, node=label(node), part=label(act), selected=n)
        _ = order
        return {"FINISHED"}


class FRPROTO_OT_pick_node(bpy.types.Operator):
    """C / D: pick this level (or this part behind)"""
    bl_idname = "fresing_proto.pick_node"
    bl_label = "Pick this"
    node: bpy.props.StringProperty()
    part: bpy.props.StringProperty()

    def execute(self, context):
        t0 = time.perf_counter()
        node = bpy.data.objects.get(self.node)
        part = bpy.data.objects.get(self.part) or node
        if node is None:
            return {"CANCELLED"}
        times = {}
        n = select_node(context, node, part, times)
        times["total_ms"] = (time.perf_counter() - t0) * 1000
        STATE["last_click"] = dict(times, proto=wm().fr_proto, level=level_of(part, node), node=label(node),
                                   part=label(part), selected=n)
        return {"FINISHED"}


class FRPROTO_OT_swallow(bpy.types.Operator):
    """C: the Alt+press does nothing (Blender's own Select Menu would open); the list opens on the release"""
    bl_idname = "fresing_proto.swallow"
    bl_label = "(prototype)"

    def invoke(self, context, event):
        return {"FINISHED"} if wm().fr_proto == "C" else {"PASS_THROUGH"}


class FRPROTO_OT_select_other(bpy.types.Operator):
    """C: the levels of the part under the mouse, and the parts behind it"""
    bl_idname = "fresing_proto.select_other"
    bl_label = "Select other (prototype)"

    def invoke(self, context, event):
        if wm().fr_proto != "C":
            return {"PASS_THROUGH"}
        t0 = time.perf_counter()
        hits = parts_behind(context, event)
        if not hits:
            return {"PASS_THROUGH"}
        front = hits[0]
        ch, top = chain(front)
        tree = mod("blender.logic").cached_tree(context.scene)
        below = {n.name: len(tree.descendants(n)) for n in ch[:-1]}     # the top: "the whole model", not counted
        STATE["c_list"] = {"front": front.name, "levels": [top.name] + [n.name for n in ch],
                           "behind": [h.name for h in hits[1:]], "below": below}
        STATE["c_ms"] = (time.perf_counter() - t0) * 1000
        return context.window_manager.invoke_popup(self, width=440)

    def draw(self, context):
        _draw_other(self, context)

    def execute(self, context):
        return {"FINISHED"}


def _draw_other(self, context):
    d = STATE.get("c_list") or {}
    lay = self.layout.column(align=True)
    front = d.get("front", "")
    lay.label(text="Pick a level of what is under the mouse", icon="RESTRICT_SELECT_OFF")
    levels = d.get("levels", [])
    for i, name in enumerate(levels):
        ob = bpy.data.objects.get(name)
        if ob is None:
            continue
        n = d.get("below", {}).get(name, 0)
        txt = ("    " * i) + label(ob) + ("   (the whole model)" if i == 0 else f"   ({n} below)" if n else "")
        op = lay.operator("fresing_proto.pick_node", text=txt,
                          icon="OUTLINER_OB_EMPTY" if ob.get("fr_kind") == "assembly" else "MESH_DATA")
        op.node, op.part = name, front
    if d.get("behind"):
        lay.separator()
        lay.label(text="Behind it (front to back)")
        for name in d["behind"]:
            ob = bpy.data.objects.get(name)
            if ob is None:
                continue
            op = lay.operator("fresing_proto.pick_node", text=label(ob), icon="MESH_DATA")
            op.node, op.part = name, name


def _level_update(self, context):
    if self.get("fr_pick_level_quiet"):
        self["fr_pick_level_quiet"] = 0
        return


def _draw_header(self, context):
    proto = getattr(context.window_manager, "fr_proto", "")
    if proto == "A":
        row = self.layout.row(align=True)
        row.label(text="Pick:")
        row.prop(context.window_manager, "fr_pick_level", expand=True)
    if proto in ("A", "D", "B", "C"):
        act = context.view_layer.objects.active
        if act is not None and act.get("fr_kind") == "part":
            ch, top = chain(act)
            picked = STATE.get("picked", ("", ""))[1]
            row = self.layout.row(align=True)
            for i, n in enumerate([top] + ch):
                if i:
                    row.label(text="›")
                op = row.operator("fresing_proto.pick_node", text=label(n), depress=(n.name == picked),
                                  emboss=(n.name == picked))
                op.node, op.part = n.name, act.name


CLASSES = (FRPROTO_OT_click, FRPROTO_OT_level_step, FRPROTO_OT_pick_node, FRPROTO_OT_select_other,
           FRPROTO_OT_swallow)
KEYMAPS = []


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.WindowManager.fr_proto = bpy.props.StringProperty(default="")
    bpy.types.WindowManager.fr_pick_level = bpy.props.EnumProperty(items=LEVELS, default="L1", name="Pick",
                                                                   update=_level_update)
    bpy.types.VIEW3D_HT_header.append(_draw_header)
    kc = bpy.context.window_manager.keyconfigs.addon
    names = [("3D View", False)]
    for km in bpy.context.window_manager.keyconfigs.default.keymaps:
        if km.name.startswith("3D View Tool: ") and ("Select" in km.name or "Tweak" in km.name):
            names.append((km.name, True))
    for name, tool in names:
        km = kc.keymaps.new(name=name, space_type="VIEW_3D", region_type="WINDOW", tool=tool)
        KEYMAPS.append((km, km.keymap_items.new("fresing_proto.click", "LEFTMOUSE", "PRESS", head=True)))
        k = km.keymap_items.new("fresing_proto.click", "LEFTMOUSE", "PRESS", ctrl=True, head=True)
        k.properties.parent = True
        KEYMAPS.append((km, k))
        # the list is worked out on the press and opened a moment later (opened at once, the release landed on its
        # first row and picked it; a handled press gets no CLICK from Blender)
        KEYMAPS.append((km, km.keymap_items.new("fresing_proto.select_other", "LEFTMOUSE", "PRESS", alt=True,
                                                head=True)))
        k = km.keymap_items.new("fresing_proto.level_step", "PAGE_UP", "PRESS", head=True)
        k.properties.up = True
        KEYMAPS.append((km, k))
        k = km.keymap_items.new("fresing_proto.level_step", "PAGE_DOWN", "PRESS", head=True)
        k.properties.up = False
        KEYMAPS.append((km, k))
    log("keymaps", [n for n, _t in names])


# =================================================================================================================
# The measured run
# =================================================================================================================

def chain_of_name(name):
    ob = bpy.data.objects.get(name)
    ch, top = chain(ob)
    return [label(top)] + [label(n) for n in ch]


def ray_parts(x, y, n=4):
    win, area, region = ui()
    co = (x - region.x, y - region.y)
    org = view3d_utils.region_2d_to_origin_3d(region, region.data, co)
    d = view3d_utils.region_2d_to_vector_3d(region, region.data, co)
    dg = bpy.context.evaluated_depsgraph_get()
    hover = mod("blender.hover")
    out, seen, o = [], set(), org
    for _ in range(64):
        ob, idx, loc, _nrm = hover.cast(bpy.context.scene, dg, o, d)
        if ob is None or loc is None:
            break
        if idx >= 0 and ob.name not in seen:
            seen.add(ob.name)
            out.append(ob)
            if len(out) >= n:
                break
        o = Vector(loc) + d * 1e-4
    return out


def record(proto, action, extra=None):
    act = bpy.context.view_layer.objects.active
    lc = STATE.pop("last_click", None) or {}
    row = {"proto": proto, "action": action, "active": label(act) if act else None,
           "selected": len(bpy.context.selected_objects), **lc, **(extra or {})}
    ROWS.append(row)
    log(json.dumps(row))


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_splash():
    win = bpy.context.window_manager.windows[0]
    ev("MOUSEMOVE", "NOTHING", win.width // 2, win.height // 2)
    ev("ESC", "PRESS", win.width // 2, win.height // 2)
    ev("ESC", "RELEASE", win.width // 2, win.height // 2)
    return 1.0


@step
def s_import():
    STATE["t0"] = time.time()
    with override():
        bpy.ops.fresing.import_step(filepath=MODEL, quality=QUALITY)
    return 1.0


@step
def s_wait():
    if bpy.context.scene.fresing.model_count == 0:
        return "wait"
    log(f"imported in {time.time() - STATE['t0']:.0f} s, {len(bpy.context.scene.objects)} objects")
    return 2.0


@step
def s_view():
    bpy.context.preferences.system.use_region_overlap = False
    if os.environ.get("PROTO_GREY", "1") == "1":     # pictures only: one grey for every part, so the orange shows
        for a in bpy.context.window_manager.windows[0].screen.areas:
            if a.type == "VIEW_3D":
                a.spaces[0].shading.color_type = "SINGLE"
                a.spaces[0].shading.single_color = (0.75, 0.75, 0.75)
    with override():
        for o in bpy.context.selected_objects:
            o.select_set(False)
        bpy.ops.view3d.view_axis(type="FRONT")
        bpy.ops.view3d.view_orbit(angle=0.6, type="ORBITRIGHT")
        bpy.ops.view3d.view_orbit(angle=0.35, type="ORBITUP")
        parts = [o for o in bpy.context.scene.objects if o.get("fr_kind") == "part" and o.visible_get()]
        for o in parts:
            o.select_set(True)
        bpy.ops.view3d.view_selected()
        for o in parts:
            o.select_set(False)
        bpy.context.view_layer.objects.active = None
    register()
    t = time.perf_counter()
    mod("blender.logic").cached_tree(bpy.context.scene)
    STATE["tree_ms"] = (time.perf_counter() - t) * 1000
    log(f"part tree made in {STATE['tree_ms']:.0f} ms")
    with override():
        mod("blender.hover").box_index(bpy.context.scene, bpy.context.evaluated_depsgraph_get(), build_now=True)
    return 2.0


@step
def s_target():
    win, area, region = ui()
    best = None
    for gy in range(8, 28):
        for gx in range(8, 48):
            x = region.x + int(region.width * gx / 56)
            y = region.y + int(region.height * gy / 36)
            parts = ray_parts(x, y, n=3)
            if len(parts) < 2:
                continue
            ch, _top = chain(parts[0])
            score = (len(ch), -abs(gx - 28) - abs(gy - 18))
            if len(ch) >= MIN_LEVEL and (best is None or score > best[0]):
                best = (score, x, y, parts[0].name, parts[1].name)
    if best is None:
        raise RuntimeError("no deep part with a part behind it")
    STATE["tx"], STATE["ty"] = best[1], best[2]
    STATE["target_obj"] = best[3]
    STATE["target"] = {"x": best[1], "y": best[2], "front": label(bpy.data.objects[best[3]]),
                       "behind": label(bpy.data.objects[best[4]]), "chain": chain_of_name(best[3])}
    log("target", STATE["target"])
    # the plan: (prototype, action, fn)
    x, y = STATE["tx"], STATE["ty"]
    plan = []
    if "A" in ONLY:
        for lev in ("PART", "SUB", "L1", "L2", "L3", "TOP"):
            plan.append(("A", f"level {lev}, click", lambda lev=lev: (setattr(wm(), "fr_pick_level", lev),
                                                                      click(x, y))))
        plan.append(("A", "level L2, click", lambda: (setattr(wm(), "fr_pick_level", "L2"), click(x, y))))
        plan.append(("A", "shot", lambda: None))
        plan.append(("A", "Page Down", lambda: key("PAGE_DOWN", x + 40, y)))
        plan.append(("A", "Page Down", lambda: key("PAGE_DOWN", x + 40, y)))
        plan.append(("A", "Page Up", lambda: key("PAGE_UP", x + 40, y)))
    if "S" in ONLY:
        for lev in ("L2", "L1", "TOP"):
            plan.append(("S", f"speed {lev}", lambda lev=lev: _speed(lev)))
    if "B" in ONLY:
        plan.append(("B", "reset", lambda: None))
        for k in range(len(STATE["target"]["chain"])):
            plan.append(("B", f"click {k + 1} at the same spot", lambda: click(x, y)))
        plan.append(("B", "click 2 px beside", lambda: click(x + 2, y + 1)))
        plan.append(("B", "click elsewhere", lambda: click(x + 160, y - 60)))
        plan.append(("B", "back to the spot", lambda: click(x, y)))
    if "C" in ONLY:
        plan.append(("C", "reset", lambda: None))
        plan.append(("C", "Alt+click (list opens)", lambda: click(x, y, alt=True)))
        plan.append(("C", "shot", lambda: None))
        plan.append(("C", "Esc", lambda: key("ESC", x, y)))
        plan.append(("C", "a row picked: level 2 (the row's own call)", lambda: _pick_row(2)))
        plan.append(("C", "a row picked: the part behind (the row's own call)", lambda: _pick_row(-1)))
    if "D" in ONLY:
        plan.append(("D", "reset", lambda: None))
        plan.append(("D", "click", lambda: click(x, y)))
        for k in range(len(STATE["target"]["chain"]) - 1):
            plan.append(("D", f"Ctrl+click {k + 1}", lambda: click(x, y, ctrl=True)))
        plan.append(("D", "shot", lambda: None))
        plan.append(("D", "click again (same spot)", lambda: click(x, y)))
    STATE["plan"], STATE["pi"] = plan, 0
    return 0.5


def _speed(level):
    """The same selection two ways: one object at a time (today's handler, the prototypes) and Blender's own
    ``object.select_grouped(CHILDREN_RECURSIVE)`` from the node (the CAD tree is Blender's parent tree)."""
    part = bpy.data.objects[STATE["target_obj"]]
    node = node_for(part, level)
    times = {}
    with override():
        bpy.ops.object.select_all(action="DESELECT")
        n_loop = select_node(bpy.context, node, part, times)
        loop_ms = times["select_ms"]
        names_loop = {o.name for o in bpy.context.selected_objects}
        t = time.perf_counter()
        bpy.ops.object.select_all(action="DESELECT")
        node.select_set(True)
        bpy.context.view_layer.objects.active = node
        bpy.ops.object.select_grouped(type="CHILDREN_RECURSIVE", extend=True)
        mod("blender.handlers").ignore_next(part)
        bpy.context.view_layer.objects.active = part
        fast_ms = (time.perf_counter() - t) * 1000
        names_fast = {o.name for o in bpy.context.selected_objects}
    STATE["last_click"] = {"level": level, "node": label(node), "selected": n_loop, "loop_select_ms": round(loop_ms, 1),
                           "grouped_select_ms": round(fast_ms, 1), "grouped_selected": len(names_fast),
                           "only_in_loop": len(names_loop - names_fast), "only_in_grouped": len(names_fast - names_loop)}


def _pick_row(i):
    d = STATE.get("c_list") or {}
    if i == -1:
        name = (d.get("behind") or [None])[0]
        part = name
    else:
        name = d["levels"][min(i, len(d["levels"]) - 1)]
        part = d["front"]
    if name:
        with override():
            bpy.ops.fresing_proto.pick_node(node=name, part=part)


def header_crop():
    win, area, region = ui()
    hdr = next((r for r in area.regions if r.type == "HEADER"), None)
    if hdr is None:
        return None
    top = win.height - (hdr.y + hdr.height)
    return (min(2560, area.width), hdr.height + 4, area.x, max(0, top - 2))


@step
def s_run():
    plan = STATE["plan"]
    pend = STATE.pop("pending", None)
    if pend:
        proto, action = pend
        record(proto, action, {"c_ms": round(STATE.pop("c_ms", 0), 2)} if proto == "C" and "Alt" in action else None)
    if STATE["pi"] >= len(plan):
        return None
    proto, action, fn = plan[STATE["pi"]]
    STATE["pi"] += 1
    if wm().fr_proto != proto:
        wm().fr_proto = proto
    if action == "reset":
        STATE.pop("b_last", None)
        STATE.pop("picked", None)
        with override():
            for o in bpy.context.selected_objects:
                o.select_set(False)
            bpy.context.view_layer.objects.active = None
        return 0.5
    if action == "shot":
        for a in bpy.context.window_manager.windows[0].screen.areas:
            a.tag_redraw()
        win = bpy.context.window_manager.windows[0]
        if proto == "C":
            x, y = STATE["tx"], STATE["ty"]
            crop = (760, 560, max(0, x - 380), max(0, win.height - y - 300))
        else:
            crop = header_crop()
        shot(f"proto_{proto}", crop)
        return 0.5
    fn()
    STATE["pending"] = (proto, action)
    return 1.0


@step
def s_runner():
    r = s_run()
    if r is None:
        return 0.2
    STATE["_repeat"] = True
    return r


@step
def s_finish():
    json.dump({"model": os.path.basename(MODEL), "objects": len(bpy.context.scene.objects),
               "tree_ms": STATE.get("tree_ms"), "target": STATE.get("target"), "rows": ROWS},
              open(os.path.join(OUT, "proto.json"), "w"), indent=1)
    log("done", len(ROWS), "rows")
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
        STATE.pop("_repeat", None)
        if fn.__name__ in ("s_target",):
            _i[0] = len(STEPS) - 1
            return 0.5
        r = 0.5
    if r == "wait":
        return 1.0
    if STATE.pop("_repeat", False):
        return r
    _i[0] += 1
    return r


sys.stdout.flush()
bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
