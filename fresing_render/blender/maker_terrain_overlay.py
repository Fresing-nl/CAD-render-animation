"""When a terrain stroke is written, and what the view shows until then (task 0732, study 0669 choice 2).

Changing any mesh costs Blender a pass over every object of the scene (0.3 s at 25,000 parts, 0.9 s at 100,000), so on
a big model a stroke cannot write its tiles at every mouse move. The dabs change only the terrain's own numbers
(``core/terrain.Terrain``); ``Writing`` decides when those go into the tiles:

- **Live** (a small model): at every mouse point, as before 0732.
- **Overlay**: the first write of a stroke is measured with the scene update it causes; ``SLOW_MS`` or more, and the
  rest of the stroke is drawn by ``Skin`` and written when the mouse has stood still for ``REST_S`` and at the end.
  What a write cost is kept per scene (``_COST``), so the next stroke on a big model starts with the overlay; every
  write is measured again, so a model that became small goes back to live by itself.

**The overlay** (``Skin``) lies in the maker window's view only: the faces that differ from what the tiles show – a
shape brush as a see-through skin in the brush's colour, paint in the ground kinds' own colours. In the Map view the
map's picture is refreshed instead. Nothing of it is in ``bpy.data``.

**An undo during a stroke** (a script, another window): Blender's undo keeps a mesh that is the same in both steps as
it is in memory, so tiles written halfway would stay. ``undo_pre`` puts the numbers from before the stroke back into
the tiles first; the stroke is then given up without a step. Another project: the overlay goes, nothing is written.
"""

from __future__ import annotations

import time

import bpy
import numpy as np

from ..core import terrain as T

SLOW_MS = 60.0                   # a write (tiles + scene update) this slow: the overlay takes over
REST_S = 0.25                    # the mouse stood still this long during a stroke: write
TICK_S = 0.05                    # how often the brush tool looks whether it did
ALPHA = 0.5                      # the skin's strongest see-through
FULL_AT = 0.1                    # m: ground moved this far is drawn at ALPHA, less moved fainter
SEEN = 1e-4                      # m / share: a smaller change is not drawn
SOLID = 0.65                     # the Solid view's light shows level ground at this share of its colour (measured)
LIGHT = np.array([0.4, -0.45, 0.8]) / np.sqrt(0.4 ** 2 + 0.45 ** 2 + 0.8 ** 2)

_COST: dict = {}                 # scene's session_uid -> ms one mouse point's write cost there last
_S = {"writing": None, "handle": None}


def _mt():
    from . import maker_terrain
    return maker_terrain


def _srgb(c) -> np.ndarray:
    from ..core.web3d_env import srgb_encode
    return np.asarray(srgb_encode(np.clip(np.asarray(c, float), 0.0, 1.0)), float)


def _view_light() -> float:
    """How bright the maker window's view shows level ground: paint not yet written looks as it will when it is."""
    from . import maker_window
    area = maker_window.area_of(maker_window.window())
    return SOLID if area is not None and area.spaces.active.shading.type == "SOLID" else 1.0


class Skin:
    """The difference between a terrain's numbers and its tiles, tile by tile (numbers only; ``_draw`` draws them)."""

    def __init__(self, t: T.Terrain, paint: bool, colour, slots=None):
        self.t, self.paint = t, bool(paint)
        self.colour = np.asarray(colour, float)[:3]
        self.slots = None if slots is None else np.asarray(slots, float)      # (SLOTS, 3), as the screen shows them
        self.drawn = (t.shares if paint else t.h).copy()                      # what the tiles show
        self.parts: dict = {}                                                 # tile -> (points, colours, above, below)
        self.batches: dict = {}

    def touched(self, tiles) -> None:
        """The numbers of ``tiles`` changed: their skin is worked out again."""
        for tid in tiles:
            self.parts[tid] = self.tile(*tid)
            self.batches.pop(tid, None)

    def written(self, tiles) -> None:
        """``tiles`` were written: they show the numbers now."""
        for tid in tiles:
            r, c = self.t.tile_window(*tid)
            if self.paint:
                self.drawn[:, r, c] = self.t.shares[:, r, c]
            else:
                self.drawn[r, c] = self.t.h[r, c]
            self.parts.pop(tid, None)
            self.batches.pop(tid, None)

    def tile(self, tx: int, ty: int):
        """(points, colours RGBA, triangles above the drawn ground, triangles below it) or None: nothing to show."""
        t = self.t
        win = r, c = t.tile_window(tx, ty)
        h = t.h[win]
        if self.paint:
            new = t.shares[:, r, c]
            change = np.abs(new - self.drawn[:, r, c]).max(0)
            sunk = np.zeros_like(change)
        else:
            sunk = h - self.drawn[win]
            change = np.abs(sunk)
        faces = np.asarray(t.tile_faces())
        flat = change.ravel()
        faces = faces[flat[faces].max(1) > SEEN]
        if not len(faces):
            return None
        X, Y = t.grid(win)
        pos = np.stack([X, Y, h], -1).reshape(-1, 3).astype(np.float32)
        col = np.empty((len(pos), 4), np.float32)
        if self.paint:
            col[:, :3] = np.clip(new.reshape(T.SLOTS, -1).T @ self.slots, 0.0, 1.0)
            col[:, 3] = np.clip(flat * 4.0, 0.0, 0.9)
        else:
            lit = 0.45 + 0.55 * np.clip(t.normals(win).reshape(-1, 3) @ LIGHT / LIGHT[2], 0.0, 1.2)
            col[:, :3] = np.clip(self.colour[None, :] * lit[:, None], 0.0, 1.0)
            col[:, 3] = ALPHA * np.clip(flat / FULL_AT, 0.0, 1.0)
        below = sunk.ravel()[faces].sum(1) < 0.0
        tris = np.concatenate([faces[:, (0, 1, 2)], faces[:, (0, 2, 3)]]).astype(np.int32)
        below = np.concatenate([below, below])
        return pos, col, tris[~below], tris[below]


class Writing:
    """One stroke's writes. ``point(step, at)`` = one mouse point: ``step()`` places its dabs; ``tick`` when the mouse
    may have rested; ``end`` writes the rest; ``close`` takes the overlay away. ``live`` True / False forces the way
    (measurements, tests), None = measured."""

    def __init__(self, scene, t: T.Terrain, paint: bool, colour, live: bool | None = None):
        self.scene, self.t, self.paint, self.colour = scene, t, bool(paint), colour
        self.uid = scene.session_uid
        self.forced = live
        self.before = (t.paint if paint else t.base).copy()
        self.tiles: set = set()                       # every tile the stroke touched
        self.at, self.moved = None, time.monotonic()
        self.hidden = False                           # the tool ends: nothing drawn any more
        self.dead = False                             # given up: an undo or another project came between
        self.skin = None
        self.measured = False
        slow = _COST.get(self.uid, 0.0) >= SLOW_MS if live is None else not live
        if slow:
            self._overlay()
        _open(self)

    def _overlay(self) -> None:
        slots = None
        if self.paint:
            light = _view_light()
            slots = [_srgb(tuple(_mt().slot_colour(self.scene, i))[:3]) * light for i in range(T.SLOTS)]
        self.skin = Skin(self.t, self.paint, self.colour, slots)

    @property
    def pending(self) -> bool:
        return self.skin is not None and bool(self.t.dirty)

    def gone(self) -> bool:
        """The stroke's terrain is not the scene's any more (removed, undone, another project)."""
        if self.dead:
            return True
        try:
            return self.scene.session_uid != self.uid or _mt().current(self.scene) is not self.t
        except ReferenceError:
            return True

    def point(self, step, at) -> int:
        """One mouse point at ``at`` (anything that compares: a mouse that did not move does not count as moving)."""
        t = self.t
        if at != self.at:
            self.at, self.moved = at, time.monotonic()
        was, t.dirty = t.dirty, set()
        try:
            n = step()
        finally:
            new, t.dirty = t.dirty, t.dirty | was
        self.tiles |= new
        if new:
            if self.skin is None:
                self.write()
            else:
                self.skin.touched(new)
                self._map(new)
        return n

    def _map(self, tiles) -> None:
        """The Map view shows a picture of the numbers: refreshed as a write would (no mesh changes)."""
        from . import maker_map
        if maker_map.is_on(self.scene):
            maker_map.refresh(self.scene, sorted(tiles))

    def write(self) -> None:
        """The changed tiles into their meshes. The first write of a live stroke and every write of an overlay one are
        measured with the scene update they cause (Blender would do it right after anyway)."""
        ids = set(self.t.dirty)
        if not ids:
            return
        t0 = time.perf_counter()
        _mt().update(self.scene)
        t1 = time.perf_counter()
        if self.skin is None and self.measured:
            return
        self.measured = True
        bpy.context.view_layer.update()
        scene_ms = (time.perf_counter() - t1) * 1000.0
        # one mouse point changes up to about 4 tiles; an overlay's write may hold a whole stroke's
        cost = (t1 - t0) * 1000.0 * min(1.0, 4.0 / len(ids)) + scene_ms
        _COST[self.uid] = cost
        if self.skin is not None:
            self.skin.written(ids)
        elif self.forced is None and cost >= SLOW_MS:
            self._overlay()

    def tick(self) -> bool:
        """Writes when the mouse has stood still long enough; True when it did."""
        if not self.pending or time.monotonic() - self.moved < REST_S or self.gone():
            return False
        self.write()
        self.moved = time.monotonic()
        return True

    def end(self) -> None:
        self.write()
        self.close()

    def back(self) -> None:
        """The ground as it was before the stroke, in the numbers and in the tiles."""
        t = self.t
        (t.paint if self.paint else t.base)[...] = self.before
        t.refresh_areas([t.win_rect(t.tile_window(*tid)) for tid in sorted(self.tiles)])
        _mt().update(self.scene)

    def give_up(self) -> None:
        self.dead = True
        self.close()

    def close(self) -> None:
        self.skin = None
        if _S["writing"] is self:
            _close()


# --------------------------------------------------------------------------------------------------------------------
# the overlay on the screen, and what ends a stroke from outside

def _undo_pre(*_args) -> None:
    w = _S["writing"]
    if w is None:
        return
    try:
        if w.tiles and not w.gone():
            w.back()
    except Exception as e:  # noqa: BLE001 – never break an undo over a stroke
        print(f"Fresing Render: the terrain stroke could not be put back before the undo ({e})")
    w.dead, w.skin = True, None                       # (the handlers go at the tool's next event, not inside their list)


def _load_pre(*_args) -> None:
    w = _S["writing"]
    if w is not None:
        w.dead, w.skin = True, None


def _hooks():
    h = bpy.app.handlers
    return ((h.undo_pre, _undo_pre), (h.redo_pre, _undo_pre), (h.load_pre, _load_pre))


def _open(w: Writing) -> None:
    _close()
    _S["writing"] = w
    for lst, fn in _hooks():
        lst.insert(0, fn)                             # before the live updates are told to write nothing
    if not bpy.app.background:
        _S["handle"] = bpy.types.SpaceView3D.draw_handler_add(_draw, (), "WINDOW", "POST_VIEW")


def _close() -> None:
    _S["writing"] = None
    for lst, fn in _hooks():
        while fn in lst:
            lst.remove(fn)
    h, _S["handle"] = _S["handle"], None
    if h is not None:
        try:
            bpy.types.SpaceView3D.draw_handler_remove(h, "WINDOW")
        except (ValueError, RuntimeError):
            pass


def hide() -> None:
    """The overlay off the screen now; the stroke itself ends at the tool's next event."""
    w = _S["writing"]
    if w is not None:
        w.hidden = True


def _batches(part) -> list:
    """[(batch, below the drawn ground?)] of a tile's skin."""
    import gpu
    pos, col, above, below = part
    fmt = gpu.types.GPUVertFormat()
    fmt.attr_add(id="pos", comp_type="F32", len=3, fetch_mode="FLOAT")
    fmt.attr_add(id="color", comp_type="F32", len=4, fetch_mode="FLOAT")
    vbo = gpu.types.GPUVertBuf(fmt, len(pos))
    vbo.attr_fill("pos", pos)
    vbo.attr_fill("color", col)
    return [(gpu.types.GPUBatch(type="TRIS", buf=vbo, elem=gpu.types.GPUIndexBuf(type="TRIS", seq=tris)), low)
            for tris, low in ((above, False), (below, True)) if len(tris)]


def _draw() -> None:
    w = _S["writing"]
    skin = w.skin if w is not None else None
    if skin is None or w.hidden or not skin.parts:
        return
    from . import maker_map, maker_window
    ctx = bpy.context
    if not maker_window.is_view(ctx) or ctx.scene.session_uid != w.uid or maker_map.is_on(ctx.scene):
        return
    try:
        import gpu
        sh = gpu.shader.from_builtin("SMOOTH_COLOR")
        for tid, part in skin.parts.items():
            if part is not None and tid not in skin.batches:
                skin.batches[tid] = _batches(part)
        gpu.state.blend_set("ALPHA")
        with gpu.matrix.push_pop():                   # just above the ground, whatever the zoom
            gpu.matrix.translate((0.0, 0.0, 0.01 + 0.0005 * ctx.region_data.view_distance))
            for tid in skin.parts:
                for batch, low in skin.batches.get(tid, ()):
                    gpu.state.depth_test_set("NONE" if low else "LESS_EQUAL")    # sunk ground lies under the old one
                    batch.draw(sh)
    except Exception as e:  # noqa: BLE001 – drawing must never break the view
        if not _S.get("said"):
            _S["said"] = True
            print(f"Fresing Render: the terrain brush's overlay could not be drawn ({e})")
    finally:
        try:
            import gpu
            gpu.state.depth_test_set("NONE")
            gpu.state.blend_set("NONE")
        except Exception:  # noqa: BLE001
            pass
