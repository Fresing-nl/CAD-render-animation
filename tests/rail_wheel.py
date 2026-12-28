"""A wheel sent through turnouts (task 0904d): does its flange find a free way, does something carry its tread?

A wheel on a rail: its flange runs inside the running edge (3 – 32 mm from it, 28 mm deep), its tread lies up to 95 mm outside."""

import numpy as np

from fresing_render.core import rail_strands as ST
from fresing_render.core import rail_types as RT

OUT = 0.0035                     # the flange begins, m inwards of the running edge
TREAD = 0.095


def tops(rails, at):
    """Points on every piece's head, 6 mm apart across: (x, y, z), how deep, the piece's number."""
    P, D, W = [], [], []
    every = rails.all()
    for i, q in enumerate(every):
        head = ST.LIP if q.kind == "lip" else RT.RAILS[q.rail].head
        lo, hi = np.maximum(q.lo, 0.0), np.minimum(q.hi, head)
        on = hi > lo + 0.0005
        m = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(q.p, axis=0), axis=1))])
        s = np.linspace(0, m[-1], max(2, int(m[-1] / 0.02) + 1))
        p = q.p + q.go * at.get((q.node, q.drive), 0.0)
        ahead = np.gradient(p, axis=0)
        ahead /= np.linalg.norm(ahead, axis=1)[:, None]
        cut = np.zeros(q.n)
        cut[0], cut[-1] = q.shear
        d2 = np.interp(s, m, q.drop)
        fine = np.interp(s, m, on.astype(float)) > 0.5
        for y in np.linspace(0, 1, 13):
            yy = lo + (hi - lo) * y
            v = p + q.out * yy[:, None] + ahead * (yy * cut)[:, None] - q.up * q.drop[:, None]
            P.append(np.stack([np.interp(s, m, v[:, k]) for k in range(3)], 1)[fine])
            D.append(d2[fine])
            W.append(np.full(fine.sum(), i))
    return np.concatenate(P), np.concatenate(D), np.concatenate(W), every


def needs(gear):
    """{way: {drive: position}}: how the drives stand for a way."""
    out = {w: {} for w in gear.ways}
    for b in gear.blades:
        out[b.way][b.drive] = b.closed
    names = list(gear.ways)
    if len(names) == 3 and "a" not in names:           # three-way: straight past the first blades to the second
        out[names[2]].setdefault(0, 0)
    return out


def run(w, rails, node, way, stand):
    """[(what, side, from metre, to, mm, kind of piece)]: faults of a wheel that goes along ``way`` of ``node``."""
    street = w.nodes[node].row.street
    IN, DEEP = (0.026, 0.020) if street else (0.032, 0.028)          # a tram's flange is thinner
    P, D, W, every = tops(rails, stand)
    hid, m0, d, long = rails.ways[node][way]
    h = rails.hosts[hid]
    xy = P[:, :2]
    a, b = sorted((m0, m0 + d * long))
    bad = []
    for side in (1, -1):
        off, m, past = h.off(side, xy)
        near = (past < 0.001) & (m >= a + 0.02) & (m <= b - 0.02) & (np.abs(off) < 0.2)
        mid, _a, _l, up = h.frame(m[near])
        z = ((P[near] - mid) * up).sum(1)
        o, mm, ww = off[near], m[near], W[near]
        hit = (o > -IN) & (o < -OUT) & (z > -DEEP)
        for i in np.unique(ww[hit]):
            q = hit & (ww == i)
            j = np.abs(o[q] + OUT).argmax()
            bad.append(("flange", side, float(mm[q].min()), float(mm[q].max()), float(np.minimum(o[q] + IN, -OUT - o[q]).max() * 1000), every[i].kind))
        s = np.arange(a + 0.1, b - 0.1, 0.1)
        carry = (o > -0.004) & (o < TREAD) & (z > -0.0085)
        bins = np.zeros((len(s) + 1, 20), bool)
        ii = np.clip(((mm[carry] - a - 0.05) / 0.1).astype(int), 0, len(s))
        bins[ii, np.clip((o[carry] / 0.005).astype(int), 0, 19)] = True
        wide = bins.sum(1)[:len(s)] * 5
        for u in np.flatnonzero(wide < 10):
            bad.append(("tread", side, float(s[u]), float(s[u]), float(wide[u]), ""))
    return bad
