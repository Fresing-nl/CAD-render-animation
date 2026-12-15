"""Make lifting gear – the window's state (task 0606; study 0505, the core of task 0605).

The owner makes his own spreader beam, lifting frame, yoke or special tool from its STEP file (door 1) or from parts
already in the project (door 2): the app proposes where it hangs and where loads hang (``core/lifting_own``), he types
the WLL from the plate and keeps it with **Use once** (in this project) or **Save to my library** (the "Lifting
equipment" folder). This module is the window's state and everything that can run without a window (tests, the PC
check, the test tour); ``own_gear_view.py`` is the window itself (layout, drawing, hover, clicks, keys).

* The state is a Python dict ``S`` and the window manager's ``own_gear_fields`` (``ops_own_gear.FROwnGearFields``):
  never saved in the project and never on Blender's undo stack. The window has its own history for its clicks
  (``snapshot`` / ``undo``, 50 steps). Nothing enters the project until ``use_once``, which runs inside ONE operator
  with an undo step (``fresing.own_gear_keep``; task 0565's undo rule).
* The model is held in its own coordinates (``S["mesh"]``: the parts merged; ``S["bvh"]`` for clicks; each triangle's
  round face ``S["tri_axis"]`` and ``S["axes"]``) and never as objects of the project.
* **Edit…** (owner's answer Q4) opens a gear kept in the project (``edit_project``) or saved in the library
  (``edit_library``) again with its points, positions and WLLs (``LO.read``); its model then comes from the project's
  mesh or the ``.glb`` saved beside the library item (``core/lifting_own_model``), already in the item's own frame.
"""
from __future__ import annotations

import copy
import json
import os
import time

import bpy
import numpy as np

from ..core import gear_points as GP
from ..core import lifting_own as LO
from ..core import lifting_own_model as LM
from ..core import units_text as UT

STEPS = ("model", "kind", "points", "wll", "name")     # "6 Keep it" is the page's footer: always in view
NEAR_M = 0.06                   # a click this near a point (m, at least its hole's Ø) ticks / unticks it
HISTORY = 50                    # the window's own Ctrl+Z steps
MESH_PREFIX = "FR gear "        # the project's mesh of a gear kept with Use once

S: dict = {}


def _fresh() -> dict:
    return {"door": "FILE", "file": "", "job": None, "parts": [], "item": None, "mesh": None, "bvh": None,
            "tri_axis": None, "axes": None, "axis_part": None, "hover": None, "msg": "", "bad": False,
            "open": "model", "history": [], "scene": "", "batch": None, "framed": False, "edit": None,
            "read_s": None, "find_s": None, "picture_s": None, "icon": 0, "image": None, "filling": False,
            "t_read": 0.0, "kept_positions": {}}


S.update(_fresh())


def _view():
    from . import own_gear_view
    return own_gear_view


def redraw() -> None:
    try:
        _view().redraw()
    except Exception:  # noqa: BLE001 – no window (background, tests)
        pass


def say(text: str, bad: bool = False) -> None:
    S["msg"], S["bad"] = text, bad
    redraw()


def F():
    """The typed fields (window manager: never saved in the project, never undone)."""
    return bpy.context.window_manager.own_gear_fields


def reset() -> None:
    """Forget the gear (a new file, another project)."""
    job = S.get("job")
    if job is not None:
        try:
            job.cancel()
        except Exception:  # noqa: BLE001
            pass
    keep = {k: S[k] for k in ("scene",) if k in S}
    S.clear()
    S.update(_fresh())
    S.update(keep)


def _clear_model() -> None:
    S.update(parts=[], item=None, mesh=None, bvh=None, tri_axis=None, axes=None, axis_part=None, hover=None,
             batch=None, history=[], framed=False, find_s=None, read_s=None, edit=None, icon=0, image=None,
             page_top=0, page_bottom=0, kept_positions={})


# --------------------------------------------------------------------------------------------------------------------
# the model: door 1 (a STEP file) and door 2 (parts in this project)

def start_file(path: str) -> str:
    """Start reading a STEP file with the import's own reader in its own process (draft facets; nothing enters the
    project). '' or why not. A timer follows it (``poll_job``); ``cancel_file`` stops it."""
    from ..importer.runner import ImportJob
    from .ops_import import cache_root
    if not path or not os.path.isfile(path):
        return "Pick the STEP file of the item"
    if os.path.splitext(path)[1].lower() not in (".step", ".stp"):
        return "Not a STEP file: pick the item's .step or .stp file"
    cancel_file()
    _clear_model()
    S.update(door="FILE", file=path, t_read=time.perf_counter())
    job = ImportJob(path, "draft", cache_root())
    S["job"] = job
    if job.cached:
        job.done = True
    else:
        job.start()
    if not bpy.app.background:
        bpy.app.timers.register(poll_job, first_interval=0.1)
    say(f"Reading {os.path.basename(path)} …")
    return ""


def cancel_file() -> bool:
    """Stop a file being read (Cancel). True when one was."""
    job = S.get("job")
    if job is None:
        return False
    S["job"] = None
    try:
        job.cancel()
    except Exception:  # noqa: BLE001
        pass
    say("Not read: cancelled")
    return True


def reading() -> tuple:
    """(True, percent) while a file is read."""
    job = S.get("job")
    return (job is not None, float(getattr(job, "pct", 0.0) or 0.0) if job is not None else 0.0)


def poll_job():
    """Timer: follows the file being read; takes the parts when it is done."""
    job = S.get("job")
    if job is None:
        return None
    if not job.done and not job.poll():
        say(f"Reading {os.path.basename(S['file'])} … {job.pct:.0f} %")
        return 0.2
    S["job"] = None
    if job.error:
        say(f"Not read: {job.error}", True)
        return None
    try:
        parts = LO.parts_from_cache(job.cache_dir)
        S["read_s"] = time.perf_counter() - S["t_read"]
        take(parts, LO.model_name(job.cache_dir), os.path.basename(S["file"]))
    except Exception as exc:  # noqa: BLE001 – a broken cache, a model without parts
        say(f"Not read: {exc}", True)
    return None


def read_file_now(path: str, timeout: float = 300.0) -> str:
    """Tests, the PC check, the tour: read the file and wait. '' or why not."""
    err = start_file(path)
    if err:
        return err
    job = S["job"]
    t0 = time.perf_counter()
    while job is not None and not job.done and not job.poll():
        if time.perf_counter() - t0 > timeout:
            cancel_file()
            return "The file took too long to read"
        time.sleep(0.05)
    poll_job()
    return "" if S["item"] is not None else (S["msg"] or "not read")


def parts_of_objects(objs) -> list:
    """``LO.Part`` of the given parts and every part under them (a selected sub-assembly), world coordinates. Equal
    meshes hand the same arrays over (measured once). Hidden parts are read where they are (``logic.world``)."""
    from . import logic, tree_maps
    want, seen = [], set()
    with tree_maps.operation():
        stack = list(objs)
        while stack:
            ob = stack.pop()
            if ob is None or ob.name in seen:
                continue
            seen.add(ob.name)
            if ob.type == "MESH" and ob.data is not None and len(ob.data.vertices):
                want.append(ob)
            stack += list(tree_maps.children(ob))
    arrays: dict = {}
    out = []
    for ob in sorted(want, key=lambda o: o.name):
        me = ob.data
        if me.name not in arrays:
            n = len(me.vertices)
            P = np.empty(n * 3, np.float32)
            me.vertices.foreach_get("co", P)
            me.calc_loop_triangles()
            m = len(me.loop_triangles)
            T = np.empty(m * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", T)
            try:
                ax = np.asarray(me.get("fr_axes", []), float).reshape(-1, 7)
                af = np.asarray(me.get("fr_axis_faces", []), np.int64).reshape(-1, 3)
            except ValueError:
                ax, af = np.zeros((0, 7)), np.zeros((0, 3), np.int64)
            if len(me.polygons) != m:          # the importer's meshes are all triangles; a hand-made one is not
                af = np.zeros((0, 3), np.int64)
            arrays[me.name] = (P.reshape(-1, 3), T.reshape(-1, 3), ax, af)
        P, T, ax, af = arrays[me.name]
        M = np.array(logic.world(ob), float)
        out.append(LO.Part(ob.name, M, ax, points=P, triangles=T, axis_faces=af, material=""))
    return out


def _top_object(objs):
    """The selected object highest in the tree (its name names the item)."""
    names = {o.name for o in objs}
    for o in objs:
        p = o.parent
        while p is not None and p.name not in names:
            p = p.parent
        if p is None:
            return o
    return objs[0] if objs else None


def take_objects(context, objs) -> str:
    """Door 2: the selected parts (and the parts under a selected sub-assembly) as the item. '' or why not."""
    objs = [o for o in objs if o is not None]
    if not objs:
        return "Select the item's parts (or its sub-assembly) in the main 3D view first"
    cancel_file()
    _clear_model()
    S["door"] = "PROJECT"
    S["file"] = ""
    S["scene"] = context.scene.name
    t = time.perf_counter()
    parts = parts_of_objects(objs)
    if not parts:
        return "The selection holds no part with a shape: select the item's parts in the main 3D view"
    S["read_s"] = time.perf_counter() - t
    top = _top_object(objs)
    take(parts, top.name if top is not None else "", context.scene.name)
    return ""


def take(parts: list, name: str, made_from: str) -> None:
    """The parts read: the item proposed (points, kind, positions), the fields filled, the view framed."""
    t = time.perf_counter()
    if not name or LO.is_default_name(name):           # "Assembly2", "Part1": the file's own name says more
        name = os.path.splitext(made_from)[0] if S["door"] == "FILE" else (name or "")
    item = LO.make(parts, name=name, made_from=made_from)
    S["find_s"] = time.perf_counter() - t
    S["parts"] = parts
    S["item"] = item
    S["history"] = []
    _mesh(parts)
    fill_fields()
    t0 = time.perf_counter()
    picture()
    S["picture_s"] = time.perf_counter() - t0
    S["open"] = first_open()
    t = sum(1 for q in item.top if q.sure)
    b = sum(1 for q in item.bottom if q.sure)
    from ..core.words import plural
    say(f"{plural(len(parts), 'part')} read – {t} top and {plural(b, 'bottom point')} proposed: check them on the "
        "right, then type the WLL")
    try:
        _view().frame()
    except Exception:  # noqa: BLE001
        pass


def _mesh(parts: list) -> None:
    """One mesh of the model for the view (the parts' world coordinates), each triangle's round face – for hover."""
    P, T, A, AX, AP = [], [], [], [], []
    n = 0
    k0 = 0
    for pi, pt in enumerate(parts):
        if not pt.has_mesh:
            continue
        w = pt.points.astype(float) @ pt.M[:3, :3].T + pt.M[:3, 3]
        tri = np.asarray(pt.triangles, np.int64)
        P.append(w.astype(np.float32))
        T.append(tri + n)
        ta = np.full(len(tri), -1, np.int64)
        for start, count, ai in np.asarray(pt.axis_faces, np.int64).reshape(-1, 3):
            if 0 <= ai < len(pt.axes):
                ta[int(start):int(start) + int(count)] = k0 + int(ai)
        A.append(ta)
        for row in np.asarray(pt.axes, float).reshape(-1, 7):
            o = pt.M[:3, :3] @ row[0:3] + pt.M[:3, 3]
            d = pt.M[:3, :3] @ row[3:6]
            d = d / max(float(np.linalg.norm(d)), 1e-12)
            AX.append((o, d, abs(float(row[6])) * float(np.linalg.norm(pt.M[:3, 0]))))
            AP.append(pi)
        k0 += len(pt.axes)
        n += len(w)
    if not P:
        S.update(mesh=None, bvh=None, tri_axis=None, axes=[], axis_part=[])
        return
    pts = np.concatenate(P)
    tris = np.concatenate(T)
    S["mesh"] = (pts, tris)
    tri_axis = np.concatenate(A)
    S["tri_axis"] = tri_axis
    S["axes"] = AX
    S["axis_part"] = AP
    from mathutils.bvhtree import BVHTree
    S["bvh"] = BVHTree.FromPolygons(pts.astype(float).tolist(), tris.tolist(), all_triangles=True)
    S["batch"] = None


# --------------------------------------------------------------------------------------------------------------------
# the fields

def fill_fields() -> None:
    """The item's values into the window's fields (after reading, Edit…, a click that changed the positions, undo)."""
    it = S["item"]
    f = F()
    S["filling"] = True                                # the fields' updates wait: they would read the old fields
    try:
        if it is None:
            f.name, f.wll, f.mass_plate, f.angle = "", 0.0, 0.0, 0.0
            f.positions.clear()
            return
        f.kind = it.kind
        f.name = it.name
        f.wll = float(it.wll or 0.0)
        f.mass_plate = float(it.mass_plate or 0.0)
        a = it.top_sling_angle_max
        if a and f.angle_from == "LEVEL":
            a = LO.from_level(a)
        f.angle = float(a or 0.0)
        f.positions.clear()
        for p in it.positions:
            r = f.positions.add()
            r.name = p.name
            r.wll = float(p.wll or 0.0)
        f.position = int(it.position)
    finally:
        S["filling"] = False


def sync_fields() -> None:
    """The typed fields into the item (before the checks, Use once, Save)."""
    it = S["item"]
    if it is None or S.get("filling"):
        return
    f = F()
    it.name = f.name.strip()
    if f.kind != it.kind:
        LO.set_kind(it, f.kind)
    it.wll = f.wll if f.wll > 0 else None
    it.mass_plate = f.mass_plate if f.mass_plate > 0 else None
    a = f.angle if f.angle > 0 else None
    it.top_sling_angle_max = LO.from_level(a) if a is not None and f.angle_from == "LEVEL" else a
    for i, p in enumerate(f.positions):
        if i < len(it.positions):
            it.positions[i].wll = p.wll if p.wll > 0 else None
            if p.name.strip():
                it.positions[i].name = p.name.strip()


# --------------------------------------------------------------------------------------------------------------------
# the points: clicks, history

def snapshot(sync: bool = True) -> None:
    """Keep the item as it is for the window's own Ctrl+Z (before a change). ``sync=False``: the fields already hold
    the change (a switch of "What it is"), so the item is kept as it was."""
    it = S["item"]
    if it is None:
        return
    if sync:
        sync_fields()
    S["history"].append(copy.deepcopy(it))
    del S["history"][:-HISTORY]


def undo() -> bool:
    """The window's own Ctrl+Z: the last click back (the project is not touched)."""
    if not S["history"]:
        say("Nothing to undo in this window")
        return False
    now = S["item"]
    sync_fields()
    _remember_positions(now)
    back = S["history"].pop()
    # what was typed is not a click: the typed values stay (Ctrl+Z in a field takes typing back)
    back.name, back.wll, back.mass_plate = now.name, now.wll, now.mass_plate
    back.top_sling_angle_max = now.top_sling_angle_max
    _restore_positions(back)
    S["item"] = back
    fill_fields()
    say("Undone – the window's last change")
    return True


def look(origin, direction):
    """(hit point, round face or -1, triangle) of the model under a ray, or None."""
    from mathutils import Vector
    bvh = S["bvh"]
    if bvh is None:
        return None
    loc, _n, idx, _d = bvh.ray_cast(Vector(origin), Vector(direction))
    if loc is None:
        return None
    ta = S["tri_axis"]
    k = int(ta[idx]) if idx is not None and ta is not None and idx < len(ta) else -1
    return (np.array(loc), k, idx)


def hole(k: int):
    """(centre, axis, Ø m, plate m, part name) of round face ``k`` (the model's coordinates)."""
    o, d, r = S["axes"][k]
    pts, tris = S["mesh"]
    sel = tris[S["tri_axis"] == k].ravel()
    c, axis, bore, plate = GP.round_hole(pts[sel], o, d, 2000.0 * r)
    pi = S["axis_part"][k]
    return c, axis, bore, plate, (S["parts"][pi].name if 0 <= pi < len(S["parts"]) else "")


def all_points():
    """[(Point, "top" | "bottom" | "")] – "" = a grey row not used yet."""
    it = S["item"]
    if it is None:
        return []
    return [(q, "top") for q in it.top] + [(q, "bottom") for q in it.bottom] + [(q, "") for q in it.left_out]


def near_point(p, reach: float, patterns: bool = True):
    """(distance, point, where) of the nearest point within reach of p, or None; ``patterns=False``: a grey row that
    is a bolted joint's pattern is passed over (a click never makes one a lift point – 0605)."""
    best = None
    for q, where in all_points():
        if not patterns and where == "" and q.kind == "pattern":
            continue
        d = float(np.linalg.norm(np.asarray(q.p, float) - np.asarray(p, float)))
        if d <= max(reach, NEAR_M) and (best is None or d < best[0]):
            best = (d, q, where)
    return best


def is_top(p) -> bool:
    """Above the middle of the item's height (along its up)."""
    it = S["item"]
    up = np.asarray(it.up, float)
    up = up / max(float(np.linalg.norm(up)), 1e-12)
    mid = (np.asarray(it.lo, float) + np.asarray(it.hi, float)) / 2.0
    return float((np.asarray(p, float) - mid) @ up) > 0.0


def toggle(where: str, index: int) -> str:
    """Tick / untick a listed point (a grey row is added). Words of what happened."""
    it = S["item"]
    if it is None:
        return "Not yet: pick the model first"
    rows = {"top": it.top, "bottom": it.bottom, "": it.left_out}.get(where)
    if rows is None or not 0 <= index < len(rows):
        return "Not that point: the list changed"
    snapshot()
    q = rows[index]
    if where == "":
        return _add_grey(q)
    q.sure = not q.sure
    _renamed()
    return f"{q.label}: {'ticked' if q.sure else 'not ticked'}"


def _add_grey(q) -> str:
    it = S["item"]
    it.left_out.remove(q)
    q.where = q.where if q.where in ("top", "bottom") else ("top" if is_top(q.p) else "bottom")
    q.sure = True
    (it.top if q.where == "top" else it.bottom).append(q)
    _renamed()
    return f"Added: {q.label} ({q.where})"


def click_ray(origin, direction, click_as: str = "AUTO") -> str:
    """A click along this ray: a proposed point ticked / unticked, a grey row added, or the hole added as a new
    point. The words of what happened (a refusal starts with "Not")."""
    it = S["item"]
    if it is None:
        return "Not yet: pick the model first"
    hit = look(origin, direction)
    if hit is None:
        return "Not the item – click on its holes, eyes or hooks"
    loc, k, _tri = hit
    if k >= 0:
        c, axis, bore, plate, part = hole(k)
        reach = bore or 0.0
    else:
        c, axis, bore, plate, part, reach = loc, None, None, None, "", 0.0
    near = near_point(c, reach, patterns=False)
    if near is not None:
        snapshot()
        _d, q, where = near
        if where == "":
            return _add_grey(q)
        q.sure = not q.sure
        _renamed()
        return f"{q.label}: {'ticked' if q.sure else 'not ticked'}"
    if k < 0:
        return GP.NOT_HOLE
    if bore is None:
        return "Not a hole a shackle goes through: click on a round hole"
    snapshot()
    where = ("top" if is_top(c) else "bottom") if click_as == "AUTO" else click_as.lower()
    q = LO.picked(c, where, part=part, bore=bore, plate=plate, axis=axis)
    (it.top if where == "top" else it.bottom).append(q)
    _renamed()
    of = f" of {part}" if part and not LO.is_default_name(part) and S["door"] != "EDIT" else ""
    return f"Added: {q.label}, a {where} point in the Ø{UT.mm(bore)} hole{of}"


def _renamed() -> None:
    """After a change of the points: names and positions again (the typed position WLLs kept by name)."""
    it = S["item"]
    sync_fields()
    _remember_positions(it)
    if S["door"] == "EDIT":                            # the saved names stay; a new point gets a free one
        _name_new(it)
    else:
        LO.name_points(it.top, it.bottom, it.left_out)
    it.positions = LO.propose_positions(it.bottom, it.top, it.cog)
    _restore_positions(it)
    it.position = min(it.position, max(0, len(it.positions) - 1))
    fill_fields()


def _position_key(it, pos) -> tuple:
    """A position by the places of its load points (its name may be typed, its index may move)."""
    return tuple(sorted(tuple(np.round(np.asarray(it.bottom[i].p, float), 4)) for i in pos.bottom
                        if 0 <= i < len(it.bottom)))


def _remember_positions(it) -> None:
    """Keep each position's name and typed WLL by its load points – a click that proposes the positions again (an
    unticked top point, then ticked again) gives them back (found by the independent tests of task 0606)."""
    kept = S.setdefault("kept_positions", {})
    for p in it.positions:
        key = _position_key(it, p)
        if key:
            kept[key] = (p.name, p.wll)


def _restore_positions(it) -> None:
    kept = S.get("kept_positions") or {}
    for p in it.positions:
        old = kept.get(_position_key(it, p))
        if old is not None:
            p.name = old[0] or p.name
            if p.wll is None:
                p.wll = old[1]


def _name_new(it) -> None:
    """Names for the points that have none (a gear opened again keeps its saved names)."""
    used = {q.name for q, _w in all_points() if q.name}
    for i, q in enumerate(it.top):
        if not q.name:
            k = i + 1
            while f"Top {k}" in used:
                k += 1
            q.name = f"Top {k}"
            used.add(q.name)
    k = 0
    for q in it.bottom:
        if not q.name:
            while (chr(ord("A") + k) if k < 26 else f"P{k + 1}") in used:
                k += 1
            q.name = chr(ord("A") + k) if k < 26 else f"P{k + 1}"
            used.add(q.name)


def set_position(i: int) -> None:
    it = S["item"]
    if it is not None and 0 <= i < len(it.positions):
        it.position = i
        F().position = i


def hole_rays() -> list:
    """[(origin, direction, Ø mm, part)] – a ray into every round face of the model (tests, the tour, the PC check)."""
    out = []
    if not S["axes"] or S["mesh"] is None:
        return out
    pts, tris = S["mesh"]
    for k, (o, d, _r) in enumerate(S["axes"]):
        sel = tris[S["tri_axis"] == k]
        if not len(sel):
            continue
        c = pts[sel[len(sel) // 2]].mean(axis=0).astype(float)
        foot = o + d * float((c - o) @ d)
        v = c - foot
        if np.linalg.norm(v) < 1e-6:
            continue
        out.append((foot, v / np.linalg.norm(v), 2000.0 * _r, S["parts"][S["axis_part"][k]].name
                    if S["parts"] else ""))
    return out


# --------------------------------------------------------------------------------------------------------------------
# the steps

NAME_MAX = 80                    # characters: a library item's name is its folder's and file's name too


def name_problem(name: str) -> str:
    """Why a name cannot be saved ('' = it can): one the checks above it already refuse (empty) gives ''."""
    from ..core import lifting_library as LL
    name = (name or "").strip()
    if not name:
        return ""
    if len(name) > NAME_MAX:
        return f"The name is {len(name)} characters long: at most {NAME_MAX} (it names the item's file too)"
    try:
        LL.folder_name(name)
    except LL.LibraryError:
        return "The name needs a letter or a digit (it names the item's file too)"
    return ""


def checks() -> list:
    if S["item"] is None:
        return []
    sync_fields()
    cs = LO.checks(S["item"])
    why = name_problem(S["item"].name)
    if why:
        cs = [LO.Check(LO.RED, why, "bad_name")] + list(cs)
    return cs


POINT_IDS = {"no_top", "no_bottom", "bottom_above_top", "empty_position", "no_position"}
WLL_IDS = {"no_wll", "no_position_wll", "bad_wll", "bad_mass", "no_mass", "bad_angle"}


def step_done(step: str, cs=None) -> bool:
    it = S["item"]
    if step == "model":
        return it is not None
    if it is None:
        return False
    ids = {c.id for c in (checks() if cs is None else cs) if c.level == LO.RED}
    return {"kind": True, "points": not ids & POINT_IDS, "wll": not ids & WLL_IDS,
            "name": not ids & {"no_name", "bad_name"}}.get(step, False)


def first_open() -> str:
    """The step to open: the first not done ('' = all done: every step folded, the footer's buttons in view)."""
    cs = checks()
    return next((s for s in STEPS if not step_done(s, cs)), "")


def advance() -> None:
    """After a typed field: the next step not done opens by itself (fewer clicks)."""
    S["open"] = first_open()
    redraw()


# --------------------------------------------------------------------------------------------------------------------
# the picture

_PREVIEWS: dict = {}


def picture() -> int:
    """The item's picture, drawn from its model by 0544's drawer (graphics card, else NumPy), 256 px; a previews icon
    id for the page (0 without a model)."""
    from ..core import lifting_pictures as LP
    from ..core import lifting_shapes as SH
    from . import gear_pictures as GPIC
    S["icon"], S["image"] = 0, None
    it = S["item"]
    if S["mesh"] is None or it is None:
        return 0
    m = LO.merged_mesh(S["parts"], origin_world=LO.origin(it), up=it.up) if S["parts"] else None
    if m is not None and len(m["triangles"]):
        pts, tris = m["points"], m["triangles"]
    else:
        pts, tris = S["mesh"]
    o = np.array([(pts[:, 0].min() + pts[:, 0].max()) / 2, (pts[:, 1].min() + pts[:, 1].max()) / 2, pts[:, 2].min()])
    imgs = GPIC.draw([(SH.Mesh(pts.astype(float) - o, np.asarray(tris)), LP.STEEL)], LP.DEFAULT_VIEW)
    img = imgs[max(imgs)]
    S["image"] = img
    if bpy.app.background:
        return 0
    from bpy.utils import previews
    if "p" not in _PREVIEWS:
        _PREVIEWS["p"] = previews.new()
    pc = _PREVIEWS["p"]
    pv = pc.get("own_gear") or pc.new("own_gear")
    n = img.shape[0]
    pv.icon_size = pv.image_size = (n, n)
    flat = np.ascontiguousarray(img, np.float32).ravel()
    pv.image_pixels_float = flat
    pv.icon_pixels_float = flat
    S["icon"] = pv.icon_id
    return pv.icon_id


def free_previews() -> None:
    from bpy.utils import previews
    for pc in _PREVIEWS.values():
        try:
            previews.remove(pc)
        except Exception:  # noqa: BLE001
            pass
    _PREVIEWS.clear()


# --------------------------------------------------------------------------------------------------------------------
# keep it: Use once (the project) / Save to my library

def project_scene():
    return bpy.data.scenes.get(S["scene"]) if S["scene"] else None


def _model_in_frame():
    """(points, triangles, axes (k, 7), axis_faces) of the item's model in its own frame (z up, origin under the top
    points' middle, halfway up) – what the project and the library keep."""
    it = S["item"]
    o = np.asarray(LO.origin(it), float)
    if S["parts"]:
        m = LO.merged_mesh(S["parts"], origin_world=o, up=it.up)
        pts, tris = m["points"], m["triangles"]
    else:
        pts, tris = S["mesh"] if S["mesh"] is not None else (np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32))
    Q = LO._up_turn(it.up)
    rows = []
    for (c, d, r) in (S["axes"] or []):
        c2 = np.asarray(c, float) - o
        d2 = np.asarray(d, float)
        if Q is not None:
            c2, d2 = Q @ c2, Q @ d2
        rows.append(list(c2) + list(d2) + [float(r)])
    ax = np.asarray(rows, float).reshape(-1, 7)
    af = LM.runs(S["tri_axis"]) if S["tri_axis"] is not None and len(S["tri_axis"]) == len(tris) \
        else np.zeros((0, 3), np.int64)
    return np.asarray(pts, np.float32), np.asarray(tris, np.int32), ax, af


def _with_revision(old_revision: int | None, old_hash: str | None) -> dict:
    """The item's data, its revision raised when it replaces another whose numbers differ."""
    it = S["item"]
    sync_fields()
    data = LO.item_data(it, refuse=True)
    if old_revision is not None and old_hash != LO.numbers_hash(data):
        it.revision = max(int(it.revision), int(old_revision) + 1)
        data = LO.item_data(it, refuse=True)
    return data


def in_project(scene, name: str | None = None):
    """The project's row of this name (the item's own when None), or None."""
    it = S["item"]
    name = (it.name if it is not None else "") if name is None else name
    if scene is None or not name:
        return None
    return next((g for g in scene.fresing.lifting.own_gear if g.name == name), None)


def use_once(scene) -> str:
    """The item into the project: ``scene.fresing.lifting.own_gear`` gets a row (the copy's JSON) and its model as a
    mesh (no object). Call it inside ONE operator with an undo step. Words of what happened; raises ``LO.OwnError``
    with the red checks' words."""
    if S["item"] is None:
        raise LO.OwnError("Pick the model first (step 1)")
    sync_fields()
    row = in_project(scene)
    old_rev, old_hash = None, None
    if row is not None:
        try:
            old = json.loads(row.data)
            old_rev, old_hash = int(old.get("revision", 1)), old.get("hash")
        except (ValueError, TypeError, AttributeError):
            old_rev, old_hash = int(row.revision), None
    data = _with_revision(old_rev, old_hash)
    cp = LO.project_copy(data)
    pts, tris, ax, af = _model_in_frame()
    from . import idprops
    L = scene.fresing.lifting
    if row is None:
        row = L.own_gear.add()
        row.name = S["item"].name
    me = row.mesh
    if me is None:
        me = bpy.data.meshes.new(MESH_PREFIX + S["item"].name)
        row.mesh = me
    me.clear_geometry()
    me.vertices.add(len(pts))
    me.vertices.foreach_set("co", pts.ravel())
    me.loops.add(tris.size)
    me.loops.foreach_set("vertex_index", tris.ravel().astype(np.int32))
    me.polygons.add(len(tris))
    me.polygons.foreach_set("loop_start", np.arange(0, tris.size, 3, dtype=np.int32))
    me.update()
    idprops.store_array(me, "fr_axes", ax.ravel(), np.float64)
    idprops.store_array(me, "fr_axis_faces", af.ravel(), np.int32)
    row.data = json.dumps(cp, separators=(",", ":"))
    row.revision = int(cp.get("revision", 1))
    S["edit"] = {"from": "project", "name": row.name}
    return f"'{row.name}' is kept in this project (Use once): 8 Lifting plan > Equipment lists it"


def library_target(folder: str, name: str | None = None) -> str:
    """The JSON path a save of this name writes ('' without a name)."""
    from ..core import lifting_library as LL
    it = S["item"]
    name = (it.name if it is not None else "") if name is None else name
    if not folder or not name.strip():
        return ""
    if name_problem(name):
        return ""
    stem = LL.folder_name(name)
    return os.path.join(folder, stem, stem + ".json")


def save_library(folder: str) -> str:
    """The item into the library folder: ``<name>.json`` (format 1.1), ``<name>.glb`` (its model in its own frame, with
    its round faces – owner's answer Q2), ``<name>.png`` (its picture) and, from a STEP file, the STEP. Replaces an item
    of the same name (the page asks first). Words of what happened; raises ``LO.OwnError`` / ``OSError``."""
    from ..core import lifting_library as LL
    from ..core import lifting_pictures as LP
    if S["item"] is None:
        raise LO.OwnError("Pick the model first (step 1)")
    if not folder:
        raise LO.OwnError("No folder for lifting equipment you can save into: add one in Fresing Settings > "
                          "Locations")
    sync_fields()
    why = name_problem(S["item"].name)
    if why:
        raise LO.OwnError(why)
    target = library_target(folder)
    old_rev, old_hash = None, None
    if target and os.path.isfile(target):
        try:
            old = LL.read_item(target, builtin=False)
            old_rev, old_hash = int(old.data.get("revision", 1)), LO.numbers_hash(old.data)
        except Exception:  # noqa: BLE001 – a damaged file is replaced
            old_rev = None
    data = _with_revision(old_rev, old_hash)
    try:
        w = LL.write_item(data, folder)
    except LL.LibraryError as exc:
        raise LO.OwnError(str(exc)) from None
    path = getattr(w, "path", "") or target
    dst = os.path.dirname(path)
    stem = os.path.splitext(os.path.basename(path))[0]
    pts, tris, ax, af = _model_in_frame()
    glb = LM.write_glb(pts, tris, ax, af, name=data.get("name", stem))
    _write(os.path.join(dst, stem + ".glb"), glb)
    if S.get("image") is None:
        picture()
    if S.get("image") is not None:
        _write(os.path.join(dst, stem + ".png"), LP.png_bytes(S["image"]))
    if S["door"] == "FILE" and S["file"] and os.path.isfile(S["file"]):
        import shutil
        ext = os.path.splitext(S["file"])[1].lower()
        out = os.path.join(dst, stem + ext)
        if os.path.abspath(out) != os.path.abspath(S["file"]):
            shutil.copy2(S["file"], out)
    try:
        from . import lifting
        lifting.library(force=True)
    except Exception:  # noqa: BLE001
        pass
    S["edit"] = {"from": "library", "name": data.get("name", ""), "path": path}
    return f"'{data.get('name', stem)}' is saved in your library: {dst}"


def _write(path: str, data: bytes) -> None:
    tmp = path + ".part"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


# --------------------------------------------------------------------------------------------------------------------
# Edit…: a gear kept in the project or saved in the library, again in the window (owner's answer Q4)

def _model_part(name: str, pts, tris, ax, af) -> LO.Part:
    return LO.Part("Part", np.eye(4), np.asarray(ax, float).reshape(-1, 7), points=np.asarray(pts, np.float32),
                   triangles=np.asarray(tris, np.int64).reshape(-1, 3), axis_faces=np.asarray(af, np.int64)
                   .reshape(-1, 3), material="")


def _open_item(item, part, edit: dict, made_from: str) -> None:
    cancel_file()
    _clear_model()
    S["door"] = "EDIT"
    S["file"] = ""
    S["item"] = item
    S["parts"] = [part] if part is not None else []
    if part is not None:
        _mesh(S["parts"])
    S["edit"] = edit
    if not item.made_from:
        item.made_from = made_from
    fill_fields()
    picture()
    S["open"] = first_open() or "wll"
    say(f"'{item.name}' opened again: change its points or WLLs, then keep it")
    try:
        _view().frame()
    except Exception:  # noqa: BLE001
        pass


def edit_project(scene, name: str) -> str:
    """A gear kept in the project (Use once) opened again. '' or why not."""
    row = in_project(scene, name)
    if row is None:
        return f"'{name}' is not kept in this project"
    try:
        data = LO.read_copy(row.data)
        item = LO.read(data)
    except LO.OwnError as exc:
        return str(exc)
    part = None
    me = row.mesh
    if me is not None and len(me.vertices):
        n = len(me.vertices)
        P = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", P)
        me.calc_loop_triangles()
        T = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", T)
        ax = np.asarray(me.get("fr_axes", []), float)
        af = np.asarray(me.get("fr_axis_faces", []), np.int64)
        try:
            ax, af = ax.reshape(-1, 7), af.reshape(-1, 3)
        except ValueError:
            ax, af = np.zeros((0, 7)), np.zeros((0, 3), np.int64)
        part = _model_part(row.name, P.reshape(-1, 3), T.reshape(-1, 3), ax, af)
    S["scene"] = scene.name
    _open_item(item, part, {"from": "project", "name": row.name}, "this project")
    return ""


def edit_library(path: str) -> str:
    """A gear saved in the library opened again; its model from the ``.glb`` beside it. '' or why not."""
    from ..core import lifting_library as LL
    try:
        li = LL.read_item(path, builtin=False)
        item = LO.read(li)
    except (LO.OwnError, LL.LibraryError, OSError, ValueError) as exc:
        return f"Not opened: {exc}"
    stem = os.path.splitext(os.path.basename(path))[0]
    glb = os.path.join(os.path.dirname(path), stem + ".glb")
    part = None
    if os.path.isfile(glb):
        try:
            with open(glb, "rb") as f:
                m = LM.read_glb(f.read())
            part = _model_part(item.name, m["points"], m["triangles"], m["axes"], m["axis_faces"])
        except (OSError, ValueError) as exc:
            say(f"Its model could not be read ({exc}): the points are shown without it", True)
    _open_item(item, part, {"from": "library", "name": item.name, "path": path}, os.path.basename(path))
    if part is None:
        say("Opened without its model (no .glb beside it): the points and WLLs can still be changed")
    return ""


def is_own(data) -> bool:
    """A library item's data made with Make lifting gear (Edit… is offered for it)."""
    return isinstance(data, dict) and str(data.get("source", "")) == LO.SOURCE


# --------------------------------------------------------------------------------------------------------------------
# the example the test tour and the PC check share (one helper, CLAUDE.md 8: share set-up helpers)

EXAMPLE_FILE = "test_gear_hframe.step"         # invented H-frame (task 0605's test gear): 1 top, 4 hooks
EXAMPLE_WLL = 12.0                             # t, typed as from its plate (invented)


def set_up_example(scene, data_folder: str) -> str:
    """The H-frame read with door 1, its WLL typed, kept with Use once. Returns its name; ValueError in words."""
    S["scene"] = scene.name
    err = read_file_now(os.path.join(data_folder, EXAMPLE_FILE))
    if err:
        raise ValueError(f"Make lifting gear did not read the H-frame: {err}")
    F().wll = EXAMPLE_WLL
    sync_fields()
    red = [c.words for c in checks() if c.level == LO.RED]
    if red:
        raise ValueError("Make lifting gear refuses the H-frame: " + " ".join(red))
    use_once(scene)
    return S["item"].name


def example_summary(scene, name: str) -> dict:
    """What a kept gear holds: {'top', 'bottom', 'rows', 'objects_named', 'wll', 'triangles'} (tour + PC check)."""
    row = in_project(scene, name)
    out = {"rows": len(scene.fresing.lifting.own_gear), "top": 0, "bottom": 0, "wll": None, "triangles": 0,
           "objects_named": sum(1 for o in scene.objects if o.name.startswith(MESH_PREFIX))}
    if row is None:
        return out
    item = LO.read(LO.read_copy(row.data))
    out.update(top=len(item.ticked("top")), bottom=len(item.position_points()), wll=item.lowest_wll(),
               triangles=len(row.mesh.polygons) if row.mesh is not None else 0)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# Task 0585f: Make lifting gear's first button (task 0606): its preference and Settings > General > Own lifting gear (order 70).
# ---------------------------------------------------------------------------------------------------------------------

from bpy.props import EnumProperty  # noqa: E402

from ..core.settings_pages import Section  # noqa: E402

PREFS = {
    "own_gear_keep": EnumProperty(
        name="Own lifting gear: keep it with", default="ONCE",
        items=[("ONCE", "Use once", "Make lifting gear's first, blue button is Use once: a new item is kept in the "
                                    "project you work on"),
               ("SAVE", "Save to my library", "Make lifting gear's first, blue button is Save to my library: a new "
                                              "item is saved in your Lifting equipment folder")],
        description="Which of Make lifting gear's two Keep buttons comes first and blue (task 0606: Use once unless "
                    "you change it here)"),
}


def draw_settings(layout, context, p) -> None:
    """Task 0606: Settings > General > Own lifting gear – which Keep button of Make lifting gear is first and blue."""
    col = layout.column()
    col.label(text="Own lifting gear", icon="OUTLINER_OB_ARMATURE")
    col.row().prop(p, "own_gear_keep", expand=True)


SETTINGS_SECTIONS = (Section("general", "own_gear", 70, draw_settings),)
