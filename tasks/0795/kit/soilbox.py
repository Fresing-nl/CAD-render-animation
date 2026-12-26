"""A box of real sand (Newton's implicit MPM solver, Apache-2.0) with a tool that is driven through it.

Task 0795 (study): used by the owner's kit (``run_kit.py``) and by the prototype's "Live + grains" level. No Blender.
Lengths in metres, z up. The tool is a kinematic body: its path is given, the sand never pushes it back.
"""

from __future__ import annotations

import math

import numpy as np
import warp as wp

import newton
from newton.solvers import SolverImplicitMPM

# What a soil kind is for the solver. friction = tan(angle of repose); the rest in Pa.
SOILS = {
    "Dry sand": dict(density=1600.0, friction=0.68, yield_stress=0.0, tensile_yield_ratio=0.0),
    "Wet sand": dict(density=1900.0, friction=0.75, yield_stress=1500.0, tensile_yield_ratio=0.02),
    "Clay": dict(density=1900.0, friction=0.25, yield_stress=9000.0, tensile_yield_ratio=0.3),
    "Gravel": dict(density=1700.0, friction=0.85, yield_stress=0.0, tensile_yield_ratio=0.0),
    "Mud": dict(density=1500.0, friction=0.05, yield_stress=150.0, tensile_yield_ratio=0.0),
}


def plough_mesh(depth=0.55, width=0.5, above=0.6):
    """An invented plough share: a V-shaped wedge that points along +x, its tip leaning forward at the bottom.
    Origin at the ground line above the tip. Returns (vertices, triangles), closed, faces outwards."""
    w = width / 2
    #          x      y   z
    low = [(0.25, 0.0, -depth), (-0.45, w * 0.8, -depth), (-0.45, -w * 0.8, -depth)]
    top = [(-0.05, 0.0, above), (-0.45, w * 1.15, above), (-0.45, -w * 1.15, above)]
    v = np.array(low + top, dtype=np.float32)
    f = np.array([[0, 2, 1], [3, 4, 5], [0, 1, 4], [0, 4, 3], [1, 2, 5], [1, 5, 4], [2, 0, 3], [2, 3, 5]],
                 dtype=np.int32)
    return v, f


def spacing_for(count, volume):
    """The lump size (m) when ``count`` lumps fill ``volume`` m3."""
    return (volume / count) ** (1 / 3)


class SoilBox:
    """``count`` lumps of soil in a box; ``step(place, dt)`` moves the tool to ``place`` = (x, y, z, quaternion xyzw)
    and the soil by ``dt`` seconds."""

    def __init__(self, count, size=(6.0, 3.0, 0.9), soil="Dry sand", tool=None, tool_at=(0.6, 1.5, 0.9), device=None,
                 iterations=60, tolerance=1e-3, points=None, seed=1, walls=True, tool_friction=0.35):
        self.size = size
        s = SOILS[soil]
        L, W, D = size
        if points is None:
            a = spacing_for(count, L * W * D)
            n = [max(1, round(k / a)) for k in size]
            rng = np.random.default_rng(seed)
            g = np.stack(np.meshgrid(*[(np.arange(k) + 0.5) * e / k for k, e in zip(n, size)], indexing="ij"), -1)
            points = g.reshape(-1, 3) + rng.uniform(-0.45, 0.45, (n[0] * n[1] * n[2], 3)) * a
            self.count = len(points)
        else:
            self.count = len(points)
            a = spacing_for(self.count, L * W * D)
        self.lump = a
        self.voxel = 2.0 * a                      # eight lumps in a cell

        b = newton.ModelBuilder()
        SolverImplicitMPM.register_custom_attributes(b)
        cfg = newton.ModelBuilder.ShapeConfig(mu=0.6, density=0.0)
        b.add_ground_plane(cfg=cfg)
        if walls:
            t = 0.5
            for c, h in (((-t, W / 2, 0.5), (t, W, 3.0)), ((L + t, W / 2, 0.5), (t, W, 3.0)),
                         ((L / 2, -t, 0.5), (L, t, 3.0)), ((L / 2, W + t, 0.5), (L, t, 3.0))):
                b.add_shape_box(body=-1, xform=wp.transform(wp.vec3(*c), wp.quat_identity()), hx=h[0], hy=h[1], hz=h[2],
                                cfg=newton.ModelBuilder.ShapeConfig(mu=0.0, density=0.0))
        self.tool = tool if tool is not None else plough_mesh()
        self.at = np.array([*tool_at, 0, 0, 0, 1], dtype=np.float64)
        body = b.add_body(xform=wp.transform(wp.vec3(*tool_at), wp.quat_identity()), is_kinematic=True)
        b.add_shape_mesh(body=body, mesh=newton.Mesh(self.tool[0], self.tool[1].reshape(-1)),
                         cfg=newton.ModelBuilder.ShapeConfig(mu=tool_friction, density=1000.0))
        vol = a ** 3
        b.add_particles(pos=[wp.vec3(*p) for p in points] if self.count < 1 else points.astype(np.float32).tolist(),
                        vel=np.zeros((self.count, 3), np.float32).tolist(), mass=[s["density"] * vol] * self.count,
                        radius=[a * 0.5] * self.count)
        self.model = b.finalize(device=device)
        self.model.set_gravity((0.0, 0.0, -9.81))
        for k in ("friction", "yield_stress", "tensile_yield_ratio"):
            getattr(self.model.mpm, k).fill_(s[k])
        conf = SolverImplicitMPM.Config()
        conf.voxel_size = self.voxel
        conf.max_iterations = iterations
        conf.tolerance = tolerance
        self.solver = SolverImplicitMPM(self.model, config=conf)
        self.s0 = self.model.state()
        self.s1 = self.model.state()
        self.grains = None

    def _place(self, place, dt):
        p = np.asarray(place, dtype=np.float64)
        v = (p[:3] - self.at[:3]) / dt
        q0, q1 = self.at[3:], p[3:]
        if np.dot(q0, q1) < 0:
            q1 = -q1
        # turn from q0 to q1 as an angular speed
        x0, y0, z0, w0 = q0
        x1, y1, z1, w1 = q1
        dq = np.array([-w1 * x0 + x1 * w0 - y1 * z0 + z1 * y0, -w1 * y0 + x1 * z0 + y1 * w0 - z1 * x0,
                       -w1 * z0 - x1 * y0 + y1 * x0 + z1 * w0, w1 * w0 + x1 * x0 + y1 * y0 + z1 * z0])
        s = np.linalg.norm(dq[:3])
        w = dq[:3] / s * (2 * math.atan2(s, dq[3]) / dt) if s > 1e-9 else np.zeros(3)
        pose = np.array([p], dtype=np.float32)
        self.s0.body_q.assign(np.array([self.at], dtype=np.float32))
        self.s0.body_qd.assign(np.array([[*v, *w]], dtype=np.float32))
        self.s1.body_q.assign(pose)
        self.s1.body_qd.assign(self.s0.body_qd)
        self.at = p

    def step(self, place, dt, substeps=1):
        p0 = self.at.copy()
        p1 = np.asarray(place, dtype=np.float64)
        for i in range(substeps):
            t = (i + 1) / substeps
            q = p0[3:] * (1 - t) + p1[3:] * t * (1 if np.dot(p0[3:], p1[3:]) >= 0 else -1)
            self._place(np.r_[p0[:3] * (1 - t) + p1[:3] * t, q / np.linalg.norm(q)], dt / substeps)
            h = dt / substeps
            self.solver.step(self.s0, self.s1, None, None, h)
            self.solver.project_outside(self.s1, self.s1, h)
            if self.grains is not None:
                self.solver.update_particle_frames(self.s0, self.s1, h)
                self.solver.update_render_grains(self.s0, self.s1, self.grains, h)
            self.s0, self.s1 = self.s1, self.s0

    def add_grains(self, per_lump):
        """Finer grains that ride with the lumps, for the picture only."""
        self.grains = self.solver.sample_render_grains(self.s0, per_lump)

    @property
    def points(self):
        return self.s0.particle_q
