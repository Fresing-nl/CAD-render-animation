"""Where rain stands and where feet and wheels pass (1020e), in metres.

Keep the map's traces like a painted layer. Everything still editable (roads, buildings,
gates and gardens) draws on the fly, per tile. No height, friction or painted share changes.
"""

from __future__ import annotations

import itertools

import numpy as np

from . import real_shapes as P

USE = "fr_ground_use"  # foot traffic, offset from a wheel pair's centre, strength, wall foot
EDGE = "fr_ground_edge"  # turf, gravel, sand, hard
POOL = "fr_ground_pool"
TRACE = "tread"  # a terrain channel, same storage as a painted plant mask


def pools(t, win):
    """Room for standing water. The lowest escape over a ring, not an average
    (which would fill a sloping gutter). On flats only the fine hollows catch rain."""
    rows, cols = win
    z = t.h[win]
    spill = np.full_like(z, np.inf)
    n = max(1, round(2.0 / t.step))
    for j, i in ((-n, 0), (n, 0), (0, n), (0, -n), (-n, -n), (-n, n), (n, -n), (n, n)):
        r = np.clip(np.arange(rows.start, rows.stop) + j, 0, t.shape[0] - 1)
        c = np.clip(np.arange(cols.start, cols.stop) + i, 0, t.shape[1] - 1)
        np.minimum(spill, t.h[np.ix_(r, c)], out=spill)
    # A boundary is open. Do not invent a dam by repeating the last sample.
    r, c = np.ogrid[rows.start : rows.stop, cols.start : cols.stop]
    outside = (r < n) | (r >= t.shape[0] - n) | (c < n) | (c >= t.shape[1] - n)
    return np.where(outside, 0, np.clip(0.22 + (spill - z) * 22, 0, 1))


def _stroke(t, field, points, radius, strength):
    """A round-ended line or spot. The fall-off includes the footprint of a sample."""
    q = np.asarray(points, float)
    width = max(radius, 0.82 * t.step)
    reach = width + 0.55 * t.step
    # Do not allocate a path's entire bounding box for a long diagonal.
    starts, ends = P.cut_segments(q[:-1], q[1:], 64 * t.step) if len(q) > 1 else (q, q)
    for a, b in zip(starts, ends):
        win = t.window(*(np.minimum(a, b) - reach), *(np.maximum(a, b) + reach))
        if win is None:
            continue
        x, y = t.grid(win)
        dx, dy = b - a
        u = np.clip(((x - a[0]) * dx + (y - a[1]) * dy) / max(dx * dx + dy * dy, 1e-10), 0, 1)
        d = np.hypot(x - a[0] - u * dx, y - a[1] - u * dy)
        w = np.clip((reach - d) / (reach - 0.28 * width), 0, 1)
        np.maximum(field[win], strength * w, out=field[win])


def from_map(pl):
    """Import the use of places only the source map knows about. All positions are local."""
    from . import geo, real_place, terrain

    t, source = pl.terrain, pl.raw.map
    if source is None:
        return
    loc = geo.Local(pl.lat, pl.lon)
    for lat, lon, kind in source.ground_points:
        x, y = loc.xy(lat, lon)
        # a long scuff from dragging feet under a swing, a queue on either side of a stop
        w, r = {"swing": (1.1, 0.6), "bench": (0.65, 0.6), "stop": (1.7, 0.95), "gate": (0.25, 1.0), "door": (0.2, 0.5)}[kind]
        _stroke(t, t.channel(TRACE), [(x - w, y), (x + w, y)], r, 0.88)
    for q, width, rail in pl.raw.strips:
        if rail or len(q) < 2 or width > 4:
            continue
        write = t.channel(TRACE)
        _stroke(t, write, q, min(0.65, width * 0.3), 0.42)
        for a, b, c in zip(q, q[1:], q[2:]):
            u, v = a - b, c - b
            l, m = np.linalg.norm(u), np.linalg.norm(v)
            if min(l, m) > 3 and -0.6 < u @ v / (l * m) < 0.35:
                # The shortcut is shorter than the two arms. Never cut across a water body.
                p, r = b + u * min(4 / l, 0.65), b + v * min(4 / m, 0.65)
                along = np.linspace(p, r, 12)
                if pl.raw.own is None or not pl.raw.own[P.Grid.of(t).cell(*along.T)].any():
                    _stroke(t, write, [p, r], 0.51, 0.84)

    lots = [a for a in source.of("land") if a.what in ("parking", "construction") and a.rings]
    g = P.Grid.of(t)
    xy = real_place._xy_all(type(source)(lots), loc) if lots else {}
    for a in lots:
        rings = xy[id(a)]
        if not rings or len(rings[0]) < 3:
            continue
        rs, cs, inside = P.fill(g, rings)
        if not inside.any():
            continue
        q = rings[0]
        sides = np.roll(q, -1, axis=0) - q
        d = sides[np.argmax((sides * sides).sum(axis=1))]
        d = d / max(np.linalg.norm(d), 1e-6)
        x, y = t.grid((rs, cs))
        x, y = x - q[:, 0].mean(), y - q[:, 1].mean()
        u, v = x * d[0] + y * d[1], y * d[0] - x * d[1]
        if a.what == "parking":
            # 5 m bays either side of a 6 m aisle. Stops and the dirt under engines vary by bay.
            depth = abs((v + 8) % 16 - 8)
            bay = np.floor(u / 2.6)
            stop = np.clip(1 - abs(depth - 6.1 - 0.38 * np.sin(bay * 17)) * 0.7, 0, 1)
            use = stop * (0.33 + 0.23 * np.cos(bay * 11)) + 0.3 * np.clip(2.7 - depth, 0, 1)
        else:
            # Turning circle of a delivery lorry round the working area.
            radius = min(np.ptp(u), np.ptp(v)) * 0.32
            if radius < 7:
                continue
            use = 0.58 * np.clip(2.4 - abs(np.hypot(u, v) - radius), 0, 1)
        field = t.channel(TRACE)[rs, cs]
        np.maximum(field, use * inside, out=field)

    if TRACE in t.channels:
        # Keep the very first make identical to reopening the project.
        field = t.channels[TRACE]
        for j in range(0, len(field), 128):
            field[j : j + 128] = terrain.snap_channel(field[j : j + 128])


def swept_lines(routes):
    """The two *wheel* limits of 0884b, never the body overhang. Split at every gap."""
    for route in routes:
        for leg in route.legs:
            for offset in (leg.wheel_left, leg.wheel_right):
                q = leg.line(offset)
                ok = np.isfinite(q).all(axis=1)
                for run in np.split(q, np.flatnonzero(~ok)):
                    run = run[np.isfinite(run).all(axis=1)]
                    if len(run) > 1:
                        yield run[P.simplify(run, 0.045)]


def _index(t):
    """Index local influences once per revision, including neighbour tiles within reach."""
    cached = getattr(t, "_wear", None)
    if cached is not None and cached[0] == t.version:
        return cached[1]
    result, entries = {}, {}

    def add(st, rect, reach, entry=None):
        a, b, c, d = rect
        w = t.window(a - reach, b - reach, c + reach, d + reach)
        if w is not None:
            for tile in t._tiles_of(w):
                here = result.setdefault(tile, [])
                if not here or here[-1] is not st:  # overlapping sections of the same road
                    here.append(st)
                if entry:
                    entries.setdefault(tile, []).append(entry)

    for st in t.stamps:
        if st.KIND == "road":
            if st.kind != "motorway" and (st.surface == "paint" or not st.kerb_h):
                for rect in st.areas():
                    add(st, rect, 3.0)
        elif st.KIND == "building" and st.polys:
            add(st, st.bounds(), 7.0, st.aprons)
        elif st.KIND == "garden" and st.door:
            x, y = st.door[:2]
            add(st, (x, y, x, y), 3.0, st.door)
        elif getattr(st, "gates", ()) and len(st.points) > 1:
            p = np.asarray(st.points, float)
            if st.closed:
                p = np.vstack([p, p[0]])
            s = np.r_[0.0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
            for distance, width, *_ in st.gates:
                i = min(len(p) - 2, max(0, np.searchsorted(s, distance) - 1))
                u, v = (p[i + 1] - p[i]) / max(s[i + 1] - s[i], 1e-8)
                x, y = p[i] + (distance - s[i]) * np.array([u, v])
                gate = (x, y, -v, u, width)
                add(gate, (x, y, x, y), 8.0, gate)
    t._wear = t.version, result, entries
    return result


def changed_entries(t):
    """A gate can scuff the neighbouring tile without the fence touching it."""
    old = getattr(t, "_wear", (None, {}, {}))[2]
    _index(t)
    new = t._wear[2]
    return {k for k in old.keys() | new.keys() if old.get(k) != new.get(k)}


def marks(t, tile, levels=None, used=()):
    """Four channels at the tile's points. Interpolate signed metres before taking
    the distance to a tyre in the shader, so two narrow tracks survive a 1 m grid."""
    win = t.tile_window(*tile)
    out = np.zeros((*t.h[win].shape, 4), np.float32)
    foot, offset, tyre, wall = np.moveaxis(out, -1, 0)
    if TRACE in t.channels:
        foot[:] = t.channels[TRACE][win]
    near = _index(t).get(tile)
    if not near:
        return out
    x, y = t.grid(win)

    def wheels(o, amount):
        closer = amount > tyre
        offset[closer] = o[closer]
        tyre[closer] = amount[closer]

    def entry(a, b, u, v, wide, length):
        along = (x - a) * u + (y - b) * v
        across = (y - b) * u - (x - a) * v
        if wide < 2.7:
            d = np.hypot(np.maximum(abs(along) - length * 0.4, 0), across)
            np.maximum(foot, np.clip(1.25 - d / max(0.9, t.step), 0, 1), out=foot)
        else:
            # braking, then a short turn on the way out of the drive
            o = across - 0.05 * along * abs(along)
            k = np.clip((length - abs(along)) * 0.6, 0, 1) * np.clip(3.0 - abs(o), 0, 1)
            wheels(o, k * (0.75 + 0.23 * np.clip(1.0 - abs(along) * 0.35, 0, 1)))

    for st in near:
        if isinstance(st, tuple):
            entry(*st, 5.0)
        elif st.KIND == "garden":
            entry(*st.door, 1.0, 2.0)
        elif st.KIND == "building":
            from .workshop_site import _bbox, poly_dist

            # Past the fade radius the old whole-tile calculation added zero.
            # Clip in grid coordinates so points shared by tiles stay identical.
            scale = max(1.0, t.step)
            x0, y0, x1, y1 = _bbox(st.polys, 1.22 * scale)
            a, b = np.searchsorted(y[:, 0], [y0, y1])
            c, e = np.searchsorted(x[0], [x0, x1])
            region = (slice(a, b + 1), slice(c, e + 1))
            if wall[region].size:
                d = poly_dist(x[region], y[region], st.polys)
                np.maximum(wall[region], np.clip(1.22 - d / scale, 0, 1), out=wall[region])
            for _, a, b, u, v, hw, depth, *_ in st.aprons:
                entry(a + depth * u, b + depth * v, u, v, 2 * hw, 6.0)
        else:
            s, o, beyond, valid = st.locate(x, y, st.edge + 3.0)
            for lo, hi, *_ in st.decks:
                valid &= (s < lo) | (s > hi)
            valid &= beyond < 0.4
            ln = st.line()
            bend = np.interp(s, ln.s, ln.k)
            end = np.minimum(s, ln.length - s)
            if st.surface == "paint":
                brake = np.clip(1.0 - end * 0.09, 0, 1)
                # Rear wheels cut inside a bend.
                lateral = o - np.clip(bend * 5, -0.48, 0.48)
                wheels(lateral, valid * np.clip(3 - abs(lateral), 0, 1) * (0.68 + 0.3 * brake))
            else:
                # A narrow road forces passing traffic onto the verge. On wider
                # roads only the inside of a tight turn gets a scuffed shoulder.
                outside = abs(o) - st.edge
                # The ribbon already draws the carriageway. Its underpaint must
                # stop *inside* the ribbon or a slanted edge shows metre-long teeth.
                # Transfer only to a shoulder already in the terrain material.
                if (
                    levels is not None
                    and st.shoulder > 0
                    and st.slot >= 0
                    and st.shoulder_slot >= 0
                    and st.slot != st.shoulder_slot
                    and st.shoulder_slot in used
                ):
                    under = np.clip(1.45 + outside / t.step, 0, 1)
                    cut = valid & (outside < st.shoulder + 0.35) & (s > t.step) & (s < ln.length - t.step)
                    road, edge = levels[st.slot], levels[st.shoulder_slot]
                    amount = np.where(cut, under * road, 0)
                    np.minimum(1, edge + amount, out=edge)
                    road -= amount
                    # Loose gravel can carry the road colour across a shoulder.
                    # On the slab beyond it keep the original concrete where no
                    # asphalt was actually painted, including at a corner.
                    if t.slots[st.slot].kind == "asphalt":
                        for k in used:
                            if t.slots[k].kind != "concrete":
                                continue
                            slab = valid & (outside >= st.shoulder + 0.35) & (t.shares[k][win] > 0.98)
                            levels[k][slab] = np.minimum(1, levels[k][slab] + road[slab])
                            road[slab] = 0
                passing = np.clip(2 * np.sin(s * 0.051 + st.points[0][0]) - 0.9, 0, 1) if st.width < 5 else 0
                turn = np.clip(np.sign(o) * bend * 18, 0, 1)
                scuff = valid * np.maximum(passing, turn) * np.clip(1.15 - abs(outside - 0.32), 0, 1)
                np.maximum(foot, 0.86 * scuff, out=foot)
    return out


def swept_tiles(t, routes):
    """The wheel marks of swept ways, sparse by tile. No cut across reverse legs."""
    segments = {}
    reach = max(0.38, 1.15 * t.step)
    for line in swept_lines(routes):
        for a, b in itertools.pairwise(line):
            win = t.window(*(np.minimum(a, b) - reach), *(np.maximum(a, b) + reach))
            if win is not None:
                for tile in t._tiles_of(win):
                    segments.setdefault(tile, []).append((a, b))
    result = {}
    for tile, pieces in segments.items():
        win = t.tile_window(*tile)
        grid = P.Grid(t.win_rect(win)[:2], t.step, t.h[win].shape)
        a, b = np.asarray(pieces).transpose(1, 0, 2)
        d = P.near(grid, a, b, reach)
        result[tile] = 0.94 * np.clip(1.0 - d / reach, 0, 1)
    return result
