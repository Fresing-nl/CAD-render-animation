import bpy, time
import gpu, blf
from gpu_extras.batch import batch_for_shader
P = sys.modules.setdefault("proto0601", type(sys)("proto0601"))
P.LOG = []; P.ST = {"drag": None, "ghost": None, "dropped": [], "cost": [], "upd": []}
P.THINGS = [("POSE", "Boom up"), ("POSE", "Boom down"), ("XVIEW", "Take apart"), ("CAMERA", "Front"), ("LEAD", "Lift")]
AB = mod("blender.anim_bars")

def win_index(win):
    return list(bpy.context.window_manager.windows).index(win)

def under(win, x, y):
    for area in win.screen.areas:
        if area.x <= x < area.x + area.width and area.y <= y < area.y + area.height:
            for r in area.regions:
                if r.type == "WINDOW" and r.x <= x < r.x + r.width and r.y <= y < r.y + r.height:
                    return area, r
            return area, None
    return None, None

def tl_redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if AB.is_timeline(a):
                a.tag_redraw()

class PROTO_OT_drag(bpy.types.Operator):
    """Prototype: drag a thing onto the time line"""
    bl_idname = "proto.drag"; bl_label = "Drag onto the time line"; bl_options = {"REGISTER", "UNDO"}
    thing: bpy.props.IntProperty()
    def invoke(self, context, event):
        P.LOG.append(("invoke", time.perf_counter(), event.type, event.value, event.mouse_x, event.mouse_y, win_index(context.window)))
        P.ST["drag"] = self.thing
        for a in context.screen.areas: a.tag_redraw()
        context.window.cursor_modal_set("HAND")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}
    def end(self, context):
        P.ST["drag"] = None; P.ST["ghost"] = None
        context.window.cursor_modal_restore(); tl_redraw()
        for a in context.screen.areas: a.tag_redraw()
    def modal(self, context, event):
        t = time.perf_counter()
        P.LOG.append((event.type, event.value, t, event.mouse_x, event.mouse_y, win_index(context.window)))
        if event.type == "MOUSEMOVE":
            win = context.window
            gx, gy = win.x + event.mouse_x, win.y + event.mouse_y          # on the desktop
            area = region = None
            wins = [win] + [w for w in context.window_manager.windows if w != win] if P.ST.get("own_first", True) else list(context.window_manager.windows)
            for w in wins:                                               # the window the mouse is over
                lx, ly = gx - w.x, gy - w.y
                if 0 <= lx < w.width and 0 <= ly < w.height:
                    area, region = under(w, lx, ly)
                    break
            P.ST["over"] = (win_index(w) if area is not None else None, area.type if area else None)
            if area is not None and AB.is_timeline(area) and region is not None:
                f = region.view2d.region_to_view(lx - region.x, 0)[0]
                P.ST["ghost"] = (area.as_pointer(), f, lx - region.x, event.shift)
            else:
                P.ST["ghost"] = None
            tl_redraw()
            P.ST["cost"].append(time.perf_counter() - t)
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            g = P.ST["ghost"]
            P.ST["dropped"].append((P.THINGS[self.thing], round(g[1]) if g else None))
            self.end(context)
            return {"FINISHED", "PASS_THROUGH"} if g else {"CANCELLED", "PASS_THROUGH"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            P.ST["dropped"].append(("cancel", None)); self.end(context); return {"CANCELLED"}
        if event.type == "LEFTMOUSE" and event.value == "PRESS":      # the release was lost: end, let the press through
            P.ST["dropped"].append(("lost release", None)); self.end(context); return {"CANCELLED", "PASS_THROUGH"}
        return {"RUNNING_MODAL"}

def _start(i, win_ptr):
    def go():
        wm = bpy.context.window_manager
        win = next((w for w in wm.windows if w.as_pointer() == win_ptr), wm.windows[0])
        area = next(a for a in win.screen.areas if a.type == "VIEW_3D")
        with bpy.context.temp_override(window=win, screen=win.screen, area=area):
            bpy.ops.proto.drag("INVOKE_DEFAULT", thing=i)
        return None
    return go

def _grip_get(self):
    return (False,) * 8

def _grip_set(self, values):
    t = time.perf_counter()
    for i, v in enumerate(values):
        if v:
            w = bpy.context.window
            P.ST["upd"].append((i, t, win_index(w) if w else None))
            bpy.app.timers.register(_start(i, w.as_pointer()), first_interval=0.0)
            return

class PROTO_PG(bpy.types.PropertyGroup):
    grip: bpy.props.BoolVectorProperty(size=8, get=_grip_get, set=_grip_set, description="Drag onto the time line")
    index: bpy.props.IntProperty()

class PROTO_PT_things(bpy.types.Panel):
    bl_space_type = "VIEW_3D"; bl_region_type = "TOOLS"; bl_label = "Drag onto the time line (0601 prototype)"
    def draw(self, context):
        col = self.layout.column(align=True)
        pg = context.window_manager.proto0601
        for i, (kind, name) in enumerate(P.THINGS):
            row = col.row(align=True)
            if P.ST["drag"] is None:
                row.prop(pg, "grip", index=i, text="", icon="GRIP", emboss=False)
            else:                                   # while a drag runs: no grip buttons (the pressed one is let go)
                row.label(text="", icon="GRIP" if P.ST["drag"] != i else "FORWARD")
            row.label(text=f"{name}", icon={"POSE": "ARMATURE_DATA", "XVIEW": "MOD_EXPLODE", "CAMERA": "CAMERA_DATA", "LEAD": "DRIVER"}[kind])
            row.operator("proto.plain", text="", icon="PLAY").thing = i

class PROTO_OT_plain(bpy.types.Operator):
    """Prototype: a plain button (fires when?)"""
    bl_idname = "proto.plain"; bl_label = "plain"
    thing: bpy.props.IntProperty()
    def invoke(self, context, event):
        P.LOG.append(("plain-invoke", time.perf_counter(), event.type, event.value)); return {"FINISHED"}

def draw_ghost():
    g = P.ST["ghost"]; ctx = bpy.context
    if g is None or ctx.area is None or ctx.area.as_pointer() != g[0]:
        return
    region = ctx.region; x = g[2]
    kind, name = P.THINGS[P.ST["drag"]] if P.ST["drag"] is not None else ("", "")
    sh = gpu.shader.from_builtin("UNIFORM_COLOR"); gpu.state.blend_set("ALPHA")
    w = 120; y0 = region.height - 22 - 14; y1 = region.height - 22
    batch_for_shader(sh, "TRIS", {"pos": [(x, y0), (x + w, y0), (x + w, y1), (x, y0), (x + w, y1), (x, y1)]}).draw(sh) if False else None
    sh.bind(); sh.uniform_float("color", (0.35, 0.75, 0.35, 0.55))
    batch_for_shader(sh, "TRIS", {"pos": [(x, y0), (x + w, y0), (x + w, y1), (x, y0), (x + w, y1), (x, y1)]}).draw(sh)
    sh.uniform_float("color", (1, 1, 1, 0.9))
    batch_for_shader(sh, "LINES", {"pos": [(x, 0), (x, region.height)]}).draw(sh)
    blf.size(0, 11); blf.color(0, 1, 1, 1, 1); blf.position(0, x + 4, y0 + 3, 0)
    fps = 25
    blf.draw(0, f"{name} · {(round(g[1]) - 1) / fps:.2f} s")
    gpu.state.blend_set("NONE")

for c in (PROTO_OT_drag, PROTO_OT_plain, PROTO_PG, PROTO_PT_things):
    old = getattr(bpy.types, c.__name__, None)
    if old is not None:
        try: bpy.utils.unregister_class(old)
        except Exception: pass
    bpy.utils.register_class(c)
bpy.types.WindowManager.proto0601 = bpy.props.PointerProperty(type=PROTO_PG)
if getattr(P, "H", None):
    bpy.types.SpaceDopeSheetEditor.draw_handler_remove(P.H, "WINDOW")
P.H = bpy.types.SpaceDopeSheetEditor.draw_handler_add(draw_ghost, (), "WINDOW", "POST_PIXEL")
for w in bpy.context.window_manager.windows:
    for a in w.screen.areas: a.tag_redraw()
result = "ok"
