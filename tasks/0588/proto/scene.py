"""Task 0588 prototype: one flat web sling draped over a box edge under a load (plain NumPy, metres, kg, s).

The box fills x <= 0, z <= 0 (its top face is z = 0, its side face x = 0); the edge runs along y at x = z = 0
with radius ``edge_r``. The strap starts flat on the top face from x = -top to x = +(length - top), sticking out
past the edge; its row at x = -top is held (the other side of the sling), its last row carries the load.
Every solver (own XPBD, Newton's VBD on the CPU, Blender's cloth) starts from this same grid.
"""
from dataclasses import dataclass, field
import numpy as np

G = 9.81


@dataclass
class Scene:
    width: float = 0.060          # a 2 t flat web sling: 60 mm wide
    thick: float = 0.006          # ~6 mm thick: its middle lies 3 mm off the steel
    length: float = 1.20
    top: float = 0.50             # length lying on the top face at the start
    cell: float = 0.005           # grid spacing
    lin_mass: float = 0.45        # kg per metre of strap
    load: float = 50.0            # kg hanging on the last row
    edge_r: float = 0.002         # edge radius (2 mm = a flame-cut plate edge; 15 mm = a rounded edge)
    box_half: tuple = (0.30, 0.30, 0.40)   # half sizes; box centre at (-hx, 0, -hz)
    mu: float = 0.30              # polyester on steel, planning number
    fps: int = 30
    seconds: float = 3.0
    slant_deg: float = 0.0        # strap crossing the edge at this angle from square
    driven: bool = False          # True: the load row is moved by the hang (0504's wrap gives where it ends up)
    ea: float = 6.5e5             # stretch stiffness E*A of the whole strap, N (2 t web: ~3 % at 2 t, planning number)

    @property
    def h(self):
        return 0.5 * self.thick

    def grid(self):
        nu = int(round(self.length / self.cell)) + 1
        nv = int(round(self.width / self.cell)) + 1
        u = np.linspace(0.0, self.length, nu) - self.top     # along the strap
        v = np.linspace(-0.5 * self.width, 0.5 * self.width, nv)
        U, V = np.meshgrid(u, v, indexing="ij")
        a = np.radians(self.slant_deg)
        X = U * np.cos(a) - V * np.sin(a)
        Y = U * np.sin(a) + V * np.cos(a)
        Z = np.full_like(X, self.h + 0.001)
        P = np.stack([X, Y, Z], -1).reshape(-1, 3)
        idx = np.arange(nu * nv).reshape(nu, nv)
        a0, b0, c0, d0 = idx[:-1, :-1], idx[1:, :-1], idx[1:, 1:], idx[:-1, 1:]
        tris = np.concatenate([np.stack([a0, b0, c0], -1).reshape(-1, 3),
                               np.stack([a0, c0, d0], -1).reshape(-1, 3)])
        m = np.full(nu * nv, self.lin_mass * self.length / (nu * nv))
        m[idx[-1]] += self.load / nv
        pinned = np.zeros(nu * nv, bool)
        pinned[idx[0]] = True
        return P, tris, m, pinned, (nu, nv)

    def driver(self, P_end):
        return EndDriver(self, P_end)

    # ---- the box as a distance field (rounded box) ----
    def box_centre(self):
        hx, hy, hz = self.box_half
        return np.array([-hx, 0.0, -hz])

    def sdf(self, P):
        """Signed distance of points to the box (negative inside) and its gradient."""
        c = self.box_centre()
        half = np.array(self.box_half) - self.edge_r
        p = P - c
        q = np.abs(p) - half
        qo = np.maximum(q, 0.0)
        out = np.linalg.norm(qo, axis=-1)
        inside = np.minimum(q.max(-1), 0.0)
        d = out + inside - self.edge_r
        # gradient: outside -> qo direction; inside -> the axis of the largest q
        g = np.where(out[:, None] > 1e-12, qo / np.maximum(out, 1e-12)[:, None], 0.0)
        k = q.argmax(-1)
        gi = np.zeros_like(P)
        gi[np.arange(len(P)), k] = 1.0
        g = np.where((out > 1e-12)[:, None], g, gi)
        return d, g * np.sign(p + 1e-15)


class EndDriver:
    """Moves the load row when the scene is driven: first swung down round the edge (a turn of the flat row about the
    edge line, 0 .. 1 s), then pulled along the strap's direction on the side face until the last stretch of strap
    carries the load's weight (T = load * g, strain T / EA), then held. The tension is what the hang (0504) gives;
    the solver only has to lay the strap on the part. The pull is fixed: the slack the round corner leaves
    (r (2 - pi/2)) plus the strap's stretch at the load (T / EA x length) - no feedback (tried: a feedback on the
    last rows' stretch kept pulling, because a local solver spreads the tension slowly along the strap)."""

    def __init__(self, scene, P_end, pull_speed=0.05):
        self.s = scene
        self.P0 = P_end.copy()
        a = np.radians(scene.slant_deg)
        self.d = np.array([0.0, np.sin(a), -np.cos(a)])    # down the side face along the strap
        self.pulled = 0.0
        self.speed = pull_speed
        self.target = scene.edge_r * (2.0 - 0.5 * np.pi) + scene.load * G / scene.ea * scene.length

    def at(self, t, dt, end_strain):
        s = min(1.0, t)
        ang = (0.5 - 0.5 * np.cos(np.pi * s)) * 0.5 * np.pi
        P = self.P0
        Q = np.stack([P[:, 0] * np.cos(ang) + P[:, 2] * np.sin(ang), P[:, 1],
                      P[:, 2] * np.cos(ang) - P[:, 0] * np.sin(ang)], 1)
        if t > 1.0:
            self.pulled = min(self.target, self.pulled + self.speed * dt)
        return Q + self.pulled * self.d
