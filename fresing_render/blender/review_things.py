"""Lasting ids on a real project and its review folder (task 0776, review RV0; study 0749 DESIGN sections 2, 8, 12).

Where each kind keeps its id (one custom property; nothing else of the project changes):

| kind | holder | key |
| --- | --- | --- |
| joint | its motion helper (an object) | ``fr_joint_id`` (``animation.JOINT_ID``, task 0422 – the same id its hand keys go by) |
| animation step | the step | ``fr_step_id`` (``core/hand_keys.STEP_ID``) |
| part, sub-assembly | the object | ``fr_id`` beside its CAD path ``fr_uid`` (a link also keeps the CAD place) |
| cylinder, mechanism, lead motion, lead motion row, animation, saved scene, pose, material group, label | the list item | ``fr_id`` |
| camera | the object | ``fr_id`` |

* **Given late** (rule L1): by ``link_to`` the first time something links to a thing, and – for joints, cylinders,
  mechanisms, lead motions and their rows, cameras – at every save (``give_all`` in ``save_pre``: an old project opens
  unchanged and gets its ids at its first save). A project that may not be written (from a newer app, open read-only)
  never gets ids (``may_write``).
* **Kept**: a rename keeps them (they are not names); a model update carries the joints', cylinders' and mechanisms' in
  the descriptions it builds them again from (``joints.to_specs`` / ``cylinders.to_spec`` / ``linkages.to_spec`` key
  ``"id"``), and a part's late id goes to the new revision's part with its other settings (``reimport._carry_over``);
  a cylinder the app builds again (``cylinders.rebuild``) keeps its own; lead motions, labels and cameras are not made
  again by an update.
* **Copies get their own**: a paste (``copy.py``), Use this set-up on… (``same_setup.py``) never carry an id; a copy
  that does (Blender's duplicate, a list item copied whole) counts as having none – the earlier thing keeps it (objects:
  the smaller ``session_uid``, made first in this session; list items: the earlier in the list) – and gets its own at
  the next save or link.
* **Undo**: an id written after the last undo step (at a save, by a link outside a button) is not in that step – undo
  would take it away and the next save would give another. ``REMEMBER`` holds every id written this session by what
  undo keeps (an object's ``session_uid``; a list item's name and place) and ``undo_post`` / ``redo_post`` put it back
  where the thing lost it and nothing else holds it.

The review folder: ``folder()`` = ``<project>_review`` beside the open ``.blend``; ``store(scene)`` = its
``core/review_store.Store`` as this PC's writer (``who()``, kept in ``<config>/fresing_review.json``); the project's
only stamp is ``fr_review`` = the folder's project id. Task 0835h: ``store`` hands out this project's own folder only
(``state`` says whose the folder beside it is and what can be done, ``solve`` does it), and Save As under a new name
copies the notes along under an id of their own. The Client view reads nothing from it (task 0776: not yet).
"""

from __future__ import annotations

import getpass
import json
import os

import bpy
from bpy.app.handlers import persistent

from ..core import review_store as S
from ..core import review_things as T

FR_ID = "fr_id"
JOINT_ID = "fr_joint_id"                 # = animation.JOINT_ID (a test holds them equal)
STEP_ID = "fr_step_id"                   # = core/hand_keys.STEP_ID
PART_UID = "fr_uid"                      # = build.PROP_UID
PART_NAME = "fr_name"                    # = build.PROP_NAME
STAMP = "fr_review"                      # on the scene: the review folder's project id
WHO_FILE = "fresing_review.json"
LISTS = {"cylinder": "cylinders", "mechanism": "mechanisms", "lead": "lead_motions", "animation": "animations",
         "scene": "shots", "pose": "poses", "group": "groups", "label": "callouts"}
AT_SAVE = ("joint", "cylinder", "mechanism", "lead", "lead_row", "camera")
REMEMBER: dict = {}                      # what undo keeps of a thing -> the id written for it this session
_WHO: dict = {}


# ------------------------------------------------------------------------------------------------ holders

def _holder(kind: str, ref):
    """(the datablock or list item that carries the id, its key)."""
    if kind == "joint":
        return getattr(ref, "motion", None), JOINT_ID
    if kind == "step":
        return ref, STEP_ID
    return ref, FR_ID


def _read(h, key) -> str:
    if h is None:
        return ""
    try:
        v = h.get(key)
    except (AttributeError, TypeError, ReferenceError):
        return ""
    return v if T.is_id(v) else ""


def id_of(kind: str, ref) -> str:
    """The id the thing holds ('' = none; a copy's is still returned here – ``things`` decides who keeps it)."""
    return _read(*_holder(kind, ref))


def _name(kind: str, ref) -> str:
    if kind in T.PART_KINDS:
        return str(ref.get(PART_NAME) or ref.name)
    if kind == "label":
        return ref.text
    if kind == "lead_row":
        return ref.joint
    if kind == "step":
        return ref.name or (f"{ref.kind.title()} {ref.joint}".strip() if getattr(ref, "joint", "") else ref.kind.title())
    return ref.name


def _scene_of(scene):
    return scene if scene is not None else bpy.context.scene


def _rows(scene, kind: str, inside=None) -> list:
    """(ref, inside, order) of every thing of ``kind`` – order: which of two copies came first."""
    s = scene.fresing
    if kind == "joint":
        return [(j, None, i) for i, j in enumerate(s.joints) if j.motion is not None]
    if kind == "step":
        anims = [inside] if inside is not None else list(s.animations)
        return [(b, a, (k, i)) for k, a in enumerate(anims) for i, b in enumerate(a.blocks)]
    if kind == "lead_row":
        leads = [inside] if inside is not None else list(s.lead_motions)
        return [(r, lm, (k, i)) for k, lm in enumerate(leads) for i, r in enumerate(lm.rows)]
    if kind == "camera":
        return [(o, None, o.session_uid) for o in scene.objects if o.type == "CAMERA"]
    if kind in T.PART_KINDS:
        want_mesh = kind == "part"
        return [(o, None, o.session_uid) for o in scene.objects
                if o.get(PART_UID) and (o.type == "MESH") == want_mesh]
    if kind == "function":
        return []
    return [(x, None, i) for i, x in enumerate(getattr(s, LISTS[kind]))]


OBJECT_KINDS = ("joint", "camera") + T.PART_KINDS


def things(scene, kind: str, inside=None, sure: bool = True) -> list:
    """Every thing of ``kind`` as ``core/review_things.Thing`` – a copy's id taken as none (``T.unique``): of two
    objects the one made first in this session keeps it; of two list items the one it was written on this session
    (same content), else the earlier in the list. ``sure=False`` (finding a link): two list items holding one id both
    keep it, so the link says it cannot tell (a list item copied whole carries nothing that tells the original)."""
    if kind == "function":
        from ..core import functions
        return [T.Thing("function", f.id, f.title, f) for f in functions.FUNCTIONS.values()]
    rows = _rows(scene, kind, inside)
    if kind in OBJECT_KINDS:
        return T.unique([T.Thing(kind, id_of(kind, r), _name(kind, r), r, ins, order) for r, ins, order in rows])
    out = []
    for r, ins, order in rows:
        tid = id_of(kind, r)
        mine = 1
        if tid and kind not in ("cylinder", "mechanism"):
            k = _key(scene, kind, r, ins)
            mine = 0 if k is not None and REMEMBER.get((kind,) + k) == tid else 1
        out.append(T.Thing(kind, tid, _name(kind, r), r, ins, (mine, order)))
    if not sure:
        return out
    return T.unique(out)


def _own_id(scene, kind: str, ref, inside=None) -> str:
    """The id ``ref`` holds as its OWN ('' when it holds none or a copy of an earlier thing's)."""
    if not id_of(kind, ref):
        return ""
    for t in things(scene, kind, inside):
        if t.ref == ref:
            return t.id
    return ""


def _key(scene, kind: str, ref, inside=None):
    """What undo keeps of the thing (for ``REMEMBER``): an object's session id; a list item's name and place."""
    try:
        if kind in ("joint",):
            return ("ob", ref.motion.session_uid)
        if kind in ("camera",) + T.PART_KINDS:
            return ("ob", ref.session_uid)
        if kind in ("cylinder", "mechanism") and getattr(ref, "frame", None) is not None:
            return ("ob", ref.frame.session_uid, kind)
        return ("item", scene.session_uid, _container(scene, kind, ref, inside), _name(kind, ref), _fp(ref))
    except (StopIteration, AttributeError, KeyError, ReferenceError):
        return None


def _container(scene, kind: str, ref, inside=None):
    """Which list a list item is in: the kind's own list, or (rows, steps) the place of its lead motion / animation."""
    if kind not in T.INSIDE:
        return (kind,)
    lst = scene.fresing.lead_motions if kind == "lead_row" else scene.fresing.animations
    attr = "rows" if kind == "lead_row" else "blocks"
    if inside is None:
        inside = next(x for x in lst if any(r == ref for r in getattr(x, attr)))
    return (kind, next(i for i, x in enumerate(lst) if x == inside))


_SKIP = {"rna_type", FR_ID, STEP_ID, JOINT_ID}


def _fp(item, depth: int = 0):
    """What a list item holds, apart from its name and its id: two items with the same name and content are the same
    as far as undo can tell (a list item has no identity of its own across an undo)."""
    out = []
    for p in item.bl_rna.properties:
        k = p.identifier
        if k in _SKIP or "name" in k or k.startswith("_"):
            continue
        try:
            v = getattr(item, k)
        except (AttributeError, TypeError):
            continue
        if p.type == "COLLECTION":
            if depth == 0:
                out.append((k, tuple(_fp(x, 1) for x in v)))
            continue
        if p.type == "POINTER":
            out.append((k, v.name if isinstance(v, bpy.types.ID) else None))
            continue
        if getattr(p, "is_array", False) or getattr(p, "array_length", 0):
            v = tuple(round(x, 5) if isinstance(x, float) else x for x in v)
        elif isinstance(v, float):
            v = round(v, 5)
        out.append((k, v))
    for k in item.keys():
        if k in _SKIP or "name" in k or k.startswith("_"):
            continue
        v = item.get(k)
        if isinstance(v, (int, float, str, bool)):
            out.append(("[" + k, round(v, 5) if isinstance(v, float) else v))
    return hash(tuple(out))


def _write(scene, kind: str, ref, value: str, inside=None) -> None:
    h, key = _holder(kind, ref)
    h[key] = value
    k = _key(scene, kind, ref, inside)
    if k is not None:
        REMEMBER[(kind,) + k] = value


def give_id(scene, kind: str, ref, inside=None, wanted: str = "") -> str:
    """Rule L1: the thing's own id, made now when it has none (or holds a copy of an earlier thing's). ``wanted``:
    the id a link already holds for it (the user said "yes, this one") – used when nothing else holds it."""
    scene = _scene_of(scene)
    own = _own_id(scene, kind, ref, inside)
    if own:                                   # its own id is never replaced: its other links go by it
        return own
    if kind in ("function",) or _holder(kind, ref)[0] is None:
        return own
    if wanted and T.is_id(wanted) and not any(t.id == wanted for t in things(scene, kind, None if kind not in T.INSIDE
                                                                                         else inside, sure=False)):
        value = wanted
    else:
        value = T.new_id()
    _write(scene, kind, ref, value, inside)
    return value


# ------------------------------------------------------------------------------------------------ links

def cad_place(ob) -> list:
    from . import build
    return [round(float(x), 5) for x in build.cad_basis(ob).translation]


def link_to(scene, kind: str, ref, inside=None, field: str = "", give: bool = True) -> dict:
    """A link to the scene's thing ``ref``; gives it its id (rule L1) unless ``give`` is False (a project open
    read-only: the link holds the id the thing has, or only its name)."""
    scene = _scene_of(scene)
    give = give and may_write()
    if kind in T.PART_KINDS:
        pid = give_id(scene, kind, ref) if give else _own_id(scene, kind, ref)
        return T.part_link(kind, ref.get(PART_UID, ""), pid, cad_place(ref), _name(kind, ref))
    if kind == "function":
        return T.link("function", ref.id, ref.title, field=field)
    ins = None
    if kind in T.INSIDE:
        if inside is None:
            lst = scene.fresing.animations if kind == "step" else scene.fresing.lead_motions
            attr = "blocks" if kind == "step" else "rows"
            inside = next(x for x in lst if any(r == ref for r in getattr(x, attr)))
        ik = T.INSIDE[kind]
        ins = T.link(ik, give_id(scene, ik, inside) if give else _own_id(scene, ik, inside), _name(ik, inside))
    tid = give_id(scene, kind, ref, inside) if give else _own_id(scene, kind, ref, inside)
    return T.link(kind, tid, _name(kind, ref), ins, field)


class Look:
    """The scene's parts read once for many part links: by late id, by CAD path, and their names when asked."""

    def __init__(self, scene):
        self.scene = scene
        self.by_pid: dict = {}
        self.by_uid: dict = {}
        self._names = None
        for o in scene.objects:
            uid = o.get(PART_UID)
            if not uid:
                continue
            self.by_uid.setdefault(str(uid), []).append(o)
            pid = o.get(FR_ID)
            if T.is_id(pid):
                self.by_pid.setdefault(pid, []).append(o)

    def names(self) -> dict:
        if self._names is None:
            self._names = {}
            for obs in self.by_uid.values():
                for o in obs:
                    self._names.setdefault(str(o.get(PART_NAME) or o.name), []).append(o)
        return self._names


def _parts_for(look: Look, lk: dict) -> list:
    """The candidate parts of a part link (only these are read further: a link costs no pass over 100,000 parts)."""
    obs: dict = {}
    for o in look.by_pid.get(lk.get("pid") or "\0", []) + look.by_uid.get(lk.get("id") or "\0", []):
        obs[o.session_uid] = o
    if not lk.get("pid") and not lk.get("id"):
        for o in look.names().get(lk.get("name", ""), []):
            obs[o.session_uid] = o
    # every holder of the link's late id takes part in "who keeps it" (copies), not only the candidates
    holders = {o.session_uid: o for obs_ in look.by_pid.values() for o in obs_ if T.is_id(o.get(FR_ID))
               and o.get(FR_ID) == lk.get("pid")}
    obs.update(holders)
    kind = lk["kind"]
    parts = [T.Part("part" if o.type == "MESH" else "assembly", o.get(FR_ID) if T.is_id(o.get(FR_ID)) else "",
                    str(o.get(PART_UID, "")), cad_place(o), str(o.get(PART_NAME) or o.name), o, o.session_uid)
             for o in obs.values()]
    return [p for p in T.unique(parts) if p.kind == kind]


def resolve(scene, lk: dict, write: bool = True, look: Look | None = None) -> dict:
    """Rule L2 / L2b on the scene (``core/review_things.resolve`` / ``resolve_part``). A part found by its CAD path
    and place gets the link's late id back (``write``); a thing found by its NAME only gets nothing written."""
    scene = _scene_of(scene)
    if not T.is_link(lk):
        return T.gone({"kind": "part", "name": str(lk.get("name", "")) if isinstance(lk, dict) else ""},
                      "The link cannot be read")
    kind = lk["kind"]
    if kind in T.PART_KINDS:
        look = look or Look(scene)
        r = T.resolve_part(_parts_for(look, lk), lk)
        if r["thing"] is None and lk.get("pid"):
            r = _split(look, lk) or r
        if write and r["how"] == "uid" and lk.get("pid") and may_write():
            ob = r["thing"].ref
            if not T.is_id(ob.get(FR_ID)):
                _write(scene, kind, ob, lk["pid"])
                if look is not None:
                    look.by_pid.setdefault(lk["pid"], []).append(ob)
        return r
    if kind == "function":
        from ..core import functions
        f = functions.FUNCTIONS.get(lk.get("id"))
        if f is None:
            return T.gone(lk, f'The function "{lk.get("name", "")}" is not in this version of the app')
        return T._found(lk, T.Thing("function", f.id, f.title, f), f.title, "id")
    inside = None
    if kind in T.INSIDE:
        if not lk.get("in"):
            return T.gone(lk, f'The link to the {T.KIND_WORDS[kind]} "{lk.get("name", "")}" does not say what it is in')
        r = resolve(scene, lk["in"], write, look)
        if r["thing"] is None:
            return T.gone(lk, r["says"])
        inside = r["thing"].ref
        if r["how"] == "name":                        # found inside a thing found by its name: shown, not written
            ans = T.resolve(things(scene, kind, inside, sure=False), lk)
            if ans["thing"] is not None:
                ans["how"] = "name"
            return ans
    return T.resolve(things(scene, kind, inside, sure=False), lk)


def _split(look: Look, lk: dict):
    """A part split into its bodies (or a sub-assembly made one part again): its late id went to the sub-assembly
    (or the part) that took its place – found, and said."""
    obs = look.by_pid.get(lk["pid"], [])
    if len(obs) != 1:
        return None
    o = obs[0]
    kind = "part" if o.type == "MESH" else "assembly"
    if kind == lk["kind"]:
        return None
    name = str(o.get(PART_NAME) or o.name)
    p = T.Part(kind, lk["pid"], str(o.get(PART_UID, "")), cad_place(o), name, o, o.session_uid)
    r = T._found(lk, p, name, "id")
    r["says"] = (f'"{name}" is now a sub-assembly of its bodies' if kind == "assembly"
                 else f'"{name}" is one part again')
    return r


def confirm(scene, lk: dict, ref, inside=None) -> str:
    """The user said "yes, this one" to a thing found by its name: it gets the link's id (when nothing else holds
    it) – from now on the link finds it by its id."""
    scene = _scene_of(scene)
    if not may_write():
        return ""
    if lk["kind"] in T.PART_KINDS:
        if lk.get("pid") and not Look(scene).by_pid.get(lk["pid"]):
            _write(scene, lk["kind"], ref, lk["pid"])
            return lk["pid"]
        return give_id(scene, lk["kind"], ref)
    return give_id(scene, lk["kind"], ref, inside, wanted=lk.get("id", ""))


# ------------------------------------------------------------------------------------------------ at save, after undo

def may_write() -> bool:
    """False while the project may not be written: from a newer app (look-only), or open read-only."""
    try:
        from . import compat
        if compat.STATE.get("newer"):
            return False
    except Exception:  # noqa: BLE001
        pass
    try:
        from . import project_lock
        return not project_lock.read_only_note()
    except Exception:  # noqa: BLE001
        return True


def give_all(scene, kinds=AT_SAVE) -> int:
    """Every thing of ``kinds`` without an id of its own gets one (a copy's id made new). Returns how many."""
    n = 0
    for kind in kinds:
        for t in things(scene, kind):
            if not t.id and _holder(kind, t.ref)[0] is not None:
                _write(scene, kind, t.ref, T.new_id(), t.inside)
                n += 1
    return n


def part_copies(scene) -> int:
    """Parts that hold a copy of another part's late id (Blender's duplicate) get their own. Returns how many."""
    holders: dict = {}
    for o in scene.objects:
        v = o.get(FR_ID)
        if T.is_id(v) and o.get(PART_UID):
            holders.setdefault(v, []).append(o)
    n = 0
    for obs in holders.values():
        for o in sorted(obs, key=lambda o: o.session_uid)[1:]:
            _write(scene, "part" if o.type == "MESH" else "assembly", o, T.new_id())
            n += 1
    return n


def scene_copies(scenes) -> int:
    """Blender's New Scene > Full Copy copies every camera, part and list item with its id: the scene made first keeps
    them, a later one gets its own (an object two scenes share – a linked copy – keeps its one id). Joints' ids are
    their hand keys' (task 0422) and stay. Returns how many were made new."""
    seen: dict = {}
    seen_obs: set = set()
    n = 0
    for sc in sorted(scenes, key=lambda x: x.session_uid):
        for kind in ("cylinder", "mechanism", "lead", "lead_row", "camera") + T.PART_KINDS:
            ids = seen.setdefault("part" if kind in T.PART_KINDS else kind, set())
            for t in things(sc, kind):
                if kind in OBJECT_KINDS:
                    if t.ref.session_uid in seen_obs:
                        continue
                    seen_obs.add(t.ref.session_uid)
                if not t.id:
                    continue
                if t.id in ids:
                    _write(sc, kind, t.ref, T.new_id(), t.inside)
                    n += 1
                else:
                    ids.add(t.id)
    return n


def _local_scenes():
    return [sc for sc in bpy.data.scenes if getattr(sc, "library", None) is None and hasattr(sc, "fresing")]


@persistent
def _before_save(*args):
    try:
        _save_begins(*args)
    except Exception as exc:  # noqa: BLE001 - never stop a save
        print(f"Fresing Render: the review notes' id not written: {exc}")
    if not may_write():
        return
    try:
        scenes = _local_scenes()
        for sc in scenes:
            give_all(sc)
            part_copies(sc)
        if len(scenes) > 1:
            scene_copies(scenes)
    except Exception as exc:  # noqa: BLE001 - never stop a save
        print(f"Fresing Render: review ids not given: {exc}")


def _after(failed: bool) -> None:
    try:
        _save_ends(failed)
    except Exception as exc:  # noqa: BLE001 - never stop a save
        print(f"Fresing Render: the review notes were not taken along: {exc}")


@persistent
def _after_save(*_args):
    _after(False)


@persistent
def _after_failed_save(*_args):
    _after(True)


LIST_KINDS = tuple(k for k in ("cylinder", "mechanism", "lead", "lead_row", "step") + tuple(LISTS)
                   if k not in ("cylinder", "mechanism")) + ("cylinder", "mechanism")
_PRE: dict = {}                          # scene session id -> the list items as they were before an undo / redo


def _lists(scene, content=lambda key, tid: True) -> dict:
    """(kind, container) -> [(name, content, id, ref)] of every list item in its list's order. ``content(key, id)``:
    whether an item's content is needed – reading it asks every setting of the item (task 0875b); else it is None."""
    out: dict = {}
    for kind in dict.fromkeys(LIST_KINDS):
        for ref, ins, _o in _rows(scene, kind):
            try:
                key = (kind, _container(scene, kind, ref, ins))
                tid = id_of(kind, ref)
                out.setdefault(key, []).append((_name(kind, ref), _fp(ref) if content(key, tid) else None, tid, ref))
            except (StopIteration, AttributeError, ReferenceError):
                continue
    return out


def _by_session(uids) -> dict:
    """session id -> the object, of those ``uids`` that are in the file (asked in one go, no walk over the objects)."""
    import numpy as np
    objs = bpy.data.objects
    if not uids or not len(objs):
        return {}
    have = np.empty(len(objs), dtype=np.int32)
    objs.foreach_get("session_uid", have)
    at = np.flatnonzero(np.isin(have.astype(np.int64) & 0xFFFFFFFF, [u & 0xFFFFFFFF for u in uids]))
    pool = objs if len(at) < 50 else list(objs)
    return {o.session_uid: o for o in (pool[int(i)] for i in at)}


def _snapshot() -> None:
    _PRE.clear()
    for sc in _local_scenes():
        try:
            _PRE[sc.session_uid] = {k: [(n, f, i) for n, f, i, _r in v]          # (an item without an id: only its place)
                                    for k, v in _lists(sc, lambda _k, tid: bool(tid)).items()}
        except Exception:  # noqa: BLE001
            continue


def _match(before: list, after: list) -> dict:
    """index in ``after`` -> the id its item had in ``before``: the same name and content (only one such), else the
    same place with the same name or the same content (a rename or an edit undone)."""
    out = {}
    taken = set()
    for i, (n, f, tid, _r) in enumerate(after):
        if tid:
            continue
        same = [j for j, b in enumerate(before) if b[0] == n and b[1] == f and b[2]]
        if len(same) == 1 and same[0] not in taken:
            out[i] = before[same[0]][2]
            taken.add(same[0])
    for i, (n, f, tid, _r) in enumerate(after):
        if tid or i in out or i >= len(before) or i in taken:
            continue
        b = before[i]
        if b[2] and (b[0] == n or b[1] == f):
            out[i] = b[2]
            taken.add(i)
    return out


def restore(scene=None) -> int:
    """After an undo / redo: ids written this session that the thing lost again are put back (never where another
    thing holds that id now). Objects (joints' helpers, cameras, parts, cylinders' and mechanisms' frames) by what
    undo keeps of them (their session id); list items by their content: as they were just before the undo (a rename
    or an edit undone keeps its id), else as they were when the id was written. Returns how many."""
    n = 0
    for sc in ([scene] if scene is not None else _local_scenes()):
        held: dict = {}

        def free(kind, value):
            if kind not in held:
                held[kind] = ({o.get(FR_ID) for o in sc.objects if T.is_id(o.get(FR_ID))} if kind in T.PART_KINDS
                              else {t.id for t in things(sc, kind, sure=False)})
            if value in held[kind]:
                return False
            held[kind].add(value)
            return True

        def put(kind, ref, value):
            nonlocal n
            if id_of(kind, ref) or not free(kind, value):
                return
            h, key = _holder(kind, ref)
            h[key] = value
            n += 1

        # objects (task 0875b: only those that lost theirs are looked at further)
        obs = _by_session({k[2] for k in REMEMBER if len(k) == 3 and k[1] == "ob" and k[0] != "joint"})
        obs = {u: o for u, o in obs.items() if not _read(o, FR_ID) and sc.objects.get(o.name) == o}
        for k, value in list(REMEMBER.items()):
            if len(k) < 3 or k[1] != "ob":
                continue
            kind = k[0]
            if kind in ("cylinder", "mechanism"):
                lst = getattr(sc.fresing, LISTS[kind])
                ref = next((x for x in lst if getattr(x, "frame", None) is not None
                            and x.frame.session_uid == k[2]), None)
            elif kind == "joint":
                ref = next((j for j in sc.fresing.joints if j.motion is not None and j.motion.session_uid == k[2]), None)
            else:
                ref = obs.get(k[2])
            if ref is not None:
                put(kind, ref, value)
        # list items
        before = _PRE.get(sc.session_uid, {})
        known = {ck for ck, rows in before.items() if any(i for _n, _f, i in rows)}     # lists that had ids
        known |= {(k[0], k[3]) for k in REMEMBER if len(k) == 6 and k[1] == "item" and k[2] == sc.session_uid}
        now = _lists(sc, lambda ck, tid: not tid and ck in known) if known else {}
        for ck, after in now.items():
            kind = ck[0]
            if kind in ("cylinder", "mechanism"):
                continue
            for i, value in _match(before.get(ck, []), after).items():
                put(kind, after[i][3], value)
            for name, f, tid, ref in after:
                if not tid:
                    value = REMEMBER.get((kind, "item", sc.session_uid, ck[1], name, f))
                    if value:
                        put(kind, ref, value)
    return n


@persistent
def _before_undo(*_args):
    try:
        _snapshot()
    except Exception as exc:  # noqa: BLE001
        print(f"Fresing Render: review ids not read before undo: {exc}")


@persistent
def _after_undo(*_args):
    if not may_write():
        return
    try:
        restore()
        _stamp()
    except Exception as exc:  # noqa: BLE001 - never stop an undo
        print(f"Fresing Render: review ids not put back after undo: {exc}")
    finally:
        _PRE.clear()


@persistent
def _on_load(*_args):
    REMEMBER.clear()
    _SAVES.clear()
    _LEFT.update(src="", why="")
    _MINE.update(path="", id="", seen=False)
    try:
        _know_again()
    except Exception as exc:  # noqa: BLE001 - never stop a project from opening
        print(f"Fresing Render: whose review notes these are could not be read: {exc}")


def _know_again() -> None:
    """A project just opened: a folder made for exactly this file (a mark, then closed without a save; Save As, then
    closed) is its own, whatever id the file carries. Remembered only: the scene gets it at the next save or mark."""
    f = folder()
    if not f or not S.Store(f, who()).exists():
        return
    h = S.Store(f, who()).head()
    if not h.get("broken") and _is_own(h, project_id()):
        _MINE.update(path=_norm(bpy.data.filepath), id=h["project"], seen=True)


_HANDLERS = (("save_pre", _before_save), ("save_post", _after_save), ("save_post_fail", _after_failed_save),
             ("undo_pre", _before_undo), ("redo_pre", _before_undo),
             ("undo_post", _after_undo), ("redo_post", _after_undo), ("load_post", _on_load))


def register():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister():
    for name, fn in _HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)


# ------------------------------------------------------------------------------------------------ the review folder

def who() -> dict:
    """This PC's writer: {"id": "w-…", "name": the login name}, made once and kept in the settings folder."""
    if _WHO:
        return dict(_WHO)
    path = os.path.join(bpy.utils.user_resource("CONFIG"), WHO_FILE)
    d = {}
    try:
        with open(path, encoding="utf-8") as fh:
            d = json.load(fh)
    except (OSError, ValueError):
        d = {}
    w = {"id": d.get("writer") if isinstance(d, dict) else "", "name": d.get("name", "") if isinstance(d, dict) else ""}
    if not S.is_writer(w):
        try:
            name = getpass.getuser()
        except Exception:  # noqa: BLE001
            name = ""
        w = {"id": S.new_writer()["id"], "name": S.clean(name, 200)}
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            tmp = path + ".part"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump({"writer": w["id"], "name": w["name"]}, fh)
            os.replace(tmp, path)
        except OSError as exc:
            print(f"Fresing Render: the review writer could not be kept: {exc}")
    _WHO.update(w)
    return dict(w)


def folder(path: str | None = None) -> str:
    """The review folder beside the project ('' for a project never saved)."""
    path = bpy.data.filepath if path is None else path
    return S.folder_of(bpy.path.abspath(path)) if path else ""


# Whose folder it is (task 0835h). The project's id is a stamp on its scene, but the scene in memory and the file on the
# disk part ways: a folder made by a mark is not in the file until the next save, Save As gives the copy a new id after
# the file was written, and an undo loads a scene from before the stamp. So the id of the OPEN project is remembered
# here (``_MINE``), put back on the scene after an undo and before every save, and known again at an opening by the
# file itself (``core/review_store.same_file``).
_MINE: dict = {"path": "", "id": "", "seen": False}   # seen: the folder beside was found to be its own this session
_LEFT: dict = {"src": "", "why": ""}                 # Save As could not take the notes along: from where, why
_SAVES: list = []                                    # the saves in progress: (the file open before, the file written)

TAKE, ASIDE, BRING, NEW = "TAKE", "ASIDE", "BRING", "NEW"


def _norm(path: str) -> str:
    return os.path.normcase(os.path.abspath(bpy.path.abspath(path))) if path else ""


def _stamped(scenes) -> str:
    for sc in scenes:
        v = sc.get(STAMP)
        if isinstance(v, str) and v:
            return v
    return ""


def project_id(scene=None) -> str:
    """The open project's id ('' = it has no review notes yet) – one for all its scenes."""
    here = _norm(bpy.data.filepath)
    if here and _MINE["id"] and _MINE["path"] == here:
        return _MINE["id"]
    return (_stamped([scene]) if scene is not None else "") or _stamped(_local_scenes())


def _be(pid: str, scene=None, seen: bool = True) -> None:
    """The open project is ``pid`` from now on: remembered, and stamped on its scenes when it may be written."""
    _MINE.update(path=_norm(bpy.data.filepath), id=pid, seen=seen)
    _LEFT.update(src="", why="")
    _stamp(scene)


def _stamp(scene=None) -> None:
    pid = _MINE["id"]
    if not pid or _MINE["path"] != _norm(bpy.data.filepath) or not may_write():
        return
    scenes = _local_scenes()
    held = [sc for sc in scenes if STAMP in sc]
    for sc in held or ([scene] if scene is not None else scenes[:1]):
        if sc.get(STAMP) != pid:
            sc[STAMP] = pid


def _is_own(h: dict, pid: str) -> bool:
    """Is the folder with the head ``h`` the open project's (its id ``pid``)? By the id; for a file written before it
    got its id (a mark, then closed; Save As) also by what the folder noted of it: the file's size and time, or the id
    it was copied from. A project known in this session goes by its id alone."""
    if pid and h["project"] == pid:
        return True
    if _MINE["id"] and _MINE["path"] == _norm(bpy.data.filepath):
        return False
    return bool(pid) and h.get("from") == pid or S.same_file(h.get("file"), bpy.path.abspath(bpy.data.filepath))


def _in_the_way(f: str) -> bool:
    """Something lies under the folder's name that is not a normal folder: a file, a link."""
    return os.path.lexists(f) and (S._is_link(f) or not os.path.isdir(f))


def _source(f: str, pid: str) -> str:
    """Where this project's own notes lie when they are not beside it ('' = not found)."""
    src = _LEFT["src"]
    if src and S.Store(src, who()).exists():
        return src
    return S.find_beside(f, pid) if pid else ""


def state(scene=None) -> dict:
    """{"folder", "exists", "kind", "says", "choices"}: whose the review folder beside the project is.

    ``kind``: "own"; "none" (no notes yet: the first mark makes the folder); "missing" (the project has notes, they are
    not beside it); "unknown" (a folder is there and this project never had one: made for a deleted project of the same
    name?); "other" (another project's); "broken" (its own file cannot be read); "unsaved". ``says``: the one line that
    stays until it is solved ('' = fine); ``choices``: [(action for ``solve``, its button)]."""
    f = folder()
    out = {"folder": f, "exists": False, "kind": "unsaved", "says": "", "choices": []}
    if not f:
        out["says"] = "Save the project first: its review folder lies beside it"
        return out
    pid = project_id(scene)
    seen = _MINE["seen"] and _MINE["path"] == _norm(bpy.data.filepath)
    name = os.path.basename(f)
    st = S.Store(f, who())
    if _in_the_way(f):
        src = _source(f, pid)
        out.update(kind="other", says=f"The review notes cannot be kept: \"{name}\" beside the project is not a normal "
                                      "folder (a file, or a link to another place)",
                   choices=[(ASIDE, "Rename it, copy the notes here" if src else "Rename it, start new notes")])
        return out
    if not st.exists() and not st.has_lines():
        out["kind"] = "missing" if pid else "none"
        if pid:
            src = _source(f, pid)
            why = f": {_LEFT['why']}" if _LEFT["why"] else " (it was renamed or moved)"
            out["says"] = (f"This project's review notes are not beside it{why}. " +
                           (f"They lie in \"{os.path.basename(src)}\"" if src else
                            f"Put its folder \"…_review\" back beside it as \"{name}\""))
            out["choices"] = ([(BRING, "Copy them to this project")] if src else []) + [(NEW, "Start new notes")]
        return out
    out["exists"] = True
    h = st.head()
    if h.get("broken"):
        out.update(kind="broken", says=h["says"], choices=[(TAKE, "They are this project's notes"),
                                                           (ASIDE, "Start new notes")])
        if seen:
            out["kind"], out["choices"] = "own", []
        return out
    if _is_own(h, pid):
        out["kind"] = "own"
        return out
    if pid:
        src = _source(f, pid)
        out.update(kind="other", says=f"The folder \"{name}\" holds another project's review notes – this project's are "
                                      "not beside it",
                   choices=[(ASIDE, "Bring this project's notes here" if src else "Start new notes"),
                            (TAKE, "Use the notes that are here")])
        return out
    out.update(kind="unknown", says=f"There are review notes here already (\"{name}\"), and this project does not know "
                                    "them: they may be of an earlier project with the same name. Are they this "
                                    "project's?",
               choices=[(TAKE, "Yes, use them"), (ASIDE, "No, start new notes")])
    return out


def store(scene=None, make: bool = True) -> S.Store:
    """The review folder as this PC's writer – the ONE door to it: a folder that is not this project's own is never
    handed out (task 0835h). ``make``: made when the project has none yet (and the project stamped with its id, when
    it may be written). Raises ``core/review_store.Refused`` with the reason in words."""
    scene = _scene_of(scene)
    d = state(scene)
    f, kind = d["folder"], d["kind"]
    if kind == "own":
        st = S.Store(f, who(), project_id(scene))
        h = st.head()
        if not h.get("broken"):
            if not (_MINE["seen"] and _MINE["id"] == h["project"] and _MINE["path"] == _norm(bpy.data.filepath)):
                _be(h["project"], scene)
            else:
                _stamp(scene)
        return st
    if kind == "none":
        st = S.Store(f, who())
        if make:
            _be(st.make(S.fingerprint(bpy.path.abspath(bpy.data.filepath)))["project"], scene)
        return st
    if kind == "broken" and not make:
        return S.Store(f, who(), project_id(scene))         # its lists still open; nothing is written there
    raise S.Refused(d["says"])


def solve(scene, action: str) -> str:
    """One of ``state``'s choices. Nothing is ever deleted: a folder in the way gets another name. Returns what was
    done, in words; ``Refused`` when it cannot be."""
    scene = _scene_of(scene)
    d = state(scene)
    if action not in [a for a, _w in d["choices"]]:
        raise S.Refused("The review notes changed meanwhile: look again")
    if not may_write():
        raise S.Refused("This project is open to look at only")
    f, pid = d["folder"], project_id(scene)
    st = S.Store(f, who())
    file = S.fingerprint(bpy.path.abspath(bpy.data.filepath))
    if action == TAKE:
        if d["kind"] == "broken":
            if os.path.lexists(st.head_file):
                try:
                    os.replace(st.head_file, st.head_file + ".unreadable")
                except OSError as exc:
                    raise S.Refused(f"Not changed: the folder cannot be written ({exc.strerror or exc})") from exc
            st = S.Store(f, who(), pid)
            _be(st.make(file)["project"], scene)
        else:
            _be(st.head()["project"], scene)
            st.note_file(file)
        return "These are this project's review notes now"
    src = _source(f, pid) if action in (BRING, ASIDE) else ""
    said = ""
    if action == ASIDE or action == BRING and _holds_something(f):
        said = f" – the other folder is called \"{os.path.basename(S.put_aside(f))}\" now"
    if src:
        new = S.new_project_id()
        try:
            S.copy_to(src, f, who(), new, file, pid)
        except S.Refused as exc:
            _LEFT.update(src=src, why=str(exc))
            raise
        _be(new, scene)
        return "This project has its own copy of its review notes now" + said
    _be(S.Store(f, who()).make(file)["project"], scene)
    return "New review notes started" + said


def _holds_something(f: str) -> bool:
    try:
        return bool(os.listdir(f))
    except OSError:
        return False


def _save_begins(*args) -> None:
    """Before a file is written: the project's id into it, and which file this save writes."""
    target = args[0] if args and isinstance(args[0], str) else ""
    _SAVES.append((bpy.data.filepath, target))
    _stamp()


def _save_ends(failed: bool = False) -> None:
    """After the file was written. Save As (the open project is another file now – never a copy written beside, a backup
    or the queue's): its review folder is copied along under an id of its own; the first project keeps its notes."""
    if not _SAVES:
        return
    old, target = _SAVES.pop()
    here = bpy.data.filepath
    if failed or not target or _norm(here) != _norm(target):
        return
    was = _norm(old)
    if was == _norm(target):                               # an ordinary save: the file carries its id now
        if _MINE["id"] and _MINE["path"] == was and may_write():
            st = S.Store(folder(), who())
            if st.exists() and st.head().get("project") == _MINE["id"]:
                st.settled()
        return
    trust = folder(old) if old and _MINE["seen"] and _MINE["path"] == was else ""
    pid = _MINE["id"] if _MINE["id"] and _MINE["path"] == was else _stamped(_local_scenes())
    _MINE.update(path=_norm(here), id=pid, seen=False)
    left = dict(_LEFT)
    _LEFT.update(src="", why="")
    try:
        _take_along(old, pid, left["src"], trust)
    finally:
        from . import review_marks
        review_marks.changed()


def _take_along(old: str, pid: str, left: str, trust: str = "") -> None:
    """``trust``: the first project's folder, seen to be its own in this session – taken also when its own file cannot
    be read by now."""
    if not pid:
        return
    f = folder()
    st = S.Store(f, who())
    src = _first_own((folder(old) if old else "", left), pid, trust)
    twin = False
    if st.exists() or st.has_lines() or _in_the_way(f):
        if src and S.same_place(src, f):        # the same file on the disk by another way to it (a mapped drive, a link)
            return
        twin = st.exists() and not _in_the_way(f) and st.head().get("project") == pid
        if not twin or not src:
            # another's: ``state`` says so. Its own, and no other: saved back from a recovered copy, fine
            _LEFT.update(src="" if twin else src)
            return
    src = src or S.find_beside(f, pid)
    if not src:
        return
    new = S.new_project_id()
    try:
        if twin or _holds_something(f):         # a copy made by hand, with the same id: the project saved over it
            S.put_aside(f)                      # brings its newer notes; that copy's stay beside
        S.copy_to(src, f, who(), new, S.fingerprint(bpy.path.abspath(bpy.data.filepath)), pid)
    except S.Refused as exc:
        _LEFT.update(src=src, why=str(exc))
        return
    _be(new)


def _first_own(folders, pid: str, trust: str = "") -> str:
    for p in folders:
        if p and S.Store(p, who()).exists():
            h = S.Store(p, who()).head()
            if h.get("project") == pid or h.get("broken") and p == trust:
                return p
    return ""


def after_save_as() -> str:
    """What Save As says about the review notes ('' = nothing to say)."""
    d = state()
    return d["says"] if d["kind"] in ("missing", "unknown", "other", "broken") else ""


def travel_item(scene):
    """The travel check's line for a project copy (DESIGN §8): the review folder stays here – never in a copy."""
    f = folder()
    if not f or not os.path.isdir(f):
        return None
    from ..core import travel_check as core
    try:
        r = S.Store(f, who()).read()
        lines, writers = len(r.lines), len({d["w"] for d in r.lines})
    except (OSError, S.Refused):
        lines, writers = 0, 0
    return core.Item(name=os.path.basename(f), kind="review", source="own",
                     note=core.review_note(os.path.basename(f), lines, writers))
