"""Study 0808: the other way to build a solver – every part free in space (6 numbers each), every joint an equation.
Only to weigh it against loops.py: same answers, how fast? Least squares, so repeated constraints do no harm."""
import numpy as np

from loops import Ball, OnLine, OnPlane, Rod, _side, _turn


def _skew(v):
    return np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]])


class Bodies:
    def __init__(self, lp):
        self.lp = lp
        self.names = list(lp.order)
        self.ix = {n: 6 * i for i, n in enumerate(self.names)}
        self.P = {n: (np.eye(3), np.zeros(3)) for n in self.names}
        self.P[""] = (np.eye(3), np.zeros(3))
        self.sub = 0

    def _add(self, rows, res, n, E, x, sign):
        if n:
            i = self.ix[n]
            r = np.zeros((len(E), 6 * len(self.names)))
            r[:, i:i + 3] = sign * E
            r[:, i + 3:i + 6] = -sign * E @ _skew(x)
            return r
        return 0.0

    def _dirs(self, a, b, da, us, rows, res):
        """Direction da of a stays square to the directions us of b."""
        Ra, Rb = self.P[a][0], self.P[b][0]
        x = Ra @ da
        for u in us:
            w = Rb @ u
            r = np.zeros(6 * len(self.names))
            c = np.cross(x, w) * self.lp.size
            if a:
                r[self.ix[a] + 3:self.ix[a] + 6] += c
            if b:
                r[self.ix[b] + 3:self.ix[b] + 6] -= c
            rows.append(r[None])
            res.append([float(x @ w) * self.lp.size])

    def system(self, val):
        rows, res = [], []
        at = self.lp._at
        for n in self.names:
            j = self.lp.J[n]
            u, v = _side(j.d)
            Rb, _t = self.P[j.on]
            if j.kind == "turn":
                xa, xb = at(self.P, n, j.o), at(self.P, j.on, j.o)
                E = np.eye(3)
                rows.append(self._add(0, 0, n, E, xa, 1) + self._add(0, 0, j.on, E, xb, -1))
                res.append(xa - xb)
                self._dirs(n, j.on, j.d, (u, v), rows, res)
                if not j.free:                               # the angle given
                    self._dirs(n, j.on, u, (_turn(j.d, val[n]) @ v,), rows, res)
            else:
                xa, xb = at(self.P, n, j.o), at(self.P, j.on, j.o)
                E = np.array([Rb @ u, Rb @ v] + ([] if j.free else [Rb @ j.d]))
                rows.append(self._add(0, 0, n, E, xa, 1) + self._add(0, 0, j.on, E, xa, -1))
                res.append(E @ (xa - xb) - ([0, 0] if j.free else [0, 0, val[n]]))
                self._dirs(n, j.on, j.d, (u, v), rows, res)
                self._dirs(n, j.on, u, (v,), rows, res)
        for t in self.lp.ties:
            if isinstance(t, Rod):
                xa, xb = at(self.P, t.a, t.pa), at(self.P, t.b, t.pb)
                e = xa - xb
                L = np.linalg.norm(e)
                E, r = (e / L)[None], np.array([L - t.L])
            else:
                xa, xb = at(self.P, t.a, t.p), at(self.P, t.b, t.p)
                Rb = self.P[t.b][0]
                E = np.eye(3) if isinstance(t, Ball) else (Rb @ t.normal)[None] if isinstance(t, OnPlane) else \
                    np.array([Rb @ t.u, Rb @ t.v])
                r = E @ (xa - xb)
                if isinstance(t, (OnPlane, OnLine)):
                    xb = xa
            rows.append(self._add(0, 0, t.a, E, xa, 1) + self._add(0, 0, t.b, E, xb, -1))
            res.append(r)
        return np.concatenate([np.atleast_1d(r) for r in res]), np.vstack(rows)

    def solve(self, val, n_max=15):
        for _ in range(n_max):
            r, A = self.system(val)
            self.sub += 1
            if np.abs(r).max() < 1e-11:
                return
            dx = np.linalg.lstsq(A, -r, rcond=1e-9)[0]
            for n in self.names:
                i = self.ix[n]
                R, t = self.P[n]
                w = dx[i + 3:i + 6]
                a = np.linalg.norm(w)
                q = _turn(w / a, a) if a > 1e-15 else np.eye(3)
                self.P[n] = (q @ R, q @ t + dx[i:i + 3])
        raise RuntimeError("did not close")
