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
    line = L.Line(*ln.start, ln.pieces())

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
        while j + 1 < n and sign[j + 1] == sign[i] and abs(line.k1[j]) > 1e-12:
            j += 1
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
        q = old.at(min(max(float(m), 0.0), old.length))[0]
        return float(line.locate(q[0], q[1])[0])

    moves = [replace(p, m=moved(p.m)) for p in net.points if p.on == tid and p.m is not None]
    if t.heights and "heights" not in changes:
        rows = {round(moved(m), 6): z for m, z in t.heights}
        out = out.put(replace(new, heights=tuple(sorted(rows.items()))))
    return out.put(*moves)


def fit_heights(net, ground, only=(), near: float = GROUND_NEAR):
    """The tracks (``only`` these ids, else all that are not beside another one) laid over the ground: ``ground(x, y)`` ->
    heights. As few changes of slope as keep it within ``near`` metres of the smoothed ground where its steepest slope
    allows; the rails lie above the ground by their bed. The heights are choices from then on (``follow`` on)."""
    w = _worked(net)
    net, out = w.net, []
    for t in net.tracks:
        if (only and t.id not in only) or t.beside:
            continue
        lt = w.tracks[t.id]
        if only and not t.follow and t.heights and t.id not in only:
            continue
        n = max(2, math.ceil(lt.length / GROUND_STEP) + 1)
        s = np.linspace(0.0, lt.length, n)
        p = lt.line.at(s)[0]
        z = np.asarray(ground(p[:, 0], p[:, 1]), float) + lift(lt)
        out.append(replace(t, heights=smooth_heights(s, z, lt.use.slope, near), follow=True))
    return net.put(*out)


def lift(t: N.Laid) -> float:
    """How far the rails' top lies over the ground a track is laid on."""
    if t.type.bed == "street":
        return 0.0
    if t.type.bed == "slab":
        return t.rail.height + 0.30
    return t.rail.height + 0.01 + t.sleeper.high + t.type.ballast


def smooth_heights(s, z, slope: float, near: float) -> tuple:
    """((metre, height), …): a height line with few corners, nowhere steeper than ``slope``, that stays within ``near`` of
    ``z`` where that slope allows it."""
    s, z = np.asarray(s, float), np.asarray(z, float)
    if len(s) < 3 or s[-1] - s[0] < 1.0:
        g = min(max((z[-1] - z[0]) / max(s[-1] - s[0], 1e-9), -slope), slope)
        m = 0.5 * (z[0] + z[-1])
        h = 0.5 * g * (s[-1] - s[0])
        return ((float(s[0]), float(m - h)), (float(s[-1]), float(m + h)))
    # nowhere steeper: the mean of the lowest line above and the highest line below that keep the slope
    step = slope * np.diff(s)
    up, low = z.tolist(), z.tolist()
    for i in range(1, len(s)):
        up[i] = max(up[i], up[i - 1] - step[i - 1])
        low[i] = min(low[i], low[i - 1] + step[i - 1])
    for i in range(len(s) - 2, -1, -1):
        up[i] = max(up[i], up[i + 1] - step[i])
        low[i] = min(low[i], low[i + 1] + step[i])
    y = 0.5 * (np.array(up) + np.array(low))
    keep = [0, len(s) - 1]                                 # as few corners as stay near (the farthest place first)
    while True:
        k = sorted(keep)
        d = np.abs(np.interp(s, s[k], y[k]) - y)
        i = int(d.argmax())
        if d[i] <= near or i in keep:
            break
        keep.append(i)
    k = sorted(keep)
    return tuple((float(s[i]), float(y[i])) for i in k)
