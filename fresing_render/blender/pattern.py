"""Copies in a pattern (task 0798): a row, grid, circle or line of copies of one original (core/pattern.py: the places).

Two kinds of copy:

* a **light copy** is ONE empty that shows the original once more (Blender's collection instance): no parts, no joints.
  The original's drawable objects are also in a collection of the pattern that is NOT in the scene (``SOURCE`` – its name
  sorts last, so ``users_collection[0]`` of a part stays the model's own); each empty instances it. So it always shows
  the original's looks, pose and what is hidden, moves with its joints, and costs next to nothing.
* a **working copy** is a copy as Paste makes it (``copy.paste(places=)``): own parts, joints, cylinders …

``scene.fresing.patterns`` keeps each pattern's settings and, per place, what stands there (``FRPatternCopy``: LIGHT /
WORKING / OUT = left out). What is kept per copy is ``place`` = the matrix it was given (the original's rest place moved
to its slot): on a change a working copy moves from the old one to the new one, so a move by hand on top of it stays.

``rest_world`` – where the original stands at rest (its model root and the CAD places under it, no joints, no vessel
motion): the pattern goes with it when the original is moved (``_on_update``), never while it only moves by its joints.

``sync`` puts right what other functions changed (a logo added to the original, a copy or the original removed). It runs at
the end of every ``fresing.*`` operator – before that operator's undo step (CLAUDE.md 8: nothing new after the step) –,
so one step takes both back. The live handler only moves empties and never makes anything.
"""

from __future__ import annotations

import hashlib
import json
import math
import uuid

import bpy
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core import pattern as core
from ..core.words import plural
from . import build, logic, tree_maps

TAG = "fr_pattern"                  # on a light copy (an empty): the key of its pattern
SLOT = "fr_pattern_slot"            # on a light copy: its place in the pattern
SOURCE = "◇ FR pattern "            # + key: the collection a light copy shows (not in the scene)
FOLDER = "Light copies"             # the collection in the scene that holds the light copies
LIGHT, WORKING, OUT = "LIGHT", "WORKING", "OUT"
SETTINGS = tuple(core.DEFAULTS)     # the settings a pattern and the window share (names of the properties)
DRAWN = ("MESH", "CURVE", "SURFACE", "FONT", "META", "CURVES", "POINTCLOUD", "VOLUME", "GREASEPENCIL")
NOTE = [""]                         # the last message (tests)
_BUSY = [0]                         # this module is changing things itself: the live handler waits
CLASH_WORDS = "Light copies are not checked: they have no parts of their own"


# ---------------------------------------------------------------------------
# the original
# ---------------------------------------------------------------------------

def name_of(ob) -> str:
    return str(ob.get(build.PROP_NAME) or ob.name) if ob is not None else ""


def alive(scene, ob) -> bool:
    try:
        return ob is not None and scene.objects.get(ob.name) is ob
    except ReferenceError:
        return False


def source_of(context, name: str = ""):
    """The one thing a pattern copies: ``name``, else what is selected (a model, sub-assembly or part)."""
    from . import place
    scene = context.scene
    if name:
        ob = bpy.data.objects.get(name)
        return ob if alive(scene, ob) and ob.get(build.PROP_KIND) in build.MODEL_KINDS else None
    return place.target(context)


def rest_world(ob) -> Matrix:
    """Where ``ob`` stands at rest: the model root's place and the CAD places down to it."""
    chain = []
    x = ob
    while x is not None and not x.get(build.PROP_ROOT):
        up = build.logical_parent(x)
        if up is None:
            break
        chain.append(x)
        x = up
    M = x.matrix_basis.copy() if x is not None else Matrix.Identity(4)
    for y in reversed(chain):
        M = M @ build.cad_basis(y)
    return M


def shown_objects(scene, src) -> list:
    """What a light copy shows of the original: its parts and what hangs on them (logos, welds, screens, a rope)."""
    tree = logic.cached_tree(scene)
    inside = tree.members(src)
    names = {o.name for o in inside}
    out, seen = [], set()
    with tree_maps.operation():
        todo = list(inside)
        while todo:
            o = todo.pop()
            if o.name in seen:
                continue
            seen.add(o.name)
            if o.type in DRAWN and o.get(build.PROP_KIND) not in build.JOINT_KINDS and not o.get(TAG):
                out.append(o)
            for c in tree_maps.children(o):
                if c.name not in seen and (c.name in names or (c.get(build.PROP_KIND) not in build.MODEL_KINDS
                                                               and c.get(build.PROP_KIND) not in build.JOINT_KINDS)):
                    todo.append(c)
    s = scene.fresing                       # hoses drawn in the app lie beside the tree: both ends in the original
    for it in s.flex:
        if getattr(it, "drawn", False) and it.part is not None and it.part.name not in seen \
                and it.a_part is not None and it.b_part is not None \
                and it.a_part.name in names and it.b_part.name in names:
            out.append(it.part)
    return out


def box(scene, src) -> tuple:
    """(foot: the middle of the box at its lowest point, size) of the original as it stands now (world)."""
    from . import place
    lo, hi = place.bounds(scene, src)
    return (Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)), hi - lo)


def counts(scene, src) -> dict:
    """What ONE copy of each kind adds: {"objects", "parts", "joints", "left": [...], "why": why no working copy}."""
    from . import copy
    p = copy.plan(scene, [src])
    if not p["copies"]:
        return {"objects": len(logic.cached_tree(scene).members(src)), "parts": 0, "joints": 0, "left": [],
                "why": "; ".join(p["left"]) or "It cannot be copied"}
    one = p["copies"][0]
    n = len(one["_obs"]) + (0 if one["whole"] else 1) + 2 * p["joints"]
    return {"objects": n, "parts": p["parts"], "joints": p["joints"] + p["cylinders"] + p["mechanisms"],
            "left": list(dict.fromkeys(p["left"])), "why": ""}


def proposed(count: dict, n: int) -> str:
    """The kind to start with: light when working copies would add more than a few thousand objects, or cannot be."""
    return LIGHT if count.get("why") or count["objects"] * n > core.LIGHT_FROM else WORKING


# ---------------------------------------------------------------------------
# the settings
# ---------------------------------------------------------------------------

def line_points(text: str) -> tuple:
    try:
        return tuple(tuple(float(v) for v in p) for p in json.loads(text or "[]"))
    except (ValueError, TypeError):
        return ()


def settings_of(holder) -> dict:
    """The settings of a pattern, of the window's values or of a plain dict, for ``core.pattern``."""
    get = holder.get if isinstance(holder, dict) else (lambda k, d=None: getattr(holder, k, d))
    out = {k: get(k, core.DEFAULTS[k]) for k in SETTINGS}
    if isinstance(out["line"], str):
        out["line"] = line_points(out["line"])
    return out


def write_settings(holder, settings: dict) -> None:
    for k in SETTINGS:
        if k in settings:
            v = settings[k]
            setattr(holder, k, json.dumps([[round(float(c), 6) for c in p] for p in v]) if k == "line"
                    and not isinstance(v, str) else v)


def places_of(scene, settings: dict, foot, size, on_ground: bool) -> list:
    """The slots, each at the floor's height with ``on_ground`` (a line has its own heights otherwise)."""
    out = core.slots(settings, foot, size)
    if on_ground:
        from . import place
        z = place.floor_z(scene)
        out = [core.Slot(s.key, (s.pos[0], s.pos[1], z), s.turn) for s in out]
    return out


# ---------------------------------------------------------------------------
# finding
# ---------------------------------------------------------------------------

def patterns(scene):
    s = getattr(scene, "fresing", None)
    return s.patterns if s is not None else ()


def find(scene, key: str):
    return next((p for p in patterns(scene) if p.key == key), None) if key else None


def of_copy(scene, ob) -> tuple:
    """(pattern, its copy) an object belongs to – a light copy, or a working copy's model or one of its parts."""
    if ob is None or not len(patterns(scene)):
        return None, None
    root = ob if ob.get(TAG) else build.model_root_of(ob)
    if root is None:
        return None, None
    for p in patterns(scene):
        for c in p.copies:
            if c.ob is not None and c.ob == root:
                return p, c
    return None, None


def of_source(scene, ob) -> list:
    """The patterns whose original is ``ob`` or something above it."""
    out = []
    for p in patterns(scene):
        x = ob
        while x is not None:
            if p.source is not None and x == p.source:
                out.append(p)
                break
            x = build.logical_parent(x)
    return out


def tally(p) -> dict:
    out = {LIGHT: 0, WORKING: 0, OUT: 0}
    for c in p.copies:
        out[c.kind] += 1
    return out


def words(p) -> str:
    t = tally(p)
    bits = [plural(t[WORKING], "working copy", "working copies")] if t[WORKING] else []
    bits += [plural(t[LIGHT], "light copy", "light copies")] if t[LIGHT] else []
    return ", ".join(bits) or "no copies"


def left_out_line(scene, where: str) -> str:
    """The words for a place that cannot take the light copies along ("" when none are shown): "Not in <where>: …"."""
    n = sum(1 for o in light_objects(scene) if o.visible_get())
    if not n:
        return ""
    return (f"Not in {where}: {plural(n, 'light copy', 'light copies')} of a pattern. Make them working copies "
            "(2 Structure > Patterns) to have them there")


def light_objects(scene) -> list:
    return [c.ob for p in patterns(scene) for c in p.copies if c.kind == LIGHT and alive(scene, c.ob)]


def has_light(scene) -> bool:
    return any(c.kind == LIGHT for p in patterns(scene) for c in p.copies)


def light_boxes(scene) -> list:
    """[(lowest, highest corner)] of every light copy in the world (cameras, the model's size)."""
    from . import place
    out = []
    for p in patterns(scene):
        if p.source is None or not any(c.kind == LIGHT for c in p.copies):
            continue
        lo, hi = place.bounds(scene, p.source)
        pts = [Vector((x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        for c in p.copies:
            if c.kind != LIGHT or not alive(scene, c.ob) or not c.ob.visible_get():
                continue
            D = shift(c.ob)
            q = [D @ v for v in pts]
            out.append((Vector([min(v[k] for v in q) for k in range(3)]), Vector([max(v[k] for v in q)
                                                                                  for k in range(3)])))
    return out


def shift(ob) -> Matrix:
    """The world matrix a light copy moves the original by."""
    coll = ob.instance_collection
    off = coll.instance_offset if coll is not None else Vector()
    return ob.matrix_basis @ Matrix.Translation(-Vector(off))


def copy_hit(scene, ob, matrix):
    """The light copy a ray met when ``scene.ray_cast`` answers with the original's part at another place (None: the
    part itself, or another kind of instance)."""
    if ob is None or not has_light(scene):
        return None
    ob = getattr(ob, "original", ob)
    M = Matrix(matrix)
    own = ob.matrix_world
    best = None
    for p in patterns(scene):
        if p.coll is None or ob.name not in p.coll.objects:
            continue
        for c in p.copies:
            if c.kind != LIGHT or c.ob is None:
                continue
            got = shift(c.ob) @ own
            off = max(abs(got[r][k] - M[r][k]) for r in range(3) for k in range(4))
            if best is None or off < best[0]:
                best = (off, c.ob)
    if best is None:
        return None
    here = max(abs(own[r][k] - M[r][k]) for r in range(3) for k in range(4))
    return best[1] if best[0] < here else None


def cast(scene, depsgraph, origin, direction, **kw):
    """``scene.ray_cast`` whose answer names the light copy itself (an empty: no part) when the ray met one."""
    from . import hover                                             # (task 0840b: through the foam of what floats)
    res = hover.through_wet(lambda o: scene.ray_cast(depsgraph, o, direction, **kw), origin, direction)
    if res[0] and res[4] is not None and len(patterns(scene)):
        got = copy_hit(scene, res[4], res[5])
        if got is not None:
            return (res[0], res[1], res[2], res[3], got, res[5])
    return res


# ---------------------------------------------------------------------------
# the work done on a working copy
# ---------------------------------------------------------------------------

def fingerprints(scene, roots) -> dict:
    """{root's name: what a user can have changed on it, as two short texts "parts|set-up"} – in one pass over the
    set-up's lists. Parts: looks, hidden, places, logos; set-up: joint values, labels, animation steps."""
    out: dict = {}
    roots = [r for r in roots if r is not None]
    if not roots:
        return {}
    tree = logic.cached_tree(scene)
    of: dict = {}
    for r in roots:
        for o in tree.members(r):
            of[o.name] = r.name
    data: dict = {r.name: [] for r in roots}
    more: dict = {r.name: [] for r in roots}
    for r in roots:
        for o in tree.members(r):
            if o.get(build.PROP_ROOT):
                continue
            b = o.matrix_basis
            top = o is r or r.get("fr_copy_frozen") and build.logical_parent(o) is r
            looks = [m.name for m in (sl.material for sl in o.material_slots) if m is not None] if o.type == "MESH" \
                else []
            data[r.name].append((build.unscoped(str(o.get(build.PROP_UID, ""))), looks, bool(o.get("fr_hidden")),
                                 0 if top else [round(v, 5) + 0.0 for v in build.cad_basis(o).translation],
                                 len(getattr(o, "fresing_decals", ())),
                                 [round(v, 5) + 0.0 for v in b.translation] if o.get(build.PROP_KIND) == "assembly"
                                 and not top else 0))
    s = scene.fresing
    from . import joints
    jn: dict = {}
    for j in s.joints:
        if not joints.is_valid(j):
            continue
        owner = next((of[m.name] for m in joints.members(j) if m.name in of), None)
        if owner is None and j.frame is not None and j.frame.parent is not None:
            owner = of.get(j.frame.parent.name)
        if owner:
            jn[j.name] = owner
            more[owner].append(("j", round(joints.get_value(j), 5), j.kind, bool(j.follows)))
    for c in s.callouts:
        if c.part is not None and c.part.name in of:
            more[of[c.part.name]].append(("label", c.text))
    for a in s.animations:
        for b in a.blocks:
            if b.joint in jn:
                more[jn[b.joint]].append(("step", a.name, b.kind))
    for k in data:
        out[k] = "|".join(hashlib.sha1(repr(sorted(map(repr, v))).encode()).hexdigest()[:12]
                          for v in (data[k], more[k]))
    return out


def worked_on(scene, p, copies=None) -> list:
    """The working copies of ``p`` (or of its ``copies``) with work of their own: a joint value, label or step that was
    not there when the pattern made them, or parts that are neither as made nor as the original's are now (a group's
    new look or a model update changes both alike: no work on the copy)."""
    todo = [c for c in (p.copies if copies is None else copies) if c.kind == WORKING and alive(scene, c.ob)]
    if not todo:
        return []
    src = p.source if alive(scene, p.source) else None
    now = fingerprints(scene, [c.ob for c in todo] + ([src] if src is not None else []))
    same = now[src.name].split("|")[0] if src is not None else None
    out = []
    for c in todo:
        if not c.work or c.ob.name not in now:
            continue
        (parts, more), (parts_was, more_was) = now[c.ob.name].split("|"), c.work.split("|")
        if more != more_was or parts not in (parts_was, same):
            out.append(c)
    return out


# ---------------------------------------------------------------------------
# light copies
# ---------------------------------------------------------------------------

def _source_collection(p):
    if p.coll is None:
        p.coll = bpy.data.collections.new(SOURCE + p.key)
    return p.coll


def _fill(scene, p) -> bool:
    """The pattern's collection holds exactly what the original shows. True when something changed."""
    coll = _source_collection(p)
    want = {o.name: o for o in shown_objects(scene, p.source)}
    have = set(coll.objects.keys())
    if have == set(want):
        return False
    for n in have - set(want):
        coll.objects.unlink(coll.objects[n])
    for n, o in want.items():
        if n not in have:
            coll.objects.link(o)
    return True


def _folder(scene):
    coll = next((c for c in scene.collection.children if c.name.startswith(FOLDER)), None)
    if coll is None:
        coll = bpy.data.collections.new(FOLDER)
        scene.collection.children.link(coll)
    return coll


def _new_light(scene, p, key: str, folder) -> bpy.types.Object:
    ob = bpy.data.objects.new(f"{name_of(p.source)} (light copy {key})", None)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = 0.05
    ob.instance_type = "COLLECTION"
    ob.instance_collection = p.coll
    ob[TAG], ob[SLOT] = p.key, key
    ob.lock_location = ob.lock_rotation = ob.lock_scale = (True,) * 3
    folder.objects.link(ob)
    return ob


def _foot(p) -> Vector:
    """The original's foot where it stands now."""
    return rest_world(p.source) @ Vector(p.foot)


def _matrices(scene, p) -> tuple:
    """({slot key: the world matrix T that brings the original there}, the foot, the original's rest place)."""
    foot = _foot(p)
    got = places_of(scene, settings_of(p), foot, tuple(p.size), p.on_ground)
    return {s.key: Matrix(core.matrix(s, foot)) for s in got}, foot, rest_world(p.source)


def _lay_light(p, mats: dict, foot, R: Matrix) -> None:
    if p.coll is not None and (Vector(p.coll.instance_offset) - foot).length > 1e-7:
        p.coll.instance_offset = foot
    off = Vector(p.coll.instance_offset) if p.coll is not None else foot
    for c in p.copies:
        if c.kind == LIGHT and c.ob is not None and c.key in mats:
            c.ob.matrix_basis = mats[c.key] @ Matrix.Translation(off)
            _keep(c, mats[c.key] @ R)


def _keep(c, M: Matrix) -> None:
    c.place = [v for row in M for v in row]


def _kept(c) -> Matrix:
    v = list(c.place)
    return Matrix([v[k:k + 4] for k in range(0, 16, 4)])


# ---------------------------------------------------------------------------
# making and changing
# ---------------------------------------------------------------------------

def problem(scene, src, settings: dict, kind: str, size, count: dict | None = None) -> str:
    """Why it cannot be made ('' = it can)."""
    why = core.problem(settings, tuple(size))
    if why:
        return why
    if kind == WORKING:
        count = counts(scene, src) if count is None else count
        if count["why"]:
            return f"No working copies: {count['why']}. Light copies can be made"
    p, c = of_copy(scene, src)
    if c is not None and kind == LIGHT and src.get(TAG):
        return "This is a light copy itself: pick its original"
    return ""


def make(scene, src, settings: dict, kind: str, out=(), on_ground: bool = False):
    """A new pattern of ``src``. ``out``: slot keys left out. Returns the pattern; raises RuntimeError in plain words."""
    from . import place, vessel_motion
    _BUSY[0] += 1
    try:
        built = place._take_build_off(scene)
        with vessel_motion.at_rest(scene):
            foot, size = box(scene, src)
        why = problem(scene, src, settings, kind, size)
        if why:
            raise RuntimeError(why)
        p = scene.fresing.patterns.add()
        p.key = uuid.uuid4().hex[:8]
        p.name = f"{name_of(src)} – {LAYOUT_WORDS[settings_of(settings)['layout']]}"
        p.source, p.uid = src, str(src.get(build.PROP_UID, ""))
        p.foot, p.size = rest_world(src).inverted() @ foot, size
        write_settings(p, settings)
        p.kind, p.on_ground = kind, on_ground
        key = p.key
        try:
            _relay(scene, p, {}, set(out))
        except Exception:
            p = find(scene, key)
            _drop(scene, p, [c.ob for c in p.copies if c.ob is not None])
            raise
        scene.fresing.pattern_index = len(scene.fresing.patterns) - 1
        if built:
            NOTE[0] = "The built animation was taken off: Build again"
        return find(scene, key)
    finally:
        _BUSY[0] -= 1


LAYOUT_WORDS = {"ROW": "row", "GRID": "grid", "CIRCLE": "circle", "LINE": "along a line"}


def losing(scene, p, settings: dict, on_ground: bool | None = None, out=None) -> list:
    """The copies (``FRPatternCopy``) that a change to ``settings`` takes away."""
    new = [s.key for s in core.slots(settings, _foot(p), tuple(p.size))]
    m = core.matched([c.key for c in p.copies], new, core.same_layout(settings, settings_of(p)))
    out = set(out or ())
    return [c for c in p.copies if c.kind != OUT and (c.key not in m or m[c.key] in out)]


def change(scene, p, settings: dict, kind: str | None = None, out=None, on_ground: bool | None = None,
           remove_worked: bool = False, measure: bool = True):
    """The pattern with other settings: copies whose place is still there move to it, new places get a new copy (of
    ``kind``), places that are gone lose theirs – one with work on it only with ``remove_worked`` (else RuntimeError)."""
    from . import place, vessel_motion
    _BUSY[0] += 1
    key = p.key
    try:
        if not alive(scene, p.source):
            raise RuntimeError("The original of this pattern is not there any more")
        size = tuple(p.size)
        foot = None
        if measure:                        # the original may have grown (a model update) since
            with vessel_motion.at_rest(scene):
                foot, size = box(scene, p.source)
        kind = p.kind if kind is None else kind
        why = problem(scene, p.source, settings, kind, size)
        if why:
            raise RuntimeError(why)
        worked = {c.key for c in worked_on(scene, p, losing(scene, p, settings, out=out))}
        if worked and not remove_worked:
            raise RuntimeError(f"{plural(len(worked), 'working copy', 'working copies')} with your own work on "
                               f"{'it' if len(worked) == 1 else 'them'} would go: tick that they may go, or keep the number")
        place._take_build_off(scene)
        p = find(scene, key)
        old = settings_of(p)
        if foot is not None:
            p.foot, p.size = rest_world(p.source).inverted() @ foot, size
        write_settings(p, settings)
        if on_ground is not None:
            p.on_ground = on_ground
        p.kind = kind
        new = [s.key for s in core.slots(settings_of(p), _foot(p), tuple(p.size))]
        keep = core.matched([c.key for c in p.copies], new, core.same_layout(old, settings_of(p)))
        _relay(scene, p, keep, set(out) if out is not None else {keep[c.key] for c in p.copies
                                                                if c.kind == OUT and c.key in keep})
        return find(scene, key)
    finally:
        _BUSY[0] -= 1


def _relay(scene, p, keep: dict, out: set) -> None:
    """Everything of a pattern on its place: ``keep`` = {old slot key: new one} of the copies that stay."""
    from . import copy, place
    key = p.key
    mats, foot, R = _matrices(scene, p)
    gone = [c.ob for c in p.copies if c.ob is not None and (c.key not in keep or keep[c.key] in out)]
    rows = {keep[c.key]: {"kind": c.kind, "ob": c.ob, "uid": c.uid, "place": list(c.place), "work": c.work}
            for c in p.copies if c.key in keep and keep[c.key] not in out and c.kind != OUT}
    if gone:
        _remove_objects(scene, gone)
        p = find(scene, key)
    p.copies.clear()
    if p.kind == LIGHT or any(r["kind"] == LIGHT for r in rows.values()):
        _source_collection(p)
        _fill(scene, p)
        p.coll.instance_offset = foot
    folder = None
    moved, fresh = [], []
    for k in mats:
        c = p.copies.add()
        c.key = k
        if k in out:
            c.kind = OUT
            continue
        r = rows.get(k)
        if r is not None and alive(scene, r["ob"]):
            c.kind, c.ob, c.uid, c.work = r["kind"], r["ob"], r["uid"], r["work"]
            if c.kind == WORKING:           # from where it was given to where it goes: a move by hand on top stays
                c.place = r["place"]
                was = _kept(c)
                now = mats[k] @ R
                if max(abs(was[i][j] - now[i][j]) for i in range(3) for j in range(4)) > 1e-6:
                    ob = c.ob
                    ob.matrix_basis = now @ was.inverted() @ ob.matrix_basis
                    build.set_mat(ob, build.PROP_REST_BASIS, now @ was.inverted() @ build.rest_basis(ob))
                    moved.append(ob)
                _keep(c, now)
        elif p.kind == LIGHT:
            folder = _folder(scene) if folder is None else folder
            c.kind = LIGHT
            c.ob = _new_light(scene, p, k, folder)
        else:
            c.kind = WORKING
            fresh.append(k)
    _lay_light(p, mats, foot, R)
    p.rest = [v for row in R for v in row]
    if fresh:
        got = copy.paste(scene, [p.source], places=[mats[k] for k in fresh])
        if len(got["roots"]) != len(fresh):
            raise RuntimeError("; ".join(got["left"]) or "nothing was copied")
        p = find(scene, key)
        by = {c.key: c for c in p.copies}
        tops = [bpy.data.objects[n] for n in got["roots"]]
        prints = fingerprints(scene, tops)
        for k, top in zip(fresh, tops):
            c = by[k]
            c.ob, c.uid = top, str(top.get(build.PROP_UID, ""))
            _keep(c, mats[k] @ R)
            c.work = prints.get(top.name, "")
        NOTE[0] = " ".join(copy.summary(got, short=True))
    if not any(c.kind == LIGHT for c in p.copies):
        _forget_collection(p)
    if moved:
        place._after(scene)
    _changed(scene)


def _remove_objects(scene, objs) -> None:
    """Copies go: light ones just their empty, working ones as Remove takes a model."""
    from . import remove
    light = [o for o in objs if o.get(TAG)]
    whole = [o for o in objs if not o.get(TAG)]
    if light:
        bpy.data.batch_remove(light)
    if whole:
        remove.remove(scene, whole)
    folder = next((c for c in scene.collection.children if c.name.startswith(FOLDER)), None)
    if folder is not None and not len(folder.objects) and not len(folder.children):
        bpy.data.collections.remove(folder)


def _forget_collection(p) -> None:
    if p.coll is not None:
        coll = p.coll
        p.coll = None
        bpy.data.collections.remove(coll)


def _drop(scene, p, gone) -> None:
    key = p.key
    if gone:
        _remove_objects(scene, [o for o in gone if alive(scene, o)])
        p = find(scene, key)
    _forget_collection(p)
    i = next(i for i, x in enumerate(scene.fresing.patterns) if x.key == key)
    scene.fresing.patterns.remove(i)
    scene.fresing.pattern_index = max(0, min(scene.fresing.pattern_index, len(scene.fresing.patterns) - 1))
    _changed(scene)


def remove_pattern(scene, p, keep_working: bool = False) -> None:
    """The pattern and its copies go; ``keep_working``: the working copies stay as models of their own."""
    from . import place
    _BUSY[0] += 1
    try:
        key = p.key
        place._take_build_off(scene)
        p = find(scene, key)
        _drop(scene, p, [c.ob for c in p.copies if c.ob is not None and not (keep_working and c.kind == WORKING)])
    finally:
        _BUSY[0] -= 1


def leave_out(scene, p, keys, remove_worked: bool = False) -> None:
    """These places stay empty (their copies go)."""
    out = {c.key for c in p.copies if c.kind == OUT} | set(keys)
    change(scene, p, settings_of(p), out=out, remove_worked=remove_worked, measure=False)


def put_back(scene, p) -> int:
    """The places left out get a copy again."""
    n = tally(p)[OUT]
    change(scene, p, settings_of(p), out=set(), measure=False)
    return n


def make_working(scene, p, keys) -> int:
    """Light copies become working copies, each where it stands (still in the pattern)."""
    from . import copy, place
    _BUSY[0] += 1
    try:
        key = p.key
        todo = [c for c in p.copies if c.kind == LIGHT and c.key in set(keys)]
        if not todo:
            return 0
        why = counts(scene, p.source)["why"]
        if why:
            raise RuntimeError(f"No working copy: {why}")
        place._take_build_off(scene)
        p = find(scene, key)
        mats, _foot_now, R = _matrices(scene, p)
        slots = [c.key for c in p.copies if c.kind == LIGHT and c.key in set(keys) and c.key in mats]
        got = copy.paste(scene, [p.source], places=[mats[k] for k in slots])
        if len(got["roots"]) != len(slots):
            raise RuntimeError("; ".join(got["left"]) or "nothing was copied")
        p = find(scene, key)
        tops = [bpy.data.objects[n] for n in got["roots"]]
        prints = fingerprints(scene, tops)
        old = []
        for c in p.copies:
            if c.key in slots:
                top = tops[slots.index(c.key)]
                old.append(c.ob)
                c.kind, c.ob, c.uid = WORKING, top, str(top.get(build.PROP_UID, ""))
                _keep(c, mats[c.key] @ R)
                c.work = prints.get(top.name, "")
        _remove_objects(scene, [o for o in old if o is not None])
        p = find(scene, key)
        if not any(c.kind == LIGHT for c in p.copies):
            _forget_collection(p)
        NOTE[0] = " ".join(copy.summary(got, short=True))
        _changed(scene)
        return len(slots)
    finally:
        _BUSY[0] -= 1


def take_out(scene, p, key: str):
    """One copy leaves the pattern and stays where it is, as a model of its own (a light one becomes a working copy
    first). Its place in the pattern stays empty. Returns the model."""
    c = next((c for c in p.copies if c.key == key), None)
    if c is None or c.kind == OUT:
        return None
    pk = p.key
    if c.kind == LIGHT:
        make_working(scene, p, [key])
        p = find(scene, pk)
        c = next(c for c in p.copies if c.key == key)
    ob = c.ob
    c.kind, c.ob, c.uid, c.work = OUT, None, "", ""
    return ob


def _changed(scene) -> None:
    from . import hover
    hover.clear()
    try:
        bpy.context.view_layer.update()
    except Exception:  # noqa: BLE001
        pass
    logic.drop_tree_cache()
    scene.fresing.bounds_valid = False


# ---------------------------------------------------------------------------
# keeping it right
# ---------------------------------------------------------------------------

def _refind(scene, ob, uid: str):
    if alive(scene, ob):
        return ob
    if not uid:
        return None
    return next((r for r in build.model_roots(scene) if r.get(build.PROP_UID) == uid), None) \
        or next((o for o in scene.objects if o.get(build.PROP_UID) == uid), None)


def sync(scene, force: bool = False) -> list:
    """What other functions changed: the original's own objects, a copy or the original gone. Returns messages."""
    if not len(patterns(scene)) or _BUSY[0]:
        return []
    _BUSY[0] += 1
    notes = []
    try:
        for key in [p.key for p in patterns(scene)]:
            p = find(scene, key)
            src = _refind(scene, p.source, p.uid)
            if src is None:
                n = tally(p)[LIGHT]
                notes.append(f"Pattern '{p.name}' went with its original" + (f" ({plural(n, 'light copy', 'light copies')})"
                                                                             if n else ""))
                _drop(scene, p, [c.ob for c in p.copies if c.kind == LIGHT and c.ob is not None])
                continue
            if p.source != src:
                p.source = src
            for c in p.copies:
                if c.kind == OUT:
                    continue
                ob = _refind(scene, c.ob, c.uid if c.kind == WORKING else "")
                if ob is None:
                    c.kind, c.ob, c.uid, c.work = OUT, None, "", ""
                elif c.ob != ob:
                    c.ob = ob
            if any(c.kind == LIGHT for c in p.copies):
                if _fill(scene, p) or force:
                    _changed(scene)
            elif p.coll is not None:
                _forget_collection(p)
            if force or _moved(p):
                _follow(scene, p)
        return notes
    finally:
        _BUSY[0] -= 1


def _moved(p) -> bool:
    R = rest_world(p.source)
    v = list(p.rest)
    return max(abs(R[r][k] - v[4 * r + k]) for r in range(3) for k in range(4)) > 1e-6


def _follow(scene, p) -> None:
    """The original was moved: the light copies go to the pattern's places round it (working ones: at the next Change,
    they are models of their own)."""
    mats, foot, R = _matrices(scene, p)
    _lay_light(p, mats, foot, R)
    p.rest = [v for row in R for v in row]


def wrap(cls) -> None:
    """Put ``after_operator`` behind ``execute`` of a ``fresing.*`` operator with an undo step (before it is registered)."""
    if not getattr(cls, "bl_idname", "").startswith("fresing.") or "UNDO" not in (getattr(cls, "bl_options", ()) or ()):
        return
    fn = getattr(cls, "execute", None)
    if fn is None or cls.__dict__.get("_fr_pattern"):
        return
    cls._fr_pattern = True

    def execute(self, context):
        result = fn(self, context)
        after_operator(context, result)
        return result
    execute.__doc__ = fn.__doc__
    execute._fr_usage = getattr(fn, "_fr_usage", False)
    cls.execute = execute


def after_operator(context, result) -> None:
    """At the end of every ``fresing.*`` operator that did something, before its undo step (``wrap``)."""
    if _BUSY[0] or "FINISHED" not in (result or ()):
        return
    scene = getattr(context, "scene", None) or bpy.context.scene
    s = getattr(scene, "fresing", None)
    if s is None or not len(s.patterns):
        _SEEN.clear()
        return
    seen = (scene.session_uid, len(bpy.data.objects))
    if _SEEN == [seen]:
        return
    try:
        for n in sync(scene):
            NOTE[0] = n
            s.last_message = n
    except Exception as exc:  # noqa: BLE001 - keeping a pattern right never breaks a button
        print("Fresing Render: pattern:", exc)
    _SEEN[:] = [(scene.session_uid, len(bpy.data.objects))]


_SEEN: list = []                    # (scene, number of objects) when the patterns were last looked through


def repoint(old, new) -> None:
    """A model update makes ``old`` again as ``new``: the patterns keep it as original or copy."""
    for sc in bpy.data.scenes:
        for p in patterns(sc):
            if p.source is not None and p.source == old:
                p.source = new
            for c in p.copies:
                if c.ob is not None and c.ob == old:
                    c.ob = new


def after_update(scene) -> None:
    """After a model update: the light copies show the new revision."""
    sync(scene, force=True)
    _SEEN.clear()


@persistent
def _on_update(scene=None, depsgraph=None):
    if _BUSY[0] or depsgraph is None:
        return
    s = getattr(scene, "fresing", None)
    if s is None or not len(s.patterns) or s.anim_baked or not depsgraph.id_type_updated("OBJECT"):
        return
    from . import flex
    if flex.undoing():
        return
    _BUSY[0] += 1
    try:
        for p in s.patterns:
            if p.source is not None and any(c.kind == LIGHT for c in p.copies) and _moved(p):
                _follow(scene, p)
    except (ReferenceError, AttributeError):
        pass
    finally:
        _BUSY[0] -= 1


@persistent
def _on_load(_dummy=None):
    _SEEN.clear()
    _BUSY[0] = 0


def register():
    h = bpy.app.handlers
    for lst, fn in ((h.depsgraph_update_post, _on_update), (h.load_post, _on_load)):
        if fn not in lst:
            lst.append(fn)


def unregister():
    h = bpy.app.handlers
    for lst, fn in ((h.depsgraph_update_post, _on_update), (h.load_post, _on_load)):
        if fn in lst:
            lst.remove(fn)
