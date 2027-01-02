"""Rigging in the scene (task 0232, Lifting lane L5): 8 Lifting plan > Rigging.

* **Lift points** of the active load: clicked on its parts (the hover picker of 0088: a click in a padeye's hole puts
  the point on the hole's axis), or found by their parts' names (``find_named``: padeyes, lifting lugs and eyes, the
  top corner castings of a container). Stored on the part, in its own coordinates.
* **Gear**: a sling set, shackles and, if wanted, a spreader beam or frame (``core/lifting_gear``: the built-in
  samples and the user's own files in "Lifting equipment").
* **Hang on the hook** works out where the load comes to rest under the active crane's hook (``core/lifting_hang``)
  and puts it there: an empty "FR hang <load>" sits on the hook (a child of the hoist's motion) in the solved pose, and
  each of the load's parts gets a Child Of constraint "FR hang" on it (inverse = identity: the part's own place is
  kept as its rest place, the empty adds the move). The slings, shackles and spreader are drawn as the app's own
  objects on the hook. Everything is rigid against the hook, so the load follows Hook to here, a crane pose, a
  joint step and a Build by Blender's own parenting – nothing runs per frame.
* **Set down** takes the empty off the hook where it is (the load stays there); the slings and the spreader are
  hidden. **Remove** takes the constraints off: the parts are back where they stood.
* The result (each leg's angle and force, checks C2–C4) is kept as JSON on the load (``rig_result``); it is worked
  out when the load is hung and marked out of date when the mass, the gear or the legs change after that.
* **Slings round a part** (task 0604e, Lifting W3 P4): a set whose ends go round a part (``round_part``, the Lifting gear
  window) hangs by ``lifting_wrap``: 0602's wrap solved with the crane's hook as the top (``_solve_wraps``), each sling
  drawn once with 0603's shapes as a child of its part (``lifting_wrap.draw``) – the hang's empty moves the part and
  the sling with it, so a lift path or a lead motion moves the hook only and nothing is worked out per frame. The
  result keeps a row per sling (``wraps``: hitch, choke angle, WLL in the hitch, what it carries) and a C4 row per
  sling from its rating. Refused in words for now: lift points and slings round a part in one set, and on two or more
  cranes (``WRAPS_MULTI``).
* **From a spreader's padeyes** (task 0655c, W4 P2): the same set with a spreader above its round-part ends hangs by
  0655a's two-body wrap (``lifting_wrap.solve`` → ``core/lifting_wrap.from_spreader``, the crane's hook as the top):
  ``used["spreader"]`` / ``used["spreader_rest"]`` as the lift points' path has them, so 0607's own model is drawn the
  same way; the spreader, its top legs and the master link hang on the hook object (``_draw_wrap_spreader``), the
  slings stay children of their parts. The result adds the spreader's C4 row (the load and the gear below it against
  its WLL) and the top legs' row; the slings' plumb amber (> 5° off, 0655a) is in their C4 parts.
* **In the hook** (task 0813): the hook's own steel is measured, and what is drawn hangs in it (``lifting_inhook``,
  ``core/lifting_hook``): an eye round the bowl, a master link (three or four legs: with two intermediate links), a
  double hook's two horns, a shackle in the hole in its middle; each leg ends round its shackle's bow. The legs'
  lengths begin at the lowest link (``Held.apex``), so the load hangs lower by that link and the sums and the drawing
  agree.
"""

from __future__ import annotations

import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import lifting as core
from ..core import lifting_gear as GR
from ..core import lifting_hang as HG
from ..core import lifting_library as LL
from ..core import lifting_shapes as SH
from ..core import lifting_snap as SN
from ..core import lifting_wrap as CW
from ..core import units_text as ut
from . import build, gear_lug, lifting, logic, swing
from . import lifting_inhook as HK

CON = "FR hang"
HANG = "FR hang "
SLING = "FR sling "
SHACKLE = "FR shackle "
SPREADER = "FR spreader "
LUG_SHACKLE = "FR lug shackle "      # task 0813: a shackle in a spreader's padeye (taken off with the slings)
LINK = "FR master link "
UNIT = "FR heave unit "         # task 0858g
TAG = "fr_rigging"                     # on every object the rigging made: the load's name
NAMED = ("PADEYE", "PAD EYE", "LIFTING LUG", "LIFT LUG", "LIFTING EYE", "LIFT POINT", "LIFTING POINT",
         "CORNER CASTING TOP", "TOP CORNER CASTING")
MODES = {"RIGID": "rigid", "EQUALISED": "equalised", "DNV": "dnv"}


def multi_of(load) -> str:
    """Task 0689: the load's "3 / 4 legs" rule as ``lifting_set.rate(multi=)`` takes it (the plan's C3 row): rigid
    unless the load says otherwise – a gear window or list rates a 4-leg set as the sheet next to it does."""
    return MODES.get(str(getattr(load, "leg_mode", "RIGID") or "RIGID"), "rigid")
# task 0604e: what Hang on the hook refuses for slings round a part (the words of the gear window's canvas, 0604b)
WRAPS_MULTI = ("Slings round a part on two or more cranes come later – hang the load on one crane's hook for now "
               "(or use lift points)")


# ---------------------------------------------------------------------------------------------------------------------
# gear

def gear_items() -> list:
    return GR.list_gear(lifting.library())


# task 0607: own lifting gear kept in the project (Use once, ``scene.fresing.lifting.own_gear``) is found first, then
# the user's library, then the built-ins and the catalogue – one lookup for every set and every load in a plan

def _scene(scene=None):
    if scene is not None:
        return scene
    try:
        return bpy.context.scene
    except AttributeError:
        return None


def project_rows(scene=None) -> list:
    """The own gear kept in the project (``FROwnGear`` rows), in the list's order."""
    sc = _scene(scene)
    try:
        return list(sc.fresing.lifting.own_gear) if sc is not None else []
    except AttributeError:
        return []


def project_row(ref: str, scene=None):
    """The project's row of a ``project:<name>`` ref (any scene of the file when ``scene`` has none), or None."""
    from ..core import lifting_own as LO
    if not LO.is_project_ref(ref):
        return None
    name = ref[len(LO.PROJECT):]
    scenes = [_scene(scene)] + [s for s in bpy.data.scenes if s != _scene(scene)]
    for sc in scenes:
        for g in project_rows(sc):
            if g.name == name:
                return g
    return None


_COPY: dict = {}            # the row's JSON text -> its checked item data (read once per text)


def project_data(ref: str, scene=None) -> dict | None:
    """The item data of a ``project:<name>`` ref (``LO.read_copy``), or None (no such copy, or a damaged one)."""
    from ..core import lifting_own as LO
    row = project_row(ref, scene)
    if row is None or not row.data:
        return None
    hit = _COPY.get(row.data)
    if hit is None:
        try:
            hit = LO.read_copy(row.data)
        except LO.OwnError:
            hit = False
        if len(_COPY) > 64:
            _COPY.clear()
        _COPY[row.data] = hit
    return hit or None


def library_data(ref: str) -> dict | None:
    """The data of a user's library item by its path or folder, or None."""
    if not ref:
        return None
    for it in lifting.library():
        if not getattr(it, "builtin", False) and ref in (it.path, it.folder) and not getattr(it, "problems", None):
            return it.data
    return None


def lookup(scene=None):
    """The lookup of every set in a plan: project copies → the user's library → built-ins and catalogue."""
    from ..core import lifting_set as LS
    sc = _scene(scene)
    look = LS.chain_lookup(lambda ref: project_data(ref, sc), library_data, LS.default_lookup)
    look.stamp_conflict = _stamp_conflict
    return look


_CONFLICTS: dict = {}


def _conflicting_tables():
    """Only rescan the library on refresh, even for a set with many identical legs."""
    items = lifting.library()
    if _CONFLICTS.get("items") is not items:
        _CONFLICTS.update(items=items, tables=[i for i in items if getattr(i, "unit_conflict", "")])
    return _CONFLICTS["tables"]


def _stamp_conflict(stamp):
    from ..core import sling_standard as SS
    return SS.stamp_conflict(stamp, _conflicting_tables())


def unit_problem(load) -> str:
    """A stored hang must not show the old use of a leg from a table with conflicting units."""
    from ..core import lifting_set as LS, sling_standard as SS
    if '"std"' not in load.get(SET_KEY, ""):
        return ""
    tables = _conflicting_tables()
    if tables:
        g = set_of(load)
        if g is not None:
            for node in LS.flatten(g).nodes:
                why = SS.stamp_conflict(node.get("std"), tables)
                if why:
                    return why
    return ""


def gear(path: str, scene=None):
    if not path:
        return None
    from ..core import lifting_own as LO
    if LO.is_project_ref(path):
        d = project_data(path, scene)
        if d is None:
            return GR.Gear(name=path[len(LO.PROJECT):], kind="", problems=[
                f"'{path[len(LO.PROJECT):]}' is no longer kept in this project: pick the spreader again."])
        return GR.gear_of(d)
    it = GR.find(path, lifting.library())
    return GR.gear_of(it) if it is not None else None


def project_stamp(scene=None) -> tuple:
    """What changes when a project copy changes (for caches): (name, revision, length of its text) per row."""
    return tuple((g.name, int(g.revision), len(g.data)) for g in project_rows(scene))


# task 0546: a set of the Lifting gear window on the load replaces the built-in sling set, shackles and spreader
SET_KEY = "fr_gear_set"                # on the load (``gear_nodes.KEY``): the set's text


def set_of(load):
    """The Lifting gear window's set on the load (``lifting_set.Graph``), or None (the built-in sling sets)."""
    text = load.get(SET_KEY, "") if load is not None else ""
    if not text:
        return None
    from ..core import lifting_set as LS
    try:
        g = LS.Graph.from_json(text)
    except (ValueError, TypeError):
        return None
    return g if g.nodes else None


def _set_gear(load):
    from ..core import gear_points as GP
    g = set_of(load)
    if g is None:
        return None
    key = (load.get(SET_KEY, ""), project_stamp(), lifting._LIB.get("at"))
    hit = _SET_GEAR.get("key")
    if hit != key:
        try:
            _SET_GEAR.update(key=key, gear=GP.as_gear(g, lookup()))
        except Exception as exc:  # noqa: BLE001 – a set that cannot be read: said, never a crash
            from ..core import lifting_gear as GRR
            bad = GRR.Gear(name="Lifting gear set", kind="sling", problems=[f"The set cannot be read: {exc}"])
            _SET_GEAR.update(key=key, gear=(bad, None, None))
    return _SET_GEAR["gear"]


_SET_GEAR: dict = {}
_TWO_SHACKLED: dict = {}           # task 0816: the last set text asked -> has two shackled legs


def top_length(load) -> float:
    """m: the legs from the hook to a spreader's top padeyes – the set's (its spreader's ``top_length``, or the legs it
    hangs from), else the Rigging field."""
    g = set_of(load)
    if g is not None:
        from ..core import lifting_set as LS
        for n in g.nodes:
            if n.get("kind") != "spreader":
                continue
            if isinstance(n.get("top_length"), (int, float)):
                return float(n["top_length"])
            ups = [k["from"] for k in g.ins(n["id"]) if g.kind(k["from"]) in LS.LEGS]
            if ups:
                return float(LS.numbers(g.node(ups[0]), lookup()).length)
    return float(load.top_length)


def sling_of(load):
    """The legs the load hangs on: the set's (task 0546) or the picked sling set's."""
    sg = _set_gear(load)
    return sg[0] if sg is not None else gear(load.sling)


def _legs_are_web(load) -> bool:
    """True when the load hangs on a Lifting gear set whose legs are web slings (task 0657b)."""
    g = set_of(load)
    if g is None:
        return False
    from ..core import lifting_set as LS
    legs = [n for n in LS.flatten(g).nodes if n.get("kind") in LS.LEGS]
    return bool(legs) and legs[0].get("kind") == "web_sling"


def shackle_of(load):
    sg = _set_gear(load)
    return sg[1] if sg is not None else gear(load.shackle)


def spreader_of(load):
    sg = _set_gear(load)
    if sg is not None:
        return sg[2]
    return gear(load.spreader) if load.spreader else None


def wrap_ends(load) -> list:
    """Task 0604e: the set's "Round a part" ends (flattened, in the set's order) – [] when the load hangs on lift points
    (or has no set)."""
    g = set_of(load)
    if g is None:
        return []
    from ..core import lifting_set as LS
    return [n for n in LS.flatten(g).nodes if n.get("kind") == LS.ROUND_PART]


def has_wraps(load) -> bool:
    """True when the load's set has slings round a part (Hang on the hook then goes by ``lifting_wrap``)."""
    return bool(wrap_ends(load))


def supports(load) -> int:
    """Task 0656a: how many hold a load with slings round a part: those slings and the set's lift points."""
    from . import lifting_wrap as LW
    return len(wrap_ends(load)) + len(LW.points_of(load))


def wrap_refusal(load) -> str:
    """What keeps a set with slings round a part from hanging on one crane's hook (words), or ''."""
    g = set_of(load)
    if g is None or not has_wraps(load):
        return ""
    try:                                  # task 0655c: what W4 does not hang (two spreaders, ends half under one)
        CW.spreader_plan(g, lookup=lookup())
    except CW.WrapError as exc:
        return str(exc)
    except Exception:  # noqa: BLE001 – an item the library cannot give: its own problem is said at the hang
        pass
    return ""


def gear_choices(kind: str, scene=None) -> list:
    """(path, name) of the gear of one kind ('sling', 'shackle', 'spreader': beams, frames and – task 0607 – own lifting
    tools), own first. Task 0607: a spreader's list starts with the own gear kept in the project ("project:<name>")."""
    kinds = GR.SPREADER_KINDS if kind == "spreader" else (kind,)
    out = []
    if kind == "spreader":
        from ..core import lifting_own as LO
        for g in project_rows(scene):
            d = project_data(LO.project_ref(g.name), scene)
            if d is not None and d.get("kind") in kinds:
                out.append((LO.project_ref(g.name), g.name))
    return out + [(it.path or it.folder, it.name) for it in gear_items() if it.kind in kinds and it.ok]


# ---------------------------------------------------------------------------------------------------------------------
# task 0607: own lifting gear (Make lifting gear) in a plan – which item, its model, its own checks

def is_own_data(d) -> bool:
    """Item data made with Make lifting gear (format 1.1 additions, or its source line)."""
    from ..core import lifting_library as LL
    from ..core import lifting_own as LO
    return isinstance(d, dict) and (str(d.get("source", "")) == LO.SOURCE or bool(LL.own_1_1(d)))


def _spreader_node(g):
    from ..core import lifting_set as LS
    flat = LS.flatten(g)
    return next((n for n in flat.nodes if n.get("kind") == "spreader"), None)


def own_of(load, scene=None) -> dict | None:
    """The own piece of lifting gear the load hangs from as its spreader, or None: {'ref', 'data', 'item' (an
    ``LO.OwnItem``), 'position' (the one in use: the set node's ``position``, else the item's own), 'via' ('set' |
    'spreader')}."""
    from ..core import lifting_own as LO
    if load is None:
        return None
    g = set_of(load)
    pos = None
    if g is not None:
        n = _spreader_node(g)
        if n is None or not n.get("ref"):
            return None
        ref, via = str(n["ref"]), "set"
        at = n.get("position")
        pos = at if isinstance(at, int) and not isinstance(at, bool) else None
        d = lookup(scene)(ref)
    else:
        ref, via = str(load.spreader or ""), "spreader"
        if not ref:
            return None
        d = project_data(ref, scene) if LO.is_project_ref(ref) else library_data(ref)
    if not is_own_data(d):
        return None
    try:
        item = LO.read(d)
    except (LO.OwnError, ValueError, TypeError, KeyError):
        return None
    if pos is None:
        pos = item.position
    return {"ref": ref, "data": d, "item": item, "position": pos, "via": via}


_MODEL: dict = {}            # key -> (points float32 (n, 3), triangles int32 (m, 3)) in the item's own frame


def _library_glb(ref: str) -> str:
    """The ``.glb`` beside a library item's file ('' when there is none)."""
    import os
    for it in lifting.library():
        if getattr(it, "builtin", False) or ref not in (it.path, it.folder):
            continue
        path = it.path if str(it.path).lower().endswith(".json") else ""
        if not path and it.folder and os.path.isdir(it.folder):
            stem = os.path.basename(os.path.normpath(it.folder))
            path = os.path.join(it.folder, stem + ".json")
        glb = os.path.splitext(path)[0] + ".glb" if path else ""
        return glb if glb and os.path.isfile(glb) else ""
    return ""


def model_of(ref: str, scene=None, data=None):
    """(points, triangles) of an own item's model in its own frame – the project copy's mesh, or the ``.glb`` beside a
    library item, read once per file + revision – or None (an item without a model: the boxes are drawn)."""
    import os
    from ..core import lifting_own as LO
    from ..core import lifting_own_model as LM
    rev = int((data or {}).get("revision", 1) or 1) if isinstance(data, dict) else 1
    if LO.is_project_ref(ref):
        row = project_row(ref, scene)
        me = row.mesh if row is not None else None
        if me is None or not len(me.vertices) or not len(me.polygons):
            return None
        key = ("project", me.name, int(row.revision), len(row.data), len(me.vertices), len(me.polygons))
        hit = _MODEL.get(key)
        if hit is None:
            P = np.empty(len(me.vertices) * 3, np.float32)
            me.vertices.foreach_get("co", P)
            me.calc_loop_triangles()
            T = np.empty(len(me.loop_triangles) * 3, np.int32)
            me.loop_triangles.foreach_get("vertices", T)
            hit = (P.reshape(-1, 3), T.reshape(-1, 3))
            _MODEL[key] = hit
        return hit
    glb = _library_glb(ref)
    if not glb:
        return None
    try:
        key = ("library", glb, os.path.getmtime(glb), rev)
    except OSError:
        return None
    hit = _MODEL.get(key)
    if hit is None:
        try:
            with open(glb, "rb") as f:
                m = LM.read_glb(f.read())
        except (OSError, ValueError):
            return None
        hit = (np.asarray(m["points"], np.float32).reshape(-1, 3), np.asarray(m["triangles"], np.int32).reshape(-1, 3))
        if len(_MODEL) > 16:
            _MODEL.clear()
        _MODEL[key] = hit
    return hit


def own_rows(load, h, used, scene=None) -> tuple[list, list]:
    """The own item's checks in the plan (``LO.use_checks``) from the hang: the position in use, the top legs' angles
    to the plumb and the real share each bottom point carries. Returns (rows for ``rig_result['checks']``, the red
    ``LO.Check``s – they refuse Hang on the hook). ([], []) when the load hangs from no own item."""
    from ..core import lifting_own as LO
    own = own_of(load, scene)
    if own is None or used.get("spreader") is None or len(h.poses) < 2:
        return [], []
    item, i = own["item"], own["position"]
    mass_t = float(used["mass"]) / 1000.0
    M = np.asarray(h.poses[1], float) @ np.asarray(used["spreader_rest"], float)
    Minv = np.linalg.inv(M)
    pts = item.position_points(i) if (not item.positions or 0 <= i < len(item.positions)) else []
    shares = []
    legs = [lg for lg in h.legs if not lg.at_hook]
    tops = [(Minv @ np.r_[np.asarray(lg.top, float), 1.0])[:3] for lg in legs]
    for b in pts:
        q = np.asarray(b.p, float)                     # read from its file: already in the item's own frame
        k = min(range(len(tops)), key=lambda j: float(np.linalg.norm(tops[j] - q))) if tops else None
        shares.append(legs[k].force / core.G / 1000.0 if k is not None else float("nan"))
    angles = [lg.angle for lg in h.legs if lg.at_hook and lg.taut]
    checks = LO.use_checks(item, position=i, top_angles=angles, load=mass_t, shares=shares or None)
    reds = [c for c in checks if c.level == LO.RED]
    w = item.position_wll(i) if (not item.positions or 0 <= i < len(item.positions)) else None
    lim = item.angle_limit(i) if (not item.positions or 0 <= i < len(item.positions)) else None
    title = item.name
    if item.positions and 0 <= i < len(item.positions):
        title += f" in position '{item.positions[i].name}'"
    extra = [f"WLL {LO.tonnes(w)}"] if w else []
    if lim is not None:
        extra.append(f"top slings at most {LO.angle_words(lim)}")
    if extra:
        title += " (" + ", ".join(extra) + ")"
    use = mass_t / w if w else None
    if reds:
        status = core.RED
    elif use is not None and use >= core.DEFAULT_LIMITS.rigging:
        status = core.AMBER
    else:
        status = core.OK
    worst = max(angles) if angles else None
    said = [f"{LO.tonnes(mass_t)} hangs from it"]
    if worst is not None:
        said.append(f"its top slings stand {ut.deg(worst, 0)} from the plumb")
    if shares:
        said.append("its bottom points carry " + ", ".join(f"{b.label} {LO.tonnes(x)}" for b, x in zip(pts, shares)))
    row = {"check": "Own gear", "title": title, "status": status, "use": use,
           "message": "; ".join(said) + ".", "words": core.STATUS_WORDS[status],
           "parts": [{"title": c.words, "status": core.RED, "use": None, "message": c.words} for c in reds],
           "position": i, "wll": w, "angle_limit": lim, "shares": shares, "angles": angles}
    return [row], reds


# ---------------------------------------------------------------------------------------------------------------------
# lift points

def _letter(i: int) -> str:
    return chr(ord("A") + i) if i < 26 else f"P{i + 1}"


def point_world(p) -> np.ndarray | None:
    """A lift point where it is now (world, m; on the hook it moves with the load)."""
    if p.obj is None:
        return None
    return np.array(p.obj.matrix_world @ Vector(tuple(p.co)))


def pin_world(load, p) -> np.ndarray | None:
    """Where the leg ends at a lift point (world, m): the shackle's pin – the point itself, or the hole of the lug on a
    box that has no eyes (task 0825a)."""
    w = point_world(p)
    return None if w is None else w + gear_lug.rise(load, p)


def add_point(scene, load, ob, world) -> object:
    """A lift point on the part ``ob`` at ``world`` (m, where the part stands now)."""
    if ob is None or ob not in lifting.load_parts(load):
        raise ValueError("Click a part of the load: the lift point must be on the load.")
    M = np.array(ob.matrix_world)
    co = (np.linalg.inv(M) @ np.r_[np.asarray(world, float), 1.0])[:3]
    for q in load.points:
        if q.obj == ob and np.linalg.norm(np.asarray(q.co) - co) < 1e-4:
            raise ValueError("That lift point is there already.")
    p = load.points.add()
    p.name = _letter(len(load.points) - 1)
    p.obj = ob
    p.co = tuple(float(x) for x in co)
    load.points_index = len(load.points) - 1
    lifting._READ.clear()
    return p


def point_of_click(ob, polygon: int, loc, normal) -> np.ndarray:
    """Where a click on a part puts the lift point: on a hole's axis (a padeye's: where the shackle pin goes), else the
    clicked spot."""
    from . import joints
    o, d, desc = joints.axis_from_hit(ob, polygon, Vector(loc), Vector(normal))
    if desc.startswith("round face"):
        return np.array(o)
    return np.asarray(loc, float)


def _named_point(ob) -> np.ndarray:
    """A named lift part's point (world): the middle of its widest hole across a thin plate (a padeye), else the
    middle of its top (a corner casting's slot)."""
    me = ob.data
    M = np.array(ob.matrix_world)
    corners = np.array([list(v) for v in ob.bound_box])
    lo, hi = corners.min(axis=0), corners.max(axis=0)
    mid = 0.5 * (lo + hi)
    size = float(np.max(hi - lo))
    best = None
    if me is not None and "fr_axes" in me:
        ax = list(me["fr_axes"])
        for k in range(0, len(ax), 7):
            o, d, r = np.array(ax[k:k + 3]), np.array(ax[k + 3:k + 6]), abs(float(ax[k + 6]))
            if r <= 0 or r > 0.4 * size or abs(d[2]) > 0.3 * np.linalg.norm(d):
                continue
            d = d / np.linalg.norm(d)
            c = o + d * float((mid - o) @ d)              # on the axis, in the part's middle
            if best is None or r > best[1]:
                best = (c, r)
    p = best[0] if best is not None else np.array([mid[0], mid[1], hi[2]])
    return (M @ np.r_[p, 1.0])[:3]


def find_named(scene, load) -> int:
    """Add a lift point on every part of the load named like a lift point (padeye, lifting lug or eye, the top
    corner casting of a container) that has none yet. Returns how many were added."""
    have = {q.obj.name for q in load.points if q.obj is not None}
    n = 0
    for ob in lifting.load_parts(load):
        name = str(ob.get(build.PROP_NAME, ob.name)).upper()
        if ob.name in have or not any(w in name for w in NAMED):
            continue
        p = add_point(scene, load, ob, _named_point(ob))
        p.named = True
        n += 1
    return n


def remove_point(scene, load, index: int) -> None:
    if 0 <= index < len(load.points):
        load.points.remove(index)
        for i, p in enumerate(load.points):
            p.name = _letter(i)
        load.points_index = max(0, min(load.points_index, len(load.points) - 1))
        lifting._READ.clear()


# ---------------------------------------------------------------------------------------------------------------------
# the hang

def top_objects(load) -> list:
    """The objects the hang moves: the load's own parts / sub-assemblies (or its box), none inside another."""
    if load.kind == "BOX":
        return [load.box] if load.box is not None else []
    objs = [r.obj for r in load.parts if r.obj is not None]
    names = {o.name for o in objs}
    out = []
    for o in objs:
        up, inside = build.logical_parent(o), False
        while up is not None:
            if up.name in names:
                inside = True
                break
            up = build.logical_parent(up)
        if not inside:
            out.append(o)
    return out


def _detach(load) -> None:
    for ob in top_objects(load):
        c = ob.constraints.get(CON)
        if c is not None:
            ob.constraints.remove(c)
    from . import vessel_motion
    vessel_motion.lift_changed()                     # task 0817: off the hook it moves with the ship by itself again


def _attach(load) -> None:
    """Task 0817: on a moving ship the hang brings the ship's motion, so ``vessel_motion`` takes the parts' own out."""
    for ob in top_objects(load):
        c = ob.constraints.get(CON) or ob.constraints.new("CHILD_OF")
        c.name = CON
        c.target = load.hang
        c.set_inverse_pending = False
        c.inverse_matrix = Matrix.Identity(4)
    from . import vessel_motion
    vessel_motion.lift_changed()


def _delete_drawn(load) -> None:
    for r in load.rig_objects:
        ob = r.obj
        if ob is None:
            continue
        me = ob.data if ob.type == "MESH" else None
        bpy.data.objects.remove(ob, do_unlink=True)
        if me is not None and me.users == 0:
            bpy.data.meshes.remove(me)
    load.rig_objects.clear()


def _hook_motion(scene, crane):
    from . import joints
    rig = lifting.rig_of(crane)
    j = joints.find(scene, lifting.prefix(crane) + rig.role["hoist"])
    if j is None or j.motion is None:
        raise ValueError(f"{crane.name}: its hoist joint is gone.")
    return j.motion


def lengths(load, g) -> list:
    base = float(load.leg_length) if load.leg_length > 0 else (g.length if g is not None else GR.DEFAULT_LENGTH)
    if set_of(load) is not None and g is not None:       # task 0546: the set's own legs (Put on the load: each its own)
        base = float(g.length)
    return [float(p.length) if p.length > 0 else base for p in load.points]


def _yaw(points_xy) -> float:
    P = np.asarray(points_xy, float)
    if len(P) == 2:
        d = P[1] - P[0]
        return math.atan2(d[1], d[0])
    c = P - P.mean(axis=0)
    w, v = np.linalg.eigh(c.T @ c)
    d = v[:, int(np.argmax(w))]
    return math.atan2(d[1], d[0])


def _spreader_rest(load, sp, pts, cog):
    """The spreader at rest over the load (world): turned along the lift points, its bottom padeyes paired with the
    nearest lift points. Returns (cog, top points, bottom points in the lift points' order, its 4 x 4 rest matrix)."""
    yaw = _yaw([p[:2] for p in pts])
    R = np.array([[math.cos(yaw), -math.sin(yaw), 0.0], [math.sin(yaw), math.cos(yaw), 0.0], [0.0, 0.0, 1.0]])
    z = max(p[2] for p in pts) + float(load.leg_length) + sp.height
    c = np.array([cog[0], cog[1], z])
    M = np.eye(4)
    M[:3, :3], M[:3, 3] = R, c
    bottom = [(M @ np.r_[b, 1.0])[:3] for b in sp.bottom]
    top = [(M @ np.r_[t, 1.0])[:3] for t in sp.top]
    order, free = [], list(range(len(bottom)))
    for p in pts:
        k = min(free, key=lambda i: float(np.linalg.norm((bottom[i] - p)[:2])))
        free.remove(k)
        order.append(bottom[k])
    return (M @ np.r_[sp.cog, 1.0])[:3], top, order, M


def solve(scene, crane, load):
    """Work out the hang for the load as it stands (its parts at rest): (Hang, what was used). Task 0604e: a set with
    slings round a part goes by ``_solve_wraps``."""
    if has_wraps(load):
        return _solve_wraps(scene, crane, load)
    if not load.points:
        raise ValueError("Pick the lift points first (Find lift points, or Add lift point and click on the load).")
    m, _src = lifting.load_mass(scene, load)
    mass = m * float(load.contingency)
    if mass <= 0:
        raise ValueError("The load has no mass: enter it under Load first.")
    sling = sling_of(load)
    sp = spreader_of(load)
    g = set_of(load)
    if g is not None:                                   # task 0546: the set's own words first
        from ..core import lifting_set as LS
        probs = LS.problems(g, len(load.points), solving=True, lookup=lookup(scene))
        if probs:
            raise ValueError(probs[0])
        if sling is not None and sling.problems:
            raise ValueError(sling.problems[0])
    if sp is not None and sp.problems:
        raise ValueError(sp.problems[0])
    if sp is not None and len(sp.bottom) != len(load.points):
        raise ValueError(f"{sp.name} has {len(sp.bottom)} bottom padeyes for {len(load.points)} lift points: pick a "
                         "spreader with as many, or change the lift points.")
    was = load.rig_state
    if was != "NONE":
        _detach(load)
        lifting._update()
    try:
        pts = [pin_world(load, p) for p in load.points]      # (at rest: the hang's constraints are off)
        axes = [HK.hole_axis(p) for p in load.points]
        lugs = [gear_lug.normal(load, p) for p in load.points]
        cog = _cog_rest(load)
        held = HK.held(scene, crane, load, len(pts) if sp is None else len(sp.top))      # task 0813: what hangs in it
        L = lengths(load, sling)
        names = [p.name for p in load.points]
        load_body = HG.Body(mass, tuple(cog), "load")
        if sp is None:
            legs = [HG.Leg(nm, None, (0, p), float(x)) for nm, p, x in zip(names, pts, L)]
            h = HK.hang(held, [load_body], legs)
            used = {"spreader": None}
        else:
            sc, top, bottom, M0 = _spreader_rest(load, sp, pts, cog)
            tl = float(top_length(load))
            legs = [HG.Leg(f"top {i + 1}", None, (1, t), tl) for i, t in enumerate(top)]
            legs += [HG.Leg(nm, (1, b), (0, p), float(x)) for nm, b, p, x in zip(names, bottom, pts, L)]
            h = HK.hang(held, [load_body, HG.Body(float(sp.mass), tuple(sc), "spreader")], legs)
            used = {"spreader": sp, "spreader_rest": M0, "bottom": bottom}
    finally:
        if was != "NONE":
            _attach(load)
            lifting._update()
    if held.plan.words:
        h.notes.append(held.plan.words + ".")
    used.update(mass=mass, sling=sling, lengths=L, points=pts, cog=cog, held=held, axes=axes, lugs=lugs)
    return h, used


def _solve_wraps(scene, crane, load):
    """Task 0604e: the hang of a set whose ends go round a part – 0602's wrap (``core/lifting_wrap.solve``) with the
    crane's hook as the top, the load's mass with its contingency, worked out where the load stands at rest. Returns
    (Hang, what was used) as ``solve``; ``used["wrap"]`` is the wrap's ``Result`` (its paths in the rest frame)."""
    from ..core import lifting_wrap as LWC
    from . import lifting_wrap as LW
    no = wrap_refusal(load)
    if no:
        raise ValueError(no)
    m, _src = lifting.load_mass(scene, load)
    mass = m * float(load.contingency)
    if mass <= 0:
        raise ValueError("The load has no mass: enter it under Load first.")
    was = load.rig_state
    if was != "NONE":
        _detach(load)
        lifting._update()
    plan = None
    try:
        es, _kg, cog, plan = LW._setup(scene, load, with_plan=True)
        n_points = len(LW.points_of(load))
        held = _wrap_held(scene, crane, load, es, plan, n_points)
        hook = held.apex                                  # task 0813: under the link, where the slings' lengths begin
        if n_points:                      # task 0656a: lift points in the same set, at the lengths Put on the load wrote
            typed = LW.typed_lengths(load)
            res = LW.solve_mixed(load, es, LW.point_legs(scene, load, hook, typed=typed), mass, cog,
                                 np.asarray(hook, float), plan, level=not typed)
        elif plan is None:
            res = LWC.solve(es, mass, cog, np.asarray(hook, float))
        else:                             # task 0655c: the spreader as the hang's second body (0655a)
            ports, kw = LW.spreader_args(es, plan)
            try:
                res, _sh = LWC.from_spreader(es, ports, mass, cog, np.asarray(hook, float), **kw)
            except LWC.WrapError as exc:
                raise ValueError(str(exc)) from exc
            res.plan = plan
    finally:
        if was != "NONE":
            _attach(load)
            lifting._update()
    if res.problems or res.hang is None:
        raise ValueError((res.problems or ["The slings round the part cannot be worked out."])[0])
    res.hook = np.asarray(hook, float)
    h = res.hang
    if held.plan.words:
        res.notes.append(held.plan.words + ".")
    pts = [np.asarray(lg.bottom, float) for lg in h.legs if plan is None or not lg.at_hook]
    used = {"spreader": None, "wrap": res, "held": held, "mass": mass, "sling": None, "lengths": [float(lg.length) for lg in h.legs],
            "points": pts, "cog": np.asarray(cog, float),
            "parts": {e.node: _wrap_part_name(load, e.node) for e in es}}
    if plan is not None:                  # the lift points' keys: 0607's own model and own_rows read them unchanged
        used.update(spreader=spreader_of(load), spreader_rest=np.asarray(res.spreader.rest, float), plan=plan)
    return h, used


def _wrap_held(scene, crane, load, es, plan, points: int = 0):
    """Task 0813: what the slings round a part (or their spreader's top legs) hang in on this hook. On a double hook all
    of it hangs in the hole in its middle. ``points``: the set's lift points, whose legs hang in it too (task 0656a)."""
    if plan is None:
        sl = es[0].sling
        n = sum(2 if e.hitch == "basket" else 1 for e in es) + points
        mat = {"web_sling": "web", "round_sling": "round"}.get(sl.kind, "chain")
        d = sl.diameter if sl.diameter > 1e-6 else sl.thickness / 3.35 if mat == "chain" else sl.strand_width
        size = {"d": d, "strand": sl.strand_width, "thick": sl.thickness, "wll": sl.wll, "kind": sl.kind}
        if mat == "chain":
            size = {"d": d, "wll": sl.wll}
    else:
        n = len(plan["top"])
        mat, size, _colour = _top_legs(load, plan)
    return HK.held(scene, crane, load, n, mat, size, middle=True)


def _top_legs(load, plan) -> tuple:
    """(material, sizes, colour) of the legs above a spreader over slings round a part: the set's own, else wire."""
    from ..core import lifting_set as LS
    from ..core import sling_standard as SS
    g = LS.flatten(set_of(load))
    look = lookup()
    node = next((g.node(k) for k in plan.get("top_nodes") or [] if g.node(k)), None)
    if node is None:
        return "wire", HK.size_of("wire", 0.0, 0.016), ""
    num = LS.numbers(node, look)
    mat = {"web_sling": "web", "round_sling": "round", "chain": "chain"}.get(node.get("kind"), "wire")
    own = node.get("colour")
    colour = own if SS.is_colour(own) else SS.en_colour(round((num.wll or 1000.0) / 1000.0, 3))
    return mat, HK.size_of(mat, num.wll or 0.0, num.diameter or 0.016), colour


def _wrap_part_name(load, nid: str) -> str:
    from . import lifting_wrap as LW
    p = LW.point_of(load, nid)
    if p is None or p.obj is None:
        return ""
    return str(p.obj.get(build.PROP_NAME) or p.obj.name)


def _cog_rest(load) -> np.ndarray:
    c = lifting.cog_world(load)
    if c is None:
        raise ValueError("The load has no CoG: work it out again under Load.")
    return np.asarray(c, float)


def rigging_mass(load) -> float:
    """kg: the slings (legs x mass per m + master link), a shackle per lift point, the spreader and its top legs. Task
    0604e: a set with slings round a part counts its slings (and whatever else hangs in it) without lift points."""
    if hasattr(load, "get") and load.get("fr_foundation"):
        from . import lifting_foundation
        return lifting_foundation.job(load).gear.mass
    g = set_of(load)
    if not load.points and not (g is not None and has_wraps(load)):
        return 0.0
    if g is not None:                                   # task 0546: every item of the set and its legs
        from ..core import lifting_set as LS
        try:
            return float(LS.mass(g, lookup()))
        except Exception:  # noqa: BLE001
            return 0.0
    out = 0.0
    sl = gear(load.sling)
    if sl is not None and not sl.problems:
        out += sl.sling_mass(lengths(load, sl))
    sh = gear(load.shackle)
    if sh is not None and not sh.problems:
        out += sh.mass * len(load.points)
    sp = gear(load.spreader) if load.spreader else None
    if sp is not None and not sp.problems:
        out += sp.mass
        if sl is not None and not sl.problems:
            out += len(sp.top) * float(load.top_length) * sl.mass_per_m
    return out


def _two_shackled(load) -> bool:
    """The load's own set has two legs under a hook or ring, one or both through a shackle (kept per set text: the
    panel asks at every redraw)."""
    text = load.get(SET_KEY, "")
    if not text:
        return False
    if _TWO_SHACKLED.get("text") != text:
        from ..core import lifting_set as LS
        try:
            g = set_of(load)
            hit = g is not None and LS.two_shackled(g)
        except Exception:  # noqa: BLE001 – a set that cannot be read is refused elsewhere, in words
            hit = False
        _TWO_SHACKLED.update(text=text, hit=hit)
    return _TWO_SHACKLED["hit"]


RULES = 3                          # task 0962: the rules a hang is worked out and judged by, whatever the load hangs in. Raise it
                                   # when a hang would come out otherwise (forces, ratings, a row judged harder): every
                                   # hang of an older version is then out of date and never green (no new word in ``_key``)


def inputs(load) -> tuple:
    """Inputs that can change without editing the set or the rigging fields. The marker rides with its carrier."""
    from . import gear_rating
    marker = load.marker
    if marker is not None:
        cog = (marker.matrix_parent_inverse @ marker.matrix_basis).translation
        parent = marker.parent
    else:
        cog, parent = load.cog_local, load.carrier
    return (gear_rating.limits(load), parent.name if parent else "", tuple(cog))


def _key(scene, load) -> list:
    m, _ = lifting.load_mass(scene, load)
    key = [round(m, 3), round(float(load.contingency), 4), load.sling, load.shackle, load.spreader,
           load.get(SET_KEY, ""),
           round(float(load.leg_length), 4), round(float(load.top_length), 4), load.leg_mode,
           [(p.obj.name if p.obj else "", [round(x, 5) for x in p.co], round(p.length, 4)) for p in load.points]]
    if len(load.wraps) and any(p.node for p in load.points):
        key.append("in one set")       # task 0656a: a hang from before lift points and slings round a part went together
    if len(load.wraps):                # task 0604e: the spots of the slings round a part
        key.append([(w.node, w.obj.name if w.obj else "", [round(x, 5) for x in w.co], [round(x, 4) for x in w.axis])
                    for w in load.wraps])
    if len(load.wraps) >= 3 or (len(load.wraps) and len(load.wraps) + sum(1 for p in load.points if p.node) >= 3) or (len(load.points) >= 3 and (spreader_of(load) is not None if load.get(SET_KEY)
                                                           else bool(load.spreader))):
        key.append("two carry")        # task 0812: a hang from before it planned these drops too mildly – out of date
    if len(load.points) or len(load.wraps):
        key.append("in the hook")      # task 0813: a hang from before it began at the hook point, not under its link
    if gear_lug.any_on(load):
        key.append("lugs")             # task 0825a: a hang from before it ended in the box's face, not in a lug
    if _two_shackled(load):
        key.append("two shackled legs")    # task 0816: a hang from before it rated such a set too mildly – out of date
    if load.get(SET_KEY):              # task 0930b: a hang from before it judged its slings only, not every piece of the set
        key.append("whole set")
    # The hole and jaw fit uses more than the axis. The pin and jaw come from the set or
    # the resolved gear in inputs(). A mixed sling can bear on the edge of the picked mesh.
    from . import lifting_around
    edges = {}
    for pt in load.points:
        if pt.node and pt.obj and pt.obj.type == "MESH" and pt.obj.name not in edges:
            edges[pt.obj.name] = lifting_around.shape_print(pt.obj).hex()
    if load.points:
        key.append(["fit", [(p.node, p.hole, p.plate) for p in load.points], edges])
    pins = _pins(load)
    if pins:                           # task 0833b: a hang from before it took these shackles as pulled straight
        key.append(["pins", pins])
    stamp = project_stamp(scene)
    if stamp:                          # task 0607: a changed project copy (Use the new one) marks the hang out of date
        key.append([list(x) for x in stamp])
    key.append(["inputs", *inputs(load)])
    key.append(["rules", RULES])
    return key


def _pins(load) -> list:
    """Task 0833b: [the lift point's name, its hole's axis in its part's own coordinates] of every point in a known hole.
    Task 0930b: the axis as its products x·x, x·y, x·z, y·y, y·z, z·z: the same for the axis turned round (the same hole), and
    another for every other hole – (1, −1) is not (1, 1)."""
    out = []
    for p in load.points:
        a = HK.hole_axis(p)
        if a is not None:
            a = np.linalg.inv(np.asarray(logic.world(p.obj), float)[:3, :3]) @ a
            a = a / np.linalg.norm(a)
            out.append([p.name, [round(float(a[i] * a[j]), 3) + 0.0 for i in range(3) for j in range(i, 3)]])
    return out


def _point_shackles(load) -> dict:
    """{lift point's name: its shackle (``lifting_snap.Shackle``)} – the set's own at each end, or the picked one at all."""
    look = lookup()
    g = set_of(load)
    if g is None:
        data = look(load.shackle) if load.shackle else None
        return {p.name: SN.Shackle.of_item(data) for p in load.points} if data else {}
    from ..core import lifting_set as LS
    f = LS.flatten(g)
    out = {}
    for p in load.points:
        if not p.node or f.node(p.node) is None:
            continue
        for x in LS.path_up(f, p.node)[1:]:
            if f.kind(x) in LS.SLINGS:
                break
            if f.kind(x) == "shackle":
                out[p.name] = SN.shackle_of_node(f.node(x), look)
                break
    return out


def side_pulls(load, h, used) -> dict:
    """Task 0833b: {leg: (degrees its shackle is pulled out of its bow's plane, the share of its WLL left, its own WLL
    kg)} as the load hangs, by the sum of Put on the load (``lifting_snap.side_pull``). Not for a point whose hole is not
    known, nor for a box's own lug (it stands square to its leg)."""
    turned = np.asarray(h.poses[0], float)[:3, :3]
    legs = {lg.name: lg for lg in h.legs}
    sh = _point_shackles(load)
    out = {}
    for p, a, lug in zip(load.points, used["axes"], used["lugs"]):
        lg, s = legs.get(p.name), sh.get(p.name)
        if a is None or lug is not None or lg is None:
            continue
        pull = np.asarray(lg.top, float) - np.asarray(lg.bottom, float)
        if s is not None:
            out[p.name] = (*SN.side_pull(turned @ a, pull, s.side_table), s.wll)
        elif set_of(load) is None or not p.node:       # not picked yet, or not known which: the makers' usual table
            out[p.name] = (*SN.side_pull(turned @ a, pull), None)
    return out


def _shackle_that_fits(load, force_kg: float):
    """The smallest built-in shackle that carries a leg force (kg) and that the leg's end fits in (task 0813: a thick
    chain on a light load got a shackle thinner than its links)."""
    s = sling_of(load)
    d = s.diameter if s is not None and not s.problems and s.material in ("chain", "wire") else 0.0
    it = GR.shackle_for(force_kg)
    if it is None or d <= 0:
        return it
    bigger = sorted((x for x in GR.builtins() if x.kind == "shackle" and LL.wll_of(x) >= LL.wll_of(it)), key=LL.wll_of)
    return next((x for x in bigger if gear(x.path).inside_width >= 1.1 * d), bigger[-1])


def _auto_gear(load, h, used) -> bool:
    """Gear not picked yet: the smallest built-in chain sling and shackle that cover the legs' planned forces. True when
    a sling set was picked."""
    if set_of(load) is not None:                        # task 0546: the set is the gear
        return False
    new, mass = False, used["mass"]
    if not load.sling:
        legs = len([lg for lg in h.legs if lg.at_hook]) if len(h.poses) == 1 else 2
        f = max(HG.design_force(h, lg, mass, MODES[load.leg_mode]) for lg in h.legs) / core.G
        it = GR.sling_for(f, 4 if legs >= 3 else legs, "chain") or GR.sling_for(f, 4 if legs >= 3 else legs, "wire")
        if it is not None:
            load["sling"] = it.path
            new = True
    if not load.shackle:
        side = side_pulls(load, h, used)                # task 0833b: big enough for its side pull too
        f = max(HG.design_force(h, lg, mass, MODES[load.leg_mode]) / max(side[lg.name][1] if lg.name in side else 1.0, 0.1)
                for lg in h.legs) / core.G
        it = _shackle_that_fits(load, f)
        if it is not None:
            load["shackle"] = it.path
            new = new or gear_lug.any_on(load)          # task 0825a: the lug is as high as its shackle needs
    return new


IN_HOOK = {"unit": "the passive heave unit", "eye": "the slings' own eyes", "link": "a link", "quad": "two links in a link",
           "horns": "legs on both horns", "hole": "a shackle in its hole"}


def hook_lines(r: dict) -> list:
    """What the load hangs in on the hook, and how far under the hook point its legs start (task 0813), each short
    enough for the side panel; none = a hang of an older version."""
    if r.get("how") not in IN_HOOK:
        return []
    out = [f"In the hook: {IN_HOOK[r['how']]}"]
    if r.get("drop", 0.0) > 0.005:
        out.append(f"Legs start {ut.m(r['drop'], 2)} under the hook")
    return out


def hook_words(r: dict) -> str:
    return "; ".join(hook_lines(r))


def results(scene, h, used, load) -> dict:
    from . import lifting_landing
    if used.get("wrap") is not None:                    # task 0604e: slings round a part
        out = _wrap_results(scene, h, used, load)
    else:
        out = _point_results(scene, h, used, load)
    plan = used["held"].plan
    if plan.needs_longer:
        out["hook_fit"] = plan.words
    rests = lifting_landing.leg_rests(h)                 # task 0852m: the legs where the load rests, for the film's ends
    for row in out["legs"]:
        row["rest"] = rests[row["name"]]
    return out


def _point_results(scene, h, used, load) -> dict:
    sling = sling_of(load)
    shackle = shackle_of(load)
    sp = used.get("spreader")
    mass = used["mass"]
    rows = HG.checks(h, mass, leg_wll=sling.wll if sling and not sling.problems else None,
                     shackle_wll=shackle.wll if shackle and not shackle.problems else None,
                     mode=MODES[load.leg_mode], spreader_wll=sp.wll if sp is not None else None,
                     spreader_mass=sp.mass if sp is not None else 0.0, sides=side_pulls(load, h, used))
    side = side_pulls(load, h, used)
    own, _reds = own_rows(load, h, used, scene)          # task 0607: one row for an own item (its parts: the red ones)
    return {
        "key": _key(scene, load),
        "legs": [{"name": lg.name, "force": lg.force, "angle": lg.angle, "taut": lg.taut, "at_hook": lg.at_hook,
                  "length": lg.length, "planned": HG.design_force(h, lg, mass, MODES[load.leg_mode]),
                  **({"side_share": side[lg.name][1]} if lg.name in side and not (sp and lg.at_hook) else {}),
                  **_top_of(used, lg)} for lg in h.legs],
        **_in_hook(used["held"]),
        "tilt": h.tilts[0], "problems": list(h.problems), "notes": list(h.notes), "mass": mass,
        "rigging": rigging_mass(load),
        "checks": [{"check": r.check, "title": r.title, "status": r.status, "use": r.use, "message": r.message,
                    "words": r.words, **({"side": r.details["side"]} if r.details.get("side") else {}),
                    "parts": [{"title": p.title, "status": p.status, "use": p.use, "message": p.message}
                              for p in r.parts]} for r in rows] + own + _unit_rows(used["held"]),
    }


def _in_hook(held) -> dict:
    """What the legs hang in and how far under the hook point they start (a heave unit: task 0858g)."""
    if held.unit:
        return {"how": "unit", "drop": held.plan.drop + held.unit}
    return {"how": held.plan.how, "drop": held.plan.drop}


UNIT_ROW = ("Counted as a heavy link: how the load moves under it, on land or on a ship, is not worked out – not checked.")


def _unit_rows(held) -> list:
    """Task 0858g: the plan's row for a passive heave unit – never a promise without a ship."""
    if held.swell is None:
        return []
    u = held.swell
    words = f"{UNIT_ROW} Drawn {ut.m(held.unit, 2)} eye to eye"
    if u.period is not None:
        words += f", its own period {u.period:.1f} s"
    return [{"check": "Heave unit", "title": "Passive heave unit", "status": core.NOT_CHECKED, "use": None,
             "message": words + ".", "words": core.STATUS_WORDS[core.NOT_CHECKED], "parts": []}]


def _top_of(used, lg) -> dict:
    """Task 0813: where a leg at the hook begins, in the hook's frame (m) – under its link, or on its horn."""
    return {"top": [round(float(x), 6) for x in used["held"].local(lg.top)]} if lg.at_hook else {}


def _wrap_status(path, use) -> str:
    """The worst of a sling's rating checks and its use of the WLL in its hitch (``core.Limits.rigging`` amber)."""
    from ..core import lifting_wrap as LWC
    st = [c[0] for c in (path.rating.checks if path.rating else [])]
    if LWC.RED in st or (use is not None and use > 1.0 + 1e-9):
        return core.RED
    if LWC.AMBER in st or (use is not None and use >= core.DEFAULT_LIMITS.rigging):
        return core.AMBER
    return core.OK


def wrap_words(w: dict) -> str:
    """'Sling A round PIPE – choke 120°, 1.60 t' – one sling round a part in Rigging's list (``w``: a row of the
    result's ``wraps``)."""
    what = f"Sling {w['name']}" + (f" round {w['part']}" if w.get("part") else "")
    hitch = w["hitch"] + (" twice" if int(w.get("wraps", 1)) >= 2 else "") + (" across two padeyes" if w.get("across")
                                                                                else "")
    if w["hitch"] == "choke" and w.get("angle") is not None:
        hitch += f" {ut.deg(w['angle'], 0)}"
    return f"{what} – {hitch}, {ut.t(core.tonnes(w['wll']), 2)}" if w.get("wll") else f"{what} – {hitch}, not rated"


def _wrap_results(scene, h, used, load) -> dict:
    """``results`` for slings round a part: the legs as the hang gives them, a row per sling (``wraps``) and a C4 row
    per sling from its rating (its WLL in the hitch against what it carries; amber / red checks as its parts)."""
    res = used["wrap"]
    mass = used["mass"]
    legs, wraps, parts = [], [], []
    owner = {}
    mx = getattr(res, "mixed", None)                       # task 0656a: with lift points in the same set
    points = {p.hang: r for p, r in zip(mx.points, mx.rows)} if mx is not None else {}
    for path in res.paths:
        n = 2 if path.hitch == "basket" else 1
        names = [f"{path.name}1", f"{path.name}2"] if n == 2 else [path.name]
        for nm in names:
            owner[nm] = path
    Pi = np.linalg.inv(np.asarray(h.poses[0], float))      # the legs' bottoms as hung -> where the load rests
    for lg in h.legs:
        path = owner.get(lg.name)
        pt = points.get(lg.name)
        planned = lg.force
        if pt is not None:
            planned = pt["planned"]
        elif mx is not None and path is not None and path.hitch != "basket":
            planned = max(planned, mx.planned[path.name])
        legs.append({"name": lg.name, "force": lg.force, "angle": lg.angle, "taut": lg.taut, "at_hook": lg.at_hook,
                     "length": lg.length, "planned": planned, "sling": path.name if path is not None else lg.name,
                     **({"node": pt["node"], "side_share": pt["share"]} if pt is not None else {}),
                     **_top_of(used, lg),
                     "bottom_rest": [float(x) for x in (Pi @ np.r_[np.asarray(lg.bottom, float), 1.0])[:3]]})
    for path in res.paths:
        carried = CW.carried_by(path.hitch, [lg for lg in h.legs if owner.get(lg.name) is path],   # task 0689
                                path.across)
        r = path.rating
        wll = float(r.wll) if r is not None else 0.0
        mine = [lg for lg in h.legs if owner.get(lg.name) is path]
        plan = CW.planned_by(carried, path.hitch, mass, len(res.paths), max((lg.angle for lg in mine), default=0.0),
                             used.get("spreader") is not None, MODES[load.leg_mode],   # task 0812: two carry
                             CW.steepest_choke(h.legs, owner))
        if mx is not None:                               # (counted by supports, lift points too)
            plan = mx.planned[path.name] / core.G
        use = plan / wll if wll > 0 else None
        status = _wrap_status(path, use)
        row = {"end": path.end, "name": path.name, "part": used.get("parts", {}).get(path.end, ""),
               "kind": path.kind, "hitch": path.hitch, "wraps": int(path.wraps),
               "angle": (path.choke or {}).get("angle"), "wll": wll, "factor": float(r.factor) if r else 0.0,
               "straight": float(path.wll), "carried": carried, "use": use, "status": status,
               "rating": r.words if r else "", "checks": [list(c) for c in (r.checks if r else [])]}
        if path.across:                                  # task 0655e: only then, so older results read the same
            row["across"] = True
        row["words"] = wrap_words(row)
        wraps.append(row)
        bad = [c for c in (r.checks if r else []) if c[0] != "ok"]
        msg = bad[0][1] if bad else (r.words if r else "")
        title = (f"sling {path.name}" + (f" round {row['part']}" if row["part"] else "")
                 + f" ({path.hitch}{' across two padeyes' if path.across else ''})")
        parts.append({"title": title, "status": status, "use": use, "message": msg})
        if bad and status != (core.OK if use is None else _use_status(use)):     # task 0930b: not the % makes it so
            parts[-1]["why"] = bad[0][1]
    worst = max((p["status"] for p in parts), key=lambda x: core._RANK.get(x, 1), default=core.NOT_CHECKED)
    use = max((p["use"] for p in parts if p["use"] is not None), default=None)
    checks = [{"check": "C4", "title": "Slings round a part", "status": worst, "use": use,
               "message": "; ".join(w["words"] for w in wraps) + ".", "words": core.STATUS_WORDS[worst],
               "parts": parts}] if parts else []
    if mx is not None:
        checks.append(_point_row(mx))
    if used.get("spreader") is not None:          # task 0655c: the spreader's C4 row and its top legs' row
        checks += [_row(r) for r in _wrap_spreader_checks(h, used, load)]
        own, _reds = own_rows(load, h, used, scene)    # 0607: an own item's position, WLL and top-sling angle
        checks += own
    return {
        "key": _key(scene, load),
        "legs": legs,
        "tilt": h.tilts[0], "problems": list(h.problems), "notes": list(res.notes), "mass": mass,
        "rigging": rigging_mass(load),
        **_in_hook(used["held"]),
        "checks": checks + _unit_rows(used["held"]),
        "wraps": wraps,
        **({"supports": mx.count, "off_level": off_level(mx),
            "point_reds": [w for r in mx.rows for w in r["reds"]]} if mx is not None else {}),
    }


def off_level(mx) -> str:
    """Task 0656a: "The load hangs 6° off level – a sling of 1.85 m on point 1 would level it", '' when it hangs level."""
    from ..core import lifting_mixed as MX
    return MX.tilt_words(mx) if mx.tilt > MX.TILT_SAID else ""


def _point_row(mx) -> dict:
    """Task 0656a: the C4 row of the lift points beside slings round a part: each one's sling and shackle against what it
    is planned for (its shackle at the share of its WLL a side pull leaves). ``rule``: how it is judged
    (``lifting_mixed.read_row`` reads an older one)."""
    from ..core import lifting_mixed as MX
    parts = []
    for p, r in zip(mx.points, mx.rows):
        said = {s: w for w, s in reversed(r["words"])}
        steep = r["angle"] > core.MAX_LEG_ANGLE + 1e-6
        own = r["reds"] if p.shackle is None else []      # (task 0926: its own end does not go through the hole)
        use = r["planned"] / core.G / p.wll if p.wll > 0 else None
        status = core.RED if steep or own else core.NOT_CHECKED if use is None else _use_status(use)
        message = said.get("bad", "") if steep or own else \
            f"{ut.t(core.tonnes(r['planned'] / core.G), 2)} at {ut.deg(r['angle'], 0)}"
        if not r["taut"]:                                 # task 0926: amber, as the solver's own row says it
            if status != core.RED:
                status, message = core.AMBER, MX.SLACK
            else:
                message += f"; now {MX.SLACK}"
        parts.append({"title": f"sling on point {p.name}", "use": use, "status": status, "message": message})
        why = [w.removeprefix(f"Point {p.name}: ") for w in own]        # task 0930b: said at Check and on the sheet
        if steep:
            why.append(f"the leg is {ut.deg(r['angle'], 0)} from vertical, above {ut.angle(core.MAX_LEG_ANGLE)} it is "
                       "not rated")
        if not r["taut"]:
            why.append("it is slack and carries nothing")
        if why:
            parts[-1]["why"] = "; ".join(why)
        if p.shackle is None:
            continue
        share = float(r["share"])
        use = r["planned"] / core.G / (p.shackle.wll * share) if share > 0 and p.shackle.wll > 0 else None
        red = bool(r["reds"])
        x = {"title": f"shackle on point {p.name}", "use": use,
             "status": core.RED if red else core.NOT_CHECKED if use is None else _use_status(use),
             "message": r["reds"][0] if red else f"{ut.t(core.tonnes(r['planned'] / core.G), 2)}"}
        if red:
            x["why"] = r["reds"][0].removeprefix(f"Point {p.name}: ")
        if share < 1.0 - 1e-9:
            x["side"] = f"pulled {ut.deg(r['side_angle'], 0)} sideways: carries {share * 100:.0f} %"
        parts.append(x)
    worst = max((x["status"] for x in parts), key=lambda s: core._RANK.get(s, 1), default=core.NOT_CHECKED)
    return {"check": "C4", "title": "Lift points", "status": worst,
            "use": max((x["use"] for x in parts if x["use"] is not None), default=None),
            "message": "; ".join(f"{x['title']}: {x['message']}" for x in parts) + ".",
            "words": core.STATUS_WORDS[worst], "parts": parts, "rule": MX.RULE}


def _set_row(load) -> dict | None:
    """Task 0930b: the C4 row of the whole Lifting gear set as the load hangs – every piece with a WLL (links, hooks,
    shackles, slings, a spreader's top slings) at what it carries, and the load against the set's own rating: the numbers of
    the Lifting gear window and the sheet's gear list (``gear_rating``), so Check is never greener than those."""
    if set_of(load) is None:
        return None
    from . import gear_rating as GRT
    from ..core import lifting_set as LS
    try:
        inp = GRT.of(load)
        if not inp.kg or inp.assumed == GRT.SEVERAL:
            return _whole([{"title": "the whole set", "use": None, "status": core.NOT_CHECKED,
                            "message": inp.assumed or "no load mass"}])
        r = inp.rate()
        uses = GRT.pieces(inp, r)
    except Exception as exc:  # noqa: BLE001 – a set that cannot be rated: said, never green
        return _whole([{"title": "the whole set", "use": None, "status": core.NOT_CHECKED,
                        "message": f"its rating could not be worked out ({exc})"}])
    # Even when the legs cannot reach, the link above them carries at least the load.
    # An assumed angle cannot clear the gear. Keep overloads and name every missing limit.
    parts = [{"title": title, "use": u, "status": _use_status(u),
              "message": f"{ut.t(core.tonnes(kg), 2)} on {ut.t(core.tonnes(wll), 2)}"} for title, u, kg, wll in uses
             if not inp.assumed or _use_status(u) == core.RED]
    if not r.rating:
        parts.append({"title": "the whole set", "use": None, "status": core.RED, "message": r.words})
    elif not inp.assumed:
        use = inp.kg / r.rating
        parts.append({"title": "the whole set", "use": use, "status": _use_status(use), "of": "rating",
                      "message": f"{ut.t(core.tonnes(inp.kg), 2)} on its rating of {ut.t(core.tonnes(r.rating), 2)}"
                                 + (f" – {LS.weakest_words(r)}" if LS.weakest_words(r) else "")})
    for why in dict.fromkeys([inp.assumed, *r.not_checked]):
        if why:
            parts.append({"title": "Not checked", "use": None, "status": core.NOT_CHECKED, "message": why})
    return _whole(parts)


def _whole(parts: list) -> dict:
    worst = max(parts, key=lambda x: (core._RANK.get(x["status"], 1), x["use"] or 0.0))
    return {"check": "C4", "title": WHOLE_SET, "status": worst["status"], "use": worst["use"],
            "message": f"{worst['title']}: {worst['message']}.", "words": core.STATUS_WORDS[worst["status"]], "parts": parts}


WHOLE_SET = "Lifting gear set"


def _use_status(use: float) -> str:
    return core.RED if use > 1.0 + 1e-9 else core.AMBER if use >= core.DEFAULT_LIMITS.rigging else core.OK


def _row(r) -> dict:
    """A ``core/lifting`` check result as ``rig_result['checks']`` keeps it."""
    return {"check": r.check, "title": r.title, "status": r.status, "use": r.use, "message": r.message,
            "words": r.words,
            "parts": [{"title": p.title, "status": p.status, "use": p.use, "message": p.message} for p in r.parts]}


def _wrap_spreader_checks(h, used, load) -> list:
    """Task 0655c: the checks of the spreader above slings round a part – its WLL against the load and the gear below it
    (``gear_window.spreader_carries``: the window's words count the same), and the top legs from the hook (C4 for one,
    C2 for two, C3 for three or four) with the spreader's own mass added, rated by the set's legs above it when it has
    them."""
    from . import gear_window as GW
    from ..core import lifting_set as LS
    plan = used["plan"]
    mass = float(used["mass"])
    g = set_of(load)
    carried = GW.spreader_carries(g, plan, mass) if g is not None else mass
    wll = float(plan.get("wll") or 0.0) or None
    out = [core.wll_use(carried * core.G, wll, item="spreader")]
    look = lookup()
    flat = LS.flatten(g) if g is not None else None
    wlls = []
    for nid in plan.get("top_nodes") or []:
        n = flat.node(nid) if flat is not None else None
        w = LS.numbers(n, look).wll if n else None
        wlls.append(w)
    top_wll = min(wlls) if wlls and all(w is not None for w in wlls) else None
    above = carried + float(plan.get("mass") or 0.0)
    legs = [lg for lg in h.legs if lg.at_hook]
    if len(legs) == 1:
        lg = legs[0]
        out.append(core.wll_use(lg.force, top_wll, item=f"top leg {lg.name.removeprefix('top ')}", angle=lg.angle))
    elif len(legs) == 2:
        out.append(core.two_leg(above, legs[0].bottom, legs[1].bottom, h.hook, leg_wll=top_wll))
    elif len(legs) in (3, 4):
        out.append(core.multi_leg(above, [lg.bottom for lg in legs], h.hook, leg_wll=top_wll,
                                  mode=MODES[load.leg_mode]))
    return out


def wrap_rows(scene, load) -> list:
    """Rigging's list (task 0604e): one line per sling round a part – from the hang when the load is on the hook and its
    result is not out of date ('Sling A round PIPE – choke 120°, 1.60 t'), else what the set says so far ('Sling A
    round PIPE – choke' / 'Sling A – pick the spot on the part in the Lifting gear window')."""
    from . import lifting_wrap as LW
    ends = wrap_ends(load)
    if not ends:
        return []
    from ..core import lifting_set as LS
    flat = LS.flatten(set_of(load))
    r = result(load)
    if r is not None and r.get("wraps") and load.rig_state != "NONE" and not stale(scene, load):
        return [w["words"] for w in r["wraps"]]
    out = []
    for n in ends:
        name = str(n.get("name") or n.get("id", ""))
        p = LW.point_of(load, n.get("id", ""))
        if p is None or p.obj is None:
            out.append(f"Sling {name} – pick the spot on the part in the Lifting gear window")
            continue
        part = str(p.obj.get(build.PROP_NAME) or p.obj.name)
        hitch = (n.get("hitch", "choke") + (" twice" if int(n.get("wraps", 1) or 1) >= 2 else "")
                 + (" across two padeyes" if LS.across(flat, n["id"]) else ""))
        out.append(f"Sling {name} round {part} – {hitch}")
    return out


def result(load) -> dict | None:
    from ..core import lifting_mixed as MX
    try:
        r = MX.read_row(json.loads(load.rig_result) if load.rig_result else None)
    except ValueError:
        return None
    why = unit_problem(load) if r else ""
    if why:
        for row in r.get("checks", []):
            if row.get("check") in ("C2", "C3", "C4"):
                row.update(status=core.NOT_CHECKED, use=None, words=why, message=why, parts=[])
    return r


def changed_reason(scene, load) -> str:
    r = result(load)
    if not r:
        return "the hang is missing" if load.rig_state == "HUNG" else ""
    was = r.get("key") or []
    if ["rules", RULES] not in was:
        return "hung by an older version"
    now = json.loads(json.dumps(_key(scene, load)))
    if was == now:
        return ""

    def stamp(key):
        return next((x[1:] for x in key if isinstance(x, list) and len(x) == 4 and x[0] == "inputs"), None)
    old, current = stamp(was), stamp(now)
    if old and old[1:] != current[1:]:
        return "the centre of gravity changed"
    if old and old[0] != current[0]:
        return "the gear or its limits changed"
    return "the load, slings or lift points changed"


def stale(scene, load) -> bool:
    return bool(changed_reason(scene, load))


def older(load) -> bool:
    """The hang was worked out by the rules of an older version (``RULES``)."""
    r = result(load)
    return r is not None and ["rules", RULES] not in (r.get("key") or [])


# ---------------------------------------------------------------------------------------------------------------------
# the ground and the surfaces under the load (task 0490, 0483 B7 row 1)

GROUND_TOL = 0.01          # m: a load this far into what is under it (or above it, when set down) is still on it
BAND = 0.3                 # m: the load's points this far above its lowest one are looked under
CELL = 0.1                 # m: one point per cell of this size (the lowest) is looked under
MOST = 200                 # rays at most
OVER = 1.0                 # m: the hook may stand this far beside the load's CoG for Hang (or half the points' spread)


def rest_matrix(load) -> np.ndarray:
    """rest -> now (4 x 4, m): the hang's empty while the load is rigged (its parts' own places are their rest
    places), else the identity."""
    if load.rig_state != "NONE" and load.hang is not None and load.hang.name in bpy.data.objects:
        return np.array(load.hang.matrix_world)
    return np.eye(4)


def still_matrix(load) -> np.ndarray:
    """``rest_matrix`` of a load that hangs still: what the plan's numbers read, also at a frame of a built film where the
    picture shows it swinging (task 0803b)."""
    if load.rig_state == "HUNG" and load.hang is not None and load.hang.name in bpy.data.objects:
        return swing.still(load.hang)
    return rest_matrix(load)


def to_still(load) -> np.ndarray:
    """From where the picture shows the load to where it hangs still (4 x 4, world): nothing, unless it swings."""
    return still_matrix(load) @ np.linalg.inv(rest_matrix(load))


def load_points(load, rest: bool = False) -> np.ndarray:
    """The vertices of the load's parts (world, m; n x 3): where they are now, or (``rest``) where they stand at rest."""
    out = []
    for ob in lifting.load_parts(load):
        me = ob.data
        n = len(me.vertices) if me is not None else 0
        if n == 0:
            continue
        co = np.empty(n * 3, np.float32)
        me.vertices.foreach_get("co", co)
        W = np.array(logic.world(ob))
        out.append(co.reshape(-1, 3).astype(float) @ W[:3, :3].T + W[:3, 3])
    P = np.concatenate(out) if out else np.zeros((0, 3))
    if rest and len(P):
        Mi = np.linalg.inv(rest_matrix(load))
        P = P @ Mi[:3, :3].T + Mi[:3, 3]
    return P


def rest_top(load) -> float | None:
    """The load's top where it rests (world z, m): on the hook, where it stood before it was hung."""
    P = load_points(load, rest=load.rig_state == "HUNG")
    return float(P[:, 2].max()) if len(P) else None


def rest_cog(load) -> np.ndarray | None:
    c = lifting.cog_world(load)
    if c is None or load.rig_state != "HUNG":
        return c
    Mi = np.linalg.inv(rest_matrix(load))
    return Mi[:3, :3] @ np.asarray(c, float) + Mi[:3, 3]


def _lowest(P: np.ndarray) -> np.ndarray:
    """The points looked under: within ``BAND`` of the lowest, the lowest of each ``CELL`` in plan, ``MOST`` at most."""
    if not len(P):
        return P
    P = P[P[:, 2] <= P[:, 2].min() + BAND]
    P = P[np.argsort(P[:, 2])]
    cells = np.floor(P[:, :2] / CELL).astype(np.int64)
    _u, first = np.unique(cells, axis=0, return_index=True)
    return P[np.sort(first)][:MOST]          # lowest first: a caller may take fewer


def ignored(scene, load) -> set:
    """What a ray down from the load passes through: the load itself, every rigging, every crane, the CoG markers."""
    tree = logic.cached_tree(scene)                   # task 0661: one part tree, not one per part of the load
    names = {o.name for o in lifting.load_parts(load, tree)}
    opened = set()
    for r in load.parts:
        if r.obj is not None and r.obj.name not in opened:
            names.add(r.obj.name)
            below = tree.descendants(r.obj)
            names.update(o.name for o in below)
            opened.update(o.name for o in below if o.type != "MESH")
    if load.kind == "BOX" and load.box is not None:
        names.add(load.box.name)
    for c in lifting.plan(scene).cranes:
        if c.root is not None:
            if c.in_ship:                             # task 0858b: the ship's deck round it is a surface like any
                names.update(o.name for o in lifting.crane_objects(scene, c))
                continue
            names.add(c.root.name)
            names.update(o.name for o in tree.descendants(c.root))
    names.update(o.name for o in scene.objects if o.get(TAG) or o.get("fr_cog") or o.name.startswith(HANG))
    return names


def ground_z(scene) -> float:
    """The ground's level where nothing is drawn: the level the first crane stands on (else 0)."""
    for c in lifting.plan(scene).cranes:
        if c.root is not None:
            return float(c.root.matrix_world.translation.z)
    return 0.0


def on_other_hooks(scene, ignore) -> list:
    """[(object, its box's corners in its own coordinates)] of the parts on hooks whose load the film shows swinging, without
    those named in ``ignore`` (task 0928): one pass over the scene, none in a film without a swing. Kept no longer than
    ``logic.cached_tree`` keeps its objects (an undo makes them new)."""
    off = swing.shown_off(scene)
    if not off:
        return []
    carried, out = swing._hangs_on(scene), {}
    for name in off:
        for o in swing._below(carried, bpy.data.objects[name]):
            if o.type == "MESH" and o.name not in ignore and o.name not in out:
                # (a modifier may draw past the mesh: such a part is always asked)
                out[o.name] = o, np.array(o.bound_box, dtype=float) if not len(o.modifiers) else np.full((8, 3), np.nan)
    return list(out.values())


class Hanging:
    """Task 0928: what hangs on the other hooks, where it hangs still – a ray looks at it there, not where the film shows it
    swinging. A load the film shows on the ground stays on it. ``parts``: ``on_other_hooks``."""

    def __init__(self, scene, parts):
        self.names, self.obs, self.dg = {ob.name for ob, _c in parts}, [ob for ob, _c in parts], None
        if parts:
            upright = swing.Still(scene, ground=False)
            self.W = np.array([upright(ob) for ob in self.obs])
            c = np.einsum("nij,nkj->nki", self.W[:, :3, :3], np.array([c for _o, c in parts])) + self.W[:, None, :3, 3]
            self.lo, self.hi = c.min(axis=1) - 1e-6, c.max(axis=1) + 1e-6

    def below(self, xy, z_from: float) -> tuple | None:
        """(z, the object) of the first of them below a point of the plan; None: none."""
        best, xy = None, np.asarray(xy, float)
        # (not "outside", so a box that is not known counts)
        out = (self.lo[:, :2] > xy).any(axis=1) | (self.hi[:, :2] < xy).any(axis=1) | (self.lo[:, 2] > z_from)
        for i in np.flatnonzero(~out):
            ob, W = self.obs[i], self.W[i]
            if best is not None and self.hi[i, 2] <= best[0] or not ob.visible_get() or abs(np.linalg.det(W[:3, :3])) < 1e-18:
                continue
            self.dg = self.dg or bpy.context.evaluated_depsgraph_get()
            Wi = np.linalg.inv(W)
            o, d = Wi[:3, :3] @ (xy[0], xy[1], z_from) + Wi[:3, 3], -Wi[:3, 2]
            try:
                hit, at, _n, _f = ob.ray_cast(Vector(o), Vector(d), depsgraph=self.dg)
            except RuntimeError:                              # a mesh without faces
                continue
            z = float(W[2, :3] @ np.array(at) + W[2, 3]) if hit else 0.0
            if hit and (best is None or z > best[0]):
                best = z, ob
        return best


def surface_at(scene, xy, z_from: float, ignore=frozenset(), ground: float | None = None, hanging=None) -> tuple[float, str]:
    """The highest surface under a point of the plan (looked for from ``z_from`` down): (its z, what it is). ``hanging``: as
    in ``hit_below``."""
    got = hit_below(scene, xy, z_from, ignore, hanging)
    if got is not None:
        return got[0], _what(got[1])
    return (ground_z(scene) if ground is None else ground), "the ground"


def hit_below(scene, xy, z_from: float, ignore=frozenset(), hanging: Hanging | None = None) -> tuple | None:
    """(z, the object) of the first thing drawn below a point of the plan; None: nothing. ``hanging``: what hangs on other
    hooks counts where it hangs still (task 0928)."""
    if hanging is not None and hanging.names:
        a, b = hit_below(scene, xy, z_from, set(ignore) | hanging.names), hanging.below(xy, z_from)
        return b if a is None or b is not None and b[0] > a[0] else a
    dg = bpy.context.evaluated_depsgraph_get()
    o, d = Vector((float(xy[0]), float(xy[1]), z_from)), Vector((0.0, 0.0, -1.0))
    for _ in range(64):
        hit, loc, _n, _i, ob, _m = scene.ray_cast(dg, o, d)
        if not hit:
            break
        ob = getattr(ob, "original", ob)
        if ob.name in ignore:
            o = loc + d * 1e-4
            continue
        return float(loc.z), ob
    return None


def _what(ob) -> str:
    """A CAD part by its name; the app's floor (or anything named a floor or ground) as 'the ground'."""
    name = ob.get(build.PROP_NAME)
    if name:
        return str(name)
    if "floor" in ob.name.lower() or "ground" in ob.name.lower():
        return "the ground"
    return ob.name


LIVE_MOST = 8              # rays at most for the live row (redraws while a joint is dragged)


def ground_gap(scene, load, pose=None, base=None, most: int = MOST) -> dict | None:
    """How far the load's lowest point is above what is under it (m; below 0: inside it): {"gap", "what", "at"}.
    ``pose``: the load moved from its rest place by this 4 x 4 (the hang worked out, before it is put in the scene);
    None: as it stands now, a swinging load as it hangs still (task 0803b), and so does what hangs on another hook (0928).
    ``base``: (rest points, ignored names, ``on_other_hooks``) kept by the caller (the live row: reading them
    cost 2 ms of a 4 ms look); ``most``: rays at most. None when the load has no parts."""
    if base is not None:
        R, ign, others = base
        M = np.asarray(still_matrix(load) if pose is None else pose, float)
        P = R @ M[:3, :3].T + M[:3, 3] if len(R) else R
    elif pose is None:
        P = load_points(load)
        K = to_still(load)
        P = P @ K[:3, :3].T + K[:3, 3]
    else:
        P = load_points(load, rest=True)
        P = P @ np.asarray(pose, float)[:3, :3].T + np.asarray(pose, float)[:3, 3]
    if not len(P):
        return None
    top = float(P[:, 2].max()) + 0.05
    if base is None:
        ign = ignored(scene, load)
        others = on_other_hooks(scene, ign)
    hanging = Hanging(scene, others) if others else None
    gz = ground_z(scene)
    best = None
    for p in _lowest(P)[:most]:
        z, what = surface_at(scene, p[:2], max(top, float(p[2]) + 0.05), ign, gz, hanging)
        g = float(p[2]) - z
        if best is None or g < best["gap"]:
            best = {"gap": g, "what": what, "at": [float(x) for x in p]}
    return best


def where_words(gap: dict) -> str:
    """'the ground' / 'the part QUAY DECK'."""
    w = gap["what"]
    return w if w == "the ground" else f"the part {w}"


def ground_problem(scene, load) -> str:
    """A sentence when the load as it stands is in the ground (or in a surface), or set down in the air; else ''."""
    if load is None or load.rig_state == "NONE":
        return ""
    from . import lifting_landing
    if lifting_landing.standing(load):                 # task 0852m: the film shows it on the ground
        return ""
    g = ground_gap(scene, load)
    if g is None:
        return ""
    if g["gap"] < -GROUND_TOL:
        return f"{load.name} is {ut.m(-g['gap'], 2)} into {where_words(g)}: hoist the hook up."
    if load.rig_state == "DOWN" and g["gap"] > GROUND_TOL:
        return f"{load.name} is set down {ut.m(g['gap'], 2)} above {where_words(g)}: it stands on nothing."
    return ""


def rigging_height(scene, crane, load) -> tuple[float, str]:
    """How far the hook is above the load's top once it hangs (m): the legs, shackles and master link (and the
    spreader) as Hang works them out, and how that was found in words. Task 0655c: slings round a part too (with a
    spreader above them its height and top legs) – their hang gives it."""
    wraps = has_wraps(load)
    if not load.points and not wraps:
        return 0.0, "no lift points yet: the slings are not counted"
    was = load.sling, load.shackle
    try:
        h, used = solve(scene, crane, load)
        if h.ok and _auto_gear(load, h, used):          # task 0813: with the gear Hang will pick (its link counts)
            h, used = solve(scene, crane, load)
    except (ValueError, RuntimeError, lifting.LR.ReachError):
        h = None
    finally:
        load["sling"], load["shackle"] = was            # only looked: nothing is picked here
    if h is not None and h.ok:
        P = load_points(load, rest=True)
        if len(P):
            M = h.poses[0]
            top = float((P @ M[:3, :3].T + M[:3, 3])[:, 2].max())
            return max(0.0, float(used["held"].point[2]) - top), "the rigging as it hangs"
    if wraps:
        return 0.0, "the slings round the part cannot be worked out yet: they are not counted"
    L = lengths(load, sling_of(load))
    est = max(L) if L else 0.0
    if spreader_of(load) is not None:
        sp = spreader_of(load)
        est += top_length(load) + (sp.height if sp is not None else 0.0)
    return est, "the legs' length (the hang cannot be worked out yet)"


def _off_the_ground(scene, load) -> None:
    """Task 0852m: at a frame of a built film where the load stands, it is on its hook for what comes now."""
    from . import lifting_landing
    if load.hang is not None and lifting_landing.BASIS in load.hang:
        lifting_landing.drop(scene, load)
        lifting._update()


@swing.hangs_straight
def hang(scene, crane, load) -> object:
    """Hang the load on the crane's hook (again): solve, put the empty on the hook, the constraints on the parts, the
    slings, shackles and spreader in the scene. Returns the Hang (its problems refuse: ValueError). Task 0490: refused
    in words when the hook is not over the load (a load not on the hook yet) or the load would hang in the ground or
    in a surface. Task 0610: refused for a load in a multi-crane lift (it is lifted there)."""
    if hasattr(load, "get") and load.get("fr_foundation"):
        raise ValueError("The foundation head carries this load. Choose the cranes in Foundation tools.")
    from . import lifting_multi
    no = lifting_multi.refusal(scene, load)
    if no:
        raise ValueError(no)
    _off_the_ground(scene, load)
    lost = None
    if has_wraps(load):                                 # task 0656a: only the set's own lift points hold it
        from . import lifting_wrap as LW
        gone = LW.points_gone(load)
        if gone:
            raise ValueError(LW.gone_words(gone))
    else:
        lost = next((p.name for p in load.points if p.obj is None or p.obj.name not in scene.objects), None)
    if lost is not None and len(load.points):
        raise ValueError(f"The part lift point {lost} was on is gone: take the point out (X) and add it on another part.")
    h, used = solve(scene, crane, load)
    if not h.ok:
        raise ValueError(h.problems[0])
    was = load.sling, load.shackle
    if _auto_gear(load, h, used):                       # task 0813: the picked gear's own link hangs in the hook
        h, used = solve(scene, crane, load)
    try:
        return _hang(scene, crane, load, h, used)
    except (ValueError, RuntimeError):
        load["sling"], load["shackle"] = was            # refused: nothing picked
        raise


def _hang(scene, crane, load, h, used) -> object:
    """``hang`` once the gear is known and the hang worked out."""
    if not h.ok:
        raise ValueError(h.problems[0])
    hook = used["held"].point
    if load.rig_state == "NONE":
        pts = np.asarray(used["points"], float)
        spread = float(np.max(np.linalg.norm(pts[:, :2] - pts[:, :2].mean(axis=0), axis=1))) if len(pts) else 0.0
        off = float(np.linalg.norm(hook[:2] - np.asarray(used["cog"], float)[:2]))
        if off > max(OVER, spread):
            raise ValueError(f"The hook is {ut.m(off, 1)} beside {load.name}: move the hook over the load first "
                             "(Hook & capacity > Above the load).")
    g = ground_gap(scene, load, pose=h.poses[0])
    if g is not None and g["gap"] < -GROUND_TOL:
        raise ValueError(f"{load.name} would hang {ut.m(-g['gap'], 2)} into {where_words(g)}: hoist the hook up at "
                         f"least {ut.m(-g['gap'] + 0.1, 1)} first (Above the load leaves room for the slings).")
    _rows, reds = own_rows(load, h, used, scene)          # task 0607: the own item's WLL, points and sling angle
    if reds:
        raise ValueError(reds[0].words)
    hook_ob = _hook_motion(scene, crane)
    _detach(load)
    _delete_drawn(load)
    emp = load.hang                    # (one update for both, below: with a detailed crane each costs 30 – 40 ms, task 0848)
    if emp is None or emp.name not in bpy.data.objects:
        emp = bpy.data.objects.new(HANG + load.name, None)
        emp.empty_display_type = "PLAIN_AXES"
        emp.empty_display_size = 0.01
        emp.hide_render = True
        emp.hide_select = True
        emp[TAG] = load.name
        coll = crane.root.users_collection[0] if crane.root.users_collection else scene.collection
        coll.objects.link(emp)
        load.hang = emp
    emp.parent = None
    emp.matrix_world = Matrix(h.poses[0].tolist())
    lifting._update()
    emp.parent = hook_ob
    emp.matrix_parent_inverse = hook_ob.matrix_world.inverted()
    emp.matrix_basis = Matrix(h.poses[0].tolist())
    _attach(load)
    load.rig_state = "HUNG"            # (before the drawing: a sling round a part is drawn in its part's rest frame)
    load.hung_on = crane.name
    _draw(scene, crane, load, h, used, hook_ob, emp)
    got = results(scene, h, used, load)
    load.rig_result = json.dumps(got, default=float)
    whole = _set_row(load)             # task 0930b: worked out from the hang just stored
    if whole is not None:
        got["checks"].append(whole)
        load.rig_result = json.dumps(got, default=float)
    lifting._READ.clear()
    lifting._update()
    from . import condition                              # task 0921a: as worn as the load's gear was chosen
    condition.follow_gear(scene, load)
    return h


@swing.hangs_straight
def set_down(scene, load, crane=None, place: bool = True) -> str:
    """Take the load off the hook: first the hook goes down (or up) until the load's lowest point stands on the
    surface under it (task 0490: it was left where it hung, in the air or in the ground), then the empty stays in
    place and the slings and the spreader are hidden. Returns what was done in words; refused (ValueError) when the
    hook cannot go there. ``place`` False: where it is (its crane is being removed)."""
    if load.rig_state != "HUNG" or load.hang is None:
        raise ValueError("The load is not on the hook.")
    from . import lifting_landing
    at = lifting_landing.stands_at(scene, load) if place else None      # task 0852m: the film shows it standing: there it stays
    _off_the_ground(scene, load)
    crane = crane or next((c for c in lifting.plan(scene).cranes if c.name == load.hung_on), None)
    words = ""
    g = ground_gap(scene, load) if place and at is None else None
    if g is not None and abs(g["gap"]) > GROUND_TOL and crane is not None and crane.root is not None:
        hook = lifting.hook_world(scene, crane)
        msg = lifting.plan(scene).message
        a = lifting.hook_to(scene, crane, hook - np.array([0.0, 0.0, g["gap"]]), load)
        lifting.plan(scene).message = msg
        if not a.ok:
            raise ValueError(f"{load.name} cannot be set down on {where_words(g)} – the hook cannot go "
                             f"{'down' if g['gap'] > 0 else 'up'} {ut.m(abs(g['gap']), 2)}: {a.reason}")
        lifting._update()
        g2 = ground_gap(scene, load)
        if g2 is not None and abs(g2["gap"]) > GROUND_TOL:          # a tilted load lands on another point: once more
            hook = lifting.hook_world(scene, crane)
            a = lifting.hook_to(scene, crane, hook - np.array([0.0, 0.0, g2["gap"]]), load)
            lifting.plan(scene).message = msg
            lifting._update()
        words = f" – the hook went {'down' if g['gap'] > 0 else 'up'} {ut.m(abs(g['gap']), 2)}"
    elif g is not None and abs(g["gap"]) > GROUND_TOL:
        raise ValueError(f"{load.name} is {ut.m(abs(g['gap']), 2)} {'above' if g['gap'] > 0 else 'into'} "
                         f"{where_words(g)} and its crane is gone: it cannot be set down there.")
    emp = load.hang
    W = emp.matrix_world.copy() if at is None else Matrix(at.tolist())
    emp.parent = None
    emp.matrix_world = W
    for r in load.rig_objects:
        ob = r.obj
        if ob is not None and not ob.name.startswith(SHACKLE):
            ob.hide_viewport = True
            ob.hide_render = True
    load.rig_state = "DOWN"
    load.hung_on = ""
    lifting._READ.clear()
    lifting._update()
    if not place:
        return f"{load.name} is set down where it hung."
    g = ground_gap(scene, load)
    what = where_words(g) if g is not None else "the ground"
    return f"{load.name} is set down on {what}{words}."


def remove(scene, load) -> None:
    """Take the rigging off: the parts are back where they stood (the lift points stay)."""
    _detach(load)
    _delete_drawn(load)
    if load.hang is not None and load.hang.name in bpy.data.objects:
        bpy.data.objects.remove(load.hang, do_unlink=True)
    load.hang = None
    load.rig_state = "NONE"
    load.hung_on = ""
    load.rig_result = ""
    lifting._READ.clear()
    lifting._update()


def on_crane_removed(scene, crane) -> None:
    """A crane taken out of the plan: a load on its hook is set down where it is."""
    for ld in lifting.plan(scene).loads:
        if ld.rig_state == "HUNG" and ld.hung_on == crane.name:
            set_down(scene, ld, place=False)


def on_load_removed(scene, load) -> None:
    remove(scene, load)


# ---------------------------------------------------------------------------------------------------------------------
# drawing the gear (the app's own objects)

def _mat(kind: str, colour: str = ""):
    """A drawn piece's material. A round or web sling's textile in its colour – an EN 1492 name or a company's
    "#RRGGBB" – in ONE shade per EN colour (task 0657b, owner's Q5: ``sling_standard.NAMES``, as the wrap and the
    node pictures)."""
    from . import materials
    from ..core import sling_standard as SS
    try:
        if kind == "chain":
            return materials.ensure_material("Chain sling", "steel_raw", "")
        if kind == "wire":
            return materials.ensure_material("Wire rope sling", "wire_rope_galv", "")
        if kind in ("round", "web"):
            hexv = SS.screen_hex(colour) or SS.NAMES["blue"]
            word = "Web sling" if kind == "web" else "Round sling"
            return materials.ensure_material(f"{word} {hexv}", "paint_satin", hexv)
        if kind == "shackle":
            return materials.ensure_material("Shackles", "paint_satin", "RAL 2004")
        return materials.ensure_material("Spreader", "paint_satin", "RAL 1003")
    except Exception:  # noqa: BLE001
        return None


def _draw(scene, crane, load, h, used, hook_ob, emp) -> None:
    """Task 0813: every leg from the steel it hangs in – the hook, its link, a spreader's shackle – to the bow of the
    shackle at its lift point (``lifting_inhook`` / ``core/lifting_hook``)."""
    lifting._update()
    held = used["held"]
    coll = crane.root.users_collection[0] if crane.root.users_collection else scene.collection
    if held.swell is not None:                  # task 0858g: the unit between the hook point and the legs
        _draw_unit(scene, load, held, coll, hook_ob)
    if used.get("wrap") is not None:            # task 0604e: each sling round its part, a child of the part
        from . import lifting_wrap as LW
        sp = used.get("spreader")
        if sp is None:
            bars = []
            seats = LW.in_hook(scene, load, used["wrap"], held, coll, hook_ob, bars)
            LW.draw_points(scene, load, used["wrap"], coll, hook_ob, emp, held=held, bars=bars)
        else:                                    # task 0813: a shackle in each padeye the slings hang from
            S = np.asarray(h.poses[1], float) @ np.asarray(used["spreader_rest"], float)
            eyes = _lugs(load, sp, "bottom", ())
            seats = LW.in_shackles(scene, load, used["wrap"], sp, S, eyes, coll, hook_ob)
            LW.draw_points(scene, load, used["wrap"], coll, hook_ob, emp, sp=sp, S=S, lugs=eyes)
        LW.draw(scene, load, used["wrap"], seats=seats)
        if sp is not None:                       # task 0655c: the spreader, its top legs and the link on the hook
            _draw_wrap_spreader(scene, crane, load, h, used, hook_ob)
        return
    material, size, colour = HK.legs_of(load)
    own_sh = HK.shackle_size(shackle_of(load))
    turned = np.asarray(h.poses[0], float)[:3, :3]        # the load's holes as it hangs
    axes = [None if a is None else turned @ a for a in used["axes"]]
    lugs = [None if n is None else turned @ n for n in used["lugs"]]
    low = [lg for lg in h.legs if not lg.at_hook] if used.get("spreader") is not None else h.legs
    axes = [a if n is None else gear_lug.axis(n, np.asarray(lg.top, float) - lg.bottom) for a, n, lg in zip(axes, lugs, low)]
    sp = used.get("spreader")
    if sp is None:
        HK.draw(scene, load, held, [lg.bottom for lg in h.legs], [own_sh] * len(h.legs), axes, [lg.name for lg in h.legs],
                coll, hook_ob, emp, lambda n: f"{SLING}{load.name} {n}", lambda n: f"{SHACKLE}{load.name} {n}",
                f"{LINK}{load.name}", lugs=lugs)
        return
    M = np.asarray(h.poses[1], float) @ np.asarray(used["spreader_rest"], float)
    _draw_top_legs(scene, load, h, held, sp, M, coll, hook_ob, material, colour)
    eyes = _lugs(load, sp, "bottom", own_sh)
    for lg, ax, n in zip(low, axes, lugs):
        i = min(range(len(sp.bottom)), key=lambda k: float(np.linalg.norm((M @ np.r_[sp.bottom[k], 1.0])[:3] - lg.top)))
        HK.draw_between(scene, load, lg.top, lg.bottom, eyes[i], own_sh, M[:3, 1], ax, size, material, colour, coll,
                        hook_ob, emp, f"{SLING}{load.name} {lg.name}", f"{LUG_SHACKLE}{load.name} {lg.name}",
                        f"{SHACKLE}{load.name} {lg.name}", n)
    if _draw_own_model(load, h, used, coll, hook_ob, scene):   # task 0607: its own model
        return
    from . import lifting_wrap as LW
    wll_t = max(0.1, float(sp.wll or 5000.0) / 1000.0)
    m = SH.spreader([list(b) for b in sp.bottom], wll_t, [list(t) for t in sp.top], rated=bool(sp.wll))
    fit = LW._fit_height(m, {"bottom": sp.bottom, "top": sp.top}, wll_t)
    _new_mesh(f"{SPREADER}{load.name}", m, M @ fit, coll, "spreader", hook_ob, load)


def _draw_unit(scene, load, held, coll, hook_ob) -> None:
    from ..core import gear_swell as SW
    m = SW.mesh(held.swell, held.unit)
    HK.piece(scene, f"{UNIT}{load.name}", [(lv, "steel", m) for lv in (HK.LH.NEAR, HK.LH.FAR)],
             [_mat("spreader")] * len(HK.LH.SLOTS), held.F, coll, hook_ob, load)


def _lugs(load, sp, side: str, fallback: tuple) -> list:
    """The shackle for each of a spreader's padeyes: an own item's measured hole and plate, else the drawn lug's."""
    n = len(getattr(sp, side))
    bores = list(getattr(sp, f"{side}_bore", None) or []) + [None] * n
    plates = list(getattr(sp, f"{side}_plate", None) or []) + [None] * n
    base = HK.lug_shackle(max(0.1, float(sp.wll or 5000.0) / 1000.0) * 0.6)
    out = []
    for k in range(n):
        pin, jaw, inside, bow = base
        if bores[k]:
            pin = 0.9 * float(bores[k])
            jaw, inside, bow = 1.6 * pin, 3.9 * pin, 0.85 * pin
        if plates[k]:
            jaw = max(jaw, 1.1 * float(plates[k]))
        out.append((pin, jaw, inside, bow))
    return out


def _draw_top_legs(scene, load, h, held, sp, M, coll, hook_ob, material, colour, word="top ") -> list:
    """The legs from the hook to a spreader's top padeyes, a shackle in each (all still against the hook)."""
    tops = [lg for lg in h.legs if lg.at_hook]
    return HK.draw(scene, load, held, [lg.bottom for lg in tops], _lugs(load, sp, "top", ()), [M[:3, 1]] * len(tops),
                   [lg.name for lg in tops], coll, hook_ob, hook_ob, lambda n: f"{SLING}{load.name} {word}{n[4:]}",
                   lambda n: f"{LUG_SHACKLE}{load.name} {n}", f"{LINK}{load.name}", material, colour)


def _new_mesh(name, m, M, coll, mat, parent, load):
    """One drawn piece (an ``lifting_shapes.Mesh``; ``M``: its frame → world as hung) parented to ``parent`` where it
    hangs now – rigid with the hook."""
    from . import gear_looks
    me = gear_looks.mesh(name, m, M, mat)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.parent = parent
    ob.matrix_parent_inverse = parent.matrix_world.inverted()
    ob[TAG] = load.name
    ob.hide_select = True
    gear_looks.two_levels(ob, bpy.context.scene, m)
    r = load.rig_objects.add()
    r.obj = ob
    return ob


def _draw_wrap_spreader(scene, crane, load, h, used, hook_ob) -> list:
    """Task 0655c: above slings round a part, the spreader (0607's own model when it has one, else G1's shape as the
    gear window draws it – ``lifting_wrap.spreader_pieces``), a top leg per top padeye and the master link, hung on the
    hook object (named as the lift points' rigging: ``FR spreader``, ``FR sling <load> top N``, ``FR master link``).
    Task 0813: the legs lie in the hook and end in a shackle at each top padeye."""
    from . import lifting_wrap as LW
    coll = crane.root.users_collection[0] if crane.root.users_collection else scene.collection
    pieces = LW.spreader_pieces(scene, load, used["wrap"])
    if not pieces:
        return []
    M = np.asarray(h.poses[0], float)                    # the load's rest frame → as hung
    own = _draw_own_model(load, h, used, coll, hook_ob, scene)
    S = np.asarray(h.poses[1], float) @ np.asarray(used["spreader_rest"], float)
    material, _size, colour = _top_legs(load, used["plan"])
    out = _draw_top_legs(scene, load, h, used["held"], used["spreader"], S, coll, hook_ob, material, colour,
                         "top leg ")
    for name, m, mat in pieces:
        if name == "Spreader" and not own:               # (its top legs and the link: above)
            out.append(_new_mesh(f"{SPREADER}{load.name}", m, M, coll, mat, hook_ob, load))
    return out


def library_item_named(name: str, kind: str | None = None):
    """The user's library item of this name made with Make lifting gear (the newest revision first), or None."""
    best = None
    for it in lifting.library():
        if getattr(it, "builtin", False) or getattr(it, "problems", None):
            continue
        d = it.data
        if str(d.get("name", "")) != name or not is_own_data(d) or (kind and d.get("kind") != kind):
            continue
        if best is None or int(d.get("revision", 1) or 1) > int(best.data.get("revision", 1) or 1):
            best = it
    return best


def newer_words(row) -> str:
    """"A newer <name> is in your library – Use the new one" for a project copy whose library item changed, else ''.
    Read only – a project never changes by itself."""
    from ..core import lifting_own as LO
    try:
        copy = json.loads(row.data) if row.data else None
    except ValueError:
        return ""
    if not isinstance(copy, dict):
        return ""
    held = copy.get("item") if isinstance(copy.get("item"), dict) else {}
    it = library_item_named(row.name, held.get("kind"))
    if it is None:
        return ""
    return LO.newer_in_library(copy, it.data) or ""


def use_newer(scene, name: str) -> str:
    """The project's copy of ``name`` replaced by the library's newer item and its model (the ``.glb`` beside it; the
    old model stays when it has none); ``revision`` + 1. Call it inside ONE operator with an undo step. Words of what
    happened; ValueError in words."""
    from ..core import lifting_own as LO
    from ..core import lifting_own_model as LM
    from . import idprops
    row = next((g for g in project_rows(scene) if g.name == name), None)
    if row is None:
        raise ValueError(f"'{name}' is not kept in this project.")
    if not newer_words(row):
        raise ValueError(f"The library holds no newer '{name}'.")
    try:
        held = json.loads(row.data).get("item") or {}
    except (ValueError, AttributeError):
        held = {}
    it = library_item_named(name, held.get("kind"))
    try:
        cp = LO.project_copy(it.data, library_path=it.path or it.folder)
    except LO.OwnError as exc:
        raise ValueError(str(exc)) from None
    glb = _library_glb(it.path or it.folder)
    model = None
    if glb:
        try:
            with open(glb, "rb") as f:
                model = LM.read_glb(f.read())
        except (OSError, ValueError):
            model = None
    if model is not None:
        me = row.mesh
        if me is None:
            from . import own_gear as OG
            me = bpy.data.meshes.new(OG.MESH_PREFIX + name)
            row.mesh = me
        P = np.asarray(model["points"], np.float32).reshape(-1, 3)
        T = np.asarray(model["triangles"], np.int32).reshape(-1, 3)
        me.clear_geometry()
        me.vertices.add(len(P))
        me.vertices.foreach_set("co", P.ravel())
        me.loops.add(T.size)
        me.loops.foreach_set("vertex_index", T.ravel())
        me.polygons.add(len(T))
        me.polygons.foreach_set("loop_start", np.arange(0, T.size, 3, dtype=np.int32))
        me.update()
        idprops.store_array(me, "fr_axes", np.asarray(model["axes"], float).ravel(), np.float64)
        idprops.store_array(me, "fr_axis_faces", np.asarray(model["axis_faces"]).ravel(), np.int32)
    row.data = json.dumps(cp, separators=(",", ":"))
    row.revision = max(int(row.revision) + 1, int(cp.get("revision", 1)))
    _COPY.clear()
    _MODEL.clear()
    _SET_GEAR.clear()
    lifting._READ.clear()
    return (f"'{name}' in this project is now the library's (revision {cp.get('revision', 1)}): hang the loads "
            "that use it on the hook again" + ("" if model is not None else " – its model stayed, the library has none"))


EXAMPLE_GEAR = "test_gear_yoke.step"          # invented yoke (task 0605's test gear): 1 top hole in use, 2 bottom lugs
EXAMPLE_WLL = 6.0                             # t, typed as from its plate (invented)
EXAMPLE_LOAD = 3.0                            # t, the box under it


def own_gear_example(scene, data_folder: str) -> tuple:
    """Task 0607 – shared by the PC check (and usable by a tour stop): the yoke read with Make lifting gear's door 1,
    its WLL typed, kept with Use once, picked as the Spreader of a 3 t box load whose lift points stand under its lugs,
    an AT-40 set up beside it and the load hung on its hook. Returns (load, crane, hang); ValueError in words."""
    import os
    from ..core import lifting_own as LO
    from . import own_gear as OG
    OG.reset()
    OG.S["scene"] = scene.name
    err = OG.read_file_now(os.path.join(data_folder, EXAMPLE_GEAR))
    if err:
        raise ValueError(f"Make lifting gear did not read the yoke: {err}")
    OG.F().wll = EXAMPLE_WLL
    OG.sync_fields()
    red = [c.words for c in OG.checks() if c.level == LO.RED]
    if red:
        raise ValueError("Make lifting gear refuses the yoke: " + " ".join(red))
    OG.use_once(scene)
    name = OG.S["item"].name
    ref = LO.project_ref(name)
    bottom = [np.asarray(b, float) for b in project_data(ref, scene)["rigging"]["bottom"]]
    xs = [b[0] for b in bottom]
    ld = lifting.new_box(scene, (max(xs) - min(xs) + 1.0, 1.0, 1.0), EXAMPLE_LOAD, location=(6.0, 0.0, 0.0),
                         name="Box under the yoke")
    lifting._update()
    for b in bottom:
        add_point(scene, ld, ld.box, (6.0 + b[0], b[1], 1.0))
    ld.leg_length, ld.top_length = 2.0, 3.0
    ld.spreader = ref
    c = lifting.place(bpy.context, os.path.join(data_folder, "lifting", "AT-40"), (1.0, 7.6, 0.0), math.pi)
    lifting.apply_pose(scene, c, "Set up")
    p = lifting.above_load(scene, ld)
    p[2] += 9.0
    a = lifting.hook_to(scene, c, p, ld)
    if not a.ok:
        raise ValueError(f"the hook does not reach over the box: {a.reason}")
    h = hang(scene, c, ld)
    return ld, c, h


def own_drawn(load, scene=None):
    """(the object the own item's model is drawn as, its ref) when the load hangs from own gear drawn with its model,
    else (None, '') – the drawn object holds exactly the model's triangles (the boxes hold others)."""
    own = own_of(load, scene)
    got = model_of(own["ref"], scene, own["data"]) if own is not None else None
    if got is None:
        return None, ""
    for r in load.rig_objects:
        ob = r.obj
        if ob is not None and ob.name.startswith(SPREADER) and ob.type == "MESH" and len(ob.data.polygons) == len(got[1]):
            return ob, own["ref"]
    return None, ""


DRAW_TIME: dict = {}           # task 0607: seconds the last own model took to draw (the PC check's metric)


def _draw_own_model(load, h, used, coll, hook_ob, scene=None) -> bool:
    """Task 0607: an own item hangs with its own model (the project copy's mesh or its library ``.glb``) where the
    boxes would be – its frame is the frame of its padeyes, so they come under the legs. False: no model (boxes)."""
    import time
    t0 = time.perf_counter()
    own = own_of(load, scene)
    if own is None:
        return False
    got = model_of(own["ref"], scene, own["data"])
    if got is None:
        return False
    P, T = got
    M = np.asarray(h.poses[1], float) @ np.asarray(used["spreader_rest"], float)
    W = (P.astype(float) @ M[:3, :3].T + M[:3, 3]).astype(np.float32)
    name = f"{SPREADER}{load.name}"
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(W))
    me.vertices.foreach_set("co", W.ravel())
    me.loops.add(T.size)
    me.loops.foreach_set("vertex_index", T.ravel().astype(np.int32))
    me.polygons.add(len(T))
    me.polygons.foreach_set("loop_start", np.arange(0, T.size, 3, dtype=np.int32))
    me.update()
    try:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(30.0))
    except (AttributeError, RuntimeError, TypeError):
        pass
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    mat = _mat("spreader")
    if mat is not None:
        me.materials.append(mat)
    ob.parent = hook_ob
    ob.matrix_parent_inverse = hook_ob.matrix_world.inverted()
    ob[TAG] = load.name
    ob.hide_select = True
    r = load.rig_objects.add()
    r.obj = ob
    DRAW_TIME["seconds"] = time.perf_counter() - t0
    return True


# ---------------------------------------------------------------------------------------------------------------------
# model update, checks

def after_model_update(scene, by_uid) -> None:
    """The load's parts are new objects: the lift points go to them, the hang's constraints are put on them again."""
    kept = {o.as_pointer() for o in by_uid.values() if o is not None}   # task 0345: objects the update kept
    for ld in lifting.plan(scene).loads:
        for p in ld.points:
            ob = p.obj
            if ob is None or ob.as_pointer() in kept:
                continue
            uid = ob.get(build.PROP_UID)
            new = by_uid.get(uid) if uid is not None else None
            if new is not None and new != ob:
                p.obj = new
        if ld.rig_state != "NONE" and ld.hang is not None:
            _attach(ld)


def check_hang(scene, crane=None, load=None, rel: float = 0.01) -> str:
    """The first load as hung: its CoG straight under the hook, each leg's force against the hand formulas (C2: in-plane
    statics, C3 rule), the load following the hook. Raises ValueError; returns a one-line summary."""
    L = lifting.plan(scene)
    load = load or (L.loads[0] if L.loads else None)
    if load is None or load.rig_state != "HUNG":
        raise ValueError("no load on the hook")
    crane = crane or next((c for c in L.cranes if c.name == load.hung_on), None)
    if crane is None:
        raise ValueError("the crane the load hangs on is gone")
    lifting._update()
    F = lifting._hook_frame_world(scene, crane)
    hook = F[:3, 3]
    cog = lifting.cog_world(load)
    has_sp = spreader_of(load) is not None
    tol = 0.005 if not has_sp else 0.05           # with a spreader: the CoG of load + spreader is under it
    if result(load).get("how") == "horns":        # task 0813: two horns share it: an odd CoG lies between them
        tol = 0.25
    if np.linalg.norm((cog - hook)[:2]) > tol:
        raise ValueError(f"the CoG is {np.linalg.norm((cog - hook)[:2]) * 1000:.0f} mm beside the hook")
    r = result(load)
    if r.get("wraps"):                  # task 0604e: the legs' bottoms are the slings' choke / tangent points
        M = rest_matrix(load)
        pts = [(M @ np.r_[np.asarray(lg["bottom_rest"], float), 1.0])[:3] for lg in r["legs"]]
    else:
        pts = [pin_world(load, p) for p in load.points]
    m = r["mass"]
    hook_legs = [lg for lg in r["legs"] if lg["at_hook"]]
    if not has_sp and len(pts) == len(hook_legs):   # task 0813: each leg begins at its own link or horn: seen from there
        pts = [p + hook - (F @ np.r_[lg.get("top", [0.0, 0.0, 0.0]), 1.0])[:3] for p, lg in zip(pts, hook_legs)]
    if not has_sp and len(hook_legs) == 2:
        ref = core.two_leg(m, pts[0], pts[1], hook).details["force"]
    elif not has_sp and len(hook_legs) in (3, 4) and not r.get("wraps"):
        ref = core.multi_leg(m, pts, hook, mode=MODES[load.leg_mode]).details["force"]
        got = [lg["planned"] for lg in hook_legs]
        ref = list(ref)
        if any(abs(a - b) > rel * max(b, 1.0) for a, b in zip(got, ref)):
            raise ValueError("the planned leg forces are not the C3 rule's")
        ref = None
    else:
        ref = None
    if ref is not None:
        got = [lg["force"] for lg in hook_legs]
        if any(abs(a - b) > rel * max(b, 1.0) for a, b in zip(got, ref)):
            raise ValueError("the leg forces are not the hand formula's: "
                             + ", ".join(f"{core.tonnes(a / core.G):.3f} t vs {core.tonnes(b / core.G):.3f} t"
                                         for a, b in zip(got, ref)))
    up = sum(lg["force"] for lg in r["legs"] if lg["taut"] and lg["at_hook"])
    if up < m * core.G * (1 - rel):
        raise ValueError("the legs at the hook carry less than the load")
    # it follows the hook: lower it 0.5 m and look again (the hook without rope, task 0833e: the boom moves it)
    from . import lifting_hook_choice
    rig = lifting.rig_of(crane)
    fixed = lifting_hook_choice.in_use(crane)
    name = rig.role["luff" if fixed else "hoist"]
    was = float(lifting.values(scene, crane).get(name, 0.0))
    before = lifting.hook_world(scene, crane)
    hi = rig.solve_range(name)[1] if fixed else 0.0
    try:
        lifting.set_values(scene, crane, {name: was + ((1.0 if was + 1.0 <= hi else -1.0) if fixed else 500.0)})
        lifting._update()
        moved = lifting.cog_world(load) - cog
        want = lifting.hook_world(scene, crane) - before if fixed else np.array([0, 0, -0.5])
    finally:
        lifting.set_values(scene, crane, {name: was})
        lifting._update()
    if np.linalg.norm(moved - want) > 0.002 or np.linalg.norm(want) < 0.01:
        raise ValueError(f"the load did not follow the hook ({moved})")
    forces = ", ".join(f"{lg['name']} {core.tonnes(lg['force'] / core.G):.2f} t at {lg['angle']:.0f}°"
                       for lg in r["legs"])
    return f"{load.name} on {crane.name}: tilt {r['tilt']:.1f}°, legs {forces}"


def web_objects(scene) -> list:
    """Task 0735, for the web 3D page (``web3d.hooks``): every piece of rigging drawn on a hook – shackles, slings,
    links, spreader, own gear, slings round a part. All of it is stiff: a piece rides on the hook, the hang or its part."""
    return [ob for ob in scene.objects if ob.get(TAG) and ob.type == "MESH"]


WEB_PARTS = web_objects
