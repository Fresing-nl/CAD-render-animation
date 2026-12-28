"""The small workshop of the background "Workshop with overhead crane" (task 0639d): a room that fits a small machine
closely, with a light crane under its roof. No Blender. ``core/bg_workshop.py`` (**B**) asks this module for
``choices["size"] == "SMALL"``: ``plan`` is its rule set, ``groups`` what stands in the room.

* **The room:** the machine, ``WALK`` round it and ``BENCH_WALL`` more along one long side; at least ``LEAST`` inside.
  Its long side goes along the machine's, so a machine that is deeper than wide gets the room turned by 90°. The open
  roller door is in an end wall (``B.END_WALL``: the yard lies outside it), a personnel door in the front wall, windows.
* **Its height:** from ``EAVES[0]`` up in steps until the hook passes ``CLEAR_OVER`` over the machine, ``EAVES[1]`` at most.
* **The crane:** 0831b's light crane, hung from the roof, as big as the room lets it be (``core/workshop_small.py``: its
  place and sizes are never stored here); its load by the machine's footprint – a picture's rule of thumb.
* **A machine too big for it** (``too_big``): ``B.plan`` makes the crane hall and says so.
"""

from __future__ import annotations

import math
import random

from . import props_detail as P
from . import surroundings as S
from . import workshop as W
from . import workshop_crane as C
from . import workshop_runway as R
from . import workshop_small as SMALL
from . import workshop_stands as ST

WALK = 1.5             # m free round the machine
BENCH_WALL = 0.8       # m more along the back wall: bench, cabinet, shelf
LEAST = (5.0, 4.0)     # m inside, at least
EAVES = (2.6, 5.0)     # m, lowest and highest
STEP = 0.1
CLEAR_OVER = 0.5       # m the hook at its highest stays above the machine's top
MOST_AREA = 6.0        # m² of footprint, and
MOST_HIGH = 3.0        # m of height: a bigger machine needs the crane hall
NEEDS_HALL = "Your machine needs the crane hall."
FRONT_WALL = "wAB"     # the personnel door's wall
CRANE_NAME = "Light crane"


def too_big(w: float, d: float, h: float) -> bool:
    return w * d > MOST_AREA + 1e-6 or h > MOST_HIGH + 1e-6


def capacity_for(w: float, d: float) -> float:
    """0.5 t over a bench machine, 1 or 2 t over a bigger one (a rule of thumb; nothing is checked with it)."""
    return 0.5 if w * d <= 1.0 + 1e-6 else 1.0 if w * d <= 3.0 + 1e-6 else 2.0


def _up(v: float, step: float) -> float:
    return math.ceil(v / step - 1e-6) * step


def _room(inner: tuple, eaves: float, cap: float, level: float, mid: float) -> W.Workshop:
    """The room with its doors, windows and crane, its door end at x = 0, the bench wall at the back; ``mid``: how far
    the machine's middle lies from the front wall's face."""
    t = W.sizes(eaves).outer
    length, width = inner[0] + t, inner[1] + t
    ws = W.rectangle(length, width, eaves=eaves, roof="pitched", pitch=8.0, name="Workshop", doors=False)
    r = ws.room("r1")
    r.level, r.columns, r.lamps, r.roof_lights = level, "none", "line", 0
    for wall in ws.walls:                                   # brick outside, painted blockwork inside
        wall.material, wall.lining = "brick", "block"
    y = mid + t / 2.0
    wide = min(3.0, 2.0 * mid - 1.7)                  # (its way in keeps off the bench wall)
    high = round(min(3.0, eaves - 0.75), 2)
    ws.add_opening("wDA", width - y, "roller", width=round(max(1.6, wide), 2), height=high, open=1.0)
    ws.add_opening("wAB", length - 1.0, "door", width=0.9, height=min(2.1, eaves - 0.45))
    ws.add_opening("wAB", (length - 1.0) / 2.0, "window", width=1.6, height=0.9, sill=1.1)
    ws.add_opening("wBC", y, "window", width=min(1.8, 2.0 * y - 1.0), height=0.9, sill=1.1)
    ws.cranes.append(ST.new_entry(ws, "LIGHT", {"room": "r1"}, capacity_t=cap, name=CRANE_NAME))
    return ws


def _crane(ws: W.Workshop):
    got = R.plan(ws)
    if got and got[0].made and R.lamps_clear(ws, got[0]):
        got = R.plan(ws)
    return got[0] if got and got[0].made else None


def hook_high(crane) -> float:
    return C.sizes(C.fitted(crane.crane)).hook_high


def plan(lo, hi, ch: dict):
    from . import bg_workshop as B
    w, d, h = (max(0.2, float(b) - float(a)) for a, b in zip(lo, hi))
    turned = d > w + 1e-6                                   # (the room's long side along the machine's)
    a, b = (d, w) if turned else (w, d)
    gap = float(ch.get("floor_gap") or 0.0)
    level, top = float(lo[2]) - gap, h + gap
    width = max(LEAST[1], _up(b + 2 * WALK + BENCH_WALL, STEP))
    length = max(LEAST[0], _up(a + 2 * WALK, STEP), width + STEP)       # (the ridge and the crane's tracks run along x)
    mid = (width - BENCH_WALL) / 2.0
    cap = float(ch.get("capacity_t") or capacity_for(w, d))
    n = 0
    while True:
        eaves = round(min(EAVES[1], EAVES[0] + n * STEP), 3)
        ws = _room((length, width), eaves, cap, level, mid)
        crane = _crane(ws)
        hook = hook_high(crane) if crane is not None else 0.0
        need = max(top + CLEAR_OVER, SMALL.HOOK_LEAST)
        if eaves >= EAVES[1] or (crane is not None and hook >= need - 1e-6 and not crane.problems):
            break                                           # (a problem: a lamp in its way; a higher roof takes it out)
        n += max(1, int((need - hook) / STEP + 1e-6)) if crane is not None else 1
    notes = []
    if crane is not None and hook < top + CLEAR_OVER - 1e-6:
        notes.append(f"The crane's hook passes {hook - top:.1f} m over the machine." if hook > top + 0.05 else
                     "The crane's hook does not pass over the machine.")
    # the machine's middle: halfway along, ``mid`` from the front wall
    t = W.sizes(eaves).outer
    px, py = length / 2.0 + t / 2.0, mid + t / 2.0
    cx, cy = (float(lo[0]) + float(hi[0])) / 2.0, (float(lo[1]) + float(hi[1])) / 2.0
    for k, (x, y) in list(ws.nodes.items()):
        x, y = x - px, y - py
        ws.nodes[k] = (cx - y, cy + x) if turned else (cx + x, cy + y)
    return B.Plan(ws, (length, width, eaves), ws.nodes["A"], level, cap if crane is not None else 0.0, _crane(ws), notes)


# ------------------------------------------------------------------------------------------------- what stands in it

def _spanner(x: float, z: float, y: float, size: float) -> list:
    """An open-ended spanner hanging on the board, ``size`` m long."""
    r = 0.045 * size + 0.004
    return [S.Box("galvanized", x, y, z - size, 0.09 * size + 0.004, 0.006, size),
            S.Tube("galvanized", (x, y - 0.004, z), (x, y + 0.004, z), r * 1.7, 6),
            S.Tube("galvanized", (x, y - 0.004, z - size), (x, y + 0.004, z - size), r * 1.5, 12)]


def _tool_board(x: float, back: float, wide: float) -> list:
    """A grey board on the wall over the bench: spanners by size, hammers, screwdrivers, a saw, a row of bins."""
    y = back - 0.03
    f = y - 0.022                                           # the tools' plane, in front of the board
    s = [P.rbox("cabinet_grey", x, y, 1.18, wide, 0.024, 0.80, 0.006, 1)]
    x0, k = x - wide / 2.0, wide / 1.6
    for i in range(8):
        s += _spanner(x0 + (0.10 + 0.065 * i) * k, 1.90, f, 0.30 - 0.022 * i)
    for i, hand in enumerate(("cabinet_red", "bench_top")):  # two hammers
        hx = x0 + (0.72 + 0.17 * i) * k
        s += [S.Tube(hand, (hx, f, 1.58), (hx, f, 1.87), 0.013, 8), S.Box("machine_dark", hx, f, 1.86, 0.11, 0.03, 0.035)]
    for i in range(6):                                      # screwdrivers
        sx = x0 + (1.04 + 0.055 * i) * k
        s += [S.Tube("cabinet_red" if i % 2 else "line_yellow", (sx, f, 1.80), (sx, f, 1.90), 0.013, 8),
              S.Tube("galvanized", (sx, f, 1.62 + 0.015 * i), (sx, f, 1.80), 0.004, 6)]
    hx = x0 + 1.46 * k                                      # a square and a level
    s += [S.Box("galvanized", hx, f, 1.52, 0.03, 0.006, 0.38), S.Box("galvanized", hx - 0.055, f, 1.87, 0.14, 0.006, 0.03)]
    n = max(3, int(wide / 0.17))
    for i in range(n):                                      # bins for screws along the foot
        bx = x0 + wide * (i + 0.5) / n
        s += [P.rbox("bin_blue", bx, f - 0.055, 1.22, 0.13, 0.11, 0.07, 0.008, 1),
              S.Box("machine_dark", bx, f - 0.055, 1.286, 0.108, 0.088, 0.006)]
    return s


def _vice(x: float, y: float, z: float) -> list:
    """A bench vice, its jaws towards -y."""
    return [S.Tube("machine_blue", (x, y, z), (x, y, z + 0.035), 0.085, 20), P.rbox("machine_blue", x, y, z + 0.035, 0.11, 0.17, 0.075, 0.015, 2),
            P.rbox("machine_blue", x, y - 0.03, z + 0.10, 0.15, 0.045, 0.075, 0.008, 1),
            P.rbox("machine_blue", x, y - 0.125, z + 0.05, 0.15, 0.05, 0.125, 0.008, 1),
            S.Box("galvanized", x, y - 0.057, z + 0.135, 0.15, 0.01, 0.042), S.Box("galvanized", x, y - 0.096, z + 0.135, 0.15, 0.01, 0.042),
            S.Tube("galvanized", (x, y - 0.21, z + 0.075), (x, y - 0.14, z + 0.075), 0.014, 12),
            S.Tube("galvanized", (x - 0.10, y - 0.195, z + 0.055), (x + 0.10, y - 0.195, z + 0.095), 0.006, 8)]


def _bench(x: float, back: float, wide: float, detailed: bool) -> list:
    """A workbench with drawers, a vice and a few things on it, the tool board over it."""
    y, z = back - 0.36, 0.88
    s = [P.rbox("bench_top", x, y, z - 0.045, wide, 0.70, 0.045, 0.006, 1), S.Box("machine_dark", x, y, 0.20, wide - 0.12, 0.56, 0.025)]
    s += [S.Box("machine_dark", x + sx * (wide / 2 - 0.06), y + sy * 0.30, 0.0, 0.06, 0.06, z - 0.045) for sx in (-1, 1) for sy in (-1, 1)]
    s += [S.Box("machine_dark", x, y + 0.30, 0.70, wide - 0.18, 0.04, 0.10)]
    dx = x - wide / 2 + 0.42                                # the drawers
    s.append(P.rbox("cabinet_red", dx, y - 0.01, 0.235, 0.52, 0.60, 0.59, 0.008, 1))
    for i in range(4):
        dz = 0.25 + 0.142 * i
        s += [P.rbox("cabinet_red", dx, y - 0.318, dz, 0.48, 0.018, 0.13, 0.004, 1),
              S.Tube("galvanized", (dx - 0.14, y - 0.338, dz + 0.10), (dx + 0.14, y - 0.338, dz + 0.10), 0.006, 8)]
    s += _vice(x + wide / 2 - 0.30, y - 0.22, z)
    s += [P.rbox("machine_dark", x - 0.05, y + 0.12, z, 0.42, 0.20, 0.17, 0.02, 2),          # a tool box and a rag of parts
          S.Tube("galvanized", (x - 0.21, y + 0.12, z + 0.21), (x + 0.11, y + 0.12, z + 0.21), 0.010, 8)]
    s += [S.Tube("galvanized", (x - 0.21 + 0.32 * i, y + 0.12, z + 0.165), (x - 0.21 + 0.32 * i, y + 0.12, z + 0.21), 0.008, 8) for i in (0, 1)]
    if detailed:
        s += [S.Tube("galvanized", (dx - 0.05 + 0.13 * i, y - 0.05 * i, z), (dx - 0.05 + 0.13 * i, y - 0.05 * i, z + 0.05 + 0.02 * i), 0.045, 20)
              for i in range(3)]
        s += [P.rbox("cardboard", x + wide / 2 - 0.30, y + 0.18, z, 0.30, 0.24, 0.16, 0.004, 1, 0.15),
              P.rbox("bin_blue", x - 0.10, y, 0.225, 0.40, 0.45, 0.22, 0.01, 1)]
    return s + _tool_board(x, back, wide - 0.1)


def _cabinet(x: float, back: float) -> list:
    """A steel cabinet with two doors."""
    y = back - 0.22
    s = [P.rbox("cabinet_grey", x, y, 0.06, 0.95, 0.42, 1.84, 0.008, 1), S.Box("machine_dark", x, y + 0.01, 0.0, 0.89, 0.36, 0.06)]
    for k in (-1, 1):
        s += [P.rbox("cabinet_grey", x + k * 0.234, y - 0.218, 0.09, 0.455, 0.018, 1.78, 0.004, 1),
              S.Box("machine_dark", x + k * 0.045, y - 0.233, 0.95, 0.018, 0.014, 0.16)]
        s += [S.Box("machine_dark", x + k * 0.234, y - 0.2275, z, 0.18, 0.003, 0.008) for z in (1.68, 1.71, 1.74)]
    return s


def _shelf(x: float, back: float, rng, detailed: bool) -> list:
    """A small rack: boxes, bins and tins on four shelves."""
    y, wide, deep, high = back - 0.24, 1.0, 0.45, 1.9
    s = [S.Box("rack_blue", x + sx * (wide / 2 - 0.02), y + sy * (deep / 2 - 0.02), 0.0, 0.04, 0.04, high) for sx in (-1, 1) for sy in (-1, 1)]
    for i, z in enumerate((0.12, 0.62, 1.12, 1.62)):
        s.append(S.Box("galvanized", x, y, z, wide - 0.01, deep - 0.01, 0.03))
        at = x - wide / 2 + 0.07
        while True:
            w = rng.choice((0.16, 0.20, 0.28, 0.32))
            if at + w > x + wide / 2 - 0.06:
                break
            what = rng.random()
            tall = min(0.40, rng.uniform(0.13, 0.36)) if i < 3 else rng.uniform(0.12, 0.24)
            if not detailed and what > 0.88:
                pass                                        # (a gap)
            elif w == 0.16:
                s.append(S.Tube(rng.choice(("machine_blue", "cabinet_red", "cabinet_grey")), (at + 0.08, y - 0.08, z + 0.03),
                                (at + 0.08, y - 0.08, z + 0.03 + 0.19), 0.075, 20))
            else:
                s.append(P.rbox("cardboard" if what < 0.5 else "bin_blue", at + w / 2, y - 0.01, z + 0.03, w - 0.02, 0.36, tall, 0.006, 1,
                                rng.uniform(-0.04, 0.04)))
            at += w + 0.02
    return s


def _extinguisher(x: float, back: float) -> list:
    """A fire extinguisher on the wall."""
    y = back - 0.10
    return [S.Tube("cabinet_red", (x, y, 0.75), (x, y, 1.20), 0.075, 20), S.Tube("cabinet_red", (x, y, 1.20), (x, y, 1.25), 0.045, 16),
            S.Tube("machine_dark", (x, y, 1.25), (x, y, 1.31), 0.02, 10), S.Box("machine_dark", x, y - 0.03, 1.31, 0.025, 0.13, 0.02),
            P.sweep("rubber", P.rounded_path([(x, y - 0.02, 1.28), (x + 0.10, y - 0.02, 1.28), (x + 0.10, y - 0.02, 0.86)], 0.05, 4), 0.009, 8, True),
            S.Box("machine_dark", x, back - 0.013, 0.95, 0.05, 0.024, 0.2)]


def groups(sp, detailed: bool) -> list:
    """What stands along the bench wall, from the far end to the door: a shelf, the bench under its tool board, a cabinet;
    in a longer room a tool trolley and a second cabinet too. ``[(kind, how many at most, shapes), …]`` as ``B._groups``."""
    rng = random.Random(6394)
    back = sp.width - sp.gap - 0.002
    end = sp.length - sp.gap
    out = [("shelf", 1, _shelf(end - 0.56, back, rng, detailed))]
    wide = 2.0
    x = end - 1.16
    out.append(("workbench", 1, _bench(x - wide / 2, back, wide, detailed)))
    x -= wide + 0.12
    out.append(("cabinet", 1, _cabinet(x - 0.48, back)))
    x -= 1.12
    out.append(("extinguisher", 1, _extinguisher(x - 0.10, back)))
    x -= 0.30
    trolley = S.recolor(P.tool_trolley_detailed(), {"trolley_red": "cabinet_red", "trolley_grey": "cabinet_grey", "aluminium": "galvanized"})
    out.append(("trolley", 1, S.place(trolley, x - 0.45, back - 0.32, 0.0)))
    out.append(("cabinet 2", 1, _cabinet(x - 1.55, back)))
    return out
