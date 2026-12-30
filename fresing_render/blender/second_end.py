"""The second end of the ONE cable that starts on a carousel or drum (task 0532g, study 0532 note n3).

Three states, told by the metres paid out alone (no frame: posing, Build and a re-timed animation agree):
* **on the spool** – as always;
* **off** – more is paid out than ``FRCable.a_off_at``: the cable's end runs along the route (``core.second_end.trim``);
  the spool and what follows its layers stand still from there on (``spool.py`` asks ``spool_pay``);
* **held** – more is paid out than a contact's ``holds_at``: the end is fastened on that wheel (the quadrant), at
  ``holds_point`` in its carrier's coordinates; the wheels before it are gone from the cable, its length stays what it
  was (sea_mark + a_off_at) whatever the pay-out does. Only letting go of it is a frame (task 0082's let go, of the end
  and its wheel together).

**The vessel goes on while the held end goes down** (owner's answer 3, ``FRCable.lower_ahead``): the cable's pull at the
seabed stays what it was when the end was held – ``carry`` works out how much further aft the seabed lies at each
moment; that is the ``delta_location`` of the seabed's empty (one key a frame at Build, set live in a pose), so
everything on the seabed goes along. From the let go on it stays as it was."""

from __future__ import annotations

import json
import math

import numpy as np

from ..core import catenary as C
from ..core import second_end as E

EPS = 0.001                 # m of pay-out: a joint's 32-bit value still counts as there
AHEAD = "fr_second_ahead"   # on a cable item: JSON [frame, m] – how far the vessel had gone on when the end was let go
EARLY = "fr_second_early"   # on a cable item: its let go comes before anything holds the end (Build found out): ignored


def _paths():
    from . import paths
    return paths


def off_at(item):
    v = float(getattr(item, "a_off_at", -1.0))
    return v if v >= 0.0 and item.a_kind == "SPOOL" else math.inf


def spool_pay(item, p):
    """The metres that came off the spool when ``p`` are paid out."""
    return np.minimum(p, off_at(item))


def holder(item):
    """(index among the wheels, contact) that holds the second end, or (-1, None)."""
    if math.isinf(off_at(item)):
        return -1, None
    for k, c in enumerate(_paths()._wheels(item)):
        if c.holds_at >= 0.0:
            return k, c
    return -1, None


def held_from(item) -> float:
    c = holder(item)[1]
    return float(c.holds_at) if c is not None else math.inf


def sags(item) -> bool:
    """The piece of cable before its last wheel is drawn hanging: a wheel it reaches later (the quadrant) on a cable
    whose second end comes off its spool."""
    wheels = _paths()._wheels(item)
    return len(wheels) > 1 and not math.isinf(off_at(item)) and _paths().reaches_later(wheels[-1])


def let_go_frame(item) -> int:
    """The frame the held end is let go at (-1: never, or the let go does not count: ``EARLY``)."""
    return -1 if item.get(EARLY) else int(item.a_let_go_frame)


def held_mask(scene, item, pay, first, let_go: bool = True):
    """(F,) bool: the end is held at each moment – or was, and has been let go since (whatever is paid out then).
    ``first``: the frame of moment 0, None for the pose shown."""
    m = np.asarray(pay, float) >= held_from(item) - EPS
    f0 = let_go_frame(item) if let_go and holder(item)[1] is not None else -1
    if f0 < 0:
        return m
    kept = _paths()._stored_let_go(item).get("a")
    kept = bool(kept) and int(kept[0]) == f0
    if first is None:
        if int(scene.frame_current) >= f0 and kept:
            m[:] = True
        return m
    k = f0 - int(first)
    if k < len(m) and (m[max(k, 0)] or (k < 0 and kept)):
        m[max(k, 0):] = True
    return m


def _runs(mask):
    idx = np.flatnonzero(mask)
    return [r for r in np.split(idx, np.flatnonzero(np.diff(idx) > 1) + 1) if len(r)]


def solve(scene, item, rel, slots, parts, first) -> dict:
    """``paths_sea.solve`` for a cable whose end comes off its spool."""
    from . import paths_sea as ps
    paths = _paths()
    pay = ps._pay_of(scene, item, rel, ps._roles(slots))
    q, _c = holder(item)
    F, W = len(pay), len(parts[3])
    held = held_mask(scene, item, pay, first)
    scale = float(parts[7])
    above = _above(rel, slots, parts)
    if not held.any():
        res = _trimmed(ps.solve(scene, item, rel, slots, *parts, first=first), E.tail_of(pay, off_at(item)) / scale)
        res["above"], res["aside"] = above, _aside(parts)
        return res
    out = None
    pieces = []                                 # (moments, wheels gone, result, held)
    if not held.all():
        idx = np.flatnonzero(~held)
        r = ps.solve(scene, item, rel[idx], slots, *_take(parts, idx, 0), first=None if first is None else first + int(idx[0]))
        pieces.append((idx, 0, _trimmed(r, E.tail_of(pay[idx], off_at(item)) / scale), False))
    for idx in _runs(held):
        r = ps.solve(scene, item, rel[idx], slots, *_take(parts, idx, q),
                     first=None if first is None else first + int(idx[0]), gone=q, held=True)
        r["s"] = r["s"] + ((pay[idx] - off_at(item)) / scale)[:, None]      # (the look's stripes stay on the cable)
        pieces.append((idx, q, r, True))
    # one layout of points for all moments: the wheels' arcs at the same places
    lead_of = {id(r): 0 for _i, _q, r, _h in pieces}
    base = next((r for _i, _q, r, h in pieces if not h), None)
    n = max(r["s"].shape[1] for _i, _q, r, _h in pieces)
    if base is not None:
        fq = int(base["first"][q])
        for _i, _q, r, h in pieces:
            if h:
                lead_of[id(r)] = fq - int(r["first"][0])
                n = max(n, r["s"].shape[1] + lead_of[id(r)])
    elif first is None:
        had = paths._layout_of(paths._shapes(scene, item))[1]
        extra = max(0, int(had) - n)
        for _i, _q, r, _h in pieces:
            lead_of[id(r)] = extra
        n += extra
    out = {"points": np.zeros((F, n, 3)), "s": np.zeros((F, n)), "ok": np.zeros(F, bool), "length": np.zeros(F),
           "wrap": np.zeros((F, W)), "lifted": np.zeros((F, W), bool), "released": np.ones((F, W), bool),
           "bad": np.full(F, -1), "held": np.zeros((F, W), bool), "problems": {}, "tail": np.zeros(F), "sea": {}, "loose": np.zeros(F, bool), "above": above & ~held,
           "held_end": held, "aside": _aside(parts) & ~held}
    for idx, q0, r, _h in pieces:
        p, s = E.pad(r["points"], r["s"], n, lead_of[id(r)])
        out["points"][idx], out["s"][idx] = p, s
        out["ok"][idx], out["length"][idx] = r["ok"], s[:, -1] - s[:, 0]
        for key in ("wrap", "lifted", "released"):
            out[key][np.ix_(idx, np.arange(q0, W))] = r[key]
        out["bad"][idx] = np.where(np.asarray(r["bad"]) >= 0, np.asarray(r["bad"]) + q0, r["bad"])
        for f, t in r["problems"].items():
            out["problems"][int(idx[f])] = t
        out["tail"][idx] = s[:, 0]
        if "loose" in r:
            out["loose"][idx] = r["loose"]
        for key, v in r["sea"].items():
            v = np.asarray(v)
            out["sea"].setdefault(key, np.zeros((F,) + v.shape[1:], v.dtype))[idx] = v + (q0 if key == "hang" else 0)
    b = base if base is not None else pieces[0][2]
    if base is not None:
        out["first"], out["counts"] = b["first"], b["counts"]
    else:
        ld = lead_of[id(b)]
        out.update(first=np.concatenate([np.zeros(q, int), np.asarray(b["first"]) + ld]),
                   counts=np.concatenate([np.ones(q, int), np.asarray(b["counts"])]))
    out["sea_notes"] = ps._notes(item, out["sea"], out["ok"])
    ps._STATE["sea"][paths._k(scene, item)] = {k: np.array(v) for k, v in out["sea"].items()}
    if "grip_kink" in b:
        out.update(grip_kink=np.zeros((F,) + np.asarray(b["grip_kink"]).shape[1:]))
        for idx, _q, r, h in pieces:
            if not h:
                out["grip_kink"][idx] = r["grip_kink"]
    return out


def _take(parts, idx, q):
    starts, centres, axes, radii, sides, on0, wraps0, scale = parts
    if q == 0:
        return starts[idx], centres[idx], axes[idx], radii, sides, on0, wraps0, scale
    return starts[idx], centres[idx][:, q:], axes[idx][:, q:], radii[q:], sides[q:], True, None, scale


def _above(rel, slots, parts):
    """(F,) bool: the last wheel stands higher than the one before it (and is not set aside): the cable cannot come down
    to it."""
    from . import paths_sea as ps
    _s, centres, _a, radii, _d, _o, _w, _c = parts
    if len(radii) < 2:
        return np.zeros(len(rel), bool)
    inv = np.linalg.inv(rel[:, ps._roles(slots)["sea_bed"]])
    m = float(_c)
    z = [ps._apply(inv, centres[:, k])[:, 2] + float(radii[k]) * m for k in (-2, -1)]
    return (z[1] > z[0]) & ~_aside(parts)


def _aside(parts):
    """(F,) bool: the last wheel stands beside the line (``set_aside`` put it into the one before it)."""
    centres = parts[1]
    if centres.shape[1] < 2:
        return np.zeros(len(centres), bool)
    return np.linalg.norm(centres[:, -1] - centres[:, -2], axis=1) <= 1e-9


def _trimmed(res, tail) -> dict:
    tail = np.minimum(np.asarray(tail, float), np.maximum(np.asarray(res["s"])[:, -1] * 0.999, 0.0))
    if (np.asarray(tail) > 0.0).any():
        res.update(s_whole=np.array(res["s"]))          # (as if the end were still on the spool)
        gone = E.passed(res["first"], res["counts"], res["s"], tail) & (np.asarray(tail) > 0.0)[:, None]
        res["loose"] = (gone | np.asarray(res["released"], bool)).all(axis=1) & np.asarray(res["ok"], bool)
        res["points"], res["s"] = E.trim(res["points"], res["s"], tail)
        res.update(released=np.asarray(res["released"], bool) | gone, lifted=np.asarray(res["lifted"], bool) & ~gone,
                   wrap=np.where(gone, 0.0, res["wrap"]))
        res["length"] = res["s"][:, -1] - res["s"][:, 0]
    res.update(tail=np.broadcast_to(np.asarray(tail, float), res["ok"].shape).copy())
    return res


BESIDE = 3.0                        # x the cable's diameter: a wheel reached later whose groove lies this far beside the
#                                     wheel before it is not on the cable (a quadrant standing beside the line)


def set_aside(item, wheels, centres, axes, radii, sides, scale, held=None) -> None:
    """A last wheel "only when the cable reaches it" that stands beside the line is put where the cable passes it
    untouched: inside the circle of the wheel before it (changed in place). Never while it holds the cable's end
    (``held``, (F,) bool): with vessel motion on, the vessel sways away from a quadrant let go at the seabed."""
    k = len(wheels) - 1
    if k < 1 or not _paths().reaches_later(wheels[k]):
        return
    side = np.abs(((centres[:, k] - centres[:, k - 1]) * axes[:, k - 1]).sum(axis=1)) * scale
    away = side > BESIDE * float(item.diameter)
    if held is not None:
        away &= ~held
    if away.any():
        # (straight behind the wheel before it, away from the cable: its circle lies inside that one's)
        centres[away, k] = centres[away, k - 1]
        axes[away, k] = axes[away, k - 1] * (1.0 if sides[k] == sides[k - 1] else -1.0)


def starts(item, w_slots, rel, slots, scene, given, point, first=None, let_go: bool = True):
    """The start of each moment: from a held moment on, the place on the wheel that holds the end."""
    q, c = holder(item)
    if c is None:
        return given
    from . import paths_sea as ps
    held = held_mask(scene, item, ps._pay_of(scene, item, rel, ps._roles(slots)), first, let_go)
    if not held.any():
        return given
    return np.where(held[:, None], point(w_slots[q], c.holds_point), given)


# ---------------------------------------------------------------------------------------------------------------------
# the vessel goes on while the held end goes down
# ---------------------------------------------------------------------------------------------------------------------

ROUNDS = 6                          # rounds for the vessel's distance (it stops when it changes less than …)
TOL = 0.0002                        # m
PULL_LEAST = 0.02                   # m: the smallest catenary parameter asked for (the end right at the seabed)


def _decides(scene, item) -> bool:
    """The seabed moves with this cable's pay-out (``paths_sea.decider``)."""
    from . import paths_sea as ps
    first = ps.decider(scene)
    return first is not None and first.name == item.name and not ps.moves_by_time(scene, first)


def carries(scene, item) -> bool:
    """The app works out how far the vessel goes on while this cable's held end goes down."""
    return bool(item.enabled) and item.b_kind == "SEA" and bool(item.lower_ahead) and holder(item)[1] is not None \
        and _decides(scene, item)


def idle_tick(scene, item) -> str:
    """Why "Vessel goes on by itself" does nothing for this cable ('' = it works)."""
    from . import paths_sea as ps
    if item.b_kind != "SEA" or not ps.moves_by_time(scene, ps.decider(scene) or item):
        return ""
    return "Weather & time"


def carrier(scene):
    """The scene's cable whose seabed is carried, or None."""
    return next((it for it in scene.fresing.cables if carries(scene, it)), None)


def _aft(item):
    from . import paths_sea as ps
    return ps._flat(item.sea_dir)


def _curves(ob) -> list:
    return [c for c in _paths()._fcurves(ob) if c.data_path == "delta_location"] if ob is not None else []


def shift_read(scene, item, first, F: int):
    """(F,) m: how far the seabed is carried at each frame – as its keys (else its place now) say."""
    from . import paths_sea as ps
    ob = ps.bed(scene)
    if ob is None:
        return np.zeros(F)
    now = np.tile(np.array(ob.delta_location, float), (F, 1))
    if first is not None:
        for c in _curves(ob):
            now[:, c.array_index] = [c.evaluate(float(first + f)) for f in range(F)]
    return now @ _aft(item)


def _shift_shown(scene, item) -> float:
    """m: how far the seabed is carried as last worked out by Blender (what ``matrix_world`` holds)."""
    from . import paths_sea as ps
    ob = ps.bed(scene)
    if ob is None:
        return 0.0
    return float((np.array(ob.matrix_world.translation, float) - np.array(ob.location, float)) @ _aft(item))


def moved(rel, slots, item, metres):
    """``rel`` with the seabed ``metres`` (F,) further aft."""
    from . import paths_sea as ps
    kb = ps._roles(slots)["sea_bed"]
    out = np.array(rel)
    out[:, kb, :3, 3] += np.einsum("fij,j->fi", rel[:, kb, :3, :3], _aft(item)) * np.asarray(metres, float)[:, None]
    return out


def _on_a_still_sea(scene, item, rel, slots, pay):
    """``rel`` with the seabed (not carried) where a vessel without its sea motion has it: the vessel's way on is worked
    out for that – it does not surge to and fro with every wave."""
    from . import paths_sea as ps
    from . import vessel_motion
    if not vessel_motion.effective(scene):
        return rel
    rest = np.linalg.inv(np.array(vessel_motion.moved(item.part), float)) @ np.array(item.part.matrix_world, float)
    ob = ps.bed(scene)
    out = np.array(rel)
    B = np.tile(np.eye(4), (len(rel), 1, 1))
    B[:, :3, 3] = np.asarray(pay, float)[:, None] * _aft(item)
    B[:, 2, 3] = float(ob.location.z)
    out[:, ps._roles(slots)["sea_bed"]] = np.linalg.inv(rest) @ B
    return out


def _held_arrive(scene, item, rel, slots):
    """``paths_sea._Arrive`` of the end held on its wheel at every moment of ``rel``."""
    from . import paths_sea as ps
    paths = _paths()
    q, c = holder(item)
    wheels_, _slots, w_slots, _a, _b = paths._inputs_of(item)
    _st, centres, axes, radii, sides, _on, _w, scale = paths._solve_parts(scene, item, rel, slots, let_go=False)
    at = np.einsum("fij,j->fi", rel[:, w_slots[q], :3, :3], np.asarray(c.holds_point, float)) + rel[:, w_slots[q], :3, 3]
    return ps._Arrive(scene, item, rel, slots, at, centres[:, q:], axes[:, q:], radii[q:], sides[q:], True, None, scale,
                      gone=q, held=True)


def _pull_most(item, a, bottom: float):
    """(F,): the largest catenary parameter with which the cable still lies on its wheel where its end is held: beyond
    it the cable would leave the wheel before its end."""
    k = np.asarray(a.axis, float) * float(a.side)
    t = np.cross(k, a.arrive - a.centre)
    t = t / np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-12)
    cos = np.hypot(t[:, 0], t[:, 1])
    h = np.maximum(a.arrive[:, 2] - bottom, 0.0)
    down = (t[:, 2] < 0.0) & (t @ _aft(item) > 0.0) & (cos < 1.0 - 1e-9)
    return np.where(down, h * cos / np.maximum(1.0 - cos, 1e-12), np.inf)


def _goes_on(scene, item, rel, slots, first, pulls):
    """(y (F,), a (F,)): how far the vessel goes on at each (held) moment of ``rel`` (its seabed not carried) for the
    catenary parameter ``pulls`` (F,; NaN at moment 0 of a run: the one the cable has there), and that parameter."""
    from . import paths_sea as ps
    F = len(rel)
    a = _held_arrive(scene, item, rel, slots)
    u = _aft(item)
    bottom = ps.bottom_z(scene, item)
    arrive, centre = a.arrive.copy(), a.centre.copy()
    y = np.zeros(F)
    idx = np.arange(F)
    G = E.slack
    for n in range(ROUNDS):
        a.arrive, a.centre = arrive - y[:, None] * u, centre - y[:, None] * u
        hr = ps._hang_of(scene, item, a, idx, 0, None, F, first)
        if n == 0:
            pulls = np.array(pulls, float)
            own = np.isnan(pulls)
            if own.any():                           # (the pull it is held with: it stays, over that run of moments)
                at = np.maximum.accumulate(np.where(own & ~np.r_[False, own[:-1]], idx, 0))
                pulls = np.where(own, hr["a"][at], pulls)
            most = _pull_most(item, a, bottom)
            want = np.maximum(np.minimum(pulls, most), PULL_LEAST)
        h = np.maximum(np.asarray(hr["h"], float), 1e-6)
        is_ = np.where((hr["kind"] == C.NORMAL) & (n > 0), G(hr["a"], h),
                       (np.asarray(item.sea_start, float) - hr["T"]) @ u - (hr["L"] - 0.0))
        d = G(want, h) - is_
        d = np.where(np.isfinite(d), d, 0.0)
        y = y + d
        if n > 0 and float(np.abs(d).max(initial=0.0)) < TOL:
            break
    return y, pulls


def carry(scene, item, rel, slots, first, had):
    """(rel, y): the slots with the seabed carried as far as the vessel goes on (y (F,) m; None: this cable's seabed is not
    carried) at each moment. ``had`` (F,): how far it is carried in ``rel`` already."""
    from . import paths_sea as ps
    if not carries(scene, item):
        return rel, None
    F = len(rel)
    had = np.asarray(had, float)
    base = moved(rel, slots, item, -had) if np.abs(had).max(initial=0.0) > 0.0 else rel
    pay = ps._pay_of(scene, item, rel, ps._roles(slots))
    now = pay >= held_from(item) - EPS
    f0 = let_go_frame(item)
    frames = np.full(F, int(scene.frame_current)) if first is None else int(first) + np.arange(F)
    y = np.zeros(F)
    gone = held_mask(scene, item, pay, first) & (frames >= f0) if f0 >= 0 else np.zeros(F, bool)
    solve_ = now & (~gone | (frames == f0)) if first is not None else now & ~gone
    sel = np.flatnonzero(solve_)
    if len(sel):
        pulls = np.full(len(sel), float(holder(item)[1].holds_pull))
        pulls[pulls <= 0.0] = np.nan
        for run in _runs(solve_):
            if run[0] > 0:                          # (the hold is in this animation: what it pulls there)
                pulls[np.searchsorted(sel, run)] = np.nan
        sub = _on_a_still_sea(scene, item, base[sel], slots, pay[sel])
        got = [_goes_on(scene, item, sub[r], slots, None if first is None else int(first) + int(sel[r[0]]), pulls[r])
               for r in (np.searchsorted(sel, run) for run in _runs(solve_))]
        y[sel] = np.concatenate([g[0] for g in got])
        pull = float(got[-1][1][-1])
        c = holder(item)[1]
        if first is not None and abs(float(c.holds_pull) - pull) > 1e-4 * max(pull, 1.0):
            with _paths()._quiet(c):
                c.holds_pull = pull                 # (a pose afterwards goes by the same pull)
    if gone.any():
        if first is not None and (frames == f0).any() and now[f0 - int(first)]:
            y[gone] = y[f0 - int(first)]
            item[AHEAD] = json.dumps([f0, float(y[gone][0])])
        else:
            y[gone] = _kept_ahead(item, f0)
    return moved(base, slots, item, y), y


def _kept_ahead(item, f0: int) -> float:
    try:
        got = json.loads(item.get(AHEAD, "") or "[]")
        return float(got[1]) if len(got) == 2 and int(got[0]) == int(f0) else 0.0
    except (TypeError, ValueError):
        return 0.0


def write_shift(scene, item, y, first) -> None:
    """The seabed carried by ``y`` (F,): a key a frame at Build (taken off by "Clear keys" with the others), else its
    place."""
    from . import animation
    from . import paths_sea as ps
    ob = ps.bed(scene)
    if ob is None:
        return
    u, y = _aft(item), np.asarray(y, float)
    keyed = first is not None and len(y) > 1 and float(np.abs(y).max()) > 0.0
    if not keyed:
        for c in _curves(ob):
            _drop_curve(ob, c)
        _place(ob, u * float(y[0]))
        return
    cb = animation._channelbag(ob, "OBJECT")
    for i in (0, 1):
        animation._write(cb, "delta_location", i, [(int(first) + f, float(v), "LINEAR", "AUTO")
                                                   for f, v in enumerate(y * u[i])])


def _drop_curve(ob, curve) -> None:
    for layer in ob.animation_data.action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                if any(c == curve for c in bag.fcurves):
                    bag.fcurves.remove(curve)
                    return


def _place(ob, at) -> None:
    if float(np.abs(np.array(ob.delta_location, float) - at).max()) > 1e-6:
        ob.delta_location = tuple(at)


def carry_now(scene, item, rel, slots):
    """The pose shown (``rel`` (K, 4, 4)): the seabed is carried as far as the vessel goes on."""
    if _paths()._baked(scene) or not _decides_any(scene, item):
        return rel
    had = np.array([_shift_shown(scene, item)])
    got, y = carry(scene, item, rel[None], slots, None, had)
    if y is None:                                   # (nothing holds the end any more: the seabed as the pay-out has it)
        if abs(float(had[0])) <= 1e-9:
            return rel
        got, y = moved(rel[None], slots, item, -had), np.zeros(1)
    write_shift(scene, item, y, None)
    return got[0]


def _decides_any(scene, item) -> bool:
    from . import paths_sea as ps
    return item.b_kind == "SEA" and ps.bed(scene) is not None and _decides(scene, item)


def at_build(scene, item, rel, slots, first, mats, notes: list):
    """Build: the let go judged, the seabed carried (keys) – also in ``mats``, for the cables after this one.
    Returns ``rel``."""
    from . import paths_sea as ps
    judge(scene, item, rel, slots, first, notes)
    if not _decides_any(scene, item):
        return rel
    had = shift_read(scene, item, first, len(rel))
    got, y = carry(scene, item, rel, slots, first, had)
    if y is None:
        if float(np.abs(had).max(initial=0.0)) <= 1e-9:
            return rel
        y = np.zeros(len(rel))
        got = moved(rel, slots, item, -had)
    write_shift(scene, item, y, first)
    M = mats.get(ps.BED)
    if M is not None:
        d = y - had
        M = np.array(M)
        M[:, :3, 3] += (d if len(d) == len(M) else np.full(len(M), d[0]))[:, None] * _aft(item)
        mats[ps.BED] = M
    return got


def judge(scene, item, rel, slots, first, notes: list) -> None:
    """A let go before anything holds the end does not count (the steps were moved in time): said in the notes."""
    from . import paths_sea as ps
    q, c = holder(item)
    f0 = int(item.a_let_go_frame)
    early = False
    if c is not None and f0 >= 0:
        pay = ps._pay_of(scene, item, rel, ps._roles(slots))
        k = f0 - int(first)
        now = pay >= held_from(item) - EPS
        early = k < len(now) and not now[max(k, 0)]
        if early:
            who = f"Cable '{_paths().label(item)}': its second end is let go at frame {f0}, but "
            later, before = (np.flatnonzero(now[max(k, 0):]), np.flatnonzero(now[:max(k, 0)]))
            if len(later):
                text = f"'{c.name}' holds it only at frame {int(first) + max(k, 0) + int(later[0])}. Let it go later"
            elif len(before):
                text = f"the cable is paid back in from frame {int(first) + int(before[-1]) + 1} on, so nothing holds it then. " \
                    "Let it go sooner, or pay back in later"
            else:
                text = f"'{c.name}' never holds it in this animation: pay out more"
            notes.append(f"{who}{text} (4 Motion > Cables and paths)")
    if early and not item.get(EARLY):
        item[EARLY] = 1
    elif not early and item.get(EARLY) is not None:
        del item[EARLY]


def rebuilt(scene, item, rel, slots, first):
    """A setting changed after Build (``paths._rebuild``): the seabed carried again over the places read at Build; the
    scene's other cables into the sea get the same seabed."""
    if not _decides_any(scene, item) or first is None:
        return rel
    judge(scene, item, rel, slots, first, [])
    F = len(rel)
    had = shift_read(scene, item, first, F)
    got, y = carry(scene, item, rel, slots, first, had)
    if y is None:
        y = np.zeros(F)
        got = moved(rel, slots, item, -had) if float(np.abs(had).max(initial=0.0)) > 0.0 else rel
    d = y - had
    if float(np.abs(d).max(initial=0.0)) <= 1e-6:
        return rel
    from . import animation
    mine = set(animation.edited_keys(scene))        # the seabed's new keys are the app's own: the next Build does not
    write_shift(scene, item, y, first)              # read them as the user's change (task 0493's rule)
    animation.refresh_prints(scene, skip=mine)
    paths = _paths()
    from . import paths_sea as ps
    paths._store_places(scene, item, got, slots, first)
    for it in ps.sea_cables(scene):
        if it.name == item.name or not paths._usable(scene, it):
            continue
        sl = paths._inputs_of(it)[1]
        stored = paths._stored_places(scene, it, sl)
        if stored is not None and len(stored[0]) == F:
            r = moved(stored[0], sl, it, d * float(_aft(item) @ _aft(it)))
            paths._store_places(scene, it, r, sl, stored[1])
            paths._draw(scene, it, r, stored[1])
    return got


def ahead(scene, item) -> float:
    """m the vessel has gone on since the end was held, in the pose shown (0: not held)."""
    c = holder(item)[1]
    if c is None or state(scene, item) != "HELD":
        return 0.0
    from . import paths_sea as ps
    paid = 0.0 if ps.moves_by_time(scene, item) else ps.payout(scene, item) - float(c.holds_at)
    return float(shift_read(scene, item, int(scene.frame_current), 1)[0]) + (paid if _decides(scene, item) else 0.0)


# ---------------------------------------------------------------------------------------------------------------------
# what the buttons do
# ---------------------------------------------------------------------------------------------------------------------

ROUND_AT = math.radians(12.0)       # a wheel reached later must be round this far on both sides of the click


def add_later(scene, item, ob, hit) -> int:
    """A sheave, chute or quadrant the cable only reaches later joins the route as its last wheel: judged round where it
    was clicked (``add_contact`` asks for the whole bend the CAD pose would need, which a quarter disc never has),
    wrap 0 in the CAD pose ("Only when the cable reaches it"), on the side the wheel before it bends the cable."""
    paths = _paths()
    from . import flex
    P = paths.P
    memo: dict = {}
    if ob is None or ob.type != "MESH":
        raise paths.PathError("Click a sheave, a chute or a quadrant")
    r = 0.5 * float(item.cad_diameter or item.diameter)
    w = paths._wheel_at(scene, ob, hit, r)
    verts, tris = flex._mesh_arrays(ob.data)
    now = paths._world(ob)
    if any(c.part == ob and np.linalg.norm(paths._at(paths._world(c.carrier), np.array(c.centre, float)) - w["centre"])
           < 0.5 * w["radius"] for c in item.contacts):
        raise paths.PathError(f"'{paths._part_name(ob)}' is in the cable's list already")
    reach = np.asarray(hit, float) - w["centre"]
    reach = float(np.linalg.norm(reach - w["axis"] * float(reach @ w["axis"])))
    if abs(reach - w["radius"]) > max(0.25 * w["radius"], 4.0 * r):
        raise paths.PathError(f"That is not the groove of '{paths._part_name(ob)}': click the bottom of its groove")
    n, d = w["axis"], paths._unit(np.asarray(hit, float) - w["centre"])
    d = paths._unit(d - n * float(d @ n))
    pts = np.array([w["centre"] + w["radius"] * (math.cos(a) * d + math.sin(a) * np.cross(n, d))
                    for a in np.linspace(-ROUND_AT, ROUND_AT, 5)])
    if paths._points_on(paths._at(now, verts), tris, pts, r + max(P.TOUCH_TOL[0], P.TOUCH_TOL[1] * r)) < 3:
        raise paths.PathError(f"'{paths._part_name(ob)}' is not round where it was clicked: click the bottom of its groove")
    back = flex._cad_world(ob, memo) @ np.linalg.inv(now)            # the pose shown -> the CAD pose
    centre, axis = paths._at(back, w["centre"]), paths._unit(back[:3, :3] @ n)
    before = paths._row_of(paths._wheels(item)[-1], memo)
    # (compared as they are now: the quadrant may stand turned in the CAD pose)
    cb = paths._wheels(item)[-1]
    ab = paths._unit(paths._world(cb.carrier)[:3, :3] @ np.array(cb.axis, float))
    side = int(cb.side) * (1 if float(ab @ n) >= 0.0 else -1)
    row = {"centre": centre, "axis": axis, "radius": w["radius"], "surface": w["radius"] - r, "side": side,
           "s": float(before["s"]) + 1.0, "wrap": 0.0, "gap": 0.0, "full": w["full"], "part": ob, "carrier": ob,
           "name": paths._part_name(ob), "note": "", "user": True, "kind": "SHEAVE" if w["full"] else "CHUTE"}
    iname, index = paths.index_of(scene, item), len(item.contacts)

    def change():
        it = paths._cable(scene, iname)
        c = it.contacts.add()
        with paths._quiet(it):
            paths._write_contact(c, row, memo)
            c.wrap_cad, c.wrap_user, c.user = 0.0, True, True
            it.contacts_index = index

    paths._guarded(scene, item, change, f"'{row['name']}' cannot join the path")
    paths.forget()
    paths._rebuild(scene, paths._cable(scene, iname))
    return index


def _spool_of(scene, item):
    from . import spool
    sp = spool.of_cable(scene, item) if item.a_kind == "SPOOL" else None
    if sp is None:
        raise _paths().PathError("Only a cable that comes off a drum or carousel has its second end on board: "
                                 "draw it from a drum or carousel first")
    if item.b_kind != "SEA":
        raise _paths().PathError("The cable's first end is not in the sea yet: set End to 'Into the sea' first")
    return sp


def metres_wound(scene, item) -> float:
    """m of cable on its drum or carousel with nothing paid out (0: it does not come off one)."""
    from . import spool
    sp = spool.of_cable(scene, item) if item.a_kind == "SPOOL" else None
    return float(sp.wound) if sp is not None else 0.0


def _pay_now(scene, item):
    from . import paths_sea as ps
    paths = _paths()
    slots = paths._inputs_of(item)[1]
    rel = paths._rel_at(scene, item, slots, int(scene.frame_current))
    return float(ps._pay_of(scene, item, rel, ps._roles(slots))[0]), rel, slots


def state(scene, item) -> str:
    """"NONE" (no second end), "SPOOL" (still on the drum or carousel), "OFF", "HELD" – at the frame shown."""
    if item.b_kind != "SEA" or math.isinf(off_at(item)):
        return "NONE"
    from . import paths_sea as ps
    pay = ps.payout(scene, item)
    if held_mask(scene, item, np.array([pay]), None)[0]:
        return "HELD"
    return "OFF" if pay > off_at(item) + EPS else "SPOOL"


def comes_off(scene, item, at) -> str:
    """The second end comes off the spool once ``at`` metres are paid out (None: never). Another number moves the end along
    the route, so it lies somewhere else on the wheel that held it: the hold is taken off. Returns what to say of that."""
    paths = _paths()
    from . import spool
    if at is None:
        forget(scene, item)
        return ""
    sp = _spool_of(scene, item)
    if at < 0.0:
        raise paths.PathError("Type 0 m or more: the metres paid out when the end comes off")
    if at > float(sp.wound) + EPS:
        from ..core import units_text as ut
        raise paths.PathError(f"Only {ut.m(float(sp.wound), 1)} are wound on '{spool.label(sp)}': type at most that")
    if holder(item)[1] is not None and at >= held_from(item) - EPS:
        from ..core import units_text as ut
        raise paths.PathError(f"'{holder(item)[1].name}' holds the end from {ut.m(held_from(item), 1)} paid out: type less, or "
                              "take the hold off first")
    held, said = holder(item)[1], ""
    if held is not None and abs(float(at) - off_at(item)) > EPS:
        said = f"'{held.name}' does not hold the end any more, it lies elsewhere now: press Hold the end here again"
        _free(item)
    with paths._quiet(item):
        item.a_off_at = float(at)
    spool._write_tables(scene, sp)
    spool._draw(scene, sp)
    paths.changed(scene, item)
    return said


def forget(scene, item) -> None:
    """The cable has no second end any more: it comes off its drum or carousel as long as it is paid out."""
    paths = _paths()
    from . import spool
    _free(item)
    with paths._quiet(item):
        item.a_off_at = -1.0
    sp = spool.of_cable(scene, item)
    if sp is not None:
        spool._write_tables(scene, sp)
        spool._draw(scene, sp)
    paths.changed(scene, item)


def _free(item) -> None:
    """Nothing holds the end any more, and its let go goes with that."""
    paths = _paths()
    i = holder_index(item)
    for c in item.contacts:
        if c.holds_at >= 0.0:
            with paths._quiet(c):
                c.holds_at, c.holds_pull = -1.0, 0.0
    if i >= 0 and item.a_let_go_frame >= 0:
        for w in ("a", str(i)):
            paths._set_let_go_frame(item, w, -1)
            got = paths._stored_let_go(item)
            if got.pop(w, None) is not None:
                item[paths.LET_GO] = json.dumps(got)
    for key in (AHEAD, EARLY):
        if item.get(key) is not None:
            del item[key]


def holder_index(item) -> int:
    """The place in ``item.contacts`` of the wheel that holds the end (-1: none)."""
    q = holder(item)[0]
    return _paths()._wheel_indices(item)[q] if q >= 0 else -1


def together(item, which: str) -> list:
    """The held end and its wheel are let go – and held again – together."""
    i = holder_index(item)
    return ["a", str(i)] if i >= 0 and which in ("a", str(i)) else [which]


def hold(scene, item, index: int) -> float:
    """The second end is fastened on the wheel ``index``, where it is in the pose shown. Returns the metres paid out."""
    paths = _paths()
    from . import paths_sea as ps
    from ..core import units_text as ut
    _spool_of(scene, item)
    wi = paths._wheel_indices(item)
    if index not in wi:
        raise paths.PathError("Pick the sheave, chute or quadrant in the list that holds the end")
    c = item.contacts[index]
    if index != wi[-1]:
        raise paths.PathError(f"The cable goes on round '{item.contacts[wi[-1]].name}' after '{c.name}': only the last wheel "
                              "before the sea can hold the end")
    if math.isinf(off_at(item)):
        raise paths.PathError("Type first at how many metres paid out the end comes off")
    pay, rel, slots = _pay_now(scene, item)
    tail = pay - off_at(item)
    if not tail > 0.0:
        raise paths.PathError(f"The end is still on the drum or carousel: pay out {ut.m(-tail + 0.01, 2)} more first")
    was = {k: (x.holds_at, x.holds_pull) for k, x in enumerate(item.contacts) if x.holds_at >= 0.0}
    frame = item.a_let_go_frame
    try:                                            # (as if nothing held it: where the end is on the wheel)
        for k in was:
            with paths._quiet(item.contacts[k]):
                item.contacts[k].holds_at = -1.0
        res = paths._solve_item(scene, item, rel, let_go=True)
    finally:
        for k, (at, _p) in was.items():
            with paths._quiet(item.contacts[k]):
                item.contacts[k].holds_at = at
    del frame
    w = wi.index(index)
    if not res["ok"][0]:
        raise paths.PathError(f"The cable has no path in this pose: {res['problems'].get(0, 'move the quadrant')}")
    s, lo, n = np.asarray(res.get("s_whole", res["s"]))[0] * res["scale"], int(res["first"][w]), int(res["counts"][w])
    if res["sea"]["hang"][0] != w or float(res["sea"]["psi"][0]) <= 0.0:
        raise paths.PathError(f"The cable does not lie on '{c.name}' in this pose: bring it up under the cable first")
    if tail < s[lo] - EPS:
        raise paths.PathError(f"The end is still {ut.m(s[lo] - tail, 2)} before '{c.name}': pay out that much more")
    if tail > s[lo + n - 1]:
        raise paths.PathError(f"The end has run {ut.m(tail - s[lo + n - 1], 2)} past '{c.name}': pay that much back in")
    w_slot = paths._inputs_of(item)[2][w]
    at = np.linalg.inv(rel[0, w_slot]) @ np.append(res["points"][0, 0], 1.0)
    _free(item)
    with paths._quiet(c):
        c.holds_at, c.holds_point, c.holds_pull = pay, tuple(at[:3]), float(res["sea"]["a"][0])
    paths.changed(scene, item)
    return pay


def unhold(scene, item) -> None:
    """The wheel does not hold the end any more: it runs on with the pay-out."""
    if holder(item)[1] is None:
        return
    _free(item)
    _paths().changed(scene, item)


def set_lower_ahead(scene, item, on: bool) -> None:
    """The app works out how far the vessel goes on while the end goes down (off: the pay-out's own steps do it)."""
    paths = _paths()
    if bool(item.lower_ahead) != bool(on):
        with paths._quiet(item):
            item.lower_ahead = bool(on)
    paths.changed(scene, item)


def loose_note(scene, item, res=None) -> str:
    """One line where nothing holds the end in the pose shown ("": something does, or it is still on its way)."""
    if state(scene, item) != "OFF":
        return ""
    if res is None:
        _pay, rel, _slots = _pay_now(scene, item)
        res = _paths()._solve_item(scene, item, rel)
    return _loose_words(item, res, 0) if np.asarray(res.get("loose", [False]))[0] else ""


def _loose_words(item, res, k: int) -> str:
    last = _paths()._wheels(item)[int(res["sea"]["hang"][k])]
    return f"nothing holds the end here (it has run past '{last.name}'):"


SNAP = 0.15                         # m: the end jumps further than this when the hold comes: the wheel is not where it took it
SIDE = math.radians(5.0)            # a quadrant that takes the cable with more than this wrap in one frame came from the side


def words_of(scene, item, res, first, good) -> list:
    """[(words, moment)] for the cable's notes: the end runs on with nothing holding it; the quadrant swings into the
    cable from the side."""
    out = []
    loose = np.asarray(res.get("loose", np.zeros(len(good), bool)), bool) & good
    if loose.any():
        k = int(np.argmax(loose))
        out.append((_loose_words(item, res, k)[:-1], k))
    held = np.asarray(res.get("held_end", np.zeros(len(good), bool)), bool)
    q, c = holder(item)
    if c is not None and first is not None and "rel" in res:
        from . import paths_sea as ps
        came = np.flatnonzero(held[1:] & ~held[:-1] & good[1:]) + 1
        if len(came):
            slots = _paths()._inputs_of(item)[1]
            pay = ps._pay_of(scene, item, res["rel"], ps._roles(slots))
            P = np.asarray(res["points"])[:, 0] * float(res["scale"])
            jump = np.linalg.norm(P[came] - P[came - 1], axis=1) - np.abs(pay[came] - pay[came - 1])
            if jump.max() > SNAP:
                from ..core import units_text as ut
                k = int(jump.argmax())
                out.append((f"'{c.name}' stands {ut.m(float(jump[k]), 1)} from where the end lies when the hold comes: move its "
                            "steps in time, or press Hold the end here again in that pose", int(came[k])))
    aside = res.get("aside")
    if aside is not None and first is not None and len(good) > 1:
        wrap = np.asarray(res["wrap"])[:, -1]
        came = np.flatnonzero(np.asarray(aside)[:-1] & ~np.asarray(aside)[1:] & (wrap[1:] > SIDE) & good[1:])
        if len(came):
            name = _paths()._wheels(item)[-1].name
            out.append((f"'{name}' comes into the cable from the side: bring it in lower, then lift it under the cable",
                        int(came[0]) + 1))
    return out


def above_words(item, res, vis):
    """(words, moment) where the cable cannot come down to its last wheel because that stands higher than the wheel
    before it, else None."""
    if res.get("above") is None:
        return None
    wheels = _paths()._wheels(item)
    if len(wheels) < 2:
        return None
    wide = np.zeros(len(vis), bool)
    for i in (-2, -1):
        cad = float(wheels[i].wrap_cad)
        wide |= np.asarray(res["wrap"])[:, i] > max(cad, 0.0) + _paths().LOOP
    bad = np.asarray(res["above"], bool) & vis & (~np.asarray(res["ok"], bool) | wide)
    if not bad.any():
        return None
    return (f"'{wheels[-1].name}' stands higher than '{wheels[-2].name}', so the cable cannot run down to it: lower "
            f"'{wheels[-1].name}'", int(np.argmax(bad)))


def let_go(scene, item, rel1, slots, frame: int, built: bool) -> bool:
    """``paths.let_go`` of the held end: refused where a built animation does not hold it yet at that frame; how far the
    vessel had gone on is kept. False: in the pose shown nothing holds the end (no animation is built) – Build works the
    places out, and says so when it comes too early."""
    from . import paths_sea as ps
    if item.get(EARLY) is not None:
        del item[EARLY]
    if rel1 is None:
        return False
    pay = float(ps._pay_of(scene, item, rel1, ps._roles(slots))[0])
    c = holder(item)[1]
    if pay < held_from(item) - EPS:
        if not built:
            return False
        raise _paths().PathError(f"'{c.name}' does not hold the end yet at frame {frame}: let it go later")
    y = shift_read(scene, item, frame if built else None, 1)[0] if carries(scene, item) else 0.0
    item[AHEAD] = json.dumps([int(frame), float(y)])
    return True
