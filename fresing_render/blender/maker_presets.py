"""Saved workshops and presets in the scene (task 0625a, from prep P0625; the file: ``core/workshop_presets``).

* ``save(scene, name, folder, keep_plan)`` – the project's workshop (its settings text, 0620a) + its floor plan as it
  was loaded (0619; a PDF page with its line art) + a picture from above → ``<name>.frsurr`` in a "Surroundings"
  folder.
* ``use(scene, saved, how, where)`` – a saved one, a built-in hall or another project's workshop into this project:
  ``how`` = "replace" (the workshop there goes) or "add" (merged into it, ids renamed, corners within 5 cm joined);
  ``where`` = "model" (its biggest room's middle under the models' middle – only the WORKSHOP moves, never the
  machine: 0468), "beside" (with "add": to the right of the one there, 0625b) or "own" (its own coordinates – a company's real hall where the machines are placed by hand). It
  pushes no undo step of its own: the button that calls it is the one step (a text property + new objects, as every
  maker change).
* ``save_environment(scene, name, level)`` (task 0625d) – the workshop as it stands (walls, floor, doors, cranes, a
  light under every lamp) as plain meshes in ONE collection, in a ``.blend`` of its own in an Environments folder
  (0507's ``add_own``): for people and PCs that do not use the maker. The project is left as it was.
* ``presets()`` – the four built-in halls, then every ``.frsurr`` of the Surroundings folders with its level badge.
* ``source_of(scene)`` – where the workshop came from (``FRMaker.source``: name, level, file, sha256), while it is
  that workshop: a token in the source and in the workshop's settings must agree (a new rectangle drops it).
* ``models_listing.workshop(sc)`` / ``bring_from_project(scene, path, entry, how, where)`` – Add model from project…
  (0523 / 0551c): the hidden listing a save writes holds the scene's workshop text (a few KB), so the window lists it
  without opening the project; its plan picture / DXF text is appended by name (one small datablock, no scene link).
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import tempfile
import time
import uuid
from dataclasses import dataclass

import bpy
import numpy as np

from ..core import workshop as W
from ..core import workshop_presets as P
from ..core import workshop_site as S
from . import maker_workshop as MW

KIND = "surroundings"               # the Locations kind (core/locations.py, already there since 0619)
PLAN_KEYS = ("kind", "file_name", "page", "pages", "unit_m", "turn", "x", "y", "fade", "in_picture", "scaled",
             "u0", "v0", "w", "h")
SOURCE_KEY = "source_key"           # in the workshop's ``more``: the token its ``FRMaker.source`` carries too
LEVEL_WORDS = {"builtin": "Built in", "company": "Company", "department": "Department", "mine": "Mine",
               "project": "From a project"}
LAST: dict = {}                     # the last use's times and notes (tests, the PC check)


# ----------------------------------------------------------------------------------------------------------------------
# the plan as it was loaded
# ----------------------------------------------------------------------------------------------------------------------

def plan_choices(scene) -> dict:
    p = scene.fresing.maker.plan
    out = {k: getattr(p, k) for k in PLAN_KEYS if hasattr(p, k)}
    out["layers"] = {ly.name: bool(ly.use) for ly in p.layers}
    return out


def plan_bytes(scene) -> tuple:
    """(file name inside the saved file, bytes, line art or None) of the plan as loaded – ("", b"", None) without
    one. A photo: as it came (its packed bytes); a DXF: its text; a PDF page: its page picture and its line art
    (``fr_plan_lines``), so snapping works after a use."""
    from . import maker_plan
    p = scene.fresing.maker.plan
    if p.object is None:
        return "", b"", None
    if p.kind == "DXF" and p.text is not None:
        return "plan.dxf", p.text.as_string().encode("utf-8"), None
    img = p.image
    if img is None:
        return "", b"", None
    if img.packed_file is not None and p.kind == "PICTURE":
        ext = os.path.splitext(p.file_name or "")[1].lower()
        ext = ext if ext in (".png", ".jpg", ".jpeg") else ".png"
        return "plan" + ext, bytes(img.packed_file.data), None
    lines = None
    if p.kind == "PDF" and maker_plan.LINES in img:
        lines = np.asarray(img[maker_plan.LINES], np.float32).reshape(-1, 4)
    with tempfile.TemporaryDirectory() as tmp:          # a PDF page: its picture as PNG (Blender writes a file)
        f = os.path.join(tmp, "plan.png")
        was = (img.filepath_raw, img.file_format)
        img.filepath_raw, img.file_format = f, "PNG"
        try:
            img.save()
        finally:
            img.filepath_raw, img.file_format = was
        with open(f, "rb") as fh:
            return "plan.png", fh.read(), lines


def _put_plan(scene, saved: P.Saved, move=(0.0, 0.0, 0.0)) -> str:
    """The plan of a saved workshop into this project, at the place it had under the workshop (moved with it)."""
    from . import maker_plan
    return maker_plan.load_bytes(scene, saved.plan["file"], saved.plan_bytes, saved.plan, move=move,
                                 lines=saved.plan_lines)


# ----------------------------------------------------------------------------------------------------------------------
# the list
# ----------------------------------------------------------------------------------------------------------------------

@dataclass
class Entry:
    """One row of a presets list."""
    key: str                    # "builtin:CNC" or the file's path
    name: str
    level: str                  # builtin / company / department / mine
    badge: str
    path: str = ""
    builtin: str = ""           # a built-in hall's id
    note: str = ""


def presets() -> list:
    """The four built-in halls, then every saved workshop of the Surroundings folders (Company, Department, Mine –
    sorted by name, a name twice gets its badge), each an ``Entry``."""
    out = [Entry("builtin:" + b.id, b.words, "builtin", LEVEL_WORDS["builtin"], builtin=b.id, note=b.note)
           for b in P.BUILTIN]
    try:
        from . import locations
        found = locations.items(KIND, (P.EXT,))
    except Exception as exc:  # noqa: BLE001 - a folder that cannot be read leaves only the built-in halls
        print("Fresing Render: the saved workshops could not be listed:", exc)
        found = []
    for key, name, path, loc in found:
        out.append(Entry(path, key or name, loc.level, loc.badge or LEVEL_WORDS.get(loc.level, ""), path=path))
    return out


def load(entry: Entry, scene=None) -> P.Saved:
    """The list's row as a ``Saved``: a built-in hall made round the scene's machine, or the file read."""
    if entry.builtin:
        ws = P.builtin(entry.builtin, model_size(scene) if scene is not None else None)
        return P.Saved("workshop", entry.name, ws, source={"level": "builtin", "name": entry.name})
    got = P.read(entry.path)
    got.source = dict(got.source, level=entry.level, file=os.path.basename(entry.path), name=got.name,
                      sha256=_sha256(entry.path))
    return got


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    try:
        with open(path, "rb") as f:
            for block in iter(lambda: f.read(1 << 20), b""):
                h.update(block)
    except OSError:
        return ""
    return h.hexdigest()


# ----------------------------------------------------------------------------------------------------------------------
# save
# ----------------------------------------------------------------------------------------------------------------------

def save(scene, name: str, folder: str, keep_plan: bool = True) -> str:
    """The project's workshop as ``<folder>/<name>.frsurr``; its path. PresetError / OSError in words."""
    from .. import __version__
    from ..core import locations as L
    try:
        ws = MW.copy(scene)
    except W.WorkshopError as exc:
        raise P.PresetError(str(exc)) from None
    name = (name or "").strip() or ws.name or "My workshop"
    if "/" in name or "\\" in name:
        raise P.PresetError("A name cannot hold / or \\.")
    bad = L._bad_name(name)
    if bad:
        raise P.PresetError(bad)
    ws.name = name
    ws.more.pop(SOURCE_KEY, None)                       # (the token belongs to this project's use)
    pname, pdata, lines = plan_bytes(scene) if keep_plan else ("", b"", None)
    plan = dict(plan_choices(scene), file=pname) if pdata else None
    path = os.path.join(folder, name + P.EXT)
    return P.write(path, ws, MW.detail(scene), plan=plan, plan_bytes=pdata, app=__version__,
                   source={"project": os.path.basename(bpy.data.filepath or "")}, plan_lines=lines)


# ----------------------------------------------------------------------------------------------------------------------
# save as environment (task 0625d; study 0571 §2.9)
# ----------------------------------------------------------------------------------------------------------------------

DRAWN = ("MESH", "CURVE", "FONT", "SURFACE")


def _drawn_objects(scene) -> tuple:
    """(the workshop's, doors' and cranes' objects that are drawn, their collections) – from those collections and the
    cranes' own trees, never a walk of the scene."""
    from . import maker_cranes, maker_doors, maker_workshop_things, tree_maps
    objs, colls = [], []
    for col in (MW.collection(scene, make=False), maker_doors.collection(scene, make=False),
                maker_workshop_things.collection(scene)):
        if col is not None:
            colls.append(col)
            objs += [ob for ob in col.objects if MW.LAMP_TAG not in ob]
    roots = list(maker_cranes.roots(scene).values())
    if roots:
        with tree_maps.operation():
            for root in roots:
                own = list(root.users_collection)
                if any(c.hide_render for c in own if c != scene.collection):
                    continue                        # a crane that does not fit is hidden: it stays out
                colls += [c for c in own if c != scene.collection]
                stack = [root]
                while stack:
                    ob = stack.pop()
                    objs.append(ob)
                    stack += tree_maps.children(ob)
    return [ob for ob in dict.fromkeys(objs) if ob.type in DRAWN and not ob.hide_render], colls


def environment_copy(scene, name: str) -> tuple:
    """(a new collection holding the workshop as plain objects, what to remove afterwards). The models' middle (else
    the main room's) is at the collection's origin: an environment is put under the machine there. Heights are kept –
    the workshop's floor is at 0."""
    from mathutils import Matrix
    from . import floor_looks as FL
    read_off = (FL.ATTR_A, FL.ATTR_B, FL.ATTR_C, FL.ATTR_MAP_A, FL.ATTR_MAP_B)     # what the floor's looks read
    ws = MW.get(scene)
    mid = models_middle(scene) or P.main_room_middle(ws)
    shift = Matrix.Translation((-mid[0], -mid[1], 0.0))
    coll = bpy.data.collections.new(name)
    made = [coll]
    objs, colls = _drawn_objects(scene)
    hidden = [c for c in dict.fromkeys(colls) if c.hide_viewport]
    try:
        for c in hidden:                            # a hidden collection is not worked out: shown for this moment
            c.hide_viewport = False
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        for ob in objs:
            ev = ob.evaluated_get(dg)
            me = bpy.data.meshes.new_from_object(ev, preserve_all_data_layers=True, depsgraph=dg)
            made.append(me)
            for i, slot in enumerate(ev.material_slots):
                if i < len(me.materials):
                    me.materials[i] = slot.material.original if slot.material is not None else None
            new = bpy.data.objects.new(ob.name, me)
            made.append(new)
            for key in read_off:
                if key in ob:
                    new[key] = ob[key]
            new.matrix_world = shift @ ob.matrix_world
            coll.objects.link(new)
        pts = MW.lamp_positions(scene, ws)
        if pts:
            light = MW._lamp_light().objects[0].data
            for i, at in enumerate(pts):
                new = bpy.data.objects.new(f"lamp {i + 1}", light)
                made.append(new)
                new.location = shift @ type(shift.translation)(at)
                coll.objects.link(new)
    except BaseException:
        _remove(made)
        raise
    finally:
        for c in hidden:
            c.hide_viewport = True
    return coll, made


def _remove(made: list) -> None:
    for kind in (bpy.types.Object, bpy.types.Mesh, bpy.types.Collection):
        ids = [x for x in made if isinstance(x, kind)]
        if ids:
            bpy.data.batch_remove(ids)


def save_environment(scene, name: str, level: str = "mine") -> tuple:
    """The project's workshop as a ``.blend`` with one collection in the first Environments folder of ``level`` that
    may be written. Returns (the file, a note or ''). PresetError / ValueError / OSError in words."""
    from ..core import lifting_pictures as LP
    from ..core import locations as L
    from . import ops_library_keep as LK
    if not MW.has_workshop(scene):
        raise P.PresetError("There is no workshop in this project yet.")
    ws = MW.get(scene)
    name = (name or "").strip() or ws.name or "My workshop"
    if "/" in name or "\\" in name:
        raise P.PresetError("A name cannot hold / or \\.")
    bad = L._bad_name(name)
    if bad:
        raise P.PresetError(bad)
    t0 = time.perf_counter()
    coll, made = environment_copy(scene, name)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            blend = os.path.join(tmp, name + ".blend")
            bpy.data.libraries.write(blend, {coll}, fake_user=True, compress=True)
            path, note = LK.add_own(blend, kind="environment", level=level)
    finally:
        _remove(made)
    try:                                            # its picture in the asset lists: the hall from above
        with open(os.path.join(os.path.dirname(path), "preview.png"), "wb") as fh:
            fh.write(LP.png_bytes(P.top_picture(ws)))
    except OSError as exc:
        print("Fresing Render: the environment's picture was not written:", exc)
    LAST["environment"] = time.perf_counter() - t0
    return path, note


# ----------------------------------------------------------------------------------------------------------------------
# use
# ----------------------------------------------------------------------------------------------------------------------

def models_middle(scene):
    roots = MW.machine_roots(scene)
    if not roots:
        return None
    return (sum(r.matrix_world.translation.x for r in roots) / len(roots),
            sum(r.matrix_world.translation.y for r in roots) / len(roots))


def model_size(scene):
    """(w, d, h) of the machine for a built-in hall (today's halls' ``hall_size`` takes the same): the project's cached
    model box (``logic.cached_bounds`` – measured once, never a walk per call), or None without a model."""
    from . import logic
    if not MW.machine_roots(scene):
        return None
    try:
        lo, hi = logic.cached_bounds(scene)
    except Exception:  # noqa: BLE001 - no size: the hall's default size
        return None
    size = tuple(float(v) for v in (np.asarray(hi, float) - np.asarray(lo, float)))
    return size if len(size) == 3 and all(math.isfinite(v) and v > 0 for v in size) else None


def source_of(scene) -> dict | None:
    """Where the project's workshop came from (``FRMaker.source``), or None – also when the workshop there now is
    another one (made new since: its settings no longer carry the source's token)."""
    try:
        src = json.loads(scene.fresing.maker.source or "{}")
    except (ValueError, AttributeError):
        return None
    if not isinstance(src, dict) or not src.get("key"):
        return None
    ws = MW.get(scene)
    if ws is None or ws.more.get(SOURCE_KEY) != src["key"]:
        return None
    return src


def _to_the_floor(scene, ws: W.Workshop, adding: bool, where: str) -> None:
    """Task 0834c: the whole of a ready-made or saved workshop goes up or down (rooms and yards together), so the hall
    round the machine has its floor where the machine stands – and one put beside the workshop there has its main hall on
    that workshop's floor. Without a machine and a workshop: as it was saved."""
    from . import machine_floor as MF
    from . import maker_site as MS
    main = S.main_building(ws)
    if main is None:
        return
    to = None
    if where == "beside" and adding:
        there = MS.buildings(scene)
        first = next((b for b in there if MS.machines_in(scene, b)), max(there, key=lambda b: b.area, default=None))
        to = first.level if first is not None else None
    else:
        inside = MF._holds(main, [(r, p) for r, p in MS._machine_points(scene) if r in MF.roots(scene)])
        if inside:
            try:
                to = MF.level_for(MF.heights(scene, inside).values(), main.level)
            except Exception as e:  # noqa: BLE001 – a machine that cannot be measured: as it was saved
                print(f"Fresing Render: the machine's height was not found ({e})")
    if to is not None and abs(to - main.level) > 1e-6:
        S.lift(ws, to - main.level)


def use(scene, saved: P.Saved | W.Workshop, how: str = "replace", where: str = "model", plan: bool = True) -> str:
    """Put a saved workshop (or a plain one: a built-in hall) into the project. Returns the line to show."""
    t0 = time.perf_counter()
    ws = saved.workshop if isinstance(saved, P.Saved) else saved
    ws = P._copy(ws)                                    # (never the caller's: it may be used again)
    move = (0.0, 0.0, 0.0)
    if where == "model":
        mid = models_middle(scene)
        if mid is not None:
            a = P.main_room_middle(ws)
            ws = P.placed(ws, to=mid, about=a)
            move = (mid[0] - a[0], mid[1] - a[1], 0.0)
    notes = []
    adding = how == "add" and MW.get(scene) is not None
    _to_the_floor(scene, ws, adding, where)              # task 0834c: a hall saved with a raised floor
    if where == "beside" and adding:                    # task 0625b: to the right of the workshop there
        ws = P.placed(ws, to=P.beside(MW.get(scene), ws), about=(0.0, 0.0))
    if adding:
        ws, _ren = P.merge(MW.copy(scene), ws, tag="b")          # (0860d: the things as they stand)
        stops = [p for p in W.check(ws) if p.stops]
        if stops:
            notes.append("Where the two meet: " + stops[0].sentence(MW._show))
    else:
        src = dict(saved.source) if isinstance(saved, P.Saved) else {"level": "builtin"}
        key = uuid.uuid4().hex[:12]
        ws.more[SOURCE_KEY] = key
        stamp = {"key": key, "name": ws.name or (saved.name if isinstance(saved, P.Saved) else ""),
                 "level": str(src.get("level") or ""), "file": str(src.get("file") or src.get("project") or ""),
                 "sha256": str(src.get("sha256") or "")}
        scene.fresing.maker.source = json.dumps(stamp, separators=(",", ":"))
    t1 = time.perf_counter()
    MW.new_from(scene, ws, MW.get(scene) if adding else None)     # (the project's own Shell / Full is kept – DESIGN §3)
    t2 = time.perf_counter()
    if plan and isinstance(saved, P.Saved) and saved.plan and saved.plan_bytes and not adding:
        try:
            _put_plan(scene, saved, move)
        except Exception as exc:  # noqa: BLE001 - the workshop is in; a plan that cannot be read is said, not raised
            notes.append(f"Its floor plan could not be read ({str(exc).splitlines()[0] if str(exc) else 'unknown'}).")
    LAST.update(prepare=t1 - t0, build=t2 - t1, plan=time.perf_counter() - t2, notes=notes)
    line = f"{ws.name or 'Workshop'}: " + P.line(P.summary(ws), MW._show)
    return line + ("  " + " ".join(notes) if notes else "")


# ----------------------------------------------------------------------------------------------------------------------
# Add model from project…
# ----------------------------------------------------------------------------------------------------------------------

def bring_from_project(scene, path: str, entry: dict, how: str = "replace", where: str = "model") -> str:
    """Another project's workshop (from its listing ``entry``: ``models_listing.workshop``) into this one; its plan
    appended by name (one small datablock, the library removed again)."""
    from . import maker_plan
    ws = W.from_data(json.loads(entry["text"]))
    saved = P.Saved("workshop", ws.name, ws, source={"level": "project", "file": os.path.basename(path)})
    plan = entry.get("plan")
    if plan and how == "replace":
        dxf = plan.get("kind") == "DXF"
        name = plan.get("dxf") if dxf else plan.get("image")
        if name:
            before = set(bpy.data.libraries)
            with bpy.data.libraries.load(path, link=False) as (src, dst):
                if dxf:
                    dst.texts = [name] if name in src.texts else []
                else:
                    dst.images = [name] if name in src.images else []
            got = dst.texts if dxf else dst.images
            got = got[0] if got else None
            if got is not None:
                if dxf:
                    saved.plan_bytes = got.as_string().encode("utf-8")
                    saved.plan = dict(plan, file="plan.dxf")
                    bpy.data.texts.remove(got)
                elif got.packed_file is not None:
                    ext = os.path.splitext(plan.get("file_name", ""))[1].lower()
                    pdf = plan.get("kind") == "PDF"
                    saved.plan_bytes = bytes(got.packed_file.data)
                    saved.plan = dict(plan, file="plan" + (ext if ext in (".png", ".jpg", ".jpeg") and not pdf
                                                           else ".png"))
                    if pdf and maker_plan.LINES in got:
                        saved.plan_lines = np.asarray(got[maker_plan.LINES], np.float32).reshape(-1, 4)
                    if pdf and not _png(saved.plan_bytes):
                        saved.plan_bytes = b""                # (a page picture packed as raw pixels: no plan)
                    bpy.data.images.remove(got)
            for lib in [x for x in bpy.data.libraries if x not in before]:
                bpy.data.libraries.remove(lib)
    from . import ai_level
    line = use(scene, saved, how=how, where=where)
    said = ai_level.bring_along(path)                         # task 0781: a customer's workshop brings the mark
    return f"{line}. {said}" if said else line


def _png(data: bytes) -> bool:
    return data[:8] == b"\x89PNG\r\n\x1a\n"
