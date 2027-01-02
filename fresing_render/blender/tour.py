"""Test tour (task 0059): one project the owner opens to see every function of the app work.

"Make test tour project" (Help menu) builds, in a background Blender, a set of small projects from the generic test
models in ``data/`` (never the owner's files):

    Documents\\Fresing Render\\Test tour\\Test tour <version>.blend            the crane: most stops (the "hub")
    Documents\\Fresing Render\\Test tour\\Test tour <version> files\\*.blend   one project per other test model
    Documents\\Fresing Render\\Test tour\\Test tour <version> results.json     OK / Problem and notes per stop

Every project shows the **Test tour** panel (``ui_tour.py``): numbered stops, each with "what you should see", **Go**
(opens the right project, its saved scene, builds and plays the animation, selects the part), **OK / Problem** and a
note, and **Copy results**. The PC check's mode **Tour** (``pccheck/tour.py``) goes through every stop by itself and
writes a report with a picture per stop.

ADDING A STOP (every new function the owner can see adds one, CLAUDE.md section 6): one ``stop(...)`` entry below,
in its group, with a title, the "what you should see" text, where to look in the side panel, the set (test model
project) it lives in, and

* ``shot``: the saved scene Go applies (camera, pose, visibility, looks, background, image size). Make it in the
  set's build function with ``_shot(b, "@<stop id>")`` after setting things up the way the stop shows them;
* or ``animation``: the animation Go builds and shows (its "start scene" set to the stop's shot), with ``at`` =
  where on its time line (0 … 1) and ``play``;
* ``models`` (task 0773) in a set with more than one model: the model(s) the stop is about – a name the set's build
  gave the model root (``name_models``), the root's STEP name or its object name. Go hides the set's other models in
  the view only and frames this one; ``models=ALL`` for a stop about all of them. A set with one model needs nothing;
* optional ``select`` (part names), ``check`` (a number check ``fn(scene) -> note``, raises with a plain reason),
  ``auto`` (what the automatic run renders: "still", "clip" = three frames, or ``fn(ctx, scene)``).

A new test model set: a ``@tour_set("id", "Title", model)`` build function. Keep builds small: the whole tour must
build in about 2 minutes.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from dataclasses import dataclass
from typing import Callable

from ..core import places

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HERE, "data")

GROUPS = ("Look", "Motion", "Machining", "Output")
GROUP_TITLES = {"Look": "Look", "Motion": "Motion", "Machining": "Machining", "Output": "Pictures and videos"}
TAG = "fr_tour"                    # on the scene of every tour project: the set id
TAG_VERSION = "fr_tour_version"
HUB_SET = "crane"
NAME = "Learning hub"              # task 0521 (P6): the one name the user reads – menus, folder, files, What's new
OK_STATE, PROBLEM = "OK", "PROBLEM"
LOOK, MOTION, MACH, OUT = GROUPS


@dataclass
class Stop:
    id: str
    group: str
    set: str
    title: str
    see: str                       # what you should see (plain words, shown in the panel and the report)
    where: str = ""                # where in the side panel the function lives
    since: str = ""                # the version it came in (task 0199: the precheck wants it on every stop)
    changed: str = ""              # the version that last changed what it shows (What's new marks it "Changed")
    shot: str = ""                 # saved scene Go applies (default: the title, when the set made one)
    animation: str = ""            # animation Go builds and shows
    at: float = 0.0                # where on the animation (0 = first frame, 1 = last)
    play: bool = False
    select: tuple = ()
    check: Callable | None = None
    auto: object = "still"         # "still", "clip", or fn(ctx, scene) -> note
    setup: Callable | None = None  # extra set-up after the shot / animation: fn(scene)
    number: int = 0
    live: bool = False             # task 0521 (T1): Go turns Live preview on – the stop's look shows only rendered
    makes: bool = False            # task 0521 (T2): Go makes the stop's file (its ``check`` saves it, 5–40 s)
    order: float | None = None     # task 0585d3: its place in the tour (sorted after every set file is read; none: last)
    models: tuple = ()             # task 0773: the model(s) the stop shows (see the module's text); ALL = every one


@dataclass
class TourSet:
    id: str
    title: str
    models: tuple
    build: Callable
    added: str = ""                # the version the set came in (task 0199)
    changed: str = ""              # the version its build, stops or test model last changed (tools/tour_versions.py)
    order: float | None = None     # task 0585d3: its place among the sets (none: last)
    quality: str = "draft"         # task 0857g: how fine its models are read ("normal": a ball in its socket, for the clash check)


ALL = ("*",)                       # task 0773: ``models=ALL`` – a stop about every model of its set
MODEL_KEY = "fr_tour_model"        # on a model root: the name the set's build gave it (``name_models``)
TOUR_HIDE = "fr_tour_hide"         # on an object: hidden in the view by a stop's Go (shown again by the next Go)

STOPS: list[Stop] = []
SETS: dict[str, TourSet] = {}


def stop(id: str, group: str, set: str, title: str, see: str, **kw) -> Stop:
    st = Stop(id, group, set, title, see, **kw)
    st.number = len(STOPS) + 1
    STOPS.append(st)
    return st


def tour_set(id: str, title: str, *models: str, added: str = "", changed: str = "", order: float | None = None,
             quality: str = "draft"):
    def deco(fn):
        SETS[id] = TourSet(id, title, tuple(os.path.join(DATA, m) for m in models), fn, added, changed, order, quality)
        return fn
    return deco


def find(stop_id: str) -> Stop | None:
    return next((s for s in STOPS if s.id == stop_id), None)


def shot_name(st: Stop) -> str:
    return st.shot or st.title


# ---------------------------------------------------------------------------
# where things go
# ---------------------------------------------------------------------------

def documents_dir() -> str:
    from . import rule_sets
    return rule_sets.documents_dir()


def default_folder() -> str:
    return os.path.join(documents_dir(), "Fresing Render", NAME)


def hub_path(folder: str, version: str) -> str:
    return os.path.join(folder, f"{NAME} {version}.blend")


def files_dir(folder: str, version: str) -> str:
    return os.path.join(folder, f"{NAME} {version} files")


def set_path(folder: str, version: str, set_id: str) -> str:
    if set_id == HUB_SET:
        return hub_path(folder, version)
    return os.path.join(files_dir(folder, version), f"{SETS[set_id].title}.blend")


def results_path(folder: str, version: str) -> str:
    return os.path.join(folder, f"{NAME} {version} results.json")


def results_txt_path(folder: str, version: str) -> str:
    return os.path.join(folder, f"{NAME} {version} results.txt")


def progress_path(folder: str) -> str:
    return os.path.join(folder, "building.json")


TAG_OWN = "fr_tour_own"            # task 0499: the project was saved under its owner's name; the hub's names are his now


def is_tour(scene) -> bool:
    """A Learning hub project (not one saved elsewhere under its own name: that is the user's)."""
    return bool(scene is not None and scene.get(TAG) and not scene.get(TAG_OWN))


def tour_of_file(scene=None) -> tuple[str, str]:
    """(tour folder, version) of the open project, or ("", "") when it is not a tour project."""
    import bpy
    scene = scene or bpy.context.scene
    if not is_tour(scene) or not bpy.data.filepath:
        return "", ""
    version = str(scene.get(TAG_VERSION, ""))
    here = os.path.dirname(bpy.data.filepath)
    set_id = scene[TAG]
    folder = here if set_id == HUB_SET else os.path.dirname(here)
    # Task 0450 (B6 row 1): a project Saved As elsewhere (Documents, a desktop) must not make that folder "the tour
    # folder" – its results and files would land there. Only a file that still lies where the tour made it keeps its
    # folder; any other copy uses the standard Learning hub folder.
    ts = SETS.get(set_id)
    if ts is not None and os.path.normcase(os.path.normpath(bpy.data.filepath)) != os.path.normcase(
            os.path.normpath(set_path(folder, version, set_id))):
        folder = default_folder()
    return folder, version


def hub_file(scene=None) -> bool:
    """True when the open file lies where the hub made it (such a project keeps the hub's names)."""
    import bpy
    scene = scene or bpy.context.scene
    if scene is None or not scene.get(TAG) or not bpy.data.filepath:
        return False
    set_id = scene[TAG]
    if set_id != HUB_SET and set_id not in SETS:
        return False
    version = str(scene.get(TAG_VERSION, ""))
    here = os.path.dirname(bpy.data.filepath)
    folder = here if set_id == HUB_SET else os.path.dirname(here)
    return os.path.normcase(os.path.normpath(bpy.data.filepath)) == os.path.normcase(
        os.path.normpath(set_path(folder, version, set_id)))


def _renamed(name: str, stem: str) -> str:
    rest = name[len("Tour"):].lstrip(" :\u2013-")
    return f"{stem} \u2013 {rest}" if rest else stem


def make_own(scene, stem: str) -> int:
    """Task 0499 (B7 row 5): a learning project saved under a new name outside the hub is its owner's: the hub's
    names (cameras and saved scenes "Tour ...") become the project's name, and it stops being a hub project
    (no stops list, no results). Returns how many names changed. Never runs on open."""
    import bpy
    n = 0
    stem = stem.strip() or "Project"
    for ob in list(scene.objects):
        if ob.get("fr_camera") and ob.name.split(" ")[0].rstrip(":") == "Tour":
            new = _renamed(ob.name, stem)
            if ob.data is not None and ob.data.name == ob.name:
                ob.data.name = new
            ob.name = new
            n += 1
    for shot in scene.fresing.shots:
        if shot.name.split(" ")[0].rstrip(":") == "Tour":
            shot.name = _renamed(shot.name, stem)         # its update moves the animations' start scene along
            n += 1
    scene[TAG_OWN] = stem
    return n


def save_as_defaults(scene) -> tuple[str, str]:
    """(name, folder) a Save As of a hub project proposes: the project's title in Documents, never "Test tour 0.2.x
    files" next to the hub (task 0499). ("", "") for any other project."""
    import bpy
    if not is_tour(scene) or not bpy.data.filepath:
        return "", ""
    set_id = scene[TAG]
    title = SETS[set_id].title if set_id in SETS else "My project"
    return title, documents_dir()


# ---------------------------------------------------------------------------
# results: OK / Problem and a note per stop (a JSON file next to the tour, shared by all its projects)
# ---------------------------------------------------------------------------

def load_results(folder: str, version: str) -> dict:
    try:
        with open(results_path(folder, version), encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, dict):
            data.setdefault("stops", {})
            return data
    except (OSError, ValueError):
        pass
    return {"version": version, "stops": {}, "current": ""}


def save_results(folder: str, version: str, data: dict) -> None:
    path = results_path(folder, version)
    os.makedirs(folder, exist_ok=True)
    tmp = path + ".part"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=1)
    os.replace(tmp, path)


def mark(folder: str, version: str, stop_id: str, state: str | None = None, note: str | None = None) -> dict:
    data = load_results(folder, version)
    row = data["stops"].setdefault(stop_id, {"state": "", "note": ""})
    if state is not None:
        row["state"] = "" if row.get("state") == state else state       # a second click takes it off again
    if note is not None:
        row["note"] = " ".join(note.split())
    save_results(folder, version, data)
    return data


def results_text(version: str, data: dict, pc: str = "") -> str:
    """The short text a tester pastes into an e-mail or a report: version, PC, per stop OK / Problem + note."""
    rows = data.get("stops", {})
    n_ok = sum(1 for s in STOPS if rows.get(s.id, {}).get("state") == OK_STATE)
    n_bad = sum(1 for s in STOPS if rows.get(s.id, {}).get("state") == PROBLEM)
    out = [f"Fresing Render Learning hub {version} - {time.strftime('%Y-%m-%d %H:%M')}"]
    if pc:
        out.append(f"PC: {pc}")
    out.append(f"{n_ok} OK, {n_bad} problem, {len(STOPS) - n_ok - n_bad} not looked at, of {len(STOPS)} stops")
    for s in STOPS:
        row = rows.get(s.id, {})
        state = {OK_STATE: "OK", PROBLEM: "PROBLEM"}.get(row.get("state", ""), "-")
        line = f"{s.number:2d}. [{state}] {s.title} ({s.id})"
        if row.get("note"):
            line += f" - {row['note']}"
        out.append(line)
    return "\n".join(out)


def pc_text() -> str:
    """One line about this PC (processor, graphics card): no names."""
    try:
        from ..pccheck import runner
        from . import render
        gpu = render.setup_gpu()
        return f"{runner.cpu_name()}, {os.cpu_count()} cores, {runner.ram_gb()} GB; {gpu}"
    except Exception:  # noqa: BLE001 - the text works without it
        return ""


# ---------------------------------------------------------------------------
# small helpers for the set builds
# ---------------------------------------------------------------------------

class Build:
    """What a set's build function gets: the scene, the folder for its files, the version."""

    def __init__(self, scene, folder: str, version: str):
        self.scene = scene
        self.folder = folder
        self.version = version

    @property
    def s(self):
        return self.scene.fresing

    def file(self, name: str) -> str:
        d = files_dir(self.folder, self.version)
        os.makedirs(d, exist_ok=True)
        return os.path.join(d, name)


def _ob(scene, name, n=0):
    from . import build
    hits = sorted((o for o in scene.objects if o.get(build.PROP_NAME) == name), key=lambda o: o.get(build.PROP_UID))
    if len(hits) <= n:
        raise RuntimeError(f"the test model has no part '{name}'")
    return hits[n]


def _update():
    import bpy
    bpy.context.view_layer.update()


def _check(cond: bool, message: str) -> None:
    if not cond:
        raise RuntimeError(message)


def _camera(b: Build, view: str = "ISO", name: str = "Tour view", lens: float = 50.0, points=None):
    from . import cameras
    cam = cameras.add_camera(b.scene, view, lens, name, points=points)
    b.scene.camera = cam
    return cam


def _close_camera(b: Build, centre, size: float, name: str, view: str = "ISO"):
    """A camera fitted to a box of ``size`` (m) round ``centre`` (world): a close-up."""
    import numpy as np
    from mathutils import Vector
    c = Vector(centre)
    pts = np.array([tuple(c + Vector((dx, dy, dz)) * size) for dx in (-0.5, 0.5) for dy in (-0.5, 0.5)
                    for dz in (-0.5, 0.5)])
    return _camera(b, view, name, points=pts)


def _points_of(root):
    """The corners of the shown parts of one model (world): a camera fitted to that model only (task 0368)."""
    import numpy as np
    from mathutils import Vector
    pts = []
    for ob in root.children_recursive:
        if ob.type == "MESH" and ob.visible_get() and not ob.hide_render:
            pts += [tuple(ob.matrix_world @ Vector(c)) for c in ob.bound_box]
    return np.array(pts)


def _shot(b: Build, name: str):
    """Save the scene as it is now. "@<stop id>": the saved scene of that stop (named like the stop)."""
    from . import states
    if name.startswith("@"):
        st = find(name[1:])
        _check(st is not None, f"no stop '{name[1:]}'")
        name = shot_name(st)
    shot = states.save_shot(b.scene, name)
    cam = b.scene.camera
    _update()                            # (a new camera has no world matrix before the update)
    if cam is not None:                  # task 0583b: a render moves the camera (the picture's shape); Go puts it back
        cam[CAM_KEY + name] = [float(v) for row in cam.matrix_world for v in row]
    return shot


CAM_KEY = "tour_cam_"          # task 0583b: the camera's place of a stop's saved scene, on the camera object


def name_models(**roots) -> None:
    """Task 0773: the names a set's stops use in ``models=`` put on its model roots (``name_models(hoses=root)``)."""
    for name, root in roots.items():
        root[MODEL_KEY] = name


def _model_name_matches(root, name: str) -> bool:
    from . import build
    return name in (root.get(MODEL_KEY), root.get(build.PROP_NAME), root.name)


def stop_roots(scene, st: Stop):
    """Task 0773: (the model roots the stop is about, the names no root answers to). All roots for a stop without
    ``models`` or with ``models=ALL``."""
    from . import build
    roots = build.model_roots(scene)
    if not st.models or tuple(st.models) == ALL:
        return roots, []
    keep = [r for r in roots if any(_model_name_matches(r, n) for n in st.models)]
    missing = [n for n in st.models if not any(_model_name_matches(r, n) for r in roots)]
    return keep, missing


def objects_of_models(scene, roots) -> list:
    """Task 0773: every object that belongs to these models – their CAD tree, the joint / cylinder empties in it and
    whatever the app hangs below a part (decals, drawn tubes, a spool's rope): an object goes with the model of the
    first object up its parent chain that has one. Cameras and lights stay out. One pass over the scene."""
    from . import build
    wanted = {r.name for r in roots}
    memo: dict = {}
    anchors = _drawn_anchors(scene)

    def root_up(ob):
        p, root = ob, None
        while p is not None and root is None:
            root = build.model_root_of(p, memo)
            p = p.parent
        return root

    out = []
    for ob in scene.objects:
        if ob.type in ("CAMERA", "LIGHT", "LIGHT_PROBE", "SPEAKER"):
            continue
        root = root_up(ob)
        if root is None and ob.name in anchors:
            root = root_up(anchors[ob.name])
        if root is not None and root.name in wanted:
            out.append(ob)
    return out


def _drawn_anchors(scene) -> dict:
    """Task 0773: a drawn hose, drag chain or cable is an object of its own at the top of the scene: it goes with the
    model its ends sit on ({its object's name: a part it is fixed to})."""
    out = {}
    s = scene.fresing
    for it in list(getattr(s, "flex", ())) + list(getattr(s, "cables", ())):
        part = getattr(it, "part", None)
        if part is None:
            continue
        cands = [getattr(it, "a_part", None), getattr(it, "b_part", None)]
        cands += [r.obj for r in getattr(it, "replaces", ())]
        cands += [getattr(c, "carrier", None) for c in getattr(it, "contacts", ())]
        anchor = next((c for c in cands if c is not None and c != part), None)
        if anchor is not None:
            out[part.name] = anchor
    return out


def show_tour_hidden(scene=None) -> int:
    """Task 0773: show again what a stop's Go hid in the view. Returns how many."""
    import bpy
    n = 0
    for ob in (scene.objects if scene is not None else bpy.data.objects):
        if TOUR_HIDE in ob:
            del ob[TOUR_HIDE]
            try:
                if ob.hide_get():
                    ob.hide_set(False)
            except RuntimeError:
                pass
            n += 1
    return n


def show_only_models(scene, st: Stop) -> list[str]:
    """Task 0773: the other models of the stop's set hidden in the view only (the eye, as the app's Show only this does
    in the Client view: never deleted, ``hide_render`` and the project's own hides untouched) and marked, so the next
    Go, a save and a reopen show them again. Returns warnings."""
    keep, missing = stop_roots(scene, st)
    if missing:
        return [f"the stop names the model(s) {', '.join(missing)}, which the project does not have"]
    if not st.models or tuple(st.models) == ALL:
        return []
    from . import build
    others = [r for r in build.model_roots(scene) if r not in keep]
    for ob in objects_of_models(scene, others):
        try:
            if not ob.hide_get():
                ob.hide_set(True)
                ob[TOUR_HIDE] = True
        except RuntimeError:
            pass
    return []


class render_without_hidden:
    """Task 0773: the automatic run's pictures leave out what Go hid in the view (a render shows eye-hidden objects):
    ``hide_render`` on for the picture and put back after it, whatever happens."""

    def __init__(self, scene):
        self.scene = scene
        self.changed = []

    def __enter__(self):
        for ob in self.scene.objects:
            if ob.get(TOUR_HIDE) and not ob.hide_render:
                ob.hide_render = True
                self.changed.append(ob.name)
        return self

    def __exit__(self, *exc):
        import bpy
        for name in self.changed:
            ob = bpy.data.objects.get(name)
            if ob is not None:
                ob.hide_render = False
        self.changed = []
        return False


_SAVED_HIDDEN: list = []


def save_pre(*_args) -> None:
    """Task 0773: a saved project never keeps a model hidden by a stop – shown for the save, hidden again after it."""
    import bpy
    _SAVED_HIDDEN.clear()
    for ob in bpy.data.objects:
        if TOUR_HIDE in ob:
            try:
                if ob.hide_get():
                    _SAVED_HIDDEN.append(ob.name)
                    ob.hide_set(False)
            except RuntimeError:
                pass
            del ob[TOUR_HIDE]


def save_post(*_args) -> None:
    import bpy
    for name in _SAVED_HIDDEN:
        ob = bpy.data.objects.get(name)
        if ob is not None:
            try:
                ob.hide_set(True)
                ob[TOUR_HIDE] = True
            except RuntimeError:
                pass
    _SAVED_HIDDEN.clear()


def frame_models(context, st: Stop) -> bool:
    """Task 0773: the 3D view's own eye put on the stop's model(s) – what the user sees on leaving the camera view."""
    if not st.models or tuple(st.models) == ALL:
        return False
    from . import context_menu
    keep, _missing = stop_roots(context.scene, st)
    objs = [o for o in objects_of_models(context.scene, keep) if o.type == "MESH"]
    return bool(objs) and context_menu.frame(context, objs)


def _restore_camera(scene, shot: str) -> None:
    """Task 0583b: a stop's Go puts the camera where its saved scene had it – a stop rendered before (the automatic
    run, the owner's Render) leaves the camera refitted to its picture's shape, and the next stop that shares the
    camera then looked from another place (a boom between the camera and the CoG)."""
    from mathutils import Matrix
    cam = scene.camera
    vals = cam.get(CAM_KEY + shot) if cam is not None else None
    if vals is None or len(vals) != 16:
        return
    m = Matrix([list(vals[i:i + 4]) for i in range(0, 16, 4)])
    if any(abs(a - b) > 1e-6 for ra, rb in zip(cam.matrix_world, m) for a, b in zip(ra, rb)):
        cam.matrix_world = m


def _look(look: str = "PRODUCT") -> None:
    import bpy
    res = bpy.ops.fresing.light_look(look=look)
    _check(res == {"FINISHED"}, f"light look {look} returned {res}")


def _surround(b: Build, kind: str) -> None:
    """Task 0233: the set's own surroundings (a hall, the quay, the warehouse), simple detail, made round the model
    as it stands now: call it after the set-up, before the camera is placed."""
    b.s.env_detail = "SIMPLE"
    b.s.background = kind
    _update()


def _studio(b: Build) -> None:
    """Task 0233: a clean studio for the looks and the product videos: the product light, a soft light-grey
    background; the floor stays "Shadow only", so the machine stands on an endless light ground with its shadow."""
    s = b.s
    _look("PRODUCT")
    s.background = "COLOR"
    s.background_color = (0.88, 0.89, 0.9)
    _update()


def _animation(b: Build, name: str, shot: str = "", fps: str = "25"):
    a = b.s.animations.add()
    a.name, a.tail, a.fps = name, 0.0, fps
    a.quality, a.out_resolution, a.out_format = "draft", "preview", "presentation"
    if shot:
        a.start_shot = shot
    return a


def _joint_step(a, joint: str, start: float, seconds: float, to: float, slide: bool = False, label: str = "",
                easing: str = "SMOOTH"):
    blk = a.blocks.add()
    blk.kind, blk.joint, blk.start, blk.duration, blk.easing = "JOINT", joint, start, seconds, easing
    blk.use_from = True
    if slide:
        blk.to_dist = to
    else:
        blk.to_angle = to
    if label:
        blk.name = label
    return blk


def _xyz(scene, names=(("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (-1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1)))):
    """The three slide axes; on the test mill (task 0249: a VMC) also its two Y way covers, so the saddle never runs
    into them (``waycover.set_up_test_mill``)."""
    from mathutils import Vector

    from . import joints, waycover
    for name, asm, d in names:
        o = _ob(scene, asm)
        joints.create(scene, "SLIDE", [o], o.matrix_world.translation, Vector(d), name=name)
    waycover.set_up_test_mill(scene)


GANTRY_AXES = (("Y", "Y.ASM", (0, 1, 0)), ("X", "X.ASM", (1, 0, 0)), ("Z", "Z.ASM", (0, 0, 1)))


def _pick(role: str, ob) -> None:
    """Milling: the bit or the workpiece (as "Use as bit" / "Use as workpiece" do; no clicks needed)."""
    from . import machining
    from ..core import machining as mcore
    _check(mcore.available(), "the Manifold library did not load: run Install.bat again")
    if role == "bit":
        machining.add_bit(bpy_scene(), ob)
    else:
        machining.set_workpiece(bpy_scene(), ob)
        _hide_finished(bpy_scene())


def _mill_with_cnc(scene) -> None:
    """Milling cuts with the CNC machine's tool and workpiece (task 0223: a program through a block that stayed whole
    showed its path running through uncut material)."""
    from . import machining
    from ..core import machining as mcore
    _check(mcore.available(), "the Manifold library did not load: run Install.bat again")
    why = machining.use_cnc(scene)
    _check(not why, why)
    _hide_finished(scene)


def _hide_finished(scene) -> None:
    """The test mill's FINISHED PART lies on the stock (a shape for "finish at the CAD part") and its BALL MILL D6 sits
    on the head beside the end mill, its tip as low: shown, the bit cut through the one and the other went into the
    stock (the clash check said so, task 0067). Hidden, as a user would, unless the ball mill is a bit."""
    from . import build, logic, machining
    bits = {ob.name for _it, ob in machining.bits(scene)}
    for ob in scene.objects:
        if (ob.get(build.PROP_NAME) in ("FINISHED PART", "BALL MILL D6") and ob.name not in bits
                and not logic.is_hidden(ob)):
            logic.set_hidden(ob, True)


def bpy_scene():
    import bpy
    return bpy.context.scene


def _program(b: Build, name: str, text: str) -> str:
    path = b.file(name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def _gcode_step(a, path: str, scene, **kw):
    from . import gcode
    blk = a.blocks.add()
    blk.kind = "GCODE"
    for k, v in kw.items():
        setattr(blk, k, v)
    blk.gcode_file = path
    gcode.step_changed(scene, blk)
    return blk


def _bake(scene, a) -> dict:
    from . import animation
    r = animation.bake(scene, a)
    _check(not r["warnings"], f"'{a.name}': " + "; ".join(r["warnings"][:2]))
    return r


# the test crane (tools/make_test_crane.py, task 0259: a service crane at real size), m
CRANE_PIVOT = (0.5, 1.5, 2.4)          # the boom pin's centre
CRANE_PIN_R = 0.05                     # the boom pin Ø100


def _boom_joint(scene):
    from mathutils import Vector

    from . import joints
    pin = _ob(scene, "BOOM.PIN")
    origin, direction, _desc = joints.axis_from_hit(pin, 0, Vector(CRANE_PIVOT) + Vector((0, 0, CRANE_PIN_R)),
                                                    Vector((0, 0, 1)))
    if direction.y > 0:              # + turns the boom up (along +Y it went down through the base: found by 0065)
        direction = -direction
    j = joints.create(scene, "ROTATE", [_ob(scene, "BOOM.ASM")], origin, direction, ref=pin, name="Boom")
    luff_cylinder(scene)
    return j


LUFF = "Luffing cylinder"
LUFF_PIN_HALF = 0.11                   # m: half a luffing pin's length (its axis from its head side)


def luff_cylinder(scene):
    """The crane's luffing cylinder (task 0122) follows the boom: its barrel turns on the pedestal's pin, its rod's eye
    stays on the pin under the boom. Made once per project (the crane's first copy); None on a crane without one."""
    from mathutils import Vector

    from . import build, cylinders, joints
    if cylinders.find(scene, LUFF) is not None:
        return cylinders.find(scene, LUFF)
    if not any(o.get(build.PROP_NAME) == "HYDRAULIC CYLINDER.BARREL" for o in scene.objects):
        return None

    def pin_at(name):                  # a pin part's axis: along its own +y, from its own origin (its head side)
        ob = _ob(scene, name)
        m = ob.matrix_world
        return m @ Vector((0, LUFF_PIN_HALF, 0)), (m.to_3x3() @ Vector((0, 1, 0))).normalized(), ob

    c, _notes = cylinders.create(scene, [_ob(scene, "HYDRAULIC CYLINDER.BARREL")], [_ob(scene, "HYDRAULIC CYLINDER.ROD")],
                                 pin_at("PEDESTAL.LUFF.PIN"), pin_at("BOOM.LUFF.PIN"), name=LUFF)
    _update()
    # the boom stops where the cylinder does (closed … fully out: about -1.5° … 37.6°); outside it the rod would leave
    # its barrel (found by the independent tester)
    j, _reason = cylinders.arm_joint(scene, c)
    if j is not None:
        lo, hi = cylinders.drive(scene, c, j).values_for_range(c.closed_length, c.closed_length + c.full_stroke)
        j.rot_min, j.rot_max = min(lo, hi), max(lo, hi)
        j.use_limits = True
        joints.apply_limits(j, joints._model_size(scene))
    return c


# ---------------------------------------------------------------------------
# helpers more than one set uses (task 0585d3: each set's build, stops and own helpers are in tour_sets/<set>.py)
# ---------------------------------------------------------------------------

# ----- exploded views (the crane, the mill and the assembly sequence) -----


def _xv_view(scene, name: str):
    s = scene.fresing
    i = next((k for k, v in enumerate(s.exploded_views) if v.name == name), -1)
    _check(i >= 0, f"no exploded view '{name}'")
    return i, s.exploded_views[i]


def _xv_show(name: str):
    """A stop's set-up: its exploded view shown (places are worked out, never saved – Go shows it)."""
    def setup(scene):
        from . import xviews
        _i, v = _xv_view(scene, name)
        xviews.explode(scene, v)
    return setup


def _xv_make(scene, name: str, target=None):
    """An exploded view in the project (its rows only: nothing is moved while the set is built); the one of that name
    when the set's lesson made it already (the crane lesson's explode step)."""
    from . import xviews
    for v in scene.fresing.exploded_views:
        if v.name == name:
            return v
    v = scene.fresing.exploded_views.add()
    v.name = name
    v.target = target.get("fr_uid", "") if target is not None else ""
    v.kind = xviews.guess_kind(scene, v.target)
    return v


def _xv_show_at(name: str, shown: float):
    """A stop's set-up (task 0480i): its exploded view worked out and shown at ``shown`` (0 … 1) of the slider."""
    def setup(scene):
        from . import xviews
        _i, v = _xv_view(scene, name)
        xviews.explode(scene, v)
        xviews.state().shown = shown * 100.0
    return setup


def _realistic_answers(scene, name: str):
    """(view, {name: [answers]}, meta) of a realistic take-apart (task 0480i)."""
    from . import freeways
    _i, v = _xv_view(scene, name)
    _check(v.kind == "REALISTIC", f"the view '{name}' is '{v.kind}', not a realistic take-apart")
    res = freeways.result(scene, v)
    _check(res is not None, "the take-apart is not worked out")
    meta = freeways._C["meta"]
    by: dict = {}
    for a in res.answers:
        by.setdefault(meta.names.get(a.uid, a.uid), []).append(a)
    return v, by, meta


# ----- the other test models -----


MARINE_WATER = 4.5            # the marine stop's waterline: above the studio floor, which would hide the pile's foot


def marine_demo(scene, water: float = MARINE_WATER) -> dict:
    """The marine looks (task 0116) on plain shapes: a yellow pile 1.2 m across and 8 m tall standing 4 m deep in
    water (marine paint with growth), a grey wall with run-down streaks, a concrete block; the crane is hidden.
    The waterline is the scene's (``marine_looks.WATERLINE``), as the sea of the surroundings sets it.
    Returns {material id: material}. Used by the test tour and the PC check."""
    import bpy

    from . import build, marine_looks, materials
    for ob in build.iter_parts(scene):
        ob.hide_render = ob.hide_viewport = True
    scene[marine_looks.WATERLINE] = float(water)
    made = {}

    def add(name, make, mat_id, colour, location, scale=(1.0, 1.0, 1.0)):
        import bmesh
        bm = bmesh.new()
        make(bm)
        me = bpy.data.meshes.new(f"Marine {name}")
        bm.to_mesh(me)
        bm.free()
        ob = bpy.data.objects.new(f"Marine {name}", me)      # no bpy.ops: works from any button (tour Make)
        scene.collection.objects.link(ob)
        ob.location, ob.scale = location, scale
        mat = materials.ensure_material(f"Marine looks: {name}", mat_id, colour)
        materials.assign(ob, mat)
        made[mat_id] = mat

    def cylinder(bm):
        import bmesh
        bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=0.6, radius2=0.6, depth=8.0)

    def cube(bm):
        import bmesh
        bmesh.ops.create_cube(bm, size=1.0)
    add("pile", cylinder, "paint_marine_growth", "RAL 1023", (0.0, 0.0, water))
    add("wall", cube, "paint_marine_streaks", "RAL 7035", (2.2, 1.5, 3.0), (1.2, 0.3, 6.0))
    add("block", cube, "concrete", "", (-2.0, 0.8, 0.5), (1.6, 1.6, 1.0))
    return made


def marine_camera(scene, water: float = MARINE_WATER, name: str = "Marine looks"):
    import bpy
    from mathutils import Matrix, Vector
    cam = bpy.data.objects.new(name, bpy.data.cameras.new(name))
    scene.collection.objects.link(cam)
    eye, target = Vector((5.0, -11.0, water + 1.0)), Vector((0.0, 0.0, water - 0.3))
    fwd = (target - eye).normalized()
    right = fwd.cross(Vector((0.0, 0.0, 1.0))).normalized()
    up = right.cross(fwd)
    cam.matrix_world = Matrix([[right[0], up[0], -fwd[0], eye[0]], [right[1], up[1], -fwd[1], eye[1]],
                               [right[2], up[2], -fwd[2], eye[2]], [0, 0, 0, 1]])
    cam.data.lens = 40.0
    cam["fr_camera"] = True
    scene.camera = cam
    return cam


def _milled(scene):
    from . import machining
    machining.update_if_needed(scene)
    machining.refresh(scene, force=True)
    return machining.settings(scene).cut_mesh


# ---------------------------------------------------------------------------
# hoses, a cable and drag chains (task 0058)
# ---------------------------------------------------------------------------


def flex_errors(scene) -> tuple[float, float, float]:
    """How well the hoses and chains shown at this frame fit, read from what is drawn: the largest distance of an
    end from its point on the part it sits on (m), the largest error of a hose's length (share), the largest
    error of a chain's link length (m)."""
    from mathutils import Vector

    from ..core import flex as fcore
    from . import flex
    end = stretch = chord = 0.0
    for it in scene.fresing.flex:
        if not it.enabled:
            continue
        if it.kind == "HOSE":
            pts = flex.shape_now(scene, it)
            a = it.a_part.matrix_world @ Vector(it.a_point)
            c = it.b_part.matrix_world @ Vector(it.b_point)
            end = max(end, (Vector(pts[0]) - a).length, (Vector(pts[-1]) - c).length)
            stretch = max(stretch, abs(float(fcore.polyline_length(pts)) / it.length - 1.0))
        else:
            pins = flex.pins_now(scene, it)
            c = it.b_part.matrix_world @ Vector(it.b_point)
            end = max(end, (Vector(pins[-1]) - c).length)
            for i in range(len(pins) - 1):
                chord = max(chord, abs((Vector(pins[i + 1]) - Vector(pins[i])).length - it.pitch))
    return end, stretch, chord


def _flex_over_frames(scene, kind: str):
    """(largest end error, largest length error, largest link error, how far the shapes moved) over the animation."""
    import numpy as np

    from . import flex
    items = [it for it in scene.fresing.flex if it.kind == kind]
    _check(bool(items), "the hoses are missing" if kind == "HOSE" else "the drag chains are missing")
    worst = [0.0, 0.0, 0.0]
    first, moved = None, 0.0
    frames = sorted({1, scene.frame_end} | {round(1 + k * (scene.frame_end - 1) / 8) for k in range(1, 8)})
    for f in frames:
        scene.frame_set(f)
        _update()
        worst = [max(w, e) for w, e in zip(worst, flex_errors(scene))]
        now = [np.array(flex.shape_now(scene, it)) for it in items]
        if first is None:
            first = now
        moved = max(moved, max(float(np.abs(n - f0).max()) for n, f0 in zip(now, first)))
    for it in items:
        _check(not it.problem, f"'{it.name}': {it.problem}")
    return worst[0], worst[1], worst[2], moved


# ---------------------------------------------------------------------------
# hoses, a drag chain and a cable route drawn by clicking (task 0240)
# ---------------------------------------------------------------------------


SPOOL_ANIM = "Spooling"


VESSEL_ANIM = "Vessel at work"


# ----- clash check (task 0065) -----


SEQUENCE_UNIT = "SPINDLE.UNIT"            # tools/make_test_sequence.py: 12 parts, 5 fasteners


def _gantry(b: Build, tools_too: bool = False):
    from . import gcode, tools
    sc = b.scene
    _look("PRODUCT")
    _xyz(sc, GANTRY_AXES)
    gcode.find_axes(sc)
    tool = _ob(sc, "TOOL T1 FLAT D6")
    gcode.use_tool(sc, tool)
    gcode.use_workpiece(sc, _ob(sc, "STOCK 300x200x30"))
    _check(gcode.problem(sc) == "", f"the CNC set-up is not ready: {gcode.problem(sc)}")
    del tools, tools_too
    return tool


def _changes(scene, a):
    from . import gcode
    from ..core import gcode as core
    blk = next(x for x in a.blocks if x.kind == "GCODE")
    mach = gcode.Machine(scene)
    sch = core.Schedule(gcode.read_program(scene, blk, mach, start=gcode.start_point(mach))[0],
                        gcode.timing(scene, a, blk, mach))
    return sch


def _rotary_at(scene, name: str, letter: str, when):
    """(the joint's angle in the program's degrees, the program's) at the move ``when`` picks, halfway through it."""
    from . import gcode, rotary
    a = scene.fresing.animations.get(name)
    sch = _changes(scene, a)
    p = next(p for p in sch.pieces if when(p.move))
    t = p.v0 + p.vd / 2
    fr = 1 + t * int(a.fps)
    scene.frame_set(int(fr), subframe=fr - int(fr))
    mach = gcode.Machine(scene)
    k = rotary.LETTERS.index(letter)
    return mach.axes[k].angle_of(rotary.joints.get_value(mach.axes[k].joint)), sch.rot_at(t)[k]


def _hand_time(scene) -> float:
    from . import toolchange
    a = scene.fresing.animations.get("Three tools")
    sch = _changes(scene, a)
    c = next((x for x in sch.changes if x.hand is not None), None)
    _check(c is not None, "no hand at the manual tool changes")
    out_t, _in_t = toolchange.TC.hand_events(*c.hand)
    return out_t + 0.15


def _atc_time(scene) -> float:
    """Task 0499: a moment inside the first tool change of the tool-changer tour (seconds from the animation's start)."""
    a = scene.fresing.animations.get("Tool changer")
    c = next((x for x in _changes(scene, a).changes if x.length > 0), None)
    _check(c is not None, "no tool change in the tool changer's program")
    return c.start + 0.4 * c.length        # the spindle is at the carousel, the old tool on its way to its pocket


OWN_TIME = {"hand": _hand_time, "atc": _atc_time}


AIR_TOUR = """(T1 D=10. CR=0. - flat end mill)
G21 G90 G94 G17
S9000 M3
G0 X-30 Y-20 Z5
M7
G1 Z-4 F900
G1 X30 F2400
G1 Y-6
G1 X-30
G1 Y8
G1 X30
G1 Y20
G1 X-30
M9
G0 Z20
M5
M30
"""


def _liquid_volumes(scene):
    """(frame, cm^3 per chart, chart names) of the bake at the frame shown, the liquid worked out first (Draft)."""
    from . import liquid
    _check(liquid.problem(scene) == "", liquid.problem(scene))
    info = liquid.bake_now(scene)
    _check(info is not None, "the liquid was not worked out")
    liquid.show(scene)
    rd, beds = liquid._open(scene)
    _check(rd is not None, "no bake for the project as it is")
    f = scene.frame_current
    vols = [float(d.sum()) * g[0] ** 2 * 1e6 for d, g in zip(rd.read(f)[0], beds.geom)]
    return f, vols, list(rd.names)


# ----- vessel motion at sea (task 0085) -----

VESSEL_ANIM = "Vessel at sea"


# ----- people walk, carry and meet (task 0157) -----


def _channel(scene, name):
    from ..core import weather as core
    return float(scene.get(core.prop(name), -1.0))


# ---------------------------------------------------------------------------
# Lifting plan (task 0201): an AT-40 beside the test crane, the test crane's boom as the load
# ---------------------------------------------------------------------------

YARD_LOADS = (("IBC ON PALLET.ASM", 1.1), ("PUMP SKID.ASM", 6.0), ("20 FT CONTAINER.ASM", 18.0))
MAT_H = 0.2                                               # m: a crane mat's thickness
LIFT_VIEW = "ISO_LEFT"                                    # from the IBC's side: crane and container stay behind the skid


def _yard(b: Build) -> None:
    """The quayside ground of the Lifting sets (task 0231)."""
    _look("PRODUCT")
    b.s.env_detail = "SIMPLE"
    b.s.background = "QUAY"
    _update()


def _crane_mats(b: Build, crane) -> int:
    """A crane mat under each outrigger pad of the crane in the set-up pose: plain boxes named 'Tour crane mat N'
    (the Lifting plan has no mats yet), put where the pads are worked out from the crane's own file."""
    import bpy
    import numpy as np

    from . import lifting, materials
    data = lifting.item_at(lifting.path_of(crane)).data
    og = data["outriggers"]
    pose = next(p for p in data["rig"]["poses"] if p["name"] == "Set up")
    half_b = float(og["b_in"]) + int(og["stages"]) * float(pose["values"].get("Outriggers", 0.0)) / 1000.0
    pad = max(og.get("pad", [0.6, 0.6])) * 2.4
    root = crane.root
    M = np.array(root.matrix_world)
    mat = materials.ensure_material("Crane mat", "paint_satin", "RAL 8001")
    n = 0
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = M @ np.array([sx * float(og["a"]), sy * half_b, 0.0, 1.0])
            x, y = pad / 2, pad / 2
            vs = [(-x, -y, -MAT_H), (x, -y, -MAT_H), (x, y, -MAT_H), (-x, y, -MAT_H),
                  (-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)]
            fs = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
            n += 1
            me = bpy.data.meshes.new(f"Tour crane mat {n}")
            me.from_pydata(vs, [], fs)
            me.update()
            me.materials.append(mat)
            ob = bpy.data.objects.new(f"Tour crane mat {n}", me)
            ob.location = (float(c[0]), float(c[1]), MAT_H)
            ob.rotation_euler = (0.0, 0.0, lifting.heading_of(crane))
            ob[lifting.MAT_TAG] = 1                       # task 0735: on the web 3D page too
            b.scene.collection.objects.link(ob)
    return n


def _yard_crane(b: Build, path: str, at: tuple, heading: float = math.pi):
    """A crane from the library on mats at ``at`` (x, y) on the yard, in its pose 'Set up'."""
    import bpy

    from . import lifting
    c = lifting.place(bpy.context, path, (at[0], at[1], MAT_H), heading)
    lifting.apply_pose(b.scene, c, "Set up")
    _update()
    _crane_mats(b, c)
    return c


def _lifting_points(scene, only: str = ""):
    """Box corners of every part (the camera frames the whole yard); ``only``: the crane, the mats and that
    sub-assembly's parts (a closer picture of the lift)."""
    import numpy as np

    from . import build, logic
    keep = None
    if only:
        root = next(o for o in logic.descendants(build.model_roots(scene)[0]) if o.get(build.PROP_NAME) == only)
        keep = {o.name for o in logic.descendants(root)}
        keep |= {o.name for r in build.model_roots(scene)[1:] for o in logic.descendants(r)}
    pts = []
    for ob in list(build.iter_parts(scene)) + [o for o in scene.objects if o.name.startswith("Tour crane mat")]:
        if keep is not None and ob.name not in keep and not ob.name.startswith("Tour crane mat"):
            continue
        M = np.array(ob.matrix_world)
        for c in ob.bound_box:
            pts.append((M @ np.r_[np.asarray(c, float), 1.0])[:3])
    return np.array(pts)


# ---------------------------------------------------------------------------
# task 0292: Place and Remove
# ---------------------------------------------------------------------------


def _place_setup(scene):
    from . import panels
    try:
        panels.open_to("FRESING_PT_place")
    except Exception:  # noqa: BLE001 - the stop still opens
        pass


# ---------------------------------------------------------------------------
# task 0304: Basics – how the app works, the lessons of the Learn window's first chapter on one crane
# ---------------------------------------------------------------------------

BASICS_LESSONS = ("basics_app", "basics_view", "basics_select", "basics_place", "basics_camera", "basics_animate",
                  "basics_render")


# ----- two of the crane's checks: they read ui.py next to this file (kept here, so their source stays the same) -----

def _check_add_own(scene):
    """Task 0507: + Add my own… and the kept items – reads only (the tour never adds a file to the user's folders): the
    button is beside the 360° photo picker, the kinds Environments and Props have their folders, and every kept or own
    item's asset.json can be read."""
    import bpy

    from ..core import libraries as core
    from . import locations
    for op in ("library_add_own", "library_keep", "library_add_own_kind"):
        _check(hasattr(bpy.ops.fresing, op), f"the button fresing.{op} is missing")
    src = open(os.path.join(os.path.dirname(__file__), "ui.py"), encoding="utf-8").read()
    _check('"fresing.library_add_own"' in src, "+ Add my own is not beside the 360° photo picker")
    n_folders, n_items = 0, 0
    for kind in ("backgrounds", "environments", "props"):
        for p in locations.paths(kind):
            n_folders += 1
            n_items += len(core.kept_items(p))
    _check(locations.folders("environments", include_off=True) and locations.folders("props", include_off=True),
           "the kinds Environments and Props have no folder")
    return f"{n_folders} folders for 360° photos, environments and props; {n_items} kept or own items"


def _check_asset_picker(scene):
    """Task 0508: the Assets window – reads only (the tour adds nothing to the project or the user's folders): every
    tab draws, Fresing's own looks come first on each, the strips under Background & surroundings and Props draw."""
    import bpy

    from . import libraries, ui_asset_picker, ui_material_picker, ui_settings
    st = bpy.context.window_manager.fresing_matpick
    was = st.tab
    counts = {}
    try:
        for tab, kind in (("ENVIRONMENTS", "environment"), ("PHOTOS", "hdri"), ("PROPS", "prop")):
            st.tab = tab
            ui_material_picker.draw_window(ui_settings._Any(), bpy.context)
            items = libraries.items(kind)
            counts[kind] = len(items)
            if kind != "hdri":
                _check(items and items[0].source == "pack", f"the {tab.lower()} tab does not start with Fresing's own")
    finally:
        st.tab = was
    names = [it.code for it in ui_asset_picker.strip_items("environment")]
    _check(names[:3] == ["FACTORY", "SEA", "QUAY"], f"the environment strip starts with {names[:3]}")
    for kind in ("environment", "prop"):            # (the prop strip holds only the last used: empty in a new project)
        ui_asset_picker.draw_strip(ui_settings._Any(), bpy.context, kind)
    src = open(os.path.join(os.path.dirname(__file__), "ui.py"), encoding="utf-8").read()
    _check(src.count("draw_strip(") >= 2, "the picture strips are not in Background & surroundings and Props")
    return (f"{counts['environment']} environments, {counts['hdri']} 360° photos, {counts['prop']} props; "
            f"Fresing first; the strip {', '.join(names[:3])} …")


#: task 0521 (T1, B8 F1 row 4): the stops whose look shows only rendered – Go turns Live preview on for them (and back
#: to solid at the next stop that does not need it, when Go turned it on)
LIVE_STOPS = ("materials", "decals", "cut_look", "marine", "finishes", "served", "vessel", "weather", "weather_step",
              "start_scene", "night", "wx_thunder", "wx_sunrise", "wx_sunset", "wx_mist", "wx_hail", "wx_heat",
              "props", "sea_cable", "vessel_work", "mesh_import", "hall_floor")
#: task 0521 (T2, B8 F1 row 5): the stops whose text says "Go saves …" – Go makes the file (5–40 s)
MAKES_STOPS = ("web3d", "web3d_env", "web3d_light")

# ---------------------------------------------------------------------------
# every machining stop: the block shows what the program does (task 0223)
# ---------------------------------------------------------------------------

#: the sets of a CNC mill or a milling bit: their stops also check the cut (marks on every cut face, every move
#: through the block cut, no program running through a block that nothing cuts)
MILLING_SETS = ("mill", "gantry", "atc", "doublearm", "rotary4", "rotary5", "toolpath", "tools", "marks", "air",
                "coolant", "liquid", "liquid4", "liquid5", "liquid_lab", "operator")


def check_milling(scene) -> str:
    """The milled block shows what the program does: every cut face has tool marks, the cut faces' material draws
    them, every move through the block took material away, and no program runs through a block nothing cuts. Raises
    with the reason; returns a short note."""
    from . import machining
    f, sub = scene.frame_current, scene.frame_subframe
    try:
        a = machining.audit(scene)
    finally:
        if (scene.frame_current, scene.frame_subframe) != (f, sub):
            scene.frame_set(f, subframe=sub)
    bad = machining.audit_problems(a)
    _check(not bad, "; ".join(bad))
    if not a["set_up"]:
        return ""
    return (f"cut {a['cut_mm2']:,.0f} mm², all with tool marks ({a['route']}); every move through the block cut "
            f"({a['points']:,} tip points)")


def _and_milling(check):
    def both(scene):
        note = check(scene)
        more = check_milling(scene)
        return "; ".join(x for x in (note, more) if x)
    both.__name__ = getattr(check, "__name__", "check")
    both.milling = True
    return both

# ---------------------------------------------------------------------------
# building the tour
# ---------------------------------------------------------------------------

def _fresh(models: tuple, out_folder: str, quality: str = "draft"):
    """A new empty project with the models imported (built-in sorting rules, Draft meshes unless the set says so)."""
    import bpy

    from . import prefs as fr_prefs
    from . import workspaces
    bpy.ops.wm.read_homefile(use_empty=True)
    workspaces.use_all(bpy.context.scene)        # a tour project shows what it teaches, whatever the user's default
    p = fr_prefs.get()
    saved = p.default_template if p else ""
    if p:
        p.default_template = ""
    try:
        scene = bpy.context.scene
        scene.fresing.out_folder = ""            # task 0450: no absolute folder in a learning project – the outputs
        #                                          go where locations.output_dir says ("Renders" next to the project)
        from ..importer.runner import is_mesh
        for m in models:
            if is_mesh(m):                  # a mesh model (task 0117)
                res = bpy.ops.fresing.import_mesh(filepath=m)
                if res != {"FINISHED"}:
                    raise RuntimeError(f"the import of {os.path.basename(m)} returned {res}: "
                                       f"{scene.fresing.last_message}")
                continue
            if not m.lower().endswith((".step", ".stp")):
                continue                    # (a house scene: the set's build imports it itself, task 0114)
            res = bpy.ops.fresing.import_step(filepath=m, quality=quality)
            if res != {"FINISHED"}:
                raise RuntimeError(f"the import of {os.path.basename(m)} returned {res}: "
                                   f"{scene.fresing.last_message}")
    finally:
        if p:
            p.default_template = saved
    return bpy.context.scene


def write_progress(folder: str, **data) -> None:
    from ..pccheck import core
    data.setdefault("pid", os.getpid())
    try:
        core.write_text(progress_path(folder), json.dumps(data))
    except OSError:
        pass


def read_progress(folder: str) -> dict:
    try:
        with open(progress_path(folder), encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def build_all(folder: str, version: str = "", only: tuple = (), progress=None) -> dict:
    """Build every set's project into ``folder`` (the hub last, so it is the file left open). Returns
    {"hub": path, "files": {set id: path}, "seconds": {set id: s}, "errors": {set id: text}}."""
    import bpy

    from .. import __version__
    version = version or __version__
    os.makedirs(files_dir(folder, version), exist_ok=True)
    order = [k for k in SETS if k != HUB_SET] + [HUB_SET]
    if only:
        order = [k for k in order if k in only]
    out = {"hub": hub_path(folder, version), "files": {}, "seconds": {}, "errors": {}}
    renders = os.path.join(folder, "Renders")
    for i, set_id in enumerate(order):
        ts = SETS[set_id]
        if progress:
            progress(i, len(order), ts.title)
        t0 = time.time()
        try:
            scene = _fresh(ts.models, renders, ts.quality)
            ts.build(Build(scene, folder, version))
            scene = bpy.context.scene
            scene[TAG] = set_id
            scene[TAG_VERSION] = version
            scene.frame_set(scene.frame_start)
            path = set_path(folder, version, set_id)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            bpy.ops.wm.save_as_mainfile(filepath=path, check_existing=False)
            out["files"][set_id] = path
        except Exception as exc:  # noqa: BLE001 - one set that fails leaves the others
            import traceback
            out["errors"][set_id] = f"{type(exc).__name__}: {exc}"
            print(f"Fresing Render test tour: '{ts.title}' failed: {exc}\n{traceback.format_exc()}", flush=True)
        out["seconds"][set_id] = round(time.time() - t0, 1)
    if progress:
        progress(len(order), len(order), "")
    return out


def ready_path(folder: str, version: str) -> str:
    """The project to open of a made tour: the hub, or – a tour of only the new and changed models (task 0199) – the
    first set that was made. '' when nothing is made."""
    hub = hub_path(folder, version)
    if os.path.isfile(hub):
        return hub
    for set_id in SETS:
        path = set_path(folder, version, set_id)
        if os.path.isfile(path):
            return path
    return ""


def made_sets(folder: str, version: str) -> list:
    """The ids of the sets whose project is there."""
    return [k for k in SETS if os.path.isfile(set_path(folder, version, k))]


def build_main(folder: str = "", only: tuple = ()) -> int:
    """Entry point of the background Blender ``launcher.py -- tourbuild [folder] [only=a,b]``: builds, writes
    progress. ``only``: the sets to make (What's new: the new and changed test models), () = all."""
    from .. import __version__
    folder = folder or default_folder()
    only = tuple(k for k in only if k in SETS)
    os.makedirs(folder, exist_ok=True)
    t0 = time.time()

    def progress(i, n, title):
        write_progress(folder, done=i, total=n, step=title, version=__version__, finished=False)
        print(f"[{i + 1}/{n}] {title} …" if title else "done", flush=True)

    out = build_all(folder, __version__, only=only, progress=progress)
    n = len(only) if only else len(SETS)
    write_progress(folder, done=n, total=n, version=__version__, finished=True,
                   hub=out["hub"] if HUB_SET in out["files"] else ready_path(folder, __version__),
                   errors=out["errors"], seconds=round(time.time() - t0, 1), only=list(only))
    print(f"Test tour built in {time.time() - t0:.0f} s: {out['hub']}", flush=True)
    for k, v in out["errors"].items():
        print(f"FAILED {k}: {v}", flush=True)
    return 0 if not out["errors"] else 1


# ---------------------------------------------------------------------------
# Go: set a stop up
# ---------------------------------------------------------------------------

def frame_for(scene, st: Stop) -> int:
    """The frame a stop shows: ``at`` along the animation (negative: the stop's own time, see _hand_time)."""
    if st.at < 0 and st.id in OWN_TIME:
        a = scene.fresing.animations.get(st.animation)
        fps = int(a.fps) if a else 25
        return int(1 + OWN_TIME[st.id](scene) * fps)
    return int(round(scene.frame_start + (scene.frame_end - scene.frame_start) * max(0.0, min(1.0, st.at))))


def panel_of(st: Stop) -> str:
    """The side-panel panel a stop's function lives in (from the function list), or ''."""
    from ..core import functions
    for f in functions.FUNCTIONS.values():
        if st.id in f.tour and f.panel.startswith("FRESING_PT_"):
            return f.panel
    return ""


def open_panel_of(st: Stop) -> str:
    """Open the stop's panel in the side panel and fold the other sections (the user need not look for it)."""
    from . import panels
    name = panel_of(st)
    if name not in panels.PARENT:
        return ""
    sec = panels.section_of(name)
    if sec:
        panels.only(sec)
    panels.open_to(name)
    return name


def apply(st: Stop, scene=None) -> list[str]:
    """Set the open tour project up for a stop: its saved scene, its animation built and at its frame, its parts
    selected. Returns warnings. Works in the background too (the automatic run)."""
    import bpy

    from . import animation, blender_switch, machining, states
    scene = scene or bpy.context.scene
    s = scene.fresing
    warnings: list[str] = []
    show_tour_hidden(scene)               # task 0773: what the last stop hid shows again (before its saved scene)
    blender_switch.put_back()             # task 0647: the Blender switch stop's pill only on its own stop
    if st.animation:
        a = s.animations.get(st.animation)
        if a is None:
            return [f"the animation '{st.animation}' is missing"]
        s.animations_index = list(s.animations).index(a)
        if s.anim_baked != a.name:
            states.remember_seen(scene)         # (what the set's last stop left is no change of the user's: no note of it)
            r = animation.bake(scene, a)
            from . import cable_run, paths_sea      # (task 0531: the moving model's 0.5 m sheave under its cable's
            warnings += cable_run.without_the_turn(  # 10 x Ø MBR – the stop sea_bends shows it; 0879b: the turn on the spot)
                scene, paths_sea.without_default_mbr(r["warnings"]))
        scene.frame_set(frame_for(scene, st))
    else:
        shot = shot_name(st)
        if s.shots.get(shot) is None:
            return [f"the saved scene '{shot}' is missing"]
        warnings += states.apply_shot(scene, shot)
        _restore_camera(scene, shot)
        scene.frame_set(scene.frame_start)
    if len(s.callouts):
        s.callouts_on = False             # labels only on their own stop (they show in every render)
    try:                                  # task 0062: Go opens the stop's own panel and folds the other sections
        open_panel_of(st)
    except Exception as exc:  # noqa: BLE001 - the stop still opens
        warnings.append(f"side panel: {exc}")
    if st.setup is not None:
        st.setup(scene)
    warnings += show_only_models(scene, st)   # task 0773: only the stop's own model(s) in the view
    if machining.is_active(scene):
        try:
            machining.update_if_needed(scene)
        except Exception as exc:  # noqa: BLE001 - the stop still opens
            warnings.append(f"milling: {exc}")
    if st.select:
        vl = bpy.context.view_layer
        for o in list(vl.objects.selected):
            o.select_set(False)
        first = None
        for name in st.select:
            try:
                ob = _ob(scene, name)
            except RuntimeError:
                continue
            ob.select_set(True)
            first = first or ob
        if first is not None:
            vl.objects.active = first
    try:
        bpy.context.view_layer.update()
    except Exception:  # noqa: BLE001
        pass
    return warnings


GO_LIVE = {"on": False}           # task 0521 (T1): Live preview is on because Go turned it on (not the user)


def live_now(was_rendered: bool, live: bool, go_on: bool) -> tuple:
    """Task 0521 (T1): (rendered, Go's own) for a stop: Go turns Live preview on where the look needs it and back to
    solid at the next stop that does not – but only when Go turned it on; the user's own Live preview stays."""
    if live:
        return True, go_on or not was_rendered
    if was_rendered and go_on:
        return False, False
    return was_rendered, False


def go_make(st: Stop, scene) -> str:
    """Task 0521 (T2): Go makes the stop's file (the web 3D stops: 5–40 s). Returns where it went, in words."""
    if not st.makes or st.check is None:
        return ""
    note = st.check(scene)
    from . import web3d
    w = web3d.settings(scene)
    where = os.path.basename(w.last_path) if w.last_path else ""
    return f"Saved {where} in the Learning hub's folder" + (f" – {note}" if not where and note else "")


def _user_live() -> bool:
    """The user's own Live preview choice (the button remembers it; a hub project opens with it): Go never turns it
    off."""
    try:
        from . import prefs
        p = prefs.get()
        return bool(p is not None and p.live_preview)
    except Exception:  # noqa: BLE001
        return False


def show_in_ui(context, st: Stop) -> None:
    """In the app: the 3D view looks through the camera, the side panel shows the Fresing tab, play if asked;
    Live preview on for a stop whose look needs it (task 0521)."""
    import bpy
    screen = getattr(context, "screen", None) or (context.window.screen if context.window else None)
    if screen is None:
        return
    first = True
    for area in screen.areas:
        if area.type != "VIEW_3D":
            continue
        space = area.spaces.active
        if first:                                        # task 0773: the view's own eye on the stop's model too
            try:
                region = next((r for r in area.regions if r.type == "WINDOW"), None)
                with context.temp_override(area=area, region=region):
                    frame_models(bpy.context, st)
            except Exception as exc:  # noqa: BLE001 - the camera view still shows it
                print("Fresing Render (Learning hub): the view was not framed:", exc)
        if first:                                        # the main view only (a set-up window has its own)
            first = False
            was = space.shading.type == "RENDERED"
            want, mine = live_now(was, st.live, GO_LIVE["on"] and not _user_live())
            if want != was:
                try:
                    from . import ui_header
                    ui_header.apply_preview(context.scene, space, want)
                except Exception as exc:  # noqa: BLE001 - the stop still shows, solid
                    print("Fresing Render (Learning hub): Live preview not switched:", exc)
                    mine = False
            GO_LIVE["on"] = mine
        if not space.show_region_ui:
            from .areas import set_regions
            set_regions(area, show_region_ui=True)
        r3d = space.region_3d
        if r3d is not None and context.scene.camera is not None:
            r3d.view_perspective = "CAMERA"
        for region in area.regions:
            if region.type == "UI":
                try:
                    region.active_panel_category = "Fresing"
                except (AttributeError, TypeError):
                    pass
        area.tag_redraw()
    if st.play:
        try:
            with context.temp_override(screen=screen):
                if not context.screen.is_animation_playing:
                    bpy.ops.screen.animation_play()
        except Exception:  # noqa: BLE001 - playing is a nicety
            pass
    elif screen.is_animation_playing:
        try:
            bpy.ops.screen.animation_cancel(restore_frame=False)
        except Exception:  # noqa: BLE001
            pass


def open_set(folder: str, version: str, set_id: str) -> bool:
    """Open the project of a set (if it is not the open one). True when another file was opened."""
    import bpy
    path = set_path(folder, version, set_id)
    if bpy.data.filepath and os.path.normcase(os.path.abspath(bpy.data.filepath)) == os.path.normcase(path):
        return False
    if not os.path.isfile(path):
        raise RuntimeError(f"the Learning hub project '{os.path.basename(path)}' is missing: make it again "
                           "(Help > Test the app – OK / Problem…)")
    bpy.ops.wm.open_mainfile(filepath=path)
    return True


# ---------------------------------------------------------------------------
# the sets and their stops: one file each in tour_sets/ (task 0585d3)
# ---------------------------------------------------------------------------

def _load_sets() -> None:
    """Read every set file (``tour_sets/<set>.py``: its ``@tour_set`` build and its ``stop(...)`` calls), put the sets
    and the stops in their ``order=`` (a stop without one comes last, in file-name order) and number the stops; then
    the stops' Go flags and the milling sets' extra check. What a set file defines is also ``tour.<name>``."""
    from . import tour_sets
    tour_sets.load(globals())
    STOPS.sort(key=lambda s: (s.order is None, s.order or 0.0))
    for n, st in enumerate(STOPS, 1):
        st.number = n
    sets = sorted(SETS.items(), key=lambda kv: (kv[1].order is None, kv[1].order or 0.0))
    SETS.clear()
    SETS.update(sets)
    for i in LIVE_STOPS:
        find(i).live = True
    for i in MAKES_STOPS:
        find(i).makes = True
    for st in STOPS:
        if st.set in MILLING_SETS and st.check is not None and not getattr(st.check, "milling", False):
            st.check = _and_milling(st.check)


_load_sets()
REGISTERED_SETS = tuple(SETS)  # available to the assets reader only once the whole tour is loaded
