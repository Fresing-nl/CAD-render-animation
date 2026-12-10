import bpy, time, importlib.util
import gpu, blf
from gpu_extras.batch import batch_for_shader
spec = importlib.util.spec_from_file_location('keystates0601', os.path.join(os.environ.get('FRESING_REPO', '/home/user/CAD-render-animation'), 'tasks/0601/keystates.py'))
K = importlib.util.module_from_spec(spec); spec.loader.exec_module(K); sys.modules['keystates0601'] = K
P = sys.modules.setdefault("proto0601", type(sys)("proto0601"))
P.LOG = []; P.ST = {"drag": None, "ghost": None, "dropped": [], "cost": [], "upd": [], "mode": "FILL", "snap": 0.5}
AB = mod("blender.anim_bars"); A = mod("blender.animation")
ICON = {"POSE": "ARMATURE_DATA", "XVIEW": "MOD_EXPLODE", "CAMERA": "CAMERA_DATA", "LEAD": "DRIVER"}

def things(scene):
    s = scene.fresing
    out = [("POSE", p.name) for p in s.poses]
    out += [("CAMERA", o.name) for o in scene.objects if o.type == "CAMERA" and not o.get("fr_anim_camera")]
    out += [("XVIEW", v.name) for v in mod("blender.xviews").views(scene)]
    out += [("LEAD", l.name) for l in s.lead_motions]
    return out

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
    bl_idname = "proto.drag"; bl_label = "Drop on the time line"; bl_options = {"REGISTER", "UNDO"}
    thing: bpy.props.IntProperty()
    def invoke(self, context, event):
        P.ST["drag"] = self.thing; P.ST["what"] = things(context.scene)[self.thing]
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
        scene = context.scene
        if event.type == "MOUSEMOVE":
            win = context.window
            gx, gy = win.x + event.mouse_x, win.y + event.mouse_y
            area = region = None
            for w in [win] + [w for w in context.window_manager.windows if w != win]:
                lx, ly = gx - w.x, gy - w.y
                if 0 <= lx < w.width and 0 <= ly < w.height:
                    area, region = under(w, lx, ly)
                    break
            if area is not None and AB.is_timeline(area) and region is not None:
                fps = scene.render.fps
                f = region.view2d.region_to_view(lx - region.x, 0)[0]
                sec = max(0.0, (f - scene.frame_start) / fps)
                if not event.shift and P.ST["snap"]:
                    sec = round(sec / P.ST["snap"]) * P.ST["snap"]
                kind, name = P.ST["what"]
                anim = A.active(scene)
                track = {"POSE": "motion", "LEAD": "motion", "CAMERA": "camera"}.get(kind, "xview:" + name)
                prev = max((tt for tt, _i in K.keys(anim, track) if tt < sec - 1e-4), default=0.0) if anim else 0.0
                x0 = region.view2d.view_to_region(prev * fps + scene.frame_start, 0, clip=False)[0]
                x1 = region.view2d.view_to_region(sec * fps + scene.frame_start, 0, clip=False)[0]
                P.ST["ghost"] = (area.as_pointer(), sec, x0, x1, prev)
            else:
                P.ST["ghost"] = None
            tl_redraw()
            P.ST["cost"].append(time.perf_counter() - t)
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE" and event.value == "RELEASE":
            g = P.ST["ghost"]
            kind, name = P.ST["what"]
            if g:
                t0 = time.perf_counter()
                anim = A.active(scene)
                r = K.drop_key(scene, anim, kind, name, g[1], mode=P.ST["mode"])
                t1 = time.perf_counter()
                if len(scene.objects) <= 20000:
                    A.bake(scene, anim)
                t2 = time.perf_counter()
                P.ST["dropped"].append((kind, name, g[1], r, round((t1 - t0) * 1000, 2), round((t2 - t1) * 1000, 1)))
            else:
                P.ST["dropped"].append((kind, name, None))
            self.end(context)
            return {"FINISHED", "PASS_THROUGH"} if g else {"CANCELLED", "PASS_THROUGH"}
        if event.type in {"ESC", "RIGHTMOUSE"} and event.value == "PRESS":
            P.ST["dropped"].append(("cancel", None)); self.end(context); return {"CANCELLED"}
        if event.type == "LEFTMOUSE" and event.value == "PRESS":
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
    return (False,) * 32
def _grip_set(self, values):
    for i, v in enumerate(values):
        if v:
            w = bpy.context.window
            bpy.app.timers.register(_start(i, w.as_pointer()), first_interval=0.0)
            return

class PROTO_PG(bpy.types.PropertyGroup):
    grip: bpy.props.BoolVectorProperty(size=32, get=_grip_get, set=_grip_set, description="Drag onto the time line")

class PROTO_PT_things(bpy.types.Panel):
    bl_space_type = "VIEW_3D"; bl_region_type = "TOOLS"; bl_label = "Drag onto the time line"
    def draw(self, context):
        col = self.layout.column(align=True)
        pg = context.window_manager.proto0601
        last = None
        for i, (kind, name) in enumerate(things(context.scene)):
            if kind != last:
                col.label(text={"POSE": "Poses", "CAMERA": "Cameras", "XVIEW": "Exploded views", "LEAD": "Lead motions"}[kind]); last = kind
            row = col.row(align=True)
            if P.ST["drag"] is None:
                row.prop(pg, "grip", index=i, text="", icon="GRIP", emboss=False)
            else:
                row.label(text="", icon="GRIP" if P.ST["drag"] != i else "FORWARD")
            row.label(text=name, icon=ICON[kind])

def draw_ghost():
    g = P.ST["ghost"]; ctx = bpy.context
    if g is None or ctx.area is None or ctx.area.as_pointer() != g[0]:
        return
    region = ctx.region
    _ptr, sec, x0, x1, prev = g
    kind, name = P.ST["what"]
    sh = gpu.shader.from_builtin("UNIFORM_COLOR"); gpu.state.blend_set("ALPHA")
    s = bpy.context.preferences.system.ui_scale
    y1 = region.height - 24 * s; y0 = y1 - 16 * s
    sh.bind(); sh.uniform_float("color", (0.35, 0.75, 0.35, 0.45))
    batch_for_shader(sh, "TRIS", {"pos": [(x0, y0), (x1, y0), (x1, y1), (x0, y0), (x1, y1), (x0, y1)]}).draw(sh)
    sh.uniform_float("color", (1, 1, 1, 0.95))
    batch_for_shader(sh, "LINES", {"pos": [(x1, 0), (x1, region.height)]}).draw(sh)
    d = 6 * s; ym = (y0 + y1) / 2
    batch_for_shader(sh, "TRIS", {"pos": [(x1 - d, ym), (x1, ym + d), (x1 + d, ym), (x1 - d, ym), (x1 + d, ym), (x1, ym - d)]}).draw(sh)
    blf.size(0, 12 * s); blf.color(0, 1, 1, 1, 1); blf.position(0, x1 + 10 * s, y0 + 3 * s, 0)
    blf.draw(0, f"{name} at {sec:.1f} s  ·  the move takes {sec - prev:.1f} s")
    gpu.state.blend_set("NONE")

for c in (PROTO_OT_drag, PROTO_PG, PROTO_PT_things):
    bpy.utils.register_class(c)
bpy.types.WindowManager.proto0601 = bpy.props.PointerProperty(type=PROTO_PG)
P.H = bpy.types.SpaceDopeSheetEditor.draw_handler_add(draw_ghost, (), "WINDOW", "POST_PIXEL")
result = "ok"
