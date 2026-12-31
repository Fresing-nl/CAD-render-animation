"""1034a - the camera of a photo, and how far the thing's outline lies from the photo's.

A photo's table gives, for places on the thing (mm), where they are seen in the photo (its pixels). The camera - where it stood, where it
looked, its lens - is the one that brings them closest together; what is left over is the difference, in the photo's pixels and, at the
place's own distance, in mm. A place is (x, y, z), or ("ring", radius, z, -1 or +1): the left or right end of a round rim as it is seen.
"""
import math

import numpy as np


def rot(a, b, c):
    """Look: a = compass, b = up, c = roll (radians). Camera looks along -z, x right, y up."""
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    f = np.array((-sa * cb, ca * cb, sb))
    r = np.array((ca, sa, 0.))
    u = np.cross(r, f)
    r, u = r * cc + u * sc, u * cc - r * sc
    return np.stack((r, u, -f))


def place(p, eye):
    if p[0] != "ring":
        return np.array(p, float)
    _, r, z, s = p[:4]
    c = np.array(p[4] if len(p) > 4 else (0., 0.))
    d = math.hypot(*(eye[:2] - c))
    a = math.atan2(*(eye[:2] - c)[::-1]) + s * math.acos(min(1, r / d))
    return np.array((c[0] + r * math.cos(a), c[1] + r * math.sin(a), z))


def see(q, pts, w, h):
    """Pixels and distances. q = eye (mm, 3), compass, up, roll, log of the lens (in picture widths)."""
    R = rot(*q[3:6])
    P = np.array([place(p, q[:3]) for p in pts])
    c = (P - q[:3]) @ R.T
    z = np.maximum(-c[:, 2], 1.)
    f = math.exp(q[6]) * w
    return np.c_[w / 2 + f * c[:, 0] / z, h / 2 - f * c[:, 1] / z], z, f


def solve(pts, px, w, h, lens=None, tries=36, far=(600, 9000), middle=None, level=False):
    """Best camera over many starts (Levenberg-Marquardt). lens: known focal length in picture widths; level: held straight."""
    px = np.array(px, float)
    m = np.array(middle if middle is not None else np.mean([p for p in pts if p[0] != "ring"] or [(0, 0, 300)], 0), float)
    best = None
    for t in range(tries):
        a = 2 * math.pi * t / tries
        for up in (.12, .5, 1.1):
            f0 = lens or 1.3
            size = max(np.ptp(px[:, 0]), np.ptp(px[:, 1]))
            span = 700. if len(pts) < 2 else max(60., np.linalg.norm(np.ptp([place(p, m + (5000, 0, 0)) for p in pts], 0)))
            d = np.clip(f0 * w * span / size, *far)
            eye = m + d * np.array((math.sin(a) * math.cos(up), -math.cos(a) * math.cos(up), math.sin(up)))
            q = np.r_[eye, a, -up, 0., math.log(f0)]
            free = np.array((1, 1, 1, 1, 1, 0 if level else 1, 0 if lens else 1), bool)
            step = np.array((1, 1, 1, 1e-4, 1e-4, 1e-4, 1e-4))
            res = lambda q: np.r_[(see(q, pts, w, h)[0] - px).ravel(), 25 * (q[6] - math.log(f0)) if not lens else 0.]
            mu, e = 1e-2, res(q)
            for _ in range(60):
                J = np.stack([(res(q + step * (np.arange(7) == i)) - e) / step[i] for i in range(7)], 1)[:, free]
                A = J.T @ J
                try:
                    dq = np.linalg.solve(A + mu * np.diag(np.diag(A) + 1e-12), -J.T @ e)
                except np.linalg.LinAlgError:
                    break
                n = q.copy()
                n[free] += dq
                en = res(n)
                if en @ en < e @ e:
                    if e @ e - en @ en < 1e-6 * (e @ e):
                        q, e = n, en
                        break
                    q, e, mu = n, en, mu * .3
                else:
                    mu *= 5
                    if mu > 1e8:
                        break
            uv, z, f = see(q, pts, w, h)
            if (z <= 1.5).any() or q[2] < -200:
                continue
            if best is None or e @ e < best[0]:
                best = (e @ e, q)
    return best[1]


def report(q, pts, px, w, h, names=None):
    uv, z, f = see(q, pts, w, h)
    d = np.linalg.norm(uv - np.array(px, float), axis=1)
    return d, d * z / f


def camera(q, w, h):
    """Blender's camera (metres) for this look; the picture has the photo's shape."""
    import bpy
    from mathutils import Matrix
    cam = bpy.data.cameras.new("photo")
    ob = bpy.data.objects.new("photo", cam)
    bpy.context.scene.collection.objects.link(ob)
    cam.sensor_fit, cam.sensor_width, cam.lens = "HORIZONTAL", 36., 36. * math.exp(q[6])
    cam.clip_start = .01
    M = np.eye(4)
    M[:3, :3] = rot(*q[3:6]).T
    M[:3, 3] = q[:3] * .001
    ob.matrix_world = Matrix(M)
    bpy.context.scene.camera = ob
    return ob
