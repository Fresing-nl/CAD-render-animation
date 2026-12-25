"""The "Lay line" window's work (task 0532e): the stations of one cable, from the carousel to the seabed, as a list –
found by the app, picked from a list of parts or clicked in the 3D view – checked at every change, and made into the
one cable of task 0532b. The rules without Blender are in ``core/lay_list.py``, the buttons in ``ops_lay_window.py``,
the page in ``ui_lay_window.py``.

* **The list is window state** (``Plan``: plain rows and numbers in this module, one per cable and one for a new
  cable). Nothing of it is saved and nothing of the project changes until **Make the cable** / **Update the cable**.
* **An existing cable fills the list from itself** (``fill``): a drawn cable from the clicks it keeps (``fr_route``) less
  the contacts taken off by hand, plus those added or flipped by hand; a cable read from the CAD file from its
  contacts (shown only: its path is the CAD cable's). Changed by hand while its list was not touched here, the list
  follows.
* **The route is 0532b's**: ``expand`` turns the rows into the ``(start, wheels, end)`` that ``paths.draw_cable`` takes –
  a click as it was clicked, a row picked by name at the place the shortest line gives (``core/lay_list.sides``), a
  tensioner as its own cable rollers (``drawn.tensioner_rollers``; its made tracks: ``grips.route_station``). ``check``
  asks ``paths._lay`` and ``paths.cuts_into`` what ``paths.check_route`` asks, and says which two rows a refusal lies
  between.
* **Find stations** proposes only what the geometry proves: a coil named like a carousel that stands up, the
  tensioners with cable rollers, and – on the one straight those rollers make – the rollers and chutes that touch the
  cable there, and the sheave that brings it up from the coil. The rest is named in one line, never put in the list.
* **The second end's quadrant** (task 0532g) is ``Plan.second``, beside the rows: it is no station of the lay, so the
  route and its check never see it. Find stations proposes it unticked; Make / Update then puts it on the cable with
  ``second_end.add_later`` (``_second``; the click's place is worked out from its own round face, ``groove_point``) or
  takes it off. ``second_block`` = what the page says of the end: the real cable's own numbers, nothing kept here.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Vector

from ..core import lay_list as L
from ..core import paths as P
from ..core.words import plural
from . import build, drawn, grips, joints, paths, round_parts, spool, tree_maps

DIAMETER, DEPTH, LAYBACK = 0.12, 20.0, 30.0        # a new lay line: a 120 mm power cable, 20 m of water
CHUTE_WORDS = ("CHUTE", "STINGER", "GLIJGOOT", "RUTSCHE", "TROUGH")
NEEDS_HAND = ("QUADRANT", "BOW", "PLOUGH", "PLOW")  # named in the line's note, never a station of it
QUADRANT_WORDS = ("QUADRANT", "KWADRANT")           # … but proposed, unticked, for the second end (task 0532g)
NOT_ITSELF = ("PIN", "PEDESTAL", "STAND")           # a quadrant's own pin and foot
SECOND = -2                                         # the second end's quadrant where a row's place in the list is asked for
RUNS_OVER = ("SHEAVE", "ROLLER", "CHUTE", "GRIP")   # the contacts that are a station (a BEND hangs in the air)
CARRY_WORDS = ("ROLLER", "SHEAVE", "PULLEY", "CHUTE", "ROL", "SCHIJF", "ROLLE", "SCHEIBE", "QUADRANT")


@dataclass
class Plan:
    """One cable's list and numbers in the window."""
    rows: list = field(default_factory=list)
    picked: int = -1
    name: str = "Lay cable"
    diameter: float = DIAMETER
    depth: float = DEPTH
    layback: float = LAYBACK
    note: str = ""                          # what Find stations had to say
    made: str = ""                          # the new line's list was made into this cable (kept for an undo)
    cable: str = ""                         # the cable it was filled from ("" = a new one)
    drawn: bool = True                      # False: read from the CAD file (shown only)
    sig: tuple = ()                         # that cable as it was then
    edited: bool = False
    route: bool = False                     # … and the lay itself with it (else only the name or the second end's quadrant)
    second: L.Row | None = None             # the second end's quadrant (task 0532g)
    says: tuple = ("", ())                  # what the second end's buttons were refused with, and the pose it was said in
    check: object = None                    # the last ``Check`` and what it was worked out from
    check_key: tuple = ()


@dataclass
class Check:
    fault: L.Fault | None = None
    length: float = 0.0                     # m from where the cable comes off its reel (else its start) to where it leaves
    #                                         the last station (or its end): before and after Make alike (task 0835d)
    sea: float = 0.0                        # m hanging and lying in the water
    bends: dict = field(default_factory=dict)      # row -> the tightest radius it bends the cable to (m)
    low: list = field(default_factory=list)        # [(row, name)] under the smallest bend
    reel: float | None = None               # m on the coil

    @property
    def total(self) -> float:
        """m from where the cable comes off its reel to its end, as the panel says it of the made cable."""
        return self.length + self.sea


class LayFault(Exception):
    def __init__(self, fault: L.Fault):
        super().__init__(fault.text)
        self.fault = fault


_STATE: dict = {"plans": {}, "cable": ""}
STATS = {"checks": 0}                       # (tests: how often the route was worked out)


def forget() -> None:
    _STATE["plans"].clear()
    _STATE["cable"] = ""


# ---------------------------------------------------------------------------------------------------------------------
# which list is shown
# ---------------------------------------------------------------------------------------------------------------------

def shown(scene) -> str:
    """The cable the window shows ("" = a new one)."""
    name = _STATE["cable"]
    return name if name and paths.find(scene, name) is not None else ""


def show(scene, name: str) -> Plan:
    """Show this cable's list (read from the cable), or the new line's (empty again once it was made)."""
    _STATE["cable"] = name if name and paths.find(scene, name) is not None else ""
    if _STATE["cable"]:
        _STATE["plans"].pop(_STATE["cable"], None)
    else:
        new = _STATE["plans"].get("")
        if new is not None and new.made and paths.find(scene, new.made) is not None:
            del _STATE["plans"][""]
    return plan(scene)


def plan(scene) -> Plan:
    name = shown(scene)
    p = _STATE["plans"].get(name)
    if name:
        item = paths.find(scene, name)
        if p is None or (not p.edited and p.sig != _sig(item)):
            keep = p.picked if p is not None else -1
            p = _carried(p, fill(scene, item))
            p.picked = min(keep, len(p.rows) - 1)
            _STATE["plans"][name] = p
    elif p is None:
        p = _STATE["plans"][""] = Plan()
    return p


def _carried(was: Plan | None, now: Plan) -> Plan:
    """A quadrant that was only proposed stays proposed when the list is read from the cable again."""
    if was is not None and was.second is not None and not was.second.on and now.second is None:
        now.second = was.second.copy()
    return now


def touched(p: Plan, route: bool = True) -> None:
    """The list or a number changed: the check is worked out again when it is next asked for. ``route`` False: only the
    name or the second end's quadrant – the lay stays as it is, Update does not lay the cable again."""
    p.edited = True
    if route:
        p.route, p.check = True, None


def _sig(item) -> tuple:
    return (item.get(paths.ROUTE, ""), item.b_kind, round(float(item.diameter), 6), round(float(item.sea_depth), 4),
            round(float(item.sea_layback), 4), item.enabled,
            tuple((c.kind, c.part_uid, int(c.side), bool(c.user), paths.reaches_later(c)) for c in item.contacts))


# ---------------------------------------------------------------------------------------------------------------------
# parts
# ---------------------------------------------------------------------------------------------------------------------

def name_of(ob) -> str:
    return paths._bare(str(ob.get(build.PROP_NAME, ob.name))) if ob is not None else ""


def part_of(scene, row: L.Row):
    """The row's part (or a tensioner's assembly) in the scene now, or None when it is gone."""
    ob = scene.objects.get(row.part) if row.part else None
    if ob is not None and (not row.uid or ob.get(build.PROP_UID, "") == row.uid):
        return ob
    if row.uid:
        ob = next((o for o in scene.objects if o.get(build.PROP_UID) == row.uid), None)
        if ob is not None:
            row.part = ob.name
        return ob
    return None


def _meshes_below(home) -> list:
    return [o for o in paths._below(home) if o.type == "MESH" and o.get(build.PROP_KIND) == "part"
            and not o.get(build.PROP_EXCLUDED) and o.data is not None and len(o.data.vertices)]


def _upright(axis) -> bool:
    return abs(float(axis[2])) > paths.CAROUSEL_UP


def grips_cable(scene, tens, cable_r: float) -> bool:
    """Can the app take this tensioner as one row: its tracks are made, or it has cable rollers between them?"""
    return _track_in(scene, tens) is not None or bool(rollers_of(scene, tens, _middle(tens) + 1.0, cable_r))


def is_coil(ob) -> bool:
    """A carousel's stored cable: round all the way about a standing axis, called a coil, in something called a
    carousel."""
    if not (spool._is_coil(ob) and paths._carousel_named(ob) and round_parts.has_axis(ob)):
        return False
    r = drawn._round_about(ob)
    return r is not None and _upright(r[1])


def _starts_cable(ob) -> bool:
    """Can the cable be wound on this part: a carousel's coil or turntable, a drum, a reel?"""
    if ob.type != "MESH" or not round_parts.has_axis(ob) or not (paths._carousel_named(ob) or paths._drum_named(ob)):
        return False
    return paths._tensioner_of(ob) is None and drawn._round_about(ob) is not None


def _local(ob, p) -> tuple:
    return tuple(paths._route_local(ob, p))


def _local_dir(ob, d) -> tuple:
    return tuple(paths._route_local_dir(ob, d))


def _wheel_kind(ob, cable_r: float) -> str:
    r = drawn._round_about(ob)
    if r is None:
        return L.CHUTE
    c, _d, reach = r
    return L.SHEAVE if paths._grooved(ob, np.asarray(c, dtype=float), reach, cable_r) else L.ROLLER


def _row(kind: str, ob, **kw) -> L.Row:
    return L.Row(kind, name_of(ob), part=ob.name, uid=str(ob.get(build.PROP_UID, "") or ""), **kw)


def station(scene, ob, cable_r: float, start: bool = False) -> L.Row:
    """The station a part (or a tensioner's assembly) picked by name is. Raises PathError in plain words."""
    if ob is None:
        raise paths.PathError("That part is not in the model any more.")
    tens = ob if ob.type != "MESH" else paths._tensioner_of(ob)
    if tens is not None:
        return _row(L.TENSIONER, tens)
    if ob.get(build.PROP_KIND) != "part" or drawn.is_drawn(ob):
        raise paths.PathError(f"'{name_of(ob)}' is not a part the cable can run over.")
    if not round_parts.has_axis(ob):
        raise paths.PathError(f"'{name_of(ob)}' has no round face: the cable needs a roller, a sheave, a drum or a round "
                              "chute.")
    if is_coil(ob) or (start and _starts_cable(ob)):
        r = drawn._round_about(ob)
        return _row(L.SPOOL, ob, drum=not _upright(r[1]))
    return _row(_wheel_kind(ob, cable_r), ob)


def click(scene, p: Plan, ob, index: int, loc, normal) -> L.Row:
    """The station a click in the 3D view means, at the place clicked – as Draw cable route takes it: the first click
    starts the cable, a click on a tensioner is the tensioner, a flat face ends the cable. Raises PathError."""
    r = 0.5 * p.diameter
    starts = not (p.rows and p.rows[0].kind in L.STARTS)
    if starts or is_coil(ob):
        try:
            sp = drawn.spot(ob, index, loc, normal)
        except drawn.DrawError as exc:
            raise paths.PathError(str(exc)) from None
        about = drawn._round_about(ob) if round_parts.has_axis(ob) else None
        on = about is not None and (paths._coil_top(scene, ob, sp, r) is not None or
                                    (sp["round"] and paths._axis_of(ob, loc) is not None))
        row = _row(L.SPOOL if on else L.START, ob, drum=bool(on and not _upright(about[1])))
        return _spot_into(row, ob, sp)
    if is_second(p, ob):                            # (a quarter disc: refused as a station, but round where clicked)
        return _row(L.SECOND, ob, hit=_local(ob, loc))
    tens = paths._tensioner_of(ob)
    if tens is not None and grips_cable(scene, tens, r):
        return _row(L.TENSIONER, tens)              # (also a click on its cable roller: one row takes them all)
    from . import ops_drawn
    what, words, extra = ops_drawn.click_does(scene, [("", 0, tuple(loc), (0.0, 0.0, 1.0))], ob, index, loc, normal)
    if what == "refused":
        raise paths.PathError(words)
    if what in ("tensioner", "grip"):
        tens = extra if what == "tensioner" else paths._tensioner_of(ob)
        if tens is None:
            raise paths.PathError(f"'{name_of(ob)}' is a track of no assembly called a tensioner: draw this line with Draw "
                                  "cable route.")
        return _row(L.TENSIONER, tens)
    if what == "end":
        if p.rows[-1].kind == L.SEA:
            raise paths.PathError(f"That face of '{name_of(ob)}' is flat: it would end the cable there, but the list ends in "
                                  "the sea. Click a round face, or remove the last row first.")
        return _spot_into(_row(L.END, ob), ob, drawn.spot(ob, index, loc, normal))
    from . import route_help
    ob, hit = route_help.meant_wheel(scene, ob, extra if extra is not None else loc)      # (task 0851e: its groove)
    return _row(_wheel_kind(ob, r), ob, hit=_local(ob, hit))


def _spot_into(row: L.Row, ob, sp: dict) -> L.Row:
    row.point, row.dir = _local(ob, sp["point"]), _local_dir(ob, sp["dir"])
    row.hit, row.round, row.diameter = _local(ob, sp.get("hit", sp["point"])), bool(sp["round"]), float(sp["diameter"])
    return row


def _spot_of(ob, row: L.Row) -> dict:
    return {"part": ob, "point": paths._route_world(ob, row.point), "dir": paths._route_world(ob, row.dir, True),
            "hit": paths._route_world(ob, row.hit if row.hit is not None else row.point), "round": row.round,
            "flip": row.flip, "diameter": row.diameter}


# ---------------------------------------------------------------------------------------------------------------------
# the list of parts to add from
# ---------------------------------------------------------------------------------------------------------------------

def choices(scene, p: Plan) -> list:
    """Every part a cable can run over, nearest to the picked row first: [(object name, the text shown)] – carousels,
    drums and tensioners' assemblies, rollers, sheaves and chutes at least as big as the cable. Parts of a tensioner
    are its assembly; bolts and pins thinner than the cable are left out."""
    r = 0.5 * p.diameter
    here = _here(scene, p)
    taken = {row.part for row in p.rows} | ({p.second.part} if p.second is not None and p.second.on else set())
    out, tens = [], {}
    for ob in build.iter_parts(scene):
        if ob.get(build.PROP_EXCLUDED) or ob.data is None or drawn.is_drawn(ob) or max(ob.dimensions) < 2.0 * r \
                or not round_parts.has_axis(ob):
            continue
        t = paths._tensioner_of(ob)
        if t is not None:
            tens[t.name] = t
            continue
        up = str(ob.get(build.PROP_NAME, ob.name)).upper()
        if not (any(w in up for w in CARRY_WORDS) or paths._carousel_named(ob) or paths._drum_named(ob)) \
                and _thin(ob, r):
            continue
        out.append(ob)
    out += list(tens.values())
    rows = []
    for ob in out:
        if ob.name in taken:
            continue
        box = _middle(ob)
        rows.append((float(np.linalg.norm(box - here)) if here is not None else 0.0, ob))
    rows.sort(key=lambda x: (round(x[0], 3), x[1].name))
    from ..core import units_text as ut
    return [(ob.name, name_of(ob) + (f"  –  {ut.m(d, 1)} from here" if here is not None else "")) for d, ob in rows]


def _thin(ob, r: float) -> bool:
    """Thinner than the cable across its axis (a pin, a bolt): from its box alone."""
    d = sorted(float(v) for v in ob.dimensions)
    return d[1] < 2.0 * r


def _middle(ob) -> np.ndarray:
    parts = [ob] if ob.type == "MESH" else _meshes_below(ob)
    pts = np.array([tuple(o.matrix_world @ Vector(c)) for o in parts for c in o.bound_box]) if parts else \
        np.array([tuple(ob.matrix_world.translation)])
    return 0.5 * (pts.min(axis=0) + pts.max(axis=0))


def _here(scene, p: Plan):
    """Where the next station follows on from: the picked row's part (else the last one's)."""
    n = len(p.rows)
    i = p.picked if 0 <= p.picked < n else n - 1
    while i >= 0:
        ob = part_of(scene, p.rows[i])
        if ob is not None:
            return _middle(ob)
        i -= 1
    return None


# ---------------------------------------------------------------------------------------------------------------------
# rows -> the route
# ---------------------------------------------------------------------------------------------------------------------

def _wheel(scene, ob, cable_r: float, near=None) -> dict:
    """A round part picked by name: {"centre", "axis", "radius" (to the cable's middle), "only" (a chute: the way its
    surface lies), "half" (how far to both sides of it, rad), "surface"} – its groove, else where the line ``near`` ([a, b] or [a]) passes it, else its middle."""
    got = paths._axis_k(ob, None)
    if got is None:
        raise paths.PathError(f"'{name_of(ob)}' has no round face: the cable needs a roller, a sheave, a drum or a round "
                              "chute.")
    e, k = got
    w = paths._world(ob)
    origin, axis = paths._at(w, e.axes[k, :3]), L.unit(w[:3, :3] @ e.d[k])
    vw = paths._at(w, paths.flex._mesh_arrays(ob.data)[0])
    rel = vw - origin
    t = rel @ axis
    lo, hi = float(t.min()), float(t.max())
    at = 0.5 * (lo + hi)
    full = drawn._round_about(ob) is not None
    size = float(e.size[int(np.flatnonzero(e.pool == k)[0])]) * (round_parts.similar(w) or 1.0) \
        if k in e.pool else float(np.linalg.norm(rel - np.outer(t, axis), axis=1).max())
    out = rel - np.outer(t, axis)
    rho = np.linalg.norm(out, axis=1)
    only, half = None, 0.0
    if not full:
        on = np.abs(rho - size) < max(0.002, 0.02 * size)
        ways = out[on] / rho[on][:, None] if on.any() else out / np.maximum(rho, 1e-9)[:, None]
        only = L.unit(ways.sum(axis=0))
        turn = np.arctan2(ways @ np.cross(axis, only), ways @ only)
        only = L.unit(only * math.cos(0.5 * (turn.min() + turn.max())) +
                      np.cross(axis, only) * math.sin(0.5 * (turn.min() + turn.max())))
        half = 0.5 * float(turn.max() - turn.min())
    if near and not (full and paths._grooved(ob, origin + axis * at, size + cable_r, cable_r)):
        q = np.asarray(near[0], dtype=float)
        if len(near) > 1:
            d = np.asarray(near[1], dtype=float) - q
            n2 = float(d @ d)
            if n2 > 1e-12:
                q = q + d * min(max(float((origin + axis * at - q) @ d) / n2, 0.0), 1.0)
        room = min(cable_r, 0.5 * (hi - lo))
        at = min(max(float((q - origin) @ axis), lo + room), hi - room)
    out_dir = only if only is not None else L.unit(np.cross(axis, (0.0, 1.0, 0.0) if abs(axis[1]) < 0.9
                                                            else (0.0, 0.0, 1.0)))
    row = paths._wheel_at(scene, ob, origin + axis * at + out_dir * size, cable_r)
    return {"centre": row["centre"], "axis": row["axis"], "radius": row["radius"], "only": only, "half": half,
            "surface": max(row["radius"] - cable_r, 1e-6)}


def rollers_of(scene, tens, before, cable_r: float) -> list:
    """The tensioner's own cable rollers, [(part, its top)] in the order a cable from ``before`` meets them. Coming from
    far beside it (a carousel's middle) the way through it is one of its own box's long ways, not the way to
    ``before``: ``drawn.tensioner_rollers`` is asked along those."""
    inside = _meshes_below(tens)
    if not inside:
        return []
    got = drawn.tensioner_rollers(scene, inside[0], before, cable_r)
    if len(got) > 1:
        return got
    m = tens.matrix_world.to_3x3()
    mid = _middle(tens)
    best = got
    for k in (0, 1):
        d = np.asarray(m.col[k].normalized(), dtype=float)
        if float((np.asarray(before, dtype=float) - mid) @ d) < 0.0:
            d = -d
        there = drawn.tensioner_rollers(scene, inside[0], mid + d * 100.0, cable_r)
        if len(there) > len(best):
            best = there
    return best


def _track_in(scene, tens):
    """A made track's link in this tensioner, or None."""
    from . import tracks
    if not len(scene.fresing.tracks):
        return None
    made = {o.name for o in tracks.track_parts(scene)}
    return next((o for o in _meshes_below(tens) if o.name in made and grips.is_track_part(scene, o)), None)


def _coil_shape(ob) -> dict:
    """A coil's or drum's numbers in the world: axis point and way (up for a carousel), top, radii, height."""
    c, d, _reach = drawn._round_about(ob)
    ax = np.asarray(d, dtype=float) * (-1.0 if d[2] < 0.0 else 1.0)
    v = paths._at(paths._world(ob), paths.flex._mesh_arrays(ob.data)[0]) - np.asarray(c, dtype=float)
    t = v @ ax
    rho = np.linalg.norm(v - np.outer(t, ax), axis=1)
    return {"origin": np.asarray(c, dtype=float), "axis": ax, "top": float(t.max()), "low": float(t.min()),
            "r_in": float(rho.min()), "r_out": float(rho.max()), "height": float(t.max() - t.min())}


def expand(scene, p: Plan) -> dict:
    """The rows as ``paths.draw_cable`` takes them: {"start", "wheels", "end", "owners"} – ``owners`` = the row of every
    wheel in ``wheels``; "starts": other ways round a drum to try. Raises LayFault."""
    rows, r = p.rows, 0.5 * p.diameter
    fault = L.list_fault(rows)
    if fault is not None:
        raise LayFault(fault)
    obs = [part_of(scene, row) if row.kind != L.SEA else None for row in rows]
    for i, (row, ob) in enumerate(zip(rows, obs)):
        if ob is None and row.kind != L.SEA:
            raise LayFault(L.Fault(f"'{row.name}' (row {i + 1}) is not in the model any more: remove the row.", (i,)))
    first = rows[0]
    s_ob = obs[0]
    begin = paths._route_world(s_ob, first.point) if first.point is not None else _middle(s_ob)
    # what each row carries the cable on: known points first
    items, before = [], begin                       # [row index, part, flip, the wheel or None, the point or None, side]
    for i in range(1, len(rows)):
        row, ob = rows[i], obs[i]
        if row.kind in L.ENDS:
            continue
        if row.kind == L.TENSIONER:
            link = _track_in(scene, ob)
            if link is not None:
                try:
                    entry, exit_, ins, outs = grips.route_station(scene, link, before, r)
                except ValueError as exc:
                    raise LayFault(L.Fault(str(exc), (i,))) from None
                last = i == len(rows) - 1
                if not last:
                    items += [[i, o, False, None, np.asarray(h, dtype=float), 0] for o, h in ins]
                items.append([i, link, False, None, 0.5 * (np.asarray(entry) + np.asarray(exit_)), 0])
                if not last:
                    items += [[i, o, False, None, np.asarray(h, dtype=float), 0] for o, h in outs]
                before = np.asarray(exit_, dtype=float)
                continue
            got = rollers_of(scene, ob, before, r)
            if not got:
                raise LayFault(L.Fault(f"'{row.name}' has no cable rollers between its tracks that the app can find. Remove "
                                       "it and add each roller the cable runs over.", (i,)))
            items += [[i, o, False, None, np.asarray(h, dtype=float), 0] for o, h in got]
            before = items[-1][4]
            continue
        point = paths._route_world(ob, row.hit) if row.hit is not None else None
        items.append([i, ob, row.flip, None, point, row.side])
        before = point if point is not None else _middle(ob)
    end_row = rows[-1] if rows[-1].kind == L.END else None
    end = _spot_of(obs[-1], end_row) if end_row is not None else None
    # the rows picked by name: where along its axis, then on which side
    known = [None if it[4] is None else it[4] for it in items]
    for k, it in enumerate(items):
        if it[4] is not None:
            it[3] = {"centre": it[4], "axis": np.array((0.0, 1.0, 0.0)), "radius": r, "at": it[4]}
            continue
        a = next((known[j] for j in range(k - 1, -1, -1) if known[j] is not None),
                 begin if first.point is not None else None)
        b = next((known[j] for j in range(k + 1, len(items)) if known[j] is not None),
                 np.asarray(end["point"]) if end is not None else None)
        try:
            it[3] = _wheel(scene, it[1], r, [q for q in (a, b) if q is not None])
        except paths.PathError as exc:
            raise LayFault(L.Fault(str(exc), (it[0],))) from None
        it[3]["at"] = None
    start, others = _start(scene, p, s_ob, items, end)
    begin = np.asarray(start["hit"], dtype=float)
    pts = L.sides(begin, [it[3] for it in items], end["point"] if end is not None else None)
    for k, (it, q) in enumerate(zip(items, pts)):
        if it[4] is not None:
            continue
        if it[5]:                                   # the side is the cable's own
            a = pts[k - 1] if k else begin
            b = pts[k + 1] if k + 1 < len(pts) else (np.asarray(end["point"]) if end is not None else None)
            h = (b if b is not None else it[3]["centre"]) - a
            q = L.side_point(it[3]["centre"], it[3]["axis"], it[3]["radius"], it[5], h)
        c = it[3]["centre"]
        it[4] = c + (q - c) / max(it[3]["radius"], 1e-9) * it[3]["surface"]
    wheels = [(it[1], it[4], bool(it[2])) for it in items]
    return {"start": start, "wheels": wheels, "end": end, "owners": [it[0] for it in items], "starts": others}


def _start(scene, p: Plan, ob, items: list, end) -> tuple:
    """The start's spot, and the other way round a drum. A carousel picked by name: at the turn that lies straight
    under the first station. Raises LayFault."""
    row = p.rows[0]
    r = 0.5 * p.diameter
    if row.point is not None:
        return _spot_of(ob, row), []
    if row.kind != L.SPOOL:
        raise LayFault(L.Fault(f"Click the place on '{row.name}' where the cable starts: Pick in the view.", (0,)))
    if not items:
        raise LayFault(L.Fault("Add the station the cable runs over after its start.", (0,), wait=True))
    c = _coil_shape(ob)
    k = items[0]
    if k[3].get("at") is not None:                  # (a click or a tensioner's roller: its own axis)
        try:
            w = paths._wheel_at(scene, k[1], k[4], r) if not grips.is_track_part(scene, k[1]) else None
        except paths.PathError:
            w = None
        towards, axis = (w["centre"], w["axis"]) if w is not None else (k[4], None)
    else:
        towards, axis = k[3]["centre"], k[3]["axis"]
    if axis is None:
        axis = np.cross(c["axis"], L.unit(np.asarray(towards) - c["origin"]))
    if not row.drum:
        got = L.carousel_leave(c["origin"], c["axis"], c["top"], c["r_in"], c["r_out"], towards, axis, r)
        if got is None:
            first = p.rows[k[0]]
            raise LayFault(L.Fault(
                f"The cable cannot come straight off '{row.name}' to '{first.name}': no turn of the coil lies in line with "
                "it. Pick row 1 and click the turn it comes off: Pick in the view.", (0, k[0])))
        pt = got[0]
        return {"part": ob, "point": pt, "hit": pt, "dir": c["axis"], "round": False, "flip": row.flip,
                "diameter": 0.0}, []
    # a drum lying down: on its barrel where the first station's plane crosses it, over or under
    at = float((np.asarray(towards, dtype=float) - c["origin"]) @ c["axis"])
    at = min(max(at, c["low"] + r), c["top"] - r)
    o = c["origin"] + c["axis"] * at
    out = np.cross(c["axis"], L.unit(np.asarray(towards, dtype=float) - o))
    out = L.unit(out)
    spots = []
    for sign in (1.0, -1.0):
        q = o + out * sign * c["r_out"]
        spots.append({"part": ob, "point": q, "hit": q, "dir": out * sign, "round": True, "flip": row.flip,
                      "diameter": 2.0 * c["r_out"]})
    return spots[0], spots[1:]


# ---------------------------------------------------------------------------------------------------------------------
# the check
# ---------------------------------------------------------------------------------------------------------------------

def _key(scene, p: Plan) -> tuple:
    """What the check was worked out from: the rows, the numbers and where the rows' parts are."""
    where = []
    for row in p.rows:
        ob = scene.objects.get(row.part) if row.part else None
        where.append(None if ob is None else tuple(round(v, 6) for col in ob.matrix_world for v in col))
    return (tuple((r.kind, r.part, r.hit, r.point, r.side, r.flip) for r in p.rows), round(p.diameter, 7),
            round(p.depth, 5), round(p.layback, 5), len(scene.fresing.tracks), tuple(where))


def check(scene, p: Plan | None = None, fresh: bool = False) -> Check:
    """The last check, worked out again when the list, a number or a listed part's place changed."""
    p = p if p is not None else plan(scene)
    key = _key(scene, p)
    if fresh or p.check is None or p.check_key != key:
        with tree_maps.operation(reads=True):                 # (one map of the file for the whole check)
            p.check, p.check_key = _check(scene, p), key
    return p.check


def _min_bend(scene, p: Plan) -> float:
    from . import paths_sea
    item = paths.find(scene, p.cable) if p.cable else None
    if item is not None and abs(float(item.diameter) - p.diameter) < 1e-7:
        return float(paths_sea.min_bend(item))
    return float(paths_sea.C.MBR_DIAMETERS * p.diameter)


def _check(scene, p: Plan) -> Check:
    STATS["checks"] += 1
    item = paths.find(scene, p.cable) if p.cable else None
    if item is not None and not p.route:
        return _of_cable(scene, p, item)
    out = Check()
    reel = part_of(scene, p.rows[0]) if p.rows and p.rows[0].kind == L.SPOOL else None
    if reel is not None:
        out.reel = _reel(scene, p, reel)
    try:
        ex = expand(scene, p)
        if reel is not None:
            out.reel = _reel(scene, p, reel, ex["start"]["hit"])
        path, rows, on_drum, ex = _laid(scene, p, ex)
    except LayFault as exc:
        out.fault = exc.fault
        return out
    owners = _owners(rows, on_drum, ex)
    starts = [float(path.s[int(path.first[i])]) for i in range(len(rows))] if len(path.first) == len(rows) else []
    r = 0.5 * p.diameter
    limit = _min_bend(scene, p)
    for i, w in enumerate(rows):                    # (the straight ones carry it, they do not bend it)
        if i < len(path.wrap) and float(path.wrap[i]) >= math.radians(1.0) and not (i == 0 and on_drum):
            k = owners[i]
            out.bends[k] = min(out.bends.get(k, math.inf), float(w["radius"]))
    if on_drum:
        shape = _coil_shape(rows[0]["part"])
        out.bends[0] = shape["r_in"] + r if not p.rows[0].drum else float(rows[0]["radius"])
    from ..core import lay_line
    out.low = [(k, p.rows[k].name) for k in sorted(out.bends) if bool(lay_line.under(out.bends[k], limit))]
    wrap = 0.0                                      # m of the drawn line that still lie on the coil or drum: they are
    if on_drum:                                     # the reel's, as they are once the cable is made
        k = int(path.first[0]) + max(1, int(path.counts[0])) - 1
        wrap = float(path.s[min(k, len(path.s) - 1)])
    out.length = float(path.s[-1]) - wrap
    clicked = paths.route_clicked(rows, ex["start"]["part"], (ex["end"] or {}).get("part"), on_drum)
    cut = paths.cuts_into(scene, path, rows, clicked, r, paths.route_mounts(rows, path), free_end=ex["end"] is None)
    if cut is not None:
        out.fault = _cut_fault(p, cut, starts, owners, rows)
        return out
    if p.rows[-1].kind == L.SEA:
        deck, out.sea = _into_sea(scene, p, path, rows)
        out.length = deck - wrap
    return out


def _of_cable(scene, p: Plan, item) -> Check:
    """A cable whose list was not changed here: its own numbers and its own state."""
    from ..core import lay_line
    out = Check(length=float(item.length))
    first = part_of(scene, p.rows[0]) if p.rows and p.rows[0].kind == L.SPOOL else None
    if first is not None:
        out.reel = _reel(scene, p, first)
        c = _coil_shape(first)
        out.bends[0] = (c["r_in"] if not p.rows[0].drum else c["r_out"]) + 0.5 * p.diameter
    where = _rows_by_part(scene, p)
    for c in item.contacts:
        if c.kind in paths.SHAPING and c.part is not None and float(c.wrap) >= math.radians(1.0):
            k = where.get(c.part.name)
            if k is not None and k != SECOND:           # (the quadrant's bend is the pose's: ``station_numbers``)
                out.bends[k] = min(out.bends.get(k, math.inf), float(paths.radius_of(item, c)))
    limit = _min_bend(scene, p)
    out.low = [(k, p.rows[k].name) for k in sorted(out.bends) if bool(lay_line.under(out.bends[k], limit))]
    text, level = paths.status(scene, item)
    if level == "ERROR":
        out.fault = L.Fault(f"The cable: {text}", tuple(i for i, row in enumerate(p.rows) if f"'{row.name}'" in text)[:2])
    return out


def _rows_by_part(scene, p: Plan) -> dict:
    """{object name: the row it belongs to} – a tensioner's parts are its row."""
    out = {}
    for i, row in enumerate(p.rows):
        ob = scene.objects.get(row.part) if row.part else None
        if ob is not None:
            for o in (_meshes_below(ob) if ob.type != "MESH" else [ob]):
                out[o.name] = i
    if p.second is not None and p.second.on:
        out[p.second.part] = SECOND
    return out


def _owners(rows: list, on_drum: bool, ex: dict) -> list:
    """The list's row of every wheel of the route (the start's drum first; a tensioner's rollers are its row)."""
    owners, wheels = [], [(ob, k) for (ob, _h, _f), k in zip(ex["wheels"], ex["owners"])]
    at = 0
    for i, w in enumerate(rows):
        if i == 0 and on_drum:
            owners.append(0)
            continue
        j = next((j for j in range(at, len(wheels)) if wheels[j][0] == w["part"]), None)
        if j is None:                               # (a tensioner's roller the route put in itself: its track's row)
            owners.append(owners[-1] if owners else (wheels[0][1] if wheels else 0))
            continue
        owners.append(wheels[j][1])
        at = j + 1
    return owners


def _laid(scene, p: Plan, ex: dict) -> tuple:
    """(the path, its wheels, starts on a drum, the route used): ``paths._lay`` of the rows – the shorter way round a
    drum. Raises LayFault."""
    r, best, why = 0.5 * p.diameter, None, None
    for start in [ex["start"]] + list(ex["starts"]):
        try:
            path, rows, on = paths._lay(scene, start, ex["wheels"], ex["end"], r)
        except paths.PathError as exc:
            why = why or exc
            continue
        if best is None or float(path.s[-1]) < float(best[0].s[-1]):
            best = (path, rows, on, dict(ex, start=start))
    if best is None:
        raise LayFault(_refused(p, str(why), ex))
    return best


def _refused(p: Plan, why: str, ex: dict) -> L.Fault:
    """A refusal of the solver ("contact 3 …") between the rows it is about."""
    names, n = {}, 1
    if p.rows[0].kind == L.SPOOL:
        names[n] = (0, p.rows[0].name)
        n += 1
    for (ob, _h, _f), k in zip(ex["wheels"], ex["owners"]):
        if ob.get("fr_track_role") is None:
            names[n] = (k, name_of(ob) if p.rows[k].kind == L.TENSIONER else p.rows[k].name)
            n += 1
    text, marks = L.contact_words(why, names)
    if len(marks) == 1:                             # the wheel and what comes before it
        k = marks[0]
        marks = (k - 1, k) if k > 0 else (0, min(1, len(p.rows) - 1))
    if not marks:
        marks = tuple(i for i, row in enumerate(p.rows) if f"'{row.name}'" in why)[:2]
    return L.Fault(text, marks)


def _cut_fault(p: Plan, cut: tuple, starts: list, owners: list, rows: list) -> L.Fault:
    """A route through a part that is not in the list: between which rows, and the station that puts it right."""
    ob, depth, s = cut
    marks = L.between(starts, owners, s, len(p.rows))
    before = max((x for x in starts if x <= s), default=0.0)
    tens = paths._tensioner_of(ob)
    home = tens if tens is not None else paths._home_of(ob)
    hname = name_of(home) if home is not None else ""
    flipped = next((p.rows[k].name for k in marks if p.rows[k].flip), "")
    if tens is not None:
        there = next((i for i, row in enumerate(p.rows) if row.part == tens.name), None)
        if there is not None and there not in marks and p.rows[there].kind == L.TENSIONER:
            text = L.cut_words(depth, s - before, name_of(ob), hname, p.rows, marks, True, flipped)
            text = text.split(" Add '")[0] + f" '{hname}' is row {there + 1}: move it there."
            return L.Fault(text, marks)
    text = L.cut_words(depth, s - before, name_of(ob), hname, p.rows, marks, tens is not None, flipped)
    add = (tens.name, hname, marks[0] + 1) if tens is not None and not flipped else None
    return L.Fault(text, marks, add)


def _into_sea(scene, p: Plan, path, rows: list) -> tuple:
    """(m of cable on deck to where it leaves the last wheel, m from there down and along the seabed)."""
    from ..core import catenary as C
    from . import paths_sea
    k = int(path.first[-1])
    n = max(1, int(path.counts[-1]))
    pts, s = np.asarray(path.points, dtype=float), np.asarray(path.s, dtype=float)
    item = paths.find(scene, p.cable) if p.cable else None
    laid = float(item.sea_laid) if item is not None else SEA_LAID
    zb = paths_sea.waterline(scene) - p.depth
    best = None
    for j in range(k, min(k + n, len(pts))):        # where the hanging cable is tangent to the last wheel
        h = float(pts[j][2]) - zb
        if h <= 0.01 or p.layback <= 0.0:
            break
        a = float(C.a_for_span(p.layback, h))
        steep = math.atan(math.sqrt(max((h / a + 1.0) ** 2 - 1.0, 0.0)))
        d = pts[min(j + 1, len(pts) - 1)] - pts[max(j - 1, 0)]
        down = math.atan2(-float(d[2]), math.hypot(float(d[0]), float(d[1])))
        if best is None or abs(down - steep) < best[0]:
            best = (abs(down - steep), float(s[j]), float(C.suspended(a, h)))
    if best is None:
        return float(s[k + n - 1]) if k + n - 1 < len(s) else float(s[-1]), 0.0
    return best[1], best[2] + laid


SEA_LAID = 60.0                         # m: a new cable's length on the seabed (``FRCable.sea_laid``'s default)


def _reel(scene, p: Plan, ob, leaves=None) -> float | None:
    """The metres the reel holds: the made cable's own wound length, else the coil drawn in the model up to where the
    cable ``leaves`` it (a point). A drum's wire drawn as no solid of its own gives none."""
    item = paths.find(scene, p.cable) if p.cable else None
    sp = spool.of_cable(scene, item) if item is not None else None
    if sp is not None and ob in (sp.coil, sp.part) and float(sp.wound) > 0.0:
        return float(sp.wound)
    if not spool._is_coil(ob) or drawn._round_about(ob) is None:
        return None
    c = _coil_shape(ob)
    rho = None
    if leaves is not None and not p.rows[0].drum:
        v = np.asarray(leaves, dtype=float) - c["origin"]
        rho = float(np.linalg.norm(v - c["axis"] * float(v @ c["axis"])))
    return L.coil_length(c["r_in"], c["r_out"], c["height"], p.diameter, rho, p.rows[0].drum) or None


# ---------------------------------------------------------------------------------------------------------------------
# finding the stations
# ---------------------------------------------------------------------------------------------------------------------

def find(scene, diameter: float) -> L.Found:
    """``_find`` with one map of the file."""
    with tree_maps.operation(reads=True):
        return _find(scene, diameter)


def _find(scene, diameter: float) -> L.Found:
    """What the app is sure of on this model, start to sea (see the top of this file). The sea is proposed only when
    the project has one and the line ends on a chute."""
    r = 0.5 * float(diameter)
    out = L.Found()
    maybe, tens = [], {}
    big = 2.0 * r
    for ob in build.iter_parts(scene):              # one pass: what could carry a cable
        if ob.get(build.PROP_EXCLUDED) or ob.data is None or drawn.is_drawn(ob) or not round_parts.has_axis(ob) \
                or max(ob.dimensions) < big:
            continue
        t = paths._tensioner_of(ob)
        if t is not None:
            tens[t.name] = t
        else:
            maybe.append(ob)
    coils = [ob for ob in maybe if is_coil(ob)]
    said = [name_of(ob) for ob in maybe if any(w in name_of(ob).upper() for w in NEEDS_HAND)
            and not name_of(ob).upper().endswith(NOT_ITSELF)]
    if len(coils) > 1:
        out.note = f"{plural(len(coils), 'carousel')} found: add the one the cable starts on, then press Find stations again."
        chosen = _chosen_start(scene)
        coils = [ob for ob in coils if ob == chosen]
    if not coils:
        out.note = out.note or ("No carousel found: a part called a coil in something called a carousel. Add the "
                                "part the cable starts on.")
        return out
    coil = coils[0]
    shape = _coil_shape(coil)
    leave = shape["origin"] + shape["axis"] * (shape["top"] - r)
    grip, tops = [], []
    for t in tens.values():
        got = rollers_of(scene, t, leave, r)
        faces = [(np.asarray(h, dtype=float), np.asarray(h, dtype=float) - np.asarray(drawn._round_about(o)[0], dtype=float))
                 for o, h in got]
        if len(got) > 1:
            grip.append((t, faces))
            tops.append([(h, _flat(o, n)) for (h, n), (o, _h) in zip(faces, got)])
    out.rows = [station(scene, coil, r)]
    out.sure = True
    line = L.common_line(tops, r, leave) if tops else None
    if line is None:
        out.note = ("The tensioners do not lie on one line: add the stations of your line by hand." if tops else
                    "No tensioner with cable rollers found, so there is no line to follow: add the stations by hand.")
        return out
    grip.sort(key=lambda g: line.at(np.mean([h for h, _n in g[1]], axis=0)))
    first = min(line.at(h) for _t, f in grip for h, _n in f)
    placed = [(line.at(np.mean([h for h, _n in f], axis=0)), _row(L.TENSIONER, t)) for t, f in grip]
    guides = []
    for ob in maybe:
        if ob == coil or paths._carousel_named(ob):
            continue
        lo, hi = _box(ob, 4.0 * r)                  # (cheap first: a part's axis costs a hundred times more)
        got = None
        if L.line_meets_box(line, lo, hi):
            try:
                got = _on(scene, ob, line, r)
            except paths.PathError:
                continue
        if got is not None:
            placed.append((got[0], _row(got[1], ob)))
        elif L.plane_meets_box(leave, shape["axis"], lo, hi):
            g = _guide(scene, ob, line, shape, first, r)
            if g is not None:
                guides.append((g, ob))
    if len(guides) == 1:
        placed.append((guides[0][0], _row(L.SHEAVE, guides[0][1])))
    elif len(guides) > 1:
        out.note = f"{plural(len(guides), 'sheave')} could bring the cable up from the carousel: add the right one."
    placed.sort(key=lambda x: x[0])
    kept = []
    for at, row in placed:                          # (one part per axis: a sheave, not the pin through it)
        if not any(abs(at - a) < 0.01 and k.kind != L.TENSIONER for a, k in kept):
            kept.append((at, row))
    out.rows += [row for _at, row in kept]
    if out.rows[-1].kind == L.CHUTE and _has_sea(scene):
        out.rows.append(sea_row())
    if out.rows[-1].kind != L.TENSIONER:            # (a line that ends on something the cable hangs from)
        out.second = _find_second(scene, maybe, {row.part for row in out.rows}, r)
    if out.second is not None:
        said = [n for n in said if n != out.second.name]
        out.note = (out.note + " " if out.note else "") + \
            f"'{out.second.name}' is not on this line: it can take the cable's second end."
    if said:
        extra = " and ".join(f"'{n}'" for n in dict.fromkeys(said))
        out.note = (out.note + " " if out.note else "") + f"Not added: {extra} – the line does not run over it."
    return out


def _quadrant_named(ob) -> bool:
    up = name_of(ob).upper()
    return any(w in up for w in QUADRANT_WORDS) and not up.endswith(NOT_ITSELF)


def _find_second(scene, maybe: list, taken: set, r: float) -> L.Row | None:
    """The part called a quadrant with a round face the cable can lie on, the biggest one: proposed, not ticked."""
    best = None
    for ob in maybe:
        if ob.name in taken or not _quadrant_named(ob):
            continue
        try:
            w = _wheel(scene, ob, r)
        except paths.PathError:
            continue
        if w["only"] is not None and w["half"] < _round_at():
            continue
        if best is None or w["radius"] > best[0]:
            best = (float(w["radius"]), ob)
    return _row(L.SECOND, best[1], on=False) if best is not None else None


def _round_at() -> float:
    from . import second_end
    return second_end.ROUND_AT


def _box(ob, room: float) -> tuple:
    """The part's box in the world (lowest, highest corner), grown by ``room``."""
    c = paths._at(paths._world(ob), np.array([tuple(v) for v in ob.bound_box], dtype=float))
    return c.min(axis=0) - room, c.max(axis=0) + room


def _chosen_start(scene):
    p = plan(scene)
    return part_of(scene, p.rows[0]) if p.rows and p.rows[0].kind == L.SPOOL else None


def _flat(ob, n) -> np.ndarray:
    """``n`` without its part along the roller's axis."""
    _c, d, _reach = drawn._round_about(ob)
    d = np.asarray(d, dtype=float)
    return n - d * float(n @ d)


def _on(scene, ob, line: L.Line, r: float):
    """(where along the line, its kind) when ``ob`` carries the cable on the tensioners' line, else None."""
    got = paths._axis_k(ob, None)
    if got is None:
        return None
    e, k = got
    w = paths._world(ob)
    o, ax = paths._at(w, e.axes[k, :3]), L.unit(w[:3, :3] @ e.d[k])
    if abs(float(ax @ line.dir)) > 0.02:
        return None                                 # (cheap first: most round parts stand or lie along the line)
    t = (paths._at(w, paths.flex._mesh_arrays(ob.data)[0]) - o) @ ax
    mid, length = o + ax * 0.5 * float(t.min() + t.max()), float(t.max() - t.min())
    v = -line.off(mid)
    along = float(v @ ax)
    gap = v - ax * along
    dist = float(np.linalg.norm(gap))
    if abs(along) > 0.5 * length or dist < 2.0 * r:
        return None
    full = drawn._round_about(ob) is not None
    if not full:                                    # a chute: its surface must be there, towards the line
        only = _wheel(scene, ob, r)["only"]
        if float(only @ (gap / dist)) <= 0.0:
            return None
    row = paths._wheel_at(scene, ob, mid + ax * along + gap / dist * (dist - r), r)
    if not L.on_line(line, mid, ax, float(row["radius"]) - r, length, r):
        return None
    return line.at(mid), (_wheel_kind(ob, r) if full else L.CHUTE)


def _guide(scene, ob, line: L.Line, coil: dict, first: float, r: float):
    """Where along the line the sheave stands that takes the cable from the coil's top turn up (or down) to the line:
    a grooved wheel before the first tensioner, square to the line, in line with it and with a turn of the coil, its
    rim level with the cable that comes off. None: not such a sheave."""
    a = drawn._round_about(ob)
    if a is None:
        return None
    c, d, _reach = (np.asarray(x, dtype=float) for x in a)
    if abs(float(d @ line.dir)) > 0.02 or line.at(c) > first:
        return None
    if abs(float((c - line.point) @ d)) > 2.0 * r or not _wheel_kind(ob, r) == L.SHEAVE:
        return None
    w = _wheel(scene, ob, r)
    if L.carousel_leave(coil["origin"], coil["axis"], coil["top"], coil["r_in"], coil["r_out"], w["centre"], w["axis"],
                        r) is None:
        return None
    level = float((w["centre"] - coil["origin"]) @ coil["axis"]) - (coil["top"] - r)
    return line.at(c) if abs(abs(level) - w["radius"]) <= 0.25 * r else None


def _has_sea(scene) -> bool:
    return any(ob.get("fr_env") == "sea" for ob in scene.objects)


def sea_row() -> L.Row:
    return L.Row(L.SEA, "Into the sea")


# ---------------------------------------------------------------------------------------------------------------------
# an existing cable -> its list
# ---------------------------------------------------------------------------------------------------------------------

def fill(scene, item) -> Plan:
    """The list of a cable that is there: see the top of this file."""
    p = Plan(name=item.name, cable=item.name, diameter=float(item.diameter), drawn=bool(item.drawn), sig=_sig(item))
    if float(item.sea_layback) > 0.0:
        p.layback = float(item.sea_layback)
    from . import paths_sea
    if item.b_kind == "SEA":
        p.depth = float(paths_sea.depth(scene, item))
    elif float(item.sea_depth) > 0.0:
        p.depth = float(item.sea_depth)
    raw = item.get(paths.ROUTE) if item.drawn else None
    want = {c.part_uid for c in item.contacts if c.part_uid}
    data = None
    if raw:
        data = json.loads(raw)
        want |= {w["uid"] for w in data["wheels"]} | {data["start"]["uid"]} | ({data["end"]["uid"]} if data.get("end")
                                                                               else set())
    by_uid = {o.get(build.PROP_UID): o for o in scene.objects if o.get(build.PROP_UID) in want}
    rows = [_start_of(scene, item, data, by_uid)]
    k2 = second_index(item)
    if k2 >= 0 and item.contacts[k2].part is not None:
        p.second = _row(L.SECOND, item.contacts[k2].part)
    contacts = [c for i, c in enumerate(item.contacts) if c.kind in RUNS_OVER and i != k2]
    if data is not None:
        gone = {r.get("uid") for r in paths.removed_of(item)}
        by_part = {c.part_uid: c for c in contacts if c.part_uid}
        order = []
        for w in data["wheels"]:
            ob = by_uid.get(w["uid"])
            if ob is None or w["uid"] in gone or (item.a_kind == "SPOOL" and w["uid"] == data["start"]["uid"]):
                continue
            c = by_part.get(w["uid"])
            row = _contact_row(ob, 0.5 * p.diameter, None)
            if c is not None and c.user:                    # flipped or set by hand: the cable's own side
                row.side = int(c.side)
            else:
                row.hit, row.flip = tuple(w["hit"]), bool(w["flip"])
            order.append((float(c.s) if c is not None else None, row, ob))
        have = {w["uid"] for w in data["wheels"]}
        have.add(data["start"]["uid"])
        for c in contacts:          # added by hand, or run over without being clicked: at its place along the cable
            if c.part is not None and c.part_uid not in have and by_uid.get(c.part_uid) is not None \
                    and not _on_start(rows[0], c):
                k = next((i for i, o in enumerate(order) if o[0] is not None and o[0] > c.s), len(order))
                order.insert(k, (float(c.s), _contact_row(c.part, 0.5 * p.diameter, c), c.part))
        mids = order
    else:
        mids = [(float(c.s), _contact_row(c.part, 0.5 * p.diameter, c), c.part) for c in contacts if c.part is not None
                and not _on_start(rows[0], c)]
    rows += _tensioners(scene, mids)
    if item.b_kind == "SEA":
        rows.append(sea_row())
    elif data is not None and data.get("end") and by_uid.get(data["end"]["uid"]) is not None:
        rows.append(_kept_spot(_row(L.END, by_uid[data["end"]["uid"]]), data["end"]))
    elif data is None and item.b_kind == "FIXED" and paths._alive(scene, item.b_part) and not item.b_free_end:
        rows.append(L.Row(L.END, name_of(item.b_part), part=item.b_part.name,
                          uid=str(item.b_part.get(build.PROP_UID, "") or "")))
    p.rows = rows
    return p


def second_index(item) -> int:
    """The place in ``item.contacts`` of the second end's quadrant (-1: none): the last wheel, added by hand and only
    reached later (``second_end.add_later``), never one the route was drawn over."""
    at = [i for i, c in enumerate(item.contacts) if c.kind in paths.SHAPING]
    if len(at) < 2:
        return -1
    c = item.contacts[at[-1]]
    if not (c.user and paths.reaches_later(c)):
        return -1
    raw = item.get(paths.ROUTE) if item.drawn else None
    if raw and c.part_uid in {w["uid"] for w in json.loads(raw)["wheels"]}:
        return -1
    return at[-1]


def _on_start(first: L.Row, c) -> bool:
    return first.kind == L.SPOOL and c.part is not None and c.part.name == first.part


def _kept_spot(row: L.Row, d: dict) -> L.Row:
    row.point, row.dir, row.hit = tuple(d["point"]), tuple(d["dir"]), tuple(d["hit"])
    row.round, row.flip, row.diameter = bool(d["round"]), bool(d["flip"]), float(d["diameter"])
    return row


def _start_of(scene, item, data, by_uid) -> L.Row:
    sp = spool.of_cable(scene, item) if item.a_kind == "SPOOL" else None
    if data is not None and by_uid.get(data["start"]["uid"]) is not None:
        ob = by_uid[data["start"]["uid"]]
        about = drawn._round_about(ob) if round_parts.has_axis(ob) else None
        on = sp is not None or (about is not None and _starts_cable(ob))
        return _kept_spot(_row(L.SPOOL if on else L.START, ob, drum=bool(on and about is not None
                                                                         and not _upright(about[1]))), data["start"])
    if sp is not None:
        ob = sp.coil if paths._alive(scene, sp.coil) else sp.part
        if paths._alive(scene, ob):
            return _row(L.SPOOL, ob, drum=sp.kind == "DRUM")
    ob = item.a_part if paths._alive(scene, item.a_part) else None
    if ob is None:
        return L.Row(L.START, "Free end")
    return L.Row(L.START, name_of(ob), part=ob.name, uid=str(ob.get(build.PROP_UID, "") or ""))


def _contact_row(ob, cable_r: float, c) -> L.Row:
    if c is not None:
        kind = {"CHUTE": L.CHUTE}.get(c.kind) or _wheel_kind(ob, cable_r)
        return _row(kind, ob, side=int(c.side))
    return _row(_wheel_kind(ob, cable_r), ob)


def _tensioners(scene, mids: list) -> list:
    """The rows in order; the cable rollers of one tensioner, all there one after the other, become its one row."""
    out, i = [], 0
    while i < len(mids):
        _s, row, ob = mids[i]
        tens = paths._tensioner_of(ob)
        j = i
        while tens is not None and j < len(mids) and paths._tensioner_of(mids[j][2]) == tens:
            j += 1
        if tens is not None:
            before = _middle(mids[i - 1][2]) if i else np.asarray(ob.matrix_world.translation) + 1e3
            got = {o.name for o, _h in rollers_of(scene, tens, before, 0.5 * paths.DRAWN_DIAMETER)}
            if got and got == {m[2].name for m in mids[i:j] if not grips.is_track_part(scene, m[2])}:
                out.append(_row(L.TENSIONER, tens))
                i = j
                continue
            if any(grips.is_track_part(scene, m[2]) for m in mids[i:j]):
                out.append(_row(L.TENSIONER, tens))
                i = j
                continue
        out.append(row)
        i += 1
    return out


# ---------------------------------------------------------------------------------------------------------------------
# what 0532d says at each station
# ---------------------------------------------------------------------------------------------------------------------

def station_numbers(scene, p: Plan) -> dict:
    """{row: {"r": the bend (m) or None, "low": tighter than its smallest bend, "pull": kN or None}} – the made cable's
    own (task 0532d) while its list was not changed here; else the bends of the route as checked, no pulls."""
    got = p.check if p.check is not None else check(scene, p)
    low = {k for k, _n in got.low}
    out = {k: {"r": r, "low": k in low, "pull": None} for k, r in got.bends.items()}
    item = paths.find(scene, p.cable) if p.cable else None
    if item is None or p.route:
        return out
    from . import lay_stations, second_end
    now = (lay_stations.now(scene, item) or {}).get("stations") or []
    if not now:
        return out
    by_part = _rows_by_part(scene, p)
    of = _contacts_of(item, now)
    state = second_end.state(scene, item)
    if state in ("OFF", "HELD"):                    # what the end has run past: nothing of the cable is there
        there = {by_part.get(c.part.name) for n, c in of.items() if c.part is not None and
                 not (now[n]["kind"] in paths.SHAPING and now[n].get("r") is None and now[n].get("pull") is None)}
        if any(st["kind"] == "SPOOL" for st in now):
            there.add(0)
        if state == "HELD":                         # (the end lies on the quadrant)
            there = {SECOND}
        for i in {0} | {by_part.get(c.part.name) for c in item.contacts if c.part is not None}:
            if i is not None and i not in there:
                out[i] = {"r": None, "low": False, "pull": None, "passed": True}
    for n, st in enumerate(now):
        kind = st["kind"]
        if kind == "SPOOL":
            i = 0
        elif kind in paths.SHAPING:
            c = of.get(n)
            i = by_part.get(c.part.name) if c is not None and c.part is not None else None
            if i == SECOND and st.get("r") is None:
                continue                            # (the cable does not reach the quadrant yet)
        elif kind == "TDP":
            i = len(p.rows) - 1 if p.rows[-1].kind == L.SEA else None
        else:
            continue
        if i is None or out.get(i, {}).get("passed"):
            continue
        d = out.setdefault(i, {"r": None, "low": False, "pull": None})
        if st.get("r") is not None and (d["r"] is None or st["r"] <= d["r"] or kind in ("SPOOL", "TDP")):
            d["r"] = float(st["r"])
        d["low"] = d["low"] or bool(st.get("low"))
        if st.get("pull") is not None and p.rows[-1].kind == L.SEA:
            d["pull"] = float(st["pull"]) if d["pull"] is None else max(d["pull"], float(st["pull"]))
    return out


def _contacts_of(item, now: list) -> dict:
    """{place in ``now``: the contact that station is}. Read from the sea back: the stations the second end has passed
    leave the table from its start, and two rollers may have one name."""
    left, out = list(item.contacts), {}
    for n in range(len(now) - 1, -1, -1):
        st = now[n]
        if st["kind"] not in paths.SHAPING + ("ROLLER", "GRIP"):
            continue
        k = next((k for k in range(len(left) - 1, -1, -1) if left[k].name == st["name"]
                  and (left[k].kind == st["kind"] or st["kind"] == "ROLLER" and left[k].kind not in paths.SHAPING)), None)
        if k is not None:
            out[n] = left[k]
            del left[k:]
    return out


# ---------------------------------------------------------------------------------------------------------------------
# the second end's quadrant (task 0532g)
# ---------------------------------------------------------------------------------------------------------------------

def is_second(p: Plan, ob) -> bool:
    """A quadrant added to a line that has something to hang from already is the second end's."""
    return ob is not None and ob.type == "MESH" and _quadrant_named(ob) and \
        any(row.kind in (L.SHEAVE, L.ROLLER, L.CHUTE) for row in p.rows[1:])


def keeps_list(p: Plan, found: L.Found) -> bool:
    """Would what Find stations found leave the list as it is: nothing found, or the made cable's own line?"""
    return not found.rows or bool(p.cable) and not p.route and L.same_line(p.rows, found.rows)


def take_found(p: Plan, found: L.Found) -> None:
    """What Find stations found into the list. A cable that runs over just these stations already keeps its list: only
    the quadrant is new then, and Update has nothing to lay again."""
    if not keeps_list(p, found):
        p.rows, p.picked = found.rows, -1
        touched(p)
    if found.second is not None and not (p.second is not None and p.second.on):
        p.second = found.second


def groove_point(scene, ob, cable_r: float) -> np.ndarray:
    """The point (world) in the middle of the round face a quadrant has, wherever it stands and however it is turned:
    what a click in the bottom of its groove would give. Raises PathError."""
    w = _wheel(scene, ob, cable_r)
    out = w["only"]
    if out is None:                                 # (round all the way: any side)
        ax = w["axis"]
        out = L.unit(np.cross(ax, (0.0, 1.0, 0.0) if abs(ax[1]) < 0.9 else (0.0, 0.0, 1.0)))
    return np.asarray(w["centre"], dtype=float) + out * float(w["surface"])


def _second(scene, p: Plan, name: str) -> list:
    """The cable's second-end quadrant as the list says: added with ``second_end.add_later``, or taken off. A refusal
    leaves the cable without it and comes back as a note, word for word."""
    from . import second_end
    item, want = paths.find(scene, name), p.second if p.second is not None and p.second.on else None
    k = second_index(item)
    if k >= 0 and (want is None or item.contacts[k].part is None or item.contacts[k].part.name != want.part):
        second_end.unhold(scene, item)
        paths.remove_contact(scene, paths.find(scene, name), k)
        k = -1
    if want is None or k >= 0:
        return []
    ob = part_of(scene, want)
    if ob is None:
        raise paths.PathError(f"'{want.name}' is not in the model any more: remove its row.")
    item = paths.find(scene, name)
    r = 0.5 * float(item.diameter)
    second_end.add_later(scene, item, ob, paths._route_world(ob, want.hit) if want.hit is not None else
                         groove_point(scene, ob, r))
    return []


def _pose_key(scene, item) -> tuple:
    """What a refusal was said about: the frame, the metres paid out, the end's own numbers, where the last wheel stands."""
    from . import paths_sea
    k = second_index(item)
    ob = item.contacts[k].part if k >= 0 else None
    at = tuple(round(x, 4) for row in ob.matrix_world for x in row) if ob is not None else ()
    return (item.name, int(scene.frame_current), round(paths_sea.payout(scene, item), 4),
            round(float(item.a_off_at), 5), len(item.contacts), int(item.a_let_go_frame), at)


def said(scene, p: Plan, text: str) -> None:
    """Keep a refusal of the second end's buttons on the page until the pose, the frame or the cable changes."""
    item = paths.find(scene, p.cable) if p.cable else None
    p.says = (text, _pose_key(scene, item) if item is not None else ())


def second_block(scene, p: Plan) -> dict | None:
    """What the page says of the second end while its quadrant has a row, None without: {"name", "ready": the quadrant is
    on the cable, "index": its place in ``item.contacts``, "off": m or None, "wound": m, "held": m or None, "frame": let go
    at or -1, "state", "says", "alert"}. Cheap: read at every draw."""
    if p.second is None:
        return None
    from . import second_end
    item = paths.find(scene, p.cable) if p.cable else None
    k = second_index(item) if item is not None else -1
    out = {"name": p.second.name, "ready": k >= 0, "index": k, "off": None, "wound": 0.0, "held": None, "frame": -1,
           "state": "", "alert": False}
    ahead = 0.0
    if item is not None:
        off = float(item.a_off_at)
        out["off"] = off if off >= 0.0 else None
        out["wound"] = float(second_end.metres_wound(scene, item))
        h = second_end.holder_index(item)
        if h >= 0:
            out["held"] = float(item.contacts[h].holds_at)
            out["frame"] = int(paths.let_go_frame(item, "a"))
        if k >= 0:
            out["state"] = second_end.state(scene, item)
            ahead = second_end.ahead(scene, item) if out["state"] == "HELD" else 0.0
    text, key = p.says
    if text and (item is None and not key or item is not None and key == _pose_key(scene, item)):
        out["says"], out["alert"] = text, True
    elif out["frame"] >= 0 and int(scene.frame_current) >= out["frame"]:
        out["says"] = f"The end is let go: '{p.second.name}' goes on without it."
    else:
        out["says"] = L.second_state_words(out["state"], p.second.name, ahead, p.second.on)
    return out


# ---------------------------------------------------------------------------------------------------------------------
# make / update
# ---------------------------------------------------------------------------------------------------------------------

def make(scene, p: Plan) -> tuple:
    """The cable of the list: made new, or – the window shows a drawn cable – that cable laid again over the changed
    list, with its speed joint, look and settings. Returns (its name, notes). Raises LayFault; nothing changes then."""
    if p.cable and not p.route:
        return _only_beside(scene, p)
    got = check(scene, p, fresh=True)
    if got.fault is not None:
        raise LayFault(got.fault)
    ex = _laid(scene, p, expand(scene, p))[3]
    listed, had = {row.part for row in p.rows}, set()
    if p.cable:
        had = {row.part for row in fill(scene, paths.find(scene, p.cable)).rows}
        name, notes = _update(scene, p, ex)
    else:
        try:
            item, notes = paths.draw_cable(scene, ex["start"], ex["wheels"], ex["end"], name=p.name.strip() or "Lay cable",
                                           look="POWER", diameter=p.diameter, wind=True)
        except paths.PathError as exc:
            raise LayFault(_read_back(scene, p, str(exc), ex)) from None
        name = item.name
    notes = list(notes) + _sea(scene, p, name)
    refused = _try_second(scene, p, name)
    if p.cable:
        _STATE["plans"].pop(p.cable, None)
    else:
        p.made, p.check = name, None                # (undone: the list is still there)
    _STATE["plans"].pop(name, None)
    _STATE["cable"] = name
    now = _carried(p, plan(scene))
    now.picked = min(p.picked, len(now.rows) - 1)
    for text in (HOLD_GONE, OFF_GONE):
        if text in notes:
            said(scene, now, text)
    _refused_second(scene, p, now, refused)
    also = [(i, row) for i, row in enumerate(now.rows) if row.part and row.part not in listed]
    back, new = [x for x in also if x[1].part in had], [x for x in also if x[1].part not in had]
    said_of = []                                    # (it lies on them whether they are listed or not)
    if back:                                        # taken out of the list, and there again (task 0835d)
        one = len(back) == 1
        said_of.append(f"You took out {_row_names(back)}, but the cable still lies on {'it' if one else 'them'}: "
                       f"{'it is' if one else 'they are'} back in the list.")
    if new:
        said_of.append(f"The cable also runs over {_row_names(new)}: now in the list.")
    now.note = " ".join(said_of) or now.note
    return name, notes


def _row_names(rows: list) -> str:
    return " and ".join(f"'{row.name}' (row {i + 1})" for i, row in rows[:3])


def _try_second(scene, p: Plan, name: str) -> str:
    try:
        _second(scene, p, name)
    except paths.PathError as exc:
        return str(exc)
    return ""


def _refused_second(scene, p: Plan, now: Plan, why: str) -> None:
    """The quadrant did not go on the cable (or not off): its row stays as the cable is, the page says why."""
    if not why:
        return
    if now.second is None and p.second is not None:
        now.second = p.second.copy()
        now.second.on = False
    said(scene, now, why)


def _only_beside(scene, p: Plan) -> tuple:
    """Update with the lay itself untouched: the cable's name and its second end's quadrant; nothing is laid again, the
    hold and the let go stay."""
    name = p.cable
    wanted = p.name.strip()
    refused = _try_second(scene, p, name)
    if wanted and wanted != name:
        item = paths.find(scene, name)
        item.name = wanted
        name = item.name
    _STATE["plans"].pop(p.cable, None)
    _STATE["plans"].pop(name, None)
    _STATE["cable"] = name
    now = _carried(p, plan(scene))
    now.picked = min(p.picked, len(now.rows) - 1)
    _refused_second(scene, p, now, refused)
    return name, []


def _sea(scene, p: Plan, name: str) -> list:
    from . import paths_sea
    item = paths.find(scene, name)
    if p.rows[-1].kind != L.SEA:
        if item.b_kind == "SEA":
            paths_sea.remove_sea_end(scene, item)
        return []
    with paths._quiet(item):
        item.sea_depth, item.sea_layback, item.sea_mode = p.depth, p.layback, item.sea_mode
        if p.route or not p.cable:
            item.sea_mode = "LAYBACK"
    try:
        return list(paths_sea.add_sea_end(scene, paths.find(scene, name)))
    except paths.PathError as exc:
        return [str(exc)]


def _read_back(scene, p: Plan, why: str, ex: dict) -> L.Fault:
    """The read-back of the drawn cable refused it (``paths._read_back_words``): the rows around the place it names."""
    import re
    m = re.search(r"([\d.]+) m from its start", why)
    marks = ()
    if m:
        try:
            path, rows, on = paths._lay(scene, ex["start"], ex["wheels"], ex["end"], 0.5 * p.diameter)
            marks = L.between([float(path.s[int(i)]) for i in path.first], _owners(rows, on, ex), float(m.group(1)),
                              len(p.rows))
        except paths.PathError:
            pass
    if not marks:
        marks = tuple(i for i, row in enumerate(p.rows) if f"'{row.name}'" in why)[:2]
    return L.Fault(why, marks)


def _update(scene, p: Plan, ex: dict) -> tuple:
    """Lay the drawn cable again over the list: its tube and clicks are new, read as at drawing; what is still on it
    keeps its joints. Another start: its drum or carousel changes with it. Raises LayFault with the cable as it was."""
    item = paths.find(scene, p.cable)
    name = item.name
    r = 0.5 * p.diameter
    path, rows, on_drum = paths._lay(scene, ex["start"], ex["wheels"], ex["end"], r)
    sp = spool.of_cable(scene, item)
    start_was = json.loads(item.get(paths.ROUTE, "") or "{}").get("start", {}).get("uid", "")
    moved = bool(start_was) and start_was != str(ex["start"]["part"].get(build.PROP_UID, ""))
    snap, route_was, part = paths._snapshot(item), item.get(paths.ROUTE), item.part
    verts, tris = (np.array(a) for a in paths.flex._mesh_arrays(part.data))
    diameter_was = float(item.diameter)
    if moved and sp is not None:
        spool.remove(scene, spool.index_of(scene, sp))
        item = paths.find(scene, name)
    made = ""
    try:
        from . import second_end
        held = second_end.holder_index(item) >= 0
        if held:                                    # (where the end lay on the quadrant is another place now)
            second_end.unhold(scene, item)
            item = paths.find(scene, name)
        k2 = second_index(item) if p.second is not None and p.second.on else -1
        with paths._quiet(item):
            item.diameter = p.diameter
            for i, c in enumerate(item.contacts):   # the list says where the cable runs now
                c.user = i == k2
                if i == k2:
                    c.s = BEHIND                    # (it stays the last one, however long the line is now)
        drawn.set_tube(part, paths._tube_points(path), r)
        paths._store_route(item, ex["start"], ex["wheels"], ex["end"])
        if moved and on_drum:
            made = paths._carousel_joint(scene, rows[0])
        notes = paths.read_cad(scene, paths.find(scene, name), part)
    except Exception as exc:
        item = paths.find(scene, name)
        _write_mesh(part, verts, tris)
        item[paths.ROUTE] = route_was
        paths._restore(item, snap)
        with paths._quiet(item):
            item.diameter = diameter_was
        if made and joints.find(scene, made) is not None:
            joints.remove(scene, joints.find(scene, made))
        paths.forget()
        paths._rebuild(scene, paths.find(scene, name))
        if isinstance(exc, paths.PathError):
            raise LayFault(_read_back(scene, p, paths._read_back_words(str(exc), path, rows, name_of(ex["start"]["part"])),
                                      ex)) from None
        raise
    if on_drum and (moved or sp is None):
        notes += _wind(scene, name, rows[0])
    if held:
        notes.append(HOLD_GONE)
    item = paths.find(scene, name)
    if float(item.a_off_at) > second_end.metres_wound(scene, item) + second_end.EPS:
        second_end.forget(scene, item)              # (another carousel, with less on it)
        notes.append(OFF_GONE)
    wanted = p.name.strip()
    if wanted and wanted != name:
        item = paths.find(scene, name)
        item.name = wanted
        name = item.name
    return name, notes


BEHIND = 1.0e6                          # m along the cable: behind every station of the line
HOLD_GONE = "The line was laid again, so nothing holds its second end now: press Hold the end here again."
OFF_GONE = "Less is wound on the new start than the metres typed for the second end: type again after how many it comes off."


def _write_mesh(ob, verts, tris) -> None:
    me = ob.data
    me.clear_geometry()
    me.vertices.add(len(verts))
    me.vertices.foreach_set("co", np.asarray(verts, dtype=np.float32).reshape(-1))
    me.loops.add(len(tris) * 3)
    me.loops.foreach_set("vertex_index", np.asarray(tris, dtype=np.int32).reshape(-1))
    me.polygons.add(len(tris))
    me.polygons.foreach_set("loop_start", np.arange(0, len(tris) * 3, 3, dtype=np.int32))
    me.polygons.foreach_set("use_smooth", np.ones(len(tris), dtype=bool))
    me.update()


def _wind(scene, name: str, row: dict) -> list:
    """The layers on the drum or carousel the cable starts on now (as ``paths.draw_cable`` winds a new one)."""
    kind = "CAROUSEL" if _upright(row["axis"]) else "DRUM"
    part, coil = paths._spool_parts(scene, kind, row["part"])
    try:
        sp = spool.add(scene, kind, part, name, coil=coil)
    except Exception as exc:                        # noqa: BLE001 - the cable stays; the drum turns with it as a wheel
        return [spool.no_layers(scene, row["part"], exc)]
    notes = list(paths._spool_followers(scene, sp, name))
    paths._rebuild(scene, paths.find(scene, name))
    return notes


# ---------------------------------------------------------------------------------------------------------------------

@persistent
def _on_load(_dummy=None) -> None:
    forget()


def register() -> None:
    if _on_load not in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.append(_on_load)


def unregister() -> None:
    while _on_load in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(_on_load)
    forget()
