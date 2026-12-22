"""Sand in a box that travels with the tool (task 0795, prototype): Newton's implicit MPM behind HELPER-API.md section 6.

The box covers ``ground`` cells [corner, corner + (nx, ny)). When it moves on, lumps that fall behind it go back to the
ground (``out``) and the same lumps are filled in at the front, on the same lattice: no seam, and their number stays."""

from __future__ import annotations

import math

import numpy as np
import warp as wp

wp.config.quiet = True
import newton  # noqa: E402
from newton.solvers import SolverImplicitMPM  # noqa: E402

SOILS = {                                   # friction = tan(slope); the rest in Pa
    0: dict(density=1600.0, friction=0.68, yield_stress=0.0, tensile_yield_ratio=0.0),
    1: dict(density=1900.0, friction=0.75, yield_stress=1500.0, tensile_yield_ratio=0.02),
    2: dict(density=1900.0, friction=0.25, yield_stress=9000.0, tensile_yield_ratio=0.3),
    3: dict(density=1700.0, friction=0.85, yield_stress=0.0, tensile_yield_ratio=0.0),
    4: dict(density=1500.0, friction=0.05, yield_stress=150.0, tensile_yield_ratio=0.0),
}


def smooth(a, r):
    """Three running means of 2 r + 1 cells each way; the rim counts as going on level."""
    w = 2 * r + 1
    for _ in range(2):
        for ax in (0, 1):
            p = [(0, 0), (0, 0)]
            p[ax] = (r, r)
            c = np.cumsum(np.pad(a, p, mode="edge"), axis=ax, dtype=np.float64)
            c = np.concatenate([np.zeros_like(c[:1] if ax == 0 else c[:, :1]), c], axis=ax)
            a = ((c[w:] - c[:-w]) if ax == 0 else (c[:, w:] - c[:, :-w])) / w
    return a


class Sand:
    NAME, VERSION, LEVELS = "sand", "1", ("grains",)

    def __init__(self, settings, arrays, device):
        self.s, self.a, self.dev = settings, arrays, device
        self.cell = settings["cell"]
        self.nx, self.ny = settings["box"]                      # cells
        self.corner = np.array(settings["corner"], int)         # cells
        self.depth = settings["depth"]                          # m under the lowest ground of the box at the start
        self.lump = a = settings["lump"]
        self.kind = SOILS[int(settings.get("kind", 0))]
        self.bodies, self.model = {}, None
        L, W = self.nx * self.cell, self.ny * self.cell
        self.low = math.floor((float(arrays["ground"].min()) - self.depth) / a) * a
        self.max = int(L * W * (float(arrays["ground"].max()) - self.low + 0.02) / a ** 3 * settings.get("spare", 1.6)) + 500
        self.marks = {}

    def body(self, id, points, faces, friction=0.35):
        self.bodies[id] = (np.asarray(points, np.float32), np.asarray(faces, np.int32), friction)
        self.model = None

    # ---- set-up ------------------------------------------------------------------------------------------------------
    def _lattice(self, i0, j0, i1, j1):
        """Lumps under the ground over the cells i0 <= i < i1, j0 <= j < j1, on a lattice fixed to the world."""
        a, c = self.lump, self.cell
        x = np.arange(math.ceil(i0 * c / a - 0.5), math.ceil(i1 * c / a - 0.5)) * a + a / 2
        y = np.arange(math.ceil(j0 * c / a - 0.5), math.ceil(j1 * c / a - 0.5)) * a + a / 2
        g = self.a["ground"]
        top = float(g.max())
        z = np.arange(0, int((top - self.low) / a) + 2) * a + a / 2 + self.low
        X, Y, Z = np.meshgrid(x, y, z, indexing="ij")
        i = np.clip(np.floor(X / c).astype(int) - self.corner[0], 0, self.nx - 1)
        j = np.clip(np.floor(Y / c).astype(int) - self.corner[1], 0, self.ny - 1)
        ok = Z < g[j, i]
        return np.stack([X[ok], Y[ok], Z[ok]], 1)

    def _build(self, places):
        b = newton.ModelBuilder()
        SolverImplicitMPM.register_custom_attributes(b)
        b.add_ground_plane(height=self.low, cfg=newton.ModelBuilder.ShapeConfig(mu=0.6, density=0.0))
        L, W, t = self.nx * self.cell, self.ny * self.cell, 0.5
        wall = newton.ModelBuilder.ShapeConfig(mu=0.0, density=1000.0)
        self.wall = b.add_body(xform=self._wall_at(), is_kinematic=True)
        for (x, y), (hx, hy) in (((-L / 2 - t, 0), (t, W)), ((L / 2 + t, 0), (t, W)), ((0, -W / 2 - t), (L, t)),
                                 ((0, W / 2 + t), (L, t))):
            b.add_shape_box(body=self.wall, xform=wp.transform(wp.vec3(x, y, 0), wp.quat_identity()), hx=hx, hy=hy,
                            hz=6.0, cfg=wall)
        self.order = []
        for id, (p, f, mu) in self.bodies.items():
            k = b.add_body(xform=wp.transform(wp.vec3(*places[id][:3]), wp.quat(*places[id][3:])), is_kinematic=True)
            b.add_shape_mesh(body=k, mesh=newton.Mesh(p, f.reshape(-1)),
                             cfg=newton.ModelBuilder.ShapeConfig(mu=mu, density=1000.0))
            self.order.append((id, k))
        q = self._lattice(self.corner[0], self.corner[1], self.corner[0] + self.nx, self.corner[1] + self.ny)
        n, m = len(q), self.max
        if n > m:
            m = self.max = int(n * 1.2)
        parked = np.tile([[0.0, 0.0, -1000.0]], (m - n, 1))
        a = self.lump
        b.add_particles(pos=np.concatenate([q, parked]).astype(np.float32).tolist(), vel=np.zeros((m, 3)).tolist(),
                        mass=[self.kind["density"] * a ** 3] * m, radius=[a / 2] * m)
        self.model = b.finalize(device=self.dev)
        self.model.set_gravity((0.0, 0.0, -9.81))
        for k in ("friction", "yield_stress", "tensile_yield_ratio"):
            getattr(self.model.mpm, k).fill_(self.kind[k])
        self.on = np.arange(m) < n
        conf = SolverImplicitMPM.Config()
        conf.voxel_size, conf.max_iterations, conf.tolerance = 2.0 * a, self.s.get("iterations", 50), 1e-3
        conf.volume_recovery_time = 0.1                             # else sand that runs in behind a tool packs together
        for k_, v_ in self.s.get("solver", {}).items():
            setattr(conf, k_, v_)
        self.solver = SolverImplicitMPM(self.model, config=conf)
        self._flags()
        self.s0, self.s1 = self.model.state(), self.model.state()
        self.at = {id: np.array(places[id], float) for id in self.bodies}
        self.h0 = self._columns(q)                              # the lattice's own height, to take its ripple away
        self.g0 = self.a["ground"].copy()

    def _flags(self):
        f = np.where(self.on, int(newton.ParticleFlags.ACTIVE), 0).astype(np.int32)
        self.model.particle_flags.assign(f)
        if hasattr(self, "solver"):
            self.solver._mpm_model.refresh_particle_flags()         # Newton keeps masks of its own: without this a lump
            #                                                        switched on later has no strength and falls

    def _wall_at(self):
        c = (self.corner + np.array([self.nx, self.ny]) / 2) * self.cell
        return wp.transform(wp.vec3(float(c[0]), float(c[1]), 0.0), wp.quat_identity())

    # ---- a step --------------------------------------------------------------------------------------------------------
    def run(self, dt, steps, places, jump=False, corner=None):
        if self.model is None:
            self._build(places)
            jump = True
        self.left = np.zeros((self.ny, self.nx), np.float32)
        if corner is not None and tuple(corner) != tuple(self.corner):
            self._travel(np.array(corner, int))
        h = dt / steps
        for k in range(steps):
            t = (k + 1) / steps
            q0, q1, qd = self.s0.body_q.numpy(), self.s1.body_q.numpy(), self.s0.body_qd.numpy()
            w = np.array(self._wall_at(), np.float32)
            q0[self.wall] = q1[self.wall] = w
            qd[self.wall] = 0
            for id, b in self.order:
                A, B = self.at[id], np.asarray(places[id], float)
                if jump:
                    A = B
                r = B[3:] * (1 if A[3:] @ B[3:] >= 0 else -1)
                pa, pb = (np.r_[A[:3] * (1 - u) + B[:3] * u, A[3:] * (1 - u) + r * u] for u in (k / steps, t))
                for p in (pa, pb):
                    p[3:] /= np.linalg.norm(p[3:])
                q0[b], q1[b] = pa, pb
                qd[b] = np.r_[(pb[:3] - pa[:3]) / h, _spin(pa[3:], pb[3:], h)]
            self.s0.body_q.assign(q0)
            self.s1.body_q.assign(q1)
            self.s0.body_qd.assign(qd)
            self.s1.body_qd.assign(qd)
            self.solver.step(self.s0, self.s1, None, None, h)
            self.solver.project_outside(self.s1, self.s1, h)
            self.s0, self.s1 = self.s1, self.s0
        self.at = {id: np.array(places[id], float) for id in self.bodies}

    def _travel(self, corner):
        """The box moves to ``corner``; self.a["ground"] already holds the ground over the NEW box."""
        q = self.s0.particle_q.numpy()
        old, self.corner = self.corner, corner
        c = self.cell
        lo, hi = corner * c, (corner + (self.nx, self.ny)) * c
        out = self.on & ((q[:, 0] < lo[0]) | (q[:, 0] >= hi[0]) | (q[:, 1] < lo[1]) | (q[:, 1] >= hi[1]))
        new = []                                                # the strips that are in the new box and not in the old
        a0, b0 = old, old + (self.nx, self.ny)
        a1, b1 = corner, corner + (self.nx, self.ny)
        if a1[0] > a0[0]:
            new.append((max(b0[0], a1[0]), a1[1], b1[0], b1[1]))
        elif a1[0] < a0[0]:
            new.append((a1[0], a1[1], min(a0[0], b1[0]), b1[1]))
        x0, x1 = max(a0[0], a1[0]), min(b0[0], b1[0])
        if x0 < x1 and a1[1] > a0[1]:
            new.append((x0, max(b0[1], a1[1]), x1, b1[1]))
        elif x0 < x1 and a1[1] < a0[1]:
            new.append((x0, a1[1], x1, min(a0[1], b1[1])))
        add = np.concatenate([self._lattice(*n) for n in new]) if new else np.zeros((0, 3))
        self.on &= ~out
        free = np.nonzero(~self.on)[0]
        k = min(len(free), len(add))
        self.short = len(add) - k                               # more soil than spare lumps: said, not hidden
        use = free[:k]
        q[use] = add[:k]
        q[free[k:]] = (0, 0, -1000)
        self.on[use] = True
        self._flags()
        for s in (self.s0, self.s1):
            s.particle_q.assign(q)
            v = s.particle_qd.numpy()
            v[free] = 0
            s.particle_qd.assign(v)
            for name, rest in (("particle_qd_grad", 0.0), ("particle_elastic_strain", np.eye(3)), ("particle_Jp", 1.0),
                               ("particle_stress", 0.0), ("particle_transform", np.eye(3))):
                x = getattr(s.mpm, name).numpy()
                x[free] = rest
                getattr(s.mpm, name).assign(x)
        # the lattice height over the new box: kept where the boxes share cells, new in the strips
        self._shift_ref(old)

    def _shift_ref(self, old):
        d = self.corner - old
        g = self.a["ground"].copy()
        g0, h0 = g.copy(), None
        full = self._columns(self._lattice(self.corner[0], self.corner[1], self.corner[0] + self.nx, self.corner[1] + self.ny))
        h0 = full
        sx = (slice(max(0, d[0]), self.nx + min(0, d[0])), slice(max(0, -d[0]), self.nx + min(0, -d[0])))
        sy = (slice(max(0, d[1]), self.ny + min(0, d[1])), slice(max(0, -d[1]), self.ny + min(0, -d[1])))
        if abs(d[0]) < self.nx and abs(d[1]) < self.ny:
            g0[sy[1], sx[1]] = self.g0[sy[0], sx[0]]
            h0[sy[1], sx[1]] = self.h0[sy[0], sx[0]]
        self.g0, self.h0 = g0, h0

    # ---- what comes back ----------------------------------------------------------------------------------------------
    def _columns(self, q):
        """The surface over every cell: the tops of the lumps, each a ball a little bigger than its share, smoothed."""
        c, R = self.cell, 0.95 * self.lump
        r = int(math.ceil(R / c))
        x, y = q[:, 0] / c - self.corner[0], q[:, 1] / c - self.corner[1]
        i, j = np.floor(x).astype(int), np.floor(y).astype(int)
        h = np.full((self.ny + 2 * r, self.nx + 2 * r), self.low, np.float64)
        ok = (i >= 0) & (i < self.nx) & (j >= 0) & (j < self.ny)
        x, y, z, i, j = x[ok], y[ok], q[ok, 2], i[ok], j[ok]
        # only lumps near the top of their column can show
        top = np.full((self.ny + 2 * r) * (self.nx + 2 * r), -1e9)
        k = (j + r) * (self.nx + 2 * r) + i + r
        np.maximum.at(top, k, z)
        near = z > top[k] - 2 * self.lump
        x, y, z, i, j = x[near], y[near], z[near], i[near], j[near]
        for dj in range(-r, r + 1):
            for di in range(-r, r + 1):
                d2 = ((i + di + 0.5 - x) ** 2 + (j + dj + 0.5 - y) ** 2) * c * c
                m = d2 < R * R
                np.maximum.at(h, (j[m] + dj + r, i[m] + di + r), z[m] + np.sqrt(R * R - d2[m]) - 0.45 * self.lump)
        return smooth(h[r:-r, r:-r], max(1, round(0.7 * self.lump / c)))

    def write(self, slot):
        q = self.s0.particle_q.numpy()[self.on]
        n = min(len(q), len(slot["points"]))
        slot["points"][:n] = q[:n]
        slot["speed"][:n] = self.s0.particle_qd.numpy()[self.on][:n]
        h = self._columns(q)
        k = np.clip(1.6 - smooth(np.abs(h - self.h0), 2) / (0.35 * self.lump), 0, 1)
        k = smooth(k * k * (3 - 2 * k), 2)                      # 1 = ground nothing moved: as it was, exactly
        slot["top"][:] = self.g0 * k + h * (1 - k)
        return n

    def keep(self, mark):
        """A mark. The solver's memory of its last step (its first guess for the next) is dropped here AND in ``back``:
        only so do both roads go on with the same numbers."""
        s = self.s0
        self.solver.reset(s, flags=0)
        self.marks[mark] = ([a.numpy().copy() for a in self._arrays(s)], self.on.copy(), self.corner.copy(),
                            {k: v.copy() for k, v in self.at.items()}, self.g0.copy(), self.h0.copy())

    @staticmethod
    def _arrays(s):
        return [s.particle_q, s.particle_qd, s.mpm.particle_qd_grad, s.mpm.particle_elastic_strain, s.mpm.particle_Jp,
                s.mpm.particle_stress, s.mpm.particle_transform]

    def back(self, mark):
        m = self.marks.get(mark)
        if m is None:
            return False
        for s in (self.s0, self.s1):
            for a, v in zip(self._arrays(s), m[0]):
                a.assign(v)
        self.on, self.corner = m[1].copy(), m[2].copy()
        self.at, self.g0, self.h0 = {k: v.copy() for k, v in m[3].items()}, m[4].copy(), m[5].copy()
        self._flags()
        self.solver.reset(self.s0, flags=0)
        return True

    def close(self):
        self.model = None
        self.marks.clear()


def _spin(a, b, h):
    x0, y0, z0, w0 = a
    x1, y1, z1, w1 = b
    d = np.array([-w1 * x0 + x1 * w0 - y1 * z0 + z1 * y0, -w1 * y0 + x1 * z0 + y1 * w0 - z1 * x0,
                  -w1 * z0 - x1 * y0 + y1 * x0 + z1 * w0, w1 * w0 + x1 * x0 + y1 * y0 + z1 * z0])
    s = np.linalg.norm(d[:3])
    return d[:3] / s * (2 * math.atan2(s, d[3]) / h) if s > 1e-9 else np.zeros(3)
