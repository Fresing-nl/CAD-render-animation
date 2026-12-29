"""File > Model for 3D printing… (task 0871): what of the scene goes to ``core/print_model.py`` and back.

* ``Reading`` = a quick look before anything is made: the machine's size, what gets thicker or falls away at a scale, which
  joints are too small (kept until the window's Look again).
* ``collect`` = the job: every shown part's mesh once and its place, the printed **body** it belongs to (the innermost
  joint above it that moves in the print), the joints with their limits counted from the pose shown.
* ``Task`` = the work itself in a program of its own (``core/print_model.main``), so the app stays free and Cancel is a kill.

What moves in the print: every joint with parts of its own that is ticked. One that follows another, a motor and the
joints of a mechanism or a way cover are not ticked by themselves: in a print nothing couples them. A cylinder, hose or
cable between two bodies that move against each other is left out – it could not follow – and named."""

from __future__ import annotations

import hashlib
import json
import math
import os
import queue
import shutil
import subprocess
import sys
import tempfile
import threading

import bpy
import numpy as np
from mathutils import Vector

from ..core import print_model as core
from ..core import print_set
from ..core.words import plural
from . import build, joints


# ---- the joints ----------------------------------------------------------------------------------------------------

def _held(scene) -> dict:
    """Motion empties of joints that belong to a mechanism or a way cover -> its name."""
    s = scene.fresing
    out = {}
    for m in s.mechanisms:
        if m.joint_motion is not None:
            out[m.joint_motion.name] = f"mechanism {m.name}"
    for c in s.waycovers:
        for sec in c.sections:
            j = s.joints.get(getattr(sec, "joint", "") or "")
            if j is not None and j.motion is not None:
                out[j.motion.name] = f"way cover {c.name}"
    return out


def moves_by_itself(j) -> bool:
    """What the tick says before the user touches it."""
    if j.motion is None or j.follows or joints.is_motor(j) or not len(j.members):
        return False
    return j.motion.name not in _held(j.id_data)


def rows(scene) -> list:
    """The joints the window lists: those that move something."""
    return [j for j in scene.fresing.joints if j.motion is not None and len(j.members)]


def ticked(scene) -> list:
    return [j for j in rows(scene) if j.print_moves]


def range_of(j) -> tuple:
    """(lo, hi) counted from the pose shown, rad or m; (None, None) without limits."""
    if not j.use_limits or joints.is_motor(j):
        return None, None
    v = joints.get_value(j)
    lo, hi = joints.limits(j)
    return min(lo - v, 0.0), max(hi - v, 0.0)


class Bodies:
    """Which printed body an object belongs to: 0 = the machine itself, n = the n-th ticked joint's moving side."""

    def __init__(self, scene):
        self.joints = ticked(scene)
        self.of = {j.motion.name: n for n, j in enumerate(self.joints, 1)}
        self._put: dict = {}
        self._kept: dict = {}

    def body(self, ob) -> int:
        way = []
        b = 0
        while ob is not None:
            if ob.name in self._put or ob.name in self._kept:
                b = self._put.get(ob.name, self._kept.get(ob.name, 0))
                break
            way.append(ob.name)
            n = self.of.get(ob.name)
            if n is not None:
                b = n
                break
            ob = ob.parent
        for n in way:
            self._kept[n] = b
        return b

    def put(self, ob, b: int) -> None:
        """This part (or sub-assembly with all its parts) goes with body ``b``, whatever stands above it."""
        self._put[ob.name] = b
        self._kept.clear()                                       # (what is under it was perhaps asked before)

    def parent(self, j) -> int:
        return self.body(j.frame.parent if j.frame is not None else j.motion.parent)


def left_out(scene, bodies: Bodies) -> dict:
    """{object name: why} – what hangs between two bodies that move against each other. A hose or cable with all its ends on
    ONE body is printed with that body, wherever it stands in the structure. An object here may be a sub-assembly: ask
    ``left_with`` for a part."""
    s = scene.fresing
    out: dict = {}

    def between(on, obs, why, along=True):
        on = {bodies.body(o) for o in on if o is not None}
        for ob in obs:
            if ob is None or not on:
                continue
            if len(on) > 1:
                out[ob.name] = why
            elif along:
                bodies.put(ob, next(iter(on)))

    def ends(what, name, a, b, obs, along=True):
        if a is not None and b is not None:
            between((a, b), obs, f"{what} {name} joins two parts that move: left out, the joint itself holds them", along)
    for c in s.cylinders:
        ends("cylinder", c.name, c.frame, c.pin, [r.obj for coll in (c.barrel, c.rod, c.stages) for r in coll],
             False)                                             # (its rod may have a ticked joint of its own)
    for f in s.flex:
        ends("the chain" if f.kind == "CHAIN" else "the hose", f.name, f.a_part, f.b_part, [f.part, *[r.obj for r in f.links]])
    for c in s.cables:
        # the wheels it runs over, what its two ends go with (task 0935: a guide, a boom), and the things that ride on it
        on = [k.carrier or k.part for k in c.contacts] + [c.a_part, c.b_part]
        between(on, [c.part], f"the cable {c.name} runs over parts that move: left out (use a thread)")
        between(on, [p.part for r in c.riders for p in r.parts], f"it rides on the cable {c.name}, which is left out")
    return out


def left_with(ob, left: dict, bodies: Bodies):
    """The object of ``left`` this part goes with: itself, or the nearest one it hangs under (a tube drawn as an assembly;
    task 0953). What a ticked joint moves is a body of its own and stays. None = it is printed."""
    while ob is not None:
        if ob.name in left:
            return ob
        if ob.name in bodies.of:
            return None
        ob = ob.parent
    return None


class Seen:
    """Which joints have something shown to move (task 0953): a hidden machine is no part of the print."""

    def __init__(self, obs):
        self.above: set = set()
        for ob in obs:
            while ob is not None and ob.name not in self.above:
                self.above.add(ob.name)
                ob = ob.parent

    def moves(self, j) -> bool:
        return j.motion is not None and j.motion.name in self.above

    def bodies(self, bodies: Bodies, rows_: list) -> set:
        """The numbers of the ticked joints that go in the print: something shown under them, or a cable that goes with them."""
        out = {n for n, j in enumerate(bodies.joints, 1) if self.moves(j)}
        todo = list(out | {r["body"] for r in rows_ if r["body"]})
        while todo:
            n = todo.pop()
            out.add(n)
            up = bodies.parent(bodies.joints[n - 1])
            if up and up not in out:
                todo.append(up)
        return out


# ---- the parts -----------------------------------------------------------------------------------------------------

def shown(context) -> list:
    from . import ops_export_mesh
    return ops_export_mesh.objects(context, "MODEL")


def why_not(context) -> str:
    from . import ops_export_mesh
    return ops_export_mesh.why_not(context, "MODEL").replace("The export waits", "The model waits")


class Meshes:
    """Every shape once: (points, triangles) in the part's own metres, and the look most of its faces have."""

    def __init__(self, context):
        self.dg = context.evaluated_depsgraph_get()
        self.data: list = []
        self._at: dict = {}
        self.slot: list = []

    def add(self, ob) -> int:
        from .ops_export_mesh import _changed_by_modifiers
        mods = _changed_by_modifiers(ob)
        key = None if mods else ob.data.name
        if key is not None and key in self._at:
            return self._at[key]
        obe = ob.evaluated_get(self.dg)
        me = obe.to_mesh() if mods else ob.data
        try:
            me.calc_loop_triangles()
            n, m = len(me.vertices), len(me.loop_triangles)
            co, tri = np.empty(n * 3, np.float32), np.empty(m * 3, np.int32)
            mi = np.zeros(m, np.int32)
            me.vertices.foreach_get("co", co)
            me.loop_triangles.foreach_get("vertices", tri)
            if len(ob.material_slots) > 1:
                me.loop_triangles.foreach_get("material_index", mi)
        finally:
            if mods:
                obe.to_mesh_clear()
        self.data.append((co.reshape(-1, 3).astype(float), tri.reshape(-1, 3).astype(np.int64)))
        self.slot.append(int(np.bincount(mi).argmax()) if m else 0)
        if key is not None:
            self._at[key] = len(self.data) - 1
        return len(self.data) - 1


def _path(ob) -> list:
    """The sub-assemblies above a part up to the joint's moving side or the model's top, outermost first."""
    out = []
    p = ob.parent
    while p is not None and p.get(build.PROP_KIND) not in build.JOINT_KINDS and not p.get(build.PROP_ROOT):
        out.append(str(p.get(build.PROP_NAME, p.name)))
        p = p.parent
    return out[::-1]


def parts(context, meshes: Meshes, bodies: Bodies, left: dict) -> tuple:
    """(rows for the job, [[name, why]] left out, ``Seen``)."""
    from .ops_export_mesh import look_numbers
    from .sequence import is_fastener
    out, gone = [], {}
    bolts: dict = {}
    obs = shown(context)
    for ob in obs:
        name = str(ob.get(build.PROP_NAME, ob.name))
        of = left_with(ob, left, bodies)
        if of is not None:                                       # an assembly gets one line, with how many parts it has
            key = (str(of.get(build.PROP_NAME, of.name)), left[of.name], of is not ob)
            gone[key] = gone.get(key, 0) + 1
            continue
        i = meshes.add(ob)
        if name not in bolts:
            bolts[name] = is_fastener(ob)
        slots = ob.material_slots
        mat = slots[min(meshes.slot[i], len(slots) - 1)].material if len(slots) else None
        out.append({"name": name, "mesh": i, "at": np.array(ob.evaluated_get(meshes.dg).matrix_world, float),
                    "group": str(ob.get(build.PROP_GROUP) or (mat.name if mat is not None else "Model")),
                    "path": _path(ob), "colour": [round(float(c), 5) for c in look_numbers(mat)[0][:3]],
                    "bolt": bolts[name], "body": bodies.body(ob)})
    return out, [[n, (f"{plural(k, 'part')}, " if inside else f"{k} × " if k > 1 else "") + why]
                 for (n, why, inside), k in gone.items()], Seen(obs)


def ratio(s, longest: float) -> float:
    """The scale the choices ask for; ``longest`` = the machine's longest side (m)."""
    if s.size_by == "LENGTH":
        return max(1.0, longest * 1000.0 / max(s.length, 1.0))
    return float(s.scale_own) if s.scale_pick == "OWN" else float(s.scale_pick)


def title(scene) -> str:
    from . import locations
    return scene.fresing.printing.title.strip() or locations.project_name(scene) or "Model"


def settings(scene, longest: float) -> dict:
    s = scene.fresing.printing
    out = {"ratio": round(ratio(s, longest), 2), "printer": s.printer, "small": s.small, "how": s.how, "pin": s.pin,
           "name": title(scene), "base": s.base, "letters": s.letters, "ground": s.ground, "trench": s.trench,
           "strip": s.strip, "infill": s.infill, "inside": s.inside}
    if s.own_gap:
        out["gap"] = round(s.gap, 3)
    if s.printer == "OWN":
        out |= {"space": [float(v) for v in s.space], "wall": round(s.wall, 3), "hole": round(1.25 * s.wall, 3),
                "keep_off": [], "kind": "FILAMENT" if s.wall > 0.45 else "RESIN", "printer_name": "Own printer"}
    return out


def joint_rows(scene, bodies: Bodies, wanted: set) -> list:
    """The joints for the job; ``wanted`` = the ones that move something shown (``Seen.bodies``)."""
    out = []
    for n, j in enumerate(bodies.joints, 1):
        if n not in wanted:
            continue
        o, d = joints.axis_world(j)
        lo, hi = range_of(j)
        style = j.print_style
        if style == "AUTO" and j.kind == "SLIDE" and j.role == "hoist":
            style = "THREAD"
        out.append({"name": j.name, "kind": "TURN" if j.kind == "ROTATE" else "SLIDE", "origin": list(o), "axis": list(d),
                    "parent": bodies.parent(j), "child": n, "lo": lo, "hi": hi, "style": style})
    return out


# ---- letters and logo ----------------------------------------------------------------------------------------------

def letters(text: str) -> tuple:
    """One line of text as flat triangles, letters about 1 high (Blender's own font)."""
    cu = bpy.data.curves.new("FR print letters", "FONT")
    ob = None
    try:
        cu.body = text
        cu.fill_mode = "FRONT"
        cu.resolution_u = 4
        ob = bpy.data.objects.new("FR print letters", cu)
        me = ob.to_mesh()
        me.calc_loop_triangles()
        co, tri = np.empty(len(me.vertices) * 3, np.float32), np.empty(len(me.loop_triangles) * 3, np.int32)
        me.vertices.foreach_get("co", co)
        me.loop_triangles.foreach_get("vertices", tri)
        ob.to_mesh_clear()
        return co.reshape(-1, 3).astype(float), tri.reshape(-1, 3).astype(np.int64)
    finally:
        if ob is not None:
            bpy.data.objects.remove(ob)
        bpy.data.curves.remove(cu)


def logo_mask(path: str):
    """A picture as rows of True / False, top first: what is not see-through, or what is dark when nothing is."""
    img = bpy.data.images.load(bpy.path.abspath(path), check_existing=False)
    try:
        w, h = img.size
        if not w or not h:
            raise RuntimeError("the logo's picture could not be read")
        px = np.empty(w * h * 4, np.float32)
        img.pixels.foreach_get(px)
    finally:
        bpy.data.images.remove(img)
    px = px.reshape(h, w, 4)[::-1]
    a = px[:, :, 3]
    if a.min() < 0.5:
        return a >= 0.5
    grey = px[:, :, :3].mean(2)
    m = grey < 0.5
    return m if m.any() and not m.all() else grey < (grey.min() + grey.max()) / 2


# ---- the look before -----------------------------------------------------------------------------------------------

class Reading:
    """What the window says before anything is made."""

    def __init__(self, context):
        scene = context.scene
        me = Meshes(context)
        bodies = Bodies(scene)
        left = left_out(scene, bodies)
        rows_, self.left, seen = parts(context, me, bodies, left)
        wanted = seen.bodies(bodies, rows_)
        self.up = {j.name: (n, bodies.parent(j)) for n, j in enumerate(bodies.joints, 1)      # names: a joint kept is a crash
                   if n in wanted}
        self.count = len(rows_)
        self.box = [np.ptp(V, axis=0) if len(V) else np.zeros(3) for V, _t in me.data]
        self.thick = [core.mean_thickness(V, T) for V, T in me.data]
        lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
        self.kinds: dict = {}                                  # name -> (thinnest m, smallest box m, bolt, how many)
        body: dict = {}
        for r in rows_:
            V = me.data[r["mesh"]][0]
            if not len(V):
                continue
            a, b = V.min(0), V.max(0)
            c = np.array([[x, y, z] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
            c = c @ r["at"][:3, :3].T + r["at"][:3, 3]
            lo, hi = np.minimum(lo, c.min(0)), np.maximum(hi, c.max(0))
            body.setdefault(r["body"], []).append(c)
            f = float(np.cbrt(abs(np.linalg.det(r["at"][:3, :3]))))
            t, s = self.thick[r["mesh"]] * f, np.sort(self.box[r["mesh"]] * f)
            old = self.kinds.get(r["name"])
            if old is None or t < old[0]:
                self.kinds[r["name"]] = (t, s, r["bolt"], (old[3] if old else 0) + 1)
            else:
                self.kinds[r["name"]] = (*old[:3], old[3] + 1)
        self.size = hi - lo if self.count else np.zeros(3)
        self.sides: dict = {}                                  # body -> its box in each joint's frame is worked out below
        for b, cs in body.items():
            self.sides[b] = np.concatenate(cs)

    @property
    def longest(self) -> float:
        return float(max(self.size)) if self.count else 1.0

    def thin(self, scale: float, wall: float, small: float) -> list:
        """[(name, mm on the print)] of what is made thicker."""
        k = 1000.0 / scale
        return sorted(((n, t * k) for n, (t, s, bolt, _c) in self.kinds.items()
                       if 0 < t * k < wall and not self._gone(s, bolt, k, wall, small)), key=lambda e: e[1])

    @staticmethod
    def _gone(s, bolt, k, wall, small) -> bool:
        return s[1] * k < small if bolt else s[2] * k < max(small, wall)

    def gone(self, scale: float, wall: float, small: float) -> list:
        k = 1000.0 / scale
        return [(n, c) for n, (_t, s, bolt, c) in self.kinds.items() if self._gone(s, bolt, k, wall, small)]

    def joint_factor(self, j, scale: float, eye: float) -> float:
        """> 1: the joint is too small for its eye at this scale, by this factor (its smaller side's box)."""
        if j.name not in self.up or j.kind == "SLIDE":
            return 0.0
        M = np.array(j.frame.matrix_world, float)[:3, :3]
        out = 0.0
        for b in self.up[j.name]:
            if b in self.sides:
                q = self.sides[b] @ M
                s = np.sort(np.ptp(q, axis=0)) * 1000.0 / scale
                out = max(out, 0.62 * eye / max(s[1], 1e-6), 1.6 * eye / max(s[2], 1e-6))
        return out


def eye_needed(st: dict) -> float:
    """The smallest eye (mm) a joint gets with these choices."""
    from ..core import print_joints as pj
    f = core.settings(st)
    sz = pj.Sizes(gap=f["gap"], pin=f["pin"], eye=1.4 if f["kind"] == "FILAMENT" else 1.2)
    return sz.d + 2 * sz.gap + 2 * sz.eye


# ---- the job -------------------------------------------------------------------------------------------------------

def collect(context) -> tuple:
    """(job, meshes) for ``core/print_model.work``."""
    from . import logic
    scene = context.scene
    with logic.awake(scene):
        me = Meshes(context)
        bodies = Bodies(scene)
        rows_, left, seen = parts(context, me, bodies, left_out(scene, bodies))
        js = joint_rows(scene, bodies, seen.bodies(bodies, rows_))
    if not rows_:
        raise ValueError("nothing is shown: show the parts first")
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for r in rows_:
        V = me.data[r["mesh"]][0]
        if len(V):
            W = V @ r["at"][:3, :3].T + r["at"][:3, 3]
            lo, hi = np.minimum(lo, W.min(0)), np.maximum(hi, W.max(0))
    st = settings(scene, float((hi - lo).max()))
    s = scene.fresing.printing
    job = {"parts": rows_, "joints": js, "settings": st, "left": left}
    held = _held(scene)
    for j in rows(scene):
        if not j.print_moves and j.motion.name in held and seen.moves(j):
            job["left"].append([j.name, f"part of the {held[j.motion.name]}, printed in the pose shown"])
    if s.base:
        job["texts"] = [letters(st["name"]), letters(f"1 : {st['ratio']:g}")]
        if s.logo.strip():
            try:
                job["logo"] = logo_mask(s.logo).astype(int)
            except RuntimeError:
                job["left"].append(["Logo", "its picture could not be read"])
    return job, me.data


def folder(scene) -> str:
    """Where the files go: "<name> for 3D printing" in the chosen folder (``print_set.target``: or the next free one)."""
    from ..core.export_mesh import safe_name
    from . import render
    s = scene.fresing.printing
    root = bpy.path.abspath(s.folder.strip()) if s.folder.strip() else render.default_output_dir(scene)
    return os.path.join(root, safe_name(f"{title(scene)} for 3D printing"))


def marks(create: bool = False) -> list:
    """What this project's sets are known by in their folder (task 0935): its file, and the key it had until it was saved."""
    from ..core import queue_store as qs
    from . import queue
    keys = [queue.project_ident(create)]
    if bpy.data.filepath and queue._IDENT["uid"]:
        keys.append(f"{qs.UNSAVED}{queue._IDENT['uid']}>")
    return [hashlib.sha1(os.path.normcase(k).encode("utf-8", "replace")).hexdigest()[:12] for k in keys]


class Task:
    """The making in a program of its own. ``poll()`` until ``done``; then ``result`` (the listing) or ``error``."""

    new = ""                                                    # the set in the making, beside the last one (core/print_set)
    where = ""                                                  # one line: which set is where

    def __init__(self, job: dict, meshes: list, out: str):
        self.out, self.marks = out, marks(True)
        self.new = print_set.fresh(out)
        try:
            self._begin("fresing_print_")
            core.save_job(self.tmp, {**job, "project": self.marks[0]}, meshes)
            self._start([core.__file__, self.tmp, self.new])
        except BaseException:
            print_set.drop(self.new)
            raise

    def _begin(self, prefix: str) -> None:
        self.tmp = tempfile.mkdtemp(prefix=prefix)
        self.share, self.text = 0.0, "Starting"
        self.result: dict | None = None
        self.error = ""
        self.done = False
        self._lines: "queue.Queue[dict]" = queue.Queue()
        self._log: list = []

    def _start(self, args: list) -> None:
        """The program ``args`` with Blender's Python (task 0859i: also the STEP file of library parts)."""
        from ..importer.runner import python_executable
        env = dict(os.environ)
        for var in ("PYTHONHOME", "PYTHONSTARTUP", "PYTHONUSERBASE"):
            env.pop(var, None)
        env["PYTHONPATH"] = os.pathsep.join(p for p in sys.path if p and os.path.isdir(p))
        env["PYTHONUNBUFFERED"] = "1"
        env["PYTHONIOENCODING"] = "utf-8"
        flags = 0x08000000 if os.name == "nt" else 0            # CREATE_NO_WINDOW
        self.proc = subprocess.Popen([python_executable(), *args], stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace", env=env,
                                     creationflags=flags)
        self._threads = [threading.Thread(target=self._read, daemon=True), threading.Thread(target=self._read_log, daemon=True)]
        for t in self._threads:
            t.start()

    def _read(self) -> None:
        for line in self.proc.stdout:
            if line.startswith("{"):
                try:
                    self._lines.put(json.loads(line))
                except ValueError:
                    pass

    def _read_log(self) -> None:
        for line in self.proc.stderr:
            self._log.append(line.rstrip())
            del self._log[:-40]

    def _drain(self) -> None:
        while True:
            try:
                d = self._lines.get_nowait()
            except queue.Empty:
                return
            if "share" in d:
                self.share, self.text = float(d["share"]), d.get("text") or self.text
            self.result = d.get("done", self.result)
            self.error = d.get("error", self.error)

    def poll(self) -> bool:
        if self.done:
            return True
        self._drain()
        if self.proc.poll() is None:
            return False
        for t in self._threads:
            t.join(timeout=2.0)
        self._drain()
        if self.result is None and not self.error:
            print(f"Fresing Render, {type(self).__name__}:", *self._log[-12:], sep="\n  ")
            self.error = f"it stopped (code {self.proc.returncode})" + (f": {self._log[-1]}" if self._log else "")
        self._end()
        return True

    def cancel(self) -> None:
        if self.proc.poll() is None:
            self.proc.kill()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass
        self.result = None                                      # (it may have said "done" a moment ago: stopped is stopped)
        self._end()

    def _end(self) -> None:
        if self.new and not self.done:
            self._place()
        self.done = True
        shutil.rmtree(self.tmp, ignore_errors=True)


    def _place(self) -> None:
        """The program is gone: its whole set changes places with the last one, or it is thrown away."""
        if self.result is not None and not self.error:
            try:
                self.out, self.where = print_set.put(self.new, self.out, self.marks, not self.result["wrong"])
                return
            except (OSError, ValueError) as e:
                from ..core.picture_file import words
                self.result, self.error = None, f"its files could not be put in their folder ({words(e)})"
        print_set.drop(self.new)
        if print_set.target(self.out, self.marks)[1] is not None:
            self.where = "The last one is as it was"


def summary(got: dict) -> str:
    """One line for the panel."""
    works = [j for j in got["joints"] if j["least"] is None or j["least"] > 0]
    out = f"Model for 3D printing: {plural(len(got['pieces']), 'piece')} on {plural(got['beds'], 'bed')}"
    if got["joints"]:
        out += f", {plural(len(works), 'joint')} that move{'s' if len(works) == 1 else ''}"
    return out + (f"; {plural(len(got['wrong']), 'file')} did not pass the check" if got["wrong"] else "")


__all__ = ["Bodies", "Meshes", "Reading", "Task", "collect", "eye_needed", "folder", "joint_rows", "left_out", "letters",
           "logo_mask", "marks", "moves_by_itself", "ratio", "rows", "set_up_test_model", "settings", "summary", "ticked", "title",
           "why_not"]


# ---- the invented machine (tour, PC check, tests): tools/make_test_print.py --------------------------------------

TEST_JOINTS = (                                    # name, kind, what it moves, a point on the axis (mm), the axis, range
    *((f"Track set {n}", "ROTATE", f"TRACK SET {n}.ASM", (x, y, 2650.0), (0.0, 1.0, 0.0), -9.0, 9.0)
      for n, (x, y) in enumerate(((-6500.0, -3600.0), (6500.0, -3600.0), (-6500.0, 3600.0), (6500.0, 3600.0)), 1)),
    ("Crane slew", "ROTATE", "SLEW COLUMN.ASM", (-1500.0, 0.0, 5600.0), (0.0, 0.0, 1.0), -150.0, 150.0),
    ("Crane boom", "ROTATE", "MAIN BOOM.ASM", (-1500.0, 0.0, 8000.0), (0.0, 1.0, 0.0), 0.0, 65.0),
    ("Crane knuckle", "ROTATE", "KNUCKLE BOOM.ASM", (-8500.0, 0.0, 8000.0), (0.0, 1.0, 0.0), -80.0, 10.0),
    ("Hook", "SLIDE", "HOOK.ASM", (-13000.0, 0.0, 7700.0), (0.0, 0.0, -1.0), 0.0, 4000.0),
    ("Digging boom", "ROTATE", "DIGGING BOOM.ASM", (9600.0, 0.0, 3300.0), (0.0, 1.0, 0.0), -10.0, 50.0),
    ("Cable guide", "ROTATE", "CABLE GUIDE.ASM", (11600.0, 0.0, 4700.0), (0.0, 1.0, 0.0), -25.0, 3.0))


def set_up_test_model(scene, only=None) -> list:
    """The tracked machine's joints with their limits, as a user would make them (``only``: just these). Their names."""
    by = {str(o.get(build.PROP_NAME, "")): o for o in scene.objects if o.get(build.PROP_KIND) == "assembly"}
    out = []
    for name, kind, what, at, axis, lo, hi in TEST_JOINTS:
        if only is not None and name not in only:
            continue
        ob = by.get(what)
        if ob is None:
            raise RuntimeError(f"the test machine has no {what}")
        joints.create(scene, kind, [ob], Vector(at) / 1000.0, Vector(axis), name=name)
        j = joints.find(scene, name)
        if kind == "ROTATE":
            j.rot_min, j.rot_max = math.radians(lo), math.radians(hi)
        else:
            j.slide_min, j.slide_max = lo / 1000.0, hi / 1000.0
            j.role = "hoist"
        j.use_limits = True
        joints.apply_limits(j, joints._model_size(scene))
        out.append(name)
    return out


def try_crane(context, scale: float = 150.0) -> str:
    """The test machine's crane alone, really made (nothing is written): what the tour and the tests check. The scene's
    choices stay as they are."""
    job, meshes = collect(context)
    want = ("Crane slew", "Crane boom", "Crane knuckle", "Hook")
    js = {j["name"]: j for j in job["joints"]}
    if any(n not in js for n in want):
        raise RuntimeError("the crane's four joints are not ticked")
    bodies = {js[n]["child"] for n in want}
    job["parts"] = [p for p in job["parts"] if p["body"] in bodies or p["name"] in ("PEDESTAL", "DECK PLATE", "CHASSIS FRAME")]
    job["joints"] = [js[n] for n in want]
    job["settings"] |= {"ratio": scale, "base": False, "strip": False, "how": "ASSEMBLY"}
    got = core.work(job, meshes)
    gap = got["settings"]["gap"]
    for j in got["joints"]:
        if j["least"] is not None and j["least"] < 0.5 * gap:
            raise RuntimeError(f"{j['name']}: only {j['least']:.2f} mm of room on its way, asked {gap:g}")
    if {j["name"] for j in got["joints"]} != set(want):
        raise RuntimeError(f"only {', '.join(j['name'] for j in got['joints']) or 'nothing'} moves at 1 : {scale:g}")
    for p in got["pieces"]:
        if len(p.solid.decompose()) != 1 or p.solid.volume() <= 0:
            raise RuntimeError(f"{p.name} is not one closed body")
    least = min(j["least"] for j in got["joints"] if j["least"] is not None)
    return f"crane at 1:{scale:g}: {len(got['pieces'])} closed pieces, 4 joints, least room {least:.2f} mm"
