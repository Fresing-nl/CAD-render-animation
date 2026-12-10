"""Task 0591 prototype (branch only, never in the app): the kinematics of an invented 6-axis industrial robot.

The usual industrial layout – six turning axes, the last three meeting in one point (a "spherical wrist") – written
out from scratch in NumPy for this study:

* A1 turns about the vertical axis through the base's middle;
* A2 (shoulder) and A3 (elbow) turn about horizontal axes, A2 ``SHOULDER_X`` forward of A1 and ``SHOULDER_Z`` up;
* the forearm's middle line lies ``ELBOW_UP`` above the elbow's axis, A4 turns about it;
* A5 turns about a horizontal axis at the wrist centre, ``FOREARM`` along the forearm from the elbow;
* A6 turns the flange, ``FLANGE`` past the wrist centre.

All zero: upper arm straight up, forearm and flange pointing forward (+x). Positive A2 leans the upper arm forward,
positive A3 tips the forearm down (both right-handed about +y). The flange frame's z axis points out of the flange
(the tool's approach), its x axis up at zero. Lengths in mm, angles in radians.

Inverse kinematics in closed form: the wrist centre gives A1 (front / over the back), A2 and A3 (elbow up / down) from a
two-link arm in the arm's plane; A4 A5 A6 are the X-Y-X angles of what the wrist still has to turn (flip / no flip).
That is 8 answers; ``config`` gives each one the three flags a controller stores with a point (KUKA's "S" bits, ABB's
cfx, FANUC's "F/N U/D T/B" letters) and ``pick`` takes the one a program asks for, or the one nearest the joints
before (a straight move must not jump between answers).
"""
from __future__ import annotations

import math

import numpy as np

# ---- the invented robot (a ~20 kg, 1.7 m reach arm; nothing of a real maker's numbers) ----
SHOULDER_Z = 450.0     # A2's axis above the base's foot
SHOULDER_X = 150.0     # A2's axis forward of A1
UPPER = 700.0          # A2 -> A3
ELBOW_UP = 120.0       # the forearm's middle line above A3's axis
FOREARM = 760.0        # A3 -> wrist centre, along the forearm
FLANGE = 100.0         # wrist centre -> flange face

LIMITS_DEG = np.array([[-185, 185], [-140, 80], [-120, 155], [-350, 350], [-125, 125], [-350, 350]], float)
SPEED_DEG = np.array([200, 175, 190, 370, 310, 480], float)       # top speed of each axis, deg/s (invented)
ACCEL_DEG = np.array([600, 500, 560, 1400, 1200, 1800], float)    # its acceleration, deg/s^2 (invented)

L3 = math.hypot(FOREARM, ELBOW_UP)
PSI = math.atan2(ELBOW_UP, FOREARM)


def rx(a):
    c, s = np.cos(a), np.sin(a)
    o, z = np.ones_like(c), np.zeros_like(c)
    return np.stack([np.stack([o, z, z], -1), np.stack([z, c, -s], -1), np.stack([z, s, c], -1)], -2)


def ry(a):
    c, s = np.cos(a), np.sin(a)
    o, z = np.ones_like(c), np.zeros_like(c)
    return np.stack([np.stack([c, z, s], -1), np.stack([z, o, z], -1), np.stack([-s, z, c], -1)], -2)


def rz(a):
    c, s = np.cos(a), np.sin(a)
    o, z = np.ones_like(c), np.zeros_like(c)
    return np.stack([np.stack([c, -s, z], -1), np.stack([s, c, z], -1), np.stack([z, z, o], -1)], -2)


RY90 = ry(np.array(math.pi / 2))          # arm x (out of the wrist) -> flange z
RY90_T = RY90.T


def abc_to_matrix(a, b, c):
    """KUKA's A B C (degrees): turn C about x, then B about y, then A about z (fixed axes) = Rz(A) Ry(B) Rx(C)."""
    a, b, c = (np.radians(np.asarray(v, float)) for v in (a, b, c))
    return rz(a) @ ry(b) @ rx(c)


def matrix_to_abc(R):
    b = -np.arcsin(np.clip(R[..., 2, 0], -1, 1))
    a = np.arctan2(R[..., 1, 0], R[..., 0, 0])
    c = np.arctan2(R[..., 2, 1], R[..., 2, 2])
    return np.degrees(a), np.degrees(b), np.degrees(c)


def frames(q):
    """The world frames of the six joints' axes (origin, axis direction) at joint values ``q`` (..., 6): for checks
    and for the model maker (the axes in the CAD pose are ``frames(zeros)``)."""
    q = np.asarray(q, float)
    q1, q2, q3, q4, q5 = (q[..., i] for i in range(5))
    R1 = rz(q1)
    ex, ey, ez = np.eye(3)
    sh = R1 @ np.array([SHOULDER_X, 0.0, SHOULDER_Z])
    R2 = R1 @ ry(q2)
    el = sh + R2 @ np.array([0.0, 0.0, UPPER])
    R3 = R1 @ ry(q2 + q3)
    wc = el + R3 @ np.array([FOREARM, 0.0, ELBOW_UP])
    R4 = R3 @ rx(q4)
    R5 = R4 @ ry(q5)
    return [(np.zeros(3) + 0 * sh, R1 @ ez), (sh, R1 @ ey), (el, R2 @ ey), (el + R3 @ np.array([0, 0, ELBOW_UP]), R3 @ ex),
            (wc, R4 @ ey), (wc, R5 @ ex)]


def fk(q):
    """Flange pose (..., 4, 4) for joint values ``q`` (..., 6), radians, mm."""
    q = np.asarray(q, float)
    q1, q2, q3, q4, q5, q6 = (q[..., i] for i in range(6))
    R1 = rz(q1)
    R3 = R1 @ ry(q2 + q3)
    sh = R1 @ np.array([SHOULDER_X, 0.0, SHOULDER_Z])
    el = sh + (R1 @ ry(q2)) @ np.array([0.0, 0.0, UPPER])
    wc = el + R3 @ np.array([FOREARM, 0.0, ELBOW_UP])
    Rw = R3 @ rx(q4) @ ry(q5) @ rx(q6)
    Rf = Rw @ RY90
    p = wc + Rf[..., :, 2] * FLANGE
    T = np.zeros(q.shape[:-1] + (4, 4))
    T[..., :3, :3] = Rf
    T[..., :3, 3] = p
    T[..., 3, 3] = 1.0
    return T


def _wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def ik_all(T):
    """Every answer for flange poses ``T`` (N, 4, 4): (N, 8, 6) joint values and (N, 8) True where it exists.
    Answer k: bit 0 = over the back (A1 + 180°), bit 1 = elbow down, bit 2 = wrist flipped."""
    T = np.asarray(T, float).reshape(-1, 4, 4)
    n = len(T)
    R, p = T[:, :3, :3], T[:, :3, 3]
    wc = p - R[:, :, 2] * FLANGE
    q = np.zeros((n, 8, 6))
    ok = np.ones((n, 8), bool)
    rho = np.hypot(wc[:, 0], wc[:, 1])
    Ra = R @ RY90_T                                            # the arm's own wrist frame
    for back in (0, 1):
        q1 = np.arctan2(wc[:, 1], wc[:, 0]) + (np.pi if back else 0.0)
        r = rho * (-1.0 if back else 1.0)
        x = r - SHOULDER_X
        z = wc[:, 2] - SHOULDER_Z
        d2 = x * x + z * z
        cdel = (d2 - UPPER ** 2 - L3 ** 2) / (2 * UPPER * L3)
        reach = np.abs(cdel) <= 1.0 + 1e-12
        cdel = np.clip(cdel, -1, 1)
        for down in (0, 1):
            dl = np.arccos(cdel) * (-1.0 if down else 1.0)
            # planar arm: (x, -z) = UPPER (cos t1, sin t1) + L3 (cos t2, sin t2), t2 = t1 + dl
            t1 = np.arctan2(-z, x) - np.arctan2(L3 * np.sin(dl), UPPER + L3 * np.cos(dl))
            q2 = t1 + np.pi / 2
            phi = t1 + dl + PSI
            q3 = phi - q2
            R03 = rz(q1) @ ry(phi)
            M = np.swapaxes(R03, -1, -2) @ Ra                 # = Rx(q4) Ry(q5) Rx(q6)
            b = np.arccos(np.clip(M[:, 0, 0], -1, 1))
            a = np.arctan2(M[:, 1, 0], -M[:, 2, 0])
            c = np.arctan2(M[:, 0, 1], M[:, 0, 2])
            sing = np.abs(np.sin(b)) < 1e-9                    # A5 = 0: only A4 + A6 is known
            if sing.any():
                tot = np.arctan2(M[sing, 2, 1], M[sing, 1, 1])
                a = a.copy(); c = c.copy()
                a[sing] = 0.0
                c[sing] = tot
            for flip in (0, 1):
                k = back | (down << 1) | (flip << 2)
                if flip:
                    q[:, k] = np.stack([q1, q2, q3, a + np.pi, -b, c + np.pi], -1)
                else:
                    q[:, k] = np.stack([q1, q2, q3, a, b, c], -1)
                ok[:, k] = reach
    q = _wrap(q)
    return q, ok


def config(q):
    """The three flags of a pose, as controllers store them: (over the back, elbow down, wrist flipped) – each 0 / 1.
    Read from the joints the same way ``ik_all`` numbers its answers (KUKA S bits 0, 1, 2 mean the same three
    things, with KUKA's own signs)."""
    q = np.asarray(q, float)
    wc = fk_wrist(q)
    a1 = q[..., 0]
    front = wc[..., 0] * np.cos(a1) + wc[..., 1] * np.sin(a1)
    back = (front < 0).astype(int)
    # elbow: the angle between upper arm and forearm (dl of ik_all) is positive for "up"
    dl = q[..., 1] + q[..., 2] - PSI - (q[..., 1] - np.pi / 2)
    dl = _wrap(dl)
    down = (dl < 0).astype(int)
    flip = (_wrap(q[..., 4]) < 0).astype(int)
    return back, down, flip


def fk_wrist(q):
    q = np.asarray(q, float)
    R1 = rz(q[..., 0])
    sh = R1 @ np.array([SHOULDER_X, 0.0, SHOULDER_Z])
    el = sh + (R1 @ ry(q[..., 1])) @ np.array([0.0, 0.0, UPPER])
    return el + (R1 @ ry(q[..., 1] + q[..., 2])) @ np.array([FOREARM, 0.0, ELBOW_UP])


def within_limits(q):
    lo, hi = np.radians(LIMITS_DEG[:, 0]), np.radians(LIMITS_DEG[:, 1])
    return np.all((q >= lo - 1e-9) & (q <= hi + 1e-9), axis=-1)


def unwrap_to(q, near):
    """A4 and A6 can turn more than a full turn: take the value 2π·k from ``q`` that lies nearest ``near``
    (KUKA's T bits / ABB's cf4 cf6 say which turn a taught point means)."""
    q = np.array(q, float)
    for i in (3, 5):
        q[..., i] = near[..., i] + _wrap(q[..., i] - near[..., i])
    return q


def pick(T, near=None, flags=None):
    """One answer per pose: the one with these ``flags`` (back, down, flip) if given, else nearest ``near`` (N, 6).
    Answers outside the joint limits are refused. Returns (N, 6) and (N,) True where an answer was found."""
    qa, ok = ik_all(T)
    n = len(qa)
    if near is not None:
        nr = np.broadcast_to(np.asarray(near, float), (n, 6))
        qa = unwrap_to(qa, nr[:, None, :])
    ok = ok & within_limits(qa)
    if flags is not None:
        k = flags[0] | (flags[1] << 1) | (flags[2] << 2)
        return qa[:, k], ok[:, k]
    if near is None:
        near = np.zeros((n, 6))
    w = np.array([3.0, 3.0, 3.0, 1.0, 1.0, 1.0])            # big axes count more
    cost = np.sum(w * (qa - np.asarray(near, float)[:, None, :]) ** 2, -1)
    cost[~ok] = np.inf
    k = np.argmin(cost, 1)
    return qa[np.arange(n), k], np.isfinite(cost[np.arange(n), k])


def pick_path(T, q0):
    """A straight / round move: the answer nearest the joints one sample before, all along (no jump of answer)."""
    out = np.zeros((len(T), 6))
    ok = np.ones(len(T), bool)
    prev = np.asarray(q0, float)
    qa, oka = ik_all(T)
    w = np.array([3.0, 3.0, 3.0, 1.0, 1.0, 1.0])
    for i in range(len(T)):
        cand = unwrap_to(qa[i], prev[None, :])
        good = oka[i] & within_limits(cand)
        cost = np.sum(w * (cand - prev) ** 2, -1)
        cost[~good] = np.inf
        k = int(np.argmin(cost))
        ok[i] = np.isfinite(cost[k])
        out[i] = cand[k]
        prev = out[i]
    return out, ok


def dls_step(q, T_goal, lam=0.05):
    """One step of the numeric way (damped least squares on a finite-difference Jacobian) – for the comparison only."""
    q = np.asarray(q, float)
    T = fk(q)
    e_p = T_goal[:3, 3] - T[:3, 3]
    Re = T_goal[:3, :3] @ T[:3, :3].T
    ang = np.array([Re[2, 1] - Re[1, 2], Re[0, 2] - Re[2, 0], Re[1, 0] - Re[0, 1]]) * 0.5
    e = np.r_[e_p, ang * 1000.0]                              # 1 rad ~ 1 m
    J = np.zeros((6, 6))
    h = 1e-6
    for i in range(6):
        dq = np.zeros(6); dq[i] = h
        T2 = fk(q + dq)
        R2 = T2[:3, :3] @ T[:3, :3].T
        J[:3, i] = (T2[:3, 3] - T[:3, 3]) / h
        J[3:, i] = np.array([R2[2, 1] - R2[1, 2], R2[0, 2] - R2[2, 0], R2[1, 0] - R2[0, 1]]) * 0.5 / h * 1000.0
    dq = J.T @ np.linalg.solve(J @ J.T + (lam * 1000.0) ** 2 * np.eye(6), e)
    return q + dq, float(np.linalg.norm(e_p))
