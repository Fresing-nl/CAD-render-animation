"""The one-click background "Workshop with overhead crane" worked out round a machine (task 0639a; designed in prep
P0639, ``tasks/0639_prep/DESIGN.md`` §4). No Blender.

``plan(lo, hi, choices)`` takes the machine's box (world, metres) and gives a ``Plan``:

* ``ws`` – a **workshop of the Surroundings maker** (``core/workshop.Workshop``): one hall sized round the machine, its
  floor at the machine's lowest point (``Room.level``; the machine is never moved), a pitched roof, columns along the
  long walls, high-bay lamps, a roller door (two in a long hall) and a personnel door in the front wall, the **open**
  roller door in the end wall (the yard is seen through it), and ONE runway with one crane
  (``core/workshop_runway.new_entry``: span, length and rail height are the runway's rules, never stored here);
* ``contents`` – what furnishes it (shapes of ``core/surroundings``): welding bays, a rack with steel, plates on
  trestles, gas bottles, benches, a tool trolley – in the frame of the background's root (origin on the floor under
  the machine's middle), never within ``KEEP`` of the machine, never in front of a door or in a column;
* ``yard`` – the asphalt outside the open door (same frame).

The background's own record is ``ws.more["background"]`` (kind, what it was made from, and the settings **as made**):
``touched`` tells an untouched background hall from one the user changed in the maker. The settings are kept, not a
hash of them: a later version that adds a setting reads both with its start value, so an update of the app never makes
an untouched hall look changed.

``RULES`` = one rule set per ``choices["size"]``: "HALL", and "SMALL" (task 0639d, ``core/bg_workshop_small.py``: a close
room with a light crane; a machine too big for it gets the hall, and the line says so).
"""

from __future__ import annotations

import copy
import json
import math
import random
from dataclasses import dataclass, field

from . import bg_workshop_small as SM
from . import surroundings as S
from . import workshop as W
from . import workshop_crane as C
from . import workshop_doors as D
from . import workshop_runway as R

KIND = "WORKSHOP_CRANE"
KEY = "background"     # the record's key in ``Workshop.more``
FORMAT = 1             # the record's own number
ROOM = "r1"
END_WALL = "wDA"       # the wall of the open door to the yard
CRANE_NAME = "Workshop crane"

AISLE_Y = 3.5          # m free beside the machine across the hall (a forklift passes)
AISLE_X = 5.0          # m free before / behind the machine along the hall
WALL_ZONE = 1.6        # m along each long wall for the contents (racks, benches)
WELD_BAYS = 8.0        # m of the hall's back end for the welding bays
LOAD_BAY = 6.0         # m inside the open end door: where a load comes in
MIN_WIDTH = 15.0
MAX_WIDTH = 36.5       # a 35 m span between the columns' faces (the widest a workshop crane spans)
MIN_LENGTH = 30.0
BAY = 6.0              # m from column to column
CLEAR_OVER = 2.0       # m the hook at its highest stays above the machine's top
MIN_EAVES = 7.0
MAX_EAVES = 20.0       # m: higher only when the machine itself is
STEP = 0.5             # m: the eaves go up in these steps
WAY_FREE = 0.8         # m round a door's way through that stays free
KEEP = 1.2             # m round the machine that stays free of contents
YARD = 30.0            # m of asphalt outside the open door


@dataclass
class Plan:
    ws: W.Workshop
    hall: tuple            # (length x, width y, eaves) m
    origin: tuple          # world (x, y) of the hall's corner A
    level: float           # world z of its floor
    capacity_t: float
    crane: object = None   # the crane as planned (``workshop_runway.Placed``)
    notes: list = field(default_factory=list)


def capacity_for(w: float, d: float) -> float:
    """A capacity (t) that goes with the machine's footprint: 5 t over a bench machine … 32 t over a big one. A
    picture's rule of thumb; nothing is checked with it."""
    for limit, t in ((4.0, 5.0), (15.0, 10.0), (40.0, 20.0)):
        if w * d <= limit:
            return t
    return 32.0


def _up(v: float, step: float) -> float:
    return math.ceil(v / step - 1e-9) * step


# ------------------------------------------------------------------------------------------ made by us, or changed?

def _settings(data: dict) -> str:
    """The settings as text, as this version reads them: without the record, and without the weather (the background's
    Floor row writes that)."""
    d = W.to_data(W.from_data(copy.deepcopy({k: v for k, v in data.items() if k != KEY})))
    d.pop("weather", None)
    d.pop(KEY, None)
    return json.dumps(d, sort_keys=True)


def record(ws: W.Workshop | None) -> dict | None:
    """The background's record of a workshop it made (None: the user's own workshop, or none)."""
    rec = ws.more.get(KEY) if ws is not None and isinstance(ws.more, dict) else None
    return rec if isinstance(rec, dict) else None


def stamp(ws: W.Workshop, **what) -> None:
    """Write the record: what the hall was made from, and its settings as they are now."""
    ws.more.pop(KEY, None)
    made = json.loads(_settings(W.to_data(ws)))
    ws.more[KEY] = {"format": FORMAT, "kind": KIND, **what, "made": made}


def touched(ws: W.Workshop | None) -> bool | None:
    """None: not a hall this background made; False: as it was made; True: changed in the maker since."""
    rec = record(ws)
    if rec is None:
        return None
    made = rec.get("made")
    if not isinstance(made, dict):
        return True                                       # (a record nobody can read: never thrown away)
    try:
        return _settings(made) != _settings(W.to_data(ws))
    except W.WorkshopError:
        return True


def same(a: W.Workshop, b: W.Workshop) -> bool:
    """Two halls with the same settings (their records and the weather left out)."""
    return _settings(W.to_data(a)) == _settings(W.to_data(b))


# ------------------------------------------------------------------------------------------------------ the hall

def _bays(length: float) -> list:
    """The bays of the front wall that get a roller door (0 = the load bay's): one in a short hall, two in a long
    one, never in front of the welding bays."""
    last = int((length - WELD_BAYS) // BAY) - 1            # the last bay that lies clear of them
    return [1] if last < 3 else [1, last]


def _hall(length: float, width: float, eaves: float, cap: float, level: float) -> W.Workshop:
    ws = W.rectangle(length, width, eaves=eaves, roof="pitched", pitch=8.0, name="Workshop", doors=False)
    r = ws.room(ROOM)
    r.level = level
    r.columns, r.column_bay = "walls", BAY
    r.lamps = "highbay"
    r.roof_lights = 2
    ws.cranes.append(R.new_entry(ws, ROOM, capacity_t=cap, girders=2, name=CRANE_NAME))
    return ws


def _crane(ws: W.Workshop):
    got = R.plan(ws)
    return got[0] if got and got[0].made else None


def _doors(ws: W.Workshop, crane, length: float, width: float, eaves: float) -> None:
    """The doors, clear of the runway, of the columns and of each other: the front wall's between two columns and
    under the runway, the open one in the end wall as high as the hall lets it."""
    rf = W.room_frame(ws, ROOM)
    xs = sorted({round(rf.uv(x, y)[0], 6) for x, y, _top in rf.columns})
    low = min((z0 for what, _p, z0, _z1 in R.placed_room(crane) if what in ("beam", "bracket")),
              default=rf.level + eaves) - rf.level if crane is not None else eaves
    front = min(5.0, low - 0.95)                            # (the rolled-up curtain stays under the runway)
    bays = _bays(length)
    for b in bays:
        ws.add_opening("wAB", (xs[b] + xs[b + 1]) / 2.0, "roller", width=round(min(5.0, xs[b + 1] - xs[b] - 0.9, 1.4 * front), 2),
                       height=round(front, 2))
    ws.add_opening("wAB", xs[bays[0] + 1] + 1.1, "door")
    tall = eaves > 9.0
    ws.add_opening(END_WALL, width / 2.0, "roller", width=6.0 if tall else 5.0,
                   height=6.5 if tall else min(5.5, eaves - 1.5), open=1.0)
    n = len(xs) - 1                                         # windows high in the back wall, between columns
    for b in sorted({0, n // 2, n - 1}):
        ws.add_opening("wCD", length - (xs[b] + xs[b + 1]) / 2.0, "window", width=4.0, height=1.2,
                       sill=eaves - 1.5)


def _plan_hall(lo, hi, ch: dict) -> Plan:
    w, d, h = (max(0.2, float(b) - float(a)) for a, b in zip(lo, hi))
    cx, cy = (float(lo[0]) + float(hi[0])) / 2.0, (float(lo[1]) + float(hi[1])) / 2.0
    gap = float(ch.get("floor_gap") or 0.0)                 # (the panel's Floor gap: the floor that much lower)
    level = float(lo[2]) - gap
    top = h + gap                                           # the machine's top over the floor
    notes = []
    width = max(MIN_WIDTH, _up(d + 2 * AISLE_Y + 2 * WALL_ZONE, 1.0))
    spans = True
    if width > MAX_WIDTH:
        width = max(MAX_WIDTH, _up(d + 2.0, 0.5))
        spans = width <= MAX_WIDTH
        notes.append(f"The machine is {d:.1f} m across and fills the hall: a workshop crane spans 35 m at most."
                     if spans else f"The machine is {d:.1f} m across: no workshop crane spans it, so the hall has none.")
    length = max(MIN_LENGTH, _up(w + 2 * AISLE_X + WELD_BAYS + LOAD_BAY, BAY))
    while length < width + 1.0:                             # (the runway and the ridge run along x)
        length += BAY
    cap = float(ch.get("capacity_t") or capacity_for(w, d))
    eaves = max(MIN_EAVES, _up(top + 4.0, STEP))
    most = max(MAX_EAVES, eaves)
    while True:
        ws = _hall(length, width, eaves, cap, level)
        if not spans:
            ws.cranes.clear()
        crane = _crane(ws)
        hook = C.sizes(crane.crane).hook_high if crane is not None else 0.0
        if crane is None or hook >= top + CLEAR_OVER or eaves >= most:
            break
        eaves = min(most, _up(eaves + max(STEP, top + CLEAR_OVER - hook), STEP))
    if crane is not None and hook < top + CLEAR_OVER:
        notes.append(f"The machine is {h:.1f} m tall: the crane's hook "
                     + (f"passes {hook - top:.1f} m over it." if hook > top else "does not pass over it."))
    if crane is not None:
        R.lamps_clear(ws, crane)                            # the lamps hang above the crane
    _doors(ws, crane, length, width, eaves)
    # the machine stands across the middle, and along it halfway between the load bay and the welding bays
    ox, oy = cx - (LOAD_BAY + (length - LOAD_BAY - WELD_BAYS) / 2.0), cy - width / 2.0
    for k, (x, y) in list(ws.nodes.items()):
        ws.nodes[k] = (x + ox, y + oy)
    return Plan(ws, (length, width, eaves), (ox, oy), level, cap if crane is not None else 0.0, _crane(ws), notes)


# ------------------------------------------------------------------------------------------------- what stands in it

@dataclass
class Spot:
    """A room's own frame for what stands in it: x along the room from the end with the largest door, y across, the
    floor at 0 – and what must stay free, in that frame."""
    length: float
    width: float
    turn: float                     # radians: the frame's x direction in the world
    at: tuple                       # world (x, y) of its corner (0, 0)
    face: float                     # how far the wall and its columns reach in along the long sides
    gap: float                      # … and the walls alone
    door: tuple | None              # the largest door: (width, height)
    no: list                        # boxes (x0, x1, y0, y1): ways through doors, their leaves, columns, rooms in it
    outline: list                   # the room's corners
    size: str = "HALL"              # the rule set of the hall it belongs to: what furnishes it (``_groups``)

    def to(self, x: float, y: float) -> tuple:
        """A world point in this frame."""
        c, s = math.cos(self.turn), math.sin(self.turn)
        dx, dy = x - self.at[0], y - self.at[1]
        return (c * dx + s * dy, c * dy - s * dx)

    def box(self, pts) -> tuple:
        got = [self.to(x, y) for x, y in pts]
        xs, ys = [p[0] for p in got], [p[1] for p in got]
        return (min(xs), max(xs), min(ys), max(ys))


def room_with(ws: W.Workshop, x: float, y: float) -> str | None:
    """The room the point stands in (the smallest one, when a room stands in a room)."""
    best = None
    for rid, rf in W.room_frames(ws).items():
        if W._point_in(rf.outline, x, y) and not any(W._point_in(h, x, y) for h in rf.holes):
            area = (rf.umax - rf.umin) * (rf.vmax - rf.vmin)
            if best is None or area < best[0]:
                best = (area, rid)
    return best[1] if best else None


def spot(ws: W.Workshop, room: str) -> Spot | None:
    rf = W.room_frame(ws, room)
    info = next((i for i in W.layout(ws) if i.room.id == room), None)
    if rf is None or info is None:
        return None
    walls, taken, big = set(info.walls), [], None
    for o in ws.openings:
        if o.wall not in walls or o.kind not in D.KINDS:
            continue
        try:
            spec = W.opening_spec(ws, o.id)
            taken += [b[:2] for b in D.taken_in(spec, D.door_of(o)) if b[0] in ("way", "leaf", "gate")]
        except (W.WorkshopError, KeyError, ValueError):
            continue
        if big is None or o.width * o.height > big[0]:
            big = (o.width * o.height, rf.uv(*spec["centre"])[0], (o.width, o.height))
    turn = math.atan2(rf.uy, rf.ux)
    at = rf.xy(rf.umin, rf.vmin)
    if big is not None and big[1] > (rf.umin + rf.umax) / 2.0:     # (the load bay lies at the largest door's end)
        turn, at = turn + math.pi, rf.xy(rf.umax, rf.vmax)
    out = Spot(rf.umax - rf.umin, rf.vmax - rf.vmin, turn, at, rf.wall_gap + (rf.section[0] if rf.columns else 0.0) + 0.05,
               rf.wall_gap, big[2] if big else None, [], [])
    out.outline = [out.to(x, y) for x, y in rf.outline]
    for what, pts in taken:
        x0, x1, y0, y1 = out.box(pts)
        m = WAY_FREE if what == "way" else 0.1
        out.no.append((x0 - m, x1 + m, y0 - m, y1 + m))
    r = max(rf.section[0], rf.section[1]) / 2.0 + 0.04              # (a column)
    for x, y, _top in rf.columns:
        u, v = out.to(x, y)
        out.no.append((u - r, u + r, v - r, v + r))
    out.no += [out.box(h) for h in rf.holes]
    out.size = (record(ws) or {}).get("size") or "HALL"
    return out


def _reach(shapes) -> tuple:
    got = [S.footprint(sh) for sh in shapes]
    return (min(g[0] for g in got), max(g[1] for g in got), min(g[2] for g in got), max(g[3] for g in got))


def _stands(sp: Spot, shapes, keep: tuple) -> bool:
    """A thing stands inside the room's walls, off the machine's space and out of every way."""
    x0, x1, y0, y1 = _reach(shapes)
    g = sp.gap
    if x0 < g or x1 > sp.length - g or y0 < g or y1 > sp.width - g:
        return False
    if len(sp.outline) != 4 and not all(W._point_in(sp.outline, x, y) for x in (x0, x1) for y in (y0, y1)):
        return False
    return not any(x0 < b and x1 > a and y0 < d and y1 > c for a, b, c, d in [keep] + sp.no)


def _groups(sp: Spot, detailed: bool) -> list:
    """What furnishes the room: ``[(kind, how many at most, shapes), …]`` in ``sp``'s frame, each a thing of its own
    that is left out whole when it does not fit. Three welding bays at the far end; along the back wall plates on
    trestles in the load bay, racks with steel and the gas bottles; benches and a tool trolley along the front wall;
    ``detailed``: pallets with loads too."""
    if sp.size == "SMALL":
        return SM.groups(sp, detailed)
    rng = random.Random(639)
    L, wide, face = sp.length, sp.width, sp.face
    out: list = []
    x_back = L - WELD_BAYS                                  # the welding bays' line
    end = L - sp.gap - 0.3
    n = max(1, min(3, int((wide - 2 * face) // 3.2)))
    y0s, bw = face + 0.1, (wide - 2 * face - 0.2) / n
    for i in range(n):                                      # a booth: screens on three sides, a table, a welder
        y0, y1 = y0s + i * bw + 0.05, y0s + (i + 1) * bw - 0.05
        mid, half = (y0 + y1) / 2, (y1 - y0 - 1.6) / 2.0    # (the screens in front leave a way in)
        b = [S.Box("weld_curtain", x_back + 0.1, y, 0.15, 0.03, half, 1.85) for y in (y0 + half / 2, y1 - half / 2)]
        for y in (y0, y1):
            b.append(S.Box("weld_curtain", (x_back + end) / 2, y, 0.15, end - x_back - 0.4, 0.03, 1.85))
            b += [S.Tube("galvanized", (x, y, 0.0), (x, y, 2.05), 0.025, 8)
                  for x in (x_back + 0.1, (x_back + end) / 2, end - 0.2)]
            b.append(S.Tube("galvanized", (x_back + 0.1, y, 2.05), (end - 0.2, y, 2.05), 0.02, 8))
        b += [S.Box("machine_dark", x_back + WELD_BAYS / 2, mid, 0.0, 1.5, 1.0, 0.8),
              S.Box("steel_plate", x_back + WELD_BAYS / 2, mid, 0.8, 1.6, 1.1, 0.02),
              S.Box("cabinet_red", end - 0.6, y0 + 0.6, 0.0, 0.6, 0.5, 0.9)]
        out.append(("booth", 3, b))
    back = wide - face                                      # the back wall's side
    px, py = 3.2, back - 0.95                               # plates on trestles in the load bay's corner
    b = [S.Box("machine_dark", px + dx, py, 0.0, 0.2, 1.5, 0.7) for dx in (-1.1, 1.1)]
    b += [S.Box("steel_plate", px + 0.05 * k, py - 0.03 * k, 0.7 + k * 0.022, 3.0, 1.5, 0.02) for k in range(4)]
    out.append(("plates", 1, b))
    gx, gy = x_back - 1.3, back - 0.25                      # gas bottles in their rack
    b = [S.Box("galvanized", gx, gy, 0.0, 1.4, 0.5, 0.05)]
    b += [S.Beam("galvanized", (gx - 0.7, gy + 0.2, z), (gx + 0.7, gy + 0.2, z), 0.04, 0.04) for z in (0.5, 1.1)]
    for i in range(6):
        x = gx - 0.55 + i * 0.22
        b.append(S.Tube("bottle_grey" if i % 3 else "bottle_red", (x, gy, 0.05), (x, gy, 1.55), 0.105, 12))
    out.append(("bottles", 1, b))
    x = LOAD_BAY + 1.2                                      # cantilever racks with bars and beams, 6 m each
    while x + 6.3 <= gx - 1.0:
        b = []
        for a in (x + 0.3, x + 3.0, x + 5.7):
            b += [S.Box("rack_blue", a, back - 0.12, 0.0, 0.2, 0.22, 3.0),
                  S.Box("rack_blue", a, back - 0.5, 0.0, 0.2, 1.0, 0.12)]
            b += [S.Beam("rack_blue", (a, back - 0.12, z), (a, back - 0.95, z + 0.04), 0.1, 0.1) for z in (0.6, 1.4, 2.2)]
        for z in (0.7, 1.5, 2.3):
            for k in range(rng.randint(3, 5)):
                y, over = back - 0.38 - k * 0.13, rng.uniform(0.0, 0.25)
                p, q = (x + over, y, z + 0.05), (x + 6.0 + over, y, z + 0.05)
                b.append(S.Tube("steel_bar", p, q, 0.045, 10) if rng.random() < 0.5 else
                         S.Beam("steel_bar", p, q, 0.09, 0.09))
        out.append(("rack", 99, b))
        x += 6.5
    x = LOAD_BAY + 0.6                                      # along the front wall: benches, then a tool trolley
    fronts = []
    while x + 2.0 <= x_back - 0.4:
        fronts.append(x + 1.0)
        x += 0.5
    for bx in fronts:
        b = [S.Box("bench_top", 0.0, 0.0, 0.85, 2.0, 0.8, 0.05), S.Box("cabinet_red", -0.6, 0.0, 0.18, 0.55, 0.6, 0.6)]
        b += [S.Box("machine_dark", sx * 0.95, sy * 0.35, 0.0, 0.05, 0.05, 0.85) for sx in (-1, 1) for sy in (-1, 1)]
        out.append(("bench", 2, S.place(b, bx, face + 0.45, 0.0)))
    for bx in fronts:
        out.append(("trolley", 1, [S.Box("cabinet_red", bx, face + 0.35, 0.1, 0.8, 0.5, 0.9)]))
    if detailed:
        for px, py in ((1.6, face + 0.7), (3.2, face + 0.7), (x_back - 1.2, face + 0.7), (x_back - 3.3, back - 0.7)):
            out.append(("pallet", 4, S.place(S.pallet_load(rng, 1.1), px, py, 0.0)))
    return out


def contents(ws: W.Workshop, room: str, lo, hi, root: tuple, detailed: bool = False) -> list:
    """The shapes that furnish the room ``room`` round the machine's box, in the frame of the background's root
    (``root`` = its world place): the hall this background made, one the user changed, or the user's own – only what
    fits there stands."""
    sp = spot(ws, room)
    if sp is None:
        return []
    x0, x1, y0, y1 = sp.box([(x, y) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])])
    keep = (x0 - KEEP, x1 + KEEP, y0 - KEEP, y1 + KEEP)
    out, count, put = [], {}, []
    for kind, most, shapes in _groups(sp, detailed):
        if count.get(kind, 0) >= most or not _stands(sp, shapes, keep):
            continue
        box = _reach(shapes)
        if any(box[0] < b[1] + 0.02 and box[1] > b[0] - 0.02 and box[2] < b[3] and box[3] > b[2] for b in put):
            continue
        count[kind] = count.get(kind, 0) + 1
        more = 0.6 if kind in ("bench", "trolley") else 0.0
        put.append((box[0] - more, box[1] + more, box[2], box[3]))
        out += shapes
    return S.place(out, sp.at[0] - root[0], sp.at[1] - root[1], W.room_level(ws, room) - root[2], sp.turn)


def _out(ws: W.Workshop, rf, o) -> tuple:
    """(the middle of an opening on its wall's outer face, the direction out of the room)."""
    spec = W.opening_spec(ws, o.id)
    (cx, cy), (dx, dy) = spec["centre"], spec["along"]
    nx, ny = -dy, dx                                        # out of the hall: away from the room's middle
    mx, my = rf.xy((rf.umin + rf.umax) / 2.0, rf.vm)
    if (mx - cx) * nx + (my - cy) * ny > 0:
        nx, ny = -nx, -ny
    t = spec["thickness"] / 2.0
    return (cx + nx * t, cy + ny * t), (nx, ny)


def yard(ws: W.Workshop, root: tuple) -> list:
    """The asphalt outside the open door of a hall this background made (gone when the user took that door away). At a
    small workshop it runs on along the front wall, under the personnel door's step: a camera outside sees that wall."""
    o = next((o for o in ws.openings if o.wall == END_WALL and o.kind in D.KINDS), None)
    if o is None:
        return []
    room = next((r.id for r in ws.rooms if r.id == ROOM), None)
    rf = W.room_frame(ws, room) if room else None
    if rf is None:
        return []
    (cx, cy), (nx, ny) = _out(ws, rf, o)
    broad = max(YARD, ws.length(END_WALL) + 10.0)
    z = W.room_level(ws, room) - root[2]

    def slab(x, y, deep, wide):
        return S.Box("asphalt", x - root[0], y - root[1], z - 0.2, deep, wide, 0.2, math.atan2(ny, nx))
    out = [slab(cx + nx * YARD / 2.0, cy + ny * YARD / 2.0, YARD, broad)]
    side = next((q for q in ws.openings if q.wall == SM.FRONT_WALL and q.kind == "door"), None)
    if side is not None and (record(ws) or {}).get("size") == "SMALL":
        (px, py), (sx, sy) = _out(ws, rf, side)
        face = (px - cx) * sx + (py - cy) * sy               # from the big door's middle to the front wall's face
        wide, deep = broad / 2.0 - face, ws.length(SM.FRONT_WALL) + YARD / 2.0
        u, v = -deep / 2.0, face + wide / 2.0
        out.append(slab(cx + nx * u + sx * v, cy + ny * u + sy * v, deep, wide))
    return out


RULES = {"HALL": _plan_hall, "SMALL": SM.plan}


def plan(lo, hi, choices: dict | None = None) -> Plan:
    """The background round a machine whose box is ``lo`` … ``hi`` (world, metres). ``choices``: ``size`` (``RULES``),
    ``capacity_t`` (None = by the machine), ``floor_gap`` (m the floor lies under the machine's lowest point),
    ``weather`` (``workshop.WEATHERS``: the looks' wear)."""
    ch = dict(choices or {})
    size = ch.get("size") if ch.get("size") in RULES else "HALL"
    big = size == "SMALL" and SM.too_big(*(max(0.2, float(b) - float(a)) for a, b in zip(lo, hi)))
    size = "HALL" if big else size                          # (what is made; the user's choice is the panel's row)
    p = RULES[size](lo, hi, ch)
    if big:
        p.notes.insert(0, SM.NEEDS_HALL)
    p.ws.weather = ch.get("weather") or p.ws.weather
    stamp(p.ws, size=size, box=[[float(v) for v in lo], [float(v) for v in hi]], floor_gap=float(ch.get("floor_gap") or 0.0),
          capacity_t=p.capacity_t)
    return p


def layout(lay, size, detailed: bool) -> None:
    """This background as a ``core/surroundings.Layout`` (``surroundings.build``): what the pictures of the choices
    draw. In a project the hall is the maker's workshop, not these shapes."""
    w, d, h = size
    lo, hi = (-w / 2, -d / 2, 0.0), (w / 2, d / 2, h)
    p = plan(lo, hi)
    (L, wide, eaves), (x0, y0) = p.hall, p.origin
    x1, y1, xm, ym = x0 + L, y0 + wide, x0 + L / 2, y0 + wide / 2
    lay.extent = L + YARD
    lay.keepout = (w / 2 + KEEP, d / 2 + KEEP, h + KEEP)    # (a hall sized round the machine: its own space)
    lay.add("floor", [S.Box("floor_concrete", xm, ym, -0.2, L, wide, 0.2)] + yard(p.ws, (0.0, 0.0, 0.0)))
    door = next(o for o in p.ws.openings if o.wall == END_WALL)
    a, b, top = ym - door.width / 2, ym + door.width / 2, door.height
    def wall(p0, p1, z0=0.0, z1=eaves):
        (ax, ay), (bx, by) = p0, p1
        return S.Quad("wall_panel", ((ax, ay, z0), (bx, by, z0), (bx, by, z1), (ax, ay, z1)))
    lay.add("shell", [wall((x1, y1), (x1, y0)), wall((x0, y1), (x1, y1)), wall((x1, y0), (x0, y0)),
                      wall((x0, y0), (x0, a)), wall((x0, b), (x0, y1)), wall((x0, a), (x0, b), top)])
    if p.crane is not None:
        for what, pts, z0, z1 in R.placed_room(p.crane):
            if what not in ("beam", "bridge", "trolley"):
                continue
            xs, ys = [q[0] for q in pts], [q[1] for q in pts]
            box = S.Box("steel_column" if what == "beam" else "crane_yellow", (min(xs) + max(xs)) / 2,
                        (min(ys) + max(ys)) / 2, z0, max(xs) - min(xs), max(ys) - min(ys), z1 - z0)
            if what == "beam" or not S.overlaps_keepout(box, lay.keepout):
                lay.add("structure", [box])
    for sh in contents(p.ws, ROOM, lo, hi, (0.0, 0.0, 0.0), detailed):
        lay.put("contents", [sh])
