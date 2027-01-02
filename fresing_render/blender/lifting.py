"""The lifting plan in the project (task 0201, Lifting lane L4): 8 Lifting plan.

* **Equipment.** The library (``core/lifting_library``: the built-in sample cranes and the user's own items in the
  library folder "Lifting equipment") and placing a crane: its STEP comes in as a further model of the project (the
  importer's normal path, Normal quality), is rigged from its file's ``rig`` through the app's sheet reader
  (``blender/sheet.py``: joints, cylinders, poses; crawler tracks; the hoist rope as a cable that ends on the hook
  block) and is put where the user clicks, turned by the heading. Every joint, cylinder, pose, track and cable carries
  the crane's name ("AT-100 · Slew"), so two cranes – even two of one class – never share a name. A crane's poses
  move only its own joints.
* **Load.** A load group of parts (or sub-assemblies), or a box; its mass entered (with its source) or worked out from
  the parts' solid volumes x a density per material group (``core/lifting_load``); a contingency factor; the CoG
  marker – an empty "FR CoG <load>" that rides on the load's first part, drawn as the CoG symbol on top of everything;
  moved by hand it is marked "set by hand" until Back to computed.
* **Hook & capacity.** Hook to here (``core/lifting_reach.hook_to``) and the live readout (``readout``): radius, hook
  height, boom, the chart row, capacity, gross load, crane use with the plan's status word. The readout is cached on a
  cheap key (the joints' values, the crane's place, the set-up and the load): the side panel's draw does no work.

Units: SI inside (m, kg); the panel shows t and m. The plan's words only (study 0180 section 8, ``lifting.FORBIDDEN_WORDS``).
"""

from __future__ import annotations

import contextlib
import hashlib
import json
import math
import os
import time
from typing import TYPE_CHECKING, NamedTuple

import bpy
import numpy as np
from mathutils import Matrix, Vector

from ..core import lifting, lifting_library as LL, lifting_load as LD, lifting_reach as LR, units
from ..core import units_text as ut
from . import build, condition, joints, logic

SEP = " · "                    # crane name + SEP + the sheet's joint name
MARKER_PREFIX = "FR CoG "
BOX_PREFIX = "FR load box "
ENV_UNDERSTOOD = "FRESING_LIFTING_UNDERSTOOD"     # tests and the app's own projects: no first-use dialog
_SKIP_FIRST_USE = [False]


# ---------------------------------------------------------------------------------------------------------------------
# first use

def understood(background: bool | None = None) -> bool:
    """The planning-aid line was accepted once (per user), or the dialog never shows here (background, tests, the PC
    check, the tour). ``background``: for tests (None = Blender's own)."""
    bg = bpy.app.background if background is None else background
    if bg or _SKIP_FIRST_USE[0] or os.environ.get(ENV_UNDERSTOOD):
        return True
    try:
        from . import tour
        if tour.is_tour(bpy.context.scene):
            return True
    except Exception:  # noqa: BLE001
        pass
    from . import prefs
    p = prefs.get()
    return True if p is None else bool(p.lifting_understood)


def set_understood(on: bool = True) -> None:
    from . import prefs
    p = prefs.get()
    if p is not None:
        p.lifting_understood = on
        try:
            if not bpy.context.preferences.use_preferences_save and not bpy.app.background:
                bpy.ops.wm.save_userpref()
        except Exception:  # noqa: BLE001 - the tick still holds for this session
            pass


# ---------------------------------------------------------------------------------------------------------------------
# the library

_LIB: dict = {"items": None, "folder": None, "at": 0.0}
_ITEM: dict = {}                 # path -> (mtime, Item)
_RIG: dict = {}                  # path -> (mtime, Rig or ReachError text)
_CHARTS: dict = {}               # path -> (mtime, charts)


def user_folder(make: bool = False) -> str:
    """Where your own equipment is saved: the first Lifting equipment folder you can write to, Mine first (task 0272:
    Fresing Settings > Locations; a ready-made one is there from the first start). '' when there is none."""
    from . import locations
    try:
        return locations.save_folder("lifting", make=make)
    except Exception:  # noqa: BLE001
        return ""


def user_folders() -> list:
    """Every Lifting equipment folder that can be read now (Company, Department, Mine)."""
    from . import locations
    try:
        return locations.paths("lifting")
    except Exception:  # noqa: BLE001
        return []


def library(force: bool = False) -> list:
    """Every item: the user's own folders' first (Company, Department, Mine, in order), then the built-ins
    (``list_items``), read once until Refresh or a change of the folders."""
    folders = tuple(user_folders())
    if force or _LIB["items"] is None or _LIB["folder"] != folders:
        items = []
        for f in folders:
            items += LL.list_items(f, builtin_folder=None)
        items += LL.list_items(None)
        _LIB.update(items=items, folder=folders, at=time.time())
    return _LIB["items"]


def by_kind(items) -> list:
    """(heading, [items]) in the panel's order: built-ins by kind and class, then the user's own."""
    kinds = {"mobile_crane": "Mobile cranes", "crawler_crane": "Crawler cranes", "knuckle_boom_crane": "Knuckle-boom "
             "cranes", "a_frame": "A-frames"}
    out = []
    for k, title in kinds.items():
        got = [i for i in items if i.builtin and i.kind == k]
        if got:
            out.append((title + " (built-in samples)", sorted(got, key=lambda i: _class_order(i.cls))))
    other = [i for i in items if i.builtin and i.kind not in kinds]
    if other:
        out.append(("Other built-ins", other))
    tables = [i for i in items if not i.builtin and i.kind == "sling_standard"]     # task 0657b: never own equipment
    own = [i for i in items if not i.builtin and i.kind != "sling_standard"]
    if tables:
        out.append(("Sling colours and sizes", tables))
    if own:
        out.append(("Your own equipment", own))
    return out


def _class_order(cls: str):
    head, _, num = cls.partition("-")
    try:
        return (head, float(num))
    except ValueError:
        return (head, 0.0)


def _mtime(path: str) -> float:
    try:
        return os.path.getmtime(path)
    except OSError:
        return -1.0


def item_at(path: str):
    """The equipment item of a path (folder or .json), read again when its file changed."""
    key = os.path.normpath(path)
    got = _ITEM.get(key)
    if got is not None and got[0] == _mtime(got[1].path or path):
        return got[1]
    it = LL.read_item(path)
    _ITEM[key] = (_mtime(it.path or path), it)
    for k in (key, (key, True), (key, "hold", True), (key, "hold", False)):
        _RIG.pop(k, None)
    _CHARTS.pop(key, None)
    return it


def path_of(crane) -> str:
    """The crane's equipment file. A built-in found again in this app's own folder when the project was made where
    the app is installed elsewhere (another PC or user)."""
    p = crane.item_path
    if crane.builtin and not os.path.exists(p):
        parts = os.path.normpath(p).replace("\\", "/").split("/")
        for i in range(len(parts) - 1, 0, -1):
            if parts[i] == "lifting" and parts[i - 1] == "data":
                cand = os.path.join(LL.BUILTIN_DIR, *parts[i + 1:])
                if os.path.exists(cand):
                    return cand
                break
    return p


def rig_hash(item_or_data) -> str:
    """Task 0214 (0209 row 15): a hash of what places and moves the crane – its file's ``rig`` (joints, poses, hook
    point, model) and hook blocks. Made again with another hook block (Make again, Replace), the placed model is the
    old one: Hook to here and the readout must not use the new file's numbers."""
    data = item_or_data.data if hasattr(item_or_data, "data") else item_or_data
    text = json.dumps({"rig": data.get("rig"), "hook_blocks": data.get("hook_blocks")}, sort_keys=True, default=str)
    return "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()


def rig_changed(crane) -> str:
    """'' or the sentence that the crane's file now rigs another crane than the one placed (place it again)."""
    if not crane.rig_hash:                     # placed before task 0214: not known
        return ""
    it = item_at(path_of(crane))
    if not it.ok:
        return ""
    if rig_hash(it) != crane.rig_hash and not old_rope(crane):
        return (f"{os.path.basename(it.path or crane.item_path)} was made again since {crane.name} was placed: its "
                "model or rig changed. Remove the crane and place it again.")
    return ""


# Task 0833e: the built-in cranes' rigs before their ropes got the falls their plates need (0.2.… and older): the joints, the
# hook points and the charts are the same, so such a crane goes on as it stands – with its own rope, until it is placed again.
OLD_ROPES = {                      # the hash of its rig: its hook block, t
    "sha256:0459c4204a2f7d3f174a5522d3c53fc4be655a5e6463d8d405fbb30c1992c1e0": 0.45,      # AT-40
    "sha256:072ac672506346ee465222723ac6b6ec3bf4bb4f71c0d5e74880790b440e0bbc": 1.0,      # AT-100
    "sha256:b39233a977a86296e3028845970469dd4eb5e3b44cebaaeaa518272fefc9f932": 2.3,      # AT-250
    "sha256:69215ca46fe97f57307b55c19ed9d8d93f99b2122993efc95f1860fcbc9e289c": 4.5,      # AT-500
    "sha256:2e4102dae63aad7e11926b39c5c4d9bac37463e2dac4e7dd9ffd3bb6d6ba832f": 1.3,      # CC-100
    "sha256:825ab376591eaef55d8ab9a5657e3a7d41212816ff04e252c8ad5c26a1424c93": 3.2,      # CC-300
    "sha256:99b7623cf47500debf9bd50bf0297eccc439a3f38cd49a77bd27c7eb6d9c727f": 7.5,      # CC-750
    "sha256:816c39bc0421ddeb8f93b94bc027dc7b448f10cb2e00e2aa929f24cd07cf81b4": 15.0,      # CC-1600
    "sha256:d16bd912cb1c6108182e1e88b9bbef8ba628369f33396c0bcfe7d269b6809aea": 0.05,      # KB-20
    "sha256:e77ce9d6d83b5798f7d9f4f77a631b51afc6456616bf1d3f29d24337eb1ec47c": 0.1,      # KB-50
    "sha256:5da016fad4c4dfc51d9a2b684f379487941e5671520d84cb18b25d2438a3a593": 0.25,      # KB-100
    "sha256:f6176d9968649ab6230509f7cb3ea750ce0e30e1a394e04b1313060c4efed504": 0.4,      # KB-200
}


def old_rope(crane) -> str:
    """'' or the reason in words that this crane still has the rope it was placed with, not its file's."""
    if crane.rig_hash not in OLD_ROPES:
        return ""
    return (f"{crane.name} was placed with fewer falls of rope than its file has now (remove it and place it again to get "
            "them)")


def missing_joints(scene, crane) -> list:
    """Task 0214 (0209 row 14): the crane's joints its file names that are not in the project under the crane's name
    (renamed or deleted in 4 Motion > Joints)."""
    try:
        names = [j["name"] for j in item_at(path_of(crane)).data["rig"]["joints"]]
    except Exception:  # noqa: BLE001
        return []
    p = prefix(crane)
    have = {j.name for j in scene.fresing.joints}
    return [n for n in names if p + n not in have]


def check_joints(scene, crane) -> None:
    """ReachError when a joint of the crane is gone or renamed, or its file rigs another crane now."""
    gone = missing_joints(scene, crane)
    if gone:
        raise LR.ReachError(f"{crane.name}: its joint '{prefix(crane)}{gone[0]}' is gone or was renamed. Give it its "
                            "name back in 4 Motion > Joints, or Remove the crane and place it again.")
    why = rig_changed(crane)
    if why:
        raise LR.ReachError(why)


def rig_of(crane) -> LR.Rig:
    path = path_of(crane)
    key = os.path.normpath(path)
    it = item_at(path)
    if not it.ok:
        raise LR.ReachError(file_changed(crane) or it.problems[0])
    from . import lifting_hook_choice as HC
    fixed = HC.in_use(crane)                   # task 0833e: the hook without rope: the hoist stands still
    if fixed:
        key = (key, True)
    hold = None
    if it.kind == "a_frame":                   # task 0858b: with and without Hold the hook's height are two rigs
        hold = bool(crane.hold)
        key = (key, "hold", hold)
    got = _RIG.get(key)
    if got is None:
        try:
            got = LR.rig_for(HC.rig_data(crane, it.data) if fixed else it.data, hold)
        except LR.ReachError as exc:
            got = str(exc)
        _RIG[key] = got
    if isinstance(got, str):
        raise LR.ReachError(got)
    return got


def charts_of(crane) -> list:
    path = path_of(crane)
    key = os.path.normpath(path)
    got = _CHARTS.get(key)
    if got is None:
        try:
            it = item_at(path)
            if it.kind == "a_frame":                       # task 0858b: its loads per tilt angle
                from ..core import lifting_frame
                got = lifting_frame.tables_of(it.data)
            else:
                got = LL.charts_of(it)
        except (LL.LibraryError, LR.ReachError):
            got = []
        _CHARTS[key] = got
    return got


def hook_block_kg(crane) -> float:
    try:
        blocks = LL.hook_blocks_of(item_at(path_of(crane)))
    except LL.LibraryError:
        return 0.0
    from . import lifting_hook_choice as HC
    if crane.rig_hash in OLD_ROPES:            # task 0833e: the block it was placed with
        return lifting.kg(OLD_ROPES[crane.rig_hash])
    if HC.in_use(crane):
        return next((float(kg) for name, kg in blocks if name == "fixed"), 0.0)
    return float(blocks[0][1]) if blocks else 0.0


def file_changed(crane) -> str:
    """'' or the sentence that the crane's file changed since it was placed (charts) or is gone."""
    path = path_of(crane)
    if not os.path.exists(path):
        return f"The equipment file of {crane.name} is gone ({crane.item_path}): its charts cannot be read."
    it = item_at(path)
    if not it.ok:
        return f"The equipment file of {crane.name} has a problem: {it.problems[0]}"
    try:
        h = LL.chart_hash(it)
    except LL.LibraryError as exc:
        return str(exc)
    if crane.chart_hash and h != crane.chart_hash:
        return (f"The charts in {os.path.basename(it.path)} changed since {crane.name} was placed: the new charts are "
                "used. Check the plan again.")
    return rig_changed(crane)


# ---------------------------------------------------------------------------------------------------------------------
# cranes in the project

def plan(scene):
    return scene.fresing.lifting


# task 0490 (0483 B7 rows 2–3): every message shows next to the button that caused it, on a row the panel always has
_SAID = {"text": None, "where": "", "warn": False}
PLACES = ("main", "equip", "load", "rig", "hook", "path", "plan")


def say(scene, text: str, where: str, warn: bool = False) -> None:
    """The plan's message (kept with the project) and the panel row it shows on (``PLACES``: the sub-panel whose
    button caused it; "main": the section's own Hook to here); ``warn``: drawn red."""
    plan(scene).message = text
    _SAID.update(text=text, where=where, warn=warn)


def said_warns(scene) -> bool:
    return bool(_SAID["warn"]) and _SAID["text"] == plan(scene).message


def place_of(text: str) -> str:
    """The row a message written without ``say`` shows on (by its first words)."""
    if text.startswith(("Lift path", "Checked along")):
        return "path"
    if text.startswith(("Plan sheet", "Drawings")):
        return "plan"
    if text.startswith(("Hook to here", "Out of reach")):
        return "hook"
    if text.startswith(("Placed ", "Removed ")):
        return "equip"
    return "main"


def said(scene, where: str) -> str:
    """The message when it belongs on the row ``where``, else ''."""
    text = plan(scene).message
    if not text:
        return ""
    at = _SAID["where"] if _SAID["text"] == text else place_of(text)
    return text if at == where else ""


def active_crane(scene):
    c = picked_crane(scene)
    return c if c is not None and c.root is not None else None


def picked_crane(scene):
    """The crane picked in the list, also when its model is gone (deleted): Remove takes the rest out (0209 row 4)."""
    L = plan(scene)
    if 0 <= L.crane_index < len(L.cranes):
        return L.cranes[L.crane_index]
    return None


def select_crane(scene, index: int) -> None:
    """A click in Equipment also picks the load when there is exactly one on this hook."""
    L = plan(scene)
    L.crane_index = index
    c = active_crane(scene)
    if c is not None:
        matches = [i for i, ld in enumerate(L.loads) if ld.rig_state == "HUNG" and ld.hung_on == c.name]
        if len(matches) == 1:
            L.load_index = matches[0]


def active_load(scene):
    L = plan(scene)
    if 0 <= L.load_index < len(L.loads):
        return L.loads[L.load_index]
    return None


def prefix(crane) -> str:
    return crane.name + SEP


def sheet_of(data: dict) -> dict:
    r = data["rig"]
    return {"model": data.get("class", data.get("name", "")), "step": r["step"], "joints": r["joints"],
            "cylinders": r.get("cylinders", []), "poses": r.get("poses", []), "start_pose": r.get("start_pose", "")}


def unique_name(scene, base: str) -> str:
    taken = {c.name for c in plan(scene).cranes} | {j.name.split(SEP)[0] for j in scene.fresing.joints if SEP in j.name}
    if base not in taken:
        return base
    n = 2
    while f"{base} {n}" in taken:
        n += 1
    return f"{base} {n}"


def crane_objects(scene, crane) -> list:
    """The crane's own objects, its root's with it. A crane drawn in the ship's own model (task 0858b): only what its joints
    move and the rope drawn for it – the ship's other parts are not the crane's."""
    if crane.root is None:
        return []
    if not crane.in_ship:
        return logic.subtree(crane.root)
    mine = [ob for j in own_joints(scene, crane) for ob in (j.frame, j.motion) if ob is not None]
    names = {o.name for o in mine}
    out = {}
    for ob in mine:
        up = ob.parent
        while up is not None and up.name not in names:
            up = up.parent
        if up is None:                         # (the others are below one of these)
            out.update((o.name, o) for o in logic.subtree(ob))
    for r in crane.rope_objects:
        if r.obj is not None:
            out.setdefault(r.obj.name, r.obj)
    for c in scene.fresing.cylinders:
        if c.name.startswith(prefix(crane)):
            from . import cylinders
            for part in cylinders.barrel_objs(c) + cylinders.rod_objs(c):
                out.update((o.name, o) for o in logic.subtree(part))
    for r in crane.foot:                       # what it stands on or hinges in: pedestal, hinge feet, winch frame
        if r.obj is not None:
            out.setdefault(r.obj.name, r.obj)
    return list(out.values())


def own_names(scene, crane) -> set:
    """The names of the crane's own objects: what a click or a ray for its hook goes through (task 0858b: never the ship
    a crane is drawn in)."""
    return {o.name for o in crane_objects(scene, crane)} | ({crane.root.name} if crane.root is not None else set())


def own_objects(root) -> list:
    """Task 0687: a crane model's own objects – its root and everything below it in Blender's parent tree (parts,
    sub-assemblies, joint and cylinder empties, its rope) – from one walk of the file."""
    return logic.subtree(root)


def import_model(context, step: str, quality: str = "normal", up: str = "Z", bounds: bool = True, set_up: bool = True):
    """The STEP as a further model of the project (the importer's normal path), waiting for it: the model's root.
    The first model of a project also gets the camera, render settings and world of a new import; ``set_up`` False (task 0883j): never, the
    scene is somebody's street already."""
    from ..importer.runner import ImportJob
    from .ops_import import cache_root, finish_import
    scene = context.scene
    first = set_up and not build.model_roots(scene)
    job = ImportJob(step, quality, cache_root())
    if not job.cached:
        job.start()
        while not job.poll():
            time.sleep(0.1)
    if job.error:
        raise RuntimeError(f"The crane's model could not be read: {job.error}")
    return finish_cache(context, job.cache_dir, first, up, bounds=bounds)


def finish_cache(context, cache_dir: str, first: bool, up: str = "Z", bounds: bool = True):
    """The crane's model built from its import cache as a further model of the project. Task 0687: beside a model only
    the crane's own objects are locked, sorted into groups and measured (``bounds`` False: not measured here – the
    caller measures the crane once it stands where it goes, ``place``)."""
    from . import sheet
    from .ops_import import finish_import
    scene = context.scene
    before = {g.name for g in scene.fresing.groups}
    up = up if up in ("Y", "Z") else "Z"      # task 0203: an own crane drawn with Y up
    if first:
        from . import surroundings
        with surroundings.a_crane_comes():           # task 0858b: put down on the app's vessel, it does not move her
            root = finish_import(context, cache_dir, up)
    else:
        root = build.build(cache_dir)
        logic.set_up_axis(root, up)
        own = own_objects(root)
        logic.lock_all(scene, objs=own)
        logic.apply_rules(scene, objs=own)
        logic.rebuild_tree(scene)
        if bounds:
            logic.update_bounds(scene, roots=[root])
    root["fr_quality"] = "normal"
    condition.begins(root)                         # task 0921a: a crane of the library is nearly new
    root["fr_lift_groups"] = sorted({g.name for g in scene.fresing.groups} - before)   # Remove takes them again
    return root


def rig_model(context, root, item, name: str = "", rope: bool = True, scene=None):
    """Rig an imported crane model from its equipment file and add it to the plan: the crane item. ``rope`` False
    (task 0687, ``place``): the CAD hoist rope is not made a cable here – the reeving that follows replaces it. Task
    0687: the rig is made aside (``aside``): its many small updates see only the crane."""
    scene = scene if scene is not None else context.scene
    with aside(scene, root):
        return _rig(scene, root, item, name, rope)


def _rig(scene, root, item, name: str, rope: bool):
    from . import sheet
    data = item.data
    name = unique_name(scene, name or item.name)
    groups_before = {g.name for g in scene.fresing.groups}
    m = sheet.Model(scene, sheet_of(data), root=root, prefix=name + SEP)
    root["fr_lifting"] = name
    hb = m.by_name.get((data["rig"].get("hook") or {}).get("assembly", ""), [])
    if hb:                                     # the hook block's place in the CAD pose, in the model's frame
        _update()
        R = np.array(root.matrix_world)
        hb[0]["fr_lift_cad"] = (np.linalg.inv(R) @ np.array(hb[0].matrix_world)).ravel().tolist()
    sheet.make_joints(scene, m)
    if item.kind == "a_frame":                 # task 0858b: its payout joint follows the tilt by a table
        from . import lifting_deck
        from ..core import lifting_frame
        fr = lifting_frame.FrameRig(data)
        if fr.payout_joint:
            lifting_deck.write_payout(scene, name + SEP + fr.payout_joint, name + SEP + fr.role["tilt"], fr)
    sheet.make_cylinders(scene, m)
    _tracks(scene, m, data)
    sheet.set_values(scene, {}, m, update=False)   # (all at 0 as made; the update below)
    sheet.make_poses(scene, m)
    if rope:
        _rope_or_note(scene, m, data)
    made = {g.name for g in scene.fresing.groups} - groups_before        # the rope's look group ("Power cables" …)
    root["fr_lift_groups"] = sorted(set(root.get("fr_lift_groups", [])) | made)
    L = plan(scene)
    c = L.cranes.add()
    c.name = name
    c.item_path = item.path or item.folder
    c.item_name = item.name
    c.builtin = bool(item.builtin)
    c.root = root
    keep_file_marks(c, item)
    c.pose = data["rig"].get("start_pose", "")
    L.crane_index = len(L.cranes) - 1
    from . import swing
    swing.start(swing.crane_hoist(scene, c))           # task 0803b: a new crane's load swings a little
    from . import lifting_hook_choice as HC            # task 0833e: a loader crane's fixed hook lies on its truck
    HC.show(scene, c)
    _update()
    return c


def keep_file_marks(c, item) -> None:
    """What a crane keeps of its file when it comes into the plan: the hashes that notice a changed file, the largest
    counterweight, the winch's numbers and an A-frame's Hold the hook's height (task 0858b)."""
    from . import lifting_deck
    try:
        c.chart_hash = LL.chart_hash(item)
    except LL.LibraryError:
        c.chart_hash = ""
    c.rig_hash = rig_hash(item)
    c.builtin = bool(item.builtin)
    c["hold"] = bool((item.data.get("winch") or {}).get("hold", False))
    lifting_deck.fill_winch(c.winch, item.data)
    c.winch_set = True
    vals = LR.setup_values(charts_of(c))
    if vals.get("counterweight"):
        c.counterweight = lifting.tonnes(vals["counterweight"][-1])     # the models carry their largest


# ---------------------------------------------------------------------------
# task 0687: a crane is rigged aside
# ---------------------------------------------------------------------------
#
# Rigging a crane makes ~30 small steps that each need Blender's places of the crane's new objects (joints on its parts,
# cylinders on the joints, the rope on the hook block): every step ends in a scene update. Beside a big model each of
# those updates rebuilt Blender's relations of the WHOLE project – ~2.4 s at 25k objects, 7–8 s at 100k – though only
# the crane changed (study 0669: one crane 197 s beside the 100k ship). While a crane is rigged its collection is also
# in a scene of its own, and the context's scene and view layer are that scene's: every update the steps make works out
# the crane alone (~5 ms); the project's own scene is updated once, at the end of the action. The rig's data (joints,
# cylinders, poses, the plan) is written on the project's scene as always – every step is handed it. Joint and cylinder
# empties hidden in the view while aside (``hide_set``, per view layer) are hidden in the project's view layer too.

ASIDE_SCENE = "FR crane being placed"
_ASIDE: list = []           # the project scene's name while a crane is rigged aside (re-entrant: nested asides join)
ASIDE_STATS: list = []      # the last asides: {"objects": n in the crane's scene, "updates": n there} (tests)


@contextlib.contextmanager
def aside(scene, root):
    """Rig the crane of ``root`` aside: see above. Nothing changes when its model has no collection of its own, in the
    background of a render, or when a crane is rigged aside already."""
    coll = root.users_collection[0] if root is not None and root.users_collection else None
    main_vl = bpy.context.view_layer
    if (_ASIDE or coll is None or coll == scene.collection or main_vl is None
            or getattr(main_vl, "id_data", None) != scene):
        yield
        return
    from . import flex
    tmp = bpy.data.scenes.new(ASIDE_SCENE)
    made_flex = bpy.data.collections.get(flex.COLLECTION) is None
    stat = {"objects": 0, "updates": 0}
    try:
        tmp.collection.children.link(coll)
        fc = flex._collection(scene)            # hoses' and cables' shapes (tracks, a cable): evaluated with the crane
        tmp.collection.children.link(fc)
        tvl = tmp.view_layers[0]
        _ASIDE.append(scene.name)

        def count(sc, _dg=None):
            if sc == tmp:
                stat["updates"] += 1
        bpy.app.handlers.depsgraph_update_post.append(count)
        try:
            with bpy.context.temp_override(scene=tmp, view_layer=tvl):
                yield
        finally:
            _ASIDE.pop()
            if count in bpy.app.handlers.depsgraph_update_post:
                bpy.app.handlers.depsgraph_update_post.remove(count)
        # what the steps hid in the view (per view layer) – in the project too. The cables' collection may be gone
        # (the rope's one-piece cable taken out by the reeving): look it up again
        for c in (coll, bpy.data.collections.get(flex.COLLECTION)):
            try:
                objs = list(c.all_objects) if c is not None else []
            except ReferenceError:
                objs = []
            for ob in objs:
                try:
                    if ob.hide_get(view_layer=tvl) and not ob.hide_get(view_layer=main_vl):
                        ob.hide_set(True, view_layer=main_vl)
                except RuntimeError:
                    pass
        stat["objects"] = len(tmp.objects)
    finally:
        try:
            bpy.data.scenes.remove(tmp)
        except ReferenceError:
            pass
        if made_flex:
            fc = bpy.data.collections.get(flex.COLLECTION)
            if fc is not None and not fc.all_objects and not fc.children:
                bpy.data.collections.remove(fc)
        ASIDE_STATS.append(stat)
        del ASIDE_STATS[:-20]


def _rope_or_note(scene, m, data) -> None:
    try:
        _rope(scene, m, data)
    except Exception as exc:  # noqa: BLE001 - a rope that cannot follow must not stop the placing
        print("Fresing Render (lifting): the hoist rope stays as drawn:", exc)


def _tracks(scene, m, data) -> None:
    from . import tracks
    for t in data["rig"].get("tracks") or []:
        wheels = [m.by_name[w][0] for w in t["wheels"]]
        tracks.add(scene, wheels, m.by_name[t["link"]][0], [m.by_name[r][0] for r in t["riders"]],
                   joint=m.jn(t["joint"]), name=m.jn(t["name"]))


def _rope(scene, m, data) -> None:
    """The hoist rope as a cable whose end stays on the hook block (4 Motion > Cables and paths)."""
    from . import paths
    for cab in data["rig"].get("cables") or []:
        part = m.by_name.get(cab["part"], [None])[0]
        block = m.by_name.get(cab.get("end_on", ""), [None])[0]
        if part is None or block is None:
            continue
        hb = block if block.type == "MESH" else next((o for o in logic.descendants(block) if o.type == "MESH"), block)
        it = paths.add_cable(scene, m.jn(cab["name"]))
        paths.read_cad(scene, it, part)
        it = paths.find(scene, m.jn(cab["name"]))
        sh = paths.shape_now(scene, it)
        c = np.array(hb.matrix_world.translation)
        end = "a" if np.linalg.norm(sh[0] - c) < np.linalg.norm(sh[-1] - c) else "b"
        paths.set_end(scene, it, end, hb)


def _rest_matrix(root):
    """The root's place without vessel motion (its own matrix: a model root has no parent)."""
    return root.matrix_basis if root.parent is None else root.matrix_world


def rest_point(scene, world, ob=None):
    """A point clicked on what is shown (world, m) where it is on a still sea (0209 row 11: with vessel motion on the
    deck moves, and the crane rides on it by its own constraint). ``ob`` (task 0858b): what was clicked – with several vessels
    each has a motion of its own."""
    from . import vessel_motion
    if ob is not None and len(vessel_motion.settings(scene).ships):
        return np.array(vessel_motion.moved(ob).inverted_safe() @ Vector(tuple(world)))
    if vessel_motion.effective(scene) and vessel_motion.rig("pivot") is not None:
        return np.array(vessel_motion.to_rest(scene, Vector(tuple(world))))
    return np.asarray(world, float)


def place_at(crane, location, heading: float) -> None:
    """Put the crane's model with its slew axis on ``location`` (m, on a still sea: ``rest_point`` of a click), turned
    by ``heading`` (radians). The root's own matrix is set: with vessel motion on, its constraint moves it with the
    deck (setting the world matrix counted the vessel's move twice: 0.34 m into the deck, 0209 row 11)."""
    _put_root(crane.root, location, heading)
    _update()
    try:
        from . import paths
        paths.refresh(bpy.context.scene, force=True)
    except Exception:  # noqa: BLE001
        pass


def _put_root(root, location, heading: float) -> None:
    """The root's own matrix for ``place_at`` (no scene update)."""
    s = float(np.linalg.norm(np.array(_rest_matrix(root))[:3, 0]))
    M = Matrix.Translation(Vector(location)) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Scale(s, 4)
    if root.parent is None:
        root.matrix_basis = M
    else:
        root.matrix_world = M


def heading_of(crane) -> float:
    M = np.array(_rest_matrix(crane.root))
    return float(math.atan2(M[1, 0], M[0, 0]))


def location_of(crane) -> Vector:
    """Where the crane's slew axis stands (m, on a still sea)."""
    return Vector(_rest_matrix(crane.root).translation)


def place(context, path: str, location=(0.0, 0.0, 0.0), heading: float = 0.0, name: str = "", set_up: bool = True, on=None):
    """Import, rig and place a library item (no window needed): the crane item. ``on`` (task 0858b): the object it is put down
    on – the crane then belongs to that object's vessel. ``set_up`` False: camera, world and render
    settings stay as they are."""
    on = on.name if on is not None else ""       # (the import may make the surroundings again)
    item = item_at(path)
    if not item.ok:
        raise RuntimeError(item.problems[0])
    if not item.model or not item.model.lower().endswith((".step", ".stp")):
        raise RuntimeError(f"{item.name}: no STEP model next to its file.")
    try:
        LR.rig_for(item.data)
    except LR.ReachError as exc:
        raise RuntimeError(f"{item.name}: {exc}") from exc
    # Task 0687: the crane touches only itself – its objects are sorted, locked, rigged, posed, moved and measured in
    # a scene that holds only the crane (``aside``), nothing else of the project is read; its hoist rope is reeved at
    # once (made a one-piece cable first only when the reeving cannot be done). The steps are the old ones – rigged
    # at the origin, then put where it goes – so its joint arrows turn with it as before.
    from . import sheet
    scene = context.scene
    root = import_model(context, item.model, up=str((item.data.get("rig") or {}).get("up_axis", "Z")), bounds=False, set_up=set_up)
    name_ = unique_name(scene, name or item.name)
    with aside(scene, root):
        _update()                              # the crane's new objects' places for the rig (only the crane's)
        c = rig_model(context, root, item, name_, rope=False, scene=scene)
        _put_root(c.root, location, heading)
        _update()
        try:                                   # task 0232: a new crane's rope runs in its falls
            from . import lifting_rope
            lifting_rope.reeve(scene, c)
        except Exception as exc:  # noqa: BLE001 - the one-piece rope stays; Reeve the rope says why
            print("Fresing Render (lifting): the rope stays in one piece:", exc)
            c = crane_named(scene, name_)
            _rope_or_note(scene, sheet.Model(scene, sheet_of(item.data), root=c.root, prefix=prefix(c)), item.data)
    c = crane_named(scene, name_)
    if on:
        from . import lifting_deck
        lifting_deck.stand_on(scene, c, bpy.data.objects.get(on))
    logic.update_bounds(scene, roots=[c.root])     # the project's one update of this action
    return c


def finish_placing(scene, crane) -> None:
    """Task 0687: the last step of Place… with the mouse (``ops_lifting``): the new crane's rope reeved in a scene that
    holds only the crane (in the project's scene each step of the reeving rebuilt every object's relations), then its
    box measured – the project's one update after the click."""
    from . import lifting_rope
    if not lifting_rope.is_reeved(crane):
        name = crane.name
        with aside(scene, crane.root):
            try:                                   # task 0490: a new crane is reeved
                lifting_rope.reeve(scene, crane)
            except Exception as exc:  # noqa: BLE001 - the one-piece rope stays; Reeve the rope says why
                print("Fresing Render (lifting): the rope stays in one piece:", exc)
        crane = crane_named(scene, name)
    if crane is not None and crane.root is not None:
        logic.update_bounds(scene, roots=[crane.root])
    _update()


def crane_named(scene, name: str):
    return next((c for c in plan(scene).cranes if c.name == name), None)


def crane_of_root(scene, root):
    """The crane placed as this model. (A crane drawn in the ship's own model, task 0858b, is not her: None.)"""
    for c in plan(scene).cranes:
        if c.root == root and not c.in_ship:
            return c
    return None


def own_joints(scene, crane) -> list:
    p = prefix(crane)
    return [j for j in scene.fresing.joints if j.name.startswith(p)]


def remove(scene, crane) -> dict:
    """Take a placed crane out of the project: its cables, tracks, cylinders, poses, joints, model and plan data."""
    from . import animation, cylinders, paths, sheet, tracks
    if crane.in_ship:                                 # task 0858b: the ship keeps her crane's parts and joints
        from . import lifting_deck
        return lifting_deck.let_go(scene, crane)
    s = scene.fresing
    name, p = crane.name, prefix(crane)
    root = crane.root
    gone = {"cables": 0, "tracks": 0, "cylinders": 0, "poses": 0, "joints": 0, "objects": 0, "animations": 0}
    if animation.has_keys(scene):
        animation.clear_keys(scene)
    gone["animations"] = _remove_lift_paths(scene, crane)        # 0380 row 25: the proposed lift goes with its crane
    from . import lifting_rig, lifting_rope           # task 0232: a load on its hook is set down, its rope goes
    with on_still_sea(scene):                         # (task 0817: set down where the ship rests)
        lifting_rig.on_crane_removed(scene, crane)
    from . import vehicle_rig                         # task 0847b: a crane on its own wheels
    mine = vehicle_rig.of_top(scene, root) if root is not None else None
    if mine is not None:
        vehicle_rig.take_off(scene, mine)
        crane = crane_named(scene, name)
    from . import lifting_multi                       # task 0610: a lift on it stays, says so and plays nothing
    lifting_multi.crane_removed(scene, crane)
    # task 0687: the rope's objects go in the one removal below (unreeve took them out one by one: each a look through
    # the whole file); its drum joint is one of the crane's joints
    rope = [r.obj for r in crane.rope_objects if r.obj is not None]
    rope_trees = {m.node_group for ob in rope for m in ob.modifiers if m.type == "NODES" and m.node_group is not None}
    rope_meshes = {ob.data for ob in rope if ob.type == "MESH" and ob.data is not None}
    gone["objects"] += len(rope)
    crane.rope_objects.clear()
    crane.reeved = False
    for i in reversed(range(len(s.cables))):
        if s.cables[i].name.startswith(p):
            paths.remove(scene, i)
            gone["cables"] += 1
    for i in reversed(range(len(s.tracks))):
        if s.tracks[i].name.startswith(p):
            tracks.remove(scene, i)
            gone["tracks"] += 1
    for n in [c.name for c in s.cylinders if c.name.startswith(p)]:      # names: removing one changes the list
        cylinders.remove(scene, cylinders.find(scene, n))
        gone["cylinders"] += 1
    for i in reversed(range(len(s.poses))):
        if s.poses[i].name.startswith(p):
            s.poses.remove(i)
            gone["poses"] += 1
    s.poses_index = max(0, min(s.poses_index, len(s.poses) - 1))
    # the joints: their empties go with the model; riders first so nothing is moved back onto a joint that is gone.
    # A joint renamed in 4 Motion > Joints is found by its empties inside the crane's model (0209 row 14).
    inside = {o.name for o in [root] + list(root.children_recursive)} if root is not None else set()
    names = [j.name for j in s.joints if j.name.startswith(p)
             or (j.motion is not None and j.motion.name in inside) or (j.frame is not None and j.frame.name in inside)]
    # task 0687: the outside joints that followed one of the crane's – the only couplings to write again
    gone_names = set(names)
    followers = [j.name for j in s.joints if j.name not in gone_names
                 and (j.follows in gone_names or j.follows and j.follows2 in gone_names)]
    empties = []
    for n in sorted(names, key=lambda n: -joints.depth(scene, joints.find(scene, n))):
        j = joints.find(scene, n)
        empties += [ob for ob in (j.motion, j.frame) if ob is not None]
        idx = next(i for i, x in enumerate(s.joints) if x.name == n)
        s.joints.remove(idx)
        gone["joints"] += 1
    s.joints_index = max(0, min(s.joints_index, len(s.joints) - 1))
    obs = []
    if root is not None:
        from . import tree_maps
        maps = tree_maps.Maps()                    # one walk of the file, not one per part (0414 point 21)
        obs = [root] + list(logic.descendants(root))
        meshes = {o.data for o in obs if o.type == "MESH" and o.data is not None}
        colls = {c for o in obs for c in maps.collections(o) if c != scene.collection}
        mats = {m for o in obs if o.type == "MESH" for m in o.data.materials if m is not None}
        mats |= {sl.material for o in obs for sl in o.material_slots if sl.material is not None}
        added = list(root.get("fr_lift_groups", []))
    # task 0687: every object in ONE removal (one at a time each looked through the whole file: 45 s at 100k)
    doomed = {}
    for o in rope + empties + obs:
        try:
            doomed.setdefault(o.name, o)
        except ReferenceError:
            pass
    joint_obs = {o.name for o in empties + rope if _alive(o)}
    n_models = sum(1 for o in obs if _alive(o) and o.name not in joint_obs)
    if doomed:
        bpy.data.batch_remove(list(doomed.values()))
    gone["objects"] += n_models
    joints.refresh_couplings(scene, names=followers, update=False)
    dead = []
    for x in list(rope_meshes) + list(rope_trees):
        try:
            if x.users == 0:
                dead.append(x)
        except ReferenceError:
            pass
    if dead:
        bpy.data.batch_remove(dead)
    if root is not None:
        dead = []
        for me in meshes:
            try:
                if me.users == 0:
                    dead.append(me)
            except ReferenceError:
                pass
        if dead:
            bpy.data.batch_remove(dead)
        used = {str(o.get(build.PROP_GROUP, "")) for o in scene.objects} if added else set()
        for g in added:                            # the Looks groups only its parts had
            i = scene.fresing.groups.find(g)
            if i >= 0 and g not in used:
                scene.fresing.groups.remove(i)
                m = bpy.data.materials.get(g)
                if m is not None:
                    mats.add(m)
        scene.fresing.groups_index = max(0, min(scene.fresing.groups_index, len(scene.fresing.groups) - 1))
        dead = []
        for m in mats:
            try:
                if m.users == 0:
                    dead.append(m)
            except ReferenceError:
                pass
        if dead:
            bpy.data.batch_remove(dead)
        for coll in colls:                         # the model's own collection, when nothing else is in it
            try:
                if not coll.objects and not coll.children:
                    bpy.data.collections.remove(coll)
            except ReferenceError:
                pass
    from . import flex
    col = bpy.data.collections.get(flex.COLLECTION)     # made by the hoist rope / tracks; made again when needed
    if col is not None and not col.all_objects and not col.children:
        bpy.data.collections.remove(col)
    condition.tidy()                               # task 0807b: a worn crane's look out of materials others use
    L = plan(scene)
    idx = next(i for i, c in enumerate(L.cranes) if c.name == name)
    L.cranes.remove(idx)
    L.crane_index = max(0, min(L.crane_index, len(L.cranes) - 1))
    logic.rebuild_tree(scene)
    logic.update_bounds(scene, roots=[])     # task 0687: the others' kept boxes; the crane's is gone
    forget()
    _update()
    return gone


def _alive(ob) -> bool:
    try:
        ob.name
        return True
    except ReferenceError:
        return False


def _remove_lift_paths(scene, crane) -> int:
    """The proposed lift paths (Lift path & checks) that move this crane's joints: removed, with the plan's path and
    its checks. Your own animations stay."""
    from . import lifting_path
    s = scene.fresing
    p = prefix(crane)
    L = plan(scene)
    n = 0
    for i in reversed(range(len(s.animations))):
        a = s.animations[i]
        if lifting_path.is_proposed(a) and any(b.joint.startswith(p) for b in a.blocks):
            if L.path_anim == a.name:
                L.path_anim, L.path_result = "", ""
            s.animations.remove(i)
            n += 1
    s.animations_index = max(0, min(s.animations_index, len(s.animations) - 1))
    return n


def pose_names(crane) -> list:
    try:
        return [p["name"] for p in item_at(path_of(crane)).data["rig"].get("poses", [])]
    except Exception:  # noqa: BLE001
        return []


def apply_pose(scene, crane, name: str) -> bool:
    from . import sheet
    ok = sheet.apply_own_pose(scene, prefix(crane) + name)
    if ok:
        crane.pose = name
        _let_go(scene, crane)
        _after_move(scene)
        keep_for_build(scene, crane)
    return ok


def _let_go(scene, crane) -> None:
    """A crane that is put in a pose or moved by the plan has its hook free (task 0847f: it is tied to the bumper while it drives)."""
    from . import hook_tie
    hook_tie.let_go(scene, crane)


def values(scene, crane) -> dict:
    """The crane's driven joints' values as its file writes them (degrees, mm), by the file's names."""
    p = prefix(crane)
    out = {}
    for j in scene.fresing.joints:
        if j.name.startswith(p) and not j.follows:
            v = joints.get_value(j)
            out[j.name[len(p):]] = math.degrees(v) if j.kind == "ROTATE" else v * 1000.0
    return out


def set_values(scene, crane, vals: dict) -> None:
    from . import lifting_hook_choice as HC
    p = prefix(crane)
    if HC.in_use(crane):                       # task 0833e: no rope: the hoist stands where the fixed hook hangs
        hoist = (item_at(path_of(crane)).data["rig"].get("hook") or {}).get("joint", "Hoist")
        vals = dict(vals, **{hoist: float(HC.fixed_block(crane)["hoist"])})
    for k, v in vals.items():
        j = joints.find(scene, p + k)
        if j is None or j.follows:
            continue
        joints.set_value(j, math.radians(v) if j.kind == "ROTATE" else v / 1000.0, use_limits=False)
    if "Hook tie" not in vals:
        _let_go(scene, crane)
    _after_move(scene)
    keep_for_build(scene, crane)


def keep_for_build(scene, crane) -> None:
    """Task 0214 (0209 row 3): after a Build the next Build first puts back the pose it saved; the crane's joints as
    the plan just set them (Hook to here, a crane pose, Above the load) go into that saved pose, so Build keeps them."""
    s = scene.fresing
    if not s.anim_restore_saved:
        return
    p = prefix(crane)
    have = {v.joint: v for v in s.anim_restore_pose.joints}
    for j in s.joints:
        if not j.name.startswith(p) or j.follows:
            continue
        v = have.get(j.name)
        if v is None:
            v = s.anim_restore_pose.joints.add()
            v.joint = j.name
        v.value = joints.get_value(j)


def moved(scene, crane) -> None:
    """The crane's joints were set by the plan: what follows them, and the pose the next Build starts from."""
    _after_move(scene)
    keep_for_build(scene, crane)
    _READ.pop(crane.name, None)


def _after_move(scene) -> None:
    from . import linkages
    linkages.refresh_all(scene)
    _update()
    try:
        from . import paths
        paths.refresh(scene, force=True)
    except Exception:  # noqa: BLE001
        pass
    scene.fresing.bounds_valid = False


def to_model(crane, world) -> np.ndarray:
    """A world point (m) in the crane's model frame (mm)."""
    R = np.array(crane.root.matrix_world)
    return (np.linalg.inv(R) @ np.r_[np.asarray(world, float), 1.0])[:3] * 1000.0


def to_world(crane, p_mm) -> np.ndarray:
    R = np.array(crane.root.matrix_world)
    return (R @ np.r_[np.asarray(p_mm, float) / 1000.0, 1.0])[:3]


def hook_world(scene, crane) -> np.ndarray:
    return to_world(crane, rig_of(crane).hook(values(scene, crane)))


def setup(scene, crane) -> dict:
    """The set-up the chart is picked for: counterweight (kg) and outrigger spread (m: from the pose, or typed)."""
    out = {"counterweight": lifting.kg(crane.counterweight)}
    if crane.spread_from_pose:
        try:
            sp = LR.outrigger_spread(item_at(path_of(crane)).data, values(scene, crane))
        except Exception:  # noqa: BLE001
            sp = None
        if sp is not None:
            out["outriggers"] = sp
    else:
        out["outriggers"] = float(crane.outriggers)
    if crane.hs > 0.0:                         # task 0858b
        out["hs"] = round(float(crane.hs), 4)
    if item_at(path_of(crane)).kind == "a_frame":
        out["moving"] = bool(crane.tilting)
    return out


def line_pull(scene, crane, gross: float | None):
    """Task 0232, check C10: the hoist line's pull for a gross load (kg) on the crane's falls, against its winch. Task
    0833e: grey, with the reason (``details["why"]``), for a load on the hook without rope and for a crane whose file has
    another rope now than the one it was placed with."""
    from . import lifting_hook_choice as HC
    from . import lifting_rope
    data = item_at(path_of(crane)).data
    falls = lifting_rope.falls_of(data)
    why = old_rope(crane) or ("the load hangs on the hook fixed to the boom's end, not on the rope" if HC.in_use(crane) else "")
    if gross is None:                            # incomplete live readout, never a separate plan's numeric gross
        from . import cable_lift
        why = cable_lift.MISSING
    if why:
        return lifting.Result("C10", "Hoist line pull", "", inputs={"gross": gross, "falls": 0}, details={"why": why},
                              message=f"Hoist line pull: not checked – {why}.")
    mx = (data.get("limits") or {}).get("max_line_pull")
    k = float((data.get("reeving") or {}).get("k", lifting.K_ROLLER))
    fm = lifting.MASS_UNITS[LL.units_of(data)[0]]
    from ..core import lifting_reeve as RV
    return lifting.hoist_line_pull(gross, falls, None if mx is None else float(mx) * fm, k=k,
                                   ropes=RV.ropes_in(data.get("reeving") or {}, falls))


def boom_choices(crane) -> list:
    """The boom lengths (m) a plan may keep (task 0533, user tests L2): the chart's boom lengths the crane's telescope
    reaches, rising; [] when the boom does not telescope (a crawler's lattice boom: its one model boom)."""
    rig = rig_of(crane)
    rng = LR.boom_range(rig)
    if rng is None:
        return []
    out = set()
    for c in charts_of(crane):
        b = (c.config or {}).get("boom")
        if isinstance(b, (int, float)) and rng[0] - LR.BOOM_TOL <= float(b) <= rng[1] + LR.BOOM_TOL:
            out.add(round(float(b), 3))
    return sorted(out)


def boom_kept(crane) -> float | None:
    """The boom length the plan keeps for this crane (m), or None: the shortest that reaches."""
    b = float(getattr(crane, "boom_m", 0.0) or 0.0)
    return b if b > 0.0 else None


def boom_words(crane) -> str:
    b = boom_kept(crane)
    return f"boom kept at {ut.dist(b)} (your choice)" if b else "the shortest boom that reaches"


def hook_to(scene, crane, world_point, load=None) -> LR.Answer:
    """Put the hook (plumb) on a world point: the answer; the crane moves only when it is ok. The boom length is the
    plan's choice (``crane.boom_m``, task 0533) or the shortest that reaches."""
    check_joints(scene, crane)
    from . import lifting_hook_choice as HC
    was = HC.in_use(crane)
    other = HC.follow(scene, crane, load)          # task 0833e: a loader crane's largest loads hang on its fixed hook
    rig = rig_of(crane)
    mass = load_at(scene, crane, load)
    try:
        a = LR.hook_to(rig, to_model(crane, world_point), values(scene, crane), charts_of(crane), setup(scene, crane),
                       load_kg=mass.load_kg * mass.contingency + mass.rigging_kg,
                       hook_block_kg=hook_block_kg(crane), boom_m=boom_kept(crane))
    except LR.ReachError:
        HC.back(scene, crane, was)
        raise
    if a.ok:
        set_values(scene, crane, a.values)
        crane.pose = ""                            # no longer one of the file's poses
        where = "above" if a.height >= 0 else "below"
        msg = (f"Hook to here: radius {ut.m(a.radius, 2)}, hook {ut.m(abs(a.height), 2)} {where} the crane's base, boom "
               f"{ut.m(a.boom, 2)}" + (" (kept)" if boom_kept(crane) else ""))
        if getattr(rig, "frame", False):       # task 0858b
            msg = (f"Hook to here: {ut.m(abs(a.radius), 2)} {'outside' if a.radius >= 0 else 'inside'} the hinges, tilted to "
                   f"{ut.deg(rig.boom_angle(a.values), 1)}, hook {ut.m(abs(a.height), 2)} {where} its base")
        if a.use is not None:              # task 0490 (0483 row 11): the panel's number (with the rigging), one rounding
            ro = readout(scene, crane, load)
            if isinstance(ro, str) or ro.use is None:
                msg += " – " + (ro if isinstance(ro, str) else ro.words)
            else:
                msg += f", crane use {ro.use * 100:.0f} %."
        else:                                      # 0209 row 32: past the chart's longest radius (or no chart)
            ro = readout(scene, crane, load)
            why = ro if isinstance(ro, str) else (ro.reason or ro.words)
            a.warning = f"no crane use: {why}" if why else "no crane use: no chart for this radius."
            msg += f" – {a.warning}"
        plan(scene).message = msg + (f" {other}." if other else "")
    else:
        HC.back(scene, crane, was)
        plan(scene).message = a.reason
    return a


# ---------------------------------------------------------------------------------------------------------------------
# the readout (cached: the panel's draw only builds the key)

_READ: dict = {}


def _key(scene, crane, load):
    from . import lifting_deck as LDK
    vals = tuple(sorted((k, round(v, 4)) for k, v in values(scene, crane).items()))
    R = tuple(round(x, 6) for row in crane.root.matrix_world for x in row)
    st = (round(crane.counterweight, 6), crane.spread_from_pose, round(crane.outriggers, 6), crane.item_path)
    ld = None
    if load is not None:
        ld = (load.name, load.mass_mode, round(load.mass_t, 6), round(load.contingency, 6),
              round(load.volume_mass, 3), load.source, load.sling, load.shackle, load.spreader,
              round(load.leg_length, 4), round(load.top_length, 4), len(load.points))
    return (crane.name, vals, R, st, ld, crane.hook_fixed, _mtime(item_at(path_of(crane)).path or path_of(crane)),
            LDK.key(crane))


NO_PARTS = "Load '{name}' has no parts left: its model was removed. Remove this load or use other parts."


if TYPE_CHECKING:
    from .cable_lift import HookLoad


class HookMass(NamedTuple):
    load_kg: float
    contingency: float
    rigging_kg: float
    suspended: HookLoad

    def numbers(self):
        return dict(load_kg=self.load_kg, contingency=self.contingency, rigging_kg=self.rigging_kg,
                    missing=self.suspended.missing)


def load_at(scene, crane, load, frame=None) -> HookMass:
    """The mass on this hook in kg, excluding its block. Apply contingency to the selected load once.
    A built landing carries that load only between lift-off and set-down. Cable contacts are per picture."""
    from . import cable_lift, lifting_landing, lifting_rig
    t = scene.frame_current + scene.frame_subframe if frame is None else frame
    m, factor, gear = 0.0, 1.0, 0.0
    if load is not None:
        m, factor = load_mass(scene, load)[0], float(load.contingency)
        gear = lifting_rig.rigging_mass(load)
        if load.rig_state == "HUNG" and load.hung_on == crane.name:
            first, last = lifting_landing.span(scene, crane)
            if (first is not None and t < first) or (last is not None and t > last):
                m = 0.0
    suspended = cable_lift.hook_load(scene, crane, frame)
    if suspended.cable:
        m, factor = m * factor + suspended.cable, 1.0
    return HookMass(m, factor, gear + suspended.gear, suspended)


def readout(scene, crane, load=None) -> LR.Readout | str:
    """The crane's live readout, or the reason there is none (a sentence)."""
    if load is not None and load.kind == "PARTS" and not load_parts(load):      # task 0337 (0328 row 24)
        return NO_PARTS.format(name=load.name)
    if crane.root is None:
        return f"{crane.name}: its model is gone. Remove it from the plan."
    try:
        mass = load_at(scene, crane, load)
        suspended = mass.suspended
        key = _key(scene, crane, load), mass
    except Exception as exc:  # noqa: BLE001
        return str(exc)
    got = _READ.get(crane.name)
    if got is not None and got[0] == key:
        return got[1]
    try:
        check_joints(scene, crane)
        rig = rig_of(crane)
        out = LR.readout(rig, values(scene, crane), charts_of(crane), setup(scene, crane), load_kg=mass.load_kg,
                         contingency=mass.contingency, hook_block_kg=hook_block_kg(crane), rigging_kg=mass.rigging_kg)
        if suspended.missing:
            out.gross = out.use = out.result = None
            if out.status != lifting.RED:
                out.status = lifting.NOT_CHECKED
            out.words = f"{lifting.STATUS_WORDS[out.status]} – {suspended.missing}"
        elif suspended.cable:
            out.chart_note += (f" Includes {suspended.cable:.1f} kg of hanging cable and {suspended.gear:.1f} kg of gear "
                               "(estimate, no allowance for motion).")
    except LR.ReachError as exc:
        out = str(exc)
    _READ[crane.name] = (key, out)
    return out


def forget() -> None:
    try:
        from . import lifting_path              # task 0348: the live rows go with the readout
        lifting_path.forget()
        from . import lifting_zones             # task 0349: the clearance and the drawing with them
        lifting_zones.forget()
        from . import lifting_wrap              # task 0604a: the part meshes read for slings round a part
        lifting_wrap.forget()
        from . import lifting_deck              # task 0858b: which vessel each crane stands on
        lifting_deck.forget()
        from . import lifting_inhook            # task 0813: the hooks measured
        lifting_inhook.forget()
        from . import lifting_plan              # task 0661: the support points kept per mesh and per obstacle
        lifting_plan.forget_meshes()
    except ImportError:
        pass
    _READ.clear()
    _SOLID.clear()
    _ITEM.clear()
    _RIG.clear()
    _CHARTS.clear()


# ---------------------------------------------------------------------------------------------------------------------
# loads

_SOLID: dict = {}       # mesh session uid -> (polygon count, Solid in the mesh's coordinates)


def _tree(tree=None):
    """Task 0661: ONE part tree for a whole question about a load – ``logic.descendants`` without a tree walks the
    whole scene each time (a load of an engine's 1,752 parts and sub-assemblies built it 21,000 times: 167 s)."""
    return tree if tree is not None else logic.cached_tree()


def load_parts(load, tree=None) -> list:
    """The mesh parts of a load (sub-assemblies opened up), each once."""
    if load.kind == "BOX":
        return [load.box] if load.box is not None else []
    if hasattr(load, "get") and load.get("fr_foundation"):
        return [load.carrier] if load.carrier is not None else []
    tree = _tree(tree)
    out, seen, opened = [], set(), set()
    for r in load.parts:
        ob = r.obj
        if ob is None or ob.name in opened:
            continue                                   # a sub-assembly opened up already (its parts are in the load too)
        opened.add(ob.name)
        for o in [ob] + list(tree.descendants(ob)):
            if o.type == "MESH" and o.name not in seen and o.get(build.PROP_KIND) in ("part", None):
                seen.add(o.name)
                out.append(o)
            elif o.type != "MESH":
                opened.add(o.name)
    return out


def load_of_object(scene, ob, tree=None):
    """The load a part (or sub-assembly) is in, or None."""
    if ob.get("fr_load_box"):
        # A box has no CAD parts. Its name can change, so match the object itself.
        return next((ld for ld in plan(scene).loads if ld.kind == "BOX" and ld.box == ob), None)
    tree = _tree(tree)
    names = {o.name for o in [ob] + list(tree.descendants(ob))}
    up = ob
    while up is not None:
        names.add(up.name)
        up = build.logical_parent(up)
    for ld in plan(scene).loads:
        if not ld.parts:
            continue
        held = {o.name for o in load_parts(ld, tree)} | {r.obj.name for r in ld.parts if r.obj is not None}
        if names & held:
            return ld
    return None


def _solid_of(ob) -> LD.Solid:
    me = ob.data
    key = build.mesh_id(me)
    got = _SOLID.get(key)
    if got is not None and got[0] == len(me.polygons):
        return got[1]
    me.calc_loop_triangles()
    n = len(me.loop_triangles)
    tris = np.zeros(n * 3, np.int64)
    me.loop_triangles.foreach_get("vertices", tris)
    pts = np.zeros(len(me.vertices) * 3)
    me.vertices.foreach_get("co", pts)
    sol = LD.solid(pts.reshape(-1, 3), tris.reshape(-1, 3))
    _SOLID[key] = (len(me.polygons), sol)
    return sol


def _group_material(scene, ob) -> tuple[str, str]:
    g = str(ob.get(build.PROP_GROUP, "") or "")
    grp = scene.fresing.groups.get(g) if g else None
    return (g or "(no group)"), (grp.material if grp is not None else "")


def compute(scene, load) -> dict:
    """Volume, mass by volume x density and the CoG of the load's parts (world), and which parts are not closed."""
    if hasattr(load, "get") and load.get("fr_foundation") and load.parts and load.parts[0].obj is not None:
        # The steel take-off excludes cosmetic seams and counts hollow members as hollow.
        from . import lifting_foundation as foundation
        mass, centre = foundation.load_numbers(foundation.job(load))
        cog = logic.world(load.parts[0].obj) @ Vector(centre)
        return {"volume": mass / foundation.F.STEEL, "mass": mass, "cog": cog, "open": [], "parts": 1}
    parts = load_parts(load)
    items, vol, open_parts = [], 0.0, []
    dens = {d.name: d.density for d in load.densities}
    for ob in parts:
        M = np.array(logic.world(ob))          # task 0381a: also a hidden (disabled) part's place
        det = abs(float(np.linalg.det(M[:3, :3])))
        if load.kind == "BOX":
            sol = _solid_of(ob)
            v, c = sol.volume * det, (M @ np.r_[sol.centroid, 1.0])[:3]
            items.append((v, c, "(box)"))
            vol += v
            continue
        sol = _solid_of(ob)
        if not sol.closed:
            open_parts.append(str(ob.get(build.PROP_NAME, ob.name)))
            corners = np.array([list(v) for v in ob.bound_box])
            lo, hi = corners.min(axis=0), corners.max(axis=0)
            sol = LD.box_solid(lo, hi)
        v = sol.volume * det
        c = (M @ np.r_[sol.centroid, 1.0])[:3]
        g, mat = _group_material(scene, ob)
        if g not in dens:
            d = load.densities.add()
            d.name = g
            d["density"] = LD.density_of(mat)
            dens[g] = d.density
        items.append((v * dens[g], c, g))
        vol += v
    if load.kind == "BOX":
        mass, cog = (lifting.kg(load.mass_t), items[0][1]) if items else (0.0, np.zeros(3))
    else:
        mass, cog = LD.combine([(m, c) for m, c, _g in items])
    return {"volume": vol, "mass": mass, "cog": cog, "open": open_parts, "parts": len(parts)}


def refresh_load(scene, load) -> None:
    """Work the load out again and put the computed CoG (a marker set by hand stays where it is)."""
    _update()                              # places of parts and boxes just made or moved
    by_hand = cog_by_hand(load)
    r = compute(scene, load)
    load.volume = r["volume"]
    load.volume_mass = r["mass"] if load.kind == "PARTS" else lifting.kg(load.mass_t)
    load.open_parts = ", ".join(r["open"][:20]) + (f" and {len(r['open']) - 20} more" if len(r["open"]) > 20 else "")
    carrier = load_parts(load)[0] if load_parts(load) else None
    load.carrier = carrier
    if carrier is not None:
        Mi = np.linalg.inv(np.array(carrier.matrix_world))
        load.cog_local = tuple((Mi @ np.r_[r["cog"], 1.0])[:3])
    mk = ensure_marker(scene, load)
    if mk is not None and not by_hand:
        mk.location = Vector(load.cog_local)
        mk["fr_cog_auto"] = list(load.cog_local)
    _READ.clear()


def ensure_marker(scene, load):
    """The CoG marker: an empty that rides on the load's first part (it moves with the load)."""
    if load.carrier is None:
        return None
    mk = load.marker
    if mk is None or mk.name not in bpy.data.objects:
        mk = bpy.data.objects.new(MARKER_PREFIX + load.name, None)
        mk.empty_display_type = "SPHERE"
        mk.empty_display_size = 0.05
        mk["fr_cog"] = load.name
        mk.hide_render = True
        coll = load.carrier.users_collection[0] if load.carrier.users_collection else scene.collection
        coll.objects.link(mk)
        load.marker = mk
    if mk.parent != load.carrier:
        mk.parent = load.carrier
        mk.matrix_parent_inverse = Matrix.Identity(4)
    return mk


def cog_by_hand(load) -> bool:
    mk = load.marker
    if mk is None or mk.name not in bpy.data.objects:
        return False
    auto = mk.get("fr_cog_auto")
    if auto is None:
        return False
    return (Vector(mk.location) - Vector(tuple(auto))).length > 1e-6


def back_to_computed(scene, load) -> None:
    mk = ensure_marker(scene, load)
    if mk is not None:
        mk.location = Vector(load.cog_local)
        mk["fr_cog_auto"] = list(load.cog_local)
    _READ.clear()


def cog_world(load):
    mk = load.marker
    if mk is not None and mk.name in bpy.data.objects:
        if mk.parent is not None:          # worked out: a marker just made or moved has no world matrix yet
            return np.array((mk.parent.matrix_world @ mk.matrix_parent_inverse @ mk.matrix_basis).translation)
        return np.array(mk.matrix_world.translation)
    if load.carrier is not None:
        return np.array(load.carrier.matrix_world @ Vector(load.cog_local))
    return None


def load_mass(scene, load) -> tuple[float, str]:
    """(mass in kg, its source in words) – entered, or volume x density ("estimate")."""
    if load is None:
        return 0.0, ""
    if load.kind == "BOX" or load.mass_mode == "ENTERED":
        return lifting.kg(load.mass_t), LD.SOURCES.get(load.source, "")
    return float(load.volume_mass), "estimate (volume x density)"


def load_top(load) -> float | None:
    """The highest point of the load (world z, m)."""
    tops = []
    for ob in load_parts(load):
        M = logic.world(ob)
        tops += [(M @ Vector(c)).z for c in ob.bound_box]
    return max(tops) if tops else None


def new_load(scene, objs, name: str = ""):
    """A load of parts or sub-assemblies. Refused (ValueError) for a part already in another load."""
    objs = [o for o in objs if o is not None and o.get(build.PROP_KIND) in ("part", "assembly")]
    if not objs:
        raise ValueError("Select parts or sub-assemblies of the model first (click them in the 3D view or the "
                         "Structure list).")
    tree = _tree()
    names = {o.name for o in objs}

    def inside(o) -> bool:                          # under another object of the selection: asked with that one
        up = build.logical_parent(o)
        while up is not None:
            if up.name in names:
                return True
            up = build.logical_parent(up)
        return False
    tops = [o for o in objs if not inside(o)]
    held: dict = {}                                 # task 0661: each load's objects once, not once per part asked
    for other in plan(scene).loads:
        for o in load_parts(other, tree):
            held.setdefault(o.name, other)
        for r in other.parts:
            if r.obj is not None:
                held.setdefault(r.obj.name, other)
    for o in tops:
        mine = [o] + list(tree.descendants(o))
        up = build.logical_parent(o)
        while up is not None:
            mine.append(up)
            up = build.logical_parent(up)
        other = next((held[x.name] for x in mine if x.name in held), None)
        if other is not None:
            raise ValueError(f"{o.get(build.PROP_NAME, o.name)} is in the load '{other.name}' already: a part can be "
                             "in one load only.")
    if any(crane_of_root(scene, root) is not None for root in {build.model_root_of(o) for o in tops} - {None}):
        raise ValueError("A placed crane cannot be a load.")
    own = {n for c in plan(scene).cranes if c.in_ship for n in own_names(scene, c)}
    if any(x.name in own for o in tops for x in [o, *tree.descendants(o)]):
        raise ValueError("That is (or holds) a crane of the plan: it cannot be a load.")
    L = plan(scene)
    ld = L.loads.add()
    ld.name = _unique_load(scene, name or str(objs[0].get(build.PROP_NAME, objs[0].name)))
    condition.begins(ld)                            # task 0921a: its lifting gear
    ld.kind = "PARTS"
    for o in objs:
        r = ld.parts.add()
        r.obj = o
    L.load_index = len(L.loads) - 1
    refresh_load(scene, ld)
    if ld.mass_t == 0.0 and ld.volume_mass > 0:
        ld["mass_t"] = round(lifting.tonnes(ld.volume_mass), 3)
    return ld


def _unique_load(scene, base: str) -> str:
    taken = {x.name for x in plan(scene).loads}
    if base not in taken:
        return base
    n = 2
    while f"{base} {n}" in taken:
        n += 1
    return f"{base} {n}"


def new_box(scene, size, mass_t: float, location=None, name: str = ""):
    """A box load (length x width x height, m) standing on ``location`` (m, on a still sea; the 3D cursor when None –
    taken back to a still sea when vessel motion is on, as a click on the moving deck). With vessel motion on it rides
    on the deck like the models (``vessel_motion.followers``, 0209 row 16)."""
    lx, wy, hz = (max(float(v), 0.001) for v in size)
    me = bpy.data.meshes.new(BOX_PREFIX + (name or "Box"))
    x, y = lx / 2, wy / 2
    vs = [(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0), (-x, -y, hz), (x, -y, hz), (x, y, hz), (-x, y, hz)]
    fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(vs, [], fs)
    me.update()
    L = plan(scene)
    ld = L.loads.add()
    ld.name = _unique_load(scene, name or "Box")
    condition.begins(ld)                            # task 0921a: its lifting gear
    ob = bpy.data.objects.new(BOX_PREFIX + ld.name, me)
    ob["fr_load_box"] = ld.name
    scene.collection.objects.link(ob)
    loc = Vector(location) if location is not None else Vector(tuple(rest_point(scene, scene.cursor.location)))
    ob.location = loc
    try:
        from . import materials
        mat = materials.ensure_material("Lifting load box", "paint_satin", "RAL 1003")
        ob.data.materials.append(mat)
    except Exception:  # noqa: BLE001
        pass
    ld.kind = "BOX"
    ld.box = ob
    ld["mass_t"] = float(mass_t)
    ld.mass_mode = "ENTERED"
    L.load_index = len(L.loads) - 1
    try:
        from . import vessel_motion
        vessel_motion.sync(scene)
    except Exception:  # noqa: BLE001
        pass
    refresh_load(scene, ld)
    return ld


def remove_load(scene, load) -> None:
    L = plan(scene)
    name = load.name
    from . import lifting_multi, lifting_rig
    lifting_multi.load_removed(scene, load)
    lifting_rig.remove(scene, load)                  # task 0232: its rigging goes, its parts stand where they stood
    for ob in (load.marker, load.box):
        if ob is not None and ob.name in bpy.data.objects:
            me = ob.data if ob.type == "MESH" else None
            bpy.data.objects.remove(ob, do_unlink=True)
            if me is not None and me.users == 0:
                bpy.data.meshes.remove(me)
    idx = next(i for i, x in enumerate(L.loads) if x.name == name)
    L.loads.remove(idx)
    L.load_index = max(0, min(L.load_index, len(L.loads) - 1))
    _READ.clear()


def _ship_cranes_after_update(scene, by_uid) -> list[str]:
    """Task 0858b: a crane drawn in the ship's own model goes on in the new revision: its root and its hook block are looked up
    again, by the joints the update carried over."""
    notes = []
    for c in plan(scene).cranes:
        if not c.in_ship:
            continue
        roots = {build.model_root_of(m) for j in own_joints(scene, c) for m in joints.members(j)} - {None}
        if len(roots) == 1:
            c.root = next(iter(roots))
            from . import lifting_deck
            lifting_deck.read_foot(scene, c)
        gone = missing_joints(scene, c)
        if gone:
            notes.append(f"Crane {c.name}: its joint '{gone[0]}' is not in the new revision: set the crane up again")
            continue
        block = (item_at(path_of(c)).data["rig"].get("hook") or {}).get("assembly", "") if item_at(path_of(c)).ok else ""
        for ob in logic.subtree(c.root) if block and c.root is not None else ():
            if str(ob.get(build.PROP_NAME, ob.name)) == block:
                with joints.cad_pose(scene):
                    _update()
                    R = np.array(c.root.matrix_world)
                    ob["fr_lift_cad"] = (np.linalg.inv(R) @ np.array(logic.world(ob))).ravel().tolist()
                break
        from . import lifting_deck
        try:
            lifting_deck.rig_payout(scene, c)
        except (LR.ReachError, RuntimeError) as exc:
            notes.append(f"Crane {c.name}: {exc}")
    return notes


def after_model_update(scene, by_uid, mapping) -> list[str]:
    """Task 0214 (0209 row 1): a model update made new objects for the load's parts. Each part reference goes to its
    part in the new revision (``by_uid``: old part ID -> new object; a roll-back hands the old objects back the same
    way), the CoG marker rides on the new first part, a CoG set by hand stays at its place. Parts that are gone in the
    new revision are named in the update's report."""
    notes = _ship_cranes_after_update(scene, by_uid)
    from . import lifting_multi                  # task 0610: a multi-crane lift's load is measured at rest too
    lifting_multi.before_model_update(scene)
    kept = {o.as_pointer() for o in by_uid.values() if o is not None}   # task 0345: objects the update kept (their
    for ld in plan(scene).loads:                                       # ID may be the new one already)
        if ld.kind != "PARTS":
            continue
        hand = cog_by_hand(ld)
        if ld.rig_state != "NONE":                   # task 0232: measure the CoG with the load at rest
            from . import lifting_rig
            lifting_rig._detach(ld)
            _update()
        hand_world = cog_world(ld) if hand else None
        moved, gone = False, []
        for i in reversed(range(len(ld.parts))):
            ob = ld.parts[i].obj
            if ob is None:
                continue
            if ob.as_pointer() in kept:
                moved = True                         # the same object, perhaps in a new place: measure again
                continue
            uid = ob.get(build.PROP_UID)
            new = by_uid.get(uid) if uid is not None else None
            if new is not None:
                if new != ob:
                    ld.parts[i].obj = new
                    moved = True
            elif uid is not None and str(mapping.get(uid, "")).startswith("gone:"):
                gone.append(str(ob.get(build.PROP_NAME, ob.name)))
                ld.parts.remove(i)
                moved = True
        if not moved:
            continue
        refresh_load(scene, ld)
        mk = ld.marker
        if hand and hand_world is not None and mk is not None and ld.carrier is not None:
            mk.location = Vector(tuple((np.linalg.inv(np.array(ld.carrier.matrix_world))
                                        @ np.r_[hand_world, 1.0])[:3]))
        if gone:
            notes.append(f"Lifting load '{ld.name}': {len(gone)} of its parts are gone in the new revision ("
                         + ", ".join(gone[:5]) + (" …" if len(gone) > 5 else "") + ")"
                         + ("; it has no parts left" if not ld.parts else ""))
    from . import lifting_rig, lifting_wrap
    notes += lifting_wrap.after_model_update(scene, by_uid)   # task 0604a: slings round a part (at rest, re-drawn)
    lifting_rig.after_model_update(scene, by_uid)    # task 0232: lift points and the hang on the new parts
    lifting_multi.after_model_update(scene)          # task 0610: the multi-crane lift's hang on the new parts
    _update()
    _READ.clear()
    return notes


# ---------------------------------------------------------------------------------------------------------------------
# lifting on a moving ship (task 0817)

@contextlib.contextmanager
def on_still_sea(scene):
    """Inside: ship, crane and load stand as on a still sea, so a hang is worked out plumb and a place measured there is
    right at every moment; afterwards what is in a lift moves with the ship again. Nothing without vessel motion."""
    from . import vessel_motion
    if not vessel_motion.effective(scene) or vessel_motion.rig("pivot") is None:
        yield
        return
    try:
        with vessel_motion.at_rest(scene):
            yield
    finally:
        vessel_motion.sync(scene)


def hang(scene, crane, load):
    """``lifting_rig.hang`` with the ship held still: the button Hang on the hook."""
    from . import lifting_rig, vessel_motion
    with on_still_sea(scene):
        h = lifting_rig.hang(scene, crane, load)
        if load.hang is not None and vessel_motion.ASHORE in load.hang:
            del load.hang[vessel_motion.ASHORE]
    return h


def set_down(scene, load, crane=None) -> str:
    """``lifting_rig.set_down`` with the ship held still: the button Set down. On the deck (or bare ground, the level the
    crane stands on) the load rides with the ship from then on; on something that does not ride along – a quay marked
    Still, the seabed – it stays there."""
    from . import lifting_rig, vessel_motion
    with on_still_sea(scene):
        words = lifting_rig.set_down(scene, load, crane)
        mode = vessel_motion.surface_mode(scene, _stands_on(scene, load))
        if mode:
            load.hang[vessel_motion.ASHORE] = mode
    return words


def _stands_on(scene, load):
    """The object under the load's lowest point (None: nothing drawn there)."""
    from . import lifting_rig as RG
    P = RG._lowest(RG.load_points(load))
    ign = RG.ignored(scene, load)
    dg = bpy.context.evaluated_depsgraph_get()
    best = (-1e9, None)
    for p in P[:RG.MOST]:
        o, d = Vector((float(p[0]), float(p[1]), float(p[2]) + 0.05)), Vector((0.0, 0.0, -1.0))
        for _ in range(64):
            hit, loc, _n, _i, ob, _m = scene.ray_cast(dg, o, d)
            if not hit:
                break
            ob = getattr(ob, "original", ob)
            if ob.name in ign:
                o = loc + d * 1e-4
                continue
            gap = float(loc.z) - float(p[2])
            if gap > best[0] + 1e-4:
                best = (gap, ob)
            break
    return best[1]


def above_load(scene, load, rigging: bool = False, crane=None) -> np.ndarray | None:
    """Where Above the load puts the hook (world, m): plumb over the CoG, the clearance above the load's top – both
    measured where the load rests (on the hook: where it stood before it was hung; task 0490, 0483 B7 row 1).
    ``rigging``: plus the rigging's height (legs, shackles, master link, spreader as Hang works them out), so that once
    hung the load is the clearance above where it rests (the button; ``crane``: whose hook, else the active one)."""
    from . import lifting_rig
    c, top = lifting_rig.rest_cog(load), lifting_rig.rest_top(load)
    if c is None or top is None:
        return None
    h = 0.0
    if rigging:
        crane = crane or active_crane(scene)
        if crane is not None:
            h = lifting_rig.rigging_height(scene, crane, load)[0]
    return np.array([c[0], c[1], top + h + float(load.clearance)])


def load_changed(scene, recompute: bool = True) -> None:
    if scene is None:
        return
    _READ.clear()
    if recompute:
        ld = active_load(scene)
        if ld is not None:
            r = compute(scene, ld)
            ld.volume_mass = r["mass"] if ld.kind == "PARTS" else lifting.kg(ld.mass_t)
    try:                                            # task 0833a: the Lifting gear window never keeps the old numbers
        from . import gear_rating
        gear_rating.again()
    except Exception as exc:  # noqa: BLE001 – a setting is changed: never stopped by a drawing's numbers
        print("Fresing Render: the lifting gear could not be rated again:", exc)


# ---------------------------------------------------------------------------------------------------------------------
# the example the tour, the PC check and the tests share: an AT-40 beside the test crane, its boom as the load

EXAMPLE_CRANE = "AT-40"
EXAMPLE_LOAD = "BOOM.ASM"
EXAMPLE_MASS = 1.2          # t, "from the drawing"


def set_up_example(context, crane: str = EXAMPLE_CRANE, load_part: str = EXAMPLE_LOAD, gap: float = 6.0):
    """In a project with the test crane: place the crane (built-in sample) ``gap`` m beside the model, its boom
    towards it, set up on its outriggers; the test crane's boom becomes the load (1.2 t from the drawing, CoG
    computed); Hook to here above the load. Returns (crane item, load item, answer)."""
    scene = context.scene
    roots = [r for r in build.model_roots(scene) if crane_of_root(scene, r) is None]
    if not roots:
        raise RuntimeError("Import the test crane first.")
    mn, mx = (np.asarray(v, float) for v in logic.update_bounds(scene))
    centre = 0.5 * (mn + mx)
    c = place(context, os.path.join(LL.BUILTIN_DIR, crane), (float(mx[0]) + gap, float(centre[1]), float(mn[2])),
              math.pi)
    apply_pose(scene, c, "Set up")
    part = next((o for o in logic.descendants(roots[0]) if o.get(build.PROP_NAME) == load_part), None)
    if part is None:
        raise RuntimeError(f"The model has no {load_part}.")
    ld = new_load(scene, [part], "Test crane boom")
    ld.mass_mode = "ENTERED"
    ld.mass_t = EXAMPLE_MASS
    ld.source = "DRAWING"
    a = hook_to(scene, c, above_load(scene, ld), ld)
    return c, ld, a


def _layout(crane):
    """The maker's layout of a placed crane: a built-in class, or a crane made from numbers (task 0204)."""
    from ..lifting_model import classes as C
    from ..lifting_model import params
    try:
        cls = params.class_of_data(item_at(path_of(crane)).data)
    except (OSError, ValueError, LL.LibraryError):
        cls = C.CLASSES.get(crane.item_name)
    return C.layout(cls) if cls is not None else None


def check_rig(scene) -> str:
    """The first crane: every pose of its file puts the hook block where the maker's kinematics say (ValueError)."""
    L = plan(scene)
    if not L.cranes or L.cranes[0].root is None:
        raise ValueError("no crane in the lifting plan")
    c = L.cranes[0]
    from ..lifting_model import classes as C
    lay = _layout(c)
    if lay is None:
        raise ValueError(f"{c.item_name} is neither a built-in class nor a crane made from numbers")
    was = values(scene, c)
    worst = 0.0
    try:
        for p in pose_names(c):
            apply_pose(scene, c, p)
            want = to_world(c, C.hook_point(lay, values(scene, c)))
            got = _hook_block_world(scene, c)
            if got is None:
                raise ValueError("the crane has no hook block")
            worst = max(worst, float(np.linalg.norm(got - want)))
    finally:
        set_values(scene, c, was)
    if worst > 0.005:
        raise ValueError(f"a pose puts the hook block {worst * 1000:.1f} mm off the crane's kinematics")
    n = len(own_joints(scene, c))
    if not all(j.name.startswith(prefix(c)) for j in own_joints(scene, c)) or n == 0:
        raise ValueError("the crane's joints do not carry its name")
    return f"{c.name}: {n} joints, {len(pose_names(c))} poses, hook block within {worst * 1000:.2f} mm"


def check_cog(scene) -> str:
    """The first load: a CoG marker inside the load's box, computed (ValueError)."""
    L = plan(scene)
    if not L.loads:
        raise ValueError("no load in the lifting plan")
    ld = L.loads[0]
    c = cog_world(ld)
    if c is None:
        raise ValueError("the load has no CoG marker")
    pts = []
    for ob in load_parts(ld):
        M = logic.world(ob)
        pts += [list(M @ Vector(v)) for v in ob.bound_box]
    pts = np.array(pts)
    if not (np.all(c >= pts.min(axis=0) - 1e-6) and np.all(c <= pts.max(axis=0) + 1e-6)):
        raise ValueError("the CoG marker lies outside the load")
    if cog_by_hand(ld):
        raise ValueError("the CoG marker was moved by hand")
    m, src = load_mass(scene, ld)
    return f"{ld.name}: {lifting.tonnes(m):.2f} t ({src}), CoG at {c[0]:.2f}, {c[1]:.2f}, {c[2]:.2f} m"


def check_example(scene) -> str:
    """The example as set up: raises ValueError with a plain reason, else a one-line summary."""
    L = plan(scene)
    if not L.cranes or not L.loads:
        raise ValueError("no crane or no load in the lifting plan")
    c, ld = L.cranes[0], L.loads[0]
    rig = rig_of(c)
    from ..lifting_model import classes as C
    lay = _layout(c)
    if lay is None:
        raise ValueError(f"{c.item_name} is neither a built-in class nor a crane made from numbers")
    vals = values(scene, c)
    want = to_world(c, C.hook_point(lay, vals))
    hook = _hook_block_world(scene, c)
    if hook is None or np.linalg.norm(hook - want) > 0.005:
        raise ValueError(f"the hook block is not where the crane's kinematics put it ({_mm(hook, want)})")
    above = above_load(scene, ld)
    if np.linalg.norm(hook - above) > 0.005:
        raise ValueError(f"the hook is not above the load ({_mm(hook, above)})")
    ro = readout(scene, c, ld)
    if isinstance(ro, str) or ro.use is None:
        raise ValueError(f"no crane use at the hook: {ro if isinstance(ro, str) else ro.reason}")
    from . import lifting_rig
    ref = lifting.crane_use(load_mass(scene, ld)[0] * ld.contingency, ro.radius, ro.chart,
                            hook_block=hook_block_kg(c), rigging=lifting_rig.rigging_mass(ld))
    if abs(ref.use - ro.use) > 1e-9:
        raise ValueError("the crane use shown is not the chart's")
    if cog_world(ld) is None:
        raise ValueError("the load has no CoG marker")
    _ = rig
    return (f"{c.name}: radius {ro.radius:.2f} m, gross {lifting.tonnes(ro.gross):.2f} t, crane use "
            f"{ro.use * 100:.0f} % – {ro.words}")


def _mm(a, b) -> str:
    if a is None:
        return "not found"
    return units.show(np.linalg.norm(np.asarray(a) - np.asarray(b)), "size", unit="mm", decimals=1, choice=units.PLAIN) + " off"


def _hook_block_world(scene, crane):
    """Where the hook block's hook point is now, read from the block's own place (not from the kinematics)."""
    F = _hook_frame_world(scene, crane)
    return None if F is None else F[:3, 3]


def _hook_frame_world(scene, crane):
    """The hook's frame now (4 x 4, world, m; task 0813): the origin = the hook point, the axes = the block's."""
    from . import sheet
    data = item_at(path_of(crane)).data
    hook = data["rig"]["hook"]
    m = sheet.Model(scene, sheet_of(data), root=crane.root, prefix=prefix(crane))
    hits = m.by_name.get(hook["assembly"], [])
    if not hits:
        return None
    ob = hits[0]
    cad = ob.get("fr_lift_cad")
    if cad is None:
        return None
    R = np.array(crane.root.matrix_world)
    C0 = np.array(cad).reshape(4, 4)                            # the block in the CAD pose, model frame
    now = np.linalg.inv(R) @ np.array(logic.world(ob))          # the block now, model frame (hidden too: task 0833e)
    P = np.eye(4)
    P[:3, 3] = np.asarray(hook["point"], float) / 1000.0        # the CAD hook point, model frame (m)
    return R @ now @ np.linalg.inv(C0) @ P


# ---------------------------------------------------------------------------------------------------------------------
# the CoG symbol (drawn on top of everything; nothing in bpy.data but the markers themselves)

_DRAW = {"handle": None}


def cog_shown(scene) -> bool:
    """The CoG symbol is drawn only where the project's workspace shows the Lifting plan's load (0209 row 33: it was
    drawn in every workspace, the Client view too)."""
    try:
        from . import workspaces
        return bool(workspaces.shows(scene, "lifting.load"))
    except Exception:  # noqa: BLE001
        return True


def _under():
    """The dark under-line colour for texts and lines with no backing (task 0549a3); None = nothing to add."""
    try:
        from . import ui_colours
        return ui_colours.palette().under
    except Exception:  # noqa: BLE001 - no theme / no Blender: draw as before
        return None


def _draw_cog():
    ctx = bpy.context
    scene = getattr(ctx, "scene", None)
    if scene is None or not hasattr(scene, "fresing") or not scene.fresing.lifting.loads:
        return
    region, rv3d = ctx.region, ctx.region_data
    if region is None or rv3d is None:          # task 0533 (T3): drawn in a camera view too; a render never draws it
        return
    if not cog_shown(scene):
        return
    import blf
    import gpu
    from bpy_extras.view3d_utils import location_3d_to_region_2d
    from gpu_extras.batch import batch_for_shader
    shader = gpu.shader.from_builtin("UNIFORM_COLOR")
    gpu.state.blend_set("ALPHA")
    under = _under()
    for ld in scene.fresing.lifting.loads:
        w = cog_world(ld) if load_parts(ld) else None          # a load whose parts are gone has no CoG to show
        if w is None:
            continue
        p = location_3d_to_region_2d(region, rv3d, Vector(w))
        if p is None:
            continue
        r = 11.0
        for q in range(4):              # four quarters, black and white in turn: the usual CoG symbol
            a0 = q * math.pi / 2
            pts = [(p.x, p.y)] + [(p.x + r * math.cos(a0 + t * math.pi / 2 / 8), p.y + r * math.sin(a0 + t * math.pi / 2 / 8))
                                  for t in range(9)]
            tris = [(0, i, i + 1) for i in range(1, 9)]
            batch = batch_for_shader(shader, "TRIS", {"pos": pts}, indices=tris)
            shader.uniform_float("color", (0.05, 0.05, 0.05, 1.0) if q % 2 == 0 else (1.0, 1.0, 1.0, 1.0))
            batch.draw(shader)
        ring = [(p.x + (r + 1) * math.cos(t * math.pi / 16), p.y + (r + 1) * math.sin(t * math.pi / 16))
                for t in range(33)]
        batch = batch_for_shader(shader, "LINE_STRIP", {"pos": ring})
        shader.uniform_float("color", (0.05, 0.05, 0.05, 1.0))
        batch.draw(shader)
        blf.size(0, 12)
        words = "CoG" + (" (by hand)" if cog_by_hand(ld) else "")
        if under is not None:
            blf.color(0, *under)
            blf.position(0, p.x + r + 6, p.y - 5, 0)
            blf.draw(0, words)
        blf.position(0, p.x + r + 5, p.y - 4, 0)
        blf.color(0, 1.0, 1.0, 1.0, 1.0)
        blf.draw(0, words)
    gpu.state.blend_set("NONE")


def register():
    if _DRAW["handle"] is None and not bpy.app.background:
        _DRAW["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw_cog, (), "WINDOW", "POST_PIXEL")
    if _load_post not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_load_post)
    from . import lifting_path                  # task 0348: the use bar beside the hook
    lifting_path.register()
    from . import lifting_zones                 # task 0349: reach rings, exclusion zone, ground footprint
    lifting_zones.register()
    from . import winch_sea                   # task 0858d: the winches of cranes at sea
    winch_sea.register()


def unregister():
    from . import lift_readout, lifting_path, winch_sea, lifting_zones
    lift_readout.unregister()
    winch_sea.unregister()
    lifting_zones.unregister()
    lifting_path.unregister()
    if _DRAW["handle"] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_DRAW["handle"], "WINDOW")
        _DRAW["handle"] = None
    if _load_post in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_load_post)


@bpy.app.handlers.persistent
def _load_post(_dummy=None):
    forget()
    _LIB["items"] = None
    from . import lifting_multi                  # task 0610: the multi-crane lifts' share bars are made again
    lifting_multi.T.forget()
    for sc in bpy.data.scenes:
        if hasattr(sc, "fresing"):
            try:
                lifting_multi.after_load(sc)
            except Exception as exc:  # noqa: BLE001
                print("Fresing Render: a multi-crane lift could not be worked out again:", exc)


def _update():
    bpy.context.view_layer.update()


MAT_TAG = "fr_crane_mat"                  # on a crane mat drawn under an outrigger pad (the test tour's)


def web_objects(scene) -> list:
    """Task 0735, for the web 3D page (``web3d.hooks``): the loads made as a box and the crane mats."""
    return [ob for ob in scene.objects if ob.type == "MESH" and (ob.get("fr_load_box") or ob.get(MAT_TAG))]


WEB_PARTS = web_objects
