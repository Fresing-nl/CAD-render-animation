"""Study 0599 prototype: work clothes and PPE made in code for ANY figure on the person's rig (NumPy only, no Blender).

The idea: **measure the figure, then tailor on the measure.** ``Body`` takes a figure's points in the rig's rest pose
(today's lofted person, 0303's low-poly mannequin, a scanned body fitted to the rig – or a pack person on the rig
contract) with each point's main bone, and reads off rings: the trunk by height (half-width, front, back), every limb
along its bone, the head, the feet. ``Kit`` then builds each item on those rings – so one maker dresses all looks:

  hard hat (site: peak + brim; height: no peak) with a chin strap · safety glasses · ear defenders (on the helmet or
  a headband) · hi-vis vest with two bands round the body and two over the shoulders (an EN ISO 20471 look) ·
  coverall as its own shell (ease, folds, collar, zip, pockets, bands) · offshore survival suit (bulky shell, seals,
  hood roll) · inflatable life jacket (horseshoe) · safety boots (toe cap, sole, heel, shaft) · glove cuffs · a
  full-body fall-arrest harness (shoulder straps, chest strap, belt, leg loops, back D-ring) with a lanyard, energy
  absorber and scaffold hook.

Everything is lofts: rings of points, every ring with an **anchor** on a bone's axis, so ``core/person_rig.bind``
gives the weights exactly as for today's person (rigid items sit on one bone). ``low=True`` makes each item from a few
flat-sided rings (the low-poly look's colour blocks). Colours are roles ("ppe_vest", "ppe_band" …): the scheme is a
setting, not a rule (hard-hat colours differ per company and country).

Figure space: metres of this person, z up, the figure faces -y, its left at +x.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from fresing_render.core import person_rig as R          # noqa: E402

BI = {b: i for i, b in enumerate(R.BONES)}
TORSO = ("pelvis", "spine", "chest", "neck")
ITEMS = ("coverall", "suit", "vest", "hat", "chinstrap", "glasses", "ears", "boots", "gloves", "harness", "lanyard",
         "lifejacket")

# colour schemes: role -> sRGB. A scheme is a setting per outfit / company.
SCHEMES = {
    "OFFSHORE": dict(coverall=(0.93, 0.36, 0.05), trim=(0.12, 0.13, 0.16), vest=(0.93, 0.36, 0.05), hat=(0.93, 0.93, 0.9),
                     suit=(0.95, 0.42, 0.04), suit_dark=(0.07, 0.07, 0.08), lifejacket=(0.75, 0.06, 0.05)),
    "SITE_YELLOW": dict(coverall=(0.13, 0.17, 0.27), trim=(0.08, 0.1, 0.16), vest=(0.80, 0.95, 0.05),
                        hat=(0.98, 0.78, 0.06), suit=(0.98, 0.80, 0.05), suit_dark=(0.07, 0.07, 0.08),
                        lifejacket=(0.1, 0.12, 0.2)),
    "VISITOR": dict(coverall=(0.30, 0.33, 0.38), trim=(0.2, 0.22, 0.26), vest=(0.98, 0.45, 0.05), hat=(0.15, 0.35, 0.75),
                    suit=(0.95, 0.42, 0.04), suit_dark=(0.07, 0.07, 0.08), lifejacket=(0.75, 0.06, 0.05)),
    "WORKSHOP_GREEN": dict(coverall=(0.10, 0.30, 0.20), trim=(0.07, 0.2, 0.14), vest=(0.80, 0.95, 0.05),
                           hat=(0.15, 0.55, 0.25), suit=(0.95, 0.42, 0.04), suit_dark=(0.07, 0.07, 0.08),
                           lifejacket=(0.75, 0.06, 0.05)),
}
FIXED = dict(band=(0.80, 0.81, 0.82), boots=(0.06, 0.055, 0.05), toecap=(0.16, 0.15, 0.14), sole=(0.03, 0.03, 0.03),
             gloves=(0.55, 0.50, 0.38), cuff=(0.25, 0.25, 0.27), frame=(0.05, 0.05, 0.06), lens=(0.75, 0.85, 0.9),
             ears=(0.85, 0.12, 0.08), earband=(0.06, 0.06, 0.07), strap=(0.08, 0.08, 0.09), webbing=(0.10, 0.11, 0.13),
             webbing2=(0.85, 0.55, 0.05), metal=(0.62, 0.63, 0.65), lanyard=(0.80, 0.12, 0.10), absorber=(0.1, 0.1, 0.11),
             seal=(0.05, 0.05, 0.055), zip=(0.07, 0.07, 0.08), toggle=(0.95, 0.85, 0.1))


def colours(scheme: str = "OFFSHORE", **over) -> dict:
    """role -> sRGB for a scheme; ``over``: single roles changed (hat=(…) for a company's hard-hat colour)."""
    c = dict(FIXED)
    c.update(SCHEMES[scheme])
    c.update(over)
    return c


# ---------------------------------------------------------------------------
# measuring a figure
# ---------------------------------------------------------------------------


def _fill(a):
    """NaNs of a 1-D array filled from their neighbours (ends: the nearest value)."""
    a = np.asarray(a, float).copy()
    ok = ~np.isnan(a)
    if not ok.any():
        return np.zeros_like(a)
    idx = np.arange(len(a))
    a[~ok] = np.interp(idx[~ok], idx[ok], a[ok])
    return a


def _avg(a, rounds=1):
    a = np.asarray(a, float).copy()
    for _ in range(rounds):
        b = a.copy()
        b[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4
        a = b
    return a


class Body:
    """A figure in the rig's rest pose, measured: ``verts`` (n, 3), ``dom`` = each point's main bone (index into
    ``person_rig.BONES``). Works on any look."""

    NZ = 40

    def __init__(self, fig: R.Figure, verts, dom):
        self.fig = fig
        self.k = fig.k
        self.v = np.asarray(verts, float)
        self.dom = np.asarray(dom, int)
        self._torso()
        self.limbs = {b: self._limb(b) for b in R.BONES if b[2:] in ("arm", "forearm", "thigh", "shin")}
        self.limbs["neck"] = self._limb("neck")
        self._head()

    # -- the trunk: rings by height ------------------------------------------------------------------------------
    def _torso(self):
        k, fk = self.k, self.fig.rest_fk
        sel = np.isin(self.dom, [BI[b] for b in TORSO])
        for sd in "lr":                                           # the shoulder caps belong to the trunk's outline
            h, _R, t = fk[f"{sd}_arm"]
            d = (t - h) / np.linalg.norm(t - h)
            u = (self.v - h) @ d
            sel |= (self.dom == BI[f"{sd}_arm"]) & (u < 0.05 * k)
            h, _R, t = fk[f"{sd}_thigh"]                           # and the hips down to the crotch
            sel |= (self.dom == BI[f"{sd}_thigh"]) & (self.v[:, 2] > fk["pelvis"][0][2] - 0.07 * k)
        p = self.v[sel]
        self.z0, self.z1 = fk["pelvis"][0][2] - 0.07 * k, fk["neck"][0][2] + 0.01 * k
        zs = np.linspace(self.z0, self.z1, self.NZ)
        rx, yf, yb = (np.full(self.NZ, np.nan) for _ in range(3))
        half = 0.018 * k
        for i, z in enumerate(zs):
            q = p[np.abs(p[:, 2] - z) < half]
            if len(q) >= 3:
                rx[i], yf[i], yb[i] = np.abs(q[:, 0]).max(), q[:, 1].min(), q[:, 1].max()
        self.tz = zs
        sc = np.ones(self.NZ)                                     # how far the points reach past the superellipse
        for i, z in enumerate(zs):
            q = p[np.abs(p[:, 2] - z) < half]
            if len(q) >= 3 and rx[i] > 1e-6 and yb[i] - yf[i] > 1e-6:
                cy, ry = (yf[i] + yb[i]) / 2, (yb[i] - yf[i]) / 2
                e = (np.abs(q[:, 0] / rx[i]) ** 2.4 + np.abs((q[:, 1] - cy) / ry) ** 2.4) ** (1 / 2.4)
                sc[i] = max(1.0, float(e.max()))
        sc2 = np.maximum(sc, np.maximum(np.roll(sc, 1), np.roll(sc, -1)))
        sc2[0], sc2[-1] = max(sc[0], sc[1]), max(sc[-1], sc[-2])
        sc = np.minimum(_avg(sc2, 1), 1.25)
        rx, yf, yb = _fill(rx), _fill(yf), _fill(yb)
        cy, ry = (yf + yb) / 2, (yb - yf) / 2 * sc
        self.trx, self.tyf, self.tyb = _avg(rx * sc, 2), _avg(cy - ry, 2), _avg(cy + ry, 2)
        self.armpit = fk["l_arm"][0][2] - 0.075 * k              # where the arm leaves the trunk
        self.waist = fk["spine"][0][2] + 0.03 * k
        self.arm_x = abs(fk["l_arm"][0][0])

    def torso_at(self, z):
        """(half-width, centre y, half-depth) of the trunk at height z."""
        rx = float(np.interp(z, self.tz, self.trx))
        yf = float(np.interp(z, self.tz, self.tyf))
        yb = float(np.interp(z, self.tz, self.tyb))
        return rx, (yf + yb) / 2, (yb - yf) / 2

    def torso_ring(self, z, off=0.0, n=28, power=2.4, clamp=None):
        rx, cy, ry = self.torso_at(z)
        out = np.zeros((n, 3))
        for i in range(n):
            a = 2 * math.pi * i / n
            ca, sa = math.cos(a), math.sin(a)
            ca = math.copysign(abs(ca) ** (2 / power), ca)
            sa = math.copysign(abs(sa) ** (2 / power), sa)
            x = (rx + off) * ca
            if clamp is not None:
                x = max(-clamp, min(clamp, x))
            out[i] = (x, cy + (ry + off) * sa, z)
        return out

    def torso_pt(self, x, z, front=True, off=0.0, power=2.4):
        """The point of the trunk's surface (+ off) at side position x and height z, front or back; its outward
        normal."""
        rx, cy, ry = self.torso_at(z)
        a, b = rx + off, ry + off
        u = min(0.985, abs(x) / a)
        w = (1 - u ** power) ** (1 / power)
        y = cy + (-b if front else b) * w
        # the normal of the superellipse |x/a|^p + |y/b|^p = 1
        nx = math.copysign(u ** (power - 1) / a, x) if x else 0.0
        ny = (-1 if front else 1) * w ** (power - 1) / b
        nrm = np.array((nx, ny, 0.0))
        return np.array((x, y, z)), nrm / np.linalg.norm(nrm)

    def shoulder_z(self, x, off=0.0):
        """How high the trunk reaches at side position x (where a strap goes over the shoulder)."""
        for i in range(self.NZ - 1, -1, -1):
            if self.trx[i] + off >= abs(x) / 0.97:
                return float(self.tz[i])
        return float(self.tz[self.NZ // 2])

    # -- a limb: rings along its bone ------------------------------------------------------------------------------
    def _limb(self, bone, nt=15):
        h, Rm, t = self.fig.rest_fk[bone]
        ln = float(np.linalg.norm(t - h))
        d = (t - h) / ln
        X = Rm[:, 0] - d * float(Rm[:, 0] @ d)
        X /= np.linalg.norm(X)
        Y = np.cross(d, X)
        if float(Y @ Rm[:, 1]) < 0:
            Y = -Y
        p = self.v[self.dom == BI[bone]] - h
        u, px, py = p @ d / ln, p @ X, p @ Y
        ts = np.linspace(0.0, 1.0, nt)
        out = np.full((nt, 4), np.nan)                         # rx, ry, dx, dy
        for i, tt in enumerate(ts):
            q = np.abs(u - tt) < 0.07
            if q.sum() >= 3:
                x0, x1, y0, y1 = px[q].min(), px[q].max(), py[q].min(), py[q].max()
                out[i] = ((x1 - x0) / 2, (y1 - y0) / 2, (x0 + x1) / 2, (y0 + y1) / 2)
        st = np.stack([_avg(_fill(out[:, j]), 1) for j in range(4)], axis=1)
        return dict(h=h, d=d, ln=ln, X=X, Y=Y, ts=ts, st=st)

    def limb_at(self, bone, t):
        L = self.limbs[bone]
        return [float(np.interp(t, L["ts"], L["st"][:, j])) for j in range(4)]

    def limb_ring(self, bone, t, off=0.0, n=20, scale=1.0, rmin=0.0, shift=(0.0, 0.0), centre=1.0):
        L = self.limbs[bone]
        rx, ry, dx, dy = self.limb_at(bone, t)
        rx, ry = max(rx * scale + off, rmin), max(ry * scale + off, rmin)
        c = L["h"] + L["d"] * (L["ln"] * t) + L["X"] * (dx * centre + shift[0]) + L["Y"] * (dy * centre + shift[1])
        a = 2 * math.pi * np.arange(n) / n
        return c + np.outer(np.cos(a) * rx, L["X"]) + np.outer(np.sin(a) * ry, L["Y"])

    def limb_axis(self, bone, t):
        L = self.limbs[bone]
        return L["h"] + L["d"] * (L["ln"] * t)

    # -- head and feet -----------------------------------------------------------------------------------------------
    def _head(self):
        k, fk = self.k, self.fig.rest_fk
        h, _R, t = fk["head"]
        p = self.v[(self.dom == BI["head"]) & (self.v[:, 2] > h[2] + 0.02 * k)]
        self.head_top = float(p[:, 2].max())
        up = p[p[:, 2] > h[2] + 0.09 * k]                         # the skull above the jaw
        self.head_hx = float(np.abs(up[:, 0]).max())
        self.head_yf, self.head_yb = float(up[:, 1].min()), float(up[:, 1].max())
        self.head_cy = (self.head_yf + self.head_yb) / 2
        self.head_ry = (self.head_yb - self.head_yf) / 2
        self.eye_z = h[2] + 0.47 * (t[2] - h[2])
        eye = p[np.abs(p[:, 2] - self.eye_z) < 0.012 * k]
        mid = eye[np.abs(eye[:, 0]) < 0.045 * k]
        self.eye_yf = float(mid[:, 1].min()) if len(mid) else self.head_yf
        self.eye_hx = float(np.abs(eye[:, 0]).max()) if len(eye) else self.head_hx
        jaw = p[p[:, 2] < h[2] + 0.05 * k]
        self.chin_z = float(h[2] + 0.0 * k)
        self.chin_y = float(jaw[:, 1].min()) if len(jaw) else self.head_yf
        self.ear_z = h[2] + 0.44 * (t[2] - h[2])

    def foot(self, side):
        """(heel y, toe y, half-width, centre x, top z over the instep) of a foot standing on z = 0."""
        fk = self.fig.rest_fk
        h = fk[f"{side}_foot"][0]
        p = self.v[(self.dom == BI[f"{side}_foot"]) | ((self.dom == BI[f"{side}_shin"]) & (self.v[:, 2] < 0.1 * self.k))]
        p = p[np.abs(p[:, 0] - h[0]) < 0.09 * self.k]
        return dict(heel=float(p[:, 1].max()), toe=float(p[:, 1].min()), w=float((p[:, 0].max() - p[:, 0].min()) / 2),
                    cx=float((p[:, 0].max() + p[:, 0].min()) / 2), ankle=h)


# ---------------------------------------------------------------------------
# the kit: lofts with anchors
# ---------------------------------------------------------------------------


def _path_frames(pts, normals):
    """Unit tangents and side vectors of a path with given surface normals."""
    pts = np.asarray(pts, float)
    tg = np.gradient(pts, axis=0)
    tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-9)
    nrm = np.asarray(normals, float)
    nrm = nrm - tg * np.sum(nrm * tg, axis=1, keepdims=True)
    nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-9)
    side = np.cross(tg, nrm)
    return tg, nrm, side


def _resample(pts, n):
    pts = np.asarray(pts, float)
    s = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))])
    u = np.linspace(0, s[-1], n)
    return np.stack([np.interp(u, s, pts[:, j]) for j in range(3)], axis=1)


def _soft(pts, rounds=2, closed=False):
    p = np.asarray(pts, float).copy()
    for _ in range(rounds):
        q = p.copy()
        if closed:
            q = (np.roll(p, 1, axis=0) + 2 * p + np.roll(p, -1, axis=0)) / 4
        else:
            q[1:-1] = (p[:-2] + 2 * p[1:-1] + p[2:]) / 4
        p = q
    return p


class Kit:
    """Collects the items' meshes. ``mesh()`` -> dict(verts, faces, mat, materials, W, item, smooth)."""

    def __init__(self, body: Body, low: bool = False, seed: int = 1):
        self.b, self.fig, self.k, self.low = body, body.fig, body.k, low
        self.v, self.f, self.m, self.fi, self.fs = [], [], [], [], []
        self.anchor, self.group, self.rigid = [], [], []
        self.mats: list = []
        self.items: list = []
        self._g = 0
        self.n = 0
        self.rng = np.random.default_rng(seed)
        self.item = "?"
        self.base = 0.0              # how far the clothes stand off the measured body (a shell worn under an item)

    # -- adding geometry --------------------------------------------------------------------------------------------
    def _mat(self, role):
        name = "ppe_" + role
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def loft(self, role, rings, caps=True, closed=True, anchors=None, bone=None, smooth=True, paint=None):
        """Rings (m x n x 3). ``anchors``: (m, 3) one per ring (default: the ring's centre); ``bone``: rigid on it;
        ``paint(row, column)`` -> another role for that face, or None."""
        rings = np.asarray(rings, float)
        m, n, _ = rings.shape
        mi = self._mat(role)
        if self.item not in self.items:
            self.items.append(self.item)
        it = self.items.index(self.item)
        v0 = self.n
        self.v.append(rings.reshape(-1, 3))
        anc = rings.mean(axis=1) if anchors is None else np.asarray(anchors, float)
        self.anchor.append(np.repeat(anc, n, axis=0))
        self.group += [self._g] * (m * n)
        self.rigid += [BI[bone] if bone else -1] * (m * n)
        self._g += 1
        self.n += m * n
        cols = n if closed else n - 1
        for j in range(m - 1):
            for i in range(cols):
                a, b = v0 + j * n + i, v0 + j * n + (i + 1) % n
                other = paint(j, i) if paint else None
                self._face((a, b, b + n, a + n), self._mat(other) if other else mi, it, smooth)
        if caps and closed:
            self._face(tuple(v0 + i for i in reversed(range(n))), mi, it, smooth)
            self._face(tuple(v0 + (m - 1) * n + i for i in range(n)), mi, it, smooth)

    def _face(self, f, mi, it, smooth):
        self.f.append(f)
        self.m.append(mi)
        self.fi.append(it)
        self.fs.append(smooth)

    def ribbon(self, role, pts, normals, width, thick=0.003, closed=False, anchors=None, bone=None, n=None,
               lift=0.0, smooth=True):
        """A flat strap along a path lying on a surface (its outward ``normals``)."""
        pts = np.asarray(pts, float)
        _tg, nrm, side = _path_frames(pts, normals)
        w, t = width / 2, thick
        rings = np.stack([pts + nrm * lift - side * w, pts + nrm * (lift + t) - side * w,
                          pts + nrm * (lift + t) + side * w, pts + nrm * lift + side * w], axis=1)
        if closed:
            rings = np.concatenate([rings, rings[:1]])
            anchors = None if anchors is None else np.concatenate([anchors, anchors[:1]])
        self.loft(role, rings, caps=not closed, anchors=anchors, bone=bone, smooth=smooth)

    def tube(self, role, pts, r, n=8, anchors=None, bone=None, caps=True):
        pts = np.asarray(pts, float)
        tg = np.gradient(pts, axis=0)
        tg /= np.maximum(np.linalg.norm(tg, axis=1, keepdims=True), 1e-9)
        ref = np.array((0.0, 0.0, 1.0))
        rings = []
        u = np.cross(tg[0], ref)
        if np.linalg.norm(u) < 1e-3:
            u = np.cross(tg[0], np.array((1.0, 0, 0)))
        u /= np.linalg.norm(u)
        for i in range(len(pts)):
            u = u - tg[i] * float(u @ tg[i])
            u /= np.linalg.norm(u)
            w = np.cross(tg[i], u)
            a = 2 * math.pi * np.arange(n) / n
            rings.append(pts[i] + np.outer(np.cos(a) * r, u) + np.outer(np.sin(a) * r, w))
        self.loft(role, np.asarray(rings), caps=caps, anchors=anchors, bone=bone)

    def ball(self, role, c, rx, ry, rz, n=12, bone=None, frame=None, lat_from=-90.0):
        Rm = np.eye(3) if frame is None else np.asarray(frame)
        m = max(3, n // 2)
        lo = math.radians(lat_from)
        rings = []
        for j in range(m + 1):
            lat = lo + (math.pi / 2 - lo) * j / m
            lat = min(lat, math.pi / 2 - 0.02)
            if j == 0 and lat_from <= -90:
                lat = -math.pi / 2 + 0.02
            a = 2 * math.pi * np.arange(n) / n
            loc = np.stack([rx * math.cos(lat) * np.cos(a), ry * math.cos(lat) * np.sin(a),
                            np.full(n, rz * math.sin(lat))], axis=1)
            rings.append(np.asarray(c) + loc @ Rm.T)
        self.loft(role, np.asarray(rings), bone=bone)

    def box(self, role, c, X, Y, Z, sx, sy, sz, bone=None, anchors=None):
        """A small block centred on c (buckles, the absorber pack)."""
        ring = lambda dz: np.array([c + X * (a * sx / 2) + Y * (b * sy / 2) + Z * dz for a, b in
                                    ((-1, -1), (1, -1), (1, 1), (-1, 1))])
        rings = np.stack([ring(-sz / 2), ring(sz / 2)])
        anc = None if anchors is None else np.stack([anchors, anchors])
        self.loft(role, rings, bone=bone, anchors=anc, smooth=False)

    # -- anchors -----------------------------------------------------------------------------------------------------
    def _spine(self, z):
        """A point of the trunk's axis at height z (what a trunk item's ring moves with)."""
        return np.array((0.0, 0.0, float(z)))

    def _folds(self, m, n, strength, seed):
        """(m, n) radial offsets in metres: creases running round a tube, a little slanted."""
        if self.low or strength <= 0:
            return np.zeros((m, n))
        rng = np.random.default_rng(seed)
        s = np.linspace(0, 1, m)[:, None]
        a = (2 * math.pi * np.arange(n) / n)[None, :]
        out = np.zeros((m, n))
        for _ in range(7):
            f = rng.uniform(2.0, 9.0)                          # creases per piece
            g = int(rng.integers(0, 3)) * (1 if rng.random() < 0.5 else -1)
            ph, ph2 = rng.uniform(0, 2 * math.pi, 2)
            amp = rng.uniform(0.4, 1.0)
            out += amp * np.sin(2 * math.pi * f * s + g * a + ph) * (0.6 + 0.4 * np.sin(a + ph2))
        return out / 3.2 * strength

    def trunk_rings(self, zs, off, n, arm_cut=None, power=2.4, yoke=True, neck=0.016):
        """A garment's trunk: a ring per height of ``zs`` standing ``off`` (a number or one per height) off the
        measured trunk; above the armpit cut in to the shoulder joint + ``arm_cut`` (the armhole); ``yoke``: two more
        rings that close in over the shoulders to the neck. -> (rings, heights)."""
        b, k, fk = self.b, self.k, self.fig.rest_fk
        zs = np.asarray(zs, float)
        off = np.broadcast_to(np.asarray(off, float), zs.shape)
        rings = []
        for z, o in zip(zs, off):
            cl = None
            if arm_cut is not None and z > b.armpit - 0.03 * k:
                u = min(1.0, (z - (b.armpit - 0.03 * k)) / (0.07 * k))
                u = u * u * (3 - 2 * u)
                rx, xa = b.torso_at(z)[0] + o, b.arm_x + arm_cut
                cl = rx + (xa - rx) * u if rx > xa else None
            rings.append(b.torso_ring(z, o, n, power=power, clamp=cl))
        zz = list(zs)
        if yoke:
            nh = fk["neck"][0]
            rn = max(b.limb_at("neck", 0.2)[:2]) + neck * k
            a = 2 * math.pi * np.arange(n) / n
            zn = nh[2] + 0.022 * k
            top = np.stack([rn * np.cos(a), nh[1] + 0.004 * k + rn * np.sin(a), np.full(n, zn)], axis=1)
            last = rings[-1]
            if self.base:                                                     # over a shell: a soft slope
                mid = last * 0.5 + top * 0.5
                mid[:, 2] = last[:, 2] + (zn - last[:, 2]) * 0.62
            else:                                                             # on the body itself: up first, then in
                mid = last * 0.42 + top * 0.58
                mid[:, 2] = last[:, 2] + (zn - last[:, 2]) * 0.95 + 0.006 * k
                top = top + np.array((0.0, 0.0, 0.008 * k))
            rings += [mid, top]
            zz += [float(mid[:, 2].mean()), zn]
        return np.asarray(rings), np.asarray(zz)

    # -- shells: coverall and survival suit ----------------------------------------------------------------------------
    def shell(self, role, ease=0.016, folds=0.004, bands=None, suit=False, trim="trim", pockets=True):
        """A one-piece suit as its own shell round the measured body: trunk, sleeves, legs, collar."""
        b, k, low = self.b, self.k, self.low
        n = 8 if low else 28
        nl = 6 if low else 20
        ease, folds = ease * k, folds * k
        fk = self.fig.rest_fk
        # trunk: crotch to the base of the neck; a little cinched at the waist, loose over the belly and chest
        zs = np.linspace(b.z0 + 0.012 * k, fk["l_arm"][0][2] + 0.03 * k, 7 if low else 44)
        wz = np.exp(-((zs - b.waist) / (0.05 * k)) ** 2)
        off = ease * (1.25 - 0.55 * wz)
        self.base = ease * 1.25
        rings, zz = self.trunk_rings(zs, off, n, arm_cut=0.012 * k + ease * 0.5, neck=0.02 if suit else 0.012)
        fo = self._folds(len(zs), n, folds * 0.8, 11) * (0.35 + 0.9 * wz)[:, None]
        for i, z in enumerate(zs):
            c = np.array((0.0, b.torso_at(z)[1], z))
            d = rings[i] - c
            d /= np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-9)
            rings[i] = rings[i] + d * fo[i][:, None]
        rings[0] = rings[0] * 0.55 + rings[0].mean(axis=0) * 0.45         # closing under the crotch
        self.loft(role, rings, anchors=np.array([self._spine(z) for z in zz]))
        # collar
        nk = fk["neck"]
        cz = np.linspace(-0.25, 0.42 if not suit else 0.75, 3 if low else 5)
        col = [b.limb_ring("neck", t, (0.011 + (0.012 if suit else 0.0)) * k * (1 + 0.25 * i / len(cz)), nl)
               for i, t in enumerate(cz)]
        self.loft(trim if not suit else "seal", np.asarray(col), caps=False)
        if suit and not low:                                             # the hood rolled down behind the neck
            hz = nk[0][2] + 0.02 * k
            path = [np.array((0.085 * k * math.sin(a), b.torso_at(hz)[1] + 0.07 * k + 0.05 * k * math.cos(a) * 0.0
                              + 0.035 * k * (1 - abs(math.sin(a))), hz + 0.012 * k)) for a in
                    np.linspace(-1.35, 1.35, 11)]
            self.tube(role, np.asarray(path), 0.03 * k, 10, anchors=np.array([self._spine(hz)] * 11))
        for sd in "lr":
            s = 1.0 if sd == "l" else -1.0
            # sleeve: shoulder to cuff, one tube over two bones
            ta = np.linspace(-0.06, 0.985, 4 if low else 26)
            tf = np.linspace(0.03, 0.93 if not suit else 0.97, 4 if low else 24)
            ring_a = [b.limb_ring(f"{sd}_arm", t, ease * (1.0 + 0.2 * min(1.0, max(0.0, (0.6 - t) / 0.5))) * (0.8 if suit else 1.0), nl, rmin=0.045 * k) for t in ta]
            fo_a = self._folds(len(ta), nl, folds, 21 + (sd == "r")) * (0.35 + 1.0 * np.clip((ta - 0.6) / 0.4, 0, 1))[:, None]
            fo_a += self._folds(len(ta), nl, folds * 0.8, 23) * np.clip((0.25 - ta) / 0.3, 0, 1)[:, None]
            ring_f = []
            for t in tf:
                e = ease * (1.0 if t < 0.8 else 1.0 - 0.75 * (t - 0.8) / 0.2)       # in to the cuff
                ring_f.append(b.limb_ring(f"{sd}_forearm", t, e, nl, rmin=0.03 * k))
            fo_f = self._folds(len(tf), nl, folds, 25 + (sd == "r")) * (0.35 + 1.0 * np.clip((0.4 - tf) / 0.4, 0, 1)
                                                                      + 0.8 * np.clip((tf - 0.72) / 0.2, 0, 1))[:, None]
            ra, rf = self._puff(np.asarray(ring_a), fo_a), self._puff(np.asarray(ring_f), fo_f)
            for i, t in enumerate(ta):                                            # the sleeve's head: smaller, lower,
                if t < 0.22:                                                      # into the shoulder (no pad)
                    u = 1.0 - (t + 0.06) / 0.28
                    c = ra[i].mean(axis=0)
                    ra[i] = c + (ra[i] - c) * (1.0 - 0.24 * u) + np.array((-0.034 * s * k, 0.0, -0.022 * k)) * u * u
            anc = [b.limb_axis(f"{sd}_arm", t) for t in ta] + [b.limb_axis(f"{sd}_forearm", t) for t in tf]
            self.loft(role, np.concatenate([ra, rf]), anchors=np.asarray(anc))
            if suit:                                                              # neoprene wrist seal
                self.loft("seal", np.asarray([b.limb_ring(f"{sd}_forearm", t, 0.004 * k, nl) for t in (0.94, 1.03)]),
                          anchors=np.asarray([b.limb_axis(f"{sd}_forearm", t) for t in (0.94, 1.03)]))
            # leg: hip to hem, one tube over two bones; straight from the knee down (a trouser leg, not a calf)
            tt = np.linspace(-0.07, 0.99, 4 if low else 34)
            tsn = np.linspace(0.03, 0.80 if not suit else 0.9, 4 if low else 28)
            knee = max(b.limb_at(f"{sd}_thigh", 0.95)[:2]) + ease
            ring_t = [b.limb_ring(f"{sd}_thigh", t, ease * (1.1 + 0.25 * min(1.0, max(0.0, (0.6 - t) / 0.5))), nl, rmin=knee) for t in tt]
            fo_t = self._folds(len(tt), nl, folds, 31 + (sd == "r")) * (0.3 + 1.0 * np.clip((tt - 0.65) / 0.35, 0, 1)
                                                                      + 0.9 * np.clip((0.22 - tt) / 0.25, 0, 1))[:, None]
            ring_s = [b.limb_ring(f"{sd}_shin", t, ease * 1.1, nl, rmin=knee * (0.97 - 0.1 * t), centre=1 - 0.5 * t)
                      for t in tsn]
            fo_s = self._folds(len(tsn), nl, folds * 1.2, 35 + (sd == "r")) * (0.3 + 0.9 * np.clip((0.3 - tsn) / 0.3, 0, 1)
                                                                             + 1.3 * np.clip((tsn - 0.55) / 0.25, 0, 1))[:, None]
            rt, rs = self._puff(np.asarray(ring_t), fo_t), self._puff(np.asarray(ring_s), fo_s)
            rt[0] = rt[0] + np.array((-0.012 * s * k, 0, 0.0))
            anc = [b.limb_axis(f"{sd}_thigh", t) for t in tt] + [b.limb_axis(f"{sd}_shin", t) for t in tsn]
            self.loft(role if not suit else role, np.concatenate([rt, rs]), anchors=np.asarray(anc))
            if suit:                                                              # dark reinforced lower leg
                tb = np.linspace(0.5, 0.92, 2 if low else 8)
                self.loft("suit_dark", np.asarray([b.limb_ring(f"{sd}_shin", t, ease * 1.1 + 0.004 * k, nl,
                                                               rmin=knee * (0.97 - 0.1 * t) + 0.004 * k,
                                                               centre=1 - 0.5 * t) for t in tb]), caps=False,
                          anchors=np.asarray([b.limb_axis(f"{sd}_shin", t) for t in tb]))
        self.base = ease * 1.25
        self._front_details(role, trim, suit, pockets)
        for where in (bands or ()):
            self.band(where, lift=0.0015 * k)

    @staticmethod
    def _puff(rings, fo):
        c = rings.mean(axis=1, keepdims=True)
        d = rings - c
        d /= np.maximum(np.linalg.norm(d, axis=2, keepdims=True), 1e-9)
        return rings + d * fo[:, :, None]

    def _front_details(self, role, trim, suit, pockets=True):
        b, k, fk = self.b, self.k, self.fig.rest_fk
        off = self.base + 0.0015 * k
        z0, z1 = fk["pelvis"][0][2] + 0.0 * k, fk["chest"][0][2] + 0.2 * k
        zs = np.linspace(z0, z1, 4 if self.low else 14)
        if suit:                                            # the diagonal waterproof zip, hip to shoulder
            xs = np.linspace(-0.07 * k, 0.085 * k, len(zs))
        else:
            xs = np.zeros(len(zs))
        pn = [b.torso_pt(x, z, True, off) for x, z in zip(xs, zs)]
        self.ribbon("zip", [p for p, _ in pn], [q for _, q in pn], 0.022 * k, 0.003 * k,
                    anchors=np.array([self._spine(z) for z in zs]))
        if not suit and not self.low and pockets:           # two chest pockets with a flap
            for s in (1.0, -1.0):
                zc = fk["chest"][0][2] + 0.085 * k
                zz = np.linspace(zc - 0.055 * k, zc + 0.055 * k, 5)
                pn = [b.torso_pt(0.088 * k * s, z, True, off) for z in zz]
                self.ribbon(trim, [p for p, _ in pn], [q for _, q in pn], 0.1 * k, 0.003 * k,
                            anchors=np.array([self._spine(z) for z in zz]))
                zz = np.linspace(zc + 0.03 * k, zc + 0.062 * k, 3)
                pn = [b.torso_pt(0.088 * k * s, z, True, off + 0.003 * k) for z in zz]
                self.ribbon(role, [p for p, _ in pn], [q for _, q in pn], 0.106 * k, 0.003 * k,
                            anchors=np.array([self._spine(z) for z in zz]))

    # -- reflective bands ----------------------------------------------------------------------------------------------
    def band(self, where, width=0.05, lift=0.002, role="band", extra=0.0):
        """A reflective band: 'chest', 'waist' (round the trunk at a height), 'braces' (two, over the shoulders),
        'arms', 'legs'. Width 50 mm (the standard's minimum)."""
        b, k, fk = self.b, self.k, self.fig.rest_fk
        w = width * k
        off = self.base + extra
        n = 8 if self.low else 36
        if where in ("chest", "waist", "hip"):
            z = {"chest": fk["chest"][0][2] + 0.035 * k, "waist": b.waist + 0.035 * k,
                 "hip": fk["pelvis"][0][2] + 0.0 * k}[where]
            ring = b.torso_ring(z, off + lift, n)
            c = np.array((0.0, b.torso_at(z)[1], z))
            self.ribbon(role, ring, ring - c, w, 0.002 * k, closed=True, anchors=np.array([self._spine(z)] * n))
        elif where == "braces":
            for s in (1.0, -1.0):
                self._over_shoulder(role, 0.092 * k * s, b.waist + 0.035 * k, b.waist + 0.035 * k, w, off + lift,
                                    0.002 * k)
        elif where in ("arms", "legs"):
            for sd in "lr":
                bone, ts = (f"{sd}_arm", (0.62,)) if where == "arms" else (f"{sd}_shin", (0.42,))
                if where == "arms":
                    spots = ((f"{sd}_arm", 0.62), (f"{sd}_forearm", 0.55))
                else:
                    spots = ((f"{sd}_shin", 0.36), (f"{sd}_shin", 0.56))
                for bone, t in spots:
                    nn = 6 if self.low else 20
                    e = off / 1.25 + lift + (0.0 if where == "arms" else 0.0)
                    kn = max(b.limb_at(f"{sd}_thigh", 0.95)[:2]) + off / 1.25
                    rmin = 0.0 if where == "arms" else kn * (0.97 - 0.1 * t) + lift + (0.004 * k if off > 0.03 * k else 0)
                    ring = b.limb_ring(bone, t, e if off else lift, nn, rmin=rmin if off else 0.0,
                                       centre=1.0 if where == "arms" or not off else 1 - 0.5 * t)
                    c = ring.mean(axis=0)
                    self.ribbon(role, ring, ring - c, w, 0.002 * k, closed=True,
                                anchors=np.array([b.limb_axis(bone, t)] * nn))

    def _over_shoulder(self, role, x, z_front, z_back, width, off, thick, n=None, x_back=None, lift=0.0):
        """A strap from the front at z_front up over the shoulder at side position x and down the back to z_back."""
        b, k = self.b, self.k
        xb = x if x_back is None else x_back
        zt = b.shoulder_z(x, off) - 0.004 * k
        m = 3 if self.low else 9
        pts, nrm = [], []
        up = np.array((0.0, 0.0, 1.0))
        for z in np.linspace(z_front, zt, m):
            p, q = b.torso_pt(x, z, True, off)
            g = min(1.0, max(0.0, (z - (zt - 0.06 * k)) / (0.06 * k)))
            q = np.array((q[0] * (1 - g), q[1], 0.0)) * (1 - 0.6 * g) + up * g
            pts.append(p), nrm.append(q / np.linalg.norm(q))
        top, _ = b.torso_pt(x, zt, True, off)
        topb, _ = b.torso_pt(x, zt, False, off)
        for u in np.linspace(0, 1, 5)[1:-1]:                       # over the top of the shoulder
            pts.append(top * (1 - u) + topb * u + np.array((0, 0, 0.012 * k * math.sin(math.pi * u))))
            nrm.append(np.array((0.0, -math.cos(math.pi * u) * 0.6, 1.0)))
        for i, z in enumerate(np.linspace(zt, z_back, m)):
            xx = x + (xb - x) * i / (m - 1)
            p, q = b.torso_pt(xx, z, False, off)
            g = min(1.0, max(0.0, (z - (zt - 0.06 * k)) / (0.06 * k)))
            q = np.array((q[0] * (1 - g), q[1], 0.0)) * (1 - 0.6 * g) + up * g
            pts.append(p), nrm.append(q / np.linalg.norm(q))
        pts = _soft(np.asarray(pts), 2)
        self.ribbon(role, pts, np.asarray(nrm), width, thick, lift=lift,
                    anchors=np.array([self._spine(p[2]) for p in pts]))
        return pts

    # -- hi-vis vest ---------------------------------------------------------------------------------------------------
    def vest(self, role="vest"):
        """A waistcoat over the clothes: closed below the arms, cut in at the arms, a yoke over the shoulders; two
        reflective bands round the body and two over the shoulders, each 50 mm – faces of the vest's own cloth, so a
        band can never lift off or sink in."""
        b, k, fk = self.b, self.k, self.fig.rest_fk
        low = self.low
        off = self.base + (0.018 if self.base else 0.011) * k + (0.012 * k if low else 0.0)
        n = 16 if low else 48
        z_hem = fk["pelvis"][0][2] - 0.005 * k
        z_top = fk["l_arm"][0][2] + 0.03 * k
        z1 = z_hem + 0.085 * k                                    # the lower band at least 50 mm above the hem
        z2 = z1 + 0.11 * k                                        # and the bands at least 50 mm apart
        hw = 0.025 * k
        edges = [z1 - hw, z1 + hw, z2 - hw, z2 + hw]
        base = [z_hem] + edges + ([b.armpit - 0.03 * k, b.armpit + 0.04 * k, z_top] if low else
                                  list(np.linspace(z2 + hw, z_top, 12)[1:]))
        if not low:
            base += [z_hem + (z1 - hw - z_hem) * 0.5, z1 + hw + (z2 - z1 - 2 * hw) * 0.5]
        zs = np.array(sorted(set(round(float(z), 5) for z in base)))
        rings, zz = self.trunk_rings(zs, off, n, arm_cut=-0.042 * k, power=4.0 if low else 2.4, neck=0.03)
        mid = (zz[:-1] + zz[1:]) / 2
        row_band = [(abs(z - z1) < hw) or (abs(z - z2) < hw) for z in mid]
        a = 2 * math.pi * np.arange(n + 1) / n
        p = 4.0 if low else 2.4
        xs = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / p)
        xc = np.abs((xs[:-1] + xs[1:]) / 2)
        lo, hi = (0.45, 0.80) if low else (0.33, 0.56)
        col_brace = (xc > lo) & (xc < hi)
        front = [abs(math.sin((a[i] + a[i + 1]) / 2)) < 0.035 and math.cos((a[i] + a[i + 1]) / 2) < 0 for i in range(n)]

        def paint(j, i):
            if row_band[j] or (col_brace[i] and mid[j] > z2 + hw):
                return "band"
            return None

        self.loft(role, rings, caps=False, anchors=np.array([self._spine(z) for z in zz]), paint=paint)
        if not low:                                               # the front opening's edge
            z_end = zz[-3]
            zl = np.linspace(z_hem, z_end, 24)
            pn = [b.torso_pt(0.0, z, True, off + 0.002 * k) for z in zl]
            self.ribbon("trim", [q for q, _ in pn], [q for _, q in pn], 0.012 * k, 0.003 * k,
                        anchors=np.array([self._spine(z) for z in zl]))
        self.over = off + 0.004 * k

    # -- head: hard hat, chin strap, glasses, ear defenders -------------------------------------------------------------
    def hat(self, style="site", role="hat", strap=True):
        """A hard hat fitted on the measured skull: shell, a brim all round, a peak ('site') or none ('height': the
        climbing-style helmet worn for work at height), top ridges; a chin strap."""
        b, k = self.b, self.k
        n = 8 if self.low else 32
        gap = 0.026 * k                                          # the cradle's room over the skull
        rx, ry, rz = b.head_hx + 0.024 * k, b.head_ry + 0.026 * k, 0.118 * k
        c = np.array((0.0, b.head_cy + 0.004 * k, b.head_top + gap - rz))
        self.hat_c, self.hat_r = c, (rx, ry, rz)
        lat0 = 4.0 if style == "site" else -14.0
        self.ball(role, c, rx, ry, rz, n, bone="head", lat_from=lat0)
        zr = c[2] + rz * math.sin(math.radians(lat0))
        cl = math.cos(math.radians(lat0))
        a = 2 * math.pi * np.arange(n) / n
        ring = lambda dz, ex: np.stack([(rx * cl + ex) * np.cos(a), c[1] + (ry * cl + ex) * np.sin(a),
                                        np.full(n, zr + dz)], axis=1)
        if style == "site":
            self.loft(role, np.stack([ring(0.004 * k, -0.002 * k), ring(-0.002 * k, 0.009 * k),
                                      ring(-0.007 * k, 0.010 * k), ring(-0.004 * k, -0.003 * k)]), caps=False,
                      bone="head")
            # the peak
            m = 5 if self.low else 12
            ang = np.linspace(-0.95, 0.95, m)
            inner = np.stack([(rx + 0.004 * k) * np.sin(ang), c[1] - (ry + 0.004 * k) * np.cos(ang),
                              np.full(m, zr - 0.003 * k)], axis=1)
            outer = inner + np.stack([0.012 * k * np.sin(ang), -(0.052 * k) * np.cos(ang) ** 2,
                                      np.full(m, -0.012 * k)], axis=1)
            up = np.array((0, 0, 0.005 * k))
            self.loft(role, np.stack([inner, outer, outer + up, inner + up]).transpose(1, 0, 2), caps=False,
                      bone="head")
            ridges = (0.0,)
        else:
            self.loft(role, np.stack([ring(0.003 * k, -0.002 * k), ring(-0.001 * k, 0.004 * k),
                                      ring(-0.006 * k, 0.003 * k), ring(-0.004 * k, -0.004 * k)]), caps=False,
                      bone="head")
            ridges = (-0.034 * k, 0.034 * k)
        if not self.low:
            for x0 in ridges:
                yy = np.linspace(-0.78, 0.78, 9) * ry
                pts = np.stack([np.full(9, x0), c[1] + yy,
                                c[2] + rz * np.sqrt(np.maximum(0.0, 1 - (yy / ry) ** 2 - (x0 / rx) ** 2)) - 0.003 * k],
                               axis=1)
                self.tube(role, pts, 0.009 * k, 8, bone="head")
        self.hat_rim = zr
        if strap:
            self.chinstrap()

    def chinstrap(self):
        b, k = self.b, self.k
        keep = self.item
        self.item = "chinstrap"
        m = 7 if self.low else 21
        th = np.linspace(0.0, math.pi, m)
        a = b.head_hx + 0.004 * k
        z0 = getattr(self, "hat_rim", b.ear_z + 0.05 * k) + 0.004 * k
        zc = b.chin_z - 0.012 * k
        y0, yc = b.head_cy - 0.012 * k, b.chin_y + 0.035 * k
        pts = np.stack([a * np.cos(th) * (1 - 0.42 * np.sin(th) ** 3), y0 + (yc - y0) * np.sin(th) ** 2,
                        z0 - (z0 - zc) * np.sin(th)], axis=1)
        cen = np.array((0.0, y0, z0))
        nr = pts - cen
        nr[:, 1] *= 0.2
        self.ribbon("strap", pts, nr, 0.015 * k, 0.002 * k, bone="head")
        self.item = keep

    def glasses(self):
        """Safety glasses: one wrap-round clear lens, a brow bar and two temples."""
        b, k = self.b, self.k
        m = 5 if self.low else 17
        ang = np.linspace(-1.2, 1.2, m)
        a = min(b.eye_hx * 0.93, 0.066 * k) + 0.006 * k
        y_c = b.head_cy - 0.01 * k
        bb = (y_c - b.eye_yf) + 0.016 * k
        pts = np.stack([a * np.sin(ang), y_c - bb * np.cos(ang), np.full(m, b.eye_z - 0.004 * k)], axis=1)
        nr = np.stack([np.sin(ang) / a, -np.cos(ang) / bb, np.zeros(m)], axis=1)
        self.ribbon("lens", pts, nr, 0.034 * k, 0.002 * k, bone="head")
        up = np.array((0, 0, 0.018 * k))
        self.ribbon("frame", pts + up, nr, 0.006 * k, 0.004 * k, bone="head")
        for s in (1.0, -1.0):
            p0 = pts[-1 if s > 0 else 0] + up * 0.6
            p1 = np.array((s * (b.head_hx + 0.003 * k), b.head_cy + 0.03 * k, b.eye_z + 0.012 * k))
            line = np.linspace(p0, p1, 4)
            self.ribbon("frame", line, np.tile((s, 0, 0), (4, 1)), 0.007 * k, 0.003 * k, bone="head")

    def ears(self, on_helmet=True):
        """Ear defenders: two cups with cushions; arms up to the helmet's rim, or a band over the head."""
        b, k = self.b, self.k
        n = 6 if self.low else 14
        for s in (1.0, -1.0):
            c = np.array((s * (b.head_hx + 0.02 * k), b.head_cy + 0.012 * k, b.ear_z))
            fr = np.stack([np.array((0.0, 1.0, 0.0)), np.array((0.0, 0.0, 1.0)), np.array((s, 0.0, 0.0))], axis=1)
            self.ball("ears", c, 0.036 * k, 0.047 * k, 0.03 * k, n, bone="head", frame=fr, lat_from=-20.0)
            a = 2 * math.pi * np.arange(n) / n
            cush = np.stack([np.stack([np.full(n, c[0] - s * dx), c[1] + r1 * np.cos(a), c[2] + r2 * np.sin(a)],
                                      axis=1) for dx, r1, r2 in ((0.006 * k, 0.037 * k, 0.048 * k),
                                                                 (0.018 * k, 0.034 * k, 0.045 * k))])
            self.loft("earband", cush, bone="head")
            if on_helmet and hasattr(self, "hat_c"):
                top = np.array((s * (self.hat_r[0] + 0.004 * k), c[1], self.hat_rim + 0.012 * k))
                self.tube("earband", np.linspace(c + np.array((s * 0.02 * k, 0, 0.03 * k)), top, 3), 0.005 * k, 6,
                          bone="head")
        if not (on_helmet and hasattr(self, "hat_c")):
            th = np.linspace(0.0, math.pi, 5 if self.low else 13)
            rr = b.head_hx + 0.03 * k
            zt = b.head_top + 0.012 * k - b.ear_z
            pts = np.stack([rr * np.cos(th), np.full(len(th), b.head_cy + 0.012 * k), b.ear_z + 0.03 * k
                            + (zt - 0.03 * k) * np.sin(th)], axis=1)
            self.ribbon("earband", pts, pts - np.array((0, b.head_cy, b.ear_z)), 0.022 * k, 0.005 * k, bone="head")

    # -- boots and gloves ----------------------------------------------------------------------------------------------
    def boots(self):
        """Safety boots: upper, a toe cap, a sole with a heel, a padded shaft above the ankle."""
        b, k = self.b, self.k
        n = 6 if self.low else 16
        for sd in "lr":
            f = b.foot(sd)
            bone = f"{sd}_foot"
            L = f["heel"] - f["toe"]
            w = max(f["w"], 0.046 * k) + 0.006 * k
            cx = f["cx"]
            X, F, U = np.array((1.0, 0, 0)), np.array((0, -1.0, 0)), np.array((0, 0, 1.0))
            heel = np.array((cx, f["heel"] + 0.006 * k, 0.0))
            LL = L + 0.016 * k
            sole_h = 0.02 * k
            # (s along, half-width share, top z): heel to toe
            st = ((0.0, 0.62, 0.075), (0.05, 0.86, 0.105), (0.2, 0.95, 0.125), (0.34, 1.0, 0.105), (0.5, 1.0, 0.078),
                  (0.68, 1.0, 0.066), (0.84, 0.96, 0.062), (0.95, 0.78, 0.054), (1.0, 0.45, 0.04))
            if self.low:
                st = st[::2]
            rings = []
            for s, ws, top in st:
                c = heel + F * (LL * s)
                z0, z1 = sole_h * 0.6, top * k
                a = 2 * math.pi * np.arange(n) / n
                ca = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** (2 / 3.0)
                sa = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** (2 / 3.0)
                rings.append(c + np.outer(ca * w * ws, X) + np.outer((z0 + z1) / 2 + sa * (z1 - z0) / 2, U))
            anc = np.array([f["ankle"]] * len(rings))
            self.loft("boots", np.asarray(rings), anchors=anc, bone=bone)
            cap = np.asarray(rings[-(3 if not self.low else 2):]).copy()        # the toe cap: the front fifth
            cc = cap.mean(axis=1, keepdims=True)
            cap = cc + (cap - cc) * 1.035
            cap[:, :, 2] = np.maximum(cap[:, :, 2], sole_h * 0.6)
            self.loft("toecap", cap, bone=bone)
            sole = []
            for s, ws, _top in st[:-1] if not self.low else st:
                c = heel + F * (LL * s)
                a = 2 * math.pi * np.arange(n) / n
                ca = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.5
                sa = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.5
                h0 = 0.0 if s < 0.36 or s > 0.5 else 0.006 * k                    # the arch between heel and tread
                sole.append(c + np.outer(ca * (w * ws + 0.004 * k), X) + np.outer(h0 / 2 + sole_h / 2 + sa *
                                                                                  (sole_h - h0) / 2, U))
            self.loft("sole", np.asarray(sole), bone=bone)
            # the shaft round the shin, up to about 0.2 m
            shin = f"{sd}_shin"
            ts = np.linspace(1.04, 0.7, 3 if self.low else 7)
            sh = []
            for i, t in enumerate(ts):
                r = b.limb_ring(shin, t, 0.011 * k + (0.004 * k if i == len(ts) - 1 else 0.0), n, rmin=0.05 * k)
                sh.append(r)
            sh = np.asarray(sh)
            sh[0, :, 2] = np.maximum(sh[0, :, 2], 0.05 * k)
            self.loft("boots", sh, anchors=np.array([b.limb_axis(shin, min(1.0, t)) for t in ts]))

    def glove_cuffs(self):
        """The gloves' cuffs (the hands themselves are the figure's hands, coloured as gloves by ``dress``)."""
        b, k = self.b, self.k
        n = 6 if self.low else 14
        for sd in "lr":
            fa = f"{sd}_forearm"
            ts = (0.84, 0.9, 1.0, 1.04)
            rings = [b.limb_ring(fa, t, (0.009 if i < 2 else 0.006) * k + self.base * 0.25, n) for i, t in enumerate(ts)]
            self.loft("cuff", np.asarray(rings), caps=False, anchors=np.array([b.limb_axis(fa, min(t, 0.99))
                                                                               for t in ts]))

    # -- fall-arrest harness, lanyard ------------------------------------------------------------------------------------
    def harness(self, lanyard=True):
        """A full-body harness: two shoulder straps that cross to a D-ring between the shoulder blades, a chest
        strap, a waist belt, two leg loops, side rings – and a twin lanyard with an energy absorber, its two hooks
        parked on the belt."""
        b, k, fk = self.b, self.k, self.fig.rest_fk
        off = max(self.base, getattr(self, "over", 0.0)) + 0.003 * k
        w, th = 0.044 * k, 0.004 * k
        zb = fk["pelvis"][0][2] + 0.075 * k                            # the belt
        zd = fk["chest"][0][2] + 0.12 * k                              # the back D-ring
        zc = fk["chest"][0][2] + 0.095 * k                             # the chest strap
        n = 8 if self.low else 36
        ring = b.torso_ring(zb, off, n)
        c = np.array((0.0, b.torso_at(zb)[1], zb))
        self.ribbon("webbing", ring, ring - c, w * 1.15, th, closed=True, anchors=np.array([self._spine(zb)] * n))
        for s in (1.0, -1.0):
            self._over_shoulder("webbing2", 0.075 * k * s, zb, zd, w, off, th, x_back=0.012 * k * s)
            # from the D-ring down the back to the belt
            zz = np.linspace(zd, zb, 3 if self.low else 8)
            xs = np.linspace(0.012, 0.085, len(zz)) * k * s
            pn = [b.torso_pt(x, z, False, off) for x, z in zip(xs, zz)]
            self.ribbon("webbing", [p for p, _ in pn], [q for _, q in pn], w, th,
                        anchors=np.array([self._spine(z) for z in zz]))
            # the leg loop: round the top of the thigh, higher on the outside
            th_b = f"{s > 0 and 'l' or 'r'}_thigh"
            nn = 6 if self.low else 20
            base_e = self.base / 1.25 * 1.35 if self.base else 0.0
            kn = max(b.limb_at(th_b, 0.95)[:2]) + self.base / 1.25 if self.base else 0.0
            lp = b.limb_ring(th_b, 0.2, base_e + 0.004 * k, nn, rmin=kn + 0.004 * k if self.base else 0.0)
            cen = lp.mean(axis=0)
            tilt = (lp[:, 0] - cen[0]) * s
            lp[:, 2] += tilt * 0.55
            self.ribbon("webbing", lp, lp - cen, w, th, closed=True, anchors=np.array([b.limb_axis(th_b, 0.2)] * nn))
            # belt to leg loop, front
            p0, q0 = b.torso_pt(0.095 * k * s, zb, True, off)
            j = int(np.argmin(lp[:, 1] + np.abs(lp[:, 0] - (cen[0] + 0.02 * k * s)) * 2))
            line = _soft(np.linspace(p0, lp[j], 5), 0)
            self.ribbon("webbing", line, np.tile((0, -1.0, 0), (5, 1)), w * 0.8, th,
                        anchors=np.array([self._spine(zb), self._spine(zb), self._spine(zb - 0.03 * k),
                                          b.limb_axis(th_b, 0.1), b.limb_axis(th_b, 0.2)]))
            # side ring on the belt
            ps, qs = b.torso_pt(s * (b.torso_at(zb)[0] + off) * 0.975, zb, True, off)
            self._dring(ps + np.array((s * 0.006 * k, 0, -0.012 * k)), np.array((0, 1.0, 0)), np.array((0, 0, 1.0)),
                        0.022 * k, self._spine(zb))
        # chest strap with its buckle
        xs = np.linspace(-0.075, 0.075, 3 if self.low else 9) * k
        pn = [b.torso_pt(x, zc, True, off + th) for x in xs]
        self.ribbon("webbing", [p for p, _ in pn], [q for _, q in pn], w * 0.85, th,
                    anchors=np.array([self._spine(zc)] * len(xs)))
        p, q = b.torso_pt(0.0, zc, True, off + 2 * th)
        self.box("metal", p + q * 0.004 * k, np.array((1.0, 0, 0)), np.array((0, 0, 1.0)), q, 0.05 * k, 0.04 * k,
                 0.008 * k, anchors=self._spine(zc))
        p, q = b.torso_pt(0.0, zb, True, off + th)
        self.box("metal", p + q * 0.004 * k, np.array((1.0, 0, 0)), np.array((0, 0, 1.0)), q, 0.06 * k, 0.05 * k,
                 0.008 * k, anchors=self._spine(zb))
        # the back plate and D-ring
        p, q = b.torso_pt(0.0, zd, False, off + th)
        self.box("absorber", p + q * 0.003 * k, np.array((1.0, 0, 0)), np.array((0, 0, 1.0)), q, 0.085 * k, 0.1 * k,
                 0.006 * k, anchors=self._spine(zd))
        self._dring(p + q * 0.012 * k + np.array((0, 0, 0.02 * k)), np.array((1.0, 0, 0)), np.array((0, 0, 1.0)),
                    0.028 * k, self._spine(zd))
        self.dring = p + q * 0.014 * k
        if lanyard:
            self.lanyard(off, zb, zd)

    def _dring(self, c, X, Z, r, anchor):
        if self.low:
            return
        a = np.linspace(0, 2 * math.pi, 13)[:-1]
        pts = c + np.outer(np.cos(a) * r, X) + np.outer(np.sin(a) * r * 0.85, Z)
        pts = np.concatenate([pts, pts[:1]])
        self.tube("metal", pts, 0.004 * self.k, 6, anchors=np.array([anchor] * len(pts)), caps=False)

    def lanyard(self, off, zb, zd):
        """A twin-leg lanyard: the energy-absorber pack hangs from the back D-ring; each leg runs down the back,
        round the side and ends in a scaffold hook parked on the belt's side ring."""
        b, k = self.b, self.k
        keep = self.item
        self.item = "lanyard"
        p, q = b.torso_pt(0.0, zd - 0.07 * k, False, off + 0.012 * k)
        self.box("absorber", p + q * 0.012 * k, np.array((1.0, 0, 0)), np.array((0, 0, 1.0)), q, 0.05 * k, 0.12 * k,
                 0.03 * k, anchors=self._spine(zd - 0.07 * k))
        for s in (1.0, -1.0):
            pts, nrm = [], []
            rx = b.torso_at(zb)[0] + off
            for u in np.linspace(0, 1, 4 if self.low else 12):
                z = (zd - 0.13 * k) * (1 - u) + (zb + 0.03 * k) * u
                x = s * (0.02 * k + (rx * 0.96 - 0.02 * k) * u ** 1.6)
                pp, qq = b.torso_pt(x, z, False, off + 0.012 * k)
                pts.append(pp), nrm.append(qq)
            pts = np.asarray(pts)
            self.tube("lanyard", pts, 0.008 * k, 6 if self.low else 8, anchors=np.array([self._spine(z) for z in pts[:, 2]]))
            # the hook: a long oval at the hip
            c = pts[-1] + np.array((s * 0.012 * k, -0.03 * k, -0.07 * k))
            a = np.linspace(0, 2 * math.pi, 9 if self.low else 17)
            hook = c + np.outer(np.cos(a) * 0.03 * k, np.array((0, 1.0, 0))) + np.outer(np.sin(a) * 0.075 * k,
                                                                                         np.array((0, 0, 1.0)))
            self.tube("metal", hook, 0.006 * k, 6, anchors=np.array([self._spine(zb)] * len(hook)), caps=False)
        self.item = keep

    # -- life jacket -------------------------------------------------------------------------------------------------------
    def lifejacket(self, role="lifejacket"):
        """An inflatable life jacket (the horseshoe kind worn for vessel transfers): a yoke behind the neck, two
        lobes down the chest, a waist belt with a buckle, a back strap, a pull toggle and reflective patches."""
        b, k, fk = self.b, self.k, self.fig.rest_fk
        off = max(self.base, getattr(self, "over", 0.0)) + 0.012 * k
        zw = fk["spine"][0][2] + 0.075 * k                              # the belt, under the ribs
        x0 = 0.082 * k
        m = 4 if self.low else 10
        zt = b.shoulder_z(x0, off) - 0.004 * k
        pts, nrm, wid = [], [], []
        for z in np.linspace(zw - 0.02 * k, zt, m):
            p, q = b.torso_pt(x0, z, True, off)
            pts.append(p), nrm.append(q), wid.append(0.108)
        zn = fk["neck"][0][2] + 0.01 * k
        yb = b.torso_at(zt)[1] + b.torso_at(zt)[2] * 0.55
        for a in np.linspace(0, math.pi, 4 if self.low else 9)[1:-1]:   # round the back of the neck
            pts.append(np.array((x0 * math.cos(a) * (1 + 0.15 * math.sin(a)), yb + 0.05 * k * math.sin(a), zt + 0.012 * k
                                 + 0.0 * zn)))
            nrm.append(np.array((0.0, 0.25 * math.sin(a), 1.0)))
            wid.append(0.108 - 0.03 * math.sin(a))
        for z in np.linspace(zt, zw - 0.02 * k, m):
            p, q = b.torso_pt(-x0, z, True, off)
            pts.append(p), nrm.append(q), wid.append(0.108)
        pts, nrm, wid = _soft(np.asarray(pts), 1), np.asarray(nrm), np.asarray(wid) * k
        _tg, nr, side = _path_frames(pts, nrm)
        nn = 6 if self.low else 14
        a = 2 * math.pi * np.arange(nn) / nn
        ca = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** 0.6
        sa = np.sign(np.sin(a)) * np.abs(np.sin(a)) ** 0.6
        th = 0.019 * k
        rings = np.stack([pts[i] + nr[i] * th + np.outer(ca * wid[i] / 2, side[i]) + np.outer(sa * th, nr[i])
                          for i in range(len(pts))])
        ends = np.array([0.6, 0.9] + [1.0] * (len(pts) - 4) + [0.9, 0.6])
        cc = rings.mean(axis=1, keepdims=True)
        rings = cc + (rings - cc) * ends[:, None, None]
        self.loft(role, rings, anchors=np.array([self._spine(min(p[2], fk["chest"][0][2] + 0.2 * k)) for p in pts]))
        n = 8 if self.low else 36
        ring = b.torso_ring(zw, off - 0.006 * k, n)
        c = np.array((0.0, b.torso_at(zw)[1], zw))
        self.ribbon("strap", ring, ring - c, 0.045 * k, 0.003 * k, closed=True, anchors=np.array([self._spine(zw)] * n))
        zz = np.linspace(zw, zt, 3 if self.low else 8)
        pn = [b.torso_pt(0.0, z, False, off - 0.006 * k) for z in zz]
        self.ribbon("strap", [p for p, _ in pn], [q for _, q in pn], 0.045 * k, 0.003 * k,
                    anchors=np.array([self._spine(z) for z in zz]))
        p, q = b.torso_pt(0.0, zw, True, off + 0.0 * k)
        self.box("metal", p + q * 0.004 * k, np.array((1.0, 0, 0)), np.array((0, 0, 1.0)), q, 0.06 * k, 0.05 * k,
                 0.012 * k, anchors=self._spine(zw))
        if not self.low:
            for s in (1.0, -1.0):                                      # reflective patches and the pull toggle
                zp = fk["chest"][0][2] + 0.1 * k
                p, q = b.torso_pt(x0 * s, zp, True, off + 2 * th + 0.001 * k)
                self.box("band", p, np.array((1.0, 0, 0)), np.array((0, 0, 1.0)), q, 0.07 * k, 0.035 * k, 0.003 * k,
                         anchors=self._spine(zp))
            p, q = b.torso_pt(-x0, zw + 0.0 * k, True, off + 2 * th)
            self.tube("toggle", np.linspace(p + q * 0.004 * k, p + q * 0.004 * k - np.array((0, 0, 0.06 * k)), 3),
                      0.008 * k, 8, anchors=np.array([self._spine(zw)] * 3))

    # -- the result ----------------------------------------------------------------------------------------------------
    def mesh(self) -> dict:
        if not self.v:
            return dict(verts=np.zeros((0, 3)), faces=[], mat=np.zeros(0, int), materials=[], W=np.zeros((0, 17)),
                        item=np.zeros(0, int), items=[], smooth=np.zeros(0, bool))
        verts = np.concatenate(self.v)
        W = R.bind(self.fig, np.concatenate(self.anchor), np.asarray(self.group))
        rigid = np.asarray(self.rigid)
        fixed = rigid >= 0
        W[fixed] = 0.0
        W[np.nonzero(fixed)[0], rigid[fixed]] = 1.0
        return dict(verts=verts, faces=self.f, mat=np.asarray(self.m), materials=list(self.mats), W=W,
                    item=np.asarray(self.fi), items=list(self.items), smooth=np.asarray(self.fs))


def triangles(faces) -> int:
    return sum(len(f) - 2 for f in faces)


# ---------------------------------------------------------------------------
# outfits: which items, in which order
# ---------------------------------------------------------------------------

OUTFITS = {
    # the workshop: coverall, boots, glasses, ear defenders on a headband, gloves
    "WORKSHOP": dict(items=("coverall", "boots", "gloves", "glasses", "ears"), scheme="WORKSHOP_GREEN", bands=()),
    # a site or yard: coverall with bands, hi-vis vest, hard hat with chin strap, glasses, gloves, boots
    "SITE": dict(items=("coverall", "vest", "hat", "glasses", "gloves", "boots"), scheme="SITE_YELLOW", bands=()),
    # a visitor: own clothes, vest, hard hat, glasses
    "VISITOR": dict(items=("vest", "hat", "glasses", "boots"), scheme="VISITOR", bands=()),
    # offshore deck: orange coverall with bands on arms, legs, chest; height helmet, glasses, gloves, boots
    "OFFSHORE": dict(items=("coverall", "hat", "glasses", "ears", "gloves", "boots"), scheme="OFFSHORE",
                     bands=("chest", "waist", "arms", "legs"), hat="height"),
    # work at height: the same plus the harness and lanyard
    "HEIGHT": dict(items=("coverall", "hat", "glasses", "gloves", "boots", "harness", "lanyard"), scheme="OFFSHORE",
                   bands=("arms", "legs"), hat="height"),
    # vessel transfer: survival suit, harness, life jacket, height helmet, gloves, boots
    "TRANSFER": dict(items=("suit", "hat", "glasses", "gloves", "boots", "harness", "lifejacket"), scheme="OFFSHORE",
                     bands=("arms", "legs"), hat="height"),
}


def dress(body: Body, outfit: str = "SITE", low: bool = False, shell: bool = True, seed: int = 1, items=None) -> dict:
    """The kit of an outfit as one mesh (``Kit.mesh``) plus ``recolour``: which of the figure's own parts take a
    kit colour (hands -> gloves; clothes -> the coverall's colour when the figure's own surface is the coverall,
    ``shell=False``: today's lofted person and the low-poly mannequin)."""
    o = OUTFITS[outfit]
    its = tuple(items) if items is not None else o["items"]
    kit = Kit(body, low, seed)
    recolour = {}
    if "suit" in its:
        kit.item = "suit"
        kit.shell("suit", ease=0.034, folds=0.0045, bands=o.get("bands"), suit=True)
    elif "coverall" in its:
        kit.item = "coverall"
        if shell:
            kit.shell("coverall", ease=0.016, folds=0.004, bands=o.get("bands"), pockets="vest" not in its)
        else:
            recolour["clothes"] = "ppe_coverall"
            kit._front_details("coverall", "trim", False, "vest" not in its)
            for w in o.get("bands", ()):
                kit.band(w)
    if "vest" in its:
        kit.item = "vest"
        kit.vest()
    if "boots" in its:
        kit.item = "boots"
        kit.boots()
    if "gloves" in its:
        kit.item = "gloves"
        kit.glove_cuffs()
        recolour["hands"] = "ppe_gloves"
    if "hat" in its:
        kit.item = "hat"
        kit.hat(o.get("hat", "site"), strap=True)
    if "glasses" in its:
        kit.item = "glasses"
        kit.glasses()
    if "ears" in its:
        kit.item = "ears"
        kit.ears(on_helmet="hat" in its)
    if "harness" in its:
        kit.item = "harness"
        kit.harness(lanyard="lanyard" in its)
    if "lifejacket" in its:
        kit.item = "lifejacket"
        kit.lifejacket()
    out = kit.mesh()
    out["recolour"] = recolour
    out["scheme"] = o["scheme"]
    out["covers"] = dict(body="suit" in its or ("coverall" in its and shell), feet="boots" in its)
    return out
