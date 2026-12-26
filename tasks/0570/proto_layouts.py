"""Task 0570: prototype layouts of new backgrounds, from today's pieces (``core/surroundings.py`` Box / Beam / Tube /
Quad / Loft, its hall, containers, pallets, benches, racks; the props' light shapes). Pure Python, like the app's own
``build(kind, size, detail)``: each returns a ``Layout`` in the machine's frame (floor z = 0).

    workshop(size)          fabrication hall with a crane runway (the crane itself is a scenery model: proto_crane)
    drydock(size, variant)  "deck" = the machine on the deck of a vessel in a graving dock (the star),
                            "floor" = the machine on the dock floor, "floating" = a vessel in a floating dock
    building_site(size)     0311 A1
    yard(size)              0311 A3: industrial yard beside a hall
"""

from __future__ import annotations

import math
import random

from fresing_render.core import surroundings as S
from fresing_render.core.surroundings import Beam, Box, Layout, Loft, Quad, Tube, place

APP_BUILD = S.build          # the app's own build (proto_render patches S.build for the run)

# ---------------------------------------------------------------------------------------------------------------
# the workshop with a working overhead crane
# ---------------------------------------------------------------------------------------------------------------


def crane_fit(size) -> dict:
    """Runway and hall for the machine: the hook clears the machine, the crane clears the roof trusses."""
    w, d, h = size
    kx, ky, kh = S.keepout_for(w, d, h)
    hx, hy, hh = S.hall_size("ASSEMBLY", w, d, h)
    rail_z = max(6.0, kh + 2.0)                 # hook bottom ≈ rail - 1.3 m, above the machine's space
    hh = max(hh, rail_z + 4.6)                  # crane top ≈ rail + 3 m, under the trusses (1.6 m deep)
    span = 2 * hy - 1.2
    return {"hall": (hx, hy, hh), "rail_z": rail_z, "span": span, "lift": rail_z - 1.5,
            "runway": hx - 3.0}


def workshop(size, detail="DETAILED") -> Layout:
    fit = crane_fit(size)
    hx, hy, hh = fit["hall"]
    old_size, old_crane, old_contents = S.hall_size, S._crane, S._assembly
    try:
        S.hall_size = lambda kind, w, d, h: (hx, hy, hh)
        S._crane = lambda *a, **k: None                       # the old yellow scenery crane goes
        S._assembly = _workshop_contents
        lay = APP_BUILD("ASSEMBLY", size, detail)
    finally:
        S.hall_size, S._crane, S._assembly = old_size, old_crane, old_contents
    lay.kind = "WORKSHOP"
    # runway: a beam on brackets along each long wall, the rail on top
    rz = fit["rail_z"]
    yb = hy - 0.6
    runway = []
    for y in (-yb, yb):
        runway.append(Beam("crane_yellow", (-hx, y, rz - 0.35), (hx, y, rz - 0.35), 0.35, 0.6))
        runway.append(Beam("rail_steel", (-hx, y, rz - 0.03), (hx, y, rz - 0.03), 0.07, 0.06))
        for x in S._steps(-hx, hx, 7.5):
            xc = max(-hx + 0.25, min(hx - 0.25, x))
            runway.append(Box("steel_column", xc, y - math.copysign(0.05, y), rz - 1.4, 0.36, 0.5, 0.75))
        # end stops
        for x in (-hx + 0.4, hx - 0.4):
            runway.append(Box("crane_yellow", x, y, rz, 0.3, 0.4, 0.45))
    lay.add("high", runway)
    # the open roller door at the far end (-x): daylight and the yard beyond (opening cut into the end wall)
    _open_door(lay, hx, hy, hh)
    lay.fit = fit
    return lay


def _workshop_contents(lay, hx, hy, hh, detailed, rng) -> None:
    kx, ky, _ = lay.keepout
    # welding bays along +y: a bench in each, orange curtains on three sides
    bays = S._wall_slots(hx, hy, lay.keepout, 3.2, 4.0, 1.5, sides=("+y",))[:3]
    for x, y, rot in bays:
        sh = [Box("bench_top", 0.0, 0.0, 0.8, 2.4, 1.0, 0.06)]
        for dx in (-1.1, 1.1):
            for dy in (-0.4, 0.4):
                sh.append(Box("machine_dark", dx, dy, 0.0, 0.08, 0.08, 0.8))
        sh += S._frame(0.0, 0.0, 1.8, 0.8, 0.7)
        sh = [*place(sh, 0.0, 0.0, 0.86)[:0], *sh]
        for qx0, qy0, qx1, qy1 in ((-2.0, -1.6, -2.0, 1.6), (2.0, 1.6, 2.0, -1.6), (-2.0, 1.6, 2.0, 1.6)):
            for (ax, ay, bx, by) in ((qx0, qy0, qx1, qy1), (qx1, qy1, qx0, qy0)):
                sh.append(Quad("curtain", ((ax, ay, 0.15), (ax, ay, 2.0), (bx, by, 2.0), (bx, by, 0.15))))
            sh.append(Beam("galvanized", (qx0, qy0, 2.05), (qx1, qy1, 2.05), 0.04, 0.04))
            for px, py in ((qx0, qy0), (qx1, qy1)):
                sh.append(Tube("galvanized", (px, py, 0.0), (px, py, 2.05), 0.025, 8))
        sh += place(S.prop_shapes("GAS_RACK", "LIGHT"), 1.3, -1.0, 0.0, math.pi)
        lay.put("contents", place(sh, x, y - 0.4, 0.0, 0.0))
    # a cantilever rack with steel sections along -y
    for x, y, rot in S._wall_slots(hx, hy, lay.keepout, 1.4, 6.0, 2.0, sides=("-y",))[:2]:
        sh = []
        for dx in (-2.6, 0.0, 2.6):
            sh.append(Box("rack_blue", dx, 0.5, 0.0, 0.25, 0.3, 2.6))
            sh.append(Box("rack_blue", dx, 0.2, 0.0, 0.25, 1.1, 0.12))
            for z in (0.5, 1.2, 1.9):
                sh.append(Box("rack_blue", dx, 0.0, z, 0.12, 1.1, 0.1))
        for k, z in enumerate((0.6, 1.3, 2.0)):
            for j in range(rng.randint(3, 6)):
                yy = -0.35 + j * 0.13
                sh.append(Beam("rust_steel" if (j + k) % 2 else "primer", (-3.0, yy, z + 0.06), (3.0, yy, z + 0.06),
                               0.1, 0.1))
        lay.put("contents", place(sh, x, y + 0.2, 0.0, 0.0))
    # steel plates on trestles, pallets of parts, a tool trolley, near the machine but outside its space
    x = -kx - 3.5
    if x - 2.0 > -hx + 1.0:
        sh = []
        for dx in (-1.2, 1.2):
            sh += [Box("machine_dark", dx, 0.0, 0.0, 0.12, 1.4, 0.7)]
        for k in range(4):
            sh.append(Box("rust_steel", 0.0, 0.0, 0.7 + k * 0.025, 3.0, 1.5, 0.02))
        lay.put("contents", place(sh, x, ky * 0.3, 0.0, math.pi / 2))
        lay.put("contents", place(S.pallet_load(rng), x + 0.6, -ky - 1.5))
    lay.put("contents", place(S.prop_shapes("TOOL_TROLLEY", "LIGHT"), kx + 1.2, ky + 0.8, 0.0, 0.3))
    lay.put("contents", place(S.prop_shapes("IBC", "LIGHT"), -kx - 1.2, ky + 1.6, 0.0, 0.0))
    for x, y, rot in S._wall_slots(hx, hy, lay.keepout, 0.8, 2.0, 2.5, sides=("-y",))[2:5]:
        lay.put("contents", place(S._bench(rng), x, y, 0.0, rot))


def _open_door(lay, hx, hy, hh):
    shell = lay.parts["shell"]
    dw, dh = min(8.0, hy), min(7.0, hh - 2.5)
    y0, y1 = -dw / 2 + 2, dw / 2 + 2

    def is_end(q):
        return isinstance(q, Quad) and all(abs(p[0] + hx) < 0.05 for p in q.pts)

    keep = [q for q in shell if not is_end(q)]
    # the end wall in three pieces round the opening (inside faces towards +x, as the app draws them)
    def wall(ya, yb, z0, z1, mat="wall_panel", inset=0.0):
        x = -hx + inset
        return Quad(mat, ((x, yb, z0), (x, yb, z1), (x, ya, z1), (x, ya, z0)))
    keep += [wall(-hy, y0, 0.0, hh), wall(y1, hy, 0.0, hh), wall(y0, y1, dh, hh),
             wall(-hy, y0, 0.0, 1.4, "wall_dado", 0.01), wall(y1, hy, 0.0, 1.4, "wall_dado", 0.01)]
    # the door rolled up: its box over the opening
    keep.append(Box("door", -hx + 0.35, (y0 + y1) / 2, dh, 0.6, dw + 0.4, 0.6))
    lay.parts["shell"] = keep
    # the yard outside: asphalt, a fence line far off, a hall across the yard (its wall in daylight)
    lay.add("floor", [Box("asphalt", -hx - 30.0, 0.0, -0.2, 60.0, 80.0, 0.2)])
    lay.add("structure", [Box("wall_panel_out", -hx - 34.0, 2.0, 0.0, 14.0, 40.0, 9.0)])
    lay.add("contents", place(S.container(), -hx - 9.0, 6.5, 0.0, 0.2))


# ---------------------------------------------------------------------------------------------------------------
# drydock
# ---------------------------------------------------------------------------------------------------------------

DOCK_FLOOR = -11.0            # deck variant: the dock floor below the deck (freeboard 3 + draught 6 + blocks 1.6 …)


def _hull_rings(L, B, T_keel, z_deck, x0, n=18, bow=0.22, stern=0.12):
    """An invented work-vessel hull as Loft rings (stations along x): flat bottom, round bilge, raked bow,
    transom stern. z from the keel (T_keel) to the deck (z_deck)."""
    rings = []
    for i in range(n + 1):
        t = i / n
        x = x0 + t * L
        # half beam along the length: full in the middle, narrowing to the bow (t -> 1) and the stern a little
        if t > 1 - bow:
            u = (t - (1 - bow)) / bow
            k = math.sqrt(max(0.0, 1 - u ** 1.6)) * 0.97 + 0.03
        elif t < stern:
            k = 0.85 + 0.15 * t / stern
        else:
            k = 1.0
        hb = B / 2 * k
        keel = T_keel + (0.0 if t > stern else (1 - t / stern) * 1.6)   # the stern rises (a skeg area)
        if t > 1 - bow:
            keel = T_keel + ((t - (1 - bow)) / bow) ** 2 * (z_deck - T_keel) * 0.55
        r = min(1.6, hb * 0.5, (z_deck - keel) * 0.4)
        ring = []
        # half section from the deck edge down round the bilge to the keel line, then mirrored
        pts = [(hb, z_deck), (hb, keel + r)]
        for a in range(1, 6):
            ang = a / 6 * math.pi / 2
            pts.append((hb - r + r * math.cos(ang), keel + r - r * math.sin(ang)))
        pts.append((0.0, keel))
        full = pts + [(-y, z) for y, z in reversed(pts[:-1])]
        for y, z in full:
            ring.append((x, y, z))
        rings.append(ring[::-1])          # this order makes the skin face outwards (Loft's winding)
    return rings


def _vessel(L, B, depth, x0, z_keel, red_to):
    """Hull (grey above, antifouling red below ``red_to``) as two Lofts split along z, deck plate, a deckhouse."""
    z_deck = z_keel + depth - 0.08      # the hull's lid just under the deck plate (one plane = black, self-shadowed)
    rings = _hull_rings(L, B, z_keel, z_deck, x0)
    lower = [[(x, y, min(z, red_to)) for x, y, z in r] for r in rings]
    upper = [[(x, y, max(z, red_to)) for x, y, z in r] for r in rings]
    return [Loft("antifoul", lower, closed=True, smooth=False), Loft("hull_grey", upper, closed=True, smooth=False)]


def drydock(size, variant="deck", detail="DETAILED") -> Layout:
    w, d, h = size
    lay = Layout("DRYDOCK", keepout=S.keepout_for(w, d, h))
    kx, ky, kh = lay.keepout
    lay.view_radius = max(8.0, 2.6 * max(w, d, h))
    rng = random.Random(1234)
    if variant == "floating":
        return _floating(lay, w, d, h, rng)
    if variant == "deck":
        L = max(70.0, 2 * kx + 50.0)
        B = max(18.0, 2 * ky + 6.0)
        depth = 7.5
        z_keel = -depth
        x0 = -L * 0.55                            # the machine stands on the after deck (-x = stern side)
        floor = z_keel - 1.6                       # keel blocks 1.6 m
        lay.add("structure", _vessel(L, B, depth, x0, z_keel, z_keel + 4.0))
        lay.add("floor", [Box("deck", x0 + L * 0.42, 0.0, -0.25, L * 0.8, B - 0.2, 0.25)])
        # bulwark + rails, a deckhouse forward
        lay.add("structure", S._railing("rail_yellow", x0 + 2, -B / 2 + 0.3, x0 + L * 0.8, -B / 2 + 0.3))
        lay.add("structure", S._railing("rail_yellow", x0 + 2, B / 2 - 0.3, x0 + L * 0.8, B / 2 - 0.3))
        hx0 = x0 + L * 0.66
        lay.add("structure", [Box("deckhouse", hx0 + 6, 0.0, 0.0, 12.0, B - 3.0, 8.0),
                              Box("deckhouse", hx0 + 5, 0.0, 8.0, 8.0, B - 6.0, 3.2),
                              Box("glass_dark", hx0 + 5, 0.0, 9.0, 8.04, B - 5.96, 1.2),
                              Box("glass_dark", hx0 + 6, 0.0, 5.4, 12.04, B - 2.96, 1.0)])
        # keel blocks under the flat bottom, side blocks under the bilges
        for x in S._steps(x0 + 8, x0 + L * 0.75, 2.4):
            lay.add("contents", [Box("keel_wood", x, 0.0, floor, 1.2, 1.8, 0.6),
                                 Box("dock_concrete", x, 0.0, floor + 0.6, 1.1, 1.6, 0.6),
                                 Box("keel_wood", x, 0.0, floor + 1.2, 1.2, 1.8, 0.4)])
        for x in S._steps(x0 + 12, x0 + L * 0.7, 6.0):
            for sy in (-1, 1):
                lay.add("contents", [Box("keel_wood", x, sy * B * 0.32, floor, 1.0, 1.2, 1.6)])
        dock_w = B + 24.0                          # room to see down to the dock floor beside the hull
        dock_l = L + 24.0
        dock_x = x0 + L / 2
        top = 2.0                                  # the dock's edge, 2 m above the deck
    else:                                          # "floor": the machine stands on the dock floor
        dock_w = max(26.0, 2 * ky + 16.0)
        dock_l = max(90.0, 2 * kx + 60.0)
        dock_x = -dock_l * 0.2
        floor = 0.0
        top = max(11.0, kh + 3.0)
        # a hull standing in the dock beyond the machine (a ship being built / repaired)
        L, B, depth = 55.0, 16.0, 8.0
        xv = -kx - 6.0 - L
        lay.add("structure", _vessel(L, B, depth, xv, floor + 1.6, floor + 6.0))
        for x in S._steps(xv + 6, xv + L * 0.75, 2.4):
            lay.add("contents", [Box("keel_wood", x, 0.0, floor, 1.2, 1.8, 1.6)])
        lay.add("contents", [Box("deck", xv + L * 0.4, 0.0, floor + 1.6 + depth - 0.2, L * 0.75, B - 0.6, 0.2)])
    # the dock: floor, stepped side walls (altars), the gate (caisson) at +x, the sea beyond it
    hw = dock_w / 2
    x_gate = dock_x + dock_l / 2
    x_head = dock_x - dock_l / 2
    lay.add("floor", [Box("dock_concrete", dock_x, 0.0, floor - 1.0, dock_l, dock_w, 1.0)])
    # a drain channel along the middle and a yellow line along each side
    lay.add("floor", [Box("machine_dark", dock_x, hw - 1.2, floor, dock_l, 0.4, 0.004),
                      Box("machine_dark", dock_x, -hw + 1.2, floor, dock_l, 0.4, 0.004)])
    steps = 3
    hgt = (top - floor)
    for sy in (-1, 1):
        for k in range(steps):
            z0 = floor + k * hgt / steps
            y_in = sy * (hw + k * 1.2)
            lay.add("structure", [Box("dock_concrete", dock_x, y_in + sy * (6.0 - k * 1.2 + 3.0),
                                      z0, dock_l + 8.0, 2 * (6.0 - k * 1.2 + 3.0) + 0.0, hgt / steps + 0.001)])
    # the head wall and the gate
    lay.add("structure", [Box("dock_concrete", x_head - 5.0, 0.0, floor, 10.0, dock_w + 20.0, top - floor),
                          Box("hull_grey", x_gate + 2.0, 0.0, floor, 4.0, dock_w + 2.0, top - floor - 0.3),
                          Box("rail_yellow", x_gate + 2.0, 0.0, top - 0.3, 4.2, dock_w + 2.2, 0.3)])
    # the yard round the dock (at the top level), its edge with a kerb, bollards, lamp posts, rails for the cranes
    yard = 120.0
    lay.add("structure", [Box("concrete", dock_x - yard / 2 + dock_l / 2 - 1.0, sy * 0.0, top - 0.6,
                              0.0, 0.0, 0.0)] if False else [])
    for sy in (-1, 1):
        yo = sy * (hw + 3 * 1.2 + 6.0)
        lay.add("structure", [Box("concrete", dock_x - 10.0, yo + sy * 30.0, top - 1.0, dock_l + 100.0, 60.0, 1.0)])
        lay.add("structure", [Box("kerb", dock_x, sy * (hw + 2.4 + 0.15), top, dock_l, 0.3, 0.2)])
        for x in S._steps(x_head + 8, x_gate - 6, 12.0):
            lay.add("structure", [Tube("bollard", (x, sy * (hw + 3.4), top), (x, sy * (hw + 3.4), top + 0.6), 0.2, 12)])
        for r in (4.0, 14.0):
            lay.add("structure", [Box("rail_steel", dock_x, sy * (hw + 2.4 + r), top, dock_l + 10, 0.12, 0.02)])
        for x in S._steps(x_head + 10, x_gate - 10, 30.0):
            lay.add("structure", [Tube("galvanized", (x, sy * (hw + 22.0), top), (x, sy * (hw + 22.0), top + 20.0), 0.2, 10),
                                  Box("lamp_head", x, sy * (hw + 22.0), top + 20.0, 1.6, 0.8, 0.35)])
    lay.add("structure", [Box("concrete", x_head - 40.0, 0.0, top - 1.0, 60.0, dock_w + 50.0, 1.0)])
    # a portal crane on the rails (scenery here; the shared crane rig of the workshop could drive it later)
    _portal_crane(lay, x_head + dock_l * 0.3, hw + 2.4 + 9.0, top, dock_w)
    # containers and steel on the yard, a shed behind
    S._container_stack(lay, rng, x_head + 10, hw + 14.0, 2, 1, 2)
    lay.add("structure", [Box("wall_panel_out", x_head + 30.0, -(hw + 45.0), top, 60.0, 24.0, 18.0)])
    # the sea beyond the gate
    lay.add("floor", [Box("water_dock", x_gate + 4.0 + 600.0, 0.0, top - 4.2, 1200.0, 1400.0, 0.01)])
    lay.add("structure", [Box("dock_concrete", x_gate + 20.0, sy * 0.0, top - 9.0, 30.0, 0.1, 0.1)])
    for sy in (-1, 1):   # the dock's pier heads reach out along the gate
        lay.add("structure", [Box("dock_concrete", x_gate + 15.0, sy * (hw + 8.0), top - 12.0, 26.0, 14.0, 12.0)])
    lay.extent = 1500.0
    return lay


def _portal_crane(lay, x, y_leg, top, dock_w):
    """A dock-side portal (level-luffing) crane as scenery: portal on rails, a tower, a jib over the dock."""
    s = []
    for dx in (-3.5, 3.5):
        for dy in (-5.0, 5.0):
            s.append(Beam("crane_yellow", (x + dx, y_leg + dy, top), (x + dx * 0.4, y_leg + dy * 0.4, top + 9.0), 0.8, 0.8))
    s.append(Box("crane_yellow", x, y_leg, top + 9.0, 4.5, 5.0, 1.6))
    s.append(Tube("crane_yellow", (x, y_leg, top + 10.6), (x, y_leg, top + 26.0), 1.3, 16))
    s.append(Box("deckhouse", x, y_leg + 1.5, top + 22.0, 3.0, 3.0, 3.2))
    s.append(Box("glass_dark", x, y_leg - 0.02, top + 23.0, 3.04, 0.2, 1.6))
    jib_end = (x + 3.0, y_leg - dock_w * 0.8, top + 30.0)
    s.append(Beam("crane_yellow", (x, y_leg, top + 25.0), jib_end, 1.0, 1.4))
    s.append(Beam("crane_yellow", (x, y_leg + 1.0, top + 27.0), (x, y_leg + 8.0, top + 25.0), 0.9, 0.9))
    s.append(Box("machine_dark", x, y_leg + 8.0, top + 22.0, 3.0, 2.0, 3.0))
    s.append(Tube("galvanized", jib_end, (jib_end[0], jib_end[1], top + 6.0), 0.04, 6))
    s.append(Box("crane_yellow", jib_end[0], jib_end[1], top + 5.0, 0.8, 0.6, 1.0))
    lay.add("high", s)


def _floating(lay, w, d, h, rng):
    kx, ky, kh = lay.keepout
    L = max(70.0, 2 * kx + 50.0)
    B = max(18.0, 2 * ky + 6.0)
    depth = 7.5
    x0 = -L * 0.55
    z_keel = -depth
    pont = z_keel - 1.6                            # the pontoon deck under the blocks
    dock_l, dock_w = L + 16.0, B + 12.0
    dock_x = x0 + L / 2
    lay.add("structure", _vessel(L, B, depth, x0, z_keel, z_keel + 4.0))
    lay.add("floor", [Box("deck", x0 + L * 0.42, 0.0, -0.25, L * 0.8, B - 0.2, 0.25)])
    lay.add("structure", S._railing("rail_yellow", x0 + 2, -B / 2 + 0.3, x0 + L * 0.8, -B / 2 + 0.3))
    hx0 = x0 + L * 0.66
    lay.add("structure", [Box("deckhouse", hx0 + 6, 0.0, 0.0, 12.0, B - 3.0, 8.0),
                          Box("glass_dark", hx0 + 6, 0.0, 5.4, 12.04, B - 2.96, 1.0)])
    for x in S._steps(x0 + 8, x0 + L * 0.75, 2.4):
        lay.add("contents", [Box("keel_wood", x, 0.0, pont, 1.2, 1.8, 1.6)])
    # pontoon (red below the water, grey above) and the two wing walls with their cranes' rails
    water = pont - 2.0
    lay.add("structure", [Box("antifoul", dock_x, 0.0, pont - 5.0, dock_l, dock_w + 8.0, 3.0),
                          Box("hull_grey", dock_x, 0.0, pont - 2.0, dock_l, dock_w + 8.0, 2.0)])
    for sy in (-1, 1):
        lay.add("structure", [Box("hull_grey", dock_x, sy * (dock_w / 2 + 2.0), pont, dock_l, 4.0, 14.0),
                              Box("rail_yellow", dock_x, sy * (dock_w / 2 + 2.0), pont + 14.0, dock_l, 4.1, 0.4)])
        lay.add("high", [Box("crane_yellow", dock_x - dock_l * 0.2, sy * (dock_w / 2 + 2.0), pont + 14.4, 4.0, 3.6, 6.0),
                         Beam("crane_yellow", (dock_x - dock_l * 0.2, sy * (dock_w / 2 + 2.0), pont + 19.0),
                              (dock_x - dock_l * 0.2 + 3.0, sy * (dock_w / 2 - 12.0), pont + 24.0), 0.8, 1.0)])
    lay.add("floor", [Box("water_dock", 0.0, 0.0, water, 3000.0, 3000.0, 0.01)])
    # the yard's quay far behind
    lay.add("structure", [Box("concrete", dock_x, dock_w / 2 + 70.0, water - 3.0, 400.0, 80.0, 6.0),
                          Box("wall_panel_out", dock_x - 40.0, dock_w / 2 + 90.0, water + 3.0, 80.0, 30.0, 22.0)])
    lay.extent = 3000.0
    return lay


# ---------------------------------------------------------------------------------------------------------------
# 0311's building site and industrial yard
# ---------------------------------------------------------------------------------------------------------------


def _fence(x0, y0, x1, y1, gap_from=None):
    s = []
    n = max(1, int(round(math.hypot(x1 - x0, y1 - y0) / 3.5)))
    for i in range(n):
        ax, ay = x0 + (x1 - x0) * i / n, y0 + (y1 - y0) * i / n
        bx, by = x0 + (x1 - x0) * (i + 1) / n, y0 + (y1 - y0) * (i + 1) / n
        if gap_from and gap_from(ax, ay):
            continue
        s.append(Box("concrete", ax, ay, 0.0, 0.7, 0.25, 0.13))
        s.append(Tube("galvanized", (ax, ay, 0.12), (ax, ay, 2.0), 0.022, 6))
        s.append(Quad("fence_mesh", ((ax, ay, 0.15), (ax, ay, 2.0), (bx, by, 2.0), (bx, by, 0.15))))
        s.append(Quad("fence_mesh", ((bx, by, 0.15), (bx, by, 2.0), (ax, ay, 2.0), (ax, ay, 0.15))))
    return s


def building_site(size, detail="DETAILED") -> Layout:
    w, d, h = size
    lay = Layout("SITE", keepout=S.keepout_for(w, d, h))
    kx, ky, kh = lay.keepout
    lay.view_radius = max(8.0, 2.6 * max(w, d, h))
    rng = random.Random(1234)
    R = max(40.0, 2.5 * max(kx, ky))
    lay.add("floor", [Box("gravel", 0.0, 0.0, -0.2, 2 * R, 2 * R, 0.2),
                      Box("grass", 0.0, 0.0, -0.25, 1600.0, 1600.0, 0.05),
                      Box("asphalt", -R - 40.0 + R / 2, -R * 0.65, -0.19, 80.0 + R, 7.0, 0.2)])
    fx, fy = R * 0.92, R * 0.92
    gate = lambda x, y: abs(y + R * 0.65) < 5.0 and x < 0            # noqa: E731
    lay.add("structure", _fence(-fx, -fy, fx, -fy) + _fence(fx, -fy, fx, fy) + _fence(fx, fy, -fx, fy)
            + _fence(-fx, fy, -fx, -fy, gate))
    # site huts: containers stacked two high along the back fence, with windows
    for i in range(3):
        x = -fx + 6 + i * 6.5
        lay.put("contents", place(S.container("container_white"), x, fy - 3.0, 0.0, math.pi / 2))
        lay.put("contents", place(S.container("container_white"), x, fy - 3.0, S.CONTAINER_SIZE[2], math.pi / 2))
        lay.put("contents", [Box("glass_dark", x - 1.25, fy - 3.0, 1.0, 0.02, 1.6, 1.0)])
    # a skip, rebar and steel stacks, pallets, barriers round the machine's pad
    lay.put("contents", [Box("container_green", fx - 6.0, -fy + 5.0, 0.0, 4.0, 1.9, 1.5),
                         Box("container_green", fx - 6.0, -fy + 5.0, 0.0, 3.4, 1.9, 1.5)])
    for j in range(8):
        lay.put("contents", [Beam("rust_steel", (fx - 14.0, fy - 8.0 - j * 0.12, 0.1 + (j % 3) * 0.1),
                                  (fx - 2.0, fy - 8.0 - j * 0.12, 0.1 + (j % 3) * 0.1), 0.1, 0.1)])
    for i in range(6):
        lay.put("contents", place(S.pallet_load(rng), -kx - 3.0 - (i % 3) * 1.6, ky + 1.0 + (i // 3) * 1.3))
    for k in range(6):
        a = -math.pi * 0.15 + k * 0.42
        lay.put("contents", place(S.barrier(), (kx + 1.5) * math.cos(a) * 1.1, -(ky + 1.5) * math.sin(a) - ky * 0.0,
                                  0.0, a + math.pi / 2))
    # heaps of sand and gravel
    for (x, y, r, m) in ((-fx + 10, -fy + 10, 4.0, "sand"), (-fx + 18, -fy + 8, 3.0, "gravel")):
        rings = [[(x + rr * math.cos(t * math.pi / 8), y + rr * math.sin(t * math.pi / 8), z) for t in range(16)]
                 for rr, z in ((r, 0.0), (r * 0.7, r * 0.35), (r * 0.3, r * 0.55), (0.05, r * 0.6))]
        lay.put("contents", [Loft(m, rings)])
    # a mobile crane far off (light shapes: carrier + boom) and a far tree line of simple shapes
    cx, cy = fx - 12.0, fy + 25.0
    lay.add("structure", [Box("crane_yellow", cx, cy, 0.6, 12.0, 2.6, 2.4), Box("crane_yellow", cx - 1.0, cy, 3.0, 5.0, 2.6, 1.8),
                          Beam("crane_yellow", (cx - 1, cy, 4.2), (cx - 18, cy - 4, 32.0), 0.9, 1.2)])
    for i in range(40):
        a = i / 40 * 2 * math.pi
        rr = 220.0 + rng.uniform(-20, 30)
        x, y = rr * math.cos(a), rr * math.sin(a)
        hgt = rng.uniform(9, 16)
        lay.add("structure", [Tube("bark", (x, y, 0.0), (x, y, hgt * 0.4), 0.3, 6),
                              S.Sphere("leaves", (x, y, hgt * 0.65), hgt * 0.35, 10)])
    lay.extent = 900.0
    return lay


def yard(size, detail="DETAILED") -> Layout:
    w, d, h = size
    lay = Layout("YARD", keepout=S.keepout_for(w, d, h))
    kx, ky, kh = lay.keepout
    lay.view_radius = max(8.0, 2.6 * max(w, d, h))
    rng = random.Random(99)
    R = max(45.0, 2.5 * max(kx, ky))
    lay.add("floor", [Box("asphalt", 0.0, 0.0, -0.2, 2 * R, 2 * R, 0.2),
                      Box("grass", 0.0, 0.0, -0.25, 1600.0, 1600.0, 0.05)])
    # painted bays and a walkway
    marks = []
    for i in range(8):
        x = -R * 0.6 + i * 3.0
        marks.append(S._line("line_white", x, -R * 0.55, x, -R * 0.55 + 5.5, 0.12))
    marks += [S._line("line_yellow", -R * 0.9, ky + 3.0, R * 0.9, ky + 3.0, 0.12),
              S._line("line_yellow", -R * 0.9, ky + 4.2, R * 0.9, ky + 4.2, 0.12)]
    lay.add("floor", marks)
    # the hall beside the yard (outside walls, roller doors, a canopy), its kerb
    hy0 = ky + 9.0
    hall_l, hall_h = max(60.0, 2 * kx + 30.0), max(12.0, kh + 4.0)
    lay.add("structure", [Box("wall_panel_out", 0.0, hy0 + 15.0, 0.0, hall_l, 30.0, hall_h),
                          Box("wall_dado", 0.0, hy0 - 0.01, 0.0, hall_l, 0.05, 1.2),
                          Box("roof", 0.0, hy0 + 15.0, hall_h, hall_l + 0.6, 30.6, 0.3)])
    for x in S._steps(-hall_l / 2 + 8, hall_l / 2 - 8, 14.0):
        lay.add("structure", [Box("door", x, hy0 - 0.04, 0.0, 5.0, 0.08, 5.5), Box("machine_dark", x, hy0 - 0.3, 5.5, 5.6, 0.6, 0.5)])
    lay.add("structure", [Box("kerb", 0.0, hy0 - 1.0, 0.0, hall_l, 0.3, 0.18)])
    # fence along the far side, lamp posts, containers, steel racks, a forklift-size block, pallets
    lay.add("structure", _fence(-R, -R * 0.85, R, -R * 0.85))
    for x in S._steps(-R * 0.8, R * 0.8, 20.0):
        lay.add("structure", [Tube("galvanized", (x, -R * 0.8, 0.0), (x, -R * 0.8, 10.0), 0.12, 10),
                              Box("lamp_head", x, -R * 0.8 + 0.6, 10.0, 1.2, 0.6, 0.3)])
    S._container_stack(lay, rng, -kx - 14.0, -ky - 4.0, 2, 2, 2)
    S._container_stack(lay, rng, kx + 10.0, -ky - 10.0, 1, 3, 1)
    for i in range(5):
        lay.put("contents", place(S.pallet_load(rng), kx + 2.5 + (i % 3) * 1.5, ky + 1.0 + (i // 3) * 1.1))
    lay.put("contents", place(S.prop_shapes("IBC", "LIGHT"), -kx - 2.0, ky + 1.2))
    lay.put("contents", place(S.prop_shapes("GAS_RACK", "LIGHT"), -kx - 4.0, ky + 1.2))
    for k in range(4):
        lay.put("contents", place(S.barrier(), -kx - 1.0 + k * 2.1, -ky - 1.6, 0.0, 0.0))
    lay.extent = 900.0
    return lay
