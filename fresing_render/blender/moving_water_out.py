"""0862d – one vehicle per tick, runoff and wet rubber. No scene scans on a frame."""
from __future__ import annotations

import numpy as np

from ..core import wading as W
from ..core.water_out import Film
from . import tracks, wading, wading_look, wading_machine as WM


def vehicle(scene, ob):
    """The powered end even when a trailer wheel or track shoe was picked."""
    from . import moving_water as MW, track_ride, vehicle_combos as C, vehicle_rig as R
    roots = {r.top for r in (*R.rigs(scene), *track_ride.rigs(scene)) if r.top is not None}
    top = next((o for o in MW._above(ob) if o in roots), None)
    if top is None:
        return None
    return C.lead_of(scene, top)


def members(scene, top):
    from . import vehicle_combos as C
    return [top] + [c.trailer for c in C.chain(scene, top)]


def title(scene, ob):
    from . import moving_water as MW, vehicle_rig as R
    from ..core.words import plural
    top = vehicle(scene, ob)
    if top is None:
        return MW.shown_name(ob)
    n = sum(1 for o in members(scene, top) if (r := R.of_top(scene, o)) is not None
            for ax in R.spec(r)["axles"] for side in ax.get("sides", ax).values()
            if isinstance(side, dict) and side.get("wheel"))
    return MW.shown_name(top) + ", " + (plural(n, "wheel") if n else "2 tracks")


def levels(scene, waters, xyz, first, frames=None):
    """Surface above the bed at the path's sample points. NaN outside the water."""
    x, y = np.moveaxis(np.nan_to_num(xyz[..., :2]), -1, 0)
    out = np.full(x.shape, np.nan)
    for b in waters.bodies:
        wet, z, bed = waters._at(b, x, y)
        if b.id == wading.SEA and wet.any():
            waves = wading.waves(scene)
            z = np.full(x.shape, waves.level)
            indices = np.flatnonzero(wet.reshape(len(x), -1).any(1))
            for k in (indices if frames is None else np.unique(frames[indices])):
                i = k if frames is None else frames == k
                z[i] += waves.at(x[i], y[i], wading.seconds(scene, first + int(k)), bed[i])[0]
        out = np.where(wet & (z > bed), z, out)
    return np.where(np.isfinite(xyz[..., 2]), out, np.nan)


def _track(p, path):
    """Measure width and run along the principal axes of the horizontal footprint.
    Link coordinates need not be aligned to the machine."""
    m = path[np.isfinite(path[:, 0, 0])][0]
    x = p.thing.P @ m[:3, :3].T
    _, vec = np.linalg.eigh(np.cov(x[:, :2].T))
    u, v = (x[:, :2] @ vec).T
    width, length, height = np.ptp(u), np.ptp(v), np.ptp(x[:, 2])
    local = np.linalg.solve(m[:3, :3], np.r_[vec[:, 0], 0])
    centre = np.linalg.solve(m[:3, :3], np.r_[vec @ [(u.min()+u.max())/2, (v.min()+v.max())/2],
                                                   (x[:, 2].min()+x[:, 2].max())/2])
    return path[:, :3, :3] @ local, width, height / 2, max(.01, (length-height)/2), centre


def _links(scene, rt, p, path):
    from . import logic
    links = rt.tracks[p.key]
    own = WM._links(scene, links, rt.first, len(path))
    inv = np.linalg.inv(np.asarray(logic.world(p.ob)))
    lo, hi = WM._raw_boxes(links)
    for i, o in enumerate(links):
        if o in own:
            carrier, way = own[o]
            places = path @ (inv @ np.asarray(logic.world(carrier))) @ way
        else:
            places = path @ (inv @ np.asarray(logic.world(o)))
        yield o, places, lo[i], hi[i]


def _wet(scene, rt, waters, film, parts):
    """Batch the many track shoes. Keep the existing keyed sea film when it owns a part."""
    parts = [row for row in parts if WM.HIGH not in row[0]]
    opt = WM.settings(scene)
    if not opt.wet:
        return
    for start in range(0, len(parts), 64):
        obs, paths, lo, hi = zip(*parts[start:start + 64])
        m = np.stack(paths, 1)
        mid = .5 * (np.asarray(lo) + hi)
        centres = m[..., :3, 3] + np.einsum("nkij,kj->nki", m[..., :3, :3], mid)
        h = levels(scene, waters, centres, rt.first)
        high, way, wet = W.wet_paths(m, lo, hi, h, 1 / film.fps, opt.dries * 20 / W.FILM)
        for i, o in enumerate(obs):
            if not wet[:, i].any():
                continue
            if o.get(tracks.TAG):
                wading_look.remember_rest(o.data)
            from . import vehicles
            solids = [o]
            if o.modifiers.get(vehicles.GROUP):
                for level in ("light", "near"):
                    solids.extend(obj for obj, _ in vehicles.solid(o, (level,)) or ())
            for mat in {slot.material for obj in solids for slot in obj.material_slots}:
                wading_look.wet_wire(mat)
            film.coats.append((o, high[:, i], way[:, i], wet[:, i]))


def dry(rt):
    if rt.runoff is None:
        return
    for o, *_ in rt.runoff.coats:
        try:
            for key in (WM.HIGH, WM.WAY, WM.FILM):
                if key in o:
                    del o[key]
        except ReferenceError:
            pass


def clear(rt):
    dry(rt)
    rt.runoff = None


def plan(scene, rt, waters, areas):
    clear(rt)
    used = {k for a in areas for k in a.things}
    if not used:
        return
    film = Film(scene.render.fps / scene.render.fps_base)
    from ..core.water_lift import Lift
    lift = Lift(film)
    parts = []
    for k in sorted(used):
        p = rt.parts[k]
        path, th = p.path, p.thing
        if p.jet is not None or p.size is not None or not np.isfinite(path[:, 0, 0]).any():
            continue
        track = p.key in rt.tracks
        patch = next(a.patch for a in areas if k in a.things)
        if not (track or th.wheel or p.moving or thin(p, patch)):
            continue
        if track:
            parts.extend(_links(scene, rt, p, path))
        elif p.coat or th.wheel:
            parts.append((p.ob, path, p.lo, p.hi))
        if not (track or th.wheel) and vehicle(scene, p.ob) is None:
            _lift(scene, rt, waters, lift, p, patch)
        if track or th.wheel and th.axle is not None:
            if track:
                axis, width, r, run, mid = _track(p, path)
            else:
                axis, mid = path[:, :3, :3] @ th.axle, th.mid
                width = np.ptp(th.P @ th.axle) * np.nanmax(np.linalg.norm(axis, axis=1))
                r, run = th.wheel, 0.
            axis /= np.maximum(np.linalg.norm(axis, axis=1, keepdims=True), 1e-8)
            hub = path[:, :3, 3] + path[:, :3, :3] @ mid
            h = levels(scene, waters, hub, rt.first)
            film.depth[p.key] = (np.maximum(np.nan_to_num(h - hub[:, 2] + r), 0), r)
            if len(path) > 1:
                film.roll(hub, axis, r, width, h, run, p.key)
    if lift.falling:
        _land(scene, rt, waters, lift)
    if lift.rings or lift.ribbons:
        from . import moving_water as MW, moving_water_look as L
        lift.finish()
        film.lift = lift
        if "runoff" not in MW.objects(scene):
            L.runoff(MW._make(scene, "runoff", MW.NAME + " runoff"))
    elif not parts:
        return
    for key, (hub, direction, _, depth, _, _, run) in film.treads.items():
        if run:
            continue
        hits = np.flatnonzero(depth > 0)
        if len(hits):
            k = hits[len(hits)//2]
            for other, (centres, _, _, _, _, _, _) in film.treads.items():
                if key != other and len(centres) > k:
                    dx = centres[k] - hub[k]
                    if .55 < dx @ direction[k] < 9 and np.linalg.norm(np.cross(dx, direction[k])) < .5:
                        film.following.add(key)
                        break
    for n in {len(part[1]) for part in parts}:
        _wet(scene, rt, waters, film, [part for part in parts if len(part[1]) == n])
    film.finish()
    if not (film.coats or film.treads or film.depth or hasattr(film, "lift")):
        return
    rt.runoff = film
    if len(film.road):
        if film.treads:
            _ground(scene, rt, film)
        ob = _object(scene)
        for area in areas:
            if hasattr(area.bed, "prints"):
                area.bed.prints(scene, ob, film)
                break


def _ground(scene, rt, film):
    """Follow the wheel's contact height on a road or floor, and the relief
    across the footprint on sloping terrain."""
    q = film.road[:, 2:].reshape(-1, 4, 3)
    z = q[..., 2]
    h, _ = _ground_reader(scene, rt).under(q[..., :2].reshape(-1, 2), z.ravel()+.18)
    h = h.reshape(z.shape)
    # A different surface far below the wheel is not a contact.
    z[:] = np.where(np.abs(h-z) < .2, h, z) + .008


def _object(scene):
    from . import moving_water as MW, moving_water_look as L
    ob = MW.objects(scene).get("prints")
    if ob is None:
        ob = MW._make(scene, "prints", MW.NAME + " wet prints")
        L.prints(ob)
    return ob


def draw(scene, rt):
    from . import moving_water as MW
    film = rt.runoff
    k = max(0, scene.frame_current - rt.first)
    if film is not None:
        for o, high, way, wet in film.coats:
            i = min(k, len(wet)-1)
            o[WM.HIGH], o[WM.WAY] = float(high[i]), way[i].tolist()
            o[WM.FILM] = float(wet[i]) if MW.settings(scene).traces else 0.
    objects = MW.objects(scene)
    runoff = objects.get("runoff")
    if runoff is not None:
        lift = getattr(film, "lift", None)
        q, alpha = ([], [])
        if lift is not None and rt.mode == "film" and MW.settings(scene).foam > 0:
            q, alpha = lift.surfaces(k, lambda q, clip=False: _surface(rt, q, clip))
        write(runoff.data, q, alpha)
    ob = objects.get("prints")
    if ob is None:
        return
    q, alpha = film.prints(k) if film is not None and MW.settings(scene).traces else ([], [])
    if len(q) and getattr(film, "bed", None):
        from . import soil
        d = soil.dug(scene, q[..., 0], q[..., 1], scene.frame_current)
        if d is not None:
            q = q.copy()
            q[..., 2] += d
    write(ob.data, q, alpha)


def write(me, q, alpha):
    """Fixed-size batches. Collapse unused quads, write only points and one UV."""
    n = len(q)
    room = len(me.vertices) // 4
    if not n:
        if room:
            me.clear_geometry()
        return
    if n > room or room > max(1024, 4*n):
        room = 1 << max(8, (n-1).bit_length())
        me.clear_geometry()
        me.vertices.add(4*room)
        me.loops.add(4*room)
        me.attributes[".corner_vert"].data.foreach_set("value", np.arange(4*room, dtype=np.int32))
        me.polygons.add(room)
        me.polygons.foreach_set("loop_start", np.arange(0, 4*room, 4, dtype=np.int32))
        me.update(calc_edges=True)
        if not me.uv_layers:
            me.uv_layers.new(name="fr_water_out", do_init=False)
    x = np.zeros((room, 4, 3), np.float32)
    uv = np.zeros((room, 4, 2), np.float32)
    x[:n] = q
    uv[:n, :, 0] = np.asarray(alpha)[:, None]
    uv[:n, :, 1] = [0, 1, 1, 0]
    me.vertices.foreach_set("co", x.ravel())
    me.uv_layers[0].uv.foreach_set("vector", uv.ravel())


def line_axis(th, scale):
    """Two centres of a slender mesh. Principal axes also catch a diagonal sling."""
    x = th.P[np.unique(th.tri)] * scale
    if len(x) < 3 or min(scale) <= 0:
        return None
    _, vec = np.linalg.eigh(np.cov(x.T))
    y = x @ vec
    d = np.ptp(y, axis=0)
    width = max(d[:2])
    if not 0 < 3*width < d[2]:
        return None
    ends = np.tile(.5*(y.min(0) + y.max(0)), (2, 1))
    ends[:, 2] = y[:, 2].min(), y[:, 2].max()
    return width, (ends @ vec.T) / scale


def thin(p, patch):
    return p.line is not None and p.line[0] < 2*patch.dx-1.e-7


def _lift(scene, rt, waters, lift, p, patch):
    from ..core import water_lift as L
    path = p.path
    line = thin(p, patch)
    if len(path) == 1 and line:
        path = np.repeat(path, max(1, scene.frame_end-rt.first+1), axis=0)
    fps = lift.film.fps
    low = L.bottom(p.thing, path)
    if not line and np.nanmax(low[:, 2])-np.nanmin(low[:, 2]) < .001:
        return
    level = levels(scene, waters, low, rt.first)
    if line:
        width, ends = p.line
        points = path[:, None, :3, 3] + ends @ path[:, :3, :3].transpose(0, 2, 1)
        a, b = points.transpose(1, 0, 2)
        d = b-a
        u = np.divide(level-a[:, 2], d[:, 2], out=np.full(len(level), .5), where=np.abs(d[:, 2]) > .0001)
        contact = a + np.clip(u, 0, 1)[:, None]*d
        level = levels(scene, waters, contact, rt.first)
        contact[:, 2] = level
        k = np.flatnonzero((level >= low[:, 2]) & (level <= np.maximum(a[:, 2], b[:, 2])+width/2))
        xy = contact[:, :2]
        x, y = xy[k].T
        current = np.column_stack([patch.at(v, x-patch.x0, y-patch.y0) for v in (patch.u0c, patch.v0c)])
        velocity = np.nan_to_num(np.diff(xy, axis=0, prepend=xy[:1])) * fps
        lift.line(k, contact[k], current-velocity[k], width/2)
        low[:, :2] = xy
    depth = level - low[:, 2]
    wet = depth >= 0
    if not wet.any():
        return
    start = 0
    for k in np.flatnonzero(np.diff(wet))+1:
        if not np.isfinite(low[k-1:k+1]).all():
            start = k
            continue
        x = low[k].copy()
        x[2] = level[k] if wet[k] else level[k-1]
        if wet[k]:
            start = k
            radius = np.clip(np.linalg.norm(path[k, :2, :3] * (p.hi-p.lo))*.29, .045, 1.4)
            speed = (low[k-1, 2]-low[k, 2])*fps
            if line:
                lift.ring(k, x, width/2)
            else:
                lift.enter(k, x, radius, speed)
        else:
            lift.ring(k, x, width/2 if line else .08)
            stop = np.flatnonzero(wet[k:] | ~np.isfinite(low[k:, 2]))
            end = k+stop[0] if len(stop) else len(path)
            high = np.nanmax(level[start:k]-path[start:k, 2, 3])
            ends, area = L.edge(p.thing, path[k, :3], high, patch.dx)
            lift.leave(k, path[k:end], ends, area, line)


def _ground_reader(scene, rt):
    from . import ground_drag
    return ground_drag.Ground(scene, {p.ob.name for p in rt.parts} |
                              {o.name for links in rt.tracks.values() for o in links})


def _land(scene, rt, waters, lift):
    ground = _ground_reader(scene, rt)

    def heights(xy, start, frames):
        h, _ = ground.under(xy, start+.001)
        water = levels(scene, waters, np.column_stack((xy, start)), rt.first, np.rint(frames).astype(int))
        return h, water
    lift.land(heights)


def _surface(rt, q, clip=False):
    """Sample the drawn quads. Works on a displaced sea as well as a river."""
    z = np.full(q.shape[:-1], -np.inf) if clip else q[..., 2].copy()
    for area in rt.areas:
        if area.pic is None:
            continue
        p = area.patch
        x = (q[..., 0]-p.x0) / p.dx
        y = (q[..., 1]-p.y0) / p.dx
        ok = (x >= 0) & (x < p.nx) & (y >= 0) & (y < p.ny)
        if not ok.any():
            continue
        x, y = x[ok], y[ok]
        i, j = x.astype(int), y.astype(int)
        a, b = x-i, y-j
        h = area.pic["z"]
        z[ok] = ((1-a)*h[j, i] + a*h[j, i+1])*(1-b) + ((1-a)*h[j+1, i] + a*h[j+1, i+1])*b
        if hasattr(p, "drawn"):
            # A sea picture stores only the difference from the existing sea.
            z[ok] += p.at(p.drawn, x*p.dx, y*p.dx)
    return z
