"""T: a travelling vessel's six channels as keys – thinned to a tolerance (straight lines between kept keys)."""
import numpy as np


def thin(t, v, tol):
    """Indices of the keys to keep so that straight lines between them meet every frame within ``tol``.
    Greedy: from a kept key, the farthest next key whose line meets all frames between (doubling, then halving)."""
    n = len(v)
    keep = [0]
    i = 0

    def ok(i, j):
        if j <= i + 1:
            return True
        tt = t[i:j + 1]
        line = v[i] + (v[j] - v[i]) * (tt - t[i]) / (t[j] - t[i])
        return bool(np.max(np.abs(line - v[i:j + 1])) <= tol)

    while i < n - 1:
        step = 1
        while i + 2 * step <= n - 1 and ok(i, i + 2 * step):
            step *= 2
        lo, hi = i + step, min(n - 1, i + 2 * step)       # ok(i, lo) holds; find the farthest ok up to hi
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ok(i, mid):
                lo = mid
            else:
                hi = mid
        if ok(i, hi):
            lo = hi
        keep.append(lo)
        i = lo
    return np.array(keep)


def channels(tr, heave, roll, pitch, water=0.0):
    """The rig's keyed channels: location x, y, z (water + heave), rotation x (roll), y (pitch), z (heading; the hull's
    +x points to the stern, so the bow direction psi + pi; unwrapped)."""
    return {"loc_x": tr.x, "loc_y": tr.y, "loc_z": water + heave, "rot_x": roll, "rot_y": pitch,
            "rot_z": np.unwrap(tr.psi) + np.pi}


TOL = {"loc_x": 0.001, "loc_y": 0.001, "loc_z": 0.001, "rot_x": np.radians(0.01), "rot_y": np.radians(0.01),
       "rot_z": np.radians(0.01)}
