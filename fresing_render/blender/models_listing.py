"""The models a project holds, as rows for Add model from project… (task 0551c) – one piece of code for three places:

* a save writes them into the project (the hidden text ``NAME``, ``write``), so another project lists them by reading
  only that text (``read``: a fraction of a second, whatever the size of either project);
* a project saved by an older version has no such text, and reading even the text costs a pass over the open
  project when that is big: the window then reads it in a background Blender that runs this file as a script
  (``blender --background --factory-startup --python models_listing.py -- <out.json> <project>``: the text into its
  own empty project, else the project opened there) – the window stays free and has a Cancel;
* without a Blender program to start (Blender as a Python module: the tests) the same rows are read in this process
  (``read_slowly``: the project's scenes linked in for a moment).

No package imports: the file also runs on its own inside that background Blender. Its property names are the
importer's (``tests/test_from_project.py`` compares them with ``build.py``)."""

from __future__ import annotations

import json

import bpy

NAME = ".fresing models"            # the hidden text in a saved project (a leading dot: Blender lists it nowhere)
VERSION = 1

PROP_UID = "fr_uid"
PROP_NAME = "fr_name"
PROP_KIND = "fr_kind"
PROP_ROOT = "fr_root"
PROP_CAD_PARENT = "fr_cad_parent"
MODEL_KINDS = ("assembly", "part")
JOINT_KINDS = ("joint_frame", "joint", "cyl_frame", "cyl_barrel", "cyl_rod", "cyl_pin", "cyl_stage", "mech_frame",
               "mech_link")


def _parent(ob):
    p = ob.get(PROP_CAD_PARENT)
    if isinstance(p, bpy.types.Object):
        return p
    p = ob.parent
    while p is not None and p.get(PROP_KIND) in JOINT_KINDS:
        p = p.parent
    return p


def _name(ob) -> str:
    return str(ob.get(PROP_NAME) or "") or ob.name


def _inputs(scene):
    """Plain values only. A script can change CAD parent, kind or a displayed name
    without any graph event. Read these once, without following each part to its root.
    No Blender object survives in the cache across undo, deletion or a file change."""
    data = []
    seen = set()
    outside = {}

    def add(ob):
        kind = ob.get(PROP_KIND)
        root = bool(ob.get(PROP_ROOT))
        parent = None if root else _parent(ob)
        uid = ob.session_uid
        pid = parent.session_uid if parent is not None else None
        if pid is not None and pid not in seen:
            outside[pid] = parent
        label = (_name(ob), str(ob.get(PROP_UID, "") or "")) if root or kind == "assembly" else None
        stats = (ob.get("fr_stats") or "{}", bool(ob.get("fr_lifting"))) if root else None
        seen.add(uid)
        data.append((uid, pid, kind, kind == "part" and ob.type == "MESH", label, stats))

    for ob in scene.objects:
        add(ob)
    # A linked child may have a parent outside this scene. Follow that chain too,
    # but never list the external objects or include them in the part count.
    size = len(data)
    while outside:
        uid, ob = outside.popitem()
        if uid not in seen:
            add(ob)
    return size, data


def models(scene, inputs=None) -> list:
    """The models of a scene, with counts and first subassemblies in the original scene order for ties."""
    size, items = _inputs(scene) if inputs is None else inputs
    parents = {row[0]: row[1] for row in items}
    roots = {row[0]: row[0] for row in items if row[5] is not None}
    counts, subs, rows = {}, {}, []
    for uid, parent, kind, mesh, label, stats in items[:size]:
        if stats is not None and not stats[1]:
            rows.append((uid, label, stats[0]))
        if kind == "assembly" and parent is not None and roots.get(parent) == parent:
            subs.setdefault(parent, []).append(label)
        if mesh:
            # Resolve each parent chain once. A broken CAD cycle has no root.
            at = uid if stats is not None else parent
            chain = []
            while at is not None and at not in roots:
                roots[at] = None
                chain.append(at)
                at = parents[at]
            root = roots.get(at)
            for item in chain:
                roots[item] = root
            if root is not None:
                counts[root] = counts.get(root, 0) + 1
    out = []
    for uid, (name, part_id), raw in sorted(rows, key=lambda row: row[1][0].lower()):
        try:
            stats = json.loads(raw)
        except ValueError:
            stats = {}
        out.append({"name": name, "uid": part_id, "parts": int(stats.get("placed_parts") or counts.get(uid, 0)),
                    "subs": [{"name": n, "uid": ident}
                             for n, ident in sorted(subs.get(uid, ()), key=lambda row: row[0].lower())]})
    return out


def stamp_of(scenes) -> tuple:
    """(format, app version) of the newest scene stamp of ``scenes``."""
    fmt, app = 0, ""
    for sc in scenes:
        f = sc.get("fr_format")
        try:
            f = int(f) if f is not None else 0
        except (TypeError, ValueError):
            f = 0
        if f >= fmt:
            fmt, app = f, str(sc.get("fr_app_version", "") or sc.get("fr_saved_by", "") or "")
    return fmt, app


def workshop(sc):
    """Task 0625a: the scene's maker workshop as the listing keeps it – its settings text (a few KB; the window lists
    AND brings it from this alone) and its floor plan's choices + datablock names. None without one. Read through the
    add-on's properties, or – in a background Blender where the add-on is off (``--factory-startup``) – from the
    scene's stored add-on properties: Blender 5 keeps them apart from custom properties
    (``bl_system_properties_get``; ``sc["fresing"]`` finds nothing there – measured in 5.2.3, task 0625a). The plan's
    choices need the add-on: without it only the text is listed (the window then brings the workshop without its
    plan)."""
    try:
        mk = sc.fresing.maker
        text = mk.workshop or ""
    except AttributeError:
        mk = None
        try:
            store = sc.bl_system_properties_get()
            text = store["fresing"]["maker"]["workshop"] if store is not None else ""
        except (KeyError, TypeError, AttributeError):
            return None
        text = text if isinstance(text, str) else ""
    if not text:
        return None
    out = {"text": text}
    if mk is not None and mk.plan.object is not None:
        p = mk.plan
        out["plan"] = {k: getattr(p, k) for k in ("kind", "file_name", "page", "pages", "unit_m", "turn", "x", "y",
                                                  "fade", "in_picture", "scaled", "u0", "v0", "w", "h")}
        out["plan"]["layers"] = {ly.name: bool(ly.use) for ly in p.layers}
        out["plan"]["image"] = p.image.name if p.image else ""
        out["plan"]["dxf"] = p.text.name if p.text else ""
    return out


def listing(scenes=None, stamp=None, inputs=None) -> dict:
    """Every scene's models (``scenes``: this project's own when None): {"version", "format", "app", "scenes":
    [{"name", "models"}]}; ``stamp`` = (format, app version) of the newest scene stamp, read from the scenes when
    None."""
    if scenes is None:
        scenes = [sc for sc in bpy.data.scenes if sc.library is None]
    if stamp is None:
        stamp = stamp_of(scenes)
    out = []
    for i, sc in enumerate(scenes):
        rows = models(sc) if inputs is None else models(sc, inputs[i])
        ws = workshop(sc)
        if rows or ws:
            entry = {"name": sc.name, "models": rows}
            if ws:
                entry["workshop"] = ws          # prep P0625: the scene's workshop, listed and brought from here
            out.append(entry)
    got = {"version": VERSION, "format": stamp[0], "app": stamp[1], "scenes": out}
    ai = _ai(scenes)
    if ai is not None:
        got["ai"] = ai                          # task 0781: what AI may see goes along with a model or a workshop
    return got


def _ai(scenes):
    """[level, customer, date] as the project says it, None when nobody chose anything (or the add-on is off here)."""
    if not any(hasattr(sc, "fresing") for sc in scenes):
        return None
    from . import ai_level
    got = ai_level.chosen(scenes)
    return list(got) if got is not None else None


_KEPT: dict = {"key": None, "body": None}
STATS = {"made": 0, "kept": 0}      # tests: how many saves worked the listing out / kept it


def forget():
    _KEPT["key"] = _KEPT["body"] = None


def write(stamp=None, key=None) -> None:
    """Write on a changed listing, including every workshop field and a hand-edited hidden text."""
    txt = next((t for t in bpy.data.texts if t.name == NAME and t.library is None), None)
    scenes = [sc for sc in bpy.data.scenes if sc.library is None]
    inputs = None
    if key is not None:
        inputs = tuple(_inputs(sc) for sc in scenes)
        key = (key, stamp if stamp is not None else stamp_of(scenes), inputs, tuple(workshop(sc) for sc in scenes))
        if _KEPT["key"] == key and (txt.as_string() if txt is not None else None) == _KEPT["body"]:
            STATS["kept"] += 1
            return
    STATS["made"] += 1
    forget()
    got = listing(scenes, stamp=stamp, inputs=inputs)
    if txt is None:
        if not got["scenes"]:
            _KEPT["key"] = key
            return
        txt = bpy.data.texts.new(NAME)
        txt.use_fake_user = True            # (a text nothing uses is saved only with a fake user)
    body = json.dumps(got, separators=(",", ":"))
    if txt.as_string() != body:
        txt.from_string(body)
    if key is not None:
        _KEPT["key"], _KEPT["body"] = key, body


def read(path: str):
    """The listing a project saved (None when it has none: an older version saved it). Only that one small text is
    read in – and taken out again at once; nothing else of the project comes into this one.

    (Never ``bpy.data.temp_data()``: Blender 5.2.3 aborts reading into it while another Python thread runs – the
    app's helper threads do – task 0551c.)"""
    before = set(bpy.data.libraries)
    try:
        with bpy.data.libraries.load(path, link=False) as (data_from, data_to):
            if NAME not in data_from.texts:
                return None
            data_to.texts = [NAME]
        txt = data_to.texts[0] if data_to.texts else None
        if txt is None:
            return None
        try:
            body = txt.as_string()
        finally:
            bpy.data.texts.remove(txt)
    finally:
        _drop_new(before)               # (an append leaves its library behind, empty: measured in 5.2.3)
    try:
        got = json.loads(body)
    except ValueError:
        return None
    return got if isinstance(got, dict) and got.get("version") == VERSION else None


def _same(a: str, b: str) -> bool:
    import os
    return os.path.normcase(os.path.abspath(bpy.path.abspath(a))) == os.path.normcase(os.path.abspath(b))


def _drop_new(before: set, path: str = "") -> None:
    """The libraries added since ``before`` taken away again (``path``'s own first: removing it leaves the ones it
    linked from unused)."""
    new = [lib for lib in bpy.data.libraries if lib not in before]
    if path:
        new.sort(key=lambda lib: not _same(lib.filepath, path))
    for lib in new:
        try:
            bpy.data.libraries.remove(lib)
        except ReferenceError:
            pass


def read_slowly(path: str) -> dict:
    """The listing of a project without one: its scenes linked in for a moment (seconds on a big project), then the
    link taken away again."""
    before = set(bpy.data.libraries)
    had = any(_same(lib.filepath, path) for lib in before)
    with bpy.data.libraries.load(path, link=True) as (data_from, data_to):
        data_to.scenes = list(data_from.scenes)
    try:
        return listing([sc for sc in data_to.scenes if sc is not None])
    finally:
        if not had:                         # (a library this project already used stays)
            _drop_new(before, path)


def main(out: str, path: str) -> None:
    """In a background Blender with nothing open: ``path``'s listing into the file ``out`` (JSON)."""
    import os
    got = read(path)
    if got is None:                         # (saved by an older version: open it here)
        bpy.ops.wm.open_mainfile(filepath=path, load_ui=False)
        got = listing()
    with open(out + ".part", "w", encoding="utf-8") as f:
        json.dump(got, f)
    os.replace(out + ".part", out)


if __name__ == "__main__":
    import sys
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    if len(argv) >= 2:
        main(argv[0], argv[1])
