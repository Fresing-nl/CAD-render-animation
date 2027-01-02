"""Sample the evaluated surface along columns fixed to the paint (1037b).

One floating point image for the shared shader. Only columns crossing triangles
near the water are traced. Grid coordinates are fixed at sync, so that a ship
takes its history along even when its parts have different object origins.
"""
from __future__ import annotations

import bpy
import numpy as np
from bpy.app.handlers import persistent

from ..core import water_edge as W
from . import water_edge as E

IMAGE = "FR water contacts"
U, V = "fr_we_u", "fr_we_v"
CELL = 0.125
MAX_PIXELS = 1024 * 1024
_ACTIVE = {}


def image(create=True):
    # Never resize or remove a user's picture with the same name.
    im = next((i for i in bpy.data.images if i.get("fr_we_map") and not i.library), None)
    if im is None and create:
        im = bpy.data.images.new(IMAGE, 1, 1, alpha=True, float_buffer=True, is_data=True)
        im.alpha_mode = "CHANNEL_PACKED"
        im["fr_we_map"] = True
    return im


def _columns(ob, matrix, zone, moving, budget):
    """Cover projected triangles with the four grid neighbours needed for interpolation."""
    co, tr = E._points(ob.data)
    p = (co @ matrix[:3, :3].T + matrix[:3, 3])[tr]
    if not moving:
        p = p[(p[:, :, 2].min(1) <= zone) & (p[:, :, 2].max(1) >= -zone)]
    if not len(p):
        return None
    span = np.ptp(p[:, :, :2].reshape(-1, 2), axis=0)
    cell = CELL
    while np.prod(span / cell + 3) > budget or max(span) > 2044 * cell:
        cell *= 2
    a = np.floor(p[:, :, :2].min(1) / cell).astype(int)
    b = np.ceil(p[:, :, :2].max(1) / cell).astype(int)
    start = a.min(0)
    width, height = b.max(0) - start + 1
    # Difference array: rectangles cost four corners even for a long wall.
    mark = np.zeros((height + 1, width + 1), np.int32)
    x, y = (a - start).T
    u, v = (b - start + 1).T
    for i, j, sign in ((x, y, 1), (x, v, -1), (u, y, -1), (u, v, 1)):
        np.add.at(mark, (j, i), sign)
    yy, xx = np.nonzero(mark.cumsum(0).cumsum(1) > 0)
    return width, height, start, xx, yy, cell


def _layout(scene, sea, zone):
    obs = []
    for ob in scene.objects:
        if E.ON not in ob:
            continue
        base = np.array(ob.matrix_world)
        base[:3, 3] -= np.array(sea.matrix_world.translation)
        if ob[E.ON][0] > 1.5:
            from . import vessel_motion
            base = np.array(vessel_motion.moved(ob).inverted() @ ob.matrix_world)
            base[:3, 3] -= np.array(sea.matrix_world.translation)
        if abs(np.linalg.det(base[:3, :3])) < 1e-14:
            continue
        span = np.ptp(E._box(ob, base)[:, :2], axis=0)
        obs.append((ob, base, span))
    if not obs:
        return [], (1, 1)
    # Budget per mesh: a kilometre of scenery must not coarsen the nearby ship.
    area = np.array([max(16, np.prod(span / CELL + 3)) for _, _, span in obs])
    shares = np.minimum(area, MAX_PIXELS // 2)
    budgets = np.maximum(16, MAX_PIXELS * shares / shares.sum())
    items = []
    for (ob, base, _), budget in zip(obs, budgets):
        grid = _columns(ob, base, zone, E._moves(ob), budget)
        if grid:
            items.append((ob, base, grid))
    width = max(512, max((grid[0] for _, _, grid in items), default=0))
    left = bottom = shelf = 0
    tiles = []
    for ob, base, (w, h, start, x, y, cell) in sorted(items, key=lambda a: -a[2][1]):
        if left + w > width:
            bottom += shelf
            left = shelf = 0
        tiles.append((ob, base, start, left, bottom, x, y, cell))
        left += w
        shelf = max(shelf, h)
    height = max(1, bottom + shelf)
    out = []
    for ob, base, start, left, bottom, x, y, cell in tiles:
        for i, key, size, offset in ((0, U, width, left), (1, V, height, bottom)):
            row = base[i] / cell
            row[3] += offset + 0.5 - start[i]
            E._put(ob, key, row / size)
        E._put(ob, E.ROW, base[2])
        points = (np.column_stack((x, y)) + start) * cell
        out.append((ob.name, np.linalg.inv(base), points, (y + bottom, x + left), W.Contact()))
    return out, (width, height)


def _spray(scene, dg):
    """Centres of the live bow instances only. Ignore whitecap spray and hidden emitters."""
    ob = next((o for o in E._su()._objects(scene) if o.get(E._su().TAG) == "spray"), None)
    if ob is None or ob.hide_render or (dg.mode != "RENDER" and ob.hide_viewport):
        return None
    ev = ob.evaluated_get(dg)
    geometry = ev.evaluated_geometry()
    points = geometry.instances_pointcloud()
    if points is None or "bow_drop" not in points.attributes:
        return None
    mask = np.empty(len(points.points), bool)
    points.attributes["bow_drop"].data.foreach_get("value", mask)
    # Position is implicit for instances. Their transform holds both the
    # centre (last column) and the uniform scale of the unit icosphere.
    matrices = np.empty((len(mask), 16), np.float32)
    points.attributes["instance_transform"].data.foreach_get("value", matrices.ravel())
    live = matrices[mask]
    return live[:, 12:15] + np.array(ev.matrix_world.translation), live[:, 0]


def _drops(ob, xy, rest, spray, water):
    if spray is None:
        return None
    centres, radii = spray
    out = water.copy()
    if not len(centres):
        return out
    # A drop passing in front of a bow is not a splash on the paint. Test
    # against the actual plate before writing to its nearest contact column.
    world = np.array(ob.matrix_world)
    inv = np.linalg.inv(world)
    local = centres @ inv[:3, :3].T + inv[:3, 3]
    box = np.array(ob.bound_box)
    pad = radii[:, None] * np.linalg.norm(inv[:3, :3], axis=1)
    near = ((local >= box.min(0) - pad) & (local <= box.max(0) + pad)).all(axis=1)
    if not near.any():
        return out
    to_grid = np.linalg.inv(rest)
    for i in np.flatnonzero(near):
        hit, p, _, _ = ob.closest_point_on_mesh(tuple(local[i]), distance=float(np.linalg.norm(pad[i])))
        if not hit or np.linalg.norm(world[:3, :3] @ (local[i] - p)) > radii[i]:
            continue
        x, y, z = to_grid[:3, :3] @ p + to_grid[:3, 3]
        d2 = (xy[:, 0] - x)**2 + (xy[:, 1] - y)**2
        touched = d2 <= max(radii[i], CELL * 0.75)**2
        out[touched] = np.maximum(out[touched], z)
    return out


class Surface:
    def __init__(self, scene, sea, zone):
        self.sea, self.key = sea.name, sea[E.KEY]
        self.tiles, size = _layout(scene, sea, zone)
        im = image()
        if tuple(im.size) != size:
            im.scale(*size)
        self.rgba = np.zeros((size[1], size[0], 4), np.float32)
        self.frame = None

    def update(self, scene, dg):
        sea = scene.objects.get(self.sea)
        if sea is None or sea.get(E.KEY) != self.key or not self.tiles:
            return
        frame = scene.frame_current_final
        dt = (frame - self.frame) * scene.render.fps_base / scene.render.fps if self.frame is not None else 0
        obj = sea.evaluated_get(dg)
        world = np.array(obj.matrix_world)
        inverse = np.linalg.inv(world)
        spray = _spray(scene, dg)
        s = scene.fresing
        sun = float(s.sky_weather == "SUN")
        if s.weather.enabled:
            from ..core import weather as weather_core
            from . import weather
            state = weather.state(scene)
            sun = weather_core.daylight(weather_core.sun_of(state)[0]) * (1.0 - state.clouds)
        for name, rest, xy, pixels, history in self.tiles:
            ob = scene.objects.get(name)
            if ob is None:
                continue
            evaluated = ob.evaluated_get(dg)
            transform = np.array(evaluated.matrix_world) @ rest
            m = inverse @ transform
            axis = m[:3, 2]
            # Start above this column's intersection with the still plane.
            if axis[2] <= 0.01:
                self.rgba[pixels] = (-1e6, -1e6, -1e6, 0)
                continue
            base = xy @ m[:3, :2].T + m[:3, 3]
            start = (40 - base[:, 2]) / axis[2]
            origins = base + start[:, None] * axis
            direction = tuple(-axis)
            cast = obj.ray_cast
            z = np.fromiter((p.z if hit else -1e6 for hit, p, _, _ in
                             (cast(tuple(a), direction) for a in origins)), float, len(xy))
            water = (z - base[:, 2]) / axis[2]
            # Outside the finite mesh a miss must never become a deep trough
            # that could turn into an enormous wash on re-entry.
            missing = z == -1e6
            z[missing] = 0
            drops = _drops(evaluated, xy, rest, spray, water)
            contact = history.step(water, z, dt, sun, drops)
            values = np.stack(contact, axis=-1)
            values[missing] = (-1e6, -1e6, -1e6, 0)
            self.rgba[pixels] = values
        im = image()
        im.pixels.foreach_set(self.rgba.ravel())
        im.update()
        im.update_tag()                   # invalidate Cycles persistent data between film frames
        self.frame = frame


@persistent
def reset(*_):
    _ACTIVE.clear()


def surface_for(scene):
    return _ACTIVE.get(scene.as_pointer())


def has_film(scene, ob):
    """The PC check looks at the same film heights as the shader."""
    surface = surface_for(scene)
    if surface is not None:
        for name, _, _, pixels, _ in surface.tiles:
            if name == ob.name:
                water, _, film, _ = surface.rgba[pixels].T
                return bool((film > water + 0.1).any())
    return False


def setup(scene, sea, dg=None):
    reset()
    zone = 1.9 * W.reach(E.sea_rows(scene.fresing)) + 0.5
    surface = Surface(scene, sea, zone)
    _ACTIVE[scene.as_pointer()] = surface
    surface.update(scene, dg if dg is not None else bpy.context.evaluated_depsgraph_get())


@persistent
def _frame(scene, dg=None):
    if scene is None or not E.wanted(getattr(scene, "fresing", None)):
        return
    from . import animation, machining
    if animation._BAKING[0] or machining._STATE["guard"]:
        return                          # reading poses for a calculation is not playback
    surface = surface_for(scene)
    if surface is None:
        sea = next((o for o in scene.objects if E.KEY in o), None)
        if sea is not None:
            setup(scene, sea, dg)
    elif dg is not None:
        surface.update(scene, dg)


_HOOKS = (("frame_change_post", _frame), ("load_pre", reset), ("undo_pre", reset), ("redo_pre", reset))


def register():
    for hook, fn in _HOOKS:
        handlers = getattr(bpy.app.handlers, hook)
        if fn not in handlers:
            handlers.append(fn)


def unregister():
    reset()
    for hook, fn in _HOOKS:
        handlers = getattr(bpy.app.handlers, hook)
        if fn in handlers:
            handlers.remove(fn)
