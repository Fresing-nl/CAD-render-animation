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
carries sits under the joint's empties: where it goes, and why the joint does not move it, is ``xview_places`` (1000a).
"""

from __future__ import annotations

import time

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import FloatProperty, StringProperty
from mathutils import Matrix, Vector

from ..core import axis_radii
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
    "names": {},             # {uid: object name} of the touched pieces (an undo makes the Python objects new)
    "put": {},               # {uid: Matrix} – the matrix_basis the view gave it (to see whether something moved it since)
    "drag": None,            # {"uid", "world": Matrix} while a drag runs (the overlay draws this matrix)
    "stand": None,           # {"shown": s, "since": t} while the slider waits on a big model
    "outline": {},           # {space pointer: (space, was)} – Blender's selection outline, put back on close
    "draw": None,            # draw handler
    "batch": {"key": None, "batch": None, "axis": None},
    "saved": None,           # round a save: what was shown
    "lost": {},              # {uid: (name, touched, put)} – what an undo took out of the view (a redo brings it back)
    "held": set(),           # names of the joints' holders a view held away in this project (HOME says which still are)
    "windows": {},           # {uid: (start, end)} – each piece's part of the slider (task 0480i: Realistic)
    "spins": {},             # {uid: Spin} – the fasteners that turn out along their thread (task 0480j)
}
_THREADS: dict = {}          # (mesh name, vertex count, part name) -> (extent m, diameter m) – task 0480j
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


DRAWN_MIN = 0.05             # a piece drawn less than this share of its way apart: the mm fields show the 100 % offset


def drawn_share(scene, uid: str, shown: float | None = None) -> float:
    """Task 0551b (review 0551, 0480c #7): how much of its offset piece ``uid`` is drawn at the window's Shown (its
    part of the slider counted). The mm fields and the drag work in what is drawn – a stored offset is that divided by
    this; below ``DRAWN_MIN`` (Shown 0 %) they work in the 100 % offset (1.0)."""
    if shown is None:
        shown = state().shown / 100.0
    plan(scene)
    s = X.share_at(_S["windows"].get(uid), shown)
    return s if s >= DRAWN_MIN else 1.0


def _mm_get(i):
    def get(self):
        scene = bpy.context.scene
        o = current_offset(scene)
        return o[i] * 1000.0 * drawn_share(scene, state().current) if o is not None else 0.0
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
        uid = state().current
        o[i] = value / 1000.0 / drawn_share(scene, uid)          # typed as drawn (#7): the 100 % offset follows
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
                        description="This piece's distance from its CAD place along its sub-assembly's X, as "
                                    "Shown draws it now. Type a number to place it exactly")
    y_mm: FloatProperty(name="Y", get=_mm_get(1), set=_mm_set(1), precision=1, step=100,
                        description="This piece's distance from its CAD place along its sub-assembly's Y, as "
                                    "Shown draws it now. Type a number to place it exactly")
    z_mm: FloatProperty(name="Z", get=_mm_get(2), set=_mm_set(2), precision=1, step=100,
                        description="This piece's distance from its CAD place along its sub-assembly's Z, as "
                                    "Shown draws it now. Type a number to place it exactly")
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

# task 0536d: a piece's distance from its CAD place in the user's Sizes unit
from . import units_fields as _uf  # noqa: E402

_uf.twins(FRXVWindow, "size", "mm", "x_mm", "y_mm", "z_mm")


class Model:
    """uid -> object of the model's parts and sub-assemblies, and their CAD children, for one structure (made again when
    the kept part tree is: a re-parent, a new or removed object, undo, a load)."""

    def __init__(self, scene):
        t = time.perf_counter()
        self.tree = logic.cached_tree(scene)
        self.by_uid: dict = {}
        self.row: dict = {}                    # object name -> its row in scene.objects (the foreach reads below)
        self.pieces: set = set()               # the model's parts and sub-assemblies not left out (node's walk)
        self.branches: dict = {}               # (uid, depth-free) -> a branch's walk and CAD places (``_branch``)
        self.scene = scene
        self._carried: list = []               # the model's parts a joint, cylinder or mechanism carries (task 1000a)
        self._rec: list = []                   # (name, uid, left out, merged) of each – what ``sig`` hashes
        for i, ob in enumerate(scene.objects):
            if ob.get(build.PROP_KIND) in build.MODEL_KINDS:
                name, uid, out = ob.name, ob.get(build.PROP_UID), bool(ob.get(build.PROP_EXCLUDED))
                self.by_uid.setdefault(uid or name, ob)
                self.row[name] = i
                if build.PROP_CAD_PARENT in ob:
                    self._carried.append(ob)
                if not out:
                    self.pieces.add(ob)
                self._rec.append((name, uid, out, int(ob.get("fr_merged", 0) or 0)))
        self.count = len(scene.objects)
        self._sig = None
        STATS["maps_s"] = time.perf_counter() - t

    def _read(self, prop: str, size: int):
        """The property of every object of the scene in one ``foreach_get`` (0552 F6), as an (n, size) array whose
        rows ``self.row`` names; None when the scene's objects changed since the map was made."""
        objs = self.scene.objects
        n = len(objs)
        if n != self.count:
            return None
        buf = np.empty(n * size, np.float32)
        objs.foreach_get(prop, buf)
        return buf.reshape(n, size)

    def bound_boxes(self):
        """(n, 8, 3): each object's box corners of its own geometry, read now (a mesh may have changed)."""
        b = self._read("bound_box", 24)
        return None if b is None else b.reshape(-1, 8, 3).astype(float)

    def parent_inverses(self):
        """(n, 4, 4) parent inverses (Blender gives a matrix column by column)."""
        b = self._read("matrix_parent_inverse", 16)
        return None if b is None else b.reshape(-1, 4, 4).transpose(0, 2, 1).astype(float)

    def sig(self) -> int:
        """The structure the plan depends on: every piece, its CAD children, left out or merged. The part tree is made
        again after many changes that leave this as it was (a joint's value, a view shown): the plan is kept then."""
        if self._sig is None:                  # (by name, from what the map read: 0.55 → ~0.1 s at 100k objects)
            row = self.row
            self._sig = hash((tuple(self._rec),
                              tuple((p, tuple(c.name for c in cs)) for p, cs in self.tree.kids.items() if p in row)))
        return self._sig

    def carried(self) -> list:
        """The model's parts that hang on a joint's, cylinder's or mechanism's empties (``xview_places``)."""
        return [ob for ob in self._carried if isinstance(ob.get(build.PROP_CAD_PARENT), bpy.types.Object)]

    def ok(self, scene) -> bool:
        return self.tree is logic.cached_tree(scene)

    def kids(self, ob) -> list:
        return [c for c in self.tree.children(ob)
                if c.get(build.PROP_KIND) in build.MODEL_KINDS and not c.get(build.PROP_EXCLUDED)]

    def whole(self, scene):
        """The whole model's top (the first model's, without a wrapper around the whole machine)."""
        from . import panel_cache
        for root in panel_cache.model_roots(scene):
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
    _THREADS.clear()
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


def _kind(view=None) -> str:
    """The kind of ``view`` (default: the view shown, else the active one)."""
    if view is None:
        scene = bpy.context.scene
        view = view_named(scene, _S.get("view")) if _S["touched"] else None
        view = view or active_view(scene)
    return view.kind if view is not None else ""


def turn_of(ob, view=None) -> Matrix:
    """Task 1000a: the 3 x 3 matrix that turns an offset of ``ob`` (its CAD parent's frame) into the world as the piece
    goes now (``xview_places.turn_of``)."""
    from . import xview_places
    return xview_places.turn_of(_kind(view), ob)


def _own_frame(ob, view=None) -> Matrix:
    """The turn of ``ob`` itself in the frame its offsets are in: as it stands under its CAD parent, in a Realistic view
    as the CAD file has it (``xview_places.turn_of``)."""
    return (cad_local(ob) if _kind(view) == "REALISTIC" else rest_local(ob)).to_3x3()


def world_at(ob, offset, shown: float) -> Matrix:
    """Where ``ob`` is (world) at ``offset`` x ``shown`` – what the drag's overlay draws, before Blender moves it."""
    lp = build.logical_parent(ob)
    base = logic.world(lp) if lp is not None else Matrix.Identity(4)
    return Matrix.Translation(turn_of(ob) @ (Vector(offset) * shown)) @ base @ rest_local(ob)


# ---------------------------------------------------------------------------
# task 0480j: screws and nuts turn out along their thread
# ---------------------------------------------------------------------------

def unscrew_on(view) -> bool:
    """Does ``view`` turn its screws and nuts out? "As the kind says" = on for a realistic take-apart."""
    mode = getattr(view, "unscrew_mode", "AUTO")
    return mode == "ON" or (mode == "AUTO" and view.kind == "REALISTIC")


def _measure(ob, axis):
    """(length along its axis, thread diameter) of a fastener's mesh in its own frame, metres; kept per mesh."""
    me = ob.data
    key = (me.name, len(me.vertices), name_of(ob))
    got = _THREADS.get(key)
    if got is not None:
        return got
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32)
    me.vertices.foreach_get("co", co)
    t = co.reshape(-1, 3).astype(float) @ np.asarray(axis[1], float)
    extent = float(t.max() - t.min()) if n else 0.0
    dia = None
    rows = me.get("fr_axes")
    if rows:
        a = np.array(list(rows), float).reshape(-1, 7)
        p0, d0 = np.asarray(axis[0], float), np.asarray(axis[1], float)
        on = []
        for i, r in enumerate(a):
            d = r[3:6] / (np.linalg.norm(r[3:6]) or 1.0)
            v = r[:3] - p0
            if abs(float(d @ d0)) > 0.999 and np.linalg.norm(v - (v @ d0) * d0) < max(1e-4, 0.05 * r[6]):
                on.append(i)
        if on:
            # task 0696 (review 0667 anim #16): the line's row holds its LARGEST radius (a cap screw's head); the thread
            # is the smallest round face of its own on the line (``fr_axis_radii``, task 0608)
            radii = [float(a[i, 6]) for i in on]
            own = axis_radii.of_mesh(me)
            if own is not None:
                af = np.asarray(me["fr_axis_faces"], np.int64).ravel()
                af = af[:len(af) // 3 * 3].reshape(-1, 3)
                mine = [r for r, k in zip(own, af[:, 2]) if int(k) in set(on) and r > 1e-6]
                if mine:
                    radii = mine
            dia = 2.0 * min(radii)
    _THREADS[key] = (extent, dia)
    return extent, dia


def spin_for(ob, off, view=None):
    """Task 0480j: how ``ob`` turns while it moves by ``off`` (its CAD parent's frame): (point, direction in its own
    frame – the way it travels –, Thread, travel m), or None when it does not turn (not a screw or nut, no round axis,
    a move across its axis, unscrewing off)."""
    from ..core import unscrew
    if view is not None and not unscrew_on(view):
        return None
    if ob.type != "MESH" or ob.data is None or is_merged(ob):
        return None
    if unscrew.fasteners.parse(name_of(ob)) is None:
        return None
    a = axis_of(ob)
    if a is None:
        return None
    d_par = np.array(_own_frame(ob, view) @ Vector(a[1].tolist()))
    sign = unscrew.along(np.asarray(off, float), d_par)
    if not sign:
        return None
    extent, dia = _measure(ob, a)
    th = unscrew.thread_of(name_of(ob), extent, dia)
    if th is None:
        return None
    return (a[0], sign * a[1], th, float(np.linalg.norm(np.asarray(off, float))))


def spins_of(plan: dict, view, by_uid) -> dict:
    """{uid: spin} of a plan's pieces that turn out (only the fastener pieces of the view are looked at)."""
    out: dict = {}
    if view is None or not unscrew_on(view):
        return out
    for uid, (off, _why) in plan.items():
        ob = by_uid.get(uid)
        if ob is None:
            continue
        try:
            sp = spin_for(ob, off, view)
        except ReferenceError:
            continue
        if sp is not None:
            out[uid] = sp
    return out


def spun(sp, share: float) -> Matrix:
    """The turn (in the piece's own frame) of a spin at ``share`` of its own way."""
    from ..core import unscrew
    if sp is None:
        return Matrix.Identity(4)
    point, d, th, _travel = sp
    return Matrix(unscrew.spin(point, d, unscrew.angle(th, share)).tolist())


def unscrew_words(scene, view) -> str:
    """The window's row beside "Unscrew fasteners": how many turn out (the active view's kept plan; cheap)."""
    from ..core import unscrew
    if not unscrew_on(view):
        return "off: they slide out"
    if view != active_view(scene) or _S["plan"] is None:
        return ""
    sp = _S["spins"]
    return unscrew.words(len(sp), sum(1 for v in sp.values() if v[2].capped), sum(1 for v in sp.values() if v[2].nut))


def _items(scene, p: dict, view, only: str | None = None) -> list:
    """The ``xview_places.Item``s of the kept plan ``p`` (what moves, and the joints' holders that must not)."""
    from . import xview_places
    return xview_places.items(model(scene), view.kind if view is not None else "", p, _S["spins"], _natural, only)


def _natural(ob) -> Matrix:
    """``ob``'s matrix_basis without the view: what it had before the view moved it, else what it has."""
    uid = uid_of(ob)
    if uid in _S["touched"] and _ours(ob, uid):
        return _S["touched"][uid].copy()
    m = ob.matrix_basis.copy()
    was = _held(ob)
    if was is not None:
        m.translation = was
    return m


def own_basis(ob) -> Matrix:
    """``ob``'s ``matrix_basis`` without the exploded view that may show now – for whoever keeps or compares where a part or
    a joint's axis stands (task 1000a: a try kept the axis where the view had put it and "restored" it there at a save)."""
    return _natural(ob)


HOME = "fr_xv_home"          # task 1000a: on a joint's holder while a view shows: (its own location, the one the view gave it)


def _held(ob):
    """The own location of a joint's holder a view still holds away (None: no view does). Kept on the object, so Ctrl+Z
    and redo bring it back together with the place itself (a redo left the holders off: 1.4 m on a luffing arm)."""
    v = ob.get(HOME)
    if v is None or len(v) != 6 or any(abs(ob.location[i] - v[3 + i]) > 1e-6 * (1.0 + abs(v[3 + i])) for i in range(3)):
        return None
    return Vector(v[:3])


def _let_go(ob, back: bool = False) -> None:
    """The view holds ``ob`` no more; ``back``: and it goes home."""
    if HOME in ob:
        was = _held(ob) if back else None
        if was is not None:
            ob.location = was
        del ob[HOME]


def hold(ob) -> None:
    """``ob``'s ``HOME`` as the kept records say (after another view was shown for a moment)."""
    uid = uid_of(ob)
    if HOME not in ob:
        return
    if uid in _S["touched"] and _ours(ob, uid):
        from . import idprops
        idprops.store_array(ob, HOME, list(_S["touched"][uid].translation) + list(ob.location))
    else:
        del ob[HOME]


def _let_all_go() -> None:
    """Holders a view still holds away though nothing is known to be shown (a redo of a view that is not there now)."""
    for name in list(_S["held"]):
        ob = bpy.data.objects.get(name)
        if ob is not None:
            _let_go(ob, back=True)
    _S["held"].clear()


def _shares(shown: float):
    """uid -> how far that piece is along its way at the slider's ``shown`` (its window counted)."""
    wins = _S["windows"]
    return lambda uid: X.share_at(wins.get(uid), shown)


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
    d = _own_frame(ob) @ Vector(a[1].tolist())
    if d.length < 1e-9:
        return "", None
    d.normalize()
    k = max(range(3), key=lambda i: abs(d[i]))
    return "its round axis", (-d if d[k] < 0 else d)


def cad_local(ob) -> Matrix:
    """Task 0551b (review 0551, 0480c #1): ``ob``'s place in its CAD parent's frame in the CAD pose – every joint at 0,
    no free move, no view – read from what the project keeps, never from where anything stands now. A part a joint (a
    cylinder, a mechanism) carries keeps that place as its CAD basis (``joints._attach`` / ``_detach``, Place's
    ``_rederive``); any other part's Blender parent is its CAD parent. A plan made from these is the same whatever the
    joints, the free moves or another view did (``rest_local`` gives the place in the frames that stand now)."""
    if isinstance(ob.get(build.PROP_CAD_PARENT), bpy.types.Object):
        return build.cad_basis(ob)
    return ob.matrix_parent_inverse @ _rest_basis(ob)


def _depth(view) -> int:
    """How deep a view's plan looks for pieces: By assembly level also spreads the parts inside each sub-assembly."""
    return 2 if view.kind == "LEVELS" else 1


def _branch(ob, mdl: Model):
    """``ob``'s branch as arrays: (objects top first, parent index, depth, rows in scene.objects or None, CAD places in
    the parent's frame (n, 4, 4), meshes) – kept with the model's map while no CAD / rest place was written
    (``build.BASIS_GEN``: Place, a joint made, a model update) – the second Explode reads none of the 100k parts' own
    properties again (task 0551b, 0552 F6)."""
    key = uid_of(ob)
    gen = build.BASIS_GEN[0]
    got = mdl.branches.get(key)
    if got is not None and got[0] == gen:
        return got[1]
    objs, parent, dep = [ob], [-1], [0]
    kids_of, pieces = mdl.tree.children, mdl.pieces
    i = 0
    while i < len(objs):                                   # the branch, top first (a merged object as a whole)
        o = objs[i]
        under = kids_of(o)
        if under and not is_merged(o):                     # (most objects are parts with nothing under them)
            d = dep[i] + 1
            for c in under:
                if c in pieces:
                    objs.append(c)
                    parent.append(i)
                    dep.append(d)
        i += 1
    n = len(objs)
    local = np.empty((n, 4, 4))
    local[0] = np.eye(4)
    carried, cad_k, rest_k = build.PROP_CAD_PARENT, build.PROP_CAD_BASIS, build.PROP_REST_BASIS
    vals, plain = [None] * n, np.zeros(n, bool)
    for k in range(1, n):
        o = objs[k]
        if isinstance(o.get(carried), bpy.types.Object):
            v = o.get(cad_k)
        else:
            v = o.get(rest_k) or o.get(cad_k)
            plain[k] = True
        vals[k] = v.to_list() if v is not None and len(v) == 16 else list(np.array(o.matrix_basis, float).reshape(-1))
    if n > 1:
        local[1:] = np.array(vals[1:], float).reshape(-1, 4, 4)
    rows = [mdl.row.get(o.name) for o in objs]
    rows = None if None in rows else np.array(rows, int)
    has = np.array([o.type == "MESH" for o in objs])
    out = (objs, parent, dep, rows, local, plain, has)
    mdl.branches[key] = (gen, out)
    return out


def node(ob, mdl: Model, depth: int = 1) -> X.Node:
    """``ob`` and its pieces as plain data for the plan: a ``Node`` for ``ob`` and for each piece down to ``depth``
    levels (By assembly level: 2), each with the box of everything under it (0552 F6: one pass over the branch with
    NumPy, ``X.branch_boxes`` – no ``Node`` for every object of a 100k model). Places in the CAD pose (``cad_local``).
    """
    t = time.perf_counter()
    objs, parent, dep, rows, local, plain, has = _branch(ob, mdl)
    n = len(objs)
    pis = mdl.parent_inverses()
    bbs = mdl.bound_boxes()
    if pis is None or bbs is None or rows is None:          # the scene changed since the map: read one by one
        pis = np.array([np.array(o.matrix_parent_inverse) for o in objs])
        bbs = np.array([[c[:] for c in o.bound_box] for o in objs], float)
    else:
        pis, bbs = pis[rows], bbs[rows]
    local = local.copy()
    local[plain] = pis[plain] @ local[plain]
    lo, hi = bbs[:, 0], bbs[:, 6]                           # (Blender's order: corner 0 = the low end, 6 = the high)
    wlo, whi, whas = X.branch_boxes(parent, dep, local, lo, hi, has)

    def make(k):
        o = objs[k]
        return X.Node(uid_of(o), assembly=o.get(build.PROP_KIND) == "assembly", rest=local[k],
                      box=(wlo[k], whi[k]) if whas[k] else None, axis=axis_of(o),
                      merged=int(o.get("fr_merged", 0) or 0))
    nodes = {0: make(0)}
    for k in np.flatnonzero(np.asarray(dep) <= depth)[1:].tolist():
        nodes[k] = make(k)
        nodes[parent[k]].children.append(nodes[k])
    STATS["node_s"] = time.perf_counter() - t
    STATS["node_objects"] = n
    return nodes[0]


# ---------------------------------------------------------------------------
# views
# ---------------------------------------------------------------------------

def views(scene):
    return scene.fresing.exploded_views


def active_view(scene):
    s = scene.fresing
    i = s.exploded_views_index
    return s.exploded_views[i] if 0 <= i < len(s.exploded_views) else None


def row_offset(view, r) -> Vector:
    """A row's offset at the view's Spread now (task 0551b, 0550 row 23): a hand move made at Spread a is that move x
    Spread / a – it stays relative to its parent and grows with the others, as Explode's own offsets do (the boom no
    longer runs into a trolley pulled out by hand). A row made before (``spread_at`` 0) or at Spread 0 stays as it is."""
    o = Vector(r.offset)
    a = r.spread_at
    return o * (view.spread / a) if a > 1e-9 else o


def rows_of(view) -> list:
    return [X.Row(r.uid, tuple(row_offset(view, r)), r.keep, r.together,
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


def _view_key(view) -> tuple:
    """What a view's plan depends on of the view itself: its name, target, kind, spread and rows."""
    return (view.name, view.target, view.kind, view.start, round(view.spread, 6), unscrew_on(view),
            tuple((r.uid, tuple(round(v, 7) for v in r.offset), round(r.spread_at, 6), r.keep, r.order_only,
                   r.together, r.win_set, round(r.win_start, 4), round(r.win_end, 4)) for r in view.parts))


def _key(view, mdl, scene=None) -> tuple:
    """What the kept plan was made from: the structure and the view (task 0551b: never the joint values or where the
    pieces stand – the plan is made from the CAD pose, ``cad_local``)."""
    real = None
    if view.kind == "REALISTIC" and scene is not None:
        from . import freeways
        real = (freeways.ready(scene, view), freeways.running())
    return (mdl.sig(), real) + _view_key(view)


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
        p = X.plan(node(target, mdl, _depth(view)), view.kind, view.spread, rows, known=mdl.by_uid, given=given)
        out = {uid: (Vector(o.tolist()), why) for uid, (o, why) in p.items() if uid in mdl.by_uid}
        wins = _windows(view, out, rows, given_w if view.kind == "REALISTIC" else None)
    _S["plan"], _S["key"], _S["windows"] = out, key, wins
    _S["spins"] = spins_of(out, view, mdl.by_uid)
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


def plan_of(scene, view, windows: dict | None = None, spins: dict | None = None) -> dict:
    """Task 0480f: the plan of any view – the active one's kept plan, another's worked out without touching what the
    window keeps (Build, a sequence that ends in a view). ``windows`` (a dict) gets each piece's part of the slider
    (task 0480i: a realistic take-apart's pieces leave one round after another; a row's own From / To); ``spins`` (a
    dict) gets each screw or nut that turns out (task 0480j, ``spin_for``)."""
    if view is None:
        return {}
    if view == active_view(scene):
        p = plan(scene, view)
        if windows is not None:
            windows.update(_S["windows"])
        if spins is not None:
            spins.update(_S["spins"])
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
    p = X.plan(node(target, mdl, _depth(view)), view.kind, view.spread, rows, known=mdl.by_uid, given=given)
    out = {uid: (Vector(o.tolist()), why) for uid, (o, why) in p.items() if uid in mdl.by_uid}
    if windows is not None:
        windows.update(_windows(view, out, rows, given_w))
    if spins is not None:
        spins.update(spins_of(out, view, mdl.by_uid))
    return out


def show_view(scene, view, shown: float) -> int:
    """Task 0480f: a saved scene (or the turntable) shows ``view`` at ``shown`` (0 … 1): it becomes the active view and
    the window's slider follows, so the window shows what stands. Under the Client view's lock (task 0696, review 0667
    anim #1) nothing of the project changes: ``view`` itself is shown (``show(view=)``, as the lock's sliders do) – the
    active view and the window's slider stay, and the lock puts the model back when it goes off."""
    if locked(scene):
        from . import xview_client
        xview_client.shown_by_app(scene)
        if _S["touched"] and _S.get("view") != view.name:
            reset(scene)                       # another view stands: plan this one from the CAD places (as a slider)
            bpy.context.view_layer.update()
        _S["plan"] = None
        _S["key"] = None
        return show(scene, shown, view)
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


def _put_basis(ob, m: Matrix) -> None:
    """``matrix_basis``; a joint's holder (task 1000a) only its location: its turn and size are the joint's own."""
    if ob.get(build.PROP_KIND) in build.MODEL_KINDS:
        ob.matrix_basis = m
    else:
        ob.location = m.translation


def _object(mdl, uid: str):
    """The object of a record of ``touched``: a piece of the model by its uid, a joint's holder by its name."""
    ob = mdl.by_uid.get(uid)
    return ob if ob is not None else mdl.scene.objects.get(_S["names"].get(uid, uid))


def _set_basis(ob, m: Matrix, piece: bool = True) -> None:
    """``piece``: a piece of the plan (its own place is the CAD file's); else a joint's holder or what goes along with
    its sub-assembly: its own place is kept on it (``HOME``)."""
    uid = uid_of(ob)
    if uid not in _S["touched"] or not _ours(ob, uid):
        _S["touched"][uid] = _natural(ob) if not piece else ob.matrix_basis.copy()   # where it stood before (CAD, or
        _S["names"][uid] = ob.name                                                   # what moved it since)
    _put_basis(ob, m)
    if not piece:
        from . import idprops
        idprops.store_array(ob, HOME, list(_S["touched"][uid].translation) + list(ob.location))
        _S["held"].add(ob.name)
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
    at = _shares(shown)
    # task 1000a: all worked out first, then placed – a joint's holders stand still, so nothing turns on the way
    for it, m in [(it, it.at(at)) for it in _items(scene, p, v)]:
        try:
            _set_basis(it.ob, m, it.piece)
        except ReferenceError:
            continue
        now.add(it.uid)
    for uid in [u for u in _S["touched"] if u not in now]:
        ob = _object(mdl, uid)
        m = _S["touched"].pop(uid)
        if ob is not None:
            try:
                if _ours(ob, uid):
                    _put_basis(ob, m)
                _let_go(ob)
            except ReferenceError:
                pass
        _S["put"].pop(uid, None)
        _S["names"].pop(uid, None)
    _S["batch"]["key"] = None
    _S["rows_key"] = _view_key(v) if v is not None else None
    _S["shown"] = shown                        # task 0480f: how far it stands (a saved scene keeps it)
    STATS["show_s"] = time.perf_counter() - t0
    STATS["show_pieces"] = len(now)
    return len(now)


def reset(scene) -> int:
    """Every piece a view moved back where it was before (the CAD place, or a pose's free move)."""
    if not _S["touched"]:
        # task 0696 (study 0669 G3): nothing moved – no model of the whole project (1.7 s at 100k objects on every Build)
        _S["put"].clear()
        _S["names"].clear()
        _S["stand"] = None
        _S["batch"]["key"] = None
        _let_all_go()
        return 0
    mdl = model(scene)
    n = 0
    for uid, m in list(_S["touched"].items()):
        ob = _object(mdl, uid)
        if ob is not None:
            try:
                if _ours(ob, uid):                     # moved by something else since: that place stays
                    _put_basis(ob, m)
                    n += 1
                _let_go(ob)
            except ReferenceError:
                pass
    _let_all_go()
    _S["touched"].clear()
    _S["put"].clear()
    _S["names"].clear()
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
        mdl = model(scene or bpy.context.scene)
    except (AttributeError, ReferenceError):
        return False
    return any(ob is not None and _ours(ob, uid) for uid, ob in ((u, _object(mdl, u)) for u in _S["touched"]))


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
        return Vector((0, 0, 0)) if r.keep else row_offset(view, r)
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
    off = Vector(offset)
    sp = spin_for(ob, off, view)                     # task 0480j: a screw dragged along its axis turns too
    if sp is not None:
        _S["spins"][uid] = sp
    else:
        _S["spins"].pop(uid, None)
    if store:
        r = row_of(view, uid, make=True)
        r.keep = False
        r.order_only = False
        r.offset = off
        r.spread_at = view.spread                    # (#9: the move grows with Spread from here)
    p = _S["plan"] if _S["plan"] is not None else {}
    p[uid] = (off.copy(), "moved")
    at = _shares(state().shown / 100.0 if shown is None else shown)
    for it, m in [(it, it.at(at)) for it in _items(scene, p, view, only=uid)]:
        _set_basis(it.ob, m, it.piece)                # (task 1000a: the piece, and what a joint hangs on it)
    if _S["plan"] is not None:
        if store:
            _S["key"] = _key(view, mdl, scene)
    if store and _S.get("view") == view.name:
        _S["rows_key"] = _view_key(view)
    b = _S["batch"]
    if b["key"] is not None:
        if b["key"][0] != uid:
            b["key"] = None             # the overlay is about another piece (this one may be inside it)
        elif store:
            b["key"] = (uid, id(mdl), _S["key"])     # task 0551b (0480c #4): the piece's own triangles in its own
    return time.perf_counter() - t                  # frame stay – drawn with the drag's matrix, never made again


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


def _under():
    """The dark under-line colour for texts and lines with no backing (task 0549a3); None = nothing to add."""
    try:
        from . import ui_colours
        return ui_colours.palette().under
    except Exception:  # noqa: BLE001 - no theme / no Blender: draw as before
        return None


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
        under = _under()
        if st is not None:
            lines = _stand_boxes(scene, mdl, st["shown"], view_named(scene, st.get("view")))
            if lines:
                gpu.state.depth_test_set("LESS_EQUAL")
                sh = gpu.shader.from_builtin("POLYLINE_UNIFORM_COLOR")
                sh.uniform_float("viewportSize", (context.region.width, context.region.height))
                if under is not None:
                    sh.uniform_float("lineWidth", 5.5)
                    sh.uniform_float("color", under)
                    batch_for_shader(sh, "LINES", {"pos": lines}).draw(sh)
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
                a, e = m @ (c - d * size), m @ (c + d * size)
                if under is not None:
                    sh.uniform_float("lineWidth", 7.0)
                    sh.uniform_float("color", under)
                    batch_for_shader(sh, "LINES", {"pos": [a[:], e[:]]}).draw(sh)
                sh.uniform_float("lineWidth", 3.0)
                sh.uniform_float("color", joint_show.ARROW)
                batch_for_shader(sh, "LINES", {"pos": [a[:], e[:]]}).draw(sh)
        from . import xview_trails
        xview_trails.draw(context, scene)            # task 0480h: the trail lines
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
    _S["names"].clear()
    _S["held"].clear()
    _S["lost"] = {}
    _S["stand"] = None
    _S["drag"] = None
    _S["outline"].clear()
    _show_saved()                                # task 0551b, 0550 row 2: the view shown at save shows again. Now, not
    #                                              in a timer (task 0809): Blender takes its first undo step right after
    #                                              the load handlers – a view shown later was no part of it, and the first
    #                                              Ctrl+Z assembled the model again


@persistent
def _on_load_pre(_dummy=None):
    """Task 0809: ``_on_load`` runs after every other load handler, as they have tidied the project by then (handlers
    added since the app started included)."""
    lst = bpy.app.handlers.load_post
    if _on_load in lst:
        lst.remove(_on_load)
        lst.append(_on_load)


SAVED_KEY = "fr_xv_at_save"       # task 0551b: {"view": name, "shown": 0 … 1} on the scene – what showed when it was saved


def _show_saved(scene=None):
    """Task 0551b (0550 row 2): a project saved with an exploded view shown opens showing it – the file itself keeps
    the CAD places (places are derived), so the view is worked out again from its choices. A view deleted since: the
    crane stays assembled."""
    try:
        scene = scene or bpy.context.scene
        if scene is None or not hasattr(scene, "fresing"):
            return None
        at = scene.get(SAVED_KEY)
        if not at or _S["touched"]:
            return None
        view = view_named(scene, str(at.get("view", "")))
        share = float(at.get("shown", 1.0))
        if view is None or share <= 0.0:
            return None
        (getattr(bpy.context, "view_layer", None) or scene.view_layers[0]).update()   # (a cylinder's rod hangs on
        #                                          places Blender has not worked out yet at load)
        if view == active_view(scene):
            show_view(scene, view, share)
        else:                                    # (a view the Client view's slider showed, not the window's)
            show(scene, share, view)
        STATS["load"] = f"shown: {view.name} at {share * 100.0:.0f} %"
    except Exception as exc:  # noqa: BLE001 - opening a project never fails on this
        print("Fresing Render (exploded views):", exc)
    return None


def _stands(ob, m: Matrix) -> bool:
    """``ob``'s ``matrix_basis`` is ``m`` (Blender keeps 32 bits)."""
    b = ob.matrix_basis
    return all(abs(b[i][j] - m[i][j]) <= 1e-5 * (1.0 + abs(m[i][j])) for i in range(3) for j in range(4))


@persistent
def _on_undo(_dummy=None):
    """Ctrl+Z / redo put back the places and the views' rows of that moment (task 0551b, review 0551, 0480c #2 + #5).

    * The undo left the view's rows and every piece it placed as they were (an undo of anything else): nothing is
      worked out – the kept plan stays (100k ship: was ~4.6 s per undo, the whole plan and ``show`` again).
    * Otherwise what stands is that moment's: a piece counts as the view's only where it stands at that moment's plan
      (the rows the undo brought back) – nothing is moved. A view the user had put away (a pose applied, Shown 0 %,
      deleted) stays away; a piece a pose moved keeps the pose's place."""
    _S["model"] = None             # the objects are new Python objects; the places they had before stay by uid
    _S["batch"]["key"] = None
    _S["drag"] = None
    _S["stand"] = None
    if not _S["touched"] and not _back_again():
        forget()
        STATS["undo"] = "nothing shown"
        return
    t = time.perf_counter()
    try:
        scene = bpy.context.scene
        if scene is None or not hasattr(scene, "fresing"):
            return
        view = view_named(scene, _S.get("view"))
        if view is not None and _view_key(view) == _S.get("rows_key"):
            obs = bpy.data.objects                  # (a name lookup searches the file: 2.6 ms each at 100k objects –
            if len(_S["touched"]) > 16:             # one map of every name is 0.03 s)
                obs = {o.name: o for o in obs}
            if all((o := obs.get(_S["names"].get(uid, ""))) is not None and _ours(o, uid) for uid in _S["touched"]):
                STATS["undo"] = "kept"
                return
        _undo_relaid(scene, view)
    except Exception as exc:  # noqa: BLE001 - an undo handler never fails loudly
        print("Fresing Render (exploded views):", exc)
    finally:
        STATS["undo_s"] = time.perf_counter() - t


def _lose(uids) -> None:
    """An undo took these pieces out of the view: a redo may bring them back (``_back_again``)."""
    _S["lost"] = {uid: (_S["names"].get(uid, uid), _S["touched"][uid], _S["put"][uid]) for uid in uids
                  if uid in _S["touched"] and uid in _S["put"]}


def _back_again() -> bool:
    """A redo put back what an undo had taken out of the view: the pieces are the view's again, each with its own place
    (task 1000a: without this the exploded place was then taken for the piece's own)."""
    lost = _S["lost"]
    moved = [(name, put) for name, was, put in lost.values() if (was.translation - put.translation).length > 1e-6][:16]
    if not any((o := bpy.data.objects.get(name)) is not None and _stands(o, put) for name, put in moved):
        return False
    obs = {o.name: o for o in bpy.data.objects} if len(lost) > 16 else bpy.data.objects
    for uid, (name, was, put) in lost.items():
        ob = obs.get(name)
        if ob is not None and _stands(ob, put):
            _S["touched"][uid], _S["put"][uid], _S["names"][uid] = was, put, name
    _S["lost"] = {}
    return True


def _undo_relaid(scene, view) -> None:
    """The undo changed the view's rows or moved its pieces: which pieces stand where that moment's plan puts them."""
    forget()
    if view is None:                                       # the view is gone at that moment: nothing is the view's
        _lose(_S["touched"])
        _S["touched"].clear()
        _S["put"].clear()
        _S["names"].clear()
        STATS["undo"] = "view gone"
        return
    p = plan(scene, view)
    mdl = model(scene)
    wins = _S["windows"]
    try:
        win = state().shown / 100.0
    except AttributeError:
        win = 1.0
    from . import xview_places
    kept = _S["touched"]

    def own(ob):
        return kept[uid_of(ob)].copy() if uid_of(ob) in kept else _natural(ob)
    its = xview_places.items(mdl, view.kind, p, _S["spins"], own)
    best, best_n, wi = None, 0, None
    for share in dict.fromkeys((win, _S.get("shown", 1.0), 1.0)):
        if share <= 0.0:
            continue
        at = _shares(share)
        n = sum(1 for it in its if it.piece and _stands(it.ob, it.at(at)))
        if n > best_n:
            best, best_n, wi = share, n, at
    keep = set()
    if best is not None:
        for it in its:
            if not _stands(it.ob, it.at(wi)):
                continue
            if it.uid not in kept:                           # (redo of a move that placed it first)
                kept[it.uid] = it.base.copy()
            keep.add(it.uid)
            _S["names"][it.uid] = it.ob.name
            _S["put"][it.uid] = it.ob.matrix_basis.copy()
    gone = [u for u in _S["touched"] if u not in keep]
    if gone:                                               # (looked at only once nothing of the view stands)
        _lose(gone)
    for uid in gone:
        _S["touched"].pop(uid, None)
        _S["put"].pop(uid, None)
        _S["names"].pop(uid, None)
    if keep:
        _S["shown"] = best
        _S["rows_key"] = _view_key(view)
        if abs(win - best) > 1e-6:
            _S["quiet"] = True
            try:
                state().shown = best * 100.0
            except AttributeError:
                pass
            finally:
                _S["quiet"] = False
    STATS["undo"] = f"relaid: {len(keep)} of {len(p)} pieces stand"


@persistent
def _save_pre(_dummy=None):
    """The file keeps the places the pieces had before a view moved them (places are derived)."""
    scene = bpy.context.scene
    _S["saved"] = None
    for sc in bpy.data.scenes:                   # task 0551b: only the scene saved now says what it showed
        if SAVED_KEY in sc and not sc.library:
            del sc[SAVED_KEY]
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
            _S["stood"] = {uid: (m, _S["names"].get(uid, uid)) for uid, m in _S["put"].items()}
            what = other if other is not None else active_view(scene)
            if what is not None and shown > 0.0:
                scene[SAVED_KEY] = {"view": what.name, "shown": float(shown)}
        reset(scene)
    if _S["outline"]:
        keep = dict(_S["outline"])
        outline(False)
        _S["outline_saved"] = keep


def _as_it_stood(stood: dict) -> None:
    """A save moves nothing (task 1000a): a joint turned while the view shows leaves the pieces where it took them – shown
    afresh at that pose they would jump."""
    for uid, (m, name) in stood.items():
        put = _S["put"].get(uid)
        if put is None or max(abs(put[i][j] - m[i][j]) for i in range(3) for j in range(4)) < 1e-7:
            continue
        ob = bpy.data.objects.get(name)
        if ob is not None:
            _set_basis(ob, m, HOME not in ob)


@persistent
def _save_post(_dummy=None):
    was = _S.pop("saved", None)
    if was is not None:
        scene = bpy.context.scene
        if scene is not None and scene.name == was[0]:
            show(scene, was[1], view_named(scene, was[2]))
            _as_it_stood(_S.get("stood") or {})
    _S.pop("stood", None)
    if _S.pop("outline_saved", None):
        outline(True)


HANDLERS = (("load_pre", _on_load_pre), ("load_post", _on_load), ("undo_post", _on_undo), ("redo_post", _on_undo),
            ("save_pre", _save_pre), ("save_post", _save_post), ("depsgraph_update_post", _on_depsgraph))


def register() -> None:
    bpy.utils.register_class(FRXVWindow)
    bpy.types.WindowManager.fresing_xv = bpy.props.PointerProperty(type=FRXVWindow)
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn not in lst:
            lst.append(fn)
    from . import ops_xviews
    ops_xviews.add_keys()                        # task 0600 (b): drag the piece straight in the 3D view


def unregister() -> None:
    from . import ops_xviews
    ops_xviews.remove_keys()
    overlay_off()
    for name, fn in HANDLERS:
        lst = getattr(bpy.app.handlers, name)
        if fn in lst:
            lst.remove(fn)
    if hasattr(bpy.types.WindowManager, "fresing_xv"):
        del bpy.types.WindowManager.fresing_xv
    bpy.utils.unregister_class(FRXVWindow)
