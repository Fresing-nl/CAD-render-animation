"""Every list shows its parts on a click (task 0476b, study 0476, the owner's picks 4 Dec 2026).

A click on a row of a list that stands for parts – a paint group, a weld, a hose, a cable, a cut, a load … – shows the
row's parts as a picture over the 3D view (``part_show``, task 0476a), in the look the user chose for that **kind** of
list in Fresing Settings > Colours > "Show a row's parts".

* ``ROWS`` – ONE table: list key -> the property group that holds the list, its collection and index property, its
  kind (``core.part_show.KINDS``) and how to get a row's parts. The lists' index properties are get / set properties
  (``props._row_shows`` – never ``update=``: Blender works the whole scene out again after a set of a property with an
  update, 0.15 s at 25k parts, task 0498) whose set calls ``clicked`` when the row changed.
* ``clicked(key, owner)`` – the row the list's index now names shows its parts; a row whose parts are gone or empty
  shows nothing (and ends a picture of this list that was up). Nothing runs in a background Blender (a build, the
  queue, the PC check's own projects) unless ``ACTIVE`` says so – tests and the PC check call ``show_row``.
* **The group index** (``group_members``): the members of every paint / look group – a merged object's members as
  their face sets – made in ONE pass over the parts once per sorting and used per click. It is made again when the
  sorting ran (``logic.SORT_GEN``, raised at the end of ``logic.apply_rules``), the file's object count changed, a
  project was opened or an undo / redo happened, or when a group's kept parts no longer say they are in it (a group
  renamed, a part freed). ``GROUP_SCANS`` counts the passes (the speed guard of the tests, as 0469's ``NAME_SCANS``).

Not here: joints and mechanisms (``joint_show``: their arrow), clash rows (their red), exploded views, and the lists
that stand for the whole model (poses, saved scenes, paint schemes, render queue, animations) or for no part (picture
cards, measurements).
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

import bpy
from bpy.app.handlers import persistent

from . import build

ACTIVE = [False]          # tests: rows show in a background Blender too (the UI's click path)
GROUP_SCANS = [0]         # + 1 per pass over every part for the group index
RULE_SCANS = [0]          # + 1 per sorting of every part for the rules' parts

_GI: dict = {"key": None, "groups": {}, "members": {}, "empty": set()}
_RI: dict = {"key": None, "by_rule": {}}


# ---------------------------------------------------------------------------
# the group index
# ---------------------------------------------------------------------------

def _gi_key(scene) -> tuple:
    from . import logic
    return (scene.name, len(bpy.data.objects), logic.SORT_GEN[0], _GEN[0])


_GEN = [0]                # raised on load / undo / redo


def drop() -> None:
    """Forget the group and rule indexes (a project opened, undo / redo – and tests)."""
    _GI.update(key=None, groups={}, members={}, empty=set())
    _RI.update(key=None, by_rule={})
    _GEN[0] += 1


def _build_groups(scene) -> None:
    from . import logic, merged
    GROUP_SCANS[0] += 1
    groups: dict = {}
    members: dict = {}
    for ob in logic.sortable_parts(scene):
        if merged.is_merged(ob):
            mem, _owners = merged.expand([ob])
            own = ob.get(build.PROP_GROUP, "")
            for m in mem:
                g = m.group or own
                if not g:
                    continue
                lst = groups.setdefault(g, [])
                if not lst or lst[-1] is not ob:
                    lst.append(ob)
                members.setdefault(g, {}).setdefault(ob, []).append(m.k)
            if own and (own not in groups or groups[own][-1] is not ob):
                groups.setdefault(own, []).append(ob)   # (as ``logic.parts_in_group``: its own group shows it whole)
            continue
        g = ob.get(build.PROP_GROUP)
        if g:
            groups.setdefault(g, []).append(ob)
    _GI.update(key=_gi_key(scene), groups=groups, members=members, empty=set())


def _still_in(objs, group: str, members: dict) -> bool:
    """The kept parts still say they are in ``group`` (a group renamed, a part freed or moved by hand: made again)."""
    from . import faces, merged
    try:
        for ob in objs:
            if ob.get(build.PROP_GROUP) == group:
                continue
            if merged.is_merged(ob) and ob in members and group in faces.groups_on(ob):
                continue
            return False
    except ReferenceError:
        return False
    return True


def group_members(scene, group: str) -> tuple[list, dict]:
    """(the objects of ``group``'s parts, {merged object: its members in the group}) from the group index – no pass
    over every part unless the sorting ran since (``logic.SORT_GEN``) or the kept answer no longer holds."""
    for again in (False, True):
        if again or _GI["key"] != _gi_key(scene):
            _build_groups(scene)
        objs = _GI["groups"].get(group)
        if objs is None:
            if group in _GI["empty"] or again:
                _GI["empty"].add(group)
                return [], {}
            continue                                 # not kept: a group renamed since – look once more
        mem = _GI["members"].get(group, {})
        if _still_in(objs, group, mem):
            return list(objs), {o: tuple(ks) for o, ks in mem.items()}
    return [], {}


# ---------------------------------------------------------------------------
# a sorting rule's parts (the rule that caught each part, kept per sorting and rule list)
# ---------------------------------------------------------------------------

def rule_parts(scene, index: int) -> tuple[list, dict]:
    """(objects, {merged object: members}) the sorting rule ``index`` catches (a part put in a group by hand is not
    the rule's). Worked out once per sorting and rule list."""
    from ..core import rules as R
    from . import logic, merged
    s = scene.fresing
    rules = logic.rules_from_scene(s)
    key = (_gi_key(scene), repr(rules))
    if _RI["key"] != key:
        RULE_SCANS[0] += 1
        parts, _owners = merged.expand(logic.sortable_parts(scene))
        shapes: dict = {}
        by: dict = {}
        for p in parts:
            if p.get("fr_group_manual"):
                continue
            f = merged.facts(p) if p.type == merged.KIND else logic.facts_for_object(p, shapes)
            _g, i = R.classify_one(f, rules)
            if i >= 0:
                by.setdefault(i, []).append(p)
        _RI.update(key=key, by_rule=by)
    objs, mem = [], {}
    try:
        for p in _RI["by_rule"].get(index, ()):
            if p.type == merged.KIND:
                if p.ob not in mem:
                    objs.append(p.ob)
                mem.setdefault(p.ob, []).append(p.k)
            else:
                objs.append(p)
    except ReferenceError:
        _RI["key"] = None
        return [], {}
    return objs, {o: tuple(ks) for o, ks in mem.items()}


# ---------------------------------------------------------------------------
# the rows' parts (each returns a list of objects or a dict: main, riders, members, frame)
# ---------------------------------------------------------------------------

def _alive(ob):
    try:
        return ob if ob is not None and ob.name else None
    except ReferenceError:
        return None


def _objs(*obs) -> list:
    return [o for o in (_alive(x) for x in obs) if o is not None]


def _refs(coll, attr: str = "obj") -> list:
    return _objs(*(getattr(r, attr, None) for r in coll))


def _joint(scene, name: str, maps=None) -> dict:
    from . import joint_show
    j = scene.fresing.joints.get(name) if name else None
    if j is None:
        return {}
    main, riders = joint_show.joint_parts(scene, j, maps)
    return {"main": main, "riders": riders}


def _joints(scene, names) -> dict:
    from . import tree_maps
    maps = tree_maps.Maps()                      # task 0719: ONE map for all the joints of this row
    main, riders = [], []
    for n in dict.fromkeys(n for n in names if n):
        got = _joint(scene, n, maps)
        main += got.get("main", [])
        riders += got.get("riders", [])
    main = list(dict.fromkeys(main))
    seen = set(main)
    return {"main": main, "riders": [o for o in dict.fromkeys(riders) if o not in seen]}


def _by_uid(scene, uids) -> list:
    want = set(u for u in uids if u)
    if not want:
        return []
    out = []
    for ob in scene.objects:
        if ob.get(build.PROP_KIND) in build.MODEL_KINDS and ob.get(build.PROP_UID, ob.name) in want:
            out.append(ob)
    return out


def _group(scene, it, i) -> dict:
    main, mem = group_members(scene, it.name)
    return {"main": main, "members": mem}


def _rule(scene, it, i) -> dict:
    main, mem = rule_parts(scene, i)
    return {"main": main, "members": mem}


def _found(scene, it, i) -> list:
    from . import finder
    return [ob for ob in finder.scope_parts(scene) if ob.get(build.PROP_NAME, ob.name) == it.part_name]


def _weld(scene, it, i) -> list:
    return _objs(it.part_a, it.part_b)


def _cylinder(scene, it, i) -> list:
    from . import cylinders
    return _objs(*cylinders.members(it))


def _lead(scene, it, i) -> dict:
    from . import lead_motions
    return _joints(scene, lead_motions.leaf_joints(scene, it))     # task 0572b: a composite's children's joints too


def _lead_row(scene, it, i) -> dict:
    if it.kind == "LEAD":                     # task 0572b: a row that runs another lead motion: its joints
        lm = scene.fresing.lead_motions.get(it.child)
        return _lead(scene, lm, 0) if lm is not None else {}
    return _joint(scene, it.joint)


def _step(scene, it, i):
    k = it.kind
    s = scene.fresing
    if k in ("JOINT", "MOTOR"):
        return _joint(scene, it.joint)
    if k == "CYLINDER":
        c = s.cylinders.get(it.cylinder)
        return _cylinder(scene, c, 0) if c is not None else []
    if k == "MECHANISM":
        from . import joint_show
        m = s.mechanisms.get(it.mechanism)
        return list(joint_show.mechanism_parts(scene, m)[0]) if m is not None else []
    if k == "LEAD":
        lm = s.lead_motions.get(it.lead)
        return _lead(scene, lm, 0) if lm is not None else []
    if k in ("SHOW", "HIDE", "FADE_OUT", "FADE_IN", "SEQUENCE"):
        return _by_uid(scene, [it.target_uid])
    if k == "CAMERA_MOVE":                        # task 0854b: the part it goes round or towards
        from . import camera_moves
        return _by_uid(scene, [u for u in (it.aim_uid, camera_moves.far_uid(it)) if u])
    if k == "DRIVE":                              # task 0846c
        dr = s.drives.get(it.drive)
        return _drive(scene, dr, 0) if dr is not None else []
    return []


def _flex(scene, it, i) -> list:
    from . import flex
    return flex.parts_of(scene, it)


def _cable(scene, it, i) -> list:
    from . import paths
    return paths.parts_of(scene, it)


def _contact(scene, it, i) -> list:
    return _objs(it.part) or [o for o in _objs(it.carrier) if o.get(build.PROP_KIND) in build.MODEL_KINDS]


def _rider(scene, it, i) -> list:
    return _refs(it.parts, "part")


def _spool(scene, it, i):
    main = _objs(it.part, it.coil)
    fol = _joints(scene, [f.joint for f in it.followers])
    seen = set(main)
    return {"main": main, "riders": [o for o in fol["main"] + fol["riders"] if o not in seen]}


def _vehicle(scene, it, i) -> dict:
    """Task 0847a: a vehicle's wheels, arms and steering; the body and the rest of it as what rides along."""
    from ..core import vehicle_rig as V
    from . import vehicle_rig as VR
    if it.top is None:
        return {"main": [], "riders": []}
    mine, obs = V.all_parts(VR.spec(it)), VR.parts_below(it.top, scene)
    return {"main": [o for o in obs if VR._uid(o) in mine], "riders": [o for o in obs if VR._uid(o) not in mine]}


def _machine(scene, it, i) -> dict:
    """Task 0868a: a machine's track sets; its frame and the rest of it as what rides along."""
    from ..core import track_sets as S
    from . import track_ride as TR
    if it.top is None:
        return {"main": [], "riders": []}
    mine, obs = S.all_parts(TR.draft(it)), TR.parts_below(it.top, scene)
    return {"main": [o for o in obs if TR._uid(o) in mine], "riders": [o for o in obs if TR._uid(o) not in mine]}


def _swashplate(scene, it, i) -> dict:
    """The rings, blades and links it moves; its pitch links and cylinders ride along (task 0857g)."""
    from . import cylinders, swashplate
    return {"main": swashplate.moved_objs(scene, it),
            "riders": [o for c in swashplate.rods_of(scene, it) for o in cylinders.members(c)]}


def _platform(scene, it, i) -> dict:
    """Task 0857e: a platform on cylinders; its cylinders as what goes along."""
    from . import cylinders, platforms
    return {"main": platforms.moved_objs(scene, it),
            "riders": [o for c in platforms.cylinders_of(scene, it) for o in cylinders.members(c)]}


def _track_set(scene, it, i) -> list:
    from . import track_ride as TR
    rig, k = TR.row_of(it)
    ss = TR.draft(rig)["sets"]
    keys = set(ss[k]["parts"]) if k < len(ss) and rig.top is not None else set()
    return [o for o in TR.parts_below(rig.top, scene) if TR._uid(o) in keys] if keys else []


def _follower(scene, it, i) -> dict:
    return _joint(scene, it.joint)


def _track(scene, it, i):
    from . import tracks
    return {"main": tracks.parts_of(scene, it), "riders": tracks.wheel_parts(scene, it)}


def _wheel(scene, it, i) -> list:
    return _objs(it.part)


def _waycover(scene, it, i) -> list:
    from . import waycover
    out = []
    for sec in it.sections:
        out += waycover.parts_of(scene, sec)
    return list(dict.fromkeys(out))


def _section(scene, it, i) -> list:
    from . import waycover
    return waycover.parts_of(scene, it)


def _cut(scene, it, i):
    main, mem = [], {}
    for t in it.targets:
        if t.kind == "GROUP":
            objs, m = group_members(scene, t.name)
            main += objs
            mem.update(m)
        elif _alive(t.obj) is not None:
            main.append(t.obj)
    return {"main": list(dict.fromkeys(main)), "members": mem}


def _crane(scene, it, i) -> list:
    return _objs(it.root)


def _load(scene, it, i) -> list:
    from . import lifting
    return lifting.load_parts(it)


def _point(scene, it, i) -> list:
    return _objs(it.obj)


def _visibility(scene, it, i) -> list:
    return _by_uid(scene, [u.uid for u in it.hidden])


def _still(scene, it, i) -> list:
    return _by_uid(scene, [it.uid])


def _thruster(scene, it, i) -> dict:
    return _joint(scene, it.joint)


def _loop(scene, it, i) -> list:
    """task 0857f: the two parts that stay together, or the rod between them."""
    from . import loops
    c = loops.rod_of(scene, it) if it.kind == "ROD" else None
    return _cylinder(scene, c, i) if c is not None else _objs(it.a, it.b)


def _drive(scene, it, i) -> list:
    from . import drive
    return _objs(drive.thing_of(scene, it))


def _part(scene, it, i) -> list:
    return _objs(it.part)


def _obj(scene, it, i) -> list:
    return _objs(it.obj)


def _action(scene, it, i) -> list:
    return _objs(it.target_object, it.item)


def _label(it, i) -> str:
    for a in ("name", "part_name", "label"):
        v = getattr(it, a, "")
        if v:
            return str(v)
    return f"Row {i + 1}"


def _rule_label(it, i) -> str:
    return f"Rule {i + 1} → {it.target}" if it.target else f"Rule {i + 1}"


def _weld_label(it, i) -> str:
    return it.name or f"Weld {i + 1}"


# ---------------------------------------------------------------------------
# the one table
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Row:
    key: str                         # the list's key (``clicked`` / ``show_row``)
    owner: str                       # the property group class that holds the list
    coll: str                        # its collection property
    index: str                       # its index property (a get / set made by ``props._row_shows``)
    kind: str                        # ``core.part_show.KINDS`` key
    parts: Callable                  # (scene, item, row number) -> objects or {"main", "riders", "members"}
    label: Callable = _label         # (item, row number) -> the picture's label
    file: str = "props.py"           # where the index property is defined


ROWS = (
    Row("groups", "FRSceneSettings", "groups", "groups_index", "groups", _group),
    Row("rules", "FRSceneSettings", "rules", "rules_index", "groups", _rule, _rule_label),
    Row("found", "FRSceneSettings", "found", "found_index", "groups", _found),
    Row("welds", "FRWeldSettings", "items", "index", "welds", _weld, _weld_label, "welds.py"),
    Row("cylinders", "FRSceneSettings", "cylinders", "cylinders_index", "joints", _cylinder),
    Row("loops", "FRSceneSettings", "loops", "loops_index", "joints", _loop, lambda it, i: it.rod or it.name),
    Row("lead", "FRSceneSettings", "lead_motions", "lead_index", "lead", _lead),
    Row("lead_rows", "FRLeadMotion", "rows", "rows_index", "lead", _lead_row,
        lambda it, i: (it.child if it.kind == "LEAD" else it.joint) or f"Row {i + 1}"),
    Row("steps", "FRAnimation", "blocks", "blocks_index", "lead", _step),
    Row("flex", "FRSceneSettings", "flex", "flex_index", "cables", _flex),
    Row("cables", "FRSceneSettings", "cables", "cables_index", "cables", _cable),
    Row("contacts", "FRCable", "contacts", "contacts_index", "cables", _contact),
    Row("riders", "FRCable", "riders", "riders_index", "cables", _rider),
    Row("spools", "FRSceneSettings", "spools", "spools_index", "cables", _spool),
    Row("followers", "FRSpool", "followers", "followers_index", "cables", _follower,
        lambda it, i: it.joint or f"Follower {i + 1}"),
    Row("tracks", "FRSceneSettings", "tracks", "tracks_index", "cables", _track),
    Row("wheels", "FRTrack", "wheels", "wheels_index", "cables", _wheel),
    Row("vehicles", "FRSceneSettings", "vehicle_rigs", "vehicle_rigs_index", "cables", _vehicle),
    Row("track_rides", "FRSceneSettings", "track_rides", "track_rides_index", "cables", _machine),
    Row("platforms", "FRSceneSettings", "platforms", "platforms_index", "joints", _platform),
    Row("swashplates", "FRSceneSettings", "swashplates", "swashplates_index", "joints", _swashplate, file="swashplate.py"),
    Row("track_sets", "FRTrackRide", "sets", "sets_index", "cables", _track_set),
    Row("waycovers", "FRSceneSettings", "waycovers", "waycovers_index", "cables", _waycover),
    Row("sections", "FRWayCover", "sections", "sections_index", "cables", _section),
    Row("drives", "FRSceneSettings", "drives", "drives_index", "lead", _drive),
    Row("soil", "FRSoilSettings", "parts", "parts_index", "single", _part),       # task 0861b
    Row("cuts", "FRSceneSettings", "cuts", "cuts_index", "cuts", _cut),
    Row("cranes", "FRLifting", "cranes", "crane_index", "lifting", _crane,
        lambda it, i: it.item_name or f"Crane {i + 1}"),
    Row("loads", "FRLifting", "loads", "load_index", "lifting", _load),
    Row("points", "FRLiftLoad", "points", "points_index", "lifting", _point),
    Row("visibility", "FRSceneSettings", "visibility_sets", "visibility_index", "visibility", _visibility),
    Row("still", "FRVessel", "still", "still_index", "visibility", _still),
    Row("floating", "FRFloating", "items", "index", "visibility", lambda scene, it, i: [it.obj] if it.obj else []),
    Row("jets", "FRJets", "items", "index", "visibility", lambda scene, it, i: [it.part] if it.part else []),
    Row("thrusters", "FRVesselWork", "thrusters", "thrusters_index", "visibility", _thruster),
    Row("callouts", "FRSceneSettings", "callouts", "callouts_index", "single", _part),
    Row("trails", "FRSceneSettings", "trails", "trails_index", "single", _part),
    Row("bits", "FRMilling", "bits", "bits_index", "single", _obj),
    Row("tools", "FRCnc", "tools", "tools_index", "single", _obj),
    Row("pockets", "FRCnc", "pockets", "pockets_index", "single", _obj),
    Row("nozzles", "FRCoolant", "nozzles", "nozzles_index", "single", _obj),
    Row("actions", "FRPersonSettings", "actions", "actions_index", "single", _action),
)
BY_KEY = {r.key: r for r in ROWS}


# ---------------------------------------------------------------------------
# a click
# ---------------------------------------------------------------------------

def parts_of(scene, key: str, item, i: int) -> dict:
    """{"main", "riders", "members"} of row ``i`` (``item``) of list ``key``; empty lists when its parts are gone."""
    from . import part_show
    got = BY_KEY[key].parts(scene, item, i)
    if not isinstance(got, dict):
        got = {"main": got}
    main = part_show.meshes(_objs(*got.get("main", ())))
    seen = set(main)
    riders = [o for o in part_show.meshes(_objs(*got.get("riders", ()))) if o not in seen]
    mem = {o: ks for o, ks in (got.get("members") or {}).items() if o in seen}
    return {"main": main, "riders": riders, "members": mem}


def show_row(scene, key: str, owner, index: int | None = None, look: str = "") -> dict:
    """Show the parts of row ``index`` (default: the list's own index) of list ``key`` held by ``owner``. Returns
    {"parts": n, "shown": bool, …part_show's stats}. A row whose parts are gone or empty ends a picture of this list
    and shows nothing."""
    from . import part_show
    r = BY_KEY[key]
    coll = getattr(owner, r.coll)
    i = getattr(owner, r.index) if index is None else index
    source_kind = "row:" + key
    if not (0 <= i < len(coll)):
        _end(source_kind)
        return {"parts": 0, "shown": False}
    item = coll[i]
    got = parts_of(scene, key, item, i)
    n = len(got["main"]) + len(got["riders"])
    if not n:
        _end(source_kind)
        return {"parts": 0, "shown": False}
    label = r.label(item, i)
    still = _still(owner, r.index, r.coll, i, label)
    st = part_show.show(scene, got["main"], kind=r.kind, label=label, riders=got["riders"],
                        source=(source_kind, label), members=got["members"] or None, still=still, look=look)
    return {"parts": n, "shown": True, **st}


_ID_LISTS = {"SCENE": "scenes", "OBJECT": "objects", "MESH": "meshes", "MATERIAL": "materials",
             "COLLECTION": "collections", "WORLD": "worlds", "CAMERA": "cameras", "NODETREE": "node_groups"}


def _address(owner):
    """Where ``owner`` lives, as names: (bpy.data list, ID name, path inside the ID). A Python reference to an item
    of a collection property is freed with no warning when that collection changes (a cable's contacts removed or
    added) – reading it then crashes Blender (exit 139 in ui_test_paths.py) – so the picture keeps names only."""
    from . import item_path
    idb = owner.id_data
    try:
        path = item_path.path_of(owner)          # (never Blender's search over every row of the scene: task 0875a)
    except (ValueError, AttributeError):
        path = ""
    return _ID_LISTS.get(getattr(idb, "id_type", ""), ""), idb.name, path


def _resolve(address):
    kind, name, path = address
    if not kind:
        return None
    idb = getattr(bpy.data, kind).get(name)
    if idb is None:
        return None
    if not path:
        return idb
    try:
        return idb.path_resolve(path)
    except ValueError:
        return None


def _still(owner, index_attr: str, coll_attr: str, i: int, label: str):
    try:
        address = _address(owner)
    except (ReferenceError, AttributeError):
        address = ("", "", "")

    def still(_context) -> bool:
        try:
            own = _resolve(address)
            if own is None:
                return False
            return getattr(own, index_attr) == i and i < len(getattr(own, coll_attr))
        except (ReferenceError, AttributeError, ValueError):
            return False
    return still


def _end(source_kind: str) -> None:
    from . import part_show
    src = part_show._S.get("source")
    if src and str(src[0]).startswith("row:"):          # another list's picture ends too: the click moved on
        part_show.clear()


def clicked(key: str, owner) -> None:
    """The list's index was set (a click on a row): show that row's parts. Never fails – a picture is extra."""
    if bpy.app.background and not ACTIVE[0]:
        return
    _ensure_handlers()
    try:
        show_row(bpy.context.scene, key, owner)
    except Exception as e:  # noqa: BLE001 - a click on a list never fails over its picture
        print(f"Fresing: the row's parts could not be shown ({key}): {e}")


# ---------------------------------------------------------------------------
# handlers: the indexes are dropped at load / undo / redo
# ---------------------------------------------------------------------------

@persistent
def _on_file(*_args) -> None:
    drop()


def _ensure_handlers() -> None:
    for lst in (bpy.app.handlers.load_post, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        if not any(getattr(f, "__name__", "") == "_on_file" and getattr(f, "__module__", "") == __name__ for f in lst):
            lst.append(_on_file)


# ---------------------------------------------------------------------------
# every list of a project (tests, the PC check, the tour)
# ---------------------------------------------------------------------------

def owners(scene) -> list:
    """[(row, owner)] – every list of ``ROWS`` in the project, with the property group that holds it (scene settings,
    the welds, nested items such as a cable's contacts, a person's actions)."""
    want = {r.owner for r in ROWS}
    found: list = []
    seen: set = set()

    def walk(pg, depth: int) -> None:
        if pg is None or depth > 3:
            return
        try:
            ident = pg.bl_rna.identifier
            ptr = pg.as_pointer()
        except (AttributeError, ReferenceError):
            return
        if ptr in seen:
            return
        seen.add(ptr)
        if ident in want:
            found.append(pg)
        for p in pg.bl_rna.properties:
            if p.type == "POINTER" and p.fixed_type is not None and p.fixed_type.identifier.startswith("FR"):
                walk(getattr(pg, p.identifier, None), depth + 1)
            elif p.type == "COLLECTION" and p.fixed_type is not None and p.fixed_type.identifier.startswith("FR"):
                coll = getattr(pg, p.identifier, ())
                if len(coll) <= 200:                    # (never the Structure tree's rows)
                    for it in coll:
                        walk(it, depth + 1)

    walk(getattr(scene, "fresing", None), 0)
    walk(getattr(scene, "fresing_welds", None), 0)
    for ob in scene.objects:
        ps = getattr(ob, "fresing_person", None)
        if ps is not None and len(ps.actions):
            walk(ps, 0)
    return [(r, o) for o in found for r in ROWS if r.owner == o.bl_rna.identifier]


# ---------------------------------------------------------------------------
# task 0658: the other way round – every row a part is in ("Find in" on the right-click menu)
# ---------------------------------------------------------------------------

PLACE_PASSES = [0]        # + 1 per ``places_of`` (one pass over the lists' rows, never over every part)


class _Part:
    """What the rows are compared with: the part, everything above it (Blender's parents and the CAD parents – a row
    that holds a sub-assembly holds its parts), their IDs, its groups and the joints and mechanisms that move it."""

    def __init__(self, scene, ob, face: int = -1):
        from . import faces, merged
        self.ob = ob
        chain, x = [], ob
        while x is not None and x not in chain:
            chain.append(x)
            x = x.parent
        cad = build.logical_parent(ob)
        while cad is not None and cad not in chain:
            chain.append(cad)
            cad = build.logical_parent(cad)
        self.chain = chain
        self.names = {o.name for o in chain}
        self.uids = {o.get(build.PROP_UID, o.name) for o in chain if o.get(build.PROP_KIND) in build.MODEL_KINDS}
        self.name = ob.get(build.PROP_NAME, ob.name)
        # a merged object: the member under the click (its own name, ID, group)
        self.member = None
        if merged.is_merged(ob) and face >= 0 and ob.data is not None and face < len(ob.data.polygons):
            sets = merged._sets_of(ob.data)
            k = int(sets[face]) - 1 if face < len(sets) else -1
            st = faces.get_sets(ob.data)
            if 0 <= k < len(st) and st[k].get("member") is not None:
                recs = merged.members_of(ob)
                m = st[k]["member"]
                if 0 <= m < len(recs):
                    now = faces.groups_on(ob)
                    own = next((now[i] for i, s in enumerate(st) if s.get("kind") == merged.KIND
                                and s.get("member") == m and i < len(now)), "")
                    self.member = merged.Member(ob, m, recs[m], own)
                    self.name = recs[m].get("name", self.name)
                    if recs[m].get("uid"):
                        self.uids.add(recs[m]["uid"])
        g = self.member.group if self.member is not None else ob.get(build.PROP_GROUP, "")
        self.group = g or ""
        self.face_groups = self._face_groups(ob)
        self.groups = {self.group, *self.face_groups} - {""}
        # joints: the first joint motion above the part moves it, the ones further up carry it
        s = scene.fresing
        by_motion = {j.motion.name: j.name for j in s.joints if j.motion is not None}
        self.joints: dict = {}
        x = ob.parent
        while x is not None:
            jn = by_motion.get(x.name)
            if jn is not None and jn not in self.joints:
                from ..core.find_in import CARRIES, MOVES
                self.joints[jn] = CARRIES if self.joints else MOVES
            x = x.parent

    def _face_groups(self, ob) -> dict:
        """{group: [face set numbers]} of the faces of this copy painted in another group than the part's own (a
        merged object: those of the member under the click)."""
        from . import faces, merged
        if ob.type != "MESH" or ob.data is None or not faces.has_sets(ob):
            return {}
        sets = faces.get_sets(ob.data)
        now = faces.groups_on(ob)
        own = self.group
        out: dict = {}
        whole = merged.is_merged(ob) and self.member is None    # a merged object, no member known: every member's
        for k, st in enumerate(sets):                           # group other than the object's own is "its faces"
            if k >= len(now) or (st.get("kind") == merged.KIND and not whole):
                continue
            # a member known: only its own sets – a hand-painted set (member None) cannot be told apart per member
            # once painted (its faces left the member's set), so it shows on a right-click on those faces themselves
            if self.member is not None and st.get("member") != self.member.k:
                continue
            g = now[k]
            if g == faces.SAME_AS_PART or not g or g == own or not st.get("faces"):
                continue
            out.setdefault(g, []).append(k)
        return out

    def faces_in(self, ob, sets) -> int:
        from . import faces
        st = faces.get_sets(ob.data)
        return sum(len(st[k].get("faces") or ()) for k in sets if k < len(st))

    def holds(self, *obs) -> bool:
        """One of ``obs`` is the part or a sub-assembly above it."""
        for o in obs:
            o = _alive(o)
            if o is not None and o.name in self.names:
                return True
        return False

    def joint_how(self, names) -> str:
        """MOVES / CARRIES when one of the joints ``names`` moves the part, else ''."""
        hows = [self.joints[n] for n in names if n in self.joints]
        if not hows:
            return ""
        from ..core.find_in import MOVES
        return MOVES if MOVES in hows else hows[0]


def _rule_of(scene, P: _Part) -> int:
    """The sorting rule that caught this part (-1: none, or put in its group by hand) – the one part classified,
    as ``rule_parts`` does for all of them."""
    from ..core import rules as R
    from . import logic, merged
    target = P.member if P.member is not None else P.ob
    if target.get("fr_group_manual"):
        return -1
    rules = logic.rules_from_scene(scene.fresing)
    if not rules:
        return -1
    f = merged.facts(target) if P.member is not None else logic.facts_for_object(target, {})
    return R.classify_one(f, rules)[1]


def places_of(scene, ob, face: int = -1) -> list:
    """Every row of every list that holds the part ``ob`` (``core.find_in.Place``s, not yet sorted): its paint group,
    the groups its painted faces use, the joints and mechanisms that move it, and the rows of ``ROWS`` and the
    animations' steps. ``face``: the polygon under the click (a merged object's member). One pass over the lists'
    rows – a few hundred – and the part's own parents; never a pass over every part (the group index is not used)."""
    from ..core import find_in as F
    PLACE_PASSES[0] += 1
    s = scene.fresing
    P = _Part(scene, ob, face)
    out: list = []

    def add(section, path, label, **kw):
        key = path[-1][0]
        out.append(F.Place(section, key, tuple(path), str(label), part=ob.name, **kw))

    # paint group and painted faces
    gi = {g.name: i for i, g in enumerate(s.groups)}
    if P.group in gi:
        add("group", [("groups", gi[P.group])], P.group)
    for g, sets in P.face_groups.items():
        if g in gi:
            add("faces", [("groups", gi[g])], g, faces=P.faces_in(ob, sets), sets=tuple(sets))
    # joints and mechanisms
    for i, j in enumerate(s.joints):
        how = P.joints.get(j.name)
        if how:
            add("joints", [("joints", i)], j.name, how=how)
    from . import linkages
    for i, m in enumerate(s.mechanisms):
        try:
            if P.holds(*linkages.all_link_objs(m)):
                add("joints", [("mechanisms", i)], m.name, how=F.MOVES)
        except (AttributeError, ReferenceError):
            pass
    for path, label in _list_rows(scene, P):
        add("lists", path, label)
    return out


def _list_rows(scene, P: _Part):
    """[(path, label)] of the rows of ``ROWS``'s lists (and the animations' steps) that hold the part."""
    s = scene.fresing
    L = BY_KEY
    found = []

    def hit(path, item, i, key=None):
        key = key or path[-1][0]
        lab = L[key].label(item, i) if key in L else _label(item, i)
        words = str(getattr(item, "text", "") or "").replace("\\n", " ").strip()
        if key == "callouts" and words:              # a label's own words ("Row 3" says nothing in a menu)
            lab = words
        if key == "rules" and "{" in str(getattr(item, "target", "")) and P.group:
            lab = f"Rule {i + 1} → {P.group}"         # the group the rule made for this part, not its "{part_type}"
        found.append((path, lab))

    def each(coll):
        for i, it in enumerate(coll):
            yield i, it

    # sorting rules and search results
    r = _rule_of(scene, P)
    if 0 <= r < len(s.rules):
        hit([("rules", r)], s.rules[r], r)
    for i, it in each(s.found):
        if it.part_name == P.name:
            hit([("found", i)], it, i)
    # welds
    welds = getattr(scene, "fresing_welds", None)
    if welds is not None:
        for i, it in each(welds.items):
            if P.holds(it.part_a, it.part_b):
                hit([("welds", i)], it, i)
    # cylinders
    from . import cylinders
    for i, it in each(s.cylinders):
        if P.holds(*cylinders.members(it)):
            hit([("cylinders", i)], it, i)
    # closed rings: the two parts that stay together, or the rod between them
    for i, it in each(s.loops):
        got = _loop(scene, it, i)
        if P.holds(*(got["main"] if isinstance(got, dict) else got)):
            hit([("loops", i)], it, i)
    # lead motions: the first row that moves the part (else the lead motion itself)
    from . import lead_motions
    for i, lm in each(s.lead_motions):
        try:
            names = lead_motions.leaf_joints(scene, lm)
        except Exception:  # noqa: BLE001 - a broken lead motion names no joint
            names = []
        if not P.joint_how(names):
            continue
        row = next((k for k, rw in enumerate(lm.rows) if rw.kind != "LEAD" and rw.joint in P.joints), None)
        if row is not None:
            found.append(([("lead", i), ("lead_rows", row)], f"{lm.name}{_SEP}{lm.rows[row].joint}"))
        else:
            hit([("lead", i)], lm, i)
    # the animations' steps
    names = {}
    for i, a in each(s.animations):
        for k, b in each(a.blocks):
            if _step_holds(scene, b, P, names):
                found.append(([("animations", i), ("steps", k)], f"{a.name}{_SEP}{_label(b, k)}"))
    # hoses, cables, drums, tracks, way covers
    from . import flex, tracks, waycover
    for i, it in each(s.flex):
        if P.holds(*flex.parts_of(scene, it)):
            hit([("flex", i)], it, i)
    for i, cb in each(s.cables):
        if P.holds(cb.part):
            hit([("cables", i)], cb, i)
        for k, c in each(cb.contacts):
            car = c.carrier if c.carrier is not None and c.carrier.get(build.PROP_KIND) in build.MODEL_KINDS else None
            if P.holds(c.part, car):
                found.append(([("cables", i), ("contacts", k)], f"{_label(cb, i)}{_SEP}{_label(c, k)}"))
        for k, rd in each(cb.riders):
            if P.holds(*(p.part for p in rd.parts)):
                found.append(([("cables", i), ("riders", k)], f"{_label(cb, i)}{_SEP}{_label(rd, k)}"))
    for i, sp in each(s.spools):
        if P.holds(sp.part, sp.coil):
            hit([("spools", i)], sp, i)
        for k, f in each(sp.followers):
            if f.joint in P.joints:
                found.append(([("spools", i), ("followers", k)], f"{_label(sp, i)}{_SEP}{f.joint}"))
    tags = {(o.get(tracks.TAG), o.get(tracks.ROLE)) for o in P.chain}
    for i, tr in each(s.tracks):
        if (tracks.key_of(tr), "link") in tags or (tracks.key_of(tr), "rider") in tags:
            hit([("tracks", i)], tr, i)
        for k, w in each(tr.wheels):
            if P.holds(w.part):
                found.append(([("tracks", i), ("wheels", k)], f"{_label(tr, i)}{_SEP}{_label(w, k)}"))
    from . import vehicle_rig                               # task 0847a
    for i, vr in each(s.vehicle_rigs):
        if vr.top is not None and P.holds(*vehicle_rig.parts_below(vr.top, scene)):
            hit([("vehicles", i)], vr, i)
    from . import track_ride                                # task 0868a
    for i, tr in each(s.track_rides):
        if tr.top is None or not P.holds(*track_ride.parts_below(tr.top, scene)):
            continue
        hit([("track_rides", i)], tr, i)
        obs = {track_ride._uid(o): o for o in track_ride.parts_below(tr.top, scene)}
        for k, one in enumerate(track_ride.draft(tr)["sets"][:len(tr.sets)]):
            if P.holds(*[obs[u] for u in one["parts"] if u in obs]):
                found.append(([("track_rides", i), ("track_sets", k)], f"{_label(tr, i)}{_SEP}{one['name']}"))
    from . import logic, platforms                          # task 0857e
    for i, pf in each(s.platforms):
        if P.holds(*[o for t in platforms.moved_objs(scene, pf) for o in [t, *logic.descendants(t)]]):
            hit([("platforms", i)], pf, i)
    from . import swashplate                                # task 0857g
    for i, sw in each(s.swashplates):
        if P.holds(*[o for t in swashplate.moved_objs(scene, sw) for o in [t, *logic.descendants(t)]]):
            hit([("swashplates", i)], sw, i)
    for i, wc in each(s.waycovers):
        for k, sec in each(wc.sections):
            if P.holds(*waycover.parts_of(scene, sec)):
                found.append(([("waycovers", i), ("sections", k)], f"{_label(wc, i)}{_SEP}{_label(sec, k)}"))
    # drives (task 0846c)
    for i, dr in each(s.drives):
        if P.holds(dr.thing):
            hit([("drives", i)], dr, i)
    # cut-aways
    for i, cut in each(s.cuts):
        if any((t.kind == "GROUP" and t.name in P.groups) or (t.kind != "GROUP" and P.holds(t.obj))
               for t in cut.targets):
            hit([("cuts", i)], cut, i)
    # lifting
    lift = s.lifting
    for i, cr in each(lift.cranes):
        if P.holds(cr.root):
            hit([("cranes", i)], cr, i)
    for i, ld in each(lift.loads):
        if (ld.kind == "BOX" and P.holds(ld.box)) or (ld.kind != "BOX" and P.holds(*(rr.obj for rr in ld.parts))):
            hit([("loads", i)], ld, i)
        for k, pt in each(ld.points):
            if P.holds(pt.obj):
                found.append(([("loads", i), ("points", k)], f"{_label(ld, i)}{_SEP}{_label(pt, k)}"))
    # visibility sets, the vessel's still parts and thrusters
    for i, vs in each(s.visibility_sets):
        if any(u.uid in P.uids for u in vs.hidden):
            hit([("visibility", i)], vs, i)
    for i, st in each(s.vessel.still):
        if st.uid in P.uids:
            hit([("still", i)], st, i)
    for i, fl in each(s.floating.items):
        if P.holds(fl.obj):
            hit([("floating", i)], fl, i)
    for i, jt in each(s.jets.items):
        if P.holds(jt.part):
            hit([("jets", i)], jt, i)
    for i, th in each(s.vessel_work.thrusters):
        if th.joint in P.joints:
            hit([("thrusters", i)], th, i)
    # labels, trail lines, milling bits, CNC tools, pockets, coolant nozzles
    for key, coll, attr in (("callouts", s.callouts, "part"), ("trails", s.trails, "part"),
                            ("soil", s.soil.parts, "part"), ("bits", s.milling.bits, "obj"), ("tools", s.cnc.tools, "obj"),
                            ("pockets", s.cnc.pockets, "obj"), ("nozzles", s.coolant.nozzles, "obj")):
        for i, it in each(coll):
            if P.holds(getattr(it, attr, None)):
                hit([(key, i)], it, i)
    # people's actions (the few people with something to do)
    from . import people
    for person in people.acting(scene):
        for k, a in each(person.fresing_person.actions):
            if P.holds(a.target_object, a.item):
                found.append(([("person:" + person.name, 0), ("actions", k)],
                              f"{person.name}{_SEP}{_label(a, k)}"))
    return found


_SEP = " › "


def _step_holds(scene, b, P: _Part, cache: dict) -> bool:
    """Does the animation step ``b`` move / show / hide the part? (task 0476b's ``_step`` read the other way)"""
    k = b.kind
    s = scene.fresing
    if k in ("JOINT", "MOTOR"):
        return b.joint in P.joints
    if k == "CYLINDER":
        c = s.cylinders.get(b.cylinder)
        from . import cylinders
        return c is not None and P.holds(*cylinders.members(c))
    if k == "MECHANISM":
        from . import linkages
        m = s.mechanisms.get(b.mechanism)
        return m is not None and P.holds(*linkages.all_link_objs(m))
    if k == "LEAD":
        if b.lead not in cache:
            from . import lead_motions
            lm = s.lead_motions.get(b.lead)
            try:
                cache[b.lead] = lead_motions.leaf_joints(scene, lm) if lm is not None else []
            except Exception:  # noqa: BLE001
                cache[b.lead] = []
        return bool(P.joint_how(cache[b.lead]))
    if k in ("SHOW", "HIDE", "FADE_OUT", "FADE_IN", "SEQUENCE"):
        return bool(b.target_uid) and b.target_uid in P.uids
    if k == "CAMERA_MOVE":                        # task 0854b
        from . import camera_moves
        return any(u and u in P.uids for u in (b.aim_uid, camera_moves.far_uid(b)))
    if k == "DRIVE":                              # task 0846c
        dr = s.drives.get(b.drive)
        return dr is not None and P.holds(dr.thing)
    return False
