"""Find joints… (task 0754, study 0590 picks 1, 3, 4): the finder of task 0751 on the model in the project.

One click in 4 Motion > Joints reads the parts (the whole model, or what is selected and what touches it), proposes
joints, cylinders and mechanisms, shows them as arrows over the model and as a tick list in a function window. **Nothing
is made and nothing is saved until Make**: the proposals live in this module (``_S``) while the window is open.

* **Reading** (``Reading``): every part of the model in its CAD pose, whatever joints are moved – one ``Shape`` per mesh,
  copies share it. The finder gets the places in the **model's own coordinates**, worked out from the file's own
  places in 64 bits: the same numbers, so the same answer, wherever the model stands (task 0835i). Left out: parts taken out for
  good, hoses, cables and track parts (the app moves those itself), the workshop's own doors and scenery.
* **The job** (``start``): the reading in steps on a timer, then ``core/auto_joints.find`` in a thread of its own (it
  knows nothing of Blender), so the window stays alive on a big model; Stop ends the thread. ``look`` = the same at
  once (tests, a script, the lesson, the PC check).
* **How far each one goes** (task 0852j, ``core/joint_ways``): in the same thread, once the joints are found – the free
  way of every slide and turn until a part meets another one, with their names; Stop then keeps the list. Make sets them
  as the joints' limits (``OPTIONS``: "limits", and "leave" = 5 mm left).
* **Make** (``make``, the caller's one undo step): the ticked rows as ordinary joints, cylinders and mechanisms by the
  app's own create functions, in walk order, then one review record each (task 0776's store, a run "by the app") –
  "not checked yet" until somebody looks. A model moved or turned since the look carries its proposals along
  (``_carried_on``: made where the arrows show); a part drawn elsewhere, a changed shape or other parts = look again. A
  joint whose support was not made stands on the base, and the answer says so.
* **What touches nothing** (``loose``): the parts the finder could only put with their nearest neighbour, for the window's
  list; a click shows them.
* **Already there**: a proposal with the same axis and mostly the same parts as a joint of the project gets no row; one
  such a joint already moves part of says so and starts not ticked.

The arrows are a POST_VIEW drawing of the 3D view, only while a finding is shown: green ticked, amber ticked with a
doubt, red not ticked.
"""

from __future__ import annotations

import contextlib
import ctypes
import hashlib
import threading
import time
from dataclasses import replace

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix, Vector

from ..core import auto_contacts as AC
from ..core import auto_joints as AJ
from ..core import find_joints as F
from ..core import joint_ways as W
from ..core.words import plural
from . import build, joints, logic, own_chain

READ_STEP = 0.05                    # s of reading meshes between two timer steps
TICK = 0.1                          # s between two looks at the finder's thread
STATES = ("", "reading", "looking", "done", "stopped", "failed")

_S: dict = {"state": "", "scene": "", "job": None, "finding": None, "rows": [], "names": [], "there": {}, "text": "",
            "chosen": 0, "size": 1.0, "anchors": {}, "dirs": {}, "handles": [], "lines": {}, "picked": "", "t0": 0.0,
            "seconds": 0.0, "made": None, "then": None, "partly": {}, "ways": {}, "loose": [], "balls": {}}
OPTIONS = {"limits": True, "leave": False}      # the window's two ticks (kept while the app runs)


class Stopped(Exception):
    """Raised inside the finder's thread by Stop."""


# ------------------------------------------------------------------------------------------------ reading the model

def _left_out(scene) -> set:
    """Names of parts the app moves itself: hoses, chains, cables, track links."""
    from . import flex, paths, tracks
    out = set()
    for fn in (flex.flex_parts, paths.cable_parts, tracks.track_parts):
        out.update(ob.name for ob in fn(scene) if ob is not None)
    return out


def model_parts(scene) -> list:
    """The parts the finder reads."""
    skip = _left_out(scene)
    out = [ob for ob in build.iter_parts(scene)
           if not ob.get(build.PROP_EXCLUDED) and not ob.get(build.PROP_SCENERY) and ob.name not in skip
           and build.logical_parent(ob) is not None and not any(t in ob for t in logic.APP_MADE_TAGS)]
    # one order whatever was made since (the scene lists a re-parented part elsewhere): the same answer every time
    return sorted(out, key=lambda ob: (str(ob.get(build.PROP_UID) or ""), ob.name))


def shape_of(me) -> AC.Shape:
    """A mesh as the finder reads it (the import's own numbers)."""
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    if len(me.loops) == 3 * len(me.polygons):                 # an imported part: triangles in the import's order
        tri = np.empty(len(me.loops), np.int32)
        me.loops.foreach_get("vertex_index", tri)
        keep = {k: me.get(k) for k in ("fr_face_starts", "fr_axes", "fr_axis_faces")}
        radii = _radii(me)
    else:                                                     # a part drawn otherwise: its triangles, no CAD faces
        me.calc_loop_triangles()
        tri = np.empty(len(me.loop_triangles) * 3, np.int32)
        me.loop_triangles.foreach_get("vertices", tri)
        keep, radii = {}, None
    return AC.from_blender_like(co, tri, _arr(keep.get("fr_face_starts")), _arr(keep.get("fr_axes")),
                                _arr(keep.get("fr_axis_faces")), radii)


def _arr(v):
    return None if v is None or len(v) == 0 else np.array(v)


def _radii(me):
    from ..core import axis_radii
    return _arr(axis_radii.of_mesh(me))


class Reading:
    """The parts of the scene read for the finder: the places at once (in the CAD pose), the meshes in steps."""

    def __init__(self, scene, chosen=()):
        from . import vessel_motion
        self.objs = model_parts(scene)
        if not self.objs:
            raise RuntimeError("There are no parts to look at: import a model first")
        self.names = [ob.name for ob in self.objs]
        self.index = {n: i for i, n in enumerate(self.names)}
        picked = {ob.name for ob in own_chain.parts_below(list(chosen))} if chosen else set()
        self.chosen = [i for i, n in enumerate(self.names) if n in picked]
        if chosen and not self.chosen:
            raise RuntimeError("The selection holds no part to look at: click a part or a sub-assembly of the model")
        if scene.fresing.anim_baked:     # the CAD pose would take the built animation off: worked out
            with vessel_motion.at_rest(scene):
                self._places(None)
                self.there = self._there(scene, {})
        else:
            with vessel_motion.at_rest(scene), joints.cad_pose(scene, objs=self.objs):
                self._places([np.array(logic.world(ob), np.float64) for ob in self.objs])
                self.there = self._there(scene)
        self.shapes: dict = {}
        self.marks: dict = {}                                 # mesh name -> its points' fingerprint
        self.todo = []
        seen = set()
        for ob in self.objs:
            if ob.data.name not in seen:
                seen.add(ob.data.name)
                self.todo.append(ob.data.name)
        self.total = len(self.todo)

    def _places(self, stands) -> None:
        """``frame``: the biggest model's own coordinates in the world; ``local``: every part's place in them;
        ``world`` = both. ``stands``: where Blender says the parts stand (None: a built animation, worked out alone)."""
        memo: dict = {}
        own = [_own_place(ob, memo) for ob in self.objs]      # (the model's top, the place in it)
        self.tops = [top.name for top, _L in own]
        tops = {top.name: np.array(logic.world(top), np.float64) for top, _L in own}
        main = max(tops, key=self.tops.count)                 # (of equals the first in the parts' order)
        F_ = tops[main]
        if AC.scale_of(F_) != 1.0:                            # a scaled model keeps its real size: only place and turn
            u, _s, vt = np.linalg.svd(F_[:3, :3])
            F_ = F_.copy()
            F_[:3, :3] = u @ vt
        inv = np.linalg.inv(F_)
        into = {n: np.eye(4) if n == main and F_ is W else inv @ W for n, W in tops.items()}
        self.frame, self.top_world = F_, tops
        self.local = [into[top.name] @ L for top, L in own]
        if stands is not None:                                # something stands off the file's own place (moved by hand)
            for i, W in enumerate(stands):
                if _far_off(self.frame @ self.local[i], W):
                    self.local[i] = inv @ W
        self.world = [self.frame @ L for L in self.local]

    def _indices(self, objs) -> set:
        return {self.index[o.name] for o in own_chain.parts_below([o for o in objs if o is not None])
                if o.name in self.index}

    def _there(self, scene, memo=None) -> tuple:
        """What the project has already; ``memo``: nothing stands in its CAD pose (``_cad_world``'s places)."""
        from . import cylinders, joint_sets, linkages
        from ..core import joint_sets as J
        js, balls, crosses = [], set(), []
        for st in joint_sets.every(scene):                    # task 0857c: a ball is one thing, not three turns
            parts = self._indices([o for j in st.joints for o in joints.moved_objects(scene, j)])
            if st.kind.key == J.BALL:
                balls.update(st.names)
                js.append(F.There(st.name, F.BALL, np.zeros(3), np.array((0.0, 0.0, 1.0)), parts))
            elif st.kind.key == J.UNIVERSAL:                  # (the finder reads its four pins as a four-bar)
                crosses.append((st.name, parts))
        for j in scene.fresing.joints:
            if not joints.is_valid(j) or j.name in balls:
                continue
            W = logic.world(j.frame)
            if memo is not None:                     # the axis goes with what the joint moves: back to its CAD place
                m = next(iter(joints.members(j)), None)
                if m is not None:
                    W = _cad_world(m, memo) @ logic.world(m).inverted_safe() @ W
            d = (W.to_3x3() @ Vector((0, 0, 1))).normalized()
            js.append(F.There(j.name, AJ.TURN if j.kind == "ROTATE" else AJ.SLIDE, np.array(W.translation),
                              np.array(d), self._indices(joints.moved_objects(scene, j))))
        cs = [(c.name, self._indices(cylinders.barrel_objs(c)), self._indices(cylinders.rod_objs(c)))
              for c in scene.fresing.cylinders if cylinders.is_valid(c)]
        ms = [(m.name, self._indices(linkages.members(m) + _drive_members(scene, m)))
              for m in scene.fresing.mechanisms]
        ms += crosses
        return js, cs, ms

    def step(self, seconds: float) -> bool:
        """Read meshes for ``seconds``; True when all are read."""
        t0 = time.perf_counter()
        while self.todo:
            name = self.todo.pop()
            me = bpy.data.meshes.get(name)
            if me is not None:
                self.shapes[name] = shape_of(me)
                self.marks[name] = _mark(me)
            if time.perf_counter() - t0 > seconds:
                break
        return not self.todo

    def parts(self) -> list:
        """The finder's input (after the last ``step``); raises when the model changed meanwhile."""
        out, taken = [], set()
        try:
            for ob, name, L in zip(self.objs, self.names, self.local):
                key = str(ob.get(build.PROP_UID) or name)
                if key in taken:                              # a copy of the model holds the same CAD path
                    key = f"{key}\x1f{name}"
                taken.add(key)
                out.append(AC.Part(key, str(ob.get(build.PROP_NAME) or name), self.shapes[ob.data.name], L))
        except (ReferenceError, KeyError) as exc:
            raise RuntimeError("The model changed while it was read: press Look again") from exc
        return out


def _mark(me) -> str:
    """A fingerprint of a mesh's points ('' for the milled workpiece: it changes with the frame)."""
    from . import machining
    if machining.CUT_TAG in me:
        return ""
    co = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", co)
    return hashlib.blake2b(co.tobytes(), digest_size=12).hexdigest()


def _far_off(A: np.ndarray, B: np.ndarray) -> bool:
    """Two places that differ by more than the rounding of Blender's 32-bit numbers."""
    return bool(np.abs(A - B).max() > 1e-5 + 1e-6 * float(np.abs(B[:3, 3]).max()))


def _own_place(ob, memo: dict) -> tuple:
    """(the model's top, ``ob``'s place in the top's coordinates) from the file's own places, in 64 bits: the same
    numbers wherever the model stands."""
    if ob.name not in memo:
        up = build.logical_parent(ob)
        if up is None:
            memo[ob.name] = (ob, np.eye(4))
        else:                                        # carried by a joint: its rest place is the joint's, not the file's
            local = build.cad_basis(ob) if build.PROP_CAD_PARENT in ob else build.rest_basis(ob)
            top, L = _own_place(up, memo)
            memo[ob.name] = (top, L @ np.array(local, np.float64))
    return memo[ob.name]


def _cad_world(ob, memo: dict) -> Matrix:
    """Where ``ob`` stands in the CAD pose, worked out from the file's own places: nothing in the scene is changed."""
    if ob.name not in memo:
        up = build.logical_parent(ob)
        if up is None:
            memo[ob.name] = logic.world(ob)
        else:                                        # carried by a joint: its rest place is the joint's, not the file's
            local = build.cad_basis(ob) if build.PROP_CAD_PARENT in ob else build.rest_basis(ob)
            memo[ob.name] = _cad_world(up, memo) @ local
    return memo[ob.name]


def _drive_members(scene, m) -> list:
    from . import linkages
    j = linkages.input_joint(scene, m)
    return joints.members(j) if j is not None else []


# ------------------------------------------------------------------------------------------------ the job

def state() -> str:
    return _S["state"]


def running() -> bool:
    return _S["state"] in ("reading", "looking")


def measuring() -> bool:
    """The joints are found; how far they go is being worked out (Stop keeps the list)."""
    return _S["state"] == "looking" and _S["job"] is not None and _S["job"]["ways"] is not None


def rows() -> list:
    return _S["rows"]


def finding():
    return _S["finding"]


def text() -> str:
    """The window's line about the job or its answer."""
    if _S["state"] == "reading":
        r = _S["job"]["reading"]
        return f"Reading the parts: {r.total - len(r.todo)} of {r.total} shapes"
    if measuring():
        return "Working out how far each one goes: {} of {}".format(*_S["job"]["ways"])
    if _S["state"] == "looking":
        return f"Looking for what can move: {time.perf_counter() - _S['t0']:.0f} s"
    return _S["text"]


def there() -> list:
    """Names of what the finder saw and the project already has (each once)."""
    return list(dict.fromkeys(_S["there"].values()))


def looked_at() -> str:
    f = _S["finding"]
    if f is None:
        return ""
    if _S["chosen"]:
        return f"Looked at the selection ({plural(_S['chosen'], 'part')}) and what touches it"
    return f"Looked at the whole model ({plural(len(f.parts), 'part')})"


def looked(scene) -> bool:
    """The finder has looked at this scene since the project was opened (the lesson's check)."""
    return _S["scene"] == scene.name and _S["finding"] is not None or _S.get("seen") == scene.name


def forget() -> None:
    """Drop the proposals, the arrows and a running job (the window closed, another project, Make done)."""
    stop(quiet=True)
    hide()
    _S.update(state="", scene="", finding=None, rows=[], names=[], there={}, text="", chosen=0, anchors={}, dirs={},
              lines={}, picked="", then=None, partly={}, ways={}, loose=[], balls={})


def _begin(scene, chosen) -> Reading:
    forget()
    _S.update(scene=scene.name, t0=time.perf_counter(), state="reading")
    try:
        return Reading(scene, chosen)
    except RuntimeError as exc:
        _S.update(state="failed", text=str(exc))
        raise


def look(scene, chosen=()):
    """Read and find at once, without a window. Returns the ``Finding``; RuntimeError with the reason."""
    r = _begin(scene, chosen)
    while not r.step(1.0):
        pass
    return _take(scene, r, *_find(r, r.parts(), r.chosen or None))


def _find(r: Reading, parts, chosen, job=None) -> tuple:
    """(the finder's answer, how far its joints go). In the job's thread: nothing here asks Blender."""
    f = AJ.find(parts, chosen=chosen)
    F.selection_moves(f)
    there_ = F.already(AJ.placed(f, r.frame), *r.there)

    def stop():
        if job is not None and job["enough"]:
            raise W.Enough

    def tell(k, n):
        if job is not None:
            job["ways"] = (k + 1, n)
    return f, W.of_finding(f, there_, stop, tell)


def start(scene, chosen=()) -> None:
    """The same as a job: the meshes on a timer, the finder in a thread. RuntimeError when there is nothing to read."""
    r = _begin(scene, chosen)
    _S["job"] = {"reading": r, "thread": None, "result": None, "error": "", "ways": None, "enough": False}
    bpy.app.timers.register(_step, first_interval=0.01)


def _work(job, parts, chosen) -> None:
    try:
        job["result"] = _find(job["reading"], parts, chosen, job)
    except Stopped:
        pass
    except Exception as exc:  # noqa: BLE001 - said in the window
        job["error"] = f"{type(exc).__name__}: {exc}"


def _step():
    job = _S["job"]
    if job is None:
        return None
    scene = bpy.data.scenes.get(_S["scene"])
    if scene is None:
        forget()
        return None
    try:
        r = job["reading"]
        if job["thread"] is None:
            if not r.step(READ_STEP):
                redraw()
                return 0.0
            _S["state"] = "looking"
            job["thread"] = threading.Thread(target=_work, args=(job, r.parts(), r.chosen or None), daemon=True)
            job["thread"].start()
            redraw()
            return TICK
        if job["thread"].is_alive():
            redraw()
            return TICK
        if job["error"] or job["result"] is None:
            raise RuntimeError(job["error"] or "it gave no answer")
        _S["job"] = None
        _take(scene, r, *job["result"])
        show()
    except Exception as exc:  # noqa: BLE001 - never leave the window "looking"
        _S["job"] = None
        _S.update(state="failed", text=f"It did not work: {exc}")
    redraw()
    return None


def stop(quiet: bool = False) -> None:
    """Stop a running job: nothing is shown, nothing was changed. While it works out how far the joints go: that ends, the
    list comes with what is known by then."""
    if measuring() and not quiet:
        _S["job"]["enough"] = True
        return
    job, _S["job"] = _S["job"], None
    if job is not None:
        t = job["thread"]
        if t is not None and t.is_alive() and t.ident:
            ctypes.pythonapi.PyThreadState_SetAsyncExc(ctypes.c_ulong(t.ident), ctypes.py_object(Stopped))
        _S.update(state="stopped", text="Stopped. Nothing was changed")
    if not quiet:
        redraw()


# ------------------------------------------------------------------------------------------------ the answer

def _by_name(names) -> dict:
    """{name: object}: one map of the file for many names (each lookup by name searches the whole file: ~0.3 ms on
    11,000 objects, CLAUDE.md 8)."""
    if len(names) < 12:
        return {n: ob for n in names if (ob := bpy.data.objects.get(n)) is not None}
    every = {ob.name: ob for ob in bpy.data.objects}
    return {n: every[n] for n in names if n in every}


def _objects(indices) -> list:
    """The objects of finder part numbers (what is still there)."""
    names = [_S["names"][i] for i in indices]
    at = _by_name(names)
    return [at[n] for n in names if n in at]


def _centre(r: Reading, idx) -> np.ndarray:
    """The middle of the box round these parts (CAD pose, world)."""
    lo, hi = _box(r, idx)
    return (lo + hi) / 2


def _box(r: Reading, idx) -> tuple:
    lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
    for i in idx:
        s = r.shapes.get(r.objs[i].data.name)
        if s is None or not len(s.points):
            continue
        a, b = s.points.min(0), s.points.max(0)
        c = np.array([[x, y, z, 1.0] for x in (a[0], b[0]) for y in (a[1], b[1]) for z in (a[2], b[2])])
        w = (c @ r.world[i].T)[:, :3]
        lo, hi = np.minimum(lo, w.min(0)), np.maximum(hi, w.max(0))
    return lo, hi


def _take(scene, r: Reading, f, ways):
    """The finder's answer (in the model's own coordinates) into the rows, without what is there already. Returns it where the
    model stands."""
    names = r.names
    _S["names"] = names
    f = AJ.placed(f, r.frame)
    there_ = F.already(f, *r.there)
    partly_ = F.partly(f, r.there[0], there_)
    _S["partly"] = {k: v[0] for k, v in partly_.items()}
    _S["then"] = {"names": names, "world": r.world, "tops": r.tops, "top_world": r.top_world,
                  "marks": [r.marks.get(ob.data.name, "") for ob in r.objs]}
    _S["there"] = {k: v for k, v in there_.items() if not f.get(k).part_of}
    counts = _Counts(r.objs)

    def name_of(p) -> str:
        if p.kind == AJ.MECHANISM and p.mechanism is not None:
            homes = _homes(counts, p.mechanism) or [counts.tops(_objects(ln)) for ln in p.mechanism.links]
            return ", ".join(_label(h) for h in homes[:2]) + (" …" if len(homes) > 2 else "")
        if p.kind == AJ.CYLINDER and p.cylinder is not None:
            return _label(counts.tops(_objects(p.cylinder.barrel)))
        return _label([_named(p, f, counts)])
    _S["dirs"], _S["anchors"] = {}, {}
    model = _box(r, range(len(names)))
    big = float(np.linalg.norm(model[1] - model[0])) if np.isfinite(model[0]).all() else 1.0
    size = {}
    for p in F.shown(f, there_):
        lo, hi = _box(r, p.moving)
        _S["dirs"][p.id] = F.up_direction(p, _centre(r, p.moving))
        size[p.id] = min(max(0.35 * float(np.linalg.norm(hi - lo)), 0.04 * big), 0.14 * big)
        carrier = p.against or (p.mechanism.base if p.mechanism is not None else ()) or p.moving
        k = max(carrier, key=lambda i: (f.bodies and _volume(r, i), -i))
        _S["anchors"][p.id] = (names[k], np.linalg.inv(r.world[k]))
    _S["ways"] = {k: w if float(np.dot(_S["dirs"][k], f.get(k).direction)) > 0 else w.flipped()
                  for k, w in ways.items() if k in _S["dirs"]}
    _S["loose"] = _loose_rows(f)
    _S["rows"] = F.rows_of(f, name_of, there_, partly_)
    _S["balls"] = _balls(r, f)                                # task 0857c
    for row in _S["rows"]:
        if row.id in _S["balls"]:
            _S["ways"].pop(row.id, None)                      # (that was how far it slides or turns on one line)
            row.kind, row.doubts = F.BALL, row.doubts if row.partly else ""
            row.why = (f"a ball Ø{_S['balls'][row.id][2] * 2000:.0f} in a socket of the same middle and size: it turns every way "
                       "about it")
    _S["lines"] = {row.id: F.arrows(f, row.id, size[row.id], _S["dirs"][row.id]) for row in _S["rows"]}
    f.parts[:] = [AC.Part(p.key, p.name, None, p.matrix) for p in f.parts]    # the meshes read are not kept
    n = len(_S["rows"])
    secs = time.perf_counter() - _S["t0"]
    say = F.summary(_S["rows"]) if n else ("Nothing new found that can move" if _S["there"]
                                           else "Nothing found that can move")
    _S.update(finding=f, state="done", chosen=len(r.chosen), seconds=secs, text=say, seen=scene.name)
    return f


def _balls(r: Reading, f) -> dict:
    """{proposal id: (part, triangle, radius)} – task 0857c: the slides and turns that are a ball joint for certain. The shape
    proves it when the body that moves has exactly one ball that sits in another part's (the same middle and size, enough
    of a ball to be sure), and that part is of the body it moves against. A rod with a ball at each end is none."""
    from . import ball_pick
    from ..core import ball_ends as B
    todo = [p for p in f.proposals if p.kind in (AJ.SLIDE, AJ.TURN) and not p.part_of and p.source != "name"
            and 0 <= p.bodies[0] < len(f.bodies)]
    if not todo:
        return {}
    own_balls: dict = {}                                      # (a mesh many copies share is read once)
    where, balls = [], []
    for i, ob in enumerate(r.objs):
        if ob.data.name not in own_balls:
            own_balls[ob.data.name] = ball_pick._own(ob.data)
        if own_balls[ob.data.name]:
            for b in ball_pick.of_part(ob, Matrix(r.world[i].tolist()), own_balls[ob.data.name]):
                where.append(i)
                balls.append(b)
    if len(balls) < 2:
        return {}
    where, centres = np.array(where), np.array([b.centre for b in balls], float)
    out = {}
    for p in todo:
        own = np.isin(where, f.bodies[p.bodies[0]].parts)
        seats = []
        for n in np.nonzero(own)[0]:
            near = np.nonzero(~own & (np.linalg.norm(centres - centres[n], axis=1) < B.SAME))[0]
            seats += [(n, m) for m in near if B.partner(centres[n], balls[n].radius, [balls[m]]) == 0]
        if len(seats) == 1 and where[seats[0][1]] in p.against and all(balls[k].sure for k in seats[0]):
            i, b = int(where[seats[0][0]]), balls[seats[0][0]]
            out[p.id] = (_S["names"][i], int(r.objs[i].data["fr_axis_faces"][3 * int(b.faces[0])]), b.radius)
    return out


def _ball(scene, f, p, counts, apart) -> tuple:
    """A ready joint "Ball" for a proposal; the joint that carries the parts (what rides on it finds that one)."""
    from . import joint_sets
    from ..core import joint_sets as J
    keep = [i for i in p.moving if i not in apart]
    if not keep:
        raise RuntimeError("a cylinder or mechanism of this list moves all its parts")
    objs = _main_first(p, f, counts.tops(_objects(keep)))
    name, triangle, _r = _S["balls"][p.id]
    ob = bpy.data.objects[name]
    poly = ob.data.polygons[triangle]
    got = joint_sets.make(scene, J.BALL, [joint_sets.Click(ob, triangle, poly.center.copy(), poly.normal.copy())], objs,
                          name=f"{_label([_named(p, f, counts)])} ball")
    return "joint", next(n for n in got["joints"] if joints.members(joints.find(scene, n)))


def _loose_rows(f) -> list:
    """The parts that touch nothing, for the window: those that go along with something that moves first, then the nearest."""
    moving = {i for p in f.proposals for i in p.moving}
    out = [F.LooseRow(f"L{k}", tuple(x.parts), f.parts[x.near].name, x.gap, x.parts[0] in moving,
                      f.parts[x.parts[0]].name)
           for k, x in enumerate(f.loose, 1)]
    return sorted(out, key=lambda r: (not r.moves, not r.gap == r.gap, r.gap if r.gap == r.gap else 0.0, r.id))


def loose() -> list:
    return _S["loose"]


def way(rid: str):
    """How far a row's joint goes (``joint_ways.Ways``), None when it is not known."""
    return _S["ways"].get(rid)


def gap() -> float:
    """What the limits leave before two parts meet (m)."""
    return W.GAP if OPTIONS["leave"] else 0.0


def _volume(r: Reading, i: int) -> float:
    s = r.shapes.get(r.objs[i].data.name)
    if s is None or not len(s.points):
        return 0.0
    return float(np.prod(s.points.max(0) - s.points.min(0) + 1e-6)) * abs(np.linalg.det(r.world[i][:3, :3]))


def _label(objs) -> str:
    return str(objs[0].get(build.PROP_NAME) or objs[0].name) if objs else "?"


class _Counts:
    """How many parts every sub-assembly holds, so a set of parts can be given as whole sub-assemblies."""

    def __init__(self, objs):
        self.n: dict = {}
        self.parts: dict = {}
        self.up: dict = {}
        read = {ob.name for ob in objs}
        for ob in build.iter_parts(objs[0].users_scene[0]) if objs else ():
            if ob.get(build.PROP_EXCLUDED) and ob.name not in read:
                continue
            for a in self._above(ob):
                self.n[a.name] = self.n.get(a.name, 0) + 1
                self.parts.setdefault(a.name, set()).add(ob.name)

    def _above(self, ob) -> list:
        out = []
        p = build.logical_parent(ob)
        while p is not None:
            out.append(p)
            p = build.logical_parent(p)
        return out

    def tops(self, objs) -> list:
        """``objs`` as the fewest objects that hold exactly these parts: whole sub-assemblies where every part of one
        is among them (never the model's top), else the parts; the one with the most parts first."""
        have: dict = {}
        ups = {}
        for ob in objs:
            ups[ob.name] = self._above(ob)
            for a in ups[ob.name]:
                have[a.name] = have.get(a.name, 0) + 1
        out: dict = {}
        for ob in objs:
            top = ob
            for a in ups[ob.name]:
                if build.logical_parent(a) is None or have[a.name] != self.n.get(a.name):
                    break
                top = a
            out[top.name] = top
        return sorted(out.values(), key=lambda o: (-have.get(o.name, 1), -_size(o), o.name))

    def home(self, objs):
        """The sub-assembly these parts are drawn as: the smallest that holds at least half of them and of which they
        are at least half (never the model's top). None when there is none."""
        have: dict = {}
        for ob in objs:
            for a in self._above(ob):
                if build.logical_parent(a) is not None:
                    have.setdefault(a.name, [a, 0])[1] += 1
        good = [(self.n[k], k, a) for k, (a, n) in have.items() if 2 * n >= len(objs) and 2 * n >= self.n[k]]
        return min(good, key=lambda g: g[:2])[2] if good else None


def _size(ob) -> float:
    """The size of a part's box (m³), 0 for a sub-assembly."""
    if ob.type != "MESH":
        return 0.0
    d = np.ptp(np.array([tuple(c) for c in ob.bound_box]), axis=0) + 1e-6
    return float(np.prod(d))


def _own(p, f) -> list:
    """The parts of the moving body itself, without what rides on it."""
    b = p.bodies[0] if p.bodies else -1
    return _objects(f.bodies[b].parts) if 0 <= b < len(f.bodies) else []


def _named(p, f, counts):
    """The object a joint is named after: of the sub-assemblies (and single parts) the moving body is drawn as
    and that move as a whole the biggest one; a sub-assembly goes before a single part that is not much bigger (a crane
    house names the slew, not the winch on it)."""
    own, moving = _own(p, f) or _objects(p.moving), {o.name for o in _objects(p.moving)}
    total: dict = {}
    for ob in own:
        top = ob
        for a in counts._above(ob):
            parts = counts.parts.get(a.name, set())
            if build.logical_parent(a) is None or not parts <= moving:
                break
            top = a
        total.setdefault(top.name, [0.0, top])[0] += _size(ob)
    return max(total.values(), key=lambda t: (t[0] * (4.0 if t[1].type != "MESH" else 1.0), t[1].name))[1]


def _inside(ob, top) -> bool:
    while ob is not None:
        if ob is top:
            return True
        ob = build.logical_parent(ob)
    return False


def _homes(counts, m):
    """The links of a mechanism as the sub-assemblies they are drawn as – the app's mechanisms read their pins from
    whole arms, and a loose pin that the finder counts with its neighbour only turns in place. None when a link has no
    sub-assembly of its own."""
    out = [counts.home(_objects(ln)) for ln in m.links]
    if any(h is None for h in out):
        return None
    base = _objects(m.base)
    for a in out:
        if any(b is not a and _inside(b, a) for b in out) or any(_inside(b, a) for b in base):
            return None
    return [[h] for h in out] if len({h.name for h in out}) == len(out) else None


def _main_first(p, f, tops: list) -> list:
    """The object that holds the moving body itself first (it names the joint), not something that rides on it."""
    own = _own(p, f)
    if not own:
        return tops

    def share(top) -> int:
        return sum(1 for o in own if _inside(o, top))
    return sorted(tops, key=lambda t: -share(t))


# ------------------------------------------------------------------------------------------------ showing

def pick(scene, rid: str) -> None:
    """A click on a row: its moving parts in the view (the joint list's own look), again = off."""
    from . import part_show
    f = _S["finding"]
    p = f.get(rid) if f is not None else None
    if p is None or _S["picked"] == rid:
        _S["picked"] = ""
        part_show.clear()
        redraw()
        return
    part_show.show(scene, _objects(p.moving), kind="joints", label=f"{rid} · {row_of(rid).name}",
                   source=("find_joints", rid), still=lambda _context: _S["picked"] == rid,
                   on_clear=lambda: _unpick(rid))
    _S["picked"] = rid
    redraw()


def pick_loose(scene, rid: str) -> None:
    """A click on a part that touches nothing: shown in the view, again = off."""
    from . import part_show
    it = next((x for x in _S["loose"] if x.id == rid), None)
    if it is None or _S["picked"] == rid:
        _S["picked"] = ""
        part_show.clear()
        redraw()
        return
    part_show.show(scene, _objects(it.parts), kind="joints", label=f"{it.title()} – {it.about()}",
                   source=("find_joints", rid), still=lambda _context: _S["picked"] == rid,
                   on_clear=lambda: _unpick(rid))
    _S["picked"] = rid
    redraw()


def _unpick(rid: str) -> None:
    """The parts are not shown any more (Esc, another row, a click in the view)."""
    if _S["picked"] == rid:
        _S["picked"] = ""
        redraw()


def picked() -> str:
    return _S["picked"]


def row_of(rid: str):
    return next((r for r in _S["rows"] if r.id == rid), None)


def tick(rid: str) -> None:
    F.tick(_S["rows"], rid)
    redraw()


def tick_all(on: bool) -> None:
    F.tick_all(_S["rows"], on)
    redraw()


COLOURS = {F.TICKED: (0.24, 0.86, 0.32), F.DOUBT: (1.0, 0.78, 0.10), F.OFF: (0.95, 0.25, 0.20)}
HALO = (0.05, 0.05, 0.05, 0.75)     # the dark line behind an arrow: it reads on a light and on a dark view


def show() -> None:
    """Draw the arrows (while there is a finding)."""
    if _S["handles"] or bpy.app.background:
        return
    _S["handles"] = [bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW"),
                     bpy.types.SpaceView3D.draw_handler_add(_draw_names, (), "WINDOW", "POST_PIXEL")]
    redraw()


def hide() -> None:
    from . import part_show
    for h in _S["handles"]:
        with contextlib.suppress(Exception):
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
    _S["handles"] = []
    if _S["picked"]:
        _S["picked"] = ""
        part_show.clear()
    redraw()


def shown() -> bool:
    return bool(_S["handles"])


def place(rid: str) -> Matrix | None:
    """Where the row's arrow stands now: it goes with the part it stands on when a joint or the model is moved."""
    name, inv = _S["anchors"].get(rid, ("", None))
    ob = bpy.data.objects.get(name)
    return None if ob is None or inv is None else ob.matrix_world @ Matrix(inv.tolist())


def _in_main_view() -> bool:
    from . import form_window
    ctx = bpy.context
    space = ctx.space_data
    return (ctx.scene is not None and ctx.scene.name == _S["scene"] and not form_window.key_of(ctx.window)
            and space is not None and space.overlay.show_overlays)


def _draw() -> None:
    if not _S["rows"] or not _in_main_view():
        return
    try:
        import gpu
        from gpu_extras.batch import batch_for_shader
        sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
        vp = gpu.state.viewport_get()
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_test_set("NONE")                     # over the model: a pin lies inside its parts
        for r in sorted(_S["rows"], key=lambda r: (r.ticked, r.id == _S["picked"])):
            M, pts = place(r.id), _S["lines"].get(r.id)
            if M is None or pts is None or not len(pts):
                continue
            big = r.id == _S["picked"]
            with gpu.matrix.push_pop():
                gpu.matrix.multiply_matrix(M)
                batch = batch_for_shader(sh, "LINES", {"pos": pts.astype(np.float32).tolist()})
                sh.bind()
                sh.uniform_float("viewportSize", (vp[2], vp[3]))
                for w, c in ((7.0 if big else 5.0, HALO), (4.0 if big else 2.5, (*COLOURS[r.state], 1.0))):
                    sh.uniform_float("lineWidth", w)
                    sh.uniform_float("color", c)
                    batch.draw(sh)
        gpu.state.blend_set("NONE")
    except Exception:  # noqa: BLE001 - drawing must never break the view
        pass


def _draw_names() -> None:
    if not _S["rows"] or not _in_main_view():
        return
    try:
        import blf
        from bpy_extras.view3d_utils import location_3d_to_region_2d
        ctx = bpy.context
        scale = ctx.preferences.system.ui_scale or 1.0
        blf.size(0, 12 * scale)
        blf.enable(0, blf.SHADOW)
        blf.shadow(0, 3, 0.0, 0.0, 0.0, 0.9)
        for r in _S["rows"]:
            M, pts = place(r.id), _S["lines"].get(r.id)       # at the end of the axis: off the part it goes through
            xy = None if M is None or pts is None or not len(pts) else location_3d_to_region_2d(
                ctx.region, ctx.region_data, M @ Vector(pts[1].tolist()))
            if xy is not None:
                blf.color(0, *COLOURS[r.state], 1.0)
                blf.position(0, xy.x + 8 * scale, xy.y + 8 * scale, 0)
                blf.draw(0, r.id)
        blf.disable(0, blf.SHADOW)
    except Exception:  # noqa: BLE001
        pass


def redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for win in getattr(wm, "windows", ()):
        for area in win.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()


# ------------------------------------------------------------------------------------------------ Make

def _order(f, rows_: list) -> list:
    """The ticked proposals in the order to make them: the finder's, but a mechanism before the cylinders pinned to
    its links, and whatever carries a joint before that joint."""
    want = [f.get(r.id) for r in rows_ if r.ticked]
    out: list = []

    def add(p, seen=()):
        if p in out or p.id in seen:
            return
        below = f.get(p.rides_on) if p.rides_on else None
        if below is not None and below.part_of:
            below = f.get(below.part_of)
        if below is not None and any(below is w for w in want):
            add(below, (*seen, p.id))
        out.append(p)
    rank = {AJ.MECHANISM: 1, AJ.CYLINDER: 2}
    for p in sorted(want, key=lambda p: rank.get(p.kind, 0)):
        add(p)
    return out


CHANGED = "The model changed since it was looked at: press Look again"


def _carried_on(scene, f, ticked) -> tuple:
    """The finding with the ticked proposals carried along with a model that was moved or turned since the look (their
    axes go where the arrows show), their directions, and what the project has now (``Reading.there``). RuntimeError when the
    parts of one no longer stand to each other as they did, or have another shape."""
    then, now = _S["then"], Reading(scene)
    if now.names != then["names"]:
        raise RuntimeError(CHANGED)
    carry = {n: now.top_world[n] @ np.linalg.inv(W) for n, W in then["top_world"].items() if n in now.top_world
             and not np.array_equal(now.top_world[n], W)}
    marks: dict = {}
    want = {r.id for r in ticked}
    props, dirs = list(f.proposals), dict(_S["dirs"])
    for k, p in enumerate(props):
        if p.id not in want:
            continue
        idx = {*p.moving, *p.against, *_stands_on(p)}
        M = carry.get(then["tops"][p.moving[0]])
        for i in idx:
            was = then["world"][i] if M is None else M @ then["world"][i]
            me = now.objs[i].data
            if me.name not in marks:
                marks[me.name] = _mark(me)
            if _far_off(was, now.world[i]) or (then["marks"][i] and marks[me.name] and marks[me.name] != then["marks"][i]):
                raise RuntimeError(CHANGED)
        if M is not None:
            props[k] = AJ.moved(p, M)
            dirs[p.id] = AJ.along(M, dirs[p.id])
    return replace(f, proposals=props), dirs, now.there


def _stands_on(p) -> tuple:
    if p.cylinder is not None:
        return (*p.cylinder.barrel_carrier, *p.cylinder.rod_carrier)
    return p.mechanism.base if p.mechanism is not None else ()


def make(scene, record: bool = True) -> dict:
    """Make every ticked row (one undo step is the caller's). Returns {"made": [(row id, kind, name)], "failed": [(row
    id, why)], "notes": [...], "record": '' or why no review record was written}. ``record`` False: no review records (the test
    tour, the PC check). RuntimeError when nothing is ticked."""
    from . import animation, sequence, vessel_motion
    f = _S["finding"]
    ticked = [r for r in _S["rows"] if r.ticked]
    if f is None or _S["scene"] != scene.name:
        raise RuntimeError("Nothing was looked for yet: press Look again")
    if not ticked:
        raise RuntimeError("Nothing is ticked: tick the rows to make")
    wanted = {_S["names"][i] for r in ticked for i in f.get(r.id).moving}
    gone = wanted - set(_by_name(wanted))
    if gone:
        raise RuntimeError(CHANGED)
    sequence.end_preview(scene)
    f, dirs, have = _carried_on(scene, f, ticked)
    res = {"made": [], "failed": [], "notes": [], "record": ""}
    there_ = F.already(f, *have)                              # a joint made by hand while the window was open
    partly_ = {k: v for k, v in F.partly(f, have[0], there_).items() if _S["partly"].get(k) != v[0]}
    for r in ticked:
        if r.id in there_:
            res["failed"].append((r.id, f"'{there_[r.id]}' moves it already"))
        elif r.id in partly_:
            res["failed"].append((r.id, f"'{partly_[r.id][0]}', made since the look, already moves part of it: press Look again"))
    out = {rid for rid, _why in res["failed"]}
    ticked = [r for r in ticked if r.id not in out]
    if not ticked:
        raise RuntimeError(f"Nothing was made: {res['failed'][0][0]} ({res['failed'][0][1]})")
    order = _order(f, ticked)
    if animation.has_keys(scene):
        animation.clear_keys(scene)
        res["notes"].append("The built animation was taken off: Build again")
    counts = _Counts(_objects(range(len(_S["names"]))))
    apart = {i for p in order for i in _own_parts(p)}         # parts a ticked cylinder / mechanism moves itself
    every = _objects(sorted({i for p in order for i in (*p.moving, *p.against)}))
    did: dict = {}                                            # proposal id -> ("joint", name) …
    with vessel_motion.at_rest(scene), _cad(scene, every):
        own_chain.ensure_bases(scene)
        k = 0
        while k < len(order):
            run = []
            while k < len(order) and order[k].kind in (AJ.SLIDE, AJ.TURN) and order[k].id not in _S["balls"]:
                run.append(order[k])
                k += 1
            if run:
                with joints._batch(scene, objs=every):        # one scene update for all of them
                    for p in run:
                        _one(scene, f, p, did, res, lambda p=p: _joint(scene, f, p, dirs[p.id], counts, apart, did, res))
            if k < len(order):
                p = order[k]
                k += 1
                _one(scene, f, p, did, res, (lambda p=p: _ball(scene, f, p, counts, apart)) if p.id in _S["balls"] else
                     (lambda p=p: _other(scene, f, p, counts, res)))
        _give_back(scene, f, order, did, res)
        res["limits"] = _set_limits(scene, did)
    bpy.context.view_layer.update()
    if record:
        _records(scene, f, order, dirs, did, res)
    _S["made"] = res
    return res


@contextlib.contextmanager
def _cad(scene, objs):
    """The whole model in its CAD pose while something stands moved; nothing when all stand there already."""
    if joints.chain_reason(scene, joints.chain_objects(objs)):
        with joints.cad_pose(scene):
            yield
    else:
        yield


def _own_parts(p) -> tuple:
    if p.cylinder is not None:
        return (*p.cylinder.barrel, *p.cylinder.rod, *(i for st in p.cylinder.stages for i in st))
    if p.mechanism is not None:
        return tuple(i for ln in p.mechanism.links for i in ln)
    return ()


def _one(scene, f, p, did, res, fn) -> None:
    try:
        kind, name = fn()
    except RuntimeError as exc:
        res["failed"].append((p.id, str(exc)))
        return
    did[p.id] = (kind, name)
    res["made"].append((p.id, kind, name))


def _set_limits(scene, did: dict) -> int:
    """The free ways as the limits of the joints just made, within the strokes of the cylinders. How many got some."""
    from . import free_way
    n = 0
    for rid, (kind, name) in did.items():
        w = _S["ways"].get(rid)
        if not OPTIONS["limits"] or kind != "joint" or w is None:
            continue
        j = scene.fresing.joints.get(name)
        if j is None:
            continue
        lim = free_way.in_stroke(scene, j, w).limits(gap())
        if lim is None:
            continue
        joints.set_limits(j, *lim)
        n += 1
    return n


def _joint(scene, f, p, direction, counts, apart, did, res) -> tuple:
    keep = [i for i in p.moving if i not in apart]
    if not keep:
        raise RuntimeError("a cylinder or mechanism of this list moves all its parts")
    objs = _main_first(p, f, counts.tops(_objects(keep)))
    below = f.get(p.rides_on) if p.rides_on else None
    base = None
    if below is not None and below.part_of in did:            # it rides on a cylinder's rod or a mechanism's link
        base = max(_objects(p.against), key=lambda o: len(o.data.vertices), default=None)
    j = joints.create(scene, "ROTATE" if p.kind == AJ.TURN else "SLIDE", objs, Vector(p.origin.tolist()),
                      Vector(direction.tolist()), base=base,
                      name=f"{_label([_named(p, f, counts)])} {'rotate' if p.kind == AJ.TURN else 'slide'}")
    name = j.name
    if below is not None and base is None:
        want = did.get(below.id, ("", ""))[1] or _S["there"].get(below.id, "") or _S["partly"].get(below.id, "")
        if not _carried(scene, j):
            why = f"'{want}' does not carry it" if want else f"{below.part_of or below.id} was not made"
            res["notes"].append(f"{p.id} '{name}' stands on the base: {why}")
    return "joint", name


def _carried(scene, j) -> bool:
    """Whether a joint carries ``j``: its frame hangs on the joint's motion, or on a sub-assembly that moves with it."""
    x = j.frame.parent
    while x is not None:
        if x.get(build.PROP_KIND) in build.JOINT_KINDS:
            return True
        x = x.parent
    return False


def _other(scene, f, p, counts, res) -> tuple:
    from . import cylinders, linkages
    if p.kind == AJ.CYLINDER:
        c = p.cylinder
        bc, rc = _carrier(c.barrel_carrier), _carrier(c.rod_carrier)
        barrel, rod = counts.tops(_objects(c.barrel)), counts.tops(_objects(c.rod))
        item, notes = cylinders.create(
            scene, barrel, rod, (*_pin(c.barrel_pin), (bc or barrel)[0]), (*_pin(c.rod_pin), (rc or rod)[0]),
            stages=[max(counts.tops(_objects(st)), key=_size) if len(st) > 1 else _objects(st)[0] for st in c.stages], barrel_carrier=bc[0] if bc else None,
            rod_carrier=rc[0] if rc else None)
        res["notes"] += [f"{p.id} '{item.name}': {n}" for n in notes]
        return "cylinder", item.name
    m = p.mechanism
    base = _objects(m.base)
    tries = [(_homes(counts, m), counts.home(base)), ([counts.tops(_objects(ln)) for ln in m.links], None)]
    why = None
    for links, stand in tries:                                # as drawn (whole arms) first, else exactly as found
        if links is None:
            continue
        if stand is None or any(_inside(o, stand) for ln in links for o in ln):
            stand = max(base, key=lambda o: (_size(o), o.name))
        try:
            item = linkages.create(scene, m.kind, links, base=stand, drive=links[m.drive][0] if m.drive >= 0 else None)
            return "mechanism", item.name
        except RuntimeError as exc:
            why = why or exc
    raise why


def _carrier(idx) -> list:
    """The parts a pin sits on, one that moves with a joint or mechanism first (a loose pin of the arm may stay with
    the base), then by size."""
    def moved(ob) -> bool:
        while ob is not None:
            if ob.get(build.PROP_KIND) in build.JOINT_KINDS:
                return True
            ob = ob.parent
        return False
    return sorted(_objects(idx), key=lambda o: (not moved(o), -_size(o), o.name))


def _give_back(scene, f, order, did, res) -> None:
    """Parts of a cylinder or mechanism that could not be made stay with the joint they ride on."""
    counts = _Counts(_objects(range(len(_S["names"]))))
    for p in order:
        idx = set(_own_parts(p))
        if not idx or p.id in did:
            continue
        on = [q for q in order if did.get(q.id, ("",))[0] == "joint" and idx <= set(q.moving)]
        if on:
            j = joints.find(scene, did[min(on, key=lambda q: len(q.moving)).id][1])
            left = [o for o in _objects(sorted(idx)) if joints.joint_of_object(scene, o) is None
                    and not any(_inside(o, m) for m in joints.members(j))]
            name = j.name                     # (add_members may change the joint list)
            try:
                joints.add_members(scene, j, counts.tops(left))
            except RuntimeError as exc:
                res["notes"].append(f"{p.id}: its parts do not move with '{name}' ({exc})")


def _pin(pin) -> tuple:
    return Vector(np.asarray(pin[0], float).tolist()), Vector(np.asarray(pin[1], float).tolist())


def _records(scene, f, order, dirs, did, res) -> None:
    """One review record per made thing (task 0776): op "make", applied, no check yet. The joints stay when the folder
    cannot be written – the answer says why."""
    from ..core import review_store as S
    from . import cylinders, linkages, review_things
    if not did:
        return
    try:
        if not review_things.may_write():
            raise S.Refused("this project may not be written")
        said = review_things.state(scene)["says"]
        if said:
            raise S.Refused(said)
        store = review_things.store(scene)
        run = S.new_id("r")
        store.append("run", run, S.run_body(F.ASK, F.HELPER))
        ids: dict = {}
        for step, p in enumerate((p for p in order if p.id in did), 1):
            kind, name = did[p.id]
            find = {"joint": joints.find, "cylinder": cylinders.find, "mechanism": linkages.find}[kind]
            thing = review_things.link_to(scene, kind, find(scene, name))
            row = row_of(p.id)
            below = f.get(p.rides_on) if p.rides_on else None
            needs = [ids[x] for x in ((below.part_of or below.id,) if below is not None else ()) if x in ids]
            objs = _objects(p.moving)
            body = S.record_body(run, step, f"{F.WORDS[row.kind]}: {name}", thing, "make", system="motion",
                                 function=F.FUNCTION, why=row.why + (f" – but: {row.doubts}" if row.doubts else ""),
                                 parts={"n": len(objs), "uids": [str(o.get(build.PROP_UID) or "") for o in objs[:5]]},
                                 needs=needs, state="applied", how=F.how(p, dirs.get(p.id)))
            ids[p.id] = S.new_id("c")
            store.append("record", ids[p.id], body)
        res["run"], res["records"] = run, ids
    except (S.Refused, OSError) as exc:
        res["record"] = str(exc)


def says(res: dict) -> str:
    """Make's answer in one line for the bottom of the window."""
    n = {k: sum(1 for m in res["made"] if m[1] == k) for k in ("joint", "cylinder", "mechanism")}
    s = ", ".join(plural(v, k) for k, v in n.items() if v)
    s = f"Made {s}" if s else "Nothing was made"
    if res["failed"]:
        s += f"; not made: {res['failed'][0][0]} ({res['failed'][0][1]})" + (
            f" and {len(res['failed']) - 1} more" if len(res["failed"]) > 1 else "")
    if res["notes"]:
        s += f". {res['notes'][0]}" + (f" (+ {len(res['notes']) - 1} more)" if len(res["notes"]) > 1 else "")
    if res["made"]:
        s += _limits_said(res)
    return s


def _limits_said(res: dict) -> str:
    n, of = res.get("limits", 0), sum(1 for m in res["made"] if m[1] == "joint")
    if n:
        return ". Their limits are how far each one goes" if n == of else \
            f". {n} of {plural(of, 'joint')} got limits: how far each one goes"
    return ". Type each joint's Min and Max where it needs them" if of else ""


# ------------------------------------------------------------------------------------------------ register

@persistent
def _on_load(*_args) -> None:
    forget()
    _S["seen"] = ""


@persistent
def _on_undo(*_args) -> None:
    """The parts may be other objects now: the arrows go by name, a row's shown parts are taken off."""
    _S["picked"] = ""


def register() -> None:
    for lst, fn in ((bpy.app.handlers.load_pre, _on_load), (bpy.app.handlers.undo_post, _on_undo)):
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    forget()
    for lst, fn in ((bpy.app.handlers.load_pre, _on_load), (bpy.app.handlers.undo_post, _on_undo)):
        while fn in lst:
            lst.remove(fn)
