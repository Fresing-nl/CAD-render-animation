"""Task 0591 prototype (branch only): a small KUKA-KRL-like reader and motion planner, written for this study.

Reads a ``.src`` (the motion lines) and its ``.dat`` (the taught points), the subset most cell programs live on:

    PTP / LIN / CIRC  <point>  [C_PTP | C_DIS]        moves; CIRC <aux>, <end>
    $VEL.CP = m/s     BAS(#VEL_PTP, %)   $APO.CDIS = mm   speeds and the rounding of corners
    $TOOL = TOOL_DATA[n]   $BASE = BASE_DATA[n]         tool and base frames (from the .dat)
    $OUT[n] = TRUE/FALSE   WAIT SEC s                   the gripper and pauses
    DECL E6POS P = {X, Y, Z, A, B, C, S, T, E1}         a taught point (mm, deg; S/T = the arm's configuration)
    DECL E6AXIS H = {A1 … A6, E1}                       a joint point

and plans it like a controller would, as far as one can without the maker's secret planner:
* PTP: every axis moves at once and they arrive together; the slowest axis (top speed x BAS %, its acceleration) sets
  the time, the others follow its profile scaled (a trapezoid);
* LIN / CIRC: the tool point runs the straight line / circle with a trapezoid at $VEL.CP and $ACC.CP; the tool turns
  from start to end orientation along the way (slerp), at most $VEL.ORI1; the track E1 moves in step;
* C_DIS between two LIN/CIRC moves: the corner is cut by a curve that starts and ends $APO.CDIS from it, at the same
  speed (no stop); C_PTP is kept as an exact stop here (said in the report);
* $OUT[1] closes the gripper (0.3 s); a part under the tool when it closes is carried until it opens.

The result (``Plan``) gives the tool point, the flange and the joints at any times; ``exact_path`` the program's own
straight lines / circles / corner curves to measure against.
"""
from __future__ import annotations

import math
import re
from dataclasses import dataclass, field

import numpy as np

import robot_kin as K

E1_SPEED, E1_ACC = 1500.0, 1500.0      # the track: mm/s, mm/s^2 (invented)
GRIP_TIME = 0.3


def pose(xyz, R):
    T = np.eye(4)
    T[:3, :3] = R
    T[:3, 3] = xyz
    return T


def inv(T):
    Ti = np.eye(4)
    Ti[:3, :3] = T[:3, :3].T
    Ti[:3, 3] = -T[:3, :3].T @ T[:3, 3]
    return Ti


def quat(R):
    """Unit quaternion (w, x, y, z) of a rotation matrix."""
    m = R
    t = m[0, 0] + m[1, 1] + m[2, 2]
    if t > 0:
        s = math.sqrt(t + 1.0) * 2
        q = [0.25 * s, (m[2, 1] - m[1, 2]) / s, (m[0, 2] - m[2, 0]) / s, (m[1, 0] - m[0, 1]) / s]
    elif m[0, 0] > m[1, 1] and m[0, 0] > m[2, 2]:
        s = math.sqrt(1.0 + m[0, 0] - m[1, 1] - m[2, 2]) * 2
        q = [(m[2, 1] - m[1, 2]) / s, 0.25 * s, (m[0, 1] + m[1, 0]) / s, (m[0, 2] + m[2, 0]) / s]
    elif m[1, 1] > m[2, 2]:
        s = math.sqrt(1.0 + m[1, 1] - m[0, 0] - m[2, 2]) * 2
        q = [(m[0, 2] - m[2, 0]) / s, (m[0, 1] + m[1, 0]) / s, 0.25 * s, (m[1, 2] + m[2, 1]) / s]
    else:
        s = math.sqrt(1.0 + m[2, 2] - m[0, 0] - m[1, 1]) * 2
        q = [(m[1, 0] - m[0, 1]) / s, (m[0, 2] + m[2, 0]) / s, (m[1, 2] + m[2, 1]) / s, 0.25 * s]
    q = np.array(q)
    return q / np.linalg.norm(q)


def qmat(q):
    """Rotation matrices of quaternions (..., 4)."""
    q = np.asarray(q, float)
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    w, x, y, z = (q[..., i] for i in range(4))
    return np.stack([np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)], -1),
                     np.stack([2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)], -1),
                     np.stack([2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)], -1)], -2)


def slerp(q0, q1, u):
    u = np.asarray(u, float)[..., None]
    d = float(np.dot(q0, q1))
    if d < 0:
        q1, d = -q1, -d
    if d > 0.9995:
        q = q0 + u * (q1 - q0)
        return q / np.linalg.norm(q, axis=-1, keepdims=True)
    th = math.acos(d)
    return (np.sin((1 - u) * th) * q0 + np.sin(u * th) * q1) / math.sin(th)


def angle_between(q0, q1):
    return 2 * math.acos(min(1.0, abs(float(np.dot(q0, q1)))))


def trapezoid(dist, v, a):
    """Time of a rest-to-rest move and its normalised profile s(t) in 0..1."""
    dist = abs(dist)
    if dist < 1e-12:
        return 0.0, lambda t: np.ones_like(np.asarray(t, float))
    ta = v / a
    if a * ta * ta >= dist:                       # never reaches top speed: a triangle
        ta = math.sqrt(dist / a)
        v = a * ta
        T = 2 * ta
    else:
        T = dist / v + ta

    def s(t):
        t = np.clip(np.asarray(t, float), 0, T)
        out = np.where(t < ta, 0.5 * a * t * t,
                       np.where(t > T - ta, dist - 0.5 * a * (T - t) ** 2, 0.5 * a * ta * ta + v * (t - ta)))
        return out / dist
    return T, s


# ---------------------------------------------------------------- reading


@dataclass
class Point:
    name: str
    T: np.ndarray | None = None          # pose in its base (mm)
    q: np.ndarray | None = None          # joint point (rad)
    s: int | None = None
    t: int | None = None
    e1: float = 0.0


@dataclass
class Cmd:
    kind: str                            # PTP LIN CIRC OUT WAIT
    line: int
    text: str
    target: str = ""
    aux: str = ""
    approx: str = ""                     # C_PTP / C_DIS / ""
    vel_cp: float = 0.0
    vel_ptp: float = 100.0
    cdis: float = 0.0
    tool: str = ""
    base: str = ""
    out: tuple = ()
    wait: float = 0.0


_FIELD = re.compile(r"([A-Z]+\d*)\s+(-?[\d.]+(?:E-?\d+)?|'B[01]+'|\d+)", re.I)


def _num(v: str) -> float:
    if v.upper().startswith("'B"):
        return float(int(v[2:-1], 2))
    return float(v)


def read_dat(text: str) -> tuple[dict, dict]:
    """Points and frames: DECL E6POS / E6AXIS / FRAME lines, and TOOL_DATA[n] / BASE_DATA[n] = {…}."""
    points, frames = {}, {}
    for raw in text.splitlines():
        ln = raw.split(";")[0].strip()
        m = re.match(r"(?:DECL\s+)?(E6POS|E6AXIS|FRAME|POS|AXIS)?\s*([A-Z_][\w\[\]]*)\s*=\s*\{(.*)\}", ln, re.I)
        if not m:
            continue
        kind, name, body = (m.group(1) or "FRAME").upper(), m.group(2).upper(), m.group(3)
        f = {k.upper(): _num(v) for k, v in _FIELD.findall(body)}
        if kind in ("E6AXIS", "AXIS"):
            q = np.radians([f.get(f"A{i}", 0.0) for i in range(1, 7)])
            points[name] = Point(name, q=q, e1=f.get("E1", 0.0))
        else:
            R = K.abc_to_matrix(f.get("A", 0.0), f.get("B", 0.0), f.get("C", 0.0))
            T = pose([f.get("X", 0.0), f.get("Y", 0.0), f.get("Z", 0.0)], R)
            if kind == "FRAME" or name.startswith(("TOOL_DATA", "BASE_DATA")):
                frames[name] = T
            else:
                points[name] = Point(name, T=T, s=int(f["S"]) if "S" in f else None,
                                     t=int(f["T"]) if "T" in f else None, e1=f.get("E1", 0.0))
    return points, frames


def read_src(text: str) -> tuple[list[Cmd], list[str]]:
    """The motion lines, each with the speeds / frames in force at it. Unknown lines are listed, not guessed."""
    cmds, skipped = [], []
    st = dict(vel_cp=0.5, vel_ptp=100.0, cdis=10.0, tool="", base="")
    for i, raw in enumerate(text.splitlines(), 1):
        ln = raw.split(";")[0].strip()
        u = ln.upper()
        if not ln or u.startswith(("DEF ", "END", "INI", "&")):
            continue
        if m := re.match(r"\$VEL\.CP\s*=\s*([\d.]+)", u):
            st["vel_cp"] = float(m.group(1))
        elif m := re.match(r"BAS\s*\(\s*#VEL_PTP\s*,\s*([\d.]+)\s*\)", u):
            st["vel_ptp"] = float(m.group(1))
        elif m := re.match(r"BAS\s*\(\s*#VEL_CP\s*,\s*([\d.]+)\s*\)", u):
            st["vel_cp"] = float(m.group(1))
        elif m := re.match(r"\$APO\.CDIS\s*=\s*([\d.]+)", u):
            st["cdis"] = float(m.group(1))
        elif m := re.match(r"\$TOOL\s*=\s*(TOOL_DATA\[\d+\])", u):
            st["tool"] = m.group(1)
        elif m := re.match(r"\$BASE\s*=\s*(BASE_DATA\[\d+\])", u):
            st["base"] = m.group(1)
        elif m := re.match(r"\$OUT\[(\d+)\]\s*=\s*(TRUE|FALSE)", u):
            cmds.append(Cmd("OUT", i, ln, out=(int(m.group(1)), m.group(2) == "TRUE")))
        elif m := re.match(r"WAIT\s+SEC\s+([\d.]+)", u):
            cmds.append(Cmd("WAIT", i, ln, wait=float(m.group(1))))
        elif m := re.match(r"(PTP|LIN)\s+(\w+)\s*(C_PTP|C_DIS)?", u):
            cmds.append(Cmd(m.group(1), i, ln, target=m.group(2), approx=m.group(3) or "", **st))
        elif m := re.match(r"CIRC\s+(\w+)\s*,\s*(\w+)\s*(C_DIS)?", u):
            cmds.append(Cmd("CIRC", i, ln, aux=m.group(1), target=m.group(2), approx=m.group(3) or "", **st))
        else:
            skipped.append(f"line {i}: {ln}")
    return cmds, skipped


# ---------------------------------------------------------------- planning


@dataclass
class Seg:
    """A stretch of time: a PTP (joints), a chain of LIN/CIRC moves (dense tool path), a pause or a gripper move."""
    kind: str
    t0: float
    t1: float
    lines: list = field(default_factory=list)
    q0: np.ndarray | None = None
    q1: np.ndarray | None = None
    prof: object = None
    e0: float = 0.0
    e1: float = 0.0
    path_p: np.ndarray | None = None     # (n, 3) tool point in the world along the chain
    path_q: np.ndarray | None = None     # (n, 4) its orientation
    path_e: np.ndarray | None = None     # (n,) the track
    path_s: np.ndarray | None = None     # (n,) length along
    q_start: np.ndarray | None = None
    grip: tuple = ()                     # (from, to) gripper 0 open .. 1 closed


def circle_points(p0, pa, p1, n):
    """n points on the circle through p0, pa, p1, from p0 to p1 through pa; and its radius."""
    a, b = pa - p0, p1 - p0
    nrm = np.cross(a, b)
    nn = np.linalg.norm(nrm)
    if nn < 1e-9:
        raise ValueError("CIRC: the three points lie on one line")
    nrm /= nn
    # centre: p0 + x a + y b with |c - p0| = |c - pa| = |c - p1|
    A = np.array([[a @ a, a @ b], [a @ b, b @ b]])
    xy = np.linalg.solve(A, 0.5 * np.array([a @ a, b @ b]))
    c = p0 + xy[0] * a + xy[1] * b
    r = np.linalg.norm(p0 - c)
    u = (p0 - c) / r
    v = np.cross(nrm, u)
    ang = lambda p: math.atan2((p - c) @ v, (p - c) @ u) % (2 * math.pi)   # noqa: E731
    th1 = ang(p1)
    th_a = ang(pa)
    if th_a > th1:                       # pa is not between: go the other way round
        v = -v
        th1 = ang(p1)
    th = np.linspace(0, th1, n)
    return c + r * (np.cos(th)[:, None] * u + np.sin(th)[:, None] * v), r


class Plan:
    def __init__(self, src: str, dat: str, robroot=None, step=0.25):
        self.points, self.frames = read_dat(dat)
        self.cmds, self.skipped = read_src(src)
        self.robroot = np.eye(4) if robroot is None else robroot     # the robot's foot on the track at E1 = 0
        self.step = step                                             # mm between points of a dense path
        self.segs: list[Seg] = []
        self.warnings: list[str] = []
        self.exact: list[np.ndarray] = []        # the program's own geometry, for the accuracy check (world mm)
        self._plan()

    # -- frames
    def base(self, c: Cmd):
        return self.frames.get(c.base, np.eye(4))

    def tool(self, c: Cmd):
        return self.frames.get(c.tool, np.eye(4))

    def foot(self, e1: float):
        """The robot's base frame in the world with the track at e1 (mm, along the world's x)."""
        T = self.robroot.copy()
        T[0, 3] += e1
        return T

    def tcp_world(self, c: Cmd, name: str):
        pt = self.points[name]
        return self.base(c) @ pt.T, pt

    def flange_in_robot(self, Tw_tcp, e1, tool):
        return inv(self.foot(e1)) @ Tw_tcp @ inv(tool)

    def joints_for(self, c: Cmd, name: str, near):
        """A taught point -> joints, by its S / T bits when it has them (as the controller does), else nearest."""
        pt = self.points[name]
        if pt.q is not None:
            return pt.q.copy(), pt.e1
        Tw, _ = self.tcp_world(c, name)
        Tf = self.flange_in_robot(Tw, pt.e1, self.tool(c))
        if pt.s is not None:
            flags = (pt.s & 1, (pt.s >> 1) & 1, (pt.s >> 2) & 1)
            q, ok = K.pick(Tf[None], flags=flags)
            q = q[0]
            if pt.t is not None:              # T bits: bit i set = axis i+1 negative (which turn of A1 / A4 / A6)
                for i in (0, 3, 5):
                    neg = (pt.t >> i) & 1
                    if neg and q[i] > 0 and q[i] - 2 * math.pi >= math.radians(K.LIMITS_DEG[i, 0]):
                        q[i] -= 2 * math.pi
                    elif not neg and q[i] < 0 and q[i] + 2 * math.pi <= math.radians(K.LIMITS_DEG[i, 1]):
                        q[i] += 2 * math.pi
        else:
            q, ok = K.pick(Tf[None], near=near[None])
            q = q[0]
        if not ok[0]:
            self.warnings.append(f"line {c.line}: {name} cannot be reached with its configuration")
        return q, pt.e1

    # -- the plan
    def _plan(self):
        t = 0.0
        q = None
        e1 = 0.0
        grip = 0.0
        cmds = self.cmds
        i = 0
        while i < len(cmds):
            c = cmds[i]
            if c.kind == "PTP":
                q1, e_1 = self.joints_for(c, c.target, q if q is not None else np.zeros(6))
                if q is None:                  # the first PTP: the robot is there at t = 0
                    q, e1 = q1, e_1
                    self.segs.append(Seg("HOLD", 0.0, 0.0, [c.line], q0=q, q1=q, e0=e1, e1=e1))
                    i += 1
                    continue
                dq = np.abs(q1 - q)
                frac = c.vel_ptp / 100.0
                times = []
                for k in range(6):
                    times.append(trapezoid(dq[k], math.radians(K.SPEED_DEG[k]) * frac, math.radians(K.ACCEL_DEG[k]))[0])
                times.append(trapezoid(e_1 - e1, E1_SPEED * frac, E1_ACC)[0])
                lead = int(np.argmax(times))
                T = max(times)
                if lead < 6:
                    _, prof = trapezoid(dq[lead], math.radians(K.SPEED_DEG[lead]) * frac, math.radians(K.ACCEL_DEG[lead]))
                else:
                    _, prof = trapezoid(e_1 - e1, E1_SPEED * frac, E1_ACC)
                self.segs.append(Seg("PTP", t, t + T, [c.line], q0=q, q1=q1, prof=prof, e0=e1, e1=e_1))
                t += T
                q, e1 = q1, e_1
                i += 1
            elif c.kind in ("LIN", "CIRC"):
                chain = [c]
                while chain[-1].approx == "C_DIS" and i + len(chain) < len(cmds) and \
                        cmds[i + len(chain)].kind in ("LIN", "CIRC"):
                    chain.append(cmds[i + len(chain)])
                seg = self._chain(chain, t, q, e1)
                self.segs.append(seg)
                t = seg.t1
                q, e1 = seg.q1, seg.e1
                i += len(chain)
            elif c.kind == "OUT":
                to = 1.0 if c.out[1] else 0.0
                self.segs.append(Seg("GRIP", t, t + GRIP_TIME, [c.line], q0=q, q1=q, e0=e1, e1=e1, grip=(grip, to)))
                grip = to
                t += GRIP_TIME
                i += 1
            elif c.kind == "WAIT":
                self.segs.append(Seg("HOLD", t, t + c.wait, [c.line], q0=q, q1=q, e0=e1, e1=e1))
                t += c.wait
                i += 1
        self.duration = t

    def _chain(self, chain, t0, q0, e0):
        """LIN / CIRC moves joined by C_DIS: one dense tool path, one speed profile (stops only at its ends)."""
        c0 = chain[0]
        tool = self.tool(c0)
        T_start = self.foot(e0) @ K.fk(q0) @ tool
        nodes = [(T_start[:3, 3], quat(T_start[:3, :3]), e0)]
        pieces = []                          # (points (n, 3), from node, to node)
        for c in chain:
            Tw, pt = self.tcp_world(c, c.target)
            p1, r1 = Tw[:3, 3], quat(Tw[:3, :3])
            if c.kind == "LIN":
                L = np.linalg.norm(p1 - nodes[-1][0])
                n = max(2, int(math.ceil(L / self.step)) + 1)
                pts = nodes[-1][0] + np.linspace(0, 1, n)[:, None] * (p1 - nodes[-1][0])
            else:
                Ta, _ = self.tcp_world(c, c.aux)
                circ, rad = circle_points(nodes[-1][0], Ta[:3, 3], p1, 3)
                L_est = rad * 2 * math.pi
                pts, _ = circle_points(nodes[-1][0], Ta[:3, 3], p1, max(8, int(L_est / self.step)))
                L = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
                n = max(8, int(math.ceil(L / self.step)) + 1)
                pts, _ = circle_points(nodes[-1][0], Ta[:3, 3], p1, n)
            pieces.append(pts)
            nodes.append((p1, r1, pt.e1))
        # the program's own path (before corners are cut) for the accuracy check
        self.exact.append(np.concatenate(pieces))
        # cut the corners: a quadratic curve from cdis before to cdis after each inner node
        P, Q, E = [], [], []
        for k, pts in enumerate(pieces):
            seglen = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
            L = seglen[-1]
            cut_in = min(chain[k - 1].cdis, 0.45 * L) if k > 0 else 0.0
            cut_out = min(chain[k].cdis, 0.45 * L) if k < len(pieces) - 1 else 0.0
            if k < len(pieces) - 1:
                nxt = pieces[k + 1]
                Ln = np.sum(np.linalg.norm(np.diff(nxt, axis=0), axis=1))
                cut_out = min(cut_out, 0.45 * Ln)
            keep = (seglen >= cut_in - 1e-9) & (seglen <= L - cut_out + 1e-9)
            u = seglen[keep] / max(L, 1e-9)
            q_a, q_b = nodes[k][1], nodes[k + 1][1]
            P.append(pts[keep])
            Q.append(slerp(q_a, q_b, u))
            E.append(nodes[k][2] + u * (nodes[k + 1][2] - nodes[k][2]))
            if k < len(pieces) - 1 and cut_out > 0:          # the corner's curve
                a = np.interp(L - cut_out, seglen, np.arange(len(pts)))
                a_pt = pts[int(a)] + (a - int(a)) * (pts[min(int(a) + 1, len(pts) - 1)] - pts[int(a)])
                nxt = pieces[k + 1]
                nlen = np.r_[0, np.cumsum(np.linalg.norm(np.diff(nxt, axis=0), axis=1))]
                b = np.interp(cut_out, nlen, np.arange(len(nxt)))
                b_pt = nxt[int(b)] + (b - int(b)) * (nxt[min(int(b) + 1, len(nxt) - 1)] - nxt[int(b)])
                m = pts[-1]
                n = max(4, int(math.ceil(2 * cut_out / self.step)))
                w = np.linspace(0, 1, n)[1:-1, None]
                curve = (1 - w) ** 2 * a_pt + 2 * w * (1 - w) * m + w * w * b_pt
                qa_ = Q[-1][-1]
                qb_ = slerp(nodes[k + 1][1], nodes[k + 2][1], np.array(cut_out / max(Ln, 1e-9)))
                P.append(curve)
                Q.append(slerp(qa_, qb_, w[:, 0]))
                E.append(np.full(len(curve), nodes[k + 1][2]))
        P, Q, E = np.concatenate(P), np.concatenate(Q), np.concatenate(E)
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]
        L = s[-1]
        ang = sum(angle_between(nodes[k][1], nodes[k + 1][1]) for k in range(len(nodes) - 1))
        v = min(cc.vel_cp for cc in chain) * 1000.0
        T_pos, prof = trapezoid(L, v, 2300.0)
        T_ori, prof_o = trapezoid(ang, math.radians(200.0), math.radians(400.0))
        if T_ori > T_pos:                    # the turn of the tool takes longer than the way: it sets the time
            T_pos, prof = T_ori, prof_o
        seg = Seg("CP", t0, t0 + T_pos, [cc.line for cc in chain], q0=q0, prof=prof, e0=e0, e1=nodes[-1][2],
                  path_p=P, path_q=Q, path_e=E, path_s=s / max(L, 1e-9), q_start=q0)
        seg.tool = tool
        # joints at the chain's end (the nearest answer all along: a straight move never jumps answers)
        qs, ok = self._cp_joints(seg, np.linspace(0, 1, 200))
        seg.q1 = qs[-1]
        if not ok.all():
            self.warnings.append(f"lines {seg.lines[0]}-{seg.lines[-1]}: the straight move leaves the robot's reach")
        dq = np.abs(np.diff(qs, axis=0)) / (T_pos / 199)
        over = dq / np.radians(K.SPEED_DEG)
        if over.max() > 1.0:
            ax = int(np.argmax(over.max(0)))
            self.warnings.append(f"lines {seg.lines[0]}-{seg.lines[-1]}: A{ax + 1} would need {over.max():.1f} x its "
                                 "top speed (near a singularity): the real robot slows down or stops here")
        return seg

    def _cp_at(self, seg, u):
        """Tool point world pose and track at path fractions u."""
        idx = np.interp(u, seg.path_s, np.arange(len(seg.path_s)))
        i0 = np.clip(np.floor(idx).astype(int), 0, len(seg.path_s) - 2)
        f = (idx - i0)[:, None]
        p = seg.path_p[i0] * (1 - f) + seg.path_p[i0 + 1] * f
        qq = seg.path_q[i0] * (1 - f) + seg.path_q[i0 + 1] * f
        e = seg.path_e[i0] * (1 - f[:, 0]) + seg.path_e[i0 + 1] * f[:, 0]
        T = np.zeros((len(u), 4, 4))
        T[:, :3, :3] = qmat(qq)
        T[:, :3, 3] = p
        T[:, 3, 3] = 1
        return T, e

    def _cp_joints(self, seg, u):
        Tw, e = self._cp_at(seg, np.asarray(u, float))
        foot_inv = np.array([inv(self.foot(x)) for x in e])
        Tf = foot_inv @ Tw @ inv(seg.tool)
        return K.pick_path(Tf, seg.q_start)

    def sample(self, times):
        """Joints (n, 6), track (n,), gripper (n,), tool point world (n, 4, 4) and the segment index at given times."""
        times = np.asarray(times, float)
        q = np.zeros((len(times), 6))
        e = np.zeros(len(times))
        g = np.zeros(len(times))
        which = np.zeros(len(times), int)
        grip = 0.0
        last = self.segs[0]
        for k, s in enumerate(self.segs):
            sel = (times >= s.t0) & ((times < s.t1) | ((k == len(self.segs) - 1) & (times <= s.t1 + 1e-9)))
            which[sel] = k
            if not sel.any():
                if s.kind == "GRIP":
                    grip = s.grip[1]
                last = s
                continue
            tt = times[sel] - s.t0
            if s.kind in ("PTP", "HOLD", "GRIP"):
                w = s.prof(tt)[:, None] if s.kind == "PTP" else np.zeros((sel.sum(), 1))
                q[sel] = s.q0 + w * (s.q1 - s.q0)
                e[sel] = s.e0 + w[:, 0] * (s.e1 - s.e0)
                g[sel] = grip
                if s.kind == "GRIP":
                    gg = np.clip(tt / GRIP_TIME, 0, 1)
                    g[sel] = s.grip[0] + (s.grip[1] - s.grip[0]) * (0.5 - 0.5 * np.cos(math.pi * gg))
                    grip = s.grip[1]
            else:
                u = s.prof(tt)
                qq, _ok = self._cp_joints(s, u)
                q[sel] = qq
                _, e[sel] = self._cp_at(s, u)
                g[sel] = grip
            last = s
        after = times > self.duration
        if after.any():
            q[after] = last.q1
            e[after] = last.e1
            g[after] = grip
        tcp = np.array([self.foot(x) for x in e]) @ K.fk(q) @ self.one_tool()
        return q, e, g, tcp, which

    def one_tool(self):
        """This prototype runs one tool for the whole program."""
        tools = {c.tool for c in self.cmds if c.tool}
        return self.frames.get(next(iter(tools)), np.eye(4)) if tools else np.eye(4)
