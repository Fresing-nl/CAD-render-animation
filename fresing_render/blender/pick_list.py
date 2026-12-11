"""Alt+click "Pick from list" (PREP PROTOTYPE of task 0553c on the branch ``prep/0553c-pick-from-list`` – never merged).

Alt+click a part in the 3D view: a small list opens by the pointer – the **levels** of the part under the pointer (the
whole model … the part) and the **parts behind it** on the same ray, front to back (``core/pick_list.py``). Moving the
pointer over a row **shows that row's parts** with 0476a's drawing piece (``part_show.show``, kind "pick": Tint + edges
– a picture over the view, never a selection); a click on a row picks it (``pick.select_level``, the clicked part
active, 2 Structure follows), Esc / a click outside / the right button closes it and nothing changes. Up / Down and
Return work too.

Why the app draws the list itself (as task 0338's Unlock popup): a Blender popup (``invoke_popup``, a menu) tells
Python nothing about which button the pointer is over, so "hovering a row shows its parts" cannot be built on one.

**The ray** (``along_ray``): ONE pass over the hover box index (``hover.box_index``, task 0475): the boxes the ray
crosses, nearest entry first, each object asked once with ``Object.ray_cast``, stopping once the box entries pass the
``MAX_BEHIND``-th part found. Without an index (the model changed a moment ago) Blender's whole-scene ray is stepped
through the parts (``_along_ray_slow``).

**Hover cost**: a row's parts are taken from the cached part tree (``Tree.descendants``; 0553d's kept member lists make
it free) and handed to ``part_show.show`` only after the pointer has rested on the row for ``DWELL`` s, so sweeping over
the rows does not make a picture per row; the top row ("the whole model") shows no picture (everything would light up)
– its label alone says how many parts.
"""

from __future__ import annotations

import math
import time

import bpy
import numpy as np
from mathutils import Vector

from ..core import pick_list as core

DWELL = 0.12                     # s the pointer rests on a row before its parts are shown
KIND = "pick"                    # part_show's kind: not in Settings (yet) -> the standard Tint + edges
TIMES: list = []                 # the last openings / hovers / picks: dicts of ms (tests, the prep's measurements)
_S: dict = {"on": False, "rows": [], "chain": [], "behind": [], "part": "", "mouse": (0, 0), "area": 0,
            "hover": -1, "shown": -1, "since": 0.0, "handle": None, "gen": 0}


def _remember(t: dict) -> None:
    TIMES.append(t)
    del TIMES[:-50]


# ---------------------------------------------------------------------------
# the ray: every part on it, front to back
# ---------------------------------------------------------------------------

def _usable(ob) -> bool:
    from . import build
    return ob is not None and ob.get(build.PROP_KIND) == "part"


def along_ray(scene, depsgraph, origin, direction, limit: int = core.MAX_BEHIND + 1) -> list:
    """The parts the ray meets, front to back: [(distance, part)], each part once, at most ``limit``. A weld, a decal,
    the floor are not listed (the decal's part is listed when the ray meets it)."""
    from . import hover
    o, d = Vector(origin), Vector(direction)
    if d.length <= 0.0:
        return []
    d = d.normalized()
    idx = hover.box_index(scene, depsgraph, build_now=True)
    if idx is None:
        return _along_ray_slow(scene, depsgraph, o, d, limit)
    order, entry = idx.boxes.crossing(o, d)
    found: list = []                                   # (t, ob)
    for i, t_in in zip(order.tolist(), entry.tolist()):
        if len(found) >= limit and t_in > found[limit - 1][0]:
            break                                      # every box further on starts behind the last part kept
        ob = idx.objs[i]
        if not _usable(ob):
            continue
        try:
            mw = ob.matrix_world
            mi = mw.inverted()
        except (ReferenceError, ValueError):
            continue
        ld = mi.to_3x3() @ d
        if ld.length <= 0.0:
            continue
        hit, loc, _n, _f = ob.ray_cast(mi @ o, ld.normalized(), depsgraph=depsgraph)
        if not hit:
            continue
        t = (mw @ loc - o).dot(d)
        found.append((t, ob))
        found.sort(key=lambda h: h[0])
    return found[:limit]


def _along_ray_slow(scene, depsgraph, o, d, limit) -> list:
    """Blender's whole-scene ray, stepped past each hit (a part is met at its front and back faces)."""
    out, seen = [], set()
    for _k in range(64):
        hit, loc, _n, _i, ob, _m = scene.ray_cast(depsgraph, o, d)
        if not hit or ob is None:
            break
        ob = getattr(ob, "original", ob)
        t = (Vector(loc) - Vector(o)).dot(d)
        if _usable(ob) and ob.name not in seen:
            seen.add(ob.name)
            out.append((t, ob))
            if len(out) >= limit:
                break
        o = Vector(loc) + d * 1e-4
    return out


# ---------------------------------------------------------------------------
# opening: the rows
# ---------------------------------------------------------------------------

def _name(ob) -> str:
    from . import build
    return ob.get(build.PROP_NAME, ob.name)


def gather(context, origin, direction, times: dict | None = None):
    """(front part, its chain, [parts behind], rows) for a ray, or None when no part is under it."""
    from . import logic
    from ..core import pick as core_pick
    times = {} if times is None else times
    t0 = time.perf_counter()
    dg = context.evaluated_depsgraph_get()            # in the app the redraw has done Blender's update already
    times["depsgraph_ms"] = (time.perf_counter() - t0) * 1000
    from . import hover
    builds = hover._B["builds"]
    t0 = time.perf_counter()
    hits = along_ray(context.scene, dg, origin, direction)
    times["ray_ms"] = (time.perf_counter() - t0) * 1000
    times["index_built"] = hover._B["builds"] - builds
    if not hits:
        return None
    front = hits[0][1]
    t1 = time.perf_counter()
    tree = logic.cached_tree(context.scene)
    chain = logic.chain_of(front, tree)
    node = logic.picked_node(front)
    depth = chain.index(node) if node in chain else core_pick.depth_of(logic.pick_level(context.scene), len(chain))
    behind = [ob for _t, ob in hits[1:]]
    owners = []
    for ob in behind:
        p = logic.chain_of(ob, tree)
        owners.append(_name(p[-2]) if len(p) >= 2 else "")
    rows = core.rows([_name(n) for n in chain], [(_name(b), w) for b, w in zip(behind, owners)], picked_depth=depth)
    times["rows_ms"] = (time.perf_counter() - t1) * 1000
    return front, chain, behind, rows


# ---------------------------------------------------------------------------
# hover: the row's parts in the view (0476a)
# ---------------------------------------------------------------------------

def row_objects(i: int):
    """(objects to show, label) of row ``i``: a level = that node and what is under it, a part behind = itself."""
    from . import logic
    rows = _S["rows"]
    if not 0 <= i < len(rows):
        return [], ""
    r = rows[i]
    if r.kind == "level":
        node = bpy.data.objects.get(_S["chain"][r.depth])
        if node is None:
            return [], ""
        tree = logic.cached_tree(bpy.context.scene)
        return [node] + tree.descendants(node), r.text
    if r.kind == "behind":
        ob = bpy.data.objects.get(_S["behind"][r.index])
        return ([ob] if ob is not None else []), r.text
    return [], ""


def show_row(i: int) -> dict:
    """Show row ``i``'s parts (the top row: nothing – the whole model would light up). Returns the ms."""
    from . import part_show
    t0 = time.perf_counter()
    rows = _S["rows"]
    if not 0 <= i < len(rows) or (rows[i].kind == "level" and rows[i].depth == 0 and len(_S["chain"]) > 1):
        part_show.clear(quiet=True)
        _S["shown"] = i
        return {"show_ms": (time.perf_counter() - t0) * 1000, "parts": 0}
    objs, label = row_objects(i)
    t1 = time.perf_counter()
    parts = [o for o in objs if o.type == "MESH"]
    st = part_show.show(bpy.context.scene, parts, kind=KIND, label=label, source=(KIND, label),
                        still=lambda _c: _S["on"])
    _S["shown"] = i
    out = {"members_ms": (t1 - t0) * 1000, "show_ms": (time.perf_counter() - t1) * 1000, "parts": len(parts),
           "make_ms": st.get("make_s", 0) * 1000}
    _remember(dict(out, what="hover", row=i))
    return out


# ---------------------------------------------------------------------------
# picking a row
# ---------------------------------------------------------------------------

def pick_row(context, i: int) -> int:
    """Pick row ``i``: a level selects that node with the front part active; a part behind selects that part (its
    own chain from there on: Page Up goes up from it). Returns the objects selected."""
    from . import logic, pick
    rows = _S["rows"]
    if not 0 <= i < len(rows) or not rows[i].pickable:
        return 0
    tree = logic.cached_tree(context.scene)
    times: dict = {}
    t0 = time.perf_counter()
    r = rows[i]
    if r.kind == "level":
        part = bpy.data.objects.get(_S["part"])
        node = bpy.data.objects.get(_S["chain"][r.depth])
    else:
        part = node = bpy.data.objects.get(_S["behind"][r.index])
    if part is None or node is None:
        return 0
    n = pick.select_level(context, node, part, tree, times=times)
    pick._S["last"] = None                          # a click again after a list pick starts a new pick
    times["total_ms"] = (time.perf_counter() - t0) * 1000
    _remember(dict(times, what="pick", row=i, selected=n))
    return n


# ---------------------------------------------------------------------------
# drawing (POST_PIXEL in the 3D view's window region, only while the list is up)
# ---------------------------------------------------------------------------

def _scale() -> float:
    try:
        return bpy.context.preferences.system.ui_scale or 1.0
    except AttributeError:
        return 1.0


def _text_w(text: str, pt: float) -> float:
    try:
        import blf
        blf.size(0, pt)
        return blf.dimensions(0, text)[0]
    except Exception:  # noqa: BLE001
        return len(text) * pt * 0.55


def box_for(region):
    return core.layout(_S["rows"], _S["mouse"], (region.width, region.height), _scale(), _text_w)


def _draw() -> None:
    try:
        area = bpy.context.area
        region = bpy.context.region
        if not _S["on"] or area is None or region is None or area.as_pointer() != _S["area"]:
            return
        _draw_box(box_for(region))
    except Exception:  # noqa: BLE001 – a draw must never raise
        pass


def _rect(shader, r, col):
    from gpu_extras.batch import batch_for_shader
    x, y, w, h = r
    shader.uniform_float("color", col)
    batch_for_shader(shader, "TRI_FAN", {"pos": [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]}).draw(shader)


def _draw_box(b) -> None:
    import blf
    import gpu
    from . import place_popups as pp
    s = b.s
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    _rect(flat, (b.x - 1, b.y - 1, b.w + 2, b.h + 2), pp.EDGE)
    _rect(flat, (b.x, b.y, b.w, b.h), pp.BG)
    main, _main_hover = pp.main_colours()
    pt = core.TEXT_PT * s
    for i, (r, t, hh) in enumerate(zip(_S["rows"], b.tops, b.heights)):
        x0 = b.x + core.PAD * s
        if i == _S["hover"] and r.pickable:
            _rect(flat, (b.x + 2 * s, t - hh + 1 * s, b.w - 4 * s, hh - 2 * s), main)
        if r.kind == "head":
            blf.size(0, pt * 0.92)
            blf.color(0, *pp.GREY)
            blf.position(0, x0, t - hh + 7 * s, 0)
            blf.draw(0, r.text)
            continue
        x = x0 + 16 * s + core.INDENT * s * r.depth
        if r.picked:
            blf.size(0, pt)
            blf.color(0, *pp.TEXT)
            blf.position(0, x0 + 2 * s, t - hh + 6 * s, 0)
            blf.draw(0, "●")
        blf.size(0, pt)
        blf.color(0, *pp.TEXT)
        blf.position(0, x, t - hh + 6 * s, 0)
        blf.draw(0, r.text)
        if r.note:
            blf.color(0, *pp.GREY)
            blf.position(0, x + _text_w(r.text + "   ", pt), t - hh + 6 * s, 0)
            blf.draw(0, r.note)
    gpu.state.blend_set("NONE")


def _handler(on: bool) -> None:
    if on and _S["handle"] is None and not bpy.app.background:
        _S["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_PIXEL")
    elif not on and _S["handle"] is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(_S["handle"], "WINDOW")
        except (ValueError, RuntimeError):
            pass
        _S["handle"] = None


def close() -> None:
    from . import part_show
    if _S["on"]:
        _S["on"] = False
        part_show.clear(quiet=True)
    _handler(False)
    _S.update(hover=-1, shown=-1)
    for win in bpy.context.window_manager.windows if bpy.context.window_manager else ():
        for ar in win.screen.areas:
            if ar.type == "VIEW_3D":
                ar.tag_redraw()


def open_at(context, region, mouse_xy, origin, direction) -> bool:
    """Open the list for a ray (the operator's work, also the tests' way in without a mouse)."""
    times: dict = {}
    t0 = time.perf_counter()
    got = gather(context, origin, direction, times)
    if got is None:
        return False
    front, chain, behind, rows = got
    _S.update(on=True, rows=rows, chain=[n.name for n in chain], behind=[b.name for b in behind], part=front.name,
              mouse=mouse_xy, hover=-1, shown=-1, gen=_S["gen"] + 1,
              area=context.area.as_pointer() if context.area else 0)
    _handler(True)
    times["open_ms"] = (time.perf_counter() - t0) * 1000
    _remember(dict(times, what="open", rows=len(rows), behind=len(behind)))
    return True


# ---------------------------------------------------------------------------
# the operator
# ---------------------------------------------------------------------------

PASS = {"MIDDLEMOUSE", "WHEELUPMOUSE", "WHEELDOWNMOUSE", "WHEELINMOUSE", "WHEELOUTMOUSE", "TRACKPADPAN",
        "TRACKPADZOOM", "MOUSEROTATE", "MOUSESMARTZOOM", "NDOF_MOTION"}


class FRESING_OT_pick_from_list(bpy.types.Operator):
    """Alt+click a part: a list of what is under the pointer – its levels, from the whole model down to the part, and
    the parts behind it, front to back. Rest the pointer on a row to see its parts; click a row to pick it. Esc or a
    click outside closes it"""
    bl_idname = "fresing.pick_from_list"
    bl_label = "Pick from list"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context):
        area = context.area
        return (area is not None and area.type == "VIEW_3D" and context.mode == "OBJECT"
                and context.region is not None and context.region.type == "WINDOW")

    def invoke(self, context, event):
        from . import hover
        ray = hover._region_ray(context, event)
        if ray is None:
            return {"PASS_THROUGH"}
        region = ray[0]
        if not open_at(context, region, (event.mouse_x - region.x, event.mouse_y - region.y), ray[1], ray[2]):
            return {"PASS_THROUGH"}                     # empty space: Blender's own
        self._region, self._area, self._gen = region, context.area, _S["gen"]
        self._timer = context.window_manager.event_timer_add(0.04, window=context.window)
        context.window_manager.modal_handler_add(self)
        context.area.tag_redraw()
        return {"RUNNING_MODAL"}

    def _end(self, context, result):
        try:
            context.window_manager.event_timer_remove(self._timer)
        except (ValueError, ReferenceError):
            pass
        if _S["gen"] == self._gen:
            close()
        return result

    def cancel(self, context):
        self._end(context, {"CANCELLED"})

    def modal(self, context, event):
        if not _S["on"] or _S["gen"] != self._gen:
            return self._end(context, {"CANCELLED"})
        t, v = event.type, event.value
        try:
            x, y = event.mouse_x - self._region.x, event.mouse_y - self._region.y
            b = box_for(self._region)
        except ReferenceError:
            return self._end(context, {"CANCELLED"})
        if t == "TIMER":
            i = _S["hover"]
            if i != _S["shown"] and time.perf_counter() - _S["since"] >= DWELL:
                show_row(i)
            return {"PASS_THROUGH"}
        if t in ("MOUSEMOVE", "INBETWEEN_MOUSEMOVE"):
            i = core.row_at(b, _S["rows"], x, y)
            if i != _S["hover"] and (i >= 0 or not core.inside(b, x, y)):
                _S["hover"], _S["since"] = i, time.perf_counter()
                self._area.tag_redraw()
            return {"RUNNING_MODAL"} if core.inside(b, x, y) else {"PASS_THROUGH"}
        if t in PASS:
            return {"PASS_THROUGH"}
        if v != "PRESS":
            return {"RUNNING_MODAL"}
        if t in ("UP_ARROW", "DOWN_ARROW"):
            _S["hover"] = core.step(_S["rows"], _S["hover"], t == "DOWN_ARROW")
            show_row(_S["hover"])
            self._area.tag_redraw()
            return {"RUNNING_MODAL"}
        if t in ("RET", "NUMPAD_ENTER") and _S["hover"] >= 0:
            pick_row(context, _S["hover"])
            return self._end(context, {"FINISHED"})
        if t == "LEFTMOUSE":
            i = core.row_at(b, _S["rows"], x, y)
            if i >= 0:
                pick_row(context, i)
                return self._end(context, {"FINISHED"})
            if core.inside(b, x, y):
                return {"RUNNING_MODAL"}                # a heading: nothing
            return self._end(context, {"CANCELLED"})    # outside: closed, nothing else happens
        if t in ("ESC", "RIGHTMOUSE"):
            return self._end(context, {"CANCELLED"})
        return {"RUNNING_MODAL"}


CLASSES = (FRESING_OT_pick_from_list,)
_KEYMAPS: list = []


def _add_keys() -> None:
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    _remove_keys()
    km = kc.keymaps.new(name="3D View", space_type="VIEW_3D")
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_pick_from_list.bl_idname, "LEFTMOUSE", "CLICK", alt=True,
                                             head=True)))


def _remove_keys() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()


def register() -> None:
    if not bpy.app.background:
        _add_keys()


def unregister() -> None:
    close()
    _remove_keys()


_ = (math, np)
