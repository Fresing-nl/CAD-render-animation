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
only stamp is ``fr_review`` = the folder's project id (``state`` says when a renamed or moved project's review notes
are not beside it). The Client view reads nothing from it (task 0776: not yet).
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


def things(scene, kind: str, inside=None) -> list:
    """Every thing of ``kind`` as ``core/review_things.Thing`` (a copy's id taken as none: ``T.unique``)."""
    if kind == "function":
        from ..core import functions
        return [T.Thing("function", f.id, f.title, f) for f in functions.FUNCTIONS.values()]
    out = [T.Thing(kind, id_of(kind, r), _name(kind, r), r, ins, order) for r, ins, order in _rows(scene, kind, inside)]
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
        sc = scene.session_uid
        if kind == "lead_row":
            lm = inside if inside is not None else next(x for x in scene.fresing.lead_motions
                                                        if any(r == ref for r in x.rows))
            k = next(i for i, x in enumerate(scene.fresing.lead_motions) if x == lm)
            i = next(i for i, r in enumerate(lm.rows) if r == ref)
            return ("row", sc, lm.name, k, i, ref.joint)
        if kind == "step":
            a = inside if inside is not None else next(x for x in scene.fresing.animations
                                                       if any(b == ref for b in x.blocks))
            k = next(i for i, x in enumerate(scene.fresing.animations) if x == a)
            i = next(i for i, b in enumerate(a.blocks) if b == ref)
            return ("step", sc, a.name, k, i, ref.name)
        lst = getattr(scene.fresing, LISTS[kind])
        i = next(i for i, x in enumerate(lst) if x == ref)
        return ("item", sc, kind, ref.name if kind != "label" else ref.text, i)
    except (StopIteration, AttributeError, KeyError, ReferenceError):
        return None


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
    if own and (not wanted or own == wanted):
        return own
    if kind in ("function",) or _holder(kind, ref)[0] is None:
        return own
    if wanted and T.is_id(wanted) and not any(t.id == wanted for t in things(scene, kind, None if kind not in T.INSIDE
                                                                                         else inside)):
        value = wanted
    elif own:
        return own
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
        r = T.resolve_part(_parts_for(look or Look(scene), lk), lk)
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
            ans = T.resolve(things(scene, kind, inside), lk)
            if ans["thing"] is not None:
                ans["how"] = "name"
            return ans
    return T.resolve(things(scene, kind, inside), lk)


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


def _local_scenes():
    return [sc for sc in bpy.data.scenes if getattr(sc, "library", None) is None and hasattr(sc, "fresing")]


@persistent
def _before_save(*_args):
    if not may_write():
        return
    try:
        for sc in _local_scenes():
            give_all(sc)
            part_copies(sc)
    except Exception as exc:  # noqa: BLE001 - never stop a save
        print(f"Fresing Render: review ids not given: {exc}")


def _all_keys(scene) -> dict:
    """(kind, undo key) -> (ref, inside) for every thing that can be remembered."""
    out = {}
    for kind in AT_SAVE + tuple(LISTS) + ("step",):
        for ref, ins, _o in _rows(scene, kind):
            k = _key(scene, kind, ref, ins)
            if k is not None:
                out[(kind,) + k] = (ref, ins)
    return out


def restore(scene=None) -> int:
    """After an undo / redo: ids written this session that the thing lost again are put back (never where another
    thing holds that id now). Returns how many."""
    if not REMEMBER:
        return 0
    n = 0
    for sc in ([scene] if scene is not None else _local_scenes()):
        keys = _all_keys(sc)
        parts = {o.session_uid: o for o in sc.objects if o.get(PART_UID) and T.is_id(o.get(FR_ID)) is False}
        held: dict = {}
        for kind in set(k[0] for k in REMEMBER):
            held[kind] = {t.id for t in things(sc, kind)} if kind not in T.PART_KINDS else None
        part_ids = None
        for k, value in list(REMEMBER.items()):
            kind = k[0]
            hit = keys.get(k)
            if hit is None and kind in T.PART_KINDS and k[1] == "ob":
                ob = parts.get(k[2])
                hit = (ob, None) if ob is not None else None
            if hit is None:
                continue
            ref, ins = hit
            if id_of(kind, ref):
                continue
            if kind in T.PART_KINDS:
                if part_ids is None:
                    part_ids = {o.get(FR_ID) for o in sc.objects if T.is_id(o.get(FR_ID))}
                if value in part_ids:
                    continue
                part_ids.add(value)
            else:
                if value in held[kind]:
                    continue
                held[kind].add(value)
            h, key = _holder(kind, ref)
            h[key] = value
            n += 1
    return n


@persistent
def _after_undo(*_args):
    if not may_write():
        return
    try:
        restore()
    except Exception as exc:  # noqa: BLE001 - never stop an undo
        print(f"Fresing Render: review ids not put back after undo: {exc}")


@persistent
def _on_load(*_args):
    REMEMBER.clear()


_HANDLERS = (("save_pre", _before_save), ("undo_post", _after_undo), ("redo_post", _after_undo),
             ("load_post", _on_load))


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


def project_id(scene=None) -> str:
    for sc in ([scene] if scene is not None else _local_scenes()):
        v = sc.get(STAMP)
        if isinstance(v, str) and v:
            return v
    return ""


def state(scene=None) -> dict:
    """{"folder", "exists", "says"}: where the project's review folder is, and – in words – when it is not there
    (never saved; its review notes not beside it after a rename or a move; its own file unreadable)."""
    f = folder()
    if not f:
        return {"folder": "", "exists": False, "says": "Save the project first: its review folder lies beside it"}
    pid = project_id(scene)
    st = S.Store(f, who())
    if not st.exists():
        says = ""
        if pid:
            says = (f"This project's review notes are not beside it (it was renamed or moved): put its folder "
                    f"\"…_review\" back beside it as \"{os.path.basename(f)}\"")
        return {"folder": f, "exists": False, "says": says}
    h = st.head()
    if h.get("broken"):
        return {"folder": f, "exists": True, "says": h["says"]}
    if pid and h["project"] != pid:
        return {"folder": f, "exists": True, "says": f"The folder \"{os.path.basename(f)}\" holds another project's "
                                                     "review notes – this project's are not beside it"}
    return {"folder": f, "exists": True, "says": ""}


def store(scene=None, make: bool = True) -> S.Store:
    """The review folder as this PC's writer; ``make``: made when it is not there (and the project stamped with its
    id, when the project may be written). Raises ``core/review_store.Refused`` with the reason in words."""
    scene = _scene_of(scene)
    f = folder()
    if not f:
        raise S.Refused("Save the project first: its review folder lies beside it")
    st = S.Store(f, who(), project_id(scene))
    if make and not st.exists():
        st.make()
    if st.exists():
        h = st.head()
        if not h.get("broken") and not project_id(scene) and may_write():
            scene[STAMP] = h["project"]
    return st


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
