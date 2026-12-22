"""Study 0827 (PROTOTYPE): the library's parts in the real app's 3D view.

Add (modal): the part hangs on the mouse as a DRAWING only (nothing in the project changes while the mouse moves), catches the
face / hole / shaft under it (the app's own ``hover``), takes the hole's size, takes typed text ("600 x 150"), stands there at
the click. Handrail: click point by point, Enter. After it: arrows on the part (gizmos), a typed size, one-click joint."""
import math
import os
import sys
import time

import bpy
import numpy as np
from mathutils import Matrix, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kinds  # noqa: E402
import lib  # noqa: E402
import shapes  # noqa: E402

KINDS = kinds.KINDS
P = {"on": False}                    # the drawing on the mouse: batch, matrix, text
LOG = []                             # (what, ms)
RGB = {"rubber": (.09, .09, .1), "rim": (.62, .63, .64), "cast": (.12, .28, .5), "zinc": (.6, .62, .64), "pipe": (.82, .82, .8), "rail": (.93, .68, .08),
       "gear": (.55, .56, .58)}


def _drawing(kind, s):
    """(points, colours) of the part, lit by one lamp from the top left."""
    pos, col, idx, n0 = [], [], [], 0
    lamp = np.array((-0.4, -0.5, 0.77))
    for ps in KINDS[kind].parts(s).values():
        for look, p in ps.values():
            v, n, t = shapes.mesh_of(p)[:3]
            sh = 0.45 + 0.55 * np.clip(n @ lamp * 0.5 + 0.5, 0, 1)
            pos.append(v); idx.append(t + n0); n0 += len(v)
            col.append(np.c_[np.outer(sh, RGB.get(look, (.6, .6, .6))), np.ones(len(v))])
    return np.vstack(pos).astype("f"), np.vstack(col).astype("f"), np.vstack(idx).astype(np.int32)


def _draw():
    if not P.get("batch") or P.get("m") is None:
        return
    import gpu
    gpu.state.depth_test_set("LESS_EQUAL"); gpu.state.depth_mask_set(True)
    gpu.matrix.push(); gpu.matrix.multiply_matrix(P["m"])
    P["batch"].draw(gpu.shader.from_builtin("SMOOTH_COLOR"))
    gpu.matrix.pop()
    gpu.state.depth_mask_set(False); gpu.state.depth_test_set("NONE")


def _text():
    """The size beside the mouse (or beside the part while a size is typed)"""
    if not P.get("text"):
        return
    import blf, gpu
    from gpu_extras.batch import batch_for_shader
    r = bpy.context.region
    x, y = P["xy"][0] - r.x + 22, P["xy"][1] - r.y + 26
    sc = bpy.context.preferences.system.ui_scale
    lines = [t for t in P["text"].split("\n") if t]
    blf.size(0, 15 * sc)
    w = max(blf.dimensions(0, t)[0] for t in lines); h = 21 * sc
    x = min(max(x, 12), r.width - w - 14)
    sh = gpu.shader.from_builtin("UNIFORM_COLOR"); gpu.state.blend_set("ALPHA"); sh.uniform_float("color", (.07, .08, .09, .92))
    b = [(x - 9, y - 8), (x + w + 9, y - 8), (x + w + 9, y + h * len(lines) + 2), (x - 9, y + h * len(lines) + 2)]
    batch_for_shader(sh, "TRI_FAN", {"pos": b}).draw(sh)
    for i, t in enumerate(reversed(lines)):
        blf.color(0, *((1, .72, .2, 1) if t.startswith("!") else (1, 1, 1, 1)))
        blf.position(0, x, y + i * h, 0); blf.draw(0, t.lstrip("! "))
    gpu.state.blend_set("NONE")


def _show(on):
    if on and not P["on"]:
        P["h"] = [bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW"), bpy.types.SpaceView3D.draw_handler_add(_text, (), "WINDOW", "POST_PIXEL")]
    if not on and P["on"]:
        for h in P.pop("h"):
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
        P.update(batch=None, text="")
    P["on"] = on
    redraw()


def redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            if a.type == "VIEW_3D":
                a.tag_redraw()


def _set(kind, s):
    import gpu
    from gpu_extras.batch import batch_for_shader
    pos, col, idx = _drawing(kind, s)
    P["batch"] = batch_for_shader(gpu.shader.from_builtin("SMOOTH_COLOR"), "TRIS", {"pos": pos, "color": col}, indices=idx)


def frame_on(h, loc, kind, s, view):
    """Where the part stands for what is under the mouse: a round face = on its axis, a flat one = upright on it."""
    d = Vector(h.direction).normalized()
    if h.kind != "flat" and d.dot(view) > 0:
        d = -d                                                       # out of the hole, to the eye
    at = Vector(loc) if h.kind == "flat" else Vector(h.origin) + d * (Vector(loc) - Vector(h.origin)).dot(d)
    if kind == "wheel":
        at = at + d * (s["w"] / 2 + 0.004)
    x = Vector((0, 0, 1)).cross(d) if abs(d.z) < 0.99 else Vector((1, 0, 0))
    x.normalize()
    return Matrix.Translation(at) @ Matrix((x, d.cross(x), d)).transposed().to_4x4()


KEYS = {**{str(i): str(i) for i in range(10)}, **{f"NUMPAD_{i}": str(i) for i in range(10)}, "X": " x ", "NUMPAD_ASTERIX": " x ", "SLASH": "/", "PERIOD": ".",
        "COMMA": ",", "SEMI_COLON": ":", "SPACE": " ", "R": " R", "M": "m", "D": "DN ", "NUMPAD_PERIOD": "."}
KEYS.update({n: str(i) for i, n in enumerate(("ZERO", "ONE", "TWO", "THREE", "FOUR", "FIVE", "SIX", "SEVEN", "EIGHT", "NINE"))})


def typed(text, event):
    if event.type == "BACK_SPACE":
        return text[:-1].rstrip()
    return (text + KEYS[event.type]).lstrip() if event.type in KEYS else None


class FRESING_OT_fr_part_add(bpy.types.Operator):
    """Puts a part of the library in the scene. Click a face, a hole or a shaft; type a size first if you like"""
    bl_idname, bl_label, bl_options = "fresing.fr_part_add", "Add a part", {"UNDO", "INTERNAL"}
    kind: bpy.props.StringProperty(default="wheel")

    def invoke(self, context, event):
        H = lib.mod("blender.hover")
        self.s, self.text, self.note, self.pts, self.on, self.m = dict(KINDS[self.kind].start), "", "", [], "", None
        self.free = self.s
        self.line = getattr(KINDS[self.kind], "line", False)
        _show(True)
        if not self.line:
            _set(self.kind, self.s)
        H.start(context, self, f"{KINDS[self.kind].label}: click where it goes, or type a size")
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def say(self, event):
        t = self.text + "_" if self.text else KINDS[self.kind].label_of(self.s) if not self.line or self.pts else "Click where the handrail starts"
        P["text"], P["xy"] = t + ("\n! " + self.note if self.note else ""), (event.mouse_x, event.mouse_y)

    def modal(self, context, event):
        H = lib.mod("blender.hover")
        K = KINDS[self.kind]
        if event.type == "ESC" and event.value == "PRESS":
            H.end(self, context); _show(False)
            return {"CANCELLED"}
        t0 = time.perf_counter()
        H.on_event(self, context, event)
        if event.type in {"MOUSEMOVE", "INBETWEEN_MOUSEMOVE"}:
            self.move(context, event, H, K)
            LOG.append(("move", (time.perf_counter() - t0) * 1000))
            return {"RUNNING_MODAL"}
        if event.value != "PRESS":
            return {"RUNNING_MODAL"}
        new = typed(self.text, event)
        if new is not None:
            self.text = new
            s, self.note = K.read(self.text, self.free)
            if s is not self.free:
                self.s = s
                self.shape(event)
            self.say(event); redraw()
            return {"RUNNING_MODAL"}
        if event.type == "LEFTMOUSE":
            self.move(context, event, H, K)
            if self.line:
                p = self.point(context, event, H)
                if p is not None:
                    self.pts.append(p)
                return {"RUNNING_MODAL"}
            if self.m is None:
                return {"RUNNING_MODAL"}
            return self.done(context, H)
        if event.type in {"RET", "NUMPAD_ENTER"}:
            if self.line and len(self.pts) > 1:
                self.s = {**self.s, "pts": self.local(self.pts)}
                self.m = Matrix.Translation(self.pts[0])
                return self.done(context, H)
            if self.text:
                self.free, self.text = self.s, ""
                self.say(event); redraw()
            return {"RUNNING_MODAL"}
        return {"PASS_THROUGH"} if event.type in {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE"} else {"RUNNING_MODAL"}

    @staticmethod
    def local(pts):
        return [list(p - pts[0]) for p in pts]

    def shape(self, _e=None):
        if not self.line:
            _set(self.kind, self.s)

    def point(self, context, event, H):
        """a point of the line: on the part under the mouse, else on the floor; level with the first; 0.05 m steps, square"""
        ray = H._region_ray(context, event)
        if ray is None:
            return None
        hit = H.pick(context, event)
        if self.pts:
            z = self.pts[0].z
        elif hit is not None:
            self.on = hit[0].name
            return Vector(hit[2])
        else:
            z = 0.0
        o, d = ray[1], ray[2]
        if abs(d.z) < 1e-6:
            return None
        p = o + d * ((z - o.z) / d.z)
        if self.pts:
            v = p - self.pts[-1]
            if v.length < 0.3:
                return None
            a = math.radians(round(math.degrees(math.atan2(v.y, v.x)) / 15) * 15)
            n = round(v.length * 20) / 20
            p = self.pts[-1] + Vector((math.cos(a) * n, math.sin(a) * n, 0))
        return p

    def move(self, context, event, H, K):
        if self.line:
            if self.pts:
                p = self.point(context, event, H)
                if p is not None:
                    self.s = {**self.s, "pts": self.local([*self.pts, p])}
                    P["m"] = Matrix.Translation(self.pts[0]); _set(self.kind, self.s)
            self.say(event); redraw()
            return
        h = H.current()
        self.m = None
        if h is None or not h.part or h.kind == "" or h.direction is None:
            P["m"] = Matrix.Translation((0, 0, -1e6))
        else:
            hit = H.pick(context, event)
            if hit is not None:
                s = K.fit(self.free if not self.text else self.s, h.diameter) if h.diameter else self.free if not self.text else self.s
                if s != self.s:
                    self.s = s; self.shape()
                ray = H._region_ray(context, event)
                self.m = P["m"] = frame_on(h, hit[2], self.kind, self.s, ray[2]); self.on = h.part
        self.say(event); redraw()

    def done(self, context, H):
        H.end(self, context); _show(False)
        t0 = time.perf_counter()
        r = lib.make(context.scene, self.kind, self.s, at=self.m, on=bpy.data.objects.get(self.on) if self.on else None)
        t1 = time.perf_counter()
        pick(context, r)
        LOG.append(("make", (t1 - t0) * 1000)); LOG.append(("make + select", (time.perf_counter() - t0) * 1000))
        return {"FINISHED"}


def pick(context, r):
    for o in context.selected_objects:
        o.select_set(False)
    obs = [o for o in lib.objects(r).values() if o.type == "MESH"]
    for o in obs:
        o.hide_select = False; o.select_set(True)
    context.view_layer.objects.active = obs[0]


def chosen(context):
    return lib.root_of(context.active_object) if context.active_object is not None and context.active_object.select_get() else None


class FRESING_OT_fr_part_size(bpy.types.Operator):
    """Type another size for the picked part: 600 x 150, DN 150, m4 24:60. Enter takes it"""
    bl_idname, bl_label, bl_options = "fresing.fr_part_size", "Type a size", {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        return chosen(context) is not None

    def invoke(self, context, event):
        self.root, self.text, self.note = chosen(context).name, "", ""
        P["xy"] = (event.mouse_x, event.mouse_y)
        P["text"] = "Type a size"; _show(True)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        if event.value != "PRESS":
            return {"RUNNING_MODAL"}
        if event.type == "ESC":
            _show(False)
            return {"CANCELLED"}
        r = bpy.data.objects[self.root]; d = lib.data(r); K = KINDS[d["kind"]]
        new = typed(self.text, event)
        if new is not None:
            self.text = new
            s, self.note = K.read(new, d["s"])
            P["text"] = f"{new}_\n" + (f"! {self.note}" if self.note else f"= {K.label_of(s)}"); redraw()
        elif event.type in {"RET", "NUMPAD_ENTER"}:
            s, _n = K.read(self.text, d["s"]); _show(False)
            t0 = time.perf_counter(); lib.change(context.scene, r, s); LOG.append(("change typed", (time.perf_counter() - t0) * 1000))
            return {"FINISHED"}
        return {"RUNNING_MODAL"}


class FRESING_OT_fr_part_joint(bpy.types.Operator):
    """Makes the part turn: the wheel about its axle, the gears with their ratio"""
    bl_idname, bl_label, bl_options = "fresing.fr_part_joint", "Make it turn", {"UNDO", "INTERNAL"}

    @classmethod
    def poll(cls, context):
        r = chosen(context)
        return r is not None and bool(KINDS[lib.data(r)["kind"]].joints(lib.data(r)["s"]))

    def execute(self, context):
        r = chosen(context); d = lib.data(r)
        t0 = time.perf_counter()
        lib._joints(context.scene, r, d["kind"], d["s"]); LOG.append(("joint", (time.perf_counter() - t0) * 1000))
        return {"FINISHED"}


def base(kind, s, key):
    if key == "dn":
        return kinds.PIPE[s["dn"]][1] / 1000
    if key == "end":
        return (Vector(s["pts"][-1]) - Vector(s["pts"][-2])).length
    if key == "z2":
        return s["m"] * (s["z1"] / 2 + s["z2"])
    return s[key]


G = {}


def _get(i):
    return lambda: G.get("off", [0] * 4)[i]


def _put(i):
    def f(v):
        r = bpy.data.objects.get(G.get("root", ""))
        if r is None:
            return
        G.setdefault("off", [0.0] * 4)[i] = v
        if G.get("i") != i:
            G.update(i=i, s0=lib.data(r)["s"])
        d = lib.data(r); K = KINDS[d["kind"]]; key, _p, _d, k = K.handles(G["s0"])[i]
        s = K.pull(G["s0"], key, base(d["kind"], G["s0"], key) + v * k)
        P["text"] = K.label_of(s)
        if s != d["s"]:
            t0 = time.perf_counter(); lib.change(bpy.context.scene, r, s); LOG.append(("drag", (time.perf_counter() - t0) * 1000))
        redraw()
    return f


class FRESING_GGT_fr_part(bpy.types.GizmoGroup):
    bl_idname, bl_label, bl_space_type, bl_region_type, bl_options = "FRESING_GGT_fr_part", "Part size", "VIEW_3D", "WINDOW", {"3D", "PERSISTENT"}

    @classmethod
    def poll(cls, context):
        try:
            return chosen(context) is not None and not P["on"]
        except Exception:  # noqa: BLE001
            return False

    def setup(self, context):
        self.items = []
        for i in range(4):
            g = self.gizmos.new("GIZMO_GT_arrow_3d")
            g.draw_style = "BOX"; g.target_set_handler("offset", get=_get(i), set=_put(i))
            g.color = (0.1, 0.75, 0.55); g.alpha = 0.95; g.color_highlight = (1, 1, 1); g.alpha_highlight = 1; g.use_draw_modal = True; g.length = 0.45
            g.line_width = 3; g.scale_basis = 0.75
            self.items.append(g)

    def draw_prepare(self, context):
        if any(g.is_modal for g in self.items):
            G["busy"] = True
            return
        r = chosen(context)
        if r is None:
            return
        if G.get("busy"):
            G["busy"] = False
            bpy.app.timers.register(lambda: bpy.ops.ed.undo_push(message="Part size") and None, first_interval=0.0)
        G.update(root=r.name, off=[0.0] * 4, i=None)
        d = lib.data(r); hs = KINDS[d["kind"]].handles(d["s"]); M = r.matrix_world
        for i, g in enumerate(self.items):
            g.hide = i >= len(hs)
            if not g.hide:
                _k, p, v, _f = hs[i]
                v = (M.to_3x3() @ Vector(v)).normalized()
                g.matrix_basis = Matrix.Translation(M @ Vector(p)) @ v.to_track_quat("Z", "Y").to_matrix().to_4x4()


class FRESING_PT_fr_part(bpy.types.Panel):
    bl_idname, bl_label, bl_space_type, bl_region_type, bl_category, bl_order = "FRESING_PT_fr_part", "Parts library (trial 0827)", "VIEW_3D", "UI", "Fresing", -100

    def draw(self, context):
        c = self.layout.column()
        g = c.grid_flow(columns=2, even_columns=True)
        for k, K in KINDS.items():
            g.operator("fresing.fr_part_add", text=K.label).kind = k
        r = chosen(context)
        if r is None:
            c.label(text="Click a part of the library to change it")
            return
        d = lib.data(r); K = KINDS[d["kind"]]
        b = c.box(); b.label(text=r["fr_name"])
        b.operator("fresing.fr_part_size", text=K.label_of(d["s"]), icon="GREASEPENCIL")
        if K.joints(d["s"]):
            b.operator("fresing.fr_part_joint", icon="FILE_REFRESH")


CLASSES = (FRESING_OT_fr_part_add, FRESING_OT_fr_part_size, FRESING_OT_fr_part_joint, FRESING_GGT_fr_part, FRESING_PT_fr_part)


def register():
    for c in CLASSES:
        bpy.utils.register_class(c)
