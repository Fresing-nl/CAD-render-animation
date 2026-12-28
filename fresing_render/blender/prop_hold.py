"""A prop of the Assets window on the mouse (task 0927): with Keep open on, ``fresing.prop_put`` shows it on the ground under the mouse, a click
puts it there – on the floor, a deck, a pallet or a slope's height, upright –, R turns it. With the tick off a prop goes beside the
machine by itself, as before (``asset_use.use_prop``).

Drawn from its numbers (``core/surroundings.prop_shapes``) or, for a library's prop, as the room it takes: nothing is in the project
before the click. The mouse, the drawing and the undo rules are the vehicles' (``vehicle_hold``)."""
from __future__ import annotations

import math

import bpy
import numpy as np
from bpy.props import StringProperty
from mathutils import Matrix

from . import asset_use, keep_open as K, vehicle_hold as VH

_SHAPES: dict = {}                         # built-in kind -> (points, colours), three per triangle


def shape(kind: str) -> tuple:
    """(points, colours) of a built-in prop's light shape, without a mesh of Blender's."""
    got = _SHAPES.get(kind)
    if got is None:
        from ..core import surroundings as env
        from . import surroundings
        m = surroundings._Mesh()
        for sh in env.prop_shapes(kind, "LIGHT"):
            m.shape(sh, 0)
        v = np.concatenate(m.verts)
        t = np.array([(f[0], f[i], f[i + 1]) for fs in m.faces for f in ([fs] if isinstance(fs, tuple) else fs.tolist())
                      for i in range(1, len(f) - 1)])
        pos = v[t]
        n = np.cross(pos[:, 1] - pos[:, 0], pos[:, 2] - pos[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
        light = .45 + .4 * np.clip(n @ (.3, .4, .86), 0, 1) + .2 * np.abs(n @ (.8, -.5, .3))
        col = np.repeat(np.c_[light[:, None] * (.75, .78, .82), np.ones(len(light))], 3, axis=0)
        got = _SHAPES[kind] = pos.reshape(-1, 3).astype(np.float32), col.astype(np.float32)
    return got


def _box(lo, hi) -> np.ndarray:
    c = [(x, y, z) for z in (lo[2] + .01, hi[2]) for x, y in ((lo[0], lo[1]), (hi[0], lo[1]), (hi[0], hi[1]), (lo[0], hi[1]))]
    e = [(i, (i + 1) % 4) for i in range(4)] + [(4 + i, 4 + (i + 1) % 4) for i in range(4)] + [(i, i + 4) for i in range(4)]
    return np.array([c[i] for q in e for i in q], np.float32)


class Hold(VH.Hold):
    """The prop that hangs on the mouse: ``frame`` = where it stands, its front (-y) towards the viewer until R was pressed."""

    def __init__(self, scene, item):
        from . import ground_drag
        bpy.context.view_layer.update()
        self.scene, self.item, self.ground = scene.name, item, ground_drag.Ground(scene)
        self.turn, self.turned, self.heading = 0.0, False, 0.0
        self.at, self.frame, self.words, self.mouse, self.area = None, None, "", (0, 0), None
        self.shape = shape(item.code) if item.builtin else None
        if self.shape is not None:
            lo, hi = self.shape[0].min(axis=0), self.shape[0].max(axis=0)
        else:
            x, y, z = item.size_m or (1.0, 1.0, 1.0)
            lo, hi = (-x / 2, -y / 2, 0.0), (x / 2, y / 2, z)
        self.lines = _box(lo, hi)

    def box(self) -> np.ndarray:
        return self.lines

    def more_ground(self, scene, name: str) -> None:
        """What was just put there can be stood on too."""
        from . import ground_drag
        bpy.context.view_layer.update()
        g, new = self.ground, ground_drag.Ground(scene, only=[name])
        g.objs = [*g.objs, *new.objs]
        g.lo, g.hi = np.concatenate([g.lo, new.lo]), np.concatenate([g.hi, new.hi])

    def aim(self, origin, direction) -> None:
        if not self.hit(origin, direction):
            return
        self.words = f"{self.item.name} · click puts it there · R turns it 15° · Esc stops"
        self.heading = self.turn if self.turned else math.atan2(-direction[0], direction[1])
        self.frame = Matrix.Translation(self.at) @ Matrix.Rotation(self.heading, 4, "Z")


class FRESING_OT_prop_put(VH._Modal, bpy.types.Operator):
    """The prop you picked hangs on the mouse: click where it stands, R turns it. The next one follows until you press Esc"""
    bl_idname = "fresing.prop_put"
    bl_label = "Put the prop there"
    bl_options = {"UNDO"}
    thing = "prop"

    key: StringProperty(options={"SKIP_SAVE", "HIDDEN"}, description="The item of the Assets window")

    def invoke(self, context, event):
        from . import ops_asset_picker
        why, item = self.refused(context), ops_asset_picker.find_item(self.key)
        if why or item is None or not item.on_pc:
            self.report({"INFO"}, why or "Choose a prop in the Assets window first")
            return {"CANCELLED"}
        h = Hold(context.scene, item)
        how = self.begin(context, event, h, key=self.key)
        if K.carry():
            h.turn, h.turned = K.carry()["turn"], True
            self._aim(context, event)
        return how

    def status(self) -> str:
        return K.words(f"{self.hold.item.name}: click puts it there · R turns it 15°")

    def execute(self, context):
        self.report({"INFO"}, "A prop is put down with the mouse in the 3D view")
        return {"CANCELLED"}

    def click(self, context) -> set:
        h = self.hold
        if h.frame is None:
            return {"RUNNING_MODAL"}
        if K.near(h.at):                                                 # onto one that only waits: that one first
            K.flush()
            self._aim(context, self.last)
        if K.slow():
            item, frame, shape_, lines = h.item, h.frame.copy(), h.shape, h.box()

            def write(ctx) -> None:
                asset_use.use(ctx, item, frame)
                now = VH.RUNNING["hold"]
                if isinstance(now, Hold):
                    now.more_ground(ctx.scene, ctx.view_layer.objects.active.name)
            K.later(context, f"Add {item.name}", write, lambda: VH.draw_thing(frame, shape_, lines), h.at, float(np.abs(lines[:, :2]).max()) * 1.5)
            h.turn, h.turned = h.heading, True
            self._aim(context, self.last)
            return {"RUNNING_MODAL"}
        text = asset_use.use(context, h.item, h.frame.copy())
        self.report({"WARNING"} if asset_use.LAST.get("scale") else {"INFO"}, text)
        K.put(self, context, {"turn": h.heading})
        return self.end(context, {"FINISHED"})


def picked(item) -> bool:
    """A prop was picked in the window or a panel's strip: with Keep open on it hangs on the mouse. False: the caller's own way."""
    return item.kind == "prop" and not bpy.app.background and K.start("fresing.prop_put", key=item.key)


CLASSES = (FRESING_OT_prop_put,)
