"""Task 0760: Split into its bodies / One part again – a part of several bodies in the project.

The split itself is made by the build from the stored import (``core/bodies.py``, ``build.prepare(split=)``): the
model's import settings say which parts are split (the import's tick ``split``, and ``split_names`` = the parts split
or made one again by hand). A right-click Split into its bodies or One part again changes that choice and runs a
model update on the SAME stored import (``reimport.update_model``): nothing is read from the STEP file again, and the
model update's own machinery keeps everything else – unchanged parts keep their objects, and the part and the
sub-assembly it becomes pair as one (``reimport._split_pairs``, same part ID): joints, cylinders, mechanisms, cables,
hoses, poses, saved scenes, animation steps, a place, a free move, hidden and left-out stay on the sub-assembly.
What sits on the part's faces goes to the body under it (``carry_over``): painted faces and the groups picked for the
CAD colours, logos and stickers, labels, the hand-picked material group. The way back puts them on the one part again.

What cannot be carried is named BEFORE the user presses OK (``losses``): the way back loses what hangs on one body
alone (a joint that moves one body, a cable on it …), screens and hand-drawn welds are not moved either way.

Task 0835e: the way back's list is complete by construction. ``_pointing_at`` walks EVERY saved field of the scene that
can hold an object or a part ID (read from the property classes, so a new list is found without an edit here), Blender's
own user map gives the cameras and objects that hang on a body, ``_own_work`` what is stored on the body itself (moved,
hidden, its group, a screen). ``run`` compares the painted faces, labels and logos before and after (``_work``): what is
not there again is said (``ALSO_LOST``). The one part gets a body's group only when all its bodies have it, else the
group the part had before the split (the sub-assembly keeps it as its own ``fr_group_manual``).
"""

from __future__ import annotations

import json

import bpy
import numpy as np

from ..core import bodies as B
from ..core.words import plural
from . import build

SPLIT = build.PROP_SPLIT


# ---------------------------------------------------------------------------------------------------------------------
# what a part is
# ---------------------------------------------------------------------------------------------------------------------

def model_root(ob):
    return build.model_root_of(ob) if ob is not None else None


def is_split(ob) -> bool:
    """A sub-assembly that a part of several bodies became."""
    return ob is not None and ob.get(build.PROP_KIND) == "assembly" and bool(ob.get(SPLIT))


def split_parent(ob):
    """The split sub-assembly a body part belongs to (None: not a body)."""
    if ob is None or ob.get(build.PROP_KIND) != "part":
        return None
    p = build.logical_parent(ob)
    return p if is_split(p) else None


def _cache_info(root) -> dict | None:
    """The model's stored import (tree.json), None when it is gone."""
    import os
    folder = str(root.get("fr_cache", "") or "") if root is not None else ""
    path = os.path.join(folder, "tree.json") if folder else ""
    if not path or not os.path.isfile(path) or not os.path.isfile(os.path.join(folder, "meshes.npz")):
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    except (OSError, ValueError):
        return None


def body_count(ob) -> int:
    """How many parts Split into its bodies makes of this part (0: one body, or not known)."""
    if ob is None or ob.get(build.PROP_KIND) != "part" or ob.type != "MESH":
        return 0
    v = ob.data.get(BODIES_ON_MESH) if ob.data is not None else None
    if isinstance(v, int):
        return v
    return 0


BODIES_ON_MESH = "fr_bodies"         # on a part's mesh: how many bodies a split makes (set at the build)
SOLIDS_ON_MESH = "fr_solids"         # … of them solids (the loose surfaces, when there are any, are one more)


def solid_count(ob) -> int:
    """How many of ``body_count``'s bodies are solids (``LIMIT`` counts these: the loose surfaces always stay one)."""
    n = body_count(ob)
    v = ob.data.get(SOLIDS_ON_MESH) if n else None
    return v if isinstance(v, int) and 0 < v <= n else n


def parts_made(ob) -> tuple:
    """(parts a split makes, solids that go together as "… small pieces") of this part."""
    n, solids = body_count(ob), solid_count(ob)
    small = solids - B.LIMIT if solids > B.LIMIT else 0
    return (n - small + (1 if small else 0)), small


def why_not(ob) -> str:
    """'' when Split into its bodies can run on this part, else the plain reason."""
    if ob is None or ob.get(build.PROP_KIND) != "part":
        return "Pick a part of an imported STEP model"
    if ob.get("fr_merged"):
        return "This part is one object of a merged sub-assembly: its parts cannot be split"
    if not body_count(ob):
        return "This part is one body: there is nothing to split"
    root = model_root(ob)
    from . import import_settings
    if import_settings.settings(root) is None:
        return "Made with an early test version: update the model once (Update to new revision…, the same file)"
    if _cache_info(root) is None:
        return ("Its import's stored data is gone (the import cache was cleared): update the model once with the same "
                "file, then split it")
    return ""


def why_not_join(ob) -> str:
    """'' when One part again can run on this split sub-assembly, else the plain reason."""
    if not is_split(ob):
        return "Pick a part that was split into its bodies"
    root = model_root(ob)
    if _cache_info(root) is None:
        return ("Its import's stored data is gone (the import cache was cleared): update the model once with the same "
                "file, then make it one part again")
    return ""


# ---------------------------------------------------------------------------------------------------------------------
# the choice and the update
# ---------------------------------------------------------------------------------------------------------------------

def set_choice(root, name: str, split: bool) -> dict:
    """Store "split this part name" (or "one part again") on the model; returns the names as they were."""
    from . import import_settings
    from ..core import import_options as IO
    st = import_settings.settings(root)
    if st is None:
        return {}
    was = IO.split_names(st.split_names)
    names = dict(was)
    if bool(st.split) == split:
        names.pop(name, None)                   # the import's tick says the same: no choice of its own needed
    else:
        names[name] = split
    st.split_names = json.dumps(names, sort_keys=True) if names else ""
    return was


def put_back_choice(root, was: dict) -> None:
    from . import import_settings
    st = import_settings.settings(root)
    if st is not None:
        st.split_names = json.dumps(was, sort_keys=True) if was else ""


def run(context, ob, split: bool) -> dict:
    """Split the part ``ob`` (every copy of its name) into its bodies, or make the split sub-assembly ``ob`` one part
    again. Returns the model update's summary; raises ``reimport.UpdateFailed`` (the project is then as it was)."""
    from . import reimport
    root = model_root(ob)
    name = str(ob.get(build.PROP_NAME, ob.name))
    roots = _models(context.scene, ob)
    before = [] if split else _work(context.scene, _all_copies(context.scene, roots, name, "assembly"))
    was = [(r.name, set_choice(r, name, split)) for r in roots]
    try:
        out = reimport.update_model(context, root, str(root.get("fr_cache", "")))
    except Exception:
        for nm, w in was:
            r = bpy.data.objects.get(nm)
            if r is not None:
                put_back_choice(r, w)
        raise
    out["also_lost"] = []
    if before:
        roots = [r for r in build.model_roots(context.scene) if r == out["root"] or r.name in {n for n, _w in was}]
        after = _work(context.scene, _all_copies(context.scene, roots, name, "part"))
        out["also_lost"] = _not_back(before, after)
        for line in out["also_lost"]:
            context.scene.fresing.report_notes.add().text = f"{ALSO_LOST}{line}"
    return out


ALSO_LOST = "Not on the one part: "


def _all_copies(scene, roots, name: str, kind: str) -> list:
    memo: dict = {}
    return [o for o in scene.objects if o.get(build.PROP_KIND) == kind and o.get(build.PROP_NAME) == name
            and (kind != "assembly" or is_split(o)) and build.model_root_of(o, memo) in roots]


def _work(scene, copies) -> list:
    """The user's work that sits on the faces of these copies (split sub-assemblies, or the one parts they became), to
    compare before and after: [(what, name)] with one row per thing – a painted CAD face and its group (per part ID:
    each copy for itself), a logo, a label."""
    from . import faces, logic
    tree = logic.Tree(scene)
    called = _caller(scene, copies[0]) if copies else None
    out: list = []
    holds: set = set()
    seen: set = set()
    for a in copies:
        uid = build.unscoped(str(a.get(build.PROP_UID, "")))
        root = build.model_root_of(a)
        where = (build.uid_scope(root) if root is not None else "", uid)
        for b in (body_parts(a, tree) if is_split(a) else [a]):
            holds.add(b.name)
            bf = body_faces(b.data)
            groups, copy = faces.groups_on(b), faces.get_copy(b)
            for k, st in enumerate(faces.get_sets(b.data)):
                pick = copy.get(st["key"]) or st.get("group") or ""
                if not pick or pick == faces.SAME_AS_PART or k >= len(groups):
                    continue
                for f in st.get("faces", ()):
                    f = bf[f] if bf is not None and f < len(bf) else f
                    out.append(("face", (where, f, groups[k]), called(b)))
            items = [(it, where) for it in b.fresing_decals]
            if b.data.name not in seen:                  # (a logo on every copy is one row of their shared mesh)
                seen.add(b.data.name)
                items += [(it, "every copy") for it in b.data.fresing_decals]
            out += [("logo", (w, it.key), it.name) for it, w in items if not it.lost]
    for sc in bpy.data.scenes:
        for i, c in enumerate(sc.fresing.callouts):
            if c.part is not None and c.part.name in holds:
                out.append(("label", (sc.name, i), c.text.strip() or c.name or "Label"))
    return out


def _not_back(before: list, after: list) -> list[str]:
    """What of ``before`` (``_work``) is not there ``after``, in words."""
    have = {(what, key) for what, key, _name in after}
    words = {"face": "painted faces of {}", "logo": "the logo or sticker \"{}\"", "label": "the label \"{}\""}
    out: list[str] = []
    for what, key, name in before:
        line = words[what].format(name)
        if (what, key) not in have and line not in out:
            out.append(line)
    return out


def film_line(scene) -> str:
    """'' or the line that says the built animation comes off (a model update always takes it off)."""
    from . import animation
    return FILM if animation.has_keys(scene) else ""


FILM = "The built animation is taken off (its steps stay): Build again afterwards"


# ---------------------------------------------------------------------------------------------------------------------
# before OK: what cannot be carried
# ---------------------------------------------------------------------------------------------------------------------

def _models(scene, ob) -> list:
    """The model ``ob`` is in and that model's copies: the choice is made on all of them."""
    from . import copy as copy_mod
    root = model_root(ob)
    return [root] + [r for r in copy_mod.others(scene, root) if r is not root]


def _copies(scene, ob) -> list:
    """Every part / split sub-assembly of the same name that changes with ``ob``: in its model and the model's copies."""
    return _all_copies(scene, _models(scene, ob), ob.get(build.PROP_NAME), ob.get(build.PROP_KIND))


def _caller(scene, ob):
    """How the window and the message call a thing: its name, and its model's too when the model was copied."""
    several = len(_models(scene, ob)) > 1
    memo: dict = {}

    def called(o) -> str:
        name = o.get(build.PROP_NAME, o.name)
        root = build.model_root_of(o, memo) if several else None
        return f"{name} in {root.name}" if root is not None else name

    return called


CARRIED = ("rules", "callouts")     # rows of a body the way back keeps: a sorting rule, a label (it goes to the part)


def losses(scene, ob, split: bool) -> list[str]:
    """Lines naming what the split (or the way back) cannot carry, for the question before OK – over every copy."""
    out: list[str] = []
    from . import part_rows

    def add(line):
        if line not in out:
            out.append(line)

    copies = _copies(scene, ob)
    called = _caller(scene, ob)
    if split:
        memo: dict = {}
        for o in copies:
            name = called(o)
            if len(getattr(o, "fresing_screens", ()) or ()) or len(getattr(o.data, "fresing_screens", ()) or ()):
                add(f"The screens on {name} (place them again)")
            try:
                rows = part_rows.places_of(scene, o)
            except Exception:  # noqa: BLE001 – a list that cannot be read: say nothing of it
                rows = []
            for p in rows:
                if p.key == "welds":                 # a weld sits on the part's faces: they are the bodies' now
                    add(f"{p.label} – the weld on {name} (draw it again on its bodies)")
        where: dict = {}                              # the model -> the part IDs of its copies
        for o in copies:
            if o.get(build.PROP_UID):
                where.setdefault(build.model_root_of(o, memo), set()).add(o.get(build.PROP_UID))
        several = len(_models(scene, ob)) > 1
        for root, uids in where.items():
            for line in _mesh_uses(scene, uids):
                add(f"{line} – in {root.name}" if several else line)
        return out
    # the way back: what hangs on one body alone goes
    from . import logic
    tree = logic.Tree(scene)
    on: dict = {}                                  # a row's label -> the bodies it hangs on (a cylinder: barrel + rod)

    def hangs(label, name):
        names = on.setdefault(label, [])
        if name not in names:
            names.append(name)

    said: set = set()                              # (list, row) the lists' own rows named already
    bodies_of: list = []
    for a in copies:
        kids = _kids(a, tree)
        bodies_of += kids
        try:
            own = {(p.section, p.key, p.path) for p in part_rows.places_of(scene, a)}
        except Exception:  # noqa: BLE001
            own = set()
        for c in kids:
            name = called(c)
            try:
                places = part_rows.places_of(scene, c)
            except Exception:  # noqa: BLE001 – never "nothing is lost" over a list that cannot be read
                add(f"What hangs on {name} could not be read: check its joints, cables and steps yourself")
                continue
            for p in places:
                if p.section in ("group", "faces") or p.key in CARRIED or (p.section, p.key, p.path) in own:
                    continue
                hangs(p.label, name)
                key, i = p.path[0]
                coll = part_rows.BY_KEY[key].coll if key in part_rows.BY_KEY else key
                said.add(("fresing_welds.items" if key == "welds" else coll, i))
        for label, name in _own_work(scene, a, kids, called):
            hangs(label, name)
    for line in _uid_uses(scene, {c.get(build.PROP_UID): called(c) for c in bodies_of if c.get(build.PROP_UID)}):
        add(line)
    for label, name in _pointing_at(scene, bodies_of, said, called) + _objects_on(bodies_of, called):
        hangs(label, name)
    return [f"{label} ({', '.join(names)})" for label, names in on.items()] + out


# ---- everything that names a body (task 0835e) -----------------------------------------------------------------------

WORDS = {                           # a list's row in the window: "<word> "<name>""; a list not here shows its own name
    "joints": "Joint", "cylinders": "Cylinder", "mechanisms": "Mechanism", "loops": "Closed ring", "cables": "Cable", "flex": "Hose",
    "spools": "Drum", "tracks": "Track", "waycovers": "Way cover", "trails": "Trail line", "drives": "Drive", "cuts": "Cut-away",
    "patterns": "Pattern", "exploded_views": "Exploded view", "visibility_sets": "Visibility set",
    "shots": "Saved scene", "loads": "Lifting load", "cranes": "Crane", "items": "Measurement", "bits": "Milling bit",
    "tools": "CNC tool", "pockets": "Tool pocket", "nozzles": "Coolant nozzle", "still": "Vessel motion: stands still",
    "animations": "Animation",
}
SINGLES = {                         # one field, not a list
    "milling.workpiece": "Milling: the workpiece", "milling.finished": "Milling: the finished part",
    "cnc.tool": "CNC machine: the tool", "cnc.workpiece": "CNC machine: the workpiece",
    "cnc.air_nozzle": "CNC machine: the air nozzle",
}
NOT_WORK = {"tree", "found", "report_new", "report_missing", "report_notes", "report_left", "anim_restore_pose",
            "anim_restore_visibility", "cyl_pick_barrel", "cyl_pick_rod", "mech_base",
            "callouts",             # a label goes to the one part (``_labels``)
            "poses"}                # ``_uid_uses`` names these
_FIELDS: dict = {}                  # property class -> its fields that can name an object or a part (``_fields``)


def _fields(cls, chain=()) -> list:
    """[(kind, field, [the row's own])] of a property class: "OBJ" an object, "UID" a text with part IDs, "LIST" /
    "GROUP" rows or a group that hold such fields. Read from the class, so a list added later is found too."""
    key = cls.identifier
    if key in _FIELDS:
        return _FIELDS[key]
    out = []
    for p in cls.properties:
        if p.identifier == "rna_type":
            continue
        if p.type in ("COLLECTION", "POINTER"):
            ft = p.fixed_type
            if ft.identifier == "Object":
                if p.type == "POINTER":
                    out.append(("OBJ", p.identifier, None))
            elif ft.identifier.startswith("FR") and ft.identifier != key and ft.identifier not in chain:
                sub = _fields(ft, chain + (key,))
                if sub:
                    out.append(("LIST" if p.type == "COLLECTION" else "GROUP", p.identifier, sub))
        elif p.type == "STRING" and ("uid" in p.identifier or p.identifier == "target"):
            out.append(("UID", p.identifier, None))
    if not chain:                               # (inside a chain a loop of classes may have been cut short)
        _FIELDS[key] = out
    return out


def _pointing_at(scene, kids, said: set, called) -> list:
    """[(label, body name)] of every saved field of the scene that names one of ``kids`` by object or part ID.
    ``said``: {(list, row)} left out (named already)."""
    by_name = {k.name: called(k) for k in kids}
    by_uid = {k.get(build.PROP_UID): by_name[k.name] for k in kids if k.get(build.PROP_UID)}
    out: list = []

    def label_of(path, field, row) -> str:
        field = field.removesuffix("_uids").removesuffix("_uid")
        if row is None:
            dotted = ".".join([*path, field])
            return SINGLES.get(dotted) or dotted.replace(".", ": ").replace("_", " ").capitalize()
        coll, i, item = row
        word = "Weld" if path and path[0] == "fresing_welds" else WORDS.get(coll, coll.replace("_", " ").capitalize())
        name = str(getattr(item, "name", "") or "")
        return f'{word} "{name}"' if name else f"{word} {i + 1}"

    def walk(pg, fields, path, row):
        for kind, f, sub in fields:
            if f in NOT_WORK or f in ("aim_uid", "far_uid"):          # (a camera step's aim: ``_uid_uses``)
                continue
            v = getattr(pg, f)
            if kind == "LIST":
                listed = f"{path[0]}.{f}" if path and path[0].startswith("fresing_") else f
                for i, it in enumerate(v):
                    if row is None and (listed, i) in said:
                        continue
                    walk(it, sub, [*path, f], row or (f, i, it))
            elif kind == "GROUP":
                walk(v, sub, [*path, f], row)
            elif v:
                hits = [by_name.get(v.name)] if kind == "OBJ" else [by_uid.get(u) for u in v.split("\n")]
                for name in hits:
                    if name is not None:
                        out.append((label_of(path, f, row), name))

    for p in scene.bl_rna.properties:
        if p.identifier.startswith("fresing") and p.type == "POINTER" and p.fixed_type.identifier.startswith("FR"):
            walk(getattr(scene, p.identifier), _fields(p.fixed_type),
                 [] if p.identifier == "fresing" else [p.identifier], None)
    return out


def _objects_on(kids, called) -> list:
    """[(label, body name)] of the user's own objects that hang on a body or aim at it: a camera, a light, a sharp spot,
    a person, an object put there by hand. What the app draws itself (``fr_`` tags) follows its own list's row."""
    from . import cameras
    out = []
    for kid, users in bpy.data.user_map(subset=list(kids)).items():
        for u in sorted(users, key=lambda x: x.name):
            if u.id_type in ("CAMERA", "LIGHT"):
                word = u.id_type.capitalize()
            elif u.id_type != "OBJECT" or u.get(build.PROP_KIND) in build.MODEL_KINDS:
                continue
            elif u.get(cameras.PROP_FOCUS):
                word = "Sharp spot"
            elif u.type in ("CAMERA", "LIGHT"):
                word = u.type.capitalize()
            elif any(k.startswith("fr_") for k in u.keys()):
                continue
            else:
                word = "Object"
            out.append((f'{word} "{u.name}"', called(kid)))
    return out


def _own_work(scene, asm, kids, called) -> list:
    """[(label, body name)] of what the user did to a body itself: moved or placed by hand, hidden or left out alone,
    its own group, a screen on it, a review note about it."""
    from . import joints, logic, place
    moved = joints.free_moves(scene, objs=kids)
    out = []
    manual, _same = joined_group(asm, kids)
    shut = logic.is_hidden(asm) or asm.get(build.PROP_EXCLUDED)
    all_shut = all(logic.is_hidden(k) or k.get(build.PROP_EXCLUDED) for k in kids)
    for k in kids:
        name = called(k)
        if k.name in moved or build.get_mat(k, place.FILE) is not None:
            out.append(("Moved by hand: back to its place in the file", name))
        if not shut and not all_shut:
            if k.get(build.PROP_EXCLUDED):
                out.append(("Left out alone: it shows again", name))
            elif logic.is_hidden(k):
                out.append(("Hidden alone: it shows again", name))
        g = str(k.get("fr_group_manual", "") or "")
        if g != manual:
            out.append((f'Material group "{g}"' if g else "Material group by the rules", name))
        for it in [*k.fresing_screens, *k.data.fresing_screens]:
            out.append((f'Screen "{it.name}"', name))
        if k.get("fr_id"):
            out.append(("Review notes about it", name))
    return out


def joined_group(asm, kids) -> tuple:
    """(the group put in by hand the one part gets, all bodies agree): theirs when every body has the same one – or none
    –, else the one the part had before the split (kept on the sub-assembly by the model update), '' = the rules."""
    picks = {str(k.get("fr_group_manual", "") or "") for k in kids}
    if len(picks) == 1:
        return picks.pop(), True
    was = str(asm.get("fr_group_manual", "") or "")
    s = bpy.context.scene.fresing
    return (was if was and s.groups.get(was) is not None else ""), False


def _uid_uses(scene, uids: dict) -> list:
    """What names a body by its ID outside the part's rows (``part_rows`` has no rows for them): a pose's own move of
    the body, a camera step aiming at it. ``uids``: {uid: name}."""
    out = []
    from . import steps
    s = scene.fresing
    for pose in getattr(s, "poses", ()):
        for q in pose.places:
            if q.uid in uids:
                out.append(f"Pose \"{pose.name}\": its move of {uids[q.uid]}")
    for anim in getattr(s, "animations", ()):
        for b in anim.blocks:
            if steps.camera_mode(b) and getattr(b, "aim_uid", "") in uids:
                out.append(f"Camera step in \"{anim.name}\": it aims at {uids[b.aim_uid]} (aim it again)")
            if steps.camera_mode(b) and b.far_uid in uids:
                out.append(f"Camera step in \"{anim.name}\": its far part is {uids[b.far_uid]} (pick it again)")
    return out


def _mesh_uses(scene, uids: set) -> list:
    """What needs the part as ONE mesh and cannot use a sub-assembly: the milling bit and workpiece, the CNC tool and
    workpiece, a tool of the tool list (pick one of the bodies again after the split)."""
    out = []
    try:
        from . import machining
        m = machining.settings(scene)
        if m.workpiece_uid in uids or m.finished_uid in uids:
            out.append("Milling: it is the workpiece (pick one of its bodies again in 4 Motion > Milling)")
        if any(b.uid in uids for b in m.bits):
            out.append("Milling: it is a bit (pick one of its bodies again in 4 Motion > Milling)")
    except Exception:  # noqa: BLE001 – no milling set-up
        pass
    try:
        from . import gcode
        c = gcode.settings(scene)
        if c.tool_uid in uids or c.workpiece_uid in uids or any(t.uid in uids for t in c.tools):
            out.append("CNC machine: it is a tool or the workpiece (pick one of its bodies again in 4 Motion > "
                       "CNC machine)")
    except Exception:  # noqa: BLE001
        pass
    return out


# ---------------------------------------------------------------------------------------------------------------------
# after the update: what sits on faces goes to the body under it, and back
# ---------------------------------------------------------------------------------------------------------------------

def body_faces(me) -> list | None:
    v = me.get(build.BODY_FACES) if me is not None else None
    if v is None:
        return None
    try:
        return [int(x) for x in v]
    except TypeError:
        return None


def _kids(ob, tree=None) -> list:
    """The parts right under ``ob`` in the CAD tree (a joint's frame in between does not count)."""
    from . import logic
    tree = tree if tree is not None else logic.Tree(bpy.context.scene)
    return [c for c in tree.children(ob) if c.get(build.PROP_KIND) == "part" and c.type == "MESH" and c.data is not None]


def body_parts(ob, tree=None) -> list:
    """The body parts of a split sub-assembly (none for anything else)."""
    return _kids(ob, tree) if is_split(ob) else []


def old_body_parts(ob) -> list:
    """The body parts of the OLD split sub-assembly during a model update: its joints are taken apart (each body right
    under it again) and the old objects the update does not keep are out of the scene already, so a scene's Tree does
    not see them – their own parent does."""
    if not is_split(ob):
        return []
    return [c for c in ob.children if c.get(build.PROP_KIND) == "part" and c.type == "MESH" and c.data is not None]


def not_gone(notes: list, splits: list, joins: list) -> list:
    """The decal report without "… was on X, which is not in the new model" for the parts a split or a join hands on
    (their decals go to the bodies / the one part: ``carry_over``)."""
    names = {o.get(build.PROP_NAME, o.name) for o, _n in splits}
    names |= {k.get(build.PROP_NAME, k.name) for o, _n in joins for k in old_body_parts(o)}
    return [t for t in notes if not (t.endswith("which is not in the new model: it is gone")
                                     and any(f"was on {nm}, which" in t for nm in names))]


def _nearest(parts, local) -> object:
    """The body whose points lie nearest the point (in the sub-assembly's / part's own coordinates)."""
    best, best_d = None, None
    p = np.asarray(local, dtype=np.float64)
    for ob in parts:
        me = ob.data
        n = len(me.vertices)
        if not n:
            continue
        co = np.empty(n * 3, dtype=np.float32)
        me.vertices.foreach_get("co", co)
        d = float(np.min(np.sum((co.reshape(-1, 3) - p) ** 2, axis=1)))
        if best_d is None or d < best_d:
            best, best_d = ob, d
    return best


def _faces_to_bodies(part, kids, done: set, picked: set) -> None:
    """Painted faces and the groups picked for CAD colours: from the part's mesh to its bodies' meshes (``done``: the
    body meshes already written – every copy of the part shares them). ``picked``: the CAD colours that have a group
    picked on any copy. A body drawn in such a colour all over has no set for it (it is the body's own colour now): its
    faces get the picked group as painted faces (task 0835e; before, the pick was gone)."""
    from . import faces
    old_sets = faces.get_sets(part.data)
    copy = faces.get_copy(part)
    if not old_sets and not copy:
        return
    for body in kids:
        bf = body_faces(body.data)
        if bf is None:
            continue
        if body.data.name not in done:
            done.add(body.data.name)
            local = {f: i for i, f in enumerate(bf)}
            new_sets = faces.get_sets(body.data)
            by_key = {st["key"]: st for st in new_sets}
            for st in old_sets:
                if st.get("kind") == "cad" and st["key"] in by_key:
                    by_key[st["key"]]["group"] = st.get("group", "")
            hand = []
            for st in old_sets:
                pick = st.get("kind") == "cad" and st["key"] in picked and st["key"] not in by_key
                if st.get("kind") != "hand" and not pick:
                    continue
                got = [local[f] for f in st.get("faces", ()) if f in local]
                if got:
                    hand.append(dict(st, kind="hand", group=st.get("group") or faces.SAME_AS_PART, faces=got))
            painted = {f for st in hand for f in st["faces"]}
            for st in new_sets:
                st["faces"] = [f for f in st["faces"] if f not in painted]
            faces._write(body.data, new_sets + hand)
        keys = {st["key"] for st in faces.get_sets(body.data)}
        own = {k: v for k, v in copy.items() if k in keys}
        if body.get(build.PROP_COLOR) != part.get(build.PROP_COLOR) and part.get(build.PROP_GROUP):
            for st in old_sets:                  # "as the rest of the part": the part's look, not this body's colour
                pick = own.get(st["key"]) or st.get("group")
                if st["key"] in keys and pick == faces.SAME_AS_PART:
                    own[st["key"]] = part[build.PROP_GROUP]
        faces._put_copy(body, own)
        faces.link_slots(body)


def _faces_to_part(copies: list) -> None:
    """The way back: painted faces of the bodies onto the one part's mesh, on every copy. ``copies``: [(bodies, part)]
    whose parts share one mesh.

    A set keeps what it had: its group on every copy, and the group it has on one copy only. Sets that look the same
    on every copy become one again (a painted set that the split cut over two bodies). A CAD colour whose bodies got
    different groups keeps each body's look: those faces become a set painted by hand."""
    from . import faces
    me = copies[0][1].data
    new_sets = faces.get_sets(me)
    by_key = {st["key"]: st for st in new_sets if st.get("kind") == "cad"}
    slots: dict = {}                               # the body (its faces on the part) -> {copy number: its object}
    for c, (kids, _part) in enumerate(copies):
        for body in kids:
            bf = body_faces(body.data)
            if bf:
                slots.setdefault(tuple(bf), {})[c] = body
    in_cad = {f for st in by_key.values() for f in st["faces"]}
    choices: list = [{} for _c in copies]          # per copy {set key: group}
    rows: dict = {}                                # hand: (group, choices of single copies), cad: its key -> [row]
    for bf, obs in slots.items():
        first = next(iter(obs.values()))
        for k, st in enumerate(faces.get_sets(first.data)):
            got = [bf[f] for f in st.get("faces", ()) if 0 <= f < len(bf)]
            if not got or st.get("kind") not in ("hand", "cad"):
                continue
            own = tuple((c, g) for c, ob in sorted(obs.items()) if (g := faces.get_copy(ob).get(st["key"])))
            cad = st["kind"] == "cad"
            base = st.get("group", "") or ("" if cad else faces.SAME_AS_PART)
            rows.setdefault(st["key"] if cad else (base, own), []).append((base, own, got, obs, k, cad))
    hand: dict = {}
    by_hand = {f for found in rows.values() for row in found if not row[5] for f in row[2]}
    for key, found in rows.items():
        base, own = found[0][:2]
        cad = found[0][5]
        got = {f for row in found for f in row[2]}
        # one look for a whole CAD colour: it is that colour's group again (faces painted over left out; a body that is
        # this colour all over has no set for it, and would take the look of the others: then it is not the whole)
        whole = next((q for q, st in by_key.items() if (q == key and set(st["faces"]) - by_hand == got if cad
                                                       else set(st["faces"]) == got)), None)
        if whole is not None and all(row[:2] == (base, own) for row in found):
            by_key[whole]["group"] = "" if base == faces.SAME_AS_PART and not cad else base
            for c, g in own:
                choices[c][whole] = g
            continue
        for base, own, got, obs, k, cad in found:
            if cad and not base and not own:
                continue                           # the rules decide: it stays the file's colour
            now = dict(own)
            for c, ob in obs.items():              # each copy keeps the look its body has now
                g = now.get(c) or base
                if cad and not g:
                    drawn = faces.groups_on(ob)
                    now[c] = drawn[k] if k < len(drawn) else faces.SAME_AS_PART
                elif g == faces.SAME_AS_PART and in_cad.intersection(got) and ob.get(build.PROP_GROUP):
                    now[c] = ob[build.PROP_GROUP]
            hand.setdefault((base or faces.SAME_AS_PART, tuple(sorted(now.items()))), []).extend(got)
    if not hand and not rows:
        return
    painted = {f for got in hand.values() for f in got}
    for st in new_sets:
        st["faces"] = [f for f in st["faces"] if f not in painted]
    for (base, own), got in hand.items():
        key = faces._new_key(new_sets)
        new_sets.append({"key": key, "kind": "hand", "color": "", "look": "", "group": base, "faces": sorted(set(got))})
        for c, g in own:
            choices[c][key] = g
    faces._write(me, new_sets)
    keys = {st["key"] for st in faces.get_sets(me)}
    for (_kids_, part), copy in zip(copies, choices):
        faces._put_copy(part, {k: v for k, v in copy.items() if k in keys})
        faces.link_slots(part)


def _decals(src_parts, targets, seen_meshes: set) -> list[str]:
    """Logos and stickers of the old part(s) onto the target part whose face is under them (``seen_meshes``: old
    meshes whose decals were handed on already – every copy shares them)."""
    from . import decals
    notes = []
    touched = []
    for src in src_parts:
        sources = []
        if src.data is not None and src.data.name not in seen_meshes:
            seen_meshes.add(src.data.name)
            sources += [(it, "data") for it in src.data.fresing_decals]
        sources += [(it, "ob") for it in src.fresing_decals]
        for it, where in sources:
            placed = False
            for t in targets:
                coll = t.data.fresing_decals if where == "data" else t.fresing_decals
                n = coll.add()
                n.key = it.key
                decals.copy_settings(it, n)
                if decals.relocate(n, t.data):
                    decals._set_quiet(n, "lost", False)
                    decals.rebuild(n)
                    touched.append(t)
                    placed = True
                    break
                coll.remove(len(coll) - 1)
            if not placed and targets:
                t = targets[0]
                coll = t.data.fresing_decals if where == "data" else t.fresing_decals
                n = coll.add()
                n.key = it.key
                decals.copy_settings(it, n)
                decals._set_quiet(n, "lost", True)
                decals.rebuild(n)
                touched.append(t)
                notes.append(f"Decal '{n.name}': its spot is on no part now, it is off until you place it again "
                             "(3 Looks > Logos & stickers > Move with the mouse)")
    if touched:
        decals.sync(list({t.name: t for t in touched}.values()))
    return notes


def _labels(old_to_targets: dict) -> None:
    """Labels on an old part go to the target nearest their point (the point stays where it was)."""
    for sc in bpy.data.scenes:
        for c in sc.fresing.callouts:
            part = c.part
            if part is None:
                continue
            targets = old_to_targets.get(part.name)
            if targets is None:
                continue
            got = _nearest(targets, c.local) if len(targets) > 1 else targets[0]
            if got is not None:
                c.part = got


def carry_over(scene, splits: list, joins: list) -> list[str]:
    """After a model update: ``splits`` = [(old part, new split sub-assembly)], ``joins`` = [(old split sub-assembly,
    new part)]. Returns notes for the report."""
    from . import faces, logic
    tree = logic.Tree(scene)
    notes: list[str] = []
    labels: dict = {}
    done: set = set()
    seen: set = set()
    named: set = set()
    picked: dict = {}                              # an old part's mesh -> its CAD colours with a group picked
    for old, _new in splits:
        if old.type == "MESH" and old.data is not None:
            keys = picked.setdefault(old.data.name, {st["key"] for st in faces.get_sets(old.data) if st.get("group")})
            keys.update(faces.get_copy(old))
    for old, new in splits:
        kids = _kids(new, tree)
        if not kids or old.type != "MESH" or old.data is None:
            continue
        _faces_to_bodies(old, kids, done, picked[old.data.name])
        manual = old.get("fr_group_manual")
        if manual:
            for k in kids:
                k["fr_group_manual"] = manual
        notes += _decals([old], kids, seen)
        labels[old.name] = kids
        labels[new.name] = kids
        nm = new.get(build.PROP_NAME, new.name)
        if nm not in named:
            named.add(nm)
            notes.append(f"{nm} is split into {plural(len(kids), 'part')}, one per body")
    by_mesh: dict = {}
    to_hide = []
    for old, new in joins:
        if new.type == "MESH" and new.data is not None:
            by_mesh.setdefault(new.data.name, []).append((old_body_parts(old), new))
    for copies in by_mesh.values():
        _faces_to_part(copies)
    for old, new in joins:
        kids = old_body_parts(old)
        if new.type != "MESH" or new.data is None:
            continue
        manual, _same = joined_group(old, kids)
        if manual:
            new["fr_group_manual"] = manual
        elif "fr_group_manual" in new:
            del new["fr_group_manual"]
        if kids and all(logic.is_hidden(k) or k.get(build.PROP_EXCLUDED) for k in kids):
            to_hide.append(new)                  # every body hidden one by one: the part is hidden too
        notes += _decals(kids, [new], seen)
        for k in kids:
            labels[k.name] = [new]
        labels[old.name] = [new]
        nm = new.get(build.PROP_NAME, new.name)
        if nm not in named:
            named.add(nm)
            notes.append(f"{nm} is one part again")
    if to_hide:
        logic.set_hidden_many(to_hide, True, tree)
    _labels(labels)
    return notes


def mark_meshes(prep) -> None:
    """On every part mesh of a build: how many bodies a split makes (``body_count``; the right-click menu reads it)."""
    for mid, me in prep.mesh_blocks.items():
        if not (0 <= mid < len(prep.meshes_meta)):
            continue
        meta = prep.meshes_meta[mid]
        k = B.bodies_of(meta)
        if k:
            me[BODIES_ON_MESH] = int(k)
            loose = B._loose_index(meta)
            me[SOLIDS_ON_MESH] = int(k - 1) if 0 <= loose < k else int(k)
        else:
            for key in (BODIES_ON_MESH, SOLIDS_ON_MESH):
                if key in me:
                    del me[key]
