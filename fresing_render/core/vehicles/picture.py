"""A small picture of a vehicle for the page where one chooses (tasks 0836g, 0883m; no Blender): its light shape with its paint, drawn with NumPy.

``shape(sp)`` makes the arrays (0.1 – 3 s, a new cab or van body 10 – 15 s once; the same for every colour), ``draw(arrays, sp, size)`` the picture as float RGBA,
rows bottom to top: 0.3 – 0.6 s the first time, then 0.05 – 0.1 s for another colour, because what each pixel shows of the shape is kept with the arrays. Every
pixel is painted by itself with ``paint.colours_at``, so a swoosh, squares, a name and the user's own logo stand where they do on the vehicle.
``key(sp)`` = what the picture depends on: a design's better shape, other choices or another colour are another picture. ``LETTERS`` and ``LOGOS``: the
pictures of the letters and of the logos, given by the app (without them there are none).
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import asdict

import numpy as np

from .. import lifting_pictures as LP
from . import bake, combination, lettering, looks, paint, spec, spots

VERSION = 4                        # raise it when the drawing itself changes: the kept pictures are made again
SIZE, LIVE = 224, 336              # pixels: one of many, and the large one of the vehicle being put together
VIEW = (38.0, -14.0)               # a three-quarter view of the front, from a little above
BEHIND = (218.0, -14.0)            # … and of the rear
GLASS, DARK = (.16, .20, .22), (.10, .10, .11)
MUD = (.20, .155, .105)
LETTERS: list = [None]             # rows bottom to top, h x w x 2: ink, second ink (0 … 1)
LOGOS: dict = {}                   # (kit, ``paint.name_colour``) -> RGBA as seen, rows bottom to top


def _dirt(sp: dict) -> float:
    return round(float(sp.get("dirt", .25)), 1)


def _logo(sp: dict):
    pt = sp.get("paint") or {}
    return LOGOS.get((str(pt["kit"]), paint.name_colour(sp))) if pt.get("kit") else None


def many(sp: dict) -> bool:
    """Is it more than one vehicle: a truck with a trailer, a train?"""
    return isinstance(sp.get("trailer"), dict) or "train" in sp


def key(sp: dict) -> str:
    if many(sp):                                                         # all of a combination, of a train
        return hashlib.sha256(" ".join(f"{key(q)} {x:.3f}{' turned' if t else ''}" for q, x, t in combination.placed(sp)).encode()).hexdigest()[:24]
    pt = sp.get("paint") or {}
    n = {k: [round(float(c), 3) for c in v] for k, v in paint.numbers({**sp, "dirt": 0.0}).items()}
    words = [pt.get(k) for k in ("name", "number", "ink", "shade")] if LETTERS[0] is not None else []
    logo = _logo(sp)
    words += [hashlib.sha256(logo.tobytes()).hexdigest()[:12], pt.get("logo_at"), pt.get("logo_size")] if logo is not None else []
    t = f"{VERSION}.{bake.CODE} {spec.shape_key(sp)} {_dirt(sp)} {json.dumps([n, words], sort_keys=True)}"
    return hashlib.sha256(t.encode()).hexdigest()[:24]


def shape(sp: dict, folder: str = "", level: str = "light") -> dict:
    """``folder``: where the vehicles' shapes are kept – the picture uses the ones the vehicle itself will stand there with. ``level`` "near" = with all its
    detail: grilles, rims and treads differ only there."""
    d = spec.design_of(sp)
    if d.frame is not None:
        return _put_together(d, sp, folder, level)
    m = bake.model(sp, level)
    a, _names = bake._arrays(m.parts, m, {})
    try:
        places = lettering.free(m.parts, bake._what(sp), m.doors["door_fl"].pivot[0] if "door_fl" in m.doors else None)
    except ImportError:                                                  # (outside Blender: no letters)
        places = []
    return {**{k: a[k] for k in ("V", "T", "mat", "zone")}, "meta": {"places": places, "logo": m.logo}}


def _put_together(d, sp: dict, folder: str, level: str = "light") -> dict:
    from .assembly import _moved, counted
    from .modular import fair, placed_logo
    near, far = d.frame.limits
    out, n = {k: [] for k in ("V", "T", "mat", "zone")}, 0
    meta: dict = {"places": [], "logo": [], "spots": []}

    def made(p):
        levels = ("light",) if p.kind == "cab" and level == "light" else ("near", "light")
        return bake.cached_piece(p, near, 0 if p.kind == "cab" else far.get(p.kind, 0), folder, False, levels)

    pieces = [p.for_instance() for p in d.frame.drawn(sp, False).pieces()]
    for p in fair(pieces, lambda p: counted(made(p)), near) if near.get("whole") else pieces:
        got = made(p)
        a = got.get(level) or got.get("light")
        if a is None:
            continue
        M = np.asarray(p.matrix, float)
        out["V"].append(a["V"] @ M[:3, :3].T + M[:3, 3])
        out["T"].append((a["T"][:, ::-1] if np.linalg.det(M[:3, :3]) < 0 else a["T"]) + n)
        out["mat"].append(a["mat"])
        out["zone"].append(a["zone"])
        n += len(a["V"])
        if getattr(p.module, "spots", None) is not None:
            meta["spots"] += [asdict(q.moved(p.turn, p.at)) for q in p.module.spots(p.v)]
        if p.kind in ("cab", "body"):
            meta["places"] += [_moved(q, p) for q in got["meta"].get("places", ())]
            meta["logo"] += [[*q, p.key, list(p.at)] for q in placed_logo(got["meta"].get("logo") or (), p)]
    return {**{k: np.concatenate(v) for k, v in out.items()}, "meta": meta}


def _srgb(c) -> np.ndarray:
    c = np.clip(np.asarray(c, float), 0, 1)
    return np.where(c <= .0031308, 12.92 * c, 1.055 * np.maximum(c, 1e-9) ** (1 / 2.4) - .055)


# --------------------------------------------------------------------------------------------- what each pixel shows
def frame_of(a: dict, view=VIEW) -> tuple:
    """(middle across, middle up, half width) of a picture with the whole shape in it, metres."""
    Q = LP._view(np.asarray(a["V"], float), view)
    lo, hi = Q.min(0), Q.max(0)
    return (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, max(hi[0] - lo[0], hi[1] - lo[1]) / 2 * 1.06 + 1e-6


def seen(a: dict, W: int, view=VIEW, frame=None) -> dict:
    """Per pixel that shows something of the shape: ``at`` (its place in the picture), ``tri``, ``P`` (the point on the vehicle), ``N``, ``lit`` and ``shine``.
    ``frame`` = ``frame_of`` or another part of the picture. Kept with the arrays: colours change more often than shapes."""
    kept = a.setdefault("seen", {})
    k = (W, view, frame)
    if k in kept:
        return kept[k]
    V, T = np.asarray(a["V"], float), np.asarray(a["T"])
    Q = LP._view(V, view)[T]
    mid, up, half = frame or frame_of(a, view)
    X, Y, Z = (Q[..., 0] - mid) / half * (W / 2) + W / 2 - .5, (Q[..., 1] - up) / half * (W / 2) + W / 2 - .5, Q[..., 2]
    tri = _raster(X, Y, Z, W)
    at = np.flatnonzero(tri.ravel() >= 0)
    t = tri.ravel()[at]
    gx, gy = at % W, at // W
    (ax, bx, cx), (ay, by, cy) = X[t].T, Y[t].T
    den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    w0, w1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den, ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
    w = np.stack([w0, w1, 1 - w0 - w1], 1)[:, :, None]
    P = (V[T[t]] * w).sum(1)

    def across(U):
        n = np.cross(U[:, 1] - U[:, 0], U[:, 2] - U[:, 0])
        return n / np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
    n = across(Q)
    flip = np.where(n[:, 2:3] < 0, -1.0, 1.0)                            # (faces turned either way: the side we see)
    n = n * flip
    L1, L2 = (np.asarray(v, float) / np.linalg.norm(v) for v in (LP.LIGHT_1, LP.LIGHT_2))
    H = L1 + (0, 0, 1.0)
    H /= np.linalg.norm(H)
    lit = .30 + .62 * np.clip(n @ L1, 0, 1) + .22 * np.clip(n @ L2, 0, 1)
    out = {"at": at, "tri": t, "P": P, "N": (across(V[T]) * flip)[t], "lit": lit[t], "shine": (.35 * np.clip(n @ H, 0, 1) ** 24)[t]}
    while len(kept) > 6:
        kept.pop(next(iter(kept)))
    kept[k] = out
    return out


def _raster(X, Y, Z, W: int) -> np.ndarray:
    """The nearest triangle of each pixel, -1 = none: the many small ones together, by size; the few large ones one by one."""
    depth, tri = np.full(W * W, -np.inf), np.full(W * W, -1)
    x0, x1 = np.maximum(np.ceil(X.min(1) - 1e-6), 0).astype(int), np.minimum(np.floor(X.max(1) + 1e-6), W - 1).astype(int)
    y0, y1 = np.maximum(np.ceil(Y.min(1) - 1e-6), 0).astype(int), np.minimum(np.floor(Y.max(1) + 1e-6), W - 1).astype(int)
    den = (Y[:, 1] - Y[:, 2]) * (X[:, 0] - X[:, 2]) + (X[:, 2] - X[:, 1]) * (Y[:, 0] - Y[:, 2])
    w, h = x1 - x0 + 1, y1 - y0 + 1
    ok = np.flatnonzero((w > 0) & (h > 0) & (np.abs(den) > 1e-12))
    step = np.ceil(np.log2(np.maximum(w, h)[ok])).astype(int)

    def put(part, gx, gy):
        px, py = x0[part, None] + gx, y0[part, None] + gy
        (ax, bx, cx), (ay, by, cy) = X[part].T[:, :, None], Y[part].T[:, :, None]
        d = 1 / den[part, None]
        qx, qy = px - cx, py - cy
        w0, w1 = ((by - cy) * qx + (cx - bx) * qy) * d, ((cy - ay) * qx + (ax - cx) * qy) * d
        r, q = np.nonzero((w0 >= -1e-6) & (w1 >= -1e-6) & (w0 + w1 <= 1 + 1e-6) & (px < W) & (py < W))
        u, v, (az, bz, cz) = w0[r, q], w1[r, q], Z[part].T
        z, at = u * az[r] + v * bz[r] + (1 - u - v) * cz[r], py[r, q] * W + px[r, q]
        win = np.flatnonzero(z > depth[at])
        win = win[np.argsort(z[win], kind="stable")]                     # (written last = nearest)
        depth[at[win]], tri[at[win]] = z[win], part[r[win]]
    for s in np.unique(step):
        n, some = 2 ** int(s), ok[step == s]
        if n >= 32:
            for k in some:
                gx, gy = np.meshgrid(np.arange(w[k]), np.arange(h[k]))
                put(np.array([k]), gx.ravel(), gy.ravel())
            continue
        gx, gy = (g.ravel() for g in np.meshgrid(np.arange(n), np.arange(n)))
        for part in np.array_split(some, len(some) * n * n // 100_000 + 1):
            put(part, gx, gy)
    return tri.reshape(W, W)


# --------------------------------------------------------------------------------------------- its colours
def colours(a: dict, sp: dict, px: dict | None = None) -> np.ndarray:
    """The colour (as seen, 0 … 1) of each pixel: what the vehicle's materials show, with a little of its dirt. Without ``px``: one for each triangle,
    at its middle, no letters (the shape on the mouse)."""
    fine = px is not None
    if not fine:
        Q = np.asarray(a["V"], float)[a["T"]]
        m = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
        px = {"tri": np.arange(len(Q)), "P": Q.mean(1), "N": m / np.maximum(np.linalg.norm(m, axis=1), 1e-12)[:, None]}
    n = paint.numbers({**sp, "dirt": 0.0}, a.get("meta", {}).get("places", ()) if fine and LETTERS[0] is not None else ())
    mat, zone, P, N = np.asarray(a["mat"])[px["tri"]], np.asarray(a["zone"])[px["tri"]], px["P"], px["N"]
    out = np.zeros((len(mat), 3))
    for i in np.unique(mat):
        name, on = looks.KEYS[i], mat == i
        c = looks.PLAIN[name][0] if name in looks.PLAIN else (.55, .55, .53) if name == "tarp" else (.8, .7, .05) if name == "plate" else None
        out[on] = GLASS if name in looks.GLASS else _srgb(c) if c is not None else DARK
        part = looks.OWN.get(name)
        if part and n[part][0] > .5:
            out[on & (zone > .4) if part == "ce" else on] = _srgb([v - 1 for v in n[part]])
    body = np.isin(mat, [looks.KEYS.index(k) for k in ("body", "tarp")])
    if body.any():
        q, z, m = P[body], zone[body], N[body]
        col = _srgb(paint.colours_at(n, q, z, mat[body] == looks.KEYS.index("tarp"), m))
        out[body] = _own_logo(a, sp, q, m, _letters(n, q, m, z, col)) if fine else col
    d = _dirt(sp)
    if d > 0:
        lots = d ** 1.5 * .8 * np.clip(1.25 - P[:, 2] / 2.6, .12, 1)
        out += (_srgb(MUD) - out) * lots[:, None]
    return out


def _letters(n: dict, P, N, zone, col) -> np.ndarray:
    """Names and numbers: the twin of ``blender/vehicle_paint._letters``."""
    img, L = LETTERS[0], lettering
    if img is None:
        return col
    x, y, z = P.T
    sy = np.sign(y)
    row, _shade, back = n["l5"]
    where = {"side": (N[:, 1] * sy > .55) & ((zone < 2.5) | (zone > 3.5) & (zone < 5.5)), "rear": (N[:, 0] < -.55) & (x < back - 99.7) & (zone < 2.5)}
    number = int(round(n["n2"][0])) - 1
    count = 2 if number > 9 else 1
    top = (row - 1) * (L.NAME + L.LINE)
    for name, face, kind, ink in (("l0", "side", "name", "i1"), ("l1", "side", "line", "i1"), ("l2", "side", "name", "i2"), ("l3", "rear", "name", "i4"), ("l4", "rear", "line", "i4"),
                                  ("n0", "side", "digit", "i2"), ("n1", "rear", "digit", "i4")):
        a0, z0, high = n[name]
        if high < .001 or kind == "digit" and number < 0 or kind != "digit" and row < .5:
            continue
        up = z - n["n2"][1] * (a0 - x) if name in ("l0", "l1") else z       # (along a drum that leans)
        t = (up - z0) / high + .5
        across = (a0 - x) * sy if face == "side" else a0 - y
        if kind == "digit":
            q = across / high / (L.DIGIT / L.NAME) + count / 2
            u, i = q / count, np.floor(q)
            digit = np.where((count == 2) & (i < .5), number // 10, number % 10)
            px, down = (digit + q % 1) * L.DIGIT, L.HIGH - t * L.NAME
        else:
            h = L.NAME if kind == "name" else L.LINE
            u = across / high * h / L.WIDE + .5
            px, down = u * L.WIDE, top + (L.NAME if kind == "name" else L.NAME + L.LINE) - t * h
        on = np.flatnonzero(where[face] & (u >= 0) & (u <= 1) & (t > .01) & (t < .99))
        if not len(on):
            continue
        got = img[np.clip((img.shape[0] * (1 - down[on] / L.HIGH)).astype(int), 0, img.shape[0] - 1), np.clip((px[on] * img.shape[1] / L.WIDE).astype(int), 0, img.shape[1] - 1)]
        for k, word in ((1, "i3"), (0, ink)):
            f = np.clip((got[:, k] - .40) / .20, 0, 1)[:, None]
            col[on] += (_srgb([v - 1 for v in n[word]]) - col[on]) * f
    return col


def _own_logo(a: dict, sp: dict, P, N, col) -> np.ndarray:
    """The logo of the user's own company: the twin of ``blender/vehicles._logo``."""
    img, pt = _logo(sp), sp.get("paint") or {}
    if img is None:
        return col
    h, w = img.shape[:2]
    size, want = min(2.0, max(.2, float(pt.get("logo_size", 1.0)))), pt.get("logo_at") or ("side",)
    for r in lettering.logo_rows(a.get("meta", {})):
        what, side, x, z, _w, _h, y = r[:7]
        if what not in ((want,) if isinstance(want, str) else want):
            continue
        fit = lettering.logo_size(r, w / h, size)
        across = (x - P[:, 0]) * side if side is not None else x - P[:, 1]
        u, v = across / fit + .5, (P[:, 2] - z) / (fit * h / w) + .5
        face = N[:, 1] * side > .55 if side is not None else (N[:, 0] < -.55) & (P[:, 0] < (y or 0) + .3)
        on = np.flatnonzero(face & (u >= 0) & (u < 1) & (v >= 0) & (v < 1))
        got = img[(v[on] * h).astype(int), (u[on] * w).astype(int)]
        col[on] += (got[:, :3] - col[on]) * got[:, 3:4]
    for s in _spots(a, want):                                            # round a drum, on a tank's end, on the last wheels' flaps
        fit, high = spots.fits(s, w / h, size)
        right, up = np.asarray(s.right, float), np.asarray(s.up, float)
        D, out = P - s.at, np.cross(right, up)
        across, y = D @ right, D @ up
        if s.form[0] == "round":
            y = s.form[1] * np.arcsin(np.clip(y / s.form[1], -1, 1))
        u, v = across / fit + .5, y / high + .5
        on = np.flatnonzero((N @ out > .2) & (np.abs(D @ out) < .5) & (u >= 0) & (u < 1) & (v >= 0) & (v < 1))
        got = img[(v[on] * h).astype(int), (u[on] * w).astype(int)]
        col[on] += (got[:, :3] - col[on]) * got[:, 3:4]
    return col


def _spots(a: dict, want) -> list:
    want = (want,) if isinstance(want, str) else tuple(want)
    want = (*want, "drum") if "side" in want else want
    rows = [spots.Spot(**q) for q in a.get("meta", {}).get("spots", ())]
    last = min((s.at[0] for s in rows if s.on == "flaps"), default=0.0) + .05
    return [s for s in rows if s.on in want and (s.on != "flaps" or s.at[0] <= last)]


def option_key(sp0: dict, sp: dict) -> str:
    """A picture of what one choice changes on a vehicle depends on both."""
    return "o" + hashlib.sha256(f"{key(sp0)} {key(sp)}".encode()).hexdigest()[:23]


def draw(a: dict, sp: dict, size: int = SIZE, view=VIEW, frame=None) -> np.ndarray:
    W = size * 2
    px = seen(a, W, view, frame)
    out = np.zeros((W * W, 4), np.float32)
    out[px["at"], :3] = np.clip(colours(a, sp, px) * px["lit"][:, None] + px["shine"][:, None], 0, 1)
    out[px["at"], 3] = 1
    return LP.sizes_from(out.reshape(W, W, 4), sizes=(size,), ss=2)[size]


def draw_row(parts, size: int = SIZE, view=VIEW) -> np.ndarray:
    """A truck with what hangs behind it, a train: ``parts`` = [(arrays, spec, x of its own 0 in the first one's coordinates[, does it look back])], each in its own paint,
    the nearest in front."""
    W = size * 2
    parts = [(a, sp, x, (view[0] + 180.0, view[1]) if back and back[0] else view) for a, sp, x, *back in parts]      # one that looks back: seen from the other side
    if len(parts) == 1:
        return draw(*parts[0][:2], size, parts[0][3])
    off = [LP._view(np.array([[x, 0.0, 0.0]]), view)[0] for _a, _sp, x, _v in parts]
    lows, highs = [], []
    for (a, _sp, _x, v), o in zip(parts, off):
        q = LP._view(np.asarray(a["V"], float), v)[:, :2] + o[:2]
        lows.append(q.min(0))
        highs.append(q.max(0))
    lo, hi = np.min(lows, 0), np.max(highs, 0)
    mid, up, half = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, max(hi - lo) / 2 * 1.06 + 1e-6
    out, depth = np.zeros((W * W, 4), np.float32), np.full(W * W, -np.inf)
    for (a, sp, _x, v), o in zip(parts, off):
        px = seen(a, W, v, (float(mid - o[0]), float(up - o[1]), float(half)))
        z = LP._view(px["P"], v)[:, 2] + o[2]
        on = np.flatnonzero(z > depth[px["at"]])
        at = px["at"][on]
        depth[at] = z[on]
        out[at, :3] = np.clip(colours(a, sp, px) * px["lit"][:, None] + px["shine"][:, None], 0, 1)[on]
        out[at, 3] = 1
    return LP.sizes_from(out.reshape(W, W, 4), sizes=(size,), ss=2)[size]


# --------------------------------------------------------------------------------------------- what one choice changes
LEAST = 12                         # pixels of a picture of LOOK that must be another surface, else there is nothing to see
LOOK = 224
WHOLE = .62                        # a change this large (of the picture's width) shows the whole vehicle
SMALL = 1.7                        # metres (half a picture): what is this small is drawn with all its detail


def _marks(a: dict) -> np.ndarray:
    """A number for each triangle: the same place, size and material = the same number."""
    Q = np.asarray(a["V"], float)[np.asarray(a["T"])]
    k = np.column_stack([np.round(Q.mean(1) * 500), np.round(np.ptp(Q, axis=1) * 500), np.asarray(a["mat"])]).astype(np.int64)
    out = np.zeros(len(k), np.uint64)
    for c in k.T:
        out = out * np.uint64(1000003) + c.astype(np.uint64)
    return out


def changed(base: dict, a: dict) -> tuple | None:
    """Where the two shapes differ, looked at from the front and from behind: (view, frame) of the better one, None = nothing to see. ``frame`` None = the whole.
    What is there several times (wheels, side doors) is shown once, close by."""
    m0, m1 = _marks(base), _marks(a)
    new = (~np.isin(m0, m1), ~np.isin(m1, m0))
    if not new[0].any() and not new[1].any():
        return None
    best = None
    for view in (VIEW, BEHIND):
        mid, up, half = frame_of(base, view)
        half *= 1.12
        on = np.zeros(LOOK * LOOK, bool)
        for s, there in zip((base, a), new):
            px = seen(s, LOOK, view, (mid, up, half))
            on[px["at"][there[px["tri"]]]] = True
        n = int(on.sum())
        if n < LEAST:                                                    # too small from here: looked for from close by
            close = _close(base, a, new, view)
            if close is not None and best is None:
                best = 0, view, close
            continue
        if best is not None and n <= best[0] * 1.15:
            continue
        y, x = np.divmod(np.flatnonzero(on), LOOK)
        order = np.argsort(x, kind="stable")
        parts = np.split(order, np.flatnonzero(np.diff(x[order]) > LOOK * .05) + 1)
        if len(parts) > 1:                                               # (the nearest of what is there more than once: the largest)
            x, y = (v[max(parts, key=len)] for v in (x, y))
        wide = max(np.ptp(x), np.ptp(y)) / LOOK
        m, c = half / (LOOK / 2), (LOOK - 1) / 2
        frame = float(mid + ((x.min() + x.max()) / 2 - c) * m), float(up + ((y.min() + y.max()) / 2 - c) * m), float(max(.35, wide * half * 1.45))
        best = n, view, None if wide > WHOLE else frame
    return best and best[1:]


def _close(base: dict, a: dict, new: tuple, view) -> tuple | None:
    """The frame round the largest group of new surfaces, when it can be seen there; else None."""
    s, there = (a, new[1]) if new[1].sum() >= new[0].sum() else (base, new[0])
    Q = LP._view(np.asarray(s["V"], float), view)[np.asarray(s["T"])[there]].mean(1)
    Q = Q[np.argsort(Q[:, 0])]
    Q = max(np.split(Q, np.flatnonzero(np.diff(Q[:, 0]) > .3) + 1), key=len)
    lo, hi = Q.min(0), Q.max(0)
    frame = float((lo[0] + hi[0]) / 2), float((lo[1] + hi[1]) / 2), float(max(.35, (hi - lo)[:2].max() * .72))
    if frame[2] > SMALL:
        return None
    px = seen(s, LOOK, view, frame)
    return frame if there[px["tri"]].sum() > LOOK * LOOK * .005 else None


def _uncovered(a: dict) -> dict:
    """The shape without the clear covers of its lamps: the picture cannot show what is behind glass. Kept with the shape."""
    if "uncovered" not in a:
        on = ~np.isin(a["mat"], [looks.KEYS.index(k) for k in ("clear", "smoke")])
        a["uncovered"] = {**{k: v for k, v in a.items() if k != "seen"}, **{k: np.asarray(a[k])[on] for k in ("T", "mat", "zone")}}
    return a["uncovered"]


def option(plain: dict, sp: dict, shape_of) -> np.ndarray:
    """The picture of one option: what it changes on ``plain``, close by. ``shape_of(sp, level)`` gives the shapes."""
    a = shape_of(sp, "light")
    got = changed(shape_of(plain, "light"), a)
    if got is None or (got[1] is not None and got[1][2] < SMALL and spec.get(sp["kind"]).group != "van"):
        # small, or only there from close by: grilles, rims, treads (a van is
        # made whole for each option, 25 s with all its detail: only when nothing else shows it)
        fine = _uncovered(shape_of(sp, "near"))
        more = changed(_uncovered(shape_of(plain, "near")), fine)
        if more is not None:
            a, got = fine, more
    return draw(a, sp, SIZE, *(got or (VIEW, None)))
