"""Fit a centred pinhole camera to 3D landmarks and their pixels, in a disposable bpy scene."""
from math import cos, sin
import numpy as np
import bpy
from mathutils import Matrix


def match(scene, size, points, pixels, start, lens=42., solve_lens=False):
    """Metres, top-left pixels. Initial camera position, XYZ Euler angles in radians.
    Lens in mm for a 36 mm horizontal gate. Use at least six well spread points.
    """
    w, h = size
    xyz, uv = np.asarray(points, float), np.asarray(pixels, float)
    if (len(xyz) < 6 or xyz.shape != (len(xyz), 3) or uv.shape != (len(xyz), 2)
            or np.linalg.matrix_rank(xyz - xyz.mean(0)) < 3):
        raise ValueError("Need six or more matching landmarks, including depth")

    def rot(x, y, z):
        a,b,c,d,e,f = cos(x),sin(x),cos(y),sin(y),cos(z),sin(z)
        return np.array([[c*e, b*d*e-a*f, a*d*e+b*f],
                         [c*f, b*d*f+a*e, a*d*f-b*e], [-d, b*c, a*c]])

    def residual(p):
        q = (xyz - p[:3]) @ rot(*p[3:6])
        if max(q[:, 2]) >= 0:
            raise ValueError("Start closer to the correct view, all points must be in front")
        focal = np.exp(p[6]) if solve_lens else lens
        return ((w/2, h/2) + q[:, :2] * (-1, 1) * (w*focal/36) / q[:, 2:] - uv).ravel()

    p = np.array([*start, *([np.log(lens)] if solve_lens else [])], float)
    for _ in range(60):
        err = residual(p)
        jac = np.stack([(residual(p+d)-err)/1e-6 for d in np.eye(len(p))*1e-6], 1)
        step, _, rank, _ = np.linalg.lstsq(jac, err, rcond=None)
        if rank < len(p):
            raise ValueError("Use better separated landmarks")
        for i in range(14):
            candidate = p - step/2**i
            try:
                if np.linalg.norm(residual(candidate)) < np.linalg.norm(err):
                    p = candidate
                    break
            except ValueError:
                continue
        else:
            break
    data = bpy.data.cameras.new("Photo")
    data.sensor_fit, data.sensor_width = 'HORIZONTAL', 36
    data.lens, data.clip_start = np.exp(p[6]) if solve_lens else lens, .001
    cam = bpy.data.objects.new("Photo", data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    matrix = Matrix(rot(*p[3:6])).to_4x4()
    matrix.translation = p[:3]
    cam.matrix_world = matrix
    r = scene.render
    r.resolution_x, r.resolution_y, r.resolution_percentage = w, h, 100
    r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.use_border = False
    errors = np.linalg.norm(residual(p).reshape(-1, 2), axis=1)
    print("pose", p[:6], "lens", data.lens, "point errors px", errors.round(2))
    return cam, errors
