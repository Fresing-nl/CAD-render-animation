"""Rollers and sheaves the cable has left stand still (task 0125; sheaves: task 0172).

A roller of a cable (a ``ROLLER`` contact of ``blender/paths.py``) turns by a coupling: its rotate joint follows the
cable's speed joint (or the joint at the top of that joint's chain, as the demo's horn rollers follow 'Cable
travel'). Where a cable hangs into the sea from a horn it leaves the horn earlier than CAD drew it, and the rollers on
the rest of the horn are not touched – yet their coupling keeps them turning.

At Build (``after_bake``, called by ``paths._bake`` once every cable is drawn) every such roller is tested at every
frame: is a drawn cable that lists it on it? A roller touched at every frame keeps its coupling (nothing is done). Any
other gets one key per frame on its joint – it turns with its coupling while touched and stands still while not –
with the coupling put aside on the joint's motion empty (``WAS``, JSON: follows, ratio, offset). 'Clear keys'
(``after_clear``, from ``paths.after_clear``) puts every coupling put aside back.

Touching: the point of the drawn cable nearest the roller's centre lies within the roller's seat (its axis to the
cable's middle, ``paths.radius_of`` + the gap CAD left) + ``TOL`` of its axis, and within the roller's width (along its
axis, from its part's box) + ``TOL`` of its centre. Only the cable's pieces whose box over the whole animation comes
near a roller are looked at, all frames at once (NumPy).

Where the roller is, as the cable part sees it: a roller whose carrier moves with the cable part (or a cable that
stays as drawn) sits where CAD put it; one whose carrier moves with one of the cable's carriers (a horn on a tilting
frame) goes with that carrier's place per frame. A roller on anything else keeps its coupling.

Sheaves (task 0172, 0125's open point 5): a ``SHEAVE`` contact whose joint turns with the cable is tested the same
way – a sheave the cable is lifted off (drawn straight past it) or that no drawn cable touches at a frame (its wire
hangs off it, it was let go) stands still there. A sheave is one of the wheels the cable is solved round, so where it
is per frame comes from its own slot (its joint's arrow: a sheave on a swivel head or a tilting handler goes along).

A ship that moves (task 0845a): a cable drawn in the app stands in the world, the wheels ride on the ship – no joint lies
between them, yet they move against each other. Such a roller goes with what it rides on (``vessel_motion.ride``: the
model's top), read in the same pass through the frames (``objects``), and what counts as an end that moves or stands is
asked in the ship's own frame (``_ship``). Before, it was held where CAD put it: up to 9 cm beside the cable on the lay
line test model, "touched" in 60 – 67 % of the frames, and the wheels turned that much too little and not back.

Dragged, paid out, or both (task 0835d): which end holds the cable's material is asked at every moment (``held_far``),
not once for the whole Build – a part that drags the cable's far end turned the rollers only when nothing was paid out in
the whole animation; one later step that paid out 1 mm and they stood still.
"""

from __future__ import annotations

import json
import math
import warnings

import numpy as np

WAS = "fr_roller_was"          # on a joint's motion empty: its coupling put aside at Build (JSON)
STILL = "fr_roller_still"      # on a joint's motion empty: its keys are this module's (the cables it was tested on)
RULE = 1                       # in WAS: these keys were worked out as task 0845a does (none: an earlier version)
OLD_BUILD = ("The drums, sheaves and rollers of this animation were built with an earlier version and turn wrong: "
             "press Build & play once")
TOL = (0.005, 0.02)            # touching: 5 mm + 2 % of the cable's diameter (m) beyond the seat and the width
SLIDE_EPS = 1e-3              # rad: a cable sliding over a wheel less than this over a Build is left to the coupling
PAY_EPS = 1e-7                 # m: a payout that changes less than this from one frame to the next stands
MORE = (0.001, 0.005)          # dragged and paid out at once: the drag counts when it is longer by 1 mm + 0.5 %
SHIP_NOISE = 1e-4              # m: a place seen from a moving ship is read this exactly at worst (32-bit matrices)
KINDS = ("ROLLER", "SHEAVE")   # the contacts that stand still where the cable has left them (sheaves: task 0172)


def _paths():
    from . import paths
    return paths


def _joints():
    from . import joints
    return joints


# ---------------------------------------------------------------------------
# the rollers of every cable
# ---------------------------------------------------------------------------

def _rollers_by_joint(scene) -> dict:
    """{joint name: [(cable, contact), ...]} for every ROLLER or SHEAVE contact with a joint, over every cable."""
    out: dict = {}
    for it in scene.fresing.cables:
        for c in it.contacts:
            if c.kind in KINDS and c.joint:
                out.setdefault(c.joint, []).append((it, c))
    return out


def _top_name(scene, name: str):
    J = _joints()
    j = J.find(scene, name) if name else None
    if j is None:
        return None
    top = J.driver_of(scene, j)
    return top.name if top is not None else None


def _half_width(c, centre_w, axis_w, memo: dict) -> tuple:
    """(lo, hi) m: the roller's part along its axis from its centre (its box in the CAD pose)."""
    paths = _paths()
    part = c.part
    if part is None or getattr(part, "bound_box", None) is None:
        return None
    try:
        m = paths._cad(part, memo)
    except Exception:
        return None
    box = np.array([tuple(v) for v in part.bound_box], dtype=float)
    w = box @ m[:3, :3].T + m[:3, 3]
    along = (w - centre_w) @ axis_w
    return float(along.min()), float(along.max())


def objects(scene) -> list:
    """Build: what the wheels of a cable that does not ride with them ride on (the ship's model): paths.py reads their
    places in its one pass through the frames (task 0845a). Nothing while no vessel moves."""
    from . import flex, vessel_motion
    out = {}
    for it in scene.fresing.cables:
        if not it.enabled or it.still or not flex._alive(scene, it.part):
            continue
        mine = vessel_motion.ride(it.part)[1]
        for c in it.contacts:
            if c.kind in KINDS and c.joint and flex._alive(scene, c.carrier):
                on, names = vessel_motion.ride(c.carrier)
                if on is not None and names != mine:
                    out[on.name] = on
    return list(out.values())


def _ship(item, carrier, places, memo: dict):
    """(F, 4, 4): where what ``carrier`` rides on has gone since the CAD pose, as the cable part sees it (the ship's own
    frame, task 0845a); None when both ride the same way (or nothing was read: it cannot be told)."""
    from . import vessel_motion
    paths = _paths()
    on, names = vessel_motion.ride(carrier)
    if on is None or names == vessel_motion.ride(item.part)[1] or not places:
        return None
    w, p = places.get(on.name), places.get(item.part.name)
    if w is None or p is None or len(w) != len(p):
        return None
    return np.linalg.inv(np.asarray(p, dtype=float)) @ np.asarray(w, dtype=float) @ \
        (np.linalg.inv(paths._cad(on, memo)) @ paths._cad(item.part, memo))


def _places(scene, item, c, rel, slots, memo: dict, with_frame: bool = False, places=None):
    """The roller as the cable part sees it: (centre (F_r, 3), axis (F_r, 3)) in the cable part's units, F_r 1 or
    rel's frames; None when its carrier moves by something the cable's places do not show. ``with_frame`` (task 0768):
    and a third array (F_r, 3), a direction square to the axis that turns with the roller's carrier. ``places``: what
    Build read (name -> (F, 4, 4), world) – what a carrier that rides on a ship beside the cable rides on."""
    paths = _paths()
    from . import flex, vessel_motion
    carrier = c.carrier
    if not flex._alive(scene, carrier) or not flex._alive(scene, item.part):
        return None
    cad_c = paths._cad(carrier, memo)
    local_c = np.array(tuple(c.centre) + (1.0,), dtype=float)
    local_a = np.array(c.axis, dtype=float)
    mine, (on, rides) = flex._movers(carrier), vessel_motion.ride(carrier)
    beside = mine == flex._movers(item.part)
    m = None
    if item.still or (beside and rides == vessel_motion.ride(item.part)[1]):
        m = (np.linalg.inv(paths._cad(item.part, memo)) @ cad_c)[None]
    elif beside and on is not None and flex._movers(on) == mine:    # (it only rides on the ship, the cable does not)
        ship = _ship(item, carrier, places, memo)
        if ship is not None and len(ship) in (1, len(rel)):
            m = ship @ (np.linalg.inv(paths._cad(item.part, memo)) @ cad_c)
    if m is None:
        # a wheel's own slot first (a sheave on its joint's arrow: the arrow carries it, task 0172), else a slot that
        # moves with the same things
        k = next((k for k, sl in enumerate(slots) if sl.carrier == carrier and not sl.role), None)
        if k is None:
            k = next((k for k, sl in enumerate(slots) if sl.part is None and not sl.role
                      and flex._alive(scene, sl.carrier) and flex._movers(sl.carrier) == mine
                      and vessel_motion.ride(sl.carrier)[1] == rides), None)
        if k is None:
            return None
        m = rel[:, k] @ (np.linalg.inv(paths._cad(slots[k].carrier, memo)) @ cad_c)
    centre = np.einsum("fij,j->fi", m, local_c)[:, :3]
    axis = np.einsum("fij,j->fi", m[:, :3, :3], local_a)
    axis /= np.maximum(np.linalg.norm(axis, axis=1, keepdims=True), 1e-300)
    if with_frame:                              # (task 0768: a direction square to the axis that turns with the carrier)
        e = np.cross(local_a, (1.0, 0.0, 0.0) if abs(local_a[0]) < 0.9 else (0.0, 1.0, 0.0))
        e = np.einsum("fij,j->fi", m[:, :3, :3], e / max(float(np.linalg.norm(e)), 1e-300))
        return centre, axis, e
    return centre, axis


# ---------------------------------------------------------------------------
# touching
# ---------------------------------------------------------------------------

def touching(points, ok, centres, axes, seat, lo, hi) -> np.ndarray:
    """(F, R) bool: is roller r touched at moment f? All lengths in one unit.

    ``points`` (F, n, 3) the drawn cable; ``ok`` (F,) moments with a path (the others take the moment before's
    answer; touched before any); ``centres`` / ``axes`` (R, F_r, 3), F_r 1 or F; ``seat`` (R,) the farthest the cable's
    middle may be from the axis; ``lo`` / ``hi`` (R,) the band along the axis (from the centre) it must lie in."""
    pts = np.asarray(points, dtype=float)
    F, n = pts.shape[0], pts.shape[1]
    R = len(seat)
    out = np.zeros((F, R), dtype=bool)
    if not R:
        return out
    if n < 2:
        return np.ones((F, R), dtype=bool)
    with warnings.catch_warnings(), np.errstate(invalid="ignore"):
        warnings.simplefilter("ignore", RuntimeWarning)         # (a point that is never drawn: all NaN)
        p_lo, p_hi = np.nanmin(pts, axis=0), np.nanmax(pts, axis=0)     # (n, 3): each point over every moment
    p_lo = np.where(np.isfinite(p_lo), p_lo, np.inf)
    p_hi = np.where(np.isfinite(p_hi), p_hi, -np.inf)
    box_lo = np.minimum(p_lo[:-1], p_lo[1:])                    # (n-1, 3): each piece's box over every moment
    box_hi = np.maximum(p_hi[:-1], p_hi[1:])
    reach = np.sqrt(np.asarray(seat, dtype=float) ** 2 + np.maximum(np.abs(lo), np.abs(hi)) ** 2)    # (R,)
    c_lo = np.array([np.asarray(cr).min(axis=0) for cr in centres]) - reach[:, None]
    c_hi = np.array([np.asarray(cr).max(axis=0) for cr in centres]) + reach[:, None]
    near = ((box_lo[None] <= c_hi[:, None]) & (box_hi[None] >= c_lo[:, None])).all(axis=2)    # (R, n-1)
    # every (roller, piece) pair that can come near, all at once: per pair the point of the piece nearest the
    # roller's centre; per roller the nearest of its pairs decides (x, y, z first: sums over 3 are fast that way)
    r_idx, s_idx = np.nonzero(near)                                 # sorted by roller
    if len(r_idx):
        rollers, starts = np.unique(r_idx, return_index=True)
        group = np.searchsorted(rollers, r_idx)                     # pair -> place among ``rollers``
        Fr = max(len(np.asarray(cr)) for cr in centres)
        # 32 bits, round the rollers' middle (micrometres on a cable 100 m long; the tolerance is millimetres)
        o = np.mean([np.asarray(cr, dtype=float).mean(axis=0) for cr in centres], axis=0)
        C = np.stack([(np.broadcast_to(np.asarray(cr, dtype=float), (Fr, 3)) - o).T for cr in centres],
                     axis=2).astype(np.float32)                     # (3, Fr, R)
        X = np.stack([np.broadcast_to(np.asarray(ax, dtype=float), (Fr, 3)).T for ax in axes],
                     axis=2).astype(np.float32)
        seat2 = (np.asarray(seat, dtype=float) ** 2)[r_idx].astype(np.float32)
        lo_p = np.asarray(lo, dtype=float)[r_idx].astype(np.float32)
        hi_p = np.asarray(hi, dtype=float)[r_idx].astype(np.float32)
        used, back = np.unique(np.concatenate([s_idx, s_idx + 1]), return_inverse=True)
        ia, ib = back[:len(s_idx)], back[len(s_idx):]               # pair -> its two points among ``used``
        P3 = np.ascontiguousarray(np.moveaxis(pts[:, used] - o, 2, 0), dtype=np.float32)   # (3, F, U): near a roller
        step = max(1, int(100_000 // max(len(r_idx), 1)))          # frames per chunk (in the cache)
        for f0 in range(0, F, step):
            f1 = min(F, f0 + step)
            A = P3[:, f0:f1][:, :, ia]                              # (3, Fc, K)
            AB = P3[:, f0:f1][:, :, ib] - A
            cen = C[:, f0:f1][:, :, r_idx] if Fr > 1 else C[:, :, r_idx]
            ax = X[:, f0:f1][:, :, r_idx] if Fr > 1 else X[:, :, r_idx]
            L2 = np.maximum((AB * AB).sum(axis=0), np.float32(1e-30))
            t = np.clip(((cen - A) * AB).sum(axis=0) / L2, 0.0, 1.0)
            v = A + AB * t - cen
            d2 = (v * v).sum(axis=0)
            along = (v * ax).sum(axis=0)
            d2 = np.where(np.isfinite(d2), d2, np.inf)
            fits = (d2 - along * along <= seat2) & (along >= lo_p) & (along <= hi_p) & np.isfinite(d2)
            best = d2 <= np.minimum.reduceat(d2, starts, axis=1)[:, group]
            out[f0:f1, rollers] = np.logical_or.reduceat(best & fits, starts, axis=1)
    okv = np.asarray(ok, dtype=bool).reshape(-1)
    if okv.shape[0] == F and not okv.all():
        last = np.ones(R, dtype=bool)
        for f in range(F):
            if okv[f]:
                last = out[f]
            else:
                out[f] = last
    return out


def _touched_by(scene, item, drawn_item, contacts: list, frames: int, memo: dict, places=None):
    """(frames, len(contacts)) bool: each roller touched by this cable at each frame; None when one of them cannot
    be placed (its carrier moves by something else) or the drawn shapes do not fit the frames."""
    paths = _paths()
    rel, _first, res = drawn_item
    pts = np.asarray(res.get("points"))
    ok = np.asarray(res.get("ok"), dtype=bool).reshape(-1)
    if pts.ndim != 3 or pts.shape[0] not in (1, frames) or ok.shape[0] != pts.shape[0]:
        return None
    if not ok.any():
        return None
    scale = float(res.get("scale", 1.0)) or 1.0
    _w, slots, _ws, _a, _b = paths._inputs_of(item)
    rel = np.asarray(rel, dtype=float)
    if rel.ndim != 4 or rel.shape[0] not in (1, pts.shape[0]):
        return None
    d = float(item.diameter)
    tol = TOL[0] + TOL[1] * d
    centres, axes, seat, lo, hi = [], [], [], [], []
    for c in contacts:
        got = _places(scene, item, c, rel, slots, memo, places=places)
        if got is None:
            return None
        cen, ax = got                                               # (the cable part's units)
        cad_c = paths._cad(c.carrier, memo)
        cw = cad_c[:3, :3] @ np.array(c.centre, dtype=float) + cad_c[:3, 3]
        aw = cad_c[:3, :3] @ np.array(c.axis, dtype=float)
        aw = aw / max(float(np.linalg.norm(aw)), 1e-300)
        band = _half_width(c, cw, aw, memo)
        if band is None:
            band = (-max(float(c.radius), d), max(float(c.radius), d))
        centres.append(cen)
        axes.append(ax)
        seat.append((paths.radius_of(item, c) + max(float(c.gap), 0.0) + tol) / scale)
        lo.append((band[0] - tol) / scale)
        hi.append((band[1] + tol) / scale)
    got = touching(pts, ok, centres, axes, np.array(seat), np.array(lo), np.array(hi))
    if got.shape[0] == 1 and frames > 1:
        got = np.repeat(got, frames, axis=0)
    return got


# ---------------------------------------------------------------------------
# the cable sliding over a wheel (task 0768)
# ---------------------------------------------------------------------------

def slides(points, s, ok, centres, axes, refs, at, from_b=None, on=None) -> tuple:
    """Task 0768 (0757 gap 4): how far the cable slides over each wheel, beyond what its payout says – for a cable a
    moving part carries (its own speed 0, dragged over the deck rollers) or whose wheels move along it.

    A point x of the drawn cable on the wheel (``at[r]``: a point index – the middle of a sheave's arc –, or None:
    the point nearest the wheel's centre, where a roller is touched) has the length ``s_x`` along the cable and the
    angle ``phi_x`` about the wheel's axis, measured from a direction that turns with the wheel's carrier. The cable's
    material at x is s_x − paid out; a material point that lies on the wheel stays at one place of the wheel's rim.
    So the wheel turns (against its carrier) by   d(paid out) − d(s_x) + sigma R d(phi_x)   of rim, sigma = which way
    the cable runs round the axis there. The same for any point of an arc (s and phi change together along it), so a
    sheave whose arc grows or shrinks at one end does not turn by it. ``from_b``: where the far end holds the material –
    (R,) for the whole Build, or (F, R) per moment (row f: the step from f − 1 to f; task 0835d): s_x counts from there.

    ``points`` (F, n, 3), ``s`` (F, n) the drawn cable (one unit); ``ok`` (F,); ``centres`` / ``axes`` / ``refs`` (R,
    F_r, 3) per wheel (F_r 1 or F; ``refs`` square to the axis, turning with the carrier). Returns (ds, turn), both
    (F, R) and 0 at the first moment: ds = the sum of the steps of s_x (the cable's unit), turn = the sum of
    sigma x d(phi_x) (rad). A moment without a path keeps the moment before's."""
    pts = np.asarray(points, dtype=float)
    sv = np.asarray(s, dtype=float)
    F, n = pts.shape[0], pts.shape[1]
    R = len(centres)
    ds, turn = np.zeros((F, R)), np.zeros((F, R))
    if n < 2 or F < 2 or not R:
        return ds, turn
    okv = np.asarray(ok, dtype=bool).reshape(-1)
    if okv.shape[0] != F:
        okv = np.ones(F, dtype=bool)
    fr = np.arange(F)
    far = np.zeros((F, R), dtype=bool) if from_b is None else np.broadcast_to(np.asarray(from_b, dtype=bool), (F, R))
    for r in range(R):
        c = np.broadcast_to(np.asarray(centres[r], dtype=float), (F, 3))
        a = np.broadcast_to(np.asarray(axes[r], dtype=float), (F, 3))
        e1 = np.broadcast_to(np.asarray(refs[r], dtype=float), (F, 3))
        k = at[r]
        if k is not None and 0 <= int(k) < n:
            i = int(k)
            x, s_x = pts[:, i], sv[:, i].copy()
            lo, hi = max(i - 1, 0), min(i + 1, n - 1)
            t = pts[:, hi] - pts[:, lo]
        else:
            A, B = pts[:, :-1], pts[:, 1:]
            AB = B - A
            L2 = np.maximum((AB * AB).sum(axis=2), 1e-30)
            tt = np.clip(((c[:, None] - A) * AB).sum(axis=2) / L2, 0.0, 1.0)
            foot = A + AB * tt[:, :, None]
            d2 = ((foot - c[:, None]) ** 2).sum(axis=2)
            d2 = np.where(np.isfinite(d2), d2, np.inf)
            i = np.argmin(d2, axis=1)
            x = foot[fr, i]
            s_x = sv[fr, i] + tt[fr, i] * (sv[fr, i + 1] - sv[fr, i])
            t = AB[fr, i]
        v = x - c
        e2 = np.cross(a, e1)
        phi = np.arctan2((v * e2).sum(axis=1), (v * e1).sum(axis=1))
        sigma = np.sign((np.cross(v, t) * a).sum(axis=1))
        good = okv & np.isfinite(s_x) & np.isfinite(phi)
        if on is not None:
            good &= np.asarray(on, dtype=bool)[:, r]
        # a step counts only between two moments that both read the wheel (a moment lifted off it: no slide)
        step = good[1:] & good[:-1]
        dphi = (np.diff(phi) + math.pi) % (2.0 * math.pi) - math.pi
        sg = np.where(sigma[1:] != 0, sigma[1:], sigma[:-1])
        dsx = np.where(step, np.diff(np.where(good, s_x, 0.0)), 0.0)
        if far[1:, r].any():                    # (from the far end: grows as the cable grows at its near end)
            dsx -= np.where(step & far[1:, r], np.diff(np.where(good, sv[:, -1], 0.0)), 0.0)
        dtn = np.where(step, sg * np.where(np.isfinite(dphi), dphi, 0.0), 0.0)
        ds[1:, r] = np.cumsum(dsx)
        turn[1:, r] = np.cumsum(dtn)
    return ds, turn


def held_far(near, far, drag, pay, a_free: bool = False, b_free: bool = False, b_holds: bool = True,
             least: float = 0.0) -> np.ndarray:
    """Task 0835d: at which steps is the cable's material held at its FAR end, for one wheel? There it runs over the
    wheel as the far end drags it, whatever is paid out; at the others as it is paid out at its near end.

    ``near`` / ``far`` (S,) bool: does that end move against the wheel in this step (``end_steps``); ``drag`` (S,) how
    much longer the drawn cable gets in it, ``pay`` (S,) how much is paid out (m). ``a_free`` / ``b_free``: that end is a
    free end – it holds nothing, the other end does; ``b_holds``: a part holds the far end (not the sea). ``least`` (m):
    a drag smaller than this in one step is standing still.
    The far end drags alone: nothing paid out – it holds. Paid out as well – the longer of the two over that stretch
    counts: 3 m dragged while 1 m is paid out runs 3 m over the roller, 4 m paid out while 3 m is dragged runs 4 m."""
    near, far = np.asarray(near, dtype=bool), np.asarray(far, dtype=bool)
    drag, pay = np.asarray(drag, dtype=float), np.asarray(pay, dtype=float)
    out = np.zeros(len(near), dtype=bool)
    if not b_holds or (b_free and not a_free) or not len(out):
        return out
    if a_free and not b_free:
        alone = np.ones(len(out), dtype=bool)
    else:
        alone = far & ~near
        if far.any() and not near.any():        # (too slow to be seen in one step: as over the whole Build)
            alone |= ~far
    pays = np.where(np.abs(pay) > PAY_EPS, np.sign(pay), 0.0)
    drags = np.where(np.abs(drag) > max(least, 1e-12), np.sign(drag), 0.0)
    out = alone & (pays == 0.0)
    both = alone & (pays != 0.0) & (drags != 0.0)
    if both.any():                              # stretches where neither changes its way: the longer one counts
        edge = np.flatnonzero((np.diff(both.astype(int)) != 0) | (np.diff(pays) != 0) | (np.diff(drags) != 0)) + 1
        for i0, i1 in zip(np.r_[0, edge], np.r_[edge, len(out)]):
            if both[i0]:
                d, p = abs(float(drag[i0:i1].sum())), abs(float(pay[i0:i1].sum()))
                out[i0:i1] = d > p * (1.0 + MORE[1]) + MORE[0]
    return out


def _payout(scene, item, lead, frames: int) -> np.ndarray:
    """(frames,) m the cable has paid out, from its speed joint's leader ``lead`` (None: it stands)."""
    top, k, c, sign = _paths().pay_map(scene, item)
    if lead is None or top is None or k is None:
        return np.zeros(frames)
    return sign * (float(k) * np.asarray(lead, dtype=float) + float(c or 0.0))


def _slides_of(scene, item, drawn_item, contacts: list, frames: int, memo: dict, pay, places=None):
    """(ds (frames, R) m, turn (frames, R) rad, held (frames, R) bool) of ``slides`` for these contacts of a drawn
    cable; ``held``: the steps (row f: from f − 1 to f) in which its far end holds it – the payout (``pay`` (frames,) m)
    does not turn that wheel then. None when one of them cannot be placed or the shapes do not fit the frames (then
    nothing is added)."""
    paths = _paths()
    rel, _first, res = drawn_item
    pts = np.asarray(res.get("points"))
    sv = np.asarray(res.get("s"))
    ok = np.asarray(res.get("ok"), dtype=bool).reshape(-1)
    if pts.ndim != 3 or pts.shape[0] != frames or sv.shape != pts.shape[:2] or frames < 2:
        return None
    scale = float(res.get("scale", 1.0)) or 1.0
    _w, slots, _ws, _a, _b = paths._inputs_of(item)
    wheels = paths._wheels(item)
    first, counts = res.get("first"), res.get("counts")
    rel = np.asarray(rel, dtype=float)
    centres, axes, refs, at = [], [], [], []
    for c in contacts:
        got = _places(scene, item, c, rel, slots, memo, with_frame=True, places=places)
        if got is None:
            return None
        centres.append(got[0])
        axes.append(got[1])
        refs.append(got[2])
        k = next((n for n, w in enumerate(wheels) if w == c), None) if c.kind != "ROLLER" else None
        if k is not None and first is not None and counts is not None and k < len(first) and int(counts[k]) > 0:
            at.append(int(first[k]) + int(counts[k]) // 2)
        else:
            at.append(None)
    ships = [_ship(item, c.carrier, places, memo) for c in contacts]
    near, far = end_moves(pts, ok, centres, ships=ships, noise=SHIP_NOISE / scale)
    # only an end a part holds drags the cable: a spool's leave point moves as it pays out and a sea end's touch-down
    # moves as the cable is laid – neither pulls the cable over the wheels beyond its payout
    a_on, b_on = item.a_kind in ("FIXED", "WHEEL"), item.b_kind in ("FIXED", "WHEEL")
    near &= a_on
    far &= b_on
    dragged = near | far                        # only a wheel the cable is dragged over: a wheel that moves under
    if not dragged.any():                       # a cable whose ends stand keeps its coupling (tasks 0125, 0172)
        return None
    pay = np.asarray(pay, dtype=float)
    held = np.zeros((frames, len(contacts)), dtype=bool)
    back = np.zeros(len(contacts), dtype=bool)
    if item.keep_tight and float(np.ptp(pay)) > 0.0:
        # its winch pays out what the dragged near end takes (task 0845a: read from the load, the winch at its far end):
        # its wheels keep turning the way they do in the view, the payout less what the winch did not have to give –
        # a sheave that travels along with the load has no wire running over it (task 0835d: it turned twice as far)
        back = near & ~far
        from_b = back
    else:
        near_s, far_s = end_steps(pts, ok, centres, ships=ships, noise=SHIP_NOISE / scale)
        length = np.where(ok, sv[:, -1], 0.0) * scale
        longer = np.where(ok[1:] & ok[:-1], np.diff(length), 0.0)
        size = float(np.abs(pts[ok]).max()) * scale if ok.any() else 1.0
        for r in range(len(contacts)):
            if dragged[r]:
                held[1:, r] = held_far(near_s[:, r] & a_on, far_s[:, r] & b_on, longer, np.diff(pay),
                                       a_free=a_on and bool(item.a_free_end), b_free=b_on and bool(item.b_free_end),
                                       b_holds=b_on,
                                       least=max(1e-6 * max(1.0, size), SHIP_NOISE if ships[r] is not None else 0.0))
        from_b = held
    wrap = res.get("wrap")
    on = np.ones((frames, len(contacts)), dtype=bool)
    if wrap is not None:
        wrap = np.asarray(wrap, dtype=float)
        for r, c in enumerate(contacts):
            k = next((n for n, w in enumerate(wheels) if w == c), None) if c.kind != "ROLLER" else None
            if k is not None and wrap.ndim == 2 and wrap.shape[0] == frames and k < wrap.shape[1]:
                on[:, r] = wrap[:, k] > 1e-6
    ds, turn = slides(pts, sv, ok, centres, axes, refs, at, from_b, on)
    ds[:, back] *= -1.0
    turn[:, back] *= -1.0
    ds[:, ~dragged] = 0.0
    turn[:, ~dragged] = 0.0
    return ds * scale, turn, held


def _seen(points, ok, centres, tol: float, ships, noise: float):
    """Per wheel (the cable's two ends (F, 2, 3), the wheel's centre (F, 3), how little is standing still) – as the cable
    part sees them, or in the ship's own frame the wheel rides on (task 0845a)."""
    pts = np.asarray(points, dtype=float)
    lim = tol * max(1.0, float(np.abs(pts[ok]).max()))
    ends = np.stack([pts[:, 0], pts[:, -1]], axis=1)
    for r, c in enumerate(centres):
        e, cc, least = ends, np.broadcast_to(np.asarray(c, dtype=float), (pts.shape[0], 3)), lim
        ship = ships[r] if ships is not None else None
        if ship is not None:
            back = np.linalg.inv(np.broadcast_to(np.asarray(ship, dtype=float), (pts.shape[0], 4, 4)))
            e = np.einsum("fij,fkj->fki", back[:, :3, :3], e) + back[:, None, :3, 3]
            cc = np.einsum("fij,fj->fi", back[:, :3, :3], cc) + back[:, :3, 3]
            least = max(lim, float(noise))
        yield e, cc, least


def _drawn_at(points, ok) -> np.ndarray:
    n = np.asarray(points).shape[0]
    okv = np.asarray(ok, dtype=bool).reshape(-1)
    return okv if okv.shape[0] == n else np.ones(n, dtype=bool)


def end_steps(points, ok, centres, tol: float = 1e-6, ships=None, noise: float = 0.0) -> tuple:
    """((F − 1, R) bool, (F − 1, R) bool): ``end_moves`` per step from one frame to the next (task 0835d)."""
    okv = _drawn_at(points, ok)
    F, R = len(okv), len(centres)
    out = np.zeros((2, max(F - 1, 0), R), dtype=bool)
    if F < 2 or not okv.any():
        return out[0], out[1]
    both = okv[1:] & okv[:-1]
    for r, (e, cc, least) in enumerate(_seen(points, okv, centres, tol, ships, noise)):
        for k in (0, 1):
            moves = np.abs(np.diff(e[:, k], axis=0)).max(axis=1) > least
            out[k, :, r] = both & moves & (np.abs(np.diff(e[:, k] - cc, axis=0)).max(axis=1) > least)
    return out[0], out[1]


def end_moves(points, ok, centres, tol: float = 1e-6, ships=None, noise: float = 0.0) -> tuple:
    """((R,) bool, (R,) bool): does the cable's near end (its first point), and its far end, move over the Build – as
    the cable part sees it – and not along with each wheel? (a part carries that end: the cable is dragged over the
    wheel; a wheel that moves while the ends stand, or rides along with the moving end, is not dragged over).
    ``ships`` (task 0845a): per wheel None, or (F, 4, 4) the ship it rides on as the cable part sees it: the ends are
    then judged in the ship's own frame, less than ``noise`` (the 32-bit places read) is standing still."""
    okv = _drawn_at(points, ok)
    near = np.zeros(len(centres), dtype=bool)
    far = np.zeros(len(centres), dtype=bool)
    if not okv.any():
        return near, far
    for r, (e, cc, least) in enumerate(_seen(points, okv, centres, tol, ships, noise)):
        e, cc = e[okv], cc[okv]                 # (an end that moves, and not with the wheel)
        near[r], far[r] = (float(np.ptp(e[:, k], axis=0).max()) > least
                           and float(np.ptp(e[:, k] - cc, axis=0).max()) > least for k in (0, 1))
    return near, far


def anchors(points, ok, centres, tol: float = 1e-6) -> np.ndarray:
    """(R,) bool: for a cable whose own speed stands (nothing paid out: it lies still where a moving part holds it),
    is its material held at its far end (True) or its near end for each wheel? The end that moves against the wheel
    over the Build holds it – the cable lies still on what carries it and slides over the wheel; neither or both:
    the near end (the app's rule for a cable paid out)."""
    near, far = end_moves(points, ok, centres, tol)
    return far & ~near


# ---------------------------------------------------------------------------
# the leader's values
# ---------------------------------------------------------------------------

def _values_of(top, first: int, frames: int):
    """(frames,) the top joint's value at each frame (from its keys), or None when it has no keys (it stands)."""
    paths = _paths()
    J = _joints()
    if top.motion is None:
        return None
    fc = next((f for f in paths._fcurves(top.motion) if f.data_path == J.COUPLING_PATH and f.array_index == 0), None)
    if fc is None or fc.mute or not len(fc.keyframe_points):
        return None
    return np.array([fc.evaluate(first + f) for f in range(frames)], dtype=float)


def held_values(coupled, touched) -> np.ndarray:
    """(F,) the roller's value: it turns as its coupling says between two frames only while touched at the later
    one; it starts where its coupling puts it at the first frame."""
    coupled = np.asarray(coupled, dtype=float)
    step = np.diff(coupled) * np.asarray(touched, dtype=bool)[1:]
    return coupled[0] + np.concatenate([[0.0], np.cumsum(step)])


def _keys(values, first: int) -> list:
    """One key per frame, the middle of a run that stands still left out (one key when it never moves)."""
    v = np.asarray(values, dtype=float)
    if not len(v) or float(np.ptp(v)) == 0.0:
        return [(first, float(v[0]) if len(v) else 0.0, "LINEAR", "AUTO")]
    keep = np.ones(len(v), dtype=bool)
    keep[1:-1] = ~((v[1:-1] == v[:-2]) & (v[1:-1] == v[2:]))
    return [(first + int(f), float(v[f]), "LINEAR", "AUTO") for f in np.flatnonzero(keep)]


# ---------------------------------------------------------------------------
# Build and Clear keys
# ---------------------------------------------------------------------------

def _put_aside(scene, j, cables: list) -> None:
    J = _joints()
    was = {"follows": j.follows, "ratio": float(j.couple_ratio), "offset": float(J.offset(j)), "rule": RULE}
    j.motion[WAS] = json.dumps(was)
    j.motion[STILL] = ", ".join(cables)
    # not set_follows(j, ''): that takes the built animation off, and its limits would clamp the keys (a follower's
    # value range is wide, a joint's own is ±10 turns); the coupling driver goes, the keys move it
    J._set_raw(j, follows="")
    J.write_coupling(scene, j)


def _write_keys(j, values, first: int) -> None:
    from . import animation
    J = _joints()
    cb = animation._channelbag(j.motion, "OBJECT")
    animation._write(cb, J.COUPLING_PATH, 0, _keys(values, first))
    j.motion.update_tag()


def after_bake(scene, first: int, frames: int, drawn: dict, places=None) -> list[str]:
    """Build: every roller or sheave whose joint turns with a cable and which no drawn cable touches at some frame gets
    one key per frame (standing still where it is not touched), its coupling put aside until 'Clear keys'. ``places``:
    the places the pass through the frames read (``objects`` among them). Returns warnings."""
    after_clear(scene)                          # (a coupling still aside from an earlier Build first)
    if frames < 1 or not drawn:
        return []
    J = _joints()
    by_joint = _rollers_by_joint(scene)
    if not by_joint:
        return []
    memo: dict = {}
    leaders: dict = {}
    # 1. the joints that turn with a cable, every cable that lists them drawn in this Build
    todo = []
    for name, uses in by_joint.items():
        j = J.find(scene, name)
        if j is None or j.motion is None or not j.follows or j.couple_table:
            continue
        top = J.driver_of(scene, j)
        if top is None or top.name == j.name:
            continue
        if any(it.name not in drawn for it, _c in uses):
            continue                            # a cable over it is not drawn (off, broken): leave it alone
        if not any(_top_name(scene, it.joint) == top.name for it, _c in uses):
            continue                            # it turns by something else than its cables
        todo.append((name, j, top, uses))
    if not todo:
        return []
    # 2. which of them each cable touches, per frame (one pass per cable over all its rollers)
    per_cable: dict = {}
    for name, _j, _top, uses in todo:
        for it, c in uses:
            per_cable.setdefault(it.name, (it, []))[1].append((name, c))
    touched: dict = {}                          # joint name -> (frames,) bool, or None: cannot tell
    for cname, (it, rows) in per_cable.items():
        try:
            got = _touched_by(scene, it, drawn[cname], [c for _n, c in rows], frames, memo, places)
        except Exception as exc:                # a Build never fails over a roller
            print("Fresing Render: rollers of cable", cname, ":", exc)
            got = None
        for k, (name, _c) in enumerate(rows):
            if got is None:
                touched[name] = None
            elif name not in touched:
                touched[name] = got[:, k].copy()
            elif touched[name] is not None:
                touched[name] |= got[:, k]
    # 2b. how far each cable slides over its wheels beyond its payout (task 0768: a carried cable, a moving wheel)
    slid: dict = {}                             # joint name -> (cable, (frames,) m, (frames,) rad, (frames,) bool)
    for cname, (it, rows) in per_cable.items():
        mine = [(n, c) for n, c in rows if n not in slid and _top_name(scene, it.joint) is not None
                and _top_name(scene, it.joint) == _top_name(scene, n)]
        if not mine:
            continue
        cj = J.find(scene, it.joint) if it.joint else None
        ctop = J.driver_of(scene, cj) if cj is not None else None
        if ctop is not None and ctop.name not in leaders:
            leaders[ctop.name] = _values_of(ctop, first, frames)
        lead = leaders.get(ctop.name) if ctop is not None else None
        try:
            got = _slides_of(scene, it, drawn[cname], [c for _n, c in mine], frames, memo,
                             _payout(scene, it, lead, frames), places)
        except Exception as exc:                # a Build never fails over a roller
            print("Fresing Render: rollers of cable", cname, ":", exc)
            got = None
        if got is None:
            continue
        for k, (name, _c) in enumerate(mine):
            slid[name] = (it, got[0][:, k].copy(), got[1][:, k].copy(), got[2][:, k].copy())
    # 3. keys for those left at some frame, or that the cable slides over beyond its payout
    paths = _paths()
    for name, j, top, uses in todo:
        t = touched.get(name)
        if t is None:
            continue
        if top.name not in leaders:
            leaders[top.name] = _values_of(top, first, frames)
        lead = leaders[top.name]
        top_, fmap = J.chain_map(scene, j)
        if top_ is None:
            continue
        if lead is None:                        # its leader stands: the coupling alone turns nothing
            lead = np.full(frames, float(top.motion.get(J.VALUE, 0.0)) if top.motion is not None else 0.0)
        coupled = np.asarray(fmap(lead), dtype=float).reshape(-1)
        extra, held = np.zeros(frames), np.zeros(frames, dtype=bool)
        carried = any(paths.carried(scene, it) for it, _c in uses if _top_name(scene, it.joint) == top.name)
        if carried:                             # its own speed pays nothing out: only the slide turns it
            coupled = np.full(frames, coupled[0])
        got = slid.get(name)
        if got is not None:
            it, ds, turn, far_held = got
            k_roll = roll_rate(scene, j, it)
            if k_roll:
                held = far_held
                extra = -k_roll * ds + math.copysign(1.0, k_roll) * turn
        if not np.all(np.isfinite(extra)):
            extra, held = np.zeros(frames), np.zeros(frames, dtype=bool)
        tt = np.asarray(t, dtype=bool)
        if len(extra) > 1:                      # (a step from a frame it was lifted off at: no slide)
            extra = np.concatenate([[0.0], np.cumsum(np.diff(extra) * (tt[1:] & tt[:-1]))])
        paid = held_values(coupled, tt & ~held)         # (task 0835d: dragged by its far end, the payout turns nothing)
        slides_much = float(np.ptp(extra + paid - held_values(coupled, tt))) > SLIDE_EPS
        if bool(t.all()) and not slides_much and not carried:
            continue                            # touched all along, turning as its coupling says: keep it
        values = paid + extra if slides_much else held_values(coupled, tt)
        if float(np.ptp(values)) == 0.0 and float(np.ptp(coupled)) == 0.0 and not carried:
            continue                            # it never turns, nor would its coupling turn it
        _put_aside(scene, j, sorted({it.name for it, _c in uses}))
        _write_keys(j, values, first)
    return []


def built_wrong(scene) -> bool:
    """Was the built animation made before task 0845a with wheels it got wrong: a drawn cable beside a ship that moves,
    or a wire a winch keeps tight that is read from the end that moves (its wheels stood)?"""
    from . import flex, vessel_motion
    J = _joints()
    if not scene.fresing.anim_baked:
        return False
    for name, uses in _rollers_by_joint(scene).items():
        j = J.find(scene, name)
        mo = j.motion if j is not None else None
        if mo is None or STILL not in mo:
            continue
        try:
            if json.loads(mo.get(WAS) or "{}").get("rule"):
                continue
        except (TypeError, ValueError, AttributeError):
            pass
        for it, c in uses:
            if not it.enabled or not flex._alive(scene, it.part) or not flex._alive(scene, c.carrier):
                continue
            on, names = vessel_motion.ride(c.carrier)
            if on is not None and names != vessel_motion.ride(it.part)[1]:
                return True
            fc = next((k for k in _paths()._fcurves(mo) if k.data_path == J.COUPLING_PATH), None)
            if it.keep_tight and it.a_kind in ("FIXED", "WHEEL") and fc is not None and len(fc.keyframe_points) < 2:
                return True
    return False


def say_old_build(scene) -> bool:
    """A project just opened: says once that such an animation should be built again (the panel then reads "Built ·
    changed – Build & play" until it is)."""
    from . import animation, compat
    if animation.is_stale(scene) or compat.blocked() or not built_wrong(scene):
        return False
    scene[animation.STALE] = True
    scene.fresing.last_message = OLD_BUILD
    print("Fresing Render:", OLD_BUILD)
    return True


def roll_rate(scene, j, item) -> float:
    """The roller's value (rad) per metre of the cable paid out, as its coupling says (task 0768); 0 when its chain
    and the cable's speed joint do not share a top or the cable's speed moves nothing."""
    J = _joints()
    cj = J.find(scene, item.joint) if item.joint else None
    if cj is None:
        return 0.0
    top_r, k_r, _c = J.chain_affine(scene, j)
    top_c, k_c, _c = J.chain_affine(scene, cj)
    if top_r is None or top_c is None or top_r.name != top_c.name or not k_c:
        return 0.0
    sign = -1.0 if item.reverse else 1.0
    return float(k_r) / (sign * float(k_c))


def after_clear(scene) -> None:
    """'Clear keys': every coupling put aside at Build is back (the keys went with the others)."""
    J = _joints()
    from . import animation
    defer = bool(animation._NOTED and animation._NOTED[-1].get("defer_rollers"))
    back = False
    for j in list(scene.fresing.joints):
        mo = j.motion
        if mo is None or (WAS not in mo and STILL not in mo):
            continue
        raw = mo.get(WAS)
        for key in (WAS, STILL):
            if key in mo:
                del mo[key]
        try:
            was = json.loads(raw) if raw else None
        except (TypeError, ValueError):
            was = None
        if not was or not was.get("follows") or j.follows:
            continue
        name = str(was["follows"])
        reason = J.follow_check(scene, j, name)
        if reason:
            print("Fresing Render: roller coupling not restored:", reason)
            continue
        off = {"couple_offset_angle" if j.kind == "ROTATE" else "couple_offset_dist": float(was.get("offset", 0.0))}
        J._set_raw(j, couple_ratio=float(was.get("ratio", 1.0)), **off)
        before = J.get_value(j) if defer else None
        J._set_raw(j, follows=name)
        J.write_coupling(scene, j)
        J.apply_limits(j, J._model_size(scene))
        # A changed ratio or offset can move the roller even with its leader
        # at rest. A separate Clear always restores the live pose immediately.
        if not defer or before != J.get_value(j):
            back = True
    if back:
        J._update(scene)
