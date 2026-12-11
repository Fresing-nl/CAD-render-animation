"""PROTOTYPE (prep P0623, branch ``prep/0623-runway-cranes`` – never merged): overhead cranes on a runway in a
workshop room, worked out from the workshop's settings. Pure Python, no Blender.

A workshop (``core/workshop.py``) keeps its cranes in ``ws.cranes``: one plain dict per **runway** –

    {"id": "k1", "room": "r1", "on": "auto", "bay": 0, "rail_z": None,
     "cranes": [{"capacity_t": 10, "girders": 2, "hook_low": 0.8, "control": "PENDANT", ...}, ...]}

The user's choices are the room, what carries the beams (``on``: "auto" = the room's columns when it has them, else
brackets on its walls), which bay of a grid (``bay``), the rail's height (``None`` = as high as fits) and per crane the
choices of ``core.workshop_crane.Crane`` that are the user's (``OWN``). Everything else – span, runway length, rail
height, the brackets, where the model stands – is worked out here from the room as built (``plan``), so the crane
follows a corner moved, an eaves height changed, columns switched on.

Rules of thumb (not a design; the owner's questions in tasks/0623_prep/DESIGN.md):
* the rails run along the room's ridge direction (its long side), over the two outer column rows or, without columns,
  ``WALL_OUT`` off the walls' inner faces, so the bridge's ends keep ``SIDE_GAP`` from the columns / walls;
* the rail is as high as lets the crane's highest point keep ``TOP_GAP`` under the roof's underside over the whole
  width the bridge sweeps, and – when the room has lamps – ``LAMP_ZONE`` more, for the lamps to hang above the crane;
* the runway runs from end wall to end wall (``END_GAP`` off their inner faces);
* several cranes on one runway: the first draws the runway and parks at its start, the second parks at its far end
  (its model turned half a turn), each keeps the other's parked length free (``Crane.keep_free``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

from . import workshop as W
from . import workshop_crane as C

SIDE_GAP = 0.10        # m: the bridge's end (end carriage, buffers, collector) to a column's or wall's face
TOP_GAP = 0.20         # m: the crane's highest point under the roof
LAMP_ZONE = 0.35       # m: room for a lamp between the crane's top and the roof
END_GAP = 0.05         # m: the runway's end to an end wall's inner face
WALL_OUT = 0.30        # m: a wall bracket's reach past the runway beam (the beam's middle from the wall's face, more)
OWN = ("capacity_t", "girders", "hook_low", "control", "pendant_at", "walkway", "colour", "colour_trolley",
       "colour_hook", "colour_runway", "remote", "name")
ON = ("auto", "columns", "walls")


@dataclass
class Placed:
    """One crane as it stands: its id ("k1" for the first on runway k1, "k1.2" the second), its choices, its model's
    place (4 x 4, rows), and the problems in words ([] = it fits)."""
    id: str
    runway: str
    index: int
    crane: C.Crane
    matrix: list
    problems: list = field(default_factory=list)
    rails: tuple = ()            # ((x, y) start, (x, y) end) of each rail, world – for the view and the tests
    lamp_drop: float | None = None   # the room's lamp drop that keeps its lamps above the crane (None: no lamps)


def _rows(vs: list, tol: float = 0.05) -> list:
    out = []
    for v in sorted(vs):
        if out and abs(v - out[-1][-1]) <= tol:
            out[-1].append(v)
        else:
            out.append([v])
    return [sum(r) / len(r) for r in out]


def _section_depth(room) -> float:
    return W._section(room.column_section, room.eaves)[0]


_BOX: dict = {}


def _bridge_box(c: C.Crane) -> tuple:
    """(how far the bridge + trolley reach past a rail's centre, their highest point above the rail) – measured on
    the crane's own shapes (the conductor collector, buffers and walkway included); kept per choices (the rail's
    height and the runway's own choices do not change it). The build: ``core.workshop_crane.envelope`` from the sizes
    (a test holds it to ``parts`` within 1 cm)."""
    import json
    d = c.to_data()
    for k in ("rail_z", "length", "brackets", "bracket_out", "bracket_on", "keep_free", "runway", "name", "colour",
              "colour_trolley", "colour_hook", "colour_runway", "remote", "supports", "bay"):
        d.pop(k, None)
    key = json.dumps(d, sort_keys=True)
    if key not in _BOX:
        if len(_BOX) > 256:
            _BOX.clear()
        _BOX[key] = _bridge_box_of(c)
    return _BOX[key]


def _bridge_box_of(c: C.Crane) -> tuple:
    hi_y = -1e9
    hi_z = -1e9
    for g in ("bridge", "trolley"):
        for p in C.parts(c).get(g, []):
            b = p.bounds()
            if b is None:
                continue
            hi_y = max(hi_y, float(b[1][1]))
            hi_z = max(hi_z, float(b[1][2]))
    return hi_y - c.span / 2.0, hi_z - c.rail_z


def plan(ws: W.Workshop) -> list:
    """Every crane of ``ws`` as it stands (``Placed``), runway by runway."""
    T = W._Topo(ws)
    out = []
    for entry in ws.cranes if isinstance(ws.cranes, list) else []:
        out += _plan_runway(T, entry)
    return out


def _plan_runway(T, entry: dict) -> list:
    rid = str(entry.get("id", "k?"))
    probs = []
    sh = T.shape_of.get(entry.get("room"))
    cranes = [c for c in entry.get("cranes", []) if isinstance(c, dict)] or [{}]
    if sh is None:
        return [Placed(f"{rid}" if i == 0 else f"{rid}.{i + 1}", rid, i, C.Crane(), [], [
            "The crane's room is gone: its walls were changed. Pick a room and add the crane again."])
            for i in range(len(cranes))]
    room, fr = sh.r, sh.frame
    if room.roof == "open":
        probs.append(f"\"{room.name or room.id}\" has no roof: an overhead crane needs a hall round it.")
    gap = W._wall_gap(T, sh)
    on = entry.get("on", "auto")
    cols = W._column_points(T, sh) if on in ("auto", "columns") else []
    if on == "columns" and not cols:
        probs.append(f"\"{room.name or room.id}\" has no columns: the runway is on brackets on its walls.")
    if cols:
        rows = _rows([x * fr.vx + y * fr.vy for x, y, _h in cols])
        bay = int(entry.get("bay", 0) or 0)
        if not 0 < bay < len(rows) and len(rows) > 2:
            bay = 1                                # (a grid: the crane runs in one bay, never over a column row)
        if 0 < bay < len(rows):                    # bay k: between the k-th and the (k+1)-th row
            v_lo, v_hi = rows[bay - 1], rows[bay]
        else:
            v_lo, v_hi = rows[0], rows[-1]
        face = _section_depth(room) / 2.0
        face_lo, face_hi = v_lo + face, v_hi - face
        carried = "columns"
        us_b = sorted({round(x * fr.ux + y * fr.uy, 4) for x, y, _h in cols
                       if abs(x * fr.vx + y * fr.vy - v_lo) < 0.05})
    else:
        face_lo, face_hi = fr.vmin + gap, fr.vmax - gap
        carried = "walls"
        us_b = None
    u0, u1 = fr.umin + gap + END_GAP, fr.umax - gap - END_GAP
    length = u1 - u0
    # the span follows the faces: work it out twice (the bridge's reach depends on its sizes, they on the span)
    own = [{k: v for k, v in c.items() if k in OWN} for c in cranes]
    reach = 0.3
    rz = 6.0
    for _ in range(3):
        span = (face_hi - face_lo) - 2.0 * (reach + SIDE_GAP)
        span = max(C.SPAN[0], min(C.SPAN[1], span))
        base = C.fitted(C.Crane(span=span, length=length, rail_z=rz, supports="HALL", **own[0]))
        reach, top = _bridge_box(base)
        # the roof's underside over the width the bridge sweeps (its lowest point there), the lamps' room under it
        vm = (face_lo + face_hi) / 2.0
        vs = [vm - span / 2.0 - reach, vm + span / 2.0 + reach]
        if fr.kind == "pitched" and min(vs) < fr.vm < max(vs):
            pass                                    # (the ridge lies between: the lowest is at an edge)
        ceiling = min(fr.under(v) for v in vs) if room.roof != "open" else room.eaves + 2.0
        lamps = room.lamps in ("highbay", "line") and room.roof != "open"
        top_free = ceiling - TOP_GAP - (LAMP_ZONE if lamps else 0.0)
        want = entry.get("rail_z")
        rz_fit = top_free - top
        rz = rz_fit if want is None else float(want)
    room_for = (face_hi - face_lo) - 2.0 * (reach + SIDE_GAP)
    if room_for < C.SPAN[0] - 1e-6:
        probs.append(f"The crane does not fit between the {carried}: {face_hi - face_lo:.2f} m, and a crane needs "
                     f"at least {C.SPAN[0] + 2.0 * (reach + SIDE_GAP):.2f} m.")
    if want is not None and float(want) > rz_fit + 1e-6:
        probs.append(f"The rail is set to {float(want):.2f} m, but the crane then reaches the roof: at most "
                     f"{rz_fit:.2f} m.")
    vm = (face_lo + face_hi) / 2.0
    lamp_drop = None
    if room.lamps in ("highbay", "line") and room.roof != "open":
        lamp_drop = round(max(0.05, room.eaves - (rz + top + 0.1)), 2)
        if (room.lamp_drop if room.lamp_drop is not None else W.sizes(room.eaves).lamp_drop) > lamp_drop + 1e-6:
            probs.append(f"The lamps of \"{room.name or room.id}\" hang in the crane's way: a lamp drop of "
                         f"{lamp_drop:.2f} m or less keeps them above it.")
    # the brackets: where the beams are carried (columns' places along u, or every bay on the walls)
    if us_b is None:
        bay_len = W.sizes(room.eaves).bay
        n = max(1, int(round(length / bay_len)))
        us_b = [u0 + length * k / n for k in range(n + 1)]
    out_reach = span / 2.0 - (face_hi - vm)       # (negative: the rail's centre lies inside the face)
    placed = []
    n = len(own)
    free = []
    for i in range(n):
        ci = C.fitted(C.Crane(span=span, length=length, rail_z=rz, **own[i]))
        free.append(2.0 * C.sizes(ci).park)
    for i, ch in enumerate(own):
        far = i % 2 == 1                            # the 2nd parks at the far end (4+ cranes: later)
        keep = sum(free[j] for j in range(n) if j != i) if n > 1 else 0.0
        c = C.Crane(span=span, length=length, rail_z=rz, supports="BRACKETS", runway=(i == 0),
                    brackets=tuple(round(u - u0, 4) for u in us_b if u0 - 1e-6 <= u <= u1 + 1e-6),
                    bracket_out=round(-out_reach, 4), bracket_on=carried, keep_free=round(keep, 4), **ch)
        c = C.fitted(c)
        p = list(probs) + [s for s in C.problems(c)]
        if n > 2:
            p.append("Two cranes share a runway at most (the prototype parks them at its two ends).")
        # the model's frame: origin on the floor under the runway's start, between the rails; x along u
        ox, oy = u0 * fr.ux + vm * fr.vx, u0 * fr.uy + vm * fr.vy
        ux, uy, vx, vy = fr.ux, fr.uy, fr.vx, fr.vy
        if far:
            ox, oy = u1 * fr.ux + vm * fr.vx, u1 * fr.uy + vm * fr.vy
            ux, uy, vx, vy = -ux, -uy, -vx, -vy
        m = [[ux, vx, 0.0, ox], [uy, vy, 0.0, oy], [0.0, 0.0, 1.0, 0.0], [0.0, 0.0, 0.0, 1.0]]
        rails = tuple(((u0 * fr.ux + v * fr.vx, u0 * fr.uy + v * fr.vy), (u1 * fr.ux + v * fr.vx, u1 * fr.uy + v * fr.vy))
                      for v in (vm - span / 2.0, vm + span / 2.0))
        placed.append(Placed(rid if i == 0 else f"{rid}.{i + 1}", rid, i, c, m, p, rails, lamp_drop))
    return placed


def new_entry(ws: W.Workshop, room: str, **choices) -> dict:
    """A runway with one crane in ``room`` (the id the next free "k<n>")."""
    have = {e.get("id") for e in ws.cranes if isinstance(e, dict)}
    n = 1
    while f"k{n}" in have:
        n += 1
    return {"id": f"k{n}", "room": room, "on": "auto", "bay": 0, "rail_z": None,
            "cranes": [{k: v for k, v in choices.items() if k in OWN}]}
