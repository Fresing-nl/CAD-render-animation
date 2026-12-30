"""The lug under a shackle on a load that has no lifting eyes (task 0825a): the app's own box load.

A lift point on a box is a spot on a flat face. The shackle's pin used to lie in that face, half the shackle in the box
(16 – 33 mm). Now a lug is welded there (``core/gear_hardware.lug``) and the pin goes through its hole, ``height`` over
the face: the leg ends there, for the drawing and for the sums. A lift point in a hole of its own, and one on the user's
model, stay where they are."""
from __future__ import annotations

import numpy as np

from ..core import gear_hardware as HW

ON_FACE = 1.0e-3               # m: a point this close to a face of the box lies on it
UNDER = -0.5                   # a face that looks down more than this carries no lug (nothing hangs from it)


def _shackle(load) -> tuple:
    from . import lifting_inhook as HK
    from . import lifting_rig as RG
    return HK.shackle_size(RG.shackle_of(load))


def normal(load, p) -> np.ndarray | None:
    """The way out (world, unit, where the box stands) of the box's face a lift point lies on; None = it needs no lug."""
    ob = p.obj
    if ob is None or load is None or load.kind != "BOX" or ob != load.box or "fr_load_box" not in ob:
        return None
    from . import lifting_inhook as HK
    from . import logic
    if HK.hole_axis(p) is not None:
        return None
    B = np.array([list(v) for v in ob.bound_box])
    lo, hi, c = B.min(0), B.max(0), np.array(p.co, float)
    W = np.array(logic.world(ob))[:3, :3]
    best = None
    for k in range(3):
        for s, at in ((-1.0, lo[k]), (1.0, hi[k])):
            if abs(c[k] - at) > ON_FACE:
                continue
            n = np.linalg.inv(W).T @ (np.eye(3)[k] * s)
            n /= np.linalg.norm(n)
            if best is None or n[2] > best[2]:
                best = n
    return best if best is not None and best[2] > UNDER else None


def rise(load, p) -> np.ndarray:
    """From a lift point to its shackle's pin (world, m): the lug's height, 0 where there is none."""
    n = normal(load, p)
    return np.zeros(3) if n is None else n * HW.lug_height(_shackle(load)[0])


def bore(load) -> tuple:
    """(the hole's Ø, the plate) of the lugs on this load, m (``core/gear_hardware.lug``)."""
    pin, jaw = _shackle(load)[:2]
    return pin + 2 * min(0.003, max(0.001, 0.015 * pin)), 0.78 * jaw


def any_on(load) -> bool:
    return any(normal(load, p) is not None for p in load.points)


def axis(n, pull) -> np.ndarray:
    """Which way the lug's hole runs: across the plane of its face's normal and the leg."""
    a = np.cross(np.asarray(n, float), np.asarray(pull, float))
    if np.linalg.norm(a) < 1e-3 * np.linalg.norm(pull):
        a = np.cross(n, [0.0, 0.0, 1.0] if abs(n[2]) < 0.9 else [0.0, 1.0, 0.0])
    return a / np.linalg.norm(a)


def place(pin_at, n, ax, size) -> np.ndarray:
    """4 x 4: where the lug of a shackle ``size`` stands whose pin lies at ``pin_at`` along ``ax``, on a face ``n``."""
    n = np.asarray(n, float)
    y = np.asarray(ax, float) - n * float(np.asarray(ax, float) @ n)
    y /= np.linalg.norm(y)
    M = np.eye(4)
    M[:3, 0], M[:3, 1], M[:3, 2] = np.cross(y, n), y, n
    M[:3, 3] = np.asarray(pin_at, float) - n * HW.lug_height(size[0])
    return M


def parts(size, M) -> list:
    """[(level, slot, Mesh)] of the lug, in the slot "pads" of a shackle's materials."""
    return [(lv, "pads", HW.lug(float(size[0]), float(size[1]), lv).moved(M)) for lv in (HW.NEAR, HW.FAR)]
