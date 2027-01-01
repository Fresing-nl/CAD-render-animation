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


def levels(scene, waters, xyz, first):
    """Surface above the bed at the path's sample points. NaN outside the water."""
    x, y = np.moveaxis(np.nan_to_num(xyz[..., :2]), -1, 0)
    out = np.full(x.shape, np.nan)
    for b in waters.bodies:
        wet, z, bed = waters._at(b, x, y)
        if b.id == wading.SEA and wet.any():
            waves = wading.waves(scene)
            z = np.full(x.shape, waves.level)
            for i in np.flatnonzero(wet.reshape(len(x), -1).any(1)):
                z[i] += waves.at(x[i], y[i], wading.seconds(scene, first + i), bed[i])[0]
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
            if not wet[:, i].any() or WM.HIGH in o:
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
    parts = []
    for k in sorted(used):
        p = rt.parts[k]
        path, th = p.path, p.thing
        if p.jet is not None or p.size is not None or not np.isfinite(path[:, 0, 0]).any():
            continue
        track = p.key in rt.tracks
        if not (track or th.wheel or p.moving):
            continue
        if track:
            parts.extend(_links(scene, rt, p, path))
        elif p.coat or th.wheel:
            parts.append((p.ob, path, p.lo, p.hi))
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
    if not parts:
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
    rt.runoff = film
    if len(film.road):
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
    x, y, z = q.transpose(2, 0, 1)
    from . import ground_drag
    ground = ground_drag.Ground(scene, {p.ob.name for p in rt.parts} |
                                {o.name for links in rt.tracks.values() for o in links})
    h, who = ground.under(q[..., :2].reshape(-1, 2), z.ravel()+.18)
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
    ob = MW.objects(scene).get("prints")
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
    if n > room:
        room = (n // 256 + 1) * 256
        me.clear_geometry()
        me.from_pydata([(0., 0., 0.)] * (4 * room), [], np.arange(room * 4).reshape(-1, 4).tolist())
        if not me.uv_layers:
            me.uv_layers.new(name="fr_water_out")
    if room:
        x = np.zeros((room, 4, 3), np.float32)
        uv = np.zeros((room, 4, 2), np.float32)
        if n:
            x[:n] = q
            uv[:n, :, 0] = np.asarray(alpha)[:, None]
            uv[:n, :, 1] = [0, 1, 1, 0]
        me.vertices.foreach_set("co", x.ravel())
        me.uv_layers[0].uv.foreach_set("vector", uv.ravel())
