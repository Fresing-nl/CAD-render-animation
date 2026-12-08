"""Exploded views (task 0480c, study 0480, the owner's idea of 3 Dec 2026): apply a view, the click, the overlay.

* **The saved choices** are ``scene.fresing.exploded_views`` (``props.FRExplodedView``: name, target uid – '' = the
  whole model –, kind, spread, rows) – never a place. The places shown are derived: worked out by ``core/xviews.plan``
  from the CAD (rest) places every time, put into the pieces' ``matrix_basis`` by ``show``, and put back by ``reset``
  (also round a save: the file keeps the places the pieces had before the view moved them).
* **The window's state** (which piece was clicked, which level the row is about, the Shown slider) lives on the window
  manager (``FRXVWindow``) – the project never keeps it.
* **Only the view's pieces are touched** (the owner's big-model rule, 1 Dec): one map of the model per structure (the
  kept part tree, ``logic.cached_tree``), the plan walks the target's own branch. Above ``BIG`` objects a drag and the
  Shown slider move a **drawn stand-in** and the real pieces only when the mouse is let go (study 0480: 0.33 s per
  change on 101,782 objects is Blender's own floor).
* **The click** (owner's pick X1): the app's own pick rule, one call (``context_menu.target_of``) – never a copy, so
  the app-wide change the owner wants later reaches this window by itself.
* **The overlay**: the piece the window's row is about, tinted whole in the highlight colour through 0477a's
  ``tint_draw`` (its triangles once, in the piece's own frame, drawn with the piece's matrix – also the matrix of the
  drag in progress), and its round axis as the yellow line. While the window is open Blender's orange outline of the
  selection is off in the main window's 3D views (put back when it closes, and round a save).

A piece's place: ``T(offset x shown) @ rest`` in its CAD parent's frame (``core/xviews.local_at``). A part a joint
carries sits under the joint's empties: its offset is turned into the frame of its Blender parent (``_conj``).
"""

from __future__ import annotations

import time

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import FloatProperty, StringProperty
from mathutils import Matrix, Vector

from ..core import xviews as X
from . import build, logic

BIG = 20_000                 # above this many objects in the scene: drag and slider move a drawn stand-in (study 0480)
SETTLE = 0.35                # s without a slider change before the real pieces follow on a big model
STATS: dict = {}             # timings of the last operations (tests, the Heavy line, the report)

_S: dict = {
    "model": None,           # Model of the current structure
    "plan": None,            # {uid: (Vector offset, why)} of the active view
    "key": None,             # what the plan was made from
    "touched": {},           # {uid: Matrix} – the matrix_basis a piece had before a view moved it
    "put": {},               # {uid: Matrix} – the matrix_basis the view gave it (to see whether something moved it since)
    "drag": None,            # {"uid", "world": Matrix} while a drag runs (the overlay draws this matrix)
    "stand": None,           # {"shown": s, "since": t} while the slider waits on a big model
    "outline": {},           # {space pointer: (space, was)} – Blender's selection outline, put back on close
    "draw": None,            # draw handler
    "batch": {"key": None, "batch": None, "axis": None},
    "saved": None,           # round a save: what was shown
    "windows": {},           # {uid: (start, end)} – each piece's part of the slider (task 0480i: Realistic)
}
_OWNER = object()


# ---------------------------------------------------------------------------
# the window's state (window manager, never saved with a project)
# ---------------------------------------------------------------------------

def locked(scene=None) -> bool:
    """Task 0480g (review 0551, 0480c #3): the Client view's lock is on for this project – nothing in the Exploded
    views window may change it then (its fields are properties, not operators: the lock's ``poll`` never sees them)."""
    from . import lock
    if not lock.ON[0]:
        return False
    try:
        return lock.scene_locked(bpy.context)
    except Exception:  # noqa: BLE001 - when unsure, locked
        return True


def _shown_changed(self, context):
    if _S.get("quiet"):
        _S["win_shown"] = self.shown
        return
    if locked(context.scene):                  # task 0480g: the window's Shown moves nothing in the Client view
        _S["quiet"] = True
        try:
            self.shown = _S.get("win_shown", 100.0)
        finally:
            _S["quiet"] = False
        return
    _S["win_shown"] = self.shown
    slide(context.scene, self.shown / 100.0)


def _mm_get(i):
    def get(self):
        scene = bpy.context.scene
        o = current_offset(scene)
        return o[i] * 1000.0 if o is not None else 0.0
    return get


def _mm_set(i):
    def set_(self, value):
        scene = bpy.context.scene
        if locked(scene):                      # task 0480g: typed mm write a row – never with the lock on
            return
        o = current_offset(scene)
        if o is None:
            return
        o = Vector(o)
        o[i] = value / 1000.0
        uid = state().current
        if uid:
            move_piece(scene, uid, o, store=True)
            redraw()
            _undo_later("Move a piece")
    return set_


def _undo_later(text: str) -> None:
    """A field of the window (it lives on the window manager, which Blender's undo leaves out) changed the project:
    one undo step for it, pushed once the field's edit has ended (Ctrl+Z puts the piece back)."""
    if bpy.app.background or _S.get("undo_pending"):
        return
    _S["undo_pending"] = True

    def push():
        _S["undo_pending"] = False
        try:
            from . import ops_setup
            win, area, region = ops_setup.main_view(bpy.context)
            if win is not None:
                with bpy.context.temp_override(window=win, screen=win.screen, area=area, region=region):
                    bpy.ops.ed.undo_push(message=text)
        except Exception as exc:  # noqa: BLE001 - a timer never fails loudly
            print("Fresing Render (exploded views):", exc)
        return None
    bpy.app.timers.register(push, first_interval=0.05)


def _win_get(i):
    def get(self):
        w = window_of(bpy.context.scene, state().current)
        return (w[i] if w is not None else float(i)) * 100.0
    return get


def _win_set(i):
    def set_(self, value):
        scene = bpy.context.scene
        if locked(scene):                      # task 0480g: never a row with the lock on
            return
        view = active_view(scene)
        uid = state().current
        if view is None or not uid:
            return
        w = list(window_of(scene, uid) or (0.0, 1.0))
        w[i] = max(0.0, min(1.0, value / 100.0))
        r = row_of(view, uid)
        if r is None:
            r = row_of(view, uid, make=True)
            r.order_only = True
        r.win_set = True
        r.win_start, r.win_end = min(w) * 100.0, max(w) * 100.0
        show(scene)
        redraw()
        _undo_later("Window of a piece")
    return set_


class FRXVWindow(bpy.types.PropertyGroup):
    """The Exploded views window's own state (task 0480c): not a choice of the project."""
    shown: FloatProperty(name="Shown", default=100.0, min=0.0, max=100.0, subtype="PERCENTAGE", precision=0,
                         update=_shown_changed,
                         description="How far the exploded view is shown: 0 % = every piece where the CAD file has "
                                     "it, 100 % = the exploded view. Only the window's preview – the view itself "
                                     "keeps its places")
    clicked: StringProperty(description="The part clicked last in the 3D view")
    current: StringProperty(description="The piece the window's row is about: the clicked part or one of its levels")
    x_mm: FloatProperty(name="X", get=_mm_get(0), set=_mm_set(0), precision=1, step=100,
                        description="This piece's distance from its CAD place along its sub-assembly's X, in mm. "
                                    "Type a number to place it exactly")
    y_mm: FloatProperty(name="Y", get=_mm_get(1), set=_mm_set(1), precision=1, step=100,
                        description="This piece's distance from its CAD place along its sub-assembly's Y, in mm. "
                                    "Type a number to place it exactly")
    z_mm: FloatProperty(name="Z", get=_mm_get(2), set=_mm_set(2), precision=1, step=100,
                        description="This piece's distance from its CAD place along its sub-assembly's Z, in mm. "
                                    "Type a number to place it exactly")
    win_from: FloatProperty(name="From", get=_win_get(0), set=_win_set(0), min=0.0, max=100.0, precision=0,
                            subtype="PERCENTAGE",
                            description="Where on the Shown slider this piece starts to leave (realistic take-apart). "
                                        "Type a number to give it its own part of the slider; Reset this part gives "
                                        "it back the one the take-apart worked out")
    win_to: FloatProperty(name="To", get=_win_get(1), set=_win_set(1), min=0.0, max=100.0, precision=0,
                          subtype="PERCENTAGE",
                          description="Where on the Shown slider this piece has left (realistic take-apart)")


def state():
    return bpy.context.window_manager.fresing_xv


# ---------------------------------------------------------------------------
# the model: one map per structure
# ---------------------------------------------------------------------------

class Model:
    """uid -> object of the model's parts and sub-assemblies, and their CAD children, for one structure (made again when
    the kept part tree is: a re-parent, a new or removed object, undo, a load)."""

    def __init__(self, scene):
        t = time.perf_counter()
        self.tree = logic.cached_tree(scene)
        self.by_uid: dict = {}
        for ob in scene.objects:
            if ob.get(build.PROP_KIND) in build.MODEL_KINDS:
                self.by_uid.setdefault(ob.get(build.PROP_UID) or ob.name, ob)
        self._sig = None
        STATS["maps_s"] = time.perf_counter() - t

    def sig(self) -> int:
        """The structure the plan depends on: every piece, its CAD children, left out or merged. The part tree is made
        again after many changes that leave this as it was (a joint's value, a view shown): the plan is kept then."""
        if self._sig is None:
            self._sig = hash(tuple((u, bool(o.get(build.PROP_EXCLUDED)), int(o.get("fr_merged", 0) or 0),
                                    tuple(uid_of(c) for c in self.tree.children(o)))
                                   for u, o in self.by_uid.items()))
        return self._sig

    def ok(self, scene) -> bool:
        return self.tree is logic.cached_tree(scene)

    def kids(self, ob) -> list:
        return [c for c in self.tree.children(ob)
                if c.get(build.PROP_KIND) in build.MODEL_KINDS and not c.get(build.PROP_EXCLUDED)]

    def whole(self, scene):
        """The whole model's top (the first model's, without a wrapper around the whole machine)."""
        for root in build.model_roots(scene):
            if root.get("fr_lifting"):
                continue
            return logic.top_level(root, self.tree)
        return None

    def target(self, scene, view):
        if view is not None and view.target:
            return self.by_uid.get(view.target)
        return self.whole(scene)


def model(scene) -> Model:
    m = _S["model"]
    try:
        if m is not None and m.ok(scene):
            return m
    except ReferenceError:
        pass
    m = _S["model"] = Model(scene)                    # the plan stays while the structure is the same (_key)
    return m


def forget() -> None:
    """The plan and the model are made again at the next question (undo, load, a model update)."""
    _S["model"] = None
    _S["plan"] = None
    _S["key"] = None
    _S["batch"]["key"] = None


def uid_of(ob) -> str:
    return ob.get(build.PROP_UID) or ob.name


def name_of(ob) -> str:
    return ob.get(build.PROP_NAME) or ob.name


def is_merged(ob) -> bool:
    from . import merged
    return merged.is_merged(ob)


# ---------------------------------------------------------------------------
# a piece's rest place in its CAD parent's frame
# ---------------------------------------------------------------------------

def _rest_basis(ob) -> Matrix:
    rb = ob.get(build.PROP_REST_BASIS) or ob.get(build.PROP_CAD_BASIS)
    return build.list_to_mat(rb) if rb else ob.matrix_basis.copy()


def _conj(ob):
    """The CAD parent's frame -> the Blender parent's frame (a joint's empties sit between them), as a matrix, or None
    when the Blender parent is the CAD parent."""
    lp = build.logical_parent(ob)
    if ob.parent is None or lp is None or ob.parent == lp:
        return None
    return logic.world(lp).inverted_safe() @ logic.world(ob.parent)


def rest_local(ob) -> Matrix:
    """``ob``'s place in its CAD parent's frame with no move (no view, no free move)."""
    m = ob.matrix_parent_inverse @ _rest_basis(ob)
    c = _conj(ob)
    return c @ m if c is not None else m


def basis_at(ob, offset, shown: float) -> Matrix:
    """The ``matrix_basis`` that puts ``ob`` at ``offset`` (its CAD parent's frame) x ``shown``."""
    v = Vector(offset) * shown
    c = _conj(ob)
    if c is not None:
        v = c.to_3x3().inverted_safe() @ v
    pi = ob.matrix_parent_inverse
    return pi.inverted_safe() @ Matrix.Translation(v) @ pi @ _rest_basis(ob)


def world_at(ob, offset, shown: float) -> Matrix:
    """Where ``ob`` is (world) at ``offset`` x ``shown`` – what the drag's overlay draws, before Blender moves it."""
    lp = build.logical_parent(ob)
    base = logic.world(lp) if lp is not None else Matrix.Identity(4)
    return base @ Matrix.Translation(Vector(offset) * shown) @ rest_local(ob)


def axis_of(ob):
    """``ob``'s main round axis in its own frame: (point, unit direction) as numpy arrays, or None (``fr_axes`` rows:
    point, direction, radius; the largest radius)."""
    if ob.type != "MESH" or ob.data is None:
        return None
    axes = ob.data.get("fr_axes")
    if not axes:
        return None
    a = np.array(list(axes), float).reshape(-1, 7)
    r = a[int(np.argmax(a[:, 6]))]
    d = r[3:6]
    n = float(np.linalg.norm(d))
    return (r[:3], d / n) if n > 1e-12 else None


def way_of(ob):
    """(text, unit Vector in the CAD parent's frame): the piece's round axis, else (``"", None``) – R1."""
    a = axis_of(ob)
    if a is None:
        return "", None
    d = rest_local(ob).to_3x3() @ Vector(a[1].tolist())
    if d.length < 1e-9:
        return "", None
    d.normalize()
    k = max(range(3), key=lambda i: abs(d[i]))
    return "its round axis", (-d if d[k] < 0 else d)


def node(ob, mdl: Model) -> X.Node:
    """``ob`` and its branch as plain data for the plan (one pass down the branch)."""
    def make(o):
        box = None
        if o.type == "MESH":
            bb = o.bound_box                         # Blender's order: corner 0 = the low end, 6 = the high end
            box = (np.array(bb[0][:], float), np.array(bb[6][:], float))
        return X.Node(uid_of(o), assembly=o.get(build.PROP_KIND) == "assembly", rest=np.array(rest_local(o)),
                      box=box, axis=axis_of(o), merged=int(o.get("fr_merged", 0) or 0))
    top = make(ob)
    top.rest = np.eye(4)
    stack = [(ob, top)]
    while stack:
        o, n = stack.pop()
        if is_merged(o):
            continue
        for c in mdl.kids(o):
            cn = make(c)
            n.children.append(cn)
            stack.append((c, cn))
    return top


# ---------------------------------------------------------------------------
# views
# ---------------------------------------------------------------------------

def views(scene):
    return scene.fresing.exploded_views


def active_view(scene):
    s = scene.fresing
    i = s.exploded_views_index
    return s.exploded_views[i] if 0 <= i < len(s.exploded_views) else None


def rows_of(view) -> list:
    return [X.Row(r.uid, tuple(r.offset), r.keep, r.together,
                  (r.win_start / 100.0, r.win_end / 100.0) if r.win_set else None, r.order_only) for r in view.parts]


def row_of(view, uid: str, make: bool = False):
    for r in view.parts:
        if r.uid == uid:
            return r
    if make:
        r = view.parts.add()
        r.uid = uid
        return r
    return None


def _key(view, mdl, scene=None) -> tuple:
    real = None
    if view.kind == "REALISTIC" and scene is not None:
        from . import freeways
        real = (freeways.ready(scene, view), freeways.running())
    return (mdl.sig(), view.name, view.target, view.kind, round(view.spread, 6), real,
            tuple((r.uid, tuple(round(v, 7) for v in r.offset), r.keep, r.order_only, r.together, r.win_set,
                   round(r.win_start, 4), round(r.win_end, 4)) for r in view.parts))


def plan(scene, view=None) -> dict:
    """{uid: (Vector offset, why)} of ``view`` (default the active one), kept while nothing it depends on changed."""
    view = view if view is not None else active_view(scene)
    if view is None:
        return {}
    mdl = model(scene)
    key = _key(view, mdl, scene)
    if key == _S["key"] and _S["plan"] is not None:
        return _S["plan"]
    t = time.perf_counter()
    target = mdl.target(scene, view)
    out = {}
    wins: dict = {}
    if target is not None:
        given = None
        if view.kind == "REALISTIC":            # task 0480i: the free ways (worked out here unless a job is due)
            from . import freeways
            compute = bpy.app.background or not freeways.big(scene, view)
            given, given_w = freeways.offsets(scene, view, compute=compute)
            key = _key(view, mdl, scene)
        rows = rows_of(view)
        p = X.plan(node(target, mdl), view.kind, view.spread, rows, known=mdl.by_uid, given=given)
        out = {uid: (Vector(o.tolist()), why) for uid, (o, why) in p.items() if uid in mdl.by_uid}
        wins = _windows(view, out, rows, given_w if view.kind == "REALISTIC" else None)
    _S["plan"], _S["key"], _S["windows"] = out, key, wins
    STATS["plan_s"] = time.perf_counter() - t
    STATS["plan_pieces"] = len(out)
    return out


def _windows(view, out: dict, rows, given_w) -> dict:
    """{uid: (start, end)} of the pieces of ``out`` that have a part of the slider: a row's own, else the free ways'
    (Realistic, ``given_w``)."""
    wins: dict = {}
    if view.kind == "REALISTIC":
        for uid in out:
            w = X.window_of(uid, rows, given_w)
            if w is not None:
                wins[uid] = w
    else:
        for r in rows:
            if r.window is not None and r.uid in out:
                wins[r.uid] = X.window_of(r.uid, rows)
    return wins


def window_of(scene, uid: str):
    """The piece's part of the slider (start, end as 0 … 1), or None (the whole slider)."""
    if not uid:
        return None
    plan(scene)
    return _S["windows"].get(uid)


def share_of(scene, uid: str, shown: float) -> float:
    """How far piece ``uid`` is along its way at the slider's ``shown`` (0 … 1): its window's share (Realistic), else
    ``shown`` itself. Playing a view (an animation step, a still) keys each piece at this share."""
    plan(scene)
    return X.share_at(_S["windows"].get(uid), shown)


def plan_of(scene, view, windows: dict | None = None) -> dict:
    """Task 0480f: the plan of any view – the active one's kept plan, another's worked out without touching what the
    window keeps (Build, a sequence that ends in a view). ``windows`` (a dict) gets each piece's part of the slider
    (task 0480i: a realistic take-apart's pieces leave one round after another; a row's own From / To)."""
    if view is None:
        return {}
    if view == active_view(scene):
        p = plan(scene, view)
        if windows is not None:
            windows.update(_S["windows"])
        return p
    mdl = model(scene)
    target = mdl.target(scene, view)
    if target is None:
        return {}
    given = given_w = None
    if view.kind == "REALISTIC":                # task 0480i: the free ways of that view, worked out now
        from . import freeways
        given, given_w = freeways.offsets(scene, view, compute=True)
    rows = rows_of(view)
    p = X.plan(node(target, mdl), view.kind, view.spread, rows, known=mdl.by_uid, given=given)
    out = {uid: (Vector(o.tolist()), why) for uid, (o, why) in p.items() if uid in mdl.by_uid}
    if windows is not None:
        windows.update(_windows(view, out, rows, given_w))
    return out


def show_view(scene, view, shown: float) -> int:
    """Task 0480f: a saved scene (or the turntable) shows ``view`` at ``shown`` (0 … 1): it becomes the active view and
    the window's slider follows, so the window shows what stands."""
    _S["quiet"] = True
    try:
        for i, v in enumerate(views(scene)):
            if v == view and scene.fresing.exploded_views_index != i:
                scene.fresing.exploded_views_index = i
        try:
            state().shown = shown * 100.0
        except AttributeError:
            pass
    finally:
        _S["quiet"] = False
    _S["plan"] = None
    _S["key"] = None
    return show(scene, shown)


def shown_view(scene):
    """Task 0480f: (the view shown now, its share 0 … 1), or None – what saving a scene stores instead of the places."""
    if not shown_now(scene):
        return None
    v = active_view(scene)
    if v is None:
        return None
    st = _S["stand"]
    return v, float(st["shown"] if st is not None else _S.get("shown", 1.0))


def guess_kind(scene, target_uid: str = "") -> str:
    """K1 for the whole model ('') or one sub-assembly."""
    mdl = model(scene)
    ob = mdl.by_uid.get(target_uid) if target_uid else mdl.whole(scene)
    if ob is None:
        return "LEVELS"
    return X.guess_kind(node(ob, mdl), whole_model=not target_uid)


def gone(scene, view) -> list:
    return X.gone_rows(rows_of(view), model(scene).by_uid)


# ---------------------------------------------------------------------------
# showing a view (derived places) and putting the places back
# ---------------------------------------------------------------------------

def _ours(ob, uid: str) -> bool:
    """The piece still stands where a view put it (a pose, a saved scene, Build or Ctrl+Z may have moved it since:
    then that place is the one to keep)."""
    put = _S["put"].get(uid)
    if put is None:
        return False
    m = ob.matrix_basis
    return all(abs(m[i][j] - put[i][j]) <= 1e-7 * (1.0 + abs(put[i][j])) for i in range(3) for j in range(4))


def _set_basis(ob, m: Matrix) -> None:
    uid = uid_of(ob)
    if uid not in _S["touched"] or not _ours(ob, uid):
        _S["touched"][uid] = ob.matrix_basis.copy()      # where it stood before (CAD, or what moved it since)
    ob.matrix_basis = m
    _S["put"][uid] = ob.matrix_basis.copy()                # as Blender keeps it (32-bit)


def show(scene, shown: float | None = None, view=None) -> int:
    """Put the active view's pieces (or ``view``'s: task 0480g, the Client view's sliders never change which view is
    the active one) at ``shown`` (0 … 1; default the window's slider) and every piece an earlier view moved and this
    one does not back where it was. Returns the pieces placed."""
    t0 = time.perf_counter()
    if shown is None:
        shown = state().shown / 100.0
    _S["stand"] = None
    v = view if view is not None else active_view(scene)
    _S["view"] = v.name if v is not None else None
    p = plan(scene, v)
    mdl = model(scene)
    now = set()
    hung = []
    for uid, (off, _why) in p.items():
        ob = mdl.by_uid.get(uid)
        if ob is None:
            continue
        try:
            _set_basis(ob, basis_at(ob, off, X.share_at(_S["windows"].get(uid), shown)))
            if _conj(ob) is not None:
                hung.append((uid, ob, off))
        except ReferenceError:
            continue
        now.add(uid)
    if hung:
        # task 0480g: a piece that hangs on another frame than its CAD parent's (a cylinder's rod and barrel, which aim
        # at pins the view moves) takes that frame's turn from where it stands now: once the others stand, again –
        # else it lagged one show behind (the 3D page's clips found 0.35 m on the crane's luffing cylinder)
        bpy.context.view_layer.update()
        for uid, ob, off in hung:
            try:
                _set_basis(ob, basis_at(ob, off, X.share_at(_S["windows"].get(uid), shown)))
            except ReferenceError:
                pass
    for uid in [u for u in _S["touched"] if u not in now]:
        ob = mdl.by_uid.get(uid)
        m = _S["touched"].pop(uid)
        if ob is not None:
            try:
                if _ours(ob, uid):
                    ob.matrix_basis = m
            except ReferenceError:
                pass
        _S["put"].pop(uid, None)
    _S["batch"]["key"] = None
    _S["shown"] = shown                        # task 0480f: how far it stands (a saved scene keeps it)
    STATS["show_s"] = time.perf_counter() - t0
    STATS["show_pieces"] = len(now)
    return len(now)


def reset(scene) -> int:
    """Every piece a view moved back where it was before (the CAD place, or a pose's free move)."""
    mdl = model(scene)
    n = 0
    for uid, m in list(_S["touched"].items()):
        ob = mdl.by_uid.get(uid)
        if ob is not None:
            try:
                if _ours(ob, uid):                     # moved by something else since: that place stays
                    ob.matrix_basis = m
                    n += 1
            except ReferenceError:
                pass
    _S["touched"].clear()
    _S["put"].clear()
    _S["stand"] = None
    _S["batch"]["key"] = None
    return n


def put_aside(scene):
    """Before a model update: the shown view's pieces back where they were (the update keeps the places it finds as
    the user's work). Returns the Shown fraction to show it again at, or None."""
    if scene is None or not _S["touched"] or not hasattr(scene, "fresing"):
        return None
    shown = (_S["stand"] or {}).get("shown", state().shown / 100.0) if shown_now(scene) else None
    reset(scene)
    return shown


def show_again(scene, shown) -> None:
    """After a model update: the view shown again from its rows on the updated model (a part that is gone waits)."""
    forget()
    from . import freeways
    freeways.forget()                  # the parts' shapes may have changed: the ways out are worked out again
    if shown is None or scene is None or active_view(scene) is None:
        return
    try:
        show(scene, shown)
    except Exception as exc:  # noqa: BLE001 - the update itself is done
        print("Fresing Render (exploded views):", exc)


def shown_now(scene=None) -> bool:
    """A view's places stand in the scene (not since overwritten by a pose, a saved scene, Build …)."""
    if not _S["touched"]:
        return False
    try:
        by = model(scene or bpy.context.scene).by_uid
    except (AttributeError, ReferenceError):
        return False
    return any(ob is not None and _ours(ob, uid) for uid, ob in ((u, by.get(u)) for u in _S["touched"]))


def big(scene) -> bool:
    return len(scene.objects) > BIG


def view_clicked(scene) -> None:
    """A row of the list was clicked: that view is shown (when one is shown now, or the window is open)."""
    if _S.get("quiet"):
        return
    from . import form_window
    if shown_now(scene) or form_window.is_open(WINDOW):
        _S["plan"] = None
        show(scene)
        redraw()


def explode(scene, view=None) -> int:
    """Explode: the view's places worked out again from the CAD places (the user's rows stay: they win), shown at
    100 %."""
    _S["quiet"] = True
    try:
        if view is not None:
            for i, v in enumerate(views(scene)):
                if v == view and scene.fresing.exploded_views_index != i:
                    scene.fresing.exploded_views_index = i
        state().shown = 100.0
    finally:
        _S["quiet"] = False
    _S["plan"] = None
    _S["key"] = None
    return show(scene, 1.0)


def view_named(scene, name):
    """The view of this name, or None."""
    if not name or scene is None or not hasattr(scene, "fresing"):
        return None
    return views(scene).get(name)


def slide(scene, shown: float, view=None) -> None:
    """The Shown slider moved: the pieces follow – on a big model a drawn stand-in follows at once and the pieces
    when the slider has stood still for ``SETTLE`` s. ``view``: another view than the active one (task 0480g)."""
    if not big(scene):
        show(scene, shown, view)
        redraw()
        return
    first = _S["stand"] is None
    _S["stand"] = {"shown": shown, "since": time.perf_counter(), "view": view.name if view is not None else None}
    _S["batch"]["key"] = None
    redraw()
    if first:
        bpy.app.timers.register(_settle, first_interval=SETTLE)


def _settle():
    st = _S["stand"]
    if st is None:
        return None
    wait = SETTLE - (time.perf_counter() - st["since"])
    if wait > 0.02:
        return wait
    try:
        scene = bpy.context.scene
        show(scene, st["shown"], view_named(scene, st.get("view")))
    except Exception as exc:  # noqa: BLE001 - a timer never fails loudly
        print("Fresing Render (exploded views):", exc)
    _S["stand"] = None
    redraw()
    return None


def current_offset(scene):
    """The offset of the piece the window's row is about (its row's, else Explode's, else 0), or None."""
    uid = state().current
    view = active_view(scene)
    if not uid or view is None:
        return None
    r = row_of(view, uid)
    if r is not None and not r.order_only:
        return Vector((0, 0, 0)) if r.keep else Vector(r.offset)
    ent = plan(scene).get(uid)
    return ent[0].copy() if ent else Vector((0, 0, 0))


def why_of(scene, uid: str) -> str:
    view = active_view(scene)
    r = row_of(view, uid) if view is not None else None
    if r is not None and not r.order_only:
        return "kept in place" if r.keep else "moved by you"
    return "placed by Explode" if uid in plan(scene) else "not moved"


def move_piece(scene, uid: str, offset, store: bool = True, shown: float | None = None) -> float:
    """A drag's work for one mouse move: only that piece's matrix (its children follow by parenting). ``store`` also
    writes its row – once, when the mouse is let go (a row written at every step cost +14 ms on Heavy, study 0480) –
    and the kept plan takes the piece's new offset without being made again. Returns seconds."""
    t = time.perf_counter()
    view = active_view(scene)
    mdl = model(scene)
    ob = mdl.by_uid.get(uid)
    if view is None or ob is None:
        return 0.0
    s = state().shown / 100.0 if shown is None else shown
    s = X.share_at(_S["windows"].get(uid), s)
    off = Vector(offset)
    if store:
        r = row_of(view, uid, make=True)
        r.keep = False
        r.order_only = False
        r.offset = off
    _set_basis(ob, basis_at(ob, off, s))
    if _S["plan"] is not None:
        _S["plan"][uid] = (off.copy(), "moved")
        if store:
            _S["key"] = _key(view, mdl, scene)
    _S["batch"]["key"] = None
    return time.perf_counter() - t


def rows_from_pose(scene, pose) -> list:
    """O1: an old exploded pose's moves as rows. A pose keeps each moved piece's ``delta`` (``matrix_basis = rest @
    delta``, ``states.capture``); its move in the CAD parent's frame is the row's offset."""
    mdl = model(scene)
    moves = {}
    for pl in pose.places:
        ob = mdl.by_uid.get(pl.uid)
        if ob is None or ob.get(build.PROP_ROOT):
            continue
        rest = ob.matrix_parent_inverse @ _rest_basis(ob)
        moved = rest @ build.list_to_mat(list(pl.matrix))
        c = _conj(ob)
        if c is not None:
            rest, moved = c @ rest, c @ moved
        moves[uid_of(ob)] = np.array(moved.translation - rest.translation)
    return X.rows_from_moves(moves, {})


# ---------------------------------------------------------------------------
# the overlay
# ---------------------------------------------------------------------------

def _piece_objects(ob, mdl) -> list:
    out, stack = [], [ob]
    while stack:
        o = stack.pop()
        if o.type == "MESH" and o.visible_get():
            out.append(o)
        stack.extend(mdl.tree.children(o))
    return out


def _batch(scene, ob, mdl):
    """The piece's triangles in its own frame (made once per piece and structure, again when a part under it moved)."""
    from . import joint_show, tint_draw
    key = (uid_of(ob), id(mdl), _S["key"])
    b = _S["batch"]
    if b["key"] != key:
        pos = joint_show.merged_points(ob, _piece_objects(ob, mdl))
        b["batch"] = tint_draw.batch(pos) if pos is not None and len(pos) else None
        b["axis"] = None
        a = axis_of(ob)
        if a is not None and pos is not None and len(pos):
            size = float(np.linalg.norm(pos.max(axis=0) - pos.min(axis=0)))
            c = (pos.max(axis=0) + pos.min(axis=0)) / 2
            p, d = a
            c = p + d * float(np.dot(c - p, d))         # the middle of the piece on its axis
            b["axis"] = (Vector(c.tolist()), Vector(d.tolist()), max(size * 0.75, 0.15))
        b["key"] = key
    return b


def _stand_boxes(scene, mdl, shown, view=None):
    """On a big model while the slider waits: each piece's box at the slider's place, as lines."""
    lines = []
    for uid, (off, _why) in (plan(scene, view) or {}).items():
        ob = mdl.by_uid.get(uid)
        if ob is None or ob.type != "MESH":
            continue
        try:
            w = world_at(ob, off, X.share_at(_S["windows"].get(uid), shown))
        except ReferenceError:
            continue
        bb = [w @ Vector(c) for c in ob.bound_box]
        for i, j in ((0, 1), (1, 2), (2, 3), (3, 0), (4, 5), (5, 6), (6, 7), (7, 4), (0, 4), (1, 5), (2, 6), (3, 7)):
            lines += [bb[i][:], bb[j][:]]
        if len(lines) > 200_000:
            break
    return lines


def _draw() -> None:
    try:
        context = bpy.context
        space = context.space_data
        if space is None or not space.overlay.show_overlays:
            return
        from . import form_window
        if not form_window.is_open(WINDOW):
            from . import ops_setup                  # the window is made from a timer: not "closed" while it opens
            if not ops_setup.busy() and time.monotonic() - _S.get("on_at", 0.0) > 3.0:
                bpy.app.timers.register(overlay_off, first_interval=0.0)
            return
        scene = context.scene
        if not hasattr(scene, "fresing"):
            return
        mdl = model(scene)
        import gpu
        from gpu_extras.batch import batch_for_shader

        from . import joint_show, tint_draw
        main, _light = joint_show.colours()
        gpu.state.blend_set("ALPHA")
        gpu.state.depth_mask_set(False)
        st = _S["stand"]
        if st is not None:
            lines = _stand_boxes(scene, mdl, st["shown"], view_named(scene, st.get("view")))
            if lines:
                gpu.state.depth_test_set("LESS_EQUAL")
                sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
                sh.uniform_float("viewportSize", (context.region.width, context.region.height))
                sh.uniform_float("lineWidth", 1.5)
                sh.uniform_float("color", (*main, 0.9))
                batch_for_shader(sh, "LINES", {"pos": lines}).draw(sh)
        uid = state().current
        ob = mdl.by_uid.get(uid) if uid else None
        if ob is not None:
            b = _batch(scene, ob, mdl)
            drag = _S["drag"]
            m = drag["world"] if (drag and drag.get("uid") == uid) else logic.world(ob)
            if b["batch"] is not None:
                gpu.state.depth_test_set("LESS_EQUAL")
                tint_draw.draw(b["batch"], m, (*main, joint_show.MAIN_ALPHA))
            if b["axis"] is not None:
                c, d, size = b["axis"]
                gpu.state.depth_test_set("NONE")
                sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
                sh.uniform_float("viewportSize", (context.region.width, context.region.height))
                sh.uniform_float("lineWidth", 3.0)
                sh.uniform_float("color", joint_show.ARROW)
                a, e = m @ (c - d * size), m @ (c + d * size)
                batch_for_shader(sh, "LINES", {"pos": [a[:], e[:]]}).draw(sh)
        gpu.state.depth_test_set("NONE")
        gpu.state.blend_set("NONE")
    except Exception as e:  # noqa: BLE001 - drawing must never break the view
        print("Fresing Render (exploded views):", e)


WINDOW = "fresing.xv_window"


def _main_views():
    from . import ops_setup
    wm = bpy.context.window_manager
    out = []
    for win in wm.windows:
        if ops_setup.tab_of(win):           # the app's own windows (function, Set-up, output, Settings)
            continue
        for a in win.screen.areas:
            if a.type == "VIEW_3D":
                out.append(a.spaces.active)
    return out


def outline(hide: bool) -> None:
    """Blender's orange selection outline off in the main window's 3D views while the window is open (it doubles the
    highlight), and back as it was afterwards."""
    if hide:
        for sp in _main_views():
            k = sp.as_pointer()
            if k not in _S["outline"]:
                _S["outline"][k] = (sp, bool(sp.overlay.show_outline_selected))
                sp.overlay.show_outline_selected = False
        return
    for sp, was in list(_S["outline"].values()):
        try:
            sp.overlay.show_outline_selected = was
        except (ReferenceError, AttributeError):
            pass
    _S["outline"].clear()


def overlay_on() -> None:
    if bpy.app.background:
        return
    _S["on_at"] = time.monotonic()
    if _S["draw"] is None:
        _S["draw"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW")
    _S["batch"]["key"] = None
    outline(True)
    _subscribe()


def overlay_off():
    if _S["draw"] is not None:
        bpy.types.SpaceView3D.draw_handler_remove(_S["draw"], "WINDOW")
        _S["draw"] = None
    outline(False)
    bpy.msgbus.clear_by_owner(_OWNER)
    _S["drag"] = None
    redraw()
    return None


def redraw() -> None:
    wm = getattr(bpy.context, "window_manager", None)
    for w in (wm.windows if wm is not None else ()):
        for a in w.screen.areas:
            a.tag_redraw()


# ---------------------------------------------------------------------------
# the click (X1): Blender's own click, then the app's pick rule – one call
# ---------------------------------------------------------------------------

_LAST = {"key": None}


def clicked(scene, ob) -> bool:
    """``ob`` was clicked in the 3D view: the window's row is about what the app's pick rule picks."""
    from . import context_menu
    if ob is None or ob.get(build.PROP_KIND) not in build.MODEL_KINDS:
        return False
    st = state()
    target = context_menu.target_of(scene, ob)
    st.clicked = uid_of(ob)
    st.current = uid_of(target if target is not None else ob)
    _S["batch"]["key"] = None
    redraw()
    return True


def _on_active():
    try:
        from . import form_window
        if not form_window.is_open(WINDOW):
            return
        ctx = bpy.context
        ob = ctx.view_layer.objects.active
        _LAST["key"] = (ob.name, ob.select_get()) if ob is not None else None
        if ob is not None and ob.select_get():
            clicked(ctx.scene, ob)
    except (AttributeError, ReferenceError, RuntimeError):
        pass


@persistent
def _on_depsgraph(scene, _dg=None):
    """The second trigger (as handlers.py): the message bus is read only at the next input event, a click updates the
    scene at once. Cheap when the window is closed (no draw handler: nothing is looked at)."""
    if _S["draw"] is None:
        return
    try:
        a = bpy.context.view_layer.objects.active
        key = (a.name, a.select_get()) if a is not None else None
    except (AttributeError, ReferenceError, RuntimeError):
        return
    if key != _LAST["key"]:
        _LAST["key"] = key
        if key is not None and key[1]:
            _on_active()


def _subscribe() -> None:
    bpy.msgbus.clear_by_owner(_OWNER)
    bpy.msgbus.subscribe_rna(key=(bpy.types.LayerObjects, "active"), owner=_OWNER, args=(), notify=_on_active)


# ---------------------------------------------------------------------------
# load, undo, save
# ---------------------------------------------------------------------------

@persistent
def _on_load(_dummy=None):
    forget()
    from . import freeways
    freeways.forget()
    _S["touched"].clear()
    _S["put"].clear()
    _S["stand"] = None
    _S["drag"] = None
    _S["outline"].clear()


@persistent
def _on_undo(_dummy=None):
    """Ctrl+Z / redo put back the places and the views' rows of that moment: the shown view is laid out again from
    those rows, so what the view put and what stands agree (a save then keeps the CAD places)."""
    forget()                       # the objects are new Python objects; the places they had before stay by uid
    _S["drag"] = None
    if not _S["touched"]:
        return
    try:
        scene = bpy.context.scene
        if scene is not None and hasattr(scene, "fresing"):
            by = model(scene).by_uid               # what stands now is a view's place of that moment, not a move
            for uid in _S["touched"]:              # by something else: the places before the view stay as they were
                ob = by.get(uid)
                if ob is not None:
                    _S["put"][uid] = ob.matrix_basis.copy()
            other = view_named(scene, _S.get("view"))       # task 0480g: a view the Client view's slider shows
            if other is not None and other != active_view(scene):
                show(scene, _S.get("shown", 1.0), other)
            else:
                show(scene)
    except Exception as exc:  # noqa: BLE001 - an undo handler never fails loudly
        print("Fresing Render (exploded views):", exc)


@persistent
def _save_pre(_dummy=None):
    """The file keeps the places the pieces had before a view moved them (places are derived)."""
    scene = bpy.context.scene
    _S["saved"] = None
    if _S["touched"] and scene is not None and hasattr(scene, "fresing"):
        if shown_now(scene):
            st = _S["stand"]
            name = (st.get("view") if st is not None else _S.get("view")) or None
            other = view_named(scene, name)
            if other is not None and other == active_view(scene):
                other = None
            if st is not None:
                shown = st["shown"]
            else:                                  # task 0480g: a view the Client view's slider shows keeps its own
                shown = _S.get("shown", 1.0) if other is not None else state().shown / 100.0
            _S["saved"] = (scene.name, shown, other.name if other is not None else None)
        reset(scene)
    if _S["outline"]:
        keep = dict(_S["outline"])
        outline(False)
        _S["outline_saved"] = keep


@persistent
def _save_post(_dummy=None):
    was = _S.pop("saved", None)
    if was is not None:
        scene = bpy.context.scene
        if scene is not None and scene.name == was[0]:
            show(scene, was[1], view_named(scene, was[2]))
    if _S.pop("outline_saved", None):
        outline(True)


HANDLERS = (("load_post", _on_load), ("undo_post", _on_undo), ("redo_post", _on_undo),
            ("save_pre", _save_pre), ("save_post", _save_post), ("depsgraph_update_post", _on_depsgraph))


def register() -> None:
    bpy.utils.register_class(FRXVWindow)
    bpy.types.WindowManager.fresing_xv = bpy.props.PointerProperty(type=FRXVWindow)
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)


def unregister() -> None:
    overlay_off()
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn in lst:
            lst.remove(fn)
    if hasattr(bpy.types.WindowManager, "fresing_xv"):
        del bpy.types.WindowManager.fresing_xv
    bpy.utils.unregister_class(FRXVWindow)
