"""Study 0749, part A – the change list on a real project (DESIGN.md section 3). Branch only, findings only.

Everything that touches the project goes through the app's own functions (``joints.create`` / ``remove`` /
``rebuild_from_specs`` / ``set_axis``, the joint's own properties with their update callbacks – what the panel's
fields do –, ``cylinders.create`` / ``remove``, the operators ``anim_add`` / ``anim_remove`` / ``block_add`` /
``block_remove``); every value written is READ BACK. Nothing of ``fresing_render/`` is changed.

    rv = Review(scene, Store(folder, who))
    run = rv.new_run("boom up 30°, then the trolley out")
    recs = rv.propose(run, [C.record(run["id"], 1, "Boom: highest angle 75°", "set", link, "rot_max", 1.309, why)])
    rv.apply(recs[0]["id"])                    # or rv.apply(id, value=1.396, by="Sebastian")  (A4)
    rv.status()                                # every record: the value now and whose it is (A2)
    rv.hangs_on(link)                          # what goes with a take-back (A3), listed first
    rv.take_back(recs[0]["id"])                # the app's own opposite action – never Blender's undo
"""
from __future__ import annotations

import math
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
for _p in (HERE, REPO, os.path.join(REPO, "tasks", "0593", "proto")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import things_bpy as TB  # noqa: E402
from review import changes as C  # noqa: E402
from review import things as T  # noqa: E402

SKIP_PROPS = {"rna_type"}
VOLATILE = ("_index", "last_message")          # what a click in a list changes: not a value of the project
ID_KEYS = (TB.FR_ID, TB.JOINT_ID, TB.STEP_ID)


# ---------------------------------------------------------------------------------------------- the project as data
def plain(v, depth: int = 0):
    """Any property value as plain data (a property group: its properties; a pointer: the datablock's name)."""
    import bpy
    if v is None or isinstance(v, (bool, int, str)):
        return v
    if isinstance(v, float):
        return v
    if isinstance(v, bpy.types.ID):
        return "@" + v.name
    if isinstance(v, bpy.types.PropertyGroup):
        return plain_props(v, depth + 1)
    if hasattr(v, "__len__") and not isinstance(v, (bytes,)):
        try:
            return [plain(x, depth + 1) for x in v]
        except TypeError:
            return str(v)
    return str(v)


def plain_props(pg, depth: int = 0) -> dict:
    """Every stored property of a property group, by the app's own names (lists' "picked row" numbers left out)."""
    out = {}
    if depth > 6:
        return out
    for p in pg.bl_rna.properties:
        k = p.identifier
        if k in SKIP_PROPS or k.endswith(VOLATILE):
            continue
        try:
            out[k] = plain(getattr(pg, k), depth)
        except Exception as exc:  # noqa: BLE001 – a getter that needs something that is not there
            out[k] = f"<{type(exc).__name__}>"
    return out


def places(scene) -> dict:
    """{object name: its world matrix as 16 numbers}, as Blender works it out now (hidden parts too)."""
    import bpy
    from fresing_render.blender import logic
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    out = {}
    for o in scene.objects:
        m = logic.world(o)
        out[o.name] = [m[i][j] for i in range(4) for j in range(4)]
    return out


def set_pose(scene, values: dict) -> None:
    """Every joint to 0 except ``values`` {name: value}; through ``joints.set_value`` only."""
    from fresing_render.blender import joints
    for j in scene.fresing.joints:
        joints.set_value(j, float(values.get(j.name, 0.0)), use_limits=False)


def snapshot(scene, poses: dict | None = None) -> dict:
    """The project's settings as plain data + every object's place in each pose of ``poses`` {label: {joint: value}}.

    ``settings``: all of ``scene.fresing`` (every joint, step, cylinder, pose, lead motion, look … by the app's own
    property names); ``specs``: ``joints.to_specs`` and ``cylinders.to_spec`` in the CAD pose (what a model update
    carries over); ``objects``: parent, local matrices and the app's own tags of every object."""
    from fresing_render.blender import cylinders, joints
    import bpy
    now = {j.name: joints.get_value(j) for j in scene.fresing.joints}
    bpy.context.view_layer.update()          # a cylinder's "stroke" is read from the parts' places: fresh ones
    bpy.context.view_layer.update()
    out = {"settings": plain_props(scene.fresing), "places": {}}
    with joints.cad_pose(scene):
        out["specs"] = {sp["name"]: sp for sp in joints.to_specs(scene, values={n: 0.0 for n in now})}
        out["cylinders"] = {c.name: cylinders.to_spec(c) for c in scene.fresing.cylinders if cylinders.is_valid(c)}
    for label, vals in (poses or {}).items():
        set_pose(scene, {k: v for k, v in vals.items() if joints.find(scene, k) is not None})
        out["places"][label] = places(scene)
    for j in scene.fresing.joints:                      # back to where the project stood
        joints.set_value(j, now.get(j.name, 0.0), use_limits=False)
    bpy.context.view_layer.update()
    bpy.context.view_layer.update()
    obs = {}
    for o in scene.objects:
        obs[o.name] = {"parent": o.parent.name if o.parent else "", "basis": [x for r in o.matrix_basis for x in r],
                       "hide": (bool(o.hide_viewport), bool(o.hide_render)),
                       "tags": {k: plain(o[k]) for k in o.keys() if k.startswith("fr_") and k not in ID_KEYS
                                and k not in ("fr_value",)}}
    out["objects"] = obs
    return out


def differences(a, b, tol: float = 2e-6, path: str = "", skip=(), out=None, limit: int = 200) -> list:
    """Every place where two pieces of plain data differ: ['settings.joints[1].rot_max: 0.65 -> 0.52', …]."""
    out = [] if out is None else out
    if len(out) >= limit or any(s in path for s in skip):
        return out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a:
                out.append(f"{path}.{k}: (not there) -> {_short(b[k])}")
            elif k not in b:
                out.append(f"{path}.{k}: {_short(a[k])} -> (gone)")
            else:
                differences(a[k], b[k], tol, f"{path}.{k}" if path else str(k), skip, out, limit)
        return out
    if isinstance(a, (list, tuple)) and isinstance(b, (list, tuple)):
        if len(a) != len(b):
            out.append(f"{path}: {len(a)} items -> {len(b)} items")
            return out
        for i, (x, y) in enumerate(zip(a, b)):
            differences(x, y, tol, f"{path}[{i}]", skip, out, limit)
        return out
    if isinstance(a, float) or isinstance(b, float):
        if isinstance(a, (int, float)) and isinstance(b, (int, float)) and abs(a - b) <= tol * max(1.0, abs(a), abs(b)):
            return out
    elif a == b:
        return out
    out.append(f"{path}: {_short(a)} -> {_short(b)}")
    return out


def _short(v) -> str:
    s = repr(v)
    return s if len(s) < 80 else s[:77] + "…"


# ---------------------------------------------------------------------------------------------- finding things
class Finder:
    """``things_bpy.resolve`` with every kind's list read once (one showing of the list = one Finder)."""

    def __init__(self, scene):
        self.scene, self._lists = scene, {}

    def things(self, kind: str, inside=None) -> list:
        key = (kind, inside.name if inside is not None else "")
        if key not in self._lists:
            self._lists[key] = TB.things(self.scene, kind, inside)
        return self._lists[key]

    def resolve(self, lk: dict, write: bool = False, confirm: bool = False) -> dict:
        """``write`` + ``confirm``: the user said "yes, this is the one" – only then a thing found by its NAME gets
        the link's id (rule L2b, repair round A10 / A12). The answer's ``by_name`` says a question is due."""
        inside = None
        if lk["kind"] == "step" and lk.get("in"):
            r = self.resolve(lk["in"], write, confirm)
            if r["thing"] is None:
                return {"state": T.GONE, "thing": None, "name": lk.get("name", ""), "was": "", "says": r["says"],
                        "write_id": False, "how": "", "by_name": False}
            inside = r["thing"].ref
            up = r.get("by_name", False)
        else:
            up = False
        r = T.resolve(self.things(lk["kind"], inside), lk)
        r["by_name"] = bool(up or (r["thing"] is not None and r.get("how") == "name"))
        if write and confirm and r["write_id"] and r["thing"] is not None:
            TB.give_id(lk["kind"], r["thing"].ref, wanted=lk["id"])
            r["thing"].id = lk["id"]
        return r


NAME_ONLY = "Found by its name only – is this the {kind} the record means?"


def name_only(lk: dict) -> str:
    return NAME_ONLY.format(kind=C.KIND_WORDS.get(lk.get("kind"), "thing"))


def try_on(scene, lk: dict, fld: str) -> str:
    """'' or why this value may not be written now: piece B has a try open on it (X1 / X2)."""
    import importlib
    try:
        M = importlib.import_module("motions_bpy")
    except Exception:  # noqa: BLE001 – piece B is not there: no try can be open
        return ""
    fn = getattr(M, "try_on", None)
    if fn is not None:
        said = fn(scene, lk.get("kind", ""), lk.get("id", ""), lk.get("name", ""), fld)
    else:                                           # until B has it: read the open try's own note on the scene
        t = M.read_try(scene) if hasattr(M, "read_try") else None
        th = (t or {}).get("thing") or {}
        same = bool(t) and t.get("field") == fld and th.get("kind") == lk.get("kind") and (
            (th.get("id") and th.get("id") == lk.get("id")) or th.get("name") == lk.get("name"))
        said = "a try is open" if same else ""
    return "A try is open on this value – Apply or Reset it first" if said else ""


WATCHED = ("joint", "cylinder", "step", "animation", "lead")


def all_values(scene) -> dict:
    """Every value of the project's summary the change list knows (``C.FIELDS`` of every joint, cylinder, step,
    animation and lead motion): {(kind, name, animation name or ''): {field: value}}. Read around every write, so a
    record also knows what its write changed ELSEWHERE (repair round A2 / A6)."""
    out = {}
    for kind in WATCHED:
        for t in TB.things(scene, kind):
            ins = t.inside.name if getattr(t, "inside", None) is not None else ""
            try:
                out[(kind, t.name, ins)] = fields_now(scene, kind, t.ref)
            except Exception:  # noqa: BLE001 – a thing half made or half gone: not a value to compare
                continue
    return out


def changed_elsewhere(scene, was: dict, now: dict, but: tuple = ()) -> list:
    """The values that differ between two ``all_values`` – without ``but`` = (kind, name, field) of the write itself.
    Each: {"thing": Link, "field", "before", "now", "sort"} (the thing gets its lasting id here: it is linked now)."""
    out = []
    for key in was:
        if key not in now:
            continue
        kind, name, ins = key
        for fld, v0 in was[key].items():
            if (kind, name, fld) == tuple(but) or fld not in now[key]:
                continue
            f = C.field(kind, fld)
            if C.equal(v0, now[key][fld], f["what"]):
                continue
            inside = by_name(scene, "animation", ins) if ins else None
            ref = by_name(scene, kind, name, inside)
            if ref is None:
                continue
            out.append({"thing": TB.link_to(scene, kind, ref, inside), "field": fld, "before": v0,
                        "now": now[key][fld], "sort": f["sort"]})
    return out


def put_also_back(scene, also: list) -> list:
    """The settings a write changed elsewhere, written back to their ``before`` – only where the value is still the
    one that write left (else it is someone's later value: it stays and is named). Poses are never put back."""
    left = []
    rows = [a for a in also if a.get("sort") != C.POSE and a.get("thing")]
    rows.sort(key=lambda a: (a["field"] != "follows", a["field"] != "use_limits"))
    for a in rows:
        lk = a["thing"]
        res = Finder(scene).resolve(lk)
        if res["thing"] is None or res.get("by_name"):
            left.append({"thing": lk, "field": a["field"], "why": "not found"})
            continue
        what = C.field(lk["kind"], a["field"])["what"]
        now = read_field(scene, lk["kind"], res["thing"].ref, a["field"])
        if C.equal(now, a["before"], what):
            continue
        if not C.equal(now, a["now"], what):
            left.append({"thing": lk, "field": a["field"], "why": "changed since"})
            continue
        try:
            write_field(scene, lk["kind"], res["thing"].ref, a["field"], a["before"])
        except (RuntimeError, TypeError, ValueError) as exc:
            left.append({"thing": lk, "field": a["field"], "why": str(exc)})
    return left


def by_name(scene, kind: str, name: str, inside=None):
    for t in TB.things(scene, kind, inside):
        if t.name == name:
            return t.ref
    return None


def _uid_map(scene):
    from fresing_render.blender import joints
    return joints.PartLookup({o["fr_uid"]: o for o in scene.objects if o.get("fr_uid")})


def _children(scene) -> dict:
    out: dict = {}
    for o in scene.objects:
        if o.parent is not None:
            out.setdefault(o.parent.name, []).append(o)
    return out


def parts_of(scene, kind: str, ref, kids: dict | None = None) -> dict:
    """{"n": how many parts the thing moves or changes, "uids": at most 20 of their ids}."""
    from fresing_render.blender import cylinders, joints
    if kind == "joint":
        tops = joints.moved_objects(scene, ref)
    elif kind == "cylinder":
        tops = cylinders.members(ref)
    elif kind in ("part", "assembly"):
        tops = [ref]
    else:
        return {"n": 0, "uids": []}
    kids = kids if kids is not None else _children(scene)
    seen, todo, uids = set(), list(tops), []
    while todo:
        o = todo.pop()
        if o.name in seen:
            continue
        seen.add(o.name)
        if o.type == "MESH" and o.get("fr_uid"):
            uids.append(o["fr_uid"])
        todo += kids.get(o.name, [])
    return {"n": len(uids), "uids": sorted(uids)[:20]}


# ---------------------------------------------------------------------------------------------- one value of a thing
def _link_value(scene, kind: str, name: str, give: bool) -> dict:
    """A value that NAMES a thing, as a link ({"link": None}: the field is empty)."""
    if not name:
        return {"link": None}
    ref = by_name(scene, kind, name)
    if ref is None:
        return {"link": T.link(kind, "", name)}
    return {"link": T.link(kind, TB.give_id(kind, ref) if give else TB.id_of(kind, ref), name)}


def read_field(scene, kind: str, ref, fld: str, give: bool = False):
    """The value of ``fld`` of the thing now, in the app's own units, as plain data."""
    from fresing_render.blender import joints
    f = C.field(kind, fld)
    if kind == "joint" and fld == "axis":
        m = ref.frame.matrix_basis
        d = m.to_3x3().col[2].normalized()
        return [m[0][3], m[1][3], m[2][3], d.x, d.y, d.z]
    if kind == "joint" and fld == "value":
        return joints.get_value(ref)
    if f["what"] == C.LINK:
        return _link_value(scene, f["links"], getattr(ref, fld), give)
    return plain(getattr(ref, fld))


def write_field(scene, kind: str, ref, fld: str, value):
    """Write ``value`` the way the panel's own field does (the property with its update callback, or the app's
    function for it), then return what the project holds – READ BACK."""
    from mathutils import Vector
    from fresing_render.blender import cylinders, joints
    f = C.field(kind, fld)
    if kind == "joint" and fld == "axis":
        pw = joints._parent_world(ref.frame)
        o = pw @ Vector(value[:3])
        d = (pw.to_3x3() @ Vector(value[3:])).normalized()
        joints.set_axis(scene, ref, o, d)
    elif kind == "joint" and fld == "value":
        joints.set_value(ref, float(value))
    elif kind == "joint" and fld == "kind":
        joints.set_kind(scene, ref, value)
    elif kind == "cylinder" and fld == "mode":
        cylinders.set_mode(scene, ref, value)
    elif f["what"] == C.LINK:
        lk = (value or {}).get("link") if isinstance(value, dict) else None
        name = ""
        if lk:
            r = TB.resolve(scene, lk)
            name = r["thing"].name if r["thing"] is not None else lk.get("name", "")
        setattr(ref, fld, name)
    else:
        setattr(ref, fld, value)
    return read_field(scene, kind, ref, fld, give=True)


def fields_now(scene, kind: str, ref) -> dict:
    return {k: read_field(scene, kind, ref, k) for k in C.FIELDS.get(kind, {})
            if not (kind == "joint" and k == "axis" and ref.frame is None)}


# ---------------------------------------------------------------------------------------------- make and remove
def _helper(scene):
    import bpy
    import helper_bpy
    return helper_bpy.Helper(bpy, scene)


def spec_of(scene, kind: str, ref) -> dict:
    """The app's own plain description of the thing, enough to make it again."""
    from fresing_render.blender import cylinders, joints
    if kind == "joint":
        name, value = ref.name, joints.get_value(ref)
        touched = [ref.frame, ref.motion, *joints.members(ref)]
        with joints.cad_pose(scene, objs=touched):
            sp = joints.to_specs(scene, values={name: value}, only={name})[0]
        j = joints.find(scene, name)
        sp["role"] = j.role
        sp["at"] = next(i for i, x in enumerate(scene.fresing.joints) if x.name == name)
        return sp
    if kind == "cylinder":
        name = ref.name
        with joints.cad_pose(scene):
            sp = cylinders.to_spec(cylinders.find(scene, name))
        sp["at"] = next(i for i, x in enumerate(scene.fresing.cylinders) if x.name == name)
        return sp
    if kind == "step":
        a = next(x for x in scene.fresing.animations if any(b == ref for b in x.blocks))
        sp = plain_props(ref)
        sp["at"] = next(i for i, b in enumerate(a.blocks) if b == ref)
        return sp
    if kind == "animation":
        sp = plain_props(ref)
        sp["at"] = next(i for i, a in enumerate(scene.fresing.animations) if a == ref)
        return sp
    raise NotImplementedError(f"the prototype cannot describe a {kind}")


def _set_props(pg, sp: dict, skip=()) -> None:
    for k, v in sp.items():
        if k in skip or k in ("at",) or isinstance(v, (dict, list)) or (isinstance(v, str) and v.startswith("@")):
            continue
        p = pg.bl_rna.properties.get(k)
        if p is None or p.is_readonly:
            continue
        try:
            if getattr(pg, k) != v:
                setattr(pg, k, v)
        except (AttributeError, TypeError, ValueError):
            pass


def _pick_anim(scene, a) -> None:
    scene.fresing.animations_index = next(i for i, x in enumerate(scene.fresing.animations) if x == a)


def make(scene, kind: str, how: dict | None, spec: dict | None, inside=None, wanted_id: str = ""):
    """Make the thing: from ``spec`` when there is one (it was there before: a take-back of a remove, an Apply after
    a take-back), else from ``how`` – the call a helper proposed (study 0593's tool arguments)."""
    import bpy
    from fresing_render.blender import animation, cylinders, joints
    s = scene.fresing
    if kind == "joint":
        if spec:
            notes = joints.rebuild_from_specs(scene, [spec], _uid_map(scene))
            j = joints.find(scene, spec["name"])
            if j is None:
                raise RuntimeError("; ".join(notes) or f"the joint '{spec['name']}' could not be made again")
            if spec.get("role") and spec["role"] != "NONE":
                j.role = spec["role"]
            at, n = spec.get("at"), len(s.joints)
            if at is not None and at < n - 1:
                s.joints.move(n - 1, at)               # the list's order as it was (references by name stay right)
            j = joints.find(scene, spec["name"])
        else:
            h = _helper(scene)
            args = {k: v for k, v in how["args"].items() if k not in ("low", "high")}
            h.t_add_joint(**args)
            j = s.joints[len(s.joints) - 1]
        if wanted_id:
            j.motion[TB.JOINT_ID] = wanted_id
        return j
    if kind == "cylinder":
        if spec:
            notes = cylinders.rebuild_from_specs(scene, [spec], _uid_map(scene))
            c = cylinders.find(scene, spec["name"])
            if c is None:
                raise RuntimeError("; ".join(notes) or f"the cylinder '{spec['name']}' could not be made again")
            at, n = spec.get("at"), len(s.cylinders)
            if at is not None and at < n - 1:
                s.cylinders.move(n - 1, at)
            c = cylinders.find(scene, spec["name"])
        else:
            from mathutils import Vector
            h, a = _helper(scene), how["args"]

            def pin(pname):
                ob = h.part(pname)
                ctr, size = h.bounds([ob])
                dims = [abs(x) for x in size]
                d = Vector((0, 0, 0))
                d[dims.index(max(dims))] = 1.0
                return ctr, d, ob
            if any(abs(joints.get_value(j)) > 1e-6 for j in s.joints):
                raise RuntimeError("Put every joint back to 0 first: a cylinder is made in the CAD pose")
            c, _notes = cylinders.create(scene, [h.part(a["barrel"])], [h.part(a["rod"])], pin(a["barrel_pin"]),
                                         pin(a["rod_pin"]), name=a["name"])
            bpy.context.view_layer.update()
        if wanted_id:
            c[TB.FR_ID] = wanted_id
        return c
    if kind == "animation":
        assert bpy.ops.fresing.anim_add() == {"FINISHED"}
        a = s.animations[s.animations_index]
        if spec:
            _set_props(a, spec, skip=("blocks",))
            for bsp in spec.get("blocks", []):
                _pick_anim(scene, a)
                assert bpy.ops.fresing.block_add(kind=bsp.get("kind", "JOINT")) == {"FINISHED"}
                _set_props(a.blocks[len(a.blocks) - 1], bsp, skip=("kind",))
            at, n = spec.get("at"), len(s.animations)
            if at is not None and at < n - 1:
                s.animations.move(n - 1, at)
                a = s.animations[at]
        else:
            g = how["args"]
            a.name, a.tail, a.fps = g["name"], 0.0, g.get("fps", "25")
            a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
        if wanted_id:
            a[TB.FR_ID] = wanted_id
        return a
    if kind == "step":
        a = inside
        _pick_anim(scene, a)
        if spec:
            assert bpy.ops.fresing.block_add(kind=spec.get("kind", "JOINT")) == {"FINISHED"}
            b = a.blocks[len(a.blocks) - 1]
            _set_props(b, spec, skip=("kind",))
            at, n = spec.get("at"), len(a.blocks)
            if at is not None and at < n - 1:
                a.blocks.move(n - 1, at)
                b = a.blocks[at]
            animation.resolve_times(a)
        else:
            g = how["args"]
            j = joints.find(scene, g["joint"])
            if j is None:
                raise RuntimeError(f"No joint named '{g['joint']}'")
            s.joints_index = list(s.joints).index(j)
            assert bpy.ops.fresing.block_add(kind="JOINT") == {"FINISHED"}
            b = a.blocks[len(a.blocks) - 1]
            b.joint = j.name
            if g.get("start") is not None:
                b.start_rule, b.start = "AT", float(g["start"])
            b.duration, b.easing, b.use_from = float(g["seconds"]), "SMOOTH", True
            if j.kind == "ROTATE":
                b.to_angle = math.radians(g["to"])
            else:
                b.to_dist = g["to"] / 1000.0
            if g.get("label"):
                b.name = g["label"]
        if wanted_id:
            b[TB.STEP_ID] = wanted_id
        return b
    raise NotImplementedError(f"the prototype cannot make a {kind}")


def remove(scene, kind: str, ref, inside=None) -> None:
    """The app's own remove for the thing (what its Remove button runs)."""
    import bpy
    from fresing_render.blender import cylinders, joints
    s = scene.fresing
    if kind == "joint":
        joints.remove(scene, ref)
    elif kind == "cylinder":
        cylinders.remove(scene, ref)
    elif kind == "step":
        a = inside or next(x for x in s.animations if any(b == ref for b in x.blocks))
        _pick_anim(scene, a)
        a.blocks_index = next(i for i, b in enumerate(a.blocks) if b == ref)
        assert bpy.ops.fresing.block_remove() == {"FINISHED"}
    elif kind == "animation":
        _pick_anim(scene, ref)
        assert bpy.ops.fresing.anim_remove() == {"FINISHED"}
    else:
        raise NotImplementedError(f"the prototype cannot remove a {kind}")


# ---------------------------------------------------------------------------------------------- the review
class Review:
    def __init__(self, scene, store, who: str = "helper"):
        self.scene, self.store, self.who = scene, store, who
        self.log = []                       # what the last take-back did, in order (for the tests and the notes)
        self.refused = {}                   # proposals refused in words: never written to the review folder
        self.left_out = 0                   # lines of the folder this version could not read (at the last read)

    # ------------------------------------------------------------------ reading the folder
    def fold(self) -> tuple[dict, dict]:
        runs, recs, self.left_out = C.fold_all(self.store.lines())
        return runs, recs

    def left_out_says(self) -> str:
        """'1 line of a newer version left out' (or '') – the list shows it under its rows."""
        return C.left_out_words(self.left_out)

    def records(self, run_id: str = "") -> list[dict]:
        _runs, recs = self.fold()
        return [r for r in C.order(recs) if not run_id or r["run"] == run_id]

    def record(self, rid: str) -> dict:
        if rid in self.refused:
            return self.refused[rid]
        return self.fold()[1][rid]

    def _set(self, rid: str, body: dict) -> dict:
        return self.store.append("record.set", rid, body)

    # ------------------------------------------------------------------ a run and its proposals
    def new_run(self, ask: str, helper: str = "rules", level: str = "each_step") -> dict:
        r = C.run(ask, helper, level)
        self.store.append("run", r["id"], {k: v for k, v in r.items() if k != "id"})
        return r

    def propose(self, run: dict, records: list[dict]) -> list[dict]:
        """The records of one step of a run, written to the review folder as proposals. Nothing in the project
        changes (only a thing that is linked for the first time gets its lasting id – rule L1).

        The app fills in: the link's id, ``before`` (the value now), ``parts``; and – the rule of A2 – a value that
        the user changed since an earlier record wrote it makes the new record wait in state ``choose`` holding both."""
        sc = self.scene
        _runs, known = self.fold()
        fnd = Finder(sc)
        kids = None
        made_here = {r["thing"].get("id") or r["thing"].get("name") for r in known.values()
                     if r["op"] == "make" and r["run"] == run["id"]}
        out = []
        for rec in records:
            lk = rec["thing"]
            if rec["op"] == "set":                  # A3 / A7: refused in words – nothing written anywhere
                r0 = fnd.resolve(lk)
                has = r0["thing"] is None or lk["kind"] in C.FIELDS or hasattr(r0["thing"].ref, rec["field"])
                no = C.refusal(lk["kind"], rec["field"], rec["proposed"], known=has)
                if no:
                    rec.update(state="refused", error=no, asks=no, history=[{}])
                    self.refused[rec["id"]] = rec
                    out.append(rec)
                    continue
            if rec["op"] != "make" or lk.get("id"):
                res = fnd.resolve(lk)
                ref = res["thing"].ref if res["thing"] is not None else None
                if ref is not None and res.get("by_name"):
                    # rule L2b: found by its name only – shown, never written through without a question
                    rec["asks"] = name_only(lk)
                    rec["by_name"] = True
                    if rec["op"] == "set":
                        rec["before"] = read_field(sc, lk["kind"], ref, rec["field"])
                elif ref is not None:
                    inside = res["thing"].inside
                    rec["thing"] = TB.link_to(sc, lk["kind"], ref, inside, lk.get("field", ""))
                    lk = rec["thing"]
                    if rec["op"] == "set":
                        rec["before"] = read_field(sc, lk["kind"], ref, rec["field"], give=True)
                        if isinstance(rec["proposed"], dict) and "link" in rec["proposed"] and rec["proposed"]["link"]:
                            p = fnd.resolve(rec["proposed"]["link"], write=True)
                            if p["thing"] is not None:
                                rec["proposed"] = {"link": T.link(p["thing"].kind, TB.give_id(p["thing"].kind,
                                                                                              p["thing"].ref),
                                                                  p["thing"].name)}
                        self._meets(rec, known, ref, made_here)
                    if kids is None and lk["kind"] in ("joint", "cylinder"):
                        kids = _children(sc)
                    rec["parts"] = parts_of(sc, lk["kind"], ref, kids)
                elif rec["op"] != "make":
                    rec["state"], rec["asks"] = "skipped", res["says"]
            body = {k: v for k, v in rec.items() if k != "id"}
            self.store.append("record", rec["id"], body)
            known[rec["id"]] = dict(rec, history=[{}], made_t="~")
            if rec["op"] == "make":
                made_here.add(lk.get("id") or lk.get("name"))
            out.append(rec)
        return out

    def _meets(self, rec: dict, known: dict, ref, made_here: set) -> None:
        """A2: does the value this record wants to write belong to the user?"""
        sc, lk = self.scene, rec["thing"]
        what = rec["what"]
        now = rec["before"]
        last = C.latest_for(known, lk["id"], rec["field"], lk["kind"])
        if last is not None:
            v = C.whose(now, last.get("before"), last.get("written"), what)
            said = f"the helper wrote {C.show(last.get('written'), what)}"
            if v == C.STANDS and last.get("yours"):
                # A1: the value standing there is one HE chose (his pick "yours", or his own number at Apply)
                v, said = C.YOURS, "you chose it yourself"
            if v == C.YOURS:
                rec["state"] = "choose"
                rec["meets"] = last["id"]
                rec["candidates"] = [{"label": "yours", "value": now, "whose": "you",
                                      "says": f"yours: {C.show(now, what)} ({said})"},
                                     {"label": "proposed", "value": rec["proposed"], "whose": "helper",
                                      "says": f"proposed: {C.show(rec['proposed'], what)}"}]
            elif v == C.TAKEN_BACK:
                # he put the old value back by hand: that is a decision of his too – never written over by itself
                rec["meets"] = last["id"]
                rec["asks"] = (f"you took the helper's {C.show(last.get('written'), what)} back to "
                               f"{C.show(now, what)} yourself")
            return
        if (lk.get("id") or lk.get("name")) in made_here or C.is_pose(lk["kind"], rec["field"]):
            return
        p = ref.bl_rna.properties.get(rec["field"]) if hasattr(ref, "bl_rna") else None
        dflt = getattr(p, "default", None) if p is not None and p.type in ("FLOAT", "INT", "BOOLEAN") else None
        if dflt is not None and not C.equal(now, plain(dflt), what):
            # no record knows this value and it is not the app's own start value: the user set it by hand
            rec["asks"] = f"you set this yourself: {C.show(now, what)}"

    # ------------------------------------------------------------------ apply (also with another value: A4)
    def apply(self, rid: str, value=None, by: str = "", candidate: str = "", confirm_link: bool = False) -> dict:
        """Write the record into the project with the app's own function and append what happened.

        ``value``: Apply with another value than the proposal (state ``changed``; ``proposed`` stays).
        ``candidate``: the label of the candidate chosen (state ``choose``).
        ``confirm_link``: the user said "yes, this is the one" for a thing found by its name only (rule L2b).
        Refusals come back as {"error": words[, "asks": the question]} and write nothing into the project."""
        sc = self.scene
        rec = self.record(rid)
        if rec.get("state") == "refused":
            return {"error": rec["error"]}
        by = by or self.who
        lk = rec["thing"]
        body = {"by_who": by}
        t0 = time.perf_counter()
        picked = None
        if candidate:
            picked = C.chosen(rec, candidate)
            value = picked["value"]
            body["chose"] = candidate
        if rec["op"] == "set":
            v = rec["proposed"] if value is None else value
            no = C.refusal(lk["kind"], rec["field"], v)
            if no:
                return {"error": no}
            res = Finder(sc).resolve(lk, write=True, confirm=confirm_link)
            if res["thing"] is None:
                return {"error": res["says"]}
            if res.get("by_name") and not confirm_link:
                return {"error": name_only(lk), "asks": name_only(lk)}
            busy = try_on(sc, lk, rec["field"])
            if busy:                                           # X2: piece B has a try open on this very value
                return {"error": busy}
            ref = res["thing"].ref
            was_all = all_values(sc)
            now = read_field(sc, lk["kind"], ref, rec["field"])
            if not rec.get("wrote"):
                if value is None and rec["state"] == "proposed" and not C.equal(now, rec.get("before"), rec["what"]):
                    # A4: the value is no longer the one the proposal saw – someone changed it meanwhile. Whatever
                    # the level: stop and ask, holding both
                    ask = (f"This changed since it was proposed: now {C.show(now, rec['what'])} (it was "
                           f"{C.show(rec.get('before'), rec['what'])})")
                    self._set(rid, {"state": "choose", "asks": ask, "before": now, "candidates": [
                        {"label": "yours", "value": now, "whose": "you", "says": f"now: {C.show(now, rec['what'])}"},
                        {"label": "proposed", "value": rec["proposed"], "whose": "helper",
                         "says": f"proposed: {C.show(rec['proposed'], rec['what'])}"}]})
                    return {"error": ask, "asks": ask, "state": "choose"}
                body["before"] = now
            written = write_field(sc, lk["kind"], ref, rec["field"], v)
            ref = Finder(sc).resolve(lk)["thing"].ref
            # everything the write changed – on this thing AND elsewhere (A2: a cylinder's mode rewrites its
            # joint's limits): kept with the record, put back by its take-back
            also = changed_elsewhere(sc, was_all, all_values(sc), but=(lk["kind"], res["thing"].name, rec["field"]))
            for a in also:
                if a["thing"]["kind"] == lk["kind"] and a["thing"].get("id") == lk.get("id"):
                    a["same_thing"] = True
            person = bool(by and by != self.who)
            mine = (picked or {}).get("whose") == "you" or (value is not None and not candidate and person
                                                            and not C.equal(written, rec["proposed"], rec["what"]))
            body.update(written=written, wrote=True, also=also, yours=bool(mine),
                        state="applied" if C.equal(written, rec["proposed"], rec["what"]) else "changed")
            if rec.get("asks") and rec["state"] == "choose":
                body["asks"] = ""
            if lk["kind"] in ("joint", "cylinder") and lk.get("name") != ref.name:
                body["thing"] = TB.link_to(sc, lk["kind"], ref)
        elif rec["op"] == "make":
            inside = None
            if lk["kind"] == "step":
                r = Finder(sc).resolve(lk["in"], write=True, confirm=confirm_link)
                if r["thing"] is None:
                    return {"error": r["says"]}
                if r.get("by_name") and not confirm_link:
                    return {"error": name_only(lk["in"]), "asks": name_only(lk["in"])}
                inside = r["thing"].ref
            try:
                ref = make(sc, lk["kind"], rec.get("how"), rec.get("spec"), inside, wanted_id=lk.get("id", ""))
            except RuntimeError as exc:
                return {"error": str(exc)}
            link = TB.link_to(sc, lk["kind"], ref, inside)
            body.update(thing=link, wrote=True, written=True, before=False, state="applied",
                        parts=parts_of(sc, lk["kind"], ref), spec=None)
            # put back after a take-back: what the take-back changed on OTHER things (A6: a joint the user made
            # follow this one) goes back to how it was, and the thing's own values the helper set stand again (A9)
            if rec.get("state") == "taken_back":
                body["left"] = put_also_back(sc, rec.get("also_gone", []))
                for r2 in self.fold()[1].values():
                    t2 = r2["thing"]
                    if (r2["op"] == "set" and r2["state"] == "taken_back" and t2["kind"] == lk["kind"]
                            and t2.get("id") == link.get("id") and r2.get("gone_with") == rid):
                        # the thing is back as it was when it went (its description kept every value): each of
                        # its records is again what it was then – the list reads the values anyway
                        self._set(r2["id"], {"state": r2.get("was_state") or "applied", "by_who": by, "gone_with": "",
                                             "note": "back with its " + C.KIND_WORDS.get(lk["kind"], "thing")})
        else:                                       # remove
            res = Finder(sc).resolve(lk, write=True, confirm=confirm_link)
            if res["thing"] is None:
                return {"error": res["says"]}
            if res.get("by_name") and not confirm_link:
                return {"error": name_only(lk), "asks": name_only(lk)}
            ref = res["thing"].ref
            body.update(spec=spec_of(sc, lk["kind"], ref), wrote=True, written=True, before=False, state="applied",
                        parts=parts_of(sc, lk["kind"], ref))
            remove(sc, lk["kind"], ref, res["thing"].inside)
        body["ms"] = round(1000 * (time.perf_counter() - t0), 2)
        # the real app: bpy.ops.ed.undo_push(message=<the record's title>) here – one undo step per applied record
        self._set(rid, body)
        return self.record(rid)

    def back_to_proposal(self, rid: str, by: str = "") -> dict:
        """A4's Reset: the first proposal again (it was never rewritten)."""
        return self.apply(rid, value=self.record(rid)["proposed"], by=by)

    # ------------------------------------------------------------------ the list: the value now and whose it is
    def status(self, run_id: str = "") -> list[dict]:
        """Every record with the value the project holds NOW and whose it is (A2). One pass, made when the list is
        shown – never per redraw. Writes nothing (no id is given here)."""
        sc = self.scene
        fnd = Finder(sc)
        out = []
        _runs, recs = self.fold()
        latest = C.latest_map(recs)
        for rec in C.order(recs):
            if run_id and rec["run"] != run_id:
                continue
            lk = rec["thing"]
            res = fnd.resolve(lk) if (lk.get("id") or rec["op"] != "make" or rec.get("wrote")) else \
                {"thing": None, "state": T.GONE, "name": lk.get("name", ""), "says": "", "was": ""}
            there = res["thing"] is not None
            now = None
            if rec["op"] == "set":
                if there:
                    now = read_field(sc, lk["kind"], res["thing"].ref, rec["field"])
                verdict = C.whose(now, rec.get("before"), rec.get("written"), rec["what"], gone=not there,
                                  was_written=bool(rec.get("wrote")))
                if not there and rec.get("state") == "taken_back":
                    verdict = C.TAKEN_BACK
                elif (there and rec.get("state") == "taken_back" and rec.get("wrote")
                      and C.equal(now, rec.get("written"), rec["what"])
                      and not C.equal(now, rec.get("before"), rec["what"])
                      and latest.get((lk["kind"], lk.get("id"), rec["field"]), rec["id"]) == rec["id"]):
                    verdict = C.STANDS            # A9: its value stands again (the thing was put back with it)
                elif (there and rec.get("wrote") and rec["state"] in C.STANDING
                      and latest.get((lk["kind"], lk.get("id"), rec["field"]), rec["id"]) != rec["id"]):
                    verdict = C.REPLACED
            elif not rec.get("wrote"):
                verdict = C.WAITING
            else:
                stands = there if rec["op"] == "make" else not there
                verdict = C.STANDS if stands else C.TAKEN_BACK
            row = {"id": rec["id"], "run": rec["run"], "step": rec["step"], "title": rec["title"], "op": rec["op"],
                   "thing": lk, "name_now": res["name"], "was": res.get("was", ""), "field": rec["field"],
                   "state": rec["state"], "now": now, "whose": verdict,
                   "says": res["says"] if (verdict == C.GONE and res.get("says")) else C.says(rec, now, verdict)}
            if there and res.get("by_name"):
                row["by_name"] = True             # rule L2b: shown, with the doubt said
                row["says"] += " – found by its name only (it may be another " + C.KIND_WORDS.get(lk["kind"],
                                                                                                 "thing") + ")"
            out.append(row)
        return out

    # ------------------------------------------------------------------ A3: what hangs on a thing
    def hangs_on(self, lk: dict, recs: dict | None = None) -> list[dict]:
        """What goes, changes or loses its link when the thing is taken away – from the records that say they need
        it AND from the project itself (the user may have built on it by hand). Each row:
        {"thing": Link, "does": goes | changes | loses_link | refuses, "says", "from": record | project,
         "record": id or "", "yours": True when no record made it}."""
        from fresing_render.blender import animation, cylinders, joints, linkages, steps
        sc, s = self.scene, self.scene.fresing
        recs = recs if recs is not None else self.fold()[1]
        res = Finder(sc).resolve(lk)
        out: list = []
        if res["thing"] is None:
            return out
        ref, kind, name = res["thing"].ref, lk["kind"], res["thing"].name
        maker = {}                                   # (kind, id) -> the applied make record of that thing
        for r in recs.values():
            if r["op"] == "make" and r.get("wrote") and r["state"] in ("applied", "changed"):
                maker[(r["thing"]["kind"], r["thing"].get("id"))] = r

        def add(k, obj, does, says, inside=None, as_=""):
            link = TB.link_to(sc, k, obj, inside)
            m = maker.get((k, link["id"]))
            row = {"thing": link, "does": does, "says": says, "from": "project", "record": m["id"] if m else "",
                   "yours": m is None and does == "goes"}
            if as_:
                row["as"] = as_
            out.append(row)

        if kind == "joint":
            m = linkages.drives(sc, ref)
            if m is not None:
                out.append({"thing": TB.link_to(sc, "mechanism", m), "does": "refuses", "from": "project",
                            "record": "", "yours": False,
                            "says": f"the mechanism '{m.name}' is driven by it – remove the mechanism first"})
            for a in s.animations:
                for b in a.blocks:
                    k = steps.get(b.kind)
                    if b.joint == name and getattr(k, "picks_joint", False):
                        add("step", b, "goes", f"the step '{TB._name('step', b)}' of '{a.name}' moves this joint", a)
                going = [i for i, b in enumerate(a.blocks)
                         if b.joint == name and getattr(steps.get(b.kind), "picks_joint", False)]
                if going and any(b.start_rule in ("AFTER", "WITH") for b in list(a.blocks)[going[0] + 1:]
                                 if not (b.joint == name and getattr(steps.get(b.kind), "picks_joint", False))):
                    out.append({"thing": TB.link_to(sc, "animation", a), "does": "changes", "from": "project",
                                "record": "", "yours": False, "as": "animation",
                                "says": f"the steps under it in '{a.name}' start earlier: the animation gets shorter"})
            for lm in s.lead_motions:
                for r in lm.rows:
                    if r.kind == "JOINT" and r.joint == name:
                        out.append({"thing": TB.link_to(sc, "lead", lm), "does": "changes", "from": "project",
                                    "record": "", "yours": False, "as": "lead",
                                    "says": f"the lead motion '{lm.name}' has a row for this joint: the row stays "
                                            "and says the joint is gone"})
            for f in joints.followers(sc, ref):
                add("joint", f, "changes", f"'{f.name}' follows it and moves by itself from then on", as_="follower")
            for r in joints.riders(sc, ref):
                add("joint", r, "changes", f"'{r.name}' rides on it and moves down onto what it sat on", as_="rider")
            for c in s.cylinders:
                if not cylinders.is_valid(c):
                    continue
                j, _why = cylinders.arm_joint(sc, c)
                if j is not None and j.name == name:
                    add("cylinder", c, "goes", f"the cylinder '{c.name}' follows this joint")
            for p in s.poses:
                if any(v.joint == name for v in p.joints):
                    add("pose", p, "changes", f"the pose '{p.name}' keeps a value for this joint that no longer "
                                              "does anything")
        elif kind == "cylinder":
            for a in s.animations:
                for b in a.blocks:
                    if getattr(b, "cylinder", "") == name and b.kind == "CYLINDER":
                        add("step", b, "goes", f"the step '{TB._name('step', b)}' of '{a.name}' moves this cylinder",
                            a)
        elif kind == "animation":
            for b in ref.blocks:
                add("step", b, "goes", f"its step '{TB._name('step', b)}'", ref)
            for q in s.queue:
                if getattr(q, "name", "") == name or getattr(q, "animation", "") == name:
                    out.append({"thing": T.link("animation", "", name), "does": "changes", "from": "project",
                                "record": "", "yours": False, "as": "queue job",
                                "says": "a job in the render queue renders this animation"})
        elif kind == "step":
            a = res["thing"].inside
            i = next(n for n, b in enumerate(a.blocks) if b == ref)
            if i + 1 < len(a.blocks) and a.blocks[i + 1].start_rule in ("AFTER", "WITH"):
                nxt = a.blocks[i + 1]
                add("step", nxt, "changes", f"the step under it ('{TB._name('step', nxt)}') starts where this one "
                                            "started", a, as_="step")
        # the records that say they need it (deeper ones first found through their own things)
        mine = [r for r in recs.values() if r["thing"].get("id") == lk.get("id") and r["thing"]["kind"] == kind]
        mine_ids = {r["id"] for r in mine}
        seen = {(h["thing"]["kind"], h["thing"].get("id")) for h in out}
        for r in C.order(recs):
            if r["id"] in mine_ids or not r.get("wrote") or r["state"] not in ("applied", "changed"):
                continue
            if not (set(r.get("needs", [])) & mine_ids):
                continue
            t = r["thing"]
            if t.get("id") == lk.get("id") and t["kind"] == kind:
                continue
            if r["op"] == "make" and (t["kind"], t.get("id")) not in seen:
                gone = Finder(sc).resolve(t)["thing"] is None
                if not gone:
                    out.append({"thing": t, "does": "goes", "from": "record", "record": r["id"], "yours": False,
                                "says": f"{T.words(t)} was made for it (the helper's step {r['step']})"})
                    seen.add((t["kind"], t.get("id")))
            elif r["op"] == "set" and (t["kind"], t.get("id")) not in seen:
                out.append({"thing": dict(t, field=r["field"]), "does": "goes", "from": "record", "record": r["id"],
                            "yours": False, "as": "value",
                            "says": f"{r['title']} was set because of it: back to {C.show(r.get('before'), r['what'])}"})
        # values of the thing itself the helper set: they go with it, without a line of their own
        for r in mine:
            if r["op"] == "set" and r.get("wrote") and r["state"] in ("applied", "changed"):
                out.append({"thing": dict(r["thing"], field=r["field"]), "does": "goes", "from": "record",
                            "record": r["id"], "yours": False, "silent": True, "as": "value", "says": r["title"]})
        if kind == "joint" and animation.has_keys(sc):
            out.append({"thing": T.link("animation", "", s.anim_baked), "does": "changes", "from": "project",
                        "record": "", "yours": False, "as": "build",
                        "says": f"the built animation '{s.anim_baked}' is taken off (Build again afterwards)"})
        for ln in self.store.lines():               # notes that link the thing (part C's lines)
            if ln.get("e") in ("note", "links"):
                links = [x.get("link", x) for x in ln.get("links", [])]
                if any(x.get("id") == lk.get("id") and x.get("kind") == kind for x in links if isinstance(x, dict)):
                    out.append({"thing": T.link("function", ln["id"], "note"), "does": "loses_link",
                                "from": "project", "record": "", "yours": False, "as": "note",
                                "says": "a note links it: the note keeps the name and says it is gone"})
        return out

    # ------------------------------------------------------------------ A3: take back one part
    def take_back(self, rid: str, force: bool = False, by: str = "", _inner: bool = False,
                  confirm_link: bool = False) -> dict:
        """The app's own opposite action from the stored ``before`` / ``spec`` – never Blender's undo.

        Returns {"hangs": what hangs on it (listed BEFORE anything runs), "says": the line for the user,
        "took_back": record ids in the order they went, "asks": '' or the question when the value is the user's}.
        ``force``: the user said yes to that question. ``confirm_link``: he said "yes, this is the one" for a
        thing found by its name only (rule L2b) – ``force`` alone never lets that through."""
        sc = self.scene
        by = by or self.who
        _runs, recs = self.fold()
        if rid not in recs:
            return {"hangs": [], "says": "nothing to take back", "took_back": [], "asks": "", "seconds": 0.0,
                    "removed_yours": [], "order": []}
        rec = recs[rid]
        lk = rec["thing"]
        if not _inner:
            self.log = []
        out = {"hangs": [], "says": "", "took_back": [], "asks": "", "seconds": 0.0, "removed_yours": [],
               "order": []}
        if not rec.get("wrote") or rec["state"] in ("taken_back", "skipped", "proposed", "choose"):
            return dict(out, says="nothing to take back")
        t0 = time.perf_counter()
        fnd = Finder(sc)
        res = fnd.resolve(lk, write=True, confirm=confirm_link)
        ref = res["thing"].ref if res["thing"] is not None else None
        if ref is not None and res.get("by_name") and not confirm_link:
            # A10 / A12: the id is gone and only the name fits – it may be another thing. Never without a question
            return dict(out, asks=name_only(lk), says=name_only(lk))
        if rec["op"] == "set":
            if ref is None:
                self._set(rid, {"state": "taken_back", "by_who": by, "note": res["says"]})
                return dict(out, says=res["says"], took_back=[rid])
            busy = try_on(sc, lk, rec["field"])
            if busy:                                           # X1: also with force
                return dict(out, says=busy, refused=busy)
            now = read_field(sc, lk["kind"], ref, rec["field"])
            newest = C.latest_map(recs).get((lk["kind"], lk.get("id"), rec["field"]), rid)
            if newest != rid and not _inner:
                later = recs[newest]
                return dict(out, asks="", says=f"A later change set this value (step {later['step']}: "
                                               f"{later['title']}) – take that one back first")
            v = C.whose(now, rec.get("before"), rec.get("written"), rec["what"])
            if v == C.YOURS and not force:
                return dict(out, asks=f"You changed this since ({C.show(now, rec['what'])}) – take back to "
                                      f"{C.show(rec.get('before'), rec['what'])} anyway?")
            was_all = all_values(sc)
            back = write_field(sc, lk["kind"], ref, rec["field"], rec["before"])
            # A2: what the record's write had changed ELSEWHERE goes back too (settings only, and only where the
            # value is still the one that write left)
            left = put_also_back(sc, rec.get("also", []))
            also = changed_elsewhere(sc, was_all, all_values(sc), but=(lk["kind"], res["thing"].name, rec["field"]))
            self._set(rid, {"state": "taken_back", "by_who": by, "now": back, "also_back": also, "left": left,
                            "exact": C.equal(back, rec.get("before"), rec["what"]), "was_yours": v == C.YOURS})
            self.log.append(("set back", rec["title"]))
            out["took_back"].append(rid)
            out["order"].append(rid)
        elif rec["op"] == "make":
            if ref is None:
                self._set(rid, {"state": "taken_back", "by_who": by, "note": "it was already gone"})
                return dict(out, says="it was already gone", took_back=[rid])
            hangs = self.hangs_on(lk, recs)
            out["hangs"], out["says"] = hangs, C.also_goes(hangs)
            if any(h["does"] == "refuses" for h in hangs):
                return out
            for h in reversed(hangs):                         # what hangs on it goes first – the last in a list
                if h["does"] != "goes":                       # first, so every stored list position is right again
                    continue                                  # when it all comes back in the opposite order
                if h.get("silent") or h.get("as") == "value":
                    r2 = recs[h["record"]]
                    if h.get("silent"):                       # a value of the thing itself: it goes with the thing
                        self._set(r2["id"], {"state": "taken_back", "by_who": by, "note": "its thing was taken back",
                                             "gone_with": rid, "was_state": r2["state"]})
                    else:
                        self.take_back(r2["id"], force=True, by=by, _inner=True, confirm_link=confirm_link)
                    out["took_back"].append(r2["id"])
                    out["order"].append(r2["id"])
                elif h["record"]:
                    sub = self.take_back(h["record"], force=True, by=by, _inner=True, confirm_link=confirm_link)
                    out["took_back"] += sub["took_back"]
                    out["removed_yours"] += sub["removed_yours"]
                    out["order"] += sub["order"]
                else:                                         # the user's own: removed with its description kept
                    out["removed_yours"].append(self._remove_yours(h["thing"], rec, by))
                    out["order"].append(out["removed_yours"][-1])
            from fresing_render.blender import animation
            if lk["kind"] in ("joint", "cylinder") and animation.has_keys(sc):
                animation.clear_keys(sc)                      # what the app's own remove does first: Build is off
                self.log.append(("build taken off", sc.fresing.anim_baked or ""))
            th = Finder(sc).resolve(lk)["thing"]              # the lists changed: look it up again
            ref, inside = th.ref, th.inside
            spec = spec_of(sc, lk["kind"], ref)
            was_all = all_values(sc)
            remove(sc, lk["kind"], ref, inside)
            # A6: what the removal changed on things that STAY (a joint the user made follow this one moves by
            # itself now) is kept, so putting the thing back puts that back too
            gone = changed_elsewhere(sc, was_all, all_values(sc))     # before = with the thing, now = without it
            self._set(rid, {"state": "taken_back", "by_who": by, "spec": spec, "also_gone": gone})
            self.log.append(("removed", T.words(lk)))
            out["took_back"].append(rid)
            out["order"].append(rid)
        else:                                                 # a remove is taken back: the thing is made again
            inside = None
            if lk["kind"] == "step":
                r = fnd.resolve(lk["in"], write=True)
                if r["thing"] is None:
                    return dict(out, says=r["says"])
                inside = r["thing"].ref
            try:
                make(sc, lk["kind"], None, rec.get("spec"), inside, wanted_id=lk.get("id", ""))
            except RuntimeError as exc:
                return dict(out, says=str(exc))
            self._set(rid, {"state": "taken_back", "by_who": by})
            self.log.append(("made again", T.words(lk)))
            out["took_back"].append(rid)
            out["order"].append(rid)
        out["seconds"] = round(time.perf_counter() - t0, 4)
        # the real app: one bpy.ops.ed.undo_push("Take back: <title>") here – Ctrl+Z after a take-back works too
        return out

    def _remove_yours(self, link: dict, because: dict, by: str) -> str:
        """Something the user built by hand on the thing that goes: it is removed by a record of its own that keeps
        its description, so 'put it back' exists for it too."""
        r = C.record(because["run"], because["step"], f"Removed with {because['title']}: {T.words(link)}", "remove",
                     link, why=f"it hangs on {T.words(because['thing'])}, which was taken back",
                     needs=[because["id"]])
        r["state"] = "proposed"
        self.store.append("record", r["id"], {k: v for k, v in r.items() if k != "id"})
        self.apply(r["id"], by=by)
        self.log.append(("removed (yours)", T.words(link)))
        return r["id"]

    def list_first(self, rid: str) -> dict:
        """What a take-back of this record WOULD do – nothing is changed."""
        rec = self.record(rid)
        hangs = self.hangs_on(rec["thing"]) if rec["op"] == "make" else []
        return {"hangs": hangs, "says": C.also_goes(hangs)}

    def put_back(self, rid: str, by: str = "") -> dict:
        """After a take-back: Apply again (a made thing is made again from its stored description, with its id)."""
        rec = self.record(rid)
        if rec["state"] != "taken_back":
            return rec
        if rec["op"] == "set":
            return self.apply(rid, value=rec.get("written"), by=by)
        if rec["op"] == "make":
            return self.apply(rid, by=by)
        return rec

    def put_back_all(self, took: dict, by: str = "") -> list:
        """Everything one take-back took (its result), put back in the opposite order: the thing first, then what
        hung on it – what the user had built on it himself too (made again from the description kept)."""
        done = []
        for rid in reversed(took.get("order") or took["took_back"]):
            rec = self.record(rid)
            if rec["op"] == "remove" and rec["state"] in C.STANDING:      # the user's own thing: made again
                self.take_back(rid, by=by, _inner=True)
                done.append(rid)
            elif rec["op"] != "remove" and rec["state"] == "taken_back":
                self.put_back(rid, by=by)
                done.append(rid)
        return done

    # ------------------------------------------------------------------ A6: a level works through a run
    def accept(self, run: dict, level: str = "") -> dict:
        """``stop_at_doubt``: apply every proposed record that passed its checks, stop at the first that did not.
        ``each_step``: apply nothing by itself. Returns what was applied and where it stopped."""
        level = level or run.get("level", "each_step")
        applied = []
        for rec in self.records(run["id"]):
            if rec["state"] not in ("proposed", "choose"):
                continue
            if level == "each_step":
                return {"applied": applied, "stopped_at": rec["id"], "why": "every step waits for Accept"}
            depends = 0
            if rec["op"] == "remove":
                depends = len([h for h in self.hangs_on(rec["thing"]) if h["does"] == "goes"])
            why = C.doubt(rec, depends)
            if why:
                return {"applied": applied, "stopped_at": rec["id"], "why": why}
            res = self.apply(rec["id"])
            if "error" in res:                    # refused in words, or A4's question: the run stops here
                return {"applied": applied, "stopped_at": rec["id"], "why": res["error"]}
            applied.append(rec["id"])
        return {"applied": applied, "stopped_at": "", "why": ""}

    def accept_rest(self, run: dict) -> dict:
        """'Accept all that passed their checks': like ``stop_at_doubt`` but going on past each doubt, leaving the
        doubted records as they are (a ``choose`` keeps the project's value)."""
        applied, left = [], []
        for rec in self.records(run["id"]):
            if rec["state"] not in ("proposed", "choose"):
                continue
            why = C.doubt(rec)
            if why:
                left.append({"record": rec["id"], "why": why})
                continue
            res = self.apply(rec["id"])
            if "error" in res:
                left.append({"record": rec["id"], "why": res["error"]})
            else:
                applied.append(rec["id"])
        return {"applied": applied, "left": left}


# ---------------------------------------------------------------------------------------------- study 0593's runs
def fresh_import(model: str):
    """A plain import of the tour's test model (what 0593's requests start from): no joints yet."""
    import bpy
    import projects
    from fresing_render.blender import tour, workspaces
    projects.register()
    bpy.ops.wm.read_homefile(use_empty=True)
    path = next(m for m in tour.SETS[model].models if m.lower().endswith((".step", ".stp")))
    assert bpy.ops.fresing.import_step(filepath=path, quality="draft") == {"FINISHED"}
    sc = bpy.context.scene
    workspaces.use_all(sc)
    return sc


def run_plan(rv: Review, req: dict, level: str = "each_step", skip=(), build: bool = True) -> dict:
    """One of study 0593's stand-in requests (``plans.R1`` … ``R3``) run THROUGH the change list: every changing tool
    call becomes records (a joint with limits = a ``make`` + three ``set``), proposed and then applied – what an
    accepted card does. Reading tools run as they are; a test move (``set_joint``) is a try, not a record: its answer
    ("left behind") becomes a check on the joint's record. ``skip``: names of things whose records the user skips
    (and with them every record that needs one of those).

    -> {"run", "made": {name: record id}, "records": [ids in order], "tries": n, "not_recorded": [calls]}"""
    import tools as T0593
    sc = rv.scene
    h = _helper(sc)
    run = rv.new_run(req["ask"], helper="stand-in:0593", level=level)
    made: dict = {}                 # name of a thing -> its make record
    skipped: set = set()            # record ids skipped
    out = {"run": run, "made": made, "records": [], "tries": 0, "not_recorded": [], "refused": []}
    step = 0

    def go(recs):
        recs = rv.propose(run, recs)
        for r in recs:
            out["records"].append(r["id"])
            if r["id"] in skipped or any(n in skipped for n in r["needs"]) or r["state"] == "skipped":
                skipped.add(r["id"])
                rv._set(r["id"], {"state": "skipped", "by_who": "user"})
                continue
            res = rv.apply(r["id"])
            if "error" in res:
                out["refused"].append((r["title"], res["error"]))
        return recs

    for turn in req["turns"]:
        for name, a in turn.get("calls", []):
            tool = T0593.BY_NAME[name]
            if tool["kind"] != T0593.STEP:
                h.call(name, a)
                continue
            step += 1
            why = turn.get("text", "")[:160]
            if name == "add_joint":
                lk = T.link("joint", "", a["name"])
                # "rides on Boom" is NOT a need: the joint sits on Boom's PARTS and works without the joint Boom
                needs = []
                r0 = C.record(run["id"], step, f"New {'turning' if a['kind'] == 'ROTATE' else 'sliding'} joint "
                              f"'{a['name']}' on {', '.join(a['parts'])}", "make", lk, why=why, needs=needs,
                              system="motion", function="motion.joint", how={"tool": name, "args": a},
                              axis=f"{a['axis']}, + is {a['plus']}")
                if a["name"] in skip:
                    skipped.add(r0["id"])
                go([r0])
                made[a["name"]] = r0["id"]
                if a.get("low") is not None and r0["id"] not in skipped:
                    j = by_name(sc, "joint", a["name"])
                    lk = TB.link_to(sc, "joint", j)
                    rot = a["kind"] == "ROTATE"
                    lo = math.radians(a["low"]) if rot else a["low"] / 1000.0
                    hi = math.radians(a["high"]) if rot else a["high"] / 1000.0
                    unit = "°" if rot else " mm"
                    go([C.record(run["id"], step, f"{a['name']}: limits on", "set", lk, "use_limits", True, why,
                                 "motion", "motion.joint_limits", [r0["id"]]),
                        C.record(run["id"], step, f"{a['name']}: {'lowest angle' if rot else 'shortest position'} "
                                 f"{a['low']:g}{unit}", "set", lk, "rot_min" if rot else "slide_min", lo, why,
                                 "motion", "motion.joint_limits", [r0["id"]]),
                        C.record(run["id"], step, f"{a['name']}: {'highest angle' if rot else 'furthest position'} "
                                 f"{a['high']:g}{unit}", "set", lk, "rot_max" if rot else "slide_max", hi, why,
                                 "motion", "motion.joint_limits", [r0["id"]])])
            elif name == "set_joint":
                out["tries"] += 1
                res = h.call(name, a)                # a try: the model moves, nothing is recorded
                rid = made.get(a["joint"])
                if rid and a["value"] and "left_behind" in res:
                    left = res["left_behind"]
                    chk = {"id": "left_behind", "level": "look" if left else "fine",
                           "says": ("Left behind: " + ", ".join(left)) if left else "Nothing is left behind",
                           "numbers": {"at": a["value"]}}
                    old = [c for c in rv.record(rid).get("checks", []) if c["id"] != "left_behind"]
                    rv._set(rid, {"checks": old + [chk]})
            elif name == "add_cylinder":
                from fresing_render.blender import cylinders
                lk = T.link("cylinder", "", a["name"])
                r0 = C.record(run["id"], step, f"New cylinder '{a['name']}': {a['barrel']} on {a['barrel_pin']}, "
                              f"{a['rod']} on {a['rod_pin']}", "make", lk, why=why, system="motion",
                              function="motion.cylinder", how={"tool": name, "args": a})
                if a["name"] in skip:
                    skipped.add(r0["id"])
                go([r0])
                made[a["name"]] = r0["id"]
                c = by_name(sc, "cylinder", a["name"])
                if c is not None and r0["id"] not in skipped:
                    j, _reason = cylinders.arm_joint(sc, c)
                    if j is not None:                 # the arm stops where the cylinder does (as the tour's crane)
                        lo, hi = cylinders.drive(sc, c, j).values_for_range(c.closed_length,
                                                                             c.closed_length + c.full_stroke)
                        lo, hi = min(lo, hi), max(lo, hi)
                        jl = TB.link_to(sc, "joint", j)
                        need = [r0["id"]]
                        # v2 finding: the cylinder also NEEDS its arm joint – found from the project, not typed
                        if j.name in made:
                            rv._set(r0["id"], {"needs": [made[j.name]]})
                        go([C.record(run["id"], step, f"{j.name}: lowest angle {math.degrees(lo):.1f}° (the rod "
                                     "fully in)", "set", jl, "rot_min", lo, why, "motion", "motion.joint_limits", need),
                            C.record(run["id"], step, f"{j.name}: highest angle {math.degrees(hi):.1f}° (the rod "
                                     "fully out)", "set", jl, "rot_max", hi, why, "motion", "motion.joint_limits", need)])
            elif name == "new_animation":
                r0 = C.record(run["id"], step, f"New animation '{a['name']}'", "make",
                              T.link("animation", "", a["name"]), why=why, system="animation",
                              function="animation.animations", how={"tool": name, "args": a})
                go([r0])
                made[a["name"]] = r0["id"]
            elif name == "add_joint_step":
                an = by_name(sc, "animation", a["animation"])
                needs = [made[k] for k in (a["animation"], a["joint"]) if k in made]
                lk = T.link("step", "", a.get("label") or a["joint"], TB.link_to(sc, "animation", an))
                r0 = C.record(run["id"], step, f"New step '{a.get('label') or a['joint']}': {a['joint']} to "
                              f"{a['to']:g} in {a['seconds']:g} s", "make", lk, why=why, needs=needs,
                              system="animation", function="animation.steps", how={"tool": name, "args": a})
                go([r0])
                made["step:" + (a.get("label") or a["joint"])] = r0["id"]
            elif name == "captions":
                an = by_name(sc, "animation", a["animation"])
                go([C.record(run["id"], step, f"{a['animation']}: captions {'on' if a['on'] else 'off'}", "set",
                             TB.link_to(sc, "animation", an), "fin_captions", bool(a["on"]), why, "animation",
                             "animation.captions", [made[a["animation"]]] if a["animation"] in made else [])])
            elif name == "build_animation":
                # Build writes keys and values – derived, nothing a record claims (DESIGN: no record claims a pose)
                out["not_recorded"].append(name)
                if build:
                    h.call(name, a)
            else:
                out["not_recorded"].append(name)
                h.call(name, a)
    out["skipped"] = sorted(skipped)
    return out
