"""PROTOTYPE (prep 0532g, never merged): the second end of the ONE cable that starts on a carousel or drum.

Three states, told by the metres paid out alone (no frame: posing, Build and a re-timed animation agree):
* **on the spool** – as always;
* **off** – more is paid out than ``FRCable.a_off_at``: the cable's end runs along the route (``core.second_end.trim``);
  the spool and what follows its layers stand still from there on (``spool.py`` asks ``spool_pay``);
* **held** – more is paid out than a contact's ``holds_at``: the end is fastened on that wheel (the quadrant), at
  ``holds_point`` in its carrier's coordinates; the wheels before it are gone from the cable, its length stays what it
  was (sea_mark + a_off_at) whatever the pay-out does. Letting go of end and wheel after that is task 0082's.
"""

from __future__ import annotations

import math

import numpy as np

from ..core import second_end as E

EPS = 0.001                 # m of pay-out: a joint's 32-bit value still counts as there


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
    held = pay >= held_from(item) - EPS
    scale = float(parts[7])
    if not held.any():
        res = ps.solve(scene, item, rel, slots, *parts, first=first)
        return _trimmed(res, E.tail_of(pay, off_at(item)) / scale)
    out = None
    pieces = []
    if not held.all():
        idx = np.flatnonzero(~held)
        r = ps.solve(scene, item, rel[idx], slots, *_take(parts, idx, 0), first=None if first is None else first + int(idx[0]))
        pieces.append((idx, 0, _trimmed(r, E.tail_of(pay[idx], off_at(item)) / scale)))
    for idx in _runs(held):
        paths._STATE["sub"] = q
        try:
            r = ps.solve(scene, item, rel[idx], slots, *_take(parts, idx, q),
                         first=None if first is None else first + int(idx[0]))
        finally:
            paths._STATE.pop("sub", None)
        r["s"] = r["s"] + ((pay[idx] - off_at(item)) / scale)[:, None]      # (the look's stripes stay on the cable)
        pieces.append((idx, q, r))
    # one layout of points for all moments: the wheels' arcs at the same places
    lead_of = {id(r): 0 for _i, _q, r in pieces}
    base = next((r for _i, q0, r in pieces if q0 == 0), None)
    n = max(r["s"].shape[1] for _i, _q, r in pieces)
    if base is not None:
        fq = int(base["first"][q])
        for _i, q0, r in pieces:
            if q0:
                lead_of[id(r)] = fq - int(r["first"][0])
                n = max(n, r["s"].shape[1] + lead_of[id(r)])
    elif first is None:
        had = paths._layout_of(paths._shapes(scene, item))[1]
        extra = max(0, int(had) - n)
        for _i, _q, r in pieces:
            lead_of[id(r)] = extra
        n += extra
    out = {"points": np.zeros((F, n, 3)), "s": np.zeros((F, n)), "ok": np.zeros(F, bool), "length": np.zeros(F),
           "wrap": np.zeros((F, W)), "lifted": np.zeros((F, W), bool), "released": np.ones((F, W), bool),
           "bad": np.full(F, -1), "held": np.zeros((F, W), bool), "problems": {}, "tail": np.zeros(F), "sea": {}}
    for idx, q0, r in pieces:
        p, s = E.pad(r["points"], r["s"], n, lead_of[id(r)])
        out["points"][idx], out["s"][idx] = p, s
        out["ok"][idx], out["length"][idx] = r["ok"], s[:, -1] - s[:, 0]
        for key in ("wrap", "lifted", "released"):
            out[key][np.ix_(idx, np.arange(q0, W))] = r[key]
        out["bad"][idx] = np.where(np.asarray(r["bad"]) >= 0, np.asarray(r["bad"]) + q0, r["bad"])
        for f, t in r["problems"].items():
            out["problems"][int(idx[f])] = t
        out["tail"][idx] = s[:, 0]
        for key, v in r["sea"].items():
            v = np.asarray(v)
            out["sea"].setdefault(key, np.zeros((F,) + v.shape[1:], v.dtype))[idx] = v + (q0 if key == "hang" else 0)
    b = base if base is not None else pieces[0][2]
    if base is not None:
        out["first"], out["counts"] = b["first"], b["counts"]
    else:
        ld = lead_of[id(b)]
        out["first"] = np.concatenate([np.zeros(q, int), np.asarray(b["first"]) + ld])
        out["counts"] = np.concatenate([np.ones(q, int), np.asarray(b["counts"])])
    out["sea_notes"] = ps._notes(item, out["sea"], out["ok"])
    ps._STATE["sea"].pop(paths._k(scene, item), None)
    if "grip_kink" in b:
        out["grip_kink"] = np.zeros((F,) + np.asarray(b["grip_kink"]).shape[1:])
        for idx, q0, r in pieces:
            if q0 == 0:
                out["grip_kink"][idx] = r["grip_kink"]
    return out


def _take(parts, idx, q):
    starts, centres, axes, radii, sides, on0, wraps0, scale = parts
    if q == 0:
        return starts[idx], centres[idx], axes[idx], radii, sides, on0, wraps0, scale
    return starts[idx], centres[idx][:, q:], axes[idx][:, q:], radii[q:], sides[q:], True, None, scale


def _trimmed(res, tail) -> dict:
    if (np.asarray(tail) > 0.0).any():
        res["s_whole"] = np.array(res["s"])             # (as if the end were still on the spool)
        gone = E.passed(res["first"], res["counts"], res["s"], tail) & (np.asarray(tail) > 0.0)[:, None]
        res["points"], res["s"] = E.trim(res["points"], res["s"], tail)
        res["released"] = np.asarray(res["released"], bool) | gone
        res["lifted"] = np.asarray(res["lifted"], bool) & ~gone
        res["wrap"] = np.where(gone, 0.0, res["wrap"])
        res["length"] = res["s"][:, -1] - res["s"][:, 0]
    res["tail"] = np.broadcast_to(np.asarray(tail, float), res["ok"].shape).copy()
    return res


BESIDE = 3.0                        # x the cable's diameter: a wheel reached later whose groove lies this far beside the
#                                     wheel before it is not on the cable (a quadrant standing beside the line)


def set_aside(item, wheels, centres, axes, radii, sides, scale) -> None:
    """A last wheel "only when the cable reaches it" that stands beside the line is put where the cable passes it
    untouched: inside the circle of the wheel before it (changed in place)."""
    k = len(wheels) - 1
    if k < 1 or not _paths().reaches_later(wheels[k]):
        return
    side = np.abs(((centres[:, k] - centres[:, k - 1]) * axes[:, k - 1]).sum(axis=1)) * scale
    away = side > BESIDE * float(item.diameter)
    if away.any():
        # (straight behind the wheel before it, away from the cable: its circle lies inside that one's)
        centres[away, k] = centres[away, k - 1]
        axes[away, k] = axes[away, k - 1] * (1.0 if sides[k] == sides[k - 1] else -1.0)


def starts(item, w_slots, rel, slots, scene, given, point):
    """The start of each moment: from a held moment on, the place on the wheel that holds the end."""
    q, c = holder(item)
    if c is None:
        return given
    from . import paths_sea as ps
    held = ps._pay_of(scene, item, rel, ps._roles(slots)) >= held_from(item) - EPS
    if not held.any():
        return given
    return np.where(held[:, None], point(w_slots[q], c.holds_point), given)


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

def comes_off(scene, item, at) -> None:
    """The second end comes off the spool once ``at`` metres are paid out (None: never)."""
    paths = _paths()
    from . import spool
    sp = spool.of_cable(scene, item)
    if sp is None:
        raise paths.PathError("Only a cable that comes off a drum or carousel has a second end on board")
    if at is not None and not 0.0 <= at <= float(sp.wound) + EPS:
        raise paths.PathError(f"Only {float(sp.wound):.1f} m are wound on it")
    with paths._quiet(item):
        item.a_off_at = -1.0 if at is None else float(at)
        if at is None:
            for c in item.contacts:
                c.holds_at = -1.0
    spool._write_tables(scene, sp)
    spool._draw(scene, sp)
    paths.changed(scene, item)


def hold(scene, item, index: int) -> float:
    """The second end is fastened on the wheel ``index``, where it is in the pose shown. Returns the metres paid out."""
    paths = _paths()
    from . import paths_sea as ps
    slots = paths._inputs_of(item)[1]
    rel = paths._rel_at(scene, item, slots, int(scene.frame_current))
    pay = float(ps._pay_of(scene, item, rel, ps._roles(slots))[0])
    for c in item.contacts:
        if c.holds_at >= 0.0:
            with paths._quiet(c):
                c.holds_at = -1.0
    tail = pay - off_at(item)
    if not tail > 0.0:
        raise paths.PathError("The end is still on the drum or carousel: pay out more first")
    res = paths._solve_item(scene, item, rel)
    wheel = paths._wheel_indices(item).index(index)
    s, lo, n = res["s_whole"][0] * res["scale"], int(res["first"][wheel]), int(res["counts"][wheel])
    c = item.contacts[index]
    if res["released"][0, wheel] or res["lifted"][0, wheel]:
        raise paths.PathError(f"The cable does not lie on '{c.name}' in this pose: bring it up under the cable first")
    if tail < s[lo] - EPS:
        raise paths.PathError(f"The end is still {s[lo] - tail:.2f} m before '{c.name}': pay out that much more")
    if tail > s[lo + n - 1]:
        raise paths.PathError(f"The end has run past '{c.name}'")
    w_slot = paths._inputs_of(item)[2][wheel]
    at = np.linalg.inv(rel[0, w_slot]) @ np.append(res["points"][0, 0], 1.0)
    with paths._quiet(c):
        c.holds_at, c.holds_point = pay, tuple(at[:3])
    paths.changed(scene, item)
    return pay
