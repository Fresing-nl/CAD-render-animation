"""Crumbs and lumps on the live ground (task 0861c): what lies on the heaps and at the foot of the slopes near the camera.

ONE object, "FR live ground crumbs", whose modifier reads one float picture (a crumb a point: x, y, z, m across) and sets a lump
at each. Which crumbs there are comes from ``core/soil_look.crumbs`` alone – from the ground as it lies and from the spot in the
world –, so they stay where they fell and are the same in the view, in the queue and on another PC. Nothing is made per frame:
a picture is written and the object nudged, as ``soil_draw`` does for its tiles. In the 3D view only the larger ones near the
eye are there (``VIEW_MOST``); a render has all that are larger than a picture point or two (``FINE``)."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import ground_pieces as GP
from ..core import soil as C
from ..core import soil_look as CL
from . import ground_looks as GL
from . import live_made

ROLE = "crumbs"                    # ``soil_draw.TAG`` on the object
NAME = "FR live ground crumbs"
WIDE = 128                         # points in a row of the picture
MOST, VIEW_MOST = 40000, 1500
FINE = 1.6                         # picture points across: smaller ones are left out
VIEW_FAR, VIEW_LEAST = 40.0, 0.05  # m: in the 3D view, how far from the eye, and which sizes
SHAPES = 5


def _tree(b) -> None:
    from . import soil_draw as D
    gi = b.new("NodeGroupInput", -900)
    info = b.new("GeometryNodeImageInfo")
    b.links.new(gi.outputs["Picture"], info.inputs["Image"])
    rows = info.outputs["Height"]
    pts = b.new("GeometryNodePoints")
    b.links.new(b.math("MULTIPLY", rows, float(WIDE)), pts.inputs["Count"])
    k = b.new("GeometryNodeInputIndex").outputs[0]
    row = b.math("FLOOR", b.math("DIVIDE", k, float(WIDE)))
    col = b.math("MULTIPLY_ADD", row, -float(WIDE), k)
    uv = D._xyz(b, b.math("DIVIDE", b.math("ADD", col, 0.5), float(WIDE)), b.math("DIVIDE", b.math("ADD", row, 0.5), rows), 0.0)
    t = D._picture(b, gi.outputs["Picture"], uv)
    rgb = b.new("FunctionNodeSeparateColor")
    b.links.new(t.outputs["Color"], rgb.inputs[0])
    at = D._xyz(b, rgb.outputs[0], rgb.outputs[1], b.math("ADD", rgb.outputs[2], D._own_size(b)))
    big = b.new("GeometryNodeStoreNamedAttribute")
    big.data_type, big.domain = "FLOAT", "POINT"
    big.inputs["Name"].default_value = "big"
    b.links.new(pts.outputs[0], big.inputs["Geometry"])
    b.links.new(t.outputs["Alpha"], big.inputs["Value"])
    put = b.new("GeometryNodeSetPosition")
    b.links.new(big.outputs[0], put.inputs["Geometry"])
    b.links.new(at, put.inputs["Position"])
    gone = b.new("GeometryNodeDeleteGeometry")
    b.links.new(put.outputs[0], gone.inputs["Geometry"])
    size = D._named(b, "big")
    b.put(gone.inputs["Selection"], b.math("LESS_THAN", size, 1e-4))
    # which lump, which way it lies: from its spot in the world (never from its number in the picture)
    sep = b.new("ShaderNodeSeparateXYZ")
    b.links.new(b.new("GeometryNodeInputPosition").outputs[0], sep.inputs[0])
    n = b.new("ShaderNodeTexWhiteNoise")
    n.noise_dimensions = "2D"
    b.links.new(D._xyz(b, sep.outputs[0], sep.outputs[1], 0.0), n.inputs["Vector"])
    any_ = b.vec("SCALE", n.outputs["Color"], scale=6.2832)
    join = b.new("GeometryNodeJoinGeometry")
    for i in range(SHAPES):
        ob = b.new("GeometryNodeObjectInfo", 600)
        b.links.new(gi.outputs[f"Lump {i + 1}"], ob.inputs["Object"])
        ob.inputs["As Instance"].default_value = True
        b.links.new(ob.outputs["Geometry"], join.inputs[0])
    on = b.new("GeometryNodeInstanceOnPoints")
    b.links.new(gone.outputs[0], on.inputs["Points"])
    b.links.new(join.outputs[0], on.inputs["Instance"])
    on.inputs["Pick Instance"].default_value = True
    b.put(on.inputs["Instance Index"], b.math("FLOOR", b.math("MULTIPLY", n.outputs["Value"], SHAPES - 0.001)))
    turn = b.new("FunctionNodeEulerToRotation")
    b.links.new(any_, turn.inputs[0])
    b.links.new(turn.outputs[0], on.inputs["Rotation"])
    b.links.new(size, on.inputs["Scale"])
    b.links.new(on.outputs[0], b.new("NodeGroupOutput").inputs[0])


def group():
    from . import soil_draw as D
    return D._group(NAME, (("Picture", "Image"), *((f"Lump {i + 1}", "Object") for i in range(SHAPES))), _tree)


def _shape(i: int) -> tuple:
    """Two round ones, three broken ones; none is even: each has bays and corners of its own."""
    v, f = GP.lump(40 + i, True)[:2] if i < 2 else GP.lump(40 + i, False)[:2]
    v = np.asarray(v, float)
    d = v / np.maximum(np.linalg.norm(v, axis=1), 1e-9)[:, None]
    rng = np.random.default_rng(900 + i)
    for size, much in ((2.3, 0.16), (5.1, 0.08)):
        way, at = rng.normal(size=(3, 3)) * size, rng.uniform(0, 6.28, 3)
        v = v * (1 + much * np.sin(d @ way.T + at).sum(1) / 1.7)[:, None]
    return v, f


def _lump(i: int, kind: str):
    """A lump 1 m across; it lies in the ground up to a third."""
    from .soil_look import crumb_material
    name = f"FR soil lump {i + 1}"
    ob = next((o for o in bpy.data.objects if o.get("fr_soil_lump") == i and o.library is None), None)
    if ob is None:
        v, f = _shape(i)
        lo, hi = v.min(0), v.max(0)
        v = (v - (lo + hi) / 2) / (hi - lo).max()
        me = live_made.made("meshes", bpy.data.meshes.new(name))
        me.from_pydata([tuple(p) for p in v], [], [tuple(int(k) for k in q) for q in f])
        a = me.attributes.new("fr_soil", "FLOAT", "POINT")
        a.data.foreach_set("value", np.full(len(v), 0.86, np.float32))
        if i < 2:                                                # (the others broke: flat faces, sharp edges)
            me.shade_smooth()
        ob = live_made.made("objects", bpy.data.objects.new(name, me))
        ob["fr_soil_lump"] = i
    m = crumb_material(kind)
    if not len(ob.data.materials):
        ob.data.materials.append(m)
    elif ob.data.materials[0] != m:
        ob.data.materials[0] = m
    return ob


class Bits:
    """A scene's crumbs. ``of`` = tile -> its crumbs as they lie now (a list per size)."""

    def __init__(self, scene, kind: str):
        from . import soil_draw as D
        self.kind = kind
        self.of: dict = {}
        self.places: dict = {}
        self.last = None
        self.under: set = set()
        self.late: set = set()
        c = D.home(scene)
        self.ob = next((o for o in c.objects if o.get(D.TAG) == ROLE), None)
        if self.ob is None:
            self.ob = live_made.made("objects", bpy.data.objects.new(NAME, live_made.made("meshes", bpy.data.meshes.new(NAME))))
            self.ob[D.TAG] = ROLE
            self.ob.hide_select = True
            c.objects.link(self.ob)
        m = self.ob.modifiers.get(D.MOD) or self.ob.modifiers.new(D.MOD, "NODES")
        m.show_expanded = False
        g = group()
        im = D.own(getattr(m.properties.inputs, D._ids(g)["Picture"]).value) if m.node_group == g else None
        self.im = im if im is not None else D.picture(".FR live ground crumbs", WIDE, 1)
        D.give(m, g, {"Picture": self.im, **{f"Lump {i + 1}": _lump(i, kind) for i in range(SHAPES)}})
        D._dressed(scene, [self.ob])
        self.clear()

    def alive(self) -> bool:
        try:
            return bool(self.ob.name) and bool(self.im.name)
        except ReferenceError:
            return False

    def clear(self) -> None:
        from . import soil_draw as D
        self.of, self.last = {}, None
        D.wipe(self.im)
        D.fit(self.im, WIDE, 1)
        self._nudge()

    def _nudge(self) -> None:
        from . import soil_draw as D
        self.ob.scale.z = 1.0 if self.ob.scale.z != 1.0 else 1.0 + D.NUDGE

    # ---- which ---------------------------------------------------------------------------------------------------------
    def draw(self, scene, run, todo, away, whole: bool, shapes=(), turn=None) -> None:
        """The crumbs of the tiles that changed (``todo``), then what the eye sees of all of them."""
        if not scene.fresing.soil.crumbs:
            if self.last is not None:
                self.clear()
            return
        sim, n = run.sim, C.TILE
        now = set()
        for t in sim.tools:
            if t._zlo is not None:
                i0, j0, lo, _top = t._zlo
                now |= {(a, b) for a in range(i0 // n, (i0 + lo.shape[1]) // n + 1) for b in range(j0 // n, (j0 + lo.shape[0]) // n + 1)}
        dirty = (set(todo) | {q for q in now ^ self.under if q in self.of}) & set(sim.f.tiles)
        self.under = now
        for q in away:
            self.of.pop(q, None)
        for q in [q for q in self.of if q not in sim.f.tiles]:
            del self.of[q]
        if whole:
            dirty |= {q for q in sim.f.tiles if q not in self.of or self.of[q][1]}
        dirty |= self.late & set(sim.f.tiles)
        self.late = set()
        if turn is not None:                                      # (playing: each tile in its turn, see ``soil.Run.turn_of``)
            self.late = {q for q in dirty if not turn(q)}
            dirty -= self.late
        least = 0.0 if whole else VIEW_LEAST
        for q in dirty:
            self.of[q] = (CL.crumbs(sim.f, q, (lambda *w: sim._covers(*w)[0]) if q in now else None, self.places, least,
                                    shapes[q] if q in shapes else None), not whole)
        if turn is None or run.turn % 3 == 0:
            self.show(scene, sim.f, whole, bool(dirty or away or self.last is None))
        else:
            self.last = None

    def show(self, scene, field, whole: bool, changed: bool = True) -> None:
        """What the eye sees of them, into the picture."""
        eye, angle = _eye(scene, whole)
        key = (whole, None if eye is None else tuple(np.round(eye, 2)), round(angle, 7))
        if not changed and key == self.last:
            return
        self.last = key
        size = C.TILE * field.cell
        most, rows = (MOST, []) if whole else (VIEW_MOST, [])
        n = len(CL.CRUMBS[self.kind])
        far = [min(CL.CRUMBS[self.kind][k][2] / (FINE * angle), 1e9 if whole else VIEW_FAR) for k in range(n)]
        for q in sorted(self.of):                                 # (the same order whichever picture came before)
            lists = self.of[q][0]
            if eye is not None:
                d = np.hypot(max(abs((q[0] + 0.5) * size - eye[0]) - size / 2, 0.0), max(abs((q[1] + 0.5) * size - eye[1]) - size / 2, 0.0))
            for k in range(n):
                a = lists[k]
                if not len(a) or (eye is not None and d > far[k]):
                    continue
                if eye is not None:
                    away = np.sqrt((a[:, 0] - eye[0]) ** 2 + (a[:, 1] - eye[1]) ** 2 + (a[:, 2] + field.z0 - eye[2]) ** 2)
                    fade = np.clip((far[k] - away) / (0.3 * far[k]), 0.0, 1.0)
                    on = fade * a[:, 3] > 1e-4
                    a = a[on]
                    rows.append(np.c_[a[:, :3], a[:, 3] * fade[on], (away[on] / far[k])])
                else:
                    rows.append(np.c_[a, np.zeros(len(a))])
        a = np.concatenate(rows) if rows else np.zeros((0, 5), np.float32)
        if len(a) > most:
            a = a[np.argpartition(a[:, 4], most)[:most]]
        from . import soil_draw as D
        need = max(-(-len(a) // WIDE), 1)
        D.fit(self.im, WIDE, -(-need // 16) * 16)                 # (from their number alone: a jump gives the same picture)
        out = np.zeros((self.im.size[1] * WIDE, 4), np.float32)
        out[:len(a)] = a[:, :4]
        self.im.pixels.foreach_set(out.ravel())
        if abs(self.ob.location.z - field.z0) > 1e-6:
            self.ob.location.z = field.z0
        self._nudge()


def _eye(scene, whole: bool) -> tuple:
    """(where the picture is seen from – None: from everywhere –, the angle of a picture point)."""
    angle = max(float(scene.get("fr_pixel_angle", 0.0005)), 1e-5)
    if whole:
        cam = scene.camera
        return (np.array(cam.matrix_world.translation) if cam is not None else None), angle
    for w in bpy.context.window_manager.windows:
        if w.scene == scene:
            for a in w.screen.areas:
                if a.type == "VIEW_3D":
                    return np.array(a.spaces.active.region_3d.view_matrix.inverted().translation), 0.0012
    return None, 0.0012
