"""Joins at the edge of a real place and at the ends of its structures, in metres."""

from __future__ import annotations

import numpy as np

STRIP = 0.25


def outer(xy, rect):
    """Offset each side along its normal, both normals at a corner."""
    a, b = np.asarray(rect).reshape(2, 2)
    return xy + STRIP * ((xy == b).astype(float) - (xy == a))


def rise(t, j, i):
    """Continue the two components of the last cell's gradient separately at corners."""
    ny, nx = t.h.shape
    di = (i == 0).astype(int) - (i == nx - 1)
    dj = (j == 0).astype(int) - (j == ny - 1)
    return ((t.h[j, i] - t.h[j, i + di]) + (t.h[j, i] - t.h[j + dj, i])) * (STRIP / t.step)


def approaches(t, r):
    """The actual streets at the two ends. Recompute from the terrain, including after an edit or reload."""
    from . import roads as R

    ends = {}
    for street in R.roads(t):
        for k in (0, 1):
            p = street.points[-k]
            for i in (0, 1):
                if not street.joins[k] and np.hypot(p[0] - r.points[-i][0], p[1] - r.points[-i][1]) < 0.001:
                    ends.setdefault(i, (street, k))
    return ends


def inward(road, k):
    """Rise per metre approaching an end, over the last face of the ribbon."""
    from . import roads as R

    length = road.line().length
    step = length / np.ceil(length / R.MESH_STEP)
    a = k * length
    z = road.z_centre(np.array([a, a + (1 - 2 * k) * step]))
    return (z[0] - z[1]) / step


def profile(length, start, end, crest, ends):
    """Blend the approach tangent into the checked span. Keep the inner span and its pier heights."""
    step = length / max(6, int(np.ceil(length)))
    s = np.linspace(0, length, int(round(length / step)) + 1)
    u = s / length
    z = start + (end - start) * u + 4 * crest * u * (1 - u)
    for i, (road, k) in ends.items():
        d = np.abs(s - i * length)
        tangent = z[-i] + inward(road, k) * d
        z += (tangent - z) * ease(d, length)
    return tuple(z.tolist())


def ease(d, length):
    """The first metre belongs to the approach. The transition ends before midspan."""
    a = min(1.0, length / 6)
    u = np.clip((d - a) / (min(12.0, length / 2) - a), 0, 1)
    return 1 - u * u * (3 - 2 * u)


def phase(ends, s, length, cycle):
    """UV metres of the street shader. Reversal reflects the 3 m dash about its centre.
    A cycle lane repeats every 2 m, so its common period with a 9 m centre line is 18 m.
    Spread a phase difference across the span, never a jump at either end.
    """
    offsets = {}
    for i, (road, k) in ends.items():
        v = road.line().length * k
        offsets[i] = (v if k != i else 3.0 - v) - length * i
    if not offsets:
        return s
    start = offsets.get(0, offsets.get(1))
    period = 18 if cycle else 9
    delta = offsets.get(1, start) - start
    delta -= round(delta / period) * period
    if delta < -0.5 * length:
        delta += period
    return s + start + delta * s / length


def width(r, ends, s):
    """Outer edge of the walk (or asphalt). Both the beams and the ribbon follow it."""
    length = r.line().length
    edge = np.full_like(s, r.edge, dtype=float)
    for i, (road, _) in ends.items():
        edge += (road.edge - r.edge) * ease(np.abs(s - i * length), length)
    return edge


def ribbon(t, r, ends, steel, rubber):
    """A movement joint is part of the wearing surface. Split the faces, never put a second face over them."""
    from . import roads as R

    m = R.mesh(r)
    if r.kind == R.MOTORWAY:
        return m
    length = r.line().length
    rows = np.unique(m["uv"][:, 1])
    offsets = m["uv"][:len(m["uv"]) // len(rows), 0]
    # Two steel nosings either side of a slightly recessed flexible seal.
    joint = np.array([0.11, 0.145, 0.16, 0.19, 0.205, 0.24])
    s = np.unique(np.r_[rows, joint, length - joint[::-1]]) if length > 1 else rows
    n, cols = len(s), len(offsets)
    o = np.tile(offsets, (n, 1))
    z = r.section(s[:, None], o) + R.LIFT
    half = np.full(n, r.half)
    for i, (street, k) in ends.items():
        d = np.abs(s - length * i)
        w = ease(d, length)
        h = street.half
        side = np.abs(offsets) > r.half
        other = offsets * (h / r.half)
        if side.any():
            other[side] = np.sign(offsets[side]) * (h + np.minimum(np.abs(offsets[side]) - r.half, street.edge - h))
            other[[0, -1]] = [-street.edge, street.edge]
        o += w[:, None] * (other - offsets)
        half += w * (h - r.half)
        # Read the finished cross section. A road may run in the opposite direction.
        station = k * street.line().length
        size = street.line().length
        stations = np.linspace(0, size, int(np.ceil(size / R.MESH_STEP)) + 1)
        loc = np.repeat([station, stations[-2 if k else 1]], cols)
        p = street.place(loc, np.tile(other if k != i else -other, 2))
        h0, h1 = t.height_fine(*p.T).reshape(2, cols) + R.LIFT + 0.001 * street.tier
        z += w[:, None] * (h0 - z[-i])
        # Each kerb and walk can have its own longitudinal grade on a bend.
        ds = np.linalg.norm(p[:cols] - p[cols:], axis=1)
        slope = (h0 - h1) / np.maximum(ds, 1e-6)
        fade = np.clip((1 - d) / .7, 0, 1)
        first = d <= 1
        pos = r.place(np.repeat(s[first], cols), o[first].ravel()).reshape(-1, cols, 2)
        run = np.linalg.norm(pos - pos[-i], axis=2)
        z[first] += fade[first, None] * (h0 + run * slope - z[first])
    st = np.repeat(s, cols)
    co = np.column_stack([r.place(st, o.ravel()), z.ravel()])
    v = phase(ends, s, length, r.cycle)
    uv = np.column_stack([(o * (r.half / half[:, None])).ravel(), np.repeat(v, cols)])
    a = (np.arange(n - 1)[:, None] * cols + np.arange(cols - 1)).ravel()
    faces = np.column_stack([a, a + 1, a + cols + 1, a + cols])
    mat = np.tile(m["mat"][:cols - 1], n - 1)
    if length > 1:
        d = np.minimum(s, length - s)
        mid = np.repeat((d[1:] + d[:-1]) / 2, cols - 1)
        on = (mat == R.MAT_ASPHALT) & (mid > joint[0]) & (mid < joint[-1])
        mat[on] = np.where((mid[on] > joint[1]) & (mid[on] < joint[-2]), rubber, steel)
        co[:, 2] -= np.repeat(0.004 * ((d > 0.155) & (d < 0.195)), cols)
    keep = (np.abs(o[1:, 1:] - o[1:, :-1]) + np.abs(o[:-1, 1:] - o[:-1, :-1])).ravel() > 1e-8
    return dict(co=co, uv=uv, faces=faces[keep], mat=mat[keep], mark=np.ones(len(co)), wear=np.ones(len(co)))


def verge(t, works, wet):
    """A narrow, worn gravel shoulder where a paved yard actually touches grass.
    Modify the original paint only, under all stamps. No second ground or grass through concrete.
    """
    if works is None or not works.any():
        return
    from . import terrain as T

    grass, gravel, _, asphalt, concrete = range(5)
    hard = works & (t.paint[asphalt] + t.paint[concrete] > 0.48)
    near = np.zeros_like(hard)
    near[1:] |= hard[:-1]
    near[:-1] |= hard[1:]
    near[:, 1:] |= hard[:, :-1]
    near[:, :-1] |= hard[:, 1:]
    j, i = np.nonzero(near & ~hard & ~wet & (t.paint[grass] > 0.4))
    if len(i):
        amount = t.paint[grass, j, i] * min(0.65, 0.55 / t.step)
        t.paint[grass, j, i] -= amount
        t.paint[gravel, j, i] += amount
        # Only tiles touched by the verge, even for a sparse port covering a large square.
        tx, ty = t.tiles[:2]
        tiles = {(tx + x, ty + y) for a in (i, i - 1) for b in (j, j - 1)
                 for x, y in zip(a // T.TILE, b // T.TILE)}
        t._work_out(sorted(tiles & set(t.tile_ids())))


def rail_ends(t, r, line, ends, sign, setback):
    """Continue along the approach, flaring away and dropping the terminal into the verge."""
    from . import roads as R

    x0, y0, x1, y1 = t.rect
    for i, (road, k) in ends.items():
        length = road.line().length
        d = np.array([0.6, 1.6, 2.6, 3.2, 3.6])
        if length < d[-1] + 1:
            continue
        s = k * length + (1 - 2 * k) * d
        offsets = (road.edge + setback + 0.35 * (d / d[-1]) ** 2) * sign * (1 if i != k else -1)
        p = road.place(s, offsets)
        x, y = p.T
        if x.min() < x0 + .2 or x.max() > x1 - .2 or y.min() < y0 + .2 or y.max() > y1 - .2:
            continue
        if any(other is not road and other.locate(x, y, far=other.edge + .3)[3].any() for other in R.roads(t)):
            continue
        h = t.height(x, y)
        if np.max(abs(h - road.z_centre(s))) > 0.6:
            continue
        extension = np.column_stack([p, h + np.array([0.09, 0, -0.18, -0.63, -1.18])])
        line = np.vstack([line, extension]) if i else np.vstack([extension[::-1], line])
    return line


def abutment(mesh, t, bridge, end, half, steel, stone):
    """Recessed bearing seat, splayed wings and a drain at the toe. Stay inside the checked footprint."""
    from . import road_decks as D

    r = bridge.road()
    length = r.line().length
    way = 1 - 2 * end
    room = min(length * 0.32, 3.4)
    if bridge.free:
        room = min(room, min(abs(s - end * length) for s, _z in bridge.free) - 0.2)
    if room < 0.3:
        return

    def points(a, b, left, right, flare=0.0):
        s = end * length + way * np.array([a, a, b, b])
        return r.place(s, [left, right, right + flare, left + flare])

    stop = min(0.85, room * .45)
    cap = float(bridge.underside(np.array([length * end]))[0]) + 0.08
    seat = points(.01, stop, -half + .12, half - .12)
    foot = min(float(t.height(*seat.T).min()) - .55, cap - .7)
    D._block(mesh, seat, foot, [cap] * 4)
    for sign in (-1, 1):
        if bridge.carries == "road" and room > 1:
            # Wrap the exposed cheek of the embankment up to the edge beam.
            a = sign * (half - .14)
            cheek = points(.005, room, a - .16, a + .16)
            base = t.height(*cheek.T)
            head = float(r.section(np.array([length * end]), np.array([sign * r.edge]))[0]) - .07
            tail = min(head - .12, float(base[2:].mean()) + .24)
            D._block(mesh, cheek, min(foot, float(base.min()) - .35), [head, head, tail, tail])
        a = sign * (half - 0.65)
        q = points(stop - .03, room, a - .16, a + .16, sign * .16)
        g = t.height(*q.T)
        low = min(float(g.min()) - .45, foot)
        toe = min(cap - .12, max(low + .28, float(g[2:].mean()) + .18))
        D._block(mesh, q, low, [cap - .03] * 2 + [toe] * 2)
    # Pitch the face between the wings at 1 in 2. Stop before any road, water or path.
    if room > stop + .4 and half > 1.05:
        start = min(cap - .14, float(t.height(*seat[2:].T).max()) + .2)
        q = points(stop - .01, room, -half + .8, half - .8)
        g = t.height(*q.T)
        toe = max(start - (room - stop) / 2, min(start - .02, float(g[2:].mean()) + .04))
        if start > float(g.min()):
            block(mesh, q, min(toe, float(g.min())) - .28, [start, start, toe, toe], stone)
            drain = points(room - .16, room, -half + .92, half - .92)
            block(mesh, drain, toe - .12, [toe + .09] * 2 + [toe + .015] * 2, steel)


def block(mesh, corners, lo, tops, material):
    from . import road_decks as D

    first = len(mesh.QM)
    D._block(mesh, corners, lo, tops)
    for k in range(first, len(mesh.QM)):
        mesh.QM[k] = np.full(len(mesh.QM[k]), material, np.int64)


def tunnel_floor(t, mouth, depth):
    """Continue the finished ribbon into the opening, including walks and kerb faces."""
    from . import roads as R

    r = mouth.road()
    end = approaches(t, r).get(1)
    if not end or end[0].surface != "ribbon" or end[0].kind == R.MOTORWAY:
        return None
    road, k = end
    length = road.line().length
    # Use the actual last row, including any stamps and the street's tier.
    m = R.mesh(road, R.roads(t), t)
    row = np.flatnonzero(abs(m["uv"][:, 1] - k * length) < 1e-6)
    if len(row) < 2:
        return None
    row = row[np.argsort(m["uv"][row, 0])]
    start = m["co"][row].copy()
    start[:, 2] += road.tier * .001
    v = road.line().t[-k] * (1 if k else -1)
    at = np.array([0., .45, depth])
    prev = np.flatnonzero(abs(m["uv"][:, 1] - (k * length + (1 - 2 * k) * length / np.ceil(length / R.MESH_STEP))) < 1e-6)
    tangent = np.full(len(row), inward(road, k))
    if len(prev) == len(row):
        prev = prev[np.argsort(m["uv"][prev, 0])]
        diff = m["co"][row] - m["co"][prev]
        tangent = diff[:, 2] / np.maximum(np.linalg.norm(diff[:, :2], axis=1), 1e-6)
    co = start[None] + np.outer(at, [*v, inward(road, k)])[:, None]
    co[1, :, 2] = start[:, 2] + tangent * at[1]
    uv = m["uv"][row][None] + np.outer(at, [0, 1 if k else -1])[:, None]
    n = len(row)
    a = (np.arange(2)[:, None] * n + np.arange(n - 1)).ravel()
    f = np.column_stack([a, a + 1, a + n + 1, a + n])
    u = np.abs(uv[0, :, 0])
    mid = (u[:-1] + u[1:]) / 2
    mats = np.where(mid <= road.half, R.MAT_ASPHALT, np.where(mid <= road.half + R.KERB_W, R.MAT_KERB, R.MAT_WALK))
    return dict(co=co.reshape(-1, 3), uv=uv.reshape(-1, 2), faces=f if k else f[:, ::-1],
                mat=np.tile(mats, 2), mark=np.tile(m["mark"][row], 3), wear=np.ones(3 * n))


def neighbours(t, wall):
    """Height of the quay that continues on each side, if there is one."""
    from . import area_pieces as A

    return tuple(next((w.top for w in t.stamps if isinstance(w, A.Quay) and w is not wall
                       and w.water == wall.water and np.linalg.norm(np.subtract(w.points[k - 1], wall.points[-k])) < .05),
                      None) if meets else None for k, meets in enumerate(wall.meets))


def dependencies(t, st):
    """Neighbouring settings used for drawing. Keep these out of the saved stamps."""
    from . import area_pieces as A
    from . import extra_pieces as X

    if isinstance(st, A.Quay):
        return list(landings(t, st)), neighbours(t, st)
    if isinstance(st, X.Bridge) and st.carries == "jetty":
        return [w.to_data() for w in t.stamps if isinstance(w, A.Quay)
                and any(w._where(*p)[0] < .05 for p in (st.points[0], st.points[-1]))]
    if isinstance(st, X.TunnelMouth) or (isinstance(st, X.Bridge) and st.carries == "road"):
        return {i: (r.to_data(), k) for i, (r, k) in approaches(t, st.road()).items()}


def landings(t, quay):
    """Clear the coping where the planks actually reach it, including a skew landing."""
    for b in t.stamps:
        if getattr(b, "carries", None) != "jetty":
            continue
        for k in (0, 1):
            p = b.points[-k]
            d, s, _w, _e, _l = quay._where(*p)
            if d < .05 and abs(quay.top - b.levels[-k]) < .05:
                r = b.road()
                w = r.edge + b.side + .13
                corners = r.place(np.full(2, r.line().length * k), [-w, w])
                _, _, offset, _, _ = quay._where(*corners.T)
                cos = max(.25, np.sqrt(max(0., 1 - ((offset[1] - offset[0]) / (2 * w)) ** 2)))
                yield float(s), w / cos + .18


def dock(t, bridge, rings):
    """Mitre the planks to a quay. At a bank read the height and slope under each edge of the landing."""
    from . import area_pieces as A

    for k in (0, 1):
        row, behind = rings[-k], rings[-2 if k else 1]
        v = bridge.road().line().t[-k] * (1 if k else -1)
        for wall in t.stamps if bridge.carries == "jetty" else ():
            if not isinstance(wall, A.Quay) or abs(wall.top - bridge.levels[-k]) > .05:
                continue
            p = np.array(bridge.points[-k])
            if wall._where(*p)[0] > .05:
                continue
            w = wall._where(*row[:, :2].T)[2]
            slope = wall._where(*(row[:, :2] + v * .01).T)[2] - w
            if (slope < -.0025).all():
                delta = -.01 * (w + .03) / slope
                # Taper the mitre over several planks for a skew approach.
                reach = min(bridge.road().line().length / 2, max(1., 2 * np.max(abs(delta))))
                if abs(delta).max() < reach:
                    d = np.linalg.norm(rings[:, 0, :2] - row[0, :2], axis=1)
                    rings[:, :, :2] += (np.maximum(1 - d / reach, 0)[:, None] * delta)[:, :, None] * v
            row[:, 2] += wall.top - row[0, 2]
            behind[:, 2] += wall.top - behind[0, 2]
            break
        else:
            # Leave a free end over open water alone. A path can have a small crossfall.
            ground = t.height(*row[:, :2].T)
            if np.max(abs(ground - row[0, 2])) > .30:
                continue
            run = np.linalg.norm(behind[:, :2] - row[:, :2], axis=1)
            slope = (ground - t.height(*(row[:, :2] + v * .25).T)) / .25
            row[:, 2] += ground - row[0, 2]
            if np.max(abs(slope)) <= .16:
                behind[:, 2] += ground + slope * run - behind[0, 2]
