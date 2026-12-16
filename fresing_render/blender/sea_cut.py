"""The sea's cut-away fitted to the camera (task 0532d, owner note n6; DESIGN.md section 5): the box the sea cable asks
for (``paths_sea.cut_box``) grown sideways and aft (``core/sea_cut_fit``) until the camera sees the hanging cable, the
touch-down and 5 m of laid cable beyond it through the box.

Fitted at Build (the animation's camera over the built frames, read from its keys – never a ``frame_set``), with the
button "Fit to the camera" and at Touch-down here (the scene's camera; when built, the animation's camera over its
frames). Never live while a camera is dragged. Stored as derived data on the cable's part: ``fr_sea_box_fit`` (JSON:
origin, dir, length, width – world, the vessel's CAD place –, capped, seen, base = the box it was grown from). The
surroundings take it (``surroundings._cable_box``) while "Keep the touch-down in view" is on and its base is still the
cable's box (a new touch-down: today's box until the next fit)."""

from __future__ import annotations

import json
import math

import numpy as np

from ..core import sea_cut_fit as CF

FIT = "fr_sea_box_fit"                  # on a sea cable's part: the fitted box (derived)
BEYOND = 5.0                            # m of laid cable after the touch-down that must be seen too
MOMENTS = 120                           # at most this many built frames are looked at (evenly spread)
MOST = 4.0                              # the box grows to at most this many times today's width and length
LOW = "The camera is too low to see the touch-down through the cut-away – raise it"


def _base_key(box) -> list:
    return [round(float(v), 3) for v in (*box["origin"][:2], *box["dir"][:2], box["length"], box["width"])]


def box_cable(scene):
    """The sea cable the cut-away box is placed by (the one ``paths_sea.cut_box`` reads), or None."""
    from . import paths_sea
    for it in paths_sea.sea_cables(scene):
        if it.enabled and paths_sea.BOX in it:
            return it
    return None


def _stored(item):
    part = getattr(item, "part", None) if item is not None else None
    if part is None or FIT not in part:
        return None
    try:
        return json.loads(part[FIT])
    except (TypeError, ValueError):
        return None


def fitted(scene, base):
    """The fitted box for ``base`` (today's box from ``paths_sea.cut_box``), or None: the tick "Keep the touch-down in
    view" off, nothing fitted, or fitted for another box (the touch-down was set again since)."""
    if base is None or not getattr(scene.fresing, "sea_cut_camera", False):
        return None
    got = _stored(box_cable(scene))
    if not got:
        return None
    try:
        if got.get("base") != _base_key(base):
            return None
        return {"origin": tuple(float(v) for v in got["origin"][:2]), "dir": tuple(float(v) for v in got["dir"][:2]),
                "length": float(got["length"]), "width": float(got["width"])}
    except (KeyError, TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# the camera's places
# ---------------------------------------------------------------------------

def _frames(scene) -> list[int]:
    """The frames to look at: the built animation's (at most ``MOMENTS``, first and last always), else the frame
    shown."""
    if not getattr(scene.fresing, "anim_baked", ""):
        return [int(scene.frame_current)]
    f0, f1 = int(scene.frame_start), int(scene.frame_end)
    if f1 <= f0:
        return [f0]
    n = min(MOMENTS, f1 - f0 + 1)
    return sorted({int(round(v)) for v in np.linspace(f0, f1, n)})


def camera_places(scene, cam, frames) -> np.ndarray:
    """(len(frames), 3): the camera's world place at these frames, read from its location keys (the animation's
    camera has no parent: Build keys its world place). A camera with a parent or constraints: where it is now, at
    every frame (its keys alone do not say where it is)."""
    here = np.array(cam.matrix_world.translation, dtype=float)
    out = np.repeat(here[None], len(frames), axis=0)
    if cam.parent is not None or len(cam.constraints):
        return out
    from . import paths
    curves = {fc.array_index: fc for fc in paths._fcurves(cam) if fc.data_path == "location"}
    if not curves:
        return out
    loc = np.array(cam.location, dtype=float)
    delta = np.array(cam.delta_location, dtype=float)
    for j, f in enumerate(frames):
        p = loc.copy()
        for i, fc in curves.items():
            if 0 <= i < 3:
                p[i] = fc.evaluate(float(f))
        out[j] = p + delta
    return out


# ---------------------------------------------------------------------------
# the points that must be seen
# ---------------------------------------------------------------------------

def _points(scene, item):
    """(per-moment point lists (world, the vessel's CAD place), the frame of moment 0): the hanging cable up to the
    touch-down, the touch-down, and ``BEYOND`` m of laid cable after it. None when the cable has no shape."""
    from . import paths, paths_sea
    if not paths._alive(scene, item.part):
        return None
    got = paths_sea._STATE["sea"].get(paths._k(scene, item))
    if got is None:
        if paths_sea.tdp_world(scene, item, cad=True) is None:        # (a project just opened: solved once)
            return None
        got = paths_sea._STATE["sea"].get(paths._k(scene, item))
    arrays = paths._arrays(scene, item)
    if got is None or arrays is None:
        return None
    pts_all, s_all = arrays
    _f, _per, first = paths._layout_of(paths._shapes(scene, item))
    cad = np.array(paths._cad(item.part, {}), dtype=float)
    u = np.array(item.sea_dir, dtype=float)
    u[2] = 0.0
    u = u / max(float(np.linalg.norm(u)), 1e-12)
    tdps = np.asarray(got["tdp_part"], dtype=float).reshape(-1, 3)
    out = []
    for k in range(len(pts_all)):
        p = pts_all[k].astype(float)
        s = s_all[k].astype(float)
        tdp = tdps[min(k, len(tdps) - 1)]
        i = int(np.argmin(np.einsum("ij,ij->i", p - tdp, p - tdp)))
        keep = np.concatenate([p[:i + 1], p[i + 1:][s[i + 1:] <= s[i] + BEYOND], tdp[None]])
        w = paths._at(cad, keep)
        tdp_w = paths._at(cad, tdp[None])[0]
        lay = tdp_w[None] + u[None] * np.arange(1.0, BEYOND + 0.5)[:, None]
        lay[:, 2] = tdp_w[2]
        out.append(np.concatenate([w, lay]))
    return out, int(first) if len(pts_all) > 1 else None


def _pairs(scene, item, cams=None):
    """[(camera place (3,), points (n, 3))]: each looked-at frame's camera with that frame's cable. ``cams``: given
    camera places (each paired with the cable of the frame shown / every moment), else the scene's camera."""
    from . import paths
    got = _points(scene, item)
    if got is None:
        return []
    moments, first = got
    if cams is not None:
        cams = [np.asarray(c, dtype=float).reshape(3) for c in cams]
        if first is None:
            return [(c, moments[0]) for c in cams]
        if len(cams) == 1:                           # (one place: every moment's cable)
            return [(cams[0], m) for m in moments]
        k = paths._moment_now(scene, item)
        return [(c, moments[min(k, len(moments) - 1)]) for c in cams]
    cam = scene.camera
    if cam is None:
        return []
    frames = _frames(scene)
    places = camera_places(scene, cam, frames)
    if first is None:
        return [(c, moments[0]) for c in places]
    return [(c, moments[min(max(f - first, 0), len(moments) - 1)]) for c, f in zip(places, frames)]


# ---------------------------------------------------------------------------
# the fit
# ---------------------------------------------------------------------------

def grow(base, pairs, waterline: float) -> dict:
    """``core.sea_cut_fit.fit`` over pairs of (camera, the points of its frame): the box grown for each frame on its
    own, joined, then held to at most ``MOST`` x today's width and length (``capped``)."""
    o, u, v = CF.frame(base)
    L, W = float(base["length"]), float(base["width"])
    a1, b0, b1 = L, -W / 2, W / 2
    for cam, pts in pairs:
        one = CF.fit(base, [cam], pts, waterline, most=math.inf)
        c, _u, _v = CF.frame(one)
        off = float((c - o) @ v)
        a1 = max(a1, float(one["length"]))
        b0, b1 = min(b0, off - one["width"] / 2), max(b1, off + one["width"] / 2)
    capped = a1 > MOST * L + 1e-9 or b0 < -MOST * W / 2 - 1e-9 or b1 > MOST * W / 2 + 1e-9
    a1 = min(a1, MOST * L)
    b0, b1 = max(b0, -MOST * W / 2), min(b1, MOST * W / 2)
    centre = o + v * (0.5 * (b0 + b1))
    return {"origin": (float(centre[0]), float(centre[1])), "dir": (float(u[0]), float(u[1])),
            "length": float(a1), "width": float(b1 - b0), "capped": bool(capped)}


def share(box, pairs, waterline: float) -> float:
    """0 … 1: the share of the points under water seen through ``box`` – the worst frame."""
    if not pairs:
        return 1.0
    return min(CF.seen_share(box, [cam], pts, waterline) for cam, pts in pairs)


def fit_now(scene, cams=None, item=None) -> dict:
    """Fit the cut-away to the camera and store it on the cable's part (``fr_sea_box_fit``, written only when it
    changed). ``cams``: camera places (world, (3,) each); None = the scene's camera – over the built frames (its keys)
    when the animation is built, else where it is now. ``item``: only this cable (it must be the one the box is placed
    by). Returns {"state": "fitted" | "no camera" | "no cable", "changed", "capped", "seen", "before", "cameras"}."""
    from . import paths_sea
    it = box_cable(scene)
    if it is None or (item is not None and it.name != item.name):
        return {"state": "no cable", "changed": False}
    if cams is None and scene.camera is None:
        return {"state": "no camera", "changed": False}
    base = paths_sea.cut_box(scene)
    if base is None:
        return {"state": "no cable", "changed": False}
    pairs = _pairs(scene, it, cams)
    if not pairs:
        return {"state": "no camera" if cams is None and scene.camera is None else "no cable", "changed": False}
    water = paths_sea.waterline(scene)
    box = grow(base, pairs, water)
    seen = share(box, pairs, water)
    data = {"origin": [round(v, 4) for v in box["origin"]], "dir": [round(v, 6) for v in box["dir"]],
            "length": round(box["length"], 4), "width": round(box["width"], 4), "capped": box["capped"],
            "seen": round(seen, 4), "base": _base_key(base)}
    text = json.dumps(data, sort_keys=True)
    changed = it.part.get(FIT) != text
    if changed:
        it.part[FIT] = text
    return {"state": "fitted", "changed": changed, "capped": box["capped"], "seen": seen,
            "before": share(base, pairs, water), "cameras": len(pairs)}


def seen(scene) -> float | None:
    """The share of the hanging cable, the touch-down and 5 m beyond it the scene's camera sees through the cut-away
    box the surroundings draw now (the worst built frame), or None without a sea cable or a camera. For the PC check
    and the tour."""
    from . import paths_sea, surroundings
    it = box_cable(scene)
    if it is None or scene.camera is None:
        return None
    box = surroundings._cable_box(scene)
    pairs = _pairs(scene, it)
    if box is None or not pairs:
        return None
    return share(box, pairs, paths_sea.waterline(scene))


def redraw(scene) -> None:
    """The sea built again when its cut-away changed (only its own objects: ``world.apply_sea``)."""
    s = scene.fresing
    if not s.sea_cutaway or not s.live_update:
        return
    from . import world
    try:
        world.apply_sea(scene, s)
    except Exception as exc:            # noqa: BLE001 - never break a Build or a button over the sea's look
        print("Fresing Render: the sea's cut-away not drawn again:", exc)


def after_build(scene, info: dict | None = None) -> None:
    """The end of Build (``animation.bake``): with a sea cable and "Keep the touch-down in view" on, the cut-away is
    fitted to the animation's camera over the built frames; the sea is drawn again only when the box changed. A
    camera too low adds a warning to Build's."""
    s = scene.fresing
    if not getattr(s, "sea_cut_camera", False) or box_cable(scene) is None:
        return
    try:
        got = fit_now(scene)
    except Exception as exc:            # noqa: BLE001 - a Build never fails over the cut-away
        print("Fresing Render: the cut-away not fitted to the camera:", exc)
        return
    if got.get("changed"):
        redraw(scene)
    if got.get("capped") and s.sea_cutaway and info is not None:
        info.setdefault("warnings", []).append(LOW)


OFF = "The box reaches from the stern to past the touch-down"
NOT_YET = "Fitted to the camera at Build or with 'Fit to the camera'"
MOVED = "The touch-down moved: fit it to the camera again"
SEEN = "The touch-down is seen through the cut-away"
TEXTS = (OFF, NOT_YET, MOVED, SEEN, LOW)          # every text of the panel's line (it keeps its height)


def status(scene) -> tuple[str, bool]:
    """(the cut-away line's words, a problem?) for the panel – read only, never a fit."""
    s = scene.fresing
    if not s.sea_cut_camera:
        return OFF, False
    it = box_cable(scene)
    got = _stored(it)
    if not got:
        return NOT_YET, False
    try:
        from . import paths_sea
        base = paths_sea.cut_box(scene)
        if base is None or got.get("base") != _base_key(base):
            return MOVED, False
    except Exception:                   # noqa: BLE001 - a draw never fails
        return NOT_YET, False
    if got.get("capped"):
        return LOW, True
    return SEEN, False
