"""Task 0505: "Make lifting gear…" as a function window in the real app (Blender 5.2.3) – a prototype for pictures and
timings. Nothing here is in the extension: the operator is registered by this script.

    BLENDER_USER_RESOURCES=~/fr_user xvfb-run -a -s "-screen 0 2560x1440x24" \
        ~/blender-5.2.3/blender-5.2.3-linux-x64/blender --app-template fresing_render --enable-event-simulate \
        -p 0 0 2560 1440 --python tasks/0505/proto_app.py
Pictures and proto_app.log go to $UITEST_OUT (default /tmp/fr0505_app).
"""
import json
import os
import subprocess
import sys
import time
import traceback

import bpy
from bpy.props import EnumProperty, FloatProperty, StringProperty

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "tools"))
import form_shots  # noqa: E402
import proto_gear as PG  # noqa: E402

OUT = os.environ.get("UITEST_OUT", "/tmp/fr0505_app")
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "proto_app.log"), "w")
MODELS = os.path.join(HERE, "models")
S = {"t": {}}
ID = "fresing.p0505_make_gear"


def log(*a):
    msg = " ".join(str(x) for x in a)
    print("[0505]", msg, flush=True)
    LOG.write(msg + "\n")
    LOG.flush()


def pkg():
    import addon_utils
    return next((m.__name__ for m in addon_utils.modules() if m.__name__.endswith("fresing_render")), None)


def mod(name):
    import importlib
    return importlib.import_module(pkg() + ("." + name if name else ""))


# ---------------------------------------------------------------------------------------------------------------------
# what the window shows (module state: a prototype – the real one keeps it on the window manager)

G = {"file": "", "parts": 0, "tris": 0, "read_s": 0.0, "prop": None, "cog": (0, 0, 0), "mass": 0.0, "pic": None,
     "saved": "", "obs": []}


def _checks(d):
    p = G["prop"]
    if p is None:
        return []
    return PG.checks(p.top, p.bottom, d.wll or None, G["mass"] / 1000.0, G["cog"])


KINDS = [("FRAME", "Lifting frame", "Hangs from its top eye(s); loads hang from 3 or more points spread in plan"),
         ("SPREADER", "Spreader / lifting beam", "Hangs from its top eye(s); loads hang from 2 points in a line"),
         ("YOKE", "Yoke (one of several top holes)", "A beam with several top holes: you pick the hole the hook "
                                                     "takes, the others are spares"),
         ("TOOL", "Special tool", "Upending tool, clamp, pipe hook … – a top point and load points like the others, "
                                  "its own name in the plan")]


class P0505_OT_make_gear(bpy.types.Operator):
    """Makes lifting gear of your own from a STEP file or parts in this project: where it hangs, where loads hang
    from it, its WLL. Then use it once in this project or save it to your library"""
    bl_idname = ID
    bl_label = "Make lifting gear"
    bl_options = {"REGISTER", "UNDO"}

    source: EnumProperty(name="From", items=[("STEP", "A STEP file", "Read a STEP file of the gear"),
                                             ("PARTS", "Parts in this project", "The selected parts or sub-assembly")],
                         default="STEP")
    filepath: StringProperty(name="File", default="", subtype="FILE_PATH")
    kind: EnumProperty(name="Kind", items=KINDS, default="FRAME")
    wll: FloatProperty(name="WLL (t)", default=0.0, min=0.0, precision=2,
                       description="The working load limit on the item's plate or certificate. Required: the app "
                                   "never guesses it")
    name: StringProperty(name="Name", default="")
    keep: EnumProperty(name="Keep", items=[("ONCE", "Use once", "Kept in this project only (it opens on any PC)"),
                                           ("SAVE", "Save to my library", "Into your Lifting equipment folder, "
                                                                          "for every project")], default="ONCE")
    level: EnumProperty(name="Library", items=[("MINE", "Mine", ""), ("DEPT", "Department", ""),
                                              ("COMPANY", "Company", "")], default="MINE")

    def invoke(self, context, event):
        return mod("blender.form_window").open(self, context, width=560, height=1180, title="Make lifting gear",
                                               confirm="Use once")

    def draw(self, context):
        lay = self.layout
        d = self
        col = lay.column()
        # 1 the model
        col.label(text="1  The model", icon="IMPORT")
        r = col.row(align=True)
        r.prop(d, "source", expand=True)
        r = col.row(align=True)
        r.prop(d, "filepath", text="")
        if G["parts"]:
            col.label(text=f"{os.path.basename(G['file'])}: {G['parts']} parts, {G['tris']:,} triangles – read in "
                           f"{G['read_s']:.1f} s", icon="CHECKMARK")
        col.separator()
        # 2 kind
        col.label(text="2  What it is", icon="OUTLINER_OB_EMPTY")
        col.prop(d, "kind", text="")
        col.separator()
        # 3 points
        p = G["prop"]
        col.label(text="3  Where it hangs and where loads hang from it", icon="EMPTY_SINGLE_ARROW")
        box = col.box()
        if p is not None:
            box.label(text=f"Top – it hangs from ({sum(t.sure for t in p.top)} of {len(p.top)} ticked)")
            for t in p.top:
                rr = box.row()
                rr.label(text=f"{t.part}", icon="CHECKBOX_HLT" if t.sure else "CHECKBOX_DEHLT")
                rr.label(text=f"z {t.p[2]:+.2f} m")
            box.label(text=f"Bottom – loads hang from ({sum(b.sure for b in p.bottom)} ticked)")
            for b in p.bottom:
                rr = box.row()
                rr.label(text=f"{b.part}", icon="CHECKBOX_HLT" if b.sure else "CHECKBOX_DEHLT")
                rr.label(text=f"z {b.p[2]:+.2f} m" + (f"   own WLL {b.wll:g} t" if b.wll else ""))
            for part, why in p.left_out[:1]:
                rr = box.row()
                rr.enabled = False
                rr.label(text=f"{part}: {why}", icon="CHECKBOX_DEHLT")
            rr = box.row(align=True)
            rr.operator("wm.redraw_timer", text="Click another point…", icon="RESTRICT_SELECT_OFF")
            rr.operator("wm.redraw_timer", text="Point's own WLL…")
        col.separator()
        # 4 WLL, mass, CoG
        col.label(text="4  Working load limit, mass, centre of gravity", icon="MOD_PHYSICS")
        r = col.row()
        r.alert = not d.wll
        r.prop(d, "wll")
        col.label(text=f"Own mass {G['mass'] / 1000:.2f} t, CoG {G['cog'][2] - _top_z():+.2f} m under the top eye "
                       f"– from the model (steel 7,850 kg/m³)", icon="INFO")
        col.separator()
        # 5 name + picture
        col.label(text="5  Name and picture", icon="IMAGE_DATA")
        col.prop(d, "name")
        if G["pic"] is not None:
            col.template_icon(icon_value=G["pic"].icon_id, scale=7.0)
        col.separator()
        # checks
        ch = _checks(d)
        cb = col.box()
        if not ch:
            cb.label(text="Checks: all good", icon="CHECKMARK")
        for lvl, words in ch:
            mod("blender.ui").wrap(cb, context, words, icon="ERROR" if lvl == "red" else "INFO", alert=lvl == "red")
        col.separator()
        # 6 keep
        col.label(text="6  Keep it", icon="FILE_TICK")
        r = col.row()
        r.prop(d, "keep", expand=True)
        if d.keep == "SAVE":
            r = col.row()
            r.prop(d, "level", expand=True)
        if G["saved"]:
            col.label(text=G["saved"], icon="CHECKMARK")

    def execute(self, context):
        return {"FINISHED"}


def _top_z():
    p = G["prop"]
    t = [t for t in (p.top if p else []) if t.sure]
    return t[0].p[2] if t else 0.0


# ---------------------------------------------------------------------------------------------------------------------
# steps

def main_win():
    sm = mod("blender.ops_setup")
    return next(w for w in bpy.context.window_manager.windows if not sm.tab_of(w))


def view():
    win = main_win()
    area = max((a for a in win.screen.areas if a.type == "VIEW_3D"), key=lambda a: a.width * a.height)
    return win, area, next(r for r in area.regions if r.type == "WINDOW")


def override():
    win, area, region = view()
    return bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region, scene=win.scene)


def shot(name):
    path = os.path.join(OUT, name + ".png")
    subprocess.run(["import", "-window", "root", path], check=False)
    return path


def redraw():
    for win in bpy.context.window_manager.windows:
        for area in win.screen.areas:
            area.tag_redraw()


def wins():
    return mod("blender.form_window").windows(ID)


def parts_now():
    import numpy as np
    build = mod("blender.build")
    out = []
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH" or build.PROP_NAME not in ob or ob.get("fr_0505"):
            continue
        flat = list(ob.data.get("fr_axes", []))
        axes = [(flat[i:i + 3], flat[i + 3:i + 6], flat[i + 6]) for i in range(0, len(flat), 7)]
        M = np.array(ob.matrix_world)
        c = np.array([M @ np.r_[list(v), 1.0] for v in ob.bound_box])[:, :3]
        out.append((ob, PG.Part(str(ob.get(build.PROP_NAME, ob.name)), M, axes, c.min(0), c.max(0))))
    return out


def markers(prop, cog):
    """Proposed points in the view: green = top, blue = bottom, orange = CoG, names shown."""
    for ob in [o for o in bpy.data.objects if o.get("fr_0505")]:
        bpy.data.objects.remove(ob)
    mats = {}
    for key, rgba in (("top", (0.1, 0.8, 0.2, 1)), ("bottom", (0.1, 0.4, 1.0, 1)), ("cog", (1.0, 0.5, 0.0, 1)),
                      ("off", (0.6, 0.6, 0.6, 1))):
        m = bpy.data.materials.get("FR 0505 " + key) or bpy.data.materials.new("FR 0505 " + key)
        m.diffuse_color = rgba
        mats[key] = m
    import bmesh
    def ball(name, p, key, r=0.07):
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=r)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mats[key])
        ob = bpy.data.objects.new(name, me)
        ob.location = p
        ob["fr_0505"] = 1
        ob.show_name = True
        ob.show_in_front = True
        bpy.context.scene.collection.objects.link(ob)
    for t in prop.top:
        ball(f"TOP {t.part}", t.p, "top" if t.sure else "off")
    for i, b in enumerate(prop.bottom):
        ball(f"LOAD {i + 1} {b.part}", b.p, "bottom" if b.sure else "off")
    ball("CoG", tuple(cog), "cog", 0.09)


def read_model(path):
    S["t0"] = time.perf_counter()
    with override():
        r = bpy.ops.fresing.import_step(filepath=path, quality="draft")
    log("import", path, r)


def after_read(path, kind, wll, name):
    G["file"] = path
    G["read_s"] = time.perf_counter() - S["t0"]
    t = time.perf_counter()
    pp = parts_now()
    prop = PG.propose([p for _o, p in pp])
    t_find = time.perf_counter() - t
    t = time.perf_counter()
    BL = mod("blender.lifting")
    LD = mod("core.lifting_load")
    import numpy as np
    items = []
    for ob, _p in pp:
        sol = BL._solid_of(ob)
        M = np.array(ob.matrix_world)
        items.append((sol.volume * abs(float(np.linalg.det(M[:3, :3]))) * 7850.0, (M @ np.r_[sol.centroid, 1.0])[:3]))
    m, cog = LD.combine(items)
    t_mass = time.perf_counter() - t
    PG.pick_top(prop.top, cog)
    G.update(parts=len(pp), tris=sum(len(o.data.polygons) for o, _p in pp), prop=prop, cog=tuple(cog), mass=m,
             obs=[o for o, _p in pp])
    t = time.perf_counter()
    pic = os.path.join(OUT, os.path.basename(path)[:-5] + "_pic.png")
    _picture(pp, pic)
    t_pic = time.perf_counter() - t
    if G["pic"] is None:
        import bpy.utils.previews
        S["pcoll"] = bpy.utils.previews.new()
    key = os.path.basename(pic)
    G["pic"] = S["pcoll"].load(key, pic, "IMAGE")
    G["pic"].icon_size[:]
    markers(prop, cog)
    S["t"][os.path.basename(path)] = {"read_s": round(G["read_s"], 2), "find_s": round(t_find, 4),
                                      "mass_cog_s": round(t_mass, 4), "picture_s": round(t_pic, 2),
                                      "parts": len(pp), "triangles": G["tris"], "mass_kg": round(m, 1)}
    log("timings", json.dumps(S["t"][os.path.basename(path)]))
    d = mod("blender.form_window").data(ID)
    if d is not None:
        d.filepath, d.kind, d.wll, d.name = path, kind, wll, name


def _picture(pp, path, px=512):
    """The item's own picture: a Workbench render from front-right-above on a transparent ground (0503 owns the real
    picture maker)."""
    import numpy as np
    from mathutils import Vector
    sc = bpy.context.scene
    pts = np.array([np.array(o.matrix_world) @ np.r_[list(v), 1.0] for o, _p in pp for v in o.bound_box])[:, :3]
    lo, hi = pts.min(0), pts.max(0)
    c, size = (lo + hi) / 2, float(np.linalg.norm(hi - lo))
    hidden = [o for o in sc.objects if o not in [x for x, _p in pp] and not o.hide_render]
    for o in hidden:
        o.hide_render = True
    cam = bpy.data.cameras.new("FR gear picture")
    co = bpy.data.objects.new("FR gear picture", cam)
    sc.collection.objects.link(co)
    dv = Vector((1.0, -1.4, 0.9)).normalized()
    co.location = Vector(c) + dv * size * 1.45
    co.rotation_euler = (-dv).to_track_quat("-Z", "Y").to_euler()
    r = sc.render
    old = (sc.camera, r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath,
           r.film_transparent)
    sc.camera, r.engine = co, "BLENDER_WORKBENCH"
    r.resolution_x = r.resolution_y = px
    r.resolution_percentage, r.filepath, r.film_transparent = 100, path, True
    try:
        bpy.ops.render.render(write_still=True)
    finally:
        sc.camera, r.engine, r.resolution_x, r.resolution_y, r.resolution_percentage, r.filepath, \
            r.film_transparent = old
        bpy.data.objects.remove(co)
        bpy.data.cameras.remove(cam)
        for o in hidden:
            o.hide_render = False


def frame_view():
    win, area, _r = view()
    for o in bpy.context.view_layer.objects:
        o.select_set(o in G["obs"] or bool(o.get("fr_0505")))
    with override():
        bpy.ops.view3d.view_selected()
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    r3 = area.spaces.active.region_3d
    r3.view_distance *= 1.45
    sp = area.spaces.active
    sp.shading.type = "SOLID"
    sp.shading.color_type = "MATERIAL"
    sp.overlay.show_floor = True


STEPS = []


def step(fn):
    STEPS.append(fn)
    return fn


def wait(name, cond, seconds=60.0):
    def fn():
        if "tw" not in S:
            S["tw"] = time.time()
        try:
            ok = cond()
        except Exception:  # noqa: BLE001
            ok = False
        if ok or time.time() - S["tw"] > seconds:
            log("wait", name, ok, f"{time.time() - S.pop('tw'):.1f} s")
            return 0.5
        redraw()
        return "again"
    STEPS.append(fn)


@step
def s_start():
    win, area, _r = view()
    win.event_simulate(type="ESC", value="PRESS", x=area.x + 30, y=area.y + 30)
    win.event_simulate(type="ESC", value="RELEASE", x=area.x + 30, y=area.y + 30)
    p = mod("blender.prefs").get()
    p.window_places = ""
    mod("blender.lifting").set_understood(True)
    bpy.context.preferences.system.use_region_overlap = False
    mod("blender.workspaces").use_all(bpy.context.scene)
    bpy.utils.register_class(P0505_OT_make_gear)
    return 1.0


def model_steps(key, kind, wll, name, shots):
    path = os.path.join(MODELS, key + ".step")


    def s_read():
        mod("blender.workspaces").use_all(bpy.context.scene)
        bpy.context.scene.fresing.out_folder = OUT
        read_model(path)
        return 0.2
    STEPS.append(s_read)
    wait(f"{key} read", lambda: len(parts_now()) >= 3, 120)

    def s_after():
        after_read(path, kind, wll, name)
        frame_view()
        if not wins():
            with override():
                bpy.ops.fresing.p0505_make_gear("INVOKE_DEFAULT")
        return 1.0
    STEPS.append(s_after)
    wait(f"{key} window", lambda: form_shots.ready_one(wins()), 30)

    def s_fill():
        d = mod("blender.form_window").data(ID)
        d.filepath, d.kind, d.wll, d.name = path, kind, 0.0, name
        frame_view()
        return 1.5
    STEPS.append(s_fill)
    for label, fn in shots:
        def s_shot(label=label, fn=fn):
            if fn:
                fn(mod("blender.form_window").data(ID))
            redraw()
            return 1.2
        STEPS.append(s_shot)

        def s_take(label=label):
            p = shot(label)
            form_shots.crop(p, wins()[0], os.path.join(OUT, label + "_window.png"), trim=False)
            log("shot", label, wins()[0].x, wins()[0].y, wins()[0].width, wins()[0].height)
            return 0.3
        STEPS.append(s_take)


def _typed(v):
    def f(d):
        d.wll = v
    return f


def _hook_low(d):
    d.wll = 12.0
    G["prop"].bottom[2].wll = 2.5


def _save(d):
    d.wll = 12.0
    G["prop"].bottom[2].wll = None
    d.keep = "SAVE"
    G["saved"] = "Saved: Mine › Lifting equipment › HF-12 H-frame (.json, .step, .png – 383 KB)"


WHICH = os.environ.get("P0505_MODEL", "hframe")
if WHICH == "hframe":
    model_steps("hframe", "FRAME", 12.0, "HF-12 H-frame",
            [("01_hframe_proposed", None), ("02_hframe_wll", _typed(12.0)), ("03_hframe_point_wll", _hook_low),
             ("04_hframe_saved", _save)])
if WHICH == "yoke":
    model_steps("yoke", "YOKE", 8.0, "YK-3 yoke", [("05_yoke_proposed", _typed(8.0))])
if WHICH == "beam":
    model_steps("beam", "SPREADER", 10.0, "LB-6 lifting beam", [("06_beam_proposed", _typed(10.0))])


@step
def s_end():
    with open(os.path.join(OUT, f"timings_{WHICH}.json"), "w") as fh:
        json.dump(S["t"], fh, indent=1)
    log("done")
    bpy.ops.wm.quit_blender()


def tick():
    if not STEPS:
        return None
    fn = STEPS[0]
    try:
        r = fn()
    except Exception:  # noqa: BLE001
        log("ERROR in", fn.__name__, traceback.format_exc())
        STEPS.clear()
        bpy.ops.wm.quit_blender()
        return None
    if r == "again":
        return 0.25
    STEPS.pop(0)
    return r


bpy.app.timers.register(tick, first_interval=4.0)
