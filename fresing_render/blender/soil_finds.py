"""Pebbles, shells and small stones on the live ground (task 0861c), when it lies on the detailed ocean floor.

That floor leaves the live ground's bed free (``soil_draw.floor_ways``). What it would have there is put back by ONE object, "FR live
ground finds": its modifier (``ocean_floor._live_things_group``) works out the floor's own points, so each lies where the floor has it, in
the floor's own shapes and looks. A float picture says how the ground lies under them – how high, how thick the loose soil, and whether
anything touched it: a shell that was dug away or driven over is gone, one that soil falls on is buried, others come up with the soil on
the heaps. All of it follows from the picture's number (the soil and the prints do), so a jump shows what playing shows.

The floor shows such small things only in a render, and so does this: hidden in the 3D view, it costs nothing there."""

from __future__ import annotations

import bpy
import numpy as np

from ..core import soil as C
from . import live_made

ROLE = "finds"                     # ``soil_draw.TAG`` on the object
NAME = "FR live ground finds"
AROUND = 60.0                      # m round the camera
MORE = 1.5                          # times as many come up with the soil as lie on the floor
ACROSS = 640                       # picture points a side at most
TOUCHED = 0.006                    # m: dug or pressed this deep, nothing of the floor is left there
UNDER = 0.02                       # m: a part that went by this close over the ground pressed what lay there in
SMALL = ("Pebbles", "Shells", "Stones", "Rocks", "Pebble shapes", "Shell shapes")


def lies(field, i0: int, j0: int, nx: int, ny: int, step: int, prints: dict | None = None) -> np.ndarray:
    """(ny, nx, 4): every ``step``-th point from (i0, j0) on – how high the ground stands over the seabed, how thick the loose soil is,
    1 where nothing dug it up or drove over it (soil may lie on it), 1. ``prints``: ``soil_look.Marks``' tiles."""
    n = C.TILE
    out = np.zeros((ny, nx, 4), np.float32)
    out[..., 2:] = 1.0
    w, h = (nx - 1) * step + 1, (ny - 1) * step + 1
    for tx, ty in {*field.tiles, *(prints or ())}:                      # (everywhere else the ground is as it was: flat)
        a, b = -((i0 - tx * n) // step), -((j0 - ty * n) // step)         # the first point in the tile, and past its last
        a1, b1 = min(-((i0 - (tx + 1) * n) // step), nx), min(-((j0 - (ty + 1) * n) // step), ny)
        a, b = max(a, 0), max(b, 0)
        if a >= a1 or b >= b1 or (tx + 1) * n <= i0 or tx * n >= i0 + w or (ty + 1) * n <= j0 or ty * n >= j0 + h:
            continue
        at = (slice(j0 + b * step - ty * n, None, step), slice(i0 + a * step - tx * n, None, step))
        S, L = field.tile(tx, ty)[:2]
        still = S - L > field.undug(tx, ty) - TOUCHED
        if (tx, ty) in field.slots:
            still &= ~np.isfinite(field.slots[(tx, ty)][0])
        low = (prints or {}).get((tx, ty))
        if low is not None:
            still &= low[..., 0] > UNDER
        for k, v in enumerate((S, L, still)):
            out[b:b1, a:a1, k] = v[at][:b1 - b, :a1 - a]
    return out


class Finds:
    def __init__(self, scene):
        from . import soil_draw as D
        self.last, self.scene = None, scene
        c = D.home(scene)
        self.ob = next((o for o in c.objects if o.get(D.TAG) == ROLE), None)
        if self.ob is None:
            self.ob = live_made.made("objects", bpy.data.objects.new(NAME, live_made.made("meshes", bpy.data.meshes.new(NAME))))
            self.ob[D.TAG] = ROLE
            self.ob.hide_select = True
            c.objects.link(self.ob)
        self.ob.hide_viewport = True
        self.on = False
        m = self.ob.modifiers.get(D.MOD)
        im = None
        if m is not None and m.node_group is not None and "Picture" in D._ids(m.node_group):
            im = D.own(getattr(m.properties.inputs, D._ids(m.node_group)["Picture"]).value)
        self.im = im if im is not None else D.picture(".FR live ground finds", 2, 2)
        self.clear()

    def alive(self) -> bool:
        try:
            return bool(self.ob.name) and bool(self.im.name)
        except ReferenceError:
            return False

    def clear(self) -> None:
        from . import soil_draw as D
        self.last = None
        D.wipe(self.im)
        if not self.ob.hide_render:
            self.ob.hide_render = True

    def on_floor(self, seabed) -> None:
        """On the detailed ocean floor (``seabed`` = its ground) with that floor's numbers, or not at all."""
        from . import ocean_floor as OF, soil_draw as D, surroundings
        ground = OF.values_of(seabed)
        things = next((o for o in surroundings.seabed_objects() if o.get(surroundings.TAG) == "stones"), None) if ground else None
        has = OF.values_of(things)
        self.on = bool(has)
        m = self.ob.modifiers.get(D.MOD)
        if not self.on:
            if m is not None:                                       # (nothing holds on to a floor that is gone)
                self.ob.modifiers.remove(m)
            self.clear()
            return
        g = OF._live_things_group()
        if m is None:
            m = self.ob.modifiers.new(D.MOD, "NODES")
            m.show_expanded = False
        keep = {n for _k, n in OF._FLOOR_INS} | set(SMALL)
        D.give(m, g, {"Picture": self.im, **{k: v for k, v in has.items() if k in keep}})
        self.ob.location = D.at_rest(seabed)
        D._dressed(self.scene, [self.ob])
        self.last = None

    def draw(self, scene, run, whole: bool) -> None:
        """How the ground lies round the camera, for a render."""
        from . import ocean_floor as OF, soil_draw as D
        if not self.on or not whole or run.bed is None or run.bed.rect is None:
            return
        f, n = run.sim.f, C.TILE
        c = f.cell
        a, b, p, q = run.bed.rect[:4]
        edge = int(round(0.5 / c))                                  # (as far as the floor keeps clear)
        lo, hi = np.array([a * n - edge, p * n - edge]), np.array([b * n + edge, q * n + edge])
        if scene.camera is not None:
            at = np.array(scene.camera.matrix_world.translation[:2]) / c
            lo, hi = np.maximum(lo, np.floor(at - AROUND / c)), np.minimum(hi, np.ceil(at + AROUND / c))
        if (hi - lo).min() < 2:
            self.clear()
            return
        i0, j0 = int(lo[0]), int(lo[1])
        step = max(2, int(np.ceil((hi - lo).max() / ACROSS)))
        nx, ny = (int(v) for v in (hi - lo) // step + 1)
        out = lies(f, i0, j0, nx, ny, step, run.shown_prints)
        D.fit(self.im, nx, ny)
        self.im.pixels.foreach_set(out.ravel())
        s, m = self.ob.location, self.ob.modifiers[D.MOD]
        half = 0.5 * step
        D.give(m, OF._live_things_group(), {"Corner": ((i0 - half) * c - s.x, (j0 - half) * c - s.y, 0.0), "Wide": (nx * step * c, ny * step * c, 1.0),
                                            "Dug up": MORE if scene.fresing.soil.crumbs else 0.0})
        self.ob.scale.z = 1.0 if self.ob.scale.z != 1.0 else 1.0 + D.NUDGE
        if self.ob.hide_render:
            self.ob.hide_render = False
