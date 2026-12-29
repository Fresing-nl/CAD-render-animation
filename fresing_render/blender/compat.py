"""Compatibility kit, the Blender side (task 0352; plain rules in ``core/compat.py``).

* **Load** (``_on_load``, put FIRST in ``load_post`` – again at every ``load_pre``, so a handler registered later
  cannot get in front): reads the stamps of the local scenes. A project from a newer app (format above ``FORMAT``) is
  marked "look only" (``STATE["newer"]``) and says so in plain words; otherwise the chain's steps it needs run in order,
  once for the file (none before the baseline), and the scenes are stamped with the format reached in memory – the
  chain stops at a failing step, and a save keeps that format so a fixed version tries again. ``register`` looks at
  the open file too (the app template switches the app on during a load, behind our place in ``load_post``).
* **Save** (``_before_save``, first in ``save_pre``): every local scene gets ``fr_format`` + ``fr_app_version`` (``fr_saved_by`` before
  task 0416a: read too, taken off at the next save) – also
  an automatic backup and the render queue's copy; a stamp is never lowered (a newer one stays, and makes the project
  look-only). While look-only, any existing file a save is about to write over (the "Save changes?" question when
  closing, Save As onto the original, a script) is first kept aside as "<name> (Fresing Render 0.2.X).blend" – a
  copy, else a hard link, else moved – unless this app wrote it a moment ago (``_after_save``): nothing is lost. Blender cannot cancel a save
  from ``save_pre``; the app's Save (``project_name.FRESING_OT_save``) refuses before it starts (``refuse_save``).
* **Look only** also keeps out: automatic backups (``backups.wait_reason``), the render queue (``queue.start``) and a
  model update (``reimport.update_model``) – each asks ``blocked()``.
* ``summary`` / ``picture`` / ``read_picture``: the test projects' stored choices and small reference picture
  (``tools/make_compat_project.py``, ``tests/test_compat_projects.py``).
"""

from __future__ import annotations

import os
import shutil

import bpy
from bpy.app.handlers import persistent

from ..core import compat as core

STATE: dict = {
    "newer": None,          # {"format", "saved_by", "path", "note"} while a project from a newer app is open
    "old": "",              # task 0671a: the line for a project made before the baseline ("" = none)
    "ran": [],              # names of the chain steps the last load ran
    "failed": [],           # ... and the one that failed (the chain stops there)
    "held": {},             # scene name -> the format its chain reached when a step failed (a save keeps it)
    "aside": {},            # (path, size, mtime) of a file written over while look-only -> where it was kept
    "ours": set(),          # (path, size, mtime) of files this app wrote while look-only: never kept aside again
}


def _version() -> str:
    from .. import __version__
    return __version__


def local_scenes():
    """The scenes this file owns (a scene linked from a library is that library's)."""
    return [sc for sc in bpy.data.scenes if getattr(sc, "library", None) is None]


def stamp_of(scene):
    """(format or None, app version) of one scene."""
    try:
        by = scene.get(core.STAMP_APP)
        if by is None:                          # task 0416a: projects saved before the rename
            by = scene.get(core.STAMP_APP_OLD, "")
        return core.as_format(scene.get(core.STAMP)), str(by or "")
    except Exception:  # noqa: BLE001
        return None, ""


def project_format():
    """(format, saved_by) of the open file: the highest stamp of its local scenes; (None, "") = made before the kit."""
    best, by = None, ""
    for sc in local_scenes():
        f, b = stamp_of(sc)
        if f is not None and (best is None or f > best):
            best, by = f, b
    return best, by


def stamp(scene, fmt: int | None = None, saved_by: str | None = None) -> bool:
    """Put the stamp on one scene; False when it cannot be written (a linked scene)."""
    if getattr(scene, "library", None) is not None:
        return False
    try:
        scene[core.STAMP] = int(core.FORMAT if fmt is None else fmt)
        scene[core.STAMP_APP] = str(_version() if saved_by is None else saved_by)
        if core.STAMP_APP_OLD in scene:         # task 0416a: the old name goes once the new one is written
            del scene[core.STAMP_APP_OLD]
        return True
    except Exception:  # noqa: BLE001 - e.g. a scene whose data cannot be written
        return False


def newer():
    """The look-only state ({"format", "saved_by", "path", "note"}) or None."""
    return STATE["newer"]


def _refresh() -> None:
    """A newer stamp in memory that no load saw (the app switched on during a load, a scene appended from a newer
    project): the project is look-only from now on."""
    if STATE["newer"] is not None:
        return
    found, by = project_format()
    if core.is_newer(found):
        STATE["newer"] = {"format": found, "saved_by": by, "path": bpy.data.filepath,
                          "note": core.newer_note(by, _version())}


def blocked(scene=None) -> str:
    """The plain reason a write must not happen ("" = it may): the open project is from a newer app, or (task 0522)
    it was opened read-only while a colleague has it open."""
    try:
        _refresh()
    except Exception:  # noqa: BLE001
        pass
    st = STATE["newer"]
    if st:
        return st["note"]
    try:
        from . import project_lock
        return project_lock.read_only_note()
    except Exception:  # noqa: BLE001
        return ""


def save_as_note() -> str:
    """Task 0522: why Save As is refused ("" = it is not): only a project from a newer app."""
    st = STATE["newer"]
    return core.save_as_note(st.get("saved_by", "")) if st else ""


def _say(text: str) -> None:
    print("Fresing Render:", text)
    for sc in local_scenes():
        try:
            if getattr(sc, "fresing", None) is not None:
                sc.fresing.last_message = text
        except Exception:  # noqa: BLE001
            pass


def refuse_save(op=None) -> bool:
    """The app's Save: True (and the message) when the open project must not be saved over itself."""
    note = blocked()
    if not note:
        return False
    if op is not None:
        try:
            op.report({"WARNING"}, note)
        except Exception:  # noqa: BLE001
            pass
    _say(note)
    return True


def _resolve(step: core.Step):
    import importlib
    mod, _, fn = step.function.partition(":")
    return getattr(importlib.import_module(f"{__package__}.{mod}"), fn)


def run_chain(steps=None, *, use_baseline: bool = True, baseline=None, fmt: int | None = None,
              resolve=None) -> tuple[list, list]:
    """Run the chain ONCE for the file, from its lowest stamp: each step gets the local scenes that are below its
    ``to_format`` (two scenes may be at different numbers; objects, meshes and materials they share are one datablock,
    so a step runs once and touches each once). The chain stops at a failing step – the later steps need it –, the
    scenes are stamped with what they reached in memory (a save keeps that, ``STATE["held"]``), and a fixed version
    tries again. Returns (done, failed) step names."""
    fmt = core.FORMAT if fmt is None else fmt
    resolve = resolve or _resolve
    stamped = [(sc, stamp_of(sc)[0]) for sc in local_scenes()]
    stamped = [(sc, f) for sc, f in stamped if f is not None]
    if not stamped:
        return [], []
    todo = core.plan(min(f for _sc, f in stamped), steps, fmt, baseline, use_baseline=use_baseline)
    if not todo:
        return [], []

    def call(step):
        scenes = [sc for sc, f in stamped if f < step.to_format]
        resolve(step)(scenes)
    done, failed = core.run(todo, call)
    reached = todo[len(done) - 1].to_format if done else todo[0].from_format
    for sc, f in stamped:
        if f >= fmt:
            continue
        new = max(f, reached)
        stamp(sc, new)
        if new < fmt:
            STATE["held"][sc.name] = new
    return done, failed


def check_open(path: str = "") -> None:
    """What ``_on_load`` does, callable from tests: newer → look only; else the chain."""
    STATE["newer"] = None
    STATE["ran"], STATE["failed"] = [], []
    STATE["held"] = {}
    STATE["old"] = ""
    found, by = project_format()
    if core.is_newer(found):
        STATE["newer"] = {"format": found, "saved_by": by, "path": path or bpy.data.filepath,
                          "note": core.newer_note(by, _version())}
        _say(STATE["newer"]["note"])
        _tell_later()
        return
    note = old_note(found, by)
    if note:                                   # task 0671a (0671 choice 2): the first save stamps it like any other
        STATE["old"] = note
        _say(note)
        _tell_later(note, "A project from a test version")
    STATE["ran"], STATE["failed"] = run_chain()


def old_note(found, saved_by: str = "", baseline=None) -> str:
    """Task 0671a (0671 choice 2): the one plain line for a project made before the baseline – stamped below it, or
    not stamped at all but holding the app's data (a plain Blender file says nothing). "" before the baseline is set,
    and for a project at or above it. Its first save stamps it like any other project: this line is the only sign."""
    base = core.BASELINE_FORMAT if baseline is None else baseline
    if base is None or (found is not None and found >= base):
        return ""
    if found is None and not _has_app_data():
        return ""
    made = f"Made with test version {saved_by} of Fresing Render" if saved_by else \
        "Made with a test version of Fresing Render"
    return f"{made}: it opens, but re-import the model or Build again if something looks wrong."


def old() -> str:
    """The pre-baseline line of the open project ("" = none)."""
    return STATE["old"]


def _has_app_data() -> bool:
    """The open file holds the app's work: an object with an ``fr_`` key (every imported part has one; the scene's own
    ``fr_`` keys are no sign – the app writes some into any file it opens)."""
    for sc in local_scenes():
        for ob in sc.objects:
            if ob.library is None and any(k.startswith("fr_") for k in ob.keys()):
                return True
    return False


def data_readable() -> bool:
    """Blender's data can be read now: not while add-ons are switched on at start or in a load (task 0371: there
    ``bpy.data`` is a ``_RestrictData`` without ``filepath``, which printed "the project's format could not be read"
    twice at every start). Our ``load_post`` handler looks at the project once its data is there."""
    return isinstance(getattr(bpy, "data", None), bpy.types.BlendData)


@persistent
def _on_load(filepath=None, *_args):
    if not data_readable():
        return
    try:
        check_open(filepath if isinstance(filepath, str) else "")
    except Exception as exc:  # noqa: BLE001 - the project opens whatever happens here
        print(f"Fresing Render: the project's format could not be read: {exc}")


@persistent
def _before_load(*_args):
    _front(("load_post", "save_pre", "save_post"))   # stay first, whatever registered after us (not load_pre: it runs now)


@persistent
def _before_save(filepath=None, *_args):
    try:
        save_hook(filepath if isinstance(filepath, str) else "")
    except Exception as exc:  # noqa: BLE001 - never stop a save
        print(f"Fresing Render: the project's format stamp was not written: {exc}")


def save_hook(filepath: str) -> str:
    """Stamp the local scenes – never lower a stamp (a scene above ``FORMAT`` keeps its number, one the chain could
    not carry all the way keeps where it got) – and, while the project is look-only, keep any file about to be
    written over aside first. Returns the aside path ("" = none)."""
    _refresh()
    for sc in local_scenes():
        f, _b = stamp_of(sc)
        if f is not None and f > core.FORMAT:
            continue
        if sc.name in STATE["held"]:
            stamp(sc, STATE["held"][sc.name])
        elif STATE["newer"]:                   # a scene of ours beside newer data: the file as a whole is newer
            stamp(sc, STATE["newer"]["format"], STATE["newer"]["saved_by"])
        else:
            stamp(sc)
    st = STATE["newer"]
    target = filepath or bpy.data.filepath
    if not st or not target or not os.path.isfile(target):
        return ""
    key = _file_key(target) or (target, 0, 0)
    if key in STATE["aside"]:
        return STATE["aside"][key]
    if key in STATE["ours"]:                   # what this app itself wrote a moment ago: nothing newer in it
        return ""
    aside = core.aside_name(target, st["saved_by"])
    kept = _keep_aside(target, aside)
    if not kept:
        print(f"Fresing Render: {os.path.basename(target)} could not be kept aside before the save")
        return ""
    STATE["aside"][key] = aside
    _say(f"This project was saved by Fresing Render {st['saved_by']}: the file as it was is kept as "
         f"{os.path.basename(aside)}")
    return aside


def _keep_aside(target: str, aside: str) -> bool:
    """Copy the file aside; when that fails (disk full, a held file) a hard link (no space needed), and as the last
    way move it aside (Blender then writes a new file under the old name)."""
    for how in (shutil.copy2, os.link, os.replace):
        try:
            how(target, aside)
            return True
        except OSError as exc:
            print(f"Fresing Render: keeping {os.path.basename(target)} aside ({how.__name__}): {exc}")
    return False


def _file_key(path: str):
    try:
        info = os.stat(path)
    except OSError:
        return None
    return (os.path.normcase(os.path.realpath(path)), info.st_size, info.st_mtime_ns)


@persistent
def _after_save(filepath=None, *_args):
    if STATE["newer"] and isinstance(filepath, str):
        key = _file_key(filepath)
        if key:
            STATE["ours"].add(key)


def _tell_later(text: str = "", title: str = "A project from a newer Fresing Render") -> None:
    """A small window with the message once the project is open (not in a background Blender): the newer project's
    (``blocked()``), or ``text`` (task 0671a: the pre-baseline line, shown once)."""
    if bpy.app.background:
        return

    def show():
        note = text if text else blocked()
        if not note or (text and STATE["old"] != text):
            return None
        try:
            wm = bpy.context.window_manager
            win = wm.windows[0] if wm and wm.windows else None
            if win is None:
                return None

            def draw(menu, _context):
                col = menu.layout.column()
                for part in note.split(". "):
                    col.label(text=part.rstrip(".") + ".")
            with bpy.context.temp_override(window=win, screen=win.screen):
                wm.popup_menu(draw, title=title, icon="INFO")
        except Exception as exc:  # noqa: BLE001
            print(f"Fresing Render: {exc}")
        return None
    try:
        bpy.app.timers.register(show, first_interval=1.0)
    except Exception:  # noqa: BLE001
        pass


# ---------------------------------------------------------------------------
# the summary of stored choices, and the reference picture (test projects)
# ---------------------------------------------------------------------------

_SKIP_TYPES = {"rna_type"}


def _walk(owner, group: str = "", depth: int = 0):
    """A property group's stored settings as plain data (choices only: ``core.NOT_CHOICES`` left out)."""
    out = {}
    if owner is None or depth > 12:
        return out
    for prop in owner.bl_rna.properties:
        pid = prop.identifier
        if pid in _SKIP_TYPES or core.not_a_choice(owner.bl_rna.identifier, pid):
            continue
        if pid.endswith("_index"):                  # the selected row of a list: UI state
            continue
        if getattr(prop, "is_skip_save", False):
            continue
        if prop.is_readonly and prop.type not in ("POINTER", "COLLECTION"):
            continue                                # worked out by a getter, never stored
        try:
            val = getattr(owner, pid)
        except Exception:  # noqa: BLE001
            continue
        out[pid] = _value(prop, val, f"{group}.{pid}" if group else pid, depth)
    return out


def _value(prop, val, path: str, depth: int):
    t = prop.type
    if t == "POINTER":
        if val is None:
            return None
        if isinstance(val, bpy.types.ID):
            return val.name
        return _walk(val, path, depth + 1)
    if t == "COLLECTION":
        items = []
        for it in val:
            items.append(it.name if isinstance(it, bpy.types.ID) else _walk(it, path, depth + 1))
        return items
    if t == "ENUM" and getattr(prop, "is_enum_flag", False):
        return sorted(val)
    if t in ("FLOAT", "INT", "BOOLEAN") and getattr(prop, "array_length", 0):
        try:
            return core.round_value([x for x in val])
        except TypeError:
            return core.round_value([list(r) for r in val])
    return core.round_value(val)


def _group_props(type_):
    """The app's own property groups registered on a Blender type (Scene.fresing, Object.fresing_person …)."""
    return sorted(p.identifier for p in type_.bl_rna.properties
                  if p.identifier.startswith("fresing") and p.type in ("POINTER", "COLLECTION"))


def _id_props(idb) -> dict:
    """The app's plain custom properties ("fr_…") on a datablock: numbers and short texts by value, arrays and long
    texts by their length (big arrays are derived data – face starts, matrices of a bake)."""
    out = {}
    for k in sorted(idb.keys()):
        if not k.startswith("fr_") or k in (core.STAMP, core.STAMP_APP, core.STAMP_APP_OLD):
            continue
        v = idb[k]
        if isinstance(v, (bool, int, float)):
            out[k] = core.round_value(v)
        elif isinstance(v, str):
            if len(v) <= 200:
                out[k] = v
            elif k in LONG_CHOICES:             # task 0416a: the user's work in a long text – compared whole
                out[k] = f"text:{len(v)}:{_sha(v)}"
            else:
                out[k] = f"text:{len(v)}"
        else:
            try:
                out[k] = f"items:{len(v)}"
            except TypeError:
                out[k] = type(v).__name__
    return out


# Long texts that are choices (the summary compares them whole, by a hash): painted faces (blender/faces.py) and the
# user's own changes to built keys (blender/animation.py, task 0380). Other long texts are derived: their length only.
LONG_CHOICES = frozenset({"fr_face_sets", "fr_face_copy", "fr_face_groups", "fr_anim_edits"})


def _sha(text: str) -> str:
    import hashlib
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]


def _matrix(m) -> list:
    return [core.round_value(round(x, 5)) for row in m for x in row]


def _groups_of(idb, type_) -> dict:
    out = {}
    for p in _group_props(type_):
        try:
            out[p] = _value(type_.bl_rna.properties[p], getattr(idb, p), p, 0)
        except Exception:  # noqa: BLE001
            pass
    return out


def _camera(cam) -> dict:
    return {"type": cam.type, "lens": core.round_value(cam.lens), "ortho": core.round_value(cam.ortho_scale),
            "sensor": core.round_value(cam.sensor_width), "fit": cam.sensor_fit,
            "clip": core.round_value([cam.clip_start, cam.clip_end]),
            "shift": core.round_value([cam.shift_x, cam.shift_y]),
            "dof": [bool(cam.dof.use_dof), core.round_value(cam.dof.aperture_fstop),
                    core.round_value(cam.dof.focus_distance),
                    cam.dof.focus_object.name if cam.dof.focus_object else None]}


def _light(light) -> dict:
    return {"type": light.type, "energy": core.round_value(light.energy), "color": core.round_value(list(light.color))}


def summary(scenes=None) -> dict:
    """The stored choices of the open project (the saved-data list, task 0352 step 1): every local scene's app
    settings and custom properties, each object's place, visibility, materials, app settings and custom properties,
    its mesh's app settings (decals on every copy), a camera's lens / clip / depth of field, a light's strength; the
    materials' app properties. No datablock counts: a later version may make more derived datablocks."""
    scenes = local_scenes() if scenes is None else scenes
    out = {"scenes": {}}
    for sc in scenes:
        s = {"frame": [sc.frame_start, sc.frame_end, sc.render.fps], "camera": sc.camera.name if sc.camera else None,
             "settings": _groups_of(sc, bpy.types.Scene), "props": _id_props(sc), "objects": {}}
        for ob in sorted(sc.objects, key=lambda o: o.name):
            row = {"type": ob.type, "parent": ob.parent.name if ob.parent else None,
                   "basis": _matrix(ob.matrix_basis), "hide_render": bool(ob.hide_render),
                   "data": ob.data.name if ob.data is not None else None,
                   "materials": [sl.material.name if sl.material else None for sl in ob.material_slots],
                   "props": _id_props(ob)}
            row.update(_groups_of(ob, bpy.types.Object))
            if ob.type == "MESH" and ob.data is not None:
                mesh = _groups_of(ob.data, bpy.types.Mesh)
                faces = _face_props(ob.data)       # task 0416a: painted faces live on the mesh
                if faces:
                    mesh["props"] = faces
                if any(mesh.values()):
                    row["mesh"] = mesh
            elif ob.type == "CAMERA":
                row["camera"] = _camera(ob.data)
            elif ob.type == "LIGHT":
                row["light"] = _light(ob.data)
            s["objects"][ob.name] = row
        out["scenes"][sc.name] = s
    out["materials"] = {m.name: _id_props(m) for m in sorted(bpy.data.materials, key=lambda m: m.name)
                        if m.library is None}
    # task 0416a: a pack item's record on node groups, pictures and worlds, and the G-code copies (text blocks)
    for kind, coll in (("node_groups", bpy.data.node_groups), ("images", bpy.data.images),
                       ("worlds", bpy.data.worlds)):
        rows = {d.name: _id_props(d) for d in sorted(coll, key=lambda d: d.name)
                if d.library is None and ASSET_KEY in d.keys()}
        if rows:
            out[kind] = rows
    texts = {t.name: _text(t) for t in sorted(bpy.data.texts, key=lambda t: t.name)
             if t.library is None and t.name.startswith(TEXT_PREFIXES)}
    if texts:
        out["texts"] = texts
    return out


def filled(fields=(), keys=()) -> tuple[set, set]:
    """Task 0671a: which of ``fields`` ("<Group>.<setting>") hold a text that is not empty, and which of the ``fr_``
    ``keys`` stand with a value that is not empty, anywhere in the open file (every local scene's, object's, mesh's
    and material's app settings, walked down; every local datablock's custom properties). A kept test project must
    hold an example of each choice stored as JSON text (``fields.json`` ``"json": true``)."""
    want_f = {}
    for name in fields:
        g, _, p = name.partition(".")
        want_f.setdefault(g, set()).add(p)
    got_f, got_k, want_k = set(), set(), set(keys)

    def walk(owner, depth=0):
        if owner is None or depth > 12:
            return
        gid = owner.bl_rna.identifier
        try:                                   # an item's own custom keys (a cable item's fr_route, fr_removed …)
            for k in want_k.intersection(owner.keys()):
                if _not_empty(owner[k]):
                    got_k.add(k)
        except (AttributeError, TypeError):
            pass
        for prop in owner.bl_rna.properties:
            pid = prop.identifier
            if pid == "rna_type":
                continue
            if prop.type == "STRING" and pid in want_f.get(gid, ()):
                try:
                    if _not_empty(str(getattr(owner, pid) or "")):
                        got_f.add(f"{gid}.{pid}")
                except Exception:  # noqa: BLE001
                    pass
            elif prop.type == "POINTER" and not isinstance(getattr(owner, pid, None), (bpy.types.ID, type(None))):
                walk(getattr(owner, pid), depth + 1)
            elif prop.type == "COLLECTION":
                try:
                    items = list(getattr(owner, pid))
                except Exception:  # noqa: BLE001
                    continue
                for it in items:
                    if not isinstance(it, bpy.types.ID):
                        walk(it, depth + 1)

    for coll, type_ in ((bpy.data.scenes, bpy.types.Scene), (bpy.data.objects, bpy.types.Object),
                        (bpy.data.meshes, bpy.types.Mesh), (bpy.data.materials, bpy.types.Material)):
        names = _group_props(type_)
        for idb in coll:
            if idb.library is not None:
                continue
            for p in names:
                val = getattr(idb, p, None)
                if val is None:
                    continue
                if type_.bl_rna.properties[p].type == "COLLECTION":
                    for it in val:
                        walk(it)
                else:
                    walk(val)
    for attr in dir(bpy.data):
        coll = getattr(bpy.data, attr, None)
        if not isinstance(coll, bpy.types.bpy_prop_collection):
            continue
        for idb in coll:
            if not isinstance(idb, bpy.types.ID) or idb.library is not None:
                continue
            for k in want_k.intersection(idb.keys()):
                if _not_empty(idb[k]):
                    got_k.add(k)
    return got_f, got_k


def _not_empty(v) -> bool:
    if isinstance(v, str):
        return v.strip() not in ("", "{}", "[]")
    try:
        return bool(v) if isinstance(v, (bool, int, float)) else len(v) > 0
    except TypeError:
        return v is not None


ASSET_KEY = "fr_asset"                       # blender/assets.py: the record of a brought pack item
TEXT_PREFIXES = ("FR program",)              # blender/gcode.py: the project's copy of a G-code program


def _face_props(mesh) -> dict:
    """The painted faces' custom properties on a mesh (``fr_face_sets`` / ``fr_face_groups`` / ``fr_face_copy``):
    texts by value (they are the user's choices), arrays by length."""
    out = {}
    for k in sorted(mesh.keys()):
        if not k.startswith("fr_face_") or k == "fr_face_starts":    # face starts: derived from the import
            continue
        v = mesh[k]
        if isinstance(v, (bool, int, float)):
            out[k] = core.round_value(v)
        elif isinstance(v, str):
            out[k] = v
        else:
            try:
                out[k] = core.round_value(v.to_list() if hasattr(v, "to_list") else list(v))
            except TypeError:
                out[k] = type(v).__name__
    return out


def _text(text) -> dict:
    return {"lines": len(text.lines), "sha": _sha(text.as_string()), "props": _id_props(text)}


PICTURE_SIZE = (80, 60)


def picture(scene, path: str, samples: int = 4) -> bool:
    """A tiny Cycles picture on the processor of the scene's camera at its first frame (False: no camera). Changes
    render settings in memory only: call it after saving."""
    if scene.camera is None:
        return False
    r = scene.render
    r.engine = "CYCLES"
    r.resolution_x, r.resolution_y = PICTURE_SIZE
    r.resolution_percentage = 100
    r.film_transparent = False
    r.use_border = False
    r.image_settings.file_format = "PNG"
    r.image_settings.color_depth = "8"
    r.image_settings.color_mode = "RGB"
    c = scene.cycles
    c.device = "CPU"
    c.samples = samples
    c.use_denoising = False
    c.seed = 0
    c.use_adaptive_sampling = False
    try:
        scene.render.use_compositing = False
        scene.render.use_sequencer = False
    except AttributeError:
        pass
    scene.frame_set(scene.frame_start)
    r.filepath = path
    with bpy.context.temp_override(scene=scene):
        bpy.ops.render.render(write_still=True, scene=scene.name)
    return os.path.isfile(path)


def read_picture(path: str):
    """A PNG as numbers 0 … 1 (rows × columns × RGB)."""
    import numpy as np
    img = bpy.data.images.load(path, check_existing=False)
    try:
        w, h = img.size
        px = np.empty(w * h * img.channels, dtype=np.float32)
        img.pixels.foreach_get(px)
        return px.reshape(h, w, img.channels)[:, :, :3].copy()
    finally:
        bpy.data.images.remove(img)


# ---------------------------------------------------------------------------
# registration: our handlers come first
# ---------------------------------------------------------------------------

_LISTS = (("load_post", _on_load), ("save_pre", _before_save), ("save_post", _after_save), ("load_pre", _before_load))


def _front(names=("load_post", "save_pre", "save_post", "load_pre")) -> None:
    for name, fn in _LISTS:
        if name not in names:
            continue
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
        lst.insert(0, fn)


def register():
    _front()
    if not data_readable():
        return                                 # the load that follows runs _on_load, first
    try:                                       # switched on with a project open (the app template does it during a
        check_open(bpy.data.filepath)          # load, behind our place in load_post): look at it now
    except Exception as exc:  # noqa: BLE001
        print(f"Fresing Render: the project's format could not be read: {exc}")


def unregister():
    for name, fn in _LISTS:
        lst = getattr(bpy.app.handlers, name)
        while fn in lst:
            lst.remove(fn)
    STATE["newer"] = None
    STATE["old"] = ""


# ---------------------------------------------------------------------------
# every setting a project stores (task 0416a: the checked format list, core/compat_fields.py)
# ---------------------------------------------------------------------------

NOT_SAVED_TYPES = ("WindowManager",)          # its settings are never written into a project


def _id_types():
    for name in dir(bpy.types):
        t = getattr(bpy.types, name, None)
        if isinstance(t, type) and issubclass(t, bpy.types.ID) and t is not bpy.types.ID \
                and name not in NOT_SAVED_TYPES:
            yield name, t


def _group_classes() -> dict:
    """bl_rna identifier -> the Python class of every registered property group (for its file)."""
    out, todo = {}, list(bpy.types.PropertyGroup.__subclasses__())
    while todo:
        c = todo.pop()
        todo.extend(c.__subclasses__())
        try:
            out[c.bl_rna.identifier] = c
        except Exception:  # noqa: BLE001 - a class that is not registered
            pass
    return out


def _field(prop) -> dict:
    t = prop.type
    row = {"type": t}
    if t in ("POINTER", "COLLECTION"):
        row["of"] = prop.fixed_type.identifier
        return row
    n = getattr(prop, "array_length", 0) or 0
    if t == "ENUM":
        items = {i.identifier: i.value for i in prop.enum_items}
        if prop.is_enum_flag:
            row["flag"] = True
            row["default"] = sorted(prop.default_flag)
        else:
            row["default"] = prop.default if items else None
        row["items"] = items or None             # None: a list made by a function (numbers set by its code)
    elif t in ("FLOAT", "INT", "BOOLEAN") and n:
        vals = list(prop.default_array)
        row["default"] = core.round_value([bool(v) for v in vals] if t == "BOOLEAN" else vals)
    elif t == "FLOAT":
        row["default"] = core.round_value(prop.default)
    else:
        row["default"] = prop.default
    if getattr(prop, "is_skip_save", False):
        row["skip_save"] = True
    return row


def saved_fields() -> dict:
    """Every setting of every property group the app puts on a datablock type that is saved (Scene.fresing,
    Object.fresing_person, Mesh.fresing_decals …, and the groups under them): "<Group>.<setting>" -> its type,
    default, enum items (name -> stored number) and file. Read-only settings (worked out by a getter) are left out, and
    so are the shown twins of task 0536d (``units_fields.TWINS``: a getter over a stored setting, nothing saved)."""
    from .module_props import FROM                   # task 0880b: settings a module puts on props.py's groups
    from .units_fields import TWINS
    classes = _group_classes()
    seen, out = set(), {}
    todo = []
    for _name, t in _id_types():
        for p in t.bl_rna.properties:
            if p.identifier.startswith("fresing") and p.type in ("POINTER", "COLLECTION") \
                    and p.fixed_type.identifier in classes:
                todo.append(p.fixed_type)
    while todo:
        rna = todo.pop()
        gid = rna.identifier
        if gid in seen:
            continue
        seen.add(gid)
        cls = classes.get(gid)
        mod = getattr(cls, "__module__", "") or ""
        file = mod.split(".", 1)[1].replace(".", "/") + ".py" if "." in mod else mod
        for p in rna.properties:
            if p.identifier == "rna_type" or (p.is_readonly and p.type not in ("POINTER", "COLLECTION")):
                continue
            if f"{gid}.{p.identifier}" in TWINS:
                continue
            row = _field(p)
            row["file"] = f"blender/{FROM[gid, p.identifier]}.py" if (gid, p.identifier) in FROM else file
            out[f"{gid}.{p.identifier}"] = row
            if p.type in ("POINTER", "COLLECTION") and p.fixed_type.identifier in classes:
                todo.append(p.fixed_type)
    return dict(sorted(out.items()))
