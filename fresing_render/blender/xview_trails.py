"""Trail lines of an exploded view (task 0480h): thin lines from where each piece stands in its parent to where the view
draws it – the classic assembly-drawing look.

* **Per view** the ticks ``trail`` (Trail lines), ``trail_dashed`` and ``trail_width``, ``trail_colour`` (``props.FRExplodedView``).
* **A line per piece that has a move of its own** (the plan's offset): from its centre (a round part: the point on its
  axis) as its parent carries it, back by the move shown now. A piece whose parent moved starts where the parent put it,
  so the lines chain; children of a moved sub-assembly that move nothing relative to it have none. Pieces that leave
  together share one line.
* **They follow Shown %** – the share is read from where the piece stands (``rest_local``), so a still, the turntable's
  view, a saved scene and an Explode to view step all draw the right length without asking which of them put it there.
* **In a render** they are real geometry (one mesh, ``FR trail lines``, tubes of three sides, an emission material)
  made when the render starts, moved before each frame, and gone when it ends, is cancelled, a project is saved or
  opened – never part of a project. **In the 3D view** (the window open) the overlay draws the same lines.
* Never more than the view's own pieces (710 on the 100k ship's whole view).
"""

from __future__ import annotations

import time

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core import xview_trails as T
from . import build, logic, xviews

MARK = "fr_trail"                  # on the object, mesh and material this module makes
NAME = "FR trail lines"
MIN_SHARE = 0.002                  # a piece shown less than this far along its way has no line yet
MAX_TOTAL = 60_000                 # dashes of a render's geometry; more: solid lines
STATS: dict = {}
_R: dict = {"ob": None, "layout": None, "items": None, "rad": 0.0}
_L: dict = {"mdl": None, "centre": {}}


# ---------------------------------------------------------------------------
# what a view draws
# ---------------------------------------------------------------------------

def _centre_local(ob, mdl) -> Vector:
    """The middle of the piece in its own frame (a round part: the point of its axis nearest that middle), kept per
    structure."""
    if _L["mdl"] is not mdl:
        _L["mdl"], _L["centre"] = mdl, {}
    uid = xviews.uid_of(ob)
    c = _L["centre"].get(uid)
    if c is not None:
        return c
    W = logic.world(ob)
    lo = np.full(3, np.inf)
    hi = np.full(3, -np.inf)
    stack = [ob]
    while stack:
        o = stack.pop()
        if o.type == "MESH" and o.data is not None and len(o.bound_box):
            M = logic.world(o)
            pts = np.array([(M @ Vector(p))[:] for p in o.bound_box])
            lo, hi = np.minimum(lo, pts.min(axis=0)), np.maximum(hi, pts.max(axis=0))
        stack.extend(mdl.tree.children(o))
    if not np.isfinite(lo).all():
        c = Vector((0.0, 0.0, 0.0))
    else:
        c = W.inverted_safe() @ Vector(((lo + hi) / 2.0).tolist())
        a = xviews.axis_of(ob)
        if a is not None:
            p, d = a
            cc = np.array(c[:])
            c = Vector((p + d * float(np.dot(cc - p, d))).tolist())
    _L["centre"][uid] = c
    return c


def candidates(scene) -> list:
    """The views that draw trail lines now: the active view while it stands (the window's, a still, a saved scene, the
    turntable) and the views a built animation's Explode to view steps play – only those with Trail lines ticked."""
    out = []
    v = xviews.active_view(scene)
    if v is not None and v.trail and xviews.shown_now(scene):
        out.append(v)
    anim = None
    try:
        from . import animation
        anim = animation.active(scene)
    except Exception:  # noqa: BLE001 - no animation, no steps
        pass
    for b in (anim.blocks if anim is not None else ()):
        if b.enabled and b.kind == "XVIEW" and b.xview:
            w = xviews.views(scene).get(b.xview)
            if w is not None and w.trail and w not in out:
                out.append(w)
    return out


def pieces(scene, views=None) -> list:
    """[(uid, ob, offset, centre in ob's frame)] of the pieces that get a line (one per group that leaves together)."""
    mdl = xviews.model(scene)
    items, seen = [], set()
    for view in (views if views is not None else candidates(scene)):
        plan = xviews.plan_of(scene, view)
        together = {r.uid: r.together for r in view.parts}
        pre = []
        for uid, (off, _why) in plan.items():
            ob = mdl.by_uid.get(uid)
            if ob is None or off.length < 1e-6 or uid in seen or ob.hide_render:
                continue
            pre.append((together.get(uid, ""), tuple(off), (uid, ob, Vector(off))))
        for uid, ob, off in T.one_per_group(pre):
            seen.add(uid)
            items.append((uid, ob, off, _centre_local(ob, mdl), view))
    return items


def _share(ob, off: Vector, R) -> float:
    """How far along its way the piece stands (0 … 1), read from where it is in its parent's frame now (``R`` = the turn
    of its way, ``xviews.turn_of``)."""
    lp = build.logical_parent(ob)
    base = logic.world(lp) if lp is not None else Matrix.Identity(4)
    cur = base.inverted_safe() @ logic.world(ob)
    d = cur.translation - xviews.rest_local(ob).translation
    n2 = off.length_squared
    return float((base.to_3x3() @ d).dot(R @ off) / n2) if n2 > 1e-18 else 0.0


def ends(items):
    """(starts, ends, full lengths): (n, 3) world points now, and each line's length at 100 %."""
    n = len(items)
    a = np.zeros((n, 3))
    b = np.zeros((n, 3))
    full = np.zeros(n)
    for i, (_uid, ob, off, cl, view) in enumerate(items):
        try:
            R = xviews.turn_of(ob, view)
            end = logic.world(ob) @ cl
            s = _share(ob, off, R)
            move = R @ (off * s) if s > MIN_SHARE else Vector((0.0, 0.0, 0.0))
            b[i] = end[:]
            a[i] = (end - move)[:]
            full[i] = (R @ off).length
        except ReferenceError:
            continue
    return a, b, full


# ---------------------------------------------------------------------------
# the render's geometry
# ---------------------------------------------------------------------------

def _material(colour):
    mat = bpy.data.materials.new(NAME)
    mat[MARK] = 1
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*[_lin(c) for c in colour[:3]], 1.0)
    em.inputs["Strength"].default_value = 1.0
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def _lin(c: float) -> float:
    """A screen colour value as the linear one the shader takes."""
    c = float(c)
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _mesh(n_dash: int):
    me = bpy.data.meshes.new(NAME)
    me[MARK] = 1
    me.vertices.add(n_dash * 6)
    quads = T.faces(n_dash)
    me.loops.add(len(quads) * 4)
    me.attributes[".corner_vert"].data.foreach_set("value", quads.astype(np.int32).reshape(-1))
    me.polygons.add(len(quads))
    me.polygons.foreach_set("loop_start", np.arange(0, len(quads) * 4, 4, dtype=np.int32))
    me.update(calc_edges=True)
    return me


def _set_points(me, pts) -> None:
    me.attributes["position"].data.foreach_set("vector", np.ascontiguousarray(pts, np.float32).reshape(-1))
    me.update()


def active() -> bool:
    ob = _R["ob"]
    try:
        return ob is not None and ob.name in bpy.data.objects
    except ReferenceError:
        return False


def begin(scene) -> int:
    """Make the lines' geometry for the render that starts (one object); returns the dashes made (0 = none)."""
    end()
    t0 = time.perf_counter()
    views = candidates(scene)
    if not views:
        return 0
    items = pieces(scene, views)
    if not items:
        return 0
    bpy.context.view_layer.update()
    a, b, full = ends(items)
    pts = np.concatenate([a, b]) if len(a) else np.zeros((1, 3))
    # at 100 % the lines end where the pieces stand then: the model's size from the full lines' reach
    size = max(float(np.linalg.norm(pts.max(axis=0) - pts.min(axis=0))), float(full.max()) if len(full) else 0.0, 0.2)
    dashed = any(v.trail_dashed for v in views)
    layout = T.Layout(full, size, dashed)
    if layout.dashes > MAX_TOTAL:
        layout = T.Layout(full, size, False)
    width = max(v.trail_width for v in views)
    colour = tuple(views[0].trail_colour)
    _R["made"] = True  # even a failure halfway through construction needs cleanup
    me = _mesh(layout.dashes)
    me.materials.append(_material(colour))
    ob = bpy.data.objects.new(NAME, me)
    ob[MARK] = 1
    ob.hide_select = True
    ob.visible_shadow = False
    ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = ob.visible_volume_scatter = False
    scene.collection.objects.link(ob)
    _R.update(ob=ob, layout=layout, items=items, rad=T.radius(size, width))
    update(scene)
    STATS.update(make_s=time.perf_counter() - t0, lines=len(items), dashes=layout.dashes)
    return layout.dashes


def update(scene=None) -> None:
    """Move the lines to where the pieces stand now (before each frame of a render)."""
    if not active():
        return
    a, b, _full = ends(_R["items"])
    s, e = _R["layout"].segments(a, b)
    _set_points(_R["ob"].data, T.prisms(s, e, _R["rad"]))


def end(*, sweep=False) -> None:
    """Take the lines away (and everything of them that a project may hold)."""
    if not (_R.pop("made", False) or _R["ob"] is not None or sweep):
        return
    ob, _R["ob"], _R["layout"], _R["items"] = _R["ob"], None, None, None
    try:
        if ob is not None and ob.name in bpy.data.objects:
            bpy.data.objects.remove(ob)
    except ReferenceError:
        pass
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials):
        for x in [x for x in coll if x.get(MARK)]:
            try:
                if isinstance(x, bpy.types.Object):
                    bpy.data.objects.remove(x)
                else:
                    coll.remove(x)
            except (ReferenceError, RuntimeError):
                pass


def leftovers() -> bool:
    return any(x.get(MARK) for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials) for x in coll)


# ---------------------------------------------------------------------------
# the 3D view's overlay
# ---------------------------------------------------------------------------

def draw(context, scene) -> None:
    """The window's overlay: the active view's lines, as the render would draw them (solid or dashed)."""
    view = xviews.active_view(scene)
    if view is None or not view.trail or not xviews.shown_now(scene) or xviews._S["drag"] or xviews._S["stand"]:
        return
    mdl = xviews.model(scene)
    key = (id(mdl), xviews._S["key"])
    if _R.get("pkey") != key:
        _R["pkey"], _R["pitems"] = key, pieces(scene, [view])
    items = _R["pitems"]
    if not items:
        return
    a, b, full = ends(items)
    live = np.linalg.norm(b - a, axis=1) > 1e-7
    if not live.any():
        return
    both = np.concatenate([a, b])
    size = max(float(np.linalg.norm(both.max(axis=0) - both.min(axis=0))), 0.2)
    layout = T.Layout(full, size, view.trail_dashed)
    if layout.dashes > 20_000:
        layout = T.Layout(full, size, False)
    s, e = layout.segments(a, b)
    keep = np.linalg.norm(e - s, axis=1) > 1e-9
    pos = np.empty((int(keep.sum()) * 2, 3))
    pos[0::2], pos[1::2] = s[keep], e[keep]
    if not len(pos):
        return
    import gpu
    from gpu_extras.batch import batch_for_shader
    gpu.state.blend_set("ALPHA")
    gpu.state.depth_test_set("NONE")
    sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    sh.uniform_float("viewportSize", (context.region.width, context.region.height))
    sh.uniform_float("lineWidth", 1.0 + 0.5 * float(view.trail_width))
    sh.uniform_float("color", (*view.trail_colour, 0.95))
    batch_for_shader(sh, "LINES", {"pos": pos.astype(np.float32).tolist()}).draw(sh)


# ---------------------------------------------------------------------------
# handlers
# ---------------------------------------------------------------------------

@persistent
def _render_init(*_a):
    try:
        begin(bpy.context.scene)
    except Exception as e:  # noqa: BLE001 - a picture is never lost over its trail lines
        print("Fresing Render (trail lines):", e)
        end()


@persistent
def _render_pre(*_a):
    if active():
        try:
            update(bpy.context.scene)
        except Exception as e:  # noqa: BLE001
            print("Fresing Render (trail lines):", e)


@persistent
def _render_done(*_a):
    end()


@persistent
def _gone(*_a):
    # A loaded project or an undo can bring back tagged data without a live handle.
    end(sweep=True)


HANDLERS = (("render_init", _render_init), ("render_pre", _render_pre), ("render_complete", _render_done),
            ("render_cancel", _render_done), ("save_pre", _gone), ("load_post", _gone), ("undo_post", _gone), ("redo_post", _gone))


def register() -> None:
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    end(sweep=True)
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn in lst:
            lst.remove(fn)
