"""The free way of a joint that exists (task 0852j): how far it goes each way until something touches, as its limits.

4 Motion > Joints, in the joint's box under Limits: **Find the limits**. Everything the joint moves (its parts, what rides on
them, the joints on top) goes along its axis against all other parts, from where the model stands now (``core/free_way``).
The answer becomes the joint's Min and Max – with 5 mm left when that is ticked – and one line under the button says which
parts meet.

Left out, because the app moves them itself or they bend: cylinders, the links of mechanisms, parts of joints that follow
this one, hoses, cables, drag chains, track parts (``gives``). A cutter may go into its workpiece.

The reading takes a moment here; the work is done in a thread (it asks Blender nothing), so the window stays alive, with Stop.
What was found last is session memory (``_S``), nothing of it is saved but the limits themselves.
"""

from __future__ import annotations

import contextlib
import threading

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import free_way as FW
from ..core import joint_ways as W
from ..core.words import plural
from . import build, joints, linkages, logic

_S: dict = {"job": None, "found": {}}           # "found": {(scene, joint): (Ways, the value it stood at, left out)}


MOST = 400                                      # pairs of parts looked at for what a slide runs on


class Stopped(Exception):
    """Raised in the thread by Stop."""


def gives(scene, j) -> set:
    """The names of what does not stand in the way of ``j``, with all that rides on it: the app moves it itself, or it
    bends."""
    from . import auto_joints, cylinders
    names = auto_joints._left_out(scene)
    out = [ob for ob in (scene.objects.get(n) for n in names) if ob is not None]
    for c in scene.fresing.cylinders:
        out += cylinders.members(c)
    for m in scene.fresing.mechanisms:
        out += linkages.members(m)
    out += [f.motion for f in joints.all_followers(scene, j)]
    return {ob.name for ob in out if ob is not None}


def _rides(parts, names: set) -> set:
    """The names of the ``parts`` that ride on one of ``names``: by what really carries them (a joint that sits on a part of
    this one too), not by the CAD tree."""
    memo: dict = {}
    for ob in parts:
        chain, p = [], ob
        while p is not None and p.name not in memo and p.name not in names:
            chain.append(p.name)
            p = build.above(p)
        on = p is not None and (p.name in names or memo[p.name])
        memo.update(dict.fromkeys(chain, on))
    return {ob.name for ob in parts if ob.name in names or memo.get(ob.name)}


def strokes(scene, j) -> list:
    """[(lowest, highest value of ``j``, name)] of the cylinders between what ``j`` moves and what stands still."""
    from . import cylinders
    out = []
    for c in scene.fresing.cylinders:
        if c.full_stroke <= 0.0 or not cylinders.is_valid(c):
            continue
        arm, _why = cylinders.arm_joint(scene, c)
        if arm is None or arm.name != j.name:
            continue
        with contextlib.suppress(RuntimeError):
            lo, hi = cylinders.drive(scene, c, j).values_for_range(c.closed_length, c.closed_length + c.full_stroke)
            out.append((lo, hi, c.name))
    return out


def in_stroke(scene, j, w: W.Ways) -> W.Ways:
    for lo, hi, name in strokes(scene, j):
        w = w.within(lo, hi, name, joints.get_value(j))
    return w


class Reading:
    """The joint and the parts as they stand now, ready for the thread. RuntimeError with the reason when there is
    nothing to work out."""

    def __init__(self, scene, j):
        from . import clash
        self.scene, self.joint = scene.name, j.name
        self.kind = FW.TURN if j.kind == "ROTATE" else FW.SLIDE
        self.at = joints.get_value(j)
        self.strokes = strokes(scene, j)
        parts = clash.objects(scene)
        moving = _rides(parts, {j.motion.name})
        out = _rides(parts, gives(scene, j))
        name = {ob.name: str(ob.get(build.PROP_NAME) or ob.name) for ob in parts}
        bends = {n: W.gives_way(n) for n in set(name.values())}
        self.left = sum(1 for ob in parts if ob.name in out or bends[name[ob.name]])
        mine = [ob for ob in parts if ob.name in moving and ob.name not in out]
        if mine and all(bends[name[ob.name]] for ob in mine):
            raise RuntimeError("Nothing to look at: what this joint moves bends or folds (a rope, a hose, a cover)")
        parts = [ob for ob in parts if ob.name not in out and not bends[name[ob.name]]]
        a, b = [ob for ob in parts if ob.name in moving], [ob for ob in parts if ob.name not in moving]
        if not a:
            raise RuntimeError("Nothing to look at: what this joint moves is moved by a cylinder, a mechanism or another joint")
        from ..core.clash_pairs import MeshStore
        self.store = MeshStore()
        with logic.awake(scene):
            o, d = joints.axis_world(j)
            self.per = j.frame.matrix_world.to_3x3().col[2].length or 1.0          # metres per unit of its value
            self.origin, self.direction = np.array(o, np.float64), np.array(d, np.float64)
            read: dict = {}

            def place(ob):
                me = ob.data
                if me.name not in read:
                    read[me.name] = clash._mesh_arrays(me)
                return FW.add(self.store, me.name, *read[me.name], np.array(ob.matrix_world, np.float64))
            self.moving, self.still = [place(ob) for ob in a], [place(ob) for ob in b]
        self.names = [name[ob.name] for ob in a], [name[ob.name] for ob in b]
        self.guides = self._guides(a, b) if self.kind == FW.SLIDE else ([], [])
        tools = set(clash.tools_of(scene))
        blocks = clash.workpieces(scene)
        self.skip = W.through(*self.names)
        for x, y, turn in ((a, b, False), (b, a, True)):
            ks = [k for k, ob in enumerate(y) if ob.name in blocks]
            cs = [k for k, ob in enumerate(x) if ob.name in tools] if ks else []
            self.skip |= {(k, c) if turn else (c, k) for c in cs for k in ks}

    def _guides(self, a, b) -> tuple:
        """What it may slide on: (parts, pairs) of the parts that lie against each other, for the thread."""
        from ..core import auto_contacts as AC
        from . import auto_joints
        self.size = AC.scale_of(np.array(a[0].matrix_world, np.float64))       # contacts are looked for in the drawn size
        lo, hi = [], []
        for ob in (*a, *b):
            M = self._drawn(ob)
            box = np.array(ob.bound_box, np.float64) @ M[:3, :3].T + M[:3, 3]
            lo.append(box.min(axis=0) * 1000.0)
            hi.append(box.max(axis=0) * 1000.0)
        pairs = [(i, k) for i, k in AC.near_pairs(np.array(lo), np.array(hi), AC.NEAR, range(len(a)))
                 if i < len(a) <= k][:MOST]
        parts, shapes = [None] * (len(a) + len(b)), {}
        for i in {i for p in pairs for i in p}:
            ob = (*a, *b)[i]
            if ob.data.name not in shapes:
                shapes[ob.data.name] = auto_joints.shape_of(ob.data)
            parts[i] = AC.Part(ob.name, str(ob.get(build.PROP_NAME) or ob.name), shapes[ob.data.name],
                               self._drawn(ob))
        return parts, pairs

    def _drawn(self, ob) -> np.ndarray:
        M = np.array(ob.matrix_world, np.float64)
        M[:3] /= self.size
        return M

    def _on_guides(self, w):
        from ..core import auto_contacts as AC
        parts, pairs = self.guides
        if not pairs:
            return w
        n = len(self.moving)
        found_ = W.guiding(AC.contacts(parts, pairs=pairs), self.direction, set(range(n)), set(range(n, len(parts))))
        return W.with_guides(w.sized(self.size), parts, self.direction, found_).sized(1.0 / self.size)

    def work(self, stop=None, tell=None) -> W.Ways:
        w = FW.free_way(self.kind, self.origin, self.direction, self.moving, self.still, self.store, stop, tell, self.skip)
        w = self._on_guides(W.Ways(self.kind, W.side(w.minus, *self.names), W.side(w.plus, *self.names))).sized(self.per)
        for lo, hi, name in self.strokes:
            w = w.within(lo, hi, name, self.at)
        return w


def check(scene, j) -> str:
    """'' or why the button cannot be used on ``j``."""
    if j is None or not joints.is_valid(j):
        return "Pick a joint first"
    if joints.is_motor(j):
        return "A motor turns without end: it has no limits"
    m = linkages.drives(scene, j)
    if m is not None:
        return f"It drives the mechanism '{m.name}': its limits are how far the links reach"
    from . import platforms
    if platforms.of_joint(scene, j) is not None:              # task 0857e
        return "It moves a platform on cylinders: its limits are how far their strokes reach, and the app set them"
    from . import swashplate
    if swashplate.of_joint(scene, j) is not None and not j.follows and str(j.motion[swashplate.TAG]).endswith(("height", "tilt_x", "tilt_y")):
        return "It moves a swashplate: its limits are how far its links and cylinders reach, and the app set them"      # task 0857g
    from . import loops
    ring = loops.plan(scene).ring_of(j.name) if loops.active(scene) else None      # task 0857f
    if loops.is_worked(j):
        return loops.why_not(scene, j)
    if ring is not None and j.name in ring.lp._used:
        return "It moves a closed ring: its limits are how far the ring reaches, and the app stops there by itself"
    if j.follows:
        return f"It follows '{j.follows}': find the limits of that joint"
    return ""


def find(scene, j) -> W.Ways:
    """Work it out at once (a script, tests, the PC check). Nothing is changed. RuntimeError with the reason."""
    why = check(scene, j)
    if why:
        raise RuntimeError(why)
    r = Reading(scene, j)
    w = r.work()
    _keep(j, w, r)
    return w


def _state(j) -> tuple:
    return (j.motion.session_uid if j.motion is not None else 0, bool(j.use_limits), *(round(v, 6) for v in joints.limits(j) or ()))


def _keep(j, w, r) -> None:
    _S["found"][(j.id_data.name, j.name)] = (w, r.at, r.left, _state(j))


def apply(scene, j, leave: float = 0.0) -> str:
    """Set what was found as ``j``'s limits (the undo step is the caller's). Returns the line for the status."""
    key = (scene.name, j.name)
    w, at, left, _was = _S["found"][key]
    lim = w.limits(leave, at, joints.limits(j) if j.use_limits else None)
    if lim is None:
        return f"'{j.name}': {w.text(at=at)}. " + ("Its limits stay as they were" if j.use_limits else "It got no limits")
    joints.set_limits(j, *lim)
    _S["found"][key] = (w, at, left, _state(j))
    return f"Limits of '{j.name}': {w.text(leave, at)}"


def found(scene, j):
    """(Ways, the value the joint stood at, how many parts were left out) of the last look at ``j``, or None: another
    joint of that name, or its limits are others by now (typed, undone)."""
    got = _S["found"].get((scene.name, j.name))
    return got[:3] if got is not None and got[3] == _state(j) else None


# ------------------------------------------------------------------------------------------------ the job

def start(scene, j) -> None:
    """Begin in a thread. RuntimeError with the reason."""
    why = check(scene, j)
    if why:
        raise RuntimeError(why)
    r = Reading(scene, j)
    job = {"reading": r, "stop": False, "share": 0.0, "result": None, "error": ""}

    def stop():
        if job["stop"]:
            raise Stopped

    def work():
        try:
            job["result"] = r.work(stop, lambda x: job.update(share=x))
        except Stopped:
            pass
        except Exception as exc:  # noqa: BLE001 - said in the panel
            job["error"] = f"{type(exc).__name__}: {exc}"
    job["thread"] = threading.Thread(target=work, daemon=True)
    _S["job"] = job
    job["thread"].start()


def running(j=None) -> bool:
    """A look is going on (at ``j``)."""
    job = _S["job"]
    return job is not None and (j is None or job["reading"].joint == j.name)


def progress() -> float:
    return float(_S["job"]["share"]) if _S["job"] is not None else 0.0


def stop() -> None:
    if _S["job"] is not None:
        _S["job"]["stop"] = True


def ready() -> bool:
    return _S["job"] is None or not _S["job"]["thread"].is_alive()


def take() -> tuple:
    """The finished job: (its scene, the joint, '' or what went wrong: "stopped", "gone"). The answer is kept for ``apply``."""
    job, _S["job"] = _S["job"], None
    if job is None or job["stop"]:
        return None, None, "stopped"
    r = job["reading"]
    scene = bpy.data.scenes.get(r.scene)
    j = scene.fresing.joints.get(r.joint) if scene is not None else None
    if job["result"] is None:
        return scene, j, job["error"] or "it gave no answer"
    if j is None or not joints.is_valid(j):
        return scene, None, "gone"
    _keep(j, job["result"], r)
    return scene, j, ""


def left_words(n: int) -> str:
    return f"{plural(n, 'part')} left out (they bend, or move by themselves)" if n else ""


# ------------------------------------------------------------------------------------------------ register

@persistent
def _on_load(*_args) -> None:
    stop()
    _S["job"] = None
    _S["found"].clear()


def register() -> None:
    if _on_load not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(_on_load)


def unregister() -> None:
    stop()
    with contextlib.suppress(ValueError):
        bpy.app.handlers.load_pre.remove(_on_load)
