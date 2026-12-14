"""PROTOTYPE (prep P0639, branch ``prep/0639-workshop-crane`` – never merged): the one-click background "Workshop
with overhead crane" worked out round a machine. Pure Python, no Blender.

``plan(lo, hi, choices)`` takes the machine's box (world, metres) and gives a ``Plan``:

* ``ws`` – a **maker workshop** (``core/workshop.Workshop``): one hall sized round the machine, its roof, columns along
  the long walls, high-bay lamps, roof lights, roller doors in the front wall and one in the end wall (open: the yard is
  seen through it) and a personnel door; ``ws.cranes`` holds ONE runway with one crane (0623's entry, ``workshop_runway``):
  the crane is sized by the hall, never stored here. The background's own record goes in ``ws.more["background"]``
  (what it was made from, and a fingerprint of the dict as made, so the app can tell an untouched background workshop
  from one the user changed in the maker – ``touched``).
* ``contents`` – the shapes of ``core/surroundings`` that furnish it (welding bays with curtains, a cantilever rack
  with steel, plates on trestles, a gas bottle rack, a tool trolley, a bench), in the background root's frame (origin
  on the floor under the machine's middle) – derived data, rebuilt from the choice;
* ``yard`` – the asphalt outside the open end door (same frame);
* ``pick`` / ``place`` – the two hook points of the lead motion "Lift and move" (world): from the load bay inside the
  open door to over the machine.

The rules (rules of thumb; the owner's questions are in ``tasks/0639_prep/DESIGN.md`` §9):

* **width** (across, the crane's span) = the machine + an aisle each side + the contents' depth along each long wall,
  rounded up to a metre, at least ``MIN_WIDTH``; at most what a 35 m span crane fits (``MAX_WIDTH``);
* **length** (along the runway) = the machine + ``AISLE_X`` each side + the welding bays at the back + the load bay
  at the door, rounded up to the column bay, at least ``MIN_LENGTH``;
* **eaves** = raised in steps of 0.5 m until 0623's runway rules give a hook that clears the machine's top by
  ``CLEAR_OVER`` (a load and its slings go over it): the crane is as high as fits under the roof and the lamps;
* **capacity** by the machine's footprint (``capacity_for``) unless chosen.
"""

from __future__ import annotations

import hashlib
import json
import math
import random
from dataclasses import dataclass, field

from . import surroundings as S
from . import workshop as W
from . import workshop_crane as C
from . import workshop_runway as R

AISLE_Y = 3.5          # m free beside the machine across the hall (a forklift passes)
AISLE_X = 5.0          # m free before / behind the machine along the hall
WALL_ZONE = 1.6        # m along each long wall for the contents (racks, benches)
WELD_BAYS = 8.0        # m of the hall's back end for the welding bays
LOAD_BAY = 6.0         # m inside the open end door: where a load comes in
MIN_WIDTH = 15.0
MAX_WIDTH = 36.5       # a 35 m span between the columns' faces (0623's span rule)
MIN_LENGTH = 24.0
BAY = 6.0              # m column bay (the size table's for 6–12 m eaves)
CLEAR_OVER = 2.0       # m the hook at its highest stays above the machine's top
MIN_EAVES = 7.0
MAX_EAVES = 20.0
FORMAT = 1             # the background record's own number (in ws.more)


@dataclass
class Plan:
    ws: W.Workshop
    contents: list
    yard: list
    pick: tuple
    place: tuple
    hall: tuple            # (length x, width y, eaves) m
    origin: tuple          # world (x, y) of the hall's corner A
    capacity_t: float
    notes: list = field(default_factory=list)


def capacity_for(w: float, d: float, h: float) -> float:
    """A capacity that goes with the machine's size (the crane in a hall that builds it): 5 t for a bench machine …
    32 t for a big one. The plate shows the number; nothing is checked (Lifting L8 does that)."""
    a = w * d
    for limit, t in ((4.0, 5.0), (15.0, 10.0), (40.0, 20.0)):
        if a <= limit:
            return t
    return 32.0


def _up(v: float, step: float) -> float:
    return math.ceil(v / step - 1e-9) * step


def fingerprint(ws: W.Workshop) -> str:
    """The workshop dict as made, without the background's own record: a change in the maker changes it."""
    d = W.to_data(ws)
    d.get("more", {}).pop("background", None)
    d.pop("background", None)
    return hashlib.sha1(json.dumps(d, sort_keys=True).encode()).hexdigest()[:16]


def touched(ws: W.Workshop | None) -> bool | None:
    """None: not a background workshop; False: as the background made it; True: changed in the maker since."""
    if ws is None:
        return None
    rec = ws.more.get("background") if isinstance(ws.more, dict) else None
    if not isinstance(rec, dict):
        return None
    return rec.get("fingerprint") != fingerprint(ws)


def _hall(length: float, width: float, eaves: float, cap: float) -> W.Workshop:
    ws = W.rectangle(length, width, eaves=eaves, roof="pitched", pitch=8.0, name="Workshop", doors=False)
    r = ws.rooms[0]
    r.columns, r.column_bay = "walls", BAY
    r.lamps = "highbay"
    r.roof_lights = 2
    # front wall (wAB, y = 0): two roller doors and a personnel door; end wall (wDA, x = 0): the open one to the yard
    dw = min(5.0 + (1.0 if eaves > 9 else 0.0), width * 0.4)
    dh = min(eaves - 1.5, 5.5 if eaves < 9 else 6.5)
    ws.add_opening("wAB", length * 0.30, "roller", width=dw, height=dh)
    ws.add_opening("wAB", length * 0.30 + dw / 2 + 1.8, "door")
    ws.add_opening("wAB", length * 0.72, "roller", width=dw, height=dh)
    ws.add_opening("wDA", width / 2, "roller", width=dw, height=dh, open=1.0)
    for x in (length * 0.15, length * 0.5, length * 0.85):                   # windows high in the back wall
        if x - 2.0 > 0.5 and x + 2.0 < length - 0.5:
            ws.add_opening("wCD", x, "window", width=4.0, height=1.2, sill=eaves - 2.6)
    ws.cranes.append(R.new_entry(ws, "r1", capacity_t=cap, girders=2, name="Workshop crane"))
    return ws


def _hook_high(ws: W.Workshop) -> tuple[float, list]:
    placed = R.plan(ws)
    if not placed or not placed[0].matrix:
        return 0.0, ["no crane"]
    p = placed[0]
    return C.sizes(p.crane).hook_high, p.problems


def plan(lo, hi, choices: dict | None = None) -> Plan:
    """The background round a machine whose box is ``lo`` … ``hi`` (world, metres; its floor = ``lo[2]``)."""
    ch = dict(choices or {})
    w, d, h = (max(0.2, float(b) - float(a)) for a, b in zip(lo, hi))
    cx, cy = (float(lo[0]) + float(hi[0])) / 2.0, (float(lo[1]) + float(hi[1])) / 2.0
    notes = []
    width = max(MIN_WIDTH, _up(d + 2 * AISLE_Y + 2 * WALL_ZONE, 1.0))
    if width > MAX_WIDTH:
        notes.append(f"The machine is {d:.1f} m across: the hall is as wide as a crane spans (35 m), the machine fills it.")
        width = MAX_WIDTH
    length = max(MIN_LENGTH, _up(w + 2 * AISLE_X + WELD_BAYS + LOAD_BAY, BAY))
    cap = float(ch.get("capacity_t") or capacity_for(w, d, h))
    need = h + CLEAR_OVER
    eaves = max(MIN_EAVES, _up(h + 4.0, 0.5))
    for _ in range(40):
        ws = _hall(length, width, eaves, cap)
        hook, probs = _hook_high(ws)
        if hook >= need or eaves >= MAX_EAVES:
            break
        eaves = min(MAX_EAVES, _up(eaves + max(0.5, need - hook), 0.5))
    lamp = R.plan(ws)[0].lamp_drop                  # the lamps hang above the crane (0623's Add crane does the same)
    if lamp is not None:
        ws.rooms[0].lamp_drop = lamp
        probs = R.plan(ws)[0].problems
    if hook < need:
        notes.append(f"The machine is {h:.1f} m tall: the hook clears it by {hook - h:.1f} m only.")
    # the hall's corner A so that the machine stands across the middle, a little towards the open door's load bay
    mid_x = LOAD_BAY + (length - LOAD_BAY - WELD_BAYS) / 2.0
    ox, oy = cx - mid_x, cy - width / 2.0
    for k, (x, y) in list(ws.nodes.items()):
        ws.nodes[k] = (x + ox, y + oy)
    for c in ws.columns:
        c.x, c.y = c.x + ox, c.y + oy
    ws.more["background"] = {"format": FORMAT, "kind": "WORKSHOP_CRANE", "box": [list(map(float, lo)), list(map(float, hi))],
                             "capacity_t": cap}
    ws.more["background"]["fingerprint"] = fingerprint(ws)
    # contents in the root's frame (origin on the floor under the machine's middle)
    ax, ay = ox - cx, oy - cy                      # corner A in that frame
    contents = _contents(ax, ay, length, width, eaves, (w, d, h))
    yard = [S.Box("asphalt", ax - 15.0, ay + width / 2.0, -0.2, 30.0, max(30.0, width + 10.0), 0.2)]
    z = float(lo[2])
    pick = (ox + LOAD_BAY / 2.0, cy, z + 1.0)
    place = (cx, cy, float(hi[2]) + 0.6)
    return Plan(ws, contents, yard, pick, place, (length, width, eaves), (ox, oy), cap, notes + list(probs))


def _contents(ax, ay, L, Wd, eaves, machine) -> list:
    """Welding bays at the back end, a cantilever rack with steel along the back wall, plates on trestles, gas bottles,
    a tool trolley and benches along the front wall – never in the machine's space or the aisles beside it."""
    rng = random.Random(639)
    mw, md, _mh = machine
    out: list = []
    x_back = ax + L - WELD_BAYS                    # the welding bays' line
    # welding bays: three booths with screens (curtains) and a table each
    bw = (Wd - 2 * WALL_ZONE) / 3.0
    for i in range(3):
        y0 = ay + WALL_ZONE + i * bw
        out.append(S.Box("weld_curtain", x_back + 0.1, y0 + bw / 2, 0.15, 0.03, bw - 0.4, 1.9))        # front screen
        for yy in (y0 + 0.1, y0 + bw - 0.1):
            out.append(S.Box("weld_curtain", x_back + WELD_BAYS / 2, yy, 0.15, WELD_BAYS - 1.2, 0.03, 1.9))
        for xx in (x_back + 0.1, x_back + WELD_BAYS - 1.1):
            for yy in (y0 + 0.1, y0 + bw - 0.1):
                out.append(S.Tube("galvanized", (xx, yy, 0.0), (xx, yy, 2.1), 0.025, 8))
        out.append(S.Box("machine_dark", x_back + WELD_BAYS / 2, y0 + bw / 2, 0.0, 1.5, 1.0, 0.8))      # table
        out.append(S.Box("steel_plate", x_back + WELD_BAYS / 2, y0 + bw / 2, 0.8, 1.6, 1.1, 0.02))
        out.append(S.Box("cabinet_red", x_back + WELD_BAYS - 1.6, y0 + 0.6, 0.0, 0.6, 0.5, 0.9))         # welder
    # gas bottles in a rack beside the bays
    gx, gy = x_back - 1.2, ay + Wd - WALL_ZONE + 0.5
    out.append(S.Box("galvanized", gx, gy, 0.0, 1.4, 0.5, 0.05))
    for i in range(6):
        out.append(S.Tube("bottle_grey" if i % 3 else "bottle_red", (gx - 0.55 + i * 0.22, gy, 0.05),
                          (gx - 0.55 + i * 0.22, gy, 1.55), 0.11, 12))
    # cantilever rack with steel bars along the back long wall (+y), from the load bay towards the welding bays
    ry = ay + Wd - 0.6
    x0, x1 = ax + LOAD_BAY + 1.0, x_back - 3.0
    if x1 - x0 > 3.0:
        for x in [x0 + i * (x1 - x0) / 3.0 for i in range(4)]:
            out.append(S.Box("rack_blue", x, ry + 0.35, 0.0, 0.25, 0.3, 3.0))
            for z in (0.6, 1.4, 2.2):
                out.append(S.Beam("rack_blue", (x, ry + 0.35, z), (x, ry - 0.55, z + 0.08), 0.12, 0.1))
        for z in (0.68, 1.48, 2.28):
            for k in range(rng.randint(3, 6)):
                yk = ry - 0.45 + k * 0.14
                if rng.random() < 0.5:
                    out.append(S.Tube("steel_bar", (x0 - 0.6, yk, z + 0.06), (x1 + 0.6, yk, z + 0.06), 0.05, 10))
                else:
                    out.append(S.Beam("steel_bar", (x0 - 0.6, yk, z + 0.03), (x1 + 0.6, yk, z + 0.03), 0.1, 0.1))
    # plates on trestles near the load bay (front side)
    px, py = ax + LOAD_BAY + 2.5, ay + WALL_ZONE + 1.2
    for dx in (-1.2, 1.2):
        out.append(S.Box("machine_dark", px + dx, py, 0.0, 0.2, 1.6, 0.75))
    for k in range(4):
        out.append(S.Box("steel_plate", px, py, 0.75 + k * 0.025, 3.0, 1.5, 0.02))
    # benches and a tool trolley along the front wall, between the doors
    for i, bx in enumerate((ax + L * 0.48, ax + L * 0.58)):
        b = [S.Box("bench_top", 0.0, 0.0, 0.85, 2.0, 0.8, 0.05)]
        for x in (-0.95, 0.95):
            for y in (-0.35, 0.35):
                b.append(S.Box("machine_dark", x, y, 0.0, 0.05, 0.05, 0.85))
        b.append(S.Box("cabinet_red", -0.6, 0.0, 0.18, 0.55, 0.6, 0.6))
        out += S.place(b, bx, ay + 0.9, 0.0)
    out += S.place([S.Box("cabinet_red", 0.0, 0.0, 0.1, 0.8, 0.5, 0.9)], ax + L * 0.53, ay + 2.4, 0.0)
    # nothing in the machine's space or the aisles beside it
    keep = (mw / 2 + 1.2, md / 2 + 1.2, 99.0)
    return [sh for sh in out if not S.overlaps_keepout(sh, keep)]
