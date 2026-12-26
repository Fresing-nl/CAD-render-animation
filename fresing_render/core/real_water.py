"""The waters of a real place (task 0863a): outlines and lines of the map -> beds cut into the ground, a level for every
body, ``core/water.py``'s lakes and rivers. No Blender.

A body of water is level: its height is read from the ground inside it, never above its banks. The bed deepens from the
shore by its class's slope; land beside water stands over it. A wide river whose ground falls along it and every line
(stream, canal, ditch) becomes a ``River`` that falls with the ground and never rises.
"""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass, field

import numpy as np

from . import real_shapes as P
from . import real_tables as TB
from . import terrain as T
from . import water as W
from .words import plural, verb

RIVERS_MOST = 120              # rivers with water of their own; the smallest beyond it are cut as dry ditches
SAME_LEVEL = 0.5               # m: touching waters nearer than this are one body
FALLS = 3.0                    # m: a wide river whose ground falls more than this along it is no still water
SMALLEST = 25.0                # m²: smaller waters are left out
DUNE = 4.0                     # m over the sea: measured ground this high is land, whatever the map's coast line says
WEIR = 0.05                    # m: the sill between two bodies at different levels


@dataclass
class Body:
    """One standing water while it is made: ``mask`` over ``win``, ``level`` (m, the ground's own heights)."""
    id: str
    what: str
    things: list
    level: float
    area: float
    row: TB.WaterRow
    sea: bool = False
    level_from: str = ""
    win: tuple = (0, 0, 0, 0)              # its rows and columns (from, to, from, to)


@dataclass
class Waters:
    bodies: list = field(default_factory=list)
    own: np.ndarray = None                 # 0 dry, k = body k-1's
    level: np.ndarray = None               # one per body
    dry: np.ndarray = None                 # the ground with every water filled up to its level (what roads run over)
    rivers: list = field(default_factory=list)      # W.River
    river_things: dict = field(default_factory=dict)
    ditches: int = 0
    ditch_m: float = 0.0
    culverts: list = field(default_factory=list)
    notes: list = field(default_factory=list)
    quay: np.ndarray = None                # piers and quays standing in water
    small: int = 0
    dropped: dict = field(default_factory=dict)            # why -> [count, metres] of the lines left out


@dataclass
class Known:
    """A ground measured down to the sea bed (task 0873b): where the sea stands, which points keep their own height, and
    the sea's level (in the ground's own heights)."""
    sea: np.ndarray
    keep: np.ndarray
    level: float


def row_of(what: str) -> TB.WaterRow:
    return TB.WATER.get(what, TB.WATER["water"])


def _sea_mask(g: P.Grid, lines: list, notes: list):
    """Which points are sea, from the coast lines (land on their left, water on their right – the map's rule): the line
    cuts the ground into parts, and each part is asked on which side of the line it lies."""
    A, B = P.segments_of(lines, False)
    if not len(A):
        return None, None
    d, side = P.near(g, A, B, 0.75 * g.step, value="side")
    on = np.isfinite(d)
    if not on.any():
        return None, None
    lab, n = P.label(~on)
    A, B = P.cut_segments(A, B, 4.0 * g.step)
    v = B - A
    L = np.sqrt((v * v).sum(1))
    ok = L > 1e-9
    m, v, L = ((A + B) / 2)[ok], v[ok], L[ok]
    left = np.column_stack([-v[:, 1], v[:, 0]]) / L[:, None] * (1.7 * g.step)
    x0, y0, x1, y1 = g.rect
    vote = np.zeros((n + 1, 2))
    for k, sign in ((0, 1.0), (1, -1.0)):
        q = m + sign * left
        ins = (q[:, 0] >= x0) & (q[:, 0] <= x1) & (q[:, 1] >= y0) & (q[:, 1] <= y1)
        j, i = g.cell(q[ins, 0], q[ins, 1])
        vote[:, k] += np.bincount(lab[j, i], weights=np.minimum(L[ins], 4 * g.step), minlength=n + 1)
    vote[0] = 0
    is_sea = vote[:, 1] > vote[:, 0]
    mixed = np.minimum(vote[:, 0], vote[:, 1]) > 0.25 * np.maximum(vote[:, 0], vote[:, 1])
    if mixed.any():
        notes.append("The coast line has a gap or runs the wrong way here: check where the sea lies.")
    sea = is_sea[lab]
    sea[on] = side[on] < 0
    return sea, (A, B)


def _rim_level(z, own_mask, dry, steep: bool, flat_drop: float):
    """The level of a body: the ground inside it (the lower part: noise of a height file lifts more than it lowers), at
    most its banks less a little."""
    inner = P.distance_in(own_mask, 1.0, 3.0) >= 2.5
    vals = z[inner] if inner.sum() >= 12 else z[own_mask]
    lv = float(np.percentile(vals, 30))
    rim = P.grow(own_mask, 2) & dry
    how = "the ground inside it"
    if rim.any():
        top = float(np.percentile(z[rim], 20)) - flat_drop
        if top < lv:
            lv, how = top, "just under its banks"
    return lv, how


def make(g: P.Grid, h: np.ndarray, things: list, coast: list, lines: list, quay: np.ndarray, paved: np.ndarray,
         built: np.ndarray, sea_level: float | None, notes: list, known: Known | None = None) -> Waters:
    """``things`` = [(thing, rings)] of water areas, ``coast`` = lines, ``lines`` = [(thing, points)] of streams …;
    ``h`` (the ground, changed in place: beds cut, banks kept over the water); ``quay`` = piers (dry); ``paved`` =
    works and port land (its waters get upright walls); ``known``: the sea bed is measured and stays as it is."""
    w = Waters(notes=notes, quay=quay)
    ny, nx = g.shape
    of = np.zeros((ny, nx), np.int32)                     # thing number + 1 per point
    segs = []
    order = sorted(range(len(things)), key=lambda k: -sum(abs(P.area(r)) for r in things[k][1]))
    sea, csegs = _sea_mask(g, coast, notes)
    use = []
    if sea is not None and sea_level is not None and sea.any() and not sea.all():
        at, beside = float(np.median(h[sea])) - sea_level, float(np.median(h[~sea])) - sea_level
        if at > 4.0 and beside < at - 2.0:                 # the heights say it: the sea does not lie on a hill
            sea = ~sea
            notes.append("The coast line runs the wrong way round in the map: the sea is put on its low side.")
    if known is not None:                                  # the map's sea and the measured one; dunes in it stay land
        sea = known.sea if sea is None else known.sea | (sea & ~(known.keep & (h > known.level + DUNE)))
    if sea is not None and sea.any():
        use.append((None, None, "sea"))
        of[sea] = 1
        if csegs is not None:
            segs.append(csegs)
    for k in order:
        th, rings = things[k]
        rs, cs, m = P.fill(g, rings)
        if not m.any():
            continue
        use.append((th, rings, th.what if th.what in TB.WATER else "water"))
        q = of[rs, cs]
        q[m & (q == 0)] = len(use)
        segs.append(P.segments_of(rings, True))
    of[quay | built] = 0
    n = len(use)
    if n:
        # touching waters at one level are one body
        cnt = np.bincount(of.ravel(), minlength=n + 1)
        level1 = np.zeros(n + 1)
        flat_idx = np.nonzero(of.ravel())[0]
        o = of.ravel()[flat_idx]
        so = np.argsort(o, kind="stable")
        vals, o = h.ravel()[flat_idx][so], o[so]
        cut = np.searchsorted(o, np.arange(1, n + 2))
        for k in range(1, n + 1):
            v = vals[cut[k - 1]:cut[k]]
            level1[k] = float(np.percentile(v, 30)) if len(v) else np.nan
            if known is not None and use[k - 1][2] == "sea":
                level1[k] = known.level
        root = np.arange(n + 1)

        def find(a):
            while root[a] != a:
                root[a] = root[root[a]]
                a = root[a]
            return a

        pairs = set()
        for a, b in ((of[:, :-1], of[:, 1:]), (of[:-1], of[1:])):
            m = (a != b) & (a > 0) & (b > 0)
            if m.any():
                lo, hi = np.minimum(a[m], b[m]).astype(np.int64), np.maximum(a[m], b[m]).astype(np.int64)
                pairs.update(np.unique(lo * (n + 1) + hi).tolist())
        for key in sorted(pairs):
            a, b = divmod(key, n + 1)
            if abs(level1[a] - level1[b]) <= SAME_LEVEL or use[a - 1][2] == "sea" and level1[b] < level1[a] + 1.0:
                ra, rb = find(a), find(b)
                if ra != rb:
                    root[max(ra, rb)] = min(ra, rb)
        group = np.array([find(a) for a in range(n + 1)])
        gof = group[of]
        # a sill between bodies at different levels
        sill = np.zeros(of.shape, bool)
        m = (gof[:, :-1] != gof[:, 1:]) & (gof[:, :-1] > 0) & (gof[:, 1:] > 0)
        sill[:, :-1] |= m
        m = (gof[:-1] != gof[1:]) & (gof[:-1] > 0) & (gof[1:] > 0)
        sill[:-1] |= m
        gof[sill] = 0
        # every separate piece of water on its own
        lab, count = P.label(gof > 0)
        # (two groups never touch any more, so a piece holds one group)
        size = np.bincount(lab.ravel(), minlength=count + 1)
        lf = lab.ravel()
        idx = np.nonzero(lf)[0]
        so = idx[np.argsort(lf[idx], kind="stable")]
        cuts = np.searchsorted(lf[so], np.arange(1, count + 2))
        dry = gof == 0
        keep_no = np.zeros(count + 1, np.int32)
        for c in range(1, count + 1):
            cells = so[cuts[c - 1]:cuts[c]]
            if size[c] * g.step ** 2 < SMALLEST:
                w.small += 1
                continue
            j, i = cells // nx, cells % nx
            r0, r1, c0, c1 = max(j.min() - 3, 0), min(j.max() + 4, ny), max(i.min() - 3, 0), min(i.max() + 4, nx)
            sub = lab[r0:r1, c0:c1] == c
            mine = [k for k in np.unique(of.ravel()[cells]).tolist() if k > 0]
            whats = [use[k - 1][2] for k in mine]
            is_sea = "sea" in whats
            big = "sea" if is_sea else use[max(mine, key=lambda k: (cnt[k], -k)) - 1][2]
            row = row_of(big)
            beside = P.grow(sub, 2) & ~sub
            steep = bool(beside.any() and paved[r0:r1, c0:c1][beside].mean() > 0.4)
            if steep and row.bank > 0.5:
                row = TB.WaterRow(row.depth, row.width, 0.5, row.words, row.source)
            drop = TB.QUAY_ABOVE if steep else TB.BANK_ABOVE
            hs = h[r0:r1, c0:c1]
            if not is_sea and big in ("river", "canal", "tidal_channel") and size[c] * g.step ** 2 > 400:
                v = hs[sub]
                if float(np.percentile(v, 95) - np.percentile(v, 5)) > FALLS:
                    if _falling(g, sub, (r0, c0), lines, w, size[c] * g.step ** 2):
                        if any(len(use[k - 1][1] or ()) > 1 for k in mine):
                            notes.append("A river that falls through the square is drawn along its middle line: its "
                                         "islands are not drawn.")
                        continue
            lv, how = _rim_level(hs, sub, dry[r0:r1, c0:c1], steep, drop)
            if is_sea and sea_level is not None and abs(lv - sea_level) < 3.0:
                lv, how = min(lv, sea_level) if how != "the ground inside it" else sea_level, "sea level"
            if is_sea and known is not None:
                lv, how = known.level, "the chosen water level"
            w.bodies.append(Body(f"lake {len(w.bodies) + 1}" if not is_sea else "sea", big,
                                 [use[k - 1][0] for k in mine if use[k - 1][0] is not None], lv,
                                 float(size[c] * g.step ** 2), row, is_sea, how,
                                 (int(r0), int(r1), int(c0), int(c1))))
            keep_no[c] = len(w.bodies)
        w.own = keep_no[lab]
        w.level = np.array([b.level for b in w.bodies])
        seas = [b for b in w.bodies if b.sea]
        if seas:                                           # one sea, one level
            lv = min(b.level for b in seas)
            for k, b in enumerate(w.bodies):
                if b.sea:
                    b.level = lv
                    w.level[k] = lv
        w.dry = h.copy()
        if w.bodies:
            _cut_beds(g, h, w, segs, known)
    else:
        w.own = np.zeros((ny, nx), np.int32)
        w.level = np.zeros(0)
        w.dry = h.copy()
    return w


def _cut_beds(g: P.Grid, h, w: Waters, segs, known: Known | None = None) -> None:
    wet = w.own > 0
    A = np.vstack([a for a, _b in segs] or [np.zeros((0, 2))])
    B = np.vstack([b for _a, b in segs] or [np.zeros((0, 2))])
    if known is not None:
        was = h.copy()
        stays = known.keep & (~wet | np.array([b.sea for b in w.bodies])[np.maximum(w.own, 1) - 1])
    reach = max(b.row.depth * b.row.bank for b in w.bodies)
    d = P.distance_in(wet, g.step, min(reach, 60.0) + g.step)
    edge = P.near(g, A, B, 2.2 * g.step)                  # the true distance to the shore line, beside it
    rim_wet = wet & (d <= 1.5 * g.step)
    inn = np.maximum(d - 0.5 * g.step, 0.1)
    use = rim_wet & np.isfinite(edge)
    inn[use] = np.minimum(edge[use], inn[use] + 0.6 * g.step)
    k = w.own[wet] - 1
    depth = np.array([b.row.depth for b in w.bodies])
    bank = np.array([b.row.bank for b in w.bodies])
    lv = w.level[k]
    w.dry[wet] = lv + 0.3
    h[wet] = lv - np.minimum(depth[k], np.maximum(inn[wet] / bank[k], 0.04))
    # the land beside: never under the water, and its edge where the map draws it
    big = np.where(wet, w.own, 0)
    side = np.zeros(wet.shape, np.int32)
    for _ in range(2):
        q = np.maximum(big, side)
        for a, b in ((np.s_[1:, :], np.s_[:-1, :]), (np.s_[:-1, :], np.s_[1:, :]), (np.s_[:, 1:], np.s_[:, :-1]),
                     (np.s_[:, :-1], np.s_[:, 1:])):
            s = side[a]
            np.maximum(s, q[b], out=s)
    ring = ~wet & (side > 0)
    # where two bodies are near, the higher one decides
    hi = np.where(ring, w.level[np.maximum(side, 1) - 1], -np.inf)
    e = np.where(np.isfinite(edge), edge, 2.2 * g.step)[ring]
    bk = np.minimum(bank[side[ring] - 1], 2.0)
    low = hi[ring] + np.where(e < 1.2 * g.step, np.minimum(e / bk, TB.BANK_ABOVE), TB.BANK_ABOVE)
    h[ring] = np.maximum(np.maximum(h[ring], low), hi[ring] + 0.03)
    w.dry[ring] = h[ring]
    if known is not None:                                  # what is measured keeps its height
        by_lake = ring & ~np.isin(side, [k + 1 for k, b in enumerate(w.bodies) if b.sea])
        stays &= ~by_lake
        h[stays] = was[stays]
        w.dry[stays] = np.where(wet[stays], np.maximum(was[stays], known.level + 0.3), was[stays])


def _falling(g, sub, corner, lines, w: Waters, area: float) -> bool:
    """A wide river on falling ground: rivers along the map's own middle lines, as wide as the outline on average.
    False when the map has no middle line there (it is then drawn level)."""
    r0, c0 = corner
    total, parts = 0.0, []
    for li, (th, p, _nodes) in enumerate(lines):
        if th.what not in ("river", "canal", "tidal_channel") or len(p) < 2:
            continue
        inside = [c for c, _k in P.clip_line(p, g.rect) if len(c) > 1]       # (its line runs on far outside)
        if not inside:
            continue
        q = np.vstack([np.vstack([a, b[-1:]]) for a, b in (P.cut_segments(c[:-1], c[1:], g.step) for c in inside)])
        j, i = g.cell(q[:, 0], q[:, 1])
        ok = (j - r0 >= 0) & (j - r0 < sub.shape[0]) & (i - c0 >= 0) & (i - c0 < sub.shape[1])
        inn = np.zeros(len(q), bool)
        inn[ok] = sub[j[ok] - r0, i[ok] - c0]
        if inn.mean() > 0.5:
            total += float(inn.mean()) * sum(P.length(c) for c in inside)
            parts.append(li)
    if total < 0.3 * math.sqrt(area):
        return False
    width = min(max(area / total, g.step * 2), 400.0)
    for li in parts:
        w.river_things[li] = (width, "map", "the outline's area over its length")
    return True


# ------------------------------------------------------------------------------------------------------------ rivers

def _chains(lines: list) -> list:
    """Lines that carry on in each other (one ends where exactly one other of its kind begins) made one:
    [(line numbers, points)]."""
    start: dict = {}
    end: dict = {}
    for k, (_th, _p, nodes) in enumerate(lines):
        start.setdefault(nodes[0], []).append(k)
        end.setdefault(nodes[-1], []).append(k)
    after = {}
    before = {}
    for key, outs in start.items():
        ins = end.get(key, [])
        best = None
        for a in ins:
            for b in outs:
                ta, tb = lines[a][0], lines[b][0]
                if a == b or ta.what != tb.what:
                    continue
                s = (ta.tags.get("name", "") == tb.tags.get("name", ""), P.length(lines[a][1]), -a, -b)
                if best is None or s > best[0]:
                    best = (s, a, b)
        if best and best[1] not in after and best[2] not in before:
            after[best[1]] = best[2]
            before[best[2]] = best[1]
    out, seen = [], set()
    for k in [k for k in range(len(lines)) if k not in before] + list(range(len(lines))):       # (a ring has no start)
        if k in seen:
            continue
        ids, cur = [], k
        while cur is not None and cur not in seen:
            seen.add(cur)
            ids.append(cur)
            cur = after.get(cur)
        p = np.vstack([lines[ids[0]][1]] + [lines[i][1][1:] for i in ids[1:]])
        out.append((ids, p))
    return out


def rivers(t: T.Terrain, g: P.Grid, h: np.ndarray, w: Waters, lines: list, facts, name_of) -> None:
    """The lines -> ``W.River`` on ``w.rivers`` (levels fitted to the ground ``h``), the least ones cut as dry ditches."""
    jobs = []
    turned = 0
    for ids, p in _chains(lines):
        th = lines[ids[0]][0]
        row = row_of(th.what)
        width, wfrom, why = _width(lines[ids[0]][0], row, w.river_things.get(ids[0]))
        for q, _k in P.clip_line(p, g.rect):
            for piece, start_in, end_in in _dry_parts(g, q, w):
                if start_in and start_in == end_in:        # its middle line over an island of its own
                    continue
                if P.length(piece) < max(8.0, width):
                    if P.length(piece) >= 8.0:
                        _left(w, f"rivers wider than the stretch of them in this square ({width:.0f} m)", piece)
                    continue
                if th.what != "canal":                     # drawn uphill: the ground knows better
                    a, b = P.cut_segments(piece[:-1], piece[1:], 5.0)
                    q5 = np.vstack([a, b[-1:]])
                    z = h[g.cell(q5[:, 0], q5[:, 1])]
                    k = max(len(z) // 5, 1)
                    if float(np.median(z[-k:]) - np.median(z[:k])) > 1.0:
                        piece, start_in, end_in = piece[::-1], end_in, start_in
                        turned += 1
                jobs.append([row.rank, P.length(piece), piece, th, row, width, wfrom, why, start_in, end_in])
    if turned:
        w.notes.append(f"{plural(turned, 'river')} {verb(turned, 'runs', 'run')} uphill in the map: turned round.")
    jobs.sort(key=lambda j: (-j[0], -j[1], j[3].id))
    lite = copy.copy(t)
    lite.stamps = []
    lite.base = lite.h = h.astype(np.float32)
    done, free = [], None
    for n, (rank, long_, p, th, row, width, wfrom, why, start_in, end_in) in enumerate(jobs):
        drawn = max(width, 1.5 * g.step)
        if n >= RIVERS_MOST or (rank == 0 and wfrom != "map"):
            if free is None:
                free = ~P.grow(w.own > 0, 3)
            _ditch(g, h, p, drawn, row.depth, free)
            w.ditches += 1
            w.ditch_m += long_
            continue
        p = p[P.simplify(p, max(0.6, 0.15 * width))]
        rid = name_of(th.tags.get("name") or "", "river")
        try:
            r = W.fit_river(lite, p, width=drawn, depth=min(row.depth, drawn / 2.5), bank=2.0, rid=rid, into="",
                            below=W.BELOW if rank > 1 else 0.2)
        except T.TerrainError:
            _left(w, "rivers whose line the river tool cannot follow", p)
            continue
        lv = np.asarray(r.levels, float)
        if th.what == "canal" and lv[0] - lv[-1] < 2.0:
            lv = np.full(len(lv), float(np.percentile(lv, 20)))
        if start_in:
            top = float(w.level[start_in - 1])
            if lv[-1] >= top - 0.3:                        # as good as level: the lake's own water carries on in it
                lv = np.full(len(lv), top)
            else:                                          # it falls away: the lake keeps its bank, the river starts behind
                p = _shorter(p, drawn / 2 + 2.0 * r.depth + 3.0 * g.step)
                if p is None:
                    _left(w, "rivers too short to leave their lake", r._P())
                    continue
                r = W.fit_river(lite, p, width=drawn, depth=r.depth, bank=2.0, rid=rid, into="",
                                below=W.BELOW if rank > 1 else 0.2)
                lv = np.minimum(np.asarray(r.levels, float), top)
        if end_in:
            b = w.bodies[end_in - 1]
            if b.sea:
                lv = np.maximum(lv, b.level)
            else:
                r.into, r.meets = b.id, float(b.level)
        else:                                              # it ends in another river: never under that river's water
            other = _river_at(done, p[-1])
            if other is not None:
                lv = np.maximum(lv, other)
        r.levels = tuple(float(v) for v in np.minimum.accumulate(lv))
        r.check()
        done.append(r)
        w.rivers.append(r)
        facts(rid, "width", f"{width:g} m", wfrom, why + (f"; drawn {drawn:g} m wide – the least this ground's points can "
                                                         "show" if drawn > width + 1e-9 else ""), th.id)
        facts(rid, "depth", f"{r.depth:g} m", "guess", f"{row.words} ({row.source})", th.id)


def _left(w: Waters, why: str, p) -> None:
    e = w.dropped.setdefault(why, [0, 0.0])
    e[0] += 1
    e[1] += P.length(p)


def _shorter(p, by: float):
    """A line without its first ``by`` metres; None when little is left."""
    d = np.sqrt((np.diff(p, axis=0) ** 2).sum(1))
    run = np.concatenate([[0.0], np.cumsum(d)])
    if run[-1] < by + 8.0:
        return None
    k = int(np.searchsorted(run, by, side="right")) - 1
    q = p[k] + (p[k + 1] - p[k]) * ((by - run[k]) / d[k])
    rest = p[k + 1:]
    return np.vstack([q, rest]) if ((rest[0] - q) ** 2).sum() > 0.25 or len(rest) < 2 else rest


def _width(th, row, made):
    if made:
        return made
    v = metres(th.tags.get("width") or th.tags.get("est_width"))
    if v and 0.3 <= v <= 900:
        return v, "map", "the map's width"
    return row.width, "guess", f"{row.words} ({row.source})"


def metres(text) -> float | None:
    """A length as the map writes it: "3.5", "3,5 m", "12'", "6 ft 6 in" is not read, "2-3" neither."""
    if not text:
        return None
    s = str(text).strip().lower().replace(",", ".")
    f = 1.0
    for end, k in (("metres", 1.0), ("meters", 1.0), ("m", 1.0), ("ft", 0.3048), ("feet", 0.3048), ("'", 0.3048),
                   ("km", 1000.0)):
        if s.endswith(end) and not (end == "m" and s.endswith(("km", "cm", "mm"))):
            s, f = s[:-len(end)].strip(), k
            break
    try:
        v = float(s) * f
    except ValueError:
        return None
    return v if math.isfinite(v) and v > 0 else None


def _river_at(done, p):
    best = None
    for r in done:
        P_ = r._P()
        d, s, _n = W._seg_dist(np.array([p[0]]), np.array([p[1]]), P_, closed=False)
        if d[0] <= r.width / 2 + 1.0:
            z = float(np.interp(s[0], W._arc(P_), np.asarray(r.levels, float)))
            best = z if best is None else max(best, z)
    return best


def _dry_parts(g: P.Grid, p, w: Waters) -> list:
    """The parts of a line outside the standing waters: [(points, body it starts in, body it ends in)] (0 = none)."""
    A, B = P.cut_segments(p[:-1], p[1:], max(g.step, 1.0))
    q = np.vstack([A, B[-1:]])
    j, i = g.cell(q[:, 0], q[:, 1])
    o = w.own[j, i]
    if not o.any():
        return [(p, 0, 0)]
    out, k, n = [], 0, len(q)
    while k < n:
        if o[k]:
            k += 1
            continue
        m = k
        while m + 1 < n and not o[m + 1]:
            m += 1
        a, b = max(k - 1, 0), min(m + 1, n - 1)             # one step into the water at either end
        if b > a:
            out.append((q[a:b + 1], int(o[a]), int(o[b])))
        k = m + 1
    return out


def _ditch(g: P.Grid, h, p, width: float, depth: float, free) -> None:
    d = P.near(g, p[:-1], p[1:], width / 2 + g.step)
    m = np.isfinite(d) & free                              # (the bank of a lake it runs into stays)
    h[m] -= (min(depth, 0.5) * np.clip(1.0 - d[m] / (width / 2 + g.step), 0.0, 1.0)).astype(h.dtype)
