"""Saved workshops and presets in the scene (prep P0625 – a PROTOTYPE on ``prep/0625-workshop-presets``).

* ``save(scene, name, folder, keep_plan)`` – the project's workshop (its settings text, 0620a) + its floor plan as it
  was loaded (0619) + a picture from above → ``<name>.frsurr`` (``core/workshop_presets``) in a "Surroundings" folder.
* ``use(scene, saved, how, where)`` – a saved one, a built-in hall or another project's workshop into this project:
  ``how`` = "replace" (the workshop there goes) or "add" (merged into it, ids renamed); ``where`` = "model" (its
  biggest room's middle under the models' middle – only the WORKSHOP moves, never the machine: 0468) or "own" (its
  own coordinates – a company's real hall where the machines are placed by hand). One undo step (a text property +
  new objects, as every maker change).
* ``models_listing.workshop(sc)`` / ``bring_from_project(scene, path, scene_name, how, where)`` – Add model from project…
  (0523 / 0551c): the hidden listing a save writes gets the scene's workshop text (a few KB), so the window lists it
  without opening the project; its plan picture / DXF text is appended by name (one small datablock, no scene link).
"""

from __future__ import annotations

import os
import tempfile

import bpy

from ..core import workshop as W
from ..core import workshop_presets as P
from . import maker_workshop as MW

KIND = "surroundings"               # the Locations kind (core/locations.py, already there since 0619)
PLAN_KEYS = ("kind", "file_name", "page", "unit_m", "turn", "x", "y", "fade", "in_picture", "scaled",
             "u0", "v0", "w", "h")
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
    """(file name inside the saved file, bytes) of the plan as loaded – b"" without one. A photo: as it came (its
    packed bytes); a DXF: its text; a PDF page: its page picture (the line art for snapping is the PROTOTYPE's open
    point – DESIGN §4)."""
    p = scene.fresing.maker.plan
    if p.object is None:
        return "", b""
    if p.kind == "DXF" and p.text is not None:
        return "plan.dxf", p.text.as_string().encode("utf-8")
    img = p.image
    if img is None:
        return "", b""
    if img.packed_file is not None and p.kind == "PICTURE":
        ext = os.path.splitext(p.file_name or "")[1].lower()
        ext = ext if ext in (".png", ".jpg", ".jpeg") else ".png"
        return "plan" + ext, bytes(img.packed_file.data)
    with tempfile.TemporaryDirectory() as tmp:          # a PDF page: its picture as PNG
        f = os.path.join(tmp, "plan.png")
        was = (img.filepath_raw, img.file_format)
        img.filepath_raw, img.file_format = f, "PNG"
        try:
            img.save()
        finally:
            img.filepath_raw, img.file_format = was
        with open(f, "rb") as fh:
            return "plan.png", fh.read()


def _put_plan(scene, choices: dict, name: str, data: bytes, move=(0.0, 0.0, 0.0)) -> str:
    """The plan of a saved workshop into this project, at the place it had under the workshop (moved with it)."""
    from . import maker_plan
    with tempfile.TemporaryDirectory() as tmp:
        f = os.path.join(tmp, choices.get("file_name") and
                         os.path.splitext(choices["file_name"])[0] + os.path.splitext(name)[1] or name)
        with open(f, "wb") as fh:
            fh.write(data)
        said = maker_plan.load(scene, f)
    p = scene.fresing.maker.plan
    maker_plan._QUIET[0] += 1
    try:
        for k in ("unit_m", "turn", "x", "y", "fade", "in_picture", "scaled", "u0", "v0", "w", "h", "file_name"):
            if k in choices and hasattr(p, k):
                setattr(p, k, choices[k])
        for ly in p.layers:
            if ly.name in choices.get("layers", {}):
                ly.use = bool(choices["layers"][ly.name])
        dx, dy, turn = move
        if dx or dy or turn:
            import math
            c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            p.x, p.y = c * p.x - s * p.y + dx, s * p.x + c * p.y + dy
            p.turn = p.turn + math.radians(turn)
    finally:
        maker_plan._QUIET[0] -= 1
    maker_plan.apply_place(scene)
    return said


# ----------------------------------------------------------------------------------------------------------------------
# save
# ----------------------------------------------------------------------------------------------------------------------

def save(scene, name: str, folder: str, keep_plan: bool = True) -> str:
    from .. import __version__
    ws = MW.copy(scene)
    name = (name or "").strip() or ws.name or "My workshop"
    ws.name = name
    pname, pdata = plan_bytes(scene) if keep_plan else ("", b"")
    plan = dict(plan_choices(scene), file=pname) if pdata else None
    path = os.path.join(folder, name + P.EXT)
    return P.write(path, ws, MW.detail(scene), plan=plan, plan_bytes=pdata, app=__version__,
                   source={"project": os.path.basename(bpy.data.filepath or "")})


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
    """(w, d, h) of the machine for a built-in hall: the roots' stored sizes when the import kept them, else None."""
    import json
    roots = MW.machine_roots(scene)
    for r in roots:
        try:
            st = json.loads(r.get("fr_stats", "{}") or "{}")
        except ValueError:
            continue
        size = st.get("size_m")
        if isinstance(size, list) and len(size) == 3:
            return tuple(float(v) for v in size)
    return None


def use(scene, saved: P.Saved | W.Workshop, how: str = "replace", where: str = "model", plan: bool = True) -> str:
    """Put a saved workshop (or a plain one: a built-in hall) into the project. Returns the line to show."""
    import time
    t0 = time.perf_counter()
    ws = saved.workshop if isinstance(saved, P.Saved) else saved
    move = (0.0, 0.0, 0.0)
    if where == "model":
        mid = models_middle(scene)
        if mid is not None:
            a = P.main_room_middle(ws)
            ws = P.placed(ws, to=mid, about=a)
            move = (mid[0] - a[0], mid[1] - a[1], 0.0)
    notes = []
    if how == "add" and MW.get(scene) is not None:
        ws, _ren = P.merge(MW.get(scene), ws, tag="b")
        stops = [p for p in W.check(ws) if p.stops]
        if stops:
            notes.append("Where the two meet: " + stops[0].sentence(MW._show))
    t1 = time.perf_counter()
    MW.new_from(scene, ws)
    if isinstance(saved, P.Saved) and saved.detail and saved.detail != MW.detail(scene):
        pass                                             # the project's own detail is kept (DESIGN §3)
    t2 = time.perf_counter()
    if plan and isinstance(saved, P.Saved) and saved.plan and saved.plan_bytes and how == "replace":
        _put_plan(scene, saved.plan, saved.plan["file"], saved.plan_bytes, move)
    LAST.update(prepare=t1 - t0, build=t2 - t1, plan=time.perf_counter() - t2, notes=notes)
    line = f"{ws.name or 'Workshop'}: " + P.line(P.summary(ws), MW._show)
    return line + ("  " + " ".join(notes) if notes else "")


# ----------------------------------------------------------------------------------------------------------------------
# Add model from project…
# ----------------------------------------------------------------------------------------------------------------------

def bring_from_project(scene, path: str, entry: dict, how: str = "replace", where: str = "model") -> str:
    """Another project's workshop (from its listing ``entry``) into this one; its plan appended by name."""
    ws = W.from_data(__import__("json").loads(entry["text"]))
    saved = P.Saved("workshop", ws.name, ws)
    plan = entry.get("plan")
    if plan and how == "replace":
        name = plan.get("dxf") if plan.get("kind") == "DXF" else plan.get("image")
        if name:
            before = set(bpy.data.libraries)
            with bpy.data.libraries.load(path, link=False) as (src, dst):
                if plan.get("kind") == "DXF":
                    dst.texts = [name] if name in src.texts else []
                else:
                    dst.images = [name] if name in src.images else []
            got = (dst.texts if plan.get("kind") == "DXF" else dst.images)
            got = got[0] if got else None
            if got is not None:
                if plan.get("kind") == "DXF":
                    saved.plan_bytes = got.as_string().encode("utf-8")
                    saved.plan = dict(plan, file="plan.dxf")
                    bpy.data.texts.remove(got)
                elif got.packed_file is not None:
                    ext = os.path.splitext(plan.get("file_name", ""))[1].lower()
                    saved.plan_bytes = bytes(got.packed_file.data)
                    saved.plan = dict(plan, file="plan" + (ext if ext in (".png", ".jpg", ".jpeg") else ".png"))
                    bpy.data.images.remove(got)
            for lib in [x for x in bpy.data.libraries if x not in before]:
                bpy.data.libraries.remove(lib)
    return use(scene, saved, how=how, where=where)
