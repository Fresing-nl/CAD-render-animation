"""Task 0588 prototype: small-step XPBD for a web strap (plain NumPy, one thread; SciPy for the banded solve).

Per substep: gravity, predict, ONE Gauss-Seidel pass over the constraints colour by colour (no two constraints of a
colour share a point, so each colour is one vectorised update), contact with the box (distance field) with Coulomb
friction, velocity from the positions (Macklin et al. 2019, "Small steps in physics simulation").
Constraints: stretch along / across (stiff), shear (diagonals), bending along / across (a curvature term over three
points in a row). The load is extra mass on the last row.
"""
import time
import numpy as np


def _pairs(idx, di, dj, colour_of):
    nu, nv = idx.shape
    I, J = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    ok = (I + di < nu) & (I + di >= 0) & (J + dj < nv) & (J + dj >= 0)
    a = idx[I[ok], J[ok]]
    b = idx[I[ok] + di, J[ok] + dj]
    col = colour_of(I[ok], J[ok])
    return [(a[col == c], b[col == c]) for c in np.unique(col)]


def _triples(idx, along):
    nu, nv = idx.shape
    I, J = np.meshgrid(np.arange(nu), np.arange(nv), indexing="ij")
    if along:
        ok = (I >= 1) & (I + 1 < nu)
        a, b, c = idx[I[ok] - 1, J[ok]], idx[I[ok], J[ok]], idx[I[ok] + 1, J[ok]]
        col = I[ok] % 3
    else:
        ok = (J >= 1) & (J + 1 < nv)
        a, b, c = idx[I[ok], J[ok] - 1], idx[I[ok], J[ok]], idx[I[ok], J[ok] + 1]
        col = J[ok] % 3
    return [(a[col == k], b[col == k], c[col == k]) for k in range(3)]


class XPBD:
    def __init__(self, scene, substeps=64, stretch_compliance=0.0, shear_compliance=1e-6, bend_compliance=2e-3,
                 damping=0.5, direct=False, direct_iters=2, edge_contact=False, rounds=1):
        self.s = scene
        P, tris, m, pinned, (nu, nv) = scene.grid()
        if scene.driven:     # the strap's real stretch: each of the nv columns carries E*A / nv
            stretch_compliance = scene.cell * nv / scene.ea
        self.x = P.copy()
        self.v = np.zeros_like(P)
        self.tris = tris
        self.shape = (nu, nv)
        self.w = np.where(pinned, 0.0, 1.0 / m)
        idx = np.arange(nu * nv).reshape(nu, nv)
        self.dist = []
        for di, dj, col, comp in ((1, 0, lambda i, j: i % 2, stretch_compliance),
                                  (0, 1, lambda i, j: j % 2, stretch_compliance),
                                  (1, 1, lambda i, j: i % 2, shear_compliance),
                                  (1, -1, lambda i, j: i % 2, shear_compliance)):
            for a, b in _pairs(idx, di, dj, col):
                rest = np.linalg.norm(P[a] - P[b], axis=1)
                self.dist.append((a, b, rest, comp))
        self.bend = [(a, b, c, bend_compliance) for along in (True, False) for a, b, c in _triples(idx, along)]
        self.substeps = substeps
        self.edge_contact = edge_contact
        self.rounds = rounds
        e = np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]])
        self.edges = np.unique(np.sort(e, 1), axis=0)
        self.t = 0.0
        self.end_rows = idx[-1]
        self.drive = scene.driver(P[idx[-1]]) if scene.driven else None
        self.end_pairs = (idx[-6:-1].ravel(), idx[-5:].ravel())
        if scene.driven:
            self.w[idx[-1]] = 0.0
        # direct solve of the stretch along the strap: one chain per column, all chains in one banded system
        self.direct, self.direct_iters = direct, direct_iters
        self.cols = idx.T.copy()                       # (nv, nu): each row of this = one chain, load end last
        self.stretch_comp = stretch_compliance
        if direct:   # the along-pairs are solved directly, not by Gauss-Seidel
            self.dist = self.dist[2:]
        self.damping = damping
        self.along_edges = (idx[:-1].ravel(), idx[1:].ravel())
        self.rest_along = scene.cell

    def substep(self, dt):
        s, x, v, w = self.s, self.x, self.v, self.w
        self.t += dt
        if s.driven:
            # the load row: swung round the edge, then pulled until it carries the load
            a, b = self.end_pairs
            eps = float((np.linalg.norm(x[a] - x[b], axis=1) / s.cell - 1.0).mean())
            x[self.end_rows] = self.drive.at(self.t, dt, eps)
        free = w > 0
        v[free, 2] -= 9.81 * dt
        v *= max(0.0, 1.0 - self.damping * dt)
        prev = x.copy()
        x[free] += v[free] * dt
        dt2 = dt * dt
        for _ in range(self.rounds):
            self._project(prev, dt2)
        v[:] = (x - prev) / dt

    def _project(self, prev, dt2):
        s, x, w = self.s, self.x, self.w
        free = w > 0
        if self.direct:
            for _ in range(self.direct_iters):
                self._chains(dt2)
        for a, b, rest, comp in self.dist:
            d = x[a] - x[b]
            L = np.linalg.norm(d, axis=1)
            n = d / np.maximum(L, 1e-12)[:, None]
            C = L - rest
            wa, wb = w[a], w[b]
            dl = -C / (wa + wb + comp / dt2 + 1e-30)
            x[a] += (dl * wa)[:, None] * n
            x[b] -= (dl * wb)[:, None] * n
        for a, b, c, comp in self.bend:
            k = x[a] + x[c] - 2.0 * x[b]
            C = np.linalg.norm(k, axis=1)
            n = k / np.maximum(C, 1e-12)[:, None]
            wa, wb, wc = w[a], w[b], w[c]
            dl = -C / (wa + wc + 4.0 * wb + comp / dt2 + 1e-30)
            x[a] += (dl * wa)[:, None] * n
            x[c] += (dl * wc)[:, None] * n
            x[b] -= (2.0 * dl * wb)[:, None] * n
        # contact with the box, with friction
        d, g = s.sdf(x)
        pen = d - s.h
        hit = (pen < 0.0) & free
        if hit.any():
            corr = -pen[hit]
            x[hit] += corr[:, None] * g[hit]
            dx = x[hit] - prev[hit]
            nrm = g[hit]
            dt_ = dx - (dx * nrm).sum(1)[:, None] * nrm
            lt = np.linalg.norm(dt_, axis=1)
            lim = s.mu * corr
            f = np.where(lt <= lim, 1.0, lim / np.maximum(lt, 1e-12))
            x[hit] -= f[:, None] * dt_
        if self.edge_contact:
            self._edge_contact()

    def _edge_contact(self):
        """Strap edges against the box's edge (a round bar of radius edge_r along y): a segment whose closest point
        comes nearer than edge_r + h is pushed out at that point, shared by its two ends (Jacobi, averaged)."""
        s, x, w = self.s, self.x, self.w
        r, h = s.edge_r, s.h
        c = np.array([-r, -r])
        a, b = self.edges[:, 0], self.edges[:, 1]
        A, B = x[a][:, [0, 2]], x[b][:, [0, 2]]
        near = (np.minimum(A[:, 0], B[:, 0]) < 0.02) & (np.minimum(A[:, 1], B[:, 1]) < 0.02) & \
               (np.maximum(A[:, 0], B[:, 0]) > -r - 0.02) & (np.maximum(A[:, 1], B[:, 1]) > -r - 0.02)
        if not near.any():
            return
        a, b, A, B = a[near], b[near], A[near], B[near]
        AB = B - A
        t = np.clip(((c - A) * AB).sum(1) / np.maximum((AB * AB).sum(1), 1e-18), 0.0, 1.0)
        p = A + t[:, None] * AB
        d = p - c
        L = np.linalg.norm(d, axis=1)
        corner = (d[:, 0] > 0) & (d[:, 1] > 0)           # the corner's own quarter; faces are the points' job
        pen = (r + h) - L
        hit = corner & (pen > 0) & (t > 0.0) & (t < 1.0)
        if not hit.any():
            return
        a, b, t, n2, pen = a[hit], b[hit], t[hit], d[hit] / L[hit][:, None], pen[hit]
        n = np.zeros((len(a), 3)); n[:, 0] = n2[:, 0]; n[:, 2] = n2[:, 1]
        wa, wb = w[a] * (1 - t), w[b] * t
        k = pen / np.maximum(wa * (1 - t) + wb * t, 1e-18)
        dx = np.zeros_like(x); cnt = np.zeros(len(x))
        np.add.at(dx, a, (k * wa)[:, None] * n); np.add.at(cnt, a, 1)
        np.add.at(dx, b, (k * wb)[:, None] * n); np.add.at(cnt, b, 1)
        x += dx / np.maximum(cnt, 1)[:, None]

    def _chains(self, dt2):
        from scipy.linalg import solve_banded
        x, w = self.x, self.w
        C_ = self.cols                                  # (nv, nu)
        nv, nu = C_.shape
        d = x[C_[:, 1:]] - x[C_[:, :-1]]                # (nv, nu-1, 3)
        L = np.linalg.norm(d, axis=-1)
        n = d / np.maximum(L, 1e-12)[..., None]
        C = L - self.rest_along
        wa, wb = w[C_[:, :-1]], w[C_[:, 1:]]
        diag = wa + wb + self.stretch_comp / dt2 + 1e-30
        off = -wb[:, :-1] * (n[:, :-1] * n[:, 1:]).sum(-1)      # between constraint k and k+1
        m = nu - 1
        ab = np.zeros((3, nv * m))
        ab[1] = diag.ravel()
        up = np.zeros((nv, m)); up[:, 1:] = off          # superdiagonal: ab[0, j] = A[j-1, j]
        lo = np.zeros((nv, m)); lo[:, :-1] = off         # subdiagonal: ab[2, j] = A[j+1, j]
        ab[0] = up.ravel(); ab[2] = lo.ravel()
        dl = solve_banded((1, 1), ab, -C.ravel()).reshape(nv, m)
        imp = dl[..., None] * n                          # constraint k pushes point k+1 by +, point k by -
        dx = np.zeros((nv, nu, 3))
        dx[:, 1:] += imp
        dx[:, :-1] -= imp
        x[C_.ravel()] += (dx * w[C_][..., None]).reshape(-1, 3)

    def run(self, frames=None, on_frame=None):
        s = self.s
        frames = frames or int(s.fps * s.seconds)
        dt = 1.0 / s.fps / self.substeps
        t0 = time.perf_counter()
        for f in range(frames):
            for _ in range(self.substeps):
                self.substep(dt)
            if on_frame:
                on_frame(f, self.x)
        return time.perf_counter() - t0, frames

    def max_strain(self):
        a, b = self.along_edges
        L = np.linalg.norm(self.x[a] - self.x[b], axis=1)
        return float((L / self.rest_along - 1.0).max())
