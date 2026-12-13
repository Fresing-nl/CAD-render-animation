"""Study 0635 prototype: the workshop generator (would be ``core/workshop_gen.py``). No Blender.

``generate(kind, size, seed, fixed)`` -> ONE settings dict: the same dict a hand-drawn workshop is (0618's "a
workshop is settings"; until 0618's ``WORKSHOP-API.md`` is on main this file writes a stand-in of it, see FORMAT.md).
The generator never makes a mesh. What it writes is what a user would have set in the Workshop tab:

* corners (``nodes``), ``walls`` with a thickness and a material, ``openings`` on walls;
* per room: eaves, roof kind / pitch / material, floor, **columns as a rule** ("on the 6 m grid"), **lamps as a rule**
  ("high-bay, 9 m apart, 8.7 m up") – so when a wall is moved later, columns and lamps follow;
* ``cranes`` ("on a runway along this room": the span follows the room), ``mezzanines`` (anchored in a room corner);
* ``things`` placed inside (racking, workbenches, bins …) – each with its place, like the user's machine;
* ``fittings`` – yes / no switches for what the detailed level draws from the building itself (gutters, downpipes,
  cable trays, the sign, lamps over the doors, bollards);
* ``generated`` – kind, size, seed, what the user fixed and the **rules' version**: "Again" = the next seed, the same
  seed + the same rules' version = the same dict, byte for byte.

``derive(d)`` works out the single points the rules stand for (every column, lamp, the crane's rails, the mezzanine's
rectangle) – the builder and the checks use it; nothing of it is stored.

Frame: x along the building's length (the ridge), y across (the span), z up; the corner A at (0, 0); metres.
"""

from __future__ import annotations

import math

from kinds import KINDS, PERSONNEL, WINDOW_HIGH_H, WINDOW_LOW, WINDOW_SHED
from rng import Rng

RULES = 1          # the rules' version: raise it when the same seed would give another workshop
FORMAT = 1         # the stand-in settings format (0618 owns the real one)
INNER_T = 0.20
END_GAP = 0.6      # an opening stays this far from a wall's end (0.3 m on a shed)
GAP = 0.6          # … and this far from the next opening


def r3(x: float) -> float:
    return round(float(x), 3)


# ----------------------------------------------------------------------------------------------------------------------
# openings on a wall: slots that never overlap
# ----------------------------------------------------------------------------------------------------------------------

class Slots:
    """The free length of one wall. ``at`` is measured from the wall's first node, as the settings store it."""

    def __init__(self, a: str, b: str, length: float, t: float, end: float = END_GAP):
        self.a, self.b, self.length = a, b, length
        self.lo, self.hi = end + t / 2, length - end - t / 2
        self.taken: list[tuple[float, float]] = []
        self.columns: list[tuple[float, float]] = []      # where a column stands at this wall: no opening there

    def fits(self, at: float, width: float) -> bool:
        s0, s1 = at - width / 2, at + width / 2
        if s0 < self.lo - 1e-9 or s1 > self.hi + 1e-9:
            return False
        if any(s1 > c0 and s0 < c1 for c0, c1 in self.columns):
            return False
        return all(s1 + GAP <= t0 + 1e-9 or s0 - GAP >= t1 - 1e-9 for t0, t1 in self.taken)

    def place(self, out: list, at: float, width: float, height: float, sill: float, kind: str) -> bool:
        if not self.fits(at, width):
            return False
        self.taken.append((at - width / 2, at + width / 2))
        out.append({"wall": [self.a, self.b], "at": r3(at), "width": r3(width), "height": r3(height),
                    "sill": r3(sill), "kind": kind})
        return True

    def beside(self, out: list, near: float, width: float, height: float, sill: float, kind: str) -> bool:
        """The nearest free place to ``near`` (a personnel door next to the big door)."""
        best = None
        for k in range(0, int(self.length / 0.25) + 1):
            for at in (near + 0.25 * k, near - 0.25 * k):
                if self.fits(at, width):
                    best = at
                    break
            if best is not None:
                break
        return best is not None and self.place(out, best, width, height, sill, kind)


# ----------------------------------------------------------------------------------------------------------------------
# the generator
# ----------------------------------------------------------------------------------------------------------------------

def generate(kind: str, size: str = "M", seed: int = 1, fixed: dict | None = None) -> dict:
    """kind + size class + seed (+ what the user fixed) -> the workshop's settings."""
    K = KINDS[kind]
    fixed = dict(fixed or {})
    bay = K["bay"]
    rs = Rng(seed, "size")
    # 1 · size ------------------------------------------------------------------------------------------------------
    if bay is None:
        L0, W0 = K["size"][size]
        L = rs.stepped(L0 * 0.9, L0 * 1.15, K["module"])
        W = rs.stepped(W0 * 0.9, W0 * 1.1, K["module"])
        n_bays = 0
    else:
        n0, W0 = K["size"][size]
        n_bays = max(2, n0 + rs.pick((-1, 0, 0, 1, 1) if n0 > 3 else (0, 0, 1)))
        W = rs.stepped(W0 * 0.92, W0 * 1.08, K["module"])
        L = n_bays * bay
    lo, hi = K["eaves"][size]
    eaves = rs.stepped(lo, hi, 0.1)
    if "length" in fixed:
        if bay is None:
            L = max(1.5, float(fixed["length"]))
        else:
            n_bays = max(2, int(round(float(fixed["length"]) / bay)))
            L = n_bays * bay
    if "width" in fixed:
        W = max(1.5, float(fixed["width"]))
    if "eaves" in fixed:
        eaves = max(1.9, float(fixed["eaves"]))
    L, W, eaves = r3(L), r3(W), r3(eaves)
    t = K["wall_t"]

    # 2 · roof and looks --------------------------------------------------------------------------------------------
    rl = Rng(seed, "looks")
    roof = rl.weighted(K["roofs"])
    inner_rows = 0
    max_span = K.get("max_span")
    if max_span and W > max_span + 1e-6:
        inner_rows = int(math.ceil(W / max_span)) - 1
        roof = ("flat",)                                   # several spans under one flat roof (see the report: a
    pitch = r3(rl.stepped(roof[1], roof[2], 0.5)) if roof[0] == "pitched" else 0.0   # multi-span roof is a new piece)
    wall_mat = fixed.get("walls") or rl.weighted(K["walls"])
    roof_mat = fixed.get("roof") or rl.weighted(
        [(m, w) for m, w in K["roof_mats"] if (m == "roof_membrane") == (roof[0] == "flat")] or K["roof_mats"])
    floor = rl.weighted(K["floors"])
    accent = rl.pick(("door_grey", "door_blue", "door_green", "door_red", "door_white"))
    roof_lights = roof[0] == "pitched" and rl.chance(K["roof_lights"])

    nodes = {"A": [0.0, 0.0], "B": [L, 0.0], "C": [L, W], "D": [0.0, W]}
    walls = [{"a": "A", "b": "B", "t": t, "material": wall_mat}, {"a": "B", "b": "C", "t": t, "material": wall_mat},
             {"a": "C", "b": "D", "t": t, "material": wall_mat}, {"a": "D", "b": "A", "t": t, "material": wall_mat}]
    hall = {"name": "Hall" if bay else "Shed", "nodes": ["A", "B", "C", "D"], "eaves": eaves, "roof": roof[0],
            "pitch": pitch, "ridge": "x", "roof_material": roof_mat, "roof_lights": roof_lights, "floor": floor}
    rooms = [hall]

    # 3 · a lower second room at the far gable (offices, stores) -------------------------------------------------------
    ra = Rng(seed, "annex")
    annex = fixed.get("annex", ra.chance(K["annex"])) and bay is not None
    a_depth = r3(ra.stepped(6.0, 9.0, 1.5) if eaves < 8 else ra.stepped(7.5, 12.0, 1.5))
    a_floors = 2 if (eaves >= 8.5 and ra.chance(0.7)) else 1
    a_eaves = r3(min(eaves - 1.5, 3.4 * a_floors))
    a_mat = ra.pick((wall_mat, wall_mat, "brick_red", "sandwich_white", "metal_white"))
    if annex:
        nodes["E"] = [r3(L + a_depth), 0.0]
        nodes["F"] = [r3(L + a_depth), W]
        walls[1]["t"] = INNER_T                               # B–C is now the wall between the two rooms
        walls += [{"a": "B", "b": "E", "t": t, "material": a_mat}, {"a": "E", "b": "F", "t": t, "material": a_mat},
                  {"a": "F", "b": "C", "t": t, "material": a_mat}]
        rooms.append({"name": "Offices", "nodes": ["B", "E", "F", "C"], "eaves": a_eaves, "roof": "flat",
                      "pitch": 0.0, "ridge": "x", "roof_material": "roof_membrane", "roof_lights": False,
                      "floor": "epoxy", "lamps": {"kind": "linear", "spacing": 3.0, "height": r3(a_eaves - 0.3)}})

    # 4 · openings --------------------------------------------------------------------------------------------------
    rd = Rng(seed, "doors")
    end = 0.3 if bay is None else END_GAP
    S = {(w["a"], w["b"]): Slots(w["a"], w["b"], _len(nodes, w), w["t"], end) for w in walls}
    if bay is not None:                                     # the frames' columns stand at the long walls (and the
        cs = 0.2 if eaves < 6 else 0.3 if eaves < 12 else 0.4 if eaves < 22 else 0.6   # inner rows at the gables)
        for k in range(1, n_bays):
            for key, at in ((("A", "B"), k * bay), (("C", "D"), L - k * bay)):
                S[key].columns.append((at - cs / 2 - 0.35, at + cs / 2 + 0.35))
        for k in range(inner_rows):
            y = W * (k + 1) / (inner_rows + 1)
            for key, at in ((("D", "A"), W - y), (("B", "C"), y)):
                S[key].columns.append((at - cs / 2 - 0.35, at + cs / 2 + 0.35))
    openings: list[dict] = []
    dk, dw, dh = K["door"][size]
    dh = min(dh, eaves - 0.5)
    front = "side" if kind == "warehouse" else ("gable" if kind in ("fabrication", "assembly", "shipyard")
                                                else rd.pick(("gable", "gable", "side")))
    if bay is None:
        front = rd.pick(("gable", "side"))
    n_doors = fixed.get("doors")
    lo, hi = K["doors"]
    if n_doors is None:
        n_doors = lo + rd.below(min(hi, 3) - lo + 1)
    n_doors = max(0, int(n_doors))
    main = None                                             # (wall key, at) of the first big door

    def bay_at(k):                                          # centre of bay k along A–B (x); the same x on C–D is L - x
        return (k + 0.5) * bay

    if kind == "warehouse" and "doors" not in fixed:        # a row of dock doors along the yard side
        share = rd.between(0.45, 0.85)
        n_doors = max(2, int(round(n_bays * share)))
    placed = 0
    if front == "gable":
        g = S[("D", "A")]
        k = 2 if (n_doors >= 2 and W >= 2 * dw + 5.0 and kind != "shipyard") else 1
        for i in range(min(k, n_doors)):
            at = W * (i + 1) / (k + 1) if k > 1 else (W / 2 if kind != "small" else rd.stepped(dw / 2 + 1.2, W / 2, 0.5))
            if g.place(openings, at, dw, dh, 0.0, dk):
                placed += 1
                main = main or (("D", "A"), at)
    if bay is None:                                         # a shed: one door, on the gable or the long side
        key = ("D", "A") if front == "gable" else ("A", "B")
        if placed == 0 and n_doors > 0:
            ln = S[key].length
            at = ln / 2 if rd.chance(0.5) else rd.stepped(dw / 2 + 0.9, ln - dw / 2 - 0.9, 0.1)
            at = min(max(at, dw / 2 + end + t / 2), ln - dw / 2 - end - t / 2)
            if S[key].place(openings, at, dw, dh, 0.0, dk):
                placed, main = 1, (key, at)
    else:
        side = S[("A", "B")]
        bays = list(range(n_bays))
        if kind == "warehouse":
            k0 = rd.below(max(1, n_bays - n_doors + 1))
            order = list(range(k0, min(n_bays, k0 + n_doors)))
        else:
            order = []
            pool = bays[1:-1] or bays
            while pool and len(order) < n_doors:
                order.append(pool.pop(rd.below(len(pool))))
        for kbay in order:
            if placed >= n_doors:
                break
            w_side = min(dw, bay - 1.5)
            if side.place(openings, bay_at(kbay), w_side, min(dh, w_side + 0.5 if kind != "warehouse" else dh), 0.0,
                          dk if kind != "shipyard" else "roller"):
                placed += 1
                main = main or (("A", "B"), bay_at(kbay))
    # personnel doors: one beside the main door, the others towards the back (ways out)
    plo, phi = K["personnel"]
    n_pers = plo + rd.below(phi - plo + 1)
    pw, ph = PERSONNEL
    if main and n_pers > 0:
        key, at = main
        off = (dw / 2 + GAP + pw / 2 + 0.4)
        S[key].beside(openings, at + (off if rd.chance(0.5) else -off), pw, ph, 0.0, "door")
        n_pers -= 1
    back = [("C", "D"), ("A", "B")] if not annex else [("C", "D"), ("E", "F")]
    for i in range(n_pers):
        key = back[i % len(back)]
        s = S[key]
        s.beside(openings, s.length * (0.2 if i % 2 == 0 else 0.75) if key != ("E", "F") else s.length / 2, pw, ph, 0.0,
                 "door")
    if annex:                                               # the offices: a door to the hall, a front door, windows
        S[("B", "C")].beside(openings, W * rd.pick((0.25, 0.5, 0.75)), 2.0, 2.4, 0.0, "double")
        S[("B", "E")].beside(openings, a_depth / 2, pw, ph, 0.0, "door")
        ww, wh, sill = WINDOW_LOW
        for key in (("E", "F"), ("F", "C"), ("B", "E")):
            s = S[key]
            n = max(1, int((s.length - 2.0) / 3.0))
            for fl in range(a_floors):
                if fl == 0:
                    for i in range(n):
                        s.place(openings, s.length * (i + 0.5) / n, ww, wh, sill, "window")
            # (an upper row of windows would overlap the lower one along the wall – 0571's rule refuses that; a
            #  two-storey front needs "openings above each other", see the report)
    # windows of the hall
    rw = Rng(seed, "windows")
    if K["windows"] == "low":
        ww, wh, sill = WINDOW_SHED if bay is None else WINDOW_LOW
        if bay is None:
            cands = [k for k in (("C", "D"), ("B", "C"), ("A", "B")) if not S[k].taken]
            if cands and rw.chance(0.8):
                s = S[cands[0]]
                s.place(openings, s.length / 2, min(ww, s.length - 2 * (end + t)), wh, sill, "window")
        else:
            for key in (("C", "D"), ("A", "B")):
                for kbay in range(n_bays):
                    if rw.chance(K["window_share"]):
                        x = bay_at(kbay)
                        S[key].place(openings, x if key == ("A", "B") else L - x, ww if bay < 6 else 2 * ww, wh, sill,
                                     "window")
    elif K["windows"] == "high":
        wh = WINDOW_HIGH_H if eaves < 20 else 2.4
        sill = r3(eaves - (2.4 if eaves < 20 else 5.0))
        every = rw.chance(K["window_share"])
        for key in (("C", "D"), ("A", "B")):
            for kbay in range(n_bays):
                if every or rw.chance(K["window_share"] * 0.6):
                    x = bay_at(kbay)
                    S[key].place(openings, x if key == ("A", "B") else L - x, r3(bay - 2.0), wh, sill, "window")

    # 5 · room rules: columns, lamps --------------------------------------------------------------------------------
    if bay is not None:
        hall["columns"] = {"bay": bay, "size": cs, "inner_rows": inner_rows}
    lamp = K["lamps"]
    if lamp == "bulkhead":
        hall["lamps"] = {"kind": "bulkhead", "spacing": r3(max(L, W)), "height": r3(eaves - 0.15)}
    elif lamp == "linear" and eaves < 7.5:
        hgt = r3(min(eaves - 0.4, 4.5))
        hall["lamps"] = {"kind": "linear", "spacing": r3(min(4.5, max(2.5, hgt * 0.9))), "height": hgt}
    else:
        hgt = r3(eaves - 0.9)
        hall["lamps"] = {"kind": "highbay", "spacing": r3(min(12.0, max(5.0, round(hgt * 0.9 * 2) / 2))),
                         "height": hgt}

    # 6 · mezzanine ---------------------------------------------------------------------------------------------------
    rm = Rng(seed, "mezz")
    mezzanines = []
    want_mezz = fixed.get("mezzanine", rm.chance(K["mezz"][size]))
    deck = rm.stepped(3.2, 4.0, 0.2)
    m_depth = r3(min(rm.stepped(5.0, 8.0, 0.5), W * 0.4))
    m_len = r3(max(9.0, 2 * (bay or 4.5)))
    if want_mezz and bay is not None and eaves >= deck + 2.6 and L >= m_len + 2 * bay and inner_rows == 0:
        mezzanines.append({"room": hall["name"], "corner": "x1y1", "length": m_len, "depth": m_depth, "deck": r3(deck),
                           "stairs": "front"})

    # 7 · cranes ------------------------------------------------------------------------------------------------------
    rc = Rng(seed, "crane")
    chance, caps, most = K["crane"][size]
    want = fixed.get("crane", rc.chance(chance) if caps else False)
    cranes = []
    if want and bay is not None and inner_rows == 0:
        caps = caps or (2.0, 3.2, 5.0)
        cap = rc.pick(caps)
        n_cr = 1 + (rc.below(most) if most > 1 and n_bays >= 8 else 0)
        girders = 1 if cap <= 8.0 else 2
        span = W - t - 2 * hall["columns"]["size"] - 0.3
        depth = max(0.55, span / 18.0)
        rail_z = r3(math.floor((eaves - (depth + 1.5 if girders == 2 else 1.1)) * 10) / 10)
        if rail_z >= 2.8:
            for i in range(n_cr):
                cranes.append({"room": hall["name"], "kind": "overhead", "capacity_t": cap, "girders": girders,
                               "rail_z": rail_z, "park": r3((i + 0.35) / n_cr), "name": f"Crane {i + 1}"})

    d = {"format": FORMAT, "what": "workshop", "name": f"{K['title']} {size} · {seed}",
         "generated": {"rules": RULES, "kind": kind, "size": size, "seed": seed, "fixed": fixed},
         "nodes": nodes, "walls": walls, "rooms": rooms, "openings": openings, "mezzanines": mezzanines,
         "cranes": cranes, "things": [], "walkways": [],
         "fittings": {"plinth": K["plinth"], "gutters": True, "downpipes": bay is not None,
                      "cable_trays": bay is not None and eaves >= 4.5, "sign": bay is not None,
                      "door_lamps": True, "bollards": dw >= 3.0, "accent": accent},
         "front": front}
    furnish(d, seed)
    return d


def _len(nodes, w) -> float:
    (ax, ay), (bx, by) = nodes[w["a"]], nodes[w["b"]]
    return math.hypot(bx - ax, by - ay)


# ----------------------------------------------------------------------------------------------------------------------
# what the rules stand for: every column, lamp, crane rail and mezzanine rectangle
# ----------------------------------------------------------------------------------------------------------------------

def room_rect(d: dict, room: dict):
    xs = [d["nodes"][k][0] for k in room["nodes"]]
    ys = [d["nodes"][k][1] for k in room["nodes"]]
    return min(xs), max(xs), min(ys), max(ys)


def wall_t(d: dict, room: dict, side: str) -> float:
    """Thickness of the wall on one side (x0, x1, y0, y1) of a rectangular room."""
    x0, x1, y0, y1 = room_rect(d, room)
    for w in d["walls"]:
        (ax, ay), (bx, by) = d["nodes"][w["a"]], d["nodes"][w["b"]]
        if side[0] == "x" and abs(ax - bx) < 1e-6 and abs(ax - (x0 if side == "x0" else x1)) < 1e-6:
            return w["t"]
        if side[0] == "y" and abs(ay - by) < 1e-6 and abs(ay - (y0 if side == "y0" else y1)) < 1e-6:
            return w["t"]
    return 0.3


def derive(d: dict) -> dict:
    out = {"columns": [], "lamps": [], "cranes": [], "mezzanines": [], "frames": {}, "rects": {}}
    by_name = {r["name"]: r for r in d["rooms"]}
    for room in d["rooms"]:
        x0, x1, y0, y1 = room_rect(d, room)
        out["rects"][room["name"]] = (x0, x1, y0, y1)
        ty0, ty1 = wall_t(d, room, "y0"), wall_t(d, room, "y1")
        tx0, tx1 = wall_t(d, room, "x0"), wall_t(d, room, "x1")
        c = room.get("columns")
        if c:
            s, bay = c["size"], c["bay"]
            n = max(1, int(round((x1 - x0) / bay)))
            xs = [x0 + (x1 - x0) * k / n for k in range(n + 1)]
            xs[0], xs[-1] = x0 + tx0 / 2 + s / 2, x1 - tx1 / 2 - s / 2
            ys = [y0 + ty0 / 2 + s / 2, y1 - ty1 / 2 - s / 2]
            rows = c.get("inner_rows", 0)
            ys_in = [y0 + (y1 - y0) * (k + 1) / (rows + 1) for k in range(rows)]
            out["frames"][room["name"]] = [r3(x) for x in xs]
            for x in xs:
                for y in ys + ys_in:
                    out["columns"].append((r3(x), r3(y), s, room["eaves"], room["name"]))
        lp = room.get("lamps")
        if lp:
            sp = lp["spacing"]
            nx = max(1, int(round((x1 - x0) / sp)))
            ny = max(1, int(round((y1 - y0) / sp)))
            for i in range(nx):
                for j in range(ny):
                    out["lamps"].append((r3(x0 + (x1 - x0) * (i + 0.5) / nx), r3(y0 + (y1 - y0) * (j + 0.5) / ny),
                                         lp["height"], lp["kind"], room["name"]))
    for m in d.get("mezzanines", []):
        room = by_name[m["room"]]
        x0, x1, y0, y1 = room_rect(d, room)
        ex, ey = wall_t(d, room, "x1") / 2, wall_t(d, room, "y1") / 2
        mx1, my1 = x1 - ex, y1 - ey
        mx0, my0 = mx1 - m["length"], my1 - m["depth"]
        rise = 0.178
        k = int(round(m["deck"] / rise))
        run = k * 0.25
        sx = mx1 - 0.6 - 1.0 - run                          # stairs end at a landing 0.6 m from the mezzanine's end
        out["mezzanines"].append({"room": m["room"], "x0": r3(mx0), "x1": r3(mx1), "y0": r3(my0), "y1": r3(my1),
                                  "deck": m["deck"],
                                  "stairs": {"x0": r3(sx), "y": r3(my0 - 1.0), "width": 1.0, "dir": "+x",
                                             "run": r3(run + 1.0)}})
    for c in d.get("cranes", []):
        room = by_name[c["room"]]
        x0, x1, y0, y1 = room_rect(d, room)
        s = (room.get("columns") or {"size": 0.3})["size"]
        ry0 = y0 + wall_t(d, room, "y0") / 2 + s + 0.15
        ry1 = y1 - wall_t(d, room, "y1") / 2 - s - 0.15
        cx0 = x0 + wall_t(d, room, "x0") / 2 + 0.1
        cx1 = x1 - wall_t(d, room, "x1") / 2 - 0.1
        for m in out["mezzanines"]:
            if m["room"] == c["room"]:
                cx1 = min(cx1, m["x0"] - 1.0)               # the runway ends before the mezzanine
        out["cranes"].append({"name": c["name"], "room": c["room"], "x0": r3(cx0), "x1": r3(cx1), "y0": r3(ry0),
                              "y1": r3(ry1), "rail_z": c["rail_z"], "capacity_t": c["capacity_t"],
                              "girders": c["girders"], "park": c.get("park", 0.3)})
    return out


# ----------------------------------------------------------------------------------------------------------------------
# things inside: placed like the user's machine, never on top of each other, never in a door's way
# ----------------------------------------------------------------------------------------------------------------------

THINGS = {       # kind: (length, depth, height) – the footprint the checks use
    "workbench": (2.0, 0.75, 0.9), "cabinet": (1.0, 0.5, 2.0), "bin": (1.2, 0.8, 0.8), "pallet": (1.2, 0.8, 1.0),
    "shelf": (1.5, 0.4, 1.8), "screen": (2.0, 0.5, 1.9), "steel_rack": (6.0, 1.4, 3.0), "racking": (2.8, 2.3, 6.0),
}


def footprint(th: dict):
    l, w = th["length"], th["depth"]
    if th.get("turn", 0) in (90, 270):
        l, w = w, l
    return th["x"] - l / 2, th["x"] + l / 2, th["y"] - w / 2, th["y"] + w / 2


def _hit(a, b, gap=0.0) -> bool:
    return a[0] < b[1] + gap and b[0] < a[1] + gap and a[2] < b[3] + gap and b[2] < a[3] + gap


def door_zones(d: dict) -> list:
    """The floor kept free in front of every door (inside and outside): its width + 0.5 m, as deep as it is wide
    (at least 1.5 m)."""
    out = []
    for o in d["openings"]:
        if o["kind"] == "window":
            continue
        (ax, ay), (bx, by) = d["nodes"][o["wall"][0]], d["nodes"][o["wall"][1]]
        ln = math.hypot(bx - ax, by - ay)
        ux, uy = (bx - ax) / ln, (by - ay) / ln
        cx, cy = ax + ux * o["at"], ay + uy * o["at"]
        hw, dp = o["width"] / 2 + 0.25, max(1.5, o["width"])
        if abs(ux) > abs(uy):
            out.append((cx - hw, cx + hw, cy - dp, cy + dp))
        else:
            out.append((cx - dp, cx + dp, cy - hw, cy + hw))
    return out


def furnish(d: dict, seed: int) -> None:
    kind = d["generated"]["kind"]
    K = KINDS[kind]
    r = Rng(seed, "things")
    dv = derive(d)
    hall = d["rooms"][0]
    x0, x1, y0, y1 = dv["rects"][hall["name"]]
    t = d["walls"][0]["t"]
    ix0, ix1, iy0, iy1 = x0 + t / 2, x1 - t / 2, y0 + t / 2, y1 - t / 2
    L, W = ix1 - ix0, iy1 - iy0
    taken = door_zones(d)
    taken += [(c[0] - c[2], c[0] + c[2], c[1] - c[2], c[1] + c[2]) for c in dv["columns"]]
    for m in dv["mezzanines"]:
        taken.append((m["x0"] - 0.2, m["x1"], m["stairs"]["y"] - 0.3, m["y1"]))
    # the user's machine: the middle of the hall stays free; the generator says where
    spot = (r3(ix0 + L * 0.45), r3(iy0 + W * 0.5))
    if kind != "warehouse":
        taken.append((spot[0] - L * 0.18, spot[0] + L * 0.18, spot[1] - W * 0.22, spot[1] + W * 0.22))
    d["machine_spot"] = list(spot)
    things = d["things"]

    def put(kind_, x, y, turn=0, **kw) -> bool:
        l, dp, h = THINGS[kind_]
        th = {"kind": kind_, "x": r3(x), "y": r3(y), "turn": turn, "length": kw.pop("length", l), "depth": dp,
              "height": kw.pop("height", h), **kw}
        fp = footprint(th)
        if fp[0] < ix0 + 0.05 or fp[1] > ix1 - 0.05 or fp[2] < iy0 + 0.05 or fp[3] > iy1 - 0.05:
            return False
        if any(_hit(fp, z, 0.1) for z in taken):
            return False
        taken.append(fp)
        things.append(th)
        return True

    wants = K["things"]
    area = L * W
    if "racking" in wants:                                   # rows across the hall, aisles between, a dock strip free
        levels = max(2, int((hall["eaves"] - 1.5) / 1.9))
        y = iy0 + 9.0
        while y + 2.3 < iy1 - 1.2:
            x = ix0 + 3.5
            seg = 0
            while x + 2.8 < ix1 - 3.5:
                n = min(int((ix1 - 3.5 - x) / 2.8), r.pick((6, 8, 10)))
                if n < 2:
                    break
                ln = n * 2.8
                put("racking", x + ln / 2, y + 1.15, 0, length=r3(ln), height=r3(levels * 1.9 + 0.3), levels=levels,
                    load=r3(r.between(0.45, 0.95)))
                x += ln + 3.5                                # a cross aisle
                seg += 1
            y += 2.3 + 3.2
    if "steel_rack" in wants:
        for i in range(max(1, int(L / 30))):
            put("steel_rack", ix0 + L * r.between(0.15, 0.85), iy1 - 1.1, 0)
    if "shelf" in wants:
        put("shelf", ix0 + L / 2, iy1 - 0.3, 0, length=min(1.5, L - 0.6))
    if "workbench" in wants:
        n = max(1, min(8, int(area / (60 if kind in ("small", "machine") else 400))))
        for i in range(n):
            x = ix0 + L * (i + 0.5) / n + r.between(-1.0, 1.0)
            if not put("workbench", x, iy1 - 0.55, 0):
                put("workbench", x, iy0 + 0.55, 0)
            elif "cabinet" in wants and r.chance(0.6):
                put("cabinet", x + 1.7, iy1 - 0.45, 0)
    if "screen" in wants:
        for i in range(max(2, int(L / 14))):
            x = ix0 + L * r.between(0.1, 0.9)
            for j in range(3):
                put("screen", x + j * 2.1, iy0 + W * 0.22, 0)
    if "bin" in wants:
        for i in range(max(1, min(6, int(area / 150)))):
            put("bin", ix0 + r.between(1.0, max(1.2, L - 1.0)), iy0 + r.pick((0.7, W - 0.7)), 0)
    if "pallet" in wants and kind != "warehouse":
        for i in range(max(1, min(10, int(area / 100)))):
            put("pallet", ix0 + r.between(1.5, max(1.6, L - 1.5)), iy0 + r.between(1.0, max(1.1, W - 1.0)), 0,
                height=r3(r.pick((0.15, 0.6, 1.0, 1.4))))
    if "walkway" in wants and d["openings"]:                 # a marked aisle from the main door along the hall
        yy = r3(iy0 + 1.4)
        d["walkways"].append([[r3(ix0 + 1.0), yy], [r3(ix1 - 1.0), yy]])


# ----------------------------------------------------------------------------------------------------------------------

def again(d: dict) -> dict:
    """The "Again" button: the same kind, size and fixed choices with the next seed."""
    g = d["generated"]
    return generate(g["kind"], g["size"], g["seed"] + 1, g["fixed"])
