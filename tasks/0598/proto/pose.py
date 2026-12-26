"""Study 0598 – put an imported test vehicle's parts where a ride result says (Blender). The part logic is
0306's ``blender_bake.py`` loop (body, solid axles, independent corners through ``kin`` + ``core/linkages``, steer,
spin); the body's pose is ``ride_terrain``'s 4x4 instead of round 1's small-angle one.

A prototype shortcut as in 0306: object matrices per part; the app would drive joints.
"""

from __future__ import annotations

import os
import sys

import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
for p in (ROOT, HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

from fresing_render.core import linkages as LK   # noqa: E402
import kin as K                                  # noqa: E402
import ride as R                                 # noqa: E402

LINK_OF = {"Lower arm": 1, "Upright": 2, "Upper arm": 3, "Trailing arm": 1}


def _side(name):
    return 1 if " L " in f" {name} " or name.endswith(" L") else -1 if " R " in f" {name} " else 0


def _axle(name):
    return 0 if name.startswith("Front") else 1 if name.startswith("Rear") else None


def _pose3d(pose, plane):
    import math
    th, t1, t2 = pose
    c, s_ = math.cos(th), math.sin(th)
    m = Matrix.Identity(4)
    if plane == "yz":
        m[1][1], m[1][2], m[2][1], m[2][2] = c, -s_, s_, c
        m[1][3], m[2][3] = t1, t2
    else:
        m[0][0], m[0][2], m[2][0], m[2][2] = c, -s_, s_, c
        m[0][3], m[2][3] = t1, t2
    return m


def _mirror(m):
    S = Matrix.Diagonal((1, -1, 1, 1))
    return S @ m @ S


class Poser:
    def __init__(self, veh, parts, res):
        """``res``: an npz of ride_terrain.save (body, travel, steer, spin)."""
        self.veh, self.parts, self.res = veh, parts, res
        self.cad = {o.name: o.matrix_world.copy() for o in parts}
        self.whs = R.wheels_of(veh)
        self.mech = {ai: K.KINDS[a.kind](a.points) for ai, a in enumerate(veh.axles) if a.kind in K.KINDS}
        self.solvers = {}
        for o in parts:
            o.rotation_mode = "QUATERNION"

    def _wheel(self, axle, side):
        for i, w in enumerate(self.whs):
            if w.axle == axle and w.side == side:
                return i

    def _links(self, corner, travel):
        lk, wl, wheel, _ = self.mech[corner[0]]
        s = self.solvers.get(corner)
        if s is None:
            s = self.solvers[corner] = LK.Solver(lk)
            s.reset()
        try:
            s.value_for(LK.Height(wl, wheel, (0.0, wheel[1]), (0.0, 1.0)), travel)
        except LK.Unreachable:
            pass
        return s.poses

    def body(self, f):
        return Matrix(np.asarray(self.res["body"][f]).tolist())

    def apply(self, f):
        veh, res = self.veh, self.res
        B = self.body(f)
        for o in self.parts:
            name = o.get("fr_name", o.name)
            Mc = self.cad[o.name]
            ai, sd = _axle(name), _side(name)
            if ai is None or sd == 0 or name.endswith("Axle") or "Track rod" in name:
                if ai is not None and veh.axles[ai].kind.startswith("SOLID") and (name.endswith("Axle") or "Track rod" in name):
                    wl, wr = self._wheel(ai, 1), self._wheel(ai, -1)
                    h = 0.5 * (res["travel"][wl, f] + res["travel"][wr, f])
                    rl = (res["travel"][wl, f] - res["travel"][wr, f]) / veh.axles[ai].track
                    c = Vector((veh.axles[ai].x, 0.0, veh.axles[ai].wheel_r))
                    A = Matrix.Translation((0, 0, h)) @ Matrix.Translation(c) @ Matrix.Rotation(rl, 4, "X") \
                        @ Matrix.Translation(-c)
                    o.matrix_world = B @ A @ Mc
                else:
                    o.matrix_world = B @ Mc
                continue
            a = veh.axles[ai]
            wi = self._wheel(ai, sd)
            tr = float(res["travel"][wi, f])
            wc = Vector(a.points["wheel"])
            wc.y *= sd
            steer = float(res["steer"][wi, f])
            spin = float(res["spin"][wi, f])
            is_wheel = name.endswith("Tyre") or name.endswith("Rim")
            if a.kind.startswith("SOLID"):
                wl, wr = self._wheel(ai, 1), self._wheel(ai, -1)
                h = 0.5 * (res["travel"][wl, f] + res["travel"][wr, f])
                rl = (res["travel"][wl, f] - res["travel"][wr, f]) / a.track
                c = Vector((a.x, 0.0, a.wheel_r))
                A = Matrix.Translation((0, 0, h)) @ Matrix.Translation(c) @ Matrix.Rotation(rl, 4, "X") \
                    @ Matrix.Translation(-c)
                if "Leaf" in name or "Shackle" in name or "hanger" in name:
                    o.matrix_world = B @ (A if "Leaf" in name else Matrix.Identity(4)) @ Mc
                    continue
                kp = Vector(a.points.get("kingpin", a.points["wheel"]))
                kp.y *= sd
                St = Matrix.Translation(kp) @ Matrix.Rotation(steer, 4, "Z") @ Matrix.Translation(-kp) if a.steered \
                    else Matrix.Identity(4)
                Sp = Matrix.Translation(wc) @ Matrix.Rotation(spin, 4, "Y") @ Matrix.Translation(-wc) \
                    if is_wheel else Matrix.Identity(4)
                o.matrix_world = B @ A @ St @ Sp @ Mc
                continue
            poses = self._links((ai, sd), tr)
            plane = "yz" if a.kind != "TRAILING_ARM" else "xz"
            _lk, wl_, _w, _kp = self.mech[ai]
            key = next((k for k in LINK_OF if name.endswith(k)), None)
            li = LINK_OF.get(key, wl_) if key else wl_
            if a.kind == "TRAILING_ARM":
                li = 1
            Lm = _pose3d(poses[li], plane)
            if sd < 0 and plane == "yz":
                Lm = _mirror(Lm)
            if key in ("Lower arm", "Upper arm", "Trailing arm") or name.endswith(("Damper", "Spring", "Coil over", "Tie rod")):
                if key is None and a.kind != "TRAILING_ARM":
                    Lm = _pose3d(poses[1], plane)
                    Lm = _mirror(Lm) if sd < 0 else Lm
                    Lm = Matrix.Identity(4) if not name.endswith("Tie rod") else Lm
                o.matrix_world = B @ Lm @ Mc
                continue
            Wm = _pose3d(poses[wl_], plane)
            if sd < 0 and plane == "yz":
                Wm = _mirror(Wm)
            if a.steered:
                p0 = Vector(a.points["lca_out"])
                p1 = Vector(a.points["uca_out"])
                p0.y *= sd
                p1.y *= sd
                ax = (p1 - p0).normalized()
                St = Matrix.Translation(p0) @ Matrix.Rotation(steer, 4, ax) @ Matrix.Translation(-p0)
            else:
                St = Matrix.Identity(4)
            Sp = Matrix.Translation(wc) @ Matrix.Rotation(spin, 4, "Y") @ Matrix.Translation(-wc) \
                if is_wheel else Matrix.Identity(4)
            o.matrix_world = B @ Wm @ St @ Sp @ Mc
