"""The places of a car whose parts can be changed (``slots.py``), worked out from its table: nobody measures them by hand (task 0836e3)."""
from __future__ import annotations

import numpy as np

from .car_kit import Car, CarForm, f_back, f_side, f_x
from .kit import cross, rounded
from .slots import Also, Slot

FIND = {"front": f_x, "rear": f_back, "side": f_side}


def _on(f, look, outline, up=0.0, n=9) -> dict:
    """``at``, ``outline``, ``bow``, ``lean`` of an outline ((across, height above the road), …) on the car's sheet; ``up`` = what stands there is that far out."""
    P = np.asarray(outline, float)
    (a0, b0), (a1, b1) = P.min(0), P.max(0)
    a, b = 0.0 if a0 < 0 < a1 and look != "side" else float((a0 + a1) / 2), float((b0 + b1) / 2)
    find, sign = FIND[look], -1 if look == "rear" else 1
    A, B = np.linspace(a0, a1, n), np.linspace(b0, b1, n)
    G = np.stack(np.meshgrid(A, B, indexing="ij"), -1)
    D = sign * find(f, G[..., 0].ravel(), G[..., 1].ravel()).reshape(n, n)
    M = np.array([[_in(P, q) for q in row] for row in G])
    M = M if M.sum() > n else np.ones((n, n), bool)
    D = np.where(M, D, np.nan)
    mid = float(np.nanmean(D))
    bow, lean = np.zeros(n), np.zeros(n)
    with np.errstate(all="ignore"):
        import warnings
        warnings.simplefilter("ignore", RuntimeWarning)
        for _k in range(6):                                               # the best "one line across + one line up"
            bow = _whole(np.nanmean(D - mid - lean[None], 1))
            lean = _whole(np.nanmean(D - mid - bow[:, None], 0))
        far = float(np.nanmax(D - mid - bow[:, None] - lean[None]))
    base = mid + max(0.0, far - .008) + up
    at = {"front": (base, a, b), "rear": (-base, a, b), "side": (a, base, b)}[look]
    line = lambda q, m, v: tuple((round(float(s - m), 3), round(float(w), 3)) for s, w in zip(q, v))                        # noqa: E731
    return {"at": tuple(round(float(q), 3) for q in at), "outline": tuple((round(float(p - a), 3), round(float(q - b), 3)) for p, q in P), "bow": line(A, a, bow), "lean": line(B, b, lean), "look": look}


def _whole(q):
    """A line without gaps."""
    ok, i = np.isfinite(q), np.arange(len(q))
    return np.interp(i, i[ok], q[ok]) if ok.any() else np.zeros(len(q))


def _in(P, q) -> bool:
    x, y, inside = float(q[0]), float(q[1]), False
    for (x0, y0), (x1, y1) in zip(P, np.roll(P, -1, 0)):
        if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
            inside = not inside
    return inside


def _sym(half):
    P = [tuple(p) for p in half]
    return np.array(P + [(-y, z) for y, z in P[::-1] if y > 1e-6])


def _ccw(P):
    P = np.asarray(P, float)
    return P if np.sum(P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]) > 0 else P[::-1]


def slots_of(c: Car, tags=("car", "now")) -> tuple:
    """Grilles, headlamps, rear lamps, mirrors, handles, number plate holder."""
    f, out = CarForm(**c.form), []
    more = {"tags": tags}
    upper = c.more.get("grille", 0)
    for k, o in enumerate(c.grille):
        name = "grille" if k == upper else "intake"
        w = max([0.0] + [q[1] for q in c.more.get("frames", ()) if q[0] == k])
        o = max(cross(_ccw(_sym(o))).offset(w).to_polygons(), key=len) if w else _sym(o)
        out.append(Slot(name, drawn=("GRILLE",) if name == "grille" else ("INTAKE",), room=(.10, .03), **_on(f, "front", _ccw(o)), **more))
    lamp = np.asarray(c.lamp, float)[:, 1:]
    out.append(Slot("headlamps", drawn=("HEAD LAMP", *(("DAY LIGHT",) if c.drl else ()), "POSITION LAMP", *(("INDICATOR",) if c.turn else ())), pair=True, room=(.14, .02), form="",
                    must=() if c.turn else ("dipped", "main", "front_position"), **_on(f, "front", _ccw(lamp)), **more))
    tail = np.asarray(c.tail, float)[:, 1:]
    kinds = ("tail", *(k for k, _o in c.zones))
    out.append(Slot("taillamps", drawn=("TAIL LAMP",), pair=True, room=(.12, .02), must=kinds, **_on(f, "rear", _ccw(tail)), **more))
    mx = c.mirror[0]
    q = _on(f, "side", [(mx - .12, c.mirror_foot - .15), (mx + .12, c.mirror_foot - .15), (mx + .12, c.mirror_foot + .075), (mx - .12, c.mirror_foot + .075)])   # (its foot stands on the door)
    out.append(Slot("mirrors", drawn=("MIRROR",), pair=True, on="door_fl", open=False, room=(.03, .40), **q, **more))
    H = [_on(f, "side", [(x - .13, z - .055), (x + .13, z - .055), (x + .13, z + .055), (x - .13, z + .055)], up=.0) for x, z in c.handles]
    out.append(Slot("handles", drawn=("DOOR HANDLE", *(("HANDLE BOWL",) if c.handle != "flush" else ()), *(("DOOR LOCK",) if c.handle == "bow" else ())), pair=True, on="door_fl", open=False, room=(.04, .07), also=tuple(Also(q["at"], on="door_rl") for q in H[1:]), **H[0], **more))
    z = c.plate[1]
    out.append(Slot("plateholder", drawn=("NUMBER PLATE@rear", "PLATE HOLDER", "PLATE LAMP"), open=False, room=(.05, .05), **_on(f, "rear", _ccw(rounded([(-.29, z - .066), (.29, z - .066), (.29, z + .100), (-.29, z + .100)], .01, 1)), up=-.024 if c.more.get("bowl", True) else 0.0), **more))
    return tuple(out)
