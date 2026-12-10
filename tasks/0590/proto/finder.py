"""Study 0590 prototype – find what moves in a FLAT part list (no assemblies), from geometry (+ names, optional).

Not app code (tasks/0590). NumPy only. Steps:

1. **Contacts.** Every pair of parts whose boxes come within ``GAP`` mm: flat faces that face each other (opposite
   normals, ``-TOUCH … GAP`` apart, overlapping) and round faces on one axis (a shaft in a hole of nearly the same
   radius, overlapping along the axis). Each contact: touching (≤ ``TOUCH``) or close (a clearance, ≤ ``GAP``).
2. **What a set of contacts lets move.** Flat contacts block motion along their normals; round contacts keep the two
   parts on their axis. A set is *fixed* (nothing moves), *plane* (one normal: rests on), *slide* (one direction left:
   a rail in a guide), *turn* (one axis: a pin with shoulders), *cyl* (slide and turn on one axis: a bare shaft in a
   bore) or *free*.
3. **Rigid bodies.** Union of part pairs whose touching contacts are fixed, of every fastener with what it touches,
   of fasteners with each other (bolt + washer + nut), of a fasteners-only body with the part it sits in most, then
   of "rests on" (plane) pairs biggest contact first – never across a pair that slides or turns (a cannot-link).
   Then the same at body level; a pin (a small body only round contacts on one line) joins one of its neighbours;
   a body that touches nothing joins the nearest.
4. **Joints.** Between bodies: slide / turn; a *cyl* pair is a slide when it looks like a cylinder (the shaft side
   also has a piston in a larger bore of the other, or names say rod / piston) else a turn. The base = the biggest
   body; a breadth-first walk from it gives every joint its moving side (all bodies beyond it). Pairs that close a
   loop are kept as loops: a loop of turn – slide – turn is a hydraulic / pneumatic **cylinder**, others a
   **mechanism**.

``names=True`` adds the name layer (the app's own part-type words, EN / NL / DE): rail + carriage / guide block that
only rest on each other become a slide along the rail's long side; rod / piston decides a cyl pair as a slide;
bearing / shaft / spindle as a turn.
"""

from __future__ import annotations

import math
import os
import sys
import time
from dataclasses import dataclass, field

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
if REPO not in sys.path:
    sys.path.insert(0, REPO)
from fresing_render.core import fasteners, part_types  # noqa: E402  (names only: read-only use)

TOUCH = 0.05          # mm: touching
GAP = 2.0             # mm: a clearance still counts for what can move (guide blocks, pins)
PAR = 0.9995          # cos of ~1.8°: parallel
PERP = 0.03           # |cos| below this: square
AXIS_OFF = 0.6        # mm: two round faces on one axis
ROUND_GAP = 0.15      # a shaft in a bore up to 15 % of its radius larger (max 10 mm): nested on one axis


# ------------------------------------------------------------------------------------------------ contacts

@dataclass
class Contact:
    kind: str                 # "plane" | "round"
    touch: bool
    n: np.ndarray             # plane: A's outward normal (towards B); round: the axis direction
    o: np.ndarray             # round: a point on the axis; plane: the middle of the overlap
    area: float               # plane: overlap mm²; round: overlap length x circumference
    r: float = 0.0            # round: the shaft's radius
    shaft: int = -1           # round: which part holds the shaft (0 = A, 1 = B)
    length: float = 0.0       # round: overlap along the axis


class World:
    """Per placed part: world planes / rounds / triangles, made when first asked."""

    def __init__(self, model):
        self.m = model
        self.cache = {}

    def get(self, i):
        hit = self.cache.get(i)
        if hit is not None:
            return hit
        p = self.m.parts[i]
        me = self.m.meshes[p.mesh]
        R, T = p.M[:3, :3], p.M[:3, 3]
        s = float(np.cbrt(abs(np.linalg.det(R)))) or 1.0
        Rn = R / s
        if np.linalg.det(Rn) < 0:
            pass
        pos = me.pos @ R.T + T
        pn = me.planes.n @ Rn.T
        pn /= np.linalg.norm(pn, axis=1, keepdims=True).clip(1e-12)
        # offsets: n . x = d for a point of the face: take the face's first vertex
        first = me.tri[me.planes.lo, 0] if len(me.planes.lo) else np.zeros(0, int)
        pd = np.einsum("ij,ij->i", pn, pos[first]) if len(first) else np.zeros(0)
        ro = me.rounds.o @ R.T + T
        rd = me.rounds.d @ Rn.T
        rd /= np.linalg.norm(rd, axis=1, keepdims=True).clip(1e-12)
        # the extent along the axis, in world terms: t measured from ro along rd
        t0, t1 = me.rounds.t0 * s, me.rounds.t1 * s
        hit = dict(pos=pos, tri=me.tri, pn=pn, pd=pd, parea=me.planes.area * s * s, plo=me.planes.lo,
                   phi=me.planes.hi, ro=ro, rd=rd, rr=me.rounds.r * s, rs=me.rounds.sense, rt0=np.minimum(t0, t1),
                   rt1=np.maximum(t0, t1), lo=pos.min(0), hi=pos.max(0))
        if len(self.cache) > 4000:
            self.cache.clear()
        self.cache[i] = hit
        return hit


def _boxes(model):
    lo = np.empty((len(model.parts), 3))
    hi = np.empty_like(lo)
    for p in model.parts:
        me = model.meshes[p.mesh]
        c = np.array([[x, y, z] for x in me.bbox[:, 0] for y in me.bbox[:, 1] for z in me.bbox[:, 2]])
        w = c @ p.M[:3, :3].T + p.M[:3, 3]
        lo[p.i], hi[p.i] = w.min(0), w.max(0)
    return lo, hi


def near_pairs(lo, hi, gap=GAP):
    """Pairs whose boxes come within ``gap``: sweep along the longest spread axis, NumPy per part."""
    ax = int(np.argmax(hi.max(0) - lo.min(0)))
    order = np.argsort(lo[:, ax])
    slo, shi = lo[order], hi[order]
    out = []
    starts = slo[:, ax]
    for k in range(len(order)):
        j_end = np.searchsorted(starts, shi[k, ax] + gap, side="right")
        if j_end <= k + 1:
            continue
        cand = np.arange(k + 1, j_end)
        ok = np.all((slo[cand] <= shi[k] + gap) & (shi[cand] >= slo[k] - gap), axis=1)
        for j in cand[ok]:
            a, b = order[k], order[j]
            out.append((min(a, b), max(a, b)))
    return out


def _inside(pts2, tri2):
    """Which 2D points lie in any of the 2D triangles (P, 2), (T, 3, 2)."""
    a, b, c = tri2[:, 0], tri2[:, 1], tri2[:, 2]
    v0, v1 = b - a, c - a
    den = v0[:, 0] * v1[:, 1] - v0[:, 1] * v1[:, 0]
    good = np.abs(den) > 1e-12
    a, v0, v1, den = a[good], v0[good], v1[good], den[good]
    if not len(a):
        return np.zeros(len(pts2), bool)
    w = pts2[:, None, :] - a[None]
    u = (w[..., 0] * v1[None, :, 1] - w[..., 1] * v1[None, :, 0]) / den[None]
    v = (v0[None, :, 0] * w[..., 1] - v0[None, :, 1] * w[..., 0]) / den[None]
    return np.any((u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6), axis=1)


def _samples(W, f):
    t = W["tri"][W["plo"][f]:W["phi"][f]]
    P = W["pos"]
    a, b, c = P[t[:, 0]], P[t[:, 1]], P[t[:, 2]]
    cen = (a + b + c) / 3
    ar = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    pts = np.concatenate([cen, (cen + a) / 2, (cen + b) / 2, (cen + c) / 2])
    w = np.concatenate([ar / 4] * 4)
    return pts, w, (a, b, c)


def contacts(WA, WB):
    """Contacts between two placed parts (world)."""
    out = []
    # flat faces facing each other
    if len(WA["pn"]) and len(WB["pn"]):
        D = WA["pn"] @ WB["pn"].T
        ia, ib = np.nonzero(D < -PAR)
        if len(ia):
            gap = -WB["pd"][ib] - WA["pd"][ia]                # B's face lies this far out along A's normal
            keep = (gap >= -TOUCH) & (gap <= GAP)
            for fa, fb, g in zip(ia[keep], ib[keep], gap[keep]):
                # the smaller face's samples, dropped onto the other's plane
                small, big, sw, bw = (fa, fb, WA, WB) if WA["parea"][fa] <= WB["parea"][fb] else (fb, fa, WB, WA)
                pts, w, _ = _samples(sw, small)
                n = bw["pn"][big]
                u = np.cross(n, [1.0, 0, 0] if abs(n[0]) < 0.9 else [0, 1.0, 0])
                u /= np.linalg.norm(u)
                v = np.cross(n, u)
                _, _, (a, b, c) = _samples(bw, big)
                tri2 = np.stack([np.stack([x @ u, x @ v], 1) for x in (a, b, c)], 1)
                p2 = np.stack([pts @ u, pts @ v], 1)
                # bounding test first
                lo2, hi2 = tri2.reshape(-1, 2).min(0) - 1e-6, tri2.reshape(-1, 2).max(0) + 1e-6
                cand = np.all((p2 >= lo2) & (p2 <= hi2), axis=1)
                if not cand.any():
                    continue
                ins = np.zeros(len(p2), bool)
                ins[cand] = _inside(p2[cand], tri2)
                area = float(w[ins].sum())
                if area < 1.0:                              # under 1 mm²: an edge, not a face
                    continue
                mid = (pts[ins] * w[ins, None]).sum(0) / max(w[ins].sum(), 1e-9)
                out.append(Contact("plane", bool(g <= TOUCH), WA["pn"][fa].copy(), mid, area))
    # round faces on one axis
    if len(WA["rd"]) and len(WB["rd"]):
        D = np.abs(WA["rd"] @ WB["rd"].T)
        ia, ib = np.nonzero(D > PAR)
        for a, b in zip(ia, ib):
            sa, sb = WA["rs"][a], WB["rs"][b]
            if sa == sb:
                continue
            d = WA["rd"][a]
            w = WB["ro"][b] - WA["ro"][a]
            off = np.linalg.norm(w - (w @ d) * d)
            if off > AXIS_OFF:
                continue
            ra, rb = WA["rr"][a], WB["rr"][b]
            shaft, r_s, r_h = (0, ra, rb) if sa > 0 else (1, rb, ra)
            g = r_h - r_s
            if g < -TOUCH or g > max(GAP, min(ROUND_GAP * r_s, 10.0)):
                continue
            # B's extent along A's axis
            sgn = 1.0 if (WB["rd"][b] @ d) > 0 else -1.0
            base = w @ d
            b0, b1 = sorted((base + sgn * WB["rt0"][b], base + sgn * WB["rt1"][b]))
            ov = min(WA["rt1"][a], b1) - max(WA["rt0"][a], b0)
            if ov < 0.5:
                continue
            mid_t = 0.5 * (min(WA["rt1"][a], b1) + max(WA["rt0"][a], b0))
            out.append(Contact("round", bool(g <= TOUCH), d.copy(), WA["ro"][a] + d * mid_t,
                               float(ov * 2 * math.pi * r_s), r=float(r_s), shaft=shaft, length=float(ov)))
    return out


# ------------------------------------------------------------------------------------------------ motion of a set

@dataclass
class Motion:
    cls: str                  # fixed | plane | slide | turn | cyl | free
    d: np.ndarray | None = None     # slide / turn / cyl direction, plane normal
    o: np.ndarray | None = None     # turn / cyl: a point on the axis
    area: float = 0.0


def motion(cs: list[Contact], flip: list[bool] | None = None) -> Motion:
    """What a set of contacts lets move (A against B). ``flip``: normals given from B's side (sign is ignored)."""
    if not cs:
        return Motion("free")
    planes = [c for c in cs if c.kind == "plane"]
    rounds = [c for c in cs if c.kind == "round"]
    area = sum(c.area for c in cs)
    N = np.array([c.n for c in planes]).reshape(-1, 3)
    if rounds:
        d0, o0 = rounds[0].n, rounds[0].o
        coax = all(abs(c.n @ d0) > PAR and np.linalg.norm((c.o - o0) - ((c.o - o0) @ d0) * d0) <= AXIS_OFF * 2
                   for c in rounds)
        if not coax:
            # two parallel shafts: only a slide along them can be left
            par = all(abs(c.n @ d0) > PAR for c in rounds)
            if par and (not len(N) or np.all(np.abs(N @ d0) < PERP)):
                return Motion("slide", d0, None, area)
            return Motion("fixed", area=area)
        slide = not len(N) or bool(np.all(np.abs(N @ d0) < PERP))
        turn = not len(N) or bool(np.all(np.abs(N @ d0) > 1 - PERP))
        if slide and turn:
            return Motion("cyl", d0, o0, area)
        if slide:
            return Motion("slide", d0, None, area)
        if turn:
            return Motion("turn", d0, o0, area)
        return Motion("fixed", area=area)
    # flat contacts only: the rank of the normals
    s = np.linalg.svd(N, compute_uv=False)
    rank = int(np.sum(s > 0.05 * max(1.0, s[0])))
    if rank == 1:
        return Motion("plane", N[0], None, area)
    if rank == 2:
        _, _, vt = np.linalg.svd(N)
        # a guide holds the part from both sides across the slide (a channel: two faces facing each other) and with
        # a clearance; a part pressed into an inside corner, or clamped round a beam with no clearance, is fixed
        facing = bool(np.any(N @ N.T < -PAR))
        clear = any(not c.touch for c in planes)
        if facing and clear:
            return Motion("slide", vt[-1], None, area)
        return Motion("fixed", area=area)
    return Motion("fixed", area=area)


# ------------------------------------------------------------------------------------------------ names

def name_kind(name: str) -> str:
    """'' or a hint from the app's own word lists: fastener, rail, carriage, bearing, rod, shaft."""
    if fasteners.parse(name) is not None:
        return "fastener"
    up = name.upper()
    t = part_types.type_of(name) or ""
    if t == "linear_guide":
        if any(w in up for w in ("RAIL", "SCHIENE", "GELEIDER", "PROFILE RAIL")) and not any(
                w in up for w in ("BLOCK", "WAGEN", "CARRIAGE", "SLEDE", "SLIDE")):
            return "rail"
        return "carriage"
    if any(w in up.replace(".", " ").split() for w in ("CARRIAGE", "SLIDE", "SLEDE", "SCHLITTEN", "WAGEN")):
        return "carriage"
    if "RAIL" in up.replace(".", " ").split():
        return "rail"
    if t == "rod_end":
        return "rodend"
    if t == "tooling" or any(w in up for w in ("END MILL", "BALL MILL", "DRILL", "TOOL ")):
        return "tool"
    if t in ("cylinder_rod",) or any(w in up.replace(".", " ").split() for w in ("ROD", "PISTON", "STANG",
                                                                                  "ZUIGER", "KOLBEN", "STAGE")):
        return "rod"
    if t in ("bearing", "bearing_housing", "bushing", "plastic_bearing"):
        return "bearing"
    if any(w in up.replace(".", " ").split() for w in ("SPINDLE", "SPINDEL", "SHAFT", "AS", "WELLE", "PIN")):
        return "shaft"
    return ""


# ------------------------------------------------------------------------------------------------ the finder

class _UF:
    def __init__(self, n):
        self.p = list(range(n))

    def find(self, a):
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]
            a = self.p[a]
        return a


@dataclass
class Joint:
    kind: str                       # slide | turn
    a: int                          # body on the base side
    b: int                          # body that moves
    d: np.ndarray
    o: np.ndarray | None
    moving: list = field(default_factory=list)     # part indices beyond the joint (b and its subtree)
    loop: bool = False              # closes a loop (cylinder / mechanism)
    why: str = ""


@dataclass
class Result:
    bodies: list                    # body -> [part indices]
    base: int
    joints: list
    loops: list                     # [{'kind': 'cylinder'|'mechanism', 'joints': [indices]}]
    times: dict
    pairs: int = 0
    contacts: int = 0
    floating: int = 0


def _coaxial(cs, tol=2 * AXIS_OFF):
    d0, o0 = cs[0].n, cs[0].o
    return all(abs(c.n @ d0) > PAR and np.linalg.norm((c.o - o0) - ((c.o - o0) @ d0) * d0) <= tol for c in cs)


def _same_line(d1, o1, d2, o2, tol=2.0):
    if abs(d1 @ d2) < PAR:
        return False
    w = o2 - o1
    return np.linalg.norm(w - (w @ d1) * d1) <= tol


def find(model, names: bool = False, log=None) -> Result:
    t = {}
    t0 = time.perf_counter()
    n = len(model.parts)
    lo, hi = _boxes(model)
    pairs = near_pairs(lo, hi, max(GAP, 10.0))
    t["pairs"] = time.perf_counter() - t0
    W = World(model)
    kinds = [name_kind(p.name) if names else ("fastener" if fasteners.parse(p.name) else "") for p in model.parts]
    t1 = time.perf_counter()
    C = {}
    for a, b in pairs:
        cs = contacts(W.get(a), W.get(b))
        if cs:
            C[(a, b)] = cs
    t["contacts"] = time.perf_counter() - t1
    t2 = time.perf_counter()
    vol = np.array([model.meshes[p.mesh].volume * abs(np.linalg.det(p.M[:3, :3])) for p in model.parts])
    uf = _UF(n)
    cannot: dict = {}                                # root -> roots it must never join

    def kin(m):
        return m.cls in ("slide", "turn", "cyl")

    def forbid(a, b):
        a, b = uf.find(a), uf.find(b)
        cannot.setdefault(a, set()).add(b)
        cannot.setdefault(b, set()).add(a)

    def join(a, b, force=False):                     # cannot-lists always hold roots: one lookup per join
        ra, rb = uf.find(a), uf.find(b)
        if ra == rb:
            return True
        ca, cb = cannot.get(ra, set()), cannot.get(rb, set())
        if not force and rb in ca:
            return False
        if vol_of(ra) < vol_of(rb):
            ra, rb = rb, ra
            ca, cb = cb, ca
        uf.p[rb] = ra
        for x in cb:                                 # rb's partners now name ra
            s = cannot[x]
            s.discard(rb)
            if x != ra:
                s.add(ra)
        if cb:
            ca = cannot.setdefault(ra, ca)
            ca |= {x for x in cb if x != ra}
            ca.discard(rb)
            ca.discard(ra)
        cannot.pop(rb, None)
        return True

    rootvol = {i: vol[i] for i in range(n)}

    def vol_of(r):
        return rootvol.get(r, 0.0)

    _join = join

    def join(a, b, force=False):  # noqa: F811 - keeps the volume of a body with its root
        ra, rb = uf.find(a), uf.find(b)
        v = rootvol.get(ra, 0.0) + rootvol.get(rb, 0.0)
        ok = _join(a, b, force)
        if ok and ra != rb:
            rootvol[uf.find(a)] = v
        return ok

    shaft_root = {}                                  # id(contact) -> the root of the part that holds the shaft

    def relations():
        rel = {}
        for k, cs in C.items():
            ra, rb = uf.find(k[0]), uf.find(k[1])
            if ra == rb:
                continue
            key = (ra, rb) if ra < rb else (rb, ra)
            rel.setdefault(key, []).extend(cs)
            for c in cs:
                if c.kind == "round":
                    shaft_root[id(c)] = ra if c.shaft == 0 else rb
        return rel

    # 1. fasteners glue what they touch; touching pairs that nothing can move are one body
    for k, cs in C.items():
        if (kinds[k[0]] == "fastener" or kinds[k[1]] == "fastener") and any(c.touch for c in cs):
            join(*k, force=True)
    for k, cs in C.items():
        if "fastener" in (kinds[k[0]], kinds[k[1]]):
            continue
        m = motion(cs)
        if kin(m):
            forbid(uf.find(k[0]), uf.find(k[1]))
    for k, cs in C.items():
        if "fastener" in (kinds[k[0]], kinds[k[1]]):
            continue
        if motion([c for c in cs if c.touch]).cls == "fixed":
            join(*k)
    # a body of fasteners only (a bolt with its nut in clearance holes, nothing touching) holds what it passes
    # through: it joins the non-fastener part it shares the most contact with
    for k in C:                                      # a bolt, its washer and its nut are one thing
        if kinds[k[0]] == "fastener" and kinds[k[1]] == "fastener":
            join(*k, force=True)
    by_part = {}
    for k, cs in C.items():
        a_ = sum(c.area for c in cs)
        by_part.setdefault(k[0], []).append((k[1], a_))
        by_part.setdefault(k[1], []).append((k[0], a_))
    roots_f = {}
    for i in range(n):
        roots_f.setdefault(uf.find(i), []).append(i)
    for r, mem in roots_f.items():
        if not all(kinds[i] == "fastener" for i in mem):
            continue
        best, ba = None, 0.0
        for i in mem:
            for o, a_ in by_part.get(i, ()):
                if kinds[o] != "fastener" and a_ > ba:
                    best, ba = o, a_
        if best is not None:
            join(r, best, force=True)
    rails = {}
    if names:                                        # a carriage on a rail: never glued to it
        guided = set()                               # rails with a clearance to a carriage: geometry decides
        for k, cs in C.items():
            if {kinds[k[0]], kinds[k[1]]} == {"rail", "carriage"} and any(not c.touch for c in cs):
                guided.update(k)
        for k in C:
            if {kinds[k[0]], kinds[k[1]]} == {"rail", "carriage"}:
                r = k[0] if kinds[k[0]] == "rail" else k[1]
                if r in guided:
                    continue
                d = np.zeros(3)
                d[int(np.argmax(hi[r] - lo[r]))] = 1.0
                rails[k] = d
                forbid(uf.find(k[0]), uf.find(k[1]))
    if names:                                        # a tool in its holder's bore is clamped
        for k, cs in C.items():
            if "tool" in (kinds[k[0]], kinds[k[1]]) and motion(cs).cls == "cyl":
                join(*k, force=True)
    # 2. pins: a body whose contacts are all round, on one line, with two or more bodies -> the one it overlaps most
    for _ in range(2):
        rel = relations()
        by = {}
        for k, cs in rel.items():
            by.setdefault(k[0], []).append((k[1], cs))
            by.setdefault(k[1], []).append((k[0], cs))
        roots = [uf.find(i) for i in range(n)]
        round_of = {}                                # root -> its round contacts with other bodies (k, c)
        for k_, cs_ in C.items():
            r0, r1 = roots[k_[0]], roots[k_[1]]
            if r0 != r1:
                for c in cs_:
                    if c.kind == "round":
                        round_of.setdefault(r0, []).append((True, c))
                        round_of.setdefault(r1, []).append((False, c))
        for r, nb in by.items():
            if uf.find(r) != r or len(nb) < 2:
                continue
            allc = [c for _, cs in nb for c in cs]
            if any(c.kind != "round" for c in allc) or not _coaxial(allc):
                continue
            # a pin is the shaft in every one of its contacts (a telescopic stage is a shaft in one, a bore in the next)
            if r != roots[r] or any(first != (c.shaft == 0) for first, c in round_of.get(r, ())):
                continue
            best = max(nb, key=lambda x: (round(sum(c.length for c in x[1]), 1), vol_of(uf.find(x[0]))))[0]
            join(r, best, force=True)
    # 3. bodies resting on each other (one flat contact) or fixed by close fits: biggest contact first
    #    (a pair held only by clearances – nothing touching – is judged last: once the touching parts are together,
    #    the two rails of a slide hold it from both sides, while one rail alone would look like a corner)
    for clear_too in (False, True, False):
        for _ in range(6):
            rel = relations()
            Mb = {k: motion(v) for k, v in rel.items()}
            for k, m in Mb.items():
                if kin(m):
                    forbid(*k)
            merged = False
            for k, m in sorted(Mb.items(), key=lambda kv: -kv[1].area):
                if m.cls not in ("fixed", "plane"):
                    continue
                if not clear_too and not any(c.touch for c in rel[k]):
                    continue
                if join(*k):
                    merged = True
            if not merged:
                break

    def edges_now():
        roots = sorted({uf.find(i) for i in range(n)})
        idx = {r: k for k, r in enumerate(roots)}
        bodies = [[] for _ in roots]
        for i in range(n):
            bodies[idx[uf.find(i)]].append(i)
        E = []
        for k, cs in relations().items():
            a, b = idx[k[0]], idx[k[1]]
            m = motion(cs)
            rounds = [c for c in cs if c.kind == "round"]
            sh = idx.get(shaft_root.get(id(rounds[0]))) if rounds else None
            if m.cls == "cyl":
                rs = sorted(c.r for c in rounds)
                radii = [r_ for i_, r_ in enumerate(rs) if i_ == 0 or r_ - rs[i_ - 1] > 1.0]
                nm = {kinds[i] for i in bodies[a] + bodies[b]} if names else set()
                if len(radii) >= 2:
                    E.append((a, b, "slide", m.d, m.o, "a rod and a piston on one axis (two radii)", sh, 2))
                elif "rod" in nm and not ({"shaft", "bearing"} & nm):
                    E.append((a, b, "slide", m.d, m.o, "names: rod / piston", sh, 1))
                else:
                    E.append((a, b, "turn", m.d, m.o, "a shaft in a bore", sh, 1))
            elif m.cls == "slide":
                E.append((a, b, "slide", m.d, m.o, "a guide: held across, free along", sh, 0))
            elif m.cls == "turn":
                E.append((a, b, "turn", m.d, m.o, "a pin / shaft with shoulders", sh, 1))
        if names:
            for k, d in rails.items():
                a, b = idx[uf.find(k[0])], idx[uf.find(k[1])]
                if a != b and not any({e[0], e[1]} == {a, b} for e in E):
                    E.append((a, b, "slide", d, None, "names: rail + carriage", None, 0))
        return roots, bodies, E

    # 4. a turn about the axis of a cylinder's slide is its thread (a rod eye on its rod): one body
    for _ in range(3):
        roots, bodies, E = edges_now()
        # (a telescopic stage differs: it is the shaft in one and the bore in the next)
        slides = [e for e in E if e[7] == 2 and e[6] is not None]
        done = False
        for e in E:
            if e[7] != 1 or e[4] is None or e[6] is None:
                continue
            for s_ in slides:
                shared = {s_[0], s_[1]} & {e[0], e[1]}
                if shared and s_[6] in shared and e[6] == s_[6] and _same_line(e[3], e[4], s_[3], s_[4]):
                    join(roots[e[0]], roots[e[1]], force=True)
                    done = True
                    break
        if not done:
            break
    # 5. bodies that touch nothing: the nearest body
    roots, bodies, E = edges_now()
    touched = set()
    for k in relations():
        touched.update(k)
    floating = [r for r in roots if r not in touched]
    members = {r: bodies[k] for k, r in enumerate(roots)}
    if len(roots) > 1:
        blo = {r: lo[members[r]].min(0) for r in roots}          # each body's box, once
        bhi = {r: hi[members[r]].max(0) for r in roots}
        fl = set(floating)
        fixed_roots = [q for q in roots if q not in fl] or list(roots)   # none touches another: the nearest of all
        QL = np.array([blo[q] for q in fixed_roots])
        QH = np.array([bhi[q] for q in fixed_roots])
        pos_of = {q: k for k, q in enumerate(fixed_roots)}
        for r in sorted(floating, key=lambda q: vol_of(q)):           # smallest first
            if uf.find(r) != r:
                continue
            gap = np.maximum(0, np.maximum(QL - bhi[r], blo[r] - QH))
            g2 = np.einsum("ij,ij->i", gap, gap)
            if r in pos_of:
                g2[pos_of[r]] = np.inf
            best = fixed_roots[int(np.argmin(g2))]
            if np.isfinite(g2.min()):
                join(r, best, force=True)
    roots, bodies, edges = edges_now()
    bvol = np.array([vol[b].sum() for b in bodies])
    base = int(np.argmax(bvol))
    # breadth-first from the base of each group of bodies joined by joints (a file may hold several machines)
    adj = {}
    for e_i, e in enumerate(edges):
        adj.setdefault(e[0], []).append((e[1], e_i))
        adj.setdefault(e[1], []).append((e[0], e_i))
    seen, parent_edge, order = set(), {}, []
    for start in sorted(range(len(bodies)), key=lambda k: -bvol[k]):
        if start in seen:
            continue
        seen.add(start)
        order.append(start)
        queue = [start]
        while queue:
            x = queue.pop(0)
            for y, e_i in sorted(adj.get(x, []), key=lambda t_: -bvol[t_[0]]):
                if y not in seen:
                    seen.add(y)
                    parent_edge[y] = (x, e_i)
                    order.append(y)
                    queue.append(y)
    children = {}
    for y, (x, _) in parent_edge.items():
        children.setdefault(x, []).append(y)

    def subtree(y):
        out, st = [], [y]
        while st:
            z = st.pop()
            out.extend(bodies[z])
            st.extend(children.get(z, []))
        return out

    joints = []
    tree_edges = {e_i for _, e_i in parent_edge.values()}
    for y, (x, e_i) in parent_edge.items():
        e = edges[e_i]
        joints.append(Joint(e[2], x, y, e[3], e[4], subtree(y), False, e[5]))
    pos = {b: k for k, b in enumerate(order)}
    for e_i, e in enumerate(edges):
        if e_i not in tree_edges:
            a, b = (e[0], e[1]) if pos[e[0]] < pos[e[1]] else (e[1], e[0])
            joints.append(Joint(e[2], a, b, e[3], e[4], list(bodies[b]), True, e[5]))

    def up(z):
        path = [z]
        while z in parent_edge:
            z = parent_edge[z][0]
            path.append(z)
        return path

    loops = []
    for j_i, j in enumerate(joints):
        if not j.loop:
            continue
        pa, pb = up(j.a), up(j.b)
        common = next((z for z in pa if z in pb), None)
        if common is None:
            continue
        cyc = pa[:pa.index(common)] + pb[:pb.index(common)]
        ks = [jj for jj, J in enumerate(joints) if not J.loop and J.b in cyc] + [j_i]
        kinds_ = [joints[x].kind for x in ks]
        loops.append({"kind": "cylinder" if kinds_.count("slide") == 1 and len(ks) <= 4 else "mechanism",
                      "joints": ks})
    t["bodies+joints"] = time.perf_counter() - t2
    t["total"] = time.perf_counter() - t0
    return Result(bodies, base, joints, loops, t, len(pairs), sum(len(v) for v in C.values()), len(floating))
