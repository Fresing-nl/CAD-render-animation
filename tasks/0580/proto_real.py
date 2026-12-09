"""Task 0580 prototype in the real app (findings only): the Cameras window as a build would draw it, and the proofs that
need a real 3D view and Blender's undo.

Nothing in ``fresing_render/`` changes. The window here is a prototype operator registered by this script and opened
with the app's own ``form_window.open`` (the function windows of task 0282, as the Exploded views window): the list on
top, the picked camera's settings under it. Its buttons call the app's functions (``ops_render_view.place_camera``,
``camera_path.move_point`` …) the way a build would.

Proofs (each a PASS / FAIL line in the log, numbers in ``results.json``):
  1. Take the current view onto a camera: the camera stands exactly at the view's eye; ONE Ctrl+Z puts it back.
  2. Steer (move the camera by moving the view): the view leaves the camera with the same eye, the user moves it with
     the app's own view moves (zoom / turn / pan: here Blender's operators), Done puts the camera there with its own
     lens – ONE Ctrl+Z after any number of view moves.
  3. Blender's own Lock Camera to View for comparison: how many Ctrl+Z after three view moves.
  4. The Client view: the lock's "locked in place" against Lock Camera to View.
  5. Ride along: Take the current view on the seat at a frame where the boom is up, carried back to Build's pose –
     the Animation camera at that frame after Build.
  6. Fly a path: "this point = the current view" – the built camera follows at once.
  Pictures: the main window with the window open (2560 x 1440 screen) and the window at 100 %, for a still camera,
  a camera that flies a path (its points; the path drawn in the view) and a riding camera.

    BLENDER_USER_RESOURCES=~/fr_user UITEST_OUT=/tmp/0580_real xvfb-run -a -s "-screen 0 2560x1440x24" \\
        ~/blender-5.2.3/blender-5.2.3-linux-x64/blender -p 0 0 2560 1440 --app-template fresing_render \\
        --enable-event-simulate --python tasks/0580/proto_real.py
"""

import importlib
import json
import math
import os
import subprocess
import time
import traceback

import bpy
from bpy.props import IntProperty, StringProperty
from mathutils import Matrix, Vector

OUT = os.environ.get("UITEST_OUT", "/tmp/0580_real")
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MODEL = os.path.join(ROOT, "tests", "data", "test_crane_a.step")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "proto_real.log"), "w")
RESULTS, NUM, S = [], {}, {}


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[0580]", msg, flush=True)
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


def main_ui():
    win = bpy.context.window_manager.windows[0]
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    region = next(r for r in area.regions if r.type == "WINDOW")
    return win, area, region


def override():
    win, area, region = main_ui()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def ev(type_, value, xy, **kw):
    bpy.context.window_manager.windows[0].event_simulate(type=type_, value=value, x=xy[0], y=xy[1], **kw)


def wiggle():
    win, area, region = main_ui()
    ev("MOUSEMOVE", "NOTHING", (region.x + 400 + int(time.time()) % 7, region.y + 400))


def shot(name):
    p = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", p], check=False)
    return p


def crop(src, name, x, y, w, h):
    """Crop a screenshot (window coordinates: y from the bottom of the 1440 px screen)."""
    H = 1440
    subprocess.run(["convert", src, "-crop", f"{w}x{h}+{x}+{H - y - h}", "+repage", os.path.join(OUT, name + ".png")],
                   check=False)


def undo():
    with override():
        return bpy.ops.ed.undo()


def push(msg):
    with override():
        bpy.ops.ed.undo_push(message=msg)


def cam(name):
    return bpy.data.objects.get(name)


def same(a: Matrix, b: Matrix) -> float:
    return (a.translation - b.translation).length


# ---------------------------------------------------------------------------
# the prototype window
# ---------------------------------------------------------------------------

class PG0580(bpy.types.PropertyGroup):
    pick: StringProperty()            # "cam:<name>" | "step:<anim>|<index>"


THUMBS = {}


def items(scene):
    """The window's list: (group, key, label, note, icon)."""
    cameras, animation, rebake = mod("blender.cameras"), mod("blender.animation"), mod("blender.rebake")
    users = S.get("users") or {}
    rows = []
    for ob in cameras.fr_cameras(scene):
        if ob.get("fr_turntable") or ob.get("fr_product_video_cam") or ob.get("fr_email"):
            continue
        n = len(users.get(ob.name, []))
        rows.append(("Your cameras", "cam:" + ob.name, ob.name, f"used by {n}" if n else "", "CAMERA_DATA"))
    ac = rebake._anim_camera()
    for a in scene.fresing.animations:
        moving = [(i, b) for i, b in enumerate(a.blocks) if b.kind == "CAMERA"]
        if not moving:
            continue
        rows.append(("Moving cameras", "anim:" + a.name, f"{a.name}", "Animation camera" if ac else "", "OUTLINER_OB_CAMERA"))
        for i, b in moving:
            kind = {"CUT": "cuts to", "MOVE": "flies to", "ORBIT": "turns round", "RIDE": "rides on",
                    "PATH": "flies a path", "AIM": "watches"}[b.camera_mode]
            tgt = (b.camera.name if b.camera_mode in ("CUT", "MOVE") and b.camera else
                   b.target_name if b.camera_mode == "RIDE" else
                   f"{len(b.path_points)} points" if b.camera_mode == "PATH" else
                   b.aim_name if b.camera_mode == "AIM" else f"{math.degrees(b.orbit_angle):.0f}°")
            start = b.start
            rows.append(("Moving cameras", f"step:{a.name}|{i}", f"   {kind} {tgt}", f"{start:.1f} s", "BLANK1"))
    for ob in cameras.fr_cameras(scene):
        if ob.get("fr_turntable") or ob.get("fr_product_video_cam") or ob.get("fr_email"):
            rows.append(("Made by the app", "cam:" + ob.name, ob.name, "made again by Turntable", "FILE_REFRESH"))
    return rows


def picked(scene):
    k = bpy.context.window_manager.fr0580.pick
    if k.startswith("cam:"):
        return "cam", cam(k[4:])
    if k.startswith("step:"):
        an, i = k[5:].split("|")
        a = scene.fresing.animations.get(an)
        return "step", (a, a.blocks[int(i)]) if a is not None else None
    if k.startswith("anim:"):
        return "anim", scene.fresing.animations.get(k[5:])
    return "", None


def draw_page(layout, context):
    ui = mod("blender.ui")
    scene = context.scene
    wm = context.window_manager.fr0580
    head = layout.row(align=True)
    head.label(text="Click a camera to look through it")
    head.operator_menu_enum("fresing.camera_add", "view", text="New camera", icon="ADD")
    group = None
    col = layout.column(align=True)
    for g, key, label, note, icon in items(scene):
        if g != group:
            group = g
            col.separator(factor=0.6)
            col.label(text=g)
        row = col.row(align=True)
        sel = wm.pick == key
        split = row.split(factor=0.66, align=True)
        op = split.operator("fresing.proto0580_pick", text=label, depress=sel,
                            icon=icon if icon != "BLANK1" else "NONE")
        op.key = key
        split.label(text=note)
        if key.startswith("cam:"):
            op = row.operator("fresing.proto0580_pick", text="", icon="HIDE_OFF", emboss=False)
            op.key, op.look = key, 1
    ui.gap(layout, line=True)
    kind, it = picked(scene)
    if kind == "cam" and it is not None:
        draw_camera(layout, context, it)
    elif kind == "step" and it is not None:
        draw_step(layout, context, *it)
    elif kind == "anim" and it is not None:
        box = layout.box()
        box.label(text=f"The Animation camera of '{it.name}'", icon="OUTLINER_OB_CAMERA")
        ui.hint(box, context, "The animation moves it: pick one of its steps above to change where it goes. "
                              "Go to camera view plays it from here.")
        ui.primary(box, "fresing.proto0580_look", "Go to camera view", "HIDE_OFF")


def _thumb(box, ob):
    pv = THUMBS.get("pv")
    if pv is not None and ob.name in pv:
        row = box.row()
        row.alignment = "CENTER"
        row.template_icon(icon_value=pv[ob.name].icon_id, scale=10.0)


def draw_camera(layout, context, ob):
    ui, cameras = mod("blender.ui"), mod("blender.cameras")
    scene = context.scene
    box = layout.box()
    row = box.row(align=True)
    row.prop(ob, "name", text="", icon="CAMERA_DATA")
    row.operator("fresing.camera_remove", text="", icon="X").name = ob.name
    _thumb(box, ob)
    ui.primary(box, "fresing.proto0580_look", "Go to camera view", "HIDE_OFF")
    row = box.row(align=True)
    row.operator("fresing.proto0580_take", text="Take the current view", icon="IMPORT")
    row.operator("fresing.proto0580_steer", text="Steer…", icon="VIEW_PAN")
    ui.hint(box, context, "Take the current view: the camera jumps to where the 3D view looks now (Ctrl+Z puts it "
                          "back). Steer: move the view, Done puts the camera there.")
    ui.gap(box)
    col = box.column(align=True)
    col.use_property_split = True
    col.use_property_decorate = False
    if ob.data.type == "PERSP":
        col.prop(ob.data, "lens", text="Lens (mm)")
        r = box.row(align=True)
        for mm in (24, 35, 50, 85):
            r.operator("fresing.proto0580_lens", text=f"{mm}", depress=abs(ob.data.lens - mm) < 0.5).mm = mm
    r = box.row(align=True)
    r.operator("fresing.camera_fit", text="Fit the model", icon="FULLSCREEN_ENTER")
    r.operator("fresing.camera_fit", text="Fit the selection", icon="RESTRICT_SELECT_OFF")
    fold = ui.fold(box, "fr0580_place", "Place and turn (numbers)", "ORIENTATION_GLOBAL") \
        if hasattr(ui, "fold") else None
    if fold is not None:
        c = fold.column(align=True)
        c.prop(ob, "location", text="")
    ui.gap(box)
    s = scene.fresing
    r = box.row(align=True)
    r.label(text="Background blur")
    r.prop(s, "camera_blur", expand=True)
    if cameras.blur_level(ob) != "NONE":
        r = box.row(align=True)
        r.label(text=f"Sharp at: {cameras.focus_label(ob)}", icon="PIVOT_CURSOR")
        r.operator("fresing.focus_pick", text="", icon="EYEDROPPER")
    ui.gap(box, line=True)
    users = (S.get("users") or {}).get(ob.name, [])
    box.label(text="Used by" if users else "Not used yet: Render image uses the camera you look through",
              icon="LINKED" if users else "INFO")
    for kind, label, where in users:
        r = box.row(align=True)
        r.label(text=label, icon={"scene": "SCENE_DATA", "step": "SEQ_STRIP_DUPLICATE", "seat": "CON_CHILDOF",
                                   "start": "PLAY", "active": "RENDER_STILL"}.get(kind, "DOT"))
        if kind in ("step", "seat", "scene", "start"):
            r.operator("fresing.proto0580_pick", text="", icon="FORWARD", emboss=False).key = "jump"


def draw_step(layout, context, a, b):
    ui = mod("blender.ui")
    animation = mod("blender.animation")
    box = layout.box()
    box.label(text=f"{animation.block_label(b)}", icon="OUTLINER_OB_CAMERA")
    r = box.row(align=True)
    r.label(text=f"{a.name} · {b.start:.1f} – {b.start + b.duration:.1f} s")
    r.operator("fresing.proto0580_pick", text="Show the step", icon="FORWARD").key = "jump"
    ui.primary(box, "fresing.proto0580_look", "Go to camera view", "HIDE_OFF")
    if b.camera_mode == "PATH":
        box.label(text=f"Flies through {len(b.path_points)} points · looks "
                       f"{ {'AHEAD': 'ahead', 'MODEL': 'at the model', 'PART': 'at ' + (b.aim_name or 'a part')}[b.path_look]}")
        col = box.column(align=True)
        for k, p in enumerate(b.path_points):
            r = col.row(align=True)
            r.label(text=f"Point {k + 1}")
            o = r.operator("fresing.proto0580_point", text="Go to", icon="HIDE_OFF")
            o.k, o.what = k, "go"
            o = r.operator("fresing.proto0580_point", text="= the current view", icon="IMPORT")
            o.k, o.what = k, "set"
            o = r.operator("fresing.proto0580_point", text="", icon="X")
            o.k, o.what = k, "remove"
        r = box.row(align=True)
        o = r.operator("fresing.proto0580_point", text="Add the current view", icon="ADD")
        o.k, o.what = len(b.path_points), "add"
        r.operator("fresing.path_edit", text="Drag in the view", icon="CURVE_BEZCURVE")
        c = box.column(align=True)
        c.use_property_split = True
        c.use_property_decorate = False
        c.prop(b, "path_look", text="Look")
        r = box.row(align=True)
        r.prop(b, "path_closed", toggle=True)
        r.prop(b, "path_slow_start", toggle=True)
        r.prop(b, "path_slow_stop", toggle=True)
    elif b.camera_mode == "RIDE":
        r = box.row(align=True)
        r.label(text=f"Rides on: {b.target_name}", icon="CON_CHILDOF")
        r.operator("fresing.proto0580_pick", text="", icon="EYEDROPPER", emboss=True).key = "noop"
        seat = b.ride_camera
        r = box.row(align=True)
        r.label(text=f"Seat: {seat.name if seat else 'where the camera is when it starts'}", icon="CAMERA_DATA")
        if seat is not None:
            r.operator("fresing.proto0580_seat", text="Take the current view", icon="IMPORT")
            _thumb(box, seat)
        ui.hint(box, context, "Take the current view works at any frame: the seat is carried back to where the part "
                              "stands when the animation starts.")
        c = box.column(align=True)
        c.use_property_split = True
        c.use_property_decorate = False
        c.prop(b, "ride_look", text="Look")
        c.prop(b, "ride_level")


class FRESING_OT_proto0580_window(bpy.types.Operator):
    """Prototype of the Cameras window (task 0580)"""
    bl_idname = "fresing.proto0580_window"
    bl_label = "Cameras…"

    def invoke(self, context, event):
        fw = mod("blender.form_window")
        return fw.open(self, context, width=460, height=1080, title="Cameras", confirm=None, icon="CAMERA_DATA")

    def execute(self, context):
        return {"FINISHED"}

    def draw(self, context):
        draw_page(self.layout, context)


class FRESING_OT_proto0580_pick(bpy.types.Operator):
    """Pick a camera in the Cameras window (and look through it)"""
    bl_idname = "fresing.proto0580_pick"
    bl_label = "Pick"
    key: StringProperty(options={"SKIP_SAVE"})
    look: IntProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        if self.key in ("jump", "noop"):
            return {"FINISHED"}
        context.window_manager.fr0580.pick = self.key
        if self.key.startswith("step:"):
            an, i = self.key[5:].split("|")
            s_ = context.scene.fresing
            a = s_.animations.get(an)
            if a is not None:
                s_.animations_index = list(s_.animations).index(a)
                a.blocks_index = int(i)
        if self.key.startswith("cam:") or self.look:
            ob = cam(self.key[4:]) if self.key.startswith("cam:") else None
            if ob is not None:
                look_through(context, ob)
        return {"FINISHED"}


def look_through(context, ob):
    scene = context.scene
    if scene.camera != ob:
        scene.camera = ob
    _w, area, _r = main_ui()
    area.spaces.active.region_3d.view_perspective = "CAMERA"
    area.tag_redraw()


class FRESING_OT_proto0580_look(bpy.types.Operator):
    """Go to camera view: the 3D view looks through the picked camera"""
    bl_idname = "fresing.proto0580_look"
    bl_label = "Go to camera view"

    def execute(self, context):
        kind, it = picked(context.scene)
        if kind == "cam":
            look_through(context, it)
        else:
            ac = mod("blender.rebake")._anim_camera()
            if ac is not None:
                if kind == "step":
                    context.scene.frame_set(mod("blender.animation").frame_of(it[0], it[1].start + 0.01))
                look_through(context, ac)
        return {"FINISHED"}


class FRESING_OT_proto0580_take(bpy.types.Operator):
    """Take the current view: the picked camera jumps to where the 3D view looks now"""
    bl_idname = "fresing.proto0580_take"
    bl_label = "Take the current view"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        kind, ob = picked(context.scene)
        if kind != "cam":
            return {"CANCELLED"}
        rv = mod("blender.ops_render_view")
        _w, area, _r = main_ui()
        rv3d = area.spaces.active.region_3d
        if rv3d.view_perspective == "CAMERA":
            self.report({"INFO"}, "The view looks through this camera already")
            return {"CANCELLED"}
        w, h = rv.picture_size(context.scene)
        rv.place_camera(ob, area.spaces.active, rv3d, w, h)
        return {"FINISHED"}


class FRESING_OT_proto0580_steer(bpy.types.Operator):
    """Steer: the view leaves the camera with the same eye and the frame of its picture drawn; move the view, then Done
    puts the camera there (one Ctrl+Z)"""
    bl_idname = "fresing.proto0580_steer"
    bl_label = "Steer"
    bl_options = {"REGISTER", "UNDO"}
    done: IntProperty(options={"SKIP_SAVE"})

    def execute(self, context):
        kind, ob = picked(context.scene)
        if kind != "cam":
            return {"CANCELLED"}
        _w, area, _r = main_ui()
        space = area.spaces.active
        rv3d = space.region_3d
        if not self.done:                       # start: the view at the camera's eye, the picture's frame inside it
            steer_start(ob, space, rv3d)
            return {"CANCELLED"}                # (no undo step for the start: nothing in the project changed)
        steer_done(ob, space, rv3d)
        return {"FINISHED"}


def steer_start(ob, space, rv3d):
    """The view looks exactly from the camera, a little wider than its picture (``MARGIN``), so the frame shows."""
    MARGIN = 1.15
    m = ob.matrix_world.normalized()
    d = max(0.5, S.get("size", 5.0) * 0.6)                 # the pivot a little in front of the eye
    fwd = m.to_3x3() @ Vector((0.0, 0.0, -1.0))
    rv3d.view_perspective = "PERSP"
    rv3d.view_rotation = m.to_quaternion()
    rv3d.view_distance = d
    rv3d.view_location = m.translation + fwd * d
    # Blender's view: lens on a 72 mm sensor fitted to the longer side of the view; the camera's (36 mm, AUTO) to the
    # longer side of the picture – the view's lens that shows the picture's longer side MARGIN times over
    space.lens = ob.data.lens * 2.0 / MARGIN
    S["steer_cam"] = ob.name


def steer_done(ob, space, rv3d):
    """The camera at the view's eye and turn; its own lens kept (the frame showed what it sees)."""
    eye = rv3d.view_matrix.inverted()
    loc, rot, _s = eye.decompose()
    ob.matrix_world = Matrix.LocRotScale(loc, rot, None)
    rv3d.view_perspective = "CAMERA"
    S.pop("steer_cam", None)


class FRESING_OT_proto0580_lens(bpy.types.Operator):
    """Lens preset"""
    bl_idname = "fresing.proto0580_lens"
    bl_label = "Lens"
    bl_options = {"REGISTER", "UNDO"}
    mm: IntProperty()

    def execute(self, context):
        kind, ob = picked(context.scene)
        if kind == "cam":
            ob.data.lens = self.mm
        return {"FINISHED"}


class FRESING_OT_proto0580_point(bpy.types.Operator):
    """A path point: go to it, make it the current view, add the current view, remove it"""
    bl_idname = "fresing.proto0580_point"
    bl_label = "Path point"
    bl_options = {"REGISTER", "UNDO"}
    k: IntProperty()
    what: StringProperty()

    def execute(self, context):
        cp = mod("blender.camera_path")
        kind, it = picked(context.scene)
        if kind != "step":
            return {"CANCELLED"}
        _a, b = it
        p = cp.view_point(context)
        if self.what == "set":
            cp.move_point(context.scene, b, self.k, tuple(p))
        elif self.what == "add":
            cp.insert_point(context.scene, b, self.k, tuple(p))
        elif self.what == "remove":
            cp.remove_point(context.scene, b, self.k)
        return {"FINISHED"}


class FRESING_OT_proto0580_seat(bpy.types.Operator):
    """Take the current view on a Ride along step's seat camera, at any frame"""
    bl_idname = "fresing.proto0580_seat"
    bl_label = "Take the current view (seat)"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        return {"FINISHED"}


CLASSES = (PG0580, FRESING_OT_proto0580_window, FRESING_OT_proto0580_pick, FRESING_OT_proto0580_look,
           FRESING_OT_proto0580_take, FRESING_OT_proto0580_steer, FRESING_OT_proto0580_lens,
           FRESING_OT_proto0580_point, FRESING_OT_proto0580_seat)


def path_overlay():
    """While a Fly a path step is picked in the window: its points as numbered dots (POST_PIXEL)."""
    import blf
    import gpu
    from bpy_extras import view3d_utils
    from gpu_extras.batch import batch_for_shader
    ctx = bpy.context
    try:
        if ctx.area != main_ui()[1]:
            return
    except Exception:  # noqa: BLE001
        return
    kind, it = picked(ctx.scene)
    if kind != "step" or it is None or it[1].camera_mode != "PATH":
        return
    reg, rv3d = ctx.region, ctx.region_data
    pts = []
    for p in it[1].path_points:
        co = view3d_utils.location_3d_to_region_2d(reg, rv3d, Vector(p.co))
        if co is not None:
            pts.append((co.x, co.y))
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.point_size_set(14.0)
    sh.uniform_float("color", (1.0, 1.0, 1.0, 1.0))
    batch_for_shader(sh, "POINTS", {"pos": pts}).draw(sh)
    gpu.state.point_size_set(8.0)
    sh.uniform_float("color", (1.0, 0.62, 0.15, 1.0))
    batch_for_shader(sh, "POINTS", {"pos": pts}).draw(sh)
    blf.size(0, 16)
    blf.color(0, 1.0, 1.0, 1.0, 1.0)
    for k, (x, y) in enumerate(pts):
        blf.position(0, x + 12, y + 8, 0)
        blf.draw(0, f"Point {k + 1}")


def frame_overlay():
    """The picture's frame while steering: the camera's picture rectangle drawn in the view (POST_PIXEL)."""
    import gpu
    from gpu_extras.batch import batch_for_shader
    if not S.get("steer_cam"):
        return
    ob = cam(S["steer_cam"])
    ctx = bpy.context
    if ctx.area != main_ui()[1]:
        return
    reg, rv3d = ctx.region, ctx.region_data
    if ob is None or reg is None or rv3d is None:
        return
    from bpy_extras import view3d_utils
    sc = ctx.scene
    asp = sc.render.resolution_x / sc.render.resolution_y
    d = ob.data
    tx = d.sensor_width / 2 / d.lens if asp >= 1 else d.sensor_width / 2 / d.lens * asp
    ty = tx / asp
    m = ob.matrix_world
    pts = []
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        w = m @ Vector((sx * tx * 10.0, sy * ty * 10.0, -10.0))
        co = view3d_utils.location_3d_to_region_2d(reg, rv3d, w)
        if co is None:
            return
        pts.append((co.x, co.y))
    S["frame_px"] = pts
    sh = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.line_width_set(2.0)
    gpu.state.blend_set("ALPHA")
    b = batch_for_shader(sh, "LINE_LOOP", {"pos": pts})
    sh.uniform_float("color", (1.0, 0.62, 0.15, 1.0))
    b.draw(sh)
    import blf
    blf.size(0, 15)
    blf.color(0, 1.0, 0.62, 0.15, 1.0)
    x1 = max(p[0] for p in pts)
    y1 = max(p[1] for p in pts)
    text = f"Steering '{ob.name}': move the view – Done (Enter) puts the camera here · Esc: as it was"
    blf.position(0, x1 - blf.dimensions(0, text)[0] - 4, y1 + 10, 0)   # right-aligned: the window sits on the left
    blf.draw(0, text)
    gpu.state.blend_set("NONE")


# ---------------------------------------------------------------------------
# the steps
# ---------------------------------------------------------------------------

STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


@step
def s_start():
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.WindowManager.fr0580 = bpy.props.PointerProperty(type=PG0580)
    S["draw"] = bpy.types.SpaceView3D.draw_handler_add(frame_overlay, (), "WINDOW", "POST_PIXEL")
    S["draw2"] = bpy.types.SpaceView3D.draw_handler_add(path_overlay, (), "WINDOW", "POST_PIXEL")
    win, area, region = main_ui()
    ev("ESC", "PRESS", (region.x + 300, region.y + 300))
    ev("ESC", "RELEASE", (region.x + 300, region.y + 300))
    return 1.0


@step
def s_import():
    log("extension", pkg())
    with override():
        log("import", bpy.ops.fresing.import_step(filepath=MODEL, quality="draft"))
    return 1.0


@step
def s_setup():
    sc = bpy.context.scene
    if sc.fresing.model_count == 0:
        return "wait"
    bpy.context.preferences.system.use_region_overlap = False
    mod("blender.workspaces").use_all(sc)
    cameras, animation, tour, states = (mod("blender.cameras"), mod("blender.animation"), mod("blender.tour"),
                                        mod("blender.states"))
    build = mod("blender.build")
    s = sc.fresing
    mn, mx = Vector(s.bounds_min), Vector(s.bounds_max)
    S["centre"], S["size"] = (mn + mx) / 2, (mx - mn).length
    for o in list(cameras.fr_cameras(sc)):
        cameras.remove_camera(o)
    front = cameras.add_camera(sc, "ISO", name="Front right")
    hero = cameras.add_camera(sc, "LOW", name="Hero low")
    top = cameras.add_camera(sc, "TOP", name="From above")
    tour._boom_joint(sc)
    joints = mod("blender.joints")
    trolley = tour._ob(sc, "TROLLEY.ASM")
    joints.create(sc, "SLIDE", [trolley], trolley.matrix_world.translation.copy(), Vector((1, 0, 0)),
                  base=tour._ob(sc, "BOOM.ASM"), name="Trolley")
    seat = cameras.add_camera(sc, "SIDE", name="On the boom")
    sc.camera = front
    states.save_shot(sc, "Brochure", "", "", "")
    sc.camera = hero
    states.save_shot(sc, "Hero shot", "", "", "")
    a = s.animations.add()
    a.name, a.fps = "Boom up", "25"
    s.animations_index = len(s.animations) - 1
    tour.camera_rides(sc, a)
    ride = next(b for b in a.blocks if b.camera_mode == "RIDE")
    ride.ride_camera = seat
    mv = a.blocks.add()
    mv.kind, mv.camera_mode, mv.start, mv.duration, mv.camera = "CAMERA", "MOVE", 4.0, 1.5, hero
    mv.name = "Fly to the hero view"
    sc.camera = front
    info = animation.bake(sc, a)
    check("the animation builds", not info["warnings"], "; ".join(info["warnings"][:2]))
    S["anim"] = a.name
    S["users"] = _users(sc)
    sc.frame_set(1)
    push("Set up 0580")
    return 1.0


def _users(sc):
    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    out = {}
    animation = mod("blender.animation")
    for sh in sc.fresing.shots:
        if sh.camera is not None:
            out.setdefault(sh.camera.name, []).append(("scene", f"Saved scene '{sh.name}'", sh.name))
    for a in sc.fresing.animations:
        for i, b in enumerate(a.blocks):
            if b.kind != "CAMERA":
                continue
            if b.camera_mode in ("CUT", "MOVE") and b.camera is not None:
                out.setdefault(b.camera.name, []).append(("step", f"{a.name} · {animation.block_label(b)} "
                                                                  f"({b.start:.1f} s)", (a.name, i)))
            if b.camera_mode == "RIDE" and b.ride_camera is not None:
                out.setdefault(b.ride_camera.name, []).append(("seat", f"{a.name} · seat of "
                                                                       f"'{animation.block_label(b)}'", (a.name, i)))
    first = sc.fresing.animations[0] if len(sc.fresing.animations) else None
    st = sc.fresing.anim_restore_camera
    if first is not None and st:
        out.setdefault(st, []).append(("start", f"{first.name} · starts from it", ""))
    return out


@step
def s_thumbs():
    """A small picture per camera (Workbench, 256 x 144) – the window's picture of the picked camera."""
    import bpy.utils.previews
    sc = bpy.context.scene
    cameras = mod("blender.cameras")
    pv = bpy.utils.previews.new()
    r = sc.render
    keep = (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera,
            sc.display.shading.light, sc.display.shading.color_type)
    r.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light, sc.display.shading.color_type = "STUDIO", "MATERIAL"
    r.resolution_x, r.resolution_y, r.resolution_percentage = 256, 144, 100
    times = []
    for ob in cameras.fr_cameras(sc):
        sc.camera = ob
        p = os.path.join(OUT, f"thumb_{len(times)}.png")
        r.filepath = p
        t0 = time.perf_counter()
        with override():
            bpy.ops.render.render(write_still=True)
        times.append(round((time.perf_counter() - t0) * 1000))
        pv.load(ob.name, p, "IMAGE")
    (r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, sc.camera,
     sc.display.shading.light, sc.display.shading.color_type) = keep
    THUMBS["pv"] = pv
    NUM["thumbnail_ms_software_gl"] = times
    log("thumbnails", times)
    return 0.5


@step
def s_open():
    bpy.context.window_manager.fr0580.pick = "cam:Front right"
    with override():
        r = bpy.ops.fresing.proto0580_window("INVOKE_DEFAULT")
    check("the Cameras window opens", r == {"FINISHED"}, str(r))
    with override():
        bpy.ops.fresing.proto0580_look()
    return 2.0


def _window():
    fw = mod("blender.form_window")
    w = fw.windows("fresing.proto0580_window")
    return w[0] if w else None


def _shots(name):
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()
    full = shot(name + "_screen")
    w = _window()
    if w is not None:
        crop(full, name + "_window", w.x, w.y, w.width, w.height)
        NUM.setdefault("window_px", (w.x, w.y, w.width, w.height))
    return full


@step
def s_wait_window():
    if _window() is None:
        return "wait"
    return 1.5


@step
def s_pic_still():
    _shots("still")
    return 0.5


@step
def s_take():
    """Proof 1: Take the current view, one Ctrl+Z."""
    sc = bpy.context.scene
    ob = cam("Front right")
    before = ob.matrix_world.copy()
    win, area, region = main_ui()
    rv3d = area.spaces.active.region_3d
    rv3d.view_perspective = "PERSP"
    c, size = S["centre"], S["size"]
    eye = c + Vector((-0.9, -1.3, 0.45)) * size
    rv3d.view_rotation = (c - eye).to_track_quat("-Z", "Y")
    rv3d.view_distance = (c - eye).length
    rv3d.view_location = c
    area.tag_redraw()
    S["take_eye"] = eye
    S["take_before"] = before
    return 0.8


@step
def s_take_do():
    ob = cam("Front right")
    eye = S["take_eye"]
    before = S["take_before"]
    with override():
        t0 = time.perf_counter()
        r = bpy.ops.fresing.proto0580_take("EXEC_DEFAULT", True)
        NUM["take_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    got = ob.matrix_world.copy()
    check("Take the current view: the camera at the view's eye", r == {"FINISHED"} and same(got, Matrix.Translation(eye)) < 1e-4,
          f"{same(got, Matrix.Translation(eye)) * 1000:.3f} mm")
    S["take_before"], S["take_after"] = before, got
    return 0.5


@step
def s_take_undo():
    undo()
    return 0.5


@step
def s_take_check():
    ob = cam("Front right")
    d = same(ob.matrix_world, S["take_before"])
    check("… one Ctrl+Z puts the camera back", d < 1e-5, f"{d * 1000:.3f} mm from where it was")
    NUM["take_one_undo_mm"] = round(d * 1000, 4)
    return 0.5


@step
def s_steer_start():
    """Proof 2: Steer – start (the view leaves the camera with the same eye)."""
    sc = bpy.context.scene
    bpy.context.window_manager.fr0580.pick = "cam:Hero low"
    ob = cam("Hero low")
    with override():
        bpy.ops.fresing.proto0580_look()
    S["steer_before"] = ob.matrix_world.copy()
    return 0.8


@step
def s_steer_start2():
    with override():
        bpy.ops.fresing.proto0580_steer("EXEC_DEFAULT")
    main_ui()[1].tag_redraw()
    return 0.8


@step
def s_steer_start3():
    ob = cam("Hero low")
    win, area, region = main_ui()
    rv3d = area.spaces.active.region_3d
    eye = rv3d.view_matrix.inverted()
    d = same(eye, ob.matrix_world)
    ang = mod("blender.camera_path").angle_between(eye, ob.matrix_world)
    check("Steer starts with the view at the camera's eye", d < 1e-4 and ang < 0.01, f"{d * 1000:.3f} mm, {ang:.4f}°")
    area.tag_redraw()
    return 1.0


@step
def s_steer_pic():
    full = _shots("steer")
    win, area, region = main_ui()
    crop(full, "steer_view", region.x, region.y, region.width, region.height)
    fp = S.get("frame_px")
    check("… the picture's frame is drawn inside the view", fp is not None and all(
        0 <= x <= region.width and 0 <= y <= region.height for x, y in fp), str(fp))
    return 0.5


@step
def s_steer_moves():
    """Three view moves (turn, pan, zoom) – Blender's own view operators, as the app's view moves end in."""
    with override():
        bpy.ops.view3d.view_orbit(angle=math.radians(15), type="ORBITLEFT")
    return 0.4


@step
def s_steer_moves2():
    with override():
        bpy.ops.view3d.view_pan(type="PANRIGHT")
    return 0.4


@step
def s_steer_moves3():
    with override():
        bpy.ops.view3d.zoom(delta=1)
    main_ui()[1].tag_redraw()
    return 0.8


@step
def s_steer_done():
    win, area, region = main_ui()
    rv3d = area.spaces.active.region_3d
    S["steer_view"] = rv3d.view_matrix.inverted().copy()
    with override():
        r = bpy.ops.fresing.proto0580_steer("EXEC_DEFAULT", True, done=1)
    ob = cam("Hero low")
    d = same(ob.matrix_world, S["steer_view"])
    check("Done: the camera at the steered eye", r == {"FINISHED"} and d < 1e-4, f"{d * 1000:.3f} mm")
    NUM["steer_moved_m"] = round(same(ob.matrix_world, S["steer_before"]), 3)
    return 0.5


@step
def s_steer_undo():
    undo()
    return 0.5


@step
def s_steer_check():
    ob = cam("Hero low")
    d = same(ob.matrix_world, S["steer_before"])
    check("… after three view moves ONE Ctrl+Z puts the camera back", d < 1e-5, f"{d * 1000:.3f} mm")
    return 0.5


@step
def s_lock_start():
    """Proof 3: Blender's own Lock Camera to View – three view moves through the camera."""
    ob = cam("Top") or cam("From above")
    sc = bpy.context.scene
    with override():
        bpy.ops.fresing.proto0580_pick(key="cam:" + ob.name)
    push("before lock")
    win, area, region = main_ui()
    space = area.spaces.active
    space.lock_camera = True
    space.region_3d.view_perspective = "CAMERA"
    S["lock_before"] = ob.matrix_world.copy()
    S["lock_cam"] = ob.name
    return 0.5


@step
def s_lock_moves():
    with override():
        bpy.ops.view3d.view_orbit(angle=math.radians(15), type="ORBITLEFT")
    return 0.3


@step
def s_lock_moves2():
    with override():
        bpy.ops.view3d.view_pan(type="PANRIGHT")
    return 0.3


@step
def s_lock_moves3():
    with override():
        bpy.ops.view3d.zoom(delta=1)
    ob = cam(S["lock_cam"])
    NUM["lock_moved_m"] = round(same(ob.matrix_world, S["lock_before"]), 3)
    check("Lock Camera to View moves the camera with the view", NUM["lock_moved_m"] > 0.01, f"{NUM['lock_moved_m']} m")
    S["lock_undos"] = 0
    return 0.5


@step
def s_lock_undo():
    """Ctrl+Z until the camera is back (each press its own step: "wait" repeats this step a second later)."""
    ob = cam(S["lock_cam"])
    if same(ob.matrix_world, S["lock_before"]) < 1e-5 or S["lock_undos"] >= 6:
        NUM["lock_undos_needed"] = S["lock_undos"]
        check("Lock Camera to View: Ctrl+Z presses to get the camera back", S["lock_undos"] < 6, str(S["lock_undos"]))
        return 0.3
    undo()
    S["lock_undos"] += 1
    log("lock undo", S["lock_undos"], f"{same(cam(S['lock_cam']).matrix_world, S['lock_before']):.3f} m away")
    return "wait"


@step
def s_client():
    """Proof 4: the Client view's lock against Lock Camera to View."""
    sc = bpy.context.scene
    ws = mod("blender.workspaces")
    win, area, region = main_ui()
    area.spaces.active.lock_camera = False
    try:
        ws.switch(sc, "Client view")
    except Exception as exc:  # noqa: BLE001
        log("switch failed", exc)
    return 2.0


@step
def s_client2():
    sc = bpy.context.scene
    lock = mod("blender.lock")
    ob = cam(S["lock_cam"])
    log("lock on:", lock.ON[0], "camera locked:", tuple(ob.lock_location))
    win, area, region = main_ui()
    space = area.spaces.active
    space.lock_camera = True
    space.region_3d.view_perspective = "CAMERA"
    S["client_before"] = ob.matrix_world.copy()
    with override():
        bpy.ops.view3d.view_orbit(angle=math.radians(15), type="ORBITLEFT")
        bpy.ops.view3d.zoom(delta=1)
    return 0.5


@step
def s_client3():
    ob = cam(S["lock_cam"])
    d = same(ob.matrix_world, S["client_before"])
    NUM["client_lock_camera_moved_m"] = round(d, 4)
    check("Client view: Lock Camera to View does not move a locked camera", d < 1e-5, f"{d:.4f} m")
    win, area, region = main_ui()
    area.spaces.active.lock_camera = False
    mod("blender.workspaces").switch(bpy.context.scene, "All functions")
    return 2.0


@step
def s_pic_path():
    sc = bpy.context.scene
    a = sc.fresing.animations[S["anim"]]
    i = next(i for i, b in enumerate(a.blocks) if b.camera_mode == "PATH")
    with override():
        bpy.ops.fresing.proto0580_pick(key=f"step:{a.name}|{i}")
    win, area, region = main_ui()
    rv3d = area.spaces.active.region_3d
    rv3d.view_perspective = "PERSP"
    c, size = S["centre"], S["size"]
    pm = sum((Vector(p.co) for p in a.blocks[i].path_points), Vector()) / len(a.blocks[i].path_points)
    look = (c + pm) / 2
    eye = look + Vector((0.3, -1.0, 1.3)).normalized() * 3.6 * size
    rv3d.view_rotation = (look - eye).to_track_quat("-Z", "Y")
    rv3d.view_distance = (look - eye).length
    rv3d.view_location = look + rv3d.view_rotation @ Vector((-0.45 * size, 0.0, 0.0))
    mod("blender.camera_path").show_path(sc, a.blocks[i])
    sc.frame_set(animation_frame(a, 3.0))
    return 1.0


def animation_frame(a, sec):
    return mod("blender.animation").frame_of(a, sec)


@step
def s_pic_path2():
    from bpy_extras import view3d_utils
    win, area, region = main_ui()
    kind, it = picked(bpy.context.scene)
    log("picked", kind, it[1].camera_mode if kind == "step" else "", "size", S["size"])
    for p in it[1].path_points:
        log("point", tuple(round(v, 2) for v in p.co),
            view3d_utils.location_3d_to_region_2d(region, region.data, Vector(p.co)))
    _shots("path")
    return 0.5


@step
def s_point():
    """Proof 6: this point = the current view (the built camera follows)."""
    sc = bpy.context.scene
    a = sc.fresing.animations[S["anim"]]
    i = next(i for i, b in enumerate(a.blocks) if b.camera_mode == "PATH")
    b = a.blocks[i]
    win, area, region = main_ui()
    rv3d = area.spaces.active.region_3d
    c, size = S["centre"], S["size"]
    eye = c + Vector((-0.3, -1.7, 0.6)) * size
    rv3d.view_rotation = (c - eye).to_track_quat("-Z", "Y")
    rv3d.view_distance = (c - eye).length
    rv3d.view_location = c
    area.tag_redraw()
    S["point_eye"] = eye
    return 0.8


@step
def s_point_do():
    sc = bpy.context.scene
    a = sc.fresing.animations[S["anim"]]
    b = next(b for b in a.blocks if b.camera_mode == "PATH")
    eye = S["point_eye"]
    with override():
        t0 = time.perf_counter()
        r = bpy.ops.fresing.proto0580_point("EXEC_DEFAULT", True, k=1, what="set")
        NUM["point_from_view_ms"] = round((time.perf_counter() - t0) * 1000, 1)
    tour = mod("blender.tour")
    track = []
    keep = sc.frame_current
    for f in range(animation_frame(a, b.start), animation_frame(a, b.start + b.duration) + 1):
        sc.frame_set(f)
        track.append(tuple(mod("blender.rebake")._anim_camera().matrix_world.translation))
    sc.frame_set(keep)
    miss = tour._to_line(track, tuple(eye))
    NUM["point_passes_within_mm"] = round(miss * 1000, 2)
    check("this point = the current view: the built camera passes through it (no Build)", r == {"FINISHED"} and miss < 0.02,
          f"{miss * 1000:.1f} mm, {NUM['point_from_view_ms']} ms")
    return 0.5


@step
def s_pic_ride():
    sc = bpy.context.scene
    a = sc.fresing.animations[S["anim"]]
    i = next(i for i, b in enumerate(a.blocks) if b.camera_mode == "RIDE")
    with override():
        bpy.ops.fresing.proto0580_pick(key=f"step:{a.name}|{i}")
        bpy.ops.fresing.proto0580_look()
    sc.frame_set(animation_frame(a, 1.5))
    return 1.0


@step
def s_pic_ride2():
    _shots("ride")
    return 0.5


@step
def s_finish():
    failed = [r for r in RESULTS if not r[1]]
    log(f"RESULT {len(RESULTS) - len(failed)}/{len(RESULTS)} passed")
    with open(os.path.join(OUT, "results.json"), "w") as fh:
        json.dump({"checks": RESULTS, "numbers": NUM}, fh, indent=1, default=str)
    bpy.context.preferences.system.use_region_overlap = True
    LOG.close()
    bpy.ops.wm.quit_blender()
    return None


_i = [0]
_w = [0.0]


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
    if r == "wait":
        if not _w[0]:
            _w[0] = time.time()
        if time.time() - _w[0] > 300:
            check(fn.__name__ + " timeout", False)
            _i[0] += 1
            _w[0] = 0.0
        wiggle()
        return 1.0
    _w[0] = 0.0
    _i[0] += 1
    return r


bpy.app.timers.register(driver, first_interval=3.0, persistent=True)
