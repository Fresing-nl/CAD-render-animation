"""Study 0808: the exact special cases, worked out by formulas for all frames at once (no steps, no Newton).
Written apart from loops.py on purpose: the tests compare the two."""
import numpy as np


def _rot(d, v):
    d = np.asarray(d, float) / np.linalg.norm(d)
    v = np.asarray(v, float)
    K = np.array([[0, -d[2], d[1]], [d[2], 0, -d[0]], [-d[1], d[0], 0]])
    return np.eye(3) + np.sin(v)[..., None, None] * K + (1 - np.cos(v))[..., None, None] * (K @ K)


def _root(A, B, C, side):
    """A cos x + B sin x = C: the answer on one side (+1 / -1); NaN = out of reach."""
    with np.errstate(invalid="ignore"):
        return np.arctan2(B, A) + side * np.arccos(C / np.hypot(A, B))


def _wrap(x):
    return (x + np.pi) % (2 * np.pi) - np.pi


def swash(geo, height, tilt_x, tilt_y, rotor):
    """{joint: values} over the frames, m and rad."""
    c = 1e-3 * np.asarray(geo["centre"], float)
    h, tx, ty, ps = np.broadcast_arrays(*[np.atleast_1d(np.asarray(x, float)) for x in (height, tilt_x, tilt_y, rotor)])
    R = _rot((1, 0, 0), tx) @ _rot((0, 1, 0), ty)
    y, z = np.array([0, 1.0, 0]), np.array([0, 0, 1.0])
    p = 1e-3 * np.asarray(geo["pin"], float) - c                         # ring twist: the pin stays in the plane y = 0
    a, b = (R @ p) @ y, (R @ np.cross(z, p)) @ y
    tw = _wrap(np.arctan2(-a, b) if np.ndim(a) else np.arctan2(-a, b))
    tw = np.where(np.abs(tw) > np.pi / 2, _wrap(tw + np.pi), tw)
    s = 1e-3 * np.asarray(geo["sc_ring"], float) - c                     # ring turn: the scissor's ball in the hub's plane
    n = _rot(z, ps) @ np.asarray(geo["sc_axis"], float)
    sz, sr = np.array([0, 0, s[2]]), np.array([s[0], s[1], 0])
    Q = R @ _rot(z, tw)
    dot = lambda v: np.einsum("fi,fi->f", Q @ v, n)                      # noqa: E731
    A, B, C = dot(sr), dot(np.cross(z, sr)), -dot(sz)
    r1, r2 = _root(A, B, C, 1), _root(A, B, C, -1)
    turn = np.where(np.abs(_wrap(r1 - ps)) < np.abs(_wrap(r2 - ps)), r1, r2)
    turn = ps + _wrap(turn - ps)
    out = {"Ring twist": tw, "Ring turn": turn}
    S = Q @ _rot(z, turn)
    up = np.stack([0 * h, 0 * h, h], -1)
    o = np.array([0, 0, 1e-3 * geo["hub_z"]])
    for k, f in enumerate(geo["feather"]):
        la, lb = 1e-3 * np.asarray(geo["link_a"][k]), 1e-3 * np.asarray(geo["link_b"][k])
        L2 = float((la - lb) @ (la - lb))
        w = np.einsum("fij,j->fi", S, la - c) + c + up - o                # ring ball seen from the hub, then un-turned
        w = np.einsum("fji,fj->fi", _rot(z, ps), w)
        f = np.asarray(f, float)
        q = lb - o
        q0, q1, q2 = f * (q @ f), q - f * (q @ f), np.cross(f, q)
        A, B = w @ q1, w @ q2
        C = (np.einsum("fi,fi->f", w, w) + q @ q - L2) / 2 - w @ q0
        cad = _root(*(np.array([v]) for v in ((la - o) @ q1, (la - o) @ q2, ((la - o) @ (la - o) + q @ q - L2) / 2 - (la - o) @ q0)), 1)
        out[f"Blade {k + 1}"] = _wrap(_root(A, B, C, 1 if abs(_wrap(cad[0])) < 1e-6 else -1))
    return out


def textbook_blade(geo, k, height, tilt_x, tilt_y, rotor):
    """The first-order formula of the textbooks: blade angle = (rise of the ring under the link) / horn."""
    x, y = 1e-3 * geo["link_a"][k][0], 1e-3 * geo["link_a"][k][1]
    c, s = np.cos(rotor), np.sin(rotor)
    px, py = c * x - s * y, s * x + c * y
    return (np.asarray(height) + py * tilt_x - px * tilt_y) / (1e-3 * geo["horn"])


def universal(beta, turn_in):
    """One universal joint with the shafts beta apart: tan(out) = tan(in) / cos(beta) (the input fork in the plane's normal)."""
    return np.unwrap(np.arctan2(np.sin(turn_in), np.cos(turn_in) * np.cos(beta)))
