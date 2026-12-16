"""Moving the 3D view where the pointer is (task 0564) – the maths, no Blender.

Blender's 3D view is a pivot (``view_location``), a turn (``view_rotation``, a quaternion w, x, y, z) and a distance
(``view_distance``): the eye sits ``distance`` behind the pivot along the view's own +z, and the view looks along -z.
Blender zooms and turns about that pivot. Zoom to Mouse Position moves the pivot sideways but leaves its distance, so
zooming in stops where the distance runs out – often metres in front of the part under the pointer – and a turn swings
round a point the user is not looking at (findings in ``tasks/0564-view-navigation.md``).

* ``pivot_at`` – the pivot moved to the depth of a point (the part under the pointer) **without moving the view**: the
  eye and the direction stay, so the picture does not change; Blender's own zoom then goes towards that point and
  never stalls in front of it.
* ``zoom_floor`` / ``min_step`` – close to a surface the pivot is kept at least one small step ahead, so the wheel keeps
  going in (also past a surface).
* ``turn`` – Blender's own turn (turntable or trackball, the same numbers as its ``view3d.rotate``) about any point:
  the point under the pointer when the drag starts.
* ``clip_range`` – a near / far clip that fits the model's size and the view's distance (depth precision far away, no
  cut part close up); Blender's own values are kept while they fit. ``clip_near_lower`` – at a wheel tick only ever
  lower (task 0707). ``clip_floor`` – never below a share of the view's reach (task 0747: Blender's view matrix is
  32-bit; a 0.01 mm near clip with the eye 240 m from the world's middle made it impossible to invert – the view
  drew nothing and every wheel tick raised "matrix does not have an inverse").
* ``frame`` – the pivot and distance that show a box whole (Show the whole model).

Quaternions are (w, x, y, z) tuples, vectors (x, y, z); everything in metres. Blender's C code works with the inverse
turn (``viewquat``) and the negated pivot (``ofs``); the functions here take the Python values.
"""

from __future__ import annotations

import math

MIN_STEP_FLOOR = 0.001        # m: the smallest step the wheel keeps going in by
MIN_STEP_MODEL = 0.01         # share of the model's size: the largest such step
MIN_STEP_PART = 0.1           # share of the part under the pointer
TRACKBALL_SIZE = 1.1          # Blender's V3D_OP_TRACKBALLSIZE
CLIP_NEAR = (1.0 / 1000.0, 1.0 / 20.0)   # the near clip as a share of the depth to what is looked at: allowed range
CLIP_NEAR_SET = 1.0 / 100.0               # … and the value set when it is out of that range
CLIP_NEAR_MIN = 1e-5          # m
FRAME_MARGIN = 1.05
CLIP_SAFE = 5e-6              # task 0747: the near clip is never below this share of the view's reach (``clip_floor``)


# ---------------------------------------------------------------------------
# small vector and quaternion helpers (plain tuples)
# ---------------------------------------------------------------------------

def _add(a, b):
    return (a[0] + b[0], a[1] + b[1], a[2] + b[2])


def _sub(a, b):
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def _mul(a, s):
    return (a[0] * s, a[1] * s, a[2] * s)


def _dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


def _cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _len(a):
    return math.sqrt(_dot(a, a))


def _unit(a):
    n = _len(a)
    return (a[0] / n, a[1] / n, a[2] / n) if n > 0 else (0.0, 0.0, 0.0)


def q_mul(a, b):
    """The quaternion product a * b (turn by b, then by a)."""
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return (aw * bw - ax * bx - ay * by - az * bz,
            aw * bx + ax * bw + ay * bz - az * by,
            aw * by - ax * bz + ay * bw + az * bx,
            aw * bz + ax * by - ay * bx + az * bw)


def q_inv(q):
    w, x, y, z = q
    n = w * w + x * x + y * y + z * z
    return (w / n, -x / n, -y / n, -z / n)


def q_norm(q):
    n = math.sqrt(sum(c * c for c in q))
    return tuple(c / n for c in q) if n > 0 else (1.0, 0.0, 0.0, 0.0)


def q_axis_angle(axis, angle):
    ax = _unit(axis)
    if ax == (0.0, 0.0, 0.0):
        return (1.0, 0.0, 0.0, 0.0)
    s = math.sin(angle / 2)
    return (math.cos(angle / 2), ax[0] * s, ax[1] * s, ax[2] * s)


def q_rotate(q, v):
    """The vector v turned by q."""
    p = q_mul(q_mul(q, (0.0, v[0], v[1], v[2])), q_inv(q))
    return (p[1], p[2], p[3])


def q_matrix(q):
    """The 3x3 matrix of q, rows."""
    w, x, y, z = q_norm(q)
    return ((1 - 2 * (y * y + z * z), 2 * (x * y - w * z), 2 * (x * z + w * y)),
            (2 * (x * y + w * z), 1 - 2 * (x * x + z * z), 2 * (y * z - w * x)),
            (2 * (x * z - w * y), 2 * (y * z + w * x), 1 - 2 * (x * x + y * y)))


# ---------------------------------------------------------------------------
# the view
# ---------------------------------------------------------------------------

def forward(rotation):
    """The direction the view looks along (world)."""
    return _unit(q_rotate(rotation, (0.0, 0.0, -1.0)))


def eye(location, rotation, distance):
    """Where the eye is: ``distance`` behind the pivot."""
    return _add(location, q_rotate(rotation, (0.0, 0.0, distance)))


def depth_of(location, rotation, distance, point, ortho: bool = False) -> float:
    """How far in front of the eye ``point`` lies, along the view (for an orthographic view: in front of the pivot's
    plane – any number; the picture does not depend on it)."""
    f = forward(rotation)
    base = location if ortho else eye(location, rotation, distance)
    return _dot(_sub(point, base), f)


def pivot_at(location, rotation, distance, point, ortho: bool = False):
    """(location, distance) with the pivot at the depth of ``point``, on the view's middle line, and the picture
    unchanged: perspective keeps the eye (the distance becomes the point's depth); orthographic keeps the distance (it
    sets the scale) and moves the pivot along the view. None when the point lies behind the eye."""
    f = forward(rotation)
    if ortho:
        d = _dot(_sub(point, location), f)
        return _add(location, _mul(f, d)), distance
    e = eye(location, rotation, distance)
    d = _dot(_sub(point, e), f)
    if not d > 0.0:
        return None
    return _add(e, _mul(f, d)), d


def min_step(model_size: float, part_size: float = 0.0) -> float:
    """The smallest distance the pivot is kept ahead of the eye while zooming in (m): a tenth of the part under the
    pointer, at most 1 % of the model, never below 1 mm. ``model_size`` 0 = not known yet (a big model works it out
    when the view stands still): the part alone decides."""
    if model_size > 0:
        top = max(MIN_STEP_MODEL * model_size, MIN_STEP_FLOOR)
        want = MIN_STEP_PART * part_size if part_size > 0 else top
        return max(MIN_STEP_FLOOR, min(top, want))
    return max(MIN_STEP_FLOOR, MIN_STEP_PART * part_size)


def zoom_floor(location, rotation, distance, step: float, ortho: bool = False):
    """(location, distance): when the pivot is nearer than ``step``, moved forward so it lies ``step`` ahead of the
    eye (the eye stays) – Blender's zoom then still has room to go in. Unchanged otherwise, and for an orthographic
    view (its distance is a scale, not a depth)."""
    if ortho or distance >= step:
        return tuple(location), distance
    e = eye(location, rotation, distance)
    return _add(e, _mul(forward(rotation), step)), step


def plan_zoom(location, rotation, distance, hit, model_size: float, part_size: float = 0.0,
              zoom_in: bool = True, ortho: bool = False):
    """(location, distance) before Blender's zoom or pan: the pivot at the depth of ``hit`` (None = empty space: the
    pivot stays), and while zooming in kept at least ``min_step`` ahead of the eye. The picture never changes."""
    loc, dist = tuple(location), distance
    if hit is not None:
        got = pivot_at(loc, rotation, dist, hit, ortho)
        if got is not None:
            loc, dist = got
    if zoom_in:
        loc, dist = zoom_floor(loc, rotation, dist, min_step(model_size, part_size), ortho)
    return loc, dist


# ---------------------------------------------------------------------------
# the turn (Blender 5.2's viewrotate_apply, written out)
# ---------------------------------------------------------------------------

def reverse_of(rotation) -> float:
    """Blender's ``vod->reverse``: -1 when the world's up points down on the screen (the view is upside down)."""
    up_on_screen = q_rotate(q_inv(rotation), (0.0, 0.0, 1.0))[1]
    return -1.0 if up_on_screen < 0.0 else 1.0


def turntable(rotation, dx: float, dy: float, sensitivity: float, reverse: float = 1.0):
    """The view's turn after a mouse move of (dx, dy) px in turntable mode: up / down about the view's horizon, round
    about the world's z. ``sensitivity`` = radians a px (Blender: the preference / the UI scale)."""
    vq = q_inv(rotation)                                   # Blender's viewquat
    # Blender's m_inv[i] (a column of the inverse, C stores columns) = row i of the turn's matrix: the view's own x /
    # y / z axis in the world
    m_inv = q_matrix(vq)
    zvec = (0.0, 0.0, 1.0)
    m_inv2 = m_inv[2]
    if sum((zvec[i] - m_inv2[i]) ** 2 for i in range(3)) > 0.001:
        xaxis = _cross(zvec, m_inv2)
        if _dot(xaxis, m_inv[0]) < 0:
            xaxis = _mul(xaxis, -1.0)
        c = max(-1.0, min(1.0, _dot(zvec, _unit(m_inv2))))
        fac = math.acos(c) / math.pi
        fac = abs(fac - 0.5) * 2
        fac = fac * fac
        xaxis = tuple(xaxis[i] + (m_inv[0][i] - xaxis[i]) * fac for i in range(3))
    else:
        xaxis = m_inv[0]
    q_local_x = q_axis_angle(xaxis, sensitivity * -dy)
    q_local_x = q_mul(vq, q_local_x)
    q_global_z = q_axis_angle((0.0, 0.0, 1.0), sensitivity * reverse * dx)
    vq = q_norm(q_mul(q_local_x, q_global_z))
    return q_inv(vq)


def trackball_vec(rect, xy):
    """Blender's calctrackballvec: the point on its virtual ball under the mouse. ``rect`` = (x, y, width, height)."""
    rx, ry, w, h = rect
    t = TRACKBALL_SIZE / math.sqrt(2.0)
    size_min = min(w, h)
    aspect = (size_min / w, size_min / h)
    x = ((xy[0] - (rx + w / 2.0)) / (w / 2.0)) / aspect[0]
    y = ((xy[1] - (ry + h / 2.0)) / (h / 2.0)) / aspect[1]
    d = math.hypot(x, y)
    z = math.sqrt(TRACKBALL_SIZE ** 2 - d * d) if d < t else t * t / d
    return (x, y, z)


def trackball(rotation0, rect, xy0, xy, sensitivity: float):
    """The view's turn in trackball mode, from the drag's start (its turn and mouse point) to the mouse now."""
    v0 = trackball_vec(rect, xy0)
    v1 = trackball_vec(rect, xy)
    dvec = _sub(v1, v0)
    angle = (_len(dvec) / (2.0 * TRACKBALL_SIZE)) * math.pi * sensitivity
    angle = math.atan2(math.sin(angle), math.cos(angle))   # angle_wrap_rad
    axis = _cross(v0, v1)
    q1 = q_axis_angle(axis, angle)
    vq = q_norm(q_mul(q1, q_inv(rotation0)))
    return q_inv(vq)


def turn_about(location0, rotation0, rotation, pivot):
    """The pivot (``view_location``) that makes the turn from ``rotation0`` to ``rotation`` a turn about ``pivot``
    (Blender's view3d_orbit_apply_dyn_ofs): the point stays where it is on the screen."""
    q = q_mul(rotation, q_inv(rotation0))       # Blender: inv(inv(vq0) * vq1), vq = inv(rotation)
    rel = _sub(location0, pivot)
    return _add(q_rotate(q, rel), pivot)


# ---------------------------------------------------------------------------
# the clip and Show the whole model
# ---------------------------------------------------------------------------

def clip_near(start: float, depth: float) -> float:
    """The near clip for a view that looks at something ``depth`` m in front of the eye: Blender's own value while it
    lies between 1/1000 and 1/20 of the depth (fine close up, enough depth precision far away), else 1/100."""
    if not depth > 0.0:
        return start
    lo, hi = CLIP_NEAR[0] * depth, CLIP_NEAR[1] * depth
    if lo <= start <= hi:
        return start
    return max(CLIP_NEAR_MIN, CLIP_NEAR_SET * depth)


def clip_near_lower(start: float, depth: float) -> float:
    """The near clip after a wheel tick, a pan or a turn over something ``depth`` m in front of the eye (task 0707):
    only ever LOWERED (to 1/100 of the depth when Blender's value is more than 1/20 of it), never raised – the point
    under the pointer may be a far part (a turbine 1 km off) while another part is a metre from the eye, and raising
    the clip to the far part's depth cut that one away (0668 D 1: 0.01 -> 9.9 m). Show the whole model
    (``clip_range``) still fits it both ways."""
    if not depth > 0.0 or start <= CLIP_NEAR[1] * depth:
        return start
    return max(CLIP_NEAR_MIN, CLIP_NEAR_SET * depth)


def reach(location, rotation, distance) -> float:
    """How far the view reaches (m): the larger of the eye's distance from the world's middle and the pivot's depth.
    Blender's view matrix holds the eye's place in 32-bit numbers next to the near clip's share of it: the near clip
    must stay a share of this (``clip_floor``)."""
    return max(_len(eye(location, rotation, distance)), abs(distance))


def clip_floor(location, rotation, distance) -> float:
    """The lowest near clip (m) that keeps a perspective view's matrix invertible (task 0747): ``CLIP_SAFE`` of the
    view's reach, never below ``CLIP_NEAR_MIN``. Measured in Blender's own 32-bit maths over 1,000 random turns per
    case: a fixed 0.01 mm near clip made the matrix singular in 7 % of the turns with the eye 200 m away, 71 % at
    1 km and every turn from 100 km; this floor in none from 10 m to 1,000 km (and 1/1,000,000 would still hold). It
    also keeps the far parts in the depth buffer (a part 1 km off at a 0.01 mm near clip lands on the far plane)."""
    return max(CLIP_NEAR_MIN, CLIP_SAFE * reach(location, rotation, distance))


def clip_near_safe(start: float, location, rotation, distance) -> float:
    """``start`` raised to ``clip_floor`` when it lies below it (a near clip lowered close to a wall comes back up as
    the eye goes far out), else unchanged – never lowered here."""
    floor = clip_floor(location, rotation, distance)
    return floor if start < floor else start


def usable(values) -> bool:
    """Are a view's numbers (location, turn, distance) real numbers, the distance above 0?"""
    try:
        if not all(math.isfinite(float(v)) for v in values):
            return False
    except (TypeError, ValueError):
        return False
    return float(values[-1]) > 0.0


def clip_range(start: float, end: float, size: float, distance: float):
    """(near, far) after Show the whole model: the model ``size`` m across seen from ``distance`` m. The near clip
    fits the depth to the model's near side; the far clip reaches well past its far side (room to step back)."""
    near_side = max(distance - size / 2.0, distance * 0.05, CLIP_NEAR_MIN)
    near = clip_near(start, near_side)
    far = end
    if far < (distance + size) * 2.0:
        far = (distance + size) * 4.0
    return near, far


def frame(lo, hi, lens_mm: float = 50.0, sensor_mm: float = 36.0):
    """(pivot, distance) that show the box (lo, hi) whole: the pivot at its middle, the distance so its round ball
    fits the narrower half-angle of the lens."""
    radius = max(_len(_sub(hi, lo)) / 2.0, 0.005)
    half = math.atan(sensor_mm / (2.0 * (lens_mm or 50.0)))
    mid = _mul(_add(lo, hi), 0.5)
    return mid, radius / math.sin(half) * FRAME_MARGIN


def q_from_matrix(cols):
    """The quaternion (w, x, y, z) of a rotation given as three columns (the turned x, y, z axes)."""
    (xx, xy, xz), (yx, yy, yz), (zx, zy, zz) = cols
    m = ((xx, yx, zx), (xy, yy, zy), (xz, yz, zz))          # rows
    tr = m[0][0] + m[1][1] + m[2][2]
    if tr > 0:
        s = math.sqrt(tr + 1.0) * 2
        q = (0.25 * s, (m[2][1] - m[1][2]) / s, (m[0][2] - m[2][0]) / s, (m[1][0] - m[0][1]) / s)
    elif m[0][0] > m[1][1] and m[0][0] > m[2][2]:
        s = math.sqrt(1.0 + m[0][0] - m[1][1] - m[2][2]) * 2
        q = ((m[2][1] - m[1][2]) / s, 0.25 * s, (m[0][1] + m[1][0]) / s, (m[0][2] + m[2][0]) / s)
    elif m[1][1] > m[2][2]:
        s = math.sqrt(1.0 + m[1][1] - m[0][0] - m[2][2]) * 2
        q = ((m[0][2] - m[2][0]) / s, (m[0][1] + m[1][0]) / s, 0.25 * s, (m[1][2] + m[2][1]) / s)
    else:
        s = math.sqrt(1.0 + m[2][2] - m[0][0] - m[1][1]) * 2
        q = ((m[1][0] - m[0][1]) / s, (m[0][2] + m[2][0]) / s, (m[1][2] + m[2][1]) / s, 0.25 * s)
    return q_norm(q)


def in_front(centre, normal, up, width: float, height: float, tan_x: float, tan_y: float, fill: float = 0.8):
    """(location, rotation, distance) of a view straight in front of a flat rectangle (prep 0579b: a screen's View;
    0580: a camera's picture): the pivot on the rectangle's middle, the view looking against ``normal`` with the
    rectangle's ``up`` up, far enough that the rectangle fills ``fill`` of the view's width or height, whichever binds.
    ``tan_x`` / ``tan_y`` = the view's half-angle tangents (``1 / window_matrix[0][0]``, ``[1][1]``)."""
    z = _unit(normal)
    y = _unit(_sub(up, _mul(z, _dot(up, z))))
    x = _cross(y, z)
    dist = max(width / 2 / (tan_x * fill), height / 2 / (tan_y * fill))
    return tuple(centre), q_from_matrix((x, y, z)), dist
