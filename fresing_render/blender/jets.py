"""Jets and sprays of water in the scene (task 0898c; the water itself is ``core/jets.py``, how it is drawn ``jets_look.py``).

* ``scene.fresing.jets`` = the list. A row's **nozzle** is an empty fixed to the part it was made on: +Z the way the water
  goes. What moves the part – a joint, a drive, the ship – moves the nozzle.
* **Before Build** a jet sprays from where it stands now; moving the frame lets it run.
* **Build & play** reads where every nozzle goes, how far it is open (the steps "Spray water", ``steps/jet.py``) and where the
  water sent at each moment meets something that may itself have moved by then (``jets_world.py``). That table is kept on the
  nozzle (about 1 MB a minute); the water is worked out from it for the frame shown, never stored.
* Per nozzle three meshes are written at a frame change – drops, puffs, the unbroken water – and thin wet skins over what it
  lands on, which ride with it.

Everything a frame handler writes goes into datablocks that are there (``live_made``)."""

from __future__ import annotations

import json
import threading
import time

import bpy
import numpy as np
from bpy.app.handlers import persistent
from bpy.props import (BoolProperty, CollectionProperty, EnumProperty, FloatProperty, FloatVectorProperty, IntProperty,
                       PointerProperty, StringProperty)
from mathutils import Matrix, Vector

from ..core import jets as J
from ..core import jets_wet as W
from . import live_made
from .props import _row_shows

COLLECTION = "FR jets"
NOZZLE = "fr_jet_nozzle"              # on a nozzle's empty: its row's key
DRAW, OF = "fr_jet_draw", "fr_jet_of"      # on what is drawn: its role, its row's key
FILM = "fr_jet_film"                  # on the nozzle: what the Build found (JSON) …
ARRAYS = "fr_jet_a_"                  # … and its tables
KEY = "fr_jets_built"                 # on the scene: what the Build was made of
STEP = "JET"
LAYERS = 256                          # see-through layers a view may pass
ROOM = 1024                           # a mesh grows by so many points
STILL_T = 20.0                        # s it has been spraying when nothing is built
_RUN: dict = {}                       # (scene, row key) -> _Run
_STATE = {"busy": 0, "due": 0.0, "wet_due": 0.0, "said": "", "shown": None}
STATS: dict = {}


# =============================================================================
# the settings
# =============================================================================

def _kind_changed(self, _context):
    k = J.KINDS[self.kind]
    _STATE["busy"] += 1
    try:
        self.flow, self.bar, self.spread = k.flow, k.bar, k.spread
        if k.width:
            self.width = max(self.width, 0.0) or k.width
    finally:
        _STATE["busy"] -= 1
    _changed(self, _context)


def _changed(self, _context):
    if not _STATE["busy"]:
        changed(self.id_data)


def _wet_changed(self, _context):
    changed(self.id_data)


class FRJet(bpy.types.PropertyGroup):
    """One nozzle."""
    key: StringProperty()
    name: StringProperty(name="Name", description="What the list and the steps call it")
    part: PointerProperty(type=bpy.types.Object)
    uid: StringProperty()                 # the part's ID (stays right through a model update); '' = a prop
    nozzle: PointerProperty(type=bpy.types.Object)
    mount: FloatVectorProperty(size=16)   # the nozzle's place in the part's coordinates: x ahead, z up
    made_by: StringProperty()             # which of the part's own marks it was made from ("0", "1" …; tasks/0898/JET-API.md)
    kind: EnumProperty(
        name="Kind", update=_kind_changed, description="What kind of jet it is. Its litres, pressure and angle are set to match",
        items=[(k.id, k.label, k.text, i) for i, k in enumerate(J.KINDS.values())])
    on: BoolProperty(
        name="Sprays from the start", default=True, update=_changed,
        description="On: it sprays from the first picture on – unless its first step in 6 Animation is Turn on: then it waits for that. Off: only such a step opens it")
    flow: FloatProperty(
        name="Water", default=3000.0, min=0.5, max=40000.0, soft_max=8000.0, precision=0, step=1000, update=_changed,
        description="Litres a minute. More water: a thicker jet that goes farther")
    bar: FloatProperty(
        name="Pressure", default=8.0, min=0.2, max=400.0, soft_max=20.0, precision=1, step=50, update=_changed,
        description="Bar at the nozzle. More pressure: faster water, a longer arc")
    spread: FloatProperty(
        name="Angle", default=2.4, min=0.5, max=180.0, precision=0, step=100, update=_changed,
        description="How wide it opens, in degrees: 2 to 4 for a full jet, 30 to 60 for a cone or a mist")
    width: FloatProperty(
        name="Width", default=2.4, min=0.1, max=40.0, unit="LENGTH", precision=2, update=_changed,
        description="How long the spray bar is, from its first small nozzle to its last")
    turn: FloatProperty(
        name="Left / right", default=0.0, min=-360.0, max=360.0, precision=1, step=100, update=_changed,
        description="Degrees to the left (+) or right (-) of where the nozzle was put. Or drag the blue dot in the view")
    rise: FloatProperty(
        name="Up / down", default=30.0, min=-90.0, max=90.0, precision=1, step=100, update=_changed,
        description="Degrees above level. About 35 throws the water farthest")
    roll: FloatProperty(
        name="Turned round its way", default=0.0, min=-180.0, max=180.0, precision=0, step=500, update=_changed,
        description="Turns a flat fan or a spray bar about the way the water goes")
    seed: IntProperty(
        name="Another pattern", default=0, min=0, max=9999, update=_changed,
        description="Another number: the same jet with its drops in other places. Two jets side by side then differ")


class FRJets(bpy.types.PropertyGroup):
    """5 Scene & Render > Sprays water."""
    items: CollectionProperty(type=FRJet)
    index: IntProperty(name="Nozzle", default=0, **_row_shows("jets", "index"),
                       description="A click shows the part that sprays water and the nozzle's settings below")
    wet: BoolProperty(
        name="Wet ground and pools", default=True, update=_wet_changed,
        description="What the water lands on gets dark and wet, it runs down walls and stands on the ground; foam stays lying")


SCENE_PROPS = {"jets": PointerProperty(type=FRJets)}
STEP_PROPS = {
    "jet": StringProperty(name="Nozzle", description="The nozzle this step is about (its own number in the project)"),
    "jet_do": EnumProperty(
        name="Does", default="ON", description="What the nozzle does at this step",
        items=[("ON", "Turn on", "The water comes: weak at first, then with the full pressure"),
               ("OFF", "Turn off", "The water stops: the jet collapses, the last of it dribbles out"),
               ("SWING", "Swing to", "The nozzle turns to another direction over the step's duration; the water that is in the "
                                     "air flies on where it was sent")]),
    "jet_turn": FloatProperty(name="Left / right", default=0.0, min=-720.0, max=720.0, precision=1, step=100,
                              description="Where it points at the end of the step: degrees to the left (+) or right (-) of where it was put"),
    "jet_rise": FloatProperty(name="Up / down", default=30.0, min=-90.0, max=90.0, precision=1, step=100,
                              description="Where it points at the end of the step: degrees above level"),
}


def settings(scene) -> FRJets:
    return scene.fresing.jets


def items(scene):
    return scene.fresing.jets.items


def get(scene, key: str):
    return next((it for it in items(scene) if it.key == key), None) if key else None


def active(scene):
    s = settings(scene)
    return s.items[s.index] if 0 <= s.index < len(s.items) else None


def spec_of(it) -> J.Spec:
    return J.Spec(it.kind, it.flow, it.bar, it.spread, it.width, it.seed).fit()


def _k(scene, key: str) -> tuple:
    """Two scenes have each its own water."""
    return scene.session_uid, key


def run_of(scene, key: str):
    return _RUN.get(_k(scene, key))


def alive(it) -> bool:
    """Its part is still in the project."""
    ob = it.part
    return ob is not None and ob.name in it.id_data.objects


def of(scene, ob) -> list:
    """The nozzles on ``ob`` and below it."""
    def on(p):
        while p is not None:
            if p == ob:
                return True
            p = p.parent
        return False
    return [it for it in items(scene) if it.part is not None and on(it.part)]


# =============================================================================
# making a nozzle
# =============================================================================

def _own_collection(scene):
    """This scene's, or None (a copied scene brings its own)."""
    return next((c for c in scene.collection.children if c.name.startswith(COLLECTION)), None)


def _collection(scene):
    col = _own_collection(scene)
    if col is None:
        col = live_made.made("collections", bpy.data.collections.new(COLLECTION))
        scene.collection.children.link(col)
    return col


def _rigid(M) -> np.ndarray:
    M = np.array(M, float)
    M[:3, :3] /= np.maximum(np.linalg.norm(M[:3, :3], axis=0), 1e-12)
    return M


def _mount(part, at, way) -> tuple:
    """(the mount in the part's coordinates, turn, rise): at ``at`` (world), x ahead along ``way``'s level part, z up."""
    way = Vector(way).normalized()
    flat = Vector((way.x, way.y, 0.0))
    if flat.length < 0.05:                                       # straight up or down: ahead = away from the machine's middle
        from . import build
        root = build.model_root_of(part) or part
        c = root.matrix_world.translation
        flat = Vector((at[0] - c.x, at[1] - c.y, 0.0))
        flat = flat if flat.length > 0.05 else Vector((1.0, 0.0, 0.0))
    x = flat.normalized()
    z = Vector((0, 0, 1.0))
    y = z.cross(x)
    W0 = Matrix((x, y, z)).transposed().to_4x4()
    W0.translation = Vector(at)
    turn, rise = J.angles(W0.to_3x3().transposed() @ way)
    if abs(turn) > 0.01 and abs(rise) > 80:
        turn = 0.0
    from . import logic
    return logic.world(part).inverted() @ W0, turn, rise


def place_on(ob, kind: str) -> tuple:
    """(at, way, across, width) in the world, worked out from the part's shape: a long part sprays out of its far end, a bar
    along its length, any other out of its middle's outermost side."""
    from . import air, build, logic, machining
    M = logic.world(ob)
    k = J.KINDS[kind]
    pts = np.asarray(machining._mesh_points(ob), float) if ob.type == "MESH" and len(ob.data.vertices) else np.zeros((1, 3))
    P = pts @ np.array(M, float)[:3, :3].T + np.array(M, float)[:3, 3]
    if len(pts) < 8 and ob.type == "MESH":                       # (one of the app's vehicles: drawn from shared shapes)
        from . import jets_world
        got = jets_world.pieces(bpy.context.scene, only=ob).get(ob, ())
        if got:
            P = np.concatenate([np.array([tuple(T @ v.co) for v in me.vertices]) for me, T in got])
    c = (P.min(0) + P.max(0)) / 2
    Q = P - P.mean(0)
    val, vec = np.linalg.eigh(Q.T @ Q / max(len(Q), 1))
    size = np.array([np.ptp(P @ vec[:, i]) for i in range(3)])
    axis, L, thick = vec[:, 2], float(size[2]), float(size[:2].max())
    long = L > 1.6 * max(thick, 1e-6)
    root = build.model_root_of(ob)
    middle = np.array(root.matrix_world.translation, float) if root is not None and root != ob else np.array([c[0], c[1], c[2] - 1.0])
    kids = [o for o in (root.children_recursive if root is not None and len(bpy.context.scene.objects) < 4000 else ()) if o.type == "MESH"]
    if kids:
        b = np.array([tuple(logic.world(o) @ Vector(v)) for o in kids[:400] for v in o.bound_box])
        middle = (b.min(0) + b.max(0)) / 2
    outward = c - middle
    outward[2] = 0
    outward = outward / np.linalg.norm(outward) if np.linalg.norm(outward) > 0.02 else np.array([1.0, 0, 0])
    el = np.radians(k.height)

    def ahead(h):
        return np.array([h[0] * np.cos(el), h[1] * np.cos(el), np.sin(el)])
    if k.shape == J.BAR:
        across = axis if long else np.cross([0, 0, 1.0], outward)
        across = across * [1, 1, 0] if abs(across[2]) < 0.9 else np.array([0, 1.0, 0])
        across = across / np.linalg.norm(across)
        out = np.cross(across, [0, 0, 1.0])
        out = out * (1 if out @ outward >= 0 else -1)
        at = np.array([c[0], c[1], P[:, 2].min() - 0.01])
        return at, ahead(out), across, (L if long else k.width)
    if k.shape == J.BURST:                                       # out of its side, upwards
        side = np.array([0, 0, 1.0]) - (axis * axis[2] if long else 0)
        side = side / np.linalg.norm(side) if np.linalg.norm(side) > 0.2 else outward
        way = side * np.sin(el) + outward * np.cos(el)
        way = way - (axis * (way @ axis) if long else 0)
        way = way / np.linalg.norm(way)
        mid = np.abs(Q @ axis) < 0.3 * L if long else np.ones(len(P), bool)
        near = P[mid] if mid.any() else P
        r = float(((near - c) @ way).max()) if mid.any() else thick / 2
        return c + way * (max(r, 0.0) + 0.01), way, None, 0.0
    if long:
        # water leaves at the thin end; when both are alike at the one that looks away from the machine
        q = Q @ axis
        r = np.linalg.norm(Q - np.outer(q, axis), axis=1)
        a, b = (float(r[z].max()) for z in (q < q.min() + 0.04 * L, q > q.max() - 0.04 * L))
        s = -1.0 if a < 0.8 * b else 1.0 if b < 0.8 * a else 1.0 if axis @ (c - middle) + 0.3 * axis[2] >= 0 else -1.0
        d = axis * s
        try:                                                     # a turned part: exactly out of its round end
            tip, way = air.detect_nozzle(ob, toward=Vector(c + d * L * 3))
            tip, way = np.array(M @ tip), np.array((M.to_3x3() @ way).normalized())
            if way @ d > 0.7 and np.linalg.norm(tip - (c + d * L / 2)) < 0.35 * L:
                return tip + way * 0.01, way, None, 0.0
        except Exception:  # noqa: BLE001 - the shape's own long way does
            pass
        return c + d * (L / 2 + 0.01), d, None, 0.0
    way = ahead(outward)
    r = float(((P - c) @ way).max())
    return c + way * (r + 0.01), way, None, 0.0


def _new_key(scene) -> str:
    used = {it.key for it in items(scene)}
    used |= {b.jet for a in scene.fresing.animations for b in a.blocks}      # (a step of a nozzle that is gone stays without one)
    n = 1
    while str(n) in used:
        n += 1
    return str(n)


def _name(scene, base: str) -> str:
    used = {it.name for it in items(scene)}
    n, name = 2, base
    while name in used:
        name, n = f"{base} {n}", n + 1
    return name


def add(scene, ob, kind: str, at=None, way=None, across=None, spec: J.Spec | None = None, name: str = "", on: bool = True, made_by: str = ""):
    """A nozzle of ``kind`` on the part or prop ``ob``; ``at`` / ``way`` / ``across`` in the world, or from its shape."""
    from . import build
    width = 0.0
    if at is None or way is None:
        at0, way0, across0, width = place_on(ob, kind)
        at = at0 if at is None else at
        if way is None:
            way, across = way0, across0 if across is None else across
    from . import logic
    if abs(logic.world(ob).to_3x3().determinant()) < 1e-12:
        raise ValueError(f"'{ob.name}' has no size at this moment: go to a moment at which it does")
    M, turn, rise = _mount(ob, at, way)
    s = settings(scene)
    _STATE["busy"] += 1
    try:
        it = s.items.add()
        it.key = _new_key(scene)
        it.kind = kind
        sp = spec or J.preset(kind)
        it.flow, it.bar, it.spread = sp.flow, sp.bar, sp.spread
        it.width = sp.width if spec is not None and sp.width else width or J.KINDS[kind].width or 1.0
        it.part = ob
        it.uid = ob.get(build.PROP_UID, "")
        it.mount = [v for r in M for v in r]
        it.turn, it.rise, it.on, it.made_by = turn, rise, on, made_by
        it.seed = int(it.key) - 1
        if across is not None:
            R = np.array(_rigid(ob.matrix_world @ M))[:3, :3] @ J.aim(turn, rise)
            a = np.asarray(across, float)
            it.roll = float(np.degrees(np.arctan2(a @ R[:, 1], a @ R[:, 0])))
            if abs(it.roll) > 90:                                 # (a bar has no left end)
                it.roll -= np.copysign(180, it.roll)
        it.name = _name(scene, name or J.KINDS[kind].label)
        s.index = len(s.items) - 1
    finally:
        _STATE["busy"] -= 1
    if hasattr(scene.render, "use_lock_interface"):
        scene.render.use_lock_interface = True                    # (the water is written while a film renders)
    it = s.items[s.index]
    _nozzle(scene, it)
    changed(scene)
    return it


def from_marks(scene, root) -> list:
    """A nozzle, shut, for every one a vehicle's maker named on ``root`` or below it (tasks/0898/JET-API.md); one that is
    there already stays as it is. Returns the names of the new ones."""
    out = []
    for ob, i, d in named_on(root):
        if any(it.part == ob and it.made_by == str(i) for it in items(scene)):
            continue
        from . import logic
        M = logic.world(ob)
        R = M.to_3x3()
        it = add(scene, ob, d["kind"], at=M @ Vector(d["at"]), way=R @ Vector(d["way"]), spec=d["spec"], name=d["name"], on=False,
                 across=None if d["across"] is None else (R @ Vector(d["across"])).normalized(), made_by=str(i))
        out.append(it.name)
    return out


def named_on(root) -> list:
    """[(object, number, nozzle)] of the marks on ``root`` and below it."""
    out = []
    if root is None:
        return out
    for ob in [root, *root.children_recursive]:
        if J.MARK in ob:
            out += [(ob, i, d) for i, d in enumerate(J.read_marks(ob[J.MARK]))]
    return out


def remove(scene, rows) -> None:
    keys = [it.key for it in rows]
    s = settings(scene)
    for i in reversed(range(len(s.items))):
        if s.items[i].key in keys:
            noz = s.items[i].nozzle
            s.items.remove(i)
            if noz is not None:
                bpy.data.objects.remove(noz)
    s.index = max(min(s.index, len(s.items) - 1), 0)
    for k in keys:
        _RUN.pop(_k(scene, k), None)
    changed(scene)


def _nozzle(scene, it):
    """The row's empty, made or put right; None when its part is gone."""
    if not alive(it):
        return None
    ob = it.nozzle
    if ob is None or ob.name not in scene.objects or ob.get(NOZZLE) != it.key:
        ob = live_made.made("objects", bpy.data.objects.new(f"FR nozzle {it.name}", None))
        ob[NOZZLE] = it.key
        ob.empty_display_type = "SINGLE_ARROW"
        ob.empty_display_size = 0.35
        ob.hide_render = ob.hide_select = True
        ob.rotation_mode = "QUATERNION"
        _collection(scene).objects.link(ob)
        it.nozzle = ob
    if ob.parent != it.part:
        ob.parent = it.part
    M = Matrix([it.mount[i:i + 4] for i in range(0, 16, 4)])
    if any(abs(ob.matrix_parent_inverse[r][c] - M[r][c]) > 1e-7 for r in range(4) for c in range(4)):
        ob.matrix_parent_inverse = M
    if not (ob.animation_data and ob.animation_data.action):
        q = Matrix(J.aim(it.turn, it.rise, it.roll).tolist()).to_quaternion()
        if ob.rotation_quaternion.rotation_difference(q).angle > 1e-6:
            ob.rotation_quaternion = q
    return ob


# =============================================================================
# one nozzle's water
# =============================================================================

class _Run:
    """What one nozzle's pictures are made from."""

    def __init__(self, key: str, spec, way, sig, down=None):
        self.key, self.spec, self.way, self.sig = key, spec, way, sig
        self.paths = J.Paths(spec, way, down)
        self.hits = J.Hits.none(way.E, self.paths.R)
        self.ground = J.Ground(0, 0, 1.0, np.full((1, 1), -1e6), -1e6)
        self.patches = None                                       # None = not worked out yet
        self.owner = {}                                           # body -> where it stood when its shapes were read
        self.gone = {}                                            # body -> [(from, to)] pictures at which it is not there
        self.drawn = None
        self.laid = {}                                            # wet skin -> the mesh its shape stands in

    def picture(self, t: float):
        return J.picture(self.paths, self.hits, self.ground, t)


def wind_of(scene) -> tuple:
    """m/s the wind blows, from the weather when it is on."""
    from . import weather
    if not weather.enabled(scene):
        return 0.0, 0.0, 0.0
    ch = weather.channels(scene)
    return tuple(round(ch["wind"] * ch[a], 3) for a in ("wind_x", "wind_y")) + (0.0,)


def _fps(scene) -> float:
    return scene.render.fps / scene.render.fps_base


def built(scene) -> bool:
    return bool(scene.fresing.anim_baked) and KEY in scene


def seconds(scene) -> float:
    return (scene.frame_current + scene.frame_subframe - 1) / _fps(scene)


class _Notes:
    """The surface's answers written down as they are given, or given again from the note: a film opened again lays the
    same wet skins without asking the shapes, which stand elsewhere by then."""

    def __init__(self, world=None, note=None):
        self.world, self.z, self.n, self.on = world, [], [], []
        self.note, self.at = note, 0

    def __call__(self, body, o, d, far, any_body=False):
        k = len(o)
        if self.note is not None:
            a, self.at = self.at, self.at + k
            z, n, on = (v[a:self.at] for v in self.note)
            if len(z) < k:
                raise ValueError("the note is too short")
        else:
            got = self.world.cast(body, o, d, far, any_body=any_body)
            z = np.asarray(got[0], np.float32)
            n = np.rint(np.asarray(got[1]) * 127).astype(np.int32)
            on = np.asarray(got[2] if any_body else np.zeros(k), np.int32)
            self.z.append(z)
            self.n.append(n)
            self.on.append(on)
        z = np.asarray(z, np.float64)
        n = np.asarray(n, np.float64) / 127.0
        return (z, n, np.asarray(on, np.int64)) if any_body else (z, n)

    def arrays(self):
        return (np.concatenate(self.z) if self.z else np.zeros(0, np.float32),
                np.concatenate(self.n) if self.n else np.zeros((0, 3), np.int32),
                np.concatenate(self.on) if self.on else np.zeros(0, np.int32))


def _skip(scene) -> set:
    return {o.name for o in scene.objects if DRAW in o or NOZZLE in o}


def _own(it) -> set:
    return {it.part.name} if it.part is not None else set()


def _still_run(scene, it, noz, world=None) -> _Run:
    """The jet as it sprays from where the nozzle stands now."""
    from . import jets_world, logic
    M = np.array(logic.world(noz), float)
    on = _sprays(it)
    way = J.Way(M[None], [1.0 if on else 0.0], 1, _fps(scene), wind_of(scene))
    if on:
        world = world or jets_world.World(scene, _skip(scene))
    run = _Run(it.key, spec_of(it), way, _sig(scene, it, M), world.deepest(way.p) if on else None)
    if on:
        run.paths.need(0, 0)
        run.hits = world.hits(run.paths, _own(it))
        run.ground = world.ground(run.paths, run.hits)
        run.hits.walls = J.walls(run.hits, world.cast)
        run.world = world
    else:
        run.patches = []
    return run


def _sprays(it) -> bool:
    """Turned on, and its part is there to see."""
    if not it.on or it.part.type != "MESH":
        return bool(it.on)
    scene = it.id_data
    return it.part.visible_get(view_layer=bpy.context.view_layer if scene == bpy.context.scene else scene.view_layers[0])


def _sig(scene, it, M) -> tuple:
    s = spec_of(it)
    return (s, _sprays(it), wind_of(scene), tuple(np.round(np.asarray(M).ravel(), 5)), _fps(scene))


def _wet(run: _Run) -> None:
    """The wet skins of a jet that stands still, when there is a quiet moment."""
    if run.patches is not None:
        return
    world = getattr(run, "world", None)
    run.patches = []
    if world is None:
        return
    s = W.spots(run.paths, run.hits)
    if len(s):
        run.patches = W.patches(W.run_off(s, world.cast), world.cast, run.spec.k.foam, 9000)
    run.world = None


# ---- a built film's tables ----------------------------------------------------------------------------------------

def _store(noz, name: str, a, dtype) -> None:
    from .idprops import store_array
    a = np.asarray(a)
    if a.size:
        store_array(noz, ARRAYS + name, a, dtype=dtype)
    elif ARRAYS + name in noz:
        del noz[ARRAYS + name]


def _load(noz, name: str, shape, dtype):
    v = noz.get(ARRAYS + name)
    return np.zeros(shape, dtype).reshape(shape) if v is None else np.asarray(v[:] if hasattr(v, "to_list") else v, dtype).reshape(shape)


def _forget_film(noz) -> None:
    for k in [k for k in noz.keys() if k == FILM or k.startswith(ARRAYS)]:
        del noz[k]


def _film_run(scene, it, noz) -> _Run | None:
    """The run of a built film, from the tables on its nozzle."""
    try:
        d = json.loads(noz.get(FILM, ""))
    except (ValueError, TypeError):
        return None
    try:
        E, spec = int(d["E"]), J.Spec(**d["spec"])
        M = np.tile(np.eye(4), (E, 1, 1))
        M[:, :3] = _load(noz, "M", (E, 3, 4), np.float64)
        way = J.Way(M, _load(noz, "on", (E,), np.float64), 1, float(d["fps"]), d["wind"])
        run = _Run(it.key, spec, way, ("film", noz.get(FILM), len(noz.get(ARRAYS + "M", ()))), float(d["down"]))
        R, step = run.paths.R, int(d["step"])
        K = (E - 1 + step - 1) // step + 1
        n = _load(noz, "n", (K, R, 3), np.float32) / 127.0
        run.hits = J.Hits(_load(noz, "age", (K, R), np.float32), n, _load(noz, "where", (K, R), np.int32),
                          _load(noz, "at", (K, R, 3), np.float32), step)
        g = d["ground"]
        run.ground = J.Ground(*g[:3], _load(noz, "z", (int(g[4]), int(g[5])), np.float32), g[3])
        run.owner = {int(k): np.array(v).reshape(4, 4) for k, v in d["owner"].items()}
        run.gone = {int(k): v for k, v in d["gone"].items()}
        run.casts = int(d["casts"])
        run.wall_casts = int(d.get("wall_casts", 0))
        if run.wall_casts:
            run.hits.walls = J.walls(run.hits, _notes(run, noz))
        return run
    except (KeyError, ValueError, TypeError, IndexError) as exc:
        print("Fresing Render: a jet's film could not be read again:", exc)
        return None


def _notes(run, noz):
    c = run.casts
    return _Notes(note=(_load(noz, "cz", (c,), np.float32), _load(noz, "cn", (c, 3), np.int32), _load(noz, "co", (c,), np.int32)))


def _film_wet(run: _Run, noz) -> None:
    """The wet skins of a built film, from its note."""
    run.patches = []
    try:
        cast = _notes(run, noz)
        cast.at = run.wall_casts
        s = W.spots(run.paths, run.hits)
        run.patches = W.patches(W.run_off(s, cast), cast, run.spec.k.foam) if len(s) else []
    except (ValueError, IndexError) as exc:
        print("Fresing Render: a jet's wet ground could not be read again:", exc)


def bake(scene, anim, blocks, warnings: list) -> None:
    """Build: every nozzle's way, how far it is open and where its water comes down."""
    from . import animation, flex, jets_world
    if KEY in scene:
        del scene[KEY]
    its = [it for it in items(scene)]
    if not its:
        for b in blocks:
            warnings.append(f"'{animation.block_label(b)}': no nozzle – 5 Scene & Render > Sprays water")
        return
    t0 = time.perf_counter()
    fps = _fps(scene)
    E = max(int(scene.frame_end), 2)
    a_fps = animation.fps_of(anim)
    at = {b: (animation.frame_of(anim, b.start) - 1) / a_fps for b in blocks}
    del a_fps
    here = scene.frame_current
    _STATE["busy"] += 1
    try:
        nozzles, on = {}, {}
        for b in blocks:
            if get(scene, b.jet) is None:
                warnings.append(f"'{animation.block_label(b)}': pick a nozzle")
        for it in its:
            noz = _nozzle(scene, it)
            if noz is None:
                warnings.append(f"Sprays water: '{it.name}' has lost its part and does not spray")
                continue
            _forget_film(noz)
            mine = sorted((b for b in blocks if b.jet == it.key), key=lambda b: b.start)
            sw = [(at[b], b.jet_do == "ON") for b in mine if b.jet_do != "SWING"]
            level = J.levels(it.kind, it.on and not (sw and sw[0][1]), sw, E, fps)
            turns = [(at[b], b.duration, b.jet_turn, b.jet_rise, b.easing == "LINEAR") for b in mine if b.jet_do == "SWING"]
            if it.part.type == "MESH":                            # (hidden, it does not spray)
                there = jets_world.shown(it.part, E)
                if there is not None:
                    level = level * there
                elif it.part.hide_render:
                    level = level * 0
                    warnings.append(f"Sprays water: '{it.name}' does not spray, its part is hidden")
            if turns:
                _key_swing(noz, it, J.swings(it.turn, it.rise, turns, E, fps))
            if level.max() > 0:
                nozzles[it.key], on[it.key] = noz, level
        if not nozzles:
            scene[KEY] = _build_key(scene)
            return
        scene.frame_set(1)
        world = jets_world.World(scene, _skip(scene))
        world.comes(E)
        movers = world.movers()
        got = flex.read_places(scene, [*nozzles.values(), *movers.values()], 1, E)
        scene.frame_set(1)
        world.moving(got)
        wind = wind_of(scene)
        for it in its:
            if it.key in nozzles:
                run = _bake_one(scene, it, nozzles[it.key], got[nozzles[it.key].name], on[it.key], world, got, fps, wind)
                _RUN[_k(scene, it.key)] = run
        scene[KEY] = _build_key(scene)
        STATS["build"] = {"seconds": time.perf_counter() - t0, "casts": world.casts, "movers": len(movers), "bodies": len(world.D)}
    finally:
        scene.frame_set(here)
        _STATE["busy"] -= 1


def _bake_one(scene, it, noz, M, on, world, places, fps, wind) -> _Run:
    way = J.Way(M, on, 1, fps, wind)
    spec = spec_of(it)
    down = world.deepest(way.p)
    run = _Run(it.key, spec, way, None, down)
    run.hits = world.hits(run.paths, _own(it))
    run.ground = world.ground(run.paths, run.hits)
    mine = [b for b in world.owner if (run.hits.on == b).any()]
    run.owner = {b: places[world.owner[b]][world.rest[b]] for b in mine if world.owner[b] is not None}
    for b in run.owner:                                           # (held as an object: a new name does not lose it)
        noz[f"{ARRAYS}own{b}"] = scene.objects[world.owner[b]]
    run.gone = {b: _spans(~world.there[b]) for b in mine if b in world.there}
    cast = _Notes(world)
    # (the note is asked for from the numbers as they are stored: opened again it goes exactly the same way)
    h = run.hits
    h.n = np.rint(h.n * 127).astype(np.float32) / 127.0
    way.M[:, 3] = (0, 0, 0, 1)
    h.walls = J.walls(h, cast)
    wall_casts = sum(map(len, cast.z))
    s = W.spots(run.paths, h)
    run.patches = W.patches(W.run_off(s, cast), cast, spec.k.foam) if len(s) else []
    cz, cn, co = cast.arrays()
    g = run.ground
    d = {"E": way.E, "fps": fps, "wind": [float(v) for v in wind], "step": h.step, "casts": len(cz), "wall_casts": wall_casts, "down": down,
         "spec": {k: getattr(spec, k) for k in ("kind", "flow", "bar", "spread", "width", "seed")},
         "ground": [g.x0, g.y0, g.cell, g.floor, *g.z.shape],
         "owner": {str(b): [float(v) for v in m.ravel()] for b, m in run.owner.items()}, "gone": {str(b): v for b, v in run.gone.items()}}
    _store(noz, "M", way.M[:, :3], np.float64)
    _store(noz, "on", way.on, np.float64)
    for name, a, ty in (("age", h.age, np.float32), ("n", np.rint(h.n * 127), np.int32), ("where", h.on, np.int32), ("at", h.at, np.float32),
                        ("z", g.z, np.float32), ("cz", cz, np.float32), ("cn", cn, np.int32), ("co", co, np.int32)):
        _store(noz, name, a, ty)
    noz[FILM] = json.dumps(d)
    run.sig = ("film", noz[FILM], len(noz[ARRAYS + "M"]))
    return run


def _spans(q) -> list:
    """[(from, to)] where ``q`` holds, ``to`` not included."""
    e = np.flatnonzero(np.diff(np.r_[False, q, False].astype(int)))
    return [(int(a), int(b)) for a, b in zip(e[::2], e[1::2])]


def _key_swing(noz, it, at: np.ndarray) -> None:
    """The nozzle's own keys: a key per picture while it swings."""
    from . import animation
    go = np.abs(np.diff(at, axis=0)).max(1) > 1e-9
    use = np.zeros(len(at), bool)
    use[:-1] |= go
    use[1:] |= go
    use[0] = True
    f = np.flatnonzero(use)
    q, last = [], None
    for i in f:
        w = Matrix(J.aim(at[i, 0], at[i, 1], it.roll).tolist()).to_quaternion()
        if last is not None and w.dot(last) < 0:
            w.negate()
        q.append(w)
        last = w
    cb = animation._channelbag(noz, "OBJECT")
    for c in range(4):
        animation._write(cb, "rotation_quaternion", c, [(float(i + 1), float(w[c]), "LINEAR", "AUTO") for i, w in zip(f, q)])


def after_clear(scene) -> None:
    """Stop, or the next Build: they spray from where they stand again."""
    if KEY in scene:
        del scene[KEY]
    its = items(scene)
    if not len(its):
        return
    for it in its:
        if it.nozzle is not None:
            _forget_film(it.nozzle)
            it.nozzle.animation_data_clear()
        _RUN.pop(_k(scene, it.key), None)
    sync(scene)


def _build_key(scene) -> str:
    return json.dumps([[it.key, list(map(str, (it.kind, it.on, it.seed))),
                        [round(v, 4) for v in (it.flow, it.bar, it.spread, it.width, it.turn, it.rise, it.roll)]] for it in items(scene)]
                      + [list(wind_of(scene)), round(_fps(scene), 4), "1037m"])


def stale(scene) -> bool:
    return built(scene) and scene.get(KEY) != _build_key(scene)


# =============================================================================
# drawing
# =============================================================================

def _object(scene, key: str, role: str):
    """The mesh object that shows ``role`` of a nozzle, made when it is not there."""
    name = f"FR jet {role} {key}"
    ob = _find(scene, key, role)
    if ob is None:
        from . import jets_look
        me = live_made.made("meshes", bpy.data.meshes.new(name))
        ob = live_made.made("objects", bpy.data.objects.new(name, me))
        ob[DRAW], ob[OF] = role, key
        ob.hide_select = True
        kind = role.split(" ")[0]
        mat = jets_look.material(kind)
        if kind in ("drops", "puffs"):
            ob.visible_shadow = False
            if kind == "puffs":                                   # (seen, not a light of its own: a third of the render time)
                ob.visible_diffuse = ob.visible_glossy = ob.visible_transmission = False
            mod = ob.modifiers.new("FR jet", "NODES")
            mod.node_group = jets_look.tree(kind)
            i = next(s.identifier for s in mod.node_group.interface.items_tree if s.name == "Material")
            getattr(mod.properties.inputs, i).value = mat
        me.materials.append(mat)
        if kind == "wet":
            ob.visible_shadow = False
        _collection(scene).objects.link(ob)
    return ob


def _find(scene, key: str, role: str):
    """The object in this scene that shows ``role`` of a nozzle, or None."""
    col = _own_collection(scene)
    if col is None:
        return None

    def is_it(ob) -> bool:
        return ob is not None and ob.type == "MESH" and ob.get(DRAW) == role and ob.get(OF) == key
    ob = col.objects.get(f"FR jet {role} {key}")
    return ob if is_it(ob) else next((o for o in col.objects if is_it(o)), None)


def _points(me, P, attrs: dict) -> None:
    """The points of a mesh and their attributes, on the same mesh; it only grows in steps (a new size costs Blender more
    than the numbers), the ones left over are switched off by ``there`` = 0."""
    n = len(P)
    room = len(me.vertices)
    if n > room or room > 6 * ROOM and n < room // 4:
        me.clear_geometry()
        room = (n // ROOM + 1) * ROOM
        me.vertices.add(room)
    if not room:
        return
    co = np.zeros((room, 3), np.float32)
    co[:n] = P
    if 0 < n < room:
        co[n:] = P[0]                                             # (inside the box of the others)
    me.attributes["position"].data.foreach_set("vector", co.ravel())
    for name, (ty, v) in attrs.items():
        a = me.attributes.get(name) or me.attributes.new(name, ty, "POINT")
        out = np.zeros((room, *v.shape[1:]), v.dtype)
        out[:n] = v
        a.data.foreach_set("vector" if ty == "FLOAT_VECTOR" else "value", out.ravel())


def _faces(me, P, quads, attrs: dict, smooth: bool = True) -> None:
    n, m = len(P), len(quads)
    if len(me.vertices) != n or len(me.polygons) != m:
        me.clear_geometry()
        if not n or not m:
            return
        me.vertices.add(n)
        me.loops.add(4 * m)
        me.polygons.add(m)
    elif not n:
        return
    me.polygons.foreach_set("loop_start", np.arange(0, 4 * m, 4, dtype=np.int32))
    me.loops.foreach_set("vertex_index", np.asarray(quads, np.int32).ravel())
    me.vertices.foreach_set("co", np.asarray(P, np.float32).ravel())
    if smooth:
        me.polygons.foreach_set("use_smooth", np.ones(m, bool))
    for name, (ty, v) in attrs.items():
        a = me.attributes.get(name) or me.attributes.new(name, ty, "POINT")
        a.data.foreach_set("vector" if ty == "FLOAT_VECTOR" else "value", np.asarray(v, np.float32).ravel())
    me.update()


def _show(scene, run: _Run, t: float) -> None:
    pic = run.picture(t)
    V = "FLOAT_VECTOR"
    me = _object(scene, run.key, "drops").data
    _points(me, pic.P, {"velocity": (V, pic.V), "fr_size": (V, pic.size), "fr_tone": (V, pic.tone), "fr_key": ("INT", pic.key)})
    me.update_tag()
    puffs = pic.puffs if pic.puffs else (np.zeros((0, 3), np.float32),) * 2
    me = _object(scene, run.key, "puffs").data
    _points(me, puffs[0], {"fr_puff": (V, puffs[1])})
    me.update_tag()
    if run.spec.k.shape == J.JET:
        me = _object(scene, run.key, "tube").data
        P, f, p = pic.tube if pic.tube else (np.zeros((0, 3), np.float32), np.zeros((0, 4), np.int32), np.zeros((0, 3), np.float32))
        _faces(me, P, f, {"fr_p": (V, p)})
        me.update_tag()


def _show_wet(scene, run: _Run, t: float, noz) -> None:
    on = settings(scene).wet
    if run.way.still:                                             # (it has been wet for long: drawn once)
        t = STILL_T
        if run.drawn == (len(run.patches or ()), on) and all(_find(scene, run.key, f"wet {i + 1}") for i in range(run.drawn[0])):
            return
        run.drawn = None if run.patches is None else (len(run.patches), on)
    for i, p in enumerate((run.patches or ()) if on else ()):
        role = f"wet {i + 1}"
        ob = _object(scene, run.key, role)
        v = p.values(t)
        now = int(run.way.at(t))
        if any(a <= now < b for a, b in run.gone.get(p.body, ())):      # (what it lies on is not there now)
            v = v * 0
        own = run.owner.get(p.body)
        par = noz.get(f"{ARRAYS}own{p.body}") if own is not None else None
        if ob.parent != par:
            ob.parent = par
        inv = Matrix(np.linalg.inv(own).tolist()) if par is not None else Matrix.Identity(4)
        if any(abs(ob.matrix_parent_inverse[r][c] - inv[r][c]) > 1e-6 for r in range(4) for c in range(4)):
            ob.matrix_parent_inverse = inv
        me = ob.data
        laid = run.laid.get(i)
        if laid != me.session_uid or len(me.vertices) != len(p.P) or len(me.polygons) != len(p.faces):
            _faces(me, p.P + p.N * W.ABOVE, p.faces, {
                "fr_wet": ("FLOAT_VECTOR", v),
                "fr_bar": ("FLOAT", np.full(len(v), p.fringe is not None, np.float32)),
            })
            run.laid[i] = me.session_uid                          # (its shape is written once, then only how wet it is)
        else:
            me.attributes["fr_wet"].data.foreach_set("vector", v.ravel())
        if p.foam:
            me.attributes["position"].data.foreach_set("vector", (p.P + p.N * (W.ABOVE + v[:, 2:3])).astype(np.float32).ravel())
        me.update_tag()


def _tidy(scene) -> None:
    """What belongs to no nozzle, or to no wet place any more, goes – from a button or Build; a live update only empties it."""
    keys = {it.key: it for it in items(scene)}
    for ob in [o for o in bpy.data.objects if DRAW in o or NOZZLE in o]:
        key = ob.get(OF, ob.get(NOZZLE))
        if any(s != scene and ob.name in s.objects and (ob.name not in scene.objects or get(s, key) is not None) for s in bpy.data.scenes):
            continue                                              # (another scene's, or shared with one)
        it = keys.get(key)
        if it is None or NOZZLE in ob and (it.nozzle != ob or not alive(it)):
            me = ob.data
            bpy.data.objects.remove(ob)
            if me is not None and not me.users:
                bpy.data.meshes.remove(me)
    col = _own_collection(scene)
    if col is not None and not len(col.all_objects) and not len(items(scene)):
        bpy.data.collections.remove(col)


def _empty_rest(scene, runs: dict) -> None:
    """Meshes of things that are not drawn now show nothing."""
    for ob in _drawn(scene):
        run, role = runs.get(ob.get(OF)), ob[DRAW]
        n = len(run.patches or ()) if run is not None and settings(scene).wet else 0
        gone = run is None or (role == "tube" and run.spec.k.shape != J.JET) or (role.startswith("wet") and int(role.split()[1]) > n)
        if gone and len(ob.data.vertices):
            ob.data.clear_geometry()
            ob.data.update_tag()


def _drawn(scene) -> list:
    col = _own_collection(scene)
    return [o for o in col.objects if DRAW in o] if col is not None else []


def runs(scene) -> dict:
    """Every nozzle's run, worked out anew when something about it changed."""
    out, world = {}, None
    film = built(scene)
    for it in items(scene):
        noz = it.nozzle
        if noz is None or not alive(it):
            _RUN.pop(_k(scene, it.key), None)
            continue
        run = run_of(scene, it.key)
        if film:
            if FILM not in noz:                                   # (never open in this film)
                continue
            sig = ("film", noz[FILM], len(noz.get(ARRAYS + "M", ())))
            if run is None or run.sig != sig:
                run = _film_run(scene, it, noz)
        else:
            from . import logic
            sig = _sig(scene, it, np.array(logic.world(noz), float))
            if run is None or run.sig != sig:
                if world is None and _sprays(it):
                    from . import jets_world
                    world = jets_world.World(scene, _skip(scene))
                run = _still_run(scene, it, noz, world)
        if run is None:
            _RUN.pop(_k(scene, it.key), None)
            continue
        _RUN[_k(scene, it.key)] = run
        out[it.key] = run
    return out


def refresh(scene, wet: bool = True) -> None:
    """Draws every jet for the frame shown. ``wet`` False: skins that are not worked out yet wait."""
    if not len(items(scene)):
        if _drawn(scene):
            _empty_rest(scene, {})
        return
    from . import jets_look
    jets_look.check()
    got = runs(scene)
    t, film = seconds(scene), built(scene)
    _STATE["busy"] += 1
    t0 = time.perf_counter()
    try:
        for run in got.values():
            noz = get(scene, run.key).nozzle
            if film:
                if run.patches is None and settings(scene).wet:
                    _film_wet(run, noz)
            else:
                if wet and settings(scene).wet:
                    _wet(run)
                elif run.patches is None and settings(scene).wet:
                    _soon("wet_due", 0.35)
            q = t + (STILL_T if run.way.still else 0.0)
            if run.way.still and run.way.on[0] <= 0:
                continue
            _show(scene, run, q)
            _show_wet(scene, run, q, noz)
        _empty_rest(scene, {k: r for k, r in got.items() if not (r.way.still and r.way.on[0] <= 0)})
    finally:
        _STATE["busy"] -= 1
        if not film and not bpy.app.background:
            _STATE["shown"] = _shown(scene)
    STATS["draw_ms"] = 1000 * (time.perf_counter() - t0)


def _shown(scene) -> tuple:
    """Changes when something is hidden, shown, made or deleted."""
    n = len(scene.objects)
    a = np.empty(n, np.bool_)
    scene.objects.foreach_get("hide_viewport", a)
    return n, hash(a.tobytes())


def _see_through(scene) -> None:
    """A view passes a lot of mist: Cycles shows black where it runs out of see-through layers."""
    c = getattr(scene, "cycles", None)
    if c is not None and len(items(scene)) and getattr(c, "transparent_max_bounces", LAYERS) < LAYERS:
        from . import render
        render._set(c, "transparent_max_bounces", LAYERS)


def sync(scene) -> None:
    """The nozzles, their settings and what is drawn agree (a button, Build, a model update, a file opened)."""
    _see_through(scene)
    if not built(scene):
        for it in items(scene):                                   # (what it meets may have changed)
            _RUN.pop(_k(scene, it.key), None)
    for it in items(scene):
        _nozzle(scene, it)
    _tidy(scene)
    bpy.context.view_layer.update()
    refresh(scene)


def changed(scene) -> None:
    """A setting changed."""
    if _STATE["busy"] or scene is None or live_made.undoing():
        return
    for it in items(scene):
        _nozzle(scene, it)
    if built(scene):
        from . import animation
        if stale(scene) and not scene.get(animation.STALE):
            scene[animation.STALE] = True
        refresh(scene)
        return
    _tidy(scene)
    bpy.context.view_layer.update()
    refresh(scene, wet=bpy.app.background)


# =============================================================================
# handlers
# =============================================================================

def _quiet() -> bool:
    from . import animation, coolant, machining
    return bool(_STATE["busy"] or live_made.undoing() or animation._BAKING[0] or coolant._STATE["guard"] or machining._STATE["guard"])


@persistent
def _on_frame(scene, _depsgraph=None):
    """Before the frame is worked out: everything the pictures need is in the tables."""
    if scene is None or not hasattr(scene, "fresing") or not len(items(scene)) or _quiet():
        return
    if not bpy.app.background and threading.current_thread() is not threading.main_thread() and not scene.render.use_lock_interface:
        return
    try:
        with live_made.updating():
            refresh(scene, wet=bpy.app.background or built(scene))
    except Exception as exc:  # noqa: BLE001 - never stop a film over it
        print("Fresing Render: a jet of water could not be drawn:", exc)


@persistent
def _on_depsgraph(scene, depsgraph=None):
    if scene is None or not hasattr(scene, "fresing") or not len(items(scene)) or _quiet() or bpy.app.background or built(scene):
        return
    if depsgraph is None or not (depsgraph.id_type_updated("OBJECT") or depsgraph.id_type_updated("SCENE")):
        return
    screen = getattr(bpy.context, "screen", None)
    if getattr(screen, "is_animation_playing", False):
        return
    if any(u.is_updated_transform for u in depsgraph.updates):
        _soon("due", 0.02 if _moved(scene) else 0.6)
    elif depsgraph.id_type_updated("SCENE") and _STATE["shown"] not in (None, _shown(scene)):
        _soon("due", 0.3)


def _moved(scene) -> bool:
    from . import logic
    for it in items(scene):
        run = run_of(scene, it.key)
        if run is not None and it.nozzle is not None and run.sig != _sig(scene, it, np.array(logic.world(it.nozzle), float)):
            return True
    return False


def _soon(what: str, wait: float) -> None:
    if bpy.app.background:
        return
    now = time.monotonic()
    _STATE[what] = now + wait if what == "wet_due" else min(_STATE[what] or 1e18, now + wait) if wait < 0.1 else now + wait
    if not bpy.app.timers.is_registered(_later):
        bpy.app.timers.register(_later, first_interval=wait, persistent=True)


def _later():
    """A quiet moment after something moved: the water goes there; a little later the wet skins."""
    now = time.monotonic()
    dues = [_STATE[k] for k in ("due", "wet_due") if _STATE[k]]
    if not dues:
        return None
    if min(dues) > now + 0.005:
        return min(dues) - now
    if _quiet():
        return 0.3
    scene = bpy.context.scene
    moved, wet = 0 < _STATE["due"] <= now + 0.005, 0 < _STATE["wet_due"] <= now + 0.005
    if moved:
        _STATE["due"] = 0.0
    if wet:
        _STATE["wet_due"] = 0.0
    if scene is None or not hasattr(scene, "fresing") or not len(items(scene)) or built(scene):
        return None
    if moved and not _moved(scene):                               # something else moved: perhaps into the water's way
        _RUN.clear()
        wet = True
    try:
        with live_made.updating():
            refresh(scene, wet=wet)
    except Exception as exc:  # noqa: BLE001
        print("Fresing Render: a jet of water could not be drawn:", exc)
    left = [_STATE[k] for k in ("due", "wet_due") if _STATE[k]]
    return max(min(left) - time.monotonic(), 0.01) if left else None


@persistent
def _on_load(_dummy=None):
    _RUN.clear()
    _STATE.update(due=0.0, wet_due=0.0, busy=0, shown=None)
    for scene in bpy.data.scenes:
        if hasattr(scene, "fresing") and len(items(scene)) and not bpy.app.background:
            _soon("wet_due", 0.5)


def after_model_update(scene, by_uid: dict, mapping: dict) -> list:
    """The nozzles go to the parts' new revision."""
    from . import build
    notes, gone = [], []
    for it in items(scene):
        if not it.uid:
            continue
        new = mapping.get(it.uid, it.uid)
        ob = by_uid.get(new)
        if ob is None:
            notes.append(f"Sprays water: the part of '{it.name}' is not in the new model, so the nozzle is off the list "
                         "(5 Scene & Render > Sprays water)")
            gone.append(it)
            continue
        it.uid, it.part = ob.get(build.PROP_UID, new), ob
    if gone:
        remove(scene, gone)
    _RUN.clear()
    if len(items(scene)):
        sync(scene)
    return notes


def lands(scene, it):
    """(m along the ground from the nozzle to where most of it comes down, the place, what is there) or None: it does not
    come down before it is mist, or the nozzle is shut."""
    run = run_of(scene, it.key)
    if run is None or it.nozzle is None:
        return None
    e = 0 if run.way.still else int(run.way.at(seconds(scene)))
    k = min(int(round(e / run.hits.step)), len(run.hits.age) - 1)
    age = run.hits.age[k]
    ok = age < J.NONE / 2
    if ok.sum() * 2 < len(ok):
        return None
    run.paths.need(e, e)
    at = np.array([run.paths.look(run.paths.P, np.array([r]), run.paths.index(np.array([e / run.way.fps]), np.array([age[r]])))[0]
                   for r in np.flatnonzero(ok)], float)
    p = np.median(at, axis=0)
    o = run.way.p[e]
    return float(np.hypot(*(p - o)[:2])), p, bool((run.hits.on[k][ok] >= 0).mean() < 0.5)


def words(scene, it) -> str:
    """"3,000 l/min at 8 bar, comes down 62 m away"."""
    s = spec_of(it)
    text = f"{s.flow:,.0f} l/min at {s.bar:g} bar"
    got = lands(scene, it)
    if got is None:
        return text + (", drifts off as mist" if it.on and s.k.drop and s.k.drop < 0.5 else "")
    return text + f", comes down {got[0]:.0f} m away" + (" on the water" if got[2] else "") if got[0] >= 2 else text


def web_left_out(scene) -> list:
    """The 3D page (``web3d.objects`` asks every module): water that is worked out picture by picture stays here."""
    from ..core.words import plural
    n = len(items(scene))
    return [f"{plural(n, 'jet')} of water"] if n else []


WEB_LEFT = web_left_out


def _handlers():
    h = bpy.app.handlers
    return ((h.frame_change_pre, _on_frame), (h.depsgraph_update_post, _on_depsgraph), (h.load_post, _on_load))


def register() -> None:
    for lst, fn in _handlers():
        if fn not in lst:
            lst.append(fn)
    live_made.draw_again_after_undo(_again)


def _again(scene):
    if len(items(scene)):
        _RUN.clear()
        refresh(scene)


def unregister() -> None:
    for lst, fn in _handlers():
        while fn in lst:
            lst.remove(fn)
    if bpy.app.timers.is_registered(_later):
        bpy.app.timers.unregister(_later)
