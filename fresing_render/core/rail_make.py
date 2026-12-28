"""Railway tracks made and changed in one go (task 0904a; note ``tasks/0904/RAIL-API.md``). No Blender.

Every function takes a ``rail_net.Net`` and gives a new one with ordinary tracks and turnouts in it, that can be
changed one by one afterwards: ``branch`` (a track off another one), ``crossover``, ``scissors``, ``passing`` (a loop beside
a track), ``yard`` (a ladder of tracks), ``edit`` (a track's settings changed, what lies on it stays where it was) and
``fit_heights`` (a track laid over the ground)."""

from __future__ import annotations

import math
from dataclasses import fields, replace

import numpy as np

from . import rail_line as L
from . import rail_net as N
from . import rail_points as RP
from . import rail_types as RT
from .rail_line import RailError

GROUND_STEP = 5.0           # m between the places the ground is asked at
LEVEL_WITH = 6.0            # m: a track this near to one that has its heights gets the same ones …
LEVEL_NEAR = 0.03           # … to so many metres
GROUND_NEAR = 0.75          # m the track's height may leave the smoothed ground before it gets another change of slope


def _worked(net) -> N.Worked:
    return net if isinstance(net, N.Worked) else N.work(net)


def _angle(net, tid) -> tuple:
    w = _worked(net)
    return w, w.tracks[tid].line


def branch(net, on: str, m: float, points, row: str = "", way: int = 0, use: str = "", **settings):
    """A track that leaves ``on`` at metre ``m`` by a turnout and runs through ``points``. The side comes from where the
    first point lies, ``way`` 0 too; ``row`` "" = the usual turnout for its use. -> (net, turnout id, track id)."""
    w, ln = _angle(net, on)
    net = w.net
    t = net.track(on)
    use = use or t.use
    m = N._num(m, "The metre of a turnout")
    if not len(points):
        raise RailError("A branch needs a point to run to")
    points = [[N._num(v, "A point") for v in q] for q in points]
    if any(len(q) != 2 for q in points):
        raise RailError("A point needs x and y")
    p, d, _k = ln.at(m)
    v = np.asarray(points[0], float) - p
    way = way or (1 if float(v @ d) >= 0 else -1)
    left = (d[0] * v[1] - d[1] * v[0]) * way > 0
    pid = net.free_id("w")
    net = net.put(N.Points(pid, row or RT.usual_points(use, net.country), on, float(m), way, "left" if left else "right"))
    tid = net.free_id("t")
    pts = tuple(tuple(map(float, q)) for q in points)
    return net.put(N.Track(tid, pts, use=use, type=t.type if use == t.use else "", start=pid, **settings)), pid, tid


def _other(w: N.Worked, a: str, b: str, m: float) -> tuple:
    """Track ``b`` seen from metre ``m`` of ``a``: (its metre there, how far to the left, whether it runs the same way)."""
    if a == b:
        raise RailError("This needs two different tracks")
    la, lb = w.tracks[a].line, w.tracks[b].line
    p, t, _k = la.at(m)
    s, o, past = lb.locate(p[0], p[1])
    if float(past) > 0.01:
        raise RailError(f"'{w.name(b)}' does not lie beside '{w.name(a)}' there")
    _q, u, _k = lb.at(float(s))
    same = float(t @ u) > 0
    return float(s), (-float(o) if same else float(o)), 1 if same else -1


def crossover(net, a: str, b: str, m: float, way: int = 1, row: str = "", **settings):
    """From track ``a`` to track ``b`` beside it: a turnout at metre ``m`` of ``a`` (``way`` 1 = leaves it towards higher
    metres), one on ``b`` where the straight link between them ends. -> (net, turnout on a, turnout on b, link)."""
    w = _worked(net)
    net = w.net
    ta = net.track(a)
    row = row or RT.usual_points(ta.use, net.country)
    R = RT.need(RT.POINTS, row, "turnout")
    s0, o0, same = _other(w, a, b, m)
    hand = 1 if o0 * way > 0 else -1
    alpha = RP.angle(R)
    t, _long, _rest = RP.sizes(R, w.tracks[a].gauge)
    sn, c = L.sc(alpha)
    lb = w.tracks[b].line
    # straight and side by side: both middles lie 1 / sin apart along the link. In a bend the second one is moved until
    # the link leaves the first turnout and arrives at the second without a bend of its own (as nearly as it can)
    la = w.tracks[a].line
    along = 2.0 * t + abs(o0) * c / sn
    pid = net.free_id("w")
    P1 = N.Points(pid, row, a, float(m), way, "left" if hand > 0 else "right")
    rest = abs(o0) / sn - 2.0 * t
    if rest < -1e-6:
        raise RailError(f"There is no room for a crossover here: with this turnout the tracks lie {2.0 * t * sn:.2f} m apart or "
                        f"more, not {abs(o0):.2f}")
    guess = s0 + same * way * along
    if np.abs(la.k(np.linspace(m, m + way * along, 9))).max() > 1e-7 or \
            np.abs(lb.k(np.linspace(s0, guess, 9))).max() > 1e-7:
        q = la.part(m, m + way * along).at(along)[0]
        guess = float(lb.locate(q[0], q[1])[0])
        first = la.part(m, m + way * (2.0 * along + 1.0)).bent(RP.branch_pieces(R, hand, 1.0, w.tracks[a].gauge))
        x, y, h = first.end
        best = None
        for d in np.linspace(-0.35 * along, 0.35 * along, 141):
            g = guess + d
            if not 0.0 <= g <= lb.length:
                continue
            back = lb.part(g, g - same * way * (2.0 * along + 1.0)).bent(RP.branch_pieces(R, hand, 1.0, w.tracks[b].gauge))
            e = np.array(back.end[:2]) - np.array([x, y])
            off = abs(L.wrap(L.direction(*e) - h)) + abs(L.wrap(L.direction(*e) - back.end[2] - math.pi))
            if float(e @ L.unit(h)) > 0.2 and (best is None or off < best[0]):
                best = (off, g)
        if best is None:
            raise RailError("There is no room for a crossover here: the tracks lie too close for this turnout")
        guess = best[1]
    if not 0.0 <= guess <= lb.length:
        raise RailError(f"There is no room for a crossover here: '{w.name(b)}' ends before it")
    net = net.put(P1)
    qid = net.free_id("w")
    # the link comes from the same side of its own way: seen from track b's turnout it leaves to the same hand
    net = net.put(N.Points(qid, row, b, float(guess), -same * way, "left" if hand > 0 else "right"))
    tid = net.free_id("t")
    return net.put(N.Track(tid, use=ta.use, type=ta.type, start=pid, end=qid, **settings)), pid, qid, tid


def scissors(net, a: str, b: str, m: float, row: str = "", **settings):
    """Two crossovers through each other: from ``a`` to ``b`` and from ``b`` to ``a``, with a crossing in the middle.
    -> (net, ids of the four turnouts, the crossing, the two links)."""
    w = _worked(net)
    net1, p1, q1, t1 = crossover(w, a, b, m, 1, row, **settings)
    first, second = net1.point(p1), net1.point(q1)
    w1 = N.work(net1)
    pa = w1.tracks[b].line.at(second.m)[0]
    back = float(w1.tracks[a].line.locate(pa[0], pa[1])[0])             # beside the far turnout, on a
    net2, p2, q2, t2 = crossover(w1, a, b, back, -1, row, **settings)
    pid = net2.free_id("x")
    lines = N.work(net2)
    hit = L.cross(lines.tracks[t1].line, lines.tracks[t2].line)
    if not hit:
        raise RailError("The two crossovers do not meet: the tracks lie too close for this turnout")
    net2 = net2.put(N.Points(pid, "diamond", t1, hit[0][0], other=t2))
    return net2, (first.id, second.id, p2, q2), pid, (t1, t2)


def passing(net, on: str, m0: float, m1: float, side: str = "left", apart: float = 0.0, row: str = "", use: str = "",
            **settings):
    """A loop beside track ``on`` from metre ``m0`` to ``m1``: a turnout at either end and a track ``apart`` metres beside
    it. -> (net, turnout, turnout, track)."""
    w = _worked(net)
    net, t = w.net, w.net.track(on)
    use = use or t.use
    row = row or RT.usual_points(use, net.country)
    hand = 1 if side == "left" else -1
    o = hand * (apart or RT.need(RT.USES, use, "use").apart)
    ln = w.tracks[on].line
    m0, m1 = sorted((float(m0), float(m1)))
    R = RT.need(RT.POINTS, row, "turnout")
    s, c = L.sc(RP.angle(R))
    t0, _long, _r = RP.sizes(R, w.tracks[on].gauge)
    out = abs(o) * c / s + t0                              # where the loop's middle line has reached its distance
    if m1 - m0 < 2.0 * out + 10.0:
        raise RailError(f"A loop needs {2.0 * out + 10.0:.0f} m here")
    pid = net.free_id("w")
    net = net.put(N.Points(pid, row, on, m0, 1, side))
    qid = net.free_id("w")
    net = net.put(N.Points(qid, row, on, m1, -1, "right" if side == "left" else "left"))
    rule = N.rule_for(RT.USES[use], RT.USES[use].speed)
    line = ln

    def onto(m, way, side_):
        """From the turnout at ``m`` onto the parallel: (its corners, radii, transitions, the metre of ``on`` beside which
        it gets there)."""
        far = line.part(m, m + way * (_long + 10.0)).bent(RP.branch_pieces(R, side_, 1.0, w.tracks[on].gauge)).end
        best = None
        for f in (1.0, 1.05, 1.1, 1.2, 1.3, 1.4, 1.6, 1.8, 2.0, 2.4, 2.8):
            q = m + way * (out + t0) * f
            if not m0 < q < m1:
                break
            x = line.side(q, o)
            e = (x[0], x[1], float(line.heading(q)) + (0.0 if way > 0 else math.pi))
            try:
                got = L.connect(far, e, lambda turn, room, r: (R.r, 0.0, 0.0) if L.tangents(turn, R.r, 0, 0)[0] <= room
                                else rule(turn, room, r))
            except RailError:
                continue
            low = min((v.r for v in got.bends), default=1e9)
            if best is None or low > best[0] + 1e-6:
                best = (low, got, q)
            if low >= R.r * (1 - 1e-6):
                break
        if best is None:
            raise RailError("There is no room for a loop here")
        got = best[1]
        return ([got.corners[v.corner] for v in got.bends], [v.r for v in got.bends], [(v.into, v.out) for v in got.bends],
                best[2])

    p1, r1, t1, a = onto(m0, 1, hand)
    p2, r2, t2, b = onto(m1, -1, -hand)
    if b - a < 5.0:
        raise RailError("There is no room for a loop here")
    pm, rm, tm = _corners_of(line.part(a, b).beside(o))
    tid = net.free_id("t")
    return net.put(N.Track(tid, (*p1, *pm, *p2[::-1]), (*r1, *rm, *r2[::-1]), (*t1, *tm, *(v[::-1] for v in t2[::-1])),
                           use=use, type=t.type if use == t.use else "", start=pid, end=qid, **settings)), pid, qid, tid


def _corners_of(line: L.Line):
    """(corners, radii, transitions) of the bends that give ``line`` again between its ends (a bend that turns far is cut
    in two or more that touch)."""
    s, P, R, T = line.s, [], [], []
    k = np.maximum(np.abs(line.k0), np.abs(line.k1))
    sign = np.sign(line.k0 + line.k1)
    i, n = 0, len(line.L)
    while i < n:
        if k[i] == 0.0:
            i += 1
            continue
        j = i
        while j + 1 < n and sign[j + 1] == sign[i] and abs(line.k1[j]) > 1e-6 and \
                abs(line.k0[j + 1] - line.k1[j]) < 1e-6:    # (straight for a moment, another radius at once: the next bend;
            j += 1                                         # beside a transition ``beside`` is right to some 1e-8 only)
        flat = [q for q in range(i, j + 1) if line.k0[q] == line.k1[q]]           # the arc (a bend here has one)
        top = float(k[flat].max() if flat else k[i:j + 1].max())
        a0, b0 = (float(s[flat[0]]), float(s[flat[-1] + 1])) if flat else (0.5 * float(s[i] + s[j + 1]),) * 2
        cuts = max(1, math.ceil(abs(float(line.heading(s[j + 1]) - line.heading(s[i]))) / 1.6))
        cut = [float(s[i]), *(a0 + (b0 - a0) * q / cuts for q in range(1, cuts)), float(s[j + 1])]
        for q, (u, v) in enumerate(zip(cut, cut[1:])):
            (p, d, _k), (e, g, _k2) = line.at(u), line.at(v)
            w = e - p
            den = d[0] * g[1] - d[1] * g[0]
            if abs(den) < 1e-9:
                continue
            f = (w[0] * g[1] - w[1] * g[0]) / den
            P.append((float(p[0] + f * d[0]), float(p[1] + f * d[1])))
            R.append(1.0 / top)
            T.append((a0 - float(s[i]) if q == 0 else 0.0, float(s[j + 1]) - b0 if q == cuts - 1 else 0.0))
        i = j + 1
    return P, R, T


def yard(net, on: str, m: float, tracks: int, length: float, side: str = "left", way: int = 1, apart: float = 0.0,
         row: str = "", use: str = "yard", both: bool = False, buffers: bool = True, **settings):
    """A yard of ``tracks`` tracks beside ``on``: a turnout at metre ``m``, a ladder of turnouts and ``length`` metres of
    straight on the shortest of them. ``both``: a second ladder brings them back to ``on``; else each ends at a buffer.
    -> (net, ids of the tracks from the inner to the outer one, ids of the turnouts)."""
    if isinstance(tracks, bool) or not isinstance(tracks, (int, np.integer)) or not 1 <= tracks <= 200:
        raise RailError("A yard has 1 to 200 tracks")
    if not length > 0:
        raise RailError("A yard's tracks need a length")
    w = _worked(net)
    net = w.net
    U = RT.need(RT.USES, use, "use")
    row = row or RT.usual_points(use, net.country)
    R = RT.need(RT.POINTS, row, "turnout")
    apart = float(apart or U.apart)
    ln = w.tracks[on].line
    hand = 1 if side == "left" else -1
    p, _t, _k = ln.at(m)
    h = float(ln.heading(m)) + (0.0 if way > 0 else math.pi)
    d, n = L.unit(h), L.unit(h + 0.5 * math.pi) * hand
    alpha = RP.angle(R)
    s, c = L.sc(alpha)
    t0, long, _r = RP.sizes(R, w.tracks[on].gauge)
    pitch = apart / s                                      # along the ladder from one turnout to the next
    if pitch < long - 1e-9:
        raise RailError(f"The tracks of a yard with this turnout lie at least {long * s:.2f} m apart")
    first = p + t0 * d                                     # where the ladder's middle line meets the track's
    up = c * d + s * n
    kind = dict(use=use, type=settings.pop("type", ""), **settings)
    seen = "left" if side == "left" else "right"
    back = "right" if side == "left" else "left"
    ids, turnouts = [], []

    def put(thing):
        nonlocal net
        net = net.put(thing)
        return thing.id

    lead = put(N.Points(net.free_id("w"), row, on, float(m), way, seen))
    turnouts.append(lead)
    corner = [first + (k + 1) * pitch * up for k in range(tracks)]      # where track k bends off the ladder
    far = max(float((q - first) @ d) for q in corner) + t0 + length     # the end of the straights, along the track
    tops = [q + (far - float((q - first) @ d)) * d for q in corner]
    if both:
        # the same ladder the other way round, so far on that its innermost track has its straight too
        end = float((corner[-1] - first) @ d) + 2 * t0 + length + float((corner[-1] - first) @ d)
        e = first + end * d
        m2 = float(ln.locate(e[0], e[1])[0]) + way * t0
        o = float(ln.locate(e[0], e[1])[1])
        if abs(o) > 0.001 or not 0 <= m2 <= ln.length:
            raise RailError(f"A yard with two ladders needs {end + 2 * t0:.0f} m of straight track beside it")
    outer = net.free_id("t")
    # the ladder is the outermost track: it bends back into the yard at its end
    pts = [corner[-1]]
    if both:
        lead2 = put(N.Points(net.free_id("w"), row, on, m2, -way, back))
        turnouts.append(lead2)
        up2 = -c * d + s * n
        corner2 = [e + (k + 1) * pitch * up2 for k in range(tracks)]
        pts.append(corner2[-1])
        put(N.Track(outer, tuple(tuple(map(float, q)) for q in pts), (R.r, R.r), start=lead, end=lead2, **kind))
    else:
        pts.append(tops[-1])
        put(N.Track(outer, tuple(tuple(map(float, q)) for q in pts), (R.r,), start=lead, **kind))
    whole = N.work(replace(net, tracks=tuple(t for t in net.tracks if t.id in (on, outer)) if not w.net.track(on).start
                           and not w.net.track(on).end and not w.net.track(on).beside else net.tracks,
                           points=tuple(q for q in net.points if q.id in turnouts) if not w.net.track(on).start
                           and not w.net.track(on).end and not w.net.track(on).beside else net.points)).tracks[outer].line
    for k in range(tracks - 1):
        a = corner[k] - t0 * up
        q = put(N.Points(net.free_id("w"), row, outer, float(whole.locate(a[0], a[1])[0]), 1, back))
        turnouts.append(q)
        tid = net.free_id("t")
        if both:
            b = corner2[k] - t0 * up2
            q2 = put(N.Points(net.free_id("w"), row, outer, float(whole.locate(b[0], b[1])[0]), -1, seen))
            turnouts.append(q2)
            ids.append(put(N.Track(tid, start=q, end=q2, **kind)))
        else:
            ids.append(put(N.Track(tid, (tuple(map(float, tops[k])),), start=q, **kind)))
    ids.append(outer)
    if buffers and not both:
        for i in ids:
            put(N.Points(net.free_id("b"), "buffer", i))
    return net, tuple(ids), tuple(turnouts)


# --------------------------------------------------------------------------------------------------------------------
# changes
# --------------------------------------------------------------------------------------------------------------------

def edit(net, tid: str, **changes):
    """Track ``tid`` with these settings changed; the turnouts on it and its heights stay where they lay in the world (as
    near as the new line passes)."""
    w = _worked(net)
    net = w.net
    t = net.track(tid)
    known = {f.name for f in fields(N.Track)} - {"id"}
    for k in changes:
        if k not in known:
            raise RailError(f"A track has no setting '{k}'")
    new = replace(t, **changes)
    out = net.put(new)
    if not {"points", "radii", "transitions", "start", "end", "closed", "beside", "use", "speed"} & set(changes):
        return out
    try:
        line = N.work(out).tracks[tid].line
    except RailError:
        N.check(out)
        raise
    old = w.tracks[tid].line

    def moved(m):
        q = old.at(old.on(float(m)))[0]
        return float(line.locate(q[0], q[1])[0])

    moves = [replace(p, m=moved(p.m)) for p in net.points if p.on == tid and p.m is not None]
    if t.heights and "heights" not in changes:
        rows = []
        for m, z in sorted((round(moved(m), 6), z) for m, z in t.heights):
            if not rows or m - rows[-1][0] > 0.01:         # (where the track became shorter two may meet)
                rows.append((m, z))
        out = out.put(replace(new, heights=tuple(rows)))
    return out.put(*moves)


def fit_heights(net, ground, only=(), near: float = GROUND_NEAR, change=None):
    """The tracks (``only`` these ids, else all that are not beside another one) laid over the ground: ``ground(x, y)`` ->
    heights. As few changes of slope as keep it within ``near`` metres of the smoothed ground where its steepest slope
    and its rounding allow; a branch begins with the height and slope of the track it leaves. The rails lie above the
    ground by their bed. The heights are choices from then on (``follow`` on). ``change(track, metres, places, heights,
    near)`` -> (heights, near[, steepest slope]): what else they have to do with (bridges and tunnels:
    ``core/real_rail_heights.py``)."""
    net = net.net if isinstance(net, N.Worked) else net
    ids = {t.id for t in net.tracks if not t.beside and (not only or t.id in only)}

    w, laid = N.work(net), []

    def fit(lt, free):
        if "/" in lt.id:
            return None
        beside = [q for q in laid if _boxes_meet(boxes[lt.id], boxes[q.id])]
        laid.append(lt)
        if lt.id not in ids:
            return None
        out = []
        for a, b, first, last in free:
            n = max(2, math.ceil((b - a) / GROUND_STEP) + 1)
            s = np.linspace(a, b, n)
            p = lt.line.at(s)[0]
            z = np.asarray(ground(p[:, 0], p[:, 1]), float) + lift(lt)
            close = np.full(n, float(near))
            seeds = []
            for q in beside:                               # right beside a track that has its heights: as high as that one
                m, o, past = q.line.locate_near(p[:, 0], p[:, 1], LEVEL_WITH)
                k = (np.abs(o) < LEVEL_WITH) & (past <= 0.0) & (close == near)
                z[k], close[k] = q.height(m[k])[0], LEVEL_NEAR
                if k.any() and q.track.heights:            # (with its changes of slope beside its own)
                    hm = np.array([v[0] for v in q.track.heights])
                    at = q.line.at(hm)[0]
                    u, o, past = lt.line.locate_near(at[:, 0], at[:, 1], LEVEL_WITH)
                    if lt.closed:
                        u = a + np.mod(u - a, lt.length)
                    ok = (np.abs(o) < LEVEL_WITH) & (past <= 0.0) & (u > a) & (u < b)
                    ok &= np.interp(u, s, k) > 0.99
                    seeds += [(float(x), float(v[1])) for x, v, y in zip(u, q.track.heights, ok) if y]
            slope = lt.use.slope
            if change is not None:
                z, close, *own = change(lt, s, p, z, close)
                if own:                                    # its own heights: the track beside it has no say in them
                    slope = own[0]
                    seeds = [q for q in seeds if abs(q[1] - np.interp(q[0], s, z)) <= np.interp(q[0], s, close)]
            if lt.closed and first is None:                # a ring by itself: level where it begins
                y = _slow(np.concatenate([s[:-1] - lt.length, s, s[1:] + lt.length]),
                          np.concatenate([z[:-1], z, z[1:]]), slope)
                first = last = (float(y[n - 1]), 0.0)
            out += smooth_heights(s, z, slope, close, lt.use.r_height, first, last, seeds)
        return out
    boxes = {i: t.line.box(0.5 * LEVEL_WITH) for i, t in w.tracks.items()}
    got = w.heights_by(fit)
    return net.put(*(replace(net.track(i), heights=h, follow=True) for i, h in got.items()))


def _boxes_meet(a, b) -> bool:
    return a[0] <= b[2] and b[0] <= a[2] and a[1] <= b[3] and b[1] <= a[3]


def lift(t: N.Laid) -> float:
    """How far the rails' top lies over the ground a track is laid on."""
    if t.type.bed == "street":
        return 0.0
    if t.type.bed == "slab":
        return t.rail.height + 0.30
    return t.rail.height + 0.01 + t.sleeper.high + t.type.ballast


def _slow(s, z, slope: float):
    """``z`` nowhere steeper than ``slope``: the mean of the lowest line above it and the highest line below that keep it."""
    up, low, step = z.tolist(), z.tolist(), (slope * np.diff(s)).tolist()
    for i in range(1, len(s)):
        up[i] = max(up[i], up[i - 1] - step[i - 1])
        low[i] = min(low[i], low[i - 1] + step[i - 1])
    for i in range(len(s) - 2, -1, -1):
        up[i] = max(up[i], up[i + 1] - step[i])
        low[i] = min(low[i], low[i + 1] + step[i])
    return 0.5 * (np.array(up) + np.array(low))


def smooth_heights(s, z, slope: float, near, r: float = 0.0, first=None, last=None,
                   seeds=()) -> tuple:
    """((metre, height), …): a height line with few corners, nowhere steeper than ``slope``, that stays within ``near``
    (a number, or one per ``s``) of ``z`` where that slope allows it and every corner has room to be rounded with radius
    ``r``. ``first`` / ``last``: (height, slope) it must begin / end with (then that end itself is not among the heights). ``seeds``: corners to begin with,
    where they fit."""
    s, z = np.asarray(s, float), np.asarray(z, float)
    a, b = float(s[0]), float(s[-1])
    r = 1.001 * r
    pins = []
    for end, d in ((first, 1.0), (last, -1.0)):            # from a given slope: straight on, so far that it can be rounded
        T = min(0.5 * r * (abs(end[1]) + slope), 0.3 * (b - a)) if end else 0.0
        pins.append((T, end[0] + d * end[1] * T if end else 0.0))
    (T0, z0), (T1, z1) = pins
    if b - a - T0 - T1 < 1.0:
        if first or last:
            return ()
        g = min(max((z[-1] - z[0]) / max(b - a, 1e-9), -slope), slope)
        m, h = 0.5 * (z[0] + z[-1]), 0.5 * g * (b - a)
        return ((a, float(m - h)), (b, float(m + h)))
    k = (s > a + T0 + 1e-3) & (s < b - T1 - 1e-3)
    x = np.concatenate([[a + T0], s[k], [b - T1]])
    y = np.interp(x, s, z)
    near = np.broadcast_to(np.asarray(near, float), s.shape)
    after, before = np.clip(np.searchsorted(s, x), 0, len(s) - 1), np.clip(np.searchsorted(s, x, "right") - 1, 0, None)
    near = np.minimum(near[after], near[before])
    if first:
        y[0] = z0
    if last:
        y[-1] = z1
    y = _slow(x, y, slope)
    if first:
        y = np.clip(y, z0 - slope * (x - x[0]), z0 + slope * (x - x[0]))
    if last:
        y = np.clip(y, z1 - slope * (x[-1] - x), z1 + slope * (x[-1] - x))
    if first:
        y[0] = z0
    # as few corners as stay near: the farthest place first, of those where it and its neighbours can be rounded
    M, Z = [x[0], x[-1]], [y[0], y[-1]]
    if first:
        M, Z = [a, *M], [first[0], *Z]
    if last:
        M, Z = [*M, b], [*Z, last[0]]
    if first or last:                                      # too short to go straight on first: one curve from end to end
        m, h = np.array(M), np.array(Z)
        half = np.full(len(m), 0.5)
        half[0] = half[-1] = 1.0
        turn = np.abs(np.diff(np.diff(h) / np.diff(m)))
        if (0.5 * r * turn > np.minimum(half[:-2] * np.diff(m)[:-1], half[2:] * np.diff(m)[1:]) + 1e-6).any():
            return ()
    fixed = set(M)
    for m, h in sorted(seeds):
        q = int(np.searchsorted(M, m))
        if min(abs(m - v) for v in M) > 1.0:
            M.insert(q, m)
            Z.insert(q, h)

    def fits(m0, z0, m1, z1, m2, z2, w0, w2):              # room at (m1, z1) between its neighbours
        turn = np.abs((z2 - z1) / (m2 - m1) - (z1 - z0) / (m1 - m0))
        return 0.5 * r * turn <= np.minimum(w0 * (m1 - m0), w2 * (m2 - m1)) + 1e-9

    while len(M) > len(fixed):                             # the seeds that do not fit go again, the worst first
        m, h = np.array(M), np.array(Z)
        half = np.full(len(m), 0.5)
        half[0] = half[-1] = 1.0
        g = np.diff(h) / np.diff(m)
        need = 0.5 * r * np.abs(np.diff(g)) / np.minimum(half[:-2] * np.diff(m)[:-1], half[2:] * np.diff(m)[1:])
        need = np.maximum(need, np.maximum(np.abs(g[:-1]), np.abs(g[1:])) / slope)
        if need.max() <= 1.0 + 1e-6:
            break
        i = int(need.argmax()) + 1
        i = next(j for d in range(len(M)) for j in (i - d, i + d) if 0 < j < len(M) - 1 and M[j] not in fixed)
        del M[i], Z[i]
    while len(M) < len(x) + 2:
        m, h = np.array(M), np.array(Z)
        d = np.abs(np.interp(x, m, h) - y)
        c = np.nonzero(d > near)[0]
        c = c[np.abs(x[c, None] - m[None]).min(1) > 1e-3] if len(c) else c
        if not len(c):
            break
        q = np.searchsorted(m, x[c])                       # the corner after it; p the one before
        p, end = q - 1, len(m) - 1
        half = np.full(len(m), 0.5)
        half[0] = half[-1] = 1.0
        xi, yi = x[c], y[c]
        ok = fits(m[p], h[p], xi, yi, m[q], h[q], half[p], half[q])
        pp, qq = np.maximum(p - 1, 0), np.minimum(q + 1, end)
        with np.errstate(all="ignore"):
            ok &= (p == 0) | fits(m[pp], h[pp], m[p], h[p], xi, yi, half[pp], 0.5)
            ok &= (q == end) | fits(xi, yi, m[q], h[q], m[qq], h[qq], 0.5, half[qq])
        if not ok.any():
            break
        i = int(np.where(ok, d[c] / near[c], -1.0).argmax())
        M.insert(int(q[i]), float(xi[i]))
        Z.insert(int(q[i]), float(yi[i]))
    lo, hi = int(bool(first)), len(M) - int(bool(last))
    return tuple((float(u), float(v)) for u, v in zip(M[lo:hi], Z[lo:hi]))
