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
    from . import copy as copy_mod, reimport
    root = model_root(ob)
    name = str(ob.get(build.PROP_NAME, ob.name))
    roots = [root] + [r for r in copy_mod.others(context.scene, root) if r is not root]   # a copied model splits too
    was = [(r.name, set_choice(r, name, split)) for r in roots]
    try:
        return reimport.update_model(context, root, str(root.get("fr_cache", "")))
    except Exception:
        for nm, w in was:
            r = bpy.data.objects.get(nm)
            if r is not None:
                put_back_choice(r, w)
        raise


# ---------------------------------------------------------------------------------------------------------------------
# before OK: what cannot be carried
# ---------------------------------------------------------------------------------------------------------------------

def _copies(scene, ob) -> list:
    """Every part / split sub-assembly of the same model and name (they split together)."""
    root = model_root(ob)
    name = ob.get(build.PROP_NAME)
    kind = ob.get(build.PROP_KIND)
    memo: dict = {}
    return [o for o in scene.objects if o.get(build.PROP_KIND) == kind and o.get(build.PROP_NAME) == name
            and (kind != "assembly" or is_split(o)) and build.model_root_of(o, memo) == root]


CARRIED = ("rules", "callouts")     # rows of a body the way back keeps: a sorting rule, a label (it goes to the part)


def losses(scene, ob, split: bool) -> list[str]:
    """Lines naming what the split (or the way back) cannot carry, for the question before OK – over every copy."""
    out: list[str] = []
    from . import part_rows

    def add(line):
        if line not in out:
            out.append(line)

    copies = _copies(scene, ob)
    if split:
        for o in copies:
            name = o.get(build.PROP_NAME, o.name)
            if len(getattr(o, "fresing_screens", ()) or ()) or len(getattr(o.data, "fresing_screens", ()) or ()):
                add(f"The screens on {name} (place them again)")
            try:
                rows = part_rows.places_of(scene, o)
            except Exception:  # noqa: BLE001 – a list that cannot be read: say nothing of it
                rows = []
            for p in rows:
                if p.key == "welds":                 # a weld sits on the part's faces: they are the bodies' now
                    add(f"{p.label} – the weld on {name} (draw it again on its bodies)")
        for line in _mesh_uses(scene, {o.get(build.PROP_UID) for o in copies} - {None}):
            add(line)
        return out
    # the way back: what hangs on one body alone goes
    from . import logic
    tree = logic.Tree(scene)
    on: dict = {}                                  # a row's label -> the bodies it hangs on (a cylinder: barrel + rod)
    for a in copies:
        kids = _kids(a, tree)
        try:
            own = {(p.section, p.key, p.path) for p in part_rows.places_of(scene, a)}
        except Exception:  # noqa: BLE001
            own = set()
        for c in kids:
            try:
                places = part_rows.places_of(scene, c)
            except Exception:  # noqa: BLE001
                continue
            for p in places:
                if p.section in ("group", "faces") or p.key in CARRIED or (p.section, p.key, p.path) in own:
                    continue
                names = on.setdefault(p.label, [])
                if c.get(build.PROP_NAME, c.name) not in names:
                    names.append(c.get(build.PROP_NAME, c.name))
        uids = {c.get(build.PROP_UID): c.get(build.PROP_NAME, c.name) for c in kids if c.get(build.PROP_UID)}
        for line in _uid_uses(scene, uids):
            add(line)
    return [f"{label} ({', '.join(names)})" for label, names in on.items()] + out


def _uid_uses(scene, uids: dict) -> list:
    """What names a body by its ID outside the part's rows (``part_rows`` has no rows for them): a pose's own move of
    the body, a camera step aiming at it. ``uids``: {uid: name}."""
    out = []
    s = scene.fresing
    for pose in getattr(s, "poses", ()):
        for q in pose.places:
            if q.uid in uids:
                out.append(f"Pose \"{pose.name}\": its move of {uids[q.uid]}")
    for anim in getattr(s, "animations", ()):
        for b in anim.blocks:
            if b.kind == "CAMERA" and getattr(b, "aim_uid", "") in uids:
                out.append(f"Camera step in \"{anim.name}\": it aims at {uids[b.aim_uid]} (aim it again)")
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


def _faces_to_bodies(part, kids, done: set) -> None:
    """Painted faces and the groups picked for CAD colours: from the part's mesh to its bodies' meshes (``done``: the
    body meshes already written – every copy of the part shares them)."""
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
                if st.get("kind") != "hand":
                    continue
                got = [local[f] for f in st.get("faces", ()) if f in local]
                if got:
                    hand.append(dict(st, faces=got))
            painted = {f for st in hand for f in st["faces"]}
            for st in new_sets:
                st["faces"] = [f for f in st["faces"] if f not in painted]
            faces._write(body.data, new_sets + hand)
        keys = {st["key"] for st in faces.get_sets(body.data)}
        faces._put_copy(body, {k: v for k, v in copy.items() if k in keys})
        faces.link_slots(body)


def _faces_to_part(kids, part, done: set) -> None:
    """The way back: painted faces of the bodies onto the one part's mesh (``done``: part meshes already written)."""
    from . import faces
    copy: dict = {}
    for body in kids:
        copy.update(faces.get_copy(body))
    if part.data.name in done:
        keys = {st["key"] for st in faces.get_sets(part.data)}
        faces._put_copy(part, {k: v for k, v in copy.items() if k in keys})
        faces.link_slots(part)
        return
    done.add(part.data.name)
    new_sets = faces.get_sets(part.data)
    by_key = {st["key"]: st for st in new_sets}
    hand = []
    seen = set()
    for body in kids:
        bf = body_faces(body.data)
        if bf is None:
            continue
        if body.data.name in seen:
            continue
        seen.add(body.data.name)
        for st in faces.get_sets(body.data):
            if st.get("kind") == "cad" and st["key"] in by_key and st.get("group"):
                by_key[st["key"]]["group"] = st["group"]
            elif st.get("kind") == "hand":
                got = [bf[f] for f in st.get("faces", ()) if 0 <= f < len(bf)]
                if got:
                    hand.append(dict(st, faces=got, key=f"{st['key']}~{len(hand)}"))
    if not hand and not copy:
        return
    painted = {f for st in hand for f in st["faces"]}
    for st in new_sets:
        st["faces"] = [f for f in st["faces"] if f not in painted]
    faces._write(part.data, new_sets + hand)
    keys = {st["key"] for st in faces.get_sets(part.data)}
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
    from . import logic
    tree = logic.Tree(scene)
    notes: list[str] = []
    labels: dict = {}
    done: set = set()
    seen: set = set()
    named: set = set()
    for old, new in splits:
        kids = _kids(new, tree)
        if not kids or old.type != "MESH" or old.data is None:
            continue
        _faces_to_bodies(old, kids, done)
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
    for old, new in joins:
        kids = old_body_parts(old)
        if new.type != "MESH" or new.data is None:
            continue
        _faces_to_part(kids, new, done)
        manual = next((k.get("fr_group_manual") for k in kids if k.get("fr_group_manual")), None)
        if manual:
            new["fr_group_manual"] = manual
        notes += _decals(kids, [new], seen)
        for k in kids:
            labels[k.name] = [new]
        labels[old.name] = [new]
        nm = new.get(build.PROP_NAME, new.name)
        if nm not in named:
            named.add(nm)
            notes.append(f"{nm} is one part again")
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
