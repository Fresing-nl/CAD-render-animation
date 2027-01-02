"""Show a list row's parts in the 3D view – one drawing piece for every list (task 0476a, study 0476).

``show(scene, objs, kind=…, label=…)`` draws ``objs`` (the row's parts) as **a picture over the 3D view, never a
selection**, in the look the user chose for that kind of list (Fresing Settings > Colours > "Show a row's parts";
``core/part_show.KINDS`` – the owner's standards: Edges only for paint / look groups, welds and decals, Tint + edges
for the rest, Selection for the Structure tree). ``clear()`` ends it, ``active()`` says what is shown. Task 0476b wires
every list to it; the joint display (``joint_show``) draws its moved parts through it (kind "joints").

**The looks** (``core/part_show.LOOKS``): Tint + edges, Edges only (no tint: the paint stays true), Tint only,
See-through, Rest faded; the size rules of ``core.part_show.plan`` make a huge row simpler (tint + boxes, then boxes)
and the label says so. The tint is ``tint_draw``'s (no stripes); the edges are the parts' sharp CAD edges as a 2 px line
on a 4 px dark halo, drawn through covers and **fainter behind** (two passes, as 0502's arrows: depth GREATER at a third
without the halo, LESS_EQUAL at full strength, a hair towards the camera so a part's own faces do not hide them).

**Speed** (owner 1 Dec 2026: an action touches only the parts it affects): the parts are held as objects (taken again by
one name map only when the file changed under them – undo, objects made or removed); their triangles and edges are
read once per mesh (copies share a mesh; ``_GEOM``) and merged into ONE array per kind of line, in the frame of
``frame`` when the parts are rigid with it (a joint's motion empty: the batch follows the joint without being made
again) or in world space; the graphics-card batches are made at the first draw. A ``depsgraph_update_post`` handler only
notes that an object changed (it never reads the updates' IDs – CLAUDE.md, 0475); the next draw then compares the held
parts' visibility and places (only the held parts) and makes the arrays again when one changed. **Nothing is drawn and
nothing runs when no row is shown**: the draw handlers, the depsgraph handler and the pulse timer are added by ``show``
and removed by ``clear``.

**A merged object's member** (0341): ``members={ob: (k, …)}`` draws only the faces of those members (the polygons whose
``fr_set`` names a face set of member k), edges and all.

**When it ends:** another row (a new ``show``), Esc over the 3D view, a selection change (a click in the view), folding
the list's panel (``panels=``), the list's own row no longer the row (``still=``), playing, a render starting, another
project, a lesson starting to point at parts (``highlight.point`` with parts – listened to from the draw, highlight.py
is not changed) – turning or zooming the view keeps it. **Never in outputs:** a POST_VIEW / POST_PIXEL handler of the
3D view draws only on screen with the overlays on (F12, the queue, videos and the web 3D export never see it, the
quick look switches the overlays off), and a render's start clears the show.
"""

from __future__ import annotations

import time

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import part_show as core

NAME_SCANS = [0]                # + 1 per pass over bpy.data.objects (the name map): the speed guard of the tests
GEOM_BUDGET = 400 * 2 ** 20     # bytes of per-mesh triangles / edges kept between shows; above it the cache starts over
FRAME_BIAS = 2e-5               # the edge lines' pull towards the camera (clip z - bias x w; the study's tint bias)

_S: dict = {"kind": "", "label": "", "source": None, "look": "", "plan": None, "c": None, "names": ([], []),
            "frame": "", "members": {}, "sel": None, "still": None, "panels": (), "on_clear": None, "lesson": None,
            "t0": None, "pulse": True, "check": False, "geo": None, "gpu": None, "handle": None, "label_handle": None,
            "timer": False, "stats": {}, "label_box": {}, "busy": False}
_NAMES: dict = {"n": -1, "map": {}}
_GEOM: dict = {}                # mesh key -> {"co", "tri", "edges", "poly", "sets", "mem": {members: (tri, edges)}}
_GEOM_SIZE = [0]


# ---------------------------------------------------------------------------
# the user's look per kind
# ---------------------------------------------------------------------------

def _prefs():
    try:
        from . import prefs
        return prefs.get()
    except Exception:  # noqa: BLE001 - Blender as a module, the add-on not enabled
        return None


def look_for(kind: str) -> str:
    """The look the user chose for ``kind`` (Fresing Settings > Colours > Show a row's parts), the owner's standard
    without settings. Structure's may be "SELECTION": the tree selects (0476b's ``tree.py`` asks this)."""
    p = _prefs()
    v = getattr(p, core.setting(kind), None) if p is not None else None
    return v or core.standard(kind)


def reset_looks(p=None) -> None:
    """Every kind back to the owner's standard (Settings: Reset to standard)."""
    p = p or _prefs()
    if p is None:
        return
    for k in core.KINDS:
        setattr(p, core.setting(k.key), k.standard)


def is_standard(p=None) -> bool:
    p = p or _prefs()
    if p is None:
        return True
    return all(getattr(p, core.setting(k.key)) == k.standard for k in core.KINDS)


def colours() -> tuple:
    """(main, lighter) highlight colours, (r, g, b) screen values – read at every draw (Settings > Colours)."""
    try:
        from . import app_colour
        return app_colour.highlight()
    except Exception:  # noqa: BLE001 - drawing never fails over a colour
        return (0.278, 0.608, 0.161), (0.62, 0.85, 0.55)


# ---------------------------------------------------------------------------
# objects held, the name map (task 0469's rules, shared with joint_show)
# ---------------------------------------------------------------------------

def name_map() -> dict:
    """Name -> object of the whole file, made in ONE pass and again only when the number of objects changed."""
    n = len(bpy.data.objects)
    if _NAMES["n"] != n:
        NAME_SCANS[0] += 1
        _NAMES.update(n=n, map={o.name: o for o in bpy.data.objects})
    return _NAMES["map"]


def lookup(name: str):
    """The object called ``name`` or None; a stale entry (undo freed it, it was renamed) makes the map again once."""
    for fresh in (False, True):
        ob = name_map().get(name)
        try:
            if ob is not None and ob.name == name:
                return ob
        except ReferenceError:
            pass
        if fresh:
            return None
        _NAMES["n"] = -1


def meshes(objs, maps=None) -> list:
    """The model's mesh parts of ``objs`` and below them (an empty of a subassembly brings its parts), each once."""
    from . import build, tree_maps
    out = []
    for ob in objs:
        if ob is None:
            continue
        if ob.type == "MESH" and ob.get(build.PROP_KIND) in build.MODEL_KINDS:
            out.append(ob)                      # a part: never ``ob.children`` (a search of the whole file per call)
            continue
        maps = maps or tree_maps.Maps()
        for d in [ob, *maps.children_recursive(ob)]:
            if d.type == "MESH" and d.get(build.PROP_KIND) in build.MODEL_KINDS:
                out.append(d)
    return list(dict.fromkeys(out))


def _valid(c) -> bool:
    try:
        if c["n"] != len(bpy.data.objects):
            return False
        for lst in (c["main"], c["riders"]):
            if lst:
                for o in (lst[0], lst[len(lst) // 2], lst[-1]):
                    o.name  # noqa: B018 - a freed object raises ReferenceError
        f = c["frame"]
        if f is not None:
            f.name  # noqa: B018
        return True
    except ReferenceError:
        return False


def _hold(main, riders, frame) -> dict:
    return {"main": list(main), "riders": list(riders), "frame": frame, "n": len(bpy.data.objects), "sig": None,
            "members": {}}


def held():
    """What is held for the shown row, taken again by name only when the file changed under it."""
    c = _S["c"]
    if c is not None and _valid(c):
        return c
    if not _S["kind"]:
        return None
    main_names, rider_names = _S["names"]
    pick = [lookup(n) for n in main_names]
    rpick = [lookup(n) for n in rider_names]
    frame = lookup(_S["frame"]) if _S["frame"] else None
    c = _hold([o for o in pick if o is not None and o.type == "MESH"],
              [o for o in rpick if o is not None and o.type == "MESH"], frame)
    c["members"] = {lookup(n): ks for n, ks in _S["members"].items()}
    c["members"] = {o: ks for o, ks in c["members"].items() if o is not None}
    _S["c"] = c
    _S["geo"] = None
    _free_gpu()
    return c


# ---------------------------------------------------------------------------
# the parts' triangles and edges, once per mesh
# ---------------------------------------------------------------------------

def _mesh_key(me) -> tuple:
    v = me.vertices
    first = tuple(v[0].co) if len(v) else ()
    last = tuple(v[len(v) - 1].co) if len(v) else ()
    return (me.as_pointer(), me.name, len(v), len(me.polygons), first, last)


def _geom(me) -> dict:
    """{"co": (V, 3) float32, "tri": (T, 3) int32} of a mesh, read once (copies share their mesh). ``edges`` and
    ``poly`` are filled when asked."""
    key = _mesh_key(me)
    g = _GEOM.get(key)
    if g is None:
        me.calc_loop_triangles()
        co = np.empty(len(me.vertices) * 3, np.float32)
        me.vertices.foreach_get("co", co)
        tri = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", tri)
        g = {"co": co.reshape(-1, 3), "tri": tri.reshape(-1, 3), "edges": None, "poly": None, "mem": {}}
        _GEOM_SIZE[0] += co.nbytes + tri.nbytes
        if _GEOM_SIZE[0] > GEOM_BUDGET:
            _GEOM.clear()
            _GEOM_SIZE[0] = co.nbytes + tri.nbytes
        _GEOM[key] = g
    return g


def _edges_of(g) -> np.ndarray:
    if g["edges"] is None:
        g["edges"] = core.sharp_edges(g["co"], g["tri"])
        _GEOM_SIZE[0] += g["edges"].nbytes
    return g["edges"]


def member_faces(ob, ks) -> tuple:
    """(triangles, sharp edges) – point-index arrays – of the members ``ks`` of the merged object ``ob`` (task 0341:
    the polygons whose face set (``fr_set`` - 1) belongs to one of those members). Kept per mesh and member set.
    Task 0658: a number ``-1 - k`` in ``ks`` is face set k itself – on any part (a part's sets are its material
    slots k + 1): "Find in › Painted faces" shows only those faces."""
    from . import faces, merged
    me = ob.data
    g = _geom(me)
    key = tuple(sorted(set(int(k) for k in ks)))
    painted = any(k < 0 for k in key)               # task 0658: face sets change with every paint – never kept
    hit = None if painted else g["mem"].get(key)
    if hit is not None:
        return hit
    if g["poly"] is None:
        poly = np.empty(len(me.loop_triangles), np.int32)
        me.loop_triangles.foreach_get("polygon_index", poly)
        g["poly"] = poly
    if painted or g.get("sets") is None:
        if me.attributes.get(merged.SET_ATTR) is not None:
            g["sets"] = merged._sets_of(me)
        else:                                       # task 0658: a part's painted faces: set k is slot k + 1
            mi = np.zeros(len(me.polygons), np.int32)
            me.polygons.foreach_get("material_index", mi)
            g["sets"] = mi
    # a member k >= 0 brings all its sets; task 0658: -1 - k names face set k itself (a part's painted faces)
    wanted = [i for i, st in enumerate(faces.get_sets(me)) if st.get("member") in key] + [-1 - k for k in key if k < 0]
    tset = g["sets"][g["poly"]] - 1
    mask = np.isin(tset, np.array(wanted, np.int32)) if wanted else np.zeros(len(tset), bool)
    tri = g["tri"][mask]
    hit = (tri, core.sharp_edges(g["co"], tri))
    if not painted:
        g["mem"][key] = hit
    return hit


def _tri_edges(ob, members, want_edges: bool) -> tuple:
    """(points (V, 3), triangles, edges or None) of a part: a merged object's members only when asked."""
    g = _geom(ob.data)
    ks = members.get(ob)
    if ks is not None:
        tri, edges = member_faces(ob, ks)
        return g["co"], tri, (edges if want_edges else None)
    return g["co"], g["tri"], (_edges_of(g) if want_edges else None)


def _matrix(ob, inv) -> np.ndarray:
    m = ob.matrix_world if inv is None else inv @ ob.matrix_world
    return np.array(m, np.float64)


def count(objs, members, want_edges: bool) -> tuple:
    """(triangles, edge pieces or None) of the visible ``objs``; the edges only counted while the triangles are within
    ``core.TRI_LIMIT``."""
    tris = 0
    for ob in objs:
        _co, tri, _e = _tri_edges(ob, members, False)
        tris += len(tri)
    if not want_edges or tris > core.TRI_LIMIT:
        return tris, None
    edges = 0
    for ob in objs:
        edges += len(_tri_edges(ob, members, True)[2])
    return tris, edges


def arrays(objs, plan: core.Plan, inv=None, members=None, colours: bool = False) -> dict:
    """The merged arrays of ``objs`` for ``plan`` in the space ``inv`` @ world (None: world): "tint" (n * 3, 3)
    triangle corners, "edges" (m * 2, 3) line ends, "boxes" (24 per part), and for Rest faded "nor" / "col" per corner.
    float32."""
    members = members or {}
    tint, edges, boxes, cols = [], [], [], []
    for ob in objs:
        m = _matrix(ob, inv)
        co, tri, e = _tri_edges(ob, members, plan.edges)
        if plan.tint or plan.faded or plan.through:
            tint.append(core.transform(co[tri.reshape(-1)], m))
            if colours:
                cols.append((len(tri) * 3, _part_colour(ob)))
        if plan.edges and e is not None and len(e):
            edges.append(core.transform(co[e.reshape(-1)], m))
        if plan.boxes:
            boxes.append(core.transform(np.array(ob.bound_box, np.float32), m))
    out = {"tint": np.concatenate(tint) if tint else None,
           "edges": np.concatenate(edges) if edges else None,
           "boxes": core.box_lines(np.stack(boxes)) if boxes else None}
    if colours and out["tint"] is not None:
        c = out["tint"].reshape(-1, 3, 3)
        n = np.cross(c[:, 1] - c[:, 0], c[:, 2] - c[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
        nor = np.repeat(n, 3, axis=0).astype(np.float32)       # a plain dict, never an ID property (test_idprops)
        col = np.concatenate([np.tile(np.array(c3, np.float32), (k, 1)) for k, c3 in cols])
        out.update(nor=nor, col=col)
    return out


def _part_colour(ob) -> tuple:
    """The part's own colour as the screen shows it (a material keeps its colour linear)."""
    m = ob.active_material
    c = tuple(m.diffuse_color[:3]) if m is not None else (0.45, 0.45, 0.45)
    return tuple(12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055
                 for v in (min(max(v, 0.0), 1.0) for v in c))


# ---------------------------------------------------------------------------
# show, clear, what is shown
# ---------------------------------------------------------------------------

def _selected_count(context) -> int:
    """How many objects are selected, as a cheap number for the draw (task 0711, 0668 BC 11: ``len(selected_objects)``
    made a list of every selected object – 7 ms at 100,000 all selected, at every draw of every 3D view). The selection
    changes only with a depsgraph update, which the handler sees: the number is kept until then."""
    if _SEL["n"] is None:
        _SEL["n"] = len(context.selected_objects)
    return _SEL["n"]


_SEL = {"n": None}


def _sel_sig(context=None) -> tuple:
    cheap = context is not None                  # a draw handler passes its context: the kept number; a script asks exactly
    context = context or bpy.context
    try:
        act = context.view_layer.objects.active
        return (act.name if act is not None else "",
                _selected_count(context) if cheap else len(context.selected_objects))
    except (AttributeError, ReferenceError):
        return ("", 0)


def _lesson_sig():
    """The lesson's pointing now (``highlight``'s own target, read – highlight.py is not changed), when it points at
    parts; None otherwise."""
    try:
        from . import highlight
        st = highlight._S
        if st.get("target") is not None and st.get("parts"):
            return id(st["target"])
    except Exception:  # noqa: BLE001
        pass
    return None


def show(scene, objs, *, kind: str, label: str = "", riders=(), source=None, members=None, frame=None,
         still=None, panels=(), on_clear=None, look: str = "") -> dict:
    """Show ``objs`` (the row's parts; empties bring the parts below them) in the look the user chose for ``kind``
    (``core.part_show.KINDS``). ``label`` = the row's name; ``riders`` = parts drawn in the lighter shade (a joint's
    stack); ``source`` = (kind, name) of the row (default (kind, label)); ``members`` = {merged object: member indices}
    – only those members' faces; ``frame`` = an object the parts are rigid with (a joint's motion empty: the batch
    follows it); ``still`` = a callable that says whether the row is still the list's (False ends the show);
    ``panels`` = panel ids whose folding ends it; ``on_clear`` = called once when the show ends; ``look`` = this look
    instead of the user's (tests, pictures). Returns the stats of making it."""
    t0 = time.perf_counter()
    clear()                                     # one row at a time: the row before ends (its ``on_clear`` too)
    main = meshes(objs)
    rid = [o for o in meshes(riders) if o not in set(main)]
    members = {o: tuple(ks) for o, ks in (members or {}).items() if o is not None}
    c = _hold(main, rid, frame)
    c["members"] = members
    lk = look or look_for(kind)
    _S.update(kind=kind, label=label, source=tuple(source) if source else (kind, label), look=lk,
              names=([o.name for o in main], [o.name for o in rid]), frame=frame.name if frame is not None else "",
              members={o.name: ks for o, ks in members.items()}, sel=_sel_sig(), still=still,
              panels=tuple(panels), on_clear=on_clear, lesson=_lesson_sig(), c=c, t0=None, check=False,
              pulse=not bpy.app.background, stats={}, label_box={})
    _make(c)
    _S["stats"]["show_s"] = time.perf_counter() - t0
    if not bpy.app.background:
        if _S["handle"] is None:
            _S["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW")
        if _S["label_handle"] is None:
            _S["label_handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw_label, (), "WINDOW", "POST_PIXEL")
        if _on_update not in bpy.app.handlers.depsgraph_update_post:
            bpy.app.handlers.depsgraph_update_post.append(_on_update)
        if not _S["timer"]:
            _S["timer"] = True
            bpy.app.timers.register(_tick, first_interval=core.PULSE_STEP)
    _redraw()
    return dict(_S["stats"])


def _visible(c) -> tuple:
    return ([o for o in c["main"] if o.visible_get()], [o for o in c["riders"] if o.visible_get()])


def _make(c) -> None:
    """The plan and the merged arrays of what is held now (visible parts only); the batches follow at the next draw."""
    t0 = time.perf_counter()
    main, rid = _visible(c)
    frame = c["frame"]
    tris, edges = count(main + rid, c["members"], core.needs_edges(_S["look"]))
    plan = core.plan(_S["look"], tris, edges)
    faded = plan.faded
    # the parts' own frame (a joint's motion: the batch follows the joint); Rest faded draws in world space
    inv = frame.matrix_world.inverted() if frame is not None and not faded else None
    _S["plan"] = plan
    _S["geo"] = {"main": arrays(main, plan, inv, c["members"], colours=faded),
                 "riders": arrays(rid, plan, inv, c["members"], colours=faded) if rid else None,
                 "world": inv is None}
    c["sig"] = _sig(c)
    _free_gpu()
    st = _S["stats"]
    st.update(parts=len(c["main"]) + len(c["riders"]), hidden=hidden(live=False), tris=tris, edges=edges,
              make_s=time.perf_counter() - t0, note=plan.note)


def _sig(c):
    """What makes the arrays stale: which held parts are visible, and – parts not rigid with a frame, and riders – where
    they are (relative to the frame). Only the held parts are looked at."""
    vis = np.fromiter((o.visible_get() for o in c["main"] + c["riders"]), bool, len(c["main"]) + len(c["riders"]))
    c["hidden"] = int(len(vis) - vis.sum())            # the label's count: worked out here, never per redraw
    frame = c["frame"]
    inv = frame.matrix_world.inverted() if frame is not None else None
    loose = c["riders"] if frame is not None else c["main"] + c["riders"]
    if not loose:
        return vis.tobytes(), b""
    mats = np.array([_matrix(o, inv) for o in loose], np.float32)
    return vis.tobytes(), mats.round(5).tobytes()


def hidden(live: bool = True) -> int:
    """How many of the shown parts are hidden in the view now (counted, not drawn). ``live=False``: the count of the
    last look at the parts (made with the arrays, and again after each change in the file) – what a redraw uses."""
    c = _S["c"] if _S["kind"] else None
    if c is None:
        return 0
    if not live and "hidden" in c:
        return c["hidden"]
    try:
        return sum(1 for o in c["main"] + c["riders"] if not o.visible_get())
    except ReferenceError:
        return 0


def refresh() -> None:
    """Something the show depends on changed (a part hidden or shown, a part moved, a look changed): the arrays are
    made again at the next draw."""
    if _S["kind"]:
        _S["check"] = True
        _redraw()


def settle(c=None) -> bool:
    """Make the arrays again if what they show changed since (``refresh`` / the depsgraph flag): the draw's own step,
    also for a check without a window. True when they were made again."""
    c = c if c is not None else held()
    if c is None:
        return False
    try:
        return _settle(c)
    except ReferenceError:              # task 0711 (0668 BC 10): a part freed between the 3 that ``_valid`` looks at
        _S["c"] = None
        c = held()
        _S["geo"] = None
        return _settle(c) if c is not None else False


def _settle(c) -> bool:
    if _S["check"]:
        _S["check"] = False
        if _sig(c) != c["sig"]:
            _make(c)
            return True
    if _S["geo"] is None:
        _make(c)
        return True
    return False


def restyle() -> None:
    """The user's look for the shown kind changed in Settings: the show takes it at once."""
    if _S["kind"] and _S["source"] is not None:
        _S["look"] = look_for(_S["kind"])
        c = held()
        if c is not None:
            _make(c)
        _redraw()


def active() -> dict:
    """What is shown: {"kind", "source", "label", "look", "main", "riders", "hidden", "plan", "text"} (object names);
    {"kind": ""} when nothing."""
    if not _S["kind"]:
        return {"kind": "", "source": None, "main": [], "riders": []}
    c = held()
    try:
        names = (([o.name for o in c["main"]], [o.name for o in c["riders"]]) if c is not None else _S["names"])
    except ReferenceError:              # task 0711 (0668 BC 10): a freed part in the list – take the parts again by name
        _S["c"] = None
        c = held()
        names = (([o.name for o in c["main"]], [o.name for o in c["riders"]]) if c is not None else _S["names"])
    return {"kind": _S["kind"], "source": _S["source"], "label": _S["label"], "look": _S["look"],
            "main": names[0], "riders": names[1], "hidden": hidden(), "plan": _S["plan"], "text": label_text()}


def label_text() -> str:
    c = _S["c"]
    n = len(c["main"]) + len(c["riders"]) if c is not None else 0
    plan = _S["plan"]
    return core.label_text(_S["label"], n, hidden(live=False), plan.note if plan is not None else "")


def stats() -> dict:
    return dict(_S["stats"])


def clear(quiet: bool = False) -> None:
    """End the show: handlers off, nothing held; ``on_clear`` once."""
    had = bool(_S["kind"])
    cb = _S["on_clear"]
    _S.update(kind="", label="", source=None, look="", plan=None, c=None, names=([], []), frame="", members={},
              sel=None, still=None, panels=(), on_clear=None, lesson=None, geo=None, t0=None, check=False,
              label_box={})
    _free_gpu()
    for key in ("handle", "label_handle"):
        if _S[key] is not None:
            try:
                bpy.types.SpaceView3D.draw_handler_remove(_S[key], "WINDOW")
            except (ValueError, RuntimeError):
                pass
            _S[key] = None
    while _on_update in bpy.app.handlers.depsgraph_update_post:
        bpy.app.handlers.depsgraph_update_post.remove(_on_update)
    if cb is not None and not quiet:
        try:
            cb()
        except Exception as e:  # noqa: BLE001 - one caller's tidy-up never stops the clear
            print("Fresing Render (part show, on clear):", e)
    if had:
        _redraw()


def _free_gpu() -> None:
    _S["gpu"] = None


def _redraw() -> None:
    from .redraw import regions
    wm = getattr(bpy.context, "window_manager", None)
    for win in getattr(wm, "windows", ()):
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                regions(area, "WINDOW")


def still_wanted(context=None) -> bool:
    """False once the show should end: the selection changed, the animation plays, the list's panel was folded, the
    row is no longer the list's (``still``), or a lesson started pointing at parts."""
    given = context                      # a draw handler passes its context (the kept selection count, 0711)
    context = context or bpy.context
    if not _S["kind"]:
        return False
    if _sel_sig(given) != _S["sel"]:
        return False
    screen = getattr(context, "screen", None)
    if screen is not None and screen.is_animation_playing:
        return False
    if _S["panels"]:
        from . import panels
        if not all(panels.is_open(p) for p in _S["panels"]):
            return False
    les = _lesson_sig()
    if les is not None and les != _S["lesson"]:
        return False
    still = _S["still"]
    if still is not None:
        try:
            if not still(context):
                return False
        except Exception:  # noqa: BLE001 - a list that cannot answer: its row is gone
            return False
    return True


# ---------------------------------------------------------------------------
# handlers
# ---------------------------------------------------------------------------

@persistent
def _on_update(_scene, depsgraph) -> None:
    """Only notes that objects changed (hidden, shown, moved); the next draw looks at the held parts. Never reads the
    updates' IDs (a freed mesh can still be named there: CLAUDE.md, 0475)."""
    try:
        if not _S["kind"]:
            return
        _SEL["n"] = None                         # the selection may have changed (0711)
        if (depsgraph.id_type_updated("OBJECT") or depsgraph.id_type_updated("COLLECTION")
                or depsgraph.id_type_updated("SCENE")):
            _S["check"] = True
    except Exception:  # noqa: BLE001
        pass


def _tick():
    """The pulse: a redraw every ``PULSE_STEP`` s until it settled (no timer left after it)."""
    if not _S["kind"]:
        _S["timer"] = False
        return None
    t0 = _S["t0"]
    if t0 is not None and (not _S["pulse"] or time.perf_counter() - t0 > core.PULSE + 0.05):
        _S["timer"] = False
        _redraw()
        return None
    _redraw()
    return core.PULSE_STEP


@persistent
def _on_load(_dummy=None) -> None:
    clear()
    _GEOM.clear()
    _GEOM_SIZE[0] = 0
    _NAMES.update(n=-1, map={})


@persistent
def _on_render(*_args) -> None:
    """A render starts (F12, the queue's own Blender has none): the show ends."""
    if _S["kind"]:
        try:
            clear()
        except Exception:  # noqa: BLE001
            pass


# ---------------------------------------------------------------------------
# drawing
# ---------------------------------------------------------------------------

_SH: dict = {}
_LIN = "vec3 lin(vec3 c){return mix(c/12.92, pow((c+0.055)/1.055, vec3(2.4)), step(vec3(0.04045), c));}\n"


def _lit():
    """Rest faded's parts: their own colour (screen values per corner) with a simple light."""
    if "lit" in _SH:
        return _SH["lit"]
    import gpu
    info = gpu.types.GPUShaderCreateInfo()
    info.push_constant("MAT4", "mvp")
    info.push_constant("VEC3", "light")
    info.push_constant("VEC3", "view")
    info.vertex_in(0, "VEC3", "pos")
    info.vertex_in(1, "VEC3", "nor")
    info.vertex_in(2, "VEC3", "col")
    iface = gpu.types.GPUStageInterfaceInfo("part_show_lit")
    iface.flat("VEC3", "c")
    info.vertex_out(iface)
    info.fragment_out(0, "VEC4", "frag")
    info.vertex_source("void main(){float s = 0.30 + 0.45*abs(dot(nor, light)) + 0.25*abs(dot(nor, view));"
                       "c = clamp(col*s, 0.0, 1.0); gl_Position = mvp*vec4(pos,1.0);}")
    info.fragment_source(_LIN + "void main(){frag = vec4(lin(c), 1.0);}")
    _SH["lit"] = gpu.shader.create_from_info(info)
    return _SH["lit"]


def _batches() -> dict:
    """The graphics-card batches of the arrays, made once per arrays."""
    if _S["gpu"] is not None:
        return _S["gpu"]
    import gpu
    from gpu_extras.batch import batch_for_shader

    from . import tint_draw
    out: dict = {}
    line = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    for part in ("main", "riders"):
        a = (_S["geo"] or {}).get(part)
        if not a:
            continue
        if a.get("tint") is not None and len(a["tint"]):
            if "col" in a:
                out[part + ".lit"] = batch_for_shader(_lit(), "TRIS", {"pos": a["tint"], "nor": a["nor"],
                                                                       "col": a["col"]})
            else:
                out[part + ".tint"] = tint_draw.batch(a["tint"])
        for k in ("edges", "boxes"):
            if a.get(k) is not None and len(a[k]):
                out[part + "." + k] = batch_for_shader(line, "LINES", {"pos": a[k]})
    _S["gpu"] = out
    return out


def _space_matrix():
    """The matrix the arrays are drawn with: the frame's world matrix, or None (world space)."""
    c = _S["c"]
    if c is None or (_S["geo"] or {}).get("world", True) or c["frame"] is None:
        return None
    return c["frame"].matrix_world


def _lines(batch, region, width, rgba, matrix, halo: bool, faint: bool) -> None:
    """Line pieces (edges, boxes) through covers, fainter behind: the GREATER pass at ``FAINT`` without the halo, then
    the LESS_EQUAL pass with the dark halo under the colour. Pulled a hair towards the camera (``FRAME_BIAS``) so the
    part's own faces at the line never hide it."""
    import gpu
    from mathutils import Matrix
    sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
    with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
        if matrix is not None:
            gpu.matrix.multiply_matrix(matrix)
        pull = Matrix.Identity(4)
        pull[2][3] = -FRAME_BIAS
        gpu.matrix.load_projection_matrix(pull @ gpu.matrix.get_projection_matrix())
        sh.bind()
        sh.uniform_float("viewportSize", (region.width, region.height))
        if faint:
            gpu.state.depth_test_set("GREATER")
            sh.uniform_float("lineWidth", width)
            sh.uniform_float("color", (*rgba[:3], rgba[3] * core.FAINT))
            batch.draw(sh)
        gpu.state.depth_test_set("LESS_EQUAL")
        if halo:
            sh.uniform_float("lineWidth", width + (core.HALO_PX - core.EDGE_PX))
            sh.uniform_float("color", core.EDGE_HALO)
            batch.draw(sh)
        sh.uniform_float("lineWidth", width)
        sh.uniform_float("color", rgba)
        batch.draw(sh)


def _sheet() -> tuple:
    """The fade sheet on the 3D view in use (asked at every draw): today's grey on a dark view, the view's own grey
    with today's alpha on a lighter one."""
    try:
        from ..core import ui_colours as U
        from . import ui_colours
        return U.sheet(ui_colours.ground(), core.SHEET)
    except Exception:  # noqa: BLE001 - no theme: today's value
        return core.SHEET


def _faded(b, matrix) -> None:
    """Rest faded: a grey sheet over the whole view, then the row's parts on top in their own colour (their own depth
    only: the depth buffer is cleared under them). Never a pass over the other parts."""
    import gpu
    from gpu_extras.batch import batch_for_shader
    from mathutils import Matrix, Vector
    flat = gpu.shader.from_builtin("UNIFORM_COLOR")
    with gpu.matrix.push_pop(), gpu.matrix.push_pop_projection():
        gpu.matrix.load_identity()
        gpu.matrix.load_projection_matrix(Matrix.Identity(4))
        gpu.state.depth_test_set("NONE")
        flat.bind()
        flat.uniform_float("color", _sheet())
        batch_for_shader(flat, "TRI_FAN", {"pos": [(-1, -1, 0), (1, -1, 0), (1, 1, 0), (-1, 1, 0)]}).draw(flat)
    gpu.state.active_framebuffer_get().clear(depth=1.0)
    gpu.state.depth_test_set("LESS_EQUAL")
    gpu.state.depth_mask_set(True)
    gpu.state.blend_set("NONE")
    sh = _lit()
    sh.bind()
    mvp = gpu.matrix.get_projection_matrix() @ gpu.matrix.get_model_view_matrix()
    sh.uniform_float("mvp", mvp if matrix is None else mvp @ matrix)
    rv3d = bpy.context.region_data
    sh.uniform_float("light", Vector((0.35, -0.55, 0.76)).normalized())
    sh.uniform_float("view", rv3d.view_rotation @ Vector((0.0, 0.0, 1.0)))
    for key in ("main.lit", "riders.lit"):
        if key in b:
            b[key].draw(sh)
    gpu.state.depth_mask_set(False)
    gpu.state.blend_set("ALPHA")


def _draw() -> None:
    t0 = time.perf_counter()
    try:
        context = bpy.context
        space = context.space_data
        if space is None or not space.overlay.show_overlays or not _S["kind"]:
            return
        try:
            from . import finish_view
            if finish_view.RECORDING[0] > 0:
                return
        except Exception:  # noqa: BLE001
            pass
        if not still_wanted(context):
            if not _S["busy"]:
                _S["busy"] = True
                bpy.app.timers.register(_clear_later, first_interval=0.0)    # not from inside a draw handler
            return
        c = held()
        if c is None:
            return
        settle(c)
        b = _batches()
        if _S["t0"] is None:
            _S["t0"] = time.perf_counter()
        k = core.strength(time.perf_counter() - _S["t0"], _S["pulse"])
        main_rgb, light_rgb = colours()
        hi = core.pulse_colour(main_rgb, k)
        lhi = core.pulse_colour(light_rgb, k)
        plan = _S["plan"]
        import gpu
        from . import tint_draw
        region = context.region
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_mask_set(False)
        m = _space_matrix()
        if plan.faded:
            _faded(b, None)
        if plan.through:
            gpu.state.depth_test_set("GREATER")
            for key in ("riders.tint", "main.tint"):
                if key in b:
                    tint_draw.draw(b[key], m, (*light_rgb, min(1.0, core.THROUGH_ALPHA * k)))
        if plan.tint:
            gpu.state.depth_test_set("LESS_EQUAL")
            if "riders.tint" in b:
                tint_draw.draw(b["riders.tint"], m, (*lhi, min(0.9, core.RIDER_ALPHA * k)))
            if "main.tint" in b:
                tint_draw.draw(b["main.tint"], m, (*hi, min(0.9, core.TINT_ALPHA * k)))
        width = core.EDGE_PX * (1.0 + 0.5 * (k - 1.0))
        for part, rgb in (("riders", lhi), ("main", hi)):
            if part + ".edges" in b:
                _lines(b[part + ".edges"], region, width, (*rgb, 1.0), m, halo=True, faint=True)
            if part + ".boxes" in b:
                _lines(b[part + ".boxes"], region, core.BOX_PX, (*rgb, 0.9), m, halo=True, faint=True)
        gpu.state.depth_test_set("NONE")
        gpu.state.depth_mask_set(False)
        gpu.state.blend_set("NONE")
    except Exception as e:  # noqa: BLE001 - drawing must never break the view
        print("Fresing Render (part show):", e)
    finally:
        dt = time.perf_counter() - t0
        st = _S["stats"]
        if _S["kind"] and _S["geo"] is not None:
            st["draws"] = st.get("draws", 0) + 1
            st["draw_s"] = dt
            st["draw_max"] = max(st.get("draw_max", 0.0), dt)
            if "first_draw_s" not in st:
                st["first_draw_s"] = dt
                if dt > core.PULSE_SLOW:            # one draw is slow: a pulse would stutter – steady at once
                    _S["pulse"] = False


def _clear_later():
    _S["busy"] = False
    if _S["kind"] and not still_wanted():
        clear()
    return None


def _draw_label() -> None:
    """POST_PIXEL: "<row name> · n parts · m hidden" in a dark box at the top of the view, a bar in the highlight
    colour at its left."""
    try:
        if not _S["kind"]:
            return
        context = bpy.context
        space, region = context.space_data, context.region
        if space is None or region is None or not space.overlay.show_overlays:
            return
        text = label_text()
        import blf
        import gpu
        from gpu_extras.batch import batch_for_shader
        scale = context.preferences.system.ui_scale or 1.0
        font = 0
        blf.size(font, core.LABEL_PT * scale)
        w, th = blf.dimensions(font, text)
        pad = 7 * scale
        bw, bh = w + 2 * pad + 5 * scale, th + 2 * pad
        x = max(4 * scale, (region.width - bw) / 2)
        y = region.height - core.LABEL_TOP * scale - bh
        _S["label_box"][region.as_pointer()] = (x, y, bw, bh, text)         # per view: tests read it
        flat = gpu.shader.from_builtin("UNIFORM_COLOR")
        gpu.state.blend_set("ALPHA")
        flat.bind()
        flat.uniform_float("color", core.LABEL_BOX)
        batch_for_shader(flat, "TRI_FAN", {"pos": [(x, y), (x + bw, y), (x + bw, y + bh), (x, y + bh)]}).draw(flat)
        flat.uniform_float("color", (*colours()[0], 1.0))
        bar = 4 * scale
        batch_for_shader(flat, "TRI_FAN", {"pos": [(x, y), (x + bar, y), (x + bar, y + bh), (x, y + bh)]}).draw(flat)
        blf.color(font, *core.LABEL_TEXT)
        blf.position(font, x + pad + 5 * scale, y + pad, 0)
        blf.draw(font, text)
        gpu.state.blend_set("NONE")
    except Exception as e:  # noqa: BLE001 - drawing must never break the view
        print("Fresing Render (part show label):", e)


# ---------------------------------------------------------------------------
# a test hook (the list wiring is task 0476b's): a paint group's parts
# ---------------------------------------------------------------------------

def show_group(scene, group: str, look: str = "") -> dict:
    """Show the parts of the paint / look group ``group`` (kind "groups"). For tests, the PC check, the tour and the
    pictures until 0476b wires the lists (one pass over the parts, as the group's "Select its parts" button)."""
    from . import logic
    return show(scene, logic.parts_in_group(scene, group), kind="groups", label=group, look=look)


# ---------------------------------------------------------------------------
# Esc over the 3D view, register
# ---------------------------------------------------------------------------

# task 0779: functions that say "Esc is for something else now" (a tried value on the review's card goes back first)
ESC_FIRST: list = []


class FRESING_OT_part_show_clear(bpy.types.Operator):
    """Stop showing the clicked row's parts in the view"""

    bl_idname = "fresing.part_show_clear"
    fr_client_view = "Esc ends a list row's picture (task 0476a)"
    bl_label = "Stop showing the row's parts"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        area = getattr(context, "area", None)
        return bool(_S["kind"]) and area is not None and area.type == "VIEW_3D" and not any(f() for f in ESC_FIRST)

    def execute(self, context):
        clear()
        return {"FINISHED"}


class FRESING_OT_settings_part_show_reset(bpy.types.Operator):
    """Puts every kind of list back to its standard look: Edges only for paint and look groups, welds and decals,
    Selection for the Structure tree, Tint + edges for the rest"""

    bl_idname = "fresing.settings_part_show_reset"
    bl_label = "Reset to standard"
    bl_options = {"INTERNAL"}

    def execute(self, context):
        reset_looks()
        return {"FINISHED"}


CLASSES = (FRESING_OT_part_show_clear, FRESING_OT_settings_part_show_reset)
_KEYMAPS: list = []


def add_keys() -> None:
    """Esc in Blender's "Frames" keymap, first (``head``): Blender's own Esc there (cancel playback) takes it before any
    other keymap of the 3D view (as the function windows' Esc, CLAUDE.md 0282). Its poll is False with no row shown,
    so Esc goes on to Blender as before."""
    wm = bpy.context.window_manager
    kc = wm.keyconfigs.addon if wm is not None else None
    if kc is None:
        return
    remove_keys()
    km = kc.keymaps.new(name="Frames", space_type="EMPTY")
    _KEYMAPS.append((km, km.keymap_items.new(FRESING_OT_part_show_clear.bl_idname, "ESC", "PRESS", head=True)))


def remove_keys() -> None:
    for km, kmi in _KEYMAPS:
        try:
            km.keymap_items.remove(kmi)
        except (RuntimeError, ReferenceError):
            pass
    _KEYMAPS.clear()


def register() -> None:
    for lst, fn in ((bpy.app.handlers.load_pre, _on_load), (bpy.app.handlers.render_init, _on_render)):
        if fn not in lst:
            lst.append(fn)
    if not bpy.app.background:
        add_keys()


def unregister() -> None:
    clear(quiet=True)
    remove_keys()
    for lst, fn in ((bpy.app.handlers.load_pre, _on_load), (bpy.app.handlers.render_init, _on_render)):
        while fn in lst:
            lst.remove(fn)


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: show a row's parts (task 0476a): the ten looks' preferences and Settings > Look > Show a row's parts (order 50).
# ---------------------------------------------------------------------------------------------------------------------

from bpy.props import EnumProperty  # noqa: E402

from ..core.settings_pages import Section  # noqa: E402


def _part_show_changed(self, context):
    restyle()


def _part_show_look(kind):
    """Task 0476a: one drop-down per kind of list (Fresing Settings > Look > Show a row's parts): the five looks
    (+ Selection for Structure), the owner's standard as default, the tooltip naming its lists."""
    k = core.BY_KEY[kind]
    items = [(key, title, tip) for key, title, tip in core.LOOKS]
    if k.selection:
        items.insert(0, core.SELECTION_LOOK)
    return EnumProperty(
        name=k.name, default=k.standard, update=_part_show_changed, items=items,
        description=f"How a click on a row of {k.lists} shows its parts in the 3D view – a picture over the view, "
                    "never a selection. Kept for you, never in a project")


PREFS = {
    "part_show_structure": _part_show_look("structure"),
    "part_show_groups": _part_show_look("groups"),
    "part_show_welds": _part_show_look("welds"),
    "part_show_joints": _part_show_look("joints"),
    "part_show_lead": _part_show_look("lead"),
    "part_show_cables": _part_show_look("cables"),
    "part_show_cuts": _part_show_look("cuts"),
    "part_show_lifting": _part_show_look("lifting"),
    "part_show_visibility": _part_show_look("visibility"),
    "part_show_single": _part_show_look("single"),
}


def draw_settings(layout, context, p) -> None:
    """Task 0476a (owner's picks 4 Dec 2026): how a click on a list row shows its parts in the view – one drop-down per
    kind of list, the owner's standards, Reset to standard; kept per user like the colours."""
    from . import ui
    col = layout.column()
    col.label(text="Show a row's parts", icon="RESTRICT_SELECT_OFF")
    ui.hint(col, context, "A click on a row of a list (a paint group, a joint, a cable …) shows its parts in the view "
                          "in the highlight colour – a picture, never a selection. Esc or a click in the view ends it")
    sp = ui.split_props(col)
    for k in core.KINDS:
        sp.prop(p, core.setting(k.key))
    ui.hint(col, context, "Rest faded looks like a lesson pointing at a part. Very big rows are drawn simpler: tint + "
                          "boxes, then boxes")
    row = col.row()
    row.enabled = not is_standard(p)
    row.operator("fresing.settings_part_show_reset", text="Reset to standard", icon="LOOP_BACK")


SETTINGS_SECTIONS = (Section("colours", "part_show", 50, draw_settings),)
