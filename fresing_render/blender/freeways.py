"""Realistic take-apart (task 0480i): the pieces of an exploded view's target read as triangles, the free ways worked
out (``core/freeways.py``, in helper processes for a big sub-assembly: ``core/freeways_pool.py``), the answer kept.

* **What is read**: the target's branch from the CAD places (``xviews.cad_local`` down the branch, task 0551b – never
  where the pieces stand now: a view, a pose or a joint does not change the answer), in the target's own frame. Each part is a
  piece (a merged object as a whole); a sub-assembly whose row says "Leaves together with" itself is one piece with its
  whole branch; pieces whose rows name the same group leave as one. Hidden and left-out parts are not read.
* **The answer is derived** (never saved): kept per structure and per what changes it – the target, the rows' Keep in
  place and groups. Another spread only changes the distances (``freeways.respread``). After a load or a model update
  it is worked out again when asked.
* **Where it goes**: ``offsets`` turns each piece's way x distance into its CAD parent's frame (a row of a view is in
  that frame), ``windows`` gives each piece its round's window; ``blender/xviews.plan`` takes both.
* **Big targets**: Explode on a target with many pieces runs ``fresing.xv_realistic`` – a modal job with a progress
  line and Cancel in the window; the helpers do the ray tests, Blender's own work (reading the meshes) stays here.
"""

from __future__ import annotations

import time

import bpy
import numpy as np

from ..core import fasteners
from ..core import freeways as F
from ..core import freeways_pool
from . import build, longjob

STATS: dict = {}            # the last work-out: seconds, pieces, rounds, stays, helpers (tests, the Heavy line, report)
SYNC_PIECES = 400           # fewer pieces: worked out at once when asked (no job), even in the window

_C: dict = {"key": None, "result": None, "meta": None, "job": None}


def forget() -> None:
    _C["key"] = None
    _C["result"] = None
    _C["meta"] = None


# ---------------------------------------------------------------------------
# the pieces
# ---------------------------------------------------------------------------

def _mat(m) -> np.ndarray:
    return np.array(m, float)


def _visible(ob) -> bool:
    try:
        return not ob.hide_viewport and not ob.hide_get()
    except (RuntimeError, ReferenceError):
        return not ob.hide_viewport


def _mesh_arrays(ob, cache: dict):
    """(points (n, 3) in the object's own frame, triangles (m, 3)) of its mesh, read once per mesh."""
    me = ob.data
    key = me.name_full if me is not None else None
    if key in cache:
        return cache[key]
    if me is None or not len(me.polygons):
        cache[key] = None
        return None
    n = len(me.vertices)
    co = np.empty(n * 3, np.float64)
    me.vertices.foreach_get("co", co)
    me.calc_loop_triangles()
    tri = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", tri)
    cache[key] = (co.reshape(-1, 3), tri.reshape(-1, 3))
    return cache[key]


class Meta:
    """What a piece is in the scene: its uid, the objects it moves (``members``), each object's place in the target's
    frame, and its name for the window."""

    def __init__(self):
        self.pieces: list = []          # F.Piece
        self.members: dict = {}         # piece uid -> [uid of each object the offset goes to]
        self.piece_of: dict = {}        # object uid (every object read, members and below) -> piece uid
        self.frame: dict = {}           # object uid -> its CAD parent's frame in the target's frame (4 x 4)
        self.names: dict = {}           # piece uid -> words


def read(scene, view, mdl=None) -> Meta:
    """The pieces of ``view``'s target (see the module's text)."""
    from . import xviews
    mdl = mdl or xviews.model(scene)
    meta = Meta()
    target = mdl.target(scene, view)
    if target is None:
        return meta
    rows = {r.uid: r for r in view.parts}
    cache: dict = {}
    acc: dict = {}                       # piece uid -> {"pts", "tris", "n", "axis", "fast", "keep", "name"}

    def add_mesh(key, ob, M):
        if ob.type != "MESH" or not _visible(ob):
            return
        arr = _mesh_arrays(ob, cache)
        if arr is None:
            return
        co, tri = arr
        a = acc[key]
        a["pts"].append((co @ M[:3, :3].T + M[:3, 3]).astype(np.float32))      # (the solver keeps 32 bits)
        a["tris"].append(tri + np.int32(a["n"]))
        a["n"] += len(co)

    def new_piece(key, name, keep=False, fast=False, axis=None):
        if key not in acc:
            acc[key] = {"pts": [], "tris": [], "n": 0, "axis": axis, "fast": fast, "keep": keep, "name": name}
            meta.members[key] = []
        else:
            acc[key]["keep"] = acc[key]["keep"] or keep
        return acc[key]

    def branch(ob, M, key):
        """``ob`` and everything below it into piece ``key``."""
        meta.piece_of[xviews.uid_of(ob)] = key
        add_mesh(key, ob, M)
        if xviews.is_merged(ob):
            return
        for c in mdl.kids(ob):
            branch(c, M @ _mat(xviews.cad_local(c)), key)

    stack = [(target, np.eye(4))]
    while stack:
        ob, M = stack.pop()
        if xviews.is_merged(ob) and ob is not target:
            continue
        for c in mdl.kids(ob):
            uid = xviews.uid_of(c)
            Mc = M @ _mat(xviews.cad_local(c))
            meta.frame[uid] = M
            r = rows.get(uid)
            group = r.together if r is not None and r.together else ""
            keep = bool(r is not None and r.keep)
            assembly = c.get(build.PROP_KIND) == "assembly"
            if group:
                new_piece(group, xviews.name_of(mdl.by_uid.get(group) or c), keep=keep)
                meta.members[group].append(uid)
                branch(c, Mc, group)
            elif not assembly or xviews.is_merged(c) or c.type == "MESH":
                axis = None
                a = xviews.axis_of(c)
                if a is not None:
                    axis = (Mc[:3, :3] @ a[0] + Mc[:3, 3], Mc[:3, :3] @ a[1])
                name = xviews.name_of(c)
                new_piece(uid, name, keep=keep, fast=fasteners.parse(str(name)) is not None and not assembly,
                          axis=axis)
                meta.members[uid].append(uid)
                branch(c, Mc, uid)
            else:
                stack.append((c, Mc))
    for key, a in acc.items():
        if not a["pts"]:
            continue
        ax = a["axis"]
        if ax is not None:
            d = np.asarray(ax[1], float)
            nd = float(np.linalg.norm(d))
            ax = (np.asarray(ax[0], float), d / nd) if nd > 1e-12 else None
        meta.pieces.append(F.Piece(key, np.concatenate(a["pts"]), np.concatenate(a["tris"]), axis=ax,
                                   fastener=a["fast"] and len(meta.members[key]) == 1, keep=a["keep"],
                                   name=a["name"]))
        meta.names[key] = a["name"]
    own = meta.piece_of.get(view.start) if view.start else None
    k = next((i for i, p in enumerate(meta.pieces) if p.uid == own), None)
    F.stand(meta.pieces, _up(mdl, target), k)
    return meta


def _up(mdl, target) -> tuple:
    """Up as seen in the target's frame in the CAD pose (rounded: part of the answer's key)."""
    from . import logic, xviews
    M, ob = np.eye(3), target
    while ob is not None and not ob.get(build.PROP_ROOT):
        up = build.logical_parent(ob)
        if up is None:
            break
        M, ob = _mat(xviews.cad_local(ob))[:3, :3] @ M, up
    if ob is not None:
        M = _mat(logic.world(ob))[:3, :3] @ M
    z = M.T @ np.array((0.0, 0.0, 1.0))
    z = z / (float(np.linalg.norm(z)) or 1.0)
    return tuple(round(float(c), 3) + 0.0 for c in z)


# ---------------------------------------------------------------------------
# the answer
# ---------------------------------------------------------------------------

def _key(scene, view, mdl) -> tuple:
    target = mdl.target(scene, view)
    return (mdl.sig(), view.target, view.start, None if target is None else _up(mdl, target), tuple(sorted((r.uid, bool(r.keep), r.together) for r in view.parts
                                                 if r.keep or r.together)))


def ready(scene, view) -> bool:
    from . import xviews
    try:
        return _C["result"] is not None and _C["key"] == _key(scene, view, xviews.model(scene))
    except ReferenceError:
        return False


def running() -> bool:
    return _C["job"] is not None


def progress() -> float:
    j = _C["job"]
    return float(j.get("progress", 0.0)) if j else 0.0


def steps(scene, view, helpers: int | None = None):
    """Works the view's take-apart out (a generator: yields progress 0 … 1) and keeps it."""
    from . import xviews
    t0 = time.perf_counter()
    mdl = xviews.model(scene)
    key = _key(scene, view, mdl)
    meta = read(scene, view, mdl)
    t_read = time.perf_counter() - t0
    yield 0.02
    exe = None
    try:
        from .. import winexe
        b = bpy.app.binary_path
        exe = b if b and winexe.is_blender_program(b) else None
    except Exception:  # noqa: BLE001
        exe = None
    job = _C["job"] if _C["job"] is not None else {}
    res = yield from freeways_pool.solve_steps(meta.pieces, view.spread, helpers=helpers, blender=exe,
                                               progress=lambda f: 0.02 + 0.98 * f, pool_out=job)
    _C["key"], _C["result"], _C["meta"] = key, res, meta
    c = res.counts()
    STATS.clear()
    STATS.update({"seconds": time.perf_counter() - t0, "read_s": t_read, "solve_s": res.stats.get("seconds", 0.0),
                  "pieces": len(meta.pieces), "rounds": res.rounds, "out": c["out"], "stays": c["stays"],
                  "kept": c["keep"], "helpers": res.stats.get("helpers", 0),
                  "by_helpers": res.stats.get("by_helpers", 0), "tests": res.stats.get("tests", 0),
                  "triangles": freeways_pool.triangles(meta.pieces)})
    for p in meta.pieces:                # the triangles are not needed once the answer is known (memory)
        p.points, p.tris = p.points[:0], p.tris[:0]
    return res


def result(scene, view, compute: bool = True):
    """The view's take-apart (``freeways.Result``) at its spread, worked out here when not kept (``compute``)."""
    if not ready(scene, view):
        if not compute or running():
            return None
        gen = steps(scene, view)
        while True:
            try:
                next(gen)
            except StopIteration:
                break
    res = _C["result"]
    if res is not None and abs(getattr(res, "spread", view.spread) - view.spread) > 1e-12:
        ctx = getattr(res, "_ctx", None)
        if ctx is not None and not ctx[0].armed:       # a big one: its triangles are read again (task 1000a)
            pieces = read(scene, view).pieces
            if ctx[0].arm(pieces):
                pieces = None
        out = F.respread(res, view.spread)
        if ctx is not None and ctx[0].triangles() > F.KEEP_TRIS:
            ctx[0].slim()
        res = _C["result"] = out
    return res


def big(scene, view) -> bool:
    """Worth a job with progress and Cancel (many pieces) rather than at once."""
    from . import xviews
    mdl = xviews.model(scene)
    target = mdl.target(scene, view)
    if target is None:
        return False
    n, stack = 0, [target]
    while stack and n <= SYNC_PIECES:
        ob = stack.pop()
        for c in mdl.kids(ob):
            n += 1
            stack.append(c)
    return n > SYNC_PIECES


def offsets(scene, view, compute: bool = True) -> tuple:
    """({object uid: offset in its CAD parent's frame (3 floats)}, {object uid: window (start, end)}) of the view's
    take-apart; empty when it is not worked out (and not ``compute``)."""
    res = result(scene, view, compute=compute)
    meta = _C["meta"]
    if res is None or meta is None:
        return {}, {}
    offs, wins = {}, {}
    for a in res.answers:
        if a.status != "out":
            continue
        o = a.offset
        for uid in meta.members.get(a.uid, ()):
            M = meta.frame.get(uid)
            R = np.eye(3) if M is None else np.asarray(M, float)[:3, :3]
            offs[uid] = np.linalg.solve(R, o)
            wins[uid] = a.window
    return offs, wins


def answer_of(scene, view, uid: str):
    """(the piece's answer, its name, the names of what blocks it) for the piece the object ``uid`` is or sits in, or
    None (not worked out, or a sub-assembly whose parts leave one by one)."""
    if not ready(scene, view):
        return None
    meta = _C["meta"]
    key = meta.piece_of.get(uid)
    if key is None:
        return None
    res = result(scene, view, compute=False)
    a = res.by_uid().get(key) if res is not None else None
    if a is None:
        return None
    return a, meta.names.get(key, key), [meta.names.get(b, b) for b in a.blocked_by]


def summary(scene, view) -> str:
    """One line for the window: pieces out, rounds, stays."""
    from ..core.words import plural
    if running():
        return f"Working out the ways out … {progress() * 100:.0f} %"
    if not ready(scene, view):
        return "Press Explode to work out each piece's way out"
    res = result(scene, view, compute=False)
    c = res.counts()
    s = f"{plural(c['out'], 'piece')} out in {plural(res.rounds, 'round')}"
    if c["stays"]:
        s += f" · {c['stays']} with no way out (they stay)"
    return s


def touch_line(scene, view) -> tuple:
    """(words, icon) of the window's line about pairs that go through each other on the way (task 1000a) – asked for
    here, worked out a moment later, never in the draw."""
    from . import xview_touch
    if running() or not ready(scene, view):
        return "Tested along the way after Explode", "BLANK1"
    got = xview_touch.known(scene, view)
    if got is None:
        xview_touch.ask(scene, view)
        return "Testing the pieces along the way …", "BLANK1"
    return (xview_touch.words(got), "ERROR") if got else ("Nothing goes through anything on the way", "CHECKMARK")


def words(a, name: str, blockers: list) -> str:
    """The piece's row in words: its way and window, or why it stays."""
    if a.status == "base":
        return f"{name} stays: the assembly starts with it, the others leave it"
    if a.status == "keep":
        return f"{name} is kept in place"
    if a.status == "stays":
        by = ", ".join(blockers[:2]) + (" …" if len(blockers) > 2 else "")
        return f"{name}: no way out – stays" + (f" (blocked by {by})" if by else "")
    lo, hi = a.window
    return f"{name}: {a.text}, {a.distance * 1000:.0f} mm, {lo * 100:.0f}–{hi * 100:.0f} % of the slider"


# ---------------------------------------------------------------------------
# the job (big targets): progress and Cancel in the window
# ---------------------------------------------------------------------------

def _on_undo(*_args):
    """Task 0685 (review 0667 anim #5, the 0565 rule; owner's pick 0670 #2: a running job ends itself at an undo): an undo
    or redo the job cannot see as a key (Edit > Undo) cancels it – it stops at its next tick, writes nothing and pushes no
    step of its own, so the redo stays. Before 0685 the job went on, placed its pieces on the undone state and its own
    step wiped the redo (the step before Explode was lost). Only hooked while the job runs."""
    if _C["job"] is not None:
        _C["job"]["cancel"] = True


def _hook(on: bool) -> None:
    for h in (bpy.app.handlers.undo_pre, bpy.app.handlers.redo_pre):
        if on and _on_undo not in h:
            h.append(_on_undo)
        elif not on and _on_undo in h:
            h.remove(_on_undo)


class FRESING_OT_xv_realistic(bpy.types.Operator):
    """Works out each piece's own way out and the order they leave in, then shows the realistic take-apart at 100 %.
    On a big sub-assembly it runs in the background (helper programs) with a progress line: Esc or Cancel stops it, and
    Ctrl+Z stops it and undoes"""
    bl_idname = "fresing.xv_realistic"
    bl_label = "Work out the ways out"
    bl_options = {"REGISTER", "UNDO"}

    _timer = None
    _gen = None

    @classmethod
    def poll(cls, context):
        from . import xviews
        scene = getattr(context, "scene", None)
        if scene is None or not hasattr(scene, "fresing") or running():
            return False
        v = xviews.active_view(scene)
        return v is not None and v.kind == "REALISTIC"

    def execute(self, context):
        from . import xviews
        scene = context.scene
        v = xviews.active_view(scene)
        forget()
        result(scene, v)
        n = xviews.explode(scene, v)
        xviews.redraw()
        self.report({"INFO"}, summary(scene, v) + f" ({n} placed)")
        return {"FINISHED"}

    def invoke(self, context, event):
        from . import xviews
        scene = context.scene
        v = xviews.active_view(scene)
        if bpy.app.background or not big(scene, v):
            return self.execute(context)
        forget()
        _C["job"] = {"progress": 0.0, "view": v.name}
        self._gen = steps(scene, v)
        _hook(True)
        wm = context.window_manager
        self._timer = wm.event_timer_add(0.05, window=context.window)
        wm.modal_handler_add(self)
        xviews.redraw()
        return {"RUNNING_MODAL"}

    def modal(self, context, event):
        from . import xviews
        if event.type == "ESC" or _C["job"] is None or _C["job"].get("cancel"):
            return self._stop(context, cancelled=True)
        if longjob.is_undo(event):          # task 0685: Ctrl+Z / Ctrl+Shift+Z ends the job (nothing written), then undoes
            self._stop(context, cancelled=True)
            self.report({"INFO"}, "Stopped working out the ways out (undo)")
            return {"CANCELLED", "PASS_THROUGH"}
        if event.type != "TIMER":
            return {"PASS_THROUGH"}
        t = time.perf_counter()
        try:
            while time.perf_counter() - t < 0.04:          # a few steps per tick: the window stays live
                _C["job"]["progress"] = float(next(self._gen))
        except StopIteration:
            self._stop(context)
            scene = context.scene
            v = xviews.active_view(scene)
            n = xviews.explode(scene, v) if v is not None else 0
            self.report({"INFO"}, summary(scene, v) + f" ({n} placed)" if v is not None else "Done")
            xviews.redraw()
            return {"FINISHED"}
        except Exception as exc:  # noqa: BLE001 - a failed work-out says so and stops
            self._stop(context, cancelled=True)
            self.report({"ERROR"}, f"The ways out could not be worked out: {exc}")
            return {"CANCELLED"}
        xviews.redraw()
        return {"RUNNING_MODAL"}

    def _stop(self, context, cancelled: bool = False):
        from . import xviews
        job = _C["job"] or {}
        pool = job.get("pool")
        if pool is not None:
            pool.close()
        if self._gen is not None:
            self._gen.close()
            self._gen = None
        if self._timer is not None:
            context.window_manager.event_timer_remove(self._timer)
            self._timer = None
        _C["job"] = None
        _hook(False)
        xviews.redraw()
        return {"CANCELLED"} if cancelled else {"FINISHED"}


class FRESING_OT_xv_realistic_cancel(bpy.types.Operator):
    """Stops working out the ways out (the view stays as it was)"""
    bl_idname = "fresing.xv_realistic_cancel"
    bl_label = "Cancel"
    bl_options = {"INTERNAL"}

    @classmethod
    def poll(cls, context):
        return running()

    def execute(self, context):
        if _C["job"] is not None:
            _C["job"]["cancel"] = True
        return {"FINISHED"}


class FRESING_OT_xv_together(bpy.types.Operator):
    """This piece leaves together with another piece, as one: pick it in the list (type to search). "On its own" lets
    it leave by itself again; a sub-assembly can leave as one"""
    bl_idname = "fresing.xv_together"
    bl_label = "Leaves together with…"
    bl_options = {"REGISTER", "UNDO"}
    bl_property = "pick"

    def _items(self, context):
        return _together_items(context)

    pick: bpy.props.EnumProperty(name="Leaves together with", items=_items,
                                 description="The piece this one leaves with")

    @classmethod
    def poll(cls, context):
        from . import xviews
        v = xviews.active_view(context.scene)
        if v is None or v.kind != "REALISTIC" or not context.window_manager.fresing_xv.current:
            cls.poll_message_set("Pick Realistic take-apart and click a piece first")
            return False
        return True

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        from . import xviews
        scene = context.scene
        v = xviews.active_view(scene)
        uid = context.window_manager.fresing_xv.current
        set_together(scene, v, uid, self.pick)
        xviews.show(scene)
        xviews.redraw()
        return {"FINISHED"}


class FRESING_OT_xv_start(bpy.types.Operator):
    """What the assembly starts with: this piece stays while the others leave, and it is step 1 of the assembly
    instructions. The app fills in what the machine stands on. Pick another in the list (type to search); the order is
    worked out again"""
    bl_idname = "fresing.xv_start"
    bl_label = "Starts with…"
    bl_options = {"REGISTER", "UNDO"}
    bl_property = "pick"

    def _items(self, context):
        return _start_items(context)

    pick: bpy.props.EnumProperty(name="Starts with", items=_items, description="The piece the assembly starts with")

    @classmethod
    def poll(cls, context):
        from . import xviews
        v = xviews.active_view(context.scene)
        if v is None or v.kind != "REALISTIC":
            cls.poll_message_set("Pick the kind Realistic take-apart first")
            return False
        if running():
            cls.poll_message_set("The ways out are being worked out: wait for it, or Cancel")
            return False
        return True

    def invoke(self, context, event):
        context.window_manager.invoke_search_popup(self)
        return {"RUNNING_MODAL"}

    def execute(self, context):
        from . import xviews
        scene = context.scene
        v = xviews.active_view(scene)
        v.start = "" if self.pick == "AUTO" else self.pick
        if big(scene, v) and not bpy.app.background:
            bpy.ops.fresing.xv_realistic("INVOKE_DEFAULT")      # (its own progress line and Cancel)
        else:
            xviews.show(scene)
        xviews.redraw()
        return {"FINISHED"}


def start_text(scene, view) -> str:
    """The "Starts with" button's words: the piece the assembly starts with."""
    from . import xviews
    if ready(scene, view):
        for a in _C["result"].answers:
            if a.status == "base":
                return f"Starts with: {_C['meta'].names.get(a.uid, a.uid)}"
    ob = xviews.model(scene).by_uid.get(view.start) if view.start else None
    return f"Starts with: {xviews.name_of(ob)}" if ob is not None else "Starts with: what it stands on"


_STARTS: list = []


def _start_items(context):
    from . import xviews
    scene = context.scene
    v = xviews.active_view(scene)
    items = [("AUTO", "Filled in by the app: what it stands on", "The widest piece that stands on the ground")]
    mdl = xviews.model(scene)
    target = mdl.target(scene, v) if v is not None else None
    cur = mdl.by_uid.get(context.window_manager.fresing_xv.current)
    todo = ([cur] if cur is not None else []) + (list(mdl.kids(target)) if target is not None else [])
    seen = set()
    while todo and len(items) < 2000:
        o = todo.pop(0)
        u = xviews.uid_of(o)
        if u in seen:
            continue
        if o.type == "MESH":
            seen.add(u)
            items.append((u, xviews.name_of(o) + (" (clicked)" if o is cur else ""), "The assembly starts with this one"))
        if not xviews.is_merged(o):
            todo.extend(mdl.kids(o))
    _STARTS[:] = items
    return _STARTS


_ITEMS: list = []           # Blender needs the enum's strings kept alive


def _together_items(context):
    from . import xviews
    scene = context.scene
    v = xviews.active_view(scene)
    uid = context.window_manager.fresing_xv.current
    items = [("ALONE", "On its own", "It leaves by itself")]
    mdl = xviews.model(scene)
    cur = mdl.by_uid.get(uid)
    if cur is not None and cur.get(build.PROP_KIND) == "assembly":
        items.append(("SELF", f"As one: all of {xviews.name_of(cur)}", "The sub-assembly leaves as one piece"))
    target = mdl.target(scene, v) if v is not None else None
    seen = set()
    if target is not None:
        stack = list(mdl.kids(target))
        while stack and len(items) < 2000:
            o = stack.pop(0)
            u = xviews.uid_of(o)
            if u != uid and u not in seen:
                seen.add(u)
                items.append((u, xviews.name_of(o), "Leaves together with this one"))
            stack.extend(mdl.kids(o))
    _ITEMS[:] = items
    return _ITEMS


def set_together(scene, view, uid: str, pick: str) -> None:
    """``uid`` leaves on its own (``ALONE``), as one sub-assembly (``SELF``), or together with ``pick`` (its group, or
    a new group named after it)."""
    from . import xviews
    r = xviews.row_of(view, uid)
    if pick == "ALONE":
        if r is not None:
            r.together = ""
            if r.order_only and not r.win_set:
                view.parts.remove(list(view.parts).index(r))
        return
    if r is None:
        r = xviews.row_of(view, uid, make=True)
        r.order_only = True
    if pick == "SELF":
        r.together = uid
        return
    other = xviews.row_of(view, pick)
    group = other.together if other is not None and other.together else pick
    if other is None:
        other = xviews.row_of(view, pick, make=True)
        other.order_only = True
    other.together = group
    r.together = group


CLASSES = (FRESING_OT_xv_realistic, FRESING_OT_xv_realistic_cancel, FRESING_OT_xv_together, FRESING_OT_xv_start)



def together_text(scene, view, uid: str) -> str:
    """The "Leaves together with…" button's words for piece ``uid``."""
    from . import xviews
    r = xviews.row_of(view, uid)
    g = r.together if r is not None else ""
    if not g:
        return "Leaves together with…"
    if g == uid:
        return "Leaves as one"
    n = sum(1 for p in view.parts if p.together == g and p.uid != uid)
    ob = xviews.model(scene).by_uid.get(g)
    who = xviews.name_of(ob) if ob is not None and g != uid else "its group"
    return f"Leaves with {who[:18]}" + (f" (+{n - 1})" if n > 1 else "")
