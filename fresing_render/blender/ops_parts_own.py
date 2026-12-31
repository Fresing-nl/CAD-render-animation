"""Own parts and STEP out (task 0859i): Keep this part… and Save as STEP… in the box of 2 Structure > Parts library.

* **Keep** (``keep``): the selected part as a small file (``core/part_file``) in a Parts folder of Fresing Settings > Locations –
  kind, settings, name and the looks that are not the kind's own, no mesh. ``asset_sources`` lists those folders in the Assets
  window (tab Parts, "My own"), ``ops_parts`` hangs one on the mouse like any part of the library.
* **Looks** (``looks_of`` / ``groups_for``): stored per group; placed again a part goes in the group of that name when it looks the
  same here, else in "<name> (2)". What a file cannot carry (Blender materials, painted faces, stickers) is said when it is kept.
* **An improved shape** (``new_shape``): what today's shape does to the size, before "Take the new shape" is pressed.
* **STEP** (``StepTask``): ``core/part_step_run`` as a program of its own, progress in the panel and the status line, Esc or the X ends it;
  the file is moved in place only when it is whole."""
from __future__ import annotations

import json
import math
import os
import shutil
import time

import bpy
import numpy as np
from bpy.props import BoolProperty, EnumProperty, StringProperty

from . import build, locations, longjob, parts
from .print_model import Task
from ..core import part_file as PF
from ..core import parts as core
from ..core.words import plural

LEVELS = ("mine", "department", "company")
_FILES: dict = {}                         # path -> ((mtime, size), Kept or the refusal)
_LISTED: dict = {}                        # folder -> (when, its files' names): the window asks at every redraw


# ---- the files ----------------------------------------------------------------------------------------------------------------

def file_of(key: str) -> str:
    """The file an item's key names (``mine:C:\\…\\Our beam.frpart``), "" for a kind of the library."""
    level, _colon, path = key.partition(":")
    return path if level in LEVELS and path.lower().endswith(PF.EXT) else ""


def key_of(path: str) -> str:
    """The key of an own part's file, with the level of the folder it lies in."""
    def plain(p):
        return os.path.normcase(os.path.normpath(p))
    for loc in locations.folders(PF.KIND):
        if plain(path).startswith(plain(loc.path) + os.sep):
            return f"{loc.level if loc.level in LEVELS else 'mine'}:{path}"
    return f"mine:{path}"


def load(path: str) -> PF.Kept:
    """The part in a file, read once per change of the file; ``PartFileError`` in words."""
    try:
        st = os.stat(path)
        stamp = st.st_mtime_ns, st.st_size
    except OSError:
        stamp = None
    got = _FILES.get(path)
    if got is None or got[0] != stamp or stamp is None:
        try:
            p = PF.load(path)
        except PF.PartFileError as exc:
            p = exc
        got = _FILES[path] = stamp, p
    if isinstance(got[1], Exception):
        raise PF.PartFileError(str(got[1]))
    return got[1]


def words(path: str) -> str:
    """One line on what a file holds, or why it cannot be used."""
    try:
        p = load(path)
    except PF.PartFileError as exc:
        return str(exc)
    k = core.get(p.kind)
    return f"{p.name} ({k.label.lower()} {k.text(p.settings())})"


def item(path: str, level: str, label: str):
    """The Assets window's item of a file. Runs in a helper thread: nothing of the scene. A file that cannot be used is listed too, with
    the reason."""
    from ..core import asset_picker as AP
    base = {"key": f"{level}:{path}", "kind": "part", "name": os.path.splitext(os.path.basename(path))[0], "source": level,
            "source_label": label, "licence": "own", "may_travel": "yes", "file": path}
    try:
        base["size_bytes"] = os.path.getsize(path)
        p = load(path)
        k, s = core.get(p.kind), p.settings()
        note = core.say(PF.newer(p), p.note)
    except (PF.PartFileError, OSError) as exc:
        return AP.Item(**base, icon="ERROR", description=str(exc), note=str(exc))
    colours = {x: (r["look"].get("material", ""), r["look"].get("color", "")) for r in p.looks for x in r["parts"]}
    return AP.Item(**base, icon="TOOL_SETTINGS", description=f"{k.label}, {k.text(s)}. A part you kept: placed again and resized like any other",
                   tags=(k.label, k.set, *k.words), size_m=tuple(x * parts.MM for x in p.size) or None, note=note,
                   code="own:" + json.dumps({"kind": k.id, "s": s, "looks": colours}, sort_keys=True))


# ---- looks -------------------------------------------------------------------------------------------------------------------------

def _plain(v):
    return round(v, 5) if isinstance(v, float) else v


def _look_now(g) -> dict:
    return {f: _plain(getattr(g, f)) for f in PF.LOOK_FIELDS}


def _is_default(scene, g, look: core.Look) -> bool:
    """Whether a group is as the library makes it for this look."""
    from . import logic
    from ..core import finishes
    if g.name != look.group or g.material != look.material or abs(g.wear - look.wear) > 1e-5 or g.mat_key:
        return False
    if g.color != (look.colour or logic.start_look(scene.fresing, look.group)[1]):
        return False
    floats = [f for f in PF.LOOK_FIELDS if f == "rust" or f.startswith("adj_")]
    if finishes.get(g.material) is not None:                             # (a finish starts with its own numbers)
        d = finishes.defaults(g.material)
        if abs(g.fin_size - d["size"]) > 1e-6 or abs(g.fin_angle - math.radians(d["angle"])) > 1e-4 or abs(g.fin_amount - d["amount"]) > 1e-4 \
                or d["base"] and g.fin_base != d["base"] or d["kind"] and g.fin_kind != d["kind"]:
            return False
    return all(abs(getattr(g, f) - g.bl_rna.properties[f].default) < 1e-5 for f in floats)


def looks_of(scene, root) -> tuple:
    """(the looks that are not the kind's own, as the file keeps them; what cannot come along, in words)."""
    from . import faces, materials
    kind, rows, lost = parts.kind_of(root), {}, []
    usual = {*kind.looks.values(), *core.LOOKS.values()}                 # (two of its looks may share a group: the first one made it)
    for key, ob in sorted(parts.objects(root).items()):
        if ob.type != "MESH":
            continue
        if materials.own_material_of(ob) is not None:
            lost.append("a Blender material")
        if faces.get_sets(ob.data):
            lost.append("painted faces")
        if len(getattr(ob, "fresing_decals", ())) or len(getattr(ob.data, "fresing_decals", ())):
            lost.append("stickers")
        g = scene.fresing.groups.get(ob.get(build.PROP_GROUP) or "")
        if g is None or any(_is_default(scene, g, x) for x in usual):
            continue
        own = scene.fresing.project_materials.get(g.mat_key) if g.mat_key else None
        if g.material == "blender_material" or (own is not None and own.blend_mat):
            lost.append("a Blender material")
            continue
        r = rows.setdefault(g.name, {"group": g.name, "parts": [], "look": _look_now(g)})
        r["parts"].append(key)
        if own is not None:
            r["own"] = {"name": own.name, "title": own.title, "data": own.data}
    lost = list(dict.fromkeys(lost))
    return list(rows.values()), "" if not lost else f"Not kept with it: {', '.join(lost)}"


def groups_for(scene, p: PF.Kept) -> tuple:
    """({key: group} for ``parts.make``, what there is to say): the groups with the looks of a kept part, made where this project has none
    that looks the same."""
    from .props import held_looks
    out, notes = {}, []
    with held_looks():
        for r in p.looks:
            name = _group(scene, r)
            if name:
                out.update(dict.fromkeys(r["parts"], name))
            else:
                notes.append(f"The look '{r['group']}' is not in this version of the app: it has its usual one")
    return out, core.say(*notes)


def _group(scene, r: dict) -> str:
    """The group with this look, "" when this app does not have its material."""
    from . import logic
    from .copy import _NUM, next_name
    from ..core import ral
    s, look, base = scene.fresing, dict(r["look"]), r["group"]
    if look.get("color") and ral.parse_colour(str(look["color"])) is None:
        look.pop("color")
    m = _NUM.match(base)
    stem = m.group(1) if m else base

    def same(but=""):
        for g in s.groups:
            m = _NUM.match(g.name)
            if g.name != but and (g.name == base or (m.group(1) if m else g.name) == stem) and want.items() <= _look_now(g).items():
                return g.name
        return ""
    want = {k: _plain(v) for k, v in look.items()}
    got = same()
    if got:
        return got
    name = base if s.groups.get(base) is None else next_name(base, {g.name for g in s.groups})
    logic.ensure_group(s, name)
    own = r.get("own")
    if own is not None and s.project_materials.get(own["name"]) is None:
        pm = s.project_materials.add()
        pm.name, pm.title, pm.data = own["name"], own["title"], own["data"]
    if look.get("mat_key") and s.project_materials.get(look["mat_key"]) is None and not str(look["mat_key"]).startswith(("builtin:", "preset:")):
        look.pop("mat_key")
    for f in PF.LOOK_FIELDS:
        if f not in look:
            continue
        try:
            setattr(s.groups[name], f, look[f])
        except (TypeError, ValueError):
            if f == "material":
                s.groups.remove(s.groups.find(name))
                return ""
    want = _look_now(s.groups[name])                                     # as this app took them: a slider kept inside its limits
    got = same(but=name)
    if got:
        s.groups.remove(s.groups.find(name))
    return got or name


# ---- an improved shape ----------------------------------------------------------------------------------------------------------------

def _size_now(root) -> tuple:
    """(x, y, z) mm of the shape a part has now, in its own frame."""
    P = np.array([c for o in parts.objects(root).values() if o.type == "MESH" for c in o.bound_box])
    return tuple(round(float(x) / parts.MM, 1) for x in P.max(axis=0) - P.min(axis=0)) if len(P) else ()


_NEW: dict = {}


def new_shape(root) -> str:
    """What "Take the new shape" does, "" when there is none."""
    if not parts.is_old(root):
        return ""
    key = root.name, root[parts.TAG]
    if key not in _NEW:
        kind, s = parts.kind_of(root), parts.settings(root)
        have = parts.objects(root)
        want = {f"{a}/{n}" for a, ps in kind.parts(s).items() for n in ps}
        more = len(want - set(have)), len({k for k in have if "/" in k} - want)
        text = "" if not any(more) else ", ".join(f"{plural(n, 'part')} {w}" for n, w in zip(more, ("more", "less")) if n)
        _NEW.clear()
        _NEW[key] = core.say("New shape: " + PF.differs(_size_now(root), PF.size_of(kind, s)), text)
    return _NEW[key]


# ---- Keep this part… -----------------------------------------------------------------------------------------------------------------------

def kept_of(scene, root, name: str) -> tuple:
    """(the part as a file keeps it, what cannot come along)."""
    parts.kind_of(root)                                                  # (PartError: from a newer app)
    d = parts.data(root)
    s = dict(d["s"])
    if s.get("apart"):                                                   # a chain that runs: kept whole, as one starts
        s["apart"] = False
    looks, lost = looks_of(scene, root)
    return PF.Kept(name.strip(), d["kind"], d["v"], s, looks, _size_now(root)), lost


def keep(scene, root, name: str, where: str = "", replace: bool = False) -> tuple:
    """Keeps a part; (its file, what there is to say). ``replace``: over the file of that name, else beside it as "<name> (2)".
    RuntimeError in words."""
    why = PF.bad_name(name)
    if why:
        raise RuntimeError(why)
    folder = where or locations.save_folder(PF.KIND)
    if not folder:
        raise RuntimeError(locations.no_folder_text(PF.KIND))
    p, lost = kept_of(scene, root, name)
    from .. import __version__
    try:
        os.makedirs(folder, exist_ok=True)
        old = PF.there(folder, p.name)
        if old and not replace:
            p.name = PF.free_name(folder, p.name)
        path = old if old and replace else os.path.join(folder, p.name + PF.EXT)
        PF.write(p, path, __version__)
    except OSError as exc:
        raise RuntimeError(f"The part could not be kept in {folder}: {exc.strerror or exc}. Pick another folder") from exc
    locations.made(folder)
    _fresh()
    return path, lost


def _fresh() -> None:
    """The lists read their folders again."""
    from . import asset_sources, ops_parts
    _LISTED.clear()
    locations._changed()
    asset_sources.refresh_local(force=True)
    if not bpy.app.background:
        ops_parts.ops_redraw()


def _name_there(folder: str, name: str) -> bool:
    """Whether a name is taken, asked at every redraw: the folder is read once in 2 s."""
    got = _LISTED.get(folder)
    if got is None or time.monotonic() - got[0] > 2.0:
        try:
            names = {f.casefold() for f in os.listdir(folder)}
        except OSError:
            names = set()
        got = _LISTED[folder] = time.monotonic(), names
    return (name.strip() + PF.EXT).casefold() in got[1]


def _root(context, name: str):
    from . import ops_parts
    root = context.scene.objects.get(name) if name else None
    return root if root is not None and parts.is_part(root) else ops_parts.selected(context)


class _One:
    """For the selected library part."""

    @classmethod
    def poll(cls, context):
        from . import ops_parts
        why = ops_parts._quiet_scene(context) or ("" if ops_parts.selected(context) is not None else
                                                  "Select a part of the library first: click it in the 3D view")
        if why:
            cls.poll_message_set(why)
        return not why


class FRESING_OT_part_keep(_One, bpy.types.Operator):
    """Keeps this part under a name of your own, with its size and its looks. From then on it stands in Add a part… under My own, in every
    project, and is placed like any other part. The part in this project stays as it is"""
    bl_idname = "fresing.part_keep"
    fr_form = "window"
    bl_label = "Keep this part…"
    bl_options = {"REGISTER"}

    root: StringProperty(options={"SKIP_SAVE", "HIDDEN"})
    name: StringProperty(name="Name", description="The name it gets in Add a part… and in 2 Structure when you place it")
    where: EnumProperty(name="Keep in", items=locations.where_items(PF.KIND),
                        description="The folder it goes into: your own, or your department's or company's when you may write to it "
                                    "(Fresing Settings > Locations)")
    taken: EnumProperty(name="If the name exists", default="BOTH",
                        items=[("BOTH", "Keep both", "The new one gets a number behind its name"),
                               ("REPLACE", "Replace", "The part kept under this name before is gone. Parts placed from it stay as they are")],
                        description="What happens when there is a part of this name already")

    def invoke(self, context, _event):
        from . import form_window
        root = _root(context, self.root)
        try:
            kind, s = parts.kind_of(root), parts.settings(root)
        except parts.PartError as exc:
            self.report({"WARNING"}, str(exc))
            return {"CANCELLED"}
        name = parts._name(root)
        self.root = root.name
        self.name = PF.good_name(name if not name.startswith(kind.label) else f"{kind.label} {kind.text(s)}")
        self.taken = "BOTH"
        return form_window.open(self, context, width=440, height=260, title="Keep this part", confirm="Keep", icon="FILE_TICK")

    def draw(self, context):
        from .ui import wrap
        layout = self.layout
        layout.prop(self, "name")
        folder = locations.where_value(self.where)
        if len(locations.save_choices(PF.KIND)) > 1:
            layout.prop(self, "where")
        else:
            folder = locations.save_folder(PF.KIND, make=False)
            wrap(layout, context, f"Kept in {folder}" if folder else locations.no_folder_text(PF.KIND))
        is_there = bool(folder) and _name_there(folder, self.name)
        row = layout.row(align=True)                                     # (always there: nothing under it moves)
        row.enabled = is_there
        row.prop(self, "taken", expand=True)
        why = PF.bad_name(self.name)
        wrap(layout, context, why or (f"'{self.name.strip()}' is there already" if is_there else "Its size and looks are kept, not its joints"),
             icon="ERROR" if why else "INFO")

    def execute(self, context):
        root = _root(context, self.root)
        if root is None:
            self.report({"WARNING"}, "Select a part of the library first")
            return {"CANCELLED"}
        try:
            path, lost = keep(context.scene, root, self.name, locations.where_value(self.where), self.taken == "REPLACE")
        except (RuntimeError, parts.PartError) as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
        _lesson_mark(context.scene, "parts.kept")
        text = core.say(f"Kept: '{os.path.splitext(os.path.basename(path))[0]}' stands in Add a part… under My own", lost)
        self.report({"WARNING"} if lost else {"INFO"}, text)
        return {"FINISHED"}


def _lesson_mark(scene, key: str) -> None:
    """Task 0859j: the lesson "Parts you can resize" counts Keep this part… and Save as STEP… by a mark (they write a file, nothing
    the scene could be read for). Only while a lesson runs."""
    from . import lesson
    if lesson.running():
        lesson.mark(scene, key)


# ---- Save as STEP… ------------------------------------------------------------------------------------------------------------------------------

STATE: dict = {"task": None, "share": 0.0, "text": "", "stop": False}
APART = 100.0                             # mm between parts written side by side


def _placement(M) -> list:
    """A place as 4 x 4 numbers in mm, its turn exact (a scene's numbers have 7 digits: a STEP file wants a true rotation)."""
    # A STEP placement can carry one scale. Check the axes too: a parent can shear a turned part.
    axes = np.array(M.to_3x3(), float)
    scale = np.linalg.norm(axes[:, 0])
    if not scale or np.linalg.det(axes) <= 0 or np.max(np.abs(axes.T @ axes / scale**2 - np.eye(3))) > 2e-6:
        raise parts.PartError("Use the same positive scale in all directions, without mirroring or skewing the part.")
    q = np.array(M.to_quaternion(), float)
    w, x, y, z = q / np.linalg.norm(q)
    out = np.eye(4)
    out[:3, :3] = ((1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)), (2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)),
                   (2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)))
    if abs(scale - 1) > 1e-6:
        out[:3, :3] *= scale
    out[:3, 3] = [round(v / parts.MM, 4) for v in M.translation]
    return out.tolist()


def _poses(root) -> dict:
    """{key: its place in what it hangs in} of what does not stand as drawn (a joint that is turned, a link of a chain that runs)."""
    from . import logic
    have = parts.objects(root)
    W = {k: logic.world(o) for k, o in have.items()}
    out, top = {}, logic.world(root)
    for k, M in W.items():
        asm = k.split("/")[0]
        M = (W[asm] if "/" in k and asm in W else top).inverted() @ M
        if max(abs(M[i][j] - (i == j)) for i in range(4) for j in range(4)) > 1e-6:
            out[k] = _placement(M)
    return out


def job_of(roots, in_place: bool, name: str) -> dict:
    """What ``core/part_step_run`` writes. ``in_place``: every part where it stands in the scene, as it is turned now; else each as it is
    drawn, one at the zero point, several side by side."""
    from . import logic
    rows, x = [], 0.0
    for root in roots:
        kind, s = parts.kind_of(root), parts.settings(root)
        row = {"kind": kind.id, "s": s, "name": parts._name(root), "at": None, "poses": {}}
        if parts.is_old(root):
            raise parts.PartError(f"'{parts._name(root)}' has an older shape: press Take the new shape first, then write it")
        if in_place:
            row["at"], row["poses"] = _placement(logic.world(root)), _poses(root)
        elif len(roots) > 1:
            lo, hi = PF.box_of(kind, s)
            row["at"] = [[1, 0, 0, x - lo[0]], [0, 1, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]]
            x += hi[0] - lo[0] + APART
        rows.append(row)
    return {"name": name, "parts": rows}


class StepTask(Task):
    """The writing in a program of its own; the file stands at ``path`` only when it is whole."""

    def __init__(self, job: dict, path: str):
        from ..core import part_step_run
        self.path = path
        self._begin("fresing_step_")
        with open(os.path.join(self.tmp, "job.json"), "w", encoding="utf-8") as f:
            json.dump(job, f)
        self._start([part_step_run.__file__, self.tmp])

    def _end(self) -> None:
        if self.result is not None and not self.error:
            from ..core import part_step_run
            near = os.path.join(os.path.dirname(self.path), f".{os.path.basename(self.path)}.{os.getpid()}.tmp")
            try:
                shutil.move(os.path.join(self.tmp, part_step_run.OUT), near)
                PF.put(near, self.path)
            except OSError as exc:
                self.result, self.error = None, f"it cannot be written to {self.path}: {exc.strerror or exc}. Is the file open in another program?"
                try:
                    os.remove(near)
                except OSError:
                    pass
        super()._end()


def chosen(context) -> tuple:
    """(the library parts that are selected, the active one first; how many other things are selected)."""
    from . import ops_parts
    out, other = {}, set()
    first = ops_parts.selected(context)
    if first is not None:
        out[first.name] = first
    for ob in context.selected_objects:
        root = build.model_root_of(ob)
        if parts.is_part(root):
            out.setdefault(root.name, root)
        else:
            other.add(ob.name)
    return list(out.values()), len(other)


class FRESING_OT_part_step(_One, bpy.types.Operator):
    """Saves this part – or all library parts that are selected – as a STEP file for Inventor or Fusion: true solids in mm, with their names
    and colours. Written beside the app: you can go on working, Esc stops it"""
    bl_idname = "fresing.part_step"
    fr_try_gate = "writes the part out to a file"
    bl_label = "Save as STEP…"
    bl_options = {"REGISTER"}

    filepath: StringProperty(subtype="FILE_PATH", options={"SKIP_SAVE"})
    filter_glob: StringProperty(default="*.step;*.stp", options={"HIDDEN"})
    check_existing: BoolProperty(default=True, options={"HIDDEN"})
    in_place: BoolProperty(name="Where it stands", default=False,
                           description="Ticked: every part at its place in the project and turned as it is now, measured from the project's zero point. "
                                       "Not ticked: at the zero point of the file, as it is drawn; several parts side by side")
    _timer = None
    _task = None

    @classmethod
    def poll(cls, context):
        if STATE["task"] is not None:
            cls.poll_message_set("A STEP file is being written")
            return False
        return super().poll(context)

    def check(self, _context):
        path = self._path()
        if path != self.filepath:
            self.filepath = path
            return True
        return False

    def _path(self) -> str:
        p = self.filepath
        if not p or os.path.isdir(p) or p.endswith(("/", "\\")):
            return p
        return p if p.lower().endswith((".step", ".stp")) else p + ".step"

    def invoke(self, context, _event):
        from . import ops_export_mesh
        roots, _other = chosen(context)
        name = parts._name(roots[0]) if len(roots) == 1 else "Parts"
        folder = STATE.get("folder") or os.path.dirname(ops_export_mesh.default_path(context.scene))
        self.filepath = os.path.join(folder, PF.good_name(name) + ".step")
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def draw(self, context):
        col = self.layout.column()
        roots, other = chosen(context)
        col.label(text=plural(len(roots), "part") + " of the library")
        sub = col.column()
        sub.active = False
        sub.label(text=f"{plural(other, 'other part')} selected: left out" if other else "")
        col.prop(self, "in_place")

    def execute(self, context):
        from ..core import locations as L
        path = os.path.abspath(bpy.path.abspath(self._path()))
        folder = os.path.dirname(path)
        roots, other = chosen(context)
        try:
            if not self.filepath or os.path.isdir(path):
                raise parts.PartError("Give the file a name")
            if not os.path.isdir(folder) or not L.writable(folder):
                raise parts.PartError(f"Nothing can be written to {folder}: pick another folder")
            job = job_of(roots, self.in_place, os.path.splitext(os.path.basename(path))[0])
            task = self._task = StepTask(job, path)
        except (parts.PartError, OSError) as exc:
            self.report({"ERROR"}, f"No STEP file: {exc}")
            return {"CANCELLED"}
        self._left = other
        STATE.update(task=task, share=0.0, text="Starting", stop=False, folder=folder)
        if bpy.app.background or context.window is None:
            while not task.poll():
                time.sleep(0.05)
            return self._finish(context)
        self._timer = context.window_manager.event_timer_add(0.2, window=context.window)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def _over(self, context) -> None:
        from . import ops_parts
        STATE.update(task=None, stop=False)
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        try:
            context.workspace.status_text_set(None)
        except (AttributeError, ReferenceError):
            pass
        if not bpy.app.background:
            ops_parts.ops_redraw()

    def _finish(self, context):
        t = self._task
        self._over(context)
        if t.error:
            self.report({"ERROR"}, f"No STEP file: {t.error}")
            return {"CANCELLED"}
        _lesson_mark(context.scene, "parts.step")
        self.report({"INFO"}, core.say(f"STEP file written: {t.path} ({plural(t.result['bodies'], 'solid')})",
                                       f"{plural(self._left, 'other part')} left out: only parts of the library" if self._left else ""))
        return {"FINISHED"}

    def cancel(self, _context):                                          # another project, the app closes
        if self._task is not None:
            self._task.cancel()
        STATE.update(task=None, stop=False)

    def modal(self, context, event):
        from . import ops_parts
        t = self._task
        if longjob.swallow_undo(self, context, event, "STEP file"):
            return {"RUNNING_MODAL"}
        if STATE["stop"] or event.type == "ESC" and event.value == "PRESS" and ops_parts.RUNNING["hold"] is None:
            t.cancel()
            self._over(context)
            self.report({"INFO"}, "Stopped: no STEP file was written")
            return {"CANCELLED"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        if t.poll():
            return self._finish(context)
        if (t.share, t.text) != (STATE["share"], STATE["text"]):
            STATE.update(share=t.share, text=t.text)
            try:
                context.workspace.status_text_set(f"STEP file: {t.text} ({int(100 * t.share)} %) – Esc stops")
            except (AttributeError, ReferenceError):
                pass
            ops_parts.ops_redraw()
        return {"PASS_THROUGH"}


class FRESING_OT_part_step_stop(bpy.types.Operator):
    """Stops writing the STEP file. Nothing is left behind"""
    bl_idname = "fresing.part_step_stop"
    bl_label = "Stop"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, _context):
        if STATE["task"] is None:
            cls.poll_message_set("No STEP file is being written")
        return STATE["task"] is not None

    def execute(self, _context):
        STATE["stop"] = True
        return {"FINISHED"}


def rows(layout, root) -> None:
    """Keep this part… and Save as STEP… with its Stop, two rows that are always there."""
    col = layout.column(align=True)
    col.operator("fresing.part_keep", icon="FILE_TICK").root = root.name
    row = col.row(align=True)
    busy = STATE["task"] is not None
    row.operator("fresing.part_step", text=f"Writing… {int(100 * STATE['share'])} %" if busy else "Save as STEP…", icon="EXPORT")
    row.operator("fresing.part_step_stop", text="", icon="X")


CLASSES = (FRESING_OT_part_keep, FRESING_OT_part_step, FRESING_OT_part_step_stop)
