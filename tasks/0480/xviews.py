"""Task 0480 – prototype of the owner's "Exploded views" window (findings only, never shipped).

Loaded into the real app (or Blender as a Python module) by ``proto_app.py`` / ``measure.py``; ``register()`` adds
everything below under names that start with ``fr_xv`` / ``FRXV`` so nothing of the app is touched.

What it does (the lead's C+ of the brief):

* **Named exploded views** – ``scene.fr_xv.views`` (New / Duplicate / Rename / Delete). A view says what it explodes
  (``target``: a sub-assembly's part ID, '' = the whole model), the **kind** (along the stack, radial, by assembly
  level, along X / Y / Z) and one **Spread**.
* **Explode** works the places out from the CAD places every time (never from where the parts stand now, so a second
  press never explodes the exploded state – 0305's "cumulative Explode").
* **A move per part or sub-assembly** – ``view.parts``: the part ID, an offset **in its parent sub-assembly's frame**
  (metres) and "keep in place". A moved row *replaces* the Explode's place for that piece (the user's move wins when
  Explode is pressed again); a sub-assembly moved carries its parts (they are its children in Blender), and parts move
  inside it.
* **One slider 0 … 100 %** (``scene.fr_xv.position``): every piece at ``position x offset`` – what an animation step,
  a still, a turntable, the Client view and the web page would play.
* **Saved = choices only** (kind, spread, target, the rows); every place is worked out again from them. The places
  written into Blender are derived (put back to the CAD place by ``reset``).

Only the view's pieces are touched (the owner's big-model rule): the plan walks the target's own branch through one
parent → children map (``tree_maps.Maps``), never the whole scene per piece.
"""
from __future__ import annotations

import math
import time

import bpy
import numpy as np
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty,
                       IntProperty, PointerProperty, StringProperty)
from mathutils import Matrix, Vector

APP = None          # the app's package (fresing_render or the installed name), set by register()
STATS = {}          # timings of the last operations (measure.py reads them)


def _app(name):
    import importlib
    return importlib.import_module(APP + "." + name)


# ---------------------------------------------------------------------------------------------------------------
# saved choices (the proposal's fields; here on Scene.fr_xv so the app's own fields stay as they are)
# ---------------------------------------------------------------------------------------------------------------

KINDS = [("STACK", "Along the stack", "The pieces spread along the line they are stacked on (a shaft with its "
          "bearings, a column of plates) until none overlaps another, with Spread x a gap between them", 0),
         ("RADIAL", "Radial", "Each piece moves straight away from the middle of the whole, Spread x its distance", 1),
         ("LEVELS", "By assembly level", "Sub-assemblies move apart from each other, and the parts of each move "
          "apart inside it (relative to their sub-assembly)", 2),
         ("X", "Along X", "Like Along the stack, along the model's X", 3),
         ("Y", "Along Y", "Like Along the stack, along the model's Y", 4),
         ("Z", "Along Z", "Like Along the stack, along the model's Z", 5)]


def _changed(self, context):
    if not context.scene.fr_xv.quiet:
        show(context.scene)


class FRXVPart(bpy.types.PropertyGroup):
    uid: StringProperty()                                        # the part's identity (fr_uid; 0345 keeps it)
    offset: FloatVectorProperty(size=3, subtype="TRANSLATION", unit="LENGTH", update=_changed)   # parent's frame
    keep: BoolProperty(name="Keep in place", update=_changed,
                       description="This piece stays where the CAD file has it, whatever Explode does")


class FRXView(bpy.types.PropertyGroup):
    name: StringProperty(default="Exploded view")
    target: StringProperty()                                     # uid of the sub-assembly ('' = the whole model)
    kind: EnumProperty(name="Kind", items=KINDS, default="STACK", update=_changed)
    spread: FloatProperty(name="Spread", default=1.0, min=0.0, soft_max=3.0, update=_changed,
                          description="How far the pieces move apart")
    parts: CollectionProperty(type=FRXVPart)


class FRXVScene(bpy.types.PropertyGroup):
    views: CollectionProperty(type=FRXView)
    index: IntProperty(default=-1, update=_changed)
    position: FloatProperty(name="Shown", default=100.0, min=0.0, max=100.0, subtype="PERCENTAGE", update=_changed,
                            description="How far the view is exploded: 0 % = as the CAD file has it, 100 % = the "
                                        "exploded view")
    # the window's state (not a choice of the project: would live on the window manager in the build)
    clicked: StringProperty()        # the part ID the user clicked last
    current: StringProperty()        # the piece the window's row is about (the clicked part or one of its parents)
    quiet: BoolProperty()
    touched: StringProperty()        # uids the last show() moved (derived; reset puts them back)


# ---------------------------------------------------------------------------------------------------------------
# the model: one map per operation
# ---------------------------------------------------------------------------------------------------------------

class Model:
    """Maps of one operation: uid -> object, parent -> model children (via tree_maps, one pass each)."""

    def __init__(self, scene):
        build = _app("blender.build")
        self.build = build
        t = time.perf_counter()
        self.by_uid = {}
        for ob in scene.objects:
            k = ob.get(build.PROP_KIND)
            if k in build.MODEL_KINDS:
                self.by_uid.setdefault(ob.get(build.PROP_UID, ob.name), ob)
        self.maps = _app("blender.tree_maps").Maps()
        STATS["maps_s"] = time.perf_counter() - t

    def kids(self, ob):
        b = self.build
        return [c for c in self.maps.children(ob)
                if c.get(b.PROP_KIND) in b.MODEL_KINDS and not c.get(b.PROP_EXCLUDED)]

    def target(self, scene, view):
        if view.target and view.target in self.by_uid:
            return self.by_uid[view.target]
        roots = self.build.model_roots(scene)
        return _app("blender.logic").top_level(roots[0]) if roots else None

    def is_merged(self, ob):
        return bool(ob.get("fr_merged"))


def rest_local(ob) -> Matrix:
    """The piece's matrix in its parent's frame with no move (matrix_parent_inverse @ rest basis)."""
    build = _app("blender.build")
    rb = ob.get(build.PROP_REST_BASIS) or ob.get(build.PROP_CAD_BASIS)
    basis = build.list_to_mat(rb) if rb else ob.matrix_basis.copy()
    return ob.matrix_parent_inverse @ basis


def _corners(ob, model, rel: Matrix, out: list):
    """World-free corners of ``ob``'s parts in the frame ``rel`` maps into (recursive over the branch)."""
    if ob.type == "MESH":
        m = np.array(rel)
        bb = np.array([c[:] for c in ob.bound_box])
        out.append(bb @ m[:3, :3].T + m[:3, 3])
    for c in model.kids(ob):
        _corners(c, model, rel @ rest_local(c), out)


def _box(ob, model, rel):
    pts = []
    _corners(ob, model, rel, pts)
    if not pts:
        return None
    p = np.concatenate(pts)
    return p.min(axis=0), p.max(axis=0)


# ---------------------------------------------------------------------------------------------------------------
# the plan: piece -> offset in its parent's frame
# ---------------------------------------------------------------------------------------------------------------

def _main_axis(centres: np.ndarray, sizes: np.ndarray) -> np.ndarray:
    """The line the pieces are stacked on: the direction the centres spread most (weighted by size)."""
    if len(centres) < 2:
        return np.array([0.0, 0.0, 1.0])
    c = centres - np.average(centres, axis=0, weights=sizes)
    cov = (c * sizes[:, None]).T @ c
    w, v = np.linalg.eigh(cov)
    a = v[:, int(np.argmax(w))]
    k = int(np.argmax(np.abs(a)))            # sign: the biggest component positive
    return a if a[k] > 0 else -a


def _explode_pieces(pieces, boxes, kind: str, spread: float) -> list:
    """Offsets (np 3-vectors) for ``pieces`` whose boxes are in their common parent's frame."""
    lo = np.array([b[0] for b in boxes])
    hi = np.array([b[1] for b in boxes])
    centres = (lo + hi) / 2
    sizes = np.prod(np.maximum(hi - lo, 1e-6), axis=1)
    whole = np.linalg.norm(hi.max(axis=0) - lo.min(axis=0))
    if kind in ("RADIAL", "LEVELS"):
        c0 = np.average(centres, axis=0, weights=sizes)
        big = int(np.argmax(sizes))
        out = []
        for i, c in enumerate(centres):
            d = c - c0
            n = np.linalg.norm(d)
            if i == big or n < 1e-9:
                out.append(np.zeros(3))
            else:   # at least a share of the whole's size, so a piece close to the middle still comes out
                out.append(d / n * max(n, 0.25 * whole) * spread)
        return out
    axis = {"X": np.array([1.0, 0, 0]), "Y": np.array([0, 1.0, 0]), "Z": np.array([0, 0, 1.0])}.get(kind)
    if axis is None:
        axis = _main_axis(centres, sizes)
    # along the axis: each piece's extent [a, b]; the biggest stays, the others are laid out in their order with a gap
    corners_t = []
    for b0, b1 in boxes:
        pts = np.array([[x, y, z] for x in (b0[0], b1[0]) for y in (b0[1], b1[1]) for z in (b0[2], b1[2])])
        t = pts @ axis
        corners_t.append((t.min(), t.max()))
    t_mid = np.array([(a + b) / 2 for a, b in corners_t])
    lengths = np.array([b - a for a, b in corners_t])
    gap = spread * 0.35 * float(np.median(lengths) if len(lengths) else 0.0) + spread * 0.02 * whole
    # pieces at the same place along the line (bolts round a flange) are one layer: they move together
    tol = 1e-4 + 1e-3 * float(np.median(lengths) if len(lengths) else 0.0)
    layers = []                                   # [(a, b, [piece indices])]
    for i in np.argsort(t_mid):
        a, b = corners_t[i]
        if layers and abs(a - layers[-1][0]) < tol and abs(b - layers[-1][1]) < tol:
            layers[-1][2].append(int(i))
        else:
            layers.append((a, b, [int(i)]))
    big = int(np.argmax(sizes))
    k = next(n for n, L in enumerate(layers) if big in L[2])
    shift = np.zeros(len(pieces))
    end = layers[k][1]
    for a, b, idx in layers[k + 1:]:             # above the biggest, one layer after another
        sh = max(0.0, end + gap - a) if spread > 0 else 0.0
        shift[idx] = sh
        end = b + sh
    start = layers[k][0]
    for a, b, idx in reversed(layers[:k]):        # below it
        sh = min(0.0, start - gap - b) if spread > 0 else 0.0
        shift[idx] = sh
        start = a + sh
    return [axis * s for s in shift]


def plan(scene, view, model: Model | None = None) -> dict:
    """{object: (offset Vector in its parent's frame, why)} – Explode's places, then the user's rows on top."""
    t0 = time.perf_counter()
    model = model or Model(scene)
    target = model.target(scene, view)
    out = {}
    if target is None:
        return out

    def explode_children(parent, kind, spread, depth):
        kids = [c for c in model.kids(parent)]
        if len(kids) < 2:
            return
        boxes, keep = [], []
        for c in kids:
            bx = _box(c, model, rest_local(c))
            if bx is not None:
                boxes.append(bx)
                keep.append(c)
        if len(keep) < 2:
            return
        offs = _explode_pieces(keep, boxes, kind, spread)
        for c, o in zip(keep, offs):
            if np.linalg.norm(o) > 1e-9:
                out[c] = (Vector(o.tolist()), "explode")
        if kind == "LEVELS" and depth < 1:
            for c in keep:
                if c.get(model.build.PROP_KIND) == "assembly" and not model.is_merged(c):
                    explode_children(c, "RADIAL", spread * 0.6, depth + 1)

    explode_children(target, view.kind, view.spread, 0)
    for row in view.parts:
        ob = model.by_uid.get(row.uid)
        if ob is None:
            continue                                  # a part the model no longer has: its row waits (or is dropped)
        out[ob] = (Vector((0, 0, 0)) if row.keep else Vector(row.offset), "keep" if row.keep else "moved")
    STATS["plan_s"] = time.perf_counter() - t0
    STATS["plan_pieces"] = len(out)
    return out


# ---------------------------------------------------------------------------------------------------------------
# showing it (derived places) and putting the CAD places back
# ---------------------------------------------------------------------------------------------------------------

_PLAN = {"key": None, "plan": None, "model": None}


def active_view(scene):
    x = scene.fr_xv
    return x.views[x.index] if 0 <= x.index < len(x.views) else None


def _key(view):
    return (view.name, view.target, view.kind, round(view.spread, 6),
            tuple((r.uid, tuple(round(v, 7) for v in r.offset), r.keep) for r in view.parts))


def show(scene, position: float | None = None) -> int:
    """Put the active view's pieces at ``position`` (0 … 1; default the slider). Returns pieces placed."""
    t0 = time.perf_counter()
    x = scene.fr_xv
    view = active_view(scene)
    s = (x.position / 100.0) if position is None else position
    k = _key(view) if view else None
    if k != _PLAN["key"] or _PLAN["plan"] is None:
        _PLAN["model"] = Model(scene)
        _PLAN["plan"] = plan(scene, view, _PLAN["model"]) if view else {}
        _PLAN["key"] = k
    p = _PLAN["plan"]
    before = set(filter(None, x.touched.split("\n")))
    now = set()
    for ob, (off, _why) in p.items():
        try:
            ob.matrix_basis = ob.matrix_parent_inverse.inverted_safe() @ Matrix.Translation(off * s) @ rest_local(ob)
        except ReferenceError:
            continue
        now.add(ob.get("fr_uid", ob.name))
    gone = before - now
    if gone:
        model = _PLAN["model"] or Model(scene)
        for uid in gone:
            ob = model.by_uid.get(uid)
            if ob is not None:
                ob.matrix_basis = ob.matrix_parent_inverse.inverted_safe() @ rest_local(ob)
    x.touched = "\n".join(sorted(now))
    STATS["show_s"] = time.perf_counter() - t0
    STATS["show_pieces"] = len(now)
    return len(now)


def forget():
    _PLAN.update(key=None, plan=None, model=None)


def reset(scene) -> None:
    """Every piece the views moved back where the CAD file has it."""
    model = Model(scene)
    for uid in filter(None, scene.fr_xv.touched.split("\n")):
        ob = model.by_uid.get(uid)
        if ob is not None:
            ob.matrix_basis = ob.matrix_parent_inverse.inverted_safe() @ rest_local(ob)
    scene.fr_xv.touched = ""


# ---------------------------------------------------------------------------------------------------------------
# the clicked part, its levels, its way
# ---------------------------------------------------------------------------------------------------------------

def chain(scene, uid: str, model: Model | None = None) -> list:
    """[top-level piece … the clicked part] – the levels a click can mean (inside the model's top)."""
    model = model or Model(scene)
    ob = model.by_uid.get(uid)
    out = []
    build = model.build
    while ob is not None and ob.get(build.PROP_KIND) in build.MODEL_KINDS and not ob.get(build.PROP_ROOT):
        out.append(ob)
        ob = build.logical_parent(ob)
    out.reverse()
    # leave out the model's own top (the assembly the file is), as the app's click does
    logic = _app("blender.logic")
    if out:
        top = logic.top_level(logic.root_of(out[-1]))
        if top in out:
            out = out[out.index(top) + 1:] or out
    return out


def way_of(ob) -> tuple:
    """(name, unit vector in the parent's frame): the piece's round axis (its largest radius) else ''."""
    axes = ob.data.get("fr_axes") if ob.type == "MESH" else None
    if axes:
        a = np.array(list(axes), float).reshape(-1, 7)
        r = a[int(np.argmax(a[:, 6]))]
        d = rest_local(ob).to_3x3() @ Vector(r[3:6].tolist())
        if d.length > 1e-9:
            d.normalize()
            k = max(range(3), key=lambda i: abs(d[i]))
            if d[k] < 0:
                d = -d
            return "its round axis", d
    return "", None


def row_of(view, uid: str, make: bool = False):
    for r in view.parts:
        if r.uid == uid:
            return r
    if make:
        r = view.parts.add()
        r.uid = uid
        return r
    return None


# ---------------------------------------------------------------------------------------------------------------
# the overlay (a stub of 0476's "show these parts": green tint + the way as a yellow line)
# ---------------------------------------------------------------------------------------------------------------

_DRAW = {"handle": None, "batch": None, "line": None, "key": None}


def _draw():
    import gpu
    from gpu_extras.batch import batch_for_shader
    scene = bpy.context.scene
    if not hasattr(scene, "fr_xv"):
        return
    uid = scene.fr_xv.current
    if not uid:
        return
    model = _PLAN.get("model") or Model(scene)
    ob = model.by_uid.get(uid)
    if ob is None:
        return
    key = (uid, tuple(round(v, 6) for v in ob.matrix_world.translation))
    if _DRAW["key"] != key:
        tris = []
        stack = [ob]
        while stack:
            o = stack.pop()
            if o.type == "MESH" and o.visible_get():
                me = o.data
                me.calc_loop_triangles()
                co = np.empty(len(me.vertices) * 3, np.float32)
                me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3)
                idx = np.empty(len(me.loop_triangles) * 3, np.int32)
                me.loop_triangles.foreach_get("vertices", idx)
                m = np.array(o.matrix_world, np.float32)
                w = co @ m[:3, :3].T + m[:3, 3]
                tris.append(w[idx])
            stack.extend(model.kids(o))
        sh = gpu.shader.from_builtin("UNIFORM_COLOR")
        pts = np.concatenate(tris) if tris else np.zeros((0, 3), np.float32)
        _DRAW["batch"] = (sh, batch_for_shader(sh, "TRIS", {"pos": pts}))
        name, d = way_of(ob)
        if d is not None:
            pw = ob.parent.matrix_world.to_3x3() if ob.parent else Matrix.Identity(3)
            dw = (pw @ d).normalized()
            c = Vector(pts.mean(axis=0).tolist()) if len(pts) else ob.matrix_world.translation
            ext = float(np.linalg.norm(pts.max(axis=0) - pts.min(axis=0))) if len(pts) else 0.1
            ext = max(ext * 1.5, 0.3)              # long enough to read as "its way", whatever its size
            a, b = c - dw * ext, c + dw * ext
            _DRAW["line"] = (gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR"),
                             [a[:], b[:]])
        else:
            _DRAW["line"] = None
        _DRAW["key"] = key
    sh, batch = _DRAW["batch"]
    gpu.state.blend_set("ALPHA")
    gpu.state.depth_test_set("NONE")
    sh.bind()
    sh.uniform_float("color", (0.278, 0.608, 0.161, 0.45))        # Fresing Green #479B29 at 45 % (0476 / 0477)
    batch.draw(sh)
    if _DRAW["line"]:
        lsh, pts = _DRAW["line"]
        lb = batch_for_shader(lsh, "LINES", {"pos": pts})
        lsh.bind()
        region = bpy.context.region
        lsh.uniform_float("viewportSize", (region.width, region.height))
        lsh.uniform_float("lineWidth", 3.0)
        lsh.uniform_float("color", (1.0, 0.78, 0.10, 1.0))           # joint-arrow yellow #FFC71A
        lb.draw(lsh)
    gpu.state.blend_set("NONE")


def overlay(on: bool = True):
    if on and _DRAW["handle"] is None and not bpy.app.background:
        _DRAW["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW")
    elif not on and _DRAW["handle"] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW["handle"], "WINDOW")
        _DRAW["handle"] = None
    _DRAW["key"] = None


# ---------------------------------------------------------------------------------------------------------------
# the click: the active object changed (Blender's own click, the app's "Click selects" already ran)
# ---------------------------------------------------------------------------------------------------------------

_OWNER = object()


def _on_active():
    scene = bpy.context.scene
    ob = bpy.context.view_layer.objects.active
    if ob is None or not hasattr(scene, "fr_xv"):
        return
    uid = ob.get("fr_uid")
    if not uid:
        return

    def later():            # after the app's own handler (it may select the whole sub-assembly)
        x = scene.fr_xv
        x.clicked = uid
        levels = chain(scene, uid, _PLAN.get("model"))
        # one click = the level the app's "Click selects" picks: its whole sub-assembly (the top-level one), or the part
        pick = scene.fresing.pick_mode
        x.current = (levels[0] if (pick == "SUBASSEMBLY" and levels) else levels[-1]).get("fr_uid") if levels else uid
        _DRAW["key"] = None
        _redraw()
        return None
    later()          # at once: a timer here ran only after the next Python timer of the test (measured)


_LAST = {"key": None}


@bpy.app.handlers.persistent
def _on_depsgraph(scene, _dg=None):
    """Second trigger, as the app's handlers.py: the bus is only read at the next input event; a click updates the
    scene at once."""
    try:
        a = bpy.context.view_layer.objects.active
        key = (a.name, a.select_get()) if a is not None else None
    except (AttributeError, ReferenceError, RuntimeError):
        return
    if key != _LAST["key"]:
        _LAST["key"] = key
        if key is not None and key[1]:
            _on_active()


def _redraw():
    for w in bpy.context.window_manager.windows:
        for a in w.screen.areas:
            a.tag_redraw()


# ---------------------------------------------------------------------------------------------------------------
# operators
# ---------------------------------------------------------------------------------------------------------------

class FRXV_OT_window(bpy.types.Operator):
    """Exploded views: make one with a click, move any part or sub-assembly, keep it by name and open it again"""
    bl_idname = "fresing.xv_window"
    bl_label = "Exploded views"

    def invoke(self, context, event):
        overlay(True)
        return _app("blender.form_window").open(self, context, width=430, height=760, title="Exploded views",
                                                confirm=None, icon="FULLSCREEN_EXIT")

    def execute(self, context):
        return {"FINISHED"}

    def draw(self, context):
        draw_page(self.layout, context)


def draw_page(layout, context):
    scene = context.scene
    x = scene.fr_xv
    ui = _app("blender.ui")
    layout.label(text="Exploded views", icon="FULLSCREEN_EXIT")
    row = layout.row()
    row.template_list("FRXV_UL_views", "", x, "views", x, "index", rows=4)
    col = row.column(align=True)
    col.operator("fresing.xv_new", text="", icon="ADD")
    col.operator("fresing.xv_dup", text="", icon="DUPLICATE")
    col.operator("fresing.xv_remove", text="", icon="REMOVE")
    v = active_view(scene)
    if v is None:
        ui.hint(layout, context, "+ makes an exploded view of the whole model or of the sub-assembly you clicked")
        return
    model = _PLAN.get("model") or Model(scene)
    tgt = model.target(scene, v)
    box = layout.box()
    r = box.row()
    r.label(text=f"Explodes: {tgt.get('fr_name', tgt.name) if tgt else '-'}", icon="OUTLINER_OB_GROUP_INSTANCE")
    r.operator("fresing.xv_target", text="Use clicked", icon="EYEDROPPER")
    col = box.column()
    col.prop(v, "kind", text="Kind")
    col.prop(v, "spread", text="Spread", slider=True)
    sub = box.row()
    sub.scale_y = 1.4
    sub.operator("fresing.xv_explode", text="Explode", icon="FULLSCREEN_EXIT", depress=False)
    layout.prop(x, "position", text="Shown", slider=True)
    moved = sum(1 for p in v.parts if not p.keep)
    kept = sum(1 for p in v.parts if p.keep)
    layout.label(text=f"{moved} piece{'s' if moved != 1 else ''} moved by hand · {kept} kept in place",
                 icon="INFO")
    # the clicked part
    layout.separator()
    box = layout.box()
    if not x.clicked:
        box.label(text="Click a part in the 3D view to move it", icon="RESTRICT_SELECT_OFF")
        return
    levels = chain(scene, x.clicked, model)
    row = box.row(align=True)
    row.label(text="Level:")
    for lv in levels:
        uid = lv.get("fr_uid")
        op = row.operator("fresing.xv_level", text=lv.get("fr_name", lv.name)[:14],
                          depress=(uid == x.current))
        op.uid = uid
    cur = model.by_uid.get(x.current)
    if cur is None:
        return
    name = cur.get("fr_name", cur.name)
    if cur.get("fr_merged"):
        box.label(text=f"{name} is one object ({cur['fr_merged']} parts merged at import)", icon="INFO")
        box.label(text="It moves as a whole: its parts cannot come apart.")
    prow = row_of(v, x.current)
    way_name, way = way_of(cur)
    ent = _PLAN["plan"].get(cur) if _PLAN.get("plan") else None
    off = Vector(prow.offset) if (prow and not prow.keep) else (ent[0] if ent else Vector())
    state = "kept in place" if (prow and prow.keep) else ("moved by you" if prow else
                                                           ("placed by Explode" if ent else "not moved"))
    box.label(text=f"{name}: {off.length * 1000:.0f} mm, {state}", icon="OBJECT_DATA")
    if way is not None:
        box.label(text=f"Moves along {way_name}")
    col = box.column(align=True)
    sub = col.row(align=True)
    sub.scale_y = 1.3
    sub.operator("fresing.xv_drag", text="Drag in the view", icon="VIEW_PAN")
    if prow is not None:
        col.prop(prow, "offset", text="")
    r = box.row(align=True)
    r.operator("fresing.xv_reset_part", text="Reset this part", icon="LOOP_BACK")
    r.operator("fresing.xv_keep", text="Keep in place", icon="PINNED")


class FRXV_UL_views(bpy.types.UIList):
    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        layout.prop(item, "name", text="", emboss=False, icon="FULLSCREEN_EXIT")
        layout.label(text=f"{len(item.parts)} moved" if len(item.parts) else "")


class FRXV_OT_new(bpy.types.Operator):
    """New exploded view of the whole model"""
    bl_idname = "fresing.xv_new"
    bl_label = "New exploded view"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        x = context.scene.fr_xv
        v = x.views.add()
        v.name = f"Exploded view {len(x.views)}"
        x.quiet = True
        x.index = len(x.views) - 1
        x.quiet = False
        explode(context.scene)
        return {"FINISHED"}


class FRXV_OT_dup(bpy.types.Operator):
    """Copy the selected exploded view"""
    bl_idname = "fresing.xv_dup"
    bl_label = "Duplicate"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        x = context.scene.fr_xv
        v0 = active_view(context.scene)
        if v0 is None:
            return {"CANCELLED"}
        v = x.views.add()
        v.name, v.target, v.kind, v.spread = v0.name + " copy", v0.target, v0.kind, v0.spread
        for p in v0.parts:
            q = v.parts.add()
            q.uid, q.offset, q.keep = p.uid, p.offset, p.keep
        x.index = len(x.views) - 1
        return {"FINISHED"}


class FRXV_OT_remove(bpy.types.Operator):
    """Delete the selected exploded view"""
    bl_idname = "fresing.xv_remove"
    bl_label = "Delete"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        x = context.scene.fr_xv
        if 0 <= x.index < len(x.views):
            x.views.remove(x.index)
            x.index = min(x.index, len(x.views) - 1)
            show(context.scene)
        return {"FINISHED"}


def explode(scene) -> int:
    """Explode: the view's places worked out again from the CAD places (the user's rows stay: they win)."""
    forget()
    scene.fr_xv.quiet = True
    scene.fr_xv.position = 100.0
    scene.fr_xv.quiet = False
    return show(scene)


class FRXV_OT_explode(bpy.types.Operator):
    """Work the exploded view out again from where the CAD file has the parts. Parts you moved stay where you put
    them"""
    bl_idname = "fresing.xv_explode"
    bl_label = "Explode"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        n = explode(context.scene)
        self.report({"INFO"}, f"{n} pieces placed")
        return {"FINISHED"}


class FRXV_OT_target(bpy.types.Operator):
    """This view explodes the piece the window's row is about (the clicked part or one of its levels)"""
    bl_idname = "fresing.xv_target"
    bl_label = "Use clicked"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        v = active_view(context.scene)
        if v is None or not context.scene.fr_xv.current:
            return {"CANCELLED"}
        v.target = context.scene.fr_xv.current
        return {"FINISHED"}


class FRXV_OT_level(bpy.types.Operator):
    """Move this level: the part itself or one of the sub-assemblies it sits in"""
    bl_idname = "fresing.xv_level"
    bl_label = "Level"
    uid: StringProperty()

    def execute(self, context):
        context.scene.fr_xv.current = self.uid
        _DRAW["key"] = None
        _redraw()
        return {"FINISHED"}


class FRXV_OT_reset_part(bpy.types.Operator):
    """This piece goes back to where Explode puts it (your move is forgotten)"""
    bl_idname = "fresing.xv_reset_part"
    bl_label = "Reset this part"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        v = active_view(context.scene)
        uid = context.scene.fr_xv.current
        for i, p in enumerate(v.parts):
            if p.uid == uid:
                v.parts.remove(i)
                break
        show(context.scene)
        return {"FINISHED"}


class FRXV_OT_keep(bpy.types.Operator):
    """This piece stays where the CAD file has it, whatever Explode does"""
    bl_idname = "fresing.xv_keep"
    bl_label = "Keep in place"
    bl_options = {"REGISTER", "UNDO"}

    def execute(self, context):
        v = active_view(context.scene)
        r = row_of(v, context.scene.fr_xv.current, make=True)
        r.keep = True
        show(context.scene)
        return {"FINISHED"}


def move_piece(scene, uid: str, offset: Vector, store: bool = True) -> float:
    """The drag's work for one mouse move: only that piece's matrix; ``store`` also writes the row (the choice).

    Measured (task 0480, Heavy): writing a property of the scene makes Blender evaluate the scene again – 18 ms a
    step against 4.9 ms for the piece alone. So a drag moves the piece at every mouse move and writes the row once,
    when the mouse is released (``store=True``). Returns seconds."""
    t = time.perf_counter()
    v = active_view(scene)
    x = scene.fr_xv
    if store:
        r = row_of(v, uid, make=True)
        x.quiet = True
        r.keep = False
        r.offset = offset
        x.quiet = False
    model = _PLAN.get("model") or Model(scene)
    ob = model.by_uid[uid]
    s = x.position / 100.0
    ob.matrix_basis = ob.matrix_parent_inverse.inverted_safe() @ Matrix.Translation(Vector(offset) * s) @ rest_local(ob)
    if _PLAN.get("plan") is not None:
        _PLAN["plan"][ob] = (Vector(offset), "moved")
        _PLAN["key"] = _key(v)
    if store and uid not in x.touched.split("\n"):
        x.touched = x.touched + "\n" + uid
    return time.perf_counter() - t


class FRXV_OT_drag(bpy.types.Operator):
    """Drag the piece along its way in the main 3D view (its round axis, else the axis you press: X, Y, Z). Type a
    distance in mm; click or Return to keep it, Esc or right-click to cancel"""
    bl_idname = "fresing.xv_drag"
    bl_label = "Drag in the view"
    bl_options = {"REGISTER", "UNDO", "BLOCKING", "GRAB_CURSOR"}

    def invoke(self, context, event):
        sv = _app("blender.ops_setup")
        win, area, region = sv.main_view(context)
        if context.area is None or context.area != area:      # pressed in the window: start in the main view
            with context.temp_override(window=win, screen=win.screen, area=area, region=region):
                return bpy.ops.fresing.xv_drag("INVOKE_DEFAULT")
        scene = context.scene
        x = scene.fr_xv
        self.view = active_view(scene)
        if self.view is None or not x.current:
            return {"CANCELLED"}
        model = _PLAN.get("model") or Model(scene)
        self.uid = x.current
        ob = model.by_uid[self.uid]
        r = row_of(self.view, self.uid)
        ent = (_PLAN.get("plan") or {}).get(ob)
        self.start = Vector(r.offset) if r and not r.keep else (ent[0].copy() if ent else Vector())
        self.had_row = r is not None
        _name, d = way_of(ob)
        self.way = d or Vector((0, 0, 1))
        self.x0 = event.mouse_region_x
        self.typed = ""
        self.times = []
        self.parent_rot = (ob.parent.matrix_world.to_3x3() if ob.parent else Matrix.Identity(3))
        self.region, self.rv3d = context.region, context.region_data
        # metres per pixel along the way: project the way's two ends
        from bpy_extras.view3d_utils import location_3d_to_region_2d as l2r
        c = ob.matrix_world.translation
        a = l2r(self.region, self.rv3d, c)
        b = l2r(self.region, self.rv3d, c + (self.parent_rot @ self.way) * 0.1)
        self.screen_dir = (b - a) if (a and b and (b - a).length > 1e-3) else Vector((1, 0))
        self.m_per_px = 0.1 / self.screen_dir.length
        self.screen_dir.normalize()
        self.p0 = Vector((event.mouse_region_x, event.mouse_region_y))
        context.window_manager.modal_handler_add(self)
        context.workspace.status_text_set("Drag along its way · X Y Z: another axis · type mm · click: keep · Esc")
        return {"RUNNING_MODAL"}

    def _apply(self, context, dist, store=False):
        self.now = self.start + self.way * dist
        dt = move_piece(context.scene, self.uid, self.now, store=store)
        self.times.append(dt)
        STATS.setdefault("drag_steps", []).append(dt)
        _DRAW["key"] = None
        context.area.tag_redraw()

    def modal(self, context, event):
        if event.type == "MOUSEMOVE":
            if not self.typed:
                p = Vector((event.mouse_region_x, event.mouse_region_y))
                self._apply(context, (p - self.p0).dot(self.screen_dir) * self.m_per_px)
            return {"RUNNING_MODAL"}
        if event.value == "PRESS" and event.type in ("X", "Y", "Z"):
            self.way = Vector({"X": (1, 0, 0), "Y": (0, 1, 0), "Z": (0, 0, 1)}[event.type])
            return {"RUNNING_MODAL"}
        if event.value == "PRESS" and (event.unicode in "0123456789.-" and event.unicode):
            self.typed += event.unicode
            self._apply(context, float(self.typed) / 1000.0 if self.typed not in ("-", ".", "-.") else 0.0)
            return {"RUNNING_MODAL"}
        if event.value == "PRESS" and event.type in ("LEFTMOUSE", "RET", "NUMPAD_ENTER"):
            move_piece(context.scene, self.uid, getattr(self, "now", self.start), store=True)   # the choice, once
            context.workspace.status_text_set(None)
            _redraw()
            return {"FINISHED"}
        if event.value == "PRESS" and event.type in ("ESC", "RIGHTMOUSE"):
            r = row_of(self.view, self.uid)
            if not self.had_row and r is not None:
                self.view.parts.remove(list(self.view.parts).index(r))
            forget()
            show(context.scene)             # every piece back where the view has it
            context.workspace.status_text_set(None)
            return {"CANCELLED"}
        return {"RUNNING_MODAL"}


CLASSES = (FRXVPart, FRXView, FRXVScene, FRXV_UL_views, FRXV_OT_window, FRXV_OT_new, FRXV_OT_dup, FRXV_OT_remove,
           FRXV_OT_explode, FRXV_OT_target, FRXV_OT_level, FRXV_OT_reset_part, FRXV_OT_keep, FRXV_OT_drag)


def register(app: str):
    global APP
    APP = app
    for c in CLASSES:
        bpy.utils.register_class(c)
    bpy.types.Scene.fr_xv = PointerProperty(type=FRXVScene)
    bpy.msgbus.subscribe_rna(key=(bpy.types.LayerObjects, "active"), owner=_OWNER, args=(), notify=_on_active,
                             options={"PERSISTENT"})
    if _on_depsgraph not in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.append(_on_depsgraph)
    # the form window's inventory (0282) must name it; the prototype adds itself at run time
    fw = _app("blender.form_window")
    if "fresing.xv_window" not in fw.WINDOWS:
        fw.WINDOWS = tuple(fw.WINDOWS) + ("fresing.xv_window",)
